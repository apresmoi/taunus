"""Turns a solution (metres or millimetres) into a better provisional car frame: middle plane from the wing bolts and the wheels, level from the wheels."""
import numpy as np, json, sys
from cam import load, meet, to_raw
from pick import place
src, dst, k = sys.argv[1], sys.argv[2], float(sys.argv[3])
z = dict(np.load(src)); z['C'] = z['C'] * k; z['X'] = z['X'] * k
if 'slide' in z: z['slide'] = z['slide'] * k
np.savez('sfm/_t.npz', **z); cams = load('sfm/_t.npz')
pk = json.load(open('picks.json')); R = {n: place(cams, p)[0] for n, p in pk.items() if n.startswith('bolt') and n.endswith('-R')}
L = {}
for n, d in {'bolt3-L': {'151019': (3190, 690), '151125': (1460, 490)}, 'bolt4-L': {'151019': (3290, 903), '151125': (1515, 1040)}, 'bolt5-L': {'151019': (3415, 1161), '151125': (1605, 1750)}, 'bolt6-L': {'151019': (3555, 1463), '151125': (1705, 2740)}}.items():
    L[n] = meet(cams, {t: to_raw(t, uv) for t, uv in d.items()})[0]
wh = {}
src_w = json.load(open('wheel_picks.json'))
for n, d in src_w.items():
    if len([t for t in d if t in cams]) > 1: wh[n] = meet(cams, {t: to_raw(t, uv) for t, uv in d.items() if t in cams})[0]
A = [R[f'bolt{i}-R'] for i in (3, 4, 5, 6)] + [L[f'bolt{i}-L'] for i in (3, 4, 5, 6)]; zb, yb = (1257, 1396, 1536, 1676), (820, 806, 792, 779)
B = [(-621, y, q) for y, q in zip(yb, zb)] + [(621, y, q) for y, q in zip(yb, zb)]; w = [1.] * 8
for n, X in (('rR', (-805, 280, -1289)), ('fL', (790, 280, 1289)), ('rL', (805, 280, -1289))):
    if n in wh: A.append(wh[n]); B.append(X); w.append(.3)
A, B, w = map(np.array, (A, B, w)); W = w / w.sum(); ca, cb = W @ A, W @ B; u, d, vt = np.linalg.svd(((B - cb) * W[:, None]).T @ (A - ca)); s = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]); Q = u @ s @ vt
g = (d * np.diag(s)).sum() / (W[:, None] * (A - ca) ** 2).sum() if '--scale' in sys.argv else 1.; T = cb - g * Q @ ca
print('scale', g, 'left over', np.round(g * A @ Q.T + T - B, 1).tolist())
z['C'] = g * z['C'] @ Q.T + T; z['X'] = g * z['X'] @ Q.T + T; z['R'] = z['R'] @ Q.T
if 'slide' in z: z['slide'] = g * z['slide'] @ Q.T
np.savez(dst, **z)
