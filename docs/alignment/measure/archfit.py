"""Edge of a wheel arch straight above the wheel: each photo gives a line in the picture (two picks); the place (x, y) at the wheel's z whose
picture lies on all lines."""
import json, numpy as np
from scipy.optimize import least_squares
from cam import HERE, to_raw
LINES = json.loads((HERE / 'picks/arches.json').read_text())          # traced by hand, upright pixels
def solve(cams, L, z, guess, use=None):
    ts = [t for t in L if t in cams and (use is None or t in use)]
    def off(v):
        r = []
        for t in ts:
            q = to_raw(t, L[t]); p = cams[t].project(np.array([v[0], v[1], z])); best = None
            for i in range(len(q) - 1):                    # nearest piece of the traced edge, its end pieces going on
                a, b = q[i], q[i + 1]; l = np.linalg.norm(b - a); d = (b - a) / l; s = (p - a) @ d; lo = -1e9 if i == 0 else 0; hi = 1e9 if i == len(q) - 2 else l; k = np.clip(s, lo, hi); e = np.linalg.norm(p - a - k * d)
                if best is None or e < best[0]: best = (e, (p - a) @ [-d[1], d[0]])
            r.append(best[1])
        return np.array(r)
    s = least_squares(off, guess, loss='soft_l1', f_scale=2); J = s.jac; return s.x, dict(zip(ts, off(s.x).round(1))), np.sqrt(np.diag(np.linalg.pinv(J.T @ J)))
