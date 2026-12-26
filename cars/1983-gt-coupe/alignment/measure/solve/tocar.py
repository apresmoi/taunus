"""Puts a solution roughly into the car's frame, millimetres, with the help of the first solution's cameras. Only a start:
the frame that counts comes from the car's own pairs of equal features."""
import sys, numpy as np
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[5] / "tools"))
from places import RESULTS
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "models"))
import os; os.environ['PYTHONDONTWRITEBYTECODE'] = '1'; sys.dont_write_bytecode = True
import frame
z = np.load(sys.argv[1])
o = np.load(RESULTS / "photos-scene.npz")
old = {n[9:15]: frame.scan_to_car((-m[:3, :3].T @ m[:3, 3])[None])[0] * 1000 for n, m in zip(o['names'], o['w2c'])}
nm = [str(t) for t in z['names']]; bad = {'162552', '162510', '162512', '161520', '161522', '161819', '161823'}
c = [k for k, t in enumerate(nm) if t in old and t not in bad]
A = z['C'][c]; B = np.array([old[nm[k]] for k in c]); w = np.ones(len(c))
for _ in range(30):
    W = w / w.sum(); ca, cb = W @ A, W @ B
    u, d, vt = np.linalg.svd(((B - cb) * W[:, None]).T @ (A - ca)); s = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]); R = u @ s @ vt
    k = (d * np.diag(s)).sum() / (W[:, None] * (A - ca) ** 2).sum(); T = cb - k * R @ ca
    m = np.linalg.norm(k * A @ R.T + T - B, axis=1); w = 1 / (1 + (m / 10) ** 2)
print('scale', k, 'median miss', np.median(m))
out = {q: z[q] for q in z.files}
out['C'] = k * z['C'] @ R.T + T; out['R'] = z['R'] @ R.T
if 'X' in out: out['X'] = k * z['X'] @ R.T + T
np.savez(sys.argv[2], **out)
