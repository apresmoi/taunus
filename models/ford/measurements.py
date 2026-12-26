"""Ford alternatives in mm, in the car's frame unless marked ENGINE.

A and S give the actual mating points. The books show connections, seldom the bends
between them. All unmarked intermediate points and small fittings are estimates.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from models.accessories import measurements as A
from models.systems import measurements as S
from models.structure import measurements as B
from models.drivetrain import measurements as D
from models.inside import measurements as I

changes = {c["id"]: c for c in json.loads((ROOT / "docs/alignment/original.json").read_text())["changed"]}
X, Y, Z = np.eye(3)


def unit(v):
    return np.asarray(v) / np.linalg.norm(v)


def car(p):
    return A.to_car(p)[0]


# Fuel pump and filter. Lower sketch on p. 261 (from Feb 1977), about 25 by 39
# for the can against 88 across the pump flange. ENGINE, axis along the car.
PUMP_IN, PUMP_OUT = A.to_car(A.FUEL_PUMP["pipes"])
FILTER = PUMP_IN + np.array([81, -4, 58]) @ A.AXES
ALONG = A.AXES[2]
CAN = [(-33, 4), (-31, 4.8), (-29, 4), (-21, 4), (-20, 8), (-18, 11), (-15, 12.5),
       (14, 12.5), (14.5, 13.8), (17, 13.8), (18, 12), (20, 9), (21, 4), (30, 4), (32, 4.8), (33, 4)]
INLET = FILTER - 24 * ALONG
SHORT_PIPE = [PUMP_IN, *(PUMP_IN + np.array([(0, -12, -2), (12, -20, -6), (47, -20, -5), (99, -18, 6),
                                              (114, -15, 34), (114, -11, 88), (109, -7, 108), (94, -4, 114),
                                              (83, -4, 105)]) @ A.AXES), FILTER + 25 * ALONG]
# Same nipple shoulders as accessories/air_fuel.py. The return connection on the
# cover is inferred from the spare stub and the relief fitting on pp. 268, 270.
C = A.CARB
CARB_IN = np.array([C["nose"][1] + 12, C["plug"][1] - 1, C["nose"][2] - 2])
CARB_OUT = np.array([C["barrels"][1][0] + 34, C["top"] + 13, C["barrels"][0][1] + 26])
DELIVERY = [PUMP_OUT, *(PUMP_OUT + np.array([(-2, 4, 8), (0, 11, 16), (23, 53, 2),
                                            (52, 116, -42), (78, 183, -89), (89, 263, -126)]) @ A.AXES),
            (285, 710, 1369), (274, 741, 1376), (250, 752, 1374), CARB_IN]
DELIVERY_LENGTH = 460     # 81BR-9C327-A, p. 262 ±4
STEEL_R, RETURN_R = 4, 3.5     # estimated from the hose bore and p. 169
HOSE_R = A.FUEL_HOSE_R
BAND_R, BAND_WIDTH = 8, 7      # like the clamp at the carburettor

# p. 169: follow the surviving clip, beside the right rail. Remove the dips at
# the ties. The exact place of the crossing below the engine is unknown.
SUPPLY = [*S.SUPPLY_HOSE[:8], S.FUEL_CLIP, *S.SUPPLY_HOSE[9:13],
          (-362, 189, -430), (-358, 189, -285), (-329, 189, 0), (-322, 188, 320),
          (-324, 181, 696), *S.SUPPLY_HOSE[20:38], (189, 310, 1379), (207, 313, 1390), (262, 315, 1395), (307, 332, 1412), INLET]
RETURN = [*S.RETURN_HOSE[:46:-1], (-357, 194, -704), (-359, 188, -607), (-377, 189, -430), (-373, 189, -285), (-344, 189, 0),
          (-337, 188, 320), (-340, 177, 680), *S.RETURN_HOSE[35:16:-1], (164, 284, 1336), (165, 299, 1371),
          (197, 310, 1436), (235, 317, 1480), (276, 348, 1505), (301, 410, 1506),
          (321, 508, 1517), (341, 605, 1433), (352, 676, 1399), (329, 737, 1348), (304, 737, 1301), (279, 756, 1298), CARB_OUT]
TANK_JOIN = 55        # BAC8TZ-9324-A p. 170, assumed also on the return
END_HOSES = (230, 1016)  # BAD7DS-9324-A p. 262, 801F-9324-EA p. 170. Supply hose location inferred.
# P. 169 fig. 19. Only the rear clip survives. Heights at the feet read
# on the underside of structure/structure.glb, at each station.
CLIPS = [(S.FUEL_CLIP[2], 260), (-535, 202.9), (-75, 201.9), (280, 200), (576, 214.2)]
CLIP_SECTION = (12, 2, 5)             # width, gauge, drop below the pipe

# Plain heater hoses, p. 47 lower detail. Retain the swept bends at the core
# and the two pipe ends. The branch stubs and the loop between them disappear.
HEATER = [("return", "Return", "Retorno", [*S.HOSE_RETURN_U[:-2], *S.HOSE_RETURN_A[1:-1], S.HEATER_PIPE_UPPER[0]]),
          ("feed", "Feed", "Entrada", [*S.HOSE_FEED_U[:-1], *S.HOSE_FEED_JOINT[:2], S.HEATER_PIPE_LOWER[0]])]
HEATER_R = S.HEATER_HOSE_D / 2
HEATER_BAND = (HEATER_R+1, 9)     # like the existing clips

# Breather. Use the side hole, not the stub under the front of the air cleaner.
cover = {k: v["value"] for k, v in json.loads((ROOT / "models/engine/dimensions.json").read_text())["valve_cover"].items()}
CAP = car((cover["filler_x"], A.HEAD_FACE + cover["cap_ends"][1], cover["filler_z"]))
UP = A.AXES[1]
lid = A.FILTER
normal = unit(lid["axis"])
right = unit(X - normal * normal[0])
hx, hy, hz, hr = lid["hole"]
OUT = unit(right*hx + np.cross(normal, right)*hy)
HOLE = lid["at"] + normal*hz + OUT*lid["r"]
# D9FZ-6768-B, p. 279 inset: a stepped can and a small right-angle outlet,
# sized to the 58 mm cap and 21.6 mm air cleaner hole. Height estimated.
VENT_CAN = [(1, 10), (4, 13), (4, 16), (6, 17), (7, 16), (13, 16), (16, 12), (18, 10), (21, 10)]
ELBOW = [CAP+UP*17, CAP+UP*25, CAP+UP*30+X*4, CAP+UP*31+X*17]
VENT_HOSE = [ELBOW[-1], (47, 830, 1118), (60, 827, 1119), HOLE+OUT*12, HOLE]
ELBOW_R, VENT_R = 7, hr-.8
VENT_SEAL = [(-2, hr-.2), (-.4, hr-.2), (-.4, hr+2), (4, hr+2), (4, hr-2), (-2, hr-2)]

# Same outlet boss and nut sizes as systems/brakes.py. The adapter points to
# the boss in the servo's frame. The hexagon goes directly against that face.
servo = np.array(S.SERVO["at"])
along = unit(S.SERVO["way"])
side = unit(np.cross(Y, along))
up = np.cross(along, side)
relative = S.REAR_ADAPTER - servo
BOSS = servo + 24*side + .82*(relative@up)*up + (relative@along)*along
NUT = (11, 14)
BRAKE = [BOSS, BOSS+NUT[1]*side, *S.REAR_CIRCUIT]

# 83BR-4602-A, p. 125 fig. 3. Reference underside: bearing near the end
# of the front can. Set the first angle inside manual pp. 183, 186 (2–3°30').
FRONT, REAR = D.joints()
BOX_AXIS = -D.gearbox_frame()[1][:, 2]
FIRST = unit(BOX_AXIS + np.tan(np.radians(2.6))*Y)
BEARING = FRONT - FIRST*447
MIDDLE = BEARING - FIRST*83
SECOND = unit(MIDDLE-REAR)
# Estimated from p. 125 against the 34.93 seal and the rear cross supplied
# for this axle. p. 129 specifies six bolts in the rubber coupling.
SHAFT_R = 30
COUPLING = [(-15, 49), (-12, 55), (12, 55), (15, 49), (15, 24), (-15, 24)]
DRIVE_HUB = [(14, 23), (24, 23), (31, 18), (D.FRONT_JOINT_S-D.OVERALL+D.OUTPUT_SEAL[2], D.OUTPUT_SEAL[0]/2)]
DRIVE_BOLT = (42, 7, 9, 25)       # bolt circle radius, sleeve, head radius, reach
SUPPORT = [(-20, 32), (-18, 47), (-15, 51), (15, 51), (18, 47), (20, 32)]
RACE = [(-24, 24), (-23, 30), (23, 30), (24, 24)]
JOURNAL = [(32, 24), (46, 15), (114, 15), (130, SHAFT_R)]
FOOT = (174, 34, 4, 34)    # span to foot centre, width, gauge, depth
FOOT_Y = np.interp(BEARING[2], *np.array(B.FLOOR_Y).T)
KNEE_DROP = 6      # turn under the radius where the tunnel meets the floor
BRACKET_START, BRACKET_BOLT = 46, 7
CROSS_R, CROSS_HALF = D.CROSS_D/2, D.CROSS_SPAN/2
FORK = (24, 34, 14, 15)     # ear spacing from axis, reach, thickness, tip radius
WELD = (35, 43, 47, 2)      # yoke end, tube start, bead end and height

# 81BR-9428-A, 78BR-9A479-A. P. 247 and the reference engine show the
# arch over the inner pair. Pairing and hidden bends inferred, in ENGINE.
F = A.PORT_FLANGE
PORTS = [car((-A.HEAD_HALF-F["gasket"]-F["thick"], A.PORT_Y, z)) for z in A.PORT_Z]
PRIMARY_R, SECONDARY_R = 19, 22
BRANCHES = [[(-119, 262, 197), (-139, 239, 157), (-169, 215, 113), (-218, 193, 28), (-227, 145, -51)],
            [(-126, 262, 90), (-147, 229, 81), (-151, 188, 48), (-174, 141, -45)],
            [(-126, 262, -16), (-158, 236, -29), (-174, 190, -61)],
            [(-135, 262, -124), (-196, 245, -122), (-228, 204, -102)]]
PAIRS = A.to_car([(-228, 116, -96), (-174, 116, -96)])
SPLIT = A.to_car([(-295, 48, -185), (-245, 48, -185)])
JOINT_AXIS = unit(np.array([0, -65, -90]) @ A.AXES)   # normal to the twin port flange
Y_END = np.array(S.FRONT_PIPE[0])
FLANGE_HALF = (60, 33, 8)
FLANGE_BOLTS = (47, 21, 15, 7)

# P. 172: about 10 and 7 pipe diameters along the cans before fitting to the tunnel. The reference
# underside places the back of the first near the centre bearing. The
# available width narrows sharply where the tunnel meets the rear floor.
PIPE_R = S.PIPE/2
CROSSING = [*S.FRONT_PIPE[:3], (-185, 149, 645), (121, 165, 368), np.array(S.FRONT_PIPE[-1])-Z*16]
FRONT_CAN = (np.array(S.FRONT_SILENCER["front"]), np.array((105, 201, -176)), (67, 47))
REAR_CAN = (np.array(S.REAR_SILENCER["front"]), np.array(S.REAR_SILENCER["rear"]), (78, 53))
RIM = [(8, -6), (2, -4), (0, 0), (0, 2), (6, 2), (8, 0)]   # rolled seams like systems/exhaust.py
MID_PIPE = [(84, 189, -159), (70, 168, -340), *S.MIDDLE_PIPE[2:]]
MID_BENDS = S.MIDDLE_PIPE_BENDS
REAR_RUN = [*S.REAR_PIPE, REAR_CAN[0]+Z*(-12)]
REAR_BENDS = [*S.REAR_PIPE_BENDS, 50]
# Alignment reference: 570 ±30 to the left, 340 ±30 high. Lower end of
# that range to clear this skirt, with the reach of the present outlet.
TIP = [(588, 352, -2034), (584, 338, -2070), (575, 317, -2104),
       (570, 313, -2146), (570, 312, B.BODY.EXHAUST[2]*1000)]
TIP_R, WALL = B.BODY.EXHAUST_BORE[0]*1000, 1.7         # body/measurements.py throat. Drop under the skirt estimated
SLEEVE = (26, 28)
U_BOLT = (31, 3, 39, 6)
HOOK_R = 6
HANGER_BASE = (28, 3, 90)
# Reuse the fixing holes from structure and systems/exhaust.py. The rear
# mounting seats on the rail, above the stand-in boot floor hidden in the car.
HANGER_FIXINGS = ([x-S.MIDDLE_HANGER["rubber"][0] for x, z in B.HANGER_PLATE["bolts"]], (48, 72))
HANGER_BOLT = (4, 12)
GEARBOX_RIB = D.gearbox_to_car((D.CASE_HALF+4, -102, D.BELL+104))[0]    # rib in drivetrain/gearbox.py
GEARBOX_CLAMP = (9, 2, 30, 3)     # band and strap, p. 172 view A

# Condenser fan, p. 229. Ring about 205 units to 465 between the mounting
# strips. Four broad blades behind three motor stays. Stand-off estimated.
cond = A.CONDENSER
STRIP_X = cond["x"][1] - cond["end"]
FAN_R = round(STRIP_X * 205/465)
FAN = np.array([np.mean(cond["x"]), np.mean(cond["y"]), cond["z"][1]+64])
RING = [(-15, FAN_R), (-14, FAN_R+3), (12, FAN_R+3), (15, FAN_R+6),
        (17, FAN_R+6), (17, FAN_R-1), (-15, FAN_R-1)]
MOTOR = [(-17, 20), (-14, 27), (19, 27), (23, 24), (24, 13), (27, 12)]
BLADE = [(22, 9, 0, 30), (40, 18, -2, 28), (65, 26, -6, 21), (86, 28, -13, 16),
         (94, 22, -16, 13), (98, 8, -18, 12)]   # radius, half chord, sweep, pitch, degrees
BLADE_SCALE = (FAN_R-6)/BLADE[-1][0]    # estimated radial clearance including the swept corners
STAYS = (30, 150, 270)
MOUNT = (17, 150, 4)
ARM_R, STAY_R, SCREW_R = 3, 4, 6

# Battery, p. 196. Retain the present routes as far as the two measured
# fasteners. Spacing on solenoid cap and earth lug from accessories/charging.py.
positive, negative = np.array(A.BATTERY["posts"])
STUD = car((*np.add(A.STARTER["solenoid"], (-8.4, 11.2)), A.STARTER["solenoid_z"][1]+12))
EARTH = car(A.EARTH_BOLT)
CABLES = [
    ("negative", "Battery earth", "Masa de batería", negative, -A.AXES[0], 6,
     [negative+Z*10-Y*4, *A.NEGATIVE_CABLE[:-1], car(np.add(A.EARTH_BOLT, (-8, -2, -34))), EARTH]),
    ("positive", "Starter cable", "Cable al arranque", positive, A.AXES[2], 7,
     [positive+X*10, positive+X*28-Z*8, *A.POSITIVE_CABLE[:-1], STUD+(-14, 10, 4), STUD])]
CLAMP = [(-9, 14), (3, 14), (3, 10), (-9, 10)]    # estimated round post clamps and crimped lugs
LUG = [(-2, 10), (2, 10), (2, 5), (-2, 5)]
CRIMP = (8, 17)
EARTH_FASTENER = (5, 20, 9, 7)   # M10, like accessories/charging.py

# Right rear wheel, p. 163. Same profiles as the complete wheel on the
# opposite side, body/fittings.py wheel_hardware, mirrored like body/car.py.
W = B.BODY
HUB = np.array([-W.RIM_FACE_REAR, W.HUB_Y, -W.WHEELBASE/2])*1000
STUD_ANGLES = np.deg2rad(W.WHEEL_NUT_ANGLE)+np.arange(W.STUDS)*2*np.pi/W.STUDS
NUTS = [HUB+24*X + W.STUD_CIRCLE*1000*(Y*np.cos(t)-Z*np.sin(t)) for t in STUD_ANGLES]
WASHER = [(0, 14), (8, 14), (9, 13), (9, 11)]
HEX = [(8, 10), (11, 11.7), (28, 11.7), (30, 10)]
CENTRE_CAP = [(-2, W.WHEEL_HUB_R*1000-.5), (7, 30.5), (8, 34), (21, 33), (26, 30), (29, 18), (30, 7)]

# Radio p. 209, face scaled to the measured opening. P. 210 grilles
# scaled to the present speaker frames. Hidden case and grille depth estimated.
DASH_NORMAL, distance, _ = I.DASH_PLANE
RADIO_X, RADIO_Y = np.mean(I.RADIO[:2]), np.mean(I.RADIO[2:])
RADIO = np.array([RADIO_X, RADIO_Y, (distance-DASH_NORMAL[1]*RADIO_Y)/DASH_NORMAL[2]])
RADIO_SIZE = (I.RADIO[1]-I.RADIO[0]-3, (I.RADIO[3]-I.RADIO[2])/abs(DASH_NORMAL[2])-3, 13)
KNOB = [(5, 12), (9, 12), (10, 9), (20, 9), (22, 8)]
KNOB_OFFSET = 69
DIAL = [(0, 10, 7, 102, 13, 3), (0, -10, 7, 92, 12, 4), (0, -10, 9, 86, 6, 2)]
BUTTONS = (5, 15, 5, (13, 6, 7))
GRILLE = (I.SPEAKER[1]-I.SPEAKER[0], I.SPEAKER[3]-I.SPEAKER[2], 15)
SLATS = (7, 7, 11)        # number and width of ribs, edge
# Electric aerial retracted, p. 214 and owner's manual p. 61. Height of
# the mounting face from body/shell.from_top at the measured foot, mm.
AERIAL = np.array([W.AERIAL[0]*1000, 878.05, W.AERIAL[1]*1000])
FOOT_PROFILE = [(-8, 9), (0, 17), (3, 18), (5, 16), (12, 10), (14, 7), (21, 7), (22, 4)]
MAST = [(0, 8), (32, 8), (36, 5), (190, 5), (193, 8), (230, 8)]
DRUM = (33, 19, 194)
MOTOR_SIZE = (19, 48)
