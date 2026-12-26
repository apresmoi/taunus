"""My cameras as models/cameras.json wants them: for the flat upright copies that models/photos.py makes, which know one lens for all photos.
Writes cameras-dropin.json and says how far spots on the car miss with the present cameras and with these."""
from pathlib import Path
import json, sys, numpy as np, cv2
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "models"))
from scipy.optimize import least_squares
from cam import load, orientation
from modelframe import to_model
import photos as PH
from links import grp
K = np.array([[2176.3, 0, 1600], [0, 2172.2, 747], [0, 0, 1]]) * [[1.25], [1.25], [1]]; D = np.array([.0535, -.0583, .0009, .0045]); W, H, FOC = 3131, 1464, 2174.3
ZOOM = {'162552', '162556', '162559', '162602'}
def upright_axes(R, o): return {1: (R[0], -R[1]), 3: (-R[0], R[1]), 6: (-R[1], -R[0]), 8: (R[1], R[0])}[o]
def flat_norm(t, uv, foc):
    """Flat sideways and upwards slopes of raw pixels, upright: what Photo.ray assumes."""
    if t in ZOOM: n = (uv - [2000, 934]) / (foc * 4000 / W)
    else: n = cv2.undistortPoints(uv.reshape(-1, 1, 2).astype(float), K, D)[:, 0]
    x, y = n.T; return np.stack({1: (x, -y), 3: (-x, y), 6: (-y, -x), 8: (y, x)}[orientation(t)], 1)
def main(file):
    cams = load(file); M, o, _ = to_model(cams); z = np.load(file); T = [str(t) for t in z['names']]; X = (z['X'] - o) @ M.T / 1000; out = {}; N = np.zeros((len(z['o_uv']), 2)); F = {}
    for i, t in enumerate(T):
        q = np.nonzero(z['o_photo'] == i)[0]; c = cams[t]; foc = c.f * W / 4000 if t in ZOOM else FOC; F[t] = foc; n = flat_norm(t, z['o_uv'][q], foc); N[q] = n; R = c.R @ M.T; r, u = upright_axes(R, orientation(t)); b = np.cross(r, u); A0 = np.stack([r, u, b], 1); C0 = M @ (c.C - o) / 1000; P = X[z['o_point'][q]]
        def cam(v): w = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); a, _, d = np.linalg.svd(A0 @ (np.eye(3) + w)); return a @ d, C0 + v[3:]
        def off(v): A, C = cam(v); L = (P - C) @ A; s = np.maximum(-L[:, 2], 1e-3); return np.concatenate([((L[:, :2] / s[:, None] - n) * foc).ravel(), v[3:] / .02])
        s = least_squares(off, np.zeros(6), x_scale=[.001] * 3 + [.003] * 3, loss='soft_l1', f_scale=1.5, max_nfev=80); A, C = cam(s.x); wh = (W, H) if orientation(t) in (1, 3) else (H, W); out[t] = dict(position=C.round(5).tolist(), rotation=A.round(6).tolist(), width=wh[0], height=wh[1], focal=round(foc, 1))
    json.dump({'about': 'Proposal for models/cameras.json. Position in metres and rotation (columns: right, up, back) in the car frame of cars/1983-gt-coupe/models/FORMAT.md, for the flat upright copies of models/photos.py.', 'cameras': out}, open('cameras-dropin.json', 'w'), indent=0)
    # fair test: every set places the spots itself, then each photo's miss, in pixels of the 3131 wide flat copy
    now = {t: PH.Photo(t) for t in T if t in PH.TIMES}; sets = {'present': {t: (p.rotation, p.position) for t, p in now.items()}, 'proposal': {t: (np.array(c['rotation']), np.array(c['position'])) for t, c in out.items()}}
    rng = np.random.default_rng(0); cnt = np.bincount(z['o_point'], minlength=len(X)); have = np.isin(np.array(T)[z['o_photo']], list(now)); pick = np.zeros(len(X), bool); pick[rng.permutation(np.nonzero(cnt >= 3)[0])[:30000]] = True
    k = np.nonzero(pick[z['o_point']] & have)[0]; k = k[np.argsort(z['o_point'][k], kind='stable')]; ph, pt = z['o_photo'][k], z['o_point'][k]; u, g, c = np.unique(pt, return_inverse=True, return_counts=True); good = c[g] >= 3; ph, g, k = ph[good], g[good], k[good]; res = {}
    for nm, S in sets.items():
        A = np.array([S.get(t, (np.eye(3), np.zeros(3)))[0] for t in T])[ph]; C = np.array([S.get(t, (np.eye(3), np.zeros(3)))[1] for t in T])[ph]; w = np.einsum('nij,nj->ni', A, np.c_[N[k], -np.ones(len(k))]); w /= np.linalg.norm(w, axis=1, keepdims=True); wt = np.ones(len(k)); f = np.array([F[t] for t in T])[ph]
        for _ in range(8):
            Q = (np.eye(3) - w[:, :, None] * w[:, None]) * wt[:, None, None]; a = np.zeros((g.max() + 1, 3, 3)); b = np.zeros((g.max() + 1, 3)); np.add.at(a, g, Q); np.add.at(b, g, np.einsum('nij,nj->ni', Q, C)); a += 1e-9 * np.eye(3); Y = np.linalg.solve(a, b[:, :, None])[:, :, 0]; L = np.einsum('nji,nj->ni', A, Y[g] - C); s = np.where(L[:, 2] < -1e-3, -L[:, 2], np.nan); e = np.linalg.norm(L[:, :2] / s[:, None] - N[k], axis=1) * f; e = np.where(np.isfinite(e), e, 1e4); wt = 1 / np.maximum(np.linalg.norm(Y[g] - C, axis=1), .05) ** 2 / (1 + (e / 3) ** 2)
        res[nm] = e
    G = np.array([grp(t) for t in T])[ph]; print('miss in px of the flat copy: median / nine in ten under'); 
    for a in ['eng1', 'eng2', 'out', 'frontlow', 'undF', 'rearlow', 'undR']:
        q = G == a; print(f'   {a:9}', '  '.join(f'{nm} {np.median(e[q]):.1f} / {np.percentile(e[q], 90):.0f}' for nm, e in res.items()), q.sum())
    print('   all      ', '  '.join(f'{nm} {np.median(e):.1f} / {np.percentile(e, 90):.0f}' for nm, e in res.items())); per = {t: tuple(round(float(np.median(e[ph == i])), 1) for e in res.values()) for i, t in enumerate(T) if (ph == i).sum() > 15}
    print('photos where the present camera misses by more than 5 px:', {t: v for t, v in per.items() if v[0] > 5}); print('photos where the proposal is worse:', {t: v for t, v in per.items() if v[1] > v[0] + .3})
    print('162510', out['162510'], '162512', out['162512']['position']); print('no present camera, now solved:', [t for t in T if t not in now], '| moved by more than 100 mm:', {t: round(float(np.linalg.norm(np.array(out[t]['position']) - now[t].position)) * 1000) for t in now if np.linalg.norm(np.array(out[t]['position']) - now[t].position) > .1})
if __name__ == '__main__': main(sys.argv[1])
