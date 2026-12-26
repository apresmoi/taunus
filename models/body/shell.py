"""The outer skin of the car as one smooth function, so that every panel cut from it meets its neighbours exactly.

inside(p) is positive inside the car and zero on the skin. It is the lower body (sides, hood, nose, tail) joined
to the cabin (windows, windscreen, roof, rear slope), each the overlap of a few simple surfaces with rounded edges.
hit() finds the skin along rays and normal() gives its exact direction, which keeps reflections smooth.
"""
import numpy as np

import measurements as M


class Line:
    """A smooth curve through nodes (natural cubic spline), straight beyond its ends. Values may be vectors."""

    def __init__(self, nodes):
        nodes = sorted(nodes)
        self.t = np.array([n[0] for n in nodes], float)
        self.v = np.array([n[1:] for n in nodes], float)
        n, h = len(self.t), np.diff(self.t)
        a, b = np.zeros((n, n)), np.zeros_like(self.v)
        a[0, 0] = a[-1, -1] = 1
        for i in range(1, n - 1):
            a[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
            b[i] = 6 * ((self.v[i + 1] - self.v[i]) / h[i] - (self.v[i] - self.v[i - 1]) / h[i - 1])
        self.m = np.linalg.solve(a, b)

    def __call__(self, t):
        t = np.asarray(t, float)
        c = np.clip(t, self.t[0], self.t[-1])
        i = np.clip(np.searchsorted(self.t, c, side="right") - 1, 0, len(self.t) - 2)
        h = (self.t[i + 1] - self.t[i])[..., None]
        a, b = (self.t[i + 1] - c)[..., None] / h, (c - self.t[i])[..., None] / h
        v0, v1, m0, m1 = self.v[i], self.v[i + 1], self.m[i], self.m[i + 1]
        out = a * v0 + b * v1 + ((a ** 3 - a) * m0 + (b ** 3 - b) * m1) * h ** 2 / 6
        slope = (v1 - v0) / h + ((1 - 3 * a ** 2) * m0 + (3 * b ** 2 - 1) * m1) * h / 6
        out = out + slope * (t - c)[..., None]
        return out[..., 0] if out.shape[-1] == 1 else out


def smooth_min(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smooth_max(a, b, k):
    return -smooth_min(-a, -b, k)


def smooth_step(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


half_width, shoulder_y = Line(M.HALF_WIDTH), Line(M.SHOULDER_Y)
step_y, tuck = Line(M.STEP_Y), Line(M.TUCK)
hood_y, hood_gap_x, hood_rear_z, hood_crease_x = Line(M.HOOD_CENTRE_Y), Line(M.HOOD_GAP_X), Line(M.HOOD_REAR_Z), Line(M.HOOD_CREASE_X)
belt_x, drip, lean = Line(M.BELT_X), Line(M.DRIP), Line(M.LEAN)
screen_low, screen_top = Line(M.SCREEN_LOW), Line(M.SCREEN_TOP)
roof_y, roof_edge = Line(M.ROOF_Y), Line(M.ROOF_EDGE)
boot_front, boot_side = Line(M.BOOT_FRONT_Z), Line(M.BOOT_SIDE_X)
arch_front = Line(M.ARCH_FRONT)
HALF_BASE = M.WHEELBASE / 2


def rear_arch(right):
    """Lift the crown to its measured height on this side, fading the lift out at either foot."""
    lift = M.REAR_ARCH_HEIGHT[int(right)] - dict(M.ARCH_REAR)[90]
    return Line([(a, r + lift * np.sin(np.radians(np.clip(a, 0, 180))) ** 2) for a, r in M.ARCH_REAR])


def step_distance(z, y):
    """Signed distance to the middle of the step: positive below the sill line and inside the arch lines."""
    d = step_y(z) - y
    for hub, radius in ((HALF_BASE, M.STEP_ARCH_FRONT), (-HALF_BASE, M.STEP_ARCH_REAR)):
        d = smooth_max(d, radius - np.hypot(z - hub, y - M.HUB_Y), .035)
    return d


def side_x(z, y):
    """Half width of the lower body."""
    up = np.clip((y - M.SIDE_Y) / (shoulder_y(z) - M.SIDE_Y), 0, 2)
    down = np.clip(M.SIDE_Y - y, 0, None)
    curl = M.SILL_CURL[1] * np.clip(M.SILL_CURL[0] - y, 0, None) ** 2 * smooth_step((1.1 - np.abs(z)) / .2)
    return half_width(z) - M.SHOULDER_IN * up ** 3 - np.clip(tuck(z), .5, 2.4) * down ** 2 - curl


def flare(z, y):
    """The step: a short ramp with rounded edges, which melts into the side at STEP_GAP and STEP_FADES."""
    at, height, reach = M.STEP_GAP
    wide = M.STEP_WIDE + .075 * smooth_step(1.25 * (1 - np.hypot(z - at, y - height) / reach))
    for at, half in M.STEP_FADES:
        wide = wide + .09 * smooth_step(1 - np.abs(z - at) / half)
    t = .5 + step_distance(z, y) / wide
    # At the crown the panel turns back in from the step to the wheel opening.
    rear = M.STEP_ARCH_REAR - np.hypot(z + HALF_BASE, y - M.HUB_Y)
    turn = smooth_step((rear - .008) / .029) * smooth_step((y - .43) / .17)
    return M.STEP_OUT * smooth_max(smooth_min(t, 1., .35), 0., .35) - M.REAR_ARCH_IN * turn


def deck_y(z, x):
    """Top of the lower body: hood and fenders ahead, the ledge under the windows behind."""
    x = np.abs(x)
    edge, corner = shoulder_y(z), half_width(z) - M.SHOULDER_IN
    top = hood_y(z)
    ahead = top - (top - edge) * (x / corner) ** M.HOOD_CROWN
    ahead = ahead + M.HOOD_CREASE_UP * smooth_step((hood_crease_x(z) + .012 - x) / .024) * smooth_step((z - .75) / .2) * smooth_step((1.985 - z) / .08)
    behind = edge + .035 * np.tanh((corner - x) / .11)
    return behind + (ahead - behind) * smooth_step((z - .45) / .2)


def screen_y(z, x):
    """Windscreen: ruled between its lower and upper edge, slightly bowed."""
    x = np.minimum(np.abs(x), .85)
    low, top = screen_low(x), screen_top(np.minimum(x * .557 / .705, .75))
    s = (z - low[..., 1]) / (top[..., 1] - low[..., 1])
    return low[..., 0] + (top[..., 0] - low[..., 0]) * s + 4 * M.SCREEN_BULGE * np.clip(s * (1 - s), -.2, 1) * (1 - 1.8 * (x / .85) ** 2)


def roof_top(z, x):
    edge = roof_edge(z)
    return roof_y(z) - edge[..., 0] * (np.abs(x) / edge[..., 1]) ** M.ROOF_CROWN


def cabin_x(z, y):
    h = np.maximum(y - M.BELT_REF, -.02)
    k = lean(z)
    return belt_x(z) - k[..., 0] * h - k[..., 1] * h * np.abs(h)


def nose_z(x, y):
    """The nose, with the hollow of the air dam behind the bumper."""
    ax = np.abs(x)
    flat = M.NOSE_Z - M.NOSE_SWEEP * x * x + M.NOSE_LEAN * (np.clip(y, .5, .8) - .62) - M.CHIN * np.clip(.50 - y, 0, None) ** 2
    half, low, high, r, depth = M.DAM_RECESS
    qx, qy = ax - (half - r), np.abs(y - (low + high) / 2) - ((high - low) / 2 - r)
    out = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    return flat - depth * smooth_step(-out / .014)


def torn_skirt(x, y):
    """Extent of the bend around the replacement exhaust, on the driver's side only."""
    return smooth_step((x - .375) / .100) * smooth_step((.680 - x) / .076) * smooth_step((.478 - y) / .074)


def tail_z(x, y):
    """The tail, with the lines and the plate recess pressed into the boot lid."""
    ax = np.abs(x)
    flat = -(M.TAIL_Z - M.TAIL_SWEEP * (x / .68) ** 2 - M.TAIL_TUCK * np.clip(.55 - y, 0, None) ** 2)
    lid = smooth_step((.676 - ax) / .012)
    for at, height, half in M.BOOT_LINES:
        flat = flat - lid * height * smooth_step(1 - np.abs(y - at) / half)
    half, low, high, depth = M.PLATE_RECESS
    box = np.minimum(half - ax, np.minimum(y - low, high - y))
    return flat + depth * smooth_step(box / .010) + M.SKIRT_SETBACK * torn_skirt(x, y)


def lower(p, with_flare=True):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    ax = np.abs(x)
    side = side_x(z, y) - ax
    d = smooth_min(side, deck_y(z, x) - y, M.SHOULDER_ROUND)
    d = smooth_min(d, nose_z(x, y) - z, M.NOSE_TOP + (M.NOSE_CORNER - M.NOSE_TOP) * smooth_step((ax - .60) / .14))
    d = smooth_min(d, z - tail_z(x, y), M.TAIL_CORNER)
    return d + flare(z, y) if with_flare else d


def cabin(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    top = smooth_min((roof_top(z, x) - y) * .97, (screen_y(z, x) - y) * .8, .02)
    d = smooth_min(cabin_x(z, y) - np.abs(x), top, .045 + .015 * smooth_step((-1.0 - z) / .4))
    return smooth_min(d, z - tail_z(x, y) - .004, M.TAIL_TOP)


def inside(p, with_flare=True):
    return smooth_max(lower(p, with_flare), cabin(p), .030)


def hit(origin, direction, near, far, fn=inside):
    """The skin along rays that start outside (at `near`) and end inside (at `far`)."""
    o, d = np.broadcast_arrays(np.asarray(origin, float), np.asarray(direction, float))
    shape = o.shape[:-1]
    o, d = o.reshape(-1, 3), d.reshape(-1, 3)
    a, b = np.full(len(o), float(near)), np.full(len(o), float(far))
    fa, fb = fn(o + a[:, None] * d), fn(o + b[:, None] * d)
    for i in range(22):
        m = (a + b) / 2
        if i > 7:                                         # close in along the chord once the bracket is small
            chord = a - fa * (b - a) / np.where(np.abs(fb - fa) > 1e-15, fb - fa, 1)
            m = np.where(i % 3 == 0, m, np.clip(chord, a, b))
        f = fn(o + m[:, None] * d)
        inn = f > 0
        a, fa = np.where(inn, a, m), np.where(inn, fa, f)
        b, fb = np.where(inn, m, b), np.where(inn, f, fb)
        if np.max(np.minimum(np.abs(fa), np.abs(fb))) < 1e-7:
            break
    t = np.where(np.abs(fa) < np.abs(fb), a, b)
    return (o + t[:, None] * d).reshape(*shape, 3)


def normal(p, fn=inside, e=6e-4):
    """Outward direction of the skin at p."""
    p = np.asarray(p, float)
    g = np.stack([fn(p + np.eye(3)[k] * e) - fn(p - np.eye(3)[k] * e) for k in range(3)], -1)
    return -g / (np.linalg.norm(g, axis=-1, keepdims=True) + 1e-12)


def from_side(z, y, sign=1):
    """Skin seen from the side: (z, y) -> point."""
    z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float))
    return hit(np.stack([np.full_like(z, 1.2 * sign), y, z], -1), (-sign, 0, 0), 0, 1.19)


def from_top(x, z):
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    return hit(np.stack([x, np.full_like(x, 1.6), z], -1), (0, -1, 0), 0, 1.3)


def from_front(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    return hit(np.stack([x, y, np.full_like(x, 2.6)], -1), (0, 0, -1), 0, 1.6)


def from_back(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    return hit(np.stack([x, y, np.full_like(x, -2.7)], -1), (0, 0, 1), 0, 1.2)
