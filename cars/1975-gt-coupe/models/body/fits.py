"""Generate the physical fit allowlist from the other groups in the measured car. Requires numpy and trimesh."""

import sys, json, re
from pathlib import Path
import numpy as np, trimesh

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import measurements as M

sys.path.insert(1, str(M.SHARED))
import shell as S

allow = []
reject = []
for group in "engine front structure inside accessories drivetrain systems wiring".split():
    folder = M.SHARED.parent / group
    parts = json.load(open(folder / (group + ".json")))["parts"]
    scene = trimesh.load(folder / (group + ".glb"), process=False)
    ok = {}
    for node in scene.graph.nodes_geometry:
        T, key = scene.graph[node]
        v = trimesh.transform_points(scene.geometry[key].vertices, T)
        name = re.sub(r"_\d+$", "", node)
        # [g] 9 mm skin allowance. Omit the raised hood and prow for a conservative test.
        # Keep clear of both lamp housings and inspect the centres of broad faces too.
        triangles = scene.geometry[key].faces
        v = np.vstack([v, v[triangles].mean(axis=1)])
        good = S.inside(v).min() > 0.009 and min(v[:, 2]) > -2.125 and max(v[:, 2]) < 1.817 and min(v[:, 1]) > 0.065
        ok[name] = ok.get(name, True) and good
    for name in parts:
        key = group + "/" + name
        good = ok.get(name, False) and not re.search(
            "(?<!c)lamp|bumper|aerial|air-cond|gearbox|five-speed|power-steering|tailpipe|^systems/exhaust|spare-wheel|door-|window-|mirror|grille|emblem|wiper|bonnet|headlight|radiator-support|fender|flap|fuel-filler",
            key,
        )
        # The type 9 and its shorter prop shaft were never fitted to the early GT.
        if group == "drivetrain" and not re.match(
            "clutch-|engine-rear-plate|rear-|pinion|crown-wheel|differential|side-gear|spider-gear|cross-pin|half-shaft|wheel-bearing|handbrake",
            name,
        ):
            good = False
        (allow if good else reject).append(key)
    print(group, len(parts), len(allow))


def patterns(keys):
    return [
        "^"
        + g
        + "/("
        + "|".join(re.escape(k.split("/", 1)[1]).replace(r"\-", "-") for k in keys if k.startswith(g + "/"))
        + ")$"
        for g in sorted(set(k.split("/")[0] for k in keys))
    ]


(D.parents[1] / "fits.json").write_text(
    json.dumps({"fits": patterns(allow), "not": patterns(reject)}, indent=2) + "\n"
)
