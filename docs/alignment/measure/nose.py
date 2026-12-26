"""Pinion angle: the rim of the axle's nose (18 points in two photos), 238 mm ahead of the axle's axis and 28.6 mm below it when the pinion is level."""
import numpy as np
from scipy.optimize import least_squares
from drive import rays
def pinion(cams, axle_c, axle_d, hyp=28.575, ahead=238., r=45.7, skip=()):
    """axle_c, axle_d: a point on the axle's axis on the car's middle and its direction (to the driver's side). Returns tilt (nose down +), x of the pinion, misses."""
    O, W, P = rays(cams, 'pinion nose, rim', skip); d = axle_d / np.linalg.norm(axle_d); y = np.array([0, 1., 0]); y = y - (y @ d) * d; y /= np.linalg.norm(y); z = np.cross(d, y)      # d right->left, z forward
    def ring(v):
        t, x, a = v[0], v[1], v[2]; f = np.cos(t) * z - np.sin(t) * y; u = np.cos(t) * y + np.sin(t) * z; c = axle_c + x * d - hyp * u + a * f; return c, f, u
    def off(v):
        c, f, u = ring([v[0], v[1], ahead + v[2]]); s = ((c - O) @ f) / (W @ f); X = O + s[:, None] * W; return np.concatenate([np.linalg.norm(X - c, axis=1) - r, [v[2] / 4]])
    s = least_squares(off, [.04, -16, 0], x_scale=[.01, 3, 3], loss='soft_l1', f_scale=1.5); J = s.jac; sd = np.sqrt(np.diag(np.linalg.pinv(J.T @ J))) * max(1, np.std(s.fun[:-1])); return float(np.degrees(s.x[0])), float(s.x[1]), float(s.x[2]), np.abs(s.fun[:-1]).mean(), [float(np.degrees(sd[0])), float(sd[1])], ring([s.x[0], s.x[1], ahead + s.x[2]])
