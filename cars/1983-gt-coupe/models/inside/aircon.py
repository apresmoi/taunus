"""The air conditioning's evaporator unit under the middle of the dashboard, and its controls in the console."""
import numpy as np

import measurements as M
from part import Part
from room import CONSOLE
from shapes import Frame, Manifold, Mesh, as_solid, ball, box, cylinder, disc, grown, join, loft, merge, outline, plate, rect, rod, smooth, tube, turned, unit, vec

H = M.AC_HOUSING
_lean = np.radians(M.AC_TILT)
UNIT = Frame((0, *M.AC_JOINT), x=(1, 0, 0), y=(0, np.cos(_lean), np.sin(_lean)))              # x across, y up and z back in the tilted unit


# --- Front --------------------------------------------------------------------------------------------------------------------
def section(line, x, inside=0.):
    """The front's section at x as points of the car. inside: moved that far into it, and open towards the housing."""
    p = np.array(line, float)
    if inside:
        on = unit(np.gradient(p, axis=0))
        p = p + np.c_[-on[:, 1], on[:, 0]] * inside
        p[[0, -1]] += np.array([np.cos(_lean), -np.sin(_lean)]) * 14
    return np.c_[np.full(len(p), x), p[:, 1], p[:, 0]]


def shell(x_left, inside=0.):
    """The front as a full body: a straight part, and the nose that turns to the passenger."""
    ends = list(M.AC_NOSE)
    straight = [section(M.AC_FRONT, x, inside) for x in (x_left, M.AC_FRONT_X[0] + inside)]
    nose = [section(M.AC_NOSE[x], x, inside) for x in ends]
    nose[-1][:, 0] += inside
    if inside:
        nose.insert(0, section(M.AC_NOSE[ends[0]], ends[0] + 8, inside))
    return join(as_solid(loft(straight)), as_solid(loft(nose)))


def quad(corners, out, back):
    """A block over four corners, from `back` behind them to `out` in front of them."""
    p = np.array(corners, float)
    n = unit(np.cross(p[1] - p[3], p[2] - p[0]))
    n = n * -np.sign(n[2])                                       # towards the driver
    return Manifold.hull_points(np.vstack([p + n * out, p - n * back]))


def face(corners):
    """A frame on four corners (top left, top right, bottom right, bottom left as the driver sees them), and the width and height there."""
    a, b, c, d = np.array(corners, float)
    across, up = (b - a + c - d) / 2, (a - d + b - c) / 2
    return Frame((a + b + c + d) / 4, x=across, y=up), np.linalg.norm(across), np.linalg.norm(up)


def front():
    (m0, m1, y0, y1), (v0, v1, w0, w1) = M.AC_MESH, M.AC_VENT
    whole = shell(M.AC_FRONT_X[1]) - shell(M.AC_FRONT_X[1] - 2.6, 2.4)
    whole = whole - box(m0, m1, y0, y1, 400, 516) - box(v0, v1, w0, w1, 400, 530) - quad(M.AC_OPENING, 30, 14)
    (za, ya), (zb, yb) = M.AC_POST                                # at the left end the post stands back behind rail and lip
    z = lambda y: za + (zb - za) * (y - ya) / (yb - ya)
    cut = outline([(400, w1), (z(w1), w1), (z(w0), w0), (400, w0)])
    return whole - Frame((180, 0, 0), x=(0, 0, 1), y=(0, 1, 0)).put(plate(cut, 0, 20))


def dimples(x0, x1, y0, y1, w, pitch=3.7):
    """The punched pattern: small pyramids in staggered rows."""
    nx, ny = int((x1 - x0) / pitch), max(1, int(round((y1 - y0) / (pitch * .8))))
    points, faces = [], []
    for j in range(ny):
        for i in range(nx - j % 2):
            c = np.array([(x0 + x1) / 2 + (i - (nx - 1 - j % 2) / 2) * pitch, (y0 + y1) / 2 + (j - (ny - 1) / 2) * pitch * .8])
            n = len(points) * 5
            points.append(np.vstack([np.c_[c + .95 * np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]), np.full(4, w - .05)], [[*c, w + .75]]]))
            faces += [(n, n + 1, n + 4), (n + 1, n + 2, n + 4), (n + 2, n + 3, n + 4), (n + 3, n, n + 4)]
    return Mesh(np.vstack(points), np.array(faces))


def grille():
    """The perforated band with its name strip, the plate that closes the left vent, and the louvre at the right end."""
    (m0, m1, y0, y1), (s0, s1, t0, t1, (w0, w1)) = M.AC_MESH, M.AC_NAME
    (za, ya), (zb, yb) = M.AC_FRONT[3], M.AC_FRONT[4]
    z = lambda y: za + (zb - za) * (y - ya) / (yb - ya)
    f, wide, high = face([(m1, y1, z(y1)), (m0, y1, z(y1)), (m0, y0, z(y0)), (m1, y0, z(y0))])
    c, k = (m0 + m1) / 2, high / (y1 - y0)
    u, v = lambda x: c - x, lambda y: (y - (y0 + y1) / 2) * k
    band = [plate(rect(-wide / 2 - 3, wide / 2 + 3, -high / 2 - 3, high / 2 + 3), -4.2, -2.6), plate(rect(u(s1), u(s0), v(t0), v(t1), .6), -2.8, -1.6)]
    pattern = [dimples(-wide / 2 + 1, wide / 2 - 1, v(t1) + 1, high / 2 - 1, -2.6), dimples(-wide / 2 + 1, wide / 2 - 1, -high / 2 + 1, v(t0) - 1, -2.6)]
    word = lettering("NIPPONDENSO", ((u(w0) + u(w1)) / 2, (v(t0) + v(t1)) / 2), abs(w1 - w0), 3.6, -1.7)
    out = [f.put(merge(join(*band), *pattern, word))]
    # left vent
    tr, br, bl, tl = M.AC_VENT_PLATE
    f, wide, high = face([tl, tr, br, bl])
    closed = join(plate(rect(-wide / 2 - 8, wide / 2 + 6, -high / 2 - 3, high / 2 + 4), -6, -4.6), plate(rect(-wide / 2, wide / 2, -high / 2, high / 2, 1), -5, 0), plate(rect(-wide / 2 + 5, wide / 2 - 1, -2.6, 2.6, .5), -1, .9))
    out.append(f.put(merge(closed, dimples(-wide / 2 + 1, wide / 2 - 1, 3.4, high / 2 - 1, 0), dimples(-wide / 2 + 1, wide / 2 - 1, -high / 2 + 1, -3.4, 0))))
    # louvre
    f, wide, high = face(M.AC_NOZZLE)
    frame = plate(rect(-wide / 2, wide / 2, -high / 2, high / 2, 1.2), -26, 0) - plate(rect(-wide / 2 + 1.6, wide / 2 - 1.6, -high / 2 + 1.6, high / 2 - 1.6, .8), -24, 1)
    vanes = [box(q - .7, q + .7, -high / 2 + 1, high / 2 - 1, -20, -.4) for q in (-wide / 6, wide / 6)]
    bars = [box(-wide / 2 + 1, wide / 2 - 1, q - .7, q + .7, -22, -10) for q in (high * .22, 0)]
    cheeks = [plate(rect(-wide / 2 - 7, wide / 2 + 7, -high / 2 - 5, high / 2 + 5) - rect(-wide / 2 + 1, wide / 2 - 1, -high / 2 + 1, high / 2 - 1), -9, -7)]
    return merge(*out, f.put(join(frame, *vanes, *bars, *cheeks)))


LETTERS = {"N": [(0, 0), (0, 1), (.6, 0), (.6, 1)], "I": [(.3, 0), (.3, 1)], "P": [(0, 0), (0, 1), (.6, 1), (.6, .5), (0, .5)], "O": [(0, 0), (.6, 0), (.6, 1), (0, 1), (0, 0)],
           "D": [(0, 0), (.45, 0), (.6, .2), (.6, .8), (.45, 1), (0, 1), (0, 0)], "E": [(.6, 0), (0, 0), (0, .5), (.5, .5), (0, .5), (0, 1), (.6, 1)], "S": [(0, 0), (.6, 0), (.6, .5), (0, .5), (0, 1), (.6, 1)]}


def lettering(text, middle, long, high, w):
    """A raised word, `long` from end to end."""
    from instruments import line_of
    pitch, flat = long / len(text), None
    for i, letter in enumerate(text):
        left = middle[0] - long / 2 + pitch * (i + .15)
        piece = line_of([(left + a * pitch / .85, middle[1] + (b - .5) * high) for a, b in LETTERS[letter]], .55)
        flat = piece if flat is None else flat + piece
    return plate(flat, w, w + .7)


# --- Housing --------------------------------------------------------------------------------------------------------------------
FAN_B, FAN_U, FAN_R = M.AC_FAN
FANS = ((H["x"][0] + 4, H["x"][0] + 106), (H["x"][1] - 106, H["x"][1] - 4))                       # x of the two round backs with the fans


def across(flat, x0, x1):
    """An outline of (b, u) points as a body of the unit from x0 to x1."""
    return Frame((x1, 0, 0), x=(0, 0, 1), y=(0, 1, 0)).put(plate(flat, 0, x1 - x0))


def hollow(by=0.):
    x0, x1 = H["x"]
    parts = [across(grown(outline(H["side"]), -by) if by else outline(H["side"]), x0 + by, x1 - by)]
    parts += [rod((a + by, FAN_U, FAN_B), (b - by, FAN_U, FAN_B), FAN_R + 8 - by, 40) for a, b in FANS]
    return join(*parts)


def housing(upper):
    (x0, x1), s0 = H["x"], H["strip"][0]
    walls = hollow() - hollow(2.4) - box(x0 + 5, x1 - 5, -41, 43, -10, 12)                        # open towards the front
    walls = walls - rod((FANS[0][1] - 1, FAN_U, FAN_B), (FANS[1][0] + 1, FAN_U, FAN_B), 32, 32)   # the motor stands between the fans
    for a, b in FANS:                                                                            # slots through which the fans take in air
        for x in (a, b):
            walls = walls - join(*[box(x - 4, x + 4, FAN_U - q, FAN_U + q, b_ - 1.6, b_ + 1.6) for b_, q in ((119, 30), (126, 27), (133, 20))])
    half = walls ^ (box(x0 - 20, x1 + 20, 0, 200, -100, 300) if upper else box(x0 - 20, x1 + 20, -200, -.3, -100, 300))
    if upper:
        strips = [box(x - 1.4, x + 1.4, s0, 2, 1.5, 111) for x in (x0 - .6, x1 + .6)]
        ribs = [box(x - 1.1, x + 1.1, 1, 50, 31.5, 111) for x in (x0 - .2, x1 + .2)]
        half = join(half, *strips, *ribs)
        return UNIT.put(merge(half, *[turned([(4.5, -.6), (8, -.6), (8, 1), (4.5, 1)], 20).transform(np.array([[1, 0, 0, x], [0, 0, 1, 52], [0, -1, 0, 60]])) for x in (x0 + 60, x1 - 60)]))
    drain = rod((x1 - 44, -58, 84), (x1 - 44, -78, 84), 6.5, 14)
    return UNIT.put(join(half, drain))


def brackets():
    out, (b, u) = [], M.AC_BRACKET["bolt"]
    shape = outline(M.AC_BRACKET["plate"], [3, 8, 10, 8, 8, 10, 4, 3])
    for s, x in ((-1, H["x"][0] - 1.4), (1, H["x"][1] + 1.4)):
        inner, outer = sorted((x, x + s * 1.8))
        tab = box(*sorted((x, x + s * 15)), 69.4, 71, 22, 80)
        tab, plate_ = (tab, shape) if s < 0 else (tab.translate((0, -13, 0)), shape ^ rect(0, 200, 0, 58))         # the left one ends below the ashtray's moulding
        side = Frame((x + s * 1.8, 0, 0), z=(s, 0, 0), y=(0, 1, 0))                                # looking at the unit's end
        w = lambda q: (-s * q[0], q[1], 0)
        bolt = join(cylinder(13, -.2, 1.4, 24), cylinder(7, 1, 6.6, 6)).translate(w((b, u)))
        flange = [join(cylinder(4.6, -1.2, 1.6, 12, .5)).translate(w(q)) for q in M.AC_SCREWS]
        caps = [Frame((x + s * 8, 71 if s < 0 else 58, q), z=(0, 1, 0)).put(cylinder(4.4, 0, 2.6, 12, .8)) for q in (36, 62)]
        out += [join(across(plate_, inner, outer), tab), side.put(merge(bolt, *flange)), *caps]
    return UNIT.put(merge(*out))


# --- Inside ---------------------------------------------------------------------------------------------------------------------
def core():
    """Fins on ten tubes that turn back at both ends; two of them come out at the left."""
    (x0, x1), (u0, u1), (b0, b1) = M.AC_CORE["x"], M.AC_CORE["u"], M.AC_CORE["b"]
    fins = [box(x, x + 1.6, u0, u1, b0, b1) for x in np.arange(x0, x1, 6.5)]
    ends = [box(x0 - 3, x0, u0 - 1, u1 + 1, b0 - 1, b1 + 1), box(x1, x1 + 3, u0 - 1, u1 + 1, b0 - 1, b1 + 1)]
    tubes, rows = [], [(u0 + 8 + 16 * i, b0 + 12 + 24 * j) for i in range(5) for j in range(2)]
    for u, b in rows:
        tubes.append(rod((x0 - 5, u, b), (x1 + 5, u, b), 4.2, 8))
    for x, s in ((x0 - 5, -1), (x1 + 5, 1)):
        for i in range(5):
            (u, b), (_, d) = rows[2 * i], rows[2 * i + 1]
            tubes.append(tube(smooth([(x, u, b), (x + s * 8, u, b + 4), (x + s * 11, u, (b + d) / 2), (x + s * 8, u, d - 4), (x, u, d)], 4), 4.2, 8))
    return UNIT.put(merge(*fins, *ends, *tubes))


def fan(x0, x1):
    """A fan wheel like a squirrel cage; it turns about the car's width."""
    r, w = FAN_R, x1 - x0
    ring = lambda a, b: turned([(r - 8, a), (r, a), (r, b), (r - 8, b)], 24)
    blades = [plate(outline([(r - 7.6, 0), (r - 4, 1.4), (r - .8, 4), (r - .8, 5), (r - 4.2, 2.5), (r - 7.6, 1)]), 1, w - 1).rotate((0, 0, a)) for a in np.arange(16) * 22.5]
    wheel = join(ring(0, 2.4), ring(w / 2 - 1.2, w / 2 + 1.2), ring(w - 2.4, w), *blades, plate(disc(r - 7, (0, 0), 24) - disc(4, (0, 0), 16), w / 2 - 1, w / 2 + 1), cylinder(9, w / 2 - 9, w / 2 + 9, 18) - cylinder(4, w / 2 - 10, w / 2 + 10, 16))
    return UNIT.put(Frame((x0, FAN_U, FAN_B), z=(1, 0, 0), y=(0, 1, 0)).put(wheel))


def motor():
    a, b = FANS[0][1], FANS[1][0]
    long, middle = b - a, (a + b) / 2
    f = Frame((middle, FAN_U, FAN_B), z=(1, 0, 0), y=(0, 1, 0))
    h = long / 2 - 5
    can = join(cylinder(28, -h, h, 32, 5), cylinder(30, -h + 22, -h + 27, 32), cylinder(30, h - 27, h - 22, 32), cylinder(12, -h - 4, h + 4, 20, 1.5), cylinder(3.9, -long / 2 - 66, long / 2 + 66, 14))
    wires = [tube(smooth([f(-22, 14, q), f(-34, 26, 2 + q), f(-30, 44, 12 + q)], 6), 1.5, 6) for q in (0, 6)]
    return UNIT.put(merge(f.put(can), *wires))


# --- What brings the refrigerant ------------------------------------------------------------------------------------------------------
VALVE = Frame(UNIT(H["x"][1] + 17, -22, 66), y=(1, 0, 0), z=UNIT.way(0, 1, 0))                      # outside the housing's left end; z up, y to the driver's side


def valve():
    """The expansion valve, with its head and the thin tube of its feeler."""
    block = join(box(-9, 9, -9, 9, -14, 14, 2), cylinder(7, 13, 22, 16), turned([(0, 22), (14, 22), (16, 25), (16, 28), (14, 31), (6, 32), (0, 32)], 24))
    nuts = [Frame((0, y, -4), z=(0, s, 0)).put(join(cylinder(7.2, 8, 16, 6), cylinder(4.6, 15, 22, 12))) for y, s in ((0, -1),)]
    feeler = tube(smooth([(0, 0, 32), (-10, 4, 42), (-24, 2, 38), (-28, -4, 24)], 5), 1.3, 6)
    return VALVE.put(merge(join(block, *nuts), feeler))


def ferrule(a, b, r):
    """An aluminium sleeve pressed onto the hose's end, with three rows of dimples round it."""
    a, b = vec(*a), vec(*b)
    f, long = Frame(a, z=b - a), np.linalg.norm(b - a)
    out = turned([(0, -.5), (r - .8, -.5), (r, .6), (r, long - 1), (r - 1.5, long), (0, long)], 20)
    pits = [ball((r * 1.13 * np.cos(q), r * 1.13 * np.sin(q), long * t), 2.1, 6) for q in np.arange(8) * np.pi / 4 + .2 for t in (.24, .5, .76)]
    return f.put(out - join(*pits))


def hose(way, r):
    return tube(smooth(way, 12), r, 12)


def hose_ends():
    """Both ferrules with the pipes and nuts that join them to valve and core."""
    a, b, r = vec(*M.AC_FERRULE[0]), vec(*M.AC_FERRULE[1]), M.AC_FERRULE[2]
    inlet = VALVE(0, 9, -4)
    small = smooth([b, b + (b - a) * .35, inlet + VALVE.way(0, 24, 0), inlet + VALVE.way(0, 8, 0)], 5)
    c = vec(*M.AC_SUCTION[-1])
    d = c + (b - a)
    outlet = UNIT(H["x"][1] - 4, 16, 62)
    big = smooth([d, d + (b - a) * .3, outlet + UNIT.way(26, 2, 10), outlet + UNIT.way(8, 0, 0), outlet], 5)
    nuts = [Frame(inlet, z=VALVE.way(0, 1, 0)).put(cylinder(8.4, .3, 13, 6)), Frame(outlet, z=UNIT.way(1, 0, 0)).put(cylinder(12.5, 5, 19, 6))]
    return merge(ferrule(a, b, r), ferrule(c, d, r + 1.8), tube(small, 4.8, 10), tube(big, 7.6, 10), *nuts)


def low_switch():
    """The low-pressure switch on the liquid pipe, with its two wires."""
    a, b = vec(*M.AC_FERRULE[0]), vec(*M.AC_FERRULE[1])
    on = b + (b - a) * .28
    f = Frame(on, z=(-.15, .9, -.4))
    body = join(cylinder(5, 3.5, 12, 14), cylinder(9, 11, 18, 6), cylinder(8, 18, 32, 18, 1.5), box(-3.4, -2.6, -2.5, 2.5, 31, 39), box(2.6, 3.4, -2.5, 2.5, 31, 39))
    wires = [tube(smooth([f(q, 0, 38), f(q + 1, 0, 47), f(q + 10, 8, 56), f(q + 26, 16, 66)], 6), 1.5, 6) for q in (-3, 3)]
    return merge(f.put(body), *wires)


# --- Controls ---------------------------------------------------------------------------------------------------------------------
def control_face():
    """The plate marked COOLER with its two slits; both sliders have lost their knobs."""
    shape = outline(CONSOLE.outline([(x, y) for x, y in ((30, 516), (-66, 516), (-79, 485), (8, 485))])[::-1])
    u, v = CONSOLE.uv(-20, 503)
    slits = [box(u - 34, u + 30, v - .9 + q, v + .9 + q, -20, 2) for q in (5, -9)]
    from instruments import join_lines
    marks = [plate(join_lines([[(u - 30 + 9 * i, v + 9), (u - 30 + 9 * i, v + 12)] for i in range(7)], .8), -12.2, -11.4)]
    levers = [box(u + p - 2, u + p + 2, v + q - 1, v + q + 1, -26, -5) for p, q in ((6, 5), (-18, -9))]
    return CONSOLE.put(merge(plate(shape, -14, -12) - join(*slits), *marks, *levers))


def control_box():
    u, v = CONSOLE.uv(-24, 497)
    case = box(u - 40, u + 40, v - 16, v + 16, -58, -15, 2)
    ears = [box(s * 40 + u - 2, s * 40 + u + 2, v - 9, v + 9, -40, -14.6) for s in (-1, 1)]
    plug = box(u - 13, u + 13, v - 7, v + 7, -70, -57, 1)
    return CONSOLE.put(join(case, *ears, plug))


def relays():
    """Two relays and the fuse behind the control panel."""
    out = []
    for x in (62, -100):
        f = Frame((x, 520, 505), x=(1, 0, 0), z=(0, 1, 0))
        out.append(f.put(join(box(-14, 14, -14, 14, 0, 28, 2), box(-14.8, 14.8, -14.8, 14.8, 3, 6), *[box(p - 3, p + 3, q - .4, q + .4, -9, 1) for p, q in ((-6, -7), (6, -7), (-6, 7), (6, 7))], box(-7, 7, 14, 15.4, 12, 40))))
    holder = rod((-20, 540, 528), (24, 540, 528), 7, 14)
    return merge(*out, holder, tube(smooth([(24, 540, 528), (40, 536, 526), (56, 528, 516)], 5), 1.8, 6), tube(smooth([(-20, 540, 528), (-50, 538, 526), (-92, 530, 514)], 5), 1.8, 6))


def parts():
    see = "Nippondenso unit; front measured in up to six photos, 1 to 2 mm"
    kind = dict(id="ac-evaporator")
    yield Part("ac-front-panel", "Front of the evaporator unit", "Frente del evaporador", front(), "dark grey plastic", "scan", see + ". It differs from Ford's drawing: one louvre at the right end, a perforated band in the middle, the left vent closed", [(226, "11")], **kind)
    yield Part("ac-front-grille", "Louvre and perforated plates of the evaporator unit", "Tobera y rejillas del evaporador", grille(), "black plastic", "scan", see, [(226, "11")], **kind)
    yield Part("ac-housing-upper", "Evaporator housing, upper half with brackets", "Carcasa superior del evaporador con soportes", merge(housing(True), brackets()), "black plastic", "scan", "right side with its screws and bracket measured in four photos, 2 mm; top, back and left side from the drawing", [(226, "12"), (226, "20"), (226, "21")], **kind)
    yield Part("ac-housing-lower", "Evaporator housing, lower half", "Carcasa inferior del evaporador", housing(False), "black plastic", "scan", "right side measured in four photos, 2 mm; the rest from the drawing", [(226, "13")], **kind)
    yield Part("ac-evaporator-core", "Evaporator core", "Intercambiador (radiador) del evaporador", core(), "aluminium", "drawing", "proportions of Ford's drawing, fitted to the housing", [(226, "19")], **kind)
    yield Part("ac-fan-motor", "Evaporator fan motor", "Motor del ventilador del evaporador", motor(), "zinc-plated steel", "drawing", "proportions of Ford's drawing", [(226, "14")], **kind)
    yield Part("ac-fan-left", "Evaporator fan wheel, left", "Turbina izquierda del evaporador", fan(FANS[1][0] + 10, FANS[1][1] - 6), "white plastic", "drawing", "proportions of Ford's drawing", [(226, "16")], id="ac-fan")
    yield Part("ac-fan-right", "Evaporator fan wheel, right", "Turbina derecha del evaporador", fan(FANS[0][0] + 6, FANS[0][1] - 10), "white plastic", "drawing", "proportions of Ford's drawing", [(226, "15")], id="ac-fan")
    yield Part("ac-expansion-valve", "Expansion valve", "Válvula de expansión", valve(), "brass", "drawing", "shape from Ford's drawing; its place at the left end is estimated", [(226, "18")])
    yield Part("ac-cabin-liquid-hose", "Refrigerant hose in the driver's footwell, bulkhead to evaporator", "Manguera de gas en el habitáculo, torpedo a evaporador", hose(M.AC_LIQUID, M.AC_HOSE_R[0]), "black rubber", "scan", "measured in photos 162325, 162328 and 162330: 5 to 10 mm near the unit, 30 mm further left", [(226, "17")], id="ac-hoses")
    yield Part("ac-cabin-suction-hose", "Refrigerant hose in the driver's footwell, evaporator to bulkhead", "Manguera de gas en el habitáculo, evaporador a torpedo", hose(M.AC_SUCTION, M.AC_HOSE_R[1]), "black rubber", "drawing", "it lies beside the other one in Ford's drawing", [(226, "22")], id="ac-hoses")
    yield Part("ac-hose-ends", "Hose ends at the evaporator", "Terminales de las mangueras en el evaporador", hose_ends(), "aluminium", "scan", "the lower ferrule measured in photos 162328 and 162330, 20 mm; the other one and the pipes from the drawing", [(226, "17"), (226, "22")], id="ac-hoses")
    yield Part("ac-low-pressure-switch", "Low-pressure switch at the evaporator", "Interruptor de baja presión del evaporador", low_switch(), "black plastic", "drawing", "on the liquid pipe in Ford's drawing; two wires that end there show in photo 162328", [(226, "10")], id="ac-pressure-switch")
    yield Part("ac-control-panel", "Cooler control panel", "Frente de comando del aire", control_face(), "black plastic", "scan", "photos 162302 and 162322, 4 mm; the knobs of both sliders are missing", [(225, "4")], id="ac-controls")
    yield Part("ac-control-box", "Cooler control box with relays and fuse", "Caja de control del aire, relés y fusible", merge(control_box(), relays()), "zinc-plated steel", "drawing", "hidden behind its panel; shapes from the drawing, exact place of the two relays unknown", [(225, "3"), (226, "2")], id="ac-controls")
