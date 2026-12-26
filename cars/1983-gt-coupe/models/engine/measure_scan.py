"""Measures the engine in the owner's photos and writes the "scan" group of dimensions.json.

Usage: python measure_scan.py

Everything below was picked in at least two photos of the website's photos/large (upright, 1400 px on the long side).
The solved cameras turn the picks into points, straight edges and circles in the car's frame (see ../FORMAT.md). Only
needed again when a pick changes: build_engine.py reads the results.
"""
import json
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools"))
from places import PUBLISHED

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from sizes import HERE, S

sys.path.insert(0, str(HERE.parent))
import frame  # noqa: E402

UPRIGHT = {3: 180, 6: 90, 8: -90}  # EXIF orientation: how far the camera turns to match the upright photo
PICKS = {
    # middle of the ring round the cable end of each spark plug boot
    "plug_boot_1": {"161553": (1248.1, 417.6), "161549": (763.2, 107), "161551": (1224.1, 201.7), "161555": (707.4, 410.8), "161547": (1074.1, 66.3)},
    "plug_boot_2": {"161553": (959.1, 430.8), "161549": (564.4, 116.3), "161551": (975.4, 203.7), "161555": (438.1, 431.4), "161547": (860.3, 76.1)},
    "plug_boot_3": {"161553": (671.5, 441.7), "161549": (354.6, 123.3), "161551": (719.6, 201.5), "161555": (157.3, 448.2), "161547": (635.8, 83.3)},
    "plug_boot_4": {"161553": (428.6, 443), "161549": (161.7, 123.9)},
    # heads of the bolts of the exhaust flanges, upper row behind each port, lower row in front of it
    "flange_bolt_4_rear": {"161553": (552.7, 486.3), "161555": (89.0, 493.1), "161551": (592.7, 257.5), "161547": (528.6, 149.1), "161549": (278.3, 181.2), "161622": (610.5, 197.2), "161540": (501.6, 235.4), "162039": (180.9, 697.3)},
    "flange_bolt_3_rear": {"161553": (778.1, 481.8), "161555": (319.2, 480.5), "161551": (800.1, 259.2), "161547": (715.5, 144.3), "161549": (458.0, 177.7), "161622": (870.3, 211.0), "161540": (598.4, 227.8), "162039": (502.5, 839.2)},
    "flange_bolt_2_rear": {"161553": (1026.0, 473.6), "161555": (556.5, 466.8), "161551": (1021.0, 259.9), "161622": (1173.4, 222.4), "162035": (377.1, 881.5)},
    "flange_bolt_4_front": {"161553": (671.7, 506.0), "161555": (225.0, 510.1), "161551": (699.1, 281.4), "161547": (626.2, 172.3), "161549": (378.6, 203.3), "161622": (748.2, 229.1), "162039": (332.8, 815.3)},
    "flange_bolt_3_front": {"161553": (900.2, 500.9), "161555": (451.5, 498.9), "161551": (910.2, 283.8), "161622": (1014.7, 243.5), "162035": (292.8, 825.3)},
    "flange_bolt_2_front": {"161553": (1154, 491), "161555": (681.3, 484.6), "161622": (1338.9, 255.3)},
    # bolts that hold the valve cover to the head's rail, one on each side of the engine
    "cover_bolt_exhaust": {"161555": (576, 339.5), "161551": (1067.5, 139), "161547": (945.6, 27), "162035": (482.4, 756), "162031": (525, 516)},
    "cover_bolt_intake": {"151056": (473.7, 440), "151054": (519.7, 194), "161658": (209.7, 220)},
    # foot of the coil lead's tower on the distributor cap
    "distributor_cap": {"162006": (479, 976), "161957": (150.5, 338), "161658": (760, 306)},
    # middle of the rear core plug in the side of the block
    "side_plug_rear": {"161549": (435.4, 296.2), "161553": (705.6, 582.4), "161622": (787.4, 299.6)},
}
# upper edge of the valve cover's flange, along each side of the engine
EDGES = {
    "cover_edge_battery": {"161553": [(657.3, 383.2), (722.2, 380.9), (787.1, 378.3), (839.0, 375.7), (965.5, 369.9), (1046.6, 366.3), (1111.5, 363.4), (1156.9, 360.8)],
                           "161551": [(579.5, 158.9), (641.1, 159.2), (722.2, 158.5), (803.3, 157.6), (884.4, 156.9), (998.0, 156.9), (1046.6, 159.2), (1095.3, 158.9)],
                           "161547": [(499.5, 55.9), (561.1, 54.3), (642.2, 52.0), (723.3, 48.8), (804.4, 46.2), (869.3, 44.2), (911.5, 43.2)],
                           "161555": [(199.5, 383.5), (228.7, 381.3), (309.8, 378.0), (358.4, 375.1), (472.0, 367.6), (536.9, 364.1), (601.7, 359.2), (666.6, 354.0), (731.5, 348.2), (776.9, 344.3)],
                           "162035": [(252.4, 602.6), (284.9, 628.6), (317.3, 657.1), (349.8, 686.3), (382.2, 714.5), (414.6, 742.8), (447.1, 772.0), (479.5, 801.5), (512.0, 829.7), (544.4, 858.9), (576.9, 885.5), (609.3, 912.4), (641.7, 938.4)]},
    "cover_edge_driver": {"161614": [(634.8, 372.6), (700.3, 374.6), (746.9, 376.4), (856.4, 379.4), (909.3, 380.2)],
                          "161611": [(550.7, 464.8), (586, 467.3), (659, 472.1)],
                          "161812": [(676.4, 304.5), (677.6, 334.5), (679.6, 374.5)],
                          "161658": [(210, 243), (220, 235.5), (230, 228.3), (240, 220.8), (250, 213), (260, 205.7), (270, 198.5), (280, 191.3), (290, 184.5), (300, 178), (310, 171.2), (320, 164.5), (330, 157.5), (340, 149.5), (349, 141)],
                          "161808": [(1221.4, 151), (1222.7, 160.1), (1226.5, 170.1), (1228.8, 180), (1231, 190), (1234.3, 200), (1236.8, 210), (1239.4, 220), (1241.9, 229.6)],
                          "161810": [(976.7, 220.4), (981.7, 240), (985.1, 252.6), (991.1, 286.2), (994.5, 298.3), (996.5, 311.7)],
                          "151056": [(458.3, 453.3), (510.1, 454.5), (529, 455.3)],
                          "151054": [(507, 204.3), (535.2, 207.3), (560.3, 210)],
                          "151046": [(740.4, 419.1), (829.9, 418.8)]},
}
# the edge of the belt's guide disc, seen between the valve cover and the timing cover
GUIDE_RIM = {"161555": [(1018.7, 0), (1024.7, 25), (1029.6, 50), (1031, 75), (1031.7, 100), (1030.8, 125), (1028.7, 150), (1025, 175), (1020.8, 200), (1015, 225), (1006.7, 245)],
             "151107": [(513.2, 150), (512.3, 200), (511.3, 250)]}
# the crankshaft pulley from underneath: rear edge of its rim, both edges of the rear belt, next edge of the rim
PULLEY = {"161923": [[(86.7, 103.3), (100.0, 113.3), (116.7, 122.7), (133.3, 126.7), (150.0, 128.0), (183.3, 128.0), (216.7, 126.0), (250.0, 122.7), (283.3, 116.7), (316.7, 108.7), (350.0, 100.0)], [(173.3, 103.3), (233.3, 99.3), (290.0, 88.3), (346.7, 74.0), (396.7, 60.0)], [(100.0, 65.0), (143.3, 68.3), (200.0, 65.7), (250.0, 56.7), (300.0, 43.3), (350.0, 29.0), (400.0, 13.3)], [(53.3, 35.0), (100.0, 46.0), (143.3, 49.0), (200.0, 44.3), (250.0, 35.0), (300.0, 23.3), (350.0, 9.3)]],
          "161934": [[(1036.7, 100.7), (1050, 106.3), (1073.3, 117.3), (1093.3, 124.7), (1116.7, 136.3), (1150, 146.7), (1183.3, 155.3), (1216.7, 161.3), (1250, 165.3), (1283.3, 167.7), (1316.7, 168.7), (1350, 169), (1383, 168)], [(1150.0, 121.3), (1200.0, 132.0), (1250.0, 140.3), (1300.0, 144.7), (1350.0, 146.3)], [(1150.0, 83.7), (1200.0, 94.0), (1250.0, 102.0), (1300.0, 107.3), (1350.0, 109.0), (1393.3, 108.0)], [(1100.0, 53.0), (1150.0, 64.7), (1200.0, 77.3), (1250.0, 84.7), (1300.0, 91.3), (1350.0, 93.0)]]}
# The same flange edges and pulley, traced independently and partly in other photos for models/accessories.
SECOND = {
    "cover_edge_battery_2": ([[-.0782, .6648, 1.0841], [-.0745, .6982, 1.4827]], ["151105", "161547", "161553", "161622", "162035"]),
    "cover_edge_driver_2": ([[.0755, .6776, 1.0818], [.0834, .7004, 1.4812]], ["151046", "151054", "151056", "161611", "161614", "161658", "161808", "161812"]),
    "pulley_2": ([.0200, .3890, 1.6150], ["161923", "161934"]),
}


class Camera:
    """One photo's camera in the car's frame, in metres."""

    def __init__(self, row):
        turn = UPRIGHT.get(row["exifOrientation"], 0)
        width, height = row["width"], row["height"]
        if abs(turn) == 90:
            width, height = height, width
        scale = 1400 / max(width, height)
        self.size, self.focal, self.file = np.array([width, height]) * scale, row["focalPx"] * scale, row["file"]
        self.middle = self.size / 2
        position = np.array(row["position"])
        axes = (Rotation.from_quat(row["quaternion"]) * Rotation.from_euler("z", turn, degrees=True)).as_matrix()
        self.position = frame.level_to_car([position])[0]
        ways = frame.level_to_car(position + axes.T) - self.position
        self.turn = (ways / np.linalg.norm(ways, axis=1, keepdims=True)).T  # columns: right, up, backwards

    def project(self, points):
        local = (np.atleast_2d(points) - self.position) @ self.turn
        return self.middle + self.focal * np.stack([local[:, 0], -local[:, 1]], 1) / -local[:, 2:]

    def ray(self, pick):
        x, y = (np.asarray(pick) - self.middle) / self.focal
        way = self.turn @ [x, -y, -1]
        return way / np.linalg.norm(way)


def cameras():
    rows = json.loads((PUBLISHED / "private/photos/cameras.json").read_text())
    return {row["file"][9:15]: Camera(row) for row in rows}


def fit(off, guess, scale):
    """Least squares, starting with small steps."""
    guess = np.asarray(guess, float)
    return guess + least_squares(lambda v: off(guess + v), np.zeros(len(guess)), loss="soft_l1", x_scale=scale).x


def spot(picks, seen):
    """The point that fits all picks best."""
    a, b = np.zeros((3, 3)), np.zeros(3)
    for name, pick in picks.items():
        way = seen[name].ray(pick)
        across = np.eye(3) - np.outer(way, way)
        a, b = a + across, b + across @ seen[name].position
    off = lambda p: np.concatenate([seen[n].project(p)[0] - pick for n, pick in picks.items()])
    best = fit(off, np.linalg.solve(a, b), .01)
    return best, float(np.sqrt((off(best).reshape(-1, 2) ** 2).sum(1).mean()))


def beside(camera, curve, picks):
    """Pixels between picks and the picture of a curve."""
    line, out = camera.project(curve), []
    for pick in picks:
        d = line - pick
        i = min(max(int(np.argmin((d ** 2).sum(1))), 1), len(line) - 2)
        way = line[i + 1] - line[i - 1]
        out.append(d[i] @ [-way[1], way[0]] / np.linalg.norm(way))
    return np.array(out)


def edge(picks, seen, guess, ends):
    """A straight edge as its two ends at the given z."""
    z = np.linspace(*ends, 500)

    def curve(v):
        t = (z - z[0]) / (z[-1] - z[0])
        return np.stack([v[0] + t * (v[2] - v[0]), v[1] + t * (v[3] - v[1]), z], -1)

    off = lambda v: np.concatenate([beside(seen[n], curve(v), p) / np.sqrt(len(p)) for n, p in picks.items()])
    best = fit(off, guess, .005)
    return curve(best)[[0, -1]], float(np.sqrt((off(best) ** 2).sum() / len(picks)))


def circle(centre, radius, along, steps=1440):
    up = np.array([0, 1, 0]) - along[1] * along
    up /= np.linalg.norm(up)
    t = np.linspace(0, 2 * np.pi, steps)
    return centre + radius * (np.cos(t)[:, None] * np.cross(up, along) + np.sin(t)[:, None] * up)


def guide_disc(seen, along, guess):
    radius = S.timing.guide_radius / 1000
    off = lambda c: np.concatenate([beside(seen[n], circle(c, radius, along), p) for n, p in GUIDE_RIM.items()])
    best = fit(off, guess, .01)
    return best, float(np.sqrt((off(best) ** 2).mean()))


def pulley(seen, along, guess):
    """Centre of the rear edge of its rim, and the rear belt's place, width and radius.

    Both photos were taken from nearly the same place, so the rim's radius has to be given. The belts seen from above
    show that the photos from underneath sit about 11 mm too far back, so only the height and the side are used."""
    radius = S.crank_pulley.diameter / 2000

    def off(v):
        centre, rear, belt, wide, front = v[:3], *v[3:]
        rings = ((0, radius), (rear, belt), (rear + wide, belt), (rear + wide + front, radius))
        return np.concatenate([beside(seen[n], circle(centre + z * along, r, along), p) / np.sqrt(len(p)) for n, bands in PULLEY.items() for (z, r), p in zip(rings, bands)])
    best = fit(off, [*guess, .006, .078, .010, .005], [.01, .01, .01, .002, .005, .002, .002])
    return best, float(np.sqrt((off(best) ** 2).sum() / 8))


def main():
    seen, found = cameras(), {}
    for name, picks in PICKS.items():
        found[name] = (*spot(picks, seen), sorted(picks))
    for name, x in (("cover_edge_battery", -.076), ("cover_edge_driver", .080)):
        found[name] = (*edge(EDGES[name], seen, [x, .67, x, .70], (1.09, 1.48)), sorted(EDGES[name]))
    along = found["flange_bolt_2_rear"][0] - found["flange_bolt_4_rear"][0]
    along /= np.linalg.norm(along)
    found["guide_disc"] = (*guide_disc(seen, along, [0, .75, 1.53]), sorted(GUIDE_RIM))
    wheel, error = pulley(seen, along, [.018, .385, 1.61])
    found["pulley"] = (wheel[:3], error, sorted(PULLEY))
    print("pulley: rim behind the rear belt %.1f, belt radius %.1f and width %.1f (shop listing G101225: 10), rim in front of it %.1f mm" % tuple(1000 * wheel[3:]))
    lines = []
    for name, (value, *error, photos) in {**found, **SECOND}.items():
        note = f"{error[0]:.1f} px off" if error else "second measurement, by models/accessories"
        print(f"{name:22} {note} in {len(photos)} photos  {np.round(1000 * np.asarray(value), 1).tolist()}")
        entry = {"value": np.round(value, 4).tolist(), "unit": "m, car frame", "source": "measured in the photos " + ", ".join(photos), "note": note}
        lines.append(f'  "{name}": {json.dumps(entry)}')
    path = HERE / "dimensions.json"
    text = re.sub(r'"scan": \{.*\}\s*\}\s*$', lambda _: '"scan": {\n' + ",\n".join(lines) + "\n}\n}\n", path.read_text(), flags=re.S)
    json.loads(text)
    path.write_text(text)


if __name__ == "__main__":
    main()
