"""Builds what Ford fitted to each version where the measured car has something else, for one body or for all.

Usage: tools/heavy ~/.venvs/taunus-accessories/bin/python cars/fitted/build.py [car ...] [--only module,module]

Every module in cabin/ and engine/ that is named in MODULES has a function parts() that yields kit.Part. What a body's
versions have of them goes into cars/<car>/models/fitted/, as FORMAT.md in cars/1983-gt-coupe/models describes it, but
for parts of all groups together. look.py draws pictures of what is built. With --only nothing is written, but the parts
are made and counted.
"""
import importlib
import json
import struct
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "cabin"), str(HERE / "engine")]
sys.path.append(str(HERE.parents[1] / "tools"))
import fitted  # noqa: E402
import kit  # noqa: E402
from shapes import merge  # noqa: E402

MODULES = ("fascia", "wheels", "consoles", "chairs", "benches", "panels", "panels_saloon", "linings", "headliner",
           "intake", "exhausts", "covers", "ignition", "belts_and_bottles", "gearbox", "underneath")
PANELS = ("door-trim", "rear-side-trim")        # lie on the inside of what one sees from outside
MOST = 320_000                  # triangles for one body


def from_measured(car):
    """The parts that a car has from the measured one, as group/node, or all of them if it is that one."""
    listed = kit.CARS.parent / "web/public/cars/1983-gt-coupe/models/models.json"
    if not listed.exists():
        return set()
    names = [f"{part['group']}/{part['node']}" for part in json.loads(listed.read_text())["parts"]]
    return {name for name in names if car == fitted.MEASURED or fitted.having(name, car)}


def all_parts(only=()):
    out = []
    for name in MODULES:
        if only and name not in only:
            continue
        started = time.time()
        found = list(importlib.import_module(name).parts())
        print(f"{name:10} {len(found):3} parts {time.time() - started:6.1f} s", flush=True)
        out += found
    for car in kit.BODIES:
        here = [f"{part.group}/{part.key}" for part in out if any(version.startswith(f"{car}/") for version in part.versions)]
        if twice := {name for name in here if here.count(name) > 1}:
            sys.exit(f"{car}: two parts share a name: {twice}")
        if twice := set(here) & from_measured(car):
            sys.exit(f"{car}: the measured car lends a part of the same name: {twice}")
    for part in out:
        if unknown := set(part.versions) - set(kit.VERSIONS):
            sys.exit(f"{part.key}: there is no version {unknown}")
        if part.door and not part.door.startswith(("driver", "passenger", "rear")):
            sys.exit(f"{part.key}: there is no door {part.door}")
    return out


class Shapes:
    """The meshes of all parts. What several of them share is only made once."""

    def __init__(self):
        self.known = {}

    def __call__(self, part):
        key = part.shape if callable(part.shape) else id(part.shape)
        if key not in self.known:
            made = kit.solid_list(part.shape, part.material)
            for material in made:
                if material.split(" @")[0] not in kit.COLOURS:
                    sys.exit(f"{part.key}: kit.py does not know the material '{material}'")
            self.known[key] = {material: merge(shape, crease=part.crease) for material, shape in made.items()}
        return self.known[key]


def way_of(part, meshes):
    """How far it moves when the car is taken apart: out of the car, away from its middle."""
    if part.explode:
        return list(part.explode)
    points = np.vstack([mesh.points for mesh in meshes.values()])
    middle = (points.max(0) + points.min(0)) / 2000 + (0 if part.place is None else part.place.origin / 1000)
    x, y, z = middle
    return [round(float(v), 3) for v in (np.sign(x) * .25 if abs(x) > .45 else x * .2, .35 if y > .45 else .2, -.15 if z > .4 else 0)]


def write(car, parts, shapes):
    """One node per part, in metres. Equal parts share a mesh. Parts of a door carry its hinge, as the bodywork's nodes do."""
    blob, views, accessors, meshes, materials, nodes, known, seen = bytearray(), [], [], [], [], [], {}, {}

    def store(array, target, kind, **more):
        blob.extend(b"\0" * (-len(blob) % 4))
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": array.nbytes, "target": target})
        blob.extend(array.tobytes())
        accessors.append({"bufferView": len(views) - 1, "componentType": {"float32": 5126, "uint16": 5123, "uint32": 5125}[str(array.dtype)], "count": len(array), "type": kind, **more})
        return len(accessors) - 1

    def number(material):
        if material not in seen:
            plain = material.split(" @")[0]
            colour, clear = (np.array(kit.COLOURS[plain]) / 255) ** 2.2, kit.SEE_THROUGH.get(plain, 1)
            materials.append({"name": material, "pbrMetallicRoughness": {"baseColorFactor": [*colour.round(4).tolist(), clear], "metallicFactor": 0, "roughnessFactor": 1}, **({"alphaMode": "BLEND"} if clear < 1 else {})})
            seen[material] = len(materials) - 1
        return seen[material]

    total, about, panels = 0, {}, []        # these are kept, or another shape could get the id of one
    for part in parts:
        made = shapes(part)
        if part.id in PANELS and part.place is None:
            made = {material: kit.kept_inside(car, mesh) for material, mesh in made.items()}
            panels.append(made)
        if id(made) not in known:
            pieces = []
            for material, mesh in made.items():
                points = (mesh.points / 1000).astype(np.float32)
                index = mesh.faces.astype(np.uint16 if len(points) < 65536 else np.uint32).ravel()
                pieces.append({"attributes": {"POSITION": store(points, 34962, "VEC3", min=points.min(0).tolist(), max=points.max(0).tolist()), "NORMAL": store(mesh.normals.astype(np.float32), 34962, "VEC3")},
                               "indices": store(index, 34963, "SCALAR"), "material": number(material)})
            meshes.append({"name": part.id or part.key, "primitives": pieces})
            known[id(made)] = len(meshes) - 1
        total += sum(len(mesh.faces) for mesh in made.values())
        node = {"name": part.key, "mesh": known[id(made)]}
        if part.place is not None:
            node |= {"translation": (part.place.origin / 1000).round(7).tolist(), "rotation": Rotation.from_matrix(part.place.axes).as_quat().round(8).tolist()}
        if part.door:
            node["extras"] = {"hinge": kit.hinge_of(car, part.door)}
        nodes.append(node)
        here = [version.split("/")[1] for version in part.versions if version.startswith(f"{car}/")]
        about[part.key] = {"group": part.group, "name": part.name, "es": part.es, "id": part.id or part.key, "catalogue": [{"page": page, "fig": fig} for page, fig in part.catalogue],
                           "material": next(iter(made)), "exact": part.exact, "source": part.source, "versions": here, "explode": way_of(part, made), "step": 4, **({"moves": part.moves} if part.moves else {})}
    document = {"asset": {"version": "2.0", "generator": "cars/fitted/build.py"}, "scene": 0, "scenes": [{"name": "fitted", "nodes": list(range(len(nodes)))}],
                "nodes": nodes, "meshes": meshes, "materials": materials, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob) + -len(blob) % 4}]}
    text = json.dumps(document, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    blob.extend(b"\0" * (-len(blob) % 4))
    folder = kit.CARS / car / "models/fitted"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "fitted.glb").write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(blob), 0x004E4942) + blob)
    (folder / "fitted.json").write_text(json.dumps({"parts": about}, ensure_ascii=False, indent=1))
    print(f"{car}: {len(parts)} parts, {total} triangles, {(folder / "fitted.glb").stat().st_size / 1e6:.1f} MB")
    if total > MOST:
        sys.exit(f"{car}: too many triangles")


def main():
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else ()
    cars = [argument for argument in sys.argv[1:] if argument in kit.BODIES] or list(kit.BODIES)
    parts, shapes = all_parts(only), Shapes()
    if only:
        for part in parts:
            print(f"{part.key:36} {sum(len(mesh.faces) for mesh in shapes(part).values()):6} triangles  {', '.join(version.split('/')[1] for version in part.versions)}")
        return
    for car in cars:
        write(car, [part for part in parts if any(version.startswith(f"{car}/") for version in part.versions)], shapes)


if __name__ == "__main__":
    main()
