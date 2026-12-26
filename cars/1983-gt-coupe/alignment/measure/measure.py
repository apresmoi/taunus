"""Everything that is measured from the photos without looking, with one set of cameras.

measure.py [cameras.npz] [out.json]   prints the values by their ids in measured.json, and stores them with everything behind them.
"""
import json, sys, numpy as np
from cam import HERE, load
import bodyframe, rims, archfit, engfit, drive, nose, wheelarch, modelframe, pulleys, fan, shroud
from fronttyre import compare
WB = 2578.
def run(cams):
    """In the body's own frame: middle plane from the pairs of equal features, level from the wheels' centres. With the frame itself."""
    pt = bodyframe.points(cams); pr = bodyframe.pairs(pt); R = {}
    rm = {w: (rims.outer(cams, w), None) for w in rims.OUT}
    for w in rims.OUT:
        o = rm[w][0]; s = rims.OUT[w][1][0]; g = o['c'] - 159.1 * o['n'] if o else np.array([s * 626, 280, rims.OUT[w][0][2]], float); ax = o['n'] if o else np.array([s, 0, 0.]); rm[w] = (o, rims.inner_tries(cams, w, ax, g, .02 if w[0] == 'r' else .004))
    mid = {}
    for w, (o, i) in rm.items(): mid[w] = [None if o is None else o['c'] - 79.55 * o['n'], None if i is None else i['c'] + 79.55 * i['n']]
    use = {w: np.mean([m for m in v if m is not None], 0) for w, v in mid.items()}
    good = {k: v for k, v in pr.items() if k not in ('lock', 'gap rear', 'drip end', 'knob', 'quarter tip', 'fbumper seam')}
    n, d, left, sd = bodyframe.plane(good); M, o0 = bodyframe.basis(n, d, use)
    base = [np.linalg.norm(use['f' + s] - use['r' + s]) for s in 'LR']; k = WB / np.mean(base); T = lambda X: k * (np.atleast_2d(X) - o0) @ M.T
    R['scale'] = k; P = {w: T(v)[0] for w, v in use.items()}; R['wheelbase L'] = k * base[0]; R['wheelbase R'] = k * base[1]
    for a, b in (('f', 'front'), ('r', 'rear')):
        R[f'track {b}'] = np.linalg.norm(P[a + 'L'] - P[a + 'R']); R[f'offset {b}'] = (P[a + 'L'][0] + P[a + 'R'][0]) / 2; v = P[a + 'L'] - P[a + 'R']; R[f'turn {b}'] = np.degrees(np.arctan2(v[2], v[0])); R[f'roll {b}'] = np.degrees(np.arctan2(v[1], v[0]))
        for q, j in (('outer', 0), ('inner', 1)):
            if mid[a + 'L'][j] is not None and mid[a + 'R'][j] is not None: A, B = T(mid[a + 'L'][j])[0], T(mid[a + 'R'][j])[0]; R[f'offset {b} {q}'] = (A[0] + B[0]) / 2; R[f'turn {b} {q}'] = np.degrees(np.arctan2(A[2] - B[2], A[0] - B[0])); R[f'roll {b} {q}'] = np.degrees(np.arctan2(A[1] - B[1], A[0] - B[0])); R[f'track {b} {q}'] = np.linalg.norm(A - B)
    for w in P:
        for q, f in zip(('outer', 'inner'), rm[w]):
            if f is None: continue
            a = M @ f['n']; s = np.sign(a[0]); r = np.radians(R['roll front'] if w[0] == 'f' else R['roll rear']); ny = a[1] * np.cos(r) - a[0] * np.sin(r) if True else 0      # against the line through both wheels
            R[f'camber {w} {q}'] = -np.degrees(np.arcsin(ny)); R[f'toe {w} {q}'] = np.degrees(np.arctan2(a[2], abs(a[0]))); R[f'radius {w} {q}'] = f['r'] * k
    L = archfit.LINES
    for w, nm in (('fL', 'front-L'), ('fR', 'front-R'), ('rL', 'rear-L'), ('rR', 'rear-R')):
        if len([t for t in L[nm] if t in cams]) < 2: continue
        s = 1 if w[1] == 'L' else -1; c = (rm[w][0] or rm[w][1]); cc = mid[w][0] if mid[w][0] is not None else mid[w][1]; v, m, e = archfit.solve(cams, L[nm], cc[2], (s * 832, 620 if w[0] == 'f' else 652)); lip = T(np.array([v[0], v[1], cc[2]]))[0]
        R[f'arch {w}'] = lip[1] - T(cc)[0][1]; R[f'arch {w} all'] = lip[1] - P[w][1]; R[f'lip {w} x'], R[f'lip {w} y'] = lip[0], lip[1]
    for a, b in (('f', 'front'), ('r', 'rear')):
        if f'arch {a}L' in R and f'arch {a}R' in R: R[f'arch {b} L-R'] = R[f'arch {a}L'] - R[f'arch {a}R']; R[f'body roll {b}'] = np.degrees(np.arctan2(R[f'arch {a}L'] - R[f'arch {a}R'], R[f'lip {a}L x'] - R[f'lip {a}R x']))
    for q, (a, b) in pr.items():
        A, B = T(a)[0], T(b)[0]; R[f'pair {q} mid'] = (A[0] + B[0]) / 2; R[f'pair {q} up'] = A[1] - B[1]; R[f'pair {q} fwd'] = A[2] - B[2]; R[f'pair {q} z'] = (A[2] + B[2]) / 2
    for tag, sk in (('', ()), (' no pulley', ('pulley',))):
        Q, ms = engfit.places(cams, skip=sk); o, A, aw, fr = engfit.fit(Q); O = T(o)[0]; AA = M @ A; st = engfit.stance(O, AA)
        for q, v in st.items(): R[f'engine {q}{tag}'] = v
        if not tag: crank = (O, AA[:, 2])
    way = crank[1] / np.linalg.norm(crank[1]); R['engine offset front'] = (crank[0] + 260 * way)[0]; R['engine offset rear'] = (crank[0] - 246 * way)[0]
    a, dd, r, m, e = drive.tube(cams, ['propshaft tube, edges'], 38.1 / k, (-17, 250, -1000), (.001, .025, 1), free=True); a, dd = T(a)[0], M @ dd; dd = dd / dd[2]
    joint = crank[0] - (246 + 839) * way; R['prop at joint x'] = (a + (joint[2] - a[2]) * dd)[0]; R['prop at joint y'] = (a + (joint[2] - a[2]) * dd)[1]; R['crank line at joint x'], R['crank line at joint y'] = joint[0], joint[1]
    R['prop slope'] = np.degrees(np.arctan(dd[1])); R['prop turn'] = np.degrees(np.arctan(dd[0])); R['crank slope'] = np.degrees(np.arcsin(way[1])); R['crank turn'] = np.degrees(np.arctan2(way[0], way[2]))
    c = (T(rm['rL'][1]['c'])[0] + T(rm['rR'][1]['c'])[0]) / 2; ax = T(rm['rL'][1]['c'])[0] - T(rm['rR'][1]['c'])[0]
    # the pinion in the solution's coordinates, then its tilt against the car's level
    cs = (rm['rL'][1]['c'] + rm['rR'][1]['c']) / 2; axs = rm['rL'][1]['c'] - rm['rR'][1]['c']; t, x, ah, ms, e, (cc, f, u) = nose.pinion(cams, cs, axs); f = M @ f; R['pinion slope'] = np.degrees(np.arcsin(f[1])); R['pinion turn'] = np.degrees(np.arctan2(f[0], f[2])); R['pinion x'] = T(cc)[0][0]; R['pinion miss'] = ms
    R['joint front'] = np.degrees(np.arccos(np.clip(way @ (dd / np.linalg.norm(dd)), -1, 1))); R['joint rear'] = np.degrees(np.arccos(np.clip(f @ (dd / np.linalg.norm(dd)), -1, 1)))
    R['prop at nose x'] = (a + (T(cc)[0][2] - a[2]) * dd)[0]; R['prop at nose y'] = (a + (T(cc)[0][2] - a[2]) * dd)[1]; R['nose y'] = T(cc)[0][1]
    fr = compare(cams, {w: (use[w], rims.OUT[w][1]) for w in ('fL', 'fR')}); R['front tyres seen from behind'] = np.mean([np.median([q[1] for q in v]) for v in fr.values()]) if all(fr.values()) else np.nan
    return {q: float(v) for q, v in R.items()}, (M, o0, k)


def values(file):
    """{id: value} as in measured.json, and all numbers behind them. What a set of cameras lacks the photos for is NaN."""
    cams = load(file); R, _ = run(cams); g = lambda k: R.get(k, np.nan); V = {}; none = float('nan')
    for w, n in (('fL', 'front-left'), ('fR', 'front-right'), ('rL', 'rear-left'), ('rR', 'rear-right')):
        r = wheelarch.solve(cams, w, np.array([0, 1., 0])); V[f'arch-{n}'] = r['gap'] if r else none
    V['arch-rear-left'] = (V['arch-rear-left'] + g('arch rL')) / 2          # its three photos make the rim 2.5 % too small: halfway between the gap as they stand and the one for a rim of the true size
    V |= {'body-roll': (g('roll front') + g('roll rear')) / 2, 'body-roll-front': g('roll front'), 'body-roll-rear': g('roll rear'), 'body-pitch': -np.degrees(np.arctan((V['arch-rear-left'] + V['arch-rear-right'] - V['arch-front-left'] - V['arch-front-right']) / 2 / WB))}
    V |= {'wheelbase-left': g('wheelbase L'), 'wheelbase-right': g('wheelbase R'), 'track-front': g('track front'), 'track-rear': g('track rear'), 'front-axle-offset': g('offset front'), 'rear-axle-offset': g('offset rear'), 'rear-axle-turn': g('turn rear')}
    M, o, _ = modelframe.to_model(cams); P, _ = engfit.places(cams); q, A, _, _ = engfit.fit(P); s = engfit.stance(((q - o) @ M.T), M @ A)
    V |= {'engine-lean': s['lean'], 'engine-lean-road': s['lean'] + g('roll front'), 'engine-offset': s['x'], 'engine-offset-front': g('engine offset front'), 'engine-offset-rear': g('engine offset rear'), 'engine-turn': s['turn'], 'engine-pitch': s['pitch'], 'engine-height': s['y']}
    V |= {'gearbox-tail-offset': (g('prop at joint x') + g('crank line at joint x')) / 2, 'joint-angle-front': g('joint front'), 'joint-angle-rear': g('joint rear'), 'pinion-angle': -g('pinion slope')}
    c, p = pulleys.crank(cams, q, A), pulleys.pump(cams, q, A); ac = c['middle']['ac']; f = fan.beside(cams, q, A, p['axis'])
    V |= {'fan-in-shroud-x': f[0], 'fan-in-shroud-y': f[1], 'pulley-water-pump': p['middle']['fan'] - c['middle']['fan'], 'pulley-compressor': pulleys.plane(cams, q, A, pulleys.COMPRESSOR)[0] - ac, 'pulley-idler': pulleys.plane(cams, q, A, pulleys.IDLER)[0] - ac}
    t = shroud.tip(cams, pol=-1); V['exhaust-tip-offset'] = ((t['c'] - o) @ M.T)[0] if t else none
    return {k: float(v) for k, v in V.items()}, R


if __name__ == '__main__':
    file = sys.argv[1] if len(sys.argv) > 1 else HERE / 'cameras/all.npz'; V, R = values(file)
    for k, v in V.items(): print(f'{k:22}{v:9.2f}')
    if len(sys.argv) > 2: json.dump({'values': V, 'behind': R}, open(sys.argv[2], 'w'))
