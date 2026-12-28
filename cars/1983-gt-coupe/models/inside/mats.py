"""Moulded rubber floor mats. Dimensions in millimetres, as in console.py."""
import numpy as np

import measurements as M
from console import floor_y
from part import Part
from shapes import box, loft, merge, unit

SOURCE = "Estimated from the footwells in 162255, 162257, 162319, 162320 and the rear tunnel in 162442"


def tread(left, right, low, high, y):
    """Two families of diagonal ribs. Clip each ridge to the moulded border."""
    for direction in (-1, 1):
        for intercept in np.arange(low - (right - left), high, M.MAT_PITCH):
            a, b = max(0, low - intercept), min(right - left, high - intercept)
            if b - a < 3:
                continue
            def section(t):
                x = left + t if direction > 0 else right - t
                z = intercept + t
                return [(x + direction * d, y + h, z - d) for d, h in ((-1.4, 0), (0, 2.2), (1.4, 0))]
            rows = [section(a), section(b)]
            yield loft(rows[::-direction], caps=False, closed_rows=False)


def incline(mesh, start, end):
    """Lay this section on the ramp between two stations on the carpet."""
    h = floor_y(300, start)
    slope = (floor_y(300, end) - h) / (end - start)
    return merge(mesh).moved(np.array([[1, 0, 0], [0, 1, slope], [0, 0, 1]]), (0, h - M.MAT_FRONT[-1] - start * slope, 0))


def mat(front):
    x0, x1, z0, z1, floor = M.MAT_FRONT if front else M.MAT_REAR
    y = floor + 5
    end = 620 if front else z1
    pieces = [box(x0, x1, y - 4, y, z0, end)]
    pieces.extend(tread(x0 + 9, x1 - 9, z0 + 9, end - 9, y))
    for x in (x0, x1 - 6):
        pieces.append(box(x, x + 6, y, y + 3, z0, end))
    for z in (z0, end - 6):
        pieces.append(box(x0 + 6, x1 - 6, y, y + 3, z, z + 6))
    if front:
        # Smooth heel panel and the tongue that climbs the toe board.
        pieces.append(box(x0 + 53, x1 - 53, y + 2.3, y + 3.5, 341, 570))
        for a, b in ((end, 740), (740, z1)):
            tongue = merge(box(x0, x1, y - 4, y, a, b), *tread(x0 + 9, x1 - 9, a, b, y))
            pieces.append(incline(tongue, a, b))
    return merge(*pieces)


def bridge():
    half, a, b = M.MAT_BRIDGE
    rows = []
    # Follow the carpet mesh through the steep shoulder of the tunnel.
    stations = np.array([0, 20, 40, 60, 74, 88, 104, 112, 120, 134, 146, half])
    for x in np.r_[-stations[:0:-1], stations]:
        y = floor_y(x, b) + 6
        rows.append([(x, y, a), (x, y, b), (x, y - 4, b), (x, y - 4, a)])
    pieces = [loft(rows)]
    # Short lengths of rib follow the shoulders without cutting across the curve.
    for start, end in ((-134, -104), (-104, -74), (-74, -40), (-40, 0), (0, 40), (40, 74), (74, 104), (104, 134)):
        y = floor_y(start, b) + 6
        slope = (floor_y(end, b) + 6 - y) / (end - start)
        ribs = merge(*tread(start, end, a + 3, b - 3, y))
        pieces.append(ribs.moved(np.array([[1, 0, 0], [slope, 1, 0], [0, 0, 1]]), (0, -start * slope, 0)))
    return merge(*pieces)


def script(x, y, z):
    """Raised italic Taunus, traced as strokes in the panel in 162319."""
    strokes = [
        [(0, 23), (61, 23)], [(24, 23), (3, 0)],
        [(29, 11), (24, 14), (17, 10), (12, 3), (14, 1), (20, 3), (30, 14), (21, 2), (23, 1), (29, 4)],
        [(38, 14), (29, 3), (30, 1), (35, 2), (49, 14), (39, 1), (43, 2), (56, 14), (47, 1)],
        [(51, 6), (63, 14), (66, 13), (57, 2), (60, 1), (66, 5)],
        [(74, 14), (65, 3), (66, 1), (71, 2), (85, 14), (75, 1), (79, 1), (96, 14), (93, 4), (89, 1), (82, 3)],
    ]
    pieces = []
    for path in strokes:
        p = np.array(path, float) - [48, 11]
        u = unit(np.gradient(p, axis=0))
        side = np.stack([-u[:, 1], u[:, 0]], 1)
        rows = [[(x - a, y + h, z + b) for d, h in ((-1.6, 0), (0, 1.2), (1.6, 0))
                 for a, b in [point + d * normal]] for point, normal in zip(p, side)]
        pieces.append(loft(rows[::-1], caps=False, closed_rows=False))
    return merge(*pieces)


def parts():
    for side, es, sign in (("left", "izquierda", 1), ("right", "derecha", -1)):
        for pos, label in (("front", "delantera"), ("rear", "trasera")):
            shape = mat(pos == "front")
            yield Part(f"floor-mat-{pos}-{side}", f"{side.title()} {pos} floor mat", f"Alfombra de goma {label} {es}",
                       shape if sign > 0 else shape.mirrored(), "black rubber", "estimated", SOURCE)
    yield Part("floor-mat-bridge", "Rear tunnel mat", "Alfombra del túnel trasero", bridge(), "black rubber", "estimated", SOURCE)
    w, h = M.MAT_BADGE
    for name, es, x, y, z in (("left", "izquierda", 420, 246, 797), ("right", "derecha", -420, 246, 797), ("bridge", "central", 0, 376, -380)):
        panel = box(x - w / 2, x + w / 2, y, y + 2, z - h / 2, z + h / 2)
        lettering = script(x, y + 2, z)
        if name != "bridge":
            panel, lettering = (incline(piece, 740, M.MAT_FRONT[3]) for piece in (panel, lettering))
        yield Part(f"mat-panel-{name}", "Mat badge backing, " + name, "Placa de alfombra " + es, panel, "black plastic", "estimated", SOURCE)
        yield Part(f"mat-script-{name}", "Taunus lettering, " + name, "Inscripción Taunus " + es, lettering, "red plastic", "estimated", SOURCE)
