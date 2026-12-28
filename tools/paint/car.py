"""The models of all parts in the car's frame, standing as they do in a photo, and what a camera sees of them."""
import json
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from scipy.spatial.transform import Rotation

from glb import Glb

here = Path(__file__).resolve().parent
sys.path.append(str(here.parent))
from places import FLAT, MINE, MODELS
PHOTOGRAPHED = MINE / "paint"  # from where the photos were taken, and what differed from the models then
WORK = Path(os.environ.get("PAINT_WORK", Path(tempfile.gettempdir()) / "taunus-paint"))  # results of the steps, to go on from
sys.path.insert(1, str(MODELS))  # fit.py from here, photos.py from the models, before tools/photos.py

GROUPS = ("body", "engine", "accessories", "systems", "front", "drivetrain", "inside", "structure", "wiring")
# Simple versions of what another group has in full, as in tools/models.py. They would hide the real ones.
STAND_INS = {"engine": ("crankshaft-pulley", "pulley-bolt", "distributor", "oil-filter"), "body": ("boot-well",)}
# Materials that show other things: what they mirror, or what is behind them
MIRRORS = {"paint", "chrome", "glass", "clear", "clear plastic", "mirror", "mirror glass", "chromed metal", "chromed sheet steel"}
LENS = "clear plastic"  # one sees what is behind it as if it wasn't there
FAR = 1e30


class Surface:
    """The triangles of one part that share a material, as it stands with its door or hood open or shut. `points` and `normals`
    are in the car."""

    def __init__(self, group, glb, number, primitive, place, hinge=None, door=None, opened=False):
        node = glb.scene["nodes"][number]
        entry = glb.scene["meshes"][node["mesh"]]["primitives"][primitive]
        material = glb.scene["materials"][entry["material"]]
        self.group, self.node, self.material, self.door, self.opened = group, node["name"], material["name"], door, opened
        self.part = f"{group}/{node['name']}" + " open" * opened
        self.shape = node["mesh"], primitive  # equal parts have the same
        self.colour = np.array(material.get("pbrMetallicRoughness", {}).get("baseColorFactor", (1, 1, 1, 1))[:3])
        self.faces = glb.array(entry["indices"]).reshape(-1, 3).astype(np.int32)
        if opened:
            place = swing(hinge) @ place
        turn, shift = place[:3, :3], place[:3, 3]
        self.points = glb.array(entry["attributes"]["POSITION"]) @ turn.T + shift
        normals = glb.array(entry["attributes"]["NORMAL"]) @ np.linalg.inv(turn)
        self.normals = normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
        if np.linalg.det(turn) < 0:  # a mirrored copy: its triangles face inwards
            self.faces = self.faces[:, ::-1]


def model_file(group):
    return next((MODELS / group).glob("*.glb"))


def swing(hinge):
    """The movement of what hangs on a hinge, from shut to wide open."""
    axis, point, move = np.array(hinge["axis"], float), np.array(hinge["point"], float), np.eye(4)
    move[:3, :3] = Rotation.from_rotvec(axis / np.linalg.norm(axis) * hinge["open"], degrees=True).as_matrix()
    move[:3, 3] = point - move[:3, :3] @ point
    return move


def door_of(node):
    """What opens together with a part that has a hinge."""
    hinge, name = node["extras"]["hinge"], node["extras"].get("with", node["name"])
    side = hinge["point"][0]
    return name if abs(hinge["axis"][1]) < 0.5 else "driver-door" if side > 0 else "passenger-door"


def load(groups=GROUPS):
    """Every surface of these groups. Those that hang on a hinge are there twice, shut and open."""
    surfaces = []
    for group in groups:
        glb = Glb(model_file(group))
        nodes, places = glb.scene["nodes"], glb.places()
        above = {child: number for number, node in enumerate(nodes) for child in node.get("children", [])}
        for number, node in enumerate(nodes):
            if "mesh" not in node or node["name"] in STAND_INS.get(group, ()):
                continue
            top = number
            while top in above and "hinge" not in nodes[top].get("extras", {}):
                top = above[top]
            hinge = nodes[top].get("extras", {}).get("hinge")
            door = door_of(nodes[top]) if hinge else None
            for primitive in range(len(glb.scene["meshes"][node["mesh"]]["primitives"])):
                for opened in (False, True)[:2 if hinge else 1]:
                    surfaces.append(Surface(group, glb, number, primitive, places[number], hinge, door, opened))
    return surfaces


class Car:
    """All surfaces that a camera can see. `shifts` moves their corners a little: a list with an array for each surface. The
    road, if wanted, has the number after the last one."""

    def __init__(self, road=False):
        self.surfaces, self.road, self.views, self.shifts = load(), road, {}, None

    def points(self, number):
        return self.surfaces[number].points + (0 if self.shifts is None else self.shifts[number])

    def there(self, time):
        """Which surfaces stood like this in a photo: open or shut, and not taken off."""
        opened, away = stance(time)
        return np.array([
            surface.opened == (surface.door in opened) and surface.door not in away and surface.node not in away and surface.material != LENS
            for surface in self.surfaces
        ])

    def view(self, there):
        """These surfaces, as triangles for rays."""
        state = there.tobytes()
        if state not in self.views:
            points, faces, numbers = [], [], []
            for number in np.flatnonzero(there):
                points.append(self.points(number)), faces.append(self.surfaces[number].faces), numbers.append(number)
            if self.road:
                points.append(np.array([[-12, 0, -12], [12, 0, -12], [12, 0, 12], [-12, 0, 12]]))
                faces.append(np.array([[0, 2, 1], [0, 3, 2]])), numbers.append(len(self.surfaces))
            self.views = dict(list(self.views.items())[-3:])  # it takes memory
            self.views[state] = View(points, faces, numbers)
        return self.views[state]

    def stood(self, camera):
        """Which surfaces stood in the way they do here when this camera took its photo."""
        there = self.there(camera.time)
        ways, _ = camera.grid(48)
        view = self.view(there)
        hit, far = view.cast(camera.position, ways)
        close = view.numbers[hit[(hit >= 0) & (far < 0.1)]]
        for door in stance(camera.time)[0]:  # it was not quite as far open as in the model, where it now hides the camera
            its = np.array([surface.door == door for surface in self.surfaces] + [False])
            if its[close].sum() > len(ways) / 2:
                there = there & ~its[:-1]
        return there

    def seen_by(self, camera):
        """How the car stood in this camera's photo."""
        return self.view(self.stood(camera))

    def each_view(self, stood, do, workers=4):
        """The results of `do(view, i)` for each photo, where `stood` has what stood() says of it. Only one view at a time
        is in memory, because each takes half a gigabyte."""
        results, states = [None] * len(stood), {}
        for i, there in enumerate(stood):
            states.setdefault(there.tobytes(), []).append(i)
        for mine in states.values():
            self.views = {state: view for state, view in self.views.items() if state == stood[mine[0]].tobytes()}
            view = self.view(stood[mine[0]])
            with ThreadPoolExecutor(workers) as pool:
                for i, result in zip(mine, pool.map(lambda i: do(view, i), mine)):
                    results[i] = result
        return results


def stance(time):
    """What stood open in a photo, and what had been taken off."""
    found = {"open": [], "away": []}
    for change in json.loads((PHOTOGRAPHED / "photos.json").read_text())["changes"]:
        if change["from"] <= time <= change["to"]:
            for state in found:
                found[state] += change.get(state, [])
    return found["open"], found["away"]


class View:
    """Triangles as rays meet them. `numbers` says which surface each of them belongs to."""

    def __init__(self, points, faces, numbers=None):
        starts = np.cumsum([0] + [len(p) for p in points[:-1]]).astype(np.int32)
        self.points = np.vstack(points).astype(np.float32)
        self.faces = np.vstack([f + start for f, start in zip(faces, starts)]).astype(np.int32)
        self.numbers = np.repeat(np.arange(len(faces)) if numbers is None else numbers, [len(f) for f in faces])
        self.scene = rtcore_scene.EmbreeScene()
        TriangleMesh(self.scene, self.points, self.faces)

    def cast(self, start, ways):
        """Which triangle each ray meets first, or -1, and how far away that is."""
        ways = np.asarray(ways, np.float32)
        starts = np.broadcast_to(np.asarray(start, np.float32), ways.shape).copy()
        found = self.scene.run(starts, ways, output=1)
        return found["primID"], np.where(found["primID"] >= 0, found["tfar"], FAR)

    def facing(self, hit):
        """The directions in which these triangles face."""
        corners = self.points[self.faces[hit]].astype(float)
        normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        return normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
