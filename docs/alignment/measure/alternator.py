"""How far the fan belt runs to the rear on its way from the water pump to the alternator, from photo 151105, which looks down on it square to the crankshaft.

The alternator's own groove shows nowhere. The two dark lines beside the belt drift away from it once it has left the pulley, one forwards and one
backwards, so the truth lies between what they say; the front edge further on, against something bright, is the belt's own.
"""
import sys
import numpy as np
from scipy.ndimage import gaussian_filter
from cam import load
from spot import sample
import engfit, pulleys

ALTERNATOR, RADIUS = np.array([-219.3, 79.5]), 37.          # as models/accessories has it, good to 3 mm
EDGES = [('front edge, dark line', 'line', -82, -49, 330.4, -.022), ('rear edge, dark line', 'line', -72, -41, 320.4, -.027), ('front edge, further on', 'step', -114, -98, 328.8, -.022)]     # sideways from, to; where about along the crankshaft, and its slope


def run(cams, o, A, pump, lower=0.):
    """{edge: (slope, place where the belt leaves the pump's pulley)} and the length of the run. lower: how much lower the alternator may sit."""
    C, r = np.asarray(pump['axis']), pump['belt_r']; u = ALTERNATOR - C; L = np.linalg.norm(u); u /= L; s = (r - RADIUS) / L; v = np.array([u[1], -u[0]]); n = u * s + v * np.sign(v[1]) * np.sqrt(1 - s * s); T, E = C + r * n, ALTERNATOR + RADIUS * n; d = E - T; long = np.linalg.norm(d); d /= long; out = {}
    for name, how, x0, x1, near, slope in EDGES:
        x = np.arange(x0, x1, .5); q = (x - T[0]) / d[0]; z = np.arange(-1.6, 1.61, .05); at = near + (x[:, None] - (x1 if how == 'line' else x0)) * -slope + z; G = np.stack([np.repeat(x[:, None], len(z), 1), np.repeat((T[1] + q * d[1] - lower * q / long)[:, None], len(z), 1), at], -1)
        I = gaussian_filter(sample('151105', cams['151105'].project(o + G @ A.T)), (3, 6)); I = I if how == 'line' else -np.gradient(I, axis=1); I[:, np.abs(z) > 1.3] = 1e9; k = np.argmin(I, 1); ok = np.abs(z[k]) < 1.2
        if ok.sum() > 8: out[name] = np.polyfit(q[ok], at[np.arange(len(x)), k][ok], 1)
    return out, long


if __name__ == '__main__':
    for f in sys.argv[1:]:
        cams = load(f); Q, _ = engfit.places(cams); o, A, _, _ = engfit.fit(Q); p = pulleys.pump(cams, o, A)
        for lower in (0, 15, -15): e, long = run(cams, o, A, p, lower); print(f, f"alternator {abs(lower)} mm {'higher' if lower < 0 else 'lower'} than in the model:" if lower else 'alternator as in the model:', {k: f'{v[0] * long:.1f} mm over {long:.0f}' for k, v in e.items()})
