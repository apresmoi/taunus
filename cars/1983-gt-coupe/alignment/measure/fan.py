"""Where the fan's axis, which is the water pump's, passes through the round opening of its shroud. The fan itself is hidden."""
import sys, numpy as np
import engfit, pulleys, shroud
from cam import load
# the shroud's edge shows from above only, a different piece of it in every photo: five choices of photos show how much that matters
SETS = (['151044', '151046', '151036', '151042', '151120', '151119', '151047', '151118'], ['151044', '151046', '151036', '151042'], ['151120', '151119', '151044', '151036'], ['151044', '151042', '151120', '151118'], ['151046', '151036', '151119', '151047'])
def each(cams, o, A, axis):
    """For every choice: how far the fan's axis lies beside the opening's middle (to the driver's side, up), and how sure the middle is sideways."""
    out = []
    for photos in SETS:
        q = shroud.ring(cams, photos)
        if q: r, sd, _, _ = q; at = o + A @ np.array([*axis, 331.]); at = at + A[:, 2] * (r[2] - at[2]) / A[2, 2]; out.append((*(at[:2] - r[:2]), sd[0]))
    return np.array(out)
def beside(cams, o, A, axis):
    e = each(cams, o, A, axis); return e[e[:, 2] < 15, :2].mean(0)
if __name__ == '__main__':
    for f in sys.argv[1:]:
        cams = load(f); Q, _ = engfit.places(cams); o, A, _, _ = engfit.fit(Q); axis = pulleys.pump(cams, o, A)['axis']; print(f, "axis beside the middle, to the driver's side and up, and how sure sideways:", each(cams, o, A, axis).round(1).tolist())
