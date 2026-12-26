"""Where every part stands at any crank angle, and the same as numbers for engine.json."""
import numpy as np
from scipy.spatial.transform import Rotation

import kinematics as K
from sizes import S

STEP = 2  # degrees between two entries of the lift curve
CURVE = np.arange(-160, 160 + STEP, STEP)


def placed(part, angle):
    """Rotation, translation and stretch (x, y, z) of a part in the engine's frame."""
    turn, at, stretch, move = part.turned, np.array(part.at, float), np.ones(3), part.motion or {}
    kind = move.get("move")
    if kind == "turn":
        turn = Rotation.from_rotvec(np.array(move["axis"], float) * move["ratio"] * angle, degrees=True) * turn
    elif kind == "piston":
        c = move["cylinder"]
        at = at + [0, K.piston_pin(c, angle) - K.piston_pin(c, 0), 0]
    elif kind == "rod":
        c = move["cylinder"]
        at = np.array([*K.crankpin(c, angle), at[2]])
        turn = Rotation.from_rotvec([0, 0, -K.rod_lean(c, angle)], degrees=True) * turn
    elif kind in ("valve", "spring", "follower"):
        c, valve = move["cylinder"], move["valve"]
        opening = float(K.lift(c, valve, angle))
        if kind == "valve":
            at = at - opening * np.array([*K.valve_axis(valve)[1], 0])
        elif kind == "spring":
            stretch = np.array([1, 1 - opening / S.valve_spring.installed, 1])
        else:
            turn = Rotation.from_rotvec([0, 0, -float(K.follower_turn(valve, opening))], degrees=True) * turn
    return turn, at, stretch


def numbers(parts, origin, axes):
    """The "motion" entry of engine.json."""
    pieces = []
    for kind, *piece in K.belt_pieces:
        pieces.append({"line": np.concatenate(piece).round(5).tolist()} if kind == "line" else {"arc": [*piece[0].round(5).tolist(), round(piece[1], 5), *np.degrees(piece[2:]).round(6).tolist()]})
    opening = S.valves.lift * np.clip(1 - np.abs(CURVE / K._half) ** S.valves.lift_shape, 0, None) ** K._power
    nodes = {}
    for part in parts:
        if part.motion:
            entry = {k: list(v) if isinstance(v, tuple) else v for k, v in part.motion.items()}
            if entry["move"] == "turn":
                entry["ratio"] = round(entry["ratio"], 6)
                entry["axis"] = [round(float(a), 6) for a in entry["axis"]]
            nodes[part.key] = entry
    return {
        "about": "Everything here is in millimetres and degrees in the engine's own frame: x across the engine towards the driver's side, y up along the "
                 "cylinders, z forward along the crankshaft, origin on the crankshaft's axis at main bearing 3. `frame` gives that frame in the car's. "
                 "The crank angle runs from 0 to 720; at 0 cylinder 1 stands at the top and fires, which is how the GLB shows the engine. "
                 "motion.mjs reads this file and returns every node's place at any angle.",
        "frame": {"origin": [round(float(v), 6) for v in origin], "x": axes[:, 0].round(8).tolist(), "y": axes[:, 1].round(8).tolist(), "z": axes[:, 2].round(8).tolist()},
        "turns": "clockwise seen from the front: by -angle about z",
        "firing_order": S.engine.firing_order,
        "fires_at": {str(c): K.fires_at(c) for c in K.CYLINDERS},
        "crank": {"throw": K.throw, "rod": K.rod, "throw_angle": {str(c): K.throw_angle(c) for c in K.CYLINDERS}, "cylinder_z": {str(c): K.cylinder_z(c) for c in K.CYLINDERS},
                  "pin": "a = angle + throw_angle: x = throw sin a, y = throw cos a", "piston": "height of the piston pin = throw cos a + sqrt(rod^2 - x^2)",
                  "lean": "the rod turns about its big end by asin(x / rod) about z"},
        "ratios": {"crankshaft": 1, "camshaft": .5, "auxiliary_shaft": .5, "distributor_and_oil_pump": .5, "belt_mm_per_degree": round(K.belt_travel(1), 6)},
        "valves": {"max_lift": S.valves.lift, "step": STEP, "from": int(CURVE[0]), "lift": opening.round(4).tolist(),
                   "follower_turn": np.array([abs(K.follower_turn("intake", o)) for o in opening]).round(4).tolist(),
                   "about": "both curves start `from` degrees of crank angle before a valve is fully open and have an entry every `step` degrees; outside them the valve is shut",
                   "full_lift_at": {f"{kind}-{c}": K.full_lift_at(c, kind) for c in K.CYLINDERS for kind in K.KINDS},
                   "along": {kind: K.valve_axis(kind)[1].round(6).tolist() + [0] for kind in K.KINDS}, "spring_length": S.valve_spring.installed},
        "belt": {"length": round(K.belt_length, 4), "teeth": S.timing.belt_teeth, "pitch": S.timing.pitch, "z": S.timing.plane, "pieces": pieces,
                 "about": "the pitch line, counter-clockwise seen from the front: lines (x, y of both ends) and arcs (x, y of the middle, radius, start and sweep in degrees), "
                          "one after the other. The belt moves along it by belt_mm_per_degree for each degree, which is negative as it runs clockwise. beltRunner in motion.mjs "
                          "moves the points of the node's mesh"},
        "moves": {"turn": "about the node's own origin, ratio x crank angle, right-hand rule round `axis`", "piston": "up and down with its piston pin", "rod": "origin on the crankpin, leaning with the rod",
                  "valve": "along the valve's axis by the lift, down when it opens", "spring": "stretched along the node's own y by 1 - lift / spring_length", "follower": "about the node's own origin: intake by -follower_turn about z, exhaust by +follower_turn",
                  "belt": "the node keeps its place while its mesh runs along `belt.pieces`"},
        "nodes": nodes,
    }
