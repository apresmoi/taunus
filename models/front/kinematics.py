"""How the front end moves: where every part goes when a wheel rises or falls and when the steering turns.

Each piece of a part is named after what it moves with. A pose gives the matrix of each of these; parts that bend (springs,
gaiters, brake hoses) are laid between their two ends instead.
"""
import numpy as np
from scipy.optimize import brentq, root_scalar
from scipy.spatial.transform import Rotation

import measurements as M
from shapes import Mesh, unit, vec
from suspension import LOWER, SEAT, SPRING, UPPER, along_bar

EYE4 = np.eye(4)
HUB = vec(M.HUB_FACE, M.HUB[1], M.HUB[2])
LOWER_AXIS = vec(*M.LOWER_PIVOT), along_bar(SEAT)                 # the arm and its strut rod swing about the bush and the seat in the leg
UPPER_AXIS = vec(*M.UPPER_PIVOT), vec(*M.UPPER_PIVOT) + (0, 0, 100)
RACK_END, ROD_END = vec(M.RACK_BALL, *M.RACK), vec(*M.ROD_END)
BAR_AXIS = vec(0, *M.BAR_PATH[6][1:]), vec(100, *M.BAR_PATH[6][1:])


def about(axis, angle):
    a, d = axis[0], unit(axis[1] - axis[0])
    out = np.eye(4)
    out[:3, :3] = Rotation.from_rotvec(d * angle).as_matrix()
    out[:3, 3] = a - out[:3, :3] @ a
    return out


def carried(old, new):
    """The rigid move that takes three points to three others at the same distances."""
    def basis(p):
        x = unit(p[1] - p[0])
        z = unit(np.cross(x, p[2] - p[0]))
        return np.stack([x, np.cross(z, x), z], 1)
    out = np.eye(4)
    out[:3, :3] = basis(new) @ basis(old).T
    out[:3, 3] = new[0] - out[:3, :3] @ old[0]
    return out


def between(old, new):
    """Moves a bar that joins two points to where it joins two others; it does not turn about its own length."""
    a, b = unit(old[1] - old[0]), unit(new[1] - new[0])
    axis = np.cross(a, b)
    size = np.linalg.norm(axis)
    out = np.eye(4)
    if size > 1e-9:
        out[:3, :3] = Rotation.from_rotvec(axis / size * np.arctan2(size, a @ b)).as_matrix()
    out[:3, 3] = new[0] - out[:3, :3] @ old[0]
    return out


def go(matrix, p):
    return matrix[:3, :3] @ np.asarray(p, float) + matrix[:3, 3]


def pose(rise=0., rack=0.):
    """Matrices for the driver's side: the wheel raised by rise mm, the rack moved to the car's left by rack mm."""
    length, rod = np.linalg.norm(UPPER - LOWER), np.linalg.norm(ROD_END - RACK_END)

    def solve(low_angle):
        low = about(LOWER_AXIS, low_angle)
        ball = go(low, LOWER)
        up_angle = brentq(lambda a: np.linalg.norm(go(about(UPPER_AXIS, a), UPPER) - ball) - length, -.7, .7)
        up = about(UPPER_AXIS, up_angle)
        top, inner = go(up, UPPER), RACK_END + vec(rack, 0, 0)
        first = between((LOWER, UPPER), (ball, top))

        def knuckle(turn):
            return about((ball, top), turn) @ first
        miss = lambda t: np.linalg.norm(go(knuckle(t), ROD_END) - inner) - rod
        turn = 0.
        if abs(rack) + abs(low_angle) > 1e-9:
            side = -.02 if miss(0) * (miss(.001) - miss(0)) > 0 else .02                # the root nearest to straight ahead
            while miss(turn) * miss(turn + side) > 0:
                turn += side
                if abs(turn) > 1:
                    raise ValueError("the steering cannot turn that far")
            turn = brentq(miss, *sorted((turn, turn + side)))
        return low, up, knuckle(turn), inner

    height = lambda a: go(solve(a)[2], HUB)[1] - HUB[1] - rise
    angle = 0. if abs(rise) < 1e-9 else root_scalar(height, x0=rise / 300, x1=rise / 320, method="secant", xtol=1e-7).root
    low, up, knuckle, inner = solve(angle)
    # the stabiliser bar turns in its bushes until the link fits again, both wheels moving alike
    a, b = vec(*M.STRUT_ROD_EYE), vec(*M.BAR_EYE)
    link = np.linalg.norm(b - a)
    bar = 0. if angle == 0 else brentq(lambda t: np.linalg.norm(go(about(BAR_AXIS, t), b) - go(low, a)) - link, -.6, .6)
    bar = about(BAR_AXIS, bar)
    wheel_turn = Rotation.from_matrix(knuckle[:3, :3]).apply([1., 0, 0])
    move = np.eye(4)
    move[0, 3] = rack
    # the shock absorber swings about its upper eye and grows or shrinks
    s, t = vec(*M.SHOCK_EYE_TOP), vec(*M.SHOCK_EYE_LOW)
    t2 = go(low, t)
    cover = between((s, t), (s, t2))
    tube = cover.copy()
    tube[:3, 3] += t2 - go(cover, t)
    return {"fixed": EYE4, "lower-arm": low, "upper-arm": up, "knuckle": knuckle, "rack": move, "rod": between((RACK_END, ROD_END), (inner, go(knuckle, ROD_END))), "bar": bar, "shock-top": cover, "shock-low": tube,
            "link": between((a, b), (go(low, a), go(bar, b))), "steer": float(np.degrees(np.arctan2(-wheel_turn[2], wheel_turn[0]))),
            "camber": float(np.degrees(np.arcsin(wheel_turn[1])))}


def squeeze(mesh, old, new, seat):
    """A spring between two seats: its last turns stay flat on them, the turns between bend and share the change of length."""
    (a, b), (c, d) = old, new
    axis, length = unit(b - a), np.linalg.norm(b - a)
    t = np.clip(((mesh.points - a) @ axis) / length, 0, 1)[:, None]
    off = mesh.points - (a + t * (b - a))
    s = np.clip((t - .1) / .8, 0, 1)
    s = s * s * (3 - 2 * s)
    turn = seat[:3, :3]
    return Mesh(c + (1 - s) * ((t * (b - a)) @ turn.T + off @ turn.T) + s * (t * (d - c) + off), mesh.faces)


def stretch(mesh, start, end, new_end):
    """A gaiter: held at its large end, following the tie rod at its small one."""
    t = np.clip((mesh.points[:, 0] - start) / (end - start), 0, 1)
    t = t * t * (3 - 2 * t)
    moved = mesh.points @ new_end[:3, :3].T + new_end[:3, 3]
    return Mesh(mesh.points * (1 - t)[:, None] + moved * t[:, None], mesh.faces)


def full_lock():
    """Travel of the rack each way for the lock that the manual's 3.7 turns at 18.7 to 1 make, as the mean of both wheels."""
    return brentq(lambda s: (abs(pose(0, s)["steer"]) + abs(pose(0, -s)["steer"])) / 2 - M.LOCK, 20, 66)


if __name__ == "__main__":
    s = full_lock()
    print(f"rack travel {s:.1f} mm each way for a mean lock of {M.LOCK:.1f} degrees")
    for name, r, k in (("rest", 0, 0), ("up", M.TRAVEL_UP, 0), ("down", -M.TRAVEL_DOWN, 0), ("left lock", 0, s), ("right lock", 0, -s)):
        q = pose(r, k)
        print(f"{name:11} steer {q['steer']:6.2f}  camber {q['camber']:5.2f}  hub {go(q['knuckle'], HUB).round(1)}")
