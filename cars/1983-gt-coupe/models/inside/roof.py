"""What hangs from the roof and sits at the windows: sun visors, inside mirror, interior lamps, grab handles and the latches of the quarter windows."""
import numpy as np

import measurements as M
from part import Part
from shapes import (Frame, area, ball, box, cylinder, grown, hull, join, loft, merge, outline, plate, rect, rod, round_corners, screw, smooth, turned, unit, vec)


def visor(corners_):
    """A padded board on a rod along its front edge. The rod turns in a bracket at the pillar and clips in at its inner end."""
    a, b = (vec(*p) for p in corners_["front"])
    c, d = (vec(*p) for p in corners_["rear"])
    middle = (a + b + c + d) / 4
    f = Frame(middle, x=(b - a) + (d - c), z=np.cross((b - a) + (d - c), (a - c) + (b - d)))
    f = f if f.axes[1, 2] > 0 else Frame(middle, x=(b - a) + (d - c), z=-f.axes[:, 2])
    p = [f.local(q)[:2] for q in (a, b, d, c)]
    w, h = M.VISOR_NOTCH
    ahead = 1 if p[0][1] > 0 else -1
    x0, y0 = p[0]
    corners = [(x0 + w, y0), p[1], p[2], p[3], (x0, y0 - ahead * h), (x0 + w * .72, y0 - ahead * h)]
    corners = corners if _anti(corners) else corners[::-1]
    r = [12 if i not in (0, 5) else 7 for i in range(6)]
    t = M.VISOR_THICK
    pad = plate(outline(corners, r if _anti([(x0 + w, y0), p[1], p[2], p[3], (x0, y0 - ahead * h), (x0 + w * .72, y0 - ahead * h)]) else r[::-1], 4), -t / 2, t / 2, 6.5, 6.5, steps=3)
    along = unit(b - a)
    rod_ = rod(a + along * 2 + vec(0, 2, -9), b + along * 16 + vec(0, 2, -7), 4, 12)
    end = b + along * 16 + vec(0, 2, -7)
    bracket = join(rod(end, end + vec(4, 26, -4), 5, 12), Frame(end + vec(4, 24, -4), z=(.22, .97, -.1)).put(join(plate(rect(-15, 15, -11, 11, 5), 0, 4, 1.5), screw(3.4, 1.6).rotate((180, 0, 0)).translate((9, 0, 0)))))
    clip = join(box(-9, 9, -5, 13, -7, 7, 2.5)).translate(tuple(a + along * 10 + vec(0, 4, -9)))
    return merge(f.put(pad), rod_, bracket, clip)


def _anti(points):
    return area(points) > 0


def mirror():
    """Housing, arm and foot, and the glass."""
    a, b, c, d = (vec(*p) for p in M.MIRROR)                    # upper and lower on the driver's side, lower and upper on the passenger's
    middle = (a + b + c + d) / 4
    f = Frame(middle, x=d - a + c - b, z=np.cross(a - b, a - d))
    f = f if f.axes[2, 2] < 0 else Frame(middle, x=a - d + b - c, z=-f.axes[:, 2])                  # z looks at the seats
    wide, high = np.linalg.norm(a - d) / 2, np.linalg.norm(a - b + d - c) / 4
    face = rect(-wide, wide, -high, high, 13)
    shell = hull(plate(face, -7, 1.5, 1.5), plate(grown(face, -9), -21, -18), plate(rect(-22, 22, -14, 14, 12), -29, -27))
    shell = shell - plate(grown(face, -4.5), -1.4, 3)
    glass = plate(grown(face, -4.8), -3, -.9)
    hinge, foot = vec(*M.MIRROR_HINGE), vec(*M.MIRROR_FOOT)
    arm = join(rod(f(0, 2, -26), hinge, 9.5, 20, end=8.2), ball(hinge, 7.5, 16), rod(hinge, foot, 6.5, 16, end=9))
    pad = Frame(foot, z=(0, .817, .576), x=(1, 0, 0)).put(join(plate(rect(-14, 14, -23, 23, 5), -4, 5, 1), hull(plate(rect(-13, 13, -21, 21, 4), -5, -3), plate(rect(-8, 8, -9, 9, 4), -17, -15))))
    lever = f.put(hull(box(-7, 7, -high - 15, -high - 11, -12, -6, 1), box(-5, 5, -high + 1, -high + 5, -14, -5, 1)))
    return merge(f.put(shell), arm, pad, lever), f.put(glass)


def lamp():
    """An interior lamp: a black frame with a clear ribbed lens. Drawn hanging down: z is down."""
    w, h, t = M.LAMP_SIZE_ROOF
    frame = plate(rect(-w / 2, w / 2, -h / 2, h / 2, 5), -9, t * .45, 2) - plate(rect(-w / 2 + 3, w / 2 - 3, -h / 2 + 3, h / 2 - 3, 3), 1, t)
    lens = plate(rect(-w / 2 + 3.4, w / 2 - 3.4, -h / 2 + 3.4, h / 2 - 3.4, 3), 1, t, 2)
    ribs = [box(x, x + 1.1, -h / 2 + 5, h / 2 - 5, t - .4, t + .5) for x in np.arange(-w / 2 + 8, w / 2 - 26, 2.8)]
    switch = box(w / 2 - 19, w / 2 - 9, -7, 7, t - 1, t + 2.2, 1)
    box_ = box(-w / 2 + 8, w / 2 - 8, -h / 2 + 5, h / 2 - 5, -9 - 8, -8)
    return join(frame, box_, lens, *ribs, switch)


def handle():
    """A straight bar on two bent legs, with a cap over the screw in each."""
    side = np.array(M.GRAB_HANDLE, float)
    half = M.GRAB_THICK / 2
    inwards = Frame((M.GRAB_X, 0, 0), x=(0, 0, 1), y=(0, 1, 0))                  # x forwards, y up, z to the middle of the car
    bar = plate(outline(side[:, :2], side[:, 2], 4), -half, half, 3.4, 2, 3)
    caps = [plate(rect(-8.5, 8.5, -4.6, 4.6, 1.5), half - 1, half + .5, .4).rotate((0, 0, turn)).translate((z, y, 0)) for z, y, turn in M.GRAB_CAPS]
    return merge(inwards.put(join(bar, *caps)))


def tube_flat(line, size):
    """A bar with a rounded oblong section, wide across the car's side."""
    along = unit(np.gradient(line, axis=0))
    wide = unit(np.cross(along, (1, 0, 0)))                     # in the plane of the handle's bow
    thin = np.cross(wide, along)
    ring = np.array(round_corners([(-6.5, -11.5), (6.5, -11.5), (6.5, 11.5), (-6.5, 11.5)], 5, 3))
    rows = line[:, None] + (ring[None, :, :1] * wide[:, None] * .95 + ring[None, :, 1:] * thin[:, None]) * size[:, None, None]
    return loft(rows)


def quarter_latch():
    """The plate on the trim, and the latch that pushes the quarter window open."""
    f = Frame((646, 0, 0), x=(0, 0, 1), y=(0, 1, 0))
    points = M.QUARTER_PLATE if _anti(M.QUARTER_PLATE) else M.QUARTER_PLATE[::-1]
    base = f.put(plate(outline(points, 5), -2, 0))
    screws = [Frame((646, y, z), z=(-1, 0, 0)).put(screw(3.6, 1.6)) for z, y in ((-1213, 1064), (-1162, 1017))]
    line = smooth(M.QUARTER_LATCH, 7)
    arm = tube_flat(line, np.interp(np.linspace(0, 1, len(line)), [0, .25, .6, 1], [.55, 1.0, .8, .5]))
    knob = Frame(line[-1] + vec(2, 0, 0), z=(-.95, .3, .0)).put(turned([(0, -3), (10, -3), (10, 2), (7, 5), (7, 13), (10, 15), (10, 20), (8, 22), (0, 22)], 24))
    pivot = Frame(line[0], z=(-1, 0, 0)).put(join(cylinder(7, -4, 9, 20, 1), box(-16, 8, -11, 11, -5, 0, 1)))
    return merge(base, *screws, arm, knob, pivot)


def parts():
    body, glass = mirror()
    for side, s in (("left", 1), ("right", -1)):
        es = "izquierda" if s > 0 else "derecha"
        own = (lambda m: merge(m)) if s > 0 else (lambda m: merge(m).mirrored())
        yield Part(f"sun-visor-{side}", f"Sun visor, {side}", f"Visera parasol {es}", own(visor(M.VISOR_LEFT if s > 0 else M.VISOR_RIGHT)), "black cloth", "scan", "inner end measured in three photos, 5 mm; the rest 15 mm" + (". In the photos its rear edge hangs down" if s > 0 else ""), [(39, "23" if s > 0 else "22"), (39, "34")], id="sun-visor")
        yield Part(f"grab-handle-{side}", f"Grab handle, {side}", f"Pasamano de techo {es}", own(handle()), "black plastic", "scan", "measured on the left in photos 162433 and 162453, 5 mm" + ("" if s > 0 else "; the right one taken to be the same"), [(102, "13"), (102, "14")], id="grab-handle")
        yield Part(f"quarter-window-latch-{side}", f"Latch of the rear side window, {side}", f"Traba de ventilete trasero {es}", own(quarter_latch()), "chromed metal", "scan", "measured on the left in photos 162432, 162433 and 162353, 8 mm; the plate under it is cream and not original", [(88, "4")], id="quarter-window-latch")
    yield Part("inside-mirror", "Inside mirror", "Espejo retrovisor interior", body, "black plastic", "scan", "housing measured in photos 162302 and 162316, 4 mm; glued to the windscreen", [(39, "15")])
    yield Part("inside-mirror-glass", "Glass of the inside mirror", "Cristal de espejo interior", glass, "mirror glass", "scan", "corners measured in photos 162302 and 162316, 4 mm", [(39, "15")])
    for key, name, es, spot, tilt in (("interior-lamp-front", "Interior lamp, front", "Iluminador interior delantero", M.LAMP_FRONT, (0, -.985, -.17)), ("interior-lamp-rear", "Interior lamp, rear", "Iluminador interior trasero", M.LAMP_REAR, (0, -.93, .36))):
        yield Part(key, name, es, Frame(spot, z=tilt, x=(1, 0, 0)).put(lamp()), "white plastic", "scan", "measured in photos 162314 and 162316, 10 mm" if "front" in key else "seen in photo 162430 only, 20 mm", [(197, "43"), (197, "44")], id="interior-lamp")
