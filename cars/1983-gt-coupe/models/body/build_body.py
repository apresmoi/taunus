"""Build the bodywork of the Taunus coupé.

  tools/heavy blender -b --factory-startup --python-exit-code 1 --python cars/1983-gt-coupe/models/body/build_body.py

Writes next to this file:
  taunus-coupe.glb   named nodes in metres, +X the driver's side, +Y up, +Z forward, origin on the road between the wheels
  placement.json     carries it into the level coordinates of the website's photos/cameras.json
  body.json          the names, catalogue numbers and exploded view of the parts, see ../FORMAT.md

Every size is in measurements.py. shell.py turns them into one smooth skin, panels.py cuts it along the shut lines,
fittings.py adds glass, lamps and trim, and car.py puts the nodes together.
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))

import car  # noqa: E402
import measurements as M  # noqa: E402
import parts  # noqa: E402

# colour (linear), metallic, roughness, opacity
MATERIALS = {
    "paint": ((.0060, .0060, .0066), 0, .30, 1), "inner": ((.0075, .0075, .0080), 0, .72, 1), "trim": ((.0200, .0205, .0215), 0, .66, 1),
    "rubber": ((.0100, .0100, .0100), 0, .85, 1), "tyre": ((.0130, .0128, .0125), 0, .92, 1), "dark": ((.0040, .0040, .0040), 0, .90, 1),
    "chrome": ((.780, .790, .800), 1, .16, 1), "steel": ((.420, .425, .430), 1, .38, 1), "mirror": ((.800, .820, .840), 1, .04, 1),
    "alloy": ((.500, .490, .465), .55, .45, 1), "alloy-dark": ((.090, .090, .088), .40, .65, 1),
    "glass": ((.0130, .0180, .0190), 0, .08, .40), "clear": ((.700, .740, .760), 0, .10, .38), "yellow": ((.830, .480, .012), 0, .22, 1),
    "orange": ((.820, .150, .004), 0, .25, 1), "red": ((.430, .006, .006), 0, .25, 1), "plate-white": ((.720, .680, .520), 0, .30, 1),
    "blue": ((.008, .030, .240), 0, .30, 1), "plate": ((.0080, .0080, .0085), 0, .55, 1),
}
BUDGET = 370_000
Z_UP = np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]])      # Blender has Z up; the exporter turns it back


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    colour, metal, rough, opacity = MATERIALS[name]
    out = bpy.data.materials.new(name)
    if out.node_tree is None:
        out.use_nodes = True
    shader = next(n for n in out.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*colour, 1)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Alpha"].default_value = opacity
    if opacity < 1:
        out.surface_render_method = "BLENDED"
    out.diffuse_color = (*colour, opacity)
    return out


def mesh_of(name, part):
    points, normals, triangles, slots = [], [], [], []
    out, count = bpy.data.meshes.new(name), 0
    for slot, (paint, blocks) in enumerate(part.faces.items()):
        out.materials.append(material(paint))
        for p, n, t in blocks:
            points.append(p)
            normals.append(n)
            triangles.append(t + count)
            slots.append(np.full(len(t), slot))
            count += len(p)
    points, normals, triangles, slots = np.vstack(points), np.vstack(normals), np.vstack(triangles), np.concatenate(slots)
    # corners that agree in place, direction and material become one
    owner = np.zeros(count, int)
    owner[triangles.ravel()] = np.repeat(slots, 3)
    key = np.hstack([np.round(points * 1e5), np.round(normals * 500), owner[:, None]]).astype(np.int64)
    _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    triangles = back.ravel()[triangles]
    whole = (triangles[:, 0] != triangles[:, 1]) & (triangles[:, 1] != triangles[:, 2]) & (triangles[:, 0] != triangles[:, 2])
    triangles, slots = triangles[whole], slots[whole]
    _, once = np.unique(np.sort(triangles, 1), axis=0, return_index=True)
    triangles, slots = triangles[np.sort(once)], slots[np.sort(once)]
    points, normals = points[first] @ Z_UP.T, normals[first] @ Z_UP.T
    out.from_pydata(points.tolist(), [], triangles.tolist())
    out.polygons.foreach_set("material_index", slots.astype(np.int32))
    out.polygons.foreach_set("use_smooth", np.ones(len(triangles), bool))
    out.normals_split_custom_set_from_vertices(normals.tolist())
    out.update()
    return out


def quaternion(turn):
    """(x, y, z, w) of a rotation vector in degrees."""
    v = np.radians(turn)
    angle = float(np.linalg.norm(v))
    return [*(v / angle * math.sin(angle / 2)).tolist(), math.cos(angle / 2)]


def main(target=None, build=None, metadata=None, budget=BUDGET):
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    nodes, table = (build or car.build)(), (metadata or parts.table)()
    if set(nodes) != set(table):
        raise SystemExit(f"parts.py and car.py disagree: {sorted(set(nodes) ^ set(table))}")

    objects, total = {}, 0
    for name, node in nodes.items():
        mesh = objects[node.like].data if node.like and node.like != name else mesh_of(node.like and node.like.split("-")[0] or name, node.part)
        objects[name] = item = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(item)
        item.location = Z_UP @ np.asarray(node.at, float)
        if node.turn is not None:
            item.rotation_euler = (0, 0, math.pi)           # a half turn: the only one that occurs
        if node.hinge:
            item["hinge"] = node.hinge
        if node.with_:
            item["with"] = node.with_
        total += len(mesh.polygons)
    for name, node in nodes.items():
        if node.parent:
            objects[name].parent = objects[node.parent]
    if total > budget:
        raise SystemExit(f"{total} triangles, more than {budget}")

    target = target or here / "taunus-coupe.glb"
    bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB", export_yup=True, export_extras=True, export_animations=False,
                              export_texcoords=False, export_apply=False)
    placement = {"scale": 1 / M.UNIT, "quaternion": quaternion(M.PLACE_TURN), "position": list(M.PLACE_SHIFT),
                 "note": "level = scale * rotate(quaternion x,y,z,w; metres) + position"}
    if target.parent == here:
        (here / "placement.json").write_text(json.dumps(placement, indent=2) + "\n")
    (target.parent / "body.json").write_text(json.dumps({"parts": table}, indent=2, ensure_ascii=False) + "\n")

    body = np.vstack([car.placed(n, nodes).points() for name, n in nodes.items() if "mirror" not in name])
    size = np.ptp(body, axis=0)
    print(f"{len(nodes)} parts, {total} triangles, {target.stat().st_size / 1e6:.1f} MB in {time.time() - started:.0f} s")
    for what, value in (("length", size[2]), ("width", size[0]), ("height", body[:, 1].max())):
        print(f"{what} {value:.3f} m, published {M.PUBLISHED[what]:.2f} m")


if __name__ == "__main__":
    main()
