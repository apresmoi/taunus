"""Rear axle and propeller shaft: the drivetrain group's picks (models/drivetrain/photo_points.json, kept in picks/drivetrain.json) with my cameras."""
import json, sys, numpy as np
from scipy.optimize import least_squares
from cam import HERE, load, meet
from oldpix import to_raw_old
D = json.loads((HERE / 'picks/drivetrain.json').read_text())
ZOOMED = {'162556', '162559', '162602'}
# at 3131 wide the flat copies had these focal lengths; the picks were made on photos.Photo pictures with the focal lengths that models/cameras.json had then
def raw(t, uv):
    f = D['focal'].get(t, 2174.3)
    return to_raw_old(t, uv, 3131, f, t in ZOOMED)[0]
def points(cams, skip=()):
    out = {}
    for n, p in D['points'].items():
        q = {t: raw(t, (u, v)) for t, u, v in p if t in cams and t not in skip}
        if len(q) > 1: out[n] = meet(cams, q)
    return out
def rays(cams, name, skip=()):
    o, w, ph = [], [], []
    for t, u, v in D['outlines'][name]:
        if t in cams and t not in skip: r = raw(t, (u, v)); o.append(cams[t].origin(r)); w.append(cams[t].ray(r)); ph.append(t)
    return np.array(o), np.array(w), np.array(ph)
def tube(cams, names, radius, start, way, skip=(), free=False, span=1.0, scale=1.0):
    """Axis of a straight round tube from its outlines: every ray through an outline touches the tube."""
    O, W, P = zip(*(rays(cams, n, skip) for n in names)); O, W, P = map(np.concatenate, (O, W, P)); start = np.array(start, float); way = np.array(way, float); k = int(np.argmax(np.abs(way))); way = way / way[k]; i, j = [q for q in range(3) if q != k]
    def line(v): a = start.copy(); a[i] += v[0]; a[j] += v[1]; d = way.copy(); d[i] += v[2]; d[j] += v[3]; return a, d / np.linalg.norm(d)
    def off(v):
        a, d = line(v); c = np.cross(W, d); L = np.linalg.norm(c, axis=1); return np.abs(((O - a) * c).sum(1)) / L - (radius + (v[4] if free else 0))
    s = least_squares(off, np.zeros(5 if free else 4), x_scale=[1, 1, .001, .001] + ([1] if free else []), loss='soft_l1', f_scale=1.5); a, d = line(s.x); r = off(s.x); J = s.jac; sd = np.sqrt(np.diag(np.linalg.pinv(J.T @ J))) * max(1, 1.48 * np.median(np.abs(r)))
    return a, d, radius + (s.x[4] if free else 0), {t: (round(float(np.median(r[P == t])), 1), int((P == t).sum())) for t in dict.fromkeys(P)}, sd
if __name__ == '__main__':
    for f in sys.argv[1:]:
        cams = load(f); print(f)
        for n, (X, m, s) in points(cams).items(): print(f'   {n:34}', X.round(1), 'sd', s.round(1), {t: round(v, 1) for t, v in m.items()})
        for nm, names, r, a, d in (('propshaft', ['propshaft tube, edges'], 38.1, (-20, 236, -1000), (.009, .043, 1)), ('axle left', ['axle tube, left, edges'], 33., (350, 280, -1292), (1, 0, 0)), ('axle right', ['axle tube, right, edges'], 33., (-350, 280, -1292), (1, 0, 0)), ('axle both', ['axle tube, left, edges', 'axle tube, right, edges'], 33., (0, 280, -1292), (1, 0, 0))):
            for fr in (False, True): q = tube(cams, names, r, a, d, free=fr); print('  ', nm, 'at', q[0].round(1), 'way', q[1].round(4), 'r', round(q[2], 1), q[3], 'sd', q[4].round(3))
