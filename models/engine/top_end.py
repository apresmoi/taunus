"""Cylinder head, valves, springs, lash adjusters, followers and camshaft.

Heights count from the face of the head. Valves, springs and retainers stand along their own y axis, which starts
where the valve's axis meets the face of the head; a follower's origin is the ball it rocks on, a spark plug's the end
of its hole in the chamber.
"""
from functools import lru_cache

import cadquery as cq
import numpy as np

import kinematics as K
from shapes import (SKIN, arc, ball, bevel, box, cone, cut, cylinder, group, hexagon, join, mirrored, polygon, prism,
                    rod, turned)
from sizes import S

H, V, A, F, M, W, T = S.head, S.valves, S.lash_adjuster, S.follower, S.camshaft, S.valve_spring, S.timing
BOLT_Z = [K.main_z(b) for b in range(1, 6)]
spring_seat = H.guide_top - H.guide_step - H.spring_seat_step
spring_top = spring_seat + W.installed
retainer_top = spring_top + max(y for _, y in W.retainer_profile)
cam_front = T.plane - T.sprocket_width / 2 - T.guide_thickness  # where the guide disc sits
reach = S.spark_plug.reach
gap = S.engine.thread_gap


def valve_line(kind, s):
    """A point on a valve's axis, s millimetres from the face of the head."""
    foot, up = K.valve_axis(kind)
    return foot - [0, K.head] + s * up


plug_out = np.array([-np.sin(np.radians(H.plug_angle)), np.cos(np.radians(H.plug_angle))])


def plug_line(s):
    return np.array([-H.plug_x, H.plug_y]) + s * plug_out


class Seat:
    """The cones on which a valve closes."""

    def __init__(self, kind):
        head = V.intake_head if kind == "intake" else V.exhaust_head
        width = V.intake_seat_width if kind == "intake" else V.exhaust_seat_width
        a, f = np.radians(V.seat_angle), np.radians(V.face_angle)
        self.throat = (H.intake_throat if kind == "intake" else H.exhaust_throat) / 2
        self.radius = head / 2                       # of the valve's head
        self.stem = (V.intake_stem if kind == "intake" else V.exhaust_stem) / 2
        self.outer, self.low = head / 2 - H.seat_inset, H.seat_height
        self.inner, self.high = self.outer - width * np.cos(a), self.low + width * np.sin(a)
        # The valve's face is a little steeper than the seat, so they touch along the inner edge.
        self.rim = self.high - (self.radius - self.inner) * np.tan(f)
        self.bottom = self.rim - V.margin


SEAT = {kind: Seat(kind) for kind in K.KINDS}


# --- Combustion chamber ------------------------------------------------------------------------------------------
def _chamber(roof):
    """One chamber as a solid, for a cylinder at z = 0, with its roof `roof` millimetres below the valve seats."""
    lean = np.tan(np.radians(V.tilt))
    x0, y0 = valve_line("intake", H.seat_height - roof)
    edge = 60.0
    ridge = y0 + lean * x0
    tent = prism([(-edge, -SKIN), (edge, -SKIN), (edge, ridge - lean * edge), (0, ridge), (-edge, ridge - lean * edge)], -edge, edge)
    r = S.cylinders.bore / 2 - H.chamber_inset
    disc = rod(r, (0, -2 * SKIN, 0), (0, 40, 0))
    limits = box(-H.chamber_half_width, H.chamber_half_width, -2 * SKIN, 40, -H.chamber_rear, H.chamber_front)
    squish = box(H.chamber_half_width - H.squish_width, edge, -3 * SKIN, 41, 0, edge)
    solids = [tent.intersect(disc).intersect(limits).cut(squish)]
    for kind in K.KINDS:
        seat, z = SEAT[kind], -K.SIDE[kind] * V.half_spacing
        low, high = valve_line(kind, -12), valve_line(kind, seat.low)
        solids.append(rod(seat.radius + H.valve_room, (*low, z), (*high, z)).intersect(box(-edge, edge, -SKIN, 40, -edge, edge)))
    solids.append(rod(H.plug_mouth / 2, (*plug_line(-15), -V.half_spacing), (*plug_line(0), -V.half_spacing)).intersect(box(-edge, edge, 0, 40, -edge, edge)))
    return join(solids)


def _free_volume(roof):
    """Room for the gas in cm3, with the valves closed and the plug screwed in, down to the face of the head."""
    room = [_chamber(roof).intersect(box(-60, 60, 0, 60, -60, 60))]
    for kind in K.KINDS:  # the ring between the seat's lower edge and the valve
        seat, z = SEAT[kind], -K.SIDE[kind] * V.half_spacing
        room.append(cone(seat.outer, seat.inner, (*valve_line(kind, seat.low), z), (*valve_line(kind, seat.high), z)))
    solid = join(room)
    for kind in K.KINDS:
        solid = solid.cut(_placed(valve(kind), kind, 0))
    return solid.cut(_placed_plug(0)).Volume() / 1000


@lru_cache(None)
def chamber_roof():
    """How far the roof lies below the valve seats for the chamber to hold the manual's volume."""
    a, b = 0.0, 2.0
    va, vb = _free_volume(a), _free_volume(b)
    for _ in range(3):
        c = a + (H.chamber_volume - va) * (b - a) / (vb - va)
        a, va, b, vb = b, vb, c, _free_volume(c)
        if abs(vb - H.chamber_volume) < .02:
            break
    return b, vb


# --- Cylinder head -----------------------------------------------------------------------------------------------
def tower(z0, z1):
    y, r = M.height, H.tower_radius
    return prism([(H.tower_foot, H.floor_height - 5), *arc((0, y), r, -H.tower_shoulder, 180 + H.tower_shoulder, 40), (-H.tower_foot, H.floor_height - 5)], z0, z1)


def _port(kind, cylinder):
    """A port from its valve seat to the side of the head."""
    seat, z = SEAT[kind], K.valve_z(cylinder, kind)
    if kind == "intake":
        r, start = H.intake_port / 2, (*valve_line(kind, H.intake_turn), z)
        path = [(start, r), ((H.half_width, H.port_height, H.intake_port_z[cylinder - 1]), r)]
        if cylinder == 1:  # round the head bolt
            across, along, width = H.intake_port_1_bend
            path.insert(1, ((across, H.port_height, along), width / 2))
    else:
        axis = K.cylinder_z(cylinder)
        bend = np.array(H.exhaust_bend) + [0, 0, axis]
        r, start = H.exhaust_port / 2, (*valve_line(kind, H.exhaust_turn), z)
        path = [(start, r), (tuple(bend), r), ((-H.half_width, H.exhaust_port_height, axis + H.exhaust_port_shift), r)]
    solids = [cone(seat.inner, seat.throat, (*valve_line(kind, seat.high - .02), z), (*valve_line(kind, seat.high + H.throat_blend), z)),
              rod(seat.throat, (*valve_line(kind, seat.high - .5), z), start), ball(max(seat.throat, r) + .15, start)]
    a, b = np.array(path[-2][0]), np.array(path[-1][0])
    path.append((tuple(b + 16 * (b - a) / np.linalg.norm(b - a)), r))  # well outside, as the port meets the side at an angle
    for (a, ra), (b, rb) in zip(path, path[1:]):
        solids.append(rod(ra, a, b) if ra == rb else cone(ra, rb, a, b))
    return solids + [ball(size + .15, p) for p, size in path[1:-2]]


def cylinder_head():
    w, front, rear = H.half_width, S.block.front, -H.rear
    solid = box(-w, w, 0, H.floor_height, rear, front)
    rail = box(-w, w, H.floor_height - 1, H.rail_height, rear, front)
    rail = rail.cut(box(-w + H.rail_width, w - H.rail_width, H.floor_height - 2, H.rail_height + 1, rear + H.rail_width, front - H.rail_width))
    ears = [box(a, a + H.rail_ear, H.floor_height - 1, H.rail_height, front - 1, H.rail_front) for a in (-w, w - H.rail_ear)]
    m = H.tower_width / 2
    towers = [tower(H.front - H.front_tower_width, H.front), *(tower(z - m, z + m) for z in (K.main_z(2), K.main_z(4), -M.rear_journal))]
    bosses, tools, late, last = [], [], [], []
    for c in K.CYLINDERS:
        zc = K.cylinder_z(c)
        move = cq.Vector(0, 0, zc)
        tools.append(_chamber(chamber_roof()[0]).translate(move))
        z = zc - V.half_spacing
        tools += [rod(S.spark_plug.thread / 2 + gap, (*plug_line(-2), z), (*plug_line(reach), z)),
                  cone(S.spark_plug.thread / 2, H.plug_seat / 2, (*plug_line(reach - H.plug_seat_depth), z), (*plug_line(reach + 1), z)),
                  rod(H.plug_well / 2, (*plug_line(reach + 1), z), (*plug_line(90), z))]
        for kind in K.KINDS:
            z, seat = K.valve_z(c, kind), SEAT[kind]
            tools.append(cone(seat.outer, seat.inner, (*valve_line(kind, seat.low), z), (*valve_line(kind, seat.high), z)))
            tools += _port(kind, c)
            x = -K.SIDE[kind] * H.adjuster_offset
            bosses += [rod(H.adjuster_boss / 2, (x, 60, z), (x, H.adjuster_boss_top, z)),
                       rod(H.spring_pad / 2, (*valve_line(kind, 66), z), (*valve_line(kind, spring_seat), z)),
                       rod((W.coil - W.wire) / 2 - H.spigot_gap, (*valve_line(kind, spring_seat - 1), z),
                           (*valve_line(kind, H.guide_top - H.guide_step), z))]
            late.append(rod(H.guide_outer / 2, (*valve_line(kind, H.guide_bottom), z), (*valve_line(kind, H.guide_top), z)))
            last += [rod(H.guide_bore / 2, (*valve_line(kind, 25), z), (*valve_line(kind, H.guide_top + 2), z)),
                     rod(H.adjuster_bore / 2, (x, H.adjuster_floor, z), (x, H.adjuster_boss_top + 2, z))]
    for x in (-H.bolt_half_spacing, H.bolt_half_spacing):
        for z in BOLT_Z:
            tools += [rod(H.bolt / 2 + H.bolt_room, (x, -SKIN, z), (x, H.floor_height + 1, z)),
                      rod(H.bolt_seat / 2, (x, H.floor_height, z), (x, H.rail_height + 20, z))]
    columns = [rod(H.bolt_column / 2, (x, 0, z), (x, 90, z)) for x in (-H.bolt_half_spacing, H.bolt_half_spacing) for z in BOLT_Z]
    ends, ((a, b), low), (across, high) = (rear + H.water_end, front - H.water_end), H.water_low, H.water_high
    tools += [passage.cut(*columns) for passage in (box(a, b, *low, *ends), box(-b, -a, *low, *ends), box(*across, *high, *ends))]
    tools += [cylinder(H.cam_bearing_outer / 2, rear - SKIN, H.front + SKIN, 0, M.height),
              cylinder(S.oil_seal.outer / 2, H.front - H.cam_seal_depth, H.front + SKIN, 0, M.height)]
    arm = T.plane - T.sprocket_width / 2 - T.plate_gap - T.plate_thickness  # rear face of the belt tensioner's arm
    for x, y in ((T.tensioner_pivot_x, T.tensioner_pivot_y - K.head), (T.tensioner_slot_x, T.tensioner_slot_y - K.head)):
        bosses.append(cylinder(H.tensioner_boss / 2, front - 1, arm, x, y))
        last.append(cylinder(T.tensioner_bolt / 2 + gap, arm + T.plate_thickness - T.tensioner_bolt_length - 1, arm + SKIN, x, y))
    solid = join(solid, rail, ears, towers, bosses)
    return cut(join(cut(solid, tools), late), last)


def head_gasket():
    t, G = S.head_gasket.thickness, S.head_gasket
    sheet = box(-H.half_width + G.inset, H.half_width - G.inset, 0, t, -H.rear + G.inset, S.block.front - G.inset)
    holes = [rod(G.bore / 2, (0, -1, K.cylinder_z(c)), (0, t + 1, K.cylinder_z(c))) for c in K.CYLINDERS]
    holes += [rod(H.bolt / 2 + G.bolt_room, (x, -1, z), (x, t + 1, z)) for x in (-H.bolt_half_spacing, H.bolt_half_spacing) for z in BOLT_Z]
    holes += [rod(S.block.water_hole / 2, (x, -1, z), (x, t + 1, z)) for x, z in water_holes()]
    return cut(sheet, holes)


def water_holes():
    """Where coolant passes from the block to the head: four places round each cylinder."""
    r = (S.cylinders.bore / 2 + S.block.liner_wall + S.block.jacket_width / 2) / np.sqrt(2)
    return [(sx * r, K.cylinder_z(c) + sz * r) for c in K.CYLINDERS for sx in (-1, 1) for sz in (-1, 1)]


def head_bolts():
    y = H.floor_height
    seat = y + H.bolt_washer_height
    solids = [join(rod(H.bolt / 2, (x, -S.head_gasket.thickness - H.bolt_depth, z), (x, y + 1, z)),
                   rod(H.bolt_washer / 2, (x, y, z), (x, seat, z)), hexagon(H.bolt_head, seat, seat + H.bolt_head_height, x, z))
              for x in (-H.bolt_half_spacing, H.bolt_half_spacing) for z in BOLT_Z]
    return group(*solids)


# --- Valves and what holds them ----------------------------------------------------------------------------------
def valve(kind):
    s = SEAT[kind]
    f = np.tan(np.radians(V.face_angle))
    inner = s.inner - V.face_overlap
    top = s.rim + (s.radius - inner) * f
    curve = []
    for a in np.radians(np.linspace(V.neck_from, 90, 7)):  # the tulip, rounding from the head into the stem
        curve.append((s.stem + V.neck_radius * (1 - np.sin(a)), top + V.neck_start + V.neck_radius * (np.cos(np.radians(V.neck_from)) - np.cos(a))))
    curve = [(min(r, inner - V.neck_edge), y) for r, y in curve]
    groove = [(s.stem - depth, retainer_top + y) for depth, y in V.groove]
    return turned([(0, s.bottom), (s.radius - V.bottom_edge, s.bottom), (s.radius, s.bottom + V.bottom_edge), (s.radius, s.rim), (inner, top), *curve,
                   *groove, (s.stem, V.tip - V.tip_edge), (s.stem - V.tip_edge, V.tip), (0, V.tip)])


def _above(height, profile):
    """A half section whose heights count from `height`, turned round the valve's axis."""
    return turned([(r, height + y) for r, y in profile])


def retainer():
    return _above(spring_top, W.retainer_profile)


def keepers():
    """The two halves that lock the retainer to the stem."""
    return _above(spring_top, W.keeper_profile).cut(box(-W.keeper_gap / 2, W.keeper_gap / 2, 0, 200, -10, 10))


def stem_seal():
    return _above(H.guide_top, V.seal_profile)


def spring_mesh(sides=8, per_turn=22):
    """The spring as a mesh of its own: points, triangles and normals. Its ends are closed and ground flat."""
    P = W
    rate = (P.load_high[1] - P.load_low[1]) * 9.80665 / (P.load_low[0] - P.load_high[0])  # N/mm
    active = S.engine.shear_modulus * P.wire ** 4 / (8 * P.coil ** 3 * rate)
    turns, steps = active + P.closed_turns, int((active + P.closed_turns) * per_turn)
    t = np.linspace(0, turns, steps + 1)
    low, high = P.wire * .5, P.installed - P.wire * .5
    dead, rise = P.closed_turns / 2, P.wire * P.closed_pitch
    climb = np.clip((t - dead) / (turns - 2 * dead), 0, 1)
    y = low + (high - low - 2 * dead * rise) * climb
    y += rise * (np.clip(t, 0, dead) + np.clip(t - turns + dead, 0, dead))
    a = 2 * np.pi * t
    path = np.stack([P.coil / 2 * np.cos(a), y, P.coil / 2 * np.sin(a)], -1)
    out = np.stack([np.cos(a), 0 * a, np.sin(a)], -1)
    along = np.gradient(path, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.cross(along, out)
    b = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    normal = np.cos(b)[None, :, None] * out[:, None] + np.sin(b)[None, :, None] * side[:, None]
    points = path[:, None] + P.wire / 2 * normal
    points[..., 1] = np.clip(points[..., 1], 0, P.installed)
    n, m = points.shape[:2]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    q = lambda u, v: (u * m + v % m).ravel()
    faces = np.concatenate([np.stack([q(i, j), q(i, j + 1), q(i + 1, j)], -1), np.stack([q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)], -1)])
    caps = [[0, k + 1, k] for k in range(1, m - 1)] + [[(n - 1) * m, (n - 1) * m + k, (n - 1) * m + k + 1] for k in range(1, m - 1)]
    points = points.reshape(-1, 3) + [0, spring_seat, 0]
    faces, normal = np.concatenate([faces, caps]), normal.reshape(-1, 3)
    p = points[faces]
    if np.einsum("ij,ij->", np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), normal[faces].mean(1)) < 0:
        faces = faces[:, ::-1]
    return points, faces, normal, {"active_turns": active, "turns": turns, "solid_height": turns * P.wire}


# --- Followers ---------------------------------------------------------------------------------------------------
def lash_adjuster():
    r, foot, top, b = A.diameter / 2, H.adjuster_floor + A.floor_gap, A.body_top, A.ball / 2
    head = [(b * np.cos(a), A.ball_height + b * np.sin(a)) for a in np.radians(np.linspace(-45, 90, 9))]
    groove = [(r - depth, foot + y) for depth, y in zip((0, A.groove_depth, A.groove_depth, 0), A.groove)]
    return turned([(0, foot), (r - A.edge, foot), (r, foot + A.edge), *groove, (r, top - A.shoulder[1]), (r - A.shoulder[0], top), (A.neck / 2, top), *A.throat, *head])


def cam_follower():
    """For an intake valve: the ball on the left, the valve on the right. Turned round, it serves an exhaust valve."""
    centre, tip, pad = K.follower("intake")
    tip, pad, lean = tip - centre, pad - centre, 270 - V.tilt
    top = arc(pad, F.pad_radius, *F.pad_arc, 14)
    sole = arc(tip, F.tip_radius, lean + F.tip_arc[0], lean + F.tip_arc[1], 7)
    w, far = F.width / 2, 100
    (y0, y1), (x0, x1) = F.socket_height, F.waist
    solid = join(bevel(prism([*F.outline_ball, *top, *F.outline_tip, *sole, *F.outline_below], -w, w), F.edge), rod(F.socket_outer / 2, (0, y0, 0), (0, y1, 0)))
    sides = [box(a, b, -20, 20, *sorted((s * width / 2, s * far))) for a, b, width in ((x0, x1, F.waist_width), (F.nose_from, far, F.nose_width)) for s in (-1, 1)]
    r = A.ball / 2 + F.socket_gap
    socket = [ball(r, (0, 0, 0)), cone(r, r + F.socket_mouth[0], (0, 0, 0), (0, -F.socket_mouth[1], 0)), rod(F.oil_hole / 2, (0, 0, 0), (0, 20, 0))]
    return cut(solid, sides, socket)


tower_rear = -M.rear_journal - H.tower_width / 2  # face of the head that the camshaft's retaining plate is bolted to


def camshaft():
    solids = [cylinder(M.core / 2, -M.rear_journal, M.front_journal_rear + 1)]
    for c in K.CYLINDERS:
        for kind in K.KINDS:
            z = K.valve_z(c, kind)
            outline = K.lobe(c, kind)
            away = np.hypot(*outline.T) - M.base_radius  # few points round the base circle, many over the nose
            keep = np.where(away > .004, np.arange(len(outline)) % 5 == 0, np.arange(len(outline)) % 16 == 0)
            solids.append(prism(outline[keep], z - M.lobe_width / 2, z + M.lobe_width / 2))
    j, w, play = M.journal / 2, M.journal_width / 2, M.endplay / 2
    groove = tower_rear + play, tower_rear - M.plate_thickness - play  # in which the retaining plate runs
    solids += [bevel(cylinder(j, z - w, z + w), M.edge) for z in (K.main_z(2), K.main_z(4))]
    solids += [bevel(cylinder(j, groove[0], -M.rear_journal + w), M.edge), cylinder(M.plate_neck / 2, groove[1] - 1, groove[0] + 1),
               cylinder(M.rear_collar / 2, groove[1] - M.rear_collar_width, groove[1]), cylinder(j, M.front_journal_rear, cam_front),
               bevel(cylinder(M.snout / 2, cam_front - 1, T.plane + T.sprocket_width / 2 - M.snout_short), M.edge, ">Z"), drive_pin()]
    rear = groove[1] - M.rear_collar_width
    return cut(join(solids), cylinder(T.sprocket_bolt / 2, T.plane - T.sprocket_bolt_hole, T.plane + 60), cylinder(M.rear_hole / 2, rear - 1, rear + M.rear_hole_depth))


def drive_pin():
    """The pin that turns the sprocket, the same on the camshaft and the auxiliary shaft."""
    z = T.plane + T.pin_z
    return rod(M.pin / 2, (0, 0, z), (0, -(M.pin_over - M.snout / 2), z))


def cam_bearing(front=False):
    """Origin in its middle."""
    w = (M.front_bearing[1] - M.front_bearing[0] if front else M.bearing_width) / 2
    return cut(cylinder(H.cam_bearing_outer / 2, -w, w), cylinder(M.bearing_bore / 2, -w - 1, w + 1))


def cam_plate():
    """Holds the camshaft endways, behind the rear bearing (manual p. 96)."""
    x, y = M.plate_bolts
    return cut(prism(M.plate_outline, tower_rear - M.plate_thickness, tower_rear), cylinder(M.plate_neck / 2 + M.plate_room, -400, 0),
               [cylinder(M.plate_bolt / 2, -400, 0, s * x, y) for s in (-1, 1)])


# --- Spark plug --------------------------------------------------------------------------------------------------
def spark_plug():
    P = S.spark_plug
    (x0, x1), w, low = P.strap, P.strap_width / 2, -P.electrode
    strap = join(box(x0, x1, low, .5, -w, w), box(-P.centre_profile[1][0], x1, low, low + P.strap_thickness, -w, w))
    return join(turned(P.body_profile), hexagon(P.hexagon, *P.hexagon_ends), turned(P.top_profile), turned(P.centre_profile), strap)


# --- For the volume check ----------------------------------------------------------------------------------------
def _placed(solid, kind, z, opening=0.0):
    foot, up = K.valve_axis(kind)
    moved = solid.rotate(cq.Vector(), cq.Vector(0, 0, 1), -K.SIDE[kind] * V.tilt)
    x, y = valve_line(kind, -opening)
    return moved.translate(cq.Vector(x, y, z - K.SIDE[kind] * V.half_spacing))


def _placed_plug(z):
    x, y = plug_line(0)
    return spark_plug().rotate(cq.Vector(), cq.Vector(0, 0, 1), H.plug_angle).translate(cq.Vector(x, y, z - V.half_spacing))
