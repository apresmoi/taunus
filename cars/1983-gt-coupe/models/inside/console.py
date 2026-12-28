"""Console with its two gauges, gear lever boot, cover of the handbrake, parcel tray and carpet."""
import numpy as np

import measurements as M
from part import Part, turning
from room import CONSOLE
from shapes import (Frame, Mesh, as_solid, box, curve, cylinder, disc, ease, grown, join, loft, merge, outline, plate, rect, resample, round_corners,
                    screw, shrunk, skin, smooth, soft_max, tube, turned, unit, vec)


USB_FOOT = (-39, 478)     # estimated centre behind the broken charger in 162322


def face_shape():
    return outline(CONSOLE.outline(M.CONSOLE_FACE)[::-1], 6)


def body():
    """The shell: a soft body, hollowed, with clean cuts for the grey front, the boot and the floor."""
    plan, lean, middle, top = curve(M.CONSOLE_PLAN), M.CONSOLE_LEAN, curve(M.CONSOLE_MIDDLE), curve(M.CONSOLE_TOP)
    z0, z1 = M.CONSOLE_PLAN[0][0], M.CONSOLE_PLAN[-1][0]

    def soft(p, inside, end):
        x, y, z = p.T
        side = (np.abs(x - middle(z)) - plan(z) - .05 * (y - 456) - lean * np.maximum(y - 470, 0)) * .85
        slope = np.interp(z, [388, 396, 466, 474, 484, 640], [1, .54, .54, .8, .72, .8])         # makes the height a distance on slopes
        return np.maximum(soft_max(soft_max(side, (y - top(z)) * slope, 11), z0 - z, 14) + inside, np.maximum(z - end, 404 - y))
    outer = skin(lambda p: soft(p, 0, z1), (-172, 400, 200), (150, 612, 626), 2.8, 3400, solid=True)
    inner = skin(lambda p: soft(p, 4.4, z1 + 4), (-172, 400, 200), (150, 612, 630), 2.8, 1500, solid=True).translate((0, -1, 1))
    under = Frame((-200, 0, 0), x=(0, 0, 1), y=(0, 1, 0)).put(plate(outline([(150, 380), (680, 380), *M.CONSOLE_LOW[::-1]]), -400, 0))
    window = CONSOLE.put(plate(grown(face_shape(), -M.CONSOLE_RIM), -14, 14))
    boot = Frame((0, 448, 0), x=(1, 0, 0), y=(0, 0, 1)).put(plate(grown(outline(M.BOOT_BASE), -5), -40, 0))
    return outer - inner - under - window - boot


def front():
    """The grey plate with the two deep holes for the gauges and the recess for the cooler's control."""
    shape = grown(face_shape(), -M.CONSOLE_RIM - .7)
    recess = outline(CONSOLE.outline(M.CONSOLE_RECESS)[::-1], 6)
    holes = [disc(M.CONSOLE_GAUGES[2], CONSOLE.uv(*spot), 40) for spot in M.CONSOLE_GAUGES[:2]]
    flat = shape - recess
    for h in holes:
        flat = flat - h
    plates = [plate(flat, -3.4, -.6, .8)]
    r = M.CONSOLE_GAUGES[2]
    for spot in M.CONSOLE_GAUGES[:2]:
        u, v = CONSOLE.uv(*spot)
        plates.append(turned([(r - 2.4, -36), (r, -36), (r + 1.6, -2), (r + 1.6, -.6), (r + .8, .2), (r - .3, .2), (r - 1, -.8)], 40).translate((u, v, 0)))
    control = outline(CONSOLE.outline(M.CONSOLE_CONTROL)[::-1], 3)
    usb = disc(M.CONSOLE_USB[2], CONSOLE.uv(*USB_FOOT), 32)
    plates += [plate(recess - grown(recess, -2.4), -11.6, -1.6), plate(grown(recess, -1) - control - usb, -11.6, -9.4)]
    return CONSOLE.put(join(*plates))


def gauge(spot, mark):
    """A small round gauge at the bottom of its deep hole. Its needle has a mark of its own."""
    u, v = CONSOLE.uv(*spot)
    r = M.CONSOLE_GAUGES[2] - 2.6
    can = join(cylinder(r, -78, -37, 36, 2), turned([(r - 3, -37), (r, -37), (r, -34.4), (r - 3, -34.4)], 36), cylinder(2.4, -88, -77, 10).translate((9, 0, 0)), cylinder(2.4, -88, -77, 10).translate((-9, 0, 0)))
    needle = plate(outline([(-1.4, -8), (1.4, -8), (.5, 14), (-.5, 14)]), -36.4, -35.4).rotate((0, 0, 52))
    marks = [box(-.5, .5, 15.4, 19.4, -37.2, -36.2).rotate((0, 0, a)) for a in range(-60, 61, 20)]
    bracket = plate(rect(-r - 9, r + 9, -7, 7, 2) - disc(r - 6, (0, 0), 24), -80, -78)
    at = lambda *shapes: CONSOLE.put(join(*shapes).translate((u, v, 0)))
    return {"black plastic": at(can, *marks, bracket), f"black plastic @{mark}": at(needle)}


def socket(contacts=False):
    """The 12 volt socket with the broken USB charger in it: its front is gone and the contacts stand open."""
    u, v = CONSOLE.uv(*USB_FOOT)
    r = M.CONSOLE_USB[2]
    case = join(cylinder(r - 2, -36, -9, 28), cylinder(r - .6, -11, -8.6, 28))
    # Set the face at the measured centre, with the concealed foot slightly lower (estimated).
    x, y, _ = M.CONSOLE_USB
    target = CONSOLE.local((x, y, CONSOLE((u, v, 11))[2]))
    tilt = Frame((u, v, -9), z=target - [u, v, -9], x=(1, 0, 0))
    adapter = join(cylinder(r - 3, -30, 6, 28, 1), turned([(r - 4.6, 5), (r, 5), (r + 1.6, 9), (r + 1.6, 20), (r - .6, 21), (r - .6, 9), (r - 4.6, 8)], 28))
    # The broken end exposes a round board, two USB receptacles and the centre post (162322, estimated).
    board = cylinder(r - 1.2, 12, 14, 32)
    ports = [plate(rect(x - 3, x + 3, -6.5, 6.5, .6) - rect(x - 2.3, x + 2.3, -5.8, 5.8), 14, 23) for x in (-9, 9)]
    post = turned([(0, 14), (4, 14), (4, 16), (2, 16), (2, 21), (3, 21), (3, 22), (0, 22)], 16).translate((0, -6, 0))
    if contacts:
        return CONSOLE.put(tilt.put(join(*ports, post).rotate((0, 0, -24))))
    tongues = [box(x - .6, x + .6, -5, 5, 13, 22) for x in (-10, 8)]
    return CONSOLE.put(merge(case, tilt.put(join(adapter, board, *tongues).rotate((0, 0, -24)))))


# --- Boots and covers --------------------------------------------------------------------------------------------------------------
def gear_boot():
    """A leather gaiter: wide and slack at its foot, narrow at the collar."""
    base = np.array(round_corners(M.BOOT_BASE, 16, 5), float)
    base = resample(np.vstack([base, base[:1]]), 9.)[:-1]
    cx, cy, cz, r = M.BOOT_COLLAR
    # The upper welt sits below the knob, leaving a short length of exposed stick in 162322.
    cy, cz = cy - 4, cz + 1
    y0 = 469.
    away = base - [cx, cz]
    angle = np.arctan2(away[:, 1], away[:, 0])
    size = np.linalg.norm(away, axis=1)
    way = away / size[:, None]
    # The four leather panels gather towards the stick. The folds change direction
    # above the sunken waist, then roll back under the collar (162302, 162322, estimated).
    rows = []
    for t in np.linspace(0, 1, 37):
        bell = np.sin(np.pi * t)
        width = np.interp(t, [0, .09, .18, .31, .43, .55, .70, .79, .86, .94, 1],
                          [1, .99, .94, .72, .38, .28, .32, .23, .06, .01, 0])
        fold = .22 * np.sin(4 * angle + 5 * t) + .14 * np.sin(5 * angle - 6 * t)
        tuck = np.cos(12 * t + 2 * np.sin(2 * angle) + .8)
        radius = r + (size - r) * width + bell * (29 * fold + 8 * tuck)
        radius -= 7 * np.exp(-((t - .54) / .16) ** 2) * np.maximum(0, -np.sin(angle))
        y = y0 - 6 + (cy - y0 + 6) * t + bell * (10 * np.sin(3 * angle + 2 * t) + 4 * np.sin(5 * angle))
        rows.append(np.c_[cx + way[:, 0] * radius, y, cz + way[:, 1] * radius + 16 * bell])
    collar = turned([(r - 4, -1), (r + 1, -1), (r + 2, 2), (r + 1, 5), (r - 4, 5)], 32)
    neck = Frame((cx, cy - 3, cz), z=(0, .96, -.28))
    seams = []
    for a in (-np.pi / 2, np.pi / 2):
        i = np.argmax(np.cos(angle - a))
        seams.append(tube(np.array(rows)[:, i], .65, 6, bend=2))
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    seams.append(neck.put(tube(np.c_[16.6 * np.cos(a), 16.6 * np.sin(a), np.full(len(a), 3.)], .68, 6, closed=True)))
    return merge(loft(rows), neck.put(collar), crease=70), merge(*seams)



def soft_ring(corners, cut, steps=4):
    """Corners rounded with always the same number of points."""
    out = []
    for a, b, c in zip(np.roll(corners, 1, 0), corners, np.roll(corners, -1, 0)):
        p, q = b + unit(a - b) * min(cut, np.linalg.norm(a - b) * .45), b + unit(c - b) * min(cut, np.linalg.norm(c - b) * .45)
        out += [p * (1 - t) ** 2 + 2 * b * t * (1 - t) + q * t ** 2 for t in np.linspace(0, 1, steps)]
    return np.array(out)


def handbrake_cover():
    """The moulding round the handbrake: a flat box on three steps, out of which the lever's sleeve rises. Open below."""
    c, wall = M.HANDBRAKE_COVER, 2.6
    (x0, x1), (z0, z1), (y0, y1), foot = c["x"], c["z"], c["top"], c["foot"]
    up = Frame((0, 0, 0), x=(1, 0, 0), z=(0, 1, 0))              # plan: x across, y backwards
    plan = lambda by: outline([(x0 - by, -z1 - by), (x1 + by, -z1 - by), (x1 + by, -z0 + by), (x0 - by, -z0 + by)], 15 + by * .6)
    lean = np.array([[1, 0, 0, 0], [(y1 - y0) / (x1 - x0), 1, 0, -(y1 - y0) / (x1 - x0) * x0], [0, 0, 1, 0]])        # its top falls towards the passenger

    def body(by, low):
        parts = [up.put(plate(plan(-by), low - 30, y0 - by, 0 if by else 3)).transform(lean)]
        parts += [up.put(plate(plan(out - by), low, top - by, 0 if by else 2.4)) for out, top in c["steps"]]
        z = sorted(c["sleeve"])
        at = np.linspace(z[0], z[-1], 13)
        corners = [[curve([(k, c["sleeve"][k][i][axis]) for k in z])(at) for axis in (0, 1)] for i in range(len(c["sleeve"][z[0]]))]        # corners of the sleeve's section, smooth from end to end
        rings = [np.c_[ring := soft_ring(shrunk(row, by), 6 - by), np.full(len(ring), t + (4 if by and t == at[-1] else 0))] for t, row in zip(at, np.array(corners).transpose(2, 0, 1))]
        return join(*parts, as_solid(loft(rings)))
    z = np.arange(-300, 301, 6.)
    floor = [(a, floor_y(0., a) + 1.2) for a in z]
    under = Frame((-200, 0, 0), x=(0, 0, 1), y=(0, 1, 0)).put(plate(outline([(-300, 300), (300, 300), *floor[::-1]]), -400, 0))            # it stands on the carpet
    return body(0, foot) - body(wall, foot - 20) - under


# --- Tray and carpet -------------------------------------------------------------------------------------------------------------------
def tray():
    """The black parcel tray under the glovebox."""
    line = smooth(M.TRAY["lip"], 14)
    deep = M.TRAY["deep"]
    section = [(13, 0), (15, 3), (14, 9), (3, 10), (3, deep), (0, deep), (0, 8), (-3, 4), (-3, 0)]
    path = line.copy()
    flat = line * [1, 1, 0]
    along = unit(np.gradient(flat, axis=0))
    outwards = np.c_[along[:, 1], -along[:, 0], np.zeros(len(along))]
    middle = flat.mean(0) + [0, 60, 0]
    outwards *= np.sign(((flat - middle) * outwards).sum(1))[:, None]
    rows = [[c + o * a + vec(0, 0, b) for a, b in section] for c, o in zip(path, outwards)]
    ends = [Frame(line[k] + vec(0, -14, 9), z=(0, 0, -1)).put(screw(5.4, 3)) for k in (1, len(line) - 2)]
    return merge(loft(rows), *ends)


def floor_y(x, z):
    """Height of the carpet."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    low, top = curve(M.FLOOR)(z), curve(M.TUNNEL)(z)
    d = np.abs(x)
    half, power = M.TUNNEL_REAR
    rear = (1 - np.minimum(d / half, 1) ** power) ** (1 / power)
    middle, front = (curve(side)(d) for side in M.TUNNEL_SIDE)
    share = rear + (middle - rear) * ease((z + 270) / 110)
    share = share + (front - share) * ease((z - 330) / 170)
    over = np.clip((low - M.FLOOR[0][1]) / 28, 0, 1) * (z < 120)                                        # 1 on the crossmember
    rise = lambda line: np.interp(d, *np.array(line, float).T)
    return low + (np.maximum(top, low) - low) * share + over * rise(M.CARPET_SIDE["crossmember"]) + (1 - over) * rise(M.CARPET_SIDE["sill"])


def carpet():
    half = np.array([0, 20, 40, 60, 74, 88, 104, 112, 120, 134, 146, 156, 170, 188, 208, 224, 240, 254, 268, 300, 400, 500, 596, 611, 626, 640, 652, M.CARPET_EDGE])
    xs = np.r_[-half[:0:-1], half]
    zs = np.array([-576, -500, -380, -330, -280, -240, -200, -150, -141, -100, -47, -24, -13, 30, 96, 119, 160, 214, 240, 260, 300, 382, 450, 520, 580, 620, 640, 700, 740, 780, 806, 830, 850, 866, 880, 893, 906, 916, 926, 936], float)
    z0, z1, by = M.CARPET_SIDE["toe"]
    x, z = np.meshgrid(xs, zs)
    x = np.sign(x) * np.where(np.abs(x) > 300, 300 + (np.abs(x) - 300) * np.interp(z, [z0, z1], [1, (by * M.CARPET_EDGE - 300) / (M.CARPET_EDGE - 300)]), np.abs(x))
    y = floor_y(x, z)
    top = np.stack([x, y, z], -1)
    keep = np.ones((len(zs) - 1, len(xs) - 1), bool)
    cx, cz = (xs[1:] + xs[:-1]) / 2, (zs[1:] + zs[:-1]) / 2
    for a, b, c, d in ((-70, 70, 240, 382), (-60, 20, -141, -13), (240, 300, 916, 940)):      # cut out for the gear lever, the handbrake and the steering
        keep[np.ix_((cz > c) & (cz < d), (cx > a) & (cx < b))] = False
    n, m = len(zs), len(xs)
    points = np.vstack([top.reshape(-1, 3), (top - [0, 7, 0]).reshape(-1, 3)])
    faces, index = [], np.arange(n * m).reshape(n, m)
    for i in range(n - 1):
        for j in range(m - 1):
            if not keep[i, j]:
                continue
            a, b, c, d = index[i, j], index[i, j + 1], index[i + 1, j + 1], index[i + 1, j]
            faces += [(a, c, b), (a, d, c), (a + n * m, b + n * m, c + n * m), (a + n * m, c + n * m, d + n * m)]
            for (p, q), (k, l) in (((a, b), (i - 1, j)), ((b, c), (i, j + 1)), ((c, d), (i + 1, j)), ((d, a), (i, j - 1))):
                if not (0 <= k < n - 1 and 0 <= l < m - 1 and keep[k, l]):
                    faces += [(p, q, q + n * m), (p, q + n * m, p + n * m)]
    return merge(Mesh(points, faces), crease=60)


def parts():
    see = "measured in up to eight photos, "
    yield Part("console", "Centre console", "Consola", body(), "dark grey plastic", "scan", see + "3 to 8 mm; its left side is hidden by the seat", [(111, "1")])
    yield Part("console-front", "Front of the console", "Cubierta frontal de consola", front(), "grey plastic", "scan", see + "3 mm; Ford's drawing shows other openings", [(111, "10")])
    a, b = M.CONSOLE_GAUGES[:2]
    yield Part("oil-pressure-gauge", "Oil pressure gauge", "Manómetro de presión de aceite", gauge(a, "oil"), "black plastic", "scan", "hole measured, 3 mm. That it is the left one of the two is a guess: neither dial can be read in the photos", [(59, "47"), (59, "50")],
               moves={"oil": turning(CONSOLE, CONSOLE.uv(*a), 52, M.CONSOLE_NEEDLES["oil"])})
    yield Part("voltmeter", "Voltmeter", "Voltímetro", gauge(b, "volts"), "black plastic", "scan", "hole measured, 3 mm. That it is the right one of the two is a guess: neither dial can be read in the photos", [(59, "49"), (59, "50")], id="charge-lamp",
               moves={"volts": turning(CONSOLE, CONSOLE.uv(*b), 52, M.CONSOLE_NEEDLES["volts"])})
    yield Part("console-socket", "12 V socket with a broken USB charger", "Toma de 12 V con cargador USB roto", socket(), "black plastic", "scan", see + "6 mm; not an original part")
    yield Part("console-socket-contacts", "Exposed USB charger contacts", "Contactos expuestos del cargador USB", socket(True), "steel", "estimated", "two open ports and post in 162322")
    leather, thread = gear_boot()
    yield Part("gear-lever-boot-stitching", "Gear lever boot stitching", "Costura del guardapolvo de la palanca", thread, "red thread", "estimated", "collar and rear seam in 162322; front seam inferred")
    yield Part("gear-lever-boot", "Gear lever boot", "Guardapolvo de palanca de cambios", leather, "black leather", "scan", see + "8 mm; its folds are only alike", [(191, "4b")], crease=60)
    yield Part("handbrake-cover", "Handbrake cover", "Cubierta de palanca de freno de mano", handbrake_cover(), "black plastic", "scan", "passenger's side, top and sleeve measured in three to five photos, 3 to 6 mm")
    yield Part("parcel-tray", "Front parcel tray", "Portapaquetes delantero", tray(), "black plastic", "scan", "front edge measured in five photos, 5 mm; its depth is estimated", [(111, "11")])
    yield Part("carpet", "Carpet", "Alfombra de buclé", carpet(), "black carpet", "scan", "height measured in the front footwells, 5 mm; elsewhere it lies on the floor of ../structure", [(107, "3")], crease=60)
