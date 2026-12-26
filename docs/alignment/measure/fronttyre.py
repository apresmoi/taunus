"""The front tyres as the photos from under the rear see them: do they stand where the photos from outside put them? The answer is the turn between front and rear groups."""
import json, sys, numpy as np
from cam import HERE, load, to_upright
def upr():
    """Both sides of a tyre, by hand: photo, wheel, line of the upright picture, from, to."""
    return json.loads((HERE / 'picks/front-tyres.json').read_text())
def tyre(c, n, r=287., wide=178., n1=120, n2=40):
    """Points on a tyre: a rounded section carried round."""
    n = np.asarray(n, float) / np.linalg.norm(n); up = np.array([0, 1., 0]) - n[1] * n; up /= np.linalg.norm(up); f = np.cross(up, n); a = np.linspace(0, 2 * np.pi, n1, endpoint=False); b = np.linspace(-np.pi / 2, np.pi / 2, n2)
    h = np.sign(np.sin(b)) * np.abs(np.sin(b)) ** .75 * wide / 2; rr = 237 + (r - 237) * np.cos(b) ** .55; inner = np.linspace(185, 237, 8); H = np.concatenate([-(68 + 21 * np.sqrt(1 - ((237 - inner) / 53) ** 2)), h, 68 + 21 * np.sqrt(1 - ((237 - inner) / 53) ** 2)]); RR = np.concatenate([inner, rr, inner])
    return (c + H[None, :, None] * n + RR[None, :, None] * (np.cos(a)[:, None, None] * f + np.sin(a)[:, None, None] * up)).reshape(-1, 3)
def compare(cams, wheels, obs=None):
    """How far the seen middle of each tyre lies from the expected one, in millimetres to the driver's side; and how much wider it looks."""
    out = {'fL': [], 'fR': []}
    for t, w, v, l, r in obs or upr():
        if t not in cams or w not in wheels: continue
        c, n = wheels[w]; P = tyre(np.array(c), n); q = to_upright(t, cams[t].project(P)); k = np.abs(q[:, 1] - v) < 6
        if k.sum() < 5: continue
        a, b = q[k, 0].min(), q[k, 0].max(); d = np.linalg.norm(cams[t].C - c) / cams[t].f; out[w].append((t, -((l + r) / 2 - (a + b) / 2) * d, ((r - l) - (b - a)) * d))
    return out
if __name__ == '__main__':
    from rims import outer
    for f in sys.argv[1:]:
        cams = load(f); W = {}
        for w in ('fL', 'fR'):
            o = outer(cams, w)
            if o: W[w] = (o['c'] - 82 * o['n'], o['n'])
        r = compare(cams, W); print(f); 
        for w, v in r.items():
            if v: print('  ', w, 'expected at', W[w][0].round(1), 'seen further to the driver side by', np.median([q[1] for q in v]).round(1), 'scatter', np.std([q[1] for q in v]).round(1), 'wider by', np.median([q[2] for q in v]).round(1), [(q[0], round(q[1], 1), round(q[2], 1)) for q in v])
