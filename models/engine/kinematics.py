"""How the engine moves, as plain numbers: crank, rods, valves, followers and timing belt.

Engine frame, millimetres: x towards the intake side (the driver's), y up along the cylinders, z forward,
origin on the crankshaft's axis at its middle main bearing. The crank angle runs from 0 to 720 degrees and
starts with cylinder 1 at top dead centre, firing. The engine turns clockwise seen from the front (manual p. 45).
"""
import numpy as np
from scipy.optimize import brentq

from sizes import S

CYLINDERS = (1, 2, 3, 4)
KINDS = ("intake", "exhaust")
SIDE = {"intake": 1, "exhaust": -1}  # which way the valve leans

throw = S.cylinders.stroke / 2
rod = S.connecting_rod.length
deck = throw + rod + S.piston.compression_height + S.piston.deck_clearance  # crankshaft axis to the top of the block
head = deck + S.head_gasket.thickness  # ... and to the face of the head
cam_axis = np.array([0.0, head + S.camshaft.height])


def cylinder_z(cylinder):
    return (2.5 - cylinder) * S.cylinders.spacing


def main_z(bearing):
    return (3 - bearing) * S.cylinders.spacing


def fires_at(cylinder):
    return 180.0 * S.engine.firing_order.index(cylinder)


def throw_angle(cylinder):
    """Where the crankpin stands when cylinder 1 is at the top."""
    return fires_at(cylinder) % 360


def turn(points, degrees, about=(0.0, 0.0)):
    """Turns points in the x-y plane clockwise seen from the front, the way the engine runs."""
    a, about = np.radians(degrees), np.asarray(about, float)
    c, s = np.cos(a), np.sin(a)
    p = np.asarray(points, float) - about
    return np.stack([c * p[..., 0] + s * p[..., 1], c * p[..., 1] - s * p[..., 0]], -1) + about


def crankpin(cylinder, angle):
    a = np.radians(np.asarray(angle, float) + throw_angle(cylinder))
    return np.stack([throw * np.sin(a), throw * np.cos(a)], -1)


def piston_pin(cylinder, angle):
    """Height of the piston pin above the crankshaft."""
    x, y = np.moveaxis(crankpin(cylinder, angle), -1, 0)
    return y + np.sqrt(rod ** 2 - x ** 2)


def rod_lean(cylinder, angle):
    """Degrees the rod turns about its big end, positive in the direction the crankshaft turns."""
    return -np.degrees(np.arcsin(crankpin(cylinder, angle)[..., 0] / rod))


# --- Valve lift --------------------------------------------------------------------------------------------------
V = S.valves
_length = {"intake": V.intake_opens + 180 + V.intake_closes, "exhaust": V.exhaust_opens + 180 + V.exhaust_closes}
_before = V.opening_share
_after = _length["intake"] - _before
_logs = np.log(V.opening_lift / V.lift) / np.log(V.closing_lift / V.lift)
_half = brentq(lambda a: np.log(1 - (_before / a) ** V.lift_shape) / np.log(1 - (_after / a) ** V.lift_shape) - _logs,
               max(_before, _after) * 1.0001, 400)
_power = np.log(V.opening_lift / V.lift) / np.log(1 - (_before / _half) ** V.lift_shape)


def full_lift_at(cylinder, kind):
    """Crank angle at which a valve is fully open."""
    opens = 360 - V.intake_opens if kind == "intake" else 180 - V.exhaust_opens
    return (fires_at(cylinder) + opens + _before) % 720


def lift(cylinder, kind, angle):
    """Smooth, symmetrical, and through both of the manual's points: 0.098 mm when it opens, 0.165 mm when it closes."""
    away = (np.asarray(angle, float) - full_lift_at(cylinder, kind) + 360) % 720 - 360
    return V.lift * np.clip(1 - np.abs(away / _half) ** V.lift_shape, 0, None) ** _power


def valve_axis(kind):
    """A point on the valve's axis at the face of the head, and the direction up along the stem."""
    side, a = SIDE[kind], np.radians(V.tilt)
    return np.array([side * V.foot, head]), np.array([side * np.sin(a), np.cos(a)])


def valve_z(cylinder, kind):
    return cylinder_z(cylinder) - SIDE[kind] * V.half_spacing


# --- Followers and camshaft lobes --------------------------------------------------------------------------------
def follower(kind, lean=None):
    """The follower with the valve closed: ball, centre of its curved tip, centre of its curved pad.

    `lean` is how far the pad's contact with the cam lies towards the valve, in degrees round the cam."""
    foot, up = valve_axis(kind)
    a = np.radians(pad_lean if lean is None else lean)
    ball = np.array([-SIDE[kind] * S.head.adjuster_offset, head + S.lash_adjuster.ball_height])
    tip = foot + (V.tip + S.follower.tip_radius) * up
    pad = cam_axis + (S.camshaft.base_radius + S.follower.pad_radius) * np.array([SIDE[kind] * np.sin(a), -np.cos(a)])
    return ball, tip, pad


def follower_turn(kind, opening):
    """Degrees the follower turns about its ball for a valve lift, positive clockwise seen from the front."""
    ball, tip, _ = follower(kind, 0)
    _, up = valve_axis(kind)
    arm = tip - ball
    closed, opened = (np.arcsin((arm @ up - np.asarray(way, float)) / np.hypot(*arm)) for way in (0, opening))
    return SIDE[kind] * np.degrees(closed - opened)


def _cam_lift(lean):
    ball, _, pad = follower("intake", lean)
    return np.hypot(*(turn(pad, follower_turn("intake", V.lift), ball) - cam_axis)) - np.hypot(*(pad - cam_axis))


pad_lean = brentq(lambda a: _cam_lift(a) - V.lift / S.follower.ratio, -20, 30)


def lobe(cylinder, kind, steps=720):
    """Outline of a lobe, as it stands with cylinder 1 at the top: the shape that moves the follower as asked."""
    cam_turn = np.linspace(0, 360, steps, endpoint=False)
    ball, _, pad = follower(kind)

    def centre(t):  # of the pad, seen from the turning camshaft
        here = np.array([turn(pad, b, ball) for b in follower_turn(kind, lift(cylinder, kind, 2 * t))]) - cam_axis
        a = np.radians(t)
        return np.stack([np.cos(a) * here[:, 0] - np.sin(a) * here[:, 1], np.sin(a) * here[:, 0] + np.cos(a) * here[:, 1]], -1)

    path, along = centre(cam_turn), centre(cam_turn + .01) - centre(cam_turn - .01)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    inwards = np.stack([-along[:, 1], along[:, 0]], -1)
    inwards *= -np.sign((inwards * path).sum(1, keepdims=True))
    return path + S.follower.pad_radius * inwards


# --- Timing belt -------------------------------------------------------------------------------------------------
T = S.timing


def pitch_radius(teeth):
    return teeth * T.pitch / 2 / np.pi


def belt_path(circles):
    """A closed belt around circles (x, y, radius, side), counter-clockwise; side -1 where its back runs on the circle.

    Returns its length and its pieces: ("line", start, end) and ("arc", centre, radius, from, sweep), angles in radians.
    """
    n, lines = len(circles), []
    for i in range(n):
        x1, y1, r1, s1 = circles[i]
        x2, y2, r2, s2 = circles[(i + 1) % n]
        way = np.arctan2(y2 - y1, x2 - x1) - np.arccos((s1 * r1 - s2 * r2) / np.hypot(x2 - x1, y2 - y1))
        out = np.array([np.cos(way), np.sin(way)])
        lines.append((np.array([x1, y1]) + s1 * r1 * out, np.array([x2, y2]) + s2 * r2 * out))
    pieces, length = [], 0.0
    for i in range(n):
        start, end = lines[i]
        x, y, r, side = circles[(i + 1) % n]
        leave = lines[(i + 1) % n][0]
        a, b = np.arctan2(end[1] - y, end[0] - x), np.arctan2(leave[1] - y, leave[0] - x)
        sweep = side * ((side * (b - a)) % (2 * np.pi))
        pieces += [("line", start, end), ("arc", np.array([x, y]), r, a, sweep)]
        length += np.hypot(*(end - start)) + r * abs(sweep)
    return length, pieces


def _circles(arm_angle):
    a = np.radians(arm_angle)
    roller = (T.tensioner_pivot_x + T.tensioner_arm * np.sin(a), T.tensioner_pivot_y - T.tensioner_arm * np.cos(a))
    back = T.belt_thickness - T.tooth_height - T.pitch_offset  # from the pitch line to the belt's back
    return [(0, 0, pitch_radius(T.crank_teeth), 1), (T.aux_x, T.aux_y, pitch_radius(T.cam_teeth), 1),
            (*cam_axis, pitch_radius(T.cam_teeth), 1), (*roller, T.tensioner_radius + back, -1)]


belt_length = T.belt_teeth * T.pitch
tensioner_swing = brentq(lambda a: belt_path(_circles(a))[0] - belt_length, -20, 40)  # degrees from straight down
belt_circles = _circles(tensioner_swing)
belt_pieces = belt_path(belt_circles)[1]
tensioner = np.array(belt_circles[3][:2])


def on_belt(distance):
    """Points on the belt's pitch line, and the direction from there to its back, at distances along the path."""
    distance = np.atleast_1d(np.asarray(distance, float)) % belt_length
    points, outs, done = np.zeros((len(distance), 2)), np.zeros((len(distance), 2)), 0.0
    for piece in belt_pieces:
        if piece[0] == "line":
            _, start, end = piece
            size = np.hypot(*(end - start))
            way = (end - start) / size
            here = (distance >= done) & (distance <= done + size)
            points[here] = start + (distance[here] - done)[:, None] * way
            outs[here] = way[1], -way[0]
        else:
            _, centre, r, a, sweep = piece
            size, side = r * abs(sweep), np.sign(sweep)
            here = (distance >= done) & (distance <= done + size)
            at = a + side * (distance[here] - done) / r
            ray = np.stack([np.cos(at), np.sin(at)], -1)
            points[here], outs[here] = centre + r * ray, side * ray
        done += size
    return points, outs


def along_belt(points):
    """Where points near the belt lie: their distance along the path, and how far they are from it towards the belt's back."""
    points = np.asarray(points, float)
    distance, off, done = np.zeros(len(points)), np.full(len(points), np.inf), 0.0
    for piece in belt_pieces:
        if piece[0] == "line":
            _, start, end = piece
            size = np.hypot(*(end - start))
            way = (end - start) / size
            t, o = (points - start) @ way, (points - start) @ [way[1], -way[0]]
        else:
            _, centre, r, a, sweep = piece
            size, side, ray = r * abs(sweep), np.sign(sweep), points - centre
            t = (side * (np.arctan2(ray[:, 1], ray[:, 0]) - a) + 1e-6) % (2 * np.pi) * r
            o = side * (np.hypot(*ray.T) - r)
        here = (t > -1e-3) & (t < size + 1e-3) & (abs(o) < abs(off))
        distance[here], off[here] = done + t[here], o[here]
        done += size
    return distance, off


def belt_travel(angle):
    """How far the belt has moved along its path: backwards, as the path is given counter-clockwise."""
    return -T.crank_teeth * T.pitch / 360 * angle


def run_belt(points, angle):
    """Points of the belt as it stands at 0 degrees, moved to a crank angle."""
    distance, off = along_belt(points[:, :2])
    p, out = on_belt(distance + belt_travel(angle))
    return np.column_stack([p + off[:, None] * out, points[:, 2]])
