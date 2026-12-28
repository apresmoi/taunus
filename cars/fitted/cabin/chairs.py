"""Front seats on the measured rails and reclining arms. All dimensions are in mm."""
from functools import partial

from kit import *
import seats as S
from console import floor_y

# [p] The panel corners below are estimates in the measured backrest and cushion planes.
# Each row gives the versions, photograph, back panels and cushion half widths and front seam.
def panel(bottom, top, foot, head, radius):
    return round_corners([(-foot, bottom), (foot, bottom), (head, top), (-head, top)], radius, 4)


LAYOUTS = {
    "high": ((GT75, SP79), "TaunusGT74-3 and SP79-6", [panel(24, 443, 119, 134, 9)], (135, 165, 251)),
    "low": ((L74, GXL), "test-GXL74-seats and test-L77-seat", [panel(23, 414, 148, 141, 35)], (155, 157, 165)),
    "ghia": ((GHIA, GHIAS, L81), "cloth-GHIA-1981-B8-VICUNA and interiorL-01",
             [panel(23, 488, 156, 133, 19)], (160, 165, 246)),
    "gt": ((GT81,), "cloth-GT-1981-C8-VICUNA and interiorcoupe1",
           [panel(24, 399, 119, 128, (10, 10, 65, 65))], (136, 153, 201)),
    "sp": ((SP81,), "SP81-1 and cloth-GTSP-1981-D9-NOGAL",
           [panel(24, 247, 117, 124, (10, 10, 32, 32)), panel(310, 488, 118, 136, (34, 34, 12, 12))],
           (135, 154, 220)),
    "sp5": ((SP5,), "interiorSP5 and cloth-GTSP-1983-D12-GRIS",
            [round_corners([(-117, 24), (117, 24), (131, 331), (99, 368), (-99, 368), (-131, 331)], 12, 3)],
            (151, 148, 124)),
}

# [p TaunusGT74-3, SP79-6] The shoulders slope into the head cushion without a joint.
high_width = curve([*M.BACK_HALF[:3], (340, 235), (422, 215), (545, 145), (645, 119), (696, 105)])


def back_field(p, style):
    u, s, t = S.BACK.local(p).T
    a = np.abs(u)
    high = style == "high"
    w = high_width(s) if high else S.half(s)
    top, radius = (696, 92) if high else (457, 108) if style == "low" else (M.BACK_TOP, M.BACK_CORNER)
    # [m] The measured centre, side rolls and seam, without the grooves of the replacement cover.
    q = S.panel(s)
    crest = q + .56 * (w - q)
    m, b, e = S.middle(s), S.bolster(s), S.seam(s)
    if high:
        b = b + 13 * ease((490 - s) / 100)
    elif style == "low":
        b = m + .65 * (b - m)
    rise = m + (b - m) * ease((a - q + 4) / np.maximum(crest - q + 4, 5))
    fall = b - (b - e) * np.clip((a - crest) / np.maximum(w - crest, 5), 0, 1.3) ** 2
    front = np.where(a < crest, rise, fall) + 5 * ease(1 - a / q)
    back = S.rear(s) + (S.rear_side(s) - S.rear(s)) * ease((a - 165) / 92)
    if high:
        blend = ease((s - 404) / 105)
        front += blend * (45 + .13 * (s - 500) - 24 * (a / w) ** 2 - front)
        back += blend * (-98 + .17 * (s - 500) + 18 * (a / w) ** 2 - back)
    # [m] The lower cut follows the hinge arm and the foot of the measured seat.
    corner = np.hypot(np.maximum(a - w + radius, 0), np.maximum(s - top + radius, 0)) - radius
    body = soft_max((t - front) * .88, corner, 32)
    body = soft_max(body, back - t, 38)
    low, at, rise = M.BACK_FOOT_LOW
    body = soft_max(body, low + rise * (at - t) - s, 26)
    return soft_max(body, -np.maximum(S.a_notch(p[:, [2, 1]]) - 5, M.SEAT_ARM_X - 6 - a), 6)


@lru_cache
def back_body(style):
    return skin(lambda p: back_field(p, style), (-285, 420, -508), (285, 1190 if style == "high" else 985, -68),
                6, 3650, solid=True)


@lru_cache
def edge_table():
    """Sample the measured plan once, since it is the same at every height."""
    from scipy.interpolate import RegularGridInterpolator
    x, z = np.arange(0, 390, 3), np.arange(-245, 360, 3)
    grid = np.stack(np.meshgrid(x, z, indexing="ij"), -1)
    return RegularGridInterpolator((x, z), S.c_edge(grid.reshape(-1, 2)).reshape(grid.shape[:2]))


def cushion_field(p):
    u, y, z = p.T
    a = np.abs(u)
    edge = edge_table()((a, z))
    # [m] The roll falls away to a tucked skirt at the edge of the measured cushion.
    q = S.c_panel(z) * np.interp(z, [90, 150, 230], [1, 1.1, 1])
    half = S.c_wide(z)
    crest = q + M.CUSHION_CREST * np.maximum(half - q, 10)
    m, b, e = S.c_middle(z), S.c_bolster(z), S.c_seam(z)
    rise = m + (b - m) * ease((a - q + 4) / (crest - q + 4))
    fall = b - (b - e) * np.clip(1 + edge / np.maximum(half - crest, 20), 0, 1.4) ** 2
    high = np.maximum(m, b)
    top = np.minimum(np.where(a < crest, rise, fall), high - (high - e) * np.clip(1 + edge / 60, 0, 1.4) ** 2)
    top += 5 * ease(1 - a / q)
    side = edge + .5 * (S.c_tuck(np.maximum(e - y + 10, 0)) + S.c_tuck(np.maximum(e - y - 10, 0)))
    body = soft_max((y - top) * .9, side * .95, 19)
    # [e] The rear roll fills the space below the reclining back without touching the hinge.
    roll = block_distance(p - vec(0, 419, -162), (209, 25, 62), 20)
    body = soft_min(body, roll, 10)
    x0, y0, z0 = M.SEAT_PLACES["left"]["cushion"]
    return soft_max(body, np.maximum(M.CUSHION_LOW, floor_y(x0 - a, z0 + z) + 5 - y0) - y, 8)


@lru_cache
def cushion_body():
    return skin(cushion_field, (-318, 375, -235), (318, 560, 304), 5, 4250, solid=True)


def hit(body, start, end):
    return body.ray_cast(start, end)[0].position


def upholstery(body, frame, panels, low, high, edge):
    """Split the finished skin so both sides of the welt have exactly the same boundary."""
    cutter = join(*(frame.put(plate(outline(path), low, high)) for path in panels))
    cloth, cover = body.split(cutter)
    cords = [tube(edge, 2.4, 7, bend=5)]
    for path in panels:
        # [e] The 4.8 mm welt sits on the actual triangles, including where the cloth turns down.
        loop = np.vstack([resample([a, b], 22)[:-1] for a, b in zip(path, np.roll(path, -1, 0))])
        seam = [hit(body, frame(x, y, high), frame(x, y, low)) for x, y in loop]
        cords.append(tube(seam, 2.4, 7, closed=True))
    return {"seat cover": cover, "seat cloth": cloth.translate(frame.way(0, 0, .85)), "seat piping": merge(*cords)}


def backrest(style, panels):
    body = back_body(style if style in ("high", "low") else "late")
    # [p SP79-6, SP81-1] The outside seam runs from one hinge over the crown to the other.
    centre = S.BACK(0, 221, -10)
    edge = [hit(body, centre + S.BACK.way(980 * np.cos(t), 980 * np.sin(t), 0), centre)
            for t in np.linspace(-.30, np.pi + .30, 115)]
    return upholstery(body, S.BACK, panels, -39, 138, edge)


def cushion(widths):
    rear, front, end = widths
    body = cushion_body()
    # [p SP79-14] The welt turns around the nose above the tuck in the skirt.
    edge = [hit(body, (x, 585, z), (x, 387, z)) for x, z in resample(.90 * S.c_plan[2:-2], 16)]
    return upholstery(body, S.FLAT, [panel(-147, end, rear, front, 18)], 417, 590, edge)


def hollow_field(p):
    # [p interiorGhia-02, SP81-1, c 113] The legs continue below the sill of the opening.
    x, y, z = p.T
    a = np.abs(x)
    outside = soft_max(a - 143 + .105 * (y - 920), y - 1147, 85)
    opening = soft_max(a - 91 + .07 * (y - 985), np.abs(y - 1044) - 54, 30)
    foot = soft_max(y - 940, a - 90, 20)
    ring = soft_max(np.maximum(outside, 905 - y), -opening, 9)
    return soft_max(soft_max(ring, -foot, 12), np.abs(z + 362 - .075 * (y - 920)) - 41, 36)


def hollow():
    return {"headrest": skin(hollow_field, (-158, 892, -426), (158, 1160, -275), 4, 1450)}


def padded():
    # [m] The shell and cushion are separate across the measured split.
    body = skin(S.headrest_field, (-147, 895, -440), (147, 1178, -262), 2, 1240)
    front = body.points[:, 2] > S.h_split(body.points[:, 1])
    assert np.all(front[body.faces] == front[body.faces[:, :1]])

    def piece(mask):
        faces = body.faces[mask[body.faces[:, 0]]]
        return Mesh(body.points[mask], (mask.cumsum() - 1)[faces], body.normals[mask])

    shell, pad = piece(~front), piece(front)
    return {"headrest": merge(shell, S.headrest_posts()), "seat cover": pad}


def parts():
    for side, es in (("left", "izquierdo"), ("right", "derecho")):
        def place(piece):
            return Frame(M.SEAT_PLACES[side][piece], x=(1, 0, 0), y=(0, 1, 0))

        for style, (versions, photo, panels, widths) in LAYOUTS.items():
            for piece, name, spanish, shape in (
                ("backrest", "Backrest", "Respaldo", backs[style]),
                ("cushion", "Cushion", "Almohadón", bottoms[style]),
            ):
                key = f"front-seat-{piece}"
                yield Part(f"{key}-{side}-{style}", versions, f"{name} of the {side} front seat",
                           f"{spanish} de asiento delantero {es}", shape, exact="photo",
                           source=f"Measured 1983 frame. Cover outline and padding estimated from {photo}.",
                           catalogue=[(113, "14"), (113, "15")], id=key, place=place(piece), crease=60)
        for style, versions, shape, source in (
            ("hollow", (GHIA, GT81, SP81, L81), hollow, "Opening and thickness estimated from interiorGhia-02 and SP81-1."),
            ("padded", (SP5, GHIAS), padded, "Shell, pad and mounts measured on the 1983 car, as seen in interiorSP5."),
        ):
            yield Part(f"front-headrest-{side}-{style}", versions, f"Front headrest, {side}", f"Apoyacabeza delantero {es}",
                       shape, exact="photo" if shape is hollow else "scan", source=source, catalogue=[(113, "29"), (113, "30")],
                       id="front-headrest", place=place("headrest"), crease=60)


# The exporter shares each callable between the two seats.
backs = {key: partial(backrest, key, row[2]) for key, row in LAYOUTS.items()}
bottoms = {key: partial(cushion, row[3]) for key, row in LAYOUTS.items()}
