"""A circle on the car (a rim, a pulley) from its edge in several photos: middle, axis and radius that fit all edges at once."""
import numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
from spot import sample
from cam import W, H

def frame(n):
    n = np.asarray(n, float) / np.linalg.norm(n); up = np.array([0, 1., 0]) - n[1] * n; up /= np.linalg.norm(up); return n, up, np.cross(up, n)      # axis, up, and forwards or backwards

def points(c, n, r, ang):
    n, u, f = frame(n); return c + r * (np.cos(ang)[:, None] * f + np.sin(ang)[:, None] * u)

def edges(cam, t, c, n, r, ang, reach, polarity=-1, least=6., smooth=1.2, step=.35, hide=None):
    """Where the edge lies beside the circle, in millimetres outwards, for each angle (NaN where there is none). polarity -1: dark outside."""
    P = points(c, n, r, ang); s = np.arange(-reach - 3, reach + 3 + 1e-9, step); nn, u, f = frame(n); rad = (P - c) / r
    Q = P[:, None] + s[None, :, None] * rad[:, None]; uv, z = cam.project(Q, depth=True); I = sample(t, uv); bad = np.isnan(I).any(1) | (z <= 0).any(1)
    I = np.where(np.isnan(I), 0, I); px = np.linalg.norm(uv[:, -1] - uv[:, 0], axis=1) / (s[-1] - s[0]); I = gaussian_filter1d(I, smooth, axis=1)
    g = polarity * np.gradient(I, step, axis=1); inside = np.abs(s) <= reach; g = np.where(inside[None], g, -1e9); k = np.argmax(g, 1); k = np.clip(k, 1, len(s) - 2); i = np.arange(len(ang)); a, b, d = g[i, k - 1], g[i, k], g[i, k + 1]
    off = s[k] + step * np.clip(.5 * (a - d) / np.where(np.abs(a - 2 * b + d) < 1e-9, 1e-9, a - 2 * b + d), -1, 1); ok = ~bad & (b * 1 > least) & (np.abs(off) < reach * .97)
    if hide is not None: ok &= ~hide(cam, P, rad, nn)
    return np.where(ok, off, np.nan), px, P + np.where(ok, off, 0)[:, None] * rad

def fit(cams, photos, c, n, r, reaches=(25, 12, 6, 4, 3), polarity=-1, least=6., arcs=None, count=240, free_r=True, hide=None, loose=1.0, verbose=False, sigma=.4, tilt=.3):
    """arcs: {photo: [(from, to), ...]} degrees that show the edge."""
    photos = [t for t in photos if t in cams]
    c, n = np.array(c, float), np.array(n, float) / np.linalg.norm(n); ang = np.linspace(0, 2 * np.pi, count, endpoint=False); deg = np.degrees(ang)
    n0 = n.copy()
    for reach in reaches:
        obs = []
        for t in photos:
            off, px, P = edges(cams[t], t, c, n, r, ang, reach, polarity, least, hide=hide); ok = np.isfinite(off)
            if arcs and t in arcs: ok &= np.any([(deg >= a) & (deg <= b) if a <= b else (deg >= a) | (deg <= b) for a, b in arcs[t]], axis=0)
            if ok.sum() < 8: continue
            obs.append((t, cams[t].project(P[ok]), px[ok], ang[ok]))
        if not obs: return None
        nn, u, f = frame(n)
        def off_all(v, split=False):
            m = nn + v[3] * u + v[4] * f; m = m / np.linalg.norm(m); C, R = c + v[:3], r + (v[5] if free_r else 0); out = []
            for t, uv, px, a in obs:                       # distance of each edge point from the circle's plane trace: line of sight meets the plane
                w = cams[t].ray(uv); o = cams[t].origin(uv); s = ((C - o) @ m) / (w @ m); X = o + s[:, None] * w; d = np.linalg.norm(X - C, axis=1) - R
                out.append(d * np.minimum(px, 3) / 2 / sigma)
            return out if split else np.concatenate(out)
        lean = lambda v: (lambda m: [(m - n0) @ u / tilt, (m - n0) @ f / tilt])((nn + v[3] * u + v[4] * f) / np.linalg.norm(nn + v[3] * u + v[4] * f))
        sol = least_squares(lambda v: np.concatenate([off_all(v), lean(v)]), np.zeros(6), x_scale=[1, 1, 1, .01, .01, 1], loss='soft_l1', f_scale=1.5)
        v = sol.x; m = nn + v[3] * u + v[4] * f; c, n, r = c + v[:3], m / np.linalg.norm(m), r + (v[5] if free_r else 0)
        if verbose: print(f'   reach {reach}: middle {c.round(1)} axis {n.round(4)} r {r:.1f}', {o[0]: len(o[1]) for o in obs})
    J = sol.jac[:-2]; res = off_all(v, True); s2 = np.median(np.abs(np.concatenate(res))) * 1.48; cov = np.linalg.pinv(J.T @ J) * max(s2, .5) ** 2
    miss = {o[0]: (float(np.median(np.abs(q)) * sigma * 2 / np.median(np.minimum(o[2], 3))), float(np.median(q) * sigma * 2 / np.median(np.minimum(o[2], 3))), len(q)) for o, q in zip(obs, res)}
    return dict(c=c, n=n, r=r, sd=np.sqrt(np.diag(cov)), miss=miss, obs=obs)

def tyre_hides(cam, P, rad, n, bulge=19., at=236., wide=40., lip=182.):
    """Whether the tyre's side stands between this place on the rim's edge and the camera."""
    w = cam.C - P; w = w / np.linalg.norm(w, axis=1, keepdims=True); up = w @ n; out = np.einsum('ij,ij->i', w, rad); hidden = np.zeros(len(P), bool)
    for q in np.arange(8, 90, 6.): h = np.where(out > 1e-3, q / np.maximum(out, 1e-3) * up, 1e9); hidden |= h < bulge * np.exp(-((lip + q - at) / wide) ** 2) + 3
    return hidden
