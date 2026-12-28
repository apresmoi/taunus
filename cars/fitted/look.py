"""Draws a version, to judge what this folder's modules build.

Usage: ~/.venvs/taunus-accessories/bin/python cars/fitted/look.py <version> [--views view,view] [--only module,module] [--alone] [--trim code] [--size 1400] [--out folder]
       such as: look.py 1975-gt-coupe/gt --views driver,seats --only chairs

Shows what the modules build now, with the bodywork (without its roof and glass) and the parts that the version shares with the measured
car (equipment.json). --only makes just these modules, which is much faster, --alone leaves everything else away. --trim takes the
colours of an upholstery of docs/family/trims.json. Cloth patterns are not drawn: the website adds them. The pictures
go into renders/, which Git ignores, or into --out.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
MEASURED = HERE.parent / "1983-gt-coupe/models/inside"
# The ray tracer is that of the measured car. What it reads has another module called measurements.
before = sys.path[:]
sys.path.insert(0, str(MEASURED))
import views  # noqa: E402

sys.modules.pop("measurements", None)
sys.path[:] = [str(HERE), str(HERE / "cabin"), str(HERE / "engine"), str(MEASURED), *before]
import kit  # noqa: E402
import build  # noqa: E402

# Eye and target in metres, angle of view in degrees, and which nodes are in the way
VIEWS = {
    "driver": ((.30, 1.14, -.42), (.12, .80, .55), 84, "front-(seat|headrest)"),              # as the driver sees it
    "dash": ((.06, 1.02, -.16), (.03, .80, .60), 88, "front-(seat|headrest)|steering-wheel"),   # the whole width of the dashboard, without the wheel
    "wheel": ((.33, 1.05, -.20), (.30, .84, .40), 62, "front-(seat|headrest)"),
    "console": ((.02, .98, -.30), (-.01, .48, .28), 66, "front-(seat|headrest)"),
    "seats": ((-1.15, 1.22, .75), (.10, .62, -.30), 62, "roof|sun-visor|drip-rail|passenger-door|door-frame-right|-right$|front-fender|hood|steering"),  # through the passenger's door
    "seat": ((.95, 1.05, .62), (.35, .72, -.12), 52, "driver-door|door-frame-left|(door|window|sill|panel|armrest).*-left$|steering|front-fender|hood"),           # the driver's seat from in front
    "seat-back": ((1.05, 1.15, -1.0), (.35, .72, -.10), 50, "rear-door|door-frame-left|driver-door|rear-fender-left|rear-side|(door|window|panel|side|belt).*-left$|rear-seat|quarter"),
    "bench": ((0, 1.12, .22), (0, .66, -.98), 88, "front-(seat|headrest)|steering|console"),
    "door-left": ((-.10, .98, .10), (.72, .66, .10), 84, "front-(seat|headrest)|steering|console|gear|handbrake"),     # the driver's door from inside
    "door-rear-left": ((-.10, .98, -.72), (.72, .66, -.72), 84, "front-(seat|headrest)|rear-seat|steering|console"),
    "roof": ((0, .80, -.55), (0, 1.24, .10), 96, "front-(seat|headrest)|rear-seat"),
    "over": ((-.95, 1.75, -.35), (.02, .55, -.10), 66, "roof|sun-visor|inside-mirror|interior-lamp|drip-rail|door-seal-right|door-frame-right|passenger-door|rear-door-right|(door|window|panel).*-right$"),
}
GLASS = r"window$|windscreen|window_|rear-window|^hood|^boot|wiper|aerial|bumper|badge|lamp-|-plate$|wheel-|tyre|grille|guard"


def colours_of(version, code):
    """The colours of an upholstery for the materials that take them, 0 to 255."""
    sys.path.append(str(HERE.parent.parent / "tools"))
    from trims import trims
    known = trims()[version]
    trim = next((one for one in known if one["code"] == code), known[0])
    return {surface: tuple(int(look["color"][i:i + 2], 16) for i in (1, 3, 5)) for surface, look in trim["looks"].items()}


class Cabin(views.Scene):
    """What is built, and what is around it, for the ray tracer of the measured car's views.py."""

    def __init__(self, version, parts, shapes, colours, hidden, alone):
        car, name = version.split("/")
        points, faces, tones, part, clear, count = [], [], [], [], [], 0
        self.names = []

        def add(node, p, f, tone, see_through=False):
            nonlocal count
            points.append(p); faces.append(np.asarray(f) + count)
            tones.append(np.tile(np.array(tone, float), (len(f), 1)))
            part.append(np.full(len(f), len(self.names)))
            clear.append(np.full(len(f), see_through))
            self.names.append(node)
            count += len(p)

        for one in parts:
            if version not in one.versions or hidden.search(one.key):
                continue
            for material, mesh in shapes(one).items():
                p = mesh.points if one.place is None else mesh.points @ one.place.axes.T + one.place.origin
                add(one.key, p / 1000, mesh.faces, colours.get(material.split(" @")[0], kit.COLOURS[material.split(" @")[0]]), material in kit.SEE_THROUGH)
        if not alone:
            lent = re.compile("|".join(f"(?:{rule['parts']})" for rule in json.loads((HERE / "equipment.json").read_text())["lent"] if has(rule["in"], version)))
            for group in ("inside", "front", "drivetrain"):
                self.load(add, kit.CARS / f"1983-gt-coupe/models/{group}/{group}.glb", lambda node, g=group: lent.fullmatch(f"{g}/{node}") and not hidden.search(node))
            off = re.compile(GLASS)
            tag = json.loads((kit.CARS / car / "models/body/body.json").read_text())["parts"]
            self.load(add, kit.CARS / car / "models/body" / kit.BODIES[car], lambda node: not off.search(node) and not hidden.search(node) and node in tag and name in tag[node].get("versions", [name]), (150, 154, 160))
            self.load(add, kit.CARS / "1983-gt-coupe/models/structure/structure.glb", lambda node: re.match("floor-(front|rear|cross)|gearbox-tunnel|bulkhead|sill-(inner|step)|backrest-panel", node), (120, 118, 114))
        self.p, self.f, self.c, self.i, self.clear = np.vstack(points), np.vstack(faces), np.vstack(tones), np.concatenate(part), np.concatenate(clear)
        t = self.p[self.f]
        normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        self.n = normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-15)
        self.solid = np.flatnonzero(~self.clear)
        self.rays = views.RayMeshIntersector(trimesh.Trimesh(self.p, self.f[self.solid], process=False))

    @staticmethod
    def load(add, path, wanted, tone=None):
        scene = trimesh.load_scene(path, process=False)
        for node in scene.graph.nodes_geometry:
            owner = node
            while owner in scene.graph.transforms.parents and scene.graph.transforms.parents[owner] not in ("world", None):
                owner = scene.graph.transforms.parents[owner]
            if not wanted(owner):
                continue
            place, geometry = scene.graph[node]
            mesh = scene.geometry[geometry]
            colour = np.array(mesh.visual.material.baseColorFactor, float)
            colour = colour / 255 if colour.max() > 1 else colour
            add(owner, trimesh.transform_points(mesh.vertices, place), mesh.faces, tone or 255 * colour[:3] ** (1 / 2.2), colour[3] < 1)


def has(names, version):
    groups = {"all": kit.VERSIONS, "early": kit.EARLY, "late": kit.LATE, "saloons": kit.SALOONS, "coupes": kit.COUPES}
    return any(version in groups.get(name, (name,)) for name in names)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version", choices=kit.VERSIONS)
    parser.add_argument("--views", default="driver,seats")
    parser.add_argument("--only", default="")
    parser.add_argument("--alone", action="store_true")
    parser.add_argument("--trim", default="")
    parser.add_argument("--size", type=int, default=1400)
    parser.add_argument("--out", type=Path, default=HERE / "renders")
    arguments = parser.parse_args()
    parts, shapes = build.all_parts(tuple(filter(None, arguments.only.split(",")))), build.Shapes()
    colours = colours_of(arguments.version, arguments.trim)
    arguments.out.mkdir(parents=True, exist_ok=True)
    for view in arguments.views.split(","):
        eye, target, field_, hidden = VIEWS[view]
        cabin = Cabin(arguments.version, parts, shapes, colours, re.compile(hidden), arguments.alone)
        picture = views.from_near(cabin, eye, target, field_, arguments.size, arguments.size * 11 // 16)
        path = arguments.out / f"{arguments.version.replace('/', '-')}-{view}{'-' + arguments.trim if arguments.trim else ''}.jpg"
        picture.save(path, quality=90)
        print(path, flush=True)


if __name__ == "__main__":
    main()
