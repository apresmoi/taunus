"""Everything fitted to the painted body: glass and seals, lamps, bumpers, grille, mirrors, handles, wipers and wheels.
Built on the driver's side; pairs are mirrored in car.py. Sizes come from measurements.py."""
import math

import numpy as np

from lettering import letters
import measurements as M
import panels as P
import shell as S
from mesh import Chart, Edge, Part, panel, resample, rounded, side_chart, top_chart, unit, wrap_chart

TRIM, RUBBER, CHROME, GLASS, DARK = "trim", "rubber", "chrome", "glass", "dark"
SHEET = Edge(0, 0, 0, 0)


def shrink(outline_, d):
    """Move a closed convex outline inwards by d."""
    q = np.asarray(outline_, float)
    t = unit(np.roll(q, -1, 0) - np.roll(q, 1, 0))
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    n *= np.sign(((q.mean(0) - q) * n).sum())
    return q + n * d


def rect(x0, x1, y0, y1, r=.01, steps=4):
    return rounded([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r, steps)


def nose(uv):
    """Points and normals of the nose without its rounded edges."""
    x, y = uv[:, 0], uv[:, 1]
    z = M.NOSE_Z - M.NOSE_SWEEP * x * x + M.NOSE_LEAN * (y - .62)
    return np.stack([x, y, z], 1), unit(np.stack([2 * M.NOSE_SWEEP * x, np.full_like(x, -M.NOSE_LEAN), np.ones_like(x)], 1))


def tail(uv):
    """Points on the tail, facing straight back."""
    return S.from_back(uv[:, 0], uv[:, 1]), np.tile([0., 0, -1], (len(uv), 1))


def beside(zy):
    p = S.from_side(zy[:, 0], zy[:, 1])
    return p, S.normal(p)


def ring(line):
    return np.vstack([line, line[:1]])


def frame(part, material, outline_, place, width, lift=.003, deep=.01, smooth=40):
    """A frame with a rolled outer edge and a narrow rounded return into the opening."""
    rows = []
    r = min(.0016, width / 3)
    for inset, rise in ((0, -deep), (0, lift - r), (.29 * r, lift - .29 * r), (r, lift),
                        (width - r, lift), (width - .29 * r, lift - .29 * r), (width, lift - r), (width, -deep)):
        p, n = place(shrink(outline_, inset))
        rows.append(p + n * rise)
    if np.cross(np.roll(rows[3], -1, 0) - rows[3], rows[4] - rows[3]).sum(0) @ n.mean(0) < 0:
        rows = [q[::-1] for q in rows]
    return part.loft(material, rows, True, False, max(55, smooth))


def bead(part, material, line, wide, high, closed=True, centre=0., sides=4):
    """A seal: half-round strip lying on the skin along a line."""
    a = np.linspace(0, np.pi, sides + 1)
    profile = np.stack([centre + np.cos(a) * wide / 2, np.sin(a) * high - .001], 1)
    line = np.asarray(line, float)
    if not closed:
        return part.sweep(material, profile, line, S.normal(line), False, False, 50)
    p = line[:-1] if np.linalg.norm(line[0] - line[-1]) < 1e-6 else line
    n = S.normal(p)
    t = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0))
    across = unit(np.cross(n, t))
    rows = [p + across * a_ + n * o for a_, o in profile]
    return part.loft(material, rows[::-1], True, False, 55)


# --- glass ------------------------------------------------------------------------------------------------------
def inside_by(d):
    return lambda p: S.inside(p) - d


def glazing(chart, line, step=.07, edge=SHEET):
    return panel(Part(), GLASS, chart, [[(ring(line), edge)]], step=step, bend=4)


def whole(half):
    """Close an outline that starts and ends on the centre line with its mirror."""
    return np.vstack([half, (half * [-1, 1, 1])[::-1][1:-1]])


def windscreen():
    line = resample(ring(whole(np.vstack([P.SCREEN_ABOVE, P.SCREEN_BELOW[1:]]))), .05, 12)[:-1]
    part = glazing(top_chart(), line)
    bead(part, RUBBER, line, .024, .006)
    # The insert stops short of the upper corner on the driver's side.
    cut = np.linalg.norm(line - M.SCREEN_PATCH, axis=1)
    line = np.roll(line, -cut.argmin(), axis=0)
    return bead(part, CHROME, line[1:-1], .007, .0085, False, sides=4)


def rear_window():
    above, below = P.rear_glass_line()
    half = np.vstack([above, below[1:]])
    low = half[-1]
    x = P.steps(low[0], 0, .03)[1:]
    foot = P.top(np.stack([x, P.rear_glass_foot(x)], 1))
    line = resample(ring(whole(np.vstack([half, foot]))), .05, 12)[:-1]
    part = glazing(top_chart(), line)
    bead(part, RUBBER, line, .013, .006, centre=.0055 * _inward(line))
    bead(part, RUBBER, line, .012, .005, centre=.0172 * _inward(line))
    # Thin conductors just under the rear glass, running across its crown.
    for z in np.linspace(*M.REAR_HEATER):
        span = np.interp(-z, -np.array(M.REAR_GLASS)[2:, 1], np.array(M.REAR_GLASS)[2:, 0]) - .027
        x = np.linspace(-span, span, 18)
        path = S.from_top(x, np.full_like(x, z))
        part.loft("steel", [path + [0, -.001, dz] for dz in (.00035, -.00035)], False)
    return part


def _inward(line):
    """Whether `across` of bead() points into the outline (+1) or away from it."""
    n = S.normal(line)
    t = unit(np.roll(line, -1, 0) - np.roll(line, 1, 0))
    return float(np.sign((np.cross(n, t) * (line.mean(0) - line)).sum()))


def quarter_window():
    y = P.steps(.9165, 1.247, .02)
    zy = np.vstack([P.smooth_path(M.QUARTER_REAR, 40), P.smooth_path(M.QUARTER_LOW, 24)[1:], np.stack([P.quarter_front(y), y], 1)[1:],
                    P.smooth_path(M.QUARTER_TOP, 30)[1:-1]])
    line = P.side(zy)
    line = resample(ring(line), .054, 12)[:-1]
    part = glazing(side_chart(.8), line, edge=Edge(.0015, .0007, .0025, 0))
    # Only glass and bright metal swing out. The deep part of the seal wraps the return
    # of the quarter panel, with two lips facing the pane and a rolled inner edge.
    normal = S.normal(line)
    along = unit(np.roll(line, -1, 0) - np.roll(line, 1, 0))
    sign = _inward(line)
    inward = unit(np.cross(normal, along)) * sign

    def surround(material, section):
        rows = [line + a * inward + b * normal for a, b in section]
        part.loft(material, rows if sign > 0 else rows[::-1], smooth=48)

    surround(RUBBER, [(-.004, -.016), (-.004, -.002), (0, .0015), (.003, .001), (.009, -.008),
                      (.016, -.003), (.018, -.005), (.018, -.016), (.014, -.020), (-.004, -.016)])
    half = M.DOOR_BRIGHT[1] / 2
    surround(CHROME, [(.009 - half, -.0035), (.009 - half, .004), (.010 - half, .005),
                      (.008 + half, .005), (.009 + half, .004), (.009 + half, -.002), (.009 - half, -.0035)])
    z, h = M.QUARTER_KNOB
    p = S.from_side(np.array([z]), np.array([h]))[0]
    return part.lathe(CHROME, [(.009, -.002), (.009, .004), (.006, .007), (0, .007)], 14, p, S.normal(p[None])[0])


def waist_seals(part):
    """The upper ends of the two door skins and the flexible wipes over the channels in inside/."""
    z = P.steps(-.469, .521, .061)
    path = P.side(np.stack([z, np.full_like(z, .932)], 1))
    # The waist curves outwards below the glass. The inner lip leans out from under the wooden rail.
    outer = [(.001, -.014), (.0015, -.002), (.0005, .001), (-.003, .002), (-.006, .001),
             (-.0065, -.001), (-.003, -.003), (-.002, -.011)]
    inner = [(-.032, -.021), (-.032, -.010), (-.029, -.006), (-.020, -.001), (-.012, 0),
             (-.011, -.002), (-.022, -.006), (-.026, -.010), (-.026, -.021)]
    up = np.tile([0, 1, 0], (len(z), 1))
    part.sweep(RUBBER, outer, path, up, smooth=48)
    part.sweep(RUBBER, inner[::-1], path, up, smooth=48)
    # Rubber return of the rear guide, wider at the bottom. The chrome follows the original shut line.
    y = P.steps(.930, 1.215, .03)
    guide = P.side(np.stack([np.full_like(y, -.470), y], 1))
    width = np.interp(y, [.930, 1.215], [.019, .015])
    rows = [guide + [0, 0, -.003], guide + [.001, 0, 0], guide + [.001, 0, 0] + width[:, None] * [0, 0, 1],
            guide + [-.003, 0, 0] + width[:, None] * [0, 0, 1]]
    part.loft(RUBBER, rows, False, smooth=44)


def door_glass():
    zy = P.door_window()
    line = resample(ring(P.side(zy)), .05, 12)[:-1]
    # The metal frame slopes back slightly. The edge hidden inside the run is vertical
    # so it passes behind the fixed bright strip even with the glass halfway down.
    rear = zy[:, 0] < -.425
    zy[rear, 0] += -.458 - np.interp(zy[rear, 1], [.932, 1.226], [-.455, -.468])
    pane = resample(ring(P.side(zy)), .05, 12)[:-1]
    part = glazing(side_chart(.8, inside_by(.007)), pane, edge=Edge(.0015, .0007, .0021, 0))
    waist_seals(part)
    bead(part, RUBBER, line, .012, .003, sides=3)
    bead(part, CHROME, line, M.DOOR_BRIGHT[0], .0046, centre=-.002 * _inward(line), sides=3)
    z = P.steps(.555, -.495, .04)
    belt = P.side(np.stack([z, P.Line(M.DOOR_BELT)(z) + .005], 1))
    bead(part, RUBBER, belt, .013, .006, False)
    return bead(part, CHROME, belt, .008, .007, False, centre=-.003)


def drip_rail():
    z = P.steps(.188, -1.140, .035)
    line = P.side(np.stack([z, S.drip(z)], 1))
    part = Part()
    scale = np.clip(np.minimum((.200 - z) / .03, (z + 1.150) / .05), .15, 1)
    channel = [(-.004, -.003), (.001, -.003), (.001, .008), (.002, .009), (.005, .009),
               (.005, .011), (.004, .0125), (-.003, .0125), (-.004, .011)]
    return part.sweep(P.PAINT, channel, line, S.normal(line), True, True, 52, scale)


# --- front ------------------------------------------------------------------------------------------------------
def glass_face(part, material, bounds, edge, count, bow, relief, fog=False):
    """A thin curved lens. Each flute rolls over a round crest, then meets the next at a sharp valley."""
    x0, x1, y0, y1 = bounds
    y = np.array([0, .04, .17, .38, .6, .83, .96, 1] if fog else [0, .025, .10, .19, .35, .36, .55, .70, .82, .94, .98, 1])
    # A separate pair of normals at each valley keeps the bright lines narrow as the viewer moves.
    u = np.arange(count)[:, None] + np.array([0., .3333, .6667, 1.])
    u, v = np.broadcast_arrays(u[None] / count, y[:, None, None])
    f = np.broadcast_to(np.linspace(-1, 1, 4), u.shape)
    r = .009
    dy = np.clip(r - np.minimum(v, 1 - v) * (y1 - y0), 0, r)
    inset = r - np.sqrt(np.maximum(0, r ** 2 - dy ** 2))
    x = x0 + inset + (x1 - x0 - 2 * inset) * u
    if not fog:
        x += .019 * np.sin(np.pi * np.clip(u / .56, 0, 1)) * np.clip(1 - v / .36, 0, 1)
        x += .0028 * np.sin(2 * np.pi * v) * np.sin(np.pi * u)
    uv = np.stack([x, y0 + (y1 - y0) * v], -1).reshape(-1, 2)
    p, n = nose(uv)
    amplitude = relief * np.minimum.reduce([np.ones_like(v), v * 25, (1 - v) * 25, u * 35, (1 - u) * 35])
    bulge = bow * (1 - (2 * v - 1) ** 2) * (1 - (2 * u - 1) ** 2)
    surface = (p + n * (edge + bulge).reshape(-1, 1)).reshape(*u.shape, 3)
    raised = surface + n.reshape(*u.shape, 3) * (amplitude * (1 - f * f))[..., None]
    along = np.gradient(surface, axis=2) - n.reshape(*u.shape, 3) * (amplitude * 4 / 3 * f)[..., None]
    normals = unit(np.cross(along, np.gradient(raised, axis=0)))
    index = np.arange(u.size).reshape(u.shape)
    a = index[:-1, :, :-1].ravel()
    b = a + 4 * count
    tri = np.vstack([np.stack([a, a + 1, b], 1), np.stack([a + 1, b + 1, b], 1)])
    part.add(material, raised.reshape(-1, 3), normals.reshape(-1, 3), tri)
    border = np.r_[index[0, :, :3].ravel(), index[:-1, -1, -1], index[-1, ::-1, :0:-1].ravel(), index[:0:-1, 0, 0]]
    rim = raised.reshape(-1, 3)[border]
    part.loft(material, [rim - n[border] * M.LENS_WALL, rim], True, False, 50)
    if not fog:
        # The inside face carries the coarser prisms of the dipped beam. The two pitches meet at the shoulder.
        inner = surface - n.reshape(*u.shape, 3) * (M.LENS_WALL + 1.6 * amplitude[..., None] * (1 - f * f)[..., None])
        for row, k in ((0, 2), (2, 4), (4, 5), (5, 7), (7, 9), (9, 11)):
            q = inner[[row, k]][:, :, [0, 1, 3]].reshape(-1, 3)
            a = (np.arange(count)[:, None] * 3 + [0, 1]).ravel()
            b = a + 3 * count
            tri = np.vstack([np.stack([a, b, a + 1], 1), np.stack([a + 1, b, b + 1], 1)])
            part.soup(material, q, tri, 28)


def headlamp():
    part = Part()
    edge = rect(*M.HEADLAMP, .016, 6)
    frame(part, "steel", edge, nose, .009, .004, .016)
    x0, x1, y0, y1 = M.HEADLAMP
    glass_face(part, "clear", (x0 + .008, x1 - .008, y0 + .008, y1 - .008), .001, M.HEAD_FLUTES, *M.HEAD_GLASS)
    # Narrow horizontal courses inside the thicker top and bottom margins.
    for y in (y0 + .014, y0 + .022, y1 - .022, y1 - .014):
        x = np.linspace(x0 + .018, x1 - .018, 16)
        p, n = nose(np.stack([x, np.full_like(x, y)], 1))
        part.tube("clear", p - n * .001, .0012, 5)
    # The top of the rear casing and its rolled lip are visible when the hood is lifted.
    p, n = nose(edge)
    part.loft(TRIM, [p - n * .058 - [0, .008, 0], p - n * .021, p - n * .015], True, False, 50)
    # The polished bowl changes from a rounded rectangle to a circular bulb socket.
    centre = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    a = np.arange(48) * (2 * np.pi / 48)
    q = np.stack([np.cos(a), np.sin(a)], 1)
    rows = []
    for t in (1., .975, .91, .8, .69, .57, .46, .35, .24, .145):
        curve = np.sign(q) * np.abs(q) ** (1 - .83 * t ** 2)
        uv = centre + curve * t * [.124, .075 + .027 * (1 - t)]
        p, n = nose(uv)
        rows.append(p - n * (.006 + .063 * (1 - t ** 2)))
    part.loft(CHROME, rows, True, False, 32)
    p, n = nose(centre[None])
    p, n = p[0], n[0]
    part.lathe("steel", [(.018, -.071), (.018, -.067), (.014, -.066), (.012, -.065), (.010, -.059), (.009, -.058), (0, -.058)], 24, p, n)
    part.lathe("clear", [(.008, -.058), (.009, -.036), (.007, -.032), (0, -.030)], 16, p, n)
    part.lathe("steel", [(.008, -.036), (.008, -.033), (.005, -.030), (0, -.029)], 16, p, n)
    return part.tube("steel", [p - n * .058, p - n * .034], .0008, 6)


def fog_lamp():
    part = Part()
    x, y, w, h = M.FOG_LAMP
    a, b, c, d = x - w / 2, x + w / 2, y - h / 2, y + h / 2
    frame(part, TRIM, rect(a, b, c, d, .013), nose, .004, -.002, .035)
    glass_face(part, "yellow", (a + .003, b - .003, c + .003, d - .003), -.003, M.FOG_FLUTES, *M.FOG_GLASS, fog=True)
    theta = np.linspace(0, 2 * np.pi, 25)
    relative = np.stack([np.cos(theta), np.sin(theta)], 1) * M.FOG_CENTRE
    p, n = nose(relative + [x, y])
    rise = M.FOG_GLASS[0] * (1 - (2 * relative / [w - .006, h - .006]) ** 2).prod(1)
    return part.tube("yellow", p + n * (rise - .0024)[:, None], .00085, 5, False)


def prisms(part, material, rows, normals, depth):
    """Four facets meet off centre, the same way round in every cell of the mould."""
    grid = np.asarray(rows)
    m, n = grid.shape[:2]
    indices = np.arange(m * n).reshape(m, n)
    a = indices[:-1, :-1].ravel()
    corners = np.stack([a, a + 1, a + n + 1, a + n], 1)
    p = grid.reshape(-1, 3)
    normal = unit(np.asarray(normals).reshape(-1, 3)[corners].mean(1))
    mid = (p[corners] * np.array([.19, .21, .32, .28])[None, :, None]).sum(1) + normal * depth
    centre = len(p) + np.arange(len(corners))
    faces = np.vstack([np.stack([corners[:, k - 1], corners[:, k], centre], 1) for k in range(4)])
    points = np.vstack([p, mid])
    a, b, c = points[faces].transpose(1, 0, 2)
    direction = unit(np.cross(b - a, c - a))
    flip = (direction * np.tile(normal, (4, 1))).sum(1) < 0
    faces[flip] = faces[flip][:, ::-1]
    direction[flip] *= -1
    # The rounded crown has a shared normal. The bevels retain the mould's four facet directions.
    local = np.vstack([np.asarray(normals).reshape(-1, 3), normal])
    shade = unit(.65 * direction[:, None] + .35 * local[faces])
    shade[faces >= len(p)] = local[faces[faces >= len(p)]]
    part.add(material, points[faces].reshape(-1, 3), shade.reshape(-1, 3), np.arange(faces.size).reshape(-1, 3))


def indicator():
    y0, y1 = M.INDICATOR_Y
    x = M.INDICATOR_X
    low = S.from_front(np.array([x]), np.array([y0]))[0]
    rise = P.side(P.smooth_path(M.INDICATOR_SIDE[::-1], 16))
    high = P.hood_gap(y1)[0]
    face = S.from_front(np.full(8, x), np.linspace(y1, y0, 8))
    part = Part()
    field = lambda p: S.inside(p) + .003
    chart = wrap_chart((.50, .58), (.62, 1.60), field=field)
    lens = Edge(.001, .004, .016, .0)
    panel(part, "orange", chart, [[(P.level_line(low, rise[0], P.NOSE_AXIS), lens), (rise, lens), (P.level_line(rise[-1], high, P.NOSE_AXIS), lens), (face, lens)]], step=.03, back=.030, back_material=P.INNER)

    columns, levels, depth = M.INDICATOR_PRISMS
    rows, normals = [], []
    for y in np.linspace(y0 + .012, y1 - .014, levels + 1):
        z = np.interp(y, rise[:, 1], rise[:, 2])
        a = S.from_front(x + .011, y)
        b = S.from_side(z + .010, y)
        line = P.level_line(a, b, P.NOSE_AXIS, columns + 1)
        n = S.normal(line)
        rows.append(line + n * .0036)
        normals.append(n)
    prisms(part, "orange", rows, normals, depth)
    for j in (0, 7, 14, levels):
        part.tube("orange", rows[j], .0011, 5)
    return part


def oval(part, centre, place, lift=0.):
    """Rolled chrome bezel, domed blue face, fine border and the raised Ford script in 162531."""
    x, y, w, h = centre
    sign = 1 if place is nose else -1
    a = np.arange(64) * (2 * np.pi / 64)
    ring_ = np.stack([np.cos(a) * sign, np.sin(a)], 1)

    def line(inset):
        return [x, y] + ring_ * [w / 2 - inset, h / 2 - inset]

    rim = M.BADGE_RIM
    rows = []
    for inset, z in ((.0005, 0), (0, .004), (.0005, .006), (.0016, .0074), (.003, .0079), (rim, .0074), (rim, .005)):
        p, n = place(line(inset))
        rows.append(p + n * (z + lift))
    part.loft(CHROME, rows, True, False, 58)
    part.dome("blue", line(rim - .0002), place, lift + .0058, .002, skirt=0, power=2)
    p, n = place(line(rim + .002))
    border = p + n * (lift + .0064)
    part.tube(CHROME, ring(border), .00046, 5, False)

    sw, sh, relief = M.BADGE_SCRIPT
    # Each point has a third ordinate for stroke weight, in the same units as the 100-wide drawing.
    strokes = [
        [(25, 32, .5), (17, 24, 1.6), (12, 25, 3.6), (15, 33, 3.4), (23, 38, 2.4), (37, 38, 3.2), (56, 36, 4.8), (70, 40, 1.)],
        [(39, 37, 1.), (32, 30, 3.), (25, 18, 4.7), (16, 5, 5.), (7, 2, 3.), (4, 8, 3.4), (10, 16, .6)],
        [(20, 19, 1.), (31, 22, 1.8), (41, 25, 1.), (42, 29, 1.), (39, 26, 1.3), (41, 21, .5)],
        [(45, 20, 1.), (39, 19, 2.), (31, 9, 4.4), (32, 3, 4.), (38, 3, 2.), (46, 13, 2.), (46, 19, 1.8), (49, 14, 1.2), (54, 17, .8)],
        [(51, 15, 1.), (56, 19, 3.), (56, 14, 3.), (49, 2, 4.5), (59, 15, 2.), (66, 20, 3.), (65, 15, 3.), (67, 11, 2.), (74, 16, .9)],
        [(86, 16, 1.2), (82, 20, 2.), (74, 16, 3.8), (68, 7, 4.4), (70, 2, 3.), (78, 6, 1.5), (84, 15, 1.)],
        [(98, 32, 4.6), (89, 21, 4.), (80, 6, 4.1), (82, 2, 2.7), (91, 10, 1.)],
    ]
    for stroke in strokes:
        path = P.smooth_path(stroke, len(stroke) * 3)
        uv = (path[:, :2] - [50, 20]) * [w * sw * sign / 100, h * sh / 40]
        p, n = place(uv + [x, y])
        rise = .0078 - .002 * ((uv / [w / 2 - rim, h / 2 - rim]) ** 2).sum(1)
        line_ = p + n * (lift + rise)[:, None]
        side = unit(np.cross(n, np.gradient(line_, axis=0)))
        half = np.maximum(.5, path[:, 2:]) * (w * sw / 200)
        rows = [line_ + side * half * s + n * relief * t for s, t in ((-1, -.18), (-.68, .76), (0, 1.03), (.68, .76), (1, -.18))]
        part.loft(CHROME, rows, False, False, 45)
    return part


def grille():
    part = Part()
    half, y0, y1 = M.GRILLE
    chart = Chart(lambda x, y: nose(np.stack([x, y], 1))[0], lambda p: (p[:, 0], p[:, 1]), (.5, 1), normal=lambda p: nose(p[:, :2])[1])
    edge = Edge(0, .002, .026, 0)
    wide, low, high = M.SLATS
    middle = rect(-wide + .005, wide - .005, low + .004, high - .004, .004, 2)
    pods = [rect(sign * .280 - .096, sign * .280 + .096, .581, .689, .005, 2) for sign in (1, -1)]
    fog_pods = getattr(M, "GRILLE_FOG_PODS", True)
    apertures = (middle, *pods) if fog_pods else (middle,)
    loops = [[(ring(nose(q)[0]), edge)] for q in (rect(-half, half, y0, y1, .005, 2), *apertures)]
    panel(part, TRIM, chart, loops, step=.06)
    x = np.linspace(-wide, wide, 9)
    for centre in (.6538, .6096):                          # two broad slats
        path, n = nose(np.stack([x, np.full_like(x, centre)], 1))
        section = rounded([(-.044, .001), (-.044, .005), (0, .0085), (0, -.009)], [.001, .001, .0025, .002], 3)
        part.bar(TRIM, path[:, [0, 2]], unit(n[:, [0, 2]]), section + [-.002, centre], smooth=52)
    p, n = nose(np.array([(-wide - .01, low - .04), (wide + .01, low - .04), (wide + .01, high + .03), (-wide - .01, high + .03)]))
    part.soup(DARK, p - n * .062, [(0, 1, 2, 3)])          # the dark radiator behind it
    for at in (-.083, 0, .083):
        p, _ = nose(np.array([[at, .629]]))
        part.block(TRIM, (at - .002, low, p[0, 2] - .040), (at + .002, high, p[0, 2] - .006), .0013)
    for sign in ((1, -1) if fog_pods else ()):               # the plates that carry the fog lamps
        p, n = nose(rect(sign * .280 - .097, sign * .280 + .097, .580, .690, .005, 2))
        q, _ = nose(rect(sign * M.FOG_LAMP[0] - M.FOG_LAMP[2] / 2 + .004, sign * M.FOG_LAMP[0] + M.FOG_LAMP[2] / 2 - .004, M.FOG_LAMP[1] - .040, M.FOG_LAMP[1] + .040, .012, 2))
        part.loft(TRIM, [p - n * .014, q - n * .014], True, False)
        for a in (-.087, .087):
            for b in (-.044, .044):
                p, n = nose(np.array([[sign * .280 + a, .635 + b]]))
                part.lathe(TRIM, [(.006, -.015), (.006, -.012), (.005, -.011), (.004, -.011)], 12, p[0], n[0])
                part.lathe("steel", [(.004, -.014), (.004, -.011), (0, -.010)], 12, p[0], n[0])
                tip = p[0] - n[0] * .010
                part.tube(DARK, [tip - [.002, .002, 0], tip + [.002, .002, 0]], .00048, 4)
    return oval(part, M.BADGE_FRONT, nose, .004)


def outward(path, inside_point):
    """Outward directions (x, z) along a level path."""
    path = np.asarray(path, float)
    t = unit(np.gradient(path, axis=0))
    n = np.stack([t[:, 1], -t[:, 0]], 1)
    return n * np.sign(((path - inside_point) * n).sum())


def overrider(part, at, wide, face, back, y0, y1, sign):
    """Rubber horn: an upright block that hooks over and under the bumper. `sign` is +1 at the front."""
    side = np.array([(face, y0 + .022), (face, y1 - .012), (face - sign * .012, y1), (back, y1 - .004), (back, y1 - .040), (back - sign * .004, y0 + .030), (face - sign * .030, y0)])
    side = rounded(side, .007, 3)
    return part.extrude(TRIM, side, at - wide / 2, at + wide / 2, lambda z, y, h: (h, y, z), .003, 52, 3)


def bumper(front):
    name = "FRONT" if front else "REAR"
    path, cap = getattr(M, "BUMPER_" + name), getattr(M, "BUMPER_" + name + "_CAP")
    low, strip0, strip1, edge, high = getattr(M, "BUMPER_" + name + "_Y")
    inner = np.array([0, 1.2 if front else -1.2])
    part = Part()
    end = path[-1][0]
    x = np.linspace(-end, end, 25)
    if not front:
        px, pw, py = M.PLATE_LAMPS
        seats = px + np.array([-1, 1])[:, None] * [pw / 2, pw / 2 + .008]
        x = np.sort(np.r_[x, seats.ravel(), -seats.ravel()])
    line = S.Line(path)
    z = line(np.abs(x))
    across = np.stack([x, z], 1)
    n = outward(across, inner)
    section = [(-.040, low + .004), (-.010, low - .001), (-.002, low + .004), (0, low + .010), (0, edge - .004), (-.003, edge), (-.055, high), (-.058, high - .003), (-.006, edge - .006), (-.006, low + .008), (-.038, low + .008)]
    section = rounded(section, [.001, .002, .003, .003, .003, .003, .0015, .001, 0, 0, 0], 2)
    if front:
        part.bar(CHROME, across, n, section[::-1], smooth=55)
    else:
        # Flatten the sloping top locally where each lamp clips into the bumper.
        out, y = section.T
        slope = np.clip((-out - .003) / .052, 0, 1)
        drop = (edge - py + slope * (high - edge)) * S.smooth_step((y - strip1 + .012) / .012)
        rows = []
        for (cx, cz), (nx, nz) in zip(across, n):
            seat = abs(abs(cx) - px) <= pw / 2 + 1e-6
            rows.append(np.stack([cx + nx * out, y - drop if seat else y, cz + nz * out], 1))
        part.loft(CHROME, rows, True, True, 55)
    strip = [(-.002, strip0), (.005, strip0 + .001), (.0075, strip0 + .006), (.0075, strip1 - .006), (.005, strip1 - .001), (-.002, strip1)]
    strip = rounded(strip, .0016, 2)
    runs = [(M.STRIP_FRONT_FROM, end), (-end, -M.STRIP_FRONT_FROM)] if front else [(-end, end)]
    for a, b in runs:
        x = np.linspace(a, b, 9 if front else 21)
        q = np.stack([x, line(np.abs(x))], 1)
        part.bar(TRIM, q, outward(q, inner), strip[::-1] if front else strip, smooth=55)
    corner = P.smooth_path(cap, 26)
    n = outward(corner, inner)
    k = np.clip((np.arange(len(corner)) - 18) / 7, 0, 1) ** 1.6    # the tip narrows a little
    rows = []
    for (cx, cz), o, t in zip(corner, n, k):
        body = [(-.040, low + .002), (-.008, low - .003), (.003, low + .003), (.007, low + .012), (.008, edge - .012), (.004, edge - .001), (-.004, edge + .004), (-.055, high + .003), (-.058, high), (-.050, low + .010)]
        body = rounded(body, [0, 0, .003, 0, 0, .003, .003, 0, 0, 0], 2)
        mid = (low + high) / 2
        rows.append([(cx + o[0] * a * (1 - .35 * t), mid + (b - mid) * (1 - .10 * t), cz + o[1] * a * (1 - .35 * t)) for a, b in body])
    ends = Part().loft(TRIM, rows[::-1] if front else rows, True, True, 48)
    part.extend(ends.both())
    centres, wide, face, y0, y1 = getattr(M, "OVERRIDER_" + name)
    sign = 1 if front else -1
    for at in centres:
        overrider(part, at, wide, face, float(line(abs(at))) - sign * .050, y0, y1, sign)
    if not front:
        # The housings, clips and wires are in inside. Leave the gasket and bright face of the lens here.
        at = float(line(px))
        lamp = Part().block(TRIM, (px - pw / 2, py - .001, at - .001), (px + pw / 2, py + .001, at + .036), .001)
        lamp.block("plate-white", (px - .024, py + .006, at + .038), (px + .024, py + .013, at + .041), .001)
        part.extend(lamp.both())
    return part


def plate(front):
    """The holder, the metal blank with its rolled border and two slotted screws. No registration."""
    part = Part()
    if front:
        half, y0, y1, z = M.PLATE_FRONT
        place = lambda a, b, h: (a, b, z + h)
    else:
        half, y0, y1, low, high = M.PLATE_REAR
        place = lambda a, b, h: (-a, b, low + (high - low) * (b - y0) / (y1 - y0) - h)
    part.extrude(TRIM, rect(-half, half, y0, y1, .012), -.006, .002, place, .002, 55)
    part.extrude("plate", rect(-half + .006, half - .006, y0 + .016, y1 - .005, .008), .001, .0038, place, .001, 55)
    side, foot, top = M.PLATE_FIELD
    border = rect(-half + side, half - side, y0 + foot, y1 - top, .006)
    part.tube("plate-white", ring(np.array([place(x, y, .00385) for x, y in border])), .00125, 6, False)
    across, down, radius = M.PLATE_FIXINGS
    for x in (-across, across):
        c = np.array(place(x, y1 - down, .0036))
        d = unit(np.array(place(x, y1, 1.)) - np.array(place(x, y1, 0.)))
        part.lathe("steel", [(radius, -.002), (radius, .001), (.006, .002), (0, .002)], 16, c, d)
        part.lathe(CHROME, [(.0055, .0018), (.0055, .003), (.004, .0045), (0, .0045)], 16, c, d)
        axis = np.array([.003, .002, 0])
        part.tube(DARK, [c - axis + d * .0044, c + axis + d * .0044], .0006, 5)
    return part


# --- rear -------------------------------------------------------------------------------------------------------
def tail_lamp():
    """Lens in four swelling bands that wraps from the boot lid round to the side."""
    part = Part()
    y0, y1 = M.TAIL_LAMP_Y
    height = (y1 - y0) / 4
    x = M.TAIL_LAMP_X
    rim = P.smooth_path(M.TAIL_LAMP_SIDE[::-1], 80)        # (z, y), rising
    ax, az = .720, -2.060                                  # the lens is swept around this upright line
    divisions, levels, depth = M.TAIL_PRISMS
    columns = divisions + 1

    def row(k, t):
        """One level of band k: points, normals and the matching points on the body."""
        y = y0 + (k + t) * height + (.5 - t) * .00075
        s = 2 * t - 1
        rise = .0030 + .0050 * math.sqrt(max(0, 1 - s * s))
        slope = np.clip(-.0050 * 2 * s / math.sqrt(max(1 - s * s, .02)) / height, -1.4, 1.4)
        z = float(np.interp(y, rim[:, 1], rim[:, 0]))
        start = S.from_back(np.array([x + .0025]), np.array([y]))[0]
        stop = S.from_side(np.array([z - .0025]), np.array([y]))[0]
        a, b = math.atan2(start[0] - ax, -(start[2] - az)), math.atan2(stop[0] - ax, -(stop[2] - az))
        a = np.linspace(a, b, columns)
        d = np.stack([np.sin(a), np.zeros(columns), -np.cos(a)], 1)
        base = S.hit(np.array([ax, y, az]) + d * .35, -d, 0, .34)
        n = S.normal(base)
        level = unit(n * [1, 0, 1])
        return base + level * rise, unit(level - np.array([0, 1, 0]) * slope), base - level * .014, base - level * .034

    def band(material, k):
        rows = [row(k, t) for t in np.r_[0, np.linspace(.08, .92, levels + 1), 1]]
        # A narrow plain lip borders each panel of square retroreflectors.
        for a, b in ((rows[0], rows[1]), (rows[-2], rows[-1])):
            part.loft(material, [b[0], a[0]], False, False, 60)
        prisms(part, material, [r[0] for r in rows[1:-1]], [r[1] for r in rows[1:-1]], depth)
        part.loft(material, [rows[0][0], rows[0][2]], False, False)
        part.loft(material, [rows[-1][2], rows[-1][0]], False, False)
        for edge in (0, -1):                               # its thickness, along both ends
            part.loft(material, [[r[0][edge] for r in rows], [r[2][edge] for r in rows]][:: 1 if edge else -1], False, False, 60)
        return rows
    first, second, third, last = band("red", 0), band("red", 1), band("orange", 2), band("orange", 3)
    rows = [first[0], second[0], third[0], last[0], last[3], last[-1]]
    part.loft(P.INNER, [r[3] for r in rows], False, False, 50)     # the black housing behind it
    part.loft(P.INNER, [first[0][3], first[0][2]], False, False).loft(P.INNER, [last[-1][2], last[-1][3]], False, False)
    for edge in (0, -1):
        part.loft(P.INNER, [[r[2][edge] for r in rows], [r[3][edge] for r in rows]], False, False)
    for lower, upper in ((first, second), (second, third), (third, last)):
        part.loft(DARK, [upper[0][2], lower[-1][2]], False, False)
    a, b, c, d = M.REVERSE_LAMP
    # The reverse light is fluted white plastic within an amber reveal.
    w, h, relief = M.REVERSE_PRISMS
    frame(part, "orange", rect(a - .003, b + .003, c - .003, d + .003, .004), tail, .004, .012, -.005)
    xx, yy = np.meshgrid(np.linspace(a, b, w + 1), np.linspace(c, d, h + 1))
    q, n = tail(np.stack([xx.ravel(), yy.ravel()], 1))
    prisms(part, "plate-white", (q + n * .010).reshape(h + 1, w + 1, 3), n, relief)
    line = np.vstack([P.level_line(S.from_back(np.array([x]), np.array([y0]))[0], P.side(rim[:1])[0], P.TAIL_AXIS), P.side(rim[rim[:, 1] < .838])[1:]])
    return bead(part, RUBBER, resample(line, .02), .006, .003, False)


def boot_badges():
    """Oval on the passenger's side, the model's name on the driver's side, and the lock."""
    part = oval(Part(), M.BADGE_REAR, tail)
    x0, x1, y0, y1 = M.LETTERS
    # Read from behind, x decreases from left to right.
    def badge(uv):
        return tail([(x0 + x1) / 2, (y0 + y1) / 2] + uv * [-1, 1])

    letters(part, CHROME, "TAUNUS", badge, x1 - x0, y1 - y0, -.0003, .0036, gap=.11)
    p, n = tail(np.array([[0, M.BOOT_LOCK_Y]]))
    part.lathe(CHROME, [(.0145, 0), (.0145, .003), (.012, .005), (.0095, .005), (.009, .0035), (0, .0035)], 32, p[0], n[0])
    part.block(DARK, (-.001, M.BOOT_LOCK_Y - .006, p[0, 2] - .004), (.001, M.BOOT_LOCK_Y + .006, p[0, 2] - .003), .0004)
    return part


def exhaust():
    """The rolled outer sleeve, the funnel behind its lip and the bore up to the tail pipe in systems."""
    x, y, z, r = M.EXHAUST
    throat, d, end = M.EXHAUST_BORE
    # The end of the tail pipe sits lower and nearer the wheel than the centre of the mouth.
    a = np.arange(64) * 2 * np.pi / 64
    circle = np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], 1)
    px, py, pz = M.EXHAUST_PIPE
    offset, joint = np.array([px - x, py - y, 0]), pz - z

    def rings(profile):
        return [np.array([x, y, z + h]) + offset * share + radius * circle for radius, h, share in profile]

    lip = [(r - .0014, .002, 0), (r - .0014, .0006, 0), (r - .001, 0, 0), (r - .0004, 0, 0), (r, .0006, 0),
           (r, .002, 0), (r, joint + .002, 0), (r - .001, joint + .005, .05), (.027, end - .003, 1), (.027, end, 1.2), (.024, end, 1.2)]
    part = Part().loft("steel", rings(lip), smooth=58)
    funnel = [(throat, d, 0), (throat + .001, d - .004, 0), (throat + .004, d - .008, 0),
              (r - .004, .004, 0), (r - .0014, .002, 0)]
    part.loft(P.INNER, rings(funnel), smooth=52)
    bore = [(0, joint - .007, .8), (throat, joint - .007, .8), (throat, d, 0)]
    return part.loft(DARK, rings(bore))


# --- sides ------------------------------------------------------------------------------------------------------
def handle():
    """Chrome recess with its pull flap, and the lock beside it."""
    part = Part()
    edge = rounded(M.HANDLE, .014, 4)
    frame(part, CHROME, edge, beside, .004, .003, .004)
    p, n = beside(shrink(edge, .0035))
    rows = [p - n * .002]
    mid = edge.mean(0)
    for t, depth in ((.92, .008), (.75, .013), (.4, .0155), (0, .016)):
        q, m = beside(mid + (shrink(edge, .0035) - mid) * t)
        rows.append(q - m * depth)
    part.loft(CHROME, rows, True, False, 60)
    z = edge[:, 0]
    top_ = edge[:, 1].max()
    flap = rounded([(z.min() + .007, .8275), (z.max() - .008, .8315), (z.max() - .008, top_ - .009), (z.min() + .007, top_ - .013)], .007, 3)
    frame(part, CHROME, flap, beside, .0025, .0032, .004)
    part.dome(CHROME, shrink(flap, .002), beside, .003, .002, skirt=0)
    ridge, n = beside(np.array([[z.min() + .016, .842], [z.max() - .017, .846]]))
    part.tube(CHROME, ridge + n * .0048, .0011, 6)
    z, y, r = M.DOOR_LOCK
    p, n = beside(np.array([[z, y]]))
    part.tube(DARK, [p[0] + n[0] * .0038 + [0, dy, 0] for dy in (-.006, .006)], .00105, 6)
    return part.lathe(CHROME, [(r, -.002), (r, .003), (r - .002, .005), (r - .005, .005), (r - .0055, .0035), (0, .0035)], 32, p[0], n[0])


def mirror():
    part = Part()
    x0, x1, y0, y1, z = M.MIRROR
    edge = rounded([(x0 + .010, y0 + .012), (x1 - .006, y0), (x1, y0 + .020), (x1 - .004, y1 - .022), (x1 - .022, y1 - .010), (x0 + .040, y1), (x0 + .004, y1 - .022)], [.016, .012, .012, .014, .014, .016, .014], 3)
    mid = edge.mean(0)
    rows = []
    for t, dz in ((.90, .008), (.90, .002), (.92, .0005), (.965, 0.), (.989, .0006), (1., .0025), (1., .006),
                  (1., .045), (.988, .054), (.97, .060), (.92, .069), (.86, .074)):
        q = mid + (edge - mid) * t
        rows.append(np.stack([q[:, 0], q[:, 1], np.full(len(q), z + dz)], 1))
    part.loft(TRIM, rows, True, False, 55)
    part.tube(RUBBER, ring(rows[6]), .0012, 5, False)
    part.tube(TRIM, ring(rows[-1]), .001, 5, False)
    part.dome(TRIM, mid + (edge - mid) * .86, lambda uv: (np.stack([uv[:, 0], uv[:, 1], np.full(len(uv), z + .074)], 1), np.tile([0., 0, 1], (len(uv), 1))), 0, .007, skirt=0)
    q = mid + (edge - mid) * .905
    part.soup("mirror", np.stack([q[:, 0], q[:, 1], np.full(len(q), z + .007)], 1), [tuple(range(len(q)))[::-1]])
    foot = rounded(M.MIRROR_FOOT, .004, 2)

    def on_door(a, b, h):
        p, n = beside(np.array([[a, b]]))
        return p[0] + n[0] * h
    part.extrude(TRIM, foot, -.004, .010, on_door, .003)
    part.block(TRIM, (.728, .948, .338), (.792, 1.022, .372), .008, turn=np.array([[1, 0, 0], [0, 1, 0], [-.55, 0, 1]]), at=(0, 0, .42))
    return part


def wiper(index):
    """Stamped tapering arm and two sets of articulated blade supports, 161442, 161819."""
    pivot, start, stop = M.WIPERS[index]
    part = Part()
    p = S.from_top(*pivot)
    n = S.normal(p[None])[0]
    part.lathe(RUBBER, [(.016, -.003), (.016, .002), (.012, .006), (.010, .012), (0, .012)], 18, p, n)
    if index:                                              # driver's nut has lost its cover
        part.lathe("steel", [(.007, .013), (.007, .021), (0, .021)], 6, p, n)
        part.lathe("steel", [(.0035, .020), (.0035, .025), (0, .025)], 10, p, n)
    else:
        part.lathe(TRIM, [(.010, .010), (.010, .020), (.008, .022), (0, .022)], 16, p, n)
    t = np.linspace(0, 1, 17)[:, None]
    glass = P.top((1 - t) * np.array(start) + t * np.array(stop))
    up = S.normal(glass)
    part.sweep(RUBBER, [(-.0007, 0), (.0007, 0), (.002, .006), (.004, .007), (.004, .010),
                        (-.004, .010), (-.004, .007), (-.002, .006)], glass, up)
    part.sweep(DARK, [(-.0045, .010), (.0045, .010), (.004, .012), (-.004, .012)], glass, up)
    strip = rounded([(-.005, 0), (.005, 0), (.005, .003), (-.005, .003)], .0009, 1)
    for mid, span, rise in ((4, 3, .006), (12, 3, .006), (8, 4, .012)):
        i = np.arange(mid - span, mid + span + 1)
        depth = rise * (1 - ((i - mid) / span) ** 2) + (.018 if mid == 8 else .011)
        part.sweep(TRIM, strip, glass[i] + up[i] * depth[:, None], up[i], smooth=52)
        pin = glass[mid] + up[mid] * (depth[span] + .001)
        side = unit(np.cross(up[mid], glass[mid + 1] - glass[mid])) * .006
        part.tube("steel", [pin - side, pin + side], .0019, 8)
    grip = glass[8] + up[8] * .033
    bend = p + (grip - p) * .26 + n * .019
    arm = P.smooth_path([p + n * .014, bend, p + (grip - p) * .70 + n * .011, grip], 10)
    w, h, r = M.WIPER_ARM
    section = rect(-w / 2, w / 2, -h / 2, h / 2, r, 2)
    return part.sweep("steel", section, arm, S.normal(arm), smooth=52, scale=[1.35, 1.35, 1.05, .85, .72, .66, .60, .59, .58, .58])


def aerial():
    """Domed chrome mounting on a rubber gasket, with a hex collar and the short black telescopic section."""
    x, z = M.AERIAL
    p = P.top([(x, z)])[0]
    n, up = S.normal(p[None])[0], (0, 1, 0)
    part = Part().lathe(RUBBER, [(.018, -.003), (.018, .003), (.016, .006), (0, .006)], 22, p, n)
    part.lathe(CHROME, [(.015, .002), (.015, .008), (.014, .011), (.010, .016), (.008, .017)], 22, p, up, 50)
    part.lathe("steel", [(.009, .015), (.009, .021), (.007, .022), (0, .022)], 6, p, up)
    h = M.AERIAL_HEIGHT
    return part.lathe(TRIM, [(.005, .021), (.005, .026), (.0026, .028), (.0022, h - .008),
                              (.005, h - .007), (.005, h - .002), (.004, h), (0, h)], 12, p, up)


# --- wheels, around the origin: x points out of the car, x = 0 at the lip of the rim --------------------------------
def alloy():
    part = Part()
    lip = M.RIM_R
    face = S.Line([(.060, -.0125), (.078, -.0110), (.095, -.0085), (.112, -.0070), (.130, -.0065), (.150, -.0062), (.172, -.0060)])

    def at(y, z):
        return np.stack([face(np.hypot(y, z)), y, z], 1)

    def normal(p):
        r = np.hypot(p[:, 1], p[:, 2])
        k = (face(r + 1e-4) - face(r - 1e-4)) / 2e-4
        return unit(np.stack([np.ones_like(r), -k * p[:, 1] / r, -k * p[:, 2] / r], 1))
    chart = Chart(at, lambda p: (p[:, 1], p[:, 2]), normal=normal)

    def circle(r, count):
        a = np.linspace(0, 2 * np.pi, count + 1)
        return at(r * np.cos(a), r * np.sin(a))
    loops = [[(circle(.1705, 96), SHEET)], [(circle(.0780, 48), SHEET)]]
    step = 2 * np.pi / M.SLOTS
    for k in range(M.SLOTS):
        half = [step / 2 - math.asin(M.SPOKE / 2 / r) for r in (M.SLOT_FROM, M.SLOT_TO)]
        mid = k * step + math.radians(M.WHEEL_NUT_ANGLE) + step / 2
        corners = [(r * math.cos(mid + s * h), r * math.sin(mid + s * h)) for r, h, s in
                   ((M.SLOT_FROM, half[0], -1), (M.SLOT_TO, half[1], -1), (M.SLOT_TO, half[1], 1), (M.SLOT_FROM, half[0], 1))]
        q = rounded(corners, .004, 3)
        loops.append([(ring(at(q[:, 0], q[:, 1])), Edge(0, .0015, .025, 0))])
    panel(part, "alloy", chart, loops, step=.05, bend=12, corner=40)
    # Rolled outer lip and bead seat. The shadowed barrel is visible through all sixteen slots.
    part.lathe("alloy", [(.1705, -.006), (.172, -.0055), (.173, -.003), (.173, .0005), (.174, .002),
                         (.176, .003), (.179, .003), (.181, .002), (lip, 0), (lip, -.007), (.179, -.011), (.174, -.016)][::-1], 96, smooth=52)
    part.lathe("alloy-dark", [(.1705, -.006), (.165, -.016), (.160, -.036), (.154, -.075), (.160, -.135),
                              (.170, -.155), (lip, -.158), (lip, -.154), (.179, -.151)], 64, smooth=42)

    # Shallow dished centre. Four real holes with recessed seats, then the projecting centre boss.
    part.lathe("alloy", [(.078, -.011), (.076, -.012), (.074, -.015), (.073, -.016)], 48, smooth=52)
    plane = Chart(lambda y, z: np.stack([np.full_like(y, -.016), y, z], 1), lambda p: (p[:, 1], p[:, 2]),
                  normal=lambda p: np.tile([1., 0, 0], (len(p), 1)))
    holes = [[(circle(.073, 48), SHEET)], [(circle(.0375, 48), SHEET)]]
    for y, z in studs():
        a = np.linspace(0, 2 * np.pi, 17)
        bore = np.stack([y + M.WHEEL_SEAT_R * np.cos(a), z + M.WHEEL_SEAT_R * np.sin(a)], 1)
        holes.append([(plane.at(bore), Edge(0, .001, .008, .007))])
    panel(part, "alloy", plane, holes, step=.04, corner=23)
    part.lathe("alloy", [(.0375, -.016), (.037, -.014), (.037, .004), (.036, .006), (.032, .006),
                         (M.WHEEL_HUB_R, .005), (M.WHEEL_HUB_R, -.039)][::-1], 48, smooth=50)

    # Black snap-in valve, leaning out of a lower window, with a metal cap.
    a = math.radians(M.WHEEL_NUT_ANGLE) + 5.5 * step
    v = np.array([0, math.cos(a), math.sin(a)])
    base, axis = .161 * v - [.030, 0, 0], unit([.75, 0, 0] - .66 * v)
    h = M.VALVE_LENGTH
    part.lathe(RUBBER, [(.008, -.003), (.008, .004), (.005, .010), (.0042, h)], 12, base, axis)
    return part.lathe(CHROME, [(.0045, h - .006), (.0045, h), (.0038, h + .001), (0, h + .001)], 12, base, axis)


def studs():
    for i in range(M.STUDS):
        a = i * 2 * np.pi / M.STUDS + math.radians(M.WHEEL_NUT_ANGLE)
        yield M.STUD_CIRCLE * math.cos(a), M.STUD_CIRCLE * math.sin(a)


def wheel_hardware(mixed):
    """The right rear has two short nuts below the hub, no cap. The whole set comes off the wheel together."""
    part = Part()
    for y, z in studs():
        p = (-.024, y, z)
        if mixed and y < 0:
            part.lathe("steel", [(.011, 0), (.011, .011), (.009, .013), (.006, .013)], 6, p, smooth=25)
            part.lathe("alloy-dark", [(.006, .010), (.006, .014), (0, .014)], 10, p)
        else:
            part.lathe("steel", [(.014, 0), (.014, .008), (.013, .009), (.011, .009)], 16, p)
            part.lathe(CHROME, [(.010, .008), (.0117, .011), (.0117, .028), (.010, .030), (0, .030)], 6, p, smooth=28)
    if mixed:
        return part.lathe("alloy-dark", [(0, -.040), (.028, -.040), (.031, -.037)][::-1], 36)
    return part.lathe("alloy", [(.031, -.002), (.032, .005), (.034, .007), (.033, .021), (.030, .026),
                                (.018, .029), (0, .030)], 40, smooth=52)


def tread(part, formula, centre):
    """Four rows, with three continuous water channels. Each row bends down into the transverse cuts.
    On the P400 the split in a shoulder block is a fine zigzag and the two centre rows have a staggered step.
    The GT1 has shallower, alternating diagonal cuts. Dimensions below are offsets along a single pitch.
    """
    depth = M.TYRE_DEPTH[formula]
    count = M.TYRE_BLOCKS
    pitch = 2 * np.pi / count
    for shoulder in (False, True):
        if shoulder:
            section = M.TYRE_SHOULDER
            skew = [0, -.003, .002, .003, .004, .004] if not formula else [0, .002, .004, .005, .006, .006]
            cut = np.array([0, .465, .50, .535, 1])
            sipe = np.array([0, 0, .0028, 0, 0]) if not formula else np.array([0, 0, .0014, 0, 0])
        else:
            section = [(.003, M.TYRE_R), (.014, M.TYRE_R), (.016, M.TYRE_R), (.023, .2897), (.029, .2894)]
            skew = [0, .002, .008, .009, .010] if not formula else [0, .001, .0015, .003, .004]
            cut = np.array([0, .45, .50, .55, 1])
            sipe = np.array([0, 0, .002, 0, 0])
        x, r = np.array(section).T
        # Open the sipes only part way across a block.
        strength = np.array([1, 1, .65, 0, 0, 0] if shoulder else [1, .25, 0, .6, 1])
        if shoulder and formula:
            strength = np.array([.2, .7, 1, 0, 0, 0])
        height = r[:, None] - strength[:, None] * sipe
        nx, nt = height.shape
        g = np.arange(nx * nt).reshape(nx, nt)
        a, b, c, d = (q.ravel() for q in (g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]))
        top = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        rim = np.r_[g[0, :-1], g[:-1, -1], g[-1, :0:-1], g[:0:-1, 0]]
        lower = np.arange(len(rim)) + g.size
        u, v = np.roll(rim, -1), np.roll(lower, -1)
        tri = np.vstack([top, np.stack([lower, v, u], 1), np.stack([lower, u, rim], 1)])
        for sign in (-1, 1):
            # Positive x runs outboard. A half-pitch separates the two sets of shoulder cuts.
            offset = (.48 if sign > 0 else 0) + (.18 if shoulder else 0)
            shift = np.array(skew)[:, None] * (sign if shoulder or formula else 1)
            # Terminate each sipe in one point where it runs out, not three coincident faces.
            fraction = np.tile(cut, (nx, 1))
            fraction[strength == 0, 1:-1] = .5
            angle = (pitch - .0036 / M.TYRE_R) * fraction + shift / M.TYRE_R
            xx = np.broadcast_to(centre + sign * x[:, None], angle.shape)
            xyz = np.stack([xx, height * np.cos(angle), height * np.sin(angle)], -1).reshape(-1, 3)
            root = xyz[rim].copy()
            root[:, 1:] *= (1 - (depth + .0008) / M.TYRE_R)
            root[:, 0] += (root[:, 0] - centre - sign * x.mean()) * .035
            if shoulder:
                root[:, 0] -= sign * np.clip((np.abs(root[:, 0] - centre) - .069) * .39, 0, depth)
            block = Part().soup("tyre", np.vstack([xyz, root]), tri if sign > 0 else tri[:, ::-1], 38)
            p, n, faces = block.faces["tyre"][0]
            angle = (np.arange(count) + offset) * pitch
            co, si, zero = np.cos(angle), np.sin(angle), np.zeros(count)
            turns = np.array([[zero + 1, zero, zero], [zero, co, -si], [zero, si, co]]).transpose(2, 1, 0)
            part.add("tyre", (p @ turns).reshape(-1, 3), (n @ turns).reshape(-1, 3),
                     (faces + np.arange(count)[:, None, None] * len(p)).reshape(-1, 3))


def sidewall(part, centre, formula):
    """Raised type follows the convex sidewall, facing outwards on each side."""
    radii, widths = np.array(M.TYRE_RIBS).T

    def label(text, angle, size, width):
        radius, height, relief = size

        def place(uv):
            a = angle - sign * uv[:, 0] / radius
            r = radius + uv[:, 1]
            along = np.interp(r, radii, widths)
            slope = (np.interp(r + .002, radii, widths) - np.interp(r - .002, radii, widths)) / .004
            p = np.stack([centre + sign * along, r * np.cos(a), r * np.sin(a)], 1)
            return p, unit(np.stack([np.full_like(r, sign), -slope * np.cos(a), -slope * np.sin(a)], 1))
        letters(part, "tyre", text, place, width, height, -.0002, relief, height * .055)

    for sign in (-1, 1):
        at = 1.04 if formula else .58
        for a in (at, at + np.pi):
            if formula:
                label("FORMULA GT1", a, (.229, .020, .001), .237)
            else:
                label("PIRELLI P400", a, M.TYRE_BRAND, .361)
                label("TOURING", a - sign * 1.08, (.233, .011, .0008), .103)
        label("P185/70R13", at + sign * 1.47, M.TYRE_SIZE, .145)


def tyre(formula=False):
    centre = M.TYRE_OFFSET - M.TYRE_W / 2
    d = M.TYRE_DEPTH[formula]
    # The bottom of the channels continues over the rounded shoulder. Both sidewalls end on the rim.
    half = M.TYRE_RIBS + [(.267, .078), (.276 - d / 2, .073), (.285 - d, .068), (.289 - d, .035), (M.TYRE_R - d, 0)]
    profile = [(r, centre - w) for r, w in half] + [(r, centre + w) for r, w in half[-2::-1]]
    part = Part().lathe("tyre", profile, M.TYRE_SIDES, smooth=50)
    tread(part, formula, centre)
    sidewall(part, centre, formula)
    for p, n, _ in part.faces["tyre"]:
        # Squash the rubber, not the whole tread stack, so the drainage cuts stay open at the road.
        r = np.hypot(p[:, 1], p[:, 2])
        compression = np.maximum(-p[:, 1] * M.TYRE_R / r - M.HUB_Y, 0)
        p[:, 1] += compression * S.smooth_step((r - .225) / .060)
        n[compression > 0, 2] *= .25
    return part
