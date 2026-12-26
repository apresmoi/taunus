"""From the headers' flange to the tail pipe. The tip itself belongs to the body group."""
import numpy as np

import measurements as M
from part import Part
from shapes import band, bends, bolt, box, flow, frame, hull, join, loft, oval, pipe, put, slab, strap, turned, unit

STEEL, RUST, BLACK, ZINC, RUBBER = "painted steel", "rusty steel", "blackened steel", "zinc plated steel", "rubber"


def can(front, rear, half, roll=0.0, power=2.6, rim=2.6, dish=14.0, sides=56):
    """A silencer: a rolled skin with a raised rim and a dished cap at either end."""
    front, rear = np.asarray(front, float), np.asarray(rear, float)
    length = np.linalg.norm(front - rear)
    axes = frame(front - rear)
    c, s = np.cos(np.radians(roll)), np.sin(np.radians(roll))
    side, up = axes[:, 0] * c - axes[:, 1] * s, axes[:, 0] * s + axes[:, 1] * c
    half_end = [(dish, -3.5), (1.5, -2.5), (0, -1), (0, rim), (9, rim), (11.5, 0)]
    line = half_end + [(length - z, g) for z, g in half_end[::-1]]
    rings = []
    for z, grow in line:
        p = oval(half[0] + grow, half[1] + grow, power, sides)
        rings.append(rear + axes[:, 2] * z + p[:, :1] * side + p[:, 1:] * up)
    return loft(rings)


def parts():
    flange = M.HEADER_FLANGE
    way, across = unit(flange["way"]), np.asarray(flange["across"], float)
    across = unit(across - way * (across @ way))
    start = np.asarray(flange["at"], float)
    plate = hull([(0, 0, 38), (0, flange["half"], 13), (0, -flange["half"], 13)])
    holes = [(0, flange["half"], 5.5), (0, -flange["half"], 5.5)]
    yield Part("exhaust-front-flange", "Exhaust flange behind the headers, with gasket and bolts", "Brida del múltiple tubular con junta y bulones",
               join(slab(plate * .97, 0, 1.6, start, way, across, holes), slab(plate, 1.6, 11.6, start, way, across, holes + [(0, 0, M.PIPE / 2 - 2)], 1.0),
                    *[bolt(start + across * s * flange["half"] + way * 11.6, -way, 10, 34, 31, across) for s in (1, -1)]),
               BLACK, "scan", "Bolt holes and tilt as the headers' flange; this joint is not on the original car", (-.05, -.42, .10), 4)
    path = M.FRONT_PIPE[:]
    path[0] = tuple(start + way * 9)
    yield Part("exhaust-front-pipe", "Front exhaust pipe", "Caño de escape delantero", pipe(bends(path, M.FRONT_PIPE_BENDS), M.PIPE), BLACK, "scan",
               "Outlines in eight photos: 2 in outside, good to 10 mm where it crosses under the gearbox", (-.05, -.42, .02), 5, [(172, "1")])

    clamp = M.ELBOW_CLAMP
    axes = frame(clamp["way"], (-1, -.25, 0))
    r = M.PIPE / 2
    ears = join(*[put(box((-8, 8), (r, r + 26), (s - 1.5, s + 1.5)), (0, 0, 0), (1, 0, 0), (0, 1, 0)) for s in (-3.2, 3.2)])
    ring = join(band(r, r + 2.2, -9, 9), ears, bolt((-4.8 - 2, r + 17, 0), (1, 0, 0), 8, 22, 16))
    ring.vertices = ring.vertices @ axes.T + np.asarray(clamp["at"], float)
    yield Part("exhaust-front-bracket", "Exhaust bracket on the gearbox with its band clamp", "Soporte y abrazadera de caño de escape delantero",
               join(ring, strap(bends(M.ELBOW_BRACKET, 12), 30, 3.2, (.25, 0, .97))), ZINC, "drawing", "Clamp and lower end seen beside the elbow in 162556 and 161903; its way to the gearbox estimated", (-.18, -.32, .08), 3,
               [(172, "8"), (172, "4"), (172, "5")])

    s, middle = M.FRONT_SILENCER, bends(M.MIDDLE_PIPE, M.MIDDLE_PIPE_BENDS)
    on_middle = lambda z: np.array([*(np.interp(-z, -middle[:, 2], middle[:, k]) for k in (0, 1)), z])
    across, long = M.MIDDLE_STUB
    stub = pipe([on_middle(z) for z in (-88, -100, -115, -130, -145, -100 - long)], across, 28, 2.2, open_ends=(False, True))
    yield Part("exhaust-front-silencer", "Front silencer", "Silenciador delantero", join(can(s["front"], s["rear"], s["half"], s["roll"], s["power"]), stub), BLACK, "scan",
               "Both ends fitted in five photos, 163 x 117 mm over its rims and 345 mm long; shorter than the one in the catalogue, so not the original", (.02, -.40, -.08), 7, [(172, "11")])
    h = M.MIDDLE_HANGER
    c, hook = np.asarray(h["rubber"], float), np.asarray(h["hook"], float)
    ring = on_middle(c[2])                                               # the clamp round the pipe beside it
    y = h["floor"] - 1.5
    yield Part("exhaust-middle-hanger", "Exhaust hanger behind the front silencer: bracket, rubber and clamp", "Soporte, taco de goma y abrazadera de caño de escape",
               join(rubber(c, (1, 0, 0)), strap([c + (4, 1, 0), c + (22, 1, 0), (c[0] + 32, y, c[2]), (c[0] + 88, y, c[2])], 28, 3, (0, 0, 1)), *[bolt((c[0] + x, y - 1.5, c[2]), (0, 1, 0), 8, 12) for x in (48, 74)],
                    band(M.PIPE / 2 + .2, M.PIPE / 2 + 3, -8, 8, ring, (0, 0, 1)), pipe(flow([ring + (M.PIPE / 2 + 1, -3, 0), (hook + ring) / 2 + (12, -10, 6), hook + (0, 2, 0), c + (-12, -6, 6), c + (0, -5, 0)], 12), 7, 12)), RUBBER, "scan",
               "Rubber and hook in four photos, 3 mm: a block beside the middle pipe, 54 cm behind the front silencer; its bracket on the floor from the drawing", (.14, -.30, -.10), 6, [(172, "15"), (172, "18"), (172, "19"), (172, "20")])

    yield Part("exhaust-middle-pipe", "Middle exhaust pipe", "Caño de escape intermedio",
               join(pipe(middle, M.PIPE), turned([(-8, M.PIPE / 2 - 2), (-6, M.PIPE / 2 + 1.4), (6, M.PIPE / 2 + 1.4), (8, M.PIPE / 2 - 2)], on_middle(M.BRAZED_RING), (0, 0, 1))),
               STEEL, "scan", "Outlines in six photos, half of the points within 2 mm: 2 in outside. The copper coloured ring is a brazed joint", (0, -.40, -.20), 5, [(172, "11"), (172, "10")])

    j = M.JOINT
    way, off = unit(j["way"]), np.asarray(j["bolt"], float)
    off = unit(off - way * (off @ way))
    plate = hull([(0, 0, 33), (0, j["half"], 15), (0, -j["half"], 15)])
    holes = [(0, j["half"], 5), (0, -j["half"], 5)]
    yield Part("exhaust-joint", "Exhaust joint ahead of the rear axle: two flanges, gasket and bolts", "Brida de unión de escape con junta y bulones",
               join(slab(plate, -10, -1, j["at"], way, off, holes, 1.0), slab(plate * .96, -1, 1, j["at"], way, off, holes), slab(plate, 1, 10, j["at"], way, off, holes, 1.0),
                    *[bolt(np.asarray(j["at"], float) + off * k * j["half"] - way * 10, way, 9.5, 38, 28, off) for k in (1, -1)]),
               RUST, "scan", "Seen in 162549, 162552 and 162614 with one of its bolts; not on the original car", (.03, -.36, -.30), 4)
    yield Part("exhaust-rear-pipe", "Exhaust pipe over the rear axle", "Caño de escape sobre puente trasero", pipe(bends(M.REAR_PIPE, M.REAR_PIPE_BENDS), M.PIPE), STEEL, "scan",
               "Outlines in seven photos within 5 mm; its highest part above the axle is hidden, 20 mm", (.02, -.34, -.42), 3, [(172, "12")])
    s = M.REAR_SILENCER
    r = s["across"] / 2
    yield Part("exhaust-rear-silencer", "Rear silencer", "Silenciador trasero",
               join(can(s["front"], s["rear"], (r, r), power=2.0, rim=1.6, dish=8, sides=48), pipe(bends(M.TAIL_PIPE, 30), M.PIPE)), RUST, "scan",
               "122 mm across, fitted in four photos and right in two more; round, not oval, so not the original. The short pipe to the tip in four photos, 5 mm", (.05, -.32, -.55), 2, [(172, "12")])
    h = M.REAR_HANGER
    c, hook = np.asarray(h["rubber"], float), np.asarray(h["hook"], float)
    y = h["floor"] - 1.5
    yield Part("exhaust-rear-hanger", "Rear silencer hanger with rubber", "Soporte y taco de goma de silenciador trasero",
               join(rubber(c, (0, 0, 1)), strap([c + (0, 1, -4), c + (0, 1, 22), (c[0], y, c[2] + 34), (c[0], y, c[2] + 86)], 28, 3, (1, 0, 0)), *[bolt((c[0], y - 1.5, c[2] + z), (0, 1, 0), 8, 12) for z in (48, 72)],
                    pipe(flow([hook, hook + (0, 14, -9), c + (0, -6, -38), c + (0, -5, -18), c + (0, -5, 0)], 12), 8, 12)), RUBBER, "drawing", "Hidden in every photo; form from the catalogue, view C, place between silencer and rear rail estimated", (.05, -.20, -.60), 1,
               [(172, "18"), (172, "21"), (172, "14")])


def rubber(at, way):
    """The rubber cylinder of a hanger, with the slot that takes bracket and hook."""
    across, long = M.HANGER_RUBBER
    return join(band(across / 2 - 9, across / 2, -long / 2, long / 2, at, way), put(box((-across / 2 + 8, across / 2 - 8), (-2.5, 2.5), (-long / 2, long / 2)), at, way))
