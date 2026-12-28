"""Pillar covers, thresholds and the fittings carried by the pillars and roof."""
from kit import *
import belts
import console
import doors
import roof

LATE_SALOONS = (L81, GHIA, GHIAS)


def cover(rows):
    """Horizontal sections, from the cabin face out to the flange."""
    return loft([[(x, y, z) for x, z in round_corners([(a, rear), (b, rear), (b, front), (a, front)], 4, 2)]
                 for y, a, b, rear, front in rows])


def centre(late, upper):
    # [m] Sections of door-frame-left on the two saloons. The sheet is 46 wide.
    # [e] The moulding wraps the returns between the seals and flares at the foot.
    stations = [(357, 666, 738, -319, -299, 40), (405, 674, 745, -319, -299, 32),
                (650, 678, 758, -332, -309, 30), (900, 670, 706, -314, -283, 30),
                (918, 666, 699, -313, -281, 30), (960, 654, 691, -313, -279, 31),
                (1050, 612, 650, -316, -280, 31), (1150, 568, 604, -325, -286, 32),
                (1220, 539, 572, -335, -292, 34), (1275, 521, 550, -343, -299, 44)]
    return cover([(y + (1.5 if upper and y == 918 else 0), a, b, z-h, z+h)
                  for y, a, b, new, old, h in (stations[4:] if upper else stations[:5])
                  for z in [new if late else old]])


def rear_post(late):
    # [m] Follow the inner edge of the rear glass and the rear door opening.
    # [e] Roll the forward edge onto the seal, and tuck the foot behind the shelf.
    rows = [(930, 630, -1450, 697, -1180), (975, 614, -1421, 687, -1162),
            (1050, 598, -1300, 652, -1100), (1120, 580, -1210, 619, -1032),
            (1180, 562, -1125, 589, -970), (1220, 539, -1069, 563, -905),
            (1244, 517, -1022, 543, -836)]
    if late:
        rows = [(930, 630, -1460, 697, -1190), (975, 611, -1428, 687, -1173),
                (1050, 596, -1305, 652, -1114), (1120, 587, -1222, 619, -1047),
                (1180, 578, -1155, 589, -996), (1220, 565, -1110, 566, -964),
                (1250, 550, -1074, 548, -937), (1290, 523, -1020, 533, -895)]
    return loft([[(a, y, r), (a+19, y, r), (b+30, y, f-5), (b+24, y, f),
                  (b+5, y, f), (b, y, f-5)] for y, a, r, b, f in rows])


def roof_edge(late):
    # [m] The older roof drops earlier over the back door. [e] Allow room for the handle feet.
    path = [(-956, 1211), (-820, 1242), (-610, 1264), (-300, 1270), (0, 1262), (195, 1243)]
    if late:
        path = [(-995, 1251), (-830, 1275), (-620, 1282), (-300, 1284), (0, 1278), (195, 1265)]
    return loft([[(x, y+h, z) for x,h in [(513, 23), (544, 26), (568, 0), (558, -17),
                                          (547, -20), (524, -5), (514, 8)]] for z,y in path])


def threshold(start, end, material):
    # [m] Retain the pressed ribs and screw size of doors.sill_plate(). [e] Add the return to the saloon sill.
    line = np.array(M.SILL_PLATE["line"])
    back = line + unit(np.gradient(line, axis=0))[:, ::-1] * [-1.6, 1.6]
    strip = plate(outline(np.vstack([line, back[::-1]])), start, end)
    screws = [Frame((667, 343, z), z=(-1, 0, 0)).put(screw(4.2, 1.6)) for z in (start+35, end-35)]
    return {material: merge(strip, *screws),
            "black rubber": plate(outline([(668, 295), (705, 295), (738, 363), (682, 366), (668, 355)]), start, end)}


def insulation():
    # [e] A pad of felt on the bulkhead, 5 off the sheet, up to where the dashboard hides it. The carpet lies on its foot.
    import trimesh
    scene = trimesh.load_scene(CARS / "1983-gt-coupe/models/structure/structure.glb", process=False)
    place, geometry = scene.graph["bulkhead"]
    wall = scene.geometry[geometry]
    wall = trimesh.Trimesh(trimesh.transform_points(wall.vertices, place) * 1000, wall.faces, process=False)
    xs, ys = np.linspace(-650, 650, 53), np.linspace(395, 695, 15)
    grid = np.array([(x, y, 300) for x in xs for y in ys], float)
    spots, rays, _ = wall.ray.intersects_location(grid, np.tile([0, 0, 1.0], (len(grid), 1)), multiple_hits=False)
    depth = np.full(len(grid), np.nan)
    depth[rays] = spots[:, 2] - 5
    points, wide = np.where(np.isnan(depth)[:, None], np.nan, np.column_stack([grid[:, :2], depth])), len(ys)
    faces = [face for i in range(len(xs) - 1) for j in range(wide - 1) for a in [i * wide + j] for face in ((a, a + 1, a + wide), (a + 1, a + wide + 1, a + wide))]
    faces = np.array([face for face in faces if np.ptp(points[list(face), 2]) < 60])    # not over a hole, nor over a step
    used, faces = np.unique(faces, return_inverse=True)
    return Mesh(points[used], faces.reshape(-1, 3))


def wheel_trim(more=0):
    """`more` makes it larger all round but towards the cabin, for the sheet that hides it from the road."""
    # [m] The rear door turns around the arch. [e] Carry the side of the seat pan
    # up to the shelf, returning behind the cushion at the measured wheel house.
    rows = [(258, -810, 653), (292, -836, 658), (365, -841, 653), (425, -858, 642), (504, -897, 620),
            (585, -972, 592), (660, -1063, 576), (720, -1102, 590), (800, -1135, 616),
            (860, -1153, 632), (925, -1169, 643)]
    rows = [(y + (-more if i == 0 else more if i == len(rows) - 1 else 0), z + more, a + more) for i, (y, z, a) in enumerate(rows)]
    # [b] It ends at the wheel house, a circle of 375 about y 290, z -1289, and [m] above that at the board behind the backrest.
    def end(y):
        return -1127 - .2525 * (y - 524) if y > 673 else -1289 + np.sqrt(383 ** 2 - (y - 290) ** 2)
    return loft([[(a, y, end(y)), (a+18, y, end(y)), (712+more, y, z-15), (695, y, z),
                  (669, y, z), (a, y, z-48)] for y,z,a in rows])


def carpet():
    # [m] The lent carpet ends at -576, under the nose of the cushion, but 54 below its base.
    # [e] Turn up the edge against the seat pan between the rear sills.
    xs = [-664, -650, -620, -580, -200, -160, -140, -120, -100, -80, -60, 0]
    xs += [-x for x in xs[-2::-1]]
    return loft([[(x, h+dy, z) for dy,z in [(0,-575), (0,-700), (7,-700), (7,-593),
                                            (high,-582), (high,-576)]]
                 for x in xs for h in [console.floor_y(x, -576)-7]
                 for high in [max(10, np.interp(abs(x), [0,60,100,140,165], [371,370,358,331,291])-h)]])


def lap(side):
    # [p test-SP80-cabin, SP79-14] The halves lie apart on the cushion. [e] Follow its crown.
    dx, dy, dz = np.abs(M.SEAT_PLACES[side]["cushion"])
    def on(x, y, z):
        return vec(dx+x, dy+y, dz+z)

    outer = [vec(664, 333, -203), on(297, 408, -109), on(286, 476, -17), on(270, 506, 28),
             on(239, 513, 47), on(170, 510, 65), on(119, 512, 85)]
    inner = [vec(60, console.floor_y(60, -262), -262), vec(50, 437, -132), on(-288, 473, -38),
             on(-264, 501, 1), on(-214, 503, 26), on(-125, 505, 42), on(-50, 509, 63)]
    web = merge(*[belts.webbing(path, [(0, 0, 1)]*len(path)) for path in (outer, inner)])
    buckle = Frame(inner[-1], x=(1, .11, .23), z=(-.23, -.22, 1))
    tongue = Frame(outer[-1], x=(1, -.07, -.3), z=(.3, -.2, 1))
    return {"black webbing": web, "grained black": buckle.put(box(-12, 43, -4, 13, -28, 28, 4)),
            "brushed aluminium": merge(buckle.put(box(-7, 36, 12, 15, -23, 23, 1)),
                                       tongue.put(plate(rect(-35, 13, -15, 15, 4) - rect(-26, -12, -8, 8, 2), -1, 2)))}


def shoulder():
    # [p cloth-GHIA-1981-B1-AZUL, B8-VICUNA] The return hangs just ahead of the reel.
    # [m] Use the measured guide, tongue and width of strap. [e] Fit to the late post.
    ring = vec(574, 1081, -320)
    guide = belts.guide().moved(np.eye(3), ring-M.BELT_GUIDE["ring"])
    path = [(644, 443, -338), (627, 780, -330), (580, 1055, -321), ring,
            (570, 1086, -319), (564, 1078, -318), (565, 1030, -314),
            (603, 790, -296), (631, 531, -271), (650, 385, -253), (664, 333, -243)]
    # [e] A spacer carries the guide on the sloping face of the post.
    spacer = rod((553, 1121, -320), (588, 1121, -320), 12, 12)

    return {"black webbing": belts.webbing(path, [(0, 0, 1)]*len(path)),
            "black plastic": merge(guide, spacer)}


def clock():
    # [p test-SP5-07, interiorsp5_2] The measured front lamp fits the upper aperture.
    # [e] Scale the bezel and three setting keys to the lamp, with the display towards the mirror.
    f = Frame(M.LAMP_FRONT, x=(1, 0, 0), z=(0, -.985, -.17))
    body = plate(rect(-58, 58, -30, 78, 7), -24, 5, 4) - plate(rect(-45, 45, -21, 21, 6), -26, 7)
    face = plate(rect(-52, 52, 27, 73, 4), 4, 15, 3) - box(-26, 26, 38, 62, 12, 17)
    keys = [box(x-5, x+5, y-2, y+2, 14, 17, 1) for x,y in [(-38,43), (-38,57), (38,50)]]
    return {"grained black": f.put(join(body, face)), "black plastic": f.put(merge(*keys)),
            "black board": f.put(box(-25, 25, 39, 61, 12, 13))}


def parts():
    def pair(key, versions, name, es, shape, material, kind, source, refs=(), suffix=""):
        left = solid_list(shape, material)
        for side, label in (("left", "izquierda"), ("right", "derecha")):
            own = left if side == "left" else {mat: merge(piece).mirrored() for mat,piece in left.items()}
            yield Part(f"{key}{suffix}-{side}", versions, f"{name}, {side}", f"{es}, {label}", own,
                       id=kind, source=source, catalogue=list(refs))

    # [m] Sections beside the windscreen and above the quarter panel of the coupé.
    front = cover([(905, 663, 684, 533, 587), (960, 629, 659, 482, 539), (1050, 600, 629, 382, 436),
                   (1150, 568, 597, 259, 320), (1220, 544, 575, 184, 241), (1265, 526, 558, 138, 194)])
    for versions, material, suffix in ((tuple(v for v in VERSIONS if v not in (GHIA, GHIAS)), "black vinyl", ""),
                                       ((GHIA, GHIAS), "panel cover", "-ghia")):
        yield from pair("pillar-trim-front", versions, "Windscreen pillar cover", "Moldura de parante delantero",
                        front, material, "pillar-trim", "Sized to the windscreen frame, catalogue p39.", [(39, "33")], suffix)
    coupe = cover([(911, 656, 673, -562, -508), (960, 630, 646, -562, -505), (1050, 602, 615, -557, -508),
                   (1150, 568, 585, -555, -509), (1234, 541, 557, -565, -496)])
    for versions, material, suffix in (((GT75, SP79), "panel cover", "-coupe"), ((GT81, SP81, SP5), "black vinyl", "-coupe")):
        yield from pair("pillar-trim-upper", versions, "Door pillar cover", "Tapizado de parante central",
                        coupe, material, "pillar-trim", "Coupé door frame and measured belt guide.", [(85, "36")], suffix)
    for late, versions in ((False, (L74, GXL)), (True, LATE_SALOONS)):
        # [c 85, 87] The covers of the centre pillar came in the colours of the upholstery until 1980, the rear ones like the headliner.
        centre_material = "black vinyl" if late else "panel cover"
        for key, name, es, shape, material, refs in (
            ("lower", "Lower centre pillar cover", "Tapizado inferior de parante central", centre(late, False), centre_material, [(85, "35")]),
            ("upper", "Upper centre pillar cover", "Tapizado superior de parante central", centre(late, True), centre_material, [(85, "36")]),
            ("rear", "Rear pillar cover", "Tapizado de parante trasero", rear_post(late), "white vinyl", [(87, "44")] if late else []),
            ("roof-rail", "Roof side trim", "Tapizado lateral de techo", roof_edge(late), "white vinyl", [])):
            yield from pair("pillar-trim-"+key, versions, name, es, shape, material, "pillar-trim",
                            "Saloon door openings and rear glass, depth estimated from catalogue pp81–82.",
                            refs, "-late" if late else "")
    # [e] The short black kick strip joins the two plates beneath the centre post.
    yield from pair("sill-plate-centre", SALOONS, "Centre pillar foot", "Zócalo de parante central",
                    box(665, 735, 300, 357, -362, -269, 3), "black rubber", "sill-plate",
                    "Width between the two threshold strips, depth estimated.")
    # [c 22] Plastic, black but for the GXL, which had it in the colour of the upholstery.
    for versions, material, suffix in ((tuple(v for v in SALOONS if v != GXL), "black plastic", ""), ((GXL,), "trim plastic", "-gxl")):
        for key, name, es, start, end in (("front", "Front", "delantero", -269, 634), ("rear", "Rear", "trasero", -845, -362)):
            yield from pair("sill-plate-"+key, versions, name+" sill plate", "Zócalo "+es, threshold(start, end, material),
                            "", "sill-plate", "Measured ribbed sill section cut to the saloon doors.", [(22, "16")], suffix)
    yield Part("bulkhead-insulation", VERSIONS, "Bulkhead insulation", "Aislante de torpedo", insulation, "black board",
               id="bulkhead-insulation", source="Laid over the measured bulkhead. Outline estimated.")
    yield from pair("pillar-trim-wheel", SALOONS, "Rear wheel arch trim", "Tapizado de pasarruedas trasero",
                    {"panel cover": wheel_trim(), "black board": wheel_trim(4)}, "", "pillar-trim", "Rear door contour and bench cut-out. Return estimated.")
    yield Part("carpet-rear-saloon", SALOONS, "Rear carpet extension", "Prolongación de alfombra trasera",
               carpet, "floor carpet", id="carpet", source="Measured carpet edge and underside of bench.")
    for side, label in (("left", "izquierdo"), ("right", "derecho")):
        pieces = lap(side)
        if side == "right":
            pieces = {mat: merge(piece).mirrored() for mat,piece in pieces.items()}
        yield Part(f"seat-belt-front-{side}-lap", EARLY, f"Front lap belt, {side}", f"Cinturón abdominal delantero {label}",
                   pieces, id="seat-belt", exact="photo", source="SP79-14, test-GT75-seats2 and test-SP80-cabin. Drape estimated.")
    yield from pair("seat-belt-front", LATE_SALOONS, "Front shoulder belt", "Cinturón delantero de tres puntos",
                    shoulder(), "", "seat-belt", "Ghia cloth B1 AZUL and B8 VICUNA, catalogue p113. Estimated reel housing.", suffix="-saloon")
    yield from pair("seat-belt-tongue", LATE_SALOONS, "Front belt tongue", "Lengüeta de cinturón delantero",
                    belts.tongue((603, 790, -328), (603, 790, -264)), "steel", "seat-belt",
                    "Measured tongue at the height seen in cloth-GHIA-1981-B8-VICUNA.")
    # [e] A slit in the moulded cover lets the webbing out of the reel.
    reel = box(619, 678, 359, 456, -383, -290, 8) - box(637, 652, 436, 462, -368, -308, 2)
    yield from pair("seat-belt-reel", LATE_SALOONS, "Front belt reel housing", "Cubierta de enrollador delantero",
                    reel, "black plastic", "seat-belt", "Catalogue p113. Sized to the foot of the pillar.")
    # [m] The measured stalk follows the tunnel. [e] The release stands proud of its mouth.
    for side, seat, label in (("left", "driver", "izquierdo"), ("right", "passenger", "derecho")):
        spot, way, flat = M.BUCKLES[seat]
        red = Frame(spot, y=way, x=flat).put(box(.5, 7, 31, 33.5, -18, 18, 1))
        yield Part("seat-belt-buckle-"+side+"-saloon", LATE_SALOONS, "Front buckle, "+side, "Hebilla delantera "+label,
                   {"black plastic": belts.front_buckle(seat), "red plastic": red}, id="seat-belt",
                   source="Measured tunnel stalk and buckle, red button as in cloth-GHIA-1981-B1-AZUL.")
    # [c 102–104] The early hooks stand alone. The later rear ones hang from the handle feet.
    # [e] A short upturned lip faces inwards, clear of the glass.
    hook = merge(box(-5, 12, -10, 11, -10, 11, 3),
                 tube([(0, 0, 0), (-15, -8, 0), (-22, -6, 0), (-25, 4, 0)], 4, 10))
    for versions, shift, suffix in (((L74, GXL), (525, 1278, -495), ""),
                                    ((GT75, SP79), (540, 1226, -525), "-coupe")):
        yield from pair("coat-hook", versions, "Coat hook", "Perchero de techo", hook.moved(np.eye(3), shift),
                        "black plastic", "coat-hook", "Catalogue pp102–103, position estimated.", [(102, "11")], suffix)
    handle = roof.handle()
    foot_z, foot_y, _ = M.GRAB_HANDLE[0]                          # of its front leg
    rear_handle = merge(handle, hook.moved(np.eye(3), (M.GRAB_X - 9, foot_y - 5, foot_z - 3)))
    for key, es, shift in (("rear-left", "trasero izquierdo", (0, 48, 0)), ("rear-right", "trasero derecho", (0, 48, 0)),
                           ("front-right", "delantero derecho", (0, 54, 636))):
        mesh = rear_handle if key.startswith("rear") else handle
        if key.endswith("right"):
            mesh = mesh.mirrored()
        yield Part("grab-handle-"+key, LATE_SALOONS, "Grab handle, "+key.replace("-", " "), "Pasamano de techo "+es,
                   mesh.moved(np.eye(3), shift), "black plastic", id="grab-handle", catalogue=[(102, "13"), (102, "14")],
                   source="Measured handle, positions estimated from catalogue pp102 and 104.")
    yield Part("roof-console", (SP5,), "Overhead clock console", "Consola de techo con reloj digital",
               clock, id="roof-console", exact="photo", source="test-SP5-07 and interiorsp5_2, scaled around the measured lamp.")
