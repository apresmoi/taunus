"""Where the engine sits in the car, fitted to the places measured in the photos ("scan" in dimensions.json).

place() returns the origin of the engine's frame and its axes in the car's frame, and how far each measured point is
from its counterpart on the model. Not every counterpart is known completely: how far the boots stick out, how far the
leads pull them back and where the flange bolts sit on the head is solved for. So the boots and the flange of the valve
cover fix the height, the bolts the direction, the flange's two sides and the crankshaft pulley the lean, and the boots
and the guide disc the place along the engine. That last one is the weakest: engine.inside_forward in dimensions.json.
"""
from functools import lru_cache

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

import kinematics as K
from sizes import S

PLUG = np.radians(S.head.plug_angle)
# how closely each kind of point can be trusted, in millimetres: across the engine, up, along it
TRUST = {"plug_boot": (5, 5, 3), "flange_bolt": (1, 1, 1), "cover_bolt": (2, 3, None), "cover_edge": (2, 3, None), "guide_disc": (4, 4, 4), "pulley": (5, 6, None)}

PULL = 5  # millimetres the leads are likely to pull the ends of the boots towards the rear


def _model(name, free):
    """The point of the model that a measured point should meet, in the engine's frame."""
    boot, rear, front, pulled = free[0], free[1:4], free[4:7], free[7]
    kind, _, rest = name.rpartition("_") if name.startswith("plug") else (name[:11], "", name[12:])
    if name.startswith("plug_boot"):
        x, y = np.array([-S.head.plug_x, S.head.plug_y]) + boot * np.array([-np.sin(PLUG), np.cos(PLUG)])
        return np.array([x, K.head + y, K.cylinder_z(int(rest)) - S.valves.half_spacing - pulled])
    if name.startswith("flange_bolt"):
        number, row = rest.split("_")
        return (rear if row == "rear" else front) + [0, 0, K.cylinder_z(int(number))]
    if name.startswith("cover_bolt"):
        side = -1 if name.endswith("exhaust") else 1
        return np.array([side * S.valve_cover.bolt_x, K.head + S.head.rail_height + S.valve_cover.gasket + S.valve_cover.sheet + S.valve_cover.bolt_head_height / 2, np.nan])
    if name.startswith("cover_edge"):
        side = -1 if "battery" in name else 1
        return np.array([side * S.valve_cover.flange, K.head + S.head.rail_height + S.valve_cover.gasket + S.valve_cover.sheet, np.nan])
    if name.startswith("pulley"):
        return np.array([0, 0, np.nan])
    if name == "guide_disc":
        return np.array([*K.cam_axis, S.timing.plane - S.timing.sprocket_width / 2])
    raise KeyError(name)


@lru_cache(None)
def place(without=None):
    points = {}
    for name, value in vars(S.scan).items():
        if name == without:
            continue
        if name.startswith("cover_edge"):
            points[name + "_rear"], points[name + "_front"] = map(np.array, value)
        elif any(name.startswith(kind) for kind in TRUST):
            points[name] = np.array(value)

    def gaps(v):
        turn = Rotation.from_rotvec(v[:3]).as_matrix()  # columns: the engine's axes in the car
        origin, free = v[3:6] / 1000, v[6:]
        return {name: turn.T @ (point - origin) * 1000 - _model(name, free) for name, point in points.items()}

    def cost(v):
        out = []
        for name, gap in gaps(v).items():
            trust = next(t for kind, t in TRUST.items() if name.startswith(kind))
            out += [g / t for g, t in zip(gap, trust) if t]
        return np.array(out + [v[13] / PULL])

    first = np.concatenate([[-.08, 0, 0], np.array([0, .39, 1.28]) * 1000, [137], [-98, 270, -20], [-98, 250, 35], [0]])
    best = least_squares(cost, first, loss="soft_l1", x_scale=np.r_[np.full(3, .02), np.full(11, 10.0)])
    v = best.x
    away = {name: np.where([t is None for t in next(t for k, t in TRUST.items() if name.startswith(k))], np.nan, gap) for name, gap in gaps(v).items()}
    return v[3:6] / 1000, Rotation.from_rotvec(v[:3]).as_matrix(), away, {"boot": v[6], "flange_rear": v[7:10], "flange_front": v[10:13], "pulled": v[13]}


def stance():
    """How the engine stands, each value with how far the fit may have it wrong, from leaving out one point after another."""
    def values(without=None):
        origin, axes, *_ = place(without)
        lean, turn = np.degrees(np.arctan2(axes[0, 1:], [axes[1, 1], axes[2, 2]]))
        return np.array([lean, np.degrees(np.arcsin(axes[1, 2])), turn, *origin * 1000])

    others = np.array([values(name) for name in vars(S.scan) if any(name.startswith(kind) for kind in TRUST)])
    error = np.sqrt((len(others) - 1) * others.var(0))  # the jackknife
    return {name: [round(float(v), 2), round(float(e), 2)] for name, v, e in zip(("lean", "nose_up", "turn", "x", "y", "z"), values(), error)}


if __name__ == "__main__":
    origin, axes, away, free = place()
    print("lean to the driver's side, nose up, nose turned to the driver's side (degrees) and origin in the car (mm), each with its error:")
    print(stance())
    for name, gap in away.items():
        print(f"{name:22}", " ".join("   -  " if np.isnan(g) else f"{g:6.1f}" for g in gap), "mm")
    every = np.array([g for gap in away.values() for g in gap if not np.isnan(g)])
    print("RMS %.1f mm" % np.sqrt((every ** 2).mean()))
    print("free:", {k: np.round(x, 1).tolist() for k, x in free.items()})
    here = lambda point: (axes.T @ (np.array(point) - origin) * 1000).round(1)
    print("in the engine's frame, with the sizes in dimensions.json that follow from it:")
    print("distributor cap", here(S.scan.distributor_cap), "-", S.auxiliary_shaft.distributor_x, S.auxiliary_shaft.distributor_y, S.auxiliary_shaft.gear_z)
    print("rear core plug ", here(S.scan.side_plug_rear), "-", -S.block.core_plug_face, S.block.core_plug_y, S.block.core_plug_z[-1])
