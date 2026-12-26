"""The body's own frame from its pairs of equal features: middle plane and sideways level from the pairs, fore-and-aft level from the wheels' centres
(as the 3D model has it), origin on the middle plane, midway between the axles, at the height where the wheels' centres stand 280 mm up."""
import json, numpy as np
from cam import HERE, load, meet, to_raw
SIG = {'bolt': 1.0, 'headlamp': 2.5, 'lamp': 3.0, 'boot': 4.0, 'lock': 4.0, 'gap': 4.0, 'screen': 4.0, 'drip': 4.0, 'dimple': 1.5, 'rib': 1.5}
def picks():
    return json.loads((HERE / 'picks/pairs.json').read_text())
def points(cams, P=None, least=2):
    out = {}
    for n, d in (P or picks()).items():
        q = {t: to_raw(t, uv) for t, uv in d.items() if t in cams}
        if len(q) >= least: X, m, s = meet(cams, q); out[n] = (X, m, s)
    return out
def pairs(pt):
    return {n[:-2]: (pt[n][0], pt[n[:-2] + '-R'][0]) for n in pt if n.endswith('-L') and n[:-2] + '-R' in pt}
def sigma(n): return next(v for k, v in SIG.items() if n.startswith(k))
def plane(pr, use=None, robust=True):
    """Mirror plane n.x = d that best carries the left points onto the right ones."""
    names = [n for n in pr if use is None or n in use]; L = np.array([pr[n][0] for n in names]); R = np.array([pr[n][1] for n in names]); w = np.array([1 / sigma(n) for n in names])
    from scipy.optimize import least_squares
    def off(v):
        n = np.array([1, v[0], v[1]]); n /= np.linalg.norm(n); m = L - 2 * ((L @ n) - v[2])[:, None] * n; return m - R
    f = lambda v: (off(v) * w[:, None]).ravel()
    s = least_squares(f, [0, 0, 0], x_scale=[.01, .01, 1], loss='soft_l1' if robust else 'linear', f_scale=1.5); n = np.array([1, s.x[0], s.x[1]]); n /= np.linalg.norm(n); J = s.jac; cov = np.linalg.pinv(J.T @ J)
    return n, s.x[2], dict(zip(names, off(s.x))), np.sqrt(np.diag(cov))
def basis(n, d, wheels):
    """wheels: centres fL fR rL rR. Rotation (rows: car's x, y, z) and origin."""
    f, r = (wheels['fL'] + wheels['fR']) / 2, (wheels['rL'] + wheels['rR']) / 2; z = f - r; z = z - (z @ n) * n; z /= np.linalg.norm(z); y = np.cross(z, n); M = np.array([n, y, z]); c = (f + r) / 2; c = c - ((c @ n) - d) * n; o = c - 280 * y
    return M, o
if __name__ == '__main__':
    import sys
    for f in sys.argv[1:]:
        cams = load(f); pt = points(cams); pr = {k: v for k, v in pairs(pt).items() if k not in ('lock', 'gap rear', 'drip end', 'fbumper seam')}; n, d, left, sd = plane(pr); print(f, 'normal', n.round(4), 'd', round(d, 1), 'sd deg', np.degrees(sd[:2]).round(3), 'mm', sd[2].round(1))
        for k, v in sorted(left.items(), key=lambda q: -pr[q[0]][0][2]): m = (pr[k][0] + pr[k][1]) / 2; print(f'   {k:18} z {m[2]:7.0f} y {m[1]:6.0f}  middle off plane {(m @ n - d):6.1f}   left higher by {-v[1]:6.1f}   left further forward by {-v[2]:6.1f}   width {np.linalg.norm(pr[k][0]-pr[k][1]):7.1f}')
