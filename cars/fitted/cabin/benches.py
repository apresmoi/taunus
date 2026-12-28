"""Rear benches and parcel shelves. All upholstery is drawn in the plane of its frame."""
from kit import *
import seats as measured


def panels(style, back, top):
    # These are half patterns. Dimensions follow the photographs in parts(), scaled to the measured frame [e].
    saloon = style.startswith("saloon")
    left, right = (78, 550) if saloon else (171, 535)
    if not back:
        if style == "coupe-late":
            return [([(178, 36), (557, 36), (524, measured.S_TO), (178, measured.S_TO)], 22)]
        return [([(left, 36), (right, 36), (right, 363), (left, 363)], 28)]
    if style == "sp81":
        return [([(170, 32), (536, 32), (530, 377), (174, 377)], 34),
                ([(174, 449), (530, 449), (530, top + 20), (174, top + 20)], (48, 48, 0, 0))]
    if style == "sp5":
        return [([(172, 32), (538, 32), (538, 354), (493, 409), (217, 409), (172, 354)], 21)]
    end = top + 20 if style == "saloon-ghia" else top - 53
    return [([(left, 32), (right, 32), (right, end), (left, end)], 25)]


def seat(style, back):
    saloon = style.startswith("saloon")
    early = style == "coupe-early"
    # [m] The saloon door inner face is at 752, the wheel house starts at 575 and the glass at y=962.
    # [e] Allow for the sloping door cards (x=670 to 685) and 12 to 24 clearance. The top of the back rolls under the glass.
    width = 658 if saloon else M.BENCH_HALF
    top = 517 if saloon else M.BENCH_BACK_TOP
    frame = measured.BENCH if back else measured.SEAT
    if saloon:
        frame = Frame((0, *M.BENCH_BACK_FOOT), y=(0, 1, -.21), z=(0, .21, 1)) if back else Frame(
            (0, *M.BENCH_SEAT[:2]), x=(-1, 0, 0), y=frame.axes[:, 1])

    def height(a):
        # [p SP79-6] The two shoulders rise independently above the middle of the early coupé seat.
        return top - 48 * ease((287 - a) / 256) - 21 * ease((a - 437) / 172) if early else top + 0 * a

    def rolls(a, s, upright):
        if saloon:
            inner, outer = 78, 550
        elif early:
            inner, outer = 171, 535
        elif upright:
            inner, outer = measured.b_inner(s), measured.b_outer(s)
        else:
            inner, outer = measured.s_inner(s), measured.s_outer(s)
        side = np.sin(np.pi * np.clip((a - outer) / (width - outer), 0, 1) ** .8) ** .8
        if saloon:
            side *= .36 if style == "saloon-early" else .68
        crown = np.sin(np.pi * np.clip((a - inner) / (outer - inner), 0, 1)) ** 2
        return inner, side, crown

    def cushion(a, s, inner, side, crown):
        return (9 * ease((inner - a) / 53) + 7 * crown
                + np.interp(s, [0, 160, 300, 440], [19, 32, 30, 14]) * side)

    def field(p):
        u, s, t = p.T
        a = np.abs(u)
        world = frame(p)
        # [m] Keep the measured lumbar curve, side rolls, tunnel rise and front drop, without the diamond stitching.
        inner, side, crown = rolls(a, s, back)
        if back:
            face = measured.b_belly(s) + measured.b_side(s) * side + 6 * crown
            face += (10 if saloon else 19) * ease((inner - a) / 56) * ease((top - s) / 200)
            face += 9 * ease((s - top + 120) / 40)
            r = 77 if saloon else 110
            edge = np.hypot(np.maximum(a - width + r, 0), np.maximum(s - height(a) + r, 0)) - r
            body = soft_max(t - face, edge, 26)
            body = soft_max(body, -88 + .06 * np.maximum(s - 300, 0) - t, 14)
            # Shape the foot to the crown of the cushion, with room for its cloth [e].
            _, along, up = measured.SEAT.local(world).T
            bed = cushion(a, along, *rolls(a, along, False))
            body = soft_max(body, bed + 2 - up, 9)
            body = soft_max(soft_max(body, -19 - s, 14), (8 - s - t) * .7 - 24, 12)
        else:
            face = cushion(a, s, inner, side, crown)
            face += 8 * ease((s - measured.S_TO) / 36)
            end, drop = measured._edge[1:]
            face += (drop + 4) * ease((s - measured.S_TO - 60) / (end - measured.S_TO - 66)) ** 1.6
            x, y, z = world.T
            nose = M.BENCH_NOSE[1] - .10 * np.maximum(M.BENCH_NOSE[0] - y, 0)
            edge = np.hypot(np.maximum(a - width + 90, 0), np.maximum(z - nose + 90, 0)) - 90
            body = soft_max(soft_max(t - face, edge, 26), 2 - s, 14)
            d = np.abs(x)
            at, half, limit, mount, least = M.BENCH_LOW_MOUNT
            mount = np.minimum(mount, M.BENCH_SEAT[0] + (z - M.BENCH_SEAT[1]) * np.tan(measured._c) - least)
            low = np.maximum(measured.b_low(z), measured.b_middle(d))
            low = np.maximum(low, np.where((np.abs(d - at) < half) & (z < limit), mount, 0))
            low = np.maximum(low, np.where(z > -600, measured.floor_y(x, np.maximum(z, -590)) + 8, 0))
            body = soft_max(body, low - y, 10)
        return soft_max(body, measured.clear_of_wheels(world), 8)

    # [e] Cut both materials from the same skin. Only lift the exposed cloth, leaving the bed of the cut intact.
    blank = skin(field, (-width-20, -40, -335 if not back else -110), (width+20, top+24, 110),
                 7, 3950 if style == "sp81" else 4750, solid=True)
    cuts, piping = [], []

    def hit(x, s):
        return blank.ray_cast((x, s, 120), (x, s, -100))[0].position

    for points, radius in panels(style, back, top):
        loop = round_corners(points, radius, 4)
        wraps = points[-1][1] > top
        for sign in (-1, 1):
            path = np.array(loop) * [sign, 1]
            if wraps:
                path = np.roll(path, 1, axis=0)
            cuts.append(plate(outline(path), -43, 120))
            seam = []
            for start, stop in zip(path, np.roll(path, -1, axis=0)):
                for x, s in resample([start, stop], 32)[:-1]:
                    if not wraps or s < top - 10:
                        seam.append(hit(x, s))
            if wraps:
                for i in (0, -1):
                    x = seam[i][0]
                    arc = [blank.ray_cast((x, top+30, t), (x, top-60, t))[0].position for t in (0, -15, -30, -43)]
                    seam = arc[::-1] + seam if i == 0 else seam + arc
            piping.append(tube(seam, 2.6, 6, closed=not wraps))
    cloth, cover = blank.split(join(*cuts))
    fabric = mesh_of(cloth)
    fabric.points[:, 2] += .85 * ease((fabric.points[:, 2] + 43) / 30)
    edge = [hit(x, height(abs(x)) - 20 if back else measured._edge[1] - 7)
            for x in np.linspace(90-width, width-90, 49)]
    piping.append(tube(edge, 2.6, 6, bend=3))
    return {"seat cover": frame.put(cover), "seat cloth": frame.put(fabric), "seat piping": frame.put(merge(*piping))}


def shelf(saloon):
    # [m] M.SHELF without speakers. [e] The saloon board runs to the lower reveal of the rear window.
    # The coupé's reaches out to the lining of the rear pillars (headliner.py).
    (y, high), (z, rear), (w, end) = ((923, 936), (-1136, -1485), (696, 680)) if saloon else (
        M.SHELF["y"], M.SHELF["z"], (704, 662))
    # [m] The measured back extends to z=-1185 here. Leave room for its rear face.
    if not saloon:
        z -= 21
    frame = Frame((0, y, z), x=(1, 0, 0), y=(0, high-y, rear-z))
    length = np.hypot(high-y, rear-z)
    board = frame.put(plate(outline([(-w, 0), (w, 0), (end, length*.55), (end-20, length),
                                    (20-end, length), (-end, length*.55)], (30, 30, 60, 30, 30, 60)), -7, 0, 2))

    if not saloon:
        # [e] The front lip closes the hollow between the shoulders on the early cars.
        return join(board, box(-535, 535, 938, 969, z-9, z-3, 2))
    # [m] The wheel arch crests at 665. [e] Fold the vinyl down behind each end of
    # the backrest to close the space between the wheel arch and the shelf.
    side = Frame((639, 0, 0), x=(0, 0, -1), y=(0, 1, 0))
    cheek = side.put(plate(outline([(1094, 616), (1146, 921), (1474, 933), (1474, 623),
                                    (1410, 648), (1330, 666), (1288, 668), (1205, 659),
                                    (1165, 648)], 4), 0, 38, 2))
    return join(board, cheek, cheek.mirror((1, 0, 0)))


def parts():
    for style, versions, photo in [
        ("coupe-early", (GT75, SP79), "SP79-6 and test-GT75-seats2"),
        ("coupe-late", (GT81, SP81, SP5), "interiorGT81-01 and interiorcoupe1"),
        ("sp81", (SP81,), "SP81-1 and SP81-3"),
        ("sp5", (SP5,), "interiorSP5"),
        ("saloon-early", (L74, GXL), "test-GXL74-seats"),
        ("saloon-late", (L81, GHIA, GHIAS), "interiorGhiaS-2"),
        ("saloon-ghia", (GHIA, GHIAS), "interiorGhiaS-2 and cloth-GHIA-1981-B1-AZUL")]:
        source = f"Measured coupé rear bench adapted to the body, panel outlines estimated from {photo}."
        if style not in ("sp81", "sp5", "saloon-ghia"):
            yield Part("rear-seat-cushion-" + style, versions, "Rear seat cushion", "Almohadón del asiento trasero",
                       lambda style=style: seat(style, False), id="rear-seat-cushion", source=source, catalogue=[(113, 14), (113, 17)])
        fitted = {"coupe-late": (GT81,), "saloon-late": (L81,)}.get(style, versions)
        yield Part("rear-seat-backrest-" + style, fitted, "Rear seat backrest", "Respaldo del asiento trasero",
                   lambda style=style: seat(style, True), id="rear-seat-backrest", source=source, catalogue=[(113, 14), (113, 16)])
    for body, versions in (("saloon", SALOONS), ("coupe", COUPES)):
        yield Part("rear-shelf-" + body, versions, "Parcel shelf", "Tapizado portapaquetes",
                   lambda body=body: shelf(body == "saloon"), "panel cover", id="rear-shelf", catalogue=[(92, 5)],
                   source="Measured coupé shelf without speakers, saloon sized to the rear window. The catalogue has it in every colour of the upholstery.")
