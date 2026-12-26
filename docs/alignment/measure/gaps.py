"""Widths of shut lines: the dark band across a gap, laid out square to the gap on the panel's surface, at half its depth in grey."""
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from cam import load
from endheights import body
from spot import sample
def band(cams, t, M, o, P0, across, along, normal, n=25, span=16., step=.1):
    """P0: a place in the gap (body frame, mm). Returns the band's width at n places along the gap and how squarely the camera looks at it (degrees)."""
    a = np.arange(-span, span, step); L = np.linspace(-20, 20, n); across, along, normal = (np.array(v, float) / np.linalg.norm(v) for v in (across, along, normal)); P = np.array(P0, float) + a[None, :, None] * across + L[:, None, None] * along; I = sample(t, cams[t].project(o + P @ M)); I = gaussian_filter1d(I, 3, axis=1); C = M @ (cams[t].C - o) - P0; C /= np.linalg.norm(C); look = np.degrees(np.arctan2(C @ across, C @ normal)); w = []
    for r in I:
        if np.isnan(r).any(): continue
        k = int(np.argmin(np.where(np.abs(a) < 10, r, 1e9))); lo = r[k]; i = k
        hiL = r[max(k - 60, 0):k].max() if k > 5 else lo; hiR = r[k:k + 60].max(); 
        i = k; 
        while i > 0 and r[i] < (lo + hiL) / 2: i -= 1
        j = k
        while j < len(r) - 1 and r[j] < (lo + hiR) / 2: j += 1
        w.append(((j - i) * step, a[k]))
    w = np.array(w); return (np.median(w[:, 0]), 1.48 * np.median(np.abs(w[:, 0] - np.median(w[:, 0]))), look, np.median(w[:, 1]), len(w)) if len(w) > 5 else None
if __name__ == '__main__':
    cams = load(sys.argv[1]); M, o = body(cams)
    J = [('boot lid - lamp, high', 645, 810, -2196, ('162512', '162510', ), ('162529',), (1, 0, 0), (0, 1, 0), (0, .05, -1)),
         ('boot lid - lamp, low', 643, 720, -2203, ('162512', ), ('162529',), (1, 0, 0), (0, 1, 0), (0, .05, -1))]
    for nm, x, y, z, L, R, ac, al, no in J:
        for s, ph, side in ((1, L, 'L'), (-1, R, 'R')):
            for t in ph:
                best = None
                for d in np.arange(-24, 25, 4.):                  # the gap may lie a little beside its place in the model
                    P = np.array([s * x, y, z], float) + d * np.array(ac, float) * (s if ac[0] else 1); q = band(cams, t, M, o, P, np.array(ac, float) * (s if ac[0] else 1), al, np.array(no, float) * [s, 1, 1])
                    if q and abs(q[3]) < 4 and q[1] < 1.2 and (best is None or q[1] < best[1]): best = (*q, d)
                print(f'{nm:24}{side} {t}', 'no clear band' if best is None else f'width {best[0]:.1f} +- {best[1]:.1f} mm, seen {best[2]:+.0f} deg from square, at {best[5]+best[3]:+.0f} mm')
