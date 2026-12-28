"""The dashboard: its steel body, the crash pad, the wood panel, vents, glovebox, ashtray, switches, lighter and radio."""
import numpy as np

import measurements as M
from part import Part
from room import DASH
from shapes import (Frame, as_solid, box, curve, cylinder, disc, ease, grown, hull, join, loft, merge, outline, plate, rect, screw,
                    skin, slot, smooth, soft_max, tube, turned, vec)

uv = DASH.uv


def opening(x0, x1, y0, y1, radius=3., more=0.):
    """A rectangle on the dashboard's face, given in the car's x and y."""
    (a, c), (b, d) = uv(x1, y0), uv(x0, y1)
    return rect(a - more, b + more, c - more, d + more, radius + more)


def round_hole(spot, radius, sides=40):
    return disc(radius, uv(*spot[:2]), sides)


def openings(more=0.):
    """All openings of the wood panel."""
    x, y, r = M.LIGHTER
    return [opening(*M.WINDOW, 4, more), round_hole((x, y), r + more), opening(*M.SWITCHES, 3, more), opening(*M.HEATER_OPENING, 3, more),
            opening(*M.RADIO, 2, more), round_hole(M.VENT_LEFT, M.VENT_R + .6 + more)]


def along_x(section, x0, x1):
    """A section of (z, y) points, pushed out along the car's width."""
    return Frame((x0, 0, 0), x=(0, 0, 1), y=(0, 1, 0)).put(plate(outline(section), x0 - x1, 0)) if x0 > x1 else along_x(section, x1, x0)


def from_front(section, z0, z1):
    """An outline of (x, y) points, pushed out along the car's length."""
    return plate(outline(section), z0, z1)


# --- Steel body ----------------------------------------------------------------------------------------------------------
def steel_body():
    line = np.array(M.STEEL, float)
    back = line + [2.2, 0]
    back[:2] += [0, -2.0]
    back[-1] += [3, -1]
    section = np.vstack([line, back[::-1]])
    ends = [[(side * (x - BEND), y) for y, x in M.STEEL_BENDS[side]] for side in (1, -1)]
    left, right = (sorted(end, key=lambda p: -p[1]) for end in ends)
    shape = [(left[0][0], 800), *left, (left[-1][0], 640), (right[-1][0], 640), *right[::-1], (right[0][0], 800)]
    sheet = along_x(section, 720, -720) ^ from_front(shape, 400, 800)
    notch = from_front(M.COLUMN_NOTCH, 400, 800)
    sheet = sheet - notch
    # the frame behind the panels, with its shelf under the crash pad
    x0, x1 = -640, 592
    holes = [*openings(8)[:1], opening(-108, 132, 814, 912, 4), opening(M.LID[0] + 14, M.LID[1] - 14, M.LID[2] + 12, M.LID[3] - 10, 6), round_hole(M.VENT_LEFT, 36), round_hole(M.VENT_RIGHT, 36)]
    face = rect(uv(x1, 0)[0], uv(x0, 0)[0], uv(0, 786)[1], uv(0, 932)[1], 14)
    for hole in holes:
        face = face - hole
    face = DASH.put(plate(face, -15.6, -14)) - notch
    top = DASH(0, uv(0, 932)[1], -15)
    shelf = plate(outline([(x0 + 4, top[2] - 1), (x1 - 4, top[2] - 1), (x1 - 40, 600), (330, 668), (-330, 668), (x0 + 60, 600)], (0, 0, 10, 10, 10, 10)), 0, 1.6)
    shelf = Frame((0, top[1] - .8, 0), x=(1, 0, 0), y=(0, 0, 1)).put(shelf)
    low = DASH(0, .5, -15)
    ledge = along_x([(495, 784.5), (low[2] + 1, low[1] + 1), (low[2] + 1, low[1] - .6), (495, 782.9)], 584, -684) - notch
    return merge(sheet, face, shelf, ledge, *(steel_end(section, side) for side in (1, -1)))


BEND = 14.                                                      # half of how much of the width the bend takes


def steel_end(section, side):
    """From where the sheet begins to bend forwards to the seal of the door."""
    z, y = section.T
    begins, seal_x, seal_z = curve(M.STEEL_BENDS[side])(y), curve(M.DASH_SEAL_X[side])(y), curve(M.DASH_SEAL)(y)
    rows = []
    for t in (0, .05, .1, .15, .2, .25, .3, .5, .75, 1):
        x = begins - BEND + t * (seal_x - begins + BEND)
        bent = np.where(x < begins + BEND, (x - begins + BEND) ** 2 / (4 * BEND), x - begins)
        rows.append(np.c_[side * x, y, z + bent * np.maximum(seal_z - z, 0) / (seal_x - begins)])
    return loft(rows)


# --- Crash pad -------------------------------------------------------------------------------------------------------------
class PadEnd:
    """One end of the crash pad, which comes down beside the panels. Every size belongs to a height."""

    def __init__(self, side):
        self.inner, self.outer, self.front, self.panel = (curve(M.PAD_ENDS[side][name]) for name in ("inner", "outer", "z", "panel"))
        self.seal_x, self.seal_z = curve(M.DASH_SEAL_X[side]), curve(M.DASH_SEAL)

    def outside(self, x, y, z):
        """How far a place lies outside the face that runs from the lip to the seal of the door, and past the end of the rail on the door."""
        def beyond(x0, z0, x1, z1):
            across, along = x1 - x0, np.maximum(z1 - z0, 0)
            return ((x - x0) * along - (z - z0) * across) / np.hypot(across, along)

        lip, seal = (self.outer(y), self.front(y)), (self.seal_x(y), self.seal_z(y))
        face = beyond(*lip, *seal)
        rail = M.DOOR_RAIL["section"][4][0] - 4, np.maximum(M.DOOR_RAIL["z"][1] + 5, seal[1] - 3)
        beside = ease((y - 812) / 14) * ease((932 - y) / 14)
        return face + beside * np.maximum(np.minimum(beyond(*lip, *rail), beyond(*rail, seal[0], seal[1] + 3)) - face, 0)

    def beside(self, x, y, z):
        """And how far beyond the cheek, which goes from the lip to the edge of the panel."""
        lip, panel, deep = self.inner(y), self.panel(y), panel_z(y) - self.front(y)
        way = np.clip((z - self.front(y)) / np.maximum(deep, 1), 0, 1)
        return (x - lip - (panel - lip) * way) * np.clip(deep, 1, None) / np.hypot(np.clip(deep, 1, None), panel - lip)


def panel_z(y):
    """The face of the panels at this height."""
    return DASH.origin[2] + (y - DASH.origin[1]) * .3292


def pad_field():
    """How far a place lies outside the pad, and outside the opening under it, and how far forward its lip stands."""
    top, fall, lip, front, rear = curve(M.PAD_TOP), curve(M.PAD_FALL), curve(M.PAD_LIP), curve(M.PAD_FRONT), curve(M.PAD_REAR)
    ends = PadEnd(1), PadEnd(-1)

    def of_end(x, what):
        return np.where(x > 0, *(what(end) for end in ends))

    def face(x, y):
        return front(x) + (of_end(x, lambda end: end.front(y)) - front(x)) * ease((np.abs(x) - 500) / 60)

    def opening(p):
        x, y, z = p.T
        ax = np.abs(x)
        under = lip(x) - M.PAD_RISE * np.maximum(z - front(x), 0)
        return soft_max((y - under) * .93, of_end(x, lambda end: end.beside(ax, y, z)), 30)

    def body(p):
        x, y, z = p.T
        ax = np.abs(x)
        height = top(x) - fall(z)
        outside = of_end(x, lambda end: end.outside(ax, y, z))
        out = soft_max(y - height, face(x, y) - z, 16)
        out = soft_max(out, outside, 14)
        out = soft_max(out, ax - of_end(x, lambda end: end.seal_x(y)) - 3, 6)
        out = soft_max(out, z - rear(ax), 6)
        out = soft_max(out, M.PAD_LOW - y, 5)
        # Behind the panels it is only a skin. It goes on a little beyond their face, which cuts it off cleanly.
        behind = np.maximum(np.maximum(y - (height - 17), outside + 15), panel_z(y) + 9 - z)
        out = soft_max(out, -np.minimum(opening(p), behind), 6)
        return np.maximum(out, z - np.where(y < 905, 600, 900))
    return body, opening, face


def crash_pad():
    body, opening, face = pad_field()
    return merge(skin(body, (-724, 768, 440), (724, 985, 730), 4., 9000), bead(opening, face))


def bead(opening, face):
    """The thin welt along the edge of its lip, from one lower end up and over to the other."""
    start, path = np.array([-300., 860.]), []
    for angle in np.radians(np.r_[np.linspace(-14, 90, 60), 90.]):
        path.append(edge_from(opening, face, start, (-np.cos(angle), np.sin(angle))))
    for x in np.linspace(-300, 440, 60)[1:]:
        path.append(edge_from(opening, face, (x, 860.), (0, 1)))
    for angle in np.radians(np.linspace(90, -28, 60))[1:]:
        path.append(edge_from(opening, face, (440., 860.), (np.cos(angle), np.sin(angle))))
    path = np.array([place for place in path if place[1] > M.PAD_LOW + 5])
    return tube(smooth(path[::2], 6), 1.9, 8, bend=5)


def edge_from(opening, face, start, way):
    """Where the lip's edge lies in a direction across its face, a little outside of it."""
    far = np.linspace(20, 420, 1601)
    x, y = (start[i] + far * way[i] for i in (0, 1))
    z = face(x, y)
    at_edge = np.argmax(opening(np.c_[x, y, z]) > 3)
    return x[at_edge], y[at_edge], z[at_edge] - .3


# --- Panels ----------------------------------------------------------------------------------------------------------------
def wood_panel():
    face = outline(DASH.outline(M.PANEL)[::-1], M.PANEL_ROUND[::-1])
    for hole in openings():
        face = face - hole
    screws = [Frame(DASH(*uv(x, y), 0), z=DASH.axes[:, 2]).put(screw(4.2, 1.5)) for x, y in M.PANEL_SCREWS]
    cut = from_front(M.PANEL_NOTCH, 400, 800)                    # room for the steering column, hidden by its cover
    return merge(DASH.put(plate(face, -4, 0, 1.2)) - cut, *screws)


def vent():
    """A round vent: a bowl that turns in its ring, four spokes and a knob. Stands on the panel's face."""
    r = M.VENT_R
    bowl = turned([(r - 4.5, 0), (r - 1, 0), (r, -1.2), (r, -34), (r - 1.6, -34), (r - 1.6, -4), (r - 4.5, -3)], 40)
    bowl = join(bowl, turned([(0, -31), (18, -29), (r - 6, -20), (r - 4.4, -4), (r - 3, -4), (r - 3, -22), (18, -32), (0, -33)], 40))
    spokes = join(*[box(4, r - 3.6, -.9, .9, -14, -1.2).rotate((0, 0, a + 32)) for a in (0, 90, 180, 270)])
    knob = join(cylinder(8.6, -14, 1, 24), cylinder(7.2, 1, 9, 24, 1.6))
    teeth = join(*[box(8, 9.6, -.8, .8, -4, 0).rotate((0, 0, a)) for a in range(0, 360, 20)])
    return merge(bowl, spokes, knob, teeth)


def vent_panel():
    """The panel round the passenger's vent, dished towards it."""
    face = outline(DASH.outline(M.VENT_PANEL)[::-1], (3, 6, 16, 6, 3))
    hole = round_hole(M.VENT_RIGHT, M.VENT_R + .6)
    dish = plate(round_hole(M.VENT_RIGHT, M.VENT_R + 11), -6, 3) - turned_dish()
    body = plate(face - round_hole(M.VENT_RIGHT, M.VENT_R + 10.8), -6, 0, 2.2)
    rim = plate(face - grown(face, -3), -14, -4)
    return DASH.put(join(body, dish ^ plate(face, -10, 10), rim) - plate(hole, -20, 20))


def turned_dish():
    u, v = uv(*M.VENT_RIGHT)
    r = M.VENT_R
    return turned([(0, -4.6), (r + 1.5, -4.6), (r + 6, -2.8), (r + 11.2, 0), (r + 11.2, 9), (0, 9)], 40).translate((u, v, 0))


# --- Glovebox --------------------------------------------------------------------------------------------------------------
def glovebox_lid():
    (a, c), (b, d) = uv(M.LID[1], M.LID[2]), uv(M.LID[0], M.LID[3])
    lid = plate(rect(a, b, c, d, 5), -9, 3.6, 3.2, 1)
    lid = lid - plate(rect(a + 5, b - 5, c + 5, d - 5, 3), -12, -2)
    ridge = plate(rect(b - 13, b - 1.5, c + 1.5, d - 1.5, 5), 1, 5.4, 3)          # raised edge beside the vent
    hinges = [box(u - 16, u + 16, c - 3, c + 12, -12, -6, 1) for u in (a + 50, b - 50)]
    return DASH.put(join(lid, ridge, *hinges))


def glovebox_lock():
    x, y, r, out = M.LID_KNOB
    u, v = uv(x, y)
    knob = turned([(0, 3.4), (r - 5, 3.4), (r - 5, 9), (r - 1, 12), (r, 14), (r, out - 3), (r - 3, out), (r - 7, out), (r - 8.5, out - 3), (9, out - 4), (0, out - 4)], 36)
    grip = [box(-1.4, 1.4, r - .8, r + 1, 13, out - 3).rotate((0, 0, a)) for a in range(0, 360, 24)]
    key = plate(slot((0, -3.4), (0, 3.4), 1.1), out - 7, out)
    barrel = join(cylinder(8, -34, 3.6, 20), box(-4, 4, -4, 26, -36, -31, 1))
    return DASH.put((join(knob, *grip, barrel) - key).translate((u, v, 0)))


def glovebox():
    """The liner behind the lid."""
    x0, x1, y0, y1 = M.LID[0] + 20, M.LID[1] - 20, M.LID[2] + 16, M.LID[3] - 14
    z0, deep = 524., M.GLOVEBOX_DEEP
    front = lambda e: [(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e)]
    outer = hull(from_front(front(0), z0, z0 + 1), from_front([(x0 + 14, y0 + 8), (x1 - 14, y0 + 8), (x1 - 14, y1 - 14), (x0 + 14, y1 - 14)], z0 + deep - 1, z0 + deep))
    inner = hull(from_front(front(2), z0 - 2, z0), from_front([(x0 + 16, y0 + 10), (x1 - 16, y0 + 10), (x1 - 16, y1 - 16), (x0 + 16, y1 - 16)], z0 + deep - 4, z0 + deep - 3))
    rim = from_front(front(-6), z0, z0 + 2) - from_front(front(1), z0 - 5, z0 + 9)
    leaning = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, .33, 1, -.33 * (y0 + y1) / 2]])          # the opening leans as the lid does
    return (join(outer - inner, rim)).transform(leaning)


# --- Ashtray ----------------------------------------------------------------------------------------------------------------
def moulding():
    """The grey moulding under the lip, boxed out round the ashtray. Its right end turns back to the steel panel round a soft corner."""
    front, steel = (curve([(y, z) for z, y in line[::-1]]) for line in (M.MOULDING_FRONT[:4], M.STEEL))
    end, bow = curve(M.MOULDING_END), curve(M.MOULDING_ROUND)

    def body(thick):
        rows, turn = [], np.linspace(0, np.pi / 2, 7)
        for y in np.r_[664, 678, 684, 692, 700, 712, 724, 736, 746, 753, 760.5] - (thick > 0) * 2.5:
            zf, xe, r = front(y) + thick, end(y) + thick, max(bow(y) - thick, 1)
            zs = max(steel(y), zf + 6) + 4 * thick
            corner = np.c_[xe + r - r * np.sin(turn), zf + r - r * np.cos(turn)]
            plan = np.vstack([[M.MOULDING_X - thick, zf], corner, [xe, max(zs, zf + r + 1)], [M.MOULDING_X - thick, max(zs, zf + r + 1)]])
            rows.append(np.c_[plan[:, 0], np.full(len(plan), y), plan[:, 1]])
        return as_solid(loft(rows))
    (z0, y0), (z1, y1) = M.MOULDING_LOW
    line = lambda up: along_x([(z0, y0 + up), (z0, 800), (z1, 800), (z1, y1 + up)], 300, -300)
    a = M.ASHTRAY
    solid = (body(0) ^ line(0)) - (body(3.) ^ line(3)) - box(a[0] - 1.5, a[1] + 1.5, a[2] - 1.5, 800, 400, 700)
    trim = from_front([(108, 697), (-138, 697), (-138, 682), (108, 682)], 496.4, 500.5)            # the raised frame under it
    trim = trim - from_front([(104.5, 693.5), (-134.5, 693.5), (-134.5, 676), (104.5, 676)], 480, 499)
    return merge(solid, trim)


def ashtray():
    x0, x1, y0, y1 = M.ASHTRAY
    g0, g1, top = M.ASHTRAY_GRIP
    front = [(495.4, 759), (499.2, 747), (500, y0), (503, y0), (503, 756)]
    lid = along_x(front, x1, x0) - from_front([(g0, y0 - 5), (g0 + 9, top), (g1 - 9, top), (g1, y0 - 5)], 480, 700)
    grip = along_x([(503, top + 2), (522, top + 2), (524, y0 + 1), (521, y0 + 1), (519, top - 1), (503, top - 1)], g1, g0)
    tray = box(x0 + 8, x1 - 8, y0 + 12, y1 - 6, 503, 580) - box(x0 + 10, x1 - 10, y0 + 14, y1 + 5, 526, 578)
    return merge(lid, grip, tray)


# --- Lamps, switches, lighter -------------------------------------------------------------------------------------------------
def on_steel(x, y):
    """The frame on the lower steel panel at this place: w looks towards the seats."""
    line = np.array(M.STEEL, float)
    k = next(i for i in range(len(line) - 1) if line[i, 1] >= y >= line[i + 1, 1])
    (z0, y0), (z1, y1) = line[k], line[k + 1]
    n = vec(0, z0 - z1, y1 - y0)
    return Frame((x, y, z0 + (z1 - z0) * (y - y0) / (y1 - y0)), y=(0, 1, 0), z=n)


def brake_lamp():
    ring = turned([(0, -16), (9, -16), (9, -2), (14.5, -2), (14.5, .5), (13, 2.4), (9.4, 2.4), (9.4, .6), (0, .6)], 32)
    lens = turned([(0, .6), (8.6, .6), (8.6, 6), (7.2, 9.4), (3.6, 11), (0, 11.4)], 32)
    return on_steel(*M.BRAKE_LAMP).put(join(ring, lens, *[box(s * 4 - .4, s * 4 + .4, -3, 3, -25, -15.5) for s in (-1, 1)]))


def lever_strip():
    """Handle of the bonnet release, which lies flat on the steel panel."""
    x0, x1, y0, y1 = M.LEVER_STRIP
    line = [(z, y) for z, y in M.STEEL if y1 < y < y0]
    z = lambda y: np.interp(-y, [-q for _, q in M.STEEL], [p for p, _ in M.STEEL])
    path = [(z(y0), y0), *line, (z(y1), y1)]
    face = [(p - 6.5, q - 3) for p, q in path]
    return along_x(np.vstack([[(p - .4, q) for p, q in path], face[::-1]]), x1, x0) - along_x(np.vstack([[(p - 5.2, q - 6) for p, q in path], [(p - 20, q - 12) for p, q in path[::-1]]]), x1 - 3.5, x0 + 3.5)


def rocker(left, sign=False):
    """One of the two switches. left: hazard lights, otherwise the heated rear window."""
    x0, x1, y0, y1 = M.SWITCHES
    middle = (x0 + x1) / 2
    a, b = (middle + .4, x1 - .6) if left else (x0 + .6, middle - .4)
    (u0, v0), (u1, v1) = uv(b, y0 + .6), uv(a, y1 - .6)
    body = plate(rect(u0, u1, v0, v1, 1.5), -3, 1.2, .8) - plate(rect(u0 + 4, u1 - 4, v0 + 4.5, v1 - 4.5, 1), -1, 5)
    window = plate(rect(u0 + 5, u1 - 5, v1 - 17, v1 - 5.5, 1), -3, 1.6, .6)
    c = (u0 + u1) / 2
    rock = hull(box(u0 + 5, u1 - 5, v0 + 5.5, v1 - 19, -3, -1), box(u0 + 5.4, u1 - 5.4, v0 + 8, v0 + 17, -2, 8.6, 1), box(u0 + 5.4, u1 - 5.4, v1 - 24, v1 - 20, -2, 1.6, .5))
    # Fine grooves run up the projecting lip of each paddle (162335, estimated).
    ribs = [box(x - .35, x + .35, v0 + 9, v0 + 16, 8, 9.3, .25) for x in np.linspace(c - 6, c + 6, 9)]
    case = box(u0 + 3, u1 - 3, v0 + 6, v1 - 8, -34, -2.5, 1)
    pins = [box(c + s - .4, c + s + .4, v0 + q, v0 + q + 6, -42, -33) for s in (-6, 0, 6) for q in (12, 26)]
    if sign:
        return DASH.put(window_sign(left).translate((c, v1 - 11.2, 1.63)))
    return DASH.put(join(body, window, rock, *ribs, case, *pins))



def window_sign(left):
    if left:
        triangle = lambda r: outline([(0, r), (-r * .87, -r / 2), (r * .87, -r / 2)])
        return plate((triangle(5) - triangle(3.4)) + (triangle(2) - triangle(.9)), 0, .7)
    frame = rect(-4.8, 4.8, -3, 3, 1) - rect(-3.9, 3.9, -2.1, 2.1, .6)
    waves = [outline([(x - .36, -4), (x + .36, -4), (x + .36, .5), (x + .93, .5),
                      (x, 1.95), (x - .93, .5), (x - .36, .5)]) for x in (-2, 0, 2)]
    return plate(frame + waves[0] + waves[1] + waves[2], 0, .7)


def dimmer():
    x, y, r = M.DIMMER
    u, v = uv(x, y)
    knob = join(cylinder(r, .5, 12, 24, 1.4), *[box(r - .6, r + .6, -.7, .7, 2, 10).rotate((0, 0, a)) for a in range(0, 360, 30)], box(-.5, .5, 1.5, r - .8, 12, 12.7))
    body = join(cylinder(3, -8, 2, 12), cylinder(5.5, -5.2, -3.9, 16), cylinder(13, -22, -7, 28, 1), box(-7, 7, -18, -10, -24, -20))
    return DASH.put(join(knob, body).translate((u, v, 0)))


def lighter(centre=False):
    x, y, r = M.LIGHTER
    u, v = uv(x, y)
    # The black centre is recessed inside a thin polished rim (162335, profile estimated).
    ring = turned([(12, -2), (14, -2), (14, 2.6), (13.6, 3.5), (12.5, 3.5), (12, 2.8)], 40)
    bezel = turned([(14, -2), (r - .4, -2), (r - .4, .6), (r - 1.4, 1.8), (14, 1.8)], 40)
    knob = turned([(0, -1.4), (11.8, -1.4), (11.8, 2.2), (11, 2.6), (9, 1.8), (0, 1.2)], 40)
    case = join(cylinder(11.5, -44, -1.5, 32), cylinder(13, -30, -8, 32), box(-3, 3, -.5, .5, -54, -43.5))
    body = join(bezel, knob) if centre else join(ring, case)
    return DASH.put(body.translate((u, v, 0)))


# --- Radio -------------------------------------------------------------------------------------------------------------------
def radio():
    """A CD radio of standard size without its front."""
    x0, x1, y0, y1 = M.RADIO
    (a, c), (b, d) = uv(x1 - .8, y0 + .8), uv(x0 + .8, y1 - .8)
    frame = plate(rect(a, b, c, d, 1.5) - rect(a + 4, b - 4, c + 3, d - 3, 1), -6, 5, 1)
    face = plate(rect(a + 3, b - 3, c + 2, d - 2), -9, -1)
    disc_slot = box(a + 22, b - 30, d - 15, d - 8, -8, 1)
    step = box(a + 9, b - 10, c + 5, c + 19, -5, 1, 1)
    plug = join(box(b - 42, b - 20, c + 17, c + 31, -2, 3.2, .6)) - box(b - 40, b - 22, c + 19, c + 29, 1, 5)
    contacts = [box(b - 39 + 3.2 * i, b - 37.4 + 3.2 * i, c + q, c + q + 3.6, 0, 1.9) for i in range(5) for q in (20, 24.6)]
    button = box(a + 9, a + 18, d - 15, d - 6, -2, 1.2, .6)
    clip = join(box(a - 4, a + 6, c + 14, c + 20, -1, 2, .6), cylinder(3.6, -1, 2.6, 16).translate((a - 3, c + 17, 0)))
    case = box(a + 3, b - 3, c + 1.5, d - 1.5, -150, -8, 1)
    # The lower channel is recessed, with two catches alongside it (162322, estimated).
    catches = [join(cylinder(2.8, -4, 2, 12), screw(2, 1).translate((0, 0, 2))).translate((x, c + 16, 0)) for x in (a + 34, b - 14)]
    return DASH.put(join(frame, face - disc_slot - step, plug, *contacts, button, clip, case, *catches))


def parts():
    n = DASH.axes[:, 2]
    yield Part("dashboard", "Dashboard body", "Torpedo (panel de instrumentos de chapa)", steel_body(), "black painted steel", "scan",
               "lip, face and where its ends begin to bend measured in nine photos, 2 to 5 mm; the frame behind the panels is estimated", [(55, "1"), (55, "2")])
    yield Part("crash-pad", "Crash pad", "Tapizado del torpedo (almohadilla)", crash_pad(), "black vinyl", "scan",
               "edges and lip measured in eleven photos, 2 to 6 mm; its end under the windscreen is estimated", [(55, "28")])
    yield Part("dash-panel", "Wood panel round the instruments", "Marco del tablero imitación madera", wood_panel(), "wood trim", "scan",
               "face and openings measured in nine photos, 2 mm; its left end 10 mm", [(59, "33"), (59, "34")])
    for side, spot, dx in (("left", M.VENT_LEFT, .10), ("right", M.VENT_RIGHT, -.10)):
        yield Part(f"air-vent-{side}", f"Air vent, {side}", f"Tobera de ventilación {'izquierda' if side == 'left' else 'derecha'}", vent, "black plastic", "scan",
                   "middle and radius measured in the photos; " + ("place 10 mm" if side == "left" else "3 mm"), [(45, "22")], id="air-vent",
                   place=Frame(DASH(*uv(*spot), .8), y=DASH.axes[:, 1], z=n))
    yield Part("vent-panel", "Panel round the right air vent", "Moldura de tobera derecha", vent_panel(), "black plastic", "scan", "outline measured in five photos, 3 mm", [(55, "26")])
    yield Part("glovebox-lid", "Glovebox lid with its lock", "Tapa de guantera con cierre", merge(glovebox_lid(), glovebox_lock()), "black plastic", "scan", "outline measured in five photos, 3 mm; knob 4 mm", [(55, "9"), (55, "12"), (55, "13"), (55, "15a"), (55, "16")])
    yield Part("glovebox", "Glovebox liner", "Receptáculo de guantera", glovebox(), "black board", "estimated", "hidden behind the lid; fits the lid's opening", [(55, "5")])
    yield Part("ashtray-moulding", "Moulding round the ashtray", "Moldura del cenicero", moulding(), "dark grey plastic", "scan", "corners and face measured in up to ten photos, 2 to 3 mm", [(55, "35")])
    yield Part("ashtray", "Ashtray", "Cenicero", ashtray(), "dark grey plastic", "scan", "front measured in eight photos, 3 mm; the tray behind it is estimated", [(55, "22"), (55, "23")])
    yield Part("brake-warning-lamp", "Brake failure lamp", "Luz de aviso de falla de freno", brake_lamp(), "red plastic", "scan", "photos 162328 and 162330, on the measured steel panel, 5 mm", [(55, "34")])
    yield Part("bonnet-release", "Bonnet release handle", "Manija de apertura de capot", lever_strip(), "black plastic", "scan", "photos 162328 and 162330, on the measured steel panel, 5 mm", [(31, "20")])
    yield Part("hazard-switch", "Hazard light switch", "Tecla de balizas", rocker(True), "dark red plastic", "scan", "measured in ten photos, 2 mm; hidden part from the drawing", [(59, "38")])
    yield Part("heated-window-switch", "Heated rear window switch", "Tecla de luneta térmica", rocker(False), "black plastic", "scan", "measured in ten photos, 2 mm; hidden part from the drawing", [(59, "37")], id="heated-window-relay")
    yield Part("hazard-switch-sign", "Hazard switch symbol", "Símbolo de balizas", rocker(True, True), "white print", "estimated", "double triangle in 162335", [(59, "38")])
    yield Part("heated-window-switch-sign", "Heated window switch symbol", "Símbolo de luneta térmica", rocker(False, True), "white print", "estimated", "window and three arrows in 162335", [(59, "37")])
    yield Part("cigar-lighter-centre", "Cigar lighter centre and bezel", "Centro y marco del encendedor", lighter(True), "black plastic", "estimated", "dark centre and bezel in 162335", [(59, "44")])
    yield Part("dash-dimmer", "Dashboard light dimmer", "Reóstato de luz de tablero", dimmer(), "black plastic", "drawing", "place from Ford's drawing; the steering wheel hides it in the photos", [(59, "41"), (59, "43")])
    yield Part("cigar-lighter", "Cigar lighter", "Encendedor", lighter(), "chromed metal", "scan", "measured in nine photos, 2 mm; hidden part from the drawing", [(59, "44"), (59, "45")])
    yield Part("radio", "Radio without its front", "Radio (sin frente)", radio(), "grey metal", "scan", "a CD radio, not the original; front measured in seven photos, 2 mm; depth as standard", [(208, "1")])
