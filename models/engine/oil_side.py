"""Auxiliary shaft, distributor drive, oil pump, oil pan and filter, in the engine's frame."""
import cadquery as cq
import numpy as np

import kinematics as K
from shapes import SKIN, ball, bevel, box, cone, cut, cylinder, group, hexagon, hull, join, prism, rod, turned
from sizes import S
from top_end import drive_pin

X, P, B, N, T, M = S.auxiliary_shaft, S.oil_pump, S.block, S.oil_pan, S.timing, S.camshaft
aux = np.array([T.aux_x, T.aux_y])

# The distributor and the oil pump share one leaning axis. It touches both the driven gear's place beside the
# auxiliary shaft and the distributor cap seen on the scan.
_reach = X.gear_radius + X.driven_gear_radius
_cap = np.array([X.distributor_x, X.distributor_y]) - aux
lean = np.arctan2(*_cap) - np.arcsin(_reach / np.hypot(*_cap))  # radians from upright, outwards
_up = np.array([np.sin(lean), np.cos(lean)])
_mesh = aux + _reach * np.array([_up[1], -_up[0]])


def drive(t):
    """A point on that axis, t millimetres above the middle of the gears."""
    return (*(_mesh + t * _up), X.gear_z)


pad = (P.pad_y - _mesh[1]) / _up[1]  # the oil pump's face, on the same scale
cap_top = float((np.array([X.distributor_x, X.distributor_y]) - _mesh) @ _up)


def gear(radius, width, twist):
    """A gear with slanted teeth, about the z axis."""
    teeth, depth, (foot, tip, high), points = int(X.gear_teeth), X.tooth_depth, X.tooth_shape, []
    for k in range(teeth):
        for f, r in ((-foot, -depth), (-tip, depth * high), (tip, depth * high), (foot, -depth)):
            a = 2 * np.pi * (k + f) / teeth
            points.append(((radius + r) * np.cos(a), (radius + r) * np.sin(a)))
    wire = cq.Wire.makePolygon([cq.Vector(x, y, -width / 2) for x, y in points], close=True)
    return cq.Solid.extrudeLinearWithRotation(wire, [], cq.Vector(0, 0, -width / 2), cq.Vector(0, 0, width), twist)


_slant = np.arctan(X.gear_radius / X.driven_gear_radius)  # equal numbers of teeth on unequal gears


def auxiliary_shaft():
    """Origin on its own axis, at the engine's middle."""
    (r0, r1), (f0, _) = X.rear_bearing, X.front_bearing
    j, over, play, shaft_front = X.journal / 2, X.journal_overhang, X.endplay / 2, T.plane - T.sprocket_width / 2
    groove = B.front - play, B.front + X.plate_thickness + play  # in which the retaining plate runs
    # Slanted so that the distributor turns clockwise seen from above (manual p. 116), one tooth facing its gear.
    twist = -np.degrees(X.gear_width * np.tan(_slant) / X.gear_radius)
    teeth = gear(X.gear_radius, X.gear_width, twist).rotate(cq.Vector(), cq.Vector(0, 0, 1), -np.degrees(lean) - twist / 2)
    solids = [cylinder(X.neck / 2, X.gear_z - X.gear_width / 2, f0 + 1), bevel(cylinder(j, r0 - over, r1 + over), X.edge), bevel(cylinder(j, f0 - over, groove[0]), X.edge),
              cylinder(X.plate_neck / 2, *groove), cylinder(S.crankshaft.seal_land / 2, groove[1], shaft_front),
              bevel(cylinder(M.snout / 2, shaft_front - 1, T.plane + T.sprocket_width / 2 - X.snout_short), M.edge, ">Z"),
              cylinder(X.eccentric / 2, *X.eccentric_z, X.eccentric_throw, 0), teeth.translate(cq.Vector(0, 0, X.gear_z)), drive_pin()]
    return cut(join(solids), cylinder(T.sprocket_bolt / 2, T.plane - T.sprocket_bolt_hole, 400))


def aux_bearing(which):
    z0, z1 = X.front_bearing if which == "front" else X.rear_bearing
    return cut(cylinder(X.bearing_outer / 2, z0, z1), cylinder(X.bearing_bore / 2, z0 - 1, z1 + 1))


def aux_plate():
    z, (x, y) = B.front, X.plate_bolts
    return cut(prism(X.plate_outline, z, z + X.plate_thickness), cylinder(X.plate_neck / 2 + X.plate_room, z - 1, z + 9), [cylinder(X.plate_bolt / 2, z - 1, z + 9, s * x, y) for s in (-1, 1)])


# --- Along the leaning axis: y is up that axis, the origin is the middle of the gears -----------------------------
def drive_gear():
    """The distributor's gear with its shaft."""
    twist = -np.degrees(X.gear_width * np.tan(np.pi / 2 - _slant) / X.driven_gear_radius)
    g = gear(X.driven_gear_radius, X.gear_width, twist).rotate(cq.Vector(), cq.Vector(0, 0, 1), 180 + 180 / X.gear_teeth - twist / 2)
    g = g.rotate(cq.Vector(), cq.Vector(1, 0, 0), -90)
    (hub, hub_top), (shaft, shaft_top) = X.gear_hub, X.distributor_shaft
    solid = join(g, rod(hub / 2, (0, X.gear_width / 2 - 1, 0), (0, hub_top, 0)), rod(shaft / 2, (0, hub_top - 1, 0), (0, shaft_top, 0)))
    return cut(solid, hexagon(P.hexagon + P.hexagon_room, -30, X.hexagon_socket))


def pump_shaft():
    """The hexagonal shaft between the distributor and the pump."""
    ring = pad + P.collar_height
    return join(hexagon(P.hexagon, pad - P.flange_thickness - P.hexagon_reach, P.hexagon_top), rod(P.collar / 2, (0, ring, 0), (0, ring + P.collar_width, 0)))


rotor_top = pad - P.flange_thickness - P.body_top
rotor_low = rotor_top - P.rotor_height
body_low = rotor_low - P.endplay


def _rotor_outline(outer, gap=0.0, steps=120):
    """Lobes of the inner rotor, and the hollows of the outer one that it rolls in."""
    n, e, r = int(P.inner_lobes), P.eccentricity, P.inner_radius
    t = np.linspace(0, 2 * np.pi, steps, endpoint=False)
    if not outer:
        rho = r + e * np.cos(n * t)
        return np.stack([rho * np.cos(t), rho * np.sin(t)], -1)
    # The outer rotor is whatever the inner one never reaches, plus a running clearance.
    phi = np.linspace(0, 2 * np.pi * n, 1440, endpoint=False)[:, None]
    inner = _rotor_outline(False)
    a = phi - phi * n / (n + 1)  # inner rotor's turn seen from the outer rotor
    x = np.cos(a) * inner[:, 0] - np.sin(a) * inner[:, 1] - e * np.cos(phi * n / (n + 1))
    y = np.sin(a) * inner[:, 0] + np.cos(a) * inner[:, 1] + e * np.sin(phi * n / (n + 1))
    angle, rho = np.arctan2(y, x).ravel(), np.hypot(x, y).ravel()
    bins = ((angle + np.pi) / 2 / np.pi * steps).astype(int) % steps
    far = np.zeros(steps)
    np.maximum.at(far, bins, rho)
    at = (np.arange(steps) + .5) / steps * 2 * np.pi - np.pi
    return np.stack([(far + gap) * np.cos(at), (far + gap) * np.sin(at)], -1)


def _upright(outline, y0, y1):
    """An outline in the plane across the leaning axis, from y0 to y1."""
    return prism(outline, y0, y1).rotate(cq.Vector(), cq.Vector(1, 0, 0), -90)


def inner_rotor():
    solid = join(_upright(_rotor_outline(False), rotor_low, rotor_top), rod(P.shaft / 2, (0, rotor_top - 1, 0), (0, pad - P.shaft_short, 0)))
    return cut(solid, hexagon(P.hexagon + P.hexagon_room, pad - P.hexagon_hole, pad + 1))


def outer_rotor():
    """Origin on its own axis, which lies beside the shaft's."""
    ring = rod(P.outer_rotor / 2 - P.rotor_clearance, (0, rotor_low, 0), (0, rotor_top, 0))
    return ring.cut(_upright(_rotor_outline(True, P.lobe_clearance), rotor_low - 1, rotor_top + 1))


def flange(y0, y1, grow=0.0):
    """The pump's flange, or the room for it in the block."""
    middle, end = (r + grow for r in P.flange_radii)
    return join([prism([(x, -z) for x, z in hull((0, 0), middle, place, end)], y0, y1).rotate(cq.Vector(), cq.Vector(1, 0, 0), -90) for place in P.bolt_places])


def _ears():
    """Places of the bolts of the cover, across the leaning axis."""
    out = P.body / 2 + P.ear_out
    return [(P.eccentricity + out * np.cos(a), out * np.sin(a)) for a in np.radians(P.ear_angles)]


def pump_body():
    r, middle, (beside, above) = P.body / 2, P.eccentricity, P.inlet_place
    x, y = middle + beside, body_low + above
    solids = [rod(r, (middle, body_low, 0), (middle, pad - P.flange_thickness + 1, 0)), flange(pad - P.flange_thickness, pad)]
    solids += [rod(P.ear / 2, (a, body_low, c), (a, body_low + P.ear_height, c)) for a, c in _ears()]
    solids.append(rod(P.inlet / 2, (x, y, -20), (x, y, -r - P.inlet_length)))
    tools = [rod(P.outer_rotor / 2, (middle, body_low - 1, 0), (middle, rotor_top + .02, 0)), rod((P.shaft + P.shaft_clearance) / 2, (0, rotor_top - 1, 0), (0, pad + 1, 0)),
             rod(P.inlet_bore / 2, (x, y, -r - P.inlet_length - 1), (x, y, -r + P.inlet_wall))]
    tools += [rod(P.bolt / 2 + P.bolt_room, (a, pad - P.flange_thickness - 1, c), (a, pad + 1, c)) for a, c in P.bolt_places]
    return cut(join(solids), tools)


def pump_cover():
    middle, r, low = P.eccentricity, P.body / 2, body_low - P.cover_thickness
    plate = [rod(r, (middle, low, 0), (middle, body_low, 0)), *[rod(P.ear / 2, (a, low, c), (a, body_low, c)) for a, c in _ears()]]
    return join(plate, [hexagon(P.cover_bolt_head, low - P.cover_bolt_head_height, low, a, c) for a, c in _ears()])


def pump_bolts():
    """The two that hold the pump to the block."""
    seat = pad - P.flange_thickness
    return group(*[join(rod(P.bolt / 2, (a, seat - 1, c), (a, pad + P.bolt_length, c)), hexagon(P.bolt_head, seat - P.bolt_head_height, seat, a, c)) for a, c in P.bolt_places])


def pump_bolt_holes():
    """Their holes in the block, in the engine's frame, and the room for the flange."""
    tools = [rod(P.bolt / 2 + S.engine.thread_gap, (a, pad - 1, c), (a, pad + P.bolt_length + 2, c)) for a, c in P.bolt_places] + [flange(pad - 60, pad, P.flange_room)]
    return [t.rotate(cq.Vector(), cq.Vector(0, 0, 1), -np.degrees(lean)).translate(cq.Vector(*drive(0))) for t in tools]


def pickup():
    """Tube and strainer, in the engine's frame."""
    path, r = [np.array(p, float) for p in P.pickup_path], P.pickup_tube / 2
    solids = [rod(r, a, b) for a, b in zip(path, path[1:])] + [ball(r + .1, p) for p in path[1:-1]]
    x, y, z = path[-1]
    top, foot, edge = (y + h for h in P.strainer_heights)
    solids += [cone(r + 1, P.strainer / 2, (x, top, z), (x, foot, z)), rod(P.strainer / 2, (x, edge, z), (x, foot, z))]
    end, (across, thick) = path[0] - path[1], P.pickup_flange
    solids.append(rod(across / 2, path[0] - thick * end / np.linalg.norm(end), path[0]))
    return join(solids)


def distributor():
    """Simplified housing and cap, up the leaning axis."""
    shaft, top = X.distributor_shaft
    body = turned(X.distributor_body).cut(rod(shaft / 2 + X.distributor_shaft_room, (0, X.distributor_boss_top - 1, 0), (0, top + 9, 0)))
    low = X.distributor_cap
    cap = turned([(0, low[0][1]), *low, *[(r, cap_top + y) for r, y in X.distributor_cap_top], (0, cap_top)])
    across, out, foot, end = X.distributor_post
    posts = [rod(across / 2, (out * np.cos(a), foot, out * np.sin(a)), (out * np.cos(a), cap_top + end, out * np.sin(a))) for a in np.radians((45, 135, 225, 315))]
    return join(body, cap, posts)


# --- Oil pan and filter ------------------------------------------------------------------------------------------
pan_front = B.front + S.front_cover.depth


def _pan(inset):
    """The pan as a filled shape, its walls moved inwards."""
    i, rail, front, rear = inset, B.rail_y + (SKIN if inset else 0), pan_front - inset, -B.rear + inset
    w, deep, shallow, (z0, z1) = N.half_width - i, N.deep_y + i, N.shallow_y + i, N.step_z
    lean_in, bevel_in, bevel_up = N.side_slope
    side = [(-w, rail), (w, rail), (w - lean_in, shallow + bevel_up), (w - bevel_in, shallow), (-w + bevel_in, shallow), (-w + lean_in, shallow + bevel_up)]
    (x0, _), (x1, y1), (x2, y2) = N.wide_outline
    wide = [(20, rail), (x0 - i, rail), (x1 - i, y1 + i), (x2 - i, y2 + i), (20, y2 + i)]
    (edge_z, edge_y), half = N.deep_edge, w - N.deep_inset
    profile = [(rear, shallow + 30), (z0, shallow + 30), (z0 - i, shallow), (z1 - i, deep), (rear + edge_z, deep), (rear, deep + edge_y)]
    face = cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(-half, y, z) for z, y in profile], close=True))
    return join(prism(side, rear, front), prism(wide, N.wide_rear + i, B.front - i), cq.Solid.extrudeLinear(face, cq.Vector(2 * half, 0, 0)))


def pan_outline():
    """Edge of the flange, seen from above: (x, z)."""
    a, b, rear, (z0, z1) = B.rail_half_width, B.housing_half_width, -B.rear, N.flange_step
    return [(-a, rear), (a, rear), (a, z0), (b, z1), (b, B.front), (a, B.front), (a, pan_front), (-a, pan_front)]


def pan_bolt_places():
    sides = (-B.rail_half_width + N.bolt_inset, B.rail_half_width - N.bolt_inset, B.housing_half_width - N.bolt_inset)
    return [(x, z) for x, (count, first, last) in zip(sides, N.bolt_rows) for z in np.linspace(first, last, count)]


def oil_pan():
    rail, t, rear, (front_lip, rear_lip) = B.rail_y, N.sheet, -B.rear, N.arch_lips
    face = cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(x, rail - t, z) for x, z in pan_outline()], close=True))
    solid = join(cq.Solid.extrudeLinear(face, cq.Vector(0, t, 0)), _pan(0)).cut(_pan(t))
    a, b = N.front_arch, N.rear_arch
    solid = solid.cut(cylinder(a, pan_front - 30, pan_front + 5), cylinder(b, rear - 5, rear + 60))
    ends = [cut(cylinder(a + t, pan_front - front_lip, pan_front), cylinder(a, pan_front - 20, pan_front + 5)), cut(cylinder(b + t, rear, rear + rear_lip), cylinder(b, rear - 5, rear + 50))]
    solid = join(solid, [e.intersect(box(-100, 100, -100, rail - t, -400, 400)) for e in ends])
    (across, length), (up, z), wall = N.drain_plug, N.drain_plug_place, N.half_width - N.deep_inset
    plug = rod(across / 2, (wall + 14 - length, N.deep_y + up, z), (wall + 14, N.deep_y + up, z))
    return join(cut(solid, [rod(N.bolt / 2 + N.bolt_room, (x, rail - 2, z), (x, rail + 1, z)) for x, z in pan_bolt_places()]), plug)


def pan_bolts():
    seat = B.rail_y - N.sheet
    return group(*[join(rod(N.bolt / 2, (x, seat - 1, z), (x, seat + N.bolt_length, z)), hexagon(N.bolt_head, seat - N.bolt_head_height, seat, x, z)) for x, z in pan_bolt_places()])


def oil_filter():
    """Origin where it meets the block, x outwards."""
    (wide, high), (y0, y1), r = B.filter_rib, B.filter_rib_ends, max(x for x, _ in B.filter_profile)
    ribs = [box(-wide / 2, wide / 2, y0, y1, r - 1, r + high).rotate(cq.Vector(), cq.Vector(0, 1, 0), k * 360 / B.filter_ribs) for k in range(int(B.filter_ribs))]
    return join(turned(B.filter_profile), ribs).rotate(cq.Vector(), cq.Vector(0, 0, 1), -90)
