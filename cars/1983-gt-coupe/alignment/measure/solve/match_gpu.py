"""Matches features on the graphics chip: first the largest 3072 of every photo for all pairs, then all features of the pairs that share something."""
import numpy as np, torch, time, sys, itertools
from pathlib import Path
dev = 'mps'
T = sorted(p.stem for p in Path('feat').glob('*.npz'))
D, big = {}, {}
for t in T:
    z = np.load(f'feat/{t}.npz')
    d = z['d']; k = z['k']
    s = np.abs(k[:, 2] * k[:, 5] - k[:, 3] * k[:, 4])
    D[t] = d; big[t] = np.argsort(-s)[:3072]
def put(d, half=True):
    x = torch.from_numpy(d.astype(np.float32)).to(dev); x = x / x.norm(dim=1, keepdim=True)
    return x.half() if half else x
def match(a, b, A, B, ratio=.8, maxd=.7):
    s = a @ b.T
    v, i = s.topk(2, 1); j = s.argmax(0)
    q = torch.arange(len(a), device=dev)
    mutual = j[i[:, 0]] == q
    f = A[mutual]; i = i[mutual]
    d1 = torch.acos((f * B[i[:, 0]]).sum(1).clamp(-1, 1)); d2 = torch.acos((f * B[i[:, 1]]).sum(1).clamp(-1, 1))
    ok = (d1 < ratio * d2) & (d1 < maxd)
    return torch.stack([q[mutual][ok], i[ok, 0]], 1).cpu().numpy()
t0 = time.time()
small = {t: put(D[t][big[t]]) for t in T}; small32 = {t: put(D[t][big[t]], False) for t in T}
count = {}
for n, (x, y) in enumerate(itertools.combinations(T, 2)):
    count[x, y] = len(match(small[x], small[y], small[x], small32[y].half()) if False else match(small[x], small[y], small32[x], small32[y]))
    if n % 4000 == 0: print(n, round(time.time() - t0), flush=True)
del small, small32
np.savez('sfm/preemptive.npz', pairs=np.array([a + b for a, b in count]), n=np.array(list(count.values())))
v = np.array(list(count.values())); print('pairs with >8 >12 >16 >24:', *(int((v > k).sum()) for k in (8, 12, 16, 24)), flush=True)
