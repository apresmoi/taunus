"""Where the engine stands: the places that the engine group picked in the photos (models/engine/measure_scan.py), put in space again with
my cameras, and their fit of the engine model to them (place_engine.py)."""
import sys, json, numpy as np
sys.dont_write_bytecode = True
from scipy.optimize import least_squares
from cam import HERE, ROOT, load, meet
sys.path.insert(0, str(ROOT / 'models/engine'))
from oldpix import to_raw_old
P = json.loads((HERE / 'picks/engine.json').read_text()); PICKS, EDGES, GUIDE, PULLEY = P['places'], P['edges'], P['guide'], P['pulley']      # as models/engine/measure_scan.py had them
import place_engine as PE
from sizes import S

def beside(cam, curve, uv):
    """Pixels between traced points and the picture of a curve."""
    line = cam.project(curve); out = []
    for p in uv:
        d = line - p; i = min(max(int(np.argmin((d ** 2).sum(1))), 1), len(line) - 2); w = line[i + 1] - line[i - 1]; out.append(d[i] @ [-w[1], w[0]] / np.linalg.norm(w))
    return np.array(out)

def edge(cams, picks, guess, ends):
    z = np.linspace(*ends, 400)
    curve = lambda v: np.stack([v[0] + (z - z[0]) / (z[-1] - z[0]) * (v[2] - v[0]), v[1] + (z - z[0]) / (z[-1] - z[0]) * (v[3] - v[1]), z], -1)
    raw = {t: to_raw_old(t, p, 1400) for t, p in picks.items() if t in cams}
    off = lambda v: np.concatenate([beside(cams[t], curve(v), p) / np.sqrt(len(p)) for t, p in raw.items()])
    r = least_squares(off, guess, loss='soft_l1', x_scale=5, diff_step=1e-4); return curve(r.x)[[0, -1]], float(np.sqrt((off(r.x) ** 2).sum() / len(raw)))

def ring(c, r, along, n=1440):
    up = np.array([0, 1, 0]) - along[1] * along; up /= np.linalg.norm(up); t = np.linspace(0, 2 * np.pi, n); return c + r * (np.cos(t)[:, None] * np.cross(up, along) + np.sin(t)[:, None] * up)

def places(cams, skip=()):
    """All measured places in metres, as place_engine.py wants them."""
    out, miss = {}, {}
    for n, p in PICKS.items():
        if n in skip: continue
        q = {t: to_raw_old(t, uv, 1400)[0] for t, uv in p.items() if t in cams}
        if len(q) < 2: continue
        X, m, s = meet(cams, q); out[n] = X / 1000; miss[n] = float(np.median(list(m.values())))
    for n, x in (('cover_edge_battery', -76.), ('cover_edge_driver', 80.)):
        if n in skip: continue
        e, m = edge(cams, EDGES[n], [x, 675, x, 700], (1090, 1480)); out[n] = e / 1000; miss[n] = m
    a = out['flange_bolt_2_rear'] - out['flange_bolt_4_rear'] if 'flange_bolt_2_rear' in out and 'flange_bolt_4_rear' in out else np.array([.011, .0746, .997]); along = a / np.linalg.norm(a)
    if 'guide_disc' not in skip:
        raw = {t: to_raw_old(t, p, 1400) for t, p in GUIDE.items() if t in cams}
        off = lambda c: np.concatenate([beside(cams[t], ring(c, S.timing.guide_radius, along), p) for t, p in raw.items()]); r = least_squares(off, [0, 752, 1535], loss='soft_l1', x_scale=5, diff_step=1e-4); out['guide_disc'] = r.x / 1000; miss['guide_disc'] = float(np.sqrt((off(r.x) ** 2).mean()))
    if 'pulley' not in skip:
        raw = {t: [to_raw_old(t, p, 1400) for p in bands] for t, bands in PULLEY.items() if t in cams}; R = S.crank_pulley.diameter / 2
        def off(v):
            c, rear, belt, wide, front = v[:3], *v[3:]; rings = ((0, R), (rear, belt), (rear + wide, belt), (rear + wide + front, R))
            return np.concatenate([beside(cams[t], ring(c + z * along, r, along), p) / np.sqrt(len(p)) for t, bands in raw.items() for (z, r), p in zip(rings, bands)])
        r = least_squares(off, [18, 385, 1610, 6, 78, 10, 5], loss='soft_l1', x_scale=[5, 5, 5, 2, 3, 2, 2], diff_step=1e-4); out['pulley'] = r.x[:3] / 1000; miss['pulley'] = float(np.sqrt((off(r.x) ** 2).sum() / 8)); out['_belt'] = r.x[3:]
    return out, miss

def fit(P):
    scan = {k: v for k, v in P.items() if not k.startswith('_')}
    keep = dict(vars(S.scan)); [delattr(S.scan, k) for k in keep]; [setattr(S.scan, k, v) for k, v in scan.items()]; PE.place.cache_clear()
    try: o, A, away, free = PE.place()
    finally: [delattr(S.scan, k) for k in list(vars(S.scan))]; [setattr(S.scan, k, v) for k, v in keep.items()]
    return o * 1000, A, away, free

def stance(o, A):
    """offset and height of the crank axis at the middle bearing, turn (nose to the driver's side +), pitch (nose up +), lean (top to the driver's side +)."""
    return dict(x=o[0], y=o[1], z=o[2], turn=np.degrees(np.arctan2(A[0, 2], A[2, 2])), pitch=np.degrees(np.arcsin(A[1, 2])), lean=np.degrees(np.arctan2(A[0, 1], A[1, 1])))
if __name__ == '__main__':
    for f in sys.argv[1:]:
        cams = load(f); P, m = places(cams); o, A, away, free = fit(P); every = np.array([g for v in away.values() for g in v if not np.isnan(g)]); print(f, {k: round(float(v), 2) for k, v in stance(o, A).items()}, 'RMS', np.sqrt((every ** 2).mean()).round(2)); print('   misses px', {k: round(v, 1) for k, v in m.items()})
        print('   gaps', {k: np.round(v, 1).tolist() for k, v in away.items()})
