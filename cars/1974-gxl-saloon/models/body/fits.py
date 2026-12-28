"""Conservative shared parts. Run with tools/heavy and the trimesh Python environment."""

import json
import re
from pathlib import Path
import sys

import numpy as np
import trimesh
import measurements as M

sys.path.insert(0, str(M.SHARED))
import shell


# [g] Intersect the early mechanical selection with the four-door exclusions.
def accepted(folder):
    rules = json.loads((folder.parents[1] / "fits.json").read_text())
    allow, deny = (re.compile("|".join(rules[key])) for key in ("fits", "not"))
    return lambda key: allow.fullmatch(key) and not deny.fullmatch(key)


early, four = accepted(M.EARLY), accepted(M.FOUR)
rules = {"fits": [], "not": []}
for group in "engine front structure inside accessories drivetrain systems wiring".split():
    base = M.SHARED.parent / group / group
    names = set(json.loads(base.with_suffix(".json").read_text())["parts"])
    candidates = {n for n in names if early(group + "/" + n) and four(group + "/" + n)}
    scene = trimesh.load(base.with_suffix(".glb"), process=False)
    seen = set()
    for node in scene.graph.nodes_geometry:
        name = re.sub(r"_\d+$", "", node)
        if name not in candidates:
            continue
        transform, geometry = scene.graph[node]
        part = scene.geometry[geometry]
        sample = np.vstack((part.vertices, part.triangles_center))
        # [g] Same 9 mm skin clearance as the first-face coupé.
        if shell.inside(trimesh.transform_points(sample, transform)).min() <= 0.009:
            candidates.remove(name)
        seen.add(name)
    good = candidates & seen
    for key, selection in (("fits", good), ("not", names - good)):
        if selection:
            pattern = "|".join(re.escape(n).replace(r"\-", "-") for n in sorted(selection))
            rules[key].append(f"^{group}/({pattern})$")

(Path(__file__).resolve().parents[2] / "fits.json").write_text(json.dumps(rules, indent=2) + "\n")
