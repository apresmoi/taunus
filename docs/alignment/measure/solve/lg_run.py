import numpy as np, itertools, time, sys
from pathlib import Path
import lg
from links import grp
T = sorted(p.stem for p in Path('photos').glob('*.jpg'))
n = np.load('sfm/m1.db.npy'); have = {(a, b): int(c) for a, b, c, g in n if int(c) >= 25}
sec = lambda t: int(t[:2]) * 3600 + int(t[2:4]) * 60 + int(t[4:])
G = {t: grp(t) for t in T}
front = {t for t in T if '161418' <= t <= '161439' or '161833' <= t <= '161841' or '162050' <= t <= '162111'}
rear = {t for t in T if '161456' <= t <= '161510' or '162510' <= t <= '162531'}
right = {t for t in T if '161439' <= t <= '161456' or '162156' <= t <= '162251'} | {'161418', '161420'}
left = {t for t in T if '161505' <= t <= '161522' or '161819' <= t <= '161823'} | {'161426', '161428', '161432', '161433'}
undF = {t for t in T if G[t] == 'undF'}; undR = {t for t in T if G[t] == 'undR'}
want = []
def add(A, B=None):
    P = itertools.combinations(sorted(A), 2) if B is None else ((min(a, b), max(a, b)) for a in A for b in B if a != b)
    for p in P:
        if p not in seen and have.get(p, 0) < 250: seen.add(p); want.append(p)
seen = set()
add(left); add(undF); add(undF, {'161833', '161837', '161839', '161841', '161418', '161420', '161422', '161424', '161426', '161428'})
add(right); add(front & {t for t in T if G[t] in ('out', 'frontlow')} | {'161442', '161443'}); add(rear | {'161513', '161453'}); add(undR); add(undR, {t for t in T if G[t] == 'rearlow'})
add({'161940', '161941', '161943', '161944', '161945', '161948', '161936', '161934', '161932', '161923'}, {'162000', '162003', '162006', '162014', '162016', '162024', '162027', '162029', '162043', '161630', '161627', '161625', '161655', '161547', '161549', '161545', '161611', '161614', '161615'})
add(undF, undR)
add({t for t in T if G[t] == 'out2'}, {t for t in T if '162255' <= t <= '162302' or t in ('162342', '162344')})
add(left, {'162126', '162130', '162136', '162139', '161808', '161810', '161812', '161640', '161642', '161436', '161435'})
print(len(want), 'pairs', flush=True)
out, t0 = {}, time.time()
order = sorted(want)
for k, (a, b) in enumerate(order):
    pa, pb, sc = lg.match(a, b)
    if len(pa) >= 10:
        ok = lg.inliers(pa, pb)
        if ok.sum() >= 10: out[a + b] = np.c_[pa[ok], pb[ok]].astype(np.float32)
    if k % 100 == 0: print(k, round(time.time() - t0), len(out), round(lg.torch.mps.driver_allocated_memory() / 2 ** 30, 2), 'GB', flush=True)
    if k % 200 == 199: np.savez('sfm/lg1.npz', **out)
np.savez('sfm/lg1.npz', **out)
print('DONE', time.time() - t0)
