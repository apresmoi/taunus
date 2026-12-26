"""The round edge of the fan shroud, from above: middle and radius of the ring, against the axis of the water pump that carries the fan. And the exhaust tip."""
import sys, numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
from spot import sample
from circle import fit
def across(cam, t, X, toward, reach, sign, least=5.):
    """For points X of a space curve: how many pixels beside its picture the edge lies, along the picture of the direction `toward`."""
    p = cam.project(X); q = cam.project(X + toward); d = np.gradient(p, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); n *= np.sign(((q - p) * n).sum(1))[:, None]
    s = np.arange(-reach - 4, reach + 4.01, .5); I = sample(t, p[:, None] + s[None, :, None] * n[:, None]); bad = np.isnan(I).any(1); I = gaussian_filter1d(np.nan_to_num(I), 2.0, axis=1); g = sign * np.gradient(I, .5, axis=1); g[:, np.abs(s) > reach] = -1e9; k = np.argmax(g, 1); ok = ~bad & (g[np.arange(len(k)), k] > least) & (np.abs(s[k]) < reach * .95); return p + s[k][:, None] * n, ok
def ring(cams, photos, c=(-3, 522, 1632), r=236., arc=(48, 132), reaches=(40, 25, 14, 8), tilt=0.):
    v = np.array([*c, r, 0., 0.], float); a = np.radians(np.arange(*arc, 1.5))
    def curve(v, a): z = v[2] + v[4] * (v[3] * np.cos(a)) + v[5] * (v[3] * np.sin(a)); return np.stack([v[0] + v[3] * np.cos(a), v[1] + v[3] * np.sin(a), z], 1)
    for reach in reaches:
        obs = []
        for t in photos:
            if t not in cams: continue
            uv, ok = across(cams[t], t, curve(v, a), np.array([0, 0, 5.]), reach, +1)
            if ok.sum() > 6: obs.append((t, uv, ok))
        if len(obs) < 2: return None
        def off(v):
            X = curve(v, a); out = []
            for t, uv, ok in obs:
                p = cams[t].project(X); d = np.gradient(p, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); out.append((((p - uv) * n).sum(1))[ok] / 2.)
            return np.concatenate(out + [[(v[3] - r) / 8., v[4] / .05, v[5] / .03]])
        s = least_squares(off, v, x_scale=[3, 3, 3, 3, .01, .01], loss='soft_l1', f_scale=1.5); v = s.x
    J = s.jac; sd = np.sqrt(np.diag(np.linalg.pinv(J.T @ J))) * 2.5; return v, sd, {t: int(ok.sum()) for t, uv, ok in obs}, float(np.median(np.abs(s.fun[:-3]))) * 2
def tip(cams, photos=('162514', '162516', '162518', '161505', '161507'), c=(510, 361, -2245), r=43., pol=1):
    return fit(cams, list(photos), c, (.0, .05, -1), r, reaches=(12, 8, 5, 3), polarity=pol, least=5, tilt=.3)
