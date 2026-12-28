"""The painted panels, cut out of the shell along the measured shut lines. Everything is built on the driver's side
and mirrored. The rear arches, fuel flap, cowl, hood fittings and the break in the rear skirt are asymmetrical."""
import math

import numpy as np

import measurements as M
import shell as S
from mesh import SHUT, WELD, Chart, Edge, Part, back_chart, front_chart, panel, rounded, seat, side_chart, top_chart, unit, wrap_chart
from shell import Line

PAINT, INNER, RUBBER = "paint", "inner", "rubber"
OPEN = Edge(0, .003, .016, .010)               # rolled edge of an arch or a skirt
HOLE = Edge(0, .003, .012, .006)               # opening that a lamp or a seal fills
door_front, door_pillar, door_rear, door_top = Line(M.DOOR_FRONT), Line(M.DOOR_PILLAR), Line(M.DOOR_REAR), Line(M.DOOR_TOP)
skirt_front, skirt_rear = Line(M.SKIRT_FRONT), Line(M.SKIRT_REAR)
quarter_front = Line(M.QUARTER_FRONT)


def steps(a, b, step=.01):
    return np.linspace(a, b, max(2, int(abs(b - a) / step) + 1))


def smooth_path(nodes, count=60):
    """A soft curve through (a, b) nodes, evenly spaced."""
    q = np.asarray(nodes, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    line = Line([(t, *p) for t, p in zip(d, q)])
    return line(np.linspace(0, d[-1], count))


def dense(loop, step=.02):
    """More points along a closed flat outline."""
    loop = np.asarray(loop, float)
    out = []
    for a, b in zip(loop, np.roll(loop, -1, 0)):
        n = max(1, int(np.linalg.norm(b - a) / step))
        out.append(a + (b - a) * np.arange(n)[:, None] / n)
    return np.vstack(out)


def side(zy):
    zy = np.asarray(zy, float)
    return S.from_side(zy[:, 0], zy[:, 1])


def top(xz):
    xz = np.asarray(xz, float)
    return S.from_top(xz[:, 0], xz[:, 1])


# --- shut lines as points on the shell (driver's side) -----------------------------------------------------
def door_front_line():
    """From the sill up to where the hood, the fender and the cowl meet."""
    y = steps(M.SILL_BOTTOM + .01, .880, .008)
    return side(np.stack([door_front(y), y], 1))


def door_pillar_line():
    """On up the windscreen pillar and round the corner to the top of the door."""
    y = steps(.880, getattr(M, "PILLAR_ROUND_START", 1.205), .008)
    up = np.stack([door_pillar(y), y], 1)
    corner = rounded([up[-1], (float(door_pillar(getattr(M, "PILLAR_ROUND_Y", (1.2465, 1.2475))[0])), getattr(M, "PILLAR_ROUND_Y", (1.2465, 1.2475))[1]), (.10, float(door_top(.10)))], [0, .035, 0], 8)
    return side(np.vstack([up[:-1], corner[:-1] if len(corner) else corner]))


def door_top_line():
    z = steps(.10, -.509, .012)
    return side(np.stack([z, door_top(z)], 1))


def split(line, y=M.DOOR_BOTTOM):
    """A shut line that becomes a weld below the door: [(points, edge), ...] in the line's own order."""
    low = line[:, 1] < y
    k = int(np.argmax(low != low[0]))
    first, second = line[:k + 1], line[k:]
    if low[0]:                                             # the weld reaches right up to the gap
        near = first[-1] + (first[-2] - first[-1]) * .25
        return [(np.vstack([first[:-1], [near]]), WELD), (np.vstack([[near], first[-1:]]), WELD), (second, SHUT)]
    near = second[0] + (second[1] - second[0]) * .25
    return [(first, SHUT), (np.vstack([second[:1], [near]]), WELD), (np.vstack([[near], second[1:]]), WELD)]


def door_rear_line(low):
    y = steps(1.2530, low, .008)
    return side(np.stack([door_rear(y), y], 1))


def arch(line, hub, a, b):
    ang = steps(a, b, 2.5)
    r = line(ang)
    t = np.radians(ang)
    return side(np.stack([hub + r * np.cos(t), M.HUB_Y + r * np.sin(t)], 1))


def round_foot(sill_, wheel, radius):
    """Round the corner where the sill runs into an arch; sill_ ends and wheel starts there."""
    a, b = sill_[:, [2, 1]], wheel[:, [2, 1]]
    i = max(0, len(a) - 1 - int(np.searchsorted(np.cumsum(np.linalg.norm(np.diff(a[::-1], axis=0), axis=1)), 2.2 * radius)) - 1)
    j = min(len(b) - 1, int(np.searchsorted(np.cumsum(np.linalg.norm(np.diff(b, axis=0), axis=1)), 2.2 * radius)) + 1)
    turn = side(rounded([a[i], a[-1], b[j]], [0, radius, 0], 7)[1:-1])
    half = len(turn) // 2
    return np.vstack([sill_[:i + 1], turn[:half + 1]]), np.vstack([turn[half:], wheel[j:]])


def arch_angle(line, y, rear):
    """Angle at which an arch passes height y, on its rear or front side."""
    ang = np.linspace(140, 200, 400) if rear else np.linspace(-25, 60, 400)
    h = M.HUB_Y + line(ang) * np.sin(np.radians(ang))
    return float(ang[np.abs(h - y).argmin()])


def hood_chart():
    """Rays from above, tipping over to the front past z = 1.78."""
    zf, r, oy = 1.78, .30, .60

    def fn(x, t):
        a = np.clip(t - zf, 0, None) / r
        o = np.stack([x, np.full_like(x, oy), np.minimum(t, zf)], -1)
        d = np.stack([np.zeros_like(x), np.cos(a), np.sin(a)], -1)
        return S.hit(o + .8 * d, -d, 0, .79)
    return Chart(fn, lambda p: (p[:, 0], np.where(p[:, 2] <= zf, p[:, 2], zf + r * np.arctan2(p[:, 2] - zf, p[:, 1] - oy))), (1, .5))


HOOD = hood_chart()


def hood_gap(low):
    """Shut line between hood and fender, from height `low` on the nose over the front edge and back to the cowl."""
    x = float(S.hood_gap_x(1.92))
    front = S.from_front(np.array([x]), np.array([low]))
    t = steps(float(HOOD.inverse(front)[1][0]), .763, .012)
    return HOOD.fn(S.hood_gap_x(np.minimum(t, 1.92)), t)


def cowl_edge():
    """Rear edge of the fender top: from the door corner to the hood corner."""
    q = smooth_path([(.7605, .657), (.747, .686), (.724, .718), (.700, .742), (float(S.hood_gap_x(.763)), .763)], 20)
    return top(q)


def boot_side_line():
    z = steps(M.BOOT_FRONT_Z[-1][1], getattr(M, "BOOT_SIDE_END", -2.13), .012)
    return top(np.stack([S.boot_side(z), z], 1))


def boot_back_line(low):
    """The same shut line down the tail."""
    y = steps(.868, low, .01)
    return S.from_back(np.full_like(y, M.BOOT_LOW_X), y)


def curve_on_shell(a, b, count=24, lift=.1):
    """Shortest-looking line between two points, laid onto the shell."""
    t = np.linspace(0, 1, count)[:, None]
    p = (1 - t) * a + t * b
    for _ in range(8):
        n = S.normal(p)
        f, g = S.inside(p), S.inside(p + n * 1e-4)
        p = p - n * (f / ((g - f) / 1e-4 - 1e-9))[:, None]
    p[0], p[-1] = a, b
    return p


def level_line(a, b, axis, count=20):
    """From a to b round a corner of the car at an even height, seen from an upright axis (x, z)."""
    ax, az = axis
    start, stop = (math.atan2(p[0] - ax, p[2] - az) for p in (a, b))
    stop = start + (stop - start + math.pi) % (2 * math.pi) - math.pi    # the short way round
    turn = np.linspace(start, stop, count)
    d = np.stack([np.sin(turn), np.zeros(count), np.cos(turn)], 1)
    o = np.stack([np.full(count, ax), np.linspace(a[1], b[1], count), np.full(count, az)], 1)
    p = S.hit(o + d * .4, -d, 0, .39)
    p[0], p[-1] = a, b
    return p


NOSE_AXIS, TAIL_AXIS = (.66, 1.80), (.72, -2.06)
REAR_CORNER = top([getattr(M, "REAR_GLASS_CORNER", (.572, -1.270))])[0]
DRIP_END = side([(-1.135, 1.1550)])[0]
PILLAR_FOOT = side([(float(door_pillar(.950)), .950)])[0]


def corner(a, b, c, radius):
    """Just the rounded corner at b, between a and c."""
    return rounded([a, b, c], [0, radius, 0], 7)[1:-1]


def screen_half():
    """Edge of the windscreen opening, from the middle of the roof edge round to the middle of the cowl: (above, below)
    the point where roof and cowl panels join on the pillar."""
    x = steps(0, .55, .025)
    over = np.stack([x, S.screen_top(x)[..., 1]], 1)
    down = smooth_path(M.SCREEN_SIDE[::-1], 60)
    x = steps(.660, 0, .02)
    low = np.stack([x, S.screen_low(x)[..., 1]], 1)
    first, last = down[4], down[-6]
    above = np.vstack([over, corner(over[-1], (.584, float(S.screen_top(.584)[1])), first, .018), down[4:-5]])
    below = np.vstack([[last], corner(last, down[-1], low[0], .016), low])
    return top(above), top(below)


SCREEN_ABOVE, SCREEN_BELOW = screen_half()
SCREEN_FOOT = SCREEN_BELOW[0]


def rear_glass_line():
    """Rear window opening from the roof centre to the boot corner: (above the corner, below it)."""
    q = smooth_path(M.REAR_GLASS, 120)
    corner = getattr(M, "REAR_GLASS_CORNER", (.572, -1.270))
    i = np.abs(q[:, 1] - corner[1]).argmin()
    i = max(i, np.abs(q[:, 0] - corner[0]).argmin())
    a, b = q[:i], q[i + 1:]
    return top(np.vstack([a, [corner]])), top(np.vstack([[corner], b]))


# --- feature lines the triangles follow ------------------------------------------------------------------------
def step_lines(rows=(-.36, .02, .5, .98, 1.36)):
    """Both edges and the middle of the pressed step, over the wheels and along the sill."""
    out = []
    at, height, reach = M.STEP_GAP

    def add(zy):                                           # not where the step melts away
        keep = (zy[:, 1] > .45) & (np.hypot(zy[:, 0] - at, zy[:, 1] - height) > reach * .85)
        for run in np.split(np.arange(len(zy)), np.where(np.diff(keep.astype(int)) != 0)[0] + 1):
            if keep[run[0]] and len(run) > 1:
                out.append(side(zy[run]))
    for t in rows:
        d = (t - .5) * M.STEP_WIDE
        for hub, radius, a, b in ((1.289, M.STEP_ARCH_FRONT, 24, 152), (-1.289, M.STEP_ARCH_REAR, 32, 160)):
            ang = np.radians(steps(a, b, 2))
            low, high = np.full(len(ang), radius - .06), np.full(len(ang), radius + .09)
            for _ in range(24):
                r = (low + high) / 2
                far = S.step_distance(hub + r * np.cos(ang), M.HUB_Y + r * np.sin(ang)) > d
                low, high = np.where(far, r, low), np.where(far, high, r)
            add(np.stack([hub + r * np.cos(ang), M.HUB_Y + r * np.sin(ang)], 1))
        z = steps(1.289 - M.STEP_ARCH_FRONT * .93, -1.289 + M.STEP_ARCH_REAR * .93, .02)
        low, high = np.full(len(z), .44), np.full(len(z), .60)
        for _ in range(24):
            y = (low + high) / 2
            far = S.step_distance(z, y) > d
            low, high = np.where(far, y, low), np.where(far, high, y)
        add(np.stack([z, y], 1))
    turn = np.radians(np.arange(0, 361, 12))
    for t in (.25, .42, .54, .66, .78):                    # rings where it melts away, spaced as finely as it bends
        out.append(side(np.stack([at + t * reach * np.cos(turn), height + t * reach * np.sin(turn)], 1)))
    return out


def shoulder_lines(a, b, below=(-.055, -.034, -.019, -.008), above=(.002, .012, .024), ledge=()):
    """Rows along the crease under the windows and on the fenders, and on the ledge above it."""
    z = steps(a, b, .03)
    y = S.shoulder_y(z)
    out = [side(np.stack([z, y + d], 1)) for d in (*below, *ledge)]
    corner = S.half_width(z) - M.SHOULDER_IN
    return out + [top(np.stack([corner - d, z], 1)) for d in above]


STEP = step_lines()


# --- panels --------------------------------------------------------------------------------------------------
def front_fender():
    chart = wrap_chart((.50, .58), (.62, 1.60))
    low = M.SILL_BOTTOM + .01
    rear, front = arch_angle(S.arch_front, low, True), -5
    gap = door_front_line()[::-1]
    sill = side(np.stack([steps(gap[-1][2], 1.289 + float(S.arch_front(rear)) * np.cos(np.radians(rear)), .02),
                          np.full(len(steps(gap[-1][2], 1.289 + float(S.arch_front(rear)) * np.cos(np.radians(rear)), .02)), low)], 1))
    wheel = arch(S.arch_front, 1.289, rear, front)
    sill, wheel = round_foot(sill, wheel, .022)
    x = M.SEAM_FRONT
    seam_low = S.from_front(np.array([x]), np.array([float(skirt_front(x))]))[0]
    lower = curve_on_shell(wheel[-1], seam_low, 16)
    y0, y1 = M.INDICATOR_Y
    seam = S.from_front(np.full(12, x), np.linspace(float(skirt_front(x)), y0, 12))
    under = level_line(seam[-1], side([M.INDICATOR_SIDE[-1]])[0], NOSE_AXIS)
    rise = side(smooth_path(M.INDICATOR_SIDE[::-1], 24))
    inner_top = hood_gap(y1)[0]
    over = level_line(rise[-1], inner_top, NOSE_AXIS)
    hood = hood_gap(y1)
    part = Part()
    panel(part, PAINT, chart, [[*split(gap), (sill, OPEN), (wheel, OPEN), (lower, OPEN), (seam, WELD), (under, HOLE), (rise, HOLE), (over, HOLE),
                                (hood, SHUT), (cowl_edge()[::-1], SHUT)]],
          lines=STEP + shoulder_lines(1.86, .64), back=.014, back_material=INNER)
    return part


def rear_fender(right):
    chart = wrap_chart((.45, .60), (-1.93, -.40))
    low = M.SILL_BOTTOM + .01
    line = S.rear_arch(right)
    front, back = arch_angle(line, low, False), 166
    gap = door_rear_line(low)
    z = steps(getattr(M, "REAR_SILL_END", -.545), -1.289 + float(line(front)) * np.cos(np.radians(front)), .02)
    sill = side(np.stack([z, np.full_like(z, low)], 1))
    wheel = arch(line, -1.289, front, back)
    sill, wheel = round_foot(sill, wheel, .022)
    x = M.SEAM_REAR
    seam_low = S.from_back(np.array([x]), np.array([float(skirt_rear(x))]))[0]
    lower = curve_on_shell(wheel[-1], seam_low, 20)
    y0, y1 = M.TAIL_LAMP_Y
    seam = S.from_back(np.full(12, x), np.linspace(float(skirt_rear(x)), y0, 12))
    under = level_line(seam[-1], side([M.TAIL_LAMP_SIDE[-1]])[0], TAIL_AXIS)
    rise = side(smooth_path(M.TAIL_LAMP_SIDE[::-1], 40))
    corner = S.from_back(np.array([M.TAIL_LAMP_X - .002]), np.array([y1]))[0]
    over = level_line(rise[-1], corner, TAIL_AXIS)
    up = boot_back_line(y1)[::-1]
    boot = boot_side_line()[::-1]
    lead = curve_on_shell(up[-1], boot[0], 10)
    _, glass = rear_glass_line()
    glass = glass[::-1]
    strip = curve_on_shell(boot[-1], glass[0], 6)
    weld = curve_on_shell(REAR_CORNER, DRIP_END, 24)
    rear = side(smooth_path(M.QUARTER_REAR, 60))
    lowq = side(smooth_path(M.QUARTER_LOW, 50))
    y = steps(.9165, 1.247, .012)
    frontq = side(np.stack([quarter_front(y), y], 1))
    top_strip = curve_on_shell(frontq[-1], gap[0], 6)
    quarter = [(rear, HOLE), (lowq, HOLE), (frontq, HOLE), (top_strip, WELD)]
    if hasattr(M, "REAR_DOOR_TOP"):
        weld = curve_on_shell(REAR_CORNER, gap[0], 24)
        quarter = []
    loops = [[*split(gap), (sill, OPEN), (wheel, OPEN), (lower, OPEN), (seam, WELD), (under, HOLE), (rise, HOLE), (over, HOLE), (up, SHUT),
              (lead, SHUT), (boot, SHUT), (strip, HOLE), (glass, HOLE), (weld, WELD), *quarter]]
    lines = STEP + shoulder_lines(-2.12, -.52, above=(), ledge=(.002, .010, .020, .032, .046, .062))
    part = Part()
    if right:
        hole = side(rounded(M.FUEL_FLAP, .024, 5))
        hole = np.vstack([hole, hole[:1]])
        loops.append([(hole, SHUT)])
        lid = filler_cup(part, hole)
        return panel(part, PAINT, chart, loops, step=.024, lines=lines, back=.016, back_material=INNER), lid
    return panel(part, PAINT, chart, loops, step=.024, lines=lines, back=.016, back_material=INNER)


def filler_cup(part, hole):
    """Flanged cup with an open bottom round the tilted filler. Neck, clamp and cap belong to systems."""
    end, way = np.array(M.FILLER_END), unit(M.FILLER_AXIS)
    u = unit(np.cross(way, (0, 1, 0)))
    v = np.cross(u, way)
    # Carry the lip down to the clamp along rays from the neck. Keep the long edges of the mouth straight.
    q = dense(hole[:-1], .009)
    rim = side(q[:, [2, 1]])
    n = S.normal(rim)
    d = rim - end
    circle = unit(d[:, 2:] * u + d[:, 1:2] * v)
    inward = unit(np.cross(n, np.roll(rim, -1, 0) - np.roll(rim, 1, 0)))
    shoulder = rim - n * .015 + .005 * inward
    throat = end + circle * .0347
    rows = [rim - n * .009 - .004 * inward, rim - n * .009 + .003 * inward,
            rim - n * .010 + .0045 * inward, shoulder, shoulder * .85 + throat * .15,
            shoulder * .18 + throat * .82, throat + way * .001, throat - way * .004]
    part.loft(INNER, rows, smooth=50)
    lid = panel(Part(), PAINT, side_chart(), [[(hole, SHUT)]], back=.006, back_material=INNER)
    # Turned rim on the back of the flap and a stiffening bead just inside it.
    seat(lid, INNER, side_chart(), [(hole, SHUT)], [(.005, .0055), (.006, .008), (.009, .008),
                                                   (.011, .006), (.016, .006), (.018, .0075), (.022, .006)], .018)
    # Front edge hinge. The end knuckles are fixed to the wing, the central leaf follows the lid.
    pin = (.838, .750, -1.764)
    for item, lo, hi in ((part, -.032, -.018), (lid, -.0175, .0175), (part, .018, .032)):
        item.lathe(INNER, [(0, lo), (.0025, lo), (.0025, hi), (0, hi)], 12, pin, (0, 1, 0))
    lid.block(INNER, (.831, .733, -1.792), (.8365, .767, -1.765), .001, steps=1)
    for y in (.725, .775):
        part.block(INNER, (.818, y - .010, -1.784), (.836, y + .010, -1.762), .0015, steps=1)
        part.lathe("steel", [(.0045, 0), (.0045, .001), (.0035, .002), (0, .002)], 8, (.836, y, -1.777))
        part.lathe(RUBBER, [(.005, 0), (.005, .003), (.004, .004), (0, .004)], 10, (.831, y, -1.906))
    return lid


def door_outline():
    y0 = M.DOOR_BOTTOM
    front = door_front_line()
    front = front[front[:, 1] > y0 + .022]
    rear = door_rear_line(y0 + .022)
    z0, z1 = float(door_front(y0)), float(door_rear(y0))
    along = steps(z1 + .05, z0 - .05, .02)
    foot = np.vstack([rounded([(z1, y0 + .022), (z1, y0), (z1 + .03, y0)], [0, .005, 0], 2), np.stack([along, np.full_like(along, y0)], 1),
                      rounded([(z0 - .03, y0), (z0, y0), (z0 + .001, y0 + .022)], [0, .005, 0], 2)])
    return [(front, SHUT), (door_pillar_line(), SHUT), (door_top_line(), SHUT), (rear, SHUT), (side(foot), SHUT)]


def door_window():
    """The window opening of the door, as a closed line (z, y)."""
    a, b, c, d = M.DOOR_GLASS
    over = [q for q in M.DOOR_GLASS_TOP if .12 > q[0] > -.44]
    return rounded([a, b, *over, c, d], [.006, .012, *([0] * len(over)), .022, .008], 6)


def door():
    """Outer skin with the window opening, folded edges and an inner side."""
    # The two skins stop separately at the waist. Leave room at the ends for the rounded
    # corners of the pane, including the rear edge which slopes back as it goes up.
    zy = door_window()
    zy[:, 0] += np.where(zy[:, 0] < -.40, -.020 * S.smooth_step((1.22 - zy[:, 1]) / .29), 0.)
    zy[:, 0] += np.where(zy[:, 0] > .50, .007, 0.)
    q = side(zy)
    # Carry the 2 mm setback round both corners without continuing the return across the slot.
    window = [(q, Edge(0, .002, .010, .002)), (q[[-1, 0]], Edge(.002, 0, 0, 0))]
    loops = [door_outline(), window]
    h = side(rounded(M.HANDLE, .014, 4))

    def deep(p):
        x, y, z = p.T
        depth = .033 + .044 * S.smooth_step((.929 - y) / .078) - .007 * S.smooth_step((y - .940) / .12)
        # The lower hem folds back above the step. At the rear leave the latch face exposed.
        bottom = S.smooth_step((.425 - y) / .063)
        latch = S.smooth_step((-.491 - z) / .019) * S.smooth_step((.900 - y) / .060)
        depth += (np.maximum(x - .759, .012) - depth) * bottom
        return depth + (np.minimum(depth, .027) - depth) * latch
    # Follow the inboard face of the glass guide up to the lock, where the inner skin turns out.
    guide = side([(-.476, y) for y in np.linspace(.574, .900, 12)])
    part = Part()
    panel(part, PAINT, side_chart(), loops, back=deep, back_points=guide, back_step=.055, back_material=INNER, lines=STEP + shoulder_lines(.66, -.53, above=(), ledge=(.002, .009, .017)),
          cuts=[[(np.vstack([h, h[:1]]), Edge(0, .002, .012, 0))]])
    return door_inner(part)


def door_inner(part):
    """Returned steel behind the door card, drawn around the lock and the hinge plates."""
    zy = dense(rounded(M.DOOR_INNER, [.017, .012, .017, .025, .032, .023, .011, .019, .020, .012, .012], 3), .065)
    z, y = zy.T
    rim = np.stack([np.full_like(y, .693), y, z], 1)
    along = unit(np.roll(rim, -1, 0) - np.roll(rim, 1, 0))
    inward = np.cross([1, 0, 0], along)
    profile = [(0, .040), (0, .011), (.002, .008), (.007, .006), (.009, .002), (.012, 0)]
    rows = [rim + [dx, 0, 0] + inset * inward for dx, inset in profile]
    x = side(zy)[:, 0]
    latch = S.smooth_step((-.477 - z) / .024)
    reach = np.minimum(x - .018, .748 + .046 * latch)
    reach = np.minimum(reach, .804 - .072 * S.smooth_step((y - .832) / .066))
    # The latch and its three fasteners mount at z = -.512. The folded return runs behind the plate.
    for f, recess in ((.68, 0.), (.82, .003), (1., .004)):
        row = rim + recess * inward
        row[:, 0] += .012 + f * (reach - .705)
        rows.append(row)
    part.loft(INNER, rows, smooth=48)
    # Perimeter fold just inside the door card. Its rear end and lower edge show on the open door.
    rows = [rim + [dx, 0, 0] + d * inward for dx, d in ((.001, .02), (-.001, .018), (-.001, .014), (.001, .012))]
    return part.loft(RUBBER, rows, smooth=50)


def seal(part, line, radius):
    """Continuous round rubber. Orient the section on the seat so it also follows the corners of the posts."""
    t = unit(np.roll(line, -1, 0) - np.roll(line, 1, 0))
    across = unit(np.cross(S.normal(line), t))
    out = np.cross(t, across)
    a = np.arange(8) * (2 * np.pi / 8)
    rings = [line + radius * (c * across + s * out) for c, s in zip(np.cos(a), np.sin(a))]
    return part.loft(RUBBER, rings[::-1] + [rings[-1]], True, False, 58)


def door_frame():
    """What the door closes on: post, sill and roof edge around the opening, with the rubber seal."""
    part = Part()
    # Inside/ supplies the clip-on seal and striker. Form the channel from the outer skin
    # to the flange measured under that seal, including the deeper recess at the windscreen pillar.
    front, pillar, roof, rear, _ = (p for p, edge in door_outline())
    lead = np.vstack([front[:-1:4], pillar[:-1:2], roof[:1]])
    top = roof[1:-1:3]
    tail = np.vstack([rear[::4], rear[-1:]]) if (len(rear) - 1) % 4 else rear[::4]
    q = np.vstack([lead, top, tail])
    y = np.r_[np.interp(lead[:, 1], [.337, .88, 1.17, 1.254], [.358, .85, 1.14, 1.218]),
              np.full(len(top), 1.22), np.interp(tail[:, 1], [.337, .706, 1.253], [.389, .706, 1.216])]
    z = np.r_[Line(M.JAMB_FRONT)(y[:len(lead)]), np.interp(top[:, 2], [-.509, .1], [-.526, .03]),
              Line(M.JAMB_REAR)(y[-len(tail):])]
    flange = np.stack([Line(M.JAMB_X)(y), y, z], 1)
    n = S.normal(q)
    outward = unit(np.cross(n, np.gradient(q, axis=0)))
    edge = q - .019 * n + .005 * outward
    corner = .52 * edge + .48 * flange
    bend = unit((flange - edge) * [0, 1, 1])
    corner -= bend * .006
    rows = [edge + .010 * outward, edge, edge - .002 * n - .002 * outward,
            .12 * edge + .88 * corner, corner, .90 * corner + .10 * flange,
            flange + .006 * outward + [.004, 0, 0], flange + .003 * outward, flange - .006 * outward]
    part.loft(INNER, rows[::-1], False, smooth=50)
    part.loft(RUBBER, [edge + .002 * n, edge + .003 * n - .002 * outward, edge - .002 * n - .004 * outward][::-1], False, smooth=50)
    return part


def hood_front_line():
    """Lower edge of the hood's lip, above the lamps and the grille."""
    x = steps(float(S.hood_gap_x(1.92)), 0, .02)
    return S.from_front(x, np.full_like(x, .7305))


def closed(half):
    """Half an outline from the front centre round the driver's side to the rear centre, completed by its mirror."""
    twin = [(p[::-1] * [-1, 1, 1], e) for p, e in half[::-1]]
    return half + twin


def crease_lines():
    """The two raised lines along the hood, and its rounded front edge."""
    t = steps(.78, 2.02, .03)
    x = S.hood_crease_x(t)
    out = [HOOD.fn(sign * (x + d), t) for sign in (1, -1) for d in (-.012, -.005, .005, .012)]
    x = steps(-.655, .655, .04)
    return [HOOD.fn(x, np.full_like(x, t)) for t in (1.93, 1.965, 1.99, 2.01, 2.03, 2.05, 2.075)] + out


def pressing(part, surface, outline, holes, up, step=.046):
    """A perforated pressing described in plan. Holes are (outline, folded edge)."""
    def normal(p):
        x, z = p[:, 0], p[:, 2]
        dx = surface(x + .0005, z) - surface(x - .0005, z)
        dz = surface(x, z + .0005) - surface(x, z - .0005)
        return up * unit(np.cross(dz, dx))

    chart = Chart(surface, lambda p: (p[:, 0], p[:, 2]), normal=normal)
    loops = []
    for q, edge in [(outline, Edge(0, .002, .012, 0)), *holes]:
        ring = chart.at(np.vstack([q, q[:1]]))
        loops.append([(ring, edge)])
    return panel(part, INNER, chart, loops, step=step, bend=12, corner=23)


def opening(x, z, width, length, radius):
    q = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [.5 * width, .5 * length]
    return rounded(q + [x, z], radius, 4)


def round_hole(x, z, radius):
    a = np.arange(24) * (2 * np.pi / 24)
    return np.stack([x + radius * np.cos(a), z + radius * np.sin(a)], 1)


def hood_frame(part):
    """Deep-drawn inner panel. The seven large windows expose the underside of the outer skin."""
    def underside(x, z):
        # Local draw at the prop socket. The rest of the pressing clears the stored rod.
        pocket = S.smooth_step((.085 - np.abs(x - M.HOOD_STAY_SLOT[0])) / .05) * S.smooth_step((z - 1.827) / .058)
        return np.stack([x, S.deck_y(z, x) - M.HOOD_FRAME_DEPTH - .019 * pocket, z], -1)

    half = np.array(M.HOOD_FRAME)
    boundary = rounded(np.vstack([half, [-.294, 1.930], [-.387, 1.930], half[-3:0:-1] * [-1, 1]]), .020, 4)
    window = Edge(0, .006, .014, .005)
    slot = Edge(0, .001, .003, 0)
    holes = []
    for x, z, w, h, r in M.HOOD_WINDOWS:
        for sign in ((1, -1) if x else (1,)):
            holes.append((opening(x * sign, z, w, h, r), window))
    for x, z, w, h in M.HOOD_SLOTS:
        for sign in ((1, -1) if x else (1,)):
            holes.append((opening(x * sign, z, w, h, min(w, h) / 2), slot))
    for x, z, r in M.HOOD_HOLES:
        for sign in (1, -1):
            holes.append((round_hole(x * sign, z, r), slot))
    holes.extend([(opening(-.078, 1.840, .019, .036, .009), slot), (round_hole(-.055, 1.834, .005), slot)])
    holes.append((opening(*M.HOOD_STAY_SLOT, .005), slot))
    pressing(part, underside, boundary, holes, -1)
    # The short straps bolt to the moving half of each hinge. The plates on the body belong to structure.
    x, a, b, w = M.HOOD_SHOES
    for sign in (1, -1):
        q = opening(sign * x, (a + b) / 2, w, b - a + .025, .007)
        strip = underside(q[:, 0], q[:, 1])
        part.loft("steel", [strip + [0, .001, 0], strip - [0, .003, 0]], True, True)
        for z in (a, b):
            p = underside(sign * x, z)
            part.lathe("steel", [(.010, .003), (.010, .005), (.007, .005), (.007, .010), (0, .010)], 6, p, (0, -1, 0))
    x, z = M.HOOD_BUTTONS
    for sign in (1, -1):
        part.lathe(RUBBER, [(.018, -.002), (.018, .004), (.014, .009), (.013, .016), (0, .016)], 16, underside(sign * x, z), (0, -1, 0))
    return part


def hood_rod():
    """Build across the front crossmember. The pivot is parallel to Z. The standing tip fixes the swing."""
    part = Part()
    foot = np.array(M.HOOD_ROD_FOOT)
    x, y, z = M.HOOD_ROD_TIP - foot
    rise = .013
    reach = math.sqrt(x * x + y * y - rise * rise)
    angle = math.degrees(math.atan2(y, x) - math.atan2(rise, reach))
    tip = np.array([reach, rise, z])
    path = [[0, 0, -.014], [0, 0, z - .010], [.001, .001, z - .005], [.005, .003, z - .001],
            [.011, .004, z], [.028, .005, z], tip - [.012, 0, 0], tip - [.005, 0, 0], tip,
            tip + [.005, 0, -.002], tip + [.010, 0, -.009]]
    part.tube("steel", foot + path, .0038, 12)
    axis = unit(tip - path[5])
    for distance in M.HOOD_ROD_SLEEVES:
        p = foot + path[5] + axis * (distance - path[5][0])
        profile = [(.0038, -.021), (.0075, -.021), (.0085, -.020), (.0085, .020), (.0075, .021), (.0038, .021)]
        part.lathe(RUBBER, profile, 14, p, axis)
    return part, angle


def rod_clips(part):
    """The pivot grommet and the sprung clip stay on the crossmember when the rod is raised."""
    foot = M.HOOD_ROD_FOOT
    profile = [(.004, -.009), (.013, -.009), (.015, -.006), (.015, .006), (.013, .009), (.004, .009), (.004, -.009)]
    part.lathe(RUBBER, profile, 20, foot, (0, 0, 1))
    x, y, z = M.HOOD_ROD_CLIP, foot[1] + .012, M.HOOD_ROD_TIP[2]
    part.block(RUBBER, (x - .010, .766, z - .008), (x + .010, y - .004, z + .008), .0015, steps=1)
    for sign in (1, -1):
        path = [(x, h + y, z + sign * d) for h, d in [(-.006, .005), (0, .006), (.004, .004), (.007, .006)]]
        part.sweep(RUBBER, [(-.007, -.001), (.007, -.001), (.007, .001), (-.007, .001)], path, [(0, 0, sign)] * 4)


def hood_catch():
    """Spring, threaded striker, dished cup and hooked safety lever, all carried by the hood."""
    part = Part()
    x, z, r, h, turns = M.HOOD_STRIKER
    y = float(S.deck_y(z, x)) - M.HOOD_FRAME_DEPTH
    p, down = np.array([x, y, z]), (0, -1, 0)
    part.lathe("steel", [(.026, -.004), (.026, .004), (.022, .005), (0, .005)], 6, p, down)
    part.lathe("steel", [(.006, 0), (.006, h - .006), (.007, h - .004), (.004, h + .004), (0, h + .008)], 16, p, down)
    part.lathe("steel", [(.006, h - .013), (.016, h - .009), (.020, h - .004), (.024, h - .002),
                         (.024, h), (.021, h), (.013, h - .005), (.006, h - .006)], 32, p, down, smooth=48)
    t = np.linspace(0, 1, 112)
    a = 2 * np.pi * t * turns
    spring = p + np.stack([r * np.cos(a), -.006 - t * (h - .012), r * np.sin(a)], 1)
    part.tube("steel", spring, .0021, 6)
    x, z, length = M.HOOD_HOOK
    y = float(S.deck_y(z, x)) - M.HOOD_FRAME_DEPTH
    part.block("steel", (x - .024, y - .005, z - .017), (x + .027, y + .005, z + .018), .002)
    part.lathe("steel", [(.008, 0), (.008, .011), (0, .011)], 6, (x - .014, y, z), down)
    path = [(x, y, z), (x, y - .020, z), (x, y - length + .006, z - .010),
            (x, y - length, z - .004), (x, y - length + .009, z + .006)]
    part.sweep("steel", [(-.002, -.008), (.002, -.008), (.002, .008), (-.002, .008)], path, [[0, 0, 1]] * len(path))
    part.block("steel", (x, y - .018, z), (x + .062, y - .010, z + .014), .003)
    return part.lathe(RUBBER, [(.010, 0), (.010, .009), (.004, .025), (0, .025)], 12, (x + .046, y - .012, z), down)


def hood():
    front = hood_front_line()[::-1]
    gap = hood_gap(.7305)
    x = steps(float(S.hood_gap_x(.763)), 0, .02)
    rear = top(np.stack([x, S.hood_rear_z(x)], 1))
    part = Part()

    def hem(p):
        # Keep the measured edge of the raised hood. The skin is thinner where the frame is open.
        x, z = np.abs(p[:, 0]), p[:, 2]
        deep, thin, width = M.HOOD_RIM
        distance = np.minimum.reduce([S.hood_gap_x(z) - x, z - S.hood_rear_z(x), S.nose_z(x, .7305) - z])
        return deep - (deep - thin) * S.smooth_step((distance - .012) / width)
    panel(part, PAINT, HOOD, [closed([(front, SHUT), (gap, SHUT), (rear, SHUT)])], back=hem, back_material=INNER,
          back_step=.046, step=.045, lines=crease_lines())
    return hood_frame(part)


def boot_chart():
    zb, oy = -2.03, .74

    def fn(x, t):
        a = np.clip(-t + zb, 0, None) / .22
        o = np.stack([x, np.full_like(x, oy), np.maximum(t, zb)], -1)
        d = np.stack([np.zeros_like(x), np.cos(a), -np.sin(a)], -1)
        return S.hit(o + .55 * d, -d, 0, .54)
    return Chart(fn, lambda p: (p[:, 0], np.where(p[:, 2] >= zb, p[:, 2], zb - .22 * np.arctan2(zb - p[:, 2], p[:, 1] - oy))), (.5, 1))


def boot_lines():
    """Rows along the lines pressed into the lid, and rings around the plate recess."""
    half, low, high, _ = M.PLATE_RECESS
    out = []
    for d in (-.0015, .003, .007, .0115):                  # rings from the rim of the recess to its floor
        ring = dense(rounded([(half - d, low + d), (half - d, high - d), (-half + d, high - d), (-half + d, low + d)], .004, 2), .05)
        ring = np.vstack([ring, ring[:1]])
        out.append(S.from_back(ring[:, 0], ring[:, 1]))
    x = steps(-.665, .665, .04)
    chart = boot_chart()
    out += [row for row in (chart.fn(x, np.full_like(x, t)) for t in (-2.135, -2.165, -2.185, -2.205, -2.225)) if row[:, 1].min() > .866]
    x = steps(-.675, .675, .02)
    for at, _, wide in M.BOOT_LINES:
        for d in (-1.05, -.5, 0, .5, 1.05):
            out.append(S.from_back(x, np.full_like(x, at + d * wide)))
    return out


def boot_outline():
    x = steps(0, .641, .02)
    front = top(np.stack([x, S.boot_front(x)], 1))
    sides = boot_side_line()
    back = boot_back_line(M.BOOT_LOW_Y)
    lead = curve_on_shell(sides[-1], back[0], 10)
    x = steps(M.BOOT_LOW_X, 0, .02)
    low = S.from_back(x, np.full_like(x, M.BOOT_LOW_Y))
    return closed([(front, SHUT), (sides, SHUT), (lead, SHUT), (back, SHUT), (low, SHUT)])


def boot():
    part = Part()

    def hem(p):
        x, y, z = p.T
        edge = np.minimum.reduce([S.boot_side(z) - np.abs(x), S.boot_front(np.abs(x)) - z, y - M.BOOT_LOW_Y])
        return .006 + .021 * S.smooth_step((.046 - edge) / .024)

    panel(part, PAINT, boot_chart(), [boot_outline()], back=hem, back_material=INNER,
          back_step=.068, step=.040, lines=boot_lines())
    return boot_inner(part)


def boot_inner(part):
    """Pressed frame under the deck and the return behind the lock and number plate."""
    def underside(x, z):
        return S.from_top(np.asarray(x), np.asarray(z)) - [0, .028, 0]

    window = Edge(0, .005, .016, .004)
    outline = rounded([(-.613, -1.833), (.613, -1.833), (.638, -2.163), (-.638, -2.163)], .021, 4)
    holes = []
    for x, z, w, h in M.BOOT_WINDOWS:
        for sign in ((1, -1) if x else (1,)):
            holes.append((opening(sign * x, z, w, h, .035), window))
    pressing(part, underside, outline, holes, -1, .063)

    # Form in a flat chart (x, -y), then stand up against the rear face.
    def behind(x, minus_y):
        return np.stack([x, -2.177 + .012 * x * x, minus_y], -1)

    outline = opening(0, -.753, 1.266, .212, .021)
    holes = [(opening(sign * .390, -.759, .352, .122, .029), window) for sign in (1, -1)]
    holes.append((opening(0, -.686, .082, .054, .013), Edge(0, .002, .010, 0)))
    wall = pressing(Part(), behind, outline, holes, 1, .077)
    part.extend(wall.moved(np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])))
    x = steps(-.631, .631, .055)
    edge = underside(x, np.full_like(x, -2.162))
    base = behind(x, np.full_like(x, -.856))[:, [0, 2, 1]] * [1, -1, 1]
    part.loft(INNER, [edge, edge + [0, -.004, -.010], base + [0, .006, 0], base], False, smooth=55)
    for sign in (1, -1):
        x = sign * M.BOOT_SHOE_X
        plate = opening(x, -1.914, .039, .131, .008)
        q = underside(plate[:, 0], plate[:, 1])
        part.loft(INNER, [q + [0, .002, 0], q - [0, .004, 0]], True, True)
        for z in (-1.869, -1.963):
            part.lathe("steel", [(.010, .004), (.010, .006), (.007, .006), (.007, .011), (0, .011)], 6, underside(x, z), (0, -1, 0))
        hinge_arm(part, x)
        part.lathe(RUBBER, [(.012, -.002), (.012, .006), (.010, .010), (0, .010)], 12, (sign * .598, .671, -2.172), (0, 0, 1))
    return part


def hinge_arm(part, x):
    """The curved steel arm runs under the parcel shelf as the lid rises about its effective hinge line."""
    y, z = M.BOOT_HINGE
    # The forward end clears the underside of the shelf shut and stays inside its socket fully raised.
    a = np.radians(np.linspace(-53, 53, 20))
    radial = np.stack([np.zeros_like(a), -np.cos(a), -np.sin(a)], 1)
    centre = np.array([x, y, z]) + M.BOOT_ARM_RADIUS * radial
    section = [(-.009, -.011), (.009, -.011), (.011, -.009), (.011, .009),
               (.009, .011), (-.009, .011), (-.011, .009), (-.011, -.009)]
    return part.sweep(INNER, section, centre, radial, smooth=50)


def rear_glass_foot(x):
    """Lower edge of the rear window's rubber, as z."""
    x0, z0 = M.REAR_GLASS[-1]
    return z0 - .012 * (1 - (x / x0) ** 2)


def boot_frame():
    """The gutter the boot lid closes on, with its seal, and the painted strip under the rear window."""
    part = Part()
    x = steps(-.640, .640, .05)
    glass, lid = rear_glass_foot(x) + .004, S.boot_front(np.abs(x)) + .0025
    rows = [top(np.stack([x, z], 1)) for z in (glass, (glass + lid) / 2, lid + .002)]
    edge = top(np.stack([x, lid], 1))
    n = S.normal(edge)
    part.loft(PAINT, rows + [edge - n * .002, edge - n * .016], False, False, 50)
    # Pair of sockets under the rear shelf, over the swept paths of the two curved hinge arms.
    y0, yfloor, y1, z0, z1 = getattr(M, "BOOT_SOCKET", (.869, .872, .979, -1.840, -1.750))
    for sign in (1, -1):
        x = sign * M.BOOT_SHOE_X
        for edge in (x - .016, x + .016):
            part.block(INNER, (edge - .002, y0, z0), (edge + .002, y1, z1), .001, steps=1)
        part.block(INNER, (x - .018, y0, z0), (x + .018, yfloor, z1), .001, steps=1)
    last = seat(part, INNER, boot_chart(), boot_outline(), [(-.004, .004), (-.004, .042), (.026, .042), (.030, .038), (.034, .038), (.034, .066)], .05)
    return seal(part, last + S.normal(last) * .030, .006)


def cowl():
    """Panel between hood and windscreen, down to the doors."""
    x = steps(0, float(S.hood_gap_x(.763)), .02)
    front = top(np.stack([x, S.hood_rear_z(x)], 1))
    edge = cowl_edge()[::-1]
    y = steps(.880, .950, .008)
    pillar = side(np.stack([door_pillar(y), y], 1))
    foot = curve_on_shell(PILLAR_FOOT, SCREEN_FOOT, 8)
    part = Part()
    # Slotted sheet above a dark plenum. The slots cut only through the outer skin.
    w, pitch, skew = M.COWL_SLOT
    z0, z1 = M.COWL_VENT_Z
    vents = []
    for a, b in M.COWL_VENTS:
        count = round((b - a) / pitch)
        for x in a + (np.arange(count) + .5) * (b - a) / count:
            q = opening(x, (z0 + z1) / 2, w, z1 - z0, w / 2)
            q[:, 0] += skew * (q[:, 1] - z0) / (z1 - z0)
            line = top(np.vstack([q, q[:1]]))
            vents.append([(line, Edge(0, .001, .006, 0))])
    panel(part, PAINT, top_chart(), [closed([(front, SHUT), (edge, SHUT), (pillar, SHUT), (foot, WELD), (SCREEN_BELOW, HOLE)])], back=.026, back_material=INNER, back_step=.05, cuts=vents, corner=20)
    return part


def roof():
    """Roof skin with the windscreen pillars, down to the drip rails."""
    chart = wrap_chart((0., .78), (-1.30, .60), radius=.55)
    base = curve_on_shell(SCREEN_FOOT, PILLAR_FOOT, 8)
    pillar = door_pillar_line()
    pillar = pillar[pillar[:, 1] > .950]
    along = door_top_line()
    qtop = side(smooth_path(M.QUARTER_TOP, 60))
    strip = curve_on_shell(along[-1], qtop[0], 6)
    weld = curve_on_shell(DRIP_END, REAR_CORNER, 24)
    quarter = [(strip, WELD), (qtop, HOLE)]
    if hasattr(M, "REAR_DOOR_TOP"):
        weld = curve_on_shell(along[-1], REAR_CORNER, 24)
        quarter = []
    above, _ = rear_glass_line()
    half = [(SCREEN_ABOVE, HOLE), (base, WELD), (np.vstack([[PILLAR_FOOT], pillar]), SHUT), (along, SHUT), *quarter, (weld, WELD), (above[::-1], HOLE)]
    part = Part()
    panel(part, PAINT, chart, [closed(half)], step=.036, back=.020, back_material=INNER)
    return part


def sill():
    """The strip of body under the door."""
    y0, y1 = M.SILL_BOTTOM + .01, M.DOOR_BOTTOM

    def row(y):
        z = steps(float(door_front(y)), float(door_rear(y)), .02)
        return side(np.stack([z, np.full_like(z, y)], 1))
    y = np.linspace(y0, y1, 6)
    ends = [side(np.stack([line(y), y], 1)) for line in (door_front, door_rear)]
    part = Part()
    # The two folded sheets meet under the sill, inboard of the painted face.
    width, depth = M.SILL_RETURN
    foot = row(y0)
    inner = foot - S.normal(foot) * depth
    part.loft(INNER, [foot, inner, inner - [0, width, 0], inner - [.003, width, 0]], False)
    # The worn top of the step lies above the structural pressing. Nine shallow ribs run across it.
    z = np.r_[-.545, [v + d for v in M.SILL_BEADS for d in (-.018, -.014, -.009, .009, .014, .018)], .662]
    rib = np.r_[0., np.tile([0., .0006, .0025, .0025, .0006, 0.], len(M.SILL_BEADS)), 0.]
    section = [(.691, .369, 0), (.705, .365, 0), (.712, .358, 0), (.716, .356, .4), (.720, .356, 1),
               (.743, .355, 1), (.748, .354, .4), (.750, .351, 0), (.751, .320, 0), (.755, .314, 0), (.766, .312, 0)]
    rows = [np.stack([np.full_like(z, x), h + rib * f, z], 1) for x, h, f in section]
    part.loft(PAINT, rows, False, smooth=48)
    panel(part, PAINT, side_chart(), [[(row(y0), OPEN), (ends[1], WELD), (row(y1)[::-1], SHUT), (ends[0][::-1], WELD)]], back=.03, back_material=INNER)
    return part


def dam_lines():
    """Rings down the edge of the hollow in the air dam."""
    half, low, high, r, _ = M.DAM_RECESS
    out = []
    for d in (-.001, .0035, .007, .0105, .015):
        ring_ = dense(rounded([(half - d, low + d), (half - d, high - d), (-half + d, high - d), (-half + d, low + d)], r - d, 7), .04)
        out.append(S.from_front(ring_[:, 0], ring_[:, 1]))
    return out


def front_panel():
    """Painted strip under the lamps and the skirt below the bumper."""
    x = steps(0, M.SEAM_FRONT, .02)
    low = S.from_front(x, skirt_front(x))
    y0 = M.INDICATOR_Y[0]
    seam = S.from_front(np.full(12, M.SEAM_FRONT), np.linspace(float(skirt_front(M.SEAM_FRONT)), y0, 12))
    x = steps(M.SEAM_FRONT, 0, .02)
    high = S.from_front(x, np.full_like(x, y0))
    half, y0, y1 = M.DAM_OPENING
    holes = [rounded([(-half, y0), (half, y0), (half, y1), (-half, y1)], .012, 3)]
    for corners in M.DAM_SLOTS:
        slot = rounded(corners, .006, 3)
        holes += [slot, slot * [-1, 1]]
    loops = [closed([(low, OPEN), (seam, WELD), (high, HOLE)])]
    for hole in holes:
        ring = S.from_front(hole[:, 0], hole[:, 1])
        loops.append([(np.vstack([ring, ring[:1]]), Edge(0, .002, .014, .002))])
    part = Part()
    # The slotted crossmember and its tray behind this sheet belong to structure/radiator-support-bottom.
    # Sample the inside at both ends of the tray to follow the curve of the recess.
    end = S.from_front(.351, np.linspace(y0, y1 + .03, 6))
    panel(part, PAINT, front_chart(), loops, step=.05, back=.005, back_material=INNER, lines=dam_lines(),
          back_points=np.vstack([end, end * [-1, 1, 1]]))
    w, setback = M.DAM_BRACE
    # Narrow folded strap behind the centre of the slot, following the rake of the skirt.
    path = S.from_front(0., np.linspace(y0 - .004, y1 + .004, 5))
    n = S.normal(path)
    section = rounded([(-w / 2, 0), (-w / 2, -.006), (w / 2, -.006), (w / 2, 0)], .0015, 2)
    part.sweep(PAINT, section, path - n * setback, n, smooth=55)
    return part


def rear_panel():
    """Painted metal under the boot lid and the skirt below the rear bumper."""
    x = steps(0, M.SEAM_REAR, .02)
    low = S.from_back(x, skirt_rear(x))
    y0 = M.TAIL_LAMP_Y[0]
    seam = S.from_back(np.full(12, M.SEAM_REAR), np.linspace(float(skirt_rear(M.SEAM_REAR)), y0, 12))
    under = S.from_back(np.linspace(M.SEAM_REAR, M.BOOT_LOW_X, 6), np.full(6, y0))
    side_ = S.from_back(np.full(5, M.BOOT_LOW_X), np.linspace(y0, M.BOOT_LOW_Y, 5))
    x = steps(M.BOOT_LOW_X, 0, .02)
    high = S.from_back(x, np.full_like(x, M.BOOT_LOW_Y))
    part = Part()
    # The driver's side alone is torn above the replacement tailpipe. Leave the other side intact.
    outline = closed([(low, OPEN), (seam, WELD), (under, HOLE), (side_, SHUT), (high, SHUT)])
    outline[-1] = (S.from_back(-low[::-1, 0], low[::-1, 1]), OPEN)
    tear = np.asarray(M.SKIRT_BREAK)
    before = low[low[:, 0] < tear[0, 0]]
    after = low[low[:, 0] > tear[-1, 0]]
    line = S.from_back(tear[:, 0], tear[:, 1])
    if M.SKIRT_SETBACK:
        outline[:1] = [(np.vstack([before, line[0]]), OPEN), (line, Edge(0, .00055, .006, 0)), (np.vstack([line[-1], after]), OPEN)]

    # The break has lost its folded return. Only the thin edge of the sheet remains.
    def depth(p):
        return .014 - (.011 if M.SKIRT_SETBACK else 0) * S.torn_skirt(p[:, 0], p[:, 1])

    panel(part, PAINT, back_chart(), [outline], step=.04, back=depth, back_material=INNER)
    return part


def bay_edges():
    """The painted edges around the engine bay that meet the scan: bolted flanges beside the hood, the drop of the cowl
    and the strip over the lamps."""
    part = Part()
    flange = Line(M.GUTTER)
    z = steps(.785, 1.86, .06)
    x = S.hood_gap_x(z) + .001
    top_y = S.from_top(x, z)[:, 1]
    a, b = M.GUTTER_X
    y = flange(z)
    rows = [np.stack([x, top_y - .012, z], 1), np.stack([np.full_like(z, a), y + .004, z], 1), np.stack([np.full_like(z, a - .004), y, z], 1),
            np.stack([np.full_like(z, b), y, z], 1), np.stack([np.full_like(z, b - .002), y - .014, z], 1)]
    side_ = Part().loft(INNER, rows[::-1], False, False, 40)
    for at in M.GUTTER_BOLTS:
        h = float(flange(at))
        side_.lathe("steel", [(.011, h), (.011, h + .002), (.0075, h + .002), (.0075, h + .008), (0, h + .008)], 6, ((a + b) / 2, 0, at), (0, 1, 0))
    side_.block(RUBBER, (.644, .858, .890), (.668, .872, .918), .004)
    part.extend(side_.both())

    x = steps(-.655, .655, .06)
    back = S.hood_rear_z(np.abs(x)) - .001
    edge = S.from_top(x, back)[:, 1]
    # The return rises over the heater and wiper motor in the middle of the scuttle.
    ledge = .862 + .023 * S.smooth_step((.625 - np.abs(x)) / .157)
    rows = [np.stack([x, edge - .012, back], 1), np.stack([x, ledge + .004, back + .002], 1), np.stack([x, ledge, back + .006], 1),
            np.stack([x, ledge, back + .030], 1), np.stack([x, ledge - .016, back + .032], 1)]
    part.loft(INNER, rows, False, False, 40)

    rod_clips(part)
    return slam_panel(part)


def slam_panel(part):
    """Sheet above the lamps. The thicker latch plate beneath the opening belongs to the structure group."""
    def surface(x, z):
        front = S.nose_z(x, .72)
        width = front - .010 - 1.815
        t = np.clip((z - 1.815) / width, 0, 1)
        y = .750 - .032 * S.smooth_step((t - .60) / .40)
        pocket = S.smooth_step((.094 - np.abs(x)) / .035) * S.smooth_step((z - 1.810) / .022)
        return np.stack([x, y - .009 * pocket, z], -1)

    # The edge of the sheet steps back behind the headlamp clips, exposing the reflector housings.
    x = np.r_[steps(0, M.GRILLE[0], .040), M.GRILLE[0] + .006, steps(.407, .662, .035)]
    x = np.r_[-x[:0:-1], x]
    lip = S.nose_z(x, .72) - .010
    lip = np.where(np.abs(x) > M.GRILLE[0], np.minimum(lip, M.LAMP_CLIPS[1] + .012), lip)
    rim = np.vstack([np.stack([x, lip], 1), np.stack([x[::-1], np.full_like(x, 1.815)], 1)])
    hole = Edge(0, .0015, .004, 0)
    holes = [(round_hole(x, z, r), hole) for x, z, r in M.SLAM_HOLES]
    holes.append((opening(*M.SLAM_HOOK, .005), hole))
    pressing(part, surface, rim, holes, 1, .028)
    for sign in (1, -1):
        for x in M.SLAM_BOLTS:
            p = surface(sign * x, 1.837)
            part.lathe("steel", [(.009, -.001), (.009, .002), (0, .002)], 12, p, (0, 1, 0))
            part.lathe("steel", [(.006, .002), (.006, .006), (.005, .007), (0, .007)], 6, p, (0, 1, 0))
        x, z = M.LAMP_CLIPS
        p = surface(sign * x, z)
        part.sweep("steel", [(-.014, -.001), (.014, -.001), (.014, .001), (-.014, .001)],
                   p + np.array([[0, .002, -.014], [0, .003, .016], [0, -.002, .023], [0, -.025, .043]]), [[0, 1, 0]] * 4)
        part.lathe("steel", [(.005, 0), (.005, .006), (0, .007)], 12, p, (0, 1, 0))
    return part


def lamp_panel():
    """Black sheet metal seen in the gaps between lamps and grille."""
    part = Part()

    def strip(x0, x1, y0, y1, deep=.020):
        x = steps(x0, x1, .12)
        rows = []
        for y in (y0, y1):
            z = M.NOSE_Z - M.NOSE_SWEEP * x * x + M.NOSE_LEAN * (y - .62) - deep
            rows.append(np.stack([x, np.full_like(x, y), z], 1))
        part.loft(INNER, rows, False, False)
    strip(-.690, .690, .540, .562)
    strip(-.397, .397, .716, .730, .032)
    for sign in (1, -1):
        strip(sign * .374 if sign > 0 else -.412, .412 if sign > 0 else -.374, .560, .725)
        strip(sign * .654 if sign > 0 else -.692, .692 if sign > 0 else -.654, .560, .725, .012)
    return part


def wheel_house(front, right=False):
    """The dark well over a wheel."""
    line, hub = (S.arch_front, 1.289) if front else (S.rear_arch(right), -1.289)
    a, b = (4, 183) if front else (-3, 164)
    ang = steps(a, b, 6)
    r, t = line(ang), np.radians(ang)
    lip = side(np.stack([hub + r * np.cos(t), M.HUB_Y + r * np.sin(t)], 1))
    lip = lip - S.normal(lip) * .013
    rows = [lip]
    for x, radius in ((.745, .385), (.640, .385)) if front else ((.745, .385), (.600, .385), (.575, .360), (.575, .160)):
        k = np.maximum(radius, r) if x == .745 else np.full_like(r, radius)
        width = np.full_like(t, x)
        if right and not front and x <= .600 and radius > .30:
            # The front corner of the tank curves out under the back of this tub.
            width += .065 * S.smooth_step((ang - 127) / 35)
        rows.append(np.stack([width, M.HUB_Y + k * np.sin(t), hub + k * np.cos(t)], 1))
    return Part().loft(INNER, rows, False, False, 50)


def boot_well():
    """Plain floor, front wall and shelf, so that the open boot is a closed space. Its shape is a guess."""
    floor, front, shelf = M.BOOT_WELL
    part = Part()
    inner, wide, arch_top, back = .574, .755, .672, -2.105
    half = Part()
    corners = [(0, floor, front), (inner, floor, front), (inner, floor, -1.690), (inner, floor, back), (0, floor, back), (wide, floor, -1.690), (wide - .02, floor, back),
               (inner, arch_top, front), (0, arch_top, front), (wide, arch_top, front), (wide, shelf, front), (0, shelf, front), (wide - .09, shelf, -1.780), (0, shelf, -1.780)]
    half.soup(INNER, corners, [(0, 1, 2, 3, 4), (2, 5, 6, 3), (0, 8, 7, 1), (8, 11, 10, 9, 7), (11, 13, 12, 10)])
    part.extend(half.both())
    x = steps(-.645, .645, .1075)                          # the wall between the shelf and the strip under the rear window
    high = S.from_top(np.clip(x, -.63, .63), np.full_like(x, -1.797))[:, 1] - .010
    part.loft(INNER, [np.stack([x, np.full_like(x, shelf), np.full_like(x, -1.780)], 1), np.stack([x, high, np.full_like(x, -1.800)], 1)], False, False)
    x = steps(-.735, .735, .1225)                          # the sill of the boot
    part.loft(INNER, [np.stack([x, np.full_like(x, y), np.full_like(x, z)], 1) for y, z in ((floor, back), (floor + .02, -2.135), (.600, -2.150))], False, False, 50)
    return part
