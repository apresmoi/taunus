"""Matches again, now that the cameras are known: a feature may only match one that lies on its line of sight, so far weaker matches count.

guided.py <cams.npz> <pairs.json> <out.npz>   runs on the graphics chip, in small pieces of memory
"""
import json, sys, time
import numpy as np, torch
dev = 'mps'
z = np.load(sys.argv[1]); at = {str(t): k for k, t in enumerate(z['names'])}
pairs = json.load(open(sys.argv[2]))
R, C, f, c, lens, main = z['R'], z['C'], z['f'], z['c'], z['lens'], z['main'].astype(float)
from lensmodel import flat as unbend, upgrade
lens = upgrade(lens); focus = z['focus'] if 'focus' in z.files else np.zeros(len(f))
def flat(t, uv):
    k = at[t]; a, b = unbend(lens, focus[k], main[k], (uv[:, 0] - c[k, 0]) / f[k], (uv[:, 1] - c[k, 1]) / (f[k] * lens[7]))
    return np.stack([a, b, np.ones_like(a)], 1)
cache = {}
def get(t):
    if t not in cache:
        while len(cache) >= 8: cache.pop(next(iter(cache)))
        q = np.load(f'feat/{t}.npz'); d = torch.from_numpy(q['d'].astype(np.float32)).to(dev); d = (d / d.norm(dim=1, keepdim=True)).half()
        s = np.sqrt(np.abs(q['k'][:, 2] * q['k'][:, 5] - q['k'][:, 3] * q['k'][:, 4]))
        cache[t] = d, torch.from_numpy(flat(t, q['k'][:, :2]).astype(np.float32)).to(dev), torch.from_numpy(s.astype(np.float32)).to(dev)
    else: cache[t] = cache.pop(t)
    return cache[t]
def run(x, y, thr=3.0, ratio=.85, maxd=.75, step=1024):
    i, j = at[x], at[y]; Rij = R[j] @ R[i].T; t = R[j] @ (C[i] - C[j]); E = np.array([[0, -t[2], t[1]], [t[2], 0, -t[0]], [-t[1], t[0], 0]]) @ Rij
    E = torch.from_numpy((E / np.linalg.norm(E)).astype(np.float32)).to(dev)
    da, pa, sa = get(x); db, pb, sb = get(y)
    la = pa @ E.T; nb = pb @ E                                  # lines in y of the features of x, and the other way round
    na = 1 / la[:, :2].norm(dim=1).clamp_min(1e-9); nbn = 1 / nb[:, :2].norm(dim=1).clamp_min(1e-9)
    best = torch.full((len(db),), -1., device=dev, dtype=torch.float16); arg = torch.zeros(len(db), device=dev, dtype=torch.long); F, S = [], []
    for s0 in range(0, len(da), step):
        q = slice(s0, s0 + step); e = (la[q] @ pb.T).abs()
        tol_a = thr * (1 + .15 * sa[q]) / float(f[j]); tol_b = thr * (1 + .15 * sb) / float(f[i])
        ok = (e * na[q, None] < tol_a[:, None]) & (e * nbn[None] < tol_b[None]); del e
        s = torch.where(ok, da[q] @ db.T, torch.tensor(-1., device=dev, dtype=torch.float16)); del ok
        m, k = s.max(0); up = m > best; best = torch.where(up, m, best); arg = torch.where(up, k + s0, arg)
        v1, i1 = s.max(1); s.scatter_(1, i1[:, None], -1.); v2, i2 = s.max(1); F.append(torch.stack([i1, i2], 1)); S.append(torch.stack([v1, v2], 1)); del s
    I, V = torch.cat(F), torch.cat(S).float(); q = torch.arange(len(da), device=dev)
    keep = (V[:, 0] > 0) & (arg[I[:, 0]] == q); a = q[keep]; I = I[keep]; V = V[keep]
    A = da[a].float(); d1 = torch.acos((A * db[I[:, 0]].float()).sum(1).clamp(-1, 1)); d2 = torch.where(V[:, 1] > 0, torch.acos((A * db[I[:, 1]].float()).sum(1).clamp(-1, 1)), torch.tensor(1.2, device=dev))
    ok = (d1 < ratio * d2) & (d1 < maxd)
    return torch.stack([a[ok], I[ok, 0]], 1).cpu().numpy().astype(np.uint16)
out, t0 = {}, time.time()
for n, (x, y) in enumerate(sorted(map(tuple, pairs))):
    m = run(x, y)
    if len(m) >= 8: out[x + y] = m
    torch.mps.empty_cache()
    if n % 300 == 0: print(n, round(time.time() - t0), len(m), round(torch.mps.driver_allocated_memory() / 2 ** 30, 2), 'GB', flush=True)
np.savez(sys.argv[3], **out); print('DONE', len(pairs), 'pairs', sum(map(len, out.values())), 'matches', round(time.time() - t0), 's')
