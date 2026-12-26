"""Fore-and-aft level and height: the pairs' places against the same places on the bodywork model (models/body/measurements.py), which is the body
that the website shows. Returns turn (degrees, nose up +), height and length shift that carry my frame onto the model's."""
import numpy as np
MODEL = {  # (y, z) in millimetres on the bodywork model, and how far each can be trusted
    'bolt1': (842., 985., 3), 'bolt2': (826.5, 1117., 3), 'bolt3': (815.4, 1258., 3), 'bolt4': (803.8, 1415., 3), 'bolt5': (790.6, 1560., 3),
    'headlamp in top': (723.5, 1955., 4), 'headlamp in low': (555., 1950., 4), 'lamp in top': (854.5, -2190., 4), 'screen low': (937., 591., 6), 'gap front': (870., 655., 6), 'boot corner': (1003., -1797., 8), 'gap rear': (907., -516., 8), 'lock': (832., -446., 8)}
def fit(mid, names=None):
    """mid: {name: (y, z)} in my frame."""
    from scipy.optimize import least_squares
    N = [n for n in (names or MODEL) if n in mid]; A = np.array([mid[n] for n in N]); B = np.array([MODEL[n][:2] for n in N]); w = np.array([1 / MODEL[n][2] for n in N]); zw = np.array([0 if n.startswith('bolt') else 1. for n in N])     # the bolts' z in the model are round numbers
    def off(v):
        c, s = np.cos(v[0]), np.sin(v[0]); y = c * A[:, 0] + s * A[:, 1] + v[1]; z = -s * A[:, 0] + c * A[:, 1] + v[2]; return np.concatenate([(y - B[:, 0]) * w, (z - B[:, 1]) * w * zw])
    s = least_squares(off, [0, 0, 0], x_scale=[.001, 1, 1], loss='soft_l1', f_scale=1.5); r = off(s.x); n = len(N); J = s.jac; sd = np.sqrt(np.diag(np.linalg.pinv(J.T @ J)))
    return s.x, {k: (round(float(a / q), 1), round(float(b / q), 1)) for k, a, b, q in zip(N, r[:n], r[n:], w)}, sd
