"""How the lens bends the picture: a radial curve with six terms, whose first follows the focus. lens = k1..k6, change of k1 with focus, pixel aspect."""
import numpy as np
NG = 8
LENS0 = np.array([.0578, -.0651, 0, 0, 0, 0, 0, 1.0])
SLENS = np.array([.5, 5., 30., 80., 100., 60., 2., .0008])
def upgrade(lens):
    """From the older form k1 k2 p1 p2 k3 aspect."""
    lens = np.asarray(lens, float)
    return lens if len(lens) == 8 else np.array([lens[0], lens[1], lens[4], 0, 0, 0, 0, lens[5]])
def radial(lens, focus, main, r2):
    """The factor by which a point moves outwards, and its slope with r2."""
    k = lens[:6]; d = np.zeros_like(r2); s = np.zeros_like(r2)
    for i in range(5, -1, -1):
        s = s * r2 + (i + 1) * k[i]; d = (d + k[i]) * r2
    return 1 + main * (d + lens[6] * focus * r2), main * (s + lens[6] * focus)
def flat(lens, focus, main, x, y):
    """Undoes it: x, y as seen to straight lines of sight."""
    a, b = np.array(x, float), np.array(y, float)
    for _ in range(14):
        d, s = radial(lens, focus, main, a * a + b * b); a, b = a + (x - a * d) / d, b + (y - b * d) / d
    return a, b
