"""All features of the pairs that share something, on the graphics chip."""
import numpy as np, torch, time
from match_gpu_core import put, match
z = np.load('sfm/preemptive.npz'); n = z['n']; P = [(p[:6], p[6:]) for p in z['pairs']]
sec = lambda t: int(t[:2]) * 3600 + int(t[2:4]) * 60 + int(t[4:])
want = sorted(p for p, c in zip(P, n) if c >= 14 or abs(sec(p[0]) - sec(p[1])) <= 25)
print(len(want), 'pairs', flush=True)
cache = {}
def get(t):
    if t not in cache:
        while len(cache) >= 14: cache.pop(next(iter(cache)))
        cache[t] = put(np.load(f'feat/{t}.npz')['d'])
    else: cache[t] = cache.pop(t)
    return cache[t]
out = {}; t0 = time.time()
for k, (x, y) in enumerate(want):
    out[x + y] = match(get(x), get(y)).astype(np.uint16)
    if k % 100 == 0: torch.mps.empty_cache()
    if k % 200 == 0: print(k, round(time.time() - t0), len(out[x + y]), flush=True)
np.savez('sfm/matches1.npz', **out)
print('DONE', time.time() - t0)
