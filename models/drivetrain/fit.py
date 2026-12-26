"""How far the model is from the photos, measured with the points of photo_points.json. Writes checks/fit.txt.

Every point is a ray from the camera. For points seen in several photos the rays are brought to their best meeting place, which
is compared with the same place on the model. For the outlines of round things the distance from each ray to the model's axis,
less its radius, counts. The same comparison is made again after moving the photos as one rigid piece onto the model: what is
left then is the difference in shape.
"""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

import measurements as M
import shapes
from overlay import photos

HERE = Path(__file__).resolve().parent
AXLE = np.array(M.AXLE_AT)


def rays(picks):
    """Origins and directions in the car, millimetres."""
    found = [photos.Photo(photo).ray((u - AIM.get(photo, (0, 0))[0], v - AIM.get(photo, (0, 0))[1])) for photo, u, v in picks]
    return np.array([start for start, _ in found]) * 1000, np.array([ways[0] for _, ways in found])


def meeting(starts, ways):
    planes = np.eye(3) - ways[:, :, None] * ways[:, None]
    return np.linalg.solve(planes.sum(0), (planes @ starts[:, :, None]).sum(0))[:, 0]


def from_curve(starts, ways, curve):
    """Distance of each ray from a curve given by close points."""
    curve = np.asarray(curve, float)
    away = curve[None] - starts[:, None]
    along = (away * ways[:, None]).sum(2)
    return np.linalg.norm(away - along[..., None] * ways[:, None], axis=2).min(1)


def bolt(x, y):
    return AXLE + [x, y, M.COVER_FACE - 2.8 - .65 * 8]


def places():
    """Where the model has the points."""
    low, front, up = np.array(M.LOWER_REAR), np.array(M.LOWER_FRONT), AXLE + M.EAR
    across = np.cross((0, 1, 0), M.UPPER_WAY)
    across /= np.linalg.norm(across)
    way = np.radians(M.PLATE_HOLE[1])
    shock = np.array([M.SHOCK_LOW[0], M.SHOCK_LOW[1], M.SHOCK_STUD_END])
    m = np.array([-1, 1, 1])
    b = M.COVER_BOLTS
    return {
        "cover bolt, upper left": bolt(*b[0]), "cover bolt, middle left": bolt(*b[1]), "cover bolt, lower left": bolt(*b[2]), "cover bolt, bottom": bolt(*M.COVER_BOTTOM_BOLT),
        "cover bolt, lower right": bolt(-b[2][0], b[2][1]), "cover bolt, middle right": bolt(-b[1][0], b[1][1]), "cover bolt, upper right": bolt(-b[0][0], b[0][1]), "cover bolt, top left": bolt(*b[3]),
        "shock stud end, left": shock, "shock stud end, right": shock * m, "lower arm rear bolt end, left": low - [68, 0, 0], "lower arm rear bolt end, right": (low - [68, 0, 0]) * m,
        "lower arm front bolt end, left": front - [93, 0, 0], "upper arm rear bolt head, left": up + across * (29.5 + 7.8), "handbrake cable entry, left": np.array(M.BRAKE_CABLE_IN),
        "back plate hole, left": [M.DRUM_EDGE - 3.5, AXLE[1] + M.PLATE_HOLE[0] * np.sin(way), AXLE[2] + M.PLATE_HOLE[0] * np.cos(way)],
    }


def curves():
    """Middle lines of the model's round parts, and their radius."""
    line = lambda a, b, n=400: np.linspace(np.asarray(a, float), np.asarray(b, float), n)
    bar = np.array(M.BAR, float)
    bar = shapes.smooth_path(np.vstack([bar[:0:-1] * [-1, 1, 1], bar]), 2)
    cable = lambda side, s: shapes.smooth_path(np.array(M.CABLE_WAY[side]) * [s, 1, 1], 2)
    front, rear = M.joints()
    low, way = np.array(M.SHOCK_LOW), np.array(M.SHOCK_WAY)
    a = np.linspace(0, 2 * np.pi, 720)
    rim = M.pinion_to_car(np.c_[M.PINION_X + M.NOSE_R * np.cos(a), -M.HYPOID + M.NOSE_R * np.sin(a), np.full(len(a), M.NOSE_END)])
    return {
        "anti-roll bar, middle line": (bar, 0), "handbrake cable, left, middle line": (cable("left", 1), 0), "handbrake cable, right, middle line": (cable("right", -1), 0),
        "axle tube, left, edges": (line(AXLE + [150, 0, 0], AXLE + [560, 0, 0]), M.TUBE_R), "axle tube, right, edges": (line(AXLE - [150, 0, 0], AXLE - [560, 0, 0]), M.TUBE_R),
        "propshaft tube, edges": (line(rear, front, 1500), M.TUBE_D / 2), "pinion nose, rim": (rim, 0),
        "shock absorber, left, edges": (line(low + 20 * way, low + 330 * way), M.SHOCK_D / 2), "shock absorber, right, edges": (line((low + 20 * way) * [-1, 1, 1], (low + 330 * way) * [-1, 1, 1]), M.SHOCK_D / 2),
    }


def misses(move=np.zeros(6)):
    """All distances in millimetres, the photos first moved by (shift, turn about the axle's middle)."""
    turn = Rotation.from_rotvec(move[3:])
    data, out = json.loads((HERE / "photo_points.json").read_text()), {}
    there, lines = places(), curves()
    for name, picks in data["points"].items():
        starts, ways = PICKED[name]
        out[name] = turn.apply(meeting(starts, ways) - AXLE) + AXLE + move[:3] - there[name]
    for name, picks in data["outlines"].items():
        starts, ways = PICKED[name]
        curve, radius = lines[name]
        out[name] = from_curve(turn.apply(starts - AXLE) + AXLE + move[:3], turn.apply(ways), curve) - radius
    return out


AIM = json.loads((HERE / "photo_points.json").read_text())["aim"]
PICKED = {name: rays(picks) for kind in ("points", "outlines") for name, picks in json.loads((HERE / "photo_points.json").read_text())[kind].items()}


def report():
    cost = lambda move: np.concatenate([np.atleast_1d(np.linalg.norm(m) if len(m) == 3 and name in places() else m) for name, m in misses(move).items()])
    best = least_squares(cost, np.zeros(6), loss="soft_l1", f_scale=2, x_scale=[1, 1, 1, .01, .01, .01]).x
    plain, moved = misses(), misses(best)
    lines = ["How far the model is from what the photos show, in millimetres. First as it stands in the car, then with the photos",
             "moved as one piece by (%.1f, %.1f, %.1f) and turned by %.2f, %.2f, %.2f degrees about x, y, z." % (*best[:3], *np.degrees(best[3:])), "",
             f"{'point seen in several photos':40}{'x':>7}{'y':>7}{'z':>7}{'away':>7}{'after':>8}"]
    for name in places():
        a = plain[name]
        lines.append(f"{name:40}{a[0]:7.1f}{a[1]:7.1f}{a[2]:7.1f}{np.linalg.norm(a):7.1f}{np.linalg.norm(moved[name]):8.1f}")
    lines += ["", f"{'outline':40}{'points':>7}{'half':>7}{'9 of 10':>9}{'after: half':>13}{'9 of 10':>9}"]
    for name in curves():
        a, b = np.abs(plain[name]), np.abs(moved[name])
        lines.append(f"{name:40}{len(a):7}{np.median(a):7.1f}{np.percentile(a, 90):9.1f}{np.median(b):13.1f}{np.percentile(b, 90):9.1f}")
    points = np.array([[np.linalg.norm(m[n]) for n in places()] for m in (plain, moved)])
    edges = [np.abs(np.concatenate([m[n] for n in curves()])) for m in (plain, moved)]
    lines += ["", "all points: half of them within %.1f, after moving %.1f; all outlines: half within %.1f, nine in ten within %.1f; after moving %.1f and %.1f"
              % (*np.median(points, 1), np.median(edges[0]), np.percentile(edges[0], 90), np.median(edges[1]), np.percentile(edges[1], 90))]
    (HERE / "checks").mkdir(exist_ok=True)
    (HERE / "checks/fit.txt").write_text("\n".join(lines) + "\n")
    print("photos: " + lines[-1])


if __name__ == "__main__":
    report()
    print((HERE / "checks/fit.txt").read_text())
