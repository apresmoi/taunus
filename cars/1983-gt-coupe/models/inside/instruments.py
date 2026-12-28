"""The instruments: lens, housing, the four gauges with their scales and needles, warning lamps, printed circuit, bulbs, regulator,
and the cable of the speedometer. They are drawn on the grey front plate: u to the right as the driver sees it, v up, w towards the driver."""
import numpy as np

import measurements as M
from part import Part, sliding, turning
from room import FACE
from shapes import (Frame, Manifold, box, cylinder, disc, grown, join, merge, outline, plate, rect, smooth, tube, turned, unit, vec)

uv = FACE.uv
SPEED, TACHO, MIDDLE = ((*uv(x, y), r) for x, y, r in (M.SPEEDOMETER, M.TACHOMETER, M.MIDDLE_DIAL))
DIAL = -M.DIAL_BEHIND
WAY_BACK = -FACE.axes[:, 2]


def lamp_spots():
    return [uv(x, M.LAMPS_Y) for x in M.LAMPS_X]


def lamp_window(spot, more=0.):
    w, h = M.LAMP_SIZE
    return rect(spot[0] - w / 2 - more, spot[0] + w / 2 + more, spot[1] - h / 2 / .8827 - more, spot[1] + h / 2 / .8827 + more, 1.2)


def face_outline():
    (a, c), (b, d) = uv(M.FACE_X[1], M.FACE_Y[0]), uv(M.FACE_X[0], M.FACE_Y[1])
    return rect(a, b, c, d, 4)


# --- What is in front -----------------------------------------------------------------------------------------------------
def wall(points, x0, x1):
    """A wall seen from the side: (z, y) points, from x0 to x1."""
    return Frame((max(x0, x1), 0, 0), x=(0, 0, 1), y=(0, 1, 0)).put(plate(outline(points), 0, abs(x1 - x0)))


def housing():
    face = face_outline() - disc(SPEED[2], SPEED[:2], 40) - disc(TACHO[2], TACHO[:2], 40) - disc(MIDDLE[2], MIDDLE[:2], 36)
    for spot in lamp_spots():
        face = face - lamp_window(spot)
    front = [plate(face, -2.4, 0)]
    front += [plate(disc(r + 2.2, (u, v), 40) - disc(r - .2, (u, v), 40), -4, 1.6, .8, steps=1) for u, v, r in (SPEED, TACHO, MIDDLE)]
    front += [plate(lamp_window(s, 1.6) - lamp_window(s, 0), -1, 1) for s in lamp_spots()]
    u, v, r = MIDDLE
    front.append(plate(rect(u - M.SMALL_DIAL["strip"], u + M.SMALL_DIAL["strip"], v - r, v + r) ^ disc(r + 1, (u, v), 36), M.SMALL_DIAL["back"] + .2, M.SMALL_DIAL["front"]))
    back = plate(grown(face_outline(), 1.5) - grown(face_outline(), -.6), -27, -1.4)
    # the tunnel from the opening of the wood panel to the front plate
    near = [(M.WINDOW[k] + q, y, z) for k, q in ((1, .4), (0, -.4)) for y, z in ((809.4, 505.6), (910.4, 538.8))]            # just behind the wood panel
    u0, v0, u1, v1 = face_outline().bounds()
    far = FACE(np.array([(u, v, -.6) for u in (u0, u1) for v in (v0, v1)], float))
    middle, shift = far.mean(0), WAY_BACK * 6
    grow = lambda corners, k: (np.array(corners) - middle) * [k, k, 1] + middle
    tunnel = Manifold.hull_points(np.vstack([grow(near, 1.02), grow(far, 1.02)])) - Manifold.hull_points(np.vstack([np.array(near) - shift, near, far, far + shift]))
    return merge(FACE.put(join(*front, back)), tunnel)


def lens():
    """A clear sheet that bends back towards the top, so that it doesn't mirror the windows."""
    line = smooth([(508, 809.5), (524, 819), (547, 842), (566, 868), (579.5, 893)], 9)
    way = unit(np.gradient(line, axis=0))
    back = line + np.c_[way[:, 1], -way[:, 0]] * 1.5
    return wall(np.vstack([line, back[::-1]]), M.FACE_X[0] + .4, M.FACE_X[1] - .6)


def reset_knob():
    u, v = uv(*M.RESET_KNOB[:2])
    return FACE.put(join(cylinder(2.7, -26, M.RESET_KNOB[2] - 3, 14), cylinder(3.4, M.RESET_KNOB[2] - 12, M.RESET_KNOB[2], 14, .8)).translate((u, v, 0)))


# --- Gauges ------------------------------------------------------------------------------------------------------------------
def round_gauge(dial, deep, neck):
    """A dial with its works in a can behind it."""
    u, v, r = dial
    rim = plate(disc(r + 1.6, (0, 0), 40) - disc(r + .3, (0, 0), 40), DIAL - 1.4, -2.7)
    body = [cylinder(r + 1.4, DIAL - 1.4, DIAL, 40), rim, cylinder(r - 3, DIAL - deep, DIAL - 1.2, 36, 1.5), cylinder(4.6, DIAL - 1, DIAL + 4.6, 20, 1)]
    if neck:
        body += [cylinder(12, DIAL - deep - 12, DIAL - deep + 1, 24), cylinder(8.5, DIAL - deep - 24, DIAL - deep - 11, 20)]
    else:
        body += [cylinder(2, DIAL - deep - 9, DIAL - deep + 1, 10).translate((17 * np.cos(a), 17 * np.sin(a), 0)) for a in (.5, 2.6, 4.7)]
    return join(*body).translate((u, v, 0))


def speedometer():
    body = round_gauge(SPEED, 26, True)
    for up, wide, high, _ in M.COUNTERS:                        # windows of the two counters
        body = body - box(SPEED[0] - wide / 2, SPEED[0] + wide / 2, SPEED[1] + up - high / 2 - .8, SPEED[1] + up + high / 2 + .8, DIAL - .8, DIAL + 1)
    return FACE.put(body)


def half_gauge(side):
    """Fuel (side -1) and temperature (1) share the round window: a plate each, and beside it the dark slot in which the needle moves."""
    u, v, r = MIDDLE
    d = M.SMALL_DIAL
    half = lambda a: disc(r + 1, (u, v), 40) ^ rect(*sorted((u + side * a, u + side * 60)), v - 60, v + 60)
    works = [cylinder(12.5, DIAL - 22, d["back"], 28, 1).translate((u + side * 15.5, v, 0)), *[cylinder(2, DIAL - 31, DIAL - 21, 10).translate((u + side * 15.5, v + q, 0)) for q in (-7, 7)]]
    return FACE.put(join(plate(half(.6), d["back"] - 1.4, d["back"]), plate(half(d["plate"]), d["front"] - 1.4, d["front"], .5), plate(half(d["plate"]) - half(d["plate"] + 1.4), d["back"] - 1, d["front"] - 1), *works))


# --- Print and needles ----------------------------------------------------------------------------------------------------------
STROKES = {   # digits and letters as lines in a box one high and .6 wide
    "0": [(0, 0), (.6, 0), (.6, 1), (0, 1), (0, 0)], "1": [(.1, .75), (.35, 1), (.35, 0)], "2": [(0, 1), (.6, 1), (.6, .52), (0, .48), (0, 0), (.6, 0)],
    "3": [(0, 1), (.6, 1), (.6, 0), (0, 0)], "4": [(.45, 0), (.45, 1), (0, .3), (.65, .3)], "5": [(.6, 1), (0, 1), (0, .55), (.6, .5), (.6, 0), (0, 0)],
    "6": [(.6, 1), (0, 1), (0, 0), (.6, 0), (.6, .52), (0, .52)], "7": [(0, 1), (.6, 1), (.2, 0)], "8": [(0, .52), (0, 1), (.6, 1), (.6, 0), (0, 0), (0, .52), (.6, .52)],
    "9": [(.6, .48), (0, .48), (0, 1), (.6, 1), (.6, 0), (0, 0)], "k": [(0, 0), (0, 1), (0, .4), (.5, .8), (.2, .5), (.55, 0)], "m": [(0, 0), (0, .7), (.35, .7), (.35, 0), (.35, .7), (.7, .7), (.7, 0)],
    "/": [(0, 0), (.5, 1)], "h": [(0, 1), (0, 0), (0, .6), (.5, .6), (.5, 0)], "r": [(.1, 0), (.1, .7), (.1, .6), (.45, .7)], "i": [(.3, 0), (.3, .7)], "n": [(0, 0), (0, .7), (.5, .7), (.5, 0)], "x": [(0, 0), (.5, .7), (.25, .35), (0, .7), (.5, 0)], "V": [(0, 1), (.3, 0), (.6, 1)]}
EXTRA = {"3": [(.15, .52), (.6, .52)]}


def line_of(points, wide):
    """A thin printed line."""
    out = None
    for a, b in zip(points, points[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = unit(b - a) * wide / 2
        n = vec(-d[1], d[0])
        piece = outline([a - d - n, b + d - n, b + d + n, a - d + n])
        out = piece if out is None else out + piece
    return out


def printed(text, middle, high, wide=.16, pitch=None):
    """A word as an outline, centred on a spot."""
    pitch, out = pitch or high * .86, None
    left = middle[0] - (pitch * len(text) - high * .26) / 2
    for i, letter in enumerate(text):
        for points in (STROKES[letter], EXTRA.get(letter)):
            if points:
                piece = line_of([(left + i * pitch + a * high, middle[1] + (b - .5) * high) for a, b in points], wide * high)
                out = piece if out is None else out + piece
    return out


def tick(dial, angle, inner, outer, wide):
    a = np.radians(angle)
    way = vec(np.cos(a), np.sin(a))
    return line_of([np.array(dial[:2]) + way * inner, np.array(dial[:2]) + way * outer], wide)


def scales():
    flat = []
    speed, revs = (lambda v, line=np.array(line, float).T: np.interp(v, *line) for line in (M.SPEED_SCALE, M.REVS_SCALE))
    for dial, angle, steps, long in ((SPEED, speed, np.arange(0, 201, 10), 20), (TACHO, revs, np.arange(0, 70.1, 2.5), 10)):
        for v in steps:
            wide = 1.6 if v % long == 0 else 1.5 if v % 5 == 0 and dial is TACHO else .9
            flat.append(tick(dial, angle(v), 38.6 if v % long == 0 else 40.4, 43, wide))
        for v in range(0, int(steps[-1]) + 1, long):
            a = np.radians(angle(v))
            flat.append(printed(str(v), (dial[0] + 33.4 * np.cos(a), dial[1] + 33.4 * np.sin(a)), 4.8))
    flat += [printed("km/h", (SPEED[0], SPEED[1] - 26.8), 3.2), printed("x100", (TACHO[0], TACHO[1] - 27.3), 3.2), printed("r/min", (TACHO[0], TACHO[1] - 31.4), 3.2)]
    out = [plate(s, DIAL - .3, DIAL + .35) for s in flat]
    for (up, _, high, pitch), word in zip(M.COUNTERS, ("58285", "0696")):                         # as they stood in the photos
        out.append(plate(printed(word, (SPEED[0] + high * .2, SPEED[1] + up), high, .13, pitch), DIAL - 1, DIAL - .5))
    # signs: fuel pump, thermometer, and those of the five lamps
    front = M.SMALL_DIAL["front"]
    u, v = MIDDLE[0] - 23.6, MIDDLE[1]
    pump = (rect(u - 2.6, u + 1.2, v - 3.6, v + 3.8, .5) - rect(u - 1.7, u + .3, v + .8, v + 2.8)) + line_of([(u + 1.4, v + 2.6), (u + 3, v + 1.4), (u + 3, v - 2.6)], .8)
    u, v = MIDDLE[0] + 23.6, MIDDLE[1] + 1
    heat = line_of([(u, v - 1.6), (u, v + 4.4)], 1.3) + disc(1.5, (u, v - 1.6), 10) + line_of([(u + .4, v + 3.6), (u + 2.2, v + 3.6)], .7) + line_of([(u + .4, v + 1.6), (u + 2.2, v + 1.6)], .7)
    heat = heat + line_of([(u - 4, v - 4), (u - 1.6, v - 3.4), (u + 1.6, v - 4), (u + 4, v - 3.4)], .8)
    out += [plate(pump, front - .3, front + .35), plate(heat, front - .3, front + .35)]
    out += [plate(sign(k).translate((s[0], s[1] - 1.5)), LAMP - .2, LAMP + .4) for k, s in enumerate(lamp_spots())]
    return FACE.put(merge(*out))


def sign(k):
    if k in (0, 4):
        s = -1 if k == 0 else 1
        return outline([(s * 4, 0), (s * .4, 3.4), (s * .4, 1.4), (-s * 3.6, 1.4), (-s * 3.6, -1.4), (s * .4, -1.4), (s * .4, -3.4)][::s])
    if k == 1:                                                  # oil can
        return outline([(-3.2, -2), (2, -2), (4.6, 1.8), (3.6, 1.8), (1.6, .2), (-3.2, .2)]) + line_of([(-1.6, .2), (-1.6, 1.8)], .8) + line_of([(-3.4, 1.9), (.2, 1.9)], .8)
    if k == 2:                                                  # high beam
        lamp = disc(2.8, (1, 0), 16) ^ rect(1, 6, -3, 3)
        return lamp + join_lines([[(-4, q), (.2, q)] for q in (-2.2, -.75, .75, 2.2)], .7)
    case = rect(-4, 4, -2.6, 1.8, .4) - rect(-3.2, 3.2, -1.8, 1)                      # battery
    return case + rect(-3, -1.4, 1.6, 2.8) + rect(1.4, 3, 1.6, 2.8) + line_of([(-2.6, -.4), (-1, -.4)], .6) + line_of([(1, -.4), (2.6, -.4)], .6)


def join_lines(lines, wide):
    out = None
    for points in lines:
        out = line_of(points, wide) if out is None else out + line_of(points, wide)
    return out


def needle(dial, angle, length, height=DIAL + 3.4):
    a = np.radians(angle)
    way, side = vec(np.cos(a), np.sin(a)), vec(-np.sin(a), np.cos(a))
    c = np.array(dial[:2], float)
    return plate(outline([c - way * 9 - side * 1.5, c + way * length - side * .6, c + way * length + side * .6, c - way * 9 + side * 1.5]), height, height + .9)


def needles():
    u, v, r = MIDDLE
    back = M.SMALL_DIAL["back"]
    small = [plate(rect(*sorted((u + s * 6, u + s * 24)), v - 24.6, v - 23.2), back + .8, back + 1.6) for s in (-1, 1)]          # both at rest, at the lower end of their slots
    each = {"speed": needle(SPEED, *M.NEEDLE_SPEED), "revs": needle(TACHO, *M.NEEDLE_TACHO), "petrol": small[0], "water": small[1]}
    return {f"orange plastic @{mark}": FACE.put(shape) for mark, shape in each.items()}


# --- Lamps ---------------------------------------------------------------------------------------------------------------------
LAMP = -3.6


def lamp(spot):
    """A coloured window with the chamber behind it, where the bulb sits."""
    w, h = M.LAMP_SIZE[0], M.LAMP_SIZE[1] / .8827
    tile = plate(rect(-w / 2 - .8, w / 2 + .8, -h / 2 - .8, h / 2 + .8, 1), LAMP - 1.4, LAMP)
    chamber = plate(rect(-w / 2 - .8, w / 2 + .8, -h / 2 - .8, h / 2 + .8, 1) - rect(-w / 2 + .5, w / 2 - .5, -h / 2 + .5, h / 2 - .5, .6), -30, LAMP - 1.2)
    return FACE.put(join(tile, chamber).translate((*spot, 0)))


# --- Behind the gauges ------------------------------------------------------------------------------------------------------------
BACK = -30.                                                     # front of the rear housing
END = -M.CASE_DEEP


def bulb_spots():
    """Five bulbs stand behind the warning lamps, four light the dials."""
    return [tuple(s) for s in lamp_spots()] + [uv(x, y) for x, y in ((345, 880), (252, 880), (436, 872), (158, 872))]


def circuit():
    """The rear housing, with the printed circuit on its back."""
    shape = grown(face_outline(), 1.5)
    walls = plate(shape - grown(shape, -2), END + 1.4, BACK + 2)
    floor = shape - disc(13.5, SPEED[:2], 24)
    for spot in bulb_spots():
        floor = floor - disc(6.2, spot, 16)
    floor = plate(floor, END, END + 2)
    tracks = []
    spots = bulb_spots()
    u0, v0 = uv(300, 832)
    for k, spot in enumerate(spots):                            # one track from each bulb to the plug in the middle
        end = (u0 - 14 + 3.5 * k, v0)
        half = (spot[0], (spot[1] + v0) / 2 + (k % 3) * 2.4) if k < 5 else (spot[0], v0 + 18 + (k - 5) * 3)
        start = (spot[0], spot[1] + (7 if k < 5 else -7))
        tracks.append(join_lines([[start, half, (end[0], half[1]), end]], 1.8))
    copper = plate(tracks[0], END - .6, END + .2)
    copper = join(copper, *[plate(t, END - .6, END + .2) for t in tracks[1:]])
    plug = plate(rect(u0 - 18, u0 + 18, v0 - 5, v0 + 5, 1), END - 11, END + .2) - plate(rect(u0 - 16, u0 + 16, v0 - 3, v0 + 3), END - 12, END - 3)
    return FACE.put(merge(walls, floor, copper, plug))


def bulb():
    """A small bulb without a base, in a holder that you turn out. Its frame lies on the back of the circuit, w towards the driver."""
    glass = turned([(0, 20), (2.4, 19), (3.6, 16), (4.2, 11), (3, 6), (2.6, 1), (0, 1)], 10)
    holder = join(cylinder(5.8, -2.4, 3, 12), cylinder(8.6, -4.4, -2.2, 14), box(-1.6, 1.6, -7.6, 7.6, -11, -4.2, .8), box(-7.4, 7.4, -1.4, 1.4, 1.2, 2.6))
    return merge(glass, holder)


def regulator():
    """The small can that gives fuel and temperature gauge a steady voltage."""
    u, v = uv(226, 868)
    can = box(u - 16, u + 16, v - 9, v + 9, END - 15, END - 1.5, 1.8)
    return FACE.put(join(can, box(u - 20, u + 20, v - 5, v + 5, END - 2, END - .6), *[box(u + q - 2.6, u + q + 2.6, v - .5, v + .5, END - 24, END - 14) for q in (-10, 0, 10)]))


# --- Speedometer cable --------------------------------------------------------------------------------------------------------------
def cable():
    start = FACE(SPEED[0], SPEED[1], DIAL - 26 - 14)
    way = WAY_BACK
    end = vec(*M.SPEEDO_DRIVE)
    path = [start + way * 12, start + way * 40, *[vec(*p) for p in M.SPEEDO_CABLE], end + vec(30, 0, 0), end]
    line = smooth(path, 10)
    nut = Frame(start, z=way).put(join(cylinder(12.5, -2, 12, 20, 1), *[box(12, 13.4, -1.4, 1.4, -1, 11).rotate((0, 0, a)) for a in range(0, 360, 30)], cylinder(6, 11, 26, 16, 1.2)))
    foot = Frame(end + vec(24, 0, 0), z=(-1, 0, 0)).put(join(cylinder(9, 0, 22, 18, 1), cylinder(6, -14, 1, 16)))
    seal = vec(*M.SPEEDO_GROMMET)
    k = int(np.argmin(np.linalg.norm(line - seal, axis=1)))
    grommet = Frame(line[k], z=line[k + 1] - line[k - 1]).put(turned([(3.4, -9), (9, -8), (9, -2), (17, -2), (17, 2), (10, 3), (7, 12), (3.4, 13)], 24))
    return merge(tube(line, 3.6, 10), nut, foot, grommet)


def parts():
    see = "measured in up to nine photos, 1 to 4 mm"
    yield Part("instrument-lens", "Instrument lens", "Cristal del tablero", lens(), "clear plastic", "scan", "its bend and ends seen in three photos, 5 mm", [(59, "3"), (59, "4")])
    yield Part("instrument-housing", "Instrument housing, front", "Carcasa frontal del tablero", merge(housing(), reset_knob()), "dark grey plastic", "scan", see + "; with the reset knob of the trip counter", [(59, "5"), (59, "7")], id="instruments")
    yield Part("instrument-needles", "Needles of the instruments", "Agujas del tablero", needles(), "orange plastic", "scan", "speed and revs as they stood in the photos; fuel and temperature don't show there and are drawn at rest", [(59, "17"), (59, "22")], id="instruments",
               moves={"speed": turning(FACE, SPEED[:2], M.NEEDLE_SPEED[0], M.SPEED_SCALE), "revs": turning(FACE, TACHO[:2], M.NEEDLE_TACHO[0], [(v * 100, a) for v, a in M.REVS_SCALE]),
                      "petrol": sliding(FACE.way(0, 1, 0), M.SMALL_NEEDLES), "water": sliding(FACE.way(0, 1, 0), M.SMALL_NEEDLES)})
    yield Part("instrument-scales", "Printed scales and signs", "Escalas y símbolos del tablero", scales(), "white print", "scan", "places of the figures from the photos; the counters show what they showed on 24 December 2026", [(59, "14"), (59, "17"), (59, "22")], id="instruments")
    yield Part("speedometer", "Speedometer", "Velocímetro", speedometer(), "black plastic", "scan", see + "; its works from the drawing", [(59, "17"), (59, "18")])
    yield Part("fuel-gauge", "Fuel gauge", "Indicador de nivel de combustible", half_gauge(-1), "black plastic", "scan", see + "; its works from the drawing", [(59, "9")])
    yield Part("temperature-gauge", "Temperature gauge", "Indicador de temperatura", half_gauge(1), "black plastic", "scan", see + "; its works from the drawing", [(59, "11")])
    yield Part("tachometer", "Rev counter", "Taquímetro (cuentavueltas)", FACE.put(round_gauge(TACHO, 22, False)), "black plastic", "scan", see + "; its works from the drawing", [(59, "22")])
    spots = lamp_spots()
    for k, key, name, es, material, own in ((0, "indicator-lamp-left", "Indicator lamp, left", "Testigo de giro izquierdo", "green plastic", "indicator-lamp"),
                                            (1, "oil-pressure-lamp", "Oil pressure lamp", "Testigo de presión de aceite", "dark red plastic", ""),
                                            (2, "high-beam-lamp", "High beam lamp", "Testigo de luz alta", "blue plastic", ""),
                                            (3, "charge-lamp", "Charge lamp", "Testigo de carga", "dark red plastic", ""),
                                            (4, "indicator-lamp-right", "Indicator lamp, right", "Testigo de giro derecho", "green plastic", "indicator-lamp")):
        yield Part(key, name, es, lamp(spots[k]), material, "scan", "window measured in eight photos, 3 mm; its colour shows only when it is lit", [(59, "14")], id=own)
    yield Part("instrument-circuit", "Rear housing with printed circuit", "Carcasa posterior y circuito impreso", circuit(), "circuit board", "drawing", "outline of the front plate; depth and tracks from the drawing", [(59, "25")])
    bulbs = [Frame(FACE(*spot, END), y=FACE.axes[:, 1], z=FACE.axes[:, 2]).put(bulb()) for spot in bulb_spots()]
    yield Part("instrument-bulbs", "Instrument bulbs with holders, nine", "Lámparas del tablero con portalámparas, nueve", merge(*bulbs), "white plastic", "drawing",
               "nine of them [catalogue p. 61]: five stand behind the warning lamps, where the photos show their windows; the four for the dials are estimated", [(59, "27"), (59, "28")])
    yield Part("instrument-regulator", "Instrument voltage regulator", "Regulador de voltaje del tablero", regulator(), "zinc-plated steel", "drawing", "size and place from the drawing", [(59, "29")])
    yield Part("speedometer-cable", "Speedometer cable", "Cable (tripa) de velocímetro", cable(), "black rubber", "estimated", "both ends known: the speedometer and the drive on the gearbox of ../drivetrain; its way between them is hidden", [(59, "30"), (59, "31")])
