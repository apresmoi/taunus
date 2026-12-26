"""How the engine's place changes when one kind of mark, or one photo, is left out. Frame of the 3D models."""
from modelframe import *
cams = load(); M, o, info = to_model(cams); T = lambda P: ((np.atleast_2d(P) - o) @ M.T)
G = {'all': (), 'no pulley': ('pulley',), 'no valve cover edges': ('cover_edge_battery', 'cover_edge_driver'), 'no cover bolts': ('cover_bolt_exhaust', 'cover_bolt_intake'), 'no plug boots': tuple(f'plug_boot_{i}' for i in range(1, 5)), 'no camshaft disc': ('guide_disc',), 'no edge battery side': ('cover_edge_battery',), 'no edge driver side': ('cover_edge_driver',), 'no edges, no pulley': ('cover_edge_battery', 'cover_edge_driver', 'pulley'), 'no pulley, disc, boots': ('pulley', 'guide_disc', *[f'plug_boot_{i}' for i in range(1, 5)])}
for n, sk in G.items():
    P, ms = engfit.places(cams, skip=sk); q, A, _, _ = engfit.fit(P); s = engfit.stance(T(q)[0], M @ A); print(f'{n:26}', {k: round(float(v), 2) for k, v in s.items()})
# single photo left out
for t in ('161553', '161555', '161551', '161549', '161547', '161622', '162035', '162039', '161614', '161658', '161808', '151056', '161934', '161923'):
    c2 = {k: v for k, v in cams.items() if k != t}
    try: P, ms = engfit.places(c2); q, A, _, _ = engfit.fit(P); s = engfit.stance(T(q)[0], M @ A); print('without', t, {k: round(float(v), 2) for k, v in s.items() if k in ('x', 'y', 'turn', 'pitch', 'lean')})
    except Exception as e: print('without', t, 'no fit', type(e).__name__)
