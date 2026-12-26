"""Check the exported mesh, the references and the dimensions that Ford specifies."""
import io
import json
import struct
from pathlib import Path

import numpy as np
import trimesh as tm

import measurements as M
from shapes import curve, length

HERE = Path(__file__).resolve().parent


def check_ends(scene):
    """Check the exported end rings against the parts to which they attach."""
    def ring(name, centre, radius):
        mesh = scene.geometry[scene.graph["ford-"+name][1]]
        distance = np.linalg.norm(mesh.vertices*1000-centre, axis=1)
        assert np.count_nonzero(abs(distance-radius) < .02) >= 6, name

    ring("filter-pipe", M.PUMP_IN, M.STEEL_R)
    ring("delivery-hose", M.PUMP_OUT, M.HOSE_R)
    ring("delivery-hose", M.CARB_IN, M.HOSE_R)
    ring("fuel-supply", M.S.SUPPLY_HOSE[0], M.HOSE_R)
    ring("fuel-supply", M.INLET, M.HOSE_R)
    ring("fuel-return", M.S.RETURN_HOSE[-1], M.HOSE_R)
    ring("fuel-return", M.CARB_OUT, M.HOSE_R)
    for key, _, _, path in M.HEATER:
        for end in (path[0], path[-1]):
            ring("heater-"+key, end, M.HEATER_R)
    ring("vent-hose", M.HOLE, M.VENT_R)
    ring("rear-brake-line", M.BOSS, M.S.BRAKE_PIPE/2)
    ring("rear-brake-line", M.S.REAR_CIRCUIT[-1], M.S.BRAKE_PIPE/2)
    for port in M.PORTS:
        ring("headers", port, M.PRIMARY_R)
    ring("rear-silencer", M.TIP[-1], M.TIP_R)
    for key, _, _, _, _, _, path in M.CABLES:
        ring("battery-"+key, path[-1], M.A.CABLE_R[key])
    for stud in M.NUTS:
        ring("wheel-nuts", stud, M.WASHER[0][1])


def check(data, parts):
    assert len(data) < 4_000_000
    size = struct.unpack_from("<I", data, 12)[0]
    tree = json.loads(data[20:20+size])
    assert all(node["name"].startswith("ford-") for node in tree["nodes"])
    scene = tm.load_scene(io.BytesIO(data), file_type="glb", process=False)
    assert set(scene.graph.nodes_geometry) == set(parts)
    refs = {}
    triangles = 0
    for name, meta in parts.items():
        assert set(meta) == {"name", "es", "change", "source", "exact", "catalogue"}
        assert all(meta.values()) and meta["change"] in M.changes
        assert meta["exact"] in {"manual", "catalogue", "scan", "drawing", "estimated"}
        for item in meta["catalogue"]:
            page = item["page"]
            if page not in refs:
                book = M.ROOT.parents[1] / "docs/catalogue/data" / f"p{page:03d}.json"
                refs[page] = {c["n"] for c in json.loads(book.read_text())["callouts"]}
            assert item["fig"] in refs[page], (name, item)
        mesh = scene.geometry[scene.graph[name][1]]
        assert np.isfinite(mesh.vertices).all() and mesh.is_watertight, name
        assert mesh.is_winding_consistent and mesh.area_faces.min() > 0, name
        triangles += len(mesh.faces)
    assert triangles < 200_000
    assert abs(length(curve(M.DELIVERY))-M.DELIVERY_LENGTH) <= 4
    check_ends(scene)
    assert M.DRIVE_HUB[-1][0] >= M.D.FRONT_JOINT_S-M.D.OVERALL
    angle = np.degrees(np.arccos(M.FIRST @ M.BOX_AXIS))
    assert 2 <= angle <= 3.5
    assert max(np.hypot(r*M.BLADE_SCALE, w) for r, w, *_ in M.BLADE) < M.FAN_R-1
    print(f"{len(parts)} parts, {len(set(p['change'] for p in parts.values()))} changes, "
          f"{triangles:,} triangles, {len(data):,} bytes, shaft angle {angle:.2f}°")


if __name__ == "__main__":
    check((HERE / "ford.glb").read_bytes(), json.loads((HERE / "ford.json").read_text())["parts"])
