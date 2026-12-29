"""What every module of this folder needs: the versions of the Taunus, the parts, and the tools of the first car's inside.

The dashboard's steel body, the floor, the frames of the seats and much more are the same on all of them, and were measured
on the 1983 coupé. So everything here is drawn in the same frame and with the same tools: millimetres, x to the driver's
side, y up, z forward, origin on the road midway between the wheels. `from kit import *` gives them all, and `M` has the
measurements of ../1983-gt-coupe/models/inside.
"""
import json
import re
import struct
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).resolve().parent
CARS = HERE.parent
MEASURED = CARS / "1983-gt-coupe/models/inside"
if str(MEASURED) not in sys.path:
    sys.path.insert(1, str(MEASURED))

import measurements as M  # noqa: E402
from room import CONSOLE, DASH, FACE, skin_x  # noqa: E402, F401
from shapes import *  # noqa: E402, F401, F403
from shapes import Mesh, merge  # noqa: E402
from part import turning  # noqa: E402, F401

# --- The versions ------------------------------------------------------------------------------------------------------
# A version is "<folder in cars/>/<its name in the body's models>".
L74, GXL = "1974-gxl-saloon/l", "1974-gxl-saloon/gxl"                               # 1974 to 1980, four doors
GT75, SP79 = "1975-gt-coupe/gt", "1975-gt-coupe/gt-sp"                              # 1975 to 1980, coupé
L81, GHIA, GHIAS = (f"1981-ghia-saloon/{name}" for name in ("l", "ghia", "ghia-s"))  # 1981 to 1984, four doors
GT81, SP81, SP5 = (f"1983-gt-coupe/{name}" for name in ("gt", "sp", "sp5"))          # 1981 to 1983, coupé
VERSIONS = (L74, GXL, GT75, SP79, L81, GHIA, GHIAS, GT81, SP81, SP5)
EARLY, LATE = VERSIONS[:4], VERSIONS[4:]
SALOONS, COUPES = (L74, GXL, L81, GHIA, GHIAS), (GT75, SP79, GT81, SP81, SP5)
BODIES = {"1974-gxl-saloon": "saloon.glb", "1975-gt-coupe": "coupe.glb", "1981-ghia-saloon": "saloon.glb", "1983-gt-coupe": "taunus-coupe.glb"}


# --- The parts ---------------------------------------------------------------------------------------------------------
@dataclass
class Part:
    """One part of some versions."""
    key: str                    # its node in the .glb: unique among all parts, such as "steering-wheel-gt"
    versions: tuple             # which versions have it
    name: str                   # in English, as a mechanic would say it
    es: str                     # and in Argentine Spanish
    shape: Any                  # a mesh or solid; or {material: mesh or solid} if it has several materials; or a function that makes either
    material: str = ""          # when shape is not a dictionary
    exact: str = "estimated"    # catalogue, scan, drawing, photo or estimated
    source: str = ""            # what its shape and size rest on, with the picture's name or the catalogue's page
    catalogue: list = field(default_factory=list)       # (page, figure) in Ford's parts catalogue
    id: str = ""                # what parts share that are the same thing, such as "steering-wheel"
    group: str = "inside"       # where it belongs: inside, accessories, systems, drivetrain, front, engine, wiring or structure
    place: Any = None           # the Frame that shape stands in, when several parts share a shape
    door: str = ""              # "driver-door", "passenger-door", "rear-door-left" or "rear-door-right", for what swings with it
    crease: float = 50          # edges sharper than this are drawn sharp, degrees
    explode: tuple = ()         # metres that it moves when the car is taken apart. Worked out from its place if empty
    moves: dict = field(default_factory=dict)           # what moves by itself in it, such as a needle: by the mark behind the @ of its material, with turning()


# --- Materials ----------------------------------------------------------------------------------------------------------
# These take the colours and the cloth of the upholstery that somebody chooses on the website (docs/family/trims.json).
# The colours here are only for the pictures of look.py.
TRIMMED = {
    "seat cloth": (150, 140, 124),      # the middle of cushion and backrest, where most versions have another cloth
    "seat cover": (104, 96, 88),        # everything else on a seat
    "seat piping": (70, 64, 58),        # the welt along the edges
    "headrest": (92, 80, 70),
    "panel cover": (112, 102, 92),      # door and side panels
    "panel cloth": (150, 140, 124),     # another cloth in the middle of a panel
    "panel carpet": (84, 78, 72),       # the strip of carpet at the foot of a panel
    "trim plastic": (72, 66, 62),       # armrests, and mouldings in the colour of the upholstery
    "floor carpet": (74, 70, 66),
}
# And these look the same whatever the upholstery.
PLAIN = {
    "painted steel tube": (206, 204, 205),
    "brass": (201, 166, 92),
    "cast iron": (93, 90, 85),
    "light veneer": (176, 124, 72), "dark veneer": (96, 62, 42), "red veneer": (122, 58, 40),
    "bright trim": (214, 216, 220), "polished aluminium": (206, 208, 210), "brushed aluminium": (176, 178, 180), "chromed metal": (198, 200, 204),
    "grained black": (52, 52, 54), "black plastic": (46, 47, 51), "black vinyl": (58, 59, 63), "black leather": (50, 50, 54), "black rubber": (38, 38, 41),
    "dark grey plastic": (88, 90, 94), "slate plastic": (96, 104, 116), "silver plastic": (168, 170, 172), "black painted steel": (66, 69, 76), "steel": (160, 163, 168),
    "white print": (232, 232, 228), "red print": (196, 44, 40), "yellow print": (226, 176, 52), "orange plastic": (240, 134, 38), "red plastic": (196, 36, 40), "green plastic": (54, 130, 92),
    "perforated vinyl": (214, 210, 198), "white vinyl": (214, 210, 198),    # the headliner, and what goes with it
    "clear plastic": (206, 214, 216), "black webbing": (52, 50, 54), "white cloth": (206, 202, 192), "black board": (74, 73, 72), "blue enamel": (28, 58, 132), "mirror glass": (178, 192, 198),
}
COLOURS = {**TRIMMED, **PLAIN}
SEE_THROUGH = {"clear plastic": .28}


# --- What the bodies have ------------------------------------------------------------------------------------------------
@lru_cache
def scene_of(car):
    """The bodywork of a car as trimesh has it, in metres."""
    import trimesh
    return trimesh.load_scene(CARS / car / "models/body" / BODIES[car], process=False)


@lru_cache
def hinge_of(car, door):
    """The line that a door of the bodywork turns about, as its model file has it."""
    raw = (CARS / car / "models/body" / BODIES[car]).read_bytes()
    length = struct.unpack("<I", raw[12:16])[0]
    return next(node["extras"]["hinge"] for node in json.loads(raw[20:20 + length])["nodes"] if node.get("name") == door)


def body_mesh(car, *nodes, materials=()):
    """Some parts of the bodywork as one Mesh in millimetres. materials: only these, such as ("inner",)."""
    import trimesh
    scene, points, faces, count = scene_of(car), [], [], 0
    for name in scene.graph.nodes_geometry:
        owner = name
        while owner not in nodes and owner in scene.graph.transforms.parents:
            owner = scene.graph.transforms.parents[owner]
        if owner not in nodes:
            continue
        place, geometry = scene.graph[name]
        mesh = scene.geometry[geometry]
        if materials and mesh.visual.material.name not in materials:
            continue
        points.append(trimesh.transform_points(mesh.vertices, place) * 1000)
        faces.append(np.asarray(mesh.faces) + count)
        count += len(mesh.vertices)
    return Mesh(np.vstack(points), np.vstack(faces))


BEHIND = 4          # mm that a panel stays behind the outer sheet
SPLIT = 30          # and the longest side of its triangles where that has to be made sure


@lru_cache
def outside_of(car):
    """What one sees of a car's doors and wings from outside, for rays."""
    import trimesh
    scene = scene_of(car)
    names = {name for name in scene.graph.nodes if re.match(r"(driver|passenger|rear)-(door|fender)", name) and "window" not in name}
    mesh = body_mesh(car, *names)
    return trimesh.Trimesh(mesh.points, mesh.faces, process=False)


def cut_small(points, faces):
    """Triangles cut in two across their longest side until that is short enough, each with the number of the one that it was part of."""
    origin = np.arange(len(faces))
    while True:
        corners = points[faces]
        sides = np.linalg.norm(corners - np.roll(corners, -1, 1), axis=2)
        if not (cut := sides.max(1) > SPLIT).any():
            return points, faces, origin
        a, b, c = np.take_along_axis(faces[cut], (sides[cut].argmax(1)[:, None] + (0, 1, 2)) % 3, 1).T
        middle = len(points) + np.arange(len(a))
        points = np.vstack([points, (points[a] + points[b]) / 2])
        faces = np.vstack([faces[~cut], np.stack([a, middle, c], 1), np.stack([middle, b, c], 1)])
        origin = np.concatenate([origin[~cut], origin[cut], origin[cut]])


def kept_inside(car, mesh):
    """A panel that does not come through the door of this car: those have a bowl for the handle and creases, and are not all as wide."""
    points, faces, origin = cut_small(mesh.points, mesh.faces)
    sides = np.sign(points[:, 0])
    starts, ways = points * (0, 1, 1), np.zeros_like(points)
    starts[:, 0], ways[:, 0] = sides * 1500, -sides
    hits, rays, _ = outside_of(car).ray.intersects_location(starts, ways, multiple_hits=False)
    most = np.full(len(points), np.inf)
    most[rays] = np.abs(hits[:, 0]) - BEHIND
    if not (beyond := np.abs(points[:, 0]) > most).any():
        return mesh
    points[beyond, 0] = (sides * most)[beyond]
    split = np.isin(origin, origin[beyond[faces].any(1)])
    a, b, c = points[faces[split]].transpose(1, 0, 2)
    return Mesh(np.vstack([mesh.points, a, b, c]), np.vstack([mesh.faces[~np.isin(np.arange(len(mesh.faces)), origin[split])], np.arange(3 * len(a)).reshape(3, -1).T + len(mesh.points)]),
                np.vstack([mesh.normals, *[unit(np.cross(b - a, c - a))] * 3]))


def solid_list(shape, material):
    """The meshes of a part by their materials."""
    if callable(shape):
        shape = shape()
    return shape if isinstance(shape, dict) else {material: shape}


__all__ = [name for name in globals() if not name.startswith("_")]
