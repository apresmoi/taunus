"""Crankshaft, main bearings, connecting rods, pistons and rings.

The crankshaft stands with cylinder 1 at the top. A rod's origin is its big end, a piston's its pin, a ring's its own
middle, and a main bearing's the crankshaft's axis.
"""
import numpy as np

import kinematics as K
from shapes import (SKIN, arc, bevel, box, cut, cylinder, group, hexagon, hull, join, mirrored, polygon, prism, rod,
                    turned)
from sizes import S

C, B, R, P, G = S.crankshaft, S.main_bearings, S.connecting_rod, S.piston, S.rings
half_main, half_pin = C.main_width / 2, C.rod_journal_width / 2
COUNTERWEIGHTS = {(1, "front"), (2, "rear"), (3, "front"), (4, "rear")}  # catalogue p. 242


def crankshaft():
    solids, holes = [], []
    for bearing in range(1, 6):
        z = K.main_z(bearing)
        solids.append(cylinder(C.main_journal / 2, z - half_main, z + half_main))
    for cylinder_no in K.CYLINDERS:
        z, up = K.cylinder_z(cylinder_no), 1 if K.throw_angle(cylinder_no) == 0 else -1
        solids.append(cylinder(C.rod_journal / 2, z - half_pin, z + half_pin, 0, up * K.throw))
        holes.append(rod(C.oil_hole / 2, (0, up * K.throw, z), (C.rod_journal, up * K.throw, z)))
        for end, z0, z1 in (("front", z + half_pin, K.main_z(cylinder_no) - half_main),
                            ("rear", K.main_z(cylinder_no + 1) + half_main, z - half_pin)):
            web = bevel(prism(hull((0, 0), C.web_radius_main, (0, up * K.throw), C.web_radius_rod), z0, z1), C.web_edge)
            if (cylinder_no, end) in COUNTERWEIGHTS:
                a = C.counterweight_angle / 2
                fan = arc((0, 0), C.counterweight_radius, -up * 90 - a, -up * 90 + a, 28)
                web = join(web, bevel(prism([(0, up * C.counterweight_apex), *fan], z0, z1), C.web_edge))
            solids.append(web)
    front, rear = K.main_z(1), K.main_z(5)
    solids += [
        cylinder(C.seal_land / 2 + C.shoulder, front + half_main - SKIN, front + half_main + C.shoulder),
        cylinder(C.seal_land / 2, front + half_main, front + C.sprocket_seat),
        bevel(cylinder(C.snout_diameter / 2, front + C.sprocket_seat - SKIN, front + C.snout_end), C.snout_edge, ">Z"),
        cylinder(C.slinger_diameter / 2, rear - half_main - C.slinger_width, rear - half_main + SKIN),
        cylinder(C.flange_diameter / 2, rear - C.flange_end, rear - half_main),
    ]
    holes += [box(-C.keyway / 2, C.keyway / 2, C.snout_diameter / 2 - C.key_depth, C.snout_diameter,
                  front + C.sprocket_seat + C.key_start, front + C.snout_end + SKIN),
              cylinder(S.crank_pulley.bolt_core / 2, front + C.snout_end - S.crank_pulley.bolt_hole_depth, front + C.snout_end + SKIN),
              cylinder(C.pilot_bore / 2, rear - C.flange_end - SKIN, rear - C.flange_end + C.pilot_depth)]
    for x, y in arc((0, 0), C.flange_bolt_circle / 2, 0, 300, int(C.flange_bolts)):
        holes.append(cylinder(C.flange_bolt_core / 2, rear - C.flange_end - SKIN, rear - C.flange_end + C.flange_bolt_depth, x, y))
    return cut(join(solids), holes)


shell_inner = C.main_journal / 2 + B.clearance / 2


def main_shell(half, thrust=False):
    """Half of a main bearing. The upper one has an oil groove, the lower one is plain (manual p. 12)."""
    w = B.width / 2
    shell = cylinder(B.housing_bore / 2, -w, w)
    if thrust:
        w = half_main - C.endplay / 2
        inside = B.cap_width / 2 + B.thrust_room
        shell = join(shell, cylinder(B.thrust_flange / 2, inside, w), cylinder(B.thrust_flange / 2, -w, -inside))
        shell = join(shell, cylinder(B.housing_bore / 2, -w, w))
    shell = cut(shell, cylinder(shell_inner, -w - SKIN, w + SKIN))
    if half == "upper":
        groove = B.groove_width / 2
        shell = cut(shell, cut(cylinder(shell_inner + B.groove_depth, -groove, groove), cylinder(shell_inner - 1, -groove - 1, groove + 1)))
    y = (0, 60) if half == "upper" else (-60, 0)
    return shell.intersect(box(-60, 60, *y, -40, 40))


seal_bore = C.flange_diameter / 2 + B.rear_seal_wall
rear_steps = (-half_main - B.slinger_room, -half_main - B.rear_seal_end)  # the oil slinger's room and the seal's, behind the rear bearing


def rear_bore(depth):
    """What the rear bearing's housing has cut out behind the bearing: room for the slinger, then for the seal."""
    return [cylinder(C.slinger_diameter / 2 + B.slinger_gap, rear_steps[0], -half_main + 1),
            cylinder(seal_bore, -depth - SKIN, rear_steps[0] + .5)]


def main_cap(bearing):
    front, back = B.cap_width / 2, B.cap_width / 2
    if bearing == 5:
        front, back = B.cap_width / 2, S.block.rear + K.main_z(5)
    posts = [rod(B.post / 2, (x, 0, 0), (x, -B.cap_depth + B.seat_drop, 0)) for x in (-B.bolt_spacing / 2, B.bolt_spacing / 2)]
    arch = [(B.cap_half_width, 0), (B.cap_half_width, -B.cap_side), *arc((0, 0), B.cap_depth, -B.cap_arc_from, -90, 10)]
    body = prism(mirrored(list(reversed(arch))), -front, front)
    if bearing == 5:
        wide = [(B.cap_half_width, 0), (B.cap_half_width, -B.cap_side), *arc((0, 0), seal_bore + B.rear_cap_wall, -B.rear_cap_arc_from, -90, 12)]
        body = join(body, prism(mirrored(list(reversed(wide))), -back, -front + 2))
    tools = [cylinder(B.housing_bore / 2, -back - SKIN, front + SKIN)]
    tools += [rod(B.bolt / 2 + B.bolt_room, (x, SKIN, 0), (x, -B.cap_depth, 0)) for x in (-B.bolt_spacing / 2, B.bolt_spacing / 2)]
    if bearing == 5:
        tools += rear_bore(back)
    return cut(join(body, posts), tools)


def main_cap_bolts():
    seat = -B.cap_depth + B.seat_drop
    return group(*[join(rod(B.bolt / 2, (x, seat - 1, 0), (x, seat + B.bolt_length, 0)), hexagon(B.bolt_head, seat - B.bolt_head_height, seat, x),
                        rod(B.bolt_flange / 2, (x, seat - B.bolt_flange_height, 0), (x, seat, 0))) for x in (-B.bolt_spacing / 2, B.bolt_spacing / 2)])


def rear_seal():
    z0, z1 = K.main_z(5) + rear_steps[1], K.main_z(5) + rear_steps[0]
    return cut(cylinder(seal_bore, z0, z1), cylinder(C.flange_diameter / 2, z0 - SKIN, z1 + SKIN))


# --- Connecting rods ---------------------------------------------------------------------------------------------
half_rod = (C.rod_journal_width - R.side_clearance) / 2


nut_seat, head_seat = sorted(y for x, y in R.big_end_outline if x == max(x for x, _ in R.big_end_outline))  # the shoulders for the bolts


def _whole_rod():
    s, t = R.shoulder_thickness / 2, R.beam_thickness / 2
    big = join(bevel(prism(mirrored(R.big_end_outline), -s, s), R.edge), bevel(cylinder(R.ring_outer / 2, -half_rod, half_rod), R.ring_edge))
    beam, pocket = prism(mirrored(R.beam_outline), -t, t), mirrored(R.pocket_outline)
    small = bevel(cylinder(R.small_outer / 2, -R.small_width / 2, R.small_width / 2, 0, R.length), R.edge)
    solid = cut(join(beam, big), prism(pocket, R.beam_web / 2, t + SKIN), prism(pocket, -t - SKIN, -R.beam_web / 2))
    holes = [cylinder(R.big_bore / 2, -20, 20), cylinder(R.small_bore / 2, -20, 20, 0, R.length)]
    holes += [rod(R.bolt / 2 + R.bolt_room, (s * R.bolt_spacing / 2, -60, 0), (s * R.bolt_spacing / 2, 60, 0)) for s in (-1, 1)]
    return cut(join(solid, small), holes)


def connecting_rod():
    return _whole_rod().intersect(box(-60, 60, 0, 170, -20, 20))


def rod_cap():
    return _whole_rod().intersect(box(-60, 60, -60, 0, -20, 20))


def rod_bolts():
    solids, w = [], R.bolt_head / 2
    for x in (-R.bolt_spacing / 2, R.bolt_spacing / 2):
        head = box(x - w, x + w, head_seat, head_seat + R.bolt_head_height, -w, w)
        solids.append(join(rod(R.bolt / 2, (x, nut_seat - R.bolt_end, 0), (x, head_seat + 1, 0)), head, hexagon(R.nut, nut_seat - R.nut_height, nut_seat, x)))
    return group(*solids)


def rod_shell(half):
    inner, w = C.rod_journal / 2 + R.bearing_clearance / 2, R.bearing_width / 2
    shell = cut(cylinder(R.big_bore / 2, -w, w), cylinder(inner, -w - SKIN, w + SKIN))
    return shell.intersect(box(-40, 40, *((0, 40) if half == "upper" else (-40, 0)), -20, 20))


# --- Pistons -----------------------------------------------------------------------------------------------------
crown, radius = P.compression_height, P.diameter / 2
ring_groove = G.compression_thickness + P.ring_clearance
oil_groove = G.oil_height + P.ring_clearance
_top = crown - P.top_land
_second = _top - ring_groove - P.second_land
_oil = _second - ring_groove - P.third_land
RING_HEIGHT = {"top": _top - ring_groove / 2, "second": _second - ring_groove / 2, "oil": _oil - oil_groove / 2}


def valve_pocket(kind):
    """The space a valve could reach in the crown. It cuts deepest at the outer edge, which leaves a crescent."""
    head = S.valves.intake_head if kind == "intake" else S.valves.exhaust_head
    side, a, r = K.SIDE[kind], np.radians(S.valves.tilt), head / 2 + P.pocket_margin
    foot, up = K.valve_axis(kind)
    along = np.array([up[1], -up[0]])
    lowest = side * r * along  # the edge that reaches deepest
    drop = K.deck - P.deck_clearance - P.pocket_depth  # engine height of the deepest point
    s = (drop - foot[1] - lowest[1]) / up[1]
    centre = foot + s * up - np.array([0, K.deck - P.deck_clearance - crown])
    z = -side * S.valves.half_spacing
    return rod(r, (*centre, z), (*(centre + 40 * up), z))


def piston():
    land, skirt = radius - P.land_gap, -P.skirt_below_pin
    groove = radius - P.groove_depth
    outside = [(0, crown), (land - P.crown_edge, crown), (land, crown - P.crown_edge)]
    for top, height in ((_top, ring_groove), (_second, ring_groove), (_oil, oil_groove)):
        outside += [(land, top), (groove, top), (groove, top - height), (land, top - height)]
    foot = _oil - oil_groove
    outside += [(radius, foot - P.skirt_start), (radius, skirt + P.skirt_edge[1]), (radius - P.skirt_edge[0], skirt), (0, skirt)]
    under, step = crown - P.crown_thickness, foot - P.belt_end
    inside = [(0, skirt - SKIN), (radius - P.wall, skirt - SKIN), (radius - P.wall, step - P.belt_taper), (radius - P.belt_wall, step),
              (radius - P.belt_wall, under - P.crown_corner), (radius - P.belt_wall - P.crown_corner, under), (0, under)]
    solid, limit = cut(turned(outside), turned(inside)), turned([(0, skirt), (radius - 2, skirt), (radius - 2, step), (groove - .5, step + 2), (groove - .5, under + 1), (0, under + 1)])
    for s in (-1, 1):
        z0, z1 = sorted((s * P.boss_gap / 2, s * radius))
        boss = join(cylinder(P.boss_outer / 2, z0, z1), box(-P.boss_rib / 2, P.boss_rib / 2, 0, under + 1, z0, z1)).intersect(limit)
        solid = join(solid, boss)
    arch = box(-P.arch_half_width, P.arch_half_width, skirt - SKIN, -P.arch_below_pin, -radius - SKIN, radius + SKIN)
    notch = rod(P.notch_radius, (0, crown + P.notch_rise, radius - P.notch_length), (0, crown + P.notch_rise, radius + 3))
    pin = cylinder((S.piston_pin.diameter + P.pin_clearance) / 2, -radius - SKIN, radius + SKIN)
    return cut(solid, arch, notch, pin, valve_pocket("intake"), valve_pocket("exhaust"))


def piston_pin():
    pin = S.piston_pin
    volume = pin.weight / S.engine.steel_density * 1000
    hole = np.sqrt(pin.diameter ** 2 / 4 - volume / np.pi / pin.length)
    half = pin.length / 2
    return cut(bevel(cylinder(pin.diameter / 2, -half, half), pin.edge), cylinder(hole, -half - SKIN, half + SKIN))


def _ring(outer, inner, height, gap, angle):
    """A split ring in the x-z plane; the gap lies at an angle from the front, towards the intake side."""
    h, a = height / 2, np.radians(angle)
    ring = turned([(inner, -h), (outer, -h), (outer, h), (inner, h)])
    along, out = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])
    corners = [out * r + along * s * gap / 2 for r, s in ((inner - 2, -1), (outer + 2, -1), (outer + 2, 1), (inner - 2, 1))]
    return ring, corners, h


def ring(which):
    import cadquery as cq
    bore, sides = S.cylinders.bore / 2, {"top": 1, "second": -1}

    def split(outer, inner, height, gap, angle, y=0.0):
        solid, corners, h = _ring(outer, inner, height, gap, angle)
        face = cq.Face.makeFromWires(polygon([(c[0], -h - SKIN, c[2]) for c in corners]))
        return solid.cut(cq.Solid.extrudeLinear(face, cq.Vector(0, 2 * h + 2 * SKIN, 0))).translate(cq.Vector(0, y, 0))

    if which != "oil":
        return split(bore, bore - G.radial, G.compression_thickness, G.compression_gap, sides[which] * G.compression_gap_angle)
    y = (G.oil_height - G.oil_rail) / 2
    rails = [split(bore, bore - G.oil_rail_radial, G.oil_rail, G.oil_gap, 180 + s * G.oil_gap_angle, s * y) for s in (-1, 1)]
    inner, middle = bore - G.radial, G.oil_height - 2 * G.oil_rail
    spring = split(bore - G.expander_inset, inner, middle - G.expander_room, G.expander_gap, 180)
    w, h, turn = G.expander_slot / 2, middle / 2 - G.expander_edge, 360 / G.expander_slots
    slots = [box(-w, w, -h, h, inner - 3, bore + 3).rotate(cq.Vector(), cq.Vector(0, 1, 0), (k + .5) * turn) for k in range(int(G.expander_slots))]
    return group(*rails, cut(spring, slots))
