"""From my solutions into the frame of the 3D models: middle plane from the pairs, height and fore-and-aft level from the bolts on the inner wings,
which models/body/measurements.py has from the scan (GUTTER), length from lamps, cowl and windscreen. Then the engine in that frame."""
import sys, json, numpy as np
sys.dont_write_bytecode = True
from cam import load
import bodyframe, engfit
from endheights import body
from bodylevel import MODEL
GUT = [(.80, .872), (.9, .857), (1.0, .839), (1.1, .828), (1.2, .819), (1.3, .812), (1.4, .805), (1.5, .797), (1.6, .786), (1.7, .776), (1.85, .762)]
def to_model(cams):
    """Rotation (rows) and origin so that model = (X - o) @ M.T, millimetres."""
    M, o = body(cams); pt = bodyframe.points(cams); pr = bodyframe.pairs(pt); T = lambda X: (np.atleast_2d(X) - o) @ M.T; mid = {k: (T(a)[0] + T(b)[0]) / 2 for k, (a, b) in pr.items()}
    B = np.array([mid[f'bolt{i}'] for i in range(1, 7)]); gz, gy = np.array(GUT).T * 1000
    F = [k for k in ('headlamp in top', 'headlamp in low', 'lamp in top', 'screen low', 'gap front') if k in mid]; dz = 0.
    for _ in range(20):
        want = np.interp(B[:, 2] + dz, gz, gy); a = np.polyfit(B[:, 2], B[:, 1], 1)[0]; b = np.polyfit(B[:, 2], want, 1)[0]; t = np.arctan(b) - np.arctan(a); c, s = np.cos(t), np.sin(t); R = np.array([[1, 0, 0], [0, c, s], [0, -s, c]]); Q = B @ R.T; dy = float(np.mean(want - Q[:, 1])); dz = float(np.median([MODEL[k][1] - (R @ mid[k])[2] for k in F]))
    M2 = R @ M; return M2, o - np.array([0, dy, dz]) @ M2, dict(turn=float(np.degrees(t)), dy=dy, dz=dz, left=(want - Q[:, 1] - dy).round(1).tolist())
if __name__ == '__main__':
    out = []
    for f in sys.argv[1:]:
        cams = load(f); M, o, info = to_model(cams); T = lambda X: (np.atleast_2d(X) - o) @ M.T
        for sk in ((), ('pulley',)):
            P, ms = engfit.places(cams, skip=sk); q, A, _, _ = engfit.fit(P); O = T(q)[0]; s = engfit.stance(O, M @ A); out.append([s[k] for k in ('x', 'y', 'z', 'turn', 'pitch', 'lean')]); print(f, 'no pulley' if sk else 'pulley', np.round(out[-1], 2).tolist(), {k: (round(v, 2) if not isinstance(v, list) else v) for k, v in info.items()} if not sk else '')
    a = np.array(out); print('mean', a.mean(0).round(2).tolist(), 'spread', a.std(0).round(2).tolist())
