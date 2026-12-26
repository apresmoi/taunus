"""Middles of the wheels, the exhaust tip and the bolts on the inner wings in the frame of the 3D models."""
import sys
from modelframe import *
import rims, bodyframe, shroud
out = {}; X = []
for f in sys.argv[1:]:
    cams = load(f); M, o, info = to_model(cams); T = lambda P: ((np.atleast_2d(P) - o) @ M.T)[0]; r = {}
    for w in rims.OUT:
        a = rims.outer(cams, w); s = rims.OUT[w][1][0]; g = a['c'] - 159.1 * a['n'] if a else np.array([s * 626, 280, rims.OUT[w][0][2]], float); b = rims.inner_tries(cams, w, a['n'] if a else np.array([s, 0, 0.]), g, .02 if w[0] == 'r' else .004); c = [T(q) for q in ([a['c'] - 79.55 * a['n']] if a else []) + ([b['c'] + 79.55 * b['n']] if b else [])]; r[w] = np.mean(c, 0)
    e = shroud.tip(cams, pol=-1); r['tip'] = T(e['c']) if e else np.full(3, np.nan); pr = bodyframe.pairs(bodyframe.points(cams)); r['bolts'] = np.mean([(T(a) + T(b)) / 2 for k, (a, b) in pr.items() if k.startswith('bolt')], 0)
    for k in r: out.setdefault(k, []).append(r[k])
    print(f, {k: v.round(1).tolist() for k, v in r.items()}, flush=True)
print({k: (np.nanmean(v, 0).round(1).tolist(), np.nanstd(v, 0).round(1).tolist()) for k, v in out.items()})
