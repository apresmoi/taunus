"""The trim beside the rear bench with its wooden rail, and the seat belts. Built for the driver's side and mirrored where both sides are the same."""
import numpy as np

import measurements as M
from doors import padding
from part import Part
from shapes import (Frame, Mesh, area, box, curve, cylinder, ease, grown, hull, join, loft, merge, outline, plate, rect, round_corners, screw, skin, smooth, soft_max,
                    sweep, tube, turned, unit, vec)

face_x = curve(M.SIDE_TRIM_X)
SIDE = Frame((686, 0, 0), x=(0, 0, 1), y=(0, 1, 0))             # x along the car, y up, z into the cabin


def followed(shape):
    """Bends a part drawn on the flat side so that it follows the trim, which turns inwards towards the rear."""
    def bend(points):
        out = np.array(points, float)
        out[:, 0] += face_x(out[:, 2]) - 686
        return out
    return SIDE.put(shape).refine_to_length(60).warp_batch(bend)


# --- Trim ---------------------------------------------------------------------------------------------------------------------
def side_trim(side):
    shape = outline(M.SIDE_TRIM[::-1] if _clockwise(M.SIDE_TRIM) else M.SIDE_TRIM, 6, 3)
    s, a = M.SIDE_SPEAKER, M.SIDE_ASHTRAY
    flat = shape - rect(a[0] + 4, a[1] - 4, a[2] + 4, a[3] - 4, 6)
    keep = grown(shape, -4) - rect(s[0] - 2, s[1] + 2, s[2] - 2, s[3] + 2, 6)
    keep = keep - rect(a[0] - 2, a[1] + 2, a[2] - 2, a[3] + 2, 8)
    # The lower rolls continue the door pleats behind the belt pocket (162435, 162455, estimated).
    pads = [padding(*M.SIDE_BAND, 7),
            padding([(-513, 813), (-916, 842)], [(-513, 790), (-916, 790)], 8),
            padding([(-514, 757), (-918, 758)], [(-523, 692), (-918, 692)], 9),
            padding([(-523, 690), (-918, 690)], [(-526, 675), (-918, 675)], 5),
            padding([(-526, 673), (-918, 673)], [(-540, 500), (-918, 502)], 8)]
    mask = plate(keep, -2, 12)
    body = [plate(flat, -3, 0, 1), *(pad ^ mask for pad in pads)]
    cover = plate(rect(*s, 9), 0, 14, 5) - plate(rect(s[0] + 4, s[1] - 4, s[2] + 4, s[3] - 4, 6), -1, 9)
    cover = cover - join(*[box(s[0] + 12, s[1] - 12, y, y + 2.6, 8, 20) for y in np.arange(s[2] + 14, s[3] - 14, 5.8)])
    frame = plate(rect(*a, 11) - rect(a[0] + 5, a[1] - 5, a[2] + 5, a[3] - 5, 7), -1, 5, 2)
    lid = plate(rect(a[0] + 6.5, a[1] - 6.5, a[2] + 6.5, a[3] - 6.5, 5), -14, 1.6, 1.5)
    buttons = [turned([(0, 0), (7, 0), (6.6, 1.8), (4, 3.4), (0, 4)], 20).translate((z, y, 0)) for z, y in M.SIDE_BUTTONS[side]]
    return followed(join(*body, cover, frame, lid, *buttons))


def _clockwise(points):
    return area(points) < 0


def side_armrest():
    z0, z1, y0, y1, y2, out = M.SIDE_ARMREST

    def field(p):
        x, y, z = p.T
        w = face_x(z) - x
        end = np.maximum(z0 - z, z - z1)
        low = soft_max(soft_max(np.maximum(w - out + 3, -w - 2), np.maximum(y - y1, y0 + .24 * np.maximum(26 - w, 0) - y), 9), end, 22)
        top = y2 - 13 * ease((z - z1 + 46) / 46) - 12 * ease((z0 + 40 - z) / 40) - .18 * np.maximum(w - 32, 0)
        pad = soft_max(soft_max(np.maximum(w - out, -w - 2), y - top, 22), end, 30)
        pad = np.maximum(pad, y1 + 1.6 - y)
        joint = np.maximum(np.maximum(w - out + 5, -w), np.maximum(np.maximum(y1 - 4 - y, y - y1 - 5), end + 6))
        return np.minimum(np.minimum(low, pad), joint)
    return skin(field, (686 - out - 14, y0 - 6, z0 - 8), (694, y2 + 8, z1 + 8), 2.9, 1500)


def side_rail():
    """The varnished wooden rail above the trim, along the lower edge of the side window. It isn't original."""
    x, top, low = (curve(M.SIDE_RAIL[k]) for k in ("x", "top", "low"))
    z0, z1 = M.SIDE_RAIL["top"][0][0], M.SIDE_RAIL["top"][-1][0]
    rows = []
    for z in np.linspace(z0, z1, 26):
        a, b, c = float(x(z)), float(top(z)), float(low(z))
        section = round_corners([(a + 66, b), (a + 32, b - 1), (a + 14, b - 6), (a + 4, b - 15), (a, b - 30), (a, c + 6), (a + 3, c + 1), (a + 22, c), (a + 22, b - 22), (a + 66, b - 14)], (2, 12, 12, 12, 12, 6, 2, 0, 0, 0), 2)
        rows.append(np.c_[section, np.full(len(section), z)])
    screws = [Frame((float(x(z)), y, z), z=(-1, 0, 0)).put(screw(5, 1)) for z, y in M.SIDE_RAIL_SCREWS]
    return merge(loft(rows), *screws)


# --- Front belts ------------------------------------------------------------------------------------------------------------------
def reel_cover():
    """The black box over the reel, with the slot from which the belt comes."""
    foot = np.array(M.REEL_COVER, float)
    middle = foot.mean(0)
    out = M.REEL_OUT
    head = middle + (foot - middle) * .80 + [2, 14]
    shape = lambda pts: outline(pts if not _clockwise(pts) else pts[::-1], 12, 4)
    solid = hull(plate(shape(foot), -3, 8), plate(shape(middle + (foot - middle) * .93 + [0, 5]), out * .55, out * .62), plate(shape(head), out - 4, out))
    inner = hull(plate(shape(middle + (foot - middle) * .95), -6, 6), plate(shape(middle + (head - middle) * .92), out - 6, out - 3.4))
    (sx, sy, sz), wide = M.BELT_SLOT
    lip = Frame((sx - 2, sy + 11, sz), x=(0, .16, .987), z=(0, .987, -.16))
    slot_ = lip.put(box(-wide / 2 - 4, wide / 2 + 4, -5, 5, -40, 30))
    collar = lip.put(plate(rect(-wide / 2 - 9, wide / 2 + 9, -10, 10, 4), -10, 5, 2))
    return join(SIDE.put(solid - inner), collar) - slot_


def reel():
    """The reel behind its cover: a frame of sheet, the drum with the wound belt, and the locking mechanism at one side."""
    f = Frame((664, 700, -632), x=(0, 0, 1), y=(0, 1, 0))
    frame = join(box(-32, 32, -34, 34, -16, -13.6), *[box(s * 28, s * 30.4, -26, 26, -15, 24, .5) for s in (-1, 1)])
    drum = Frame((0, 6, 6), z=(1, 0, 0)).put(join(cylinder(20, -26, 26, 28), cylinder(25, -28, -26, 28), cylinder(25, 26, 28, 28), cylinder(6, -42, 40, 14)))
    lock = Frame((0, 6, 6), z=(1, 0, 0)).put(join(cylinder(24, 30, 46, 28, 3), cylinder(22, -44, -30, 28, 3)))
    bolt = join(cylinder(8, -14, -6, 6), cylinder(11, -14, -11.8, 20)).translate((0, -24, 0))
    return f.put(join(frame, drum, lock, bolt))


def webbing(path, widths, wide=47., thick=1.5):
    """A belt along a path; widths gives at each point the direction in which it is wide."""
    path = np.asarray(path, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    line = smooth(path, 16)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    t = t / t[-1] * s[-1]
    way = unit(np.stack([np.interp(t, s, np.asarray(widths, float)[:, k]) for k in range(3)], 1))
    along = unit(np.gradient(line, axis=0))
    flat = unit(np.cross(way, along))
    return sweep([(-wide / 2, -thick / 2), (wide / 2, -thick / 2), (wide / 2, thick / 2), (-wide / 2, thick / 2)], line, hint=flat)


def swung(shape):
    """The passenger's reel with its cover has swung down on its bolt."""
    turn, (y, z), (up, on) = M.REEL_SWUNG
    f, c = np.radians(turn), vec(0, y, z)
    axes = np.array([[1, 0, 0], [0, np.cos(f), -np.sin(f)], [0, np.sin(f), np.cos(f)]])
    shift = c + vec(0, up, on) - axes @ c
    return shape.moved(axes, shift) if isinstance(shape, Mesh) else shape.transform(np.c_[axes, shift])


def slack_belt():
    """The passenger's front belt as it hangs: from its tilted slot to the ring, and in a loose curve down to the sill."""
    turn, (y, z), (up, on) = M.REEL_SWUNG
    f, ring = np.radians(turn), vec(*M.BELT_GUIDE["ring"])
    slot_ = vec(M.BELT_SLOT[0][0], y + up, z + on)
    wide = vec(0, -np.sin(f) + .16, np.cos(f))
    along = vec(0, .08, 1)
    rear = webbing([slot_ + vec(4, -30, 6), slot_ + vec(2, 14, -2), (slot_ + ring) / 2 + vec(4, 0, 4), ring + vec(-1, 1, -4)], [wide, wide, along, along])
    front = webbing([ring + vec(-7, -1, 2), *[vec(*p) for p, _ in M.BELT_SLACK]], [along, *[w for _, w in M.BELT_SLACK]], wide=45)
    over = webbing([ring + vec(-1, 1, -4), ring + vec(-4, 5, -2), ring + vec(-7, -1, 2)], [along] * 3)
    return merge(rear, front, over)


def front_belt():
    """From the reel up through the ring on the pillar and down again to the sill."""
    slot_, ring, floor = vec(*M.BELT_SLOT[0]), vec(*M.BELT_GUIDE["ring"]), vec(*M.BELT_FLOOR)
    a, b = (vec(*p) for p in M.BELT_TONGUE)
    tongue = (a + b) / 2
    along = vec(0, .08, 1)
    rear = webbing([slot_ + vec(4, -34, 0), slot_ + vec(2, 14, 0), (slot_ + ring) / 2 + vec(4, 0, 4), ring + vec(-1, 1, -4)], [(0, .16, .98), (0, .16, .98), along, along])
    front = webbing([ring + vec(-7, -1, 2), ring + vec(-13, -36, 8), ring + vec(-10, -100, 28), tongue + vec(2, 12, -2), tongue + vec(2, -60, 2), vec(610, 640, -474), vec(630, 480, -458), vec(654, 390, -448), floor],
                    [along, along, (-.2, .1, .9), b - a, b - a, (-.45, 0, .8), (-.3, 0, .9), (-.15, .1, .97), (0, .0, 1)], wide=45)
    over = webbing([ring + vec(-1, 1, -4), ring + vec(-4, 5, -2), ring + vec(-7, -1, 2)], [along] * 3)
    return merge(rear, front, over)


def guide():
    """The ring on the pillar and the cap over its bolt."""
    top, ring, half = vec(*M.BELT_GUIDE["top"]), vec(*M.BELT_GUIDE["ring"]), M.BELT_GUIDE["half"]
    up = unit(top - ring)
    f = Frame(ring, y=up, z=np.cross((0, 0, 1), up))
    f = f if f.axes[0, 2] < 0 else Frame(ring, y=up, z=np.cross(up, (0, 0, 1)))
    loop = smooth([(-half, 6, 0), (-half + 1, -6, 0), (-half + 10, -12, 0), (0, -12, 0), (half - 10, -12, 0), (half - 1, -6, 0), (half, 6, 0), (half - 12, 13, 0), (0, 14, 0), (-half + 12, 13, 0)], 5, closed=True)
    cap = hull(plate(outline([(-24, 6), (24, 6), (22, 22), (9, 50), (-9, 50), (-22, 22)], (5, 5, 12, 9, 9, 12)), -6, 2), plate(outline([(-20, 9), (20, 9), (18, 22), (6, 44), (-6, 44), (-18, 22)], (5, 5, 10, 6, 6, 10)), 2, 9))
    return merge(f.put(tube(loop, 3.4, 8, closed=True)), f.put(cap))


def tongue(a, b, plate_=True):
    """The plate that goes into the buckle, with its sleeve on the belt."""
    a, b = vec(*a), vec(*b)
    f = Frame((a + b) / 2, x=b - a, y=(0, 1, 0))
    w = np.linalg.norm(b - a) / 2
    sleeve = plate(rect(-w, w, -13, 15, 5) - rect(-w + 9, w - 9, 0, 6, 2), -5, 5, 2, 2)
    blade = plate(rect(-11, 11, -46, -11, 3) - rect(-6, 6, -38, -26, 2), -1.2, 1.2)
    return f.put(join(sleeve, blade) if plate_ else sleeve)


def buckle(spot, way, flat=(1, 0, 0), long=60., wide=42., deep=17.):
    """A buckle with its push button; way points out of its mouth, flat out of its wide side."""
    f = Frame(spot, y=way, x=flat)
    case = box(-deep / 2, deep / 2, -long / 2, long / 2, -wide / 2, wide / 2, 3)
    mouth = box(-deep / 2 + 4, -deep / 2 + 7, long / 2 - 10, long / 2 + 2, -wide / 2 + 5, wide / 2 - 5)
    button = box(-deep / 2 + 9, deep / 2 - 1.5, long / 2 - 4, long / 2 + 2.4, -wide / 2 + 3, wide / 2 - 3, 1)
    return f.put(join(case - mouth, button))


def front_buckle(side):
    from console import floor_y
    s = 1 if side == "driver" else -1
    x, z = s * M.BUCKLE_FOOT[0], M.BUCKLE_FOOT[1]
    foot = vec(x, floor_y(x, z) + 4, z)
    near = vec(x, floor_y(x, z + 30) + 9, z + 30)
    stalk = tube(smooth([*[vec(*p) for p in M.BUCKLE_STALK[side]], near, foot + vec(0, 4, 4)], 9), 5.4, 10)
    base = Frame(foot, z=(0, 1, 0)).put(join(cylinder(11, -3, 5, 6), cylinder(14, -3, -.6, 20)))
    return merge(buckle(*M.BUCKLES[side]), stalk, base)


# --- Rear belts ----------------------------------------------------------------------------------------------------------------------
def rear_belt_brown():
    """The older of the two lap belts, faded brown, with a buckle of bare metal. It lies across the middle of the bench."""
    line = M.REAR_BELT_BROWN
    lie = unit(vec(0, .39, .92))
    belt = webbing(line, [(.1, .4, .9), lie, lie, lie, (-.2, .4, .9)], 46)
    b = vec(*M.REAR_BUCKLE_BROWN)
    f = Frame(b, x=(.93, .1, -.2), z=(0, .92, -.39))
    metal = join(plate(rect(-24, 24, -25, 25, 5) - rect(-16, 12, -18, 18, 3), -1, 1.6), hull(box(-22, 14, -20, 20, 1, 4, 1), box(-16, 6, -20, 20, 6, 9, 1)))
    loose = webbing([b + vec(10, 8, -4), b + vec(44, 10, -24), b + vec(78, 2, -56)], [lie] * 3, 46)
    t = vec(*M.REAR_TONGUE)
    clasp = Frame(t, x=(.80, -.1, -.5), z=(0, .92, -.39)).put(join(plate(rect(-20, 14, -24, 24, 4) - rect(-10, 6, -18, 18, 2), -2, 2, 1), plate(rect(-54, -18, -10, 10, 3) - rect(-46, -34, -5, 5, 2), -1, 1)))
    return merge(belt, f.put(metal), loose, clasp)


def rear_belt_black():
    """The newer belt: a buckle on each side of the bench, and its crumpled end on the passenger's side."""
    lie = unit(vec(0, .39, .92))
    heap = webbing(M.REAR_BELT_BLACK, [(.3, .5, .8), (.1, .9, .3), (-.3, .3, .9)], 46)
    second = webbing([vec(-520, 470, -920), vec(-470, 492, -896), vec(-420, 470, -880), vec(-392, 462, -902)], [(.5, .3, .7), (0, .8, .5), (.6, .4, .6), lie], 46)
    out = [heap, second]
    for spot, way in zip(M.REAR_BUCKLES_BLACK, ((-1, 0, .1), (-.92, -.05, -.25))):
        out.append(Frame(spot, y=way, z=(0, .92, -.39)).put(join(box(-17, 17, -36, 36, -10, 11, 4), box(-12, 12, 34, 38, -6, 8, 1))))
        root = vec(*spot) - unit(way) * 36
        out.append(webbing([root, root - unit(way) * 34 + vec(0, -4, -12), root - unit(way) * 62 + vec(0, -14, -44)], [lie] * 3, 34))
    return merge(*out)


def parts():
    for side, s in (("driver", 1), ("passenger", -1)):
        lr, es, eo = ("left", "izquierda", "izquierdo") if s > 0 else ("right", "derecha", "derecho")
        own = (lambda m: merge(m, crease=60)) if s > 0 else (lambda m: merge(m, crease=60).mirrored())
        only = " on the driver's side, 3 to 5 mm" if s > 0 else " on the driver's side, 3 to 5 mm, and mirrored. In the photos this side lies 13 mm further out and 8 mm higher; the rest agrees within 5 to 12 mm"
        yield Part(f"rear-side-trim-{lr}", f"Rear side trim, {lr}, with armrest, speaker and ashtray", f"Tapizado de panel trasero {eo}, con apoyabrazo, parlante y cenicero", own(merge(side_trim(lr), side_armrest())), "black vinyl", "scan", "measured; padding depth and lower seams estimated from 162435 and 162455" + only, [(82, "37"), (63, "36")], id="rear-side-trim")
        yield Part(f"rear-side-rail-{lr}", f"Wooden rail beside the rear bench, {lr}", f"Baguette de madera lateral trasera {es}", own(side_rail()), "varnished wood", "scan", "measured, 4 mm" + only.replace(", 3 to 5 mm", "") + ". Solid wood, not an original part", id="rear-side-rail")
        yield Part(f"seat-belt-reel-cover-{lr}", f"Cover of the belt reel, {lr}", f"Cubierta del retractor de cinturón {es}", own(reel_cover() if s > 0 else swung(reel_cover())), "black plastic", "scan", "measured, 5 mm" + (" on the driver's side" if s > 0 else " on the driver's side. This one hangs down by 27 degrees: its slot measured in three photos, 4 mm"), [(113, "22")], id="seat-belt-reel-cover")
        yield Part(f"seat-belt-reel-{lr}", f"Belt reel, {lr}", f"Mecanismo retráctil de cinturón {eo}", own(reel() if s > 0 else swung(reel())), "zinc-plated steel", "drawing", "hidden behind its cover; shape from the drawing", [(113, "20")], id="seat-belt-reel")
        yield Part(f"seat-belt-front-{lr}", f"Front seat belt, {lr}", f"Cinturón de seguridad delantero {eo}", own(front_belt() if s > 0 else slack_belt()), "black webbing", "scan", "slot, ring and tongue measured, 5 mm; its lower end 20 mm" if s > 0 else "as it hangs: middle part measured in three photos, 5 mm; its lower end in one, 20 mm", [(113, "18")], id="seat-belt-front", crease=60)
        yield Part(f"seat-belt-guide-{lr}", f"Belt guide on the pillar and belt tongue, {lr}", f"Guía de cinturón y lengüeta, {es}", own(merge(guide(), tongue(*(M.BELT_TONGUE if s > 0 else M.BELT_TONGUE_UP)))), "black plastic", "scan", "measured, 5 mm" + only.replace(", 3 to 5 mm", ""), [(113, "21"), (113, "23")], id="seat-belt-guide")
        yield Part(f"seat-belt-buckle-{lr}", f"Front belt buckle, {lr}", f"Hebilla de cinturón delantero {es}", front_buckle(side), "black plastic", "scan", "measured in photos 162309, 162310 and 162342, 8 mm; its button is red; its foot is hidden", [(113, "18")], id="seat-belt-buckle")
    yield Part("seat-belt-rear-brown", "Rear lap belt, the brown one", "Cinturón trasero, el marrón", rear_belt_brown(), "brown webbing", "scan", "measured in photos 162439 and 162353, 20 mm; as it lay on the bench", [(113, "19")], id="seat-belt-rear", crease=60)
    yield Part("seat-belt-rear-black", "Rear lap belt, the black one", "Cinturón trasero, el negro", rear_belt_black(), "black webbing", "scan", "buckles measured in photos 162439 and 162353, 20 mm; as it lay on the bench", [(113, "19")], id="seat-belt-rear", crease=60)
