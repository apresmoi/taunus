"""Servo, master cylinder, reservoirs, control valve, and the pipes to the four corners."""
import cadquery as cq
import numpy as np

import measurements as M
from part import Part, at
from shapes import band, bends, bolt, box, flow, frame, hexagon, hull, join, loft, mesh, pipe, put, ribbon, rounded, slab, solid, strap, thin, turned, unit, worm_clamp

STEEL, ZINC, IRON, RUBBER, BLACK, PLATE = "steel pipe", "zinc plated steel", "cast iron", "rubber", "black plastic", "painted steel"
POINT, WAY = np.asarray(M.SERVO["at"], float), unit(M.SERVO["way"])
AXES = frame(WAY)


def on_servo(across, up, along):
    """A point given from the servo's axis: to the driver's side, up and forwards."""
    return POINT + AXES @ np.array([across, up, along], float)


def fitting(end, way, flats=11.0, long=14.0):
    """The nut at the end of a brake pipe: it points the way the pipe leaves."""
    return join(hexagon(flats, 0, long * .62, end, way), turned([(long * .62, 0), (long * .62, flats * .42), (long, flats * .36), (long, 0)], end, way, 14))


def line(points, nuts=(True, True), turn=9.0):
    """A brake pipe with its nuts."""
    path = flow(points, turn, 200)
    parts = [pipe(path, M.BRAKE_PIPE, 9, open_ends=(False, False))]
    if nuts[0]:
        parts.append(fitting(path[0], path[1] - path[0]))
    if nuts[1]:
        parts.append(fitting(path[-1], path[-2] - path[-1]))
    return join(*parts)


def servo():
    skin = turned(M.SERVO_LINE, POINT, WAY, 72, (0, 1, 0))
    lug = lambda a: put(box((-9, 9), (119, 137), (-3, 9), 2), POINT, WAY, AXES @ np.array([np.sin(a), np.cos(a), 0]))
    screw = lambda a: bolt(on_servo(130 * np.sin(a), 130 * np.cos(a), 9), -WAY, 6, 22, 19)
    angles = (np.radians(112), np.radians(125))
    hub = turned(M.SERVO_BELLOWS, POINT, WAY, 36)
    return join(skin, lug(angles[0]), lug(angles[1]), screw(np.mean(angles)), hub)


def servo_bracket(up):
    """One of the two strips, `up` above the servo's axis, with its bolts in the bulkhead and its nuts on the servo's studs."""
    b = M.SERVO_BRACKET
    inner, outer = b["x"]
    _, y, z = on_servo(0, up, b["along"])
    rear = y - b["drop"] + b["rise"] * (z - b["z"])
    path = bends([(outer + b["foot"], rear, b["z"]), (outer, rear, b["z"]), (outer, y, z), (inner, y, z), (inner, rear, b["z"]), (inner - b["foot"], rear, b["z"])], 9, 15)
    share = np.clip((path[:, 2] - z + 24) / 20, 0, 1)[:, None]           # the front bar leans with the servo, the arms do not
    strip = ribbon(path, share * AXES[:, 1] + (1 - share) * unit((0, 1, b["rise"])), b["high"], b["thick"])
    screws = [bolt((x, rear, b["z"] + b["thick"] / 2), (0, 0, -1), 8, 18) for x in (outer + 16.5, inner - 16.5)]
    nuts = [join(turned([(-57, 0), (-57, 4), (-37, 4), (-37, 0)], on_servo(s * M.SERVO_STUDS[0], up, 0), WAY, 14), hexagon(13, -47, -40.2, on_servo(s * M.SERVO_STUDS[0], up, 0), WAY)) for s in (1, -1)]
    return join(strip, *screws, *nuts)


def master_cylinder():
    a, b = M.MASTER_FLANGE, M.MASTER_END
    long = b - a
    body = cq.Workplane("XY").circle(19.5).extrude(long - 8).faces(">Z").workplane().circle(17).extrude(8)
    body = body.union(cq.Workplane("XY").polyline([tuple(p) for p in hull([(0, 0, 27), (M.MASTER_STUD, 0, 13), (-M.MASTER_STUD, 0, 13)])]).close().extrude(12))
    place = lambda p: AXES.T @ (np.asarray(p, float) - on_servo(0, 0, a))
    for where in ("rear", "front"):
        x, y, z = place(np.asarray(M.RESERVOIRS[where], float) + np.asarray(M.RESERVOIRS["way"]) * -52)
        body = body.union(cq.Workplane("XZ", origin=(float(x), float(y), float(z))).circle(21.5).extrude(float(y) + 4))      # boss under the reservoir
    for end, across, size in ((M.FRONT_OUTLET, 26.0, 13.5), (M.REAR_ADAPTER, 30.0, 12.0)):
        x, y, z = place(end)
        body = body.union(cq.Workplane("YZ", origin=(-6.0, float(y) * .82, float(z))).circle(size).extrude(across))
    m = solid(body, .3, .35)
    studs = [join(turned([(-4, 0), (-4, 4), (18, 4), (18, 0)], (s * M.MASTER_STUD, 0, 0), (0, 0, 1), 12), hexagon(13, 12, 19, (s * M.MASTER_STUD, 0, 0))) for s in (1, -1)]
    stop = hexagon(13, 0, 10, (0, 18, place(M.RESERVOIRS["rear"])[2] + 41), (0, 1, 0))
    m = join(m, *studs, stop)
    return mesh(m.vertices @ AXES.T + on_servo(0, 0, a), m.faces)


def reservoir():
    """Around its own axis, y up, level with the cap's lower edge at 0."""
    r = M.RESERVOIR_LINE
    skin = r["body"] + [(M.RESERVOIR_LINE["cap_from"] + 3, 35.0), (M.RESERVOIR_LINE["cap_from"] + 3, 0)]
    return turned([(-51, 0)] + skin, (0, 0, 0), (0, 1, 0), 48, (0, 0, 1))


def cap():
    r = M.RESERVOIR_LINE
    a, b, R = r["cap_from"], r["cap_to"], r["cap"]
    top = turned([(a + 10, 0), (a + 10, 36), (a, 36), (a, R - .8), (a + 2, R), (b - 6, R), (b - 1.6, R - 2.6), (b, r["top"]), (b - 1.8, 26), (b - 1.8, 17), (b - .8, 14), (b - .8, 0)], (0, 0, 0), (0, 1, 0), 60, (0, 0, 1))
    grip = [put(box((-1.3, 1.3), (R - 1.4, R + 1.1), (a + 1, b - 5)), (0, 0, 0), (0, 1, 0), (np.cos(t), 0, np.sin(t))) for t in np.linspace(0, 2 * np.pi, 26, endpoint=False)]
    return join(top, *grip)


def valve():
    """The control valve with the pressure limiter for the rear wheels, on its strap on the inner wing."""
    v = M.VALVE
    up = unit(v["up"])
    axes = np.stack([(0, 0, 1.0), up, np.cross((0, 0, 1.0), up)], 1)
    deep = v["thick"]
    body = cq.Workplane("XY").polyline(v["outline"]).close().extrude(-deep).edges("|Z").fillet(.9)
    (x0, x1), back = v["block_x"], min(p[0] for p in v["outline"] if p[1] > 0)
    body = body.union(cq.Workplane("YZ", origin=(x0, 0, 0)).polyline(v["block"]).close().extrude(x1 - x0)).union(cq.Workplane("YZ", origin=(back, 0, 0)).polyline(v["step"]).close().extrude(x0 - back))
    m = solid(body, .25, .4)
    (ay, az), (by, bz), (px, py, pz) = v["limiter"], v["switch"], v["plug"]
    out, t = unit((0, .82, .57)), v["strap"]
    carrier = [slab(rounded(*t["x"], *t["y"], 2), t["z"] - 2, t["z"], holes=[t["hole"]]), turned([(0, 0), (0, 8), (2.1, 7.5), (4.4, 5), (5.2, 0)], (*t["rivet"], t["z"]), (0, 0, 1), 24),
               box((-10, 6), (-20, -5), (t["z"], 1 - deep)), box((-14, 8), (-24, -1), (-v["wing"], t["z"] - 2))]
    parts = [m, *carrier, turned([(-2, 0), (-2, 6.4), (6.5, 6.4), (7, 5.8), (7, 3), (7.8, 2.6), (7.8, 0)], (px, py, pz), out, 28),
             turned([(20, 0), (20, 9.6), (36, 9.6), (36, 0)], (0, ay, az), (-1, 0, 0), 28), hexagon(13, 35, 43, (0, ay, az), (-1, 0, 0)),
             turned([(10, 0), (10, 10), (27.5, 10), (28, 7.5), (30, 7.5), (30.5, 9), (43, 9), (44, 8), (44, 0)], (0, by, bz), (1, 0, 0), 28)]
    m = join(*parts)
    return mesh(m.vertices @ axes.T + np.asarray(v["at"], float), m.faces)


def hose(points, across=10.0):
    """A flexible brake hose with its crimped ends."""
    path = flow(points, 10)
    ends = [turned([(-6, 0), (-6, 5), (0, 5), (1, 7), (17, 7), (18, 5), (18, 0)], p, w, 18) for p, w in ((path[0], path[1] - path[0]), (path[-1], path[-2] - path[-1]))]
    return join(pipe(path, across, 14, open_ends=(False, False)), *ends)


def rear_line():
    """The long pipe to the rear hose with the union at the open end of the rail and the two clips that hold it there."""
    path = flow(M.PIPE_REAR, 4, 20)
    spot = lambda z: int(np.abs(path[:, 2] - z).argmin() if abs(z) < 1000 else 0)
    i = spot(M.PIPE_UNION)
    at_, way = path[i], unit(path[i + 1] - path[i - 1])
    union = join(hexagon(13, -7, 7, at_, way), hexagon(11, -17, -8, at_, way), hexagon(11, 8, 17, at_, way))
    clips = []
    for z in M.PIPE_CLIPS:
        c, along = path[spot(z)], unit(path[spot(z) + 1] - path[spot(z) - 1])
        clips.append(put(join(band(2.5, 4.3, -7, 7, sides=16), box((3.6, 7.5), (-4, 4), (-7, 7))), c, along if along[2] > 0 else -along))
    end = np.asarray(M.PIPE_REAR[-1], float)
    holder = join(strap([end + (13, -8, -3), end + (-11, -8, -3)], 26, 2.5, (0, 1, 0)), hexagon(17, 9, 14, end, np.subtract(M.REAR_HOSE[1], M.REAR_HOSE[0])))
    return join(line(M.PIPE_REAR, turn=9), union, *clips, holder)


def hose_bracket(point, side):
    x, y, z = point
    return join(strap([(x - side * 34, y + 26, z), (x - side * 30, y + 2, z), (x + side * 14, y, z)], 26, 2.5, (0, 0, 1)), hexagon(17, -7, 0, point, (0, 1, 0)))


def parts():
    yield Part("brake-servo", "Brake servo (booster)", "Servofreno", servo(), ZINC, "scan",
               "243 mm across its clamping band, 230 mm shell, nose up 16.7 degrees. The manual (p. 334) gives 175 mm for an older one", (.12, .30, .22), 6, [(152, "1"), (150, "7")])
    yield Part("brake-servo-bracket", "Brackets of the brake servo", "Soportes de servofreno", join(*[servo_bracket(s * M.SERVO_STUDS[1]) for s in (1, -1)]), PLATE, "scan",
               "Two strips bent to a U. The upper one fitted in five photos within 2 mm, the lower one from the drawing and one of its bolts", (.12, .24, .08), 7, [(153, "29")])
    v = M.CHECK_VALVE
    base, out = np.asarray(v["at"], float), np.asarray(v["out"], float)
    way = unit(v["way"])
    elbow = flow([base + way * 6, base + way * 15, out - unit(out - base) * 2, out + unit(np.subtract(M.VACUUM_HOSE[1], M.VACUUM_HOSE[0])) * 12], 12)
    yield Part("brake-servo-check-valve", "Vacuum check valve of the servo", "Válvula de retención de vacío",
               join(turned([(-6, 0), (-6, 12), (4, 12), (5, 16), (20, 16), (22, 14), (22, 0)], base, way, 28), pipe(elbow, 14, 18)), BLACK, "scan", "Triangulated in three photos", (.18, .32, .34), 4, [(150, "11")])
    yield Part("brake-vacuum-hose", "Vacuum hose from manifold to servo", "Manguera de vacío de servofreno",
               join(pipe(flow(M.VACUUM_HOSE, 10), M.VACUUM_HOSE_D, 20), put(worm_clamp(M.VACUUM_HOSE_D, 10), M.VACUUM_HOSE[1], np.subtract(M.VACUUM_HOSE[2], M.VACUUM_HOSE[0]), (.5, .8, 0))), RUBBER, "scan",
               "Scan from the valve to under the master cylinder; the last 12 cm to the manifold are hidden", (.10, .22, .30), 3, [(152, "4"), (152, "5")])
    yield Part("brake-master-cylinder", "Brake master cylinder", "Bomba de freno", master_cylinder(), IRON, "scan", "Axis and length from the scan, studs triangulated; bore 20.6 mm, manual p. 335", (.06, .34, .42), 5,
               [(148, "1"), (148, "8")])
    up = unit(M.RESERVOIRS["way"])
    ahead = unit(np.cross((1, 0, 0), up))
    tilt = np.stack([np.cross(up, ahead), up, ahead], 1)
    bowl, lid = reservoir(), cap()
    for where, es, side in (("front", "delantero", 1), ("rear", "trasero", -1)):
        place = at(M.RESERVOIRS[where], tilt)
        yield Part(f"brake-reservoir-{where}", f"Brake fluid reservoir, {where}", f"Depósito de líquido de freno {es}", bowl, "yellowed plastic", "scan", "71 mm across, scan; mark TENSA on its cap",
                   (.06 + .06 * side, .46, .42 + .10 * side), 3, [(148, "2")], "brake-reservoir", "brake-reservoir", place)
        yield Part(f"brake-reservoir-cap-{where}", f"Cap of the brake fluid reservoir, {where}", f"Tapa de depósito de líquido de freno {es}", lid, "yellowed plastic", "scan", "82 mm across, 21 mm high, scan",
                   (.06 + .08 * side, .58, .42 + .12 * side), 1, [(148, "3")], "brake-reservoir-cap", "brake-reservoir-cap", place)

    way = unit((1, -.09, 0))
    adapter = join(hexagon(17, -20, 2, M.REAR_ADAPTER, way), hexagon(14, 3, 20, M.REAR_ADAPTER, way))
    yield Part("brake-pipe-front-circuit", "Brake pipe, master cylinder to valve, front circuit", "Caño de bomba a válvula, circuito delantero", line(M.FRONT_CIRCUIT), STEEL, "scan",
               "Four photos within 1 pixel; 4.76 mm, manual p. 336", (.16, .30, .46), 4, [(153, "2")])
    yield Part("brake-pipe-rear-circuit", "Brake pipe, master cylinder to valve, rear circuit", "Caño de bomba a válvula, circuito trasero", line(M.REAR_CIRCUIT), STEEL, "scan",
               "Four photos within 1 pixel; 4.76 mm, manual p. 336", (.20, .30, .38), 4, [(153, "3")])
    yield Part("brake-pipe-adapter", "Brass adapter at the rear outlet of the master cylinder", "Unión del caño de freno en la bomba", adapter, "brass", "scan", "Triangulated in 161642 and 161649; it is not in the catalogue", (.16, .34, .40), 5)
    yield Part("brake-control-valve", "Brake control valve with rear pressure limiter", "Válvula de control de frenos", valve(), "aluminium", "scan", "25 corners of its casting in three photos, 1 to 3 mm; marked 81BB 2B382 as in the catalogue. The strap that carries it within 5 mm, how that stands on the wing estimated", (.26, .16, .34), 6, [(153, "30")])
    yield Part("brake-pipe-front-left", "Brake pipe to the front left wheel", "Caño de freno delantero izquierdo", join(line(M.PIPE_LEFT_FRONT), hose_bracket(M.FRONT_HOSE_BRACKET, 1)), STEEL, "scan",
               "Five photos from the valve to its hairpin beside the front rail, 5 mm; the way on to the hose is hidden", (.36, .16, .16), 5, [(153, "12"), (152, "17")])
    right = np.asarray(M.FRONT_HOSE_BRACKET, float) * (-1, 1, 1)
    path = flow(M.PIPE_RIGHT_FRONT, 3, 8)
    i = int(np.abs(path[:, 0] - M.PIPE_GROMMET).argmin())
    grommet = turned([(-6, 0), (-6, 8), (-1.2, 8), (-1, 6.5), (1, 6.5), (1.2, 8), (6, 8), (6, 0)], path[i], path[i + 1] - path[i - 1], 24)
    yield Part("brake-pipe-front-right", "Brake pipe to the front right wheel", "Caño de freno delantero derecho", join(line(M.PIPE_RIGHT_FRONT), hose_bracket(right, -1), grommet), STEEL, "scan",
               "Six photos from the valve over the wing and across the front rail, 5 mm; along the bulkhead as the manual describes it on p. 351 to 353", (-.10, .14, .10), 6, [(153, "11"), (152, "16")])
    yield Part("brake-pipe-rear", "Brake pipe along the car to the rear hose, with its union", "Caño de freno a flexible trasero, con unión", rear_line(), STEEL, "scan",
               "Seen from the valve to beside the front rail and along the driver's centre rail in 162602; between and behind hidden, order of the manual's p. 353", (.24, -.22, 0), 5,
               [(153, "31"), (152, "24"), (152, "25")])
    yield Part("brake-hose-rear", "Brake hose, rear", "Flexible de freno trasero", hose(M.REAR_HOSE), RUBBER, "estimated", "Hidden above the axle; its lower end is where the axle's pipe comes over the tube in 162549 and 162614", (.20, -.10, -.20), 3, [(152, "15")])
    yield Part("brake-pipe-axle-left", "Brake pipe on the axle to the left rear wheel", "Caño de freno a rueda trasera izquierda", line(M.AXLE_PIPE_LEFT), STEEL, "scan", "Triangulated in 162544 and 162546 within 5 mm", (.26, -.16, -.34), 4, [(152, "20")])
    clip = bolt((106, 326, -1330), (0, 0, 1), 8, 14)
    yield Part("brake-pipe-axle-cross", "Brake pipe across the axle, left wheel to right wheel", "Caño de freno entre ruedas traseras",
               join(line(M.AXLE_PIPE_RIGHT), strap([(106, 318, -1334), (107, 348, -1337), (107, 372, -1347), (107, 382, -1343)], 16, 2, (1, 0, 0)), clip), STEEL, "scan",
               "Triangulated on both axle tubes; over the differential from one photo", (0, -.06, -.40), 4, [(152, "28"), (152, "26")])

