"""Where the belts lie along the crankshaft: on its own pulley, seen from below, and on the pulleys above it.

A belt's back has two edges that show as dark lines. Each is found in the photos beside a circle that is laid round the pulley, then circles are
fitted to the edges of all photos at once, and to the ends of the pulley's rims, where their outline turns back in the picture. A photo that looks
square to the crankshaft gives the place along it whatever the radius; the others tell where the pulley's axis is.
Engine's frame: x to the driver's side, y up, z forwards, from the crankshaft's axis at the middle main bearing.
"""
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares
from cam import load
from spot import sample
import engfit

# edges: photo, what, part of the turn, where about along the crankshaft, all on a cylinder of `r` round `at`
CRANK = dict(at=(0, 0), r=77.5, edges=[
    ('161934', 'ac rear', (-140, -100), 330.6), ('161934', 'ac front', (-138, -100), 342.8), ('161923', 'ac rear', (-118, -80), 330.9), ('161923', 'ac front', (-120, -98), 342.9),
    ('161934', 'fan rear', (-118, -95), 315.6), ('161934', 'fan front', (-120, -92), 325.4), ('161923', 'fan rear', (-112, -80), 315.8), ('161923', 'fan front', (-116, -80), 325.4)],
    ends=[('161923', 'rim between', (150.7, 105.5), (-.989, .148)), ('161934', 'rim between', (2793.6, 94.1), (-1., .006)), ('161923', 'rim behind', (266.4, 295.4), (-.991, .137))])     # picked by hand, with the way outwards in the picture
PUMP = dict(at=(-18.4, 148.4), r=74., edges=[
    ('151105', 'fan rear', (100, 117), 320.7), ('151105', 'fan front', (106, 117), 330.6), ('161625', 'fan rear', (94, 117), 320.5), ('161625', 'fan front', (92, 117), 331.8),
    ('151056', 'fan rear', (75, 105), 320.2), ('151056', 'fan rear', (45, 58), 319.9), ('151054', 'fan rear', (66, 105), 319.3), ('162016', 'fan rear', (78, 100), 315.6), ('162016', 'fan front', (68, 100), 325.6),
    ('151105', 'rim behind', (95, 117), 317.2), ('151056', 'rim behind', (82, 108), 317.0), ('151054', 'rim behind', (62, 105), 315.7), ('162016', 'rim behind', (80, 100), 311.6)],
    ends=[('151056', 'rim behind', (3052.8, 782.5), (-.113, .994)), ('151054', 'rim behind', (2902.6, 1338.4), (-.016, 1.)), ('151053', 'rim behind', (2927.7, 1792.), (.06, .998)), ('151107', 'rim ahead', (2843.3, 1379.), (-.03, -1.))])
# these two are seen square to the crankshaft or from many sides: their radius is known, and only the place along the crankshaft is left
IDLER = dict(at=(118., 241.5), r=48.5, edges=[(t, w, (30, 100), z) for t in ('151046', '151044', '151056', '151047') for w, z in (('ac rear', 330.9), ('ac front', 343.2))] + [('162016', 'ac rear', (30, 70), 331.), ('162016', 'ac front', (30, 70), 342.6)])
COMPRESSOR = dict(at=(-225.3, 278.), r=66., edges=[(t, w, a, z) for t, a in (('151040', (85, 125)), ('151036', (85, 125)), ('151103', (95, 135)), ('151105', (80, 130))) for w, z in (('ac rear', 331.7), ('ac front', 344.1))])


def ring(at, r, z, n=1440):
    a = np.linspace(0, 2 * np.pi, n); return np.stack([at[0] + r * np.cos(a), at[1] + r * np.sin(a), np.full(n, z)], 1)


def trace(cams, o, A, P, t, what, turn, near, reach=1.5, step=.1):
    """Pixels on an edge, and where they lie along the crankshaft if the pulley is where P has it: the darkest line for a belt, the steepest fall to the dark behind it for a rim."""
    a = np.radians(np.arange(*turn, 1.)); z = np.arange(near - reach - 1.5, near + reach + 1.5, step); c = np.stack([P['at'][0] + P['r'] * np.cos(a), P['at'][1] + P['r'] * np.sin(a)], -1)
    uv = cams[t].project(o + np.concatenate([np.repeat(c[:, None], len(z), 1), np.repeat(z[None, :, None], len(a), 0)], -1) @ A.T); I = sample(t, uv); gone = np.isnan(I)
    I = gaussian_filter1d(gaussian_filter1d(np.where(gone, 255, I), .35 / step, axis=1), 1.5, axis=0); s = -np.gradient(I, axis=1) if what.startswith('rim') else I; s = np.where(gone | (np.abs(z - near) > reach), 1e9, s); k = np.argmin(s, 1)
    ok = (np.abs(z[k] - near) < reach - .15) & ~gone[:, len(z) // 2]; return uv[np.arange(len(a)), k][ok], z[k][ok]


def plane(cams, o, A, P):
    """Middle of the belt on a pulley whose radius is known, and how far the photos lie apart."""
    by = {}
    for t, what, turn, near in P['edges']:
        if t in cams:
            p, z = trace(cams, o, A, P, t, what, turn, near)
            if len(z) > 7: by.setdefault(t, {})[what] = float(np.median(z))
    m = [np.mean(list(v.values())) for v in by.values() if len(v) == 2]; return float(np.mean(m)), float(np.ptp(m))


def fit(cams, o, A, P, belts, near=20., thick=10., without=()):
    """Axis, radii and places along the crankshaft. belts: {name: (rear edge about, width)}; near, thick: how far axis and radius may be from P, in millimetres."""
    seen = [(t, w, trace(cams, o, A, P, t, w, a, z)[0]) for t, w, a, z in P['edges'] if t in cams and t not in without]; seen = [q for q in seen if len(q[2]) > 5]; ends = [q for q in P['ends'] if q[0] in cams and q[0] not in without]; names = list(belts)
    size = {t: cams[t].f / np.linalg.norm(cams[t].C - (o + A @ np.array([*P['at'], 325.]))) for t in {q[0] for q in seen + ends}}             # pixels in a millimetre
    first = list(P['at']) + [P['r'], P['r'], 3.5] + [v for b in belts.values() for v in b]
    def where(v, what):
        """Radius and place of an edge."""
        name, side = what.split(); lo, hi = 5 + 2 * names.index('fan'), 5 + 2 * names.index(names[0])
        if name in belts: i = 5 + 2 * names.index(name); return v[2], v[i] + (v[i + 1] if side == 'front' else 0)
        return v[3], {'behind': v[lo] - v[4], 'ahead': v[lo] + v[lo + 1] + v[4], 'between': (v[lo] + v[lo + 1] + v[hi]) / 2}[side]
    def off(v, parts=False):
        out = [engfit.beside(cams[t], o + ring(v[:2], *where(v, w)) @ A.T, p) / size[t] for t, w, p in seen]
        tips = [((cams[t].project(o + ring(v[:2], *where(v, w)) @ A.T) @ way).max() - np.dot(p, way)) / size[t] for t, w, p, way in ends]
        if parts: return {**{(t, w): float(np.median(q)) for (t, w, _), q in zip(seen, out)}, **{(t, w + ' end'): float(q) for (t, w, *_), q in zip(ends, tips)}}
        known = [(v[0] - P['at'][0]) / near, (v[1] - P['at'][1]) / near, (v[2] - P['r']) / thick, (v[3] - v[2] - .5) / 1.5, (v[4] - 3.5) / 1.5] + [(v[6 + 2 * i] - b[1]) / .3 for i, b in enumerate(belts.values())]
        return np.concatenate([q / .3 / np.sqrt(len(q) / 4) for q in out] + [np.array(tips), known])
    s = least_squares(off, first, x_scale=[3, 3, 3, 3, 1] + [1, .3] * len(belts), loss='soft_l1', f_scale=1.5); v = s.x; sd = np.sqrt(np.diag(np.linalg.pinv(s.jac.T @ s.jac)))
    return dict(axis=v[:2], belt_r=v[2], rim_r=v[3], sd=sd, middle={n: float(v[5 + 2 * i] + v[6 + 2 * i] / 2) for i, n in enumerate(names)}, miss=off(v, True))


def crank(cams, o, A, **k): return fit(cams, o, A, CRANK, {'ac': (330.7, 12.4), 'fan': (315.7, 9.8)}, **{'near': 3., **k})
def pump(cams, o, A, **k): return fit(cams, o, A, PUMP, {'fan': (320.4, 9.8)}, **k)


if __name__ == '__main__':
    rows = []
    for f in sys.argv[1:]:
        cams = load(f); Q, _ = engfit.places(cams); o, A, _, _ = engfit.fit(Q); c, p = crank(cams, o, A), pump(cams, o, A); i, ia = plane(cams, o, A, IDLER); m, ma = plane(cams, o, A, COMPRESSOR)
        print(f"{f}\n   crankshaft's pulley: axis ({c['axis'][0]:.1f}, {c['axis'][1]:.1f}), belts' radius {c['belt_r']:.1f}, rims' {c['rim_r']:.1f}, compressor's belt at {c['middle']['ac']:.2f}, fan belt at {c['middle']['fan']:.2f}")
        print(f"   water pump's pulley: axis ({p['axis'][0]:.1f}, {p['axis'][1]:.1f}), belt's radius {p['belt_r']:.1f}, rims' {p['rim_r']:.1f}, fan belt at {p['middle']['fan']:.2f}\n   idler: belt at {i:.2f}, photos {ia:.2f} apart; compressor: belt at {m:.2f}, photos {ma:.2f} apart")
        rows.append((p['middle']['fan'] - c['middle']['fan'], i - c['middle']['ac'], m - c['middle']['ac'], *p['axis'], c['rim_r'], p['rim_r'])); print('   further forward than the crankshaft: water pump %.1f, idler %.1f, compressor %.1f' % rows[-1][:3])
        if len(sys.argv) == 2:
            for n, q, P, fn in (('crankshaft', c, CRANK, crank), ('water pump', p, PUMP, pump)):
                print('  ', n, 'misses, mm:', {f'{t} {w}': round(e, 1) for (t, w), e in q['miss'].items()}, 'sd', q['sd'].round(1).tolist())
                for t in sorted({e[0] for e in P['edges'] + P['ends']}):
                    if n == 'water pump': g = fn(cams, o, A, without=(t,)); print(f"      without {t}: axis ({g['axis'][0]:.1f}, {g['axis'][1]:.1f}), rims {g['rim_r']:.1f}, belt at {g['middle']['fan']:.2f}")
    if len(rows) > 1: r = np.array(rows); print('water pump, idler, compressor further forward; pump axis x, y; radius of the crankshaft pulley and of the water pump pulley\n   mean', r.mean(0).round(1).tolist(), 'spread', r.std(0).round(1).tolist())
