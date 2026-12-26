"""The engine against the bolts on the inner wings, with the published cameras and with mine, from the same picks."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools"))
from places import RESULTS
import json, numpy as np
sys.dont_write_bytecode = True
from cam import ROOT, load, meet, to_raw
sys.path.insert(0, str(ROOT / 'models'))
import cv2, frame, engfit, bodyframe
K = np.array([[2176.3, 0, 1600], [0, 2172.2, 747], [0, 0, 1]]); D = np.array([.0535, -.0583, .0009, .0045])
class Old:
    """A published camera (first solution), in raw pixels of the 4000 pixel photo, millimetres of the car's frame."""
    def __init__(self, w2c, under=None):
        C = -w2c[:3, :3].T @ w2c[:3, 3]; e = np.eye(3); a = frame.scan_to_car(np.vstack([C, C + w2c[:3, :3]])); self.C = a[0] * 1000; R = a[1:] - a[0]; self.R = R / np.linalg.norm(R, axis=1, keepdims=True); self.f, self.c = 2176.3 * 1.25, np.array([2000., 933.75])
    def project(self, X, depth=False):
        c = (np.asarray(X, float) - self.C) @ self.R.T; z = c[..., 2]; s = np.where(np.abs(z) < 1e-9, 1e-9, z); x, y = c[..., 0] / s, c[..., 1] / s; r2 = np.minimum(x * x + y * y, .8); k1, k2, p1, p2 = D; d = 1 + r2 * (k1 + r2 * k2)
        uv = np.stack([(K[0, 0] * (x * d + 2 * p1 * x * y + p2 * (r2 + 2 * x * x)) + K[0, 2]) * 1.25, (K[1, 1] * (y * d + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y) + K[1, 2]) * 1.25], -1); return (uv, z) if depth else uv
    def ray(self, uv):
        uv = np.asarray(uv, float); q = cv2.undistortPoints((uv.reshape(-1, 1, 2) / 1.25), K, D)[:, 0].reshape(*uv.shape[:-1], 2); w = np.concatenate([q, np.ones((*uv.shape[:-1], 1))], -1) @ self.R; return w / np.linalg.norm(w, axis=-1, keepdims=True)
    def origin(self, uv): return np.broadcast_to(self.C, np.asarray(uv).shape[:-1] + (3,))
def old():
    z = np.load(RESULTS / 'photos-scene.npz'); return {n[9:15]: Old(m) for n, m in zip(z['names'], z['w2c'])}
def wings(cams):
    """Frame of the inner wings alone: middle plane and sideways level from the six pairs of bolts; fore and aft along the bolts' rows."""
    pt = bodyframe.points(cams); pr = {k: v for k, v in bodyframe.pairs(pt).items() if k.startswith('bolt')}; L = np.array([pr[f'bolt{i}'][0] for i in range(1, 7)]); R = np.array([pr[f'bolt{i}'][1] for i in range(1, 7)]); x = (L - R).mean(0); x /= np.linalg.norm(x); m = (L + R) / 2; ln = np.linalg.svd(m - m.mean(0))[2][0]; ln *= np.sign(ln[2]); z = ln - (ln @ x) * x; z /= np.linalg.norm(z); return np.array([x, np.cross(z, x), z]), m.mean(0), m, np.linalg.norm(L - R, axis=1).mean(), pr
def report(name, cams, skips=((), ('pulley',))):
    W, c, m, wide, pr = wings(cams); print(name, '| bolts apart', round(wide, 1), 'left minus right up', np.round([(pr[f'bolt{i}'][0] - pr[f'bolt{i}'][1])[1] for i in range(1, 7)], 1), 'middle x', np.round(m[:, 0], 1))
    for sk in skips:
        P, ms = engfit.places(cams, skip=sk); o, A, aw, fr = engfit.fit(P); s = engfit.stance(o, A); O = W @ (o - c); AA = W @ A; t = engfit.stance(O, AA)
        print('   without pulley' if sk else '   with pulley   ', 'in its own frame: x %.1f y %.1f z %.1f turn %.2f pitch %.2f lean %.2f' % tuple(s[q] for q in ('x', 'y', 'z', 'turn', 'pitch', 'lean')), '| against the wing bolts: sideways %.1f, below them %.1f, turn %.2f, lean %.2f, pitch against their row %.2f' % (O[0], -O[1], t['turn'], t['lean'], t['pitch']), '| pulley gap', None if sk else np.round(aw['pulley'], 1)[:2])
if __name__ == '__main__':
    wrong = ('161819', '161823', '161520', '161522', '162510', '162512', '162552')          # far from where they were taken
    report('cameras of model/', {t: c for t, c in old().items() if t not in wrong})
    for f in sys.argv[1:]: report(f, load(f))
