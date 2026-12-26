"""Tubular exhaust headers with their port flanges, gasket and bolts."""
import numpy as np

import measurements as M
from part import Part
from shapes import cone, cut, group, hull, join, prism, put, rod, socket_bolt, tube

F = M.PORT_FLANGE
face = -M.HEAD_HALF - F["gasket"]                       # x of the flanges' inner face
port = lambda i: (face, M.PORT_Y, M.PORT_Z[i])
OUT, ALONG = (-1, 0, 0), (0, 0, 1)                      # local z away from the head, local x forward, local y up


def headers():
    parts = []
    entry, neck, end = (np.array(p, float) for p in M.COLLECTOR)
    for i, path in M.HEADERS.items():
        start = M.to_car([(face - q, M.PORT_Y, M.PORT_Z[i - 1]) for q in (4, 9, 15)])
        last = np.array(path[-1], float) + (neck - entry) * .5
        parts.append(tube([*start, *path, last], M.HEADER_TUBE, sides=20, bend=7))
    wide, narrow = M.COLLECTOR_R
    C = M.COLLECTOR_FLANGE
    axis = (end - neck) / np.linalg.norm(end - neck)
    plate = prism(hull([(0, 0, C["r"]), (C["reach"], 0, C["lobe_r"]), (-C["reach"], 0, C["lobe_r"])]), 0, C["thick"])
    plate = cut(plate, rod(narrow - 2, (0, 0, -1), (0, 0, 20)), *[rod(C["hole"] / 2, (s * C["reach"], 0, -1), (s * C["reach"], 0, 20)) for s in (-1, 1)])
    parts += [cone(wide, narrow, entry, neck), cut(rod(narrow, neck, end), rod(narrow - 2, end - 6 * axis, end + axis)),
              put(plate, end - C["thick"] * axis, axis, C["lobe"])]
    return parts


def port_flange():
    plate = prism(hull([(0, 0, F["r"]), *[(x, y, F["bolt_r"]) for x, y in F["bolts"]]]), 0, F["thick"])
    return cut(plate, rod(M.HEADER_TUBE - .5, (0, 0, -1), (0, 0, 20)), *[rod(5.5, (x, y, -1), (x, y, 20)) for x, y in F["bolts"]])


def gasket():
    t = F["gasket"]
    ears = [prism(hull([(z, M.PORT_Y, F["r"] + 2), *[(z + x, M.PORT_Y + y, F["bolt_r"] + 1.5) for x, y in F["bolts"]]]), 0, t) for z in M.PORT_Z]
    strip = prism([(M.PORT_Z[3], M.PORT_Y - 22), (M.PORT_Z[0], M.PORT_Y - 22), (M.PORT_Z[0], M.PORT_Y - 4), (M.PORT_Z[3], M.PORT_Y - 4)], 0, t)
    holes = [rod(17.5, (z, M.PORT_Y, -1), (z, M.PORT_Y, 5)) for z in M.PORT_Z] + [rod(5.6, (z + x, M.PORT_Y + y, -1), (z + x, M.PORT_Y + y, 5)) for z in M.PORT_Z for x, y in F["bolts"]]
    return put(cut(join(strip, ears), *holes), (-M.HEAD_HALF - .05, 0, 0), OUT, ALONG)


def bolts():
    return group([put(socket_bolt(M.PORT_BOLT, 32), (face - F["thick"], M.PORT_Y + y, z + x), OUT, ALONG) for z in M.PORT_Z for x, y in F["bolts"]])


PARTS = [
    Part("exhaust-headers", "Exhaust headers, four into one", "Múltiple de escape tubular 4 en 1", headers, "painted steel tube", "scan",
         "centre lines of all four tubes measured in five photos, 1 to 2 mm off; their lower ends and the collector good to 15 mm", (-420, 60, 0), 6, [(247, "48")], "car"),
    *[Part(f"exhaust-port-flange-{i + 1}", f"Exhaust port flange, cylinder {i + 1}", f"Brida de escape, cilindro {i + 1}", port_flange, "steel", "scan",
           "bolts measured in up to ten photos, 1 mm off; outline from the photos", (-330, 60, 0), 5, [(247, "48")], place=(port(i), OUT, ALONG), id="exhaust-port-flange") for i in range(4)],
    Part("exhaust-gasket", "Exhaust gasket", "Junta de múltiple de escape", gasket, "gasket", "scan", "outline from the flanges, thickness estimated", (-230, 60, 0), 7, [(247, "47")]),
    Part("exhaust-flange-bolts", "Exhaust flange bolts, M10", "Tornillos de brida de escape M10", bolts, "steel", "scan", "places measured in the photos; M10 from catalogue p. 250, 16 mm socket heads", (-520, 60, 0), 4, [(247, "53")]),
]
