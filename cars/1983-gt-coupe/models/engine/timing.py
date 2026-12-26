"""The timing drive: sprockets, belt, tensioner and guide discs, in the engine's frame."""
import numpy as np

import kinematics as K
from shapes import SKIN, V as Vec, arc, box, cut, cylinder, group, hull, join, nut, polygon, prism
from sizes import S

T, M, C = S.timing, S.camshaft, S.crankshaft
w = T.sprocket_width / 2
fit = S.engine.push_fit
back = T.belt_thickness - T.tooth_height - T.pitch_offset  # from the pitch line to the back of the belt
tip_width = T.tooth_root - 2 * T.tooth_height * np.tan(np.radians(T.tooth_angle / 2))
SPROCKETS = {"crankshaft": (3, T.crank_teeth), "auxiliary": (0, T.cam_teeth), "camshaft": (1, T.cam_teeth)}  # piece of the path, teeth


def tooth_phase(which):
    """Angle (degrees, from x towards y) of one groove, so that the belt's teeth fall into place."""
    index, teeth = SPROCKETS[which]
    arcs, before, found = [p for p in K.belt_pieces if p[0] == "arc"], 0.0, 0
    for piece in K.belt_pieces:
        if piece[0] == "arc":
            if found == index:
                _, _, r, a, sweep = piece
                first = np.ceil(before / T.pitch) * T.pitch
                return np.degrees(a + np.sign(sweep) * (first - before) / r)
            found += 1
            before += piece[2] * abs(piece[4])
        else:
            before += np.hypot(*(piece[2] - piece[1]))


def aux_turn():
    """How far the auxiliary shaft stands turned for its sprocket, the same as the camshaft's, to meet the belt."""
    step = 360 / T.cam_teeth
    return (tooth_phase("auxiliary") - tooth_phase("camshaft") + step / 2) % step - step / 2


def _toothed(which):
    """Outline of a sprocket about its own axis."""
    _, teeth = SPROCKETS[which]
    rim = K.pitch_radius(teeth) - T.pitch_offset
    room, depth = T.tooth_room, T.tooth_height + T.tooth_depth_room
    a, b = (T.tooth_root / 2 + room) / rim, (tip_width / 2 + room) / (rim - depth)
    points = []
    for k in range(int(teeth)):
        at = np.radians(tooth_phase(which)) + 2 * np.pi * k / teeth
        land = np.pi / teeth
        points += [(rim * np.cos(at + t), rim * np.sin(at + t)) for t in (-land, -a)]
        points += [((rim - depth) * np.cos(at + t), (rim - depth) * np.sin(at + t)) for t in (-b, b)]
        points += [(rim * np.cos(at + a), rim * np.sin(at + a))]
    return points, rim


def large_sprocket():
    """Camshaft and auxiliary shaft share it (catalogue p. 246). Origin on its axis, in the plane of the belt."""
    points, rim = _toothed("camshaft")
    web, inner, pin = T.web_thickness / 2, rim - T.rim_thickness - T.tooth_height, M.pin_over - M.snout / 2
    hollow = [cylinder(inner, a, b).cut(cylinder(T.hub_radius, a - 5, b + 5)) for a, b in ((web, w + SKIN), (-w - SKIN, -web))]
    windows, (out, into) = [], T.window_half_angle
    for turn in (90, 210, 330):
        windows.append(prism(arc((0, 0), inner - T.window_margin, turn - out, turn + out, 9) + arc((0, 0), T.hub_radius + T.window_hub, turn + into, turn - into, 7), -w, w))
    beside, beyond = T.pin_room
    bore = [cylinder(M.snout / 2 + fit, -w - SKIN, w + SKIN), box(-M.pin / 2 - beside, M.pin / 2 + beside, -pin - beyond, 0, -w - SKIN, w + SKIN)]
    mark = cylinder(T.mark / 2, w - T.mark_depth, w + SKIN, 0, inner + T.mark_height)
    return cut(prism(points, -w, w), hollow, windows, bore, mark)


def crank_sprocket():
    points, _ = _toothed("crankshaft")
    key = box(-C.keyway / 2, C.keyway / 2, 0, C.snout_diameter / 2 + C.key_height, -w - SKIN, w + SKIN)
    return cut(prism(points, -w, w), cylinder(C.snout_diameter / 2 + fit, -w - SKIN, w + SKIN), key)


def belt():
    """The belt round its path, teeth inwards. Origin at the engine's, in the plane of the belt."""
    half, outside, inside = T.belt_width / 2, [], []
    for k in range(int(T.belt_teeth)):
        d = k * T.pitch
        for at, depth in ((-T.tooth_root / 2, 0), (-tip_width / 2, T.tooth_height), (tip_width / 2, T.tooth_height), (T.tooth_root / 2, 0)):
            p, out = K.on_belt(d + at)
            inside.append(tuple((p - (T.pitch_offset + depth) * out)[0]))
        for at in (-.25, .25):
            p, out = K.on_belt(d + at * T.pitch)
            outside.append(tuple((p + back * out)[0]))
    import cadquery as cq
    loop = cq.Face.makeFromWires(polygon([(x, y, -half) for x, y in outside]), [polygon([(x, y, -half) for x, y in inside])])
    return cq.Solid.extrudeLinear(loop, Vec(0, 0, 2 * half))


def guide(which):
    """Discs that keep the belt on: behind the camshaft's sprocket, and in front of the crankshaft's."""
    if which == "camshaft":
        (across, deep), t = T.guide_slot, T.guide_thickness
        dish = cylinder(T.guide_radius - T.guide_rim, -T.guide_dish, SKIN).cut(cylinder(T.hub_radius + T.guide_hub, -SKIN, 2))
        return cut(cylinder(T.guide_radius, -t, 0), dish, cylinder(M.snout / 2 + T.guide_room, -10, 10), box(-across / 2, across / 2, -deep, 0, -10, 10))
    across, deep = T.crank_guide_slot
    return cut(cylinder(T.crank_guide_radius, 0, T.crank_guide_thickness), cylinder(C.snout_diameter / 2 + T.guide_room, -10, 10), box(-across / 2, across / 2, 0, deep, -10, 10))


# --- Tensioner ---------------------------------------------------------------------------------------------------
_pivot = np.array([T.tensioner_pivot_x, T.tensioner_pivot_y])
_roller = K.tensioner - _pivot
_slot = np.array([T.tensioner_slot_x, T.tensioner_slot_y]) - _pivot
arm_face = -w - T.plate_gap  # front of the arm, from the plane of the belt


def tensioner_roller():
    ring, race, (seal, wide) = T.tensioner_radius - T.roller_ring, T.race_width / 2, T.roller_seal
    return join(cut(cylinder(T.tensioner_radius, -w, w), cylinder(ring, -w - SKIN, w + SKIN)), cut(cylinder(ring, -wide / 2, wide / 2), cylinder(seal, -9, 9)),
                [cut(cylinder(b, -race, race), cylinder(a, -9, 9)) for a, b in T.roller_races])


def tensioner_plate():
    """The arm that carries the roller. It swings about its upper bolt; the lower one runs in a slot and locks it."""
    z0, z1 = arm_face - T.plate_thickness, arm_face
    bars = [prism(hull(a, r0, b, r1), z0, z1) for (a, b), (r0, r1) in zip((((0, 0), _roller), ((0, 0), _slot), (_slot, _roller)), T.plate_bars)]
    stud = [cylinder(T.roller_stud / 2, z0, T.roller_stud_z[1], *_roller), cylinder(T.roller_stud_head / 2, *T.roller_stud_z, *_roller)]
    side, (wide, long) = np.array([-_slot[1], _slot[0]]) / np.hypot(*_slot), T.slot
    slot = [cylinder(wide / 2, z0 - SKIN, z1 + SKIN, *(_slot + s * long / 2 * side)) for s in (-1, 0, 1)]
    return cut(join(bars, stud), cylinder(T.pivot_hole / 2, z0 - SKIN, z1 + SKIN), slot)


def tensioner_bolts():
    solids = []
    for (x, y), (across, high) in (((0, 0), T.pivot_collar), (_slot, T.slot_washer)):
        seat = arm_face + high
        solids.append(join(cylinder(T.tensioner_bolt / 2, arm_face - T.tensioner_bolt_length, arm_face + 1, x, y), cylinder(across / 2, arm_face, seat, x, y),
                           nut(T.tensioner_bolt_head, seat, seat + T.tensioner_bolt_head_height, x, y)))
    return group(*solids)


def sprocket_bolt():
    """Bolt and washer of the camshaft's and the auxiliary shaft's sprocket."""
    seat = w + T.sprocket_washer_height
    return join(cylinder(T.sprocket_washer / 2, w, seat), nut(T.sprocket_bolt_head, seat, seat + T.sprocket_bolt_head_height),
                cylinder(T.sprocket_bolt / 2 - S.engine.thread_gap, w - T.sprocket_bolt_length, w + 1))
