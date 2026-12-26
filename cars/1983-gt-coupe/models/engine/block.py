"""Cylinder block, in the engine's frame."""
import cadquery as cq
import numpy as np

import bottom_end
import kinematics as K
import oil_side
import top_end
from shapes import SKIN, arc, box, cut, cylinder, join, mirrored, prism, rod
from sizes import S

B, X, M, H = S.block, S.auxiliary_shaft, S.main_bearings, S.head
aux = np.array([S.timing.aux_x, S.timing.aux_y])
gap = S.engine.thread_gap


def jacket(grow=0.0):
    """The room for water round the cylinders, closed at the top by the deck. With `grow`, the iron round it."""
    r = S.cylinders.bore / 2 + B.liner_wall
    y0, y1 = B.jacket_bottom - grow, K.deck - B.deck_thickness + grow
    outer = join([rod(r + B.jacket_width + grow, (0, y0, K.cylinder_z(c)), (0, y1, K.cylinder_z(c))) for c in K.CYLINDERS])
    return outer.cut(*[rod(r, (0, y0 - 1, K.cylinder_z(c)), (0, y1 + 1, K.cylinder_z(c))) for c in K.CYLINDERS]) if not grow else outer


def cylinder_block():
    front, rear, deck, rail, rail_top = B.front, -B.rear, K.deck, B.rail_y, B.rail_y + B.rail_thickness
    r = S.cylinders.bore / 2 + B.liner_wall + B.jacket_width + B.wall  # outside of the water jacket
    wide, under, inner = B.deck_half_width, deck - B.deck_thickness, 60  # `inner` lies within the wall of the crankcase
    (core, core_low), (side, side_top) = B.core, B.housing_side
    solids = [
        jacket(B.wall),
        box(-core, core, core_low, under, rear, front),
        prism([(-r, under - B.deck_shoulder), (r, under - B.deck_shoulder), (wide, under), (wide, deck), (-wide, deck), (-wide, under)], rear, front),
        prism(mirrored(B.crankcase_outline), rear, front),
        box(-B.rail_half_width, B.rail_half_width, rail, rail_top, rear, front),
        prism(mirrored(B.bell_outline), rear, rear + B.bell_thickness),
        # housing of the auxiliary shaft and the oil pump's drive
        prism([*B.housing_top, *arc(aux, B.housing_radius, *B.housing_arc, 9), (side, side_top), (side, rail), (inner, rail)], B.housing_rear, front),
        box(inner, B.housing_half_width, rail, rail_top, B.housing_rail_rear, front),
        rod(X.distributor_boss / 2, oil_side.drive(-45), oil_side.drive(X.distributor_boss_top)),
        rod(B.filter_boss / 2, (inner, B.filter_y, B.filter_z), (B.filter_face, B.filter_y, B.filter_z)),
    ]
    solids += [rod(B.mount_boss / 2, (x * inner, y, z), (x * B.mount_face, y, z)) for x, y, z in B.mount_bosses]
    solids += [rod(B.core_plug_boss / 2, (-inner + 15, B.core_plug_y, z), (-B.core_plug_face, B.core_plug_y, z)) for z in B.core_plug_z]
    # seat of the fuel pump on the housing, and the socket of the oil separator, which leans with the distributor
    pump_y, pump_z = B.fuel_pump_at
    solids.append(box(side - 12, B.fuel_pump_face, pump_y - 22, pump_y + 34, pump_z - 30, pump_z + 30))
    up = np.array(oil_side.drive(1)) - oil_side.drive(0)
    socket = lambda d: tuple(np.array(B.separator_at) + up * d)
    sx, sy, sz = B.separator_at
    solids += [rod(B.separator_boss / 2, socket(-34), socket(0)),
               prism([(inner, 62), (92, 62), (sx - 2, sy - 32), (sx - 6, sy - 6), (inner, 108)], sz - 14, sz + 14)]
    solid = join(solids)

    tools, inside = [jacket()], B.crankcase_radius
    liners = [rod(S.cylinders.bore / 2 + B.liner_wall, (0, 80, K.cylinder_z(c)), (0, deck, K.cylinder_z(c))) for c in K.CYLINDERS]
    for c in K.CYLINDERS:
        z = K.cylinder_z(c)
        half = (S.cylinders.spacing - B.bulkhead) / 2
        bay = join(cylinder(inside, z - half, z + half), box(-inside, inside, rail - SKIN, 1, z - half, z + half))
        tools.append(bay.cut(rod(S.cylinders.bore / 2 + B.liner_wall, (0, B.liner_bottom, z), (0, 100, z))))
        tools.append(rod(S.cylinders.bore / 2, (0, 60, z), (0, deck + SKIN, z)))
    # main bearings and the seats of their caps
    tools.append(cylinder(M.housing_bore / 2, rear - SKIN, front + SKIN))
    for bearing in range(1, 6):
        z, w = K.main_z(bearing), M.cap_half_width + M.cap_room
        z0 = rear - SKIN if bearing == 5 else z - B.bulkhead / 2 - SKIN
        tools.append(box(-w, w, rail - SKIN, 0, z0, z + B.bulkhead / 2 + SKIN))
        tools += [rod(M.bolt / 2 + gap, (x, -SKIN, z), (x, M.bolt_hole, z)) for x in (-M.bolt_spacing / 2, M.bolt_spacing / 2)]
    tools.append(box(-B.front_opening / 2, B.front_opening / 2, rail - SKIN, 0, K.main_z(1), front + SKIN))
    tools += [t.translate(cq.Vector(0, 0, K.main_z(5))) for t in bottom_end.rear_bore(B.rear + K.main_z(5))]
    tools += [cylinder(M.thrust_flange / 2 + M.thrust_seat_room, *sorted((s * M.cap_width / 2, s * (B.bulkhead / 2 + 3)))) for s in (-1, 1)]
    # auxiliary shaft: two bearings, room between and behind them, and the way down to the oil pump
    (r0, r1), (f0, _) = X.rear_bearing, X.front_bearing
    tools += [cylinder(X.bearing_outer / 2, X.bore_rear, front + SKIN, *aux), cylinder(X.room / 2, r1, f0, *aux), cylinder(X.room / 2, B.housing_rear + B.housing_rear_wall, r0, *aux),
              rod(X.distributor_bore / 2, oil_side.drive(-4), oil_side.drive(X.distributor_boss_top + SKIN)),
              rod(X.pump_shaft_bore / 2, oil_side.drive(oil_side.pad + SKIN), oil_side.drive(0))]
    (x0, x1), (y0, y1), (z0, z1) = B.housing_hollow
    tools.append(join(rod(S.oil_pump.body / 2 + S.oil_pump.room, oil_side.drive(oil_side.pad), oil_side.drive(oil_side.pad - 70)), box(x0, x1, y0 - SKIN, y1, z0, z1)))
    tools += oil_side.pump_bolt_holes()
    # deck: head bolts, water holes, core plugs, water pump
    for x in (-H.bolt_half_spacing, H.bolt_half_spacing):
        tools += [rod(H.bolt / 2 + gap, (x, deck - B.head_bolt_hole, z), (x, deck + SKIN, z)) for z in top_end.BOLT_Z]
    tools += [rod(B.water_hole / 2, (x, under - 2, z), (x, deck + SKIN, z)) for x, z in top_end.water_holes()]
    tools += [rod(B.core_plug_side / 2, (-B.core_plug_face - SKIN, B.core_plug_y, z), (-38, B.core_plug_y, z)).cut(*liners) for z in B.core_plug_z]  # as far as the water
    tools += [cylinder(B.core_plug_rear / 2, rear - SKIN, rear + 46, 0, B.core_plug_rear_y),
              cylinder(B.water_pump_bore / 2, front - B.water_pump_depth, front + SKIN, B.water_pump_x, B.water_pump_y)]
    tools += [cylinder(B.bell_bolt / 2, rear - SKIN, rear + 30, s * x, y) for x, y in B.bell_bolts for s in (-1, 1)]
    tools += [rod(S.oil_pan.bolt / 2 + gap, (x, rail - SKIN, z), (x, rail_top + 6, z)) for x, z in oil_side.pan_bolt_places()]
    tools += [box(aux[0], B.fuel_pump_face + SKIN, pump_y - 18, pump_y + 3, pump_z - 10, pump_z + 4), rod(B.separator_bore / 2, socket(-18), socket(SKIN))]
    tools.append(rod(B.filter_hole / 2, (B.filter_face - B.filter_hole_depth, B.filter_y, B.filter_z), (B.filter_face + SKIN, B.filter_y, B.filter_z)))
    return cut(solid, tools)


def core_plug(which):
    """A pressed cup. Origin in the middle of its outer face, open side towards +z."""
    d, t = B.core_plug_side if which == "side" else B.core_plug_rear, B.core_plug_sheet
    return cut(cylinder(d / 2, 0, B.core_plug_depth), cylinder(d / 2 - t, t, B.core_plug_depth + 1))
