"""Wheel centre straight up to the arch's edge, wheel by wheel. All four rims are the same size, so the rim in each photo tells where that photo was
taken from; the cameras may correct themselves for it. So a local error of the big solution (left rear: 2.5 % in scale) does not get into the gap."""
import sys, numpy as np
from scipy.optimize import least_squares
from cam import Cam, load, to_raw
from circle import edges, points, frame, tyre_hides
import rims
from archfit import LINES
R0 = 180.6
def moved(c, v):
    w = np.asarray(v[:3]) ; k = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]); d = Cam(c.R @ (np.eye(3) + k), c.C + v[3:6], c.f, c.c, c.lens, c.main, c.focus, c.spin, c.slide); u, _, vt = np.linalg.svd(d.R); d.R = u @ vt; return d
soft = lambda r: np.sign(r) * np.sqrt(2 * 2.25 * (np.sqrt(1 + r * r / 2.25) - 1))       # outliers count less; the priors stay strict
def line_off(cam, L, P):
    p = cam.project(P); best = None
    for i in range(len(L) - 1):
        a, b = L[i], L[i + 1]; l = np.linalg.norm(b - a); d = (b - a) / l; s = (p - a) @ d; k = np.clip(s, -1e9 if i == 0 else 0, 1e9 if i == len(L) - 2 else l); e = np.linalg.norm(p - a - k * d)
        if best is None or e < best[0]: best = (e, (p - a) @ [-d[1], d[0]])
    return best[1]
def solve(cams, w, up, skip=(), turn=.0015, shift=20., radius=R0, below=False):
    """up: the body's upward direction in the solution. Gap in millimetres (for a rim of 180.6), lip's place beside the rim's outer edge."""
    nm = {'fL': 'front-L', 'fR': 'front-R', 'rL': 'rear-L', 'rR': 'rear-R'}[w]; L = {t: to_raw(t, v) for t, v in LINES[nm].items() if t in cams and t not in skip}
    c0, a0, ph = rims.OUT[w]; ph = [t for t in dict.fromkeys(ph + list(L)) if t in cams and t not in skip and t not in ('161426', '161515')]; o = rims.outer(cams, w, True)
    if o is None or len(L) < 2: return None
    B = None
    if below:
        i = rims.inner_tries(cams, w, o['n'], o['c'] - rims.WIDE * o['n'], .02 if w[0] == 'r' else .004)
        if i is not None: B = i['c'] + rims.WIDE * i['n']
    if B is not None and np.linalg.norm(B - o['c']) < 25: o['c'] = B.copy()
    ang = np.linspace(0, 2 * np.pi, 180, endpoint=False); cc, nn = o['c'].copy(), o['n'].copy(); cam = {t: cams[t] for t in set(ph) | set(L)}; names = sorted(cam); s = np.sign(a0[0]); V = np.zeros((len(names), 6)); C, N = cc, nn; lip = np.array([s * 40., 350.])
    for reach in (12, 8, 5, 4, 3):
        obs = []
        for t in ph:
            now = moved(cams[t], V[names.index(t)]); off, px, P = edges(now, t, C, N, radius, ang, reach, hide=tyre_hides); ok = np.isfinite(off)
            if ok.sum() > 12: obs.append((t, now.project(P[ok]), px[ok]))
        n0, u0, f0 = frame(N)
        def unpack(v):
            m = n0 + v[3] * u0 + v[4] * f0; return C + v[:3], m / np.linalg.norm(m), v[5:7], v[7:].reshape(-1, 6)
        def off(v):
            c, m, l, q = unpack(v); r = []; new = {t: moved(cams[t], q[k]) for k, t in enumerate(names)}
            for t, uv, px in obs:
                k = new[t]; y = k.ray(uv); g = k.origin(uv); z = ((c - g) @ m) / (y @ m); X = g + z[:, None] * y; r.append(soft((np.linalg.norm(X - c, axis=1) - radius) * np.minimum(px, 3) / 2 / .5) / np.sqrt(len(uv) / 40))
            top = c + l[0] * np.array([1., 0, 0]) * 1 + l[1] * up; r += [np.array([line_off(new[t], L[t], top) / 1.5]) * 3 for t in L]
            r += [(q[:, :3] / turn).ravel(), (q[:, 3:] / shift).ravel(), (m - o['n']) / .01] + ([(c - B) / 4.] if B is not None else []); return np.concatenate(r)
        z = least_squares(off, np.concatenate([np.zeros(5), lip, V.ravel()]), x_scale=np.concatenate([[1, 1, 1, .005, .005, 3, 3], np.tile([.001] * 3 + [2] * 3, len(names))]), max_nfev=60); C, N, lip, V = unpack(z.x)
    J = z.jac; cov = np.linalg.pinv(J.T @ J); return dict(gap=float(lip[1]), out=float(lip[0]), sd=float(np.sqrt(cov[6, 6])), centre=C, axis=N, move={t: (np.degrees(np.linalg.norm(V[k, :3])).round(2), np.linalg.norm(V[k, 3:]).round(1)) for k, t in enumerate(names)}, lines={t: round(float(line_off(moved(cams[t], V[names.index(t)]), L[t], C + lip[0] * np.array([1., 0, 0]) + lip[1] * up)), 1) for t in L})
if __name__ == '__main__':
    import bodyframe
    for f in sys.argv[1:]:
        cams = load(f); print(f)
        for w in ('fL', 'fR', 'rL', 'rR'):
            r = solve(cams, w, np.array([0, 1., 0]))
            if r: print('  ', w, 'gap', round(r['gap'], 1), 'sd', round(r['sd'], 1), 'lip further out by', round(abs(r['out']), 1), 'cameras moved (deg, mm)', r['move'], 'lines px', r['lines'])
            if r:
                for t in r['lines']:
                    q = solve(cams, w, np.array([0, 1., 0]), skip=(t,)); print('        without', t, None if q is None else (round(q['gap'], 1), round(abs(q['out']), 1)))
