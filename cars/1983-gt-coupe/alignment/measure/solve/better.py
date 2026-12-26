from pathlib import Path
import json, sys, numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "models"))
import photos as PH
from likeforlike import old, bodyframe
from cam import meet, to_raw, to_upright
from dropin import flat_norm, FOC, W, H
from links import grp
A = json.load(open('cameras-dropin.json')); PICK = ['161513', '161515', '161520', '161522', '161819', '161823', '161914', '161936', '162510', '162512', '162552']
def project(R, C, X, foc, wh): L = (X - C) @ R; return np.array([wh[0] / 2 + foc * L[0] / -L[2], wh[1] / 2 - foc * L[1] / -L[2]]) if L[2] < 0 else np.array([np.nan, np.nan])
def seen(t, uv, foc, wh): n = flat_norm(t, np.array([to_raw(t, uv)]), foc)[0]; return np.array([wh[0] / 2 + foc * n[0], wh[1] / 2 - foc * n[1]])
now = {t: PH.Photo(t) for t in PH.TIMES}
# how far the two sets lie apart where both are good
for g in ('eng1', 'eng2', 'out', 'frontlow', 'undF', 'rearlow', 'undR'):
    T = [t for t in A['cameras'] if t in now and grp(t) == g and t not in PICK]; d = np.array([(np.array(A['cameras'][t]['position']) - now[t].position) * 1000 for t in T]); print(f'{g:9} {len(T):3} proposal minus present, mm: median', np.median(d, 0).round(1), 'spread', np.median(np.abs(d - np.median(d, 0)), 0).round(1))
# places by the published cameras of other photos only
O = {t: c for t, c in old().items() if t not in PICK}; P = bodyframe.picks(); res = {}
for n, d in P.items():
    q = {t: to_raw(t, uv) for t, uv in d.items() if t in O}
    if len(q) < 2: continue
    X, m, s = meet(O, q)
    if np.median(list(m.values())) > 6: continue
    for t in PICK:
        if t in d:
            c = A['cameras'][t]; wh = (c['width'], c['height']); u = seen(t, d[t], c['focal'], wh); a = np.linalg.norm(project(now[t].rotation, now[t].position, X / 1000, now[t].focal, wh) - seen(t, d[t], now[t].focal, wh)) if t in now else np.nan; b = np.linalg.norm(project(np.array(c['rotation']), np.array(c['position']), X / 1000, c['focal'], wh) - u); res.setdefault(t, []).append((n, a, b))
for t, r in sorted(res.items()): print(t, 'marks', len(r), 'present misses by px', np.round([v[1] for v in r], 0).tolist(), 'proposal', np.round([v[2] for v in r], 0).tolist(), [v[0] for v in r])
B = {'about': 'Better places for photos that the website's photos/cameras.json has wrong (161513 to 161823 beside the car, 162510 and 162512 behind it, 162552 zoomed) and for two it lacks (161914, 161936). Same form and frame as models/cameras.json.', 'cameras': {t: A['cameras'][t] for t in PICK}}
json.dump(B, open('cameras-better.json', 'w'), indent=1); print('written', len(B['cameras']))
