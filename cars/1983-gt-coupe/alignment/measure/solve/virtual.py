"""The front wheels tie the photos from under the rear to the rest: where those photos see the foot of each front rim, against where the photos
from outside put it. Written as picks: seen ones for the rear photos, computed ones for the photos that fix the wheel."""
import json, sys, numpy as np
from cam import load, to_upright
from rims import outer
from fronttyre import compare, upr
DV = {'fL': {'162546': 15., '162611': 15.2, '162614': 14.5, '162544': 14.5, '162542': 16., '162549': 16.5}, 'fR': {'162614': 9.5, '162544': 9.5}}    # pixels lower than the solution qh5 expects the foot of the rim's inner edge
cams = load('sfm/qh5.npz'); W = {w: outer(cams, w) for w in ('fL', 'fR')}; P = {w: (o['c'] - 82 * o['n'], o['n']) for w, o in W.items()}; obs = upr(); V = {}
fix = {'fL': ['161428', '161522', '161823', '161910', '161914'], 'fR': ['161418', '161442', '161439', '161900', '161857']}
for w, (c, n) in P.items():
    up = np.array([0, 1., 0]) - n[1] * n; X = c - 180.3 * up / np.linalg.norm(up); r = {}
    for t, dv in DV[w].items():
        s = [(l + g) / 2 for tt, ww, v, l, g in obs if (tt, ww) == (t, w)]; m = compare(cams, {w: (c, n)}, [o for o in obs if o[0] == t and o[1] == w])[w]; d = np.linalg.norm(cams[t].C - c) / cams[t].f
        q = to_upright(t, cams[t].project(X)); r[t] = [round(float(q[0] - np.mean([k[1] for k in m]) / d), 2), round(float(q[1] + dv), 2)]
    for t in fix[w]: r[t] = [round(float(v), 2) for v in to_upright(t, cams[t].project(X))]
    V['front rim foot-' + w[1]] = r
json.dump(V, open('virtual.json', 'w'), indent=0); print(json.dumps(V))
