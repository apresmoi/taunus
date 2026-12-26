"""The whole body as named nodes. build() needs no Blender, only NumPy and the triangulator behind mesh.py."""
import numpy as np

import fittings as F
import measurements as M
import panels as P

FLIP = np.diag([-1., 1., -1.])                 # turns a wheel round for the passenger's side


class Node:
    """A part of the car: its mesh, the node it hangs on, and a hinge line if it opens."""

    def __init__(self, part, parent=None, hinge=None, turn=None, at=(0, 0, 0), like=None, with_=None):
        self.part, self.parent, self.hinge, self.turn, self.at, self.like = part, parent, hinge, turn, at, like
        self.with_ = with_


def hinge(point, axis, degrees):
    return {"point": [float(v) for v in point], "axis": [float(v) for v in axis], "open": degrees}


def build():
    nodes = {}

    def pair(name, part, **more):
        """left is the driver's side, right the passenger's."""
        nodes[name + "-left"], nodes[name + "-right"] = Node(part, **more), Node(part.mirrored(), **more)

    # painted body
    x, z = M.DOOR_HINGE
    door = P.door()
    nodes["driver-door"] = Node(door, hinge=hinge((x, .60, z), (0, -1, 0), M.DOOR_OPEN))
    nodes["passenger-door"] = Node(door.mirrored(), hinge=hinge((-x, .60, z), (0, 1, 0), M.DOOR_OPEN))
    y, z = M.HOOD_HINGE
    nodes["hood"] = Node(P.hood(), hinge=hinge((0, y, z), (-1, 0, 0), M.HOOD_OPEN))
    nodes["hood-catch"] = Node(P.hood_catch(), "hood")
    rod, angle = P.hood_rod()
    nodes["hood-rod"] = Node(rod, hinge=hinge(M.HOOD_ROD_FOOT, (0, 0, 1), angle), with_="hood")
    y, z = M.BOOT_HINGE
    nodes["boot-lid"] = Node(P.boot(), hinge=hinge((0, y, z), (1, 0, 0), M.BOOT_OPEN))
    pair("front-fender", P.front_fender())
    nodes["rear-fender-left"] = Node(P.rear_fender(False))
    quarter, flap = P.rear_fender(True)
    nodes["rear-fender-right"], nodes["fuel-flap"] = Node(quarter.mirrored()), Node(flap.mirrored())
    nodes["roof"] = Node(P.roof())
    nodes["cowl"] = Node(P.cowl())
    nodes["front-panel"], nodes["rear-panel"] = Node(P.front_panel()), Node(P.rear_panel())
    nodes["lamp-panel"] = Node(P.lamp_panel())
    pair("sill", P.sill())
    pair("door-frame", P.door_frame())
    nodes["boot-frame"] = Node(P.boot_frame())
    nodes["boot-well"] = Node(P.boot_well())
    nodes["engine-bay-edges"] = Node(P.bay_edges())
    pair("front-wheel-house", P.wheel_house(True))
    nodes["rear-wheel-house-left"] = Node(P.wheel_house(False))
    nodes["rear-wheel-house-right"] = Node(P.wheel_house(False, right=True).mirrored())
    pair("drip-rail", F.drip_rail())

    # glass
    nodes["windscreen"], nodes["rear-window"] = Node(F.windscreen()), Node(F.rear_window())
    pair("rear-side-window", F.quarter_window())

    # on the doors
    for name, part in (("window", F.door_glass()), ("handle", F.handle()), ("mirror", F.mirror())):
        nodes["driver-door-" + name] = Node(part, "driver-door")
        nodes["passenger-door-" + name] = Node(part.mirrored(), "passenger-door")

    # front and rear
    pair("headlamp", F.headlamp())
    pair("fog-lamp", F.fog_lamp())
    pair("indicator", F.indicator())
    pair("tail-lamp", F.tail_lamp())
    nodes["grille"] = Node(F.grille())
    nodes["front-bumper"], nodes["rear-bumper"] = Node(F.bumper(True)), Node(F.bumper(False))
    nodes["front-plate"] = Node(F.plate(True))
    nodes["rear-plate"] = Node(F.plate(False), "boot-lid")
    nodes["boot-badges"] = Node(F.boot_badges(), "boot-lid")
    nodes["exhaust-tip"] = Node(F.exhaust())
    nodes["wiper-right"], nodes["wiper-left"] = Node(F.wiper(0)), Node(F.wiper(1))
    nodes["aerial"] = Node(F.aerial())

    # One rim casting. The nuts and centre cap travel with it, even when it turns.
    wheels, tyres = F.alloy(), {mixed: F.tyre(mixed) for mixed in (False, True)}
    hardware = {mixed: F.wheel_hardware(mixed) for mixed in (False, True)}
    first = {}
    for end, z, face in (("front", M.WHEELBASE / 2, M.RIM_FACE_FRONT), ("rear", -M.WHEELBASE / 2, M.RIM_FACE_REAR)):
        for hand, sign in (("left", 1), ("right", -1)):
            where = end + "-" + hand
            mixed = where == "rear-right"
            for what, part in (("wheel", wheels), ("tyre", tyres[mixed])):
                name = what + "-" + where
                key = (what, mixed and what == "tyre")
                nodes[name] = Node(part, turn=None if sign > 0 else FLIP, at=(sign * face, M.HUB_Y, z), like=first.setdefault(key, name))
            name = "wheel-nuts-" + where
            nodes[name] = Node(hardware[mixed], "wheel-" + where, like=first.setdefault(("nuts", mixed), name))
    return nodes


def placed(node, nodes):
    """A part in the car's frame, including the turn and location of its parent wheel."""
    part = node.part
    while True:
        part = part.moved(np.eye(3) if node.turn is None else node.turn, node.at)
        if node.parent is None:
            return part
        node = nodes[node.parent]
