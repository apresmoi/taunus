"""Small electrical parts behind the dashboard and elsewhere, and the demister ducts."""
import numpy as np

import measurements as M
from part import Part
from shapes import (Frame, box, cylinder, hull, join, loft, merge, plate, rect, screw, slot, smooth, tube, unit, vec)


def hung(spot):
    """A frame for things that hang from a shelf: z down, x to the driver's side."""
    return Frame(spot, x=(1, 0, 0), z=(0, -1, 0))


def flasher():
    can = join(cylinder(15.5, 3, 46, 28, 1.5), cylinder(16.4, 3, 6, 28), box(-7.4, -6.4, -3, 3, 45, 54), box(5, 6, -3, 3, 45, 54))
    clip = join(box(-17, 17, -13, 13, 0, 1.4), *[box(s * 16.4, s * 17.8, -9, 9, 0, 15) for s in (-1, 1)])
    return hung(M.FLASHER).put(join(can, clip))


def small_relay(wide, deep, high, pins):
    """A relay in its can: body, tab with a hole, and blades below."""
    body = join(box(-wide / 2, wide / 2, -deep / 2, deep / 2, 2, high, 2.4), box(-wide / 2 - .8, wide / 2 + .8, -deep / 2 - .8, deep / 2 + .8, high - 5, high - 2))
    blades = [box(x - 3, x + 3, y - .4, y + .4, high - 1, high + 9) for x, y in pins]
    return join(body, *blades)


def wiper_relay():
    tab = plate(rect(-9, 9, -30, 10, 3) - slot((0, -23), (0, -20), 2.6), 0, 1.6)
    return hung(M.WIPER_RELAY).put(join(small_relay(32, 28, 34, [(-9, -7), (9, -7), (-9, 7), (9, 7), (0, 0)]), tab))


def window_relay():
    frame = Frame(M.WINDOW_RELAY, x=(0, 0, 1), z=(0, -1, 0))
    tab = plate(rect(-10, 10, -10, 34, 3) - slot((0, 26), (0, 28), 3), 0, 1.6)
    return frame.put(join(small_relay(34, 30, 38, [(-9, -7), (9, -7), (-9, 7), (9, 7)]), tab))


def horn_relay():
    frame = hung(M.HORN_RELAY)
    body = box(-15, 15, -24, 24, 3, 25, 2)
    ears = plate(rect(-9, 9, -35, 35, 4) - slot((0, -29), (0, -29.1), 2.7) - slot((0, 29), (0, 29.1), 2.7), 1, 4)
    blades = [box(14, 25, y - 3.4, y + 3.4, z - .5, z + .5) for y, z in ((-13, 9), (0, 18), (13, 9))]
    return frame.put(merge(join(body, ears, *blades), *[screw(4.4, 2.4).translate((0, y, 0)).rotate((180, 0, 0)).translate((0, 0, 1)) for y in (-29, 29)]))


def plate_lamp():
    """A wedge-shaped lamp that shines forward and up onto the number plate, with the two legs that clip it into the bumper."""
    _, _, _, w, h, d = M.PLATE_LAMP
    base, top = w / 2, w / 2 - 6
    body = hull(box(-base, base, 0, 2, -d / 2, d / 2 - 4), box(-top, top, h - 6, h, -d / 2 + 13, d / 2 - 8, 2), box(-base + 1, base - 1, 2, 7, -d / 2 + 1, d / 2 - 4, 1.5))
    window = hull(box(-top + 1, top - 1, 4, h - 5, d / 2 - 8, d / 2 - 1.5, 1), box(-top + 1, top - 1, 4, 8, d / 2 - 6, d / 2 + .5, 1))
    legs = [box(s * 14 - 3, s * 14 + 3, -20, .5, -5, 5, 1) for s in (-1, 1)]
    wire = tube(smooth([(0, 1, 0), (2, -14, 2), (10, -26, 8), (12, -40, 20)], 4), 2.2, 8)
    return merge(join(body, *legs, box(-18, 18, -8, .5, -9, 9, 1)), window, wire)


# --- Demister ducts --------------------------------------------------------------------------------------------------------------
def demister(d):
    """A flat nozzle that widens to a slit under the windscreen, and the folded hose that feeds it from the heater box."""
    x0, x1 = d["slit"]
    z0, z1 = d["z"]
    neck, foot, side = vec(*d["neck"]), vec(*d["foot"]), np.sign(x1 - x0)
    rows = []
    for t in np.linspace(0, 1, 9):
        y = d["top"] + (neck[1] - d["top"]) * t
        wide = 1 - t ** 1.6                                     # the drawing's concave shoulders
        a = (x0 + x1) / 2 * wide + neck[0] * (1 - wide)
        half = abs(x1 - x0) / 2 * (1 - t) ** 1.25 + 31 * (1 - (1 - t) ** 1.25)
        z = (z0 + z1) / 2 * (1 - t) + neck[2] * t
        deep = (z1 - z0) / 2 * (1 - t) + 17 * t
        r = min(deep * .95, half)
        rows.append([(a + side * p, y, z + q) for p, q in rounded_ring(half, deep, r)])
    outer = loft(rows)
    way = smooth([neck + vec(0, 3, 0), *[vec(*p) for p in d["way"]], foot], 5)
    size = np.linspace(0, 1, len(way))
    ribs = 1 + .07 * np.cos(np.arange(len(way)) * np.pi)       # folds
    across = vec(1, 0, 0)
    hose = []
    for i, c in enumerate(way):
        along = unit(way[min(i + 1, len(way) - 1)] - way[max(i - 1, 0)])
        up = unit(np.cross(along, across))
        half, deep = 33 * ribs[i], (18 + 2 * size[i]) * ribs[i]
        hose.append([c + across * p * side + up * q for p, q in rounded_ring(half, deep, deep * .95)])
    lugs = [Frame((a, d["top"] - 26, z1 + 1), x=(1, 0, 0), y=(0, 1, 0)).put(plate(rect(-8, 8, -8, 8, 4) - slot((0, 0), (0, .1), 2.8), -3, 0)) for a in (x0 + (x1 - x0) * .16, x0 + (x1 - x0) * .84)]
    return merge(outer, loft(hose), *lugs)


def rounded_ring(half, deep, r, steps=4):
    from shapes import round_corners
    return round_corners([(-half, -deep), (half, -deep), (half, deep), (-half, deep)], r, steps)


def parts():
    hidden = "hidden on this car; "
    yield Part("flasher-unit", "Flasher unit with its clip", "Destellador (intermitente de giro)", flasher(), "aluminium", "drawing", hidden + "shape and place from Ford's drawing, view F", [(196, "28"), (196, "29")])
    yield Part("wiper-relay", "Intermittent wiper relay", "Relé intermitente del limpiaparabrisas", wiper_relay(), "black plastic", "estimated", hidden + "Ford's drawing doesn't show its place", [(50, "22"), (197, "70")])
    yield Part("heated-window-relay", "Heated rear window relay", "Relé de luneta térmica", window_relay(), "aluminium", "drawing", hidden + "shape and place from Ford's drawing, view Y", [(197, "65")])
    yield Part("horn-relay", "Horn relay", "Relé de bocina", horn_relay(), "black plastic", "drawing", hidden + "shape and place from Ford's drawing, view H", [(196, "36"), (196, "37")])
    x, y, z = M.PLATE_LAMP[:3]
    for side, s in (("left", 1), ("right", -1)):
        yield Part(f"number-plate-lamp-{side}", f"Number plate lamp, {side}", f"Luz de patente {'izquierda' if s > 0 else 'derecha'}", plate_lamp, "dark grey plastic", "scan",
                   "on top of the rear bumper; measured in photos 162520 and 161503, 5 mm; its legs from the drawing", [(205, "15"), (205, "30")], id="number-plate-lamps", place=Frame((s * x, y, z), x=(1, 0, 0), y=(0, 1, 0)))
    yield Part("demister-duct-left", "Demister duct, left", "Conducto desempañador izquierdo", demister(M.DEMISTER), "black plastic", "drawing", hidden + "shape from Ford's drawing, fitted between heater box and windscreen", [(47, "29"), (47, "30")], id="demister-ducts")
    yield Part("demister-duct-right", "Demister duct, right", "Conducto desempañador derecho", demister(M.DEMISTER_RIGHT), "black plastic", "drawing", hidden + "shape from Ford's drawing, fitted between heater box and windscreen", [(47, "29"), (47, "30")], id="demister-ducts")
