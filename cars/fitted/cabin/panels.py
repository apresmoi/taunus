"""Coupé door cards and quarter trim. Drawn flat with z along the car and y up."""
from kit import *
import trimesh
import belts
import doors
from panels_saloon import small_rest

EARLY_GT = (GT75, SP79)
LATE_GT = (GT81, SP81, SP5)
STYLES = (
    ("gt-early", (GT75,), "TaunusGT74-3 and cloth-GT-1977-1980-C6-TOSTADO"),
    ("sp79", (SP79,), "cloth-GTSP-1979-80-C9-RAINBOW and SP79-6"),
    ("gt81", (GT81,), "interiorGT83-01 and cloth-GT-1981-C4-HABANO-CUERO"),
    ("sp81", (SP81, SP5), "cloth-GTSP-1981-D9-NOGAL and interiorSP5"),
)


def curved(shape):
    # [m] Split the flat board at the changes of slope beside the wheel arch.
    pieces = []
    for z, _ in M.SIDE_TRIM_X[:-1]:
        front, back = shape.split_by_plane((1, 0, 0), z)
        if not back.is_empty():
            pieces.append(back)
        shape = front
    def bend(p):
        p[:, 2] += 686 - np.interp(p[:, 0], *np.array(M.SIDE_TRIM_X).T)
        return p
    return belts.SIDE.put(join(*(piece.warp_batch(bend) for piece in [*pieces, shape])))


def pads(style, rear):
    # [p TaunusGT74-3, cloth-GTSP-1979-80-C9-RAINBOW] Weld heights and crown estimated
    # against the winder and release. The stripe pattern belongs to the upholstery.
    start, end = (-1100, -505) if rear else (-485, 610)
    def roll(high, low, depth):
        return doors.padding([(start, high), (end, high)], [(start, low), (end, low)], depth)

    if style == "sp81":
        # [m] Carry the two narrow bands across to the rear, as in interiorSP5.
        if rear:
            return [roll(830, 790, 8), doors.padding(*M.SIDE_BAND, 7), roll(757, 692, 9),
                    roll(690, 675, 5), roll(673, 477, 8), roll(474, 449, 7)]
        upper, middle, foot = M.DOOR_BANDS
        return [doors.padding(*edges, height) for edges, height in zip(M.DOOR_BANDS, (7, 5, 7))] + [
            doors.padding([(-474, 831), (534, 831)], [(-474, 794), (310, 785), (380, 786), (534, 793)], 8),
            doors.padding([(-475, 758), (-234, 753), (187, 748), (352, 748), (400, 722)],
                          [(-475, 690), (-206, 672), (140, 668), (405, 663)], 10),
            doors.padding([(z, y - 2) for z, y in middle[1]], [(z, y + 3) for z, y in foot[0]], 9)]
    levels = {"gt-early": (830, 699, 568, 481, 405), "sp79": (801, 734, 671, 561, 521, 481),
              "gt81": (826, 477)}[style]
    return [roll(a - 1, b + 1, 7) for a, b in zip(levels, levels[1:])]


def panel(style, rear, passenger=False):
    late = style in ("gt81", "sp81")
    shape = outline(M.SIDE_TRIM[::-1], 6, 3) if rear else doors.trim_shape()
    keep = grown(shape, -4)
    if rear:
        keep -= grown(rect(*M.SIDE_ASHTRAY, 8), 2)
        if late:
            keep -= grown(rect(*M.SIDE_SPEAKER, 7), 2)
            # [m] The right reel hangs at a different angle on the measured car.
            foot = np.array(M.REEL_COVER)
            if passenger:
                foot = belts.swung(Mesh(np.c_[np.zeros(len(foot)), foot[:, ::-1]], [])).points[:, 2:0:-1]
            keep -= grown(outline(foot[::-1], 12, 3), 2)
    else:
        handle = rect(*M.INSIDE_HANDLE, 6)
        shape -= grown(handle, -2)
        keep -= grown(handle, 5) + disc(17, M.WINDER, 24)
        if style == "gt81":
            keep -= grown(rect(*M.SPEAKER, 7), 2)

    # [m] The turned edges close the space behind the card up to the inner door skin.
    depth = 32 if rear else -doors.IN
    base = plate(shape, -depth, 0, 1.5)
    if rear:
        # [e] A vinyl return behind the end of the bench closes the wedge over
        # the wheel arch. Its inner fold follows the measured backrest rake.
        fold = outline([(-1165, 881), (-1015, 365), (-826, 365), (-1080, 881)])
        base += plate(fold, -28, -3, 2)
        base += plate(outline([(-1165, 881), (-1015, 365), (-991, 365), (-1141, 881)]), -25, 77, 4)
    else:
        # [m] A shallow return reaches the latch face behind the upholstered edge.
        base += plate(outline([(M.LATCH_FACE, 408), (-465, 408), (-465, 858), (M.LATCH_FACE, 858)]),
                      -depth, -6, 3)
    mask = plate(keep, -2, 14)
    field = join(*(pad ^ mask for pad in pads(style, rear))).simplify(.25)
    put = curved if rear else doors.SIDE.put
    result = {}
    if style in ("sp79", "gt81"):
        result["panel cloth"] = put(field)
    else:
        base += field
    if style == "sp79":
        # [p C9-RAINBOW] The two bright beads border the cloth just below the roll and above the foot.
        strips = [plate(keep ^ rect(-1150, 620, y - 2, y + 2), -1, 4, 1.5) for y in (803, 479)]
        result["bright trim"] = put(join(*strips))
    if late:
        # [e] Follow the rising bottom weld of the SP and the straight cloth edge on the GT.
        line = M.DOOR_BANDS[2][1] + [(620, 553)] if style == "sp81" and not rear else [
            (-1150, 448 if style == "sp81" else 477), (620, 448 if style == "sp81" else 477)]
        foot = outline([(-1150, 320), (620, 320)] + [(z, y - 3) for z, y in reversed(line)])
        result["panel carpet"] = put(plate(keep ^ foot, -1, 4, 2))
    result["panel cover"] = put(base.simplify(.2))
    return result


def rail(rear, late):
    # [m] Follow the window ledge, replacing the owner's timber cap with a padded roll.
    # [p D9-NOGAL, interiorGT81-01, c 89 fig 9] Estimate a 45 mm veneer face below the lip.
    if rear:
        x, top, low = (curve(M.SIDE_RAIL[k]) for k in ("x", "top", "low"))
        stations = np.linspace(-1140, -513, 17)
    else:
        stations = (-509, 540)
    rows, strip = [], []
    for z in stations:
        a, b, c = (float(f(z)) for f in (x, top, low)) if rear else (668, 918, 828)
        profile = round_corners([(a, c), (a + 66, c), (a + 66, b), (a + 24, b - 2), (a, b - 12)],
                                (7, 2, 3, 12, 10), 3)
        rows.append(np.c_[profile, np.full(len(profile), z)])
        edge = round_corners([(a - 5, c + 6), (a + 2, c + 6), (a + 2, c + 51), (a - 5, c + 51)], 3, 3)
        strip.append(np.c_[edge, np.full(len(edge), z)])
    def ledge(sections):
        solid = as_solid(loft(sections))
        if not rear:
            # [m] The leading edge slopes with the windscreen pillar.
            solid -= doors.SIDE.put(plate(outline([(546, 820), (490, 930), (600, 930), (600, 820)]), -90, 50))
        return solid
    result = {"panel cover": ledge(rows)}
    if late:
        result["red veneer"] = ledge(strip)
    return result


def long_rest():
    # [m] Weld duplicate vertices before reducing the measured grip and pad.
    rest = doors.armrest()
    welded = trimesh.Trimesh(rest.points, rest.faces)
    return Mesh(*fast_simplification.simplify(np.array(welded.vertices), np.array(welded.faces, np.int32),
                                              target_count=1450, agg=7))


def parts():
    def pair(kind, suffix, versions, name, es, shape, source, exact="photo", right=None):
        for side, door, hand in (("left", "driver-door", "izquierdo"), ("right", "passenger-door", "derecho")):
            model = shape if side == "left" else {k: merge(v).mirrored() for k, v in (right or shape).items()}
            yield Part(f"{kind}-{side}-{suffix}", versions, f"{name}, {side}", f"{es}, {hand}", model,
                       exact=exact, source=source, id=kind, door=door if kind.startswith("door") else "")

    for style, versions, photo in STYLES:
        yield from pair("door-trim", style, versions, "Door trim panel", "Panel tapizado de puerta",
                        panel(style, False), "Measured outline and controls. Facing from " + photo)
        yield from pair("rear-side-trim", style, versions, "Rear quarter panel trim", "Panel tapizado lateral trasero",
                        panel(style, True), "Measured quarter panel. Door lines continued from " + photo,
                        right=panel(style, True, True) if versions[0] in LATE_GT else None)

    for late, versions in ((False, EARLY_GT), (True, LATE_GT)):
        suffix = "veneer" if late else "padded"
        source = "Measured window ledge. Finish from " + ("D9-NOGAL and catalogue 89 figure 9" if late else "TaunusGT74-3")
        yield from pair("door-rail", suffix, versions, "Door window rail", "Baguette de puerta", rail(False, late), source)
        yield from pair("rear-side-trim", "rail-" + suffix, versions, "Quarter window rail", "Perfil de ventanilla lateral",
                        rail(True, late), source)

    short = small_rest(False)
    # [e] Centre the early arm pads on the same elbow positions as the later ones.
    yield from pair("door-armrest", "small", EARLY_GT, "Door armrest", "Apoyabrazo de puerta",
                    {"trim plastic": doors.SIDE.moved(43, 610, 0).put(short)}, "TaunusGT74-3 and C9-RAINBOW, catalogue 63")
    yield from pair("door-armrest", "long", LATE_GT, "Door armrest and pull", "Apoyabrazo de puerta",
                    {"trim plastic": long_rest()}, "Measured grip and cushion, also in D9-NOGAL", "scan")
    yield from pair("door-speaker", "gt81", (GT81,), "Door speaker grille", "Frente de parlante de puerta",
                    {"black plastic": doors.speaker(False)}, "Measured passenger grille, location from interiorGT83-01")

    centre = sum(M.SIDE_ARMREST[:2]) / 2
    yield from pair("rear-side-trim", "armrest-small", EARLY_GT, "Rear armrest", "Apoyabrazo trasero",
                    {"trim plastic": Frame((float(belts.face_x(centre)), 606, centre), x=(.065, 0, 1), y=(0, 1, 0)).put(short)}, "test-GT75-seats2, position estimated")
    yield from pair("rear-side-trim", "armrest-long", LATE_GT, "Rear armrest", "Apoyabrazo trasero",
                    {"trim plastic": belts.side_armrest()}, "Measured rear pad and seam", "scan")
    a = M.SIDE_ASHTRAY
    # [m] The lid sits inside the raised frame.
    rim = rect(*a, 11)
    yield from pair("rear-side-trim", "ashtray", COUPES, "Rear ashtray", "Cenicero trasero",
                    {"black plastic": curved(plate(rim, -1, 5, 2)),
                     "bright trim": curved(plate(grown(rim, -6), 4, 7, 1.5))}, "Measured surround, lid finish estimated")
    s = M.SIDE_SPEAKER
    grille = plate(rect(*s, 9), 0, 14, 5)
    grille -= join(*(box(s[0] + 12, s[1] - 12, y, y + 2.6, 5, 20) for y in np.arange(s[2] + 14, s[3] - 14, 5.8)))
    yield from pair("rear-side-trim", "speaker", LATE_GT, "Rear speaker grille", "Frente de parlante trasero",
                    {"black plastic": curved(grille)}, "Measured rear grille and slot spacing")
