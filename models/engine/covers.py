"""What closes the engine: valve cover, timing cover, front cover, and the wheels on both ends of the crankshaft."""
import cadquery as cq
import numpy as np

import kinematics as K
import timing
from shapes import SKIN, arc, bevel, box, cut, cylinder, group, hexagon, hull, join, nut, prism, rod
from sizes import S

C, Q, W, T, H, N, X = S.valve_cover, S.timing_cover, S.flywheel, S.timing, S.head, S.crankshaft, S.auxiliary_cover


# --- Valve cover: heights count from the face of the head ---------------------------------------------------------
def _section(inset):
    """The cover's outline seen from the front, moved inwards by the thickness of the sheet."""
    points = np.array(C.section, float)
    if inset:
        ahead, behind = np.roll(points, -1, 0), np.roll(points, 1, 0)
        ahead[-1], behind[0] = points[-1], points[0]
        way = ahead - behind
        normal = np.stack([way[:, 1], -way[:, 0]], -1) / np.hypot(*way.T)[:, None]
        points = points + inset * normal
        points[[0, -1], 1] = C.section[0][1] - 20
    return [tuple(p) for p in points]


def _ends(inset):
    """What the cover's sloping rear end, its leaning walls and their rounded corners leave of a straight section, moved inwards."""
    i, low, top, foot, lean = inset, H.rail_height - 20, 240, C.section[0][1], np.tan(np.radians(C.wall_lean))
    rear, front, (z, y) = -C.rear + i, C.shoulder - i, C.rear_slope
    slope = np.array([z + C.rear, max(up for _, up in C.section) - y])  # along z and up
    slope /= np.linalg.norm(slope)
    at = np.array([-C.rear, y]) + i * np.array([slope[1], -slope[0]])
    up = lambda z: at[1] + (z - at[0]) * slope[1] / slope[0]
    side = [(rear, low), (rear, up(rear)), (rear + (top - up(rear)) * slope[0] / slope[1], top), (front, top), (front, low)]
    face = cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(-100, y, z) for z, y in side], close=True))
    solid = cq.Solid.extrudeLinear(face, cq.Vector(200, 0, 0))
    (across, along), f = np.array(C.corner) - i, C.front_corner - i
    for s, feet in zip((-1, 1), C.foot):  # a leaning prism for each side
        ahead, behind = np.array(feet) + (foot - low) * lean - i * np.hypot(1, lean)
        plan = [(-150, rear), *(np.array([behind - across, rear + along]) + [across, along] * np.array(arc((0, 0), 1, 270, 360, 8))),
                *arc((ahead - f, front - f), f, 0, 90, 5), (-150, front)]
        floor = cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(s * x, low, z) for x, z in plan], close=True))
        solid = solid.intersect(cq.Solid.extrudeLinear(floor, (cq.Vector(-s * lean, 1, 0) * (top - low))))
    return solid


def valve_cover():
    t, low = C.sheet, H.rail_height + C.gasket
    y, r, foot, lean = S.camshaft.height, H.tower_radius + C.tower_room, H.tower_foot + C.foot_room, H.tower_shoulder
    shoulder, front, rear = C.shoulder, C.front, -C.rear
    full, room = bevel(prism(_section(0), rear, shoulder), C.front_edge, ">Z").intersect(_ends(0)), prism(_section(t), rear + t, shoulder - t).intersect(_ends(t))
    collar = [(foot + t, low), *arc((0, y), r + t, -lean, 180 + lean, 30), (-foot - t, low)]
    opening = [(foot, low - 9), *arc((0, y), r, -lean, 180 + lean, 30), (-foot, low - 9)]
    around = lambda r: [rod(r, (s * C.bolt_x, low - 9, z), (s * C.bolt_x, 230, z)) for s in (-1, 1) for z in C.bolt_z[1:3]]
    full, room = cut(full, around(C.bolt_pocket)), cut(room, around(C.bolt_pocket + t))
    flange = box(-C.flange, C.flange, low, low + t, *C.flange_ends)
    x, z, (outside, inside), top = C.filler_x, C.filler_z, C.neck, C.neck_top
    solid = join(full, prism(collar, shoulder - 7, front), flange, rod(outside / 2, (x, top - 14, z), (x, top, z)))
    solid = cut(solid, prism(opening, shoulder - 8, front + SKIN), room, rod(inside / 2, (x, top - 20, z), (x, top + 5, z)))
    seat = low + t
    bolts = [join(hexagon(C.bolt_head, seat, seat + C.bolt_head_height, s * C.bolt_x, z), rod(C.bolt_washer / 2, (s * C.bolt_x, seat - .5, z), (s * C.bolt_x, seat + C.bolt_washer_height, z)))
             for s in (-1, 1) for z in C.bolt_z]
    return join(solid, bolts)


def cover_gasket():
    w, h, low, t, rear, front = C.gasket_half_width, C.gasket_width, H.rail_height, C.gasket, -H.rear, H.rail_front
    return box(-w, w, low, low + t, rear, front).cut(box(-w + h, w - h, low - 1, low + t + 1, rear + h, front + 1))


def filler_cap():
    x, z, r, (low, top), (wide, high) = C.filler_x, C.filler_z, C.filler_diameter / 2, C.cap_ends, C.cap_grip
    (stub, stub_top), (plug, plug_low) = C.cap_stub, C.cap_plug
    grips = [box(-wide / 2, wide / 2, low + 1, top - 2, r - 2, r + high).rotate(cq.Vector(), cq.Vector(0, 1, 0), k * 360 / C.cap_grips).translate(cq.Vector(x, 0, z)) for k in range(int(C.cap_grips))]
    return join(rod(r, (x, low, z), (x, top, z)), rod(stub / 2, (x, top - 1, z), (x, stub_top, z)), rod(plug / 2, (x, plug_low, z), (x, low + 1, z)), grips)


# --- Timing cover --------------------------------------------------------------------------------------------------
def _loop(offset):
    """Outline of everything the belt runs round, `offset` millimetres outside the belt's back."""
    d = np.linspace(0, K.belt_length, 160, endpoint=False)
    p, out = K.on_belt(d)
    points = p + (timing.back + offset) * out
    x, y = K.tensioner
    away = np.hypot(points[:, 0] - x, points[:, 1] - y) > T.tensioner_radius + 14  # leave the hollow at the roller out
    return [tuple(q) for q in points[away]]


def timing_cover():
    t, m, rear, front = Q.sheet, Q.margin, Q.rear, Q.front
    # On the battery side the cover runs straight past the roller and its bolts, and round the crankshaft's guide disc.
    roller, top, low = T.tensioner_radius + m + Q.roller_room, K.pitch_radius(T.cam_teeth) + timing.back + m, T.crank_guide_radius + Q.roller_room
    wide = lambda i: [hull(K.cam_axis, top - i, K.tensioner, roller - i), hull(K.tensioner, roller - i, (0, 0), low - i)]
    skin = join(prism(_loop(m), rear, front), [prism(h, rear, front) for h in wide(0)])
    room = join(prism(_loop(m - t), rear - SKIN, front - t), [prism(h, rear - SKIN, front - t) for h in wide(t)])
    *pump, r = Q.pump_recess
    skin, room = skin.cut(cylinder(r, rear - 1, front + 1, *pump)), room.cut(cylinder(r + t, rear - 1, front + 1, *pump))
    upper, lower = Q.web_x
    web = [(x, K.cam_axis[1]) for x in upper] + [(x, Q.web_y) for x in reversed(lower)]
    boss = join(cylinder(Q.boss / 2, front - 1, front + Q.boss_height, *K.cam_axis), prism(web, front - 1, front + Q.web_height), cylinder(Q.plug_boss / 2, front - 1, front + Q.boss_height, *Q.plug_place))
    holes = [cylinder(N.snout_diameter / 2 + Q.shaft_room, rear, front + 9), cylinder(Q.boss_inside / 2, rear, front + Q.boss_height - t, *K.cam_axis), cylinder(Q.plug_hole / 2, rear, front + 9, *Q.plug_place)]
    return cut(join(skin, boss).cut(room), holes)


def cover_plug():
    """Rubber plug over the hole that shows the camshaft's timing mark (manual p. 41)."""
    z, at = Q.front + Q.boss_height, Q.plug_place
    (across, thick), (neck, deep), (button, high) = Q.plug, Q.plug_neck, Q.plug_button
    return join(cylinder(across / 2, z, z + thick, *at), cylinder(neck / 2, z - deep, z + 1, *at), cylinder(button / 2, z + thick - 1, z + thick + high, *at))


# --- Front covers with the oil seals --------------------------------------------------------------------------------
L, F = S.oil_seal, S.front_cover


def oil_seal():
    """The seal D4FZ-6700-A, the same on the crankshaft, the camshaft and the auxiliary shaft. Origin on the shaft's axis, at the face of its seat."""
    land, r, z = N.seal_land / 2, L.outer / 2, -L.setback
    return cut(cylinder(r, z - L.width, z), cylinder(land, -20, 1), cut(cylinder(r - L.wall, z - L.recess, 1), cylinder(land + L.lip, -20, 2)))


def front_cover():
    z0, z1, rail, (wide, deep) = S.block.front, S.block.front + F.depth, S.block.rail_y, F.hollow
    ring = cylinder(F.ring / 2, z0, z1).cut(cylinder(wide / 2, z0 - 1, z0 + deep))
    foot = box(-F.foot_half_width, F.foot_half_width, rail, rail + F.foot, z0, z1)
    return cut(join(prism(F.outline, z0, z0 + F.plate), ring, foot), cylinder(N.seal_land / 2 + F.bore_room, z0 - 1, z1 + 1), cylinder(L.outer / 2, z1 - F.seal_depth, z1 + 1))


def aux_cover():
    """Origin on the auxiliary shaft's axis."""
    z0, z1, (wide, deep), (side, low, high) = S.block.front, S.block.front + F.depth, X.hollow, X.hollow_box
    at = lambda circle: [(circle / 2 * np.cos(a), circle / 2 * np.sin(a)) for a in np.radians(X.ear_angles)]
    body = join(cylinder(X.outer / 2, z0, z1), [cylinder(X.ear / 2, z0, z0 + F.plate, *p) for p in at(X.ear_circle)])
    pocket = join(cylinder(wide / 2, z0 - 1, z0 + deep), box(-side, side, low, high, z0 - 1, z0 + deep))
    return cut(body, pocket, cylinder(N.seal_land / 2 + X.bore_room, z0 - 1, z1 + 1), cylinder(L.outer / 2, z1 - F.seal_depth, z1 + 1),
               [cylinder(X.bolt / 2, z0 - 1, z0 + 9, *p) for p in at(X.bolt_circle)])


# --- Crankshaft pulley -----------------------------------------------------------------------------------------------
P = S.crank_pulley
pulley_rear = T.plane + T.sprocket_width / 2 + T.crank_guide_thickness
pulley_seat = K.main_z(1) + N.snout_end + P.seat_beyond  # of the washer


def crank_pulley():
    """Origin on the crankshaft's axis. The hub reaches back to the belt's guide disc."""
    z0, z1, r, hub = P.rear, P.rear + P.width, P.diameter / 2, P.hub / 2
    wheel = bevel(cylinder(r, z0, z1), P.edge).cut(cylinder(r - P.rim, z0 - 1, z1 + 1))
    for low, high in P.grooves:
        z, w = (low + high) / 2, (high - low) / 2
        face = cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(*p) for p in ((r + 1, 0, z - w), (r + 1, 0, z + w), (r - P.groove_depth, 0, z + w * P.groove_bottom), (r - P.groove_depth, 0, z - w * P.groove_bottom))], close=True))
        wheel = wheel.cut(cq.Solid.revolve(face, 360, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1)))
    key = box(-N.keyway / 2, N.keyway / 2, 0, N.snout_diameter / 2 + N.key_height, pulley_rear - 1, pulley_seat + 1)
    solid = join(wheel, cylinder(r - P.rim + 1, z0, z0 + P.web), cylinder(hub, pulley_rear, P.hub_front))
    return cut(solid, cylinder(N.snout_diameter / 2 + S.engine.push_fit, pulley_rear - 1, P.hub_front + 1), key, cylinder(P.hub_hollow / 2, pulley_seat, P.hub_front + 1))


def pulley_bolt():
    seat = pulley_seat + P.washer_height
    return join(cylinder(P.washer / 2, pulley_seat, seat), cylinder(P.bolt_core / 2 - S.engine.thread_gap, pulley_seat - P.bolt_length, pulley_seat + 1), nut(P.bolt_head, seat, seat + P.bolt_head_height))


# --- Flywheel --------------------------------------------------------------------------------------------------------
wheel_front = K.main_z(5) - N.flange_end
ring_root = W.ring_module * (W.ring_teeth / 2 - W.tooth_foot)
ring_seat = ring_root - W.ring_rim
ring_front = wheel_front - W.ring_setback
bolt_circle = arc((0, 0), N.flange_bolt_circle / 2, 0, 300, int(N.flange_bolts))


def flywheel():
    z1, z0 = wheel_front, wheel_front - W.thickness
    solid = join(cylinder(ring_seat, z0, ring_front), cylinder(ring_seat - W.front_step, ring_front - 1, z1), cylinder(ring_seat + W.ring_shoulder, z0, ring_front - W.ring_width))
    solid = solid.cut(cylinder(W.rim_inner / 2, z1 - W.front_hollow, z1 + 1).cut(cylinder(W.hub / 2, z1 - 20, z1 + 2)), *(cylinder(hollow / 2, z0 - 1, z0 + deep) for hollow, deep in W.rear_hollow))
    clutch = [(W.clutch_bolt_circle / 2 * np.cos(a), W.clutch_bolt_circle / 2 * np.sin(a)) for a in 2 * np.pi * np.arange(W.clutch_bolts) / W.clutch_bolts]
    return cut(solid, cylinder(W.centre_hole / 2, z0 - 1, z1 + 1), [cylinder(N.flange_bolt / 2 + W.bolt_room, z0 - 1, z1 + 1, x, y) for x, y in bolt_circle],
               [cylinder(W.clutch_bolt / 2, z0 - 1, z0 + W.clutch_bolt_depth, x, y) for x, y in clutch])


def ring_gear():
    n, m, (foot, tip), points = int(W.ring_teeth), W.ring_module, W.tooth_shape, []
    for k in range(n):
        for f, d in ((-foot, -W.tooth_foot), (-tip, W.tooth_tip), (tip, W.tooth_tip), (foot, -W.tooth_foot)):
            a = 2 * np.pi * (k + f) / n
            points.append((m * (n / 2 + d) * np.cos(a), m * (n / 2 + d) * np.sin(a)))
    return prism(points, ring_front - W.ring_width, ring_front).cut(cylinder(ring_seat, ring_front - 20, ring_front + 1))


def flywheel_bolts():
    seat = wheel_front - W.thickness + W.rear_hollow[0][1]
    return group(*[join(cylinder(N.flange_bolt_core / 2 - S.engine.thread_gap, seat - 1, wheel_front + W.bolt_reach, x, y), nut(W.bolt_head, seat - W.bolt_head_height, seat, x, y)) for x, y in bolt_circle])


def pilot_bearing():
    z = wheel_front + N.pilot_bearing_depth
    return cut(cylinder(N.pilot_bore / 2, z, z + N.pilot_bearing_width), cylinder(N.pilot_bearing_bore / 2, z - 1, z + N.pilot_bearing_width + 1))
