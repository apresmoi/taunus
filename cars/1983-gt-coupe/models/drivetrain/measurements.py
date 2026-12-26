"""Every size of the drivetrain and the rear axle, in one place. Millimetres and degrees.

Places marked "car" are in the car's frame (see ../FORMAT.md), in millimetres: +x the driver's side, +y up, +z forward,
origin on the road midway between the wheels. Rear parts are symmetrical: x is given for the driver's side and mirrored.

Where a number comes from is noted as
  [m] the workshop manual, with its page          [c] the parts catalogue, with its page
  [p] measured in the underside or interior photos with ../photos.py (points seen in 3 to 5 photos agree to 1-2 mm)
  [d] proportion of a drawing that has a known size in it
  [w] published on the web for the same part      [e] an estimate: nothing better was found
  [s] size that a maker lists for the Taunus, cars/1983-gt-coupe/shop/more.json, with the maker's code
"""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

# === Line of the crankshaft ==========================================================================================
# The gearbox starts at the middle of the engine block's rear face and ends on the propshaft's line. engine/engine.json says
# where the engine stands; the numbers here are those of 26 December 2026 and are used when that file is missing.
ENGINE = {"origin": (7.5, 367.5, 1302.5), "y": (-.0209, .9978, -.0634), "z": (.0122, .0637, .9979)}   # car: middle main bearing, up, forward
PROPSHAFT = (-15.9, 239.8, -1000.0), (.0049, .0402, 1.0)      # [p] car: a point on the tube's axis and its direction, from joint to joint. Its outlines in eight photos (photo_points.json)
                                     # put its front end 9 to the passenger's side of the middle and 289 high, with the cameras of cars/1983-gt-coupe/alignment 16 and 286. The crankshaft's
                                     # line drawn on passes there at 6 and 299, 8 either way. Chosen: 10 and 289, so the gearbox bends .7 degrees from the crankshaft
BLOCK_REAR = 246.0                   # engine/dimensions.json: from the middle main bearing to the block's rear face
CRANK_FLANGE = 10.0                  # engine/dimensions.json: the flange stands this far behind the block
FLYWHEEL_FACE = CRANK_FLANGE + 32.0  # engine/dimensions.json: friction face, behind the block's rear face
REAR_PLATE = 1.5                     # [e] sheet between block and bell housing

# From here on "s" counts backwards from the block's rear face along the gearbox's shafts.

# === Clutch ==========================================================================================================
DISC_D, DISC_IN = 215.9, 151.0       # [w] 8 1/2 in, as clubtaunus.com.ar gives for the SP5, 215 [s 67066]; the lining's inner edge scaled in the maker's photo
DISC_SPRINGS = 6                     # [s 67066]
DISC_T, LINING_T = 7.8, 3.3          # [e] clamped; [e]
SPLINE_D, SPLINES = 25.4, 23         # [s 67066] and [w] input shaft of the type 9 box: 1 in, 23 splines
COVER_D, COVER_BOLTS_D = 262.0, 236.0   # [d] c298; the bolt circle is the engine agent's
COVER_DEPTH = 54.0                   # [d] c298, from the flywheel's face to the back of the cover
FINGER_D = 48.0                      # [d] c298, opening between the diaphragm's fingers
RELEASE_OUT, RELEASE_IN, RELEASE_LONG = 64.0, 33.5, 43.0       # [s VKC 5008]
RELEASE_S = 98.0                     # [e] front face of the release bearing, just clear of the fingers
FORK_PIVOT = (92.0, -4.0)           # [d] c298: x towards the passenger's side, y
FORK_END = (-190.0, -26.0)           # [d] c298: out through the window on the driver's side
CLUTCH_LUG = (-190.0, -22.0, 64.0)     # [e] x, y, s: holds the cable's sheath on the bell housing
CLUTCH_CABLE = [(192.5, 331.5, 1028), (186, 331, 1057), (184, 328.5, 1090), (184, 325, 1160), (182, 321, 1250), (181, 317, 1300), (183, 315, 1335), (194, 318, 1360), (209, 329, 1386), (217, 346, 1409), (231, 362, 1441),
                (246, 371, 1463), (270, 385, 1474), (301, 455, 1471), (328, 520, 1475), (347, 553, 1476), (371, 558.5, 1468), (385, 564, 1450), (399, 571, 1430), (419, 587, 1402), (443, 616, 1357), (458, 623, 1310),
                (474, 624, 1264), (485, 620, 1232), (487, 611, 1198), (479, 600, 1165), (467, 595, 1128), (455, 605, 1078), (447, 606, 1035), (437, 603, 1002)]
#      car: from that lug beside the pan to the front, over the front rail under both fuel hoses, and back along the inner wing under the brake servo to the bulkhead. [p] z 1409 to 1441 in 161906 and
#      161932, 1 mm; from the rail to z 1340 in 161655, 161713, 161957 and 162000, 3 mm; the end at the bulkhead in 161642 and 161704, 10 mm. [e] what lies between: hidden, laid clear of its neighbours;
#      behind the front rail it goes on as it comes, under the steering's pipes and beside the fuel hose to the pump.
#      This sheath is 1250 long, about 100 more than the cable that shops sell would leave, which is 1335 with its bare ends [s 187]: either this car's is longer or its hidden part is straighter
CLUTCH_SHEATH = (6.5, 8.5, 10.0)     # [p] radius of the ribbed sheath, 13 across; of the sleeve over its rear half; of the rubber at the bulkhead
CLUTCH_SLEEVE = (399, 574, 1434), 68.0      # [p] car: where that sleeve ends, 2 mm; [p] length of the rubber at the bulkhead

# === Gearbox: Ford type 9, five speeds, part 839T-7003-MD ============================================================
# Lengths from locust.org.uk (type 9 in a Ford bell housing): 533 to the mount, 730 to the lever, 777 overall. The lever
# in the interior photos and the end of the propshaft's tube both fall where these lengths put them.
BELL = 170.0                         # [w] so that the standard shaft, 178 in front of the case, reaches the crankshaft
CASE = 218.0                         # [d] m152 and c325, scaled with CENTRES
OVERALL, LEVER_S, MOUNT_S = 777.0, 730.0, 533.0      # [w]
SPEEDO_S = 510.0                     # [w] printed as 610, but the drawing c325 and the four-speed's 380 say 510
CENTRES = 72.0                       # [d] m152: between main shaft and layshaft, good to 4 mm
RAIL_UP = 66.0                       # [d] m152: selector rail above the main shaft
INPUT_TIP = -8.0                     # [d] m123: the shaft's end runs in the crankshaft's needle bearing
PILOT_D = 15.0                       # [e]

# Teeth: manual p. 149-150 lists the four-speed box (19/33, 29/15, 25/24, 21/29, 31/16). With the 18-tooth input shaft of
# the 2-litre type 9 [w type9gearbox.co.uk] and 34 against it, the same pairs give exactly the ratios Ford printed for the
# SP5: 3.65, 1.97, 1.37 and 3.66 in reverse. The fifth pair is inferred: 19/44 gives the printed 0.82, and with 19/33 the
# 0.75 that the same shop lists for it.
TEETH = {"input": (18, 34), "1": (29, 15), "2": (25, 24), "3": (21, 29), "5": (19, 44), "R": (31, 16)}   # main shaft, layshaft
IDLER = 18                           # [e] does not change the ratio
PRINTED = {"1": 3.65, "2": 1.97, "3": 1.37, "4": 1.0, "5": 0.82, "R": 3.66}   # [w] archivodeautos, clubtaunus: Ford Motor Argentina
REVERSE_MODULE = 2.75                # [e] the largest that lets 31 and 16 teeth pass each other
HELIX = {"input": 26.0, "1": 24.0, "2": 25.0, "3": 25.0, "5": 25.0}      # [d] c327 shows about this slope
SHIFT = {"input": .25, "1": -.25, "2": -.05, "3": .10, "5": .20}         # [e] profile shift of the wheel on the main shaft

# Along the box, s from - to. Order and proportions [d] m152 and c327.
S = {
    "input bearing": (170, 186), "input gear": (190, 207), "dogs 4": (207, 212), "ring 4": (212.2, 217),
    "sleeve 34": (217, 242), "ring 3": (242, 246.8), "dogs 3": (247, 252), "gear 3": (252, 269),
    "gear 2": (272, 289), "dogs 2": (289, 294), "ring 2": (294.2, 299.5), "sleeve 12": (301, 334), "reverse teeth": (301, 317),
    "ring 1": (334.5, 339.3), "dogs 1": (339.5, 344), "gear 1": (344, 364), "spacer": (364, 371), "rear bearing": (371, 387),
    "gear 5": (391, 408), "sleeve 5": (419, 444), "ring 5": (444.5, 449.3), "dogs 5": (449.5, 454.5), "cone 5": (449.5, 470),
    "speedo": (503, 517), "output splines": (640, 757), "layshaft": (187, 371), "nut 5": (409.5, 421),
}
SLIDE = 9.0                          # [e] how far a sleeve moves to lock a gear
FORK_AT = {"34": 229.5, "12": 325.5, "5": 431.5}      # middle of the groove in each sleeve; m152 has 12 behind the teeth
IDLER_REST, IDLER_WIDTH = 327.5, 15.0   # [d] m152: it waits behind its partners and slides forward to "reverse teeth"
BEARINGS = {"input": (35, 72, 16), "main": (30, 62, 16), "layshaft": (25, 52, 15)}     # [e] standard ISO sizes that fit [d] m152
MAIN_D = 32.0                        # [d] m152
OUTPUT_D, OUTPUT_SPLINES = 28.0, 25  # [e]
LAY_PIN_D = 17.0                     # [d] m152
RAIL_D = 16.0                        # [d] c330
LEVER_PIVOT = 34.0                   # height of the reverse lever's pivot: with 9 mm of travel at its top the foot moves the idler 26 [d] c330

BELL_BOLTS = [(72, 186), (132, 116), (160, 28)]       # engine/dimensions.json, either side
STARTER = dict(at=(-142.6, -46.4), z=(-243.3, -306.0), nose=33.0, bolts=((-188.6, -24.4), (-132.6, -98.4), (-190.6, -82.4)))     # accessories/measurements.py, in the engine's
                                     # frame: its axis, which 9 teeth of the pinion on the 132 of the ring gear fix; flange and rear end of the nose; radius of the nose; [e] its bolts
CASE_TOP, CASE_HALF, CASE_BOTTOM = 97.0, 65.0, (-137.0, -114.0)      # [d] m152: above the axis, half width, below it front and rear
WALL = 6.0                           # [e]
EXT_TUBE_D = 66.0                    # [d] c325
RETAINER_D = 33.3                    # [s VKC 5008] sleeve the release bearing slides on
INPUT_SEAL = (28.0, 40.0, 8.2)       # [s 6682-5-DBH]
OUTPUT_SEAL = (34.93, 49.6, 13.0)    # [s 6683-0-DBH]
LEVER_PIVOT_Y = 84.0                 # [d] c325: above the main shaft
STICK = [(2, 500, 316), (-2, 556, 301), (-3, 584, 291)]    # [p] car: points on the gear lever above its ball
KNOB_TOP = (-3.0, 660.0, 271.0)      # [p] car; the pattern on it reads R 1 3 5 / 2 4

MOUNT_PAD_Y = -60.0                  # [d] c325, below the axis, 6 mm
MOUNT_RUBBER = 19.0                  # [e] height of the rubber
CROSSMEMBER_HALF, CROSSMEMBER_UP, CROSSMEMBER_DEEP = 188.0, 33.5, 15.0        # [d] c165: half length, rise of its ends, depth of its section. Depth, rubber and pad so that the exhaust pipe, measured
                                     # within 3 in three photos, passes under it with 5 to spare

# === Propeller shaft =================================================================================================
# The catalogue (p. 127) shows two halves with a centre bearing. The photos show one plain tube from the axle to the gearbox.
TUBE_D = 76.2                        # [p] 77 across, so 3 in
FRONT_JOINT_S = 839.0                # [e] slip yoke pushed in to its usual depth; the tube's front end in the close-ups agrees to 30 mm
REAR_JOINT = 279.0                   # [p] ahead of the axle's middle; the drawing m203 gives 285
CROSS_D, CROSS_SPAN = 27.0, 61.85    # [s CR1042] cap diameter, across the caps

# === Rear axle: Dana 30 ==============================================================================================
AXLE_AT = (0.0, 280.0, -1289.0)      # body/measurements.py: the measured wheel centres; the tubes in the photos lie within 5 mm
WHEEL_FACE = 767.0                   # x of the drum's outer face: its edge, measured at 696.5, and its height of 70.5 [s AR6616]. The rear rims stand
                                     # 15 further out than the front ones, whose hub face the front group has at 752: the same 767
RATIO_TEETH = (13, 43)               # [c] p126, p132: 3.31:1 with the manual box from 1981, and [w] clubtaunus for the SP5. 13 and 43 are the small whole
                                     # numbers that give it: 3.308
CROWN_D = 181.0                      # [w] Dana 30: 7 1/8 in (sources give 7.12 to 7.2)
HYPOID = 28.575                      # [m] p223: pinion 1.125 in below the crown wheel's axis
PINION_FACE, PINION_HEAD = 57.15, 34.925     # [m] p224: 2.250 in from the axis to the pinion's face, head 1.375 in long
PINION_X = -16.0                     # [p] towards the passenger's side: the nose's rim gives -14, the propshaft -18
PINION_TILT = 2.5                    # [p] nose down: from the nose's rim and the propshaft; the manual (p. 184) wants 1 1/4 to 2 3/4
NOSE_END = 238.0                     # [p] end of the casting, ahead of the axis
NOSE_R = 45.7                        # [p] 18 points on its rim in two photos lie 43 to 49 from the pinion's axis
PINION_SPLINES = 26                  # [w] Dana 30
PINION_SEAL = (39.42, 80.26, 14.25)  # [s 5205-5-DBH]
PINION_BEARINGS = {"rear": (34.9, 72.2, 25.4), "front": (30.2, 64.3, 21.4)}      # [d] m203
SIDE_BEARING = (41.3, 73.4, 19.6)    # [e] size of Timken LM501349 / LM501310, which suits the drawing m203; no source names the bearing of this axle
SIDE_BEARING_X = (58.0, 77.6)        # [d] m203
CROWN_BACK, CROWN_BORE = 38.0, 112.0    # [d] m203: x of the face bolted to the case, bore
CROWN_BOLTS = 10                     # [c] p132
DIFF_TEETH, DIFF_MODULE = (10, 16), 3.75     # [e] spider and side gears
CROSS_PIN_D = 17.0                   # [d] m203
HALF_SHAFT_D, HALF_SHAFT_SPLINE_D, HALF_SHAFT_SPLINES = 32.0, 29.5, 27       # [d] m203; [w] Dana 30: 27 splines
HUB_D, HUB_FACE = 134.0, 760.0       # [d] c131; x of the flange's outer face, inside the drum
STUDS, STUD_CIRCLE, STUD_D = 4, 108.0, 12.0     # body/measurements.py: 108 circle; [e] the studs' size
TUBE_R = 33.0                        # [p] outside
TUBE_WALL = 6.0                      # [d] m203
TUBE_END = [(636, 33), (650, 43), (668, 44)]    # [p] x, radius of the swelling for the wheel bearing
TUBE_FLANGE = (668.0, 677.0, 53.0)   # [p] x from, to, half height
WHEEL_BEARING = (35.0, 72.0, 21.46)  # [s RW-507-EVA] sold with its lock ring
COVER_FACE = -38.7                   # [p] z of the joint with the cover, from the axis: 41.5 to the back of its flange, less the sheet.
                                     # The joint stands upright within 0.3 degrees, though the pinion tilts
COVER_BOLTS = [(105, 46), (105, -41), (66.5, -89.5), (66.5, 98), (0, 118)]     # [p] x, y, either side; ten in all [m p209]
COVER_BOTTOM_BOLT = (-9.0, -106.0)   # [p] the lowest one stands off the middle
COVER_EDGE = [(0, 130), (52, 124), (86, 104), (117, 62), (119, 0), (117, -52), (84, -96), (52, -115), (0, -122)]       # [p] x, y
# [p] The cover's shape, from the depth of some 6000 points on it: a flat dome on the passenger's side, and round the crown wheel
# a drum about the axle (x, radius). So the crown wheel stands on the driver's side.
COVER_DOME = (-66.5, -36.0, -3.0, 34.0, 68.0)        # z; centre x, y; half width, half height
COVER_DRUM = [(-9, 103.5), (34, 103.5), (45, 97.5), (60, 84), (75, 67), (90, 50), (97, 41)]
FILLER = (-40.0, -26.0)              # [p] x, y of the plug, on the flat dome
EAR = (101.0, 92.0, -1.0)            # [p] eye for the upper arm: x, y, z from the axle's middle

# === Rear suspension =================================================================================================
LOWER_REAR = (457.0, 205.5, -1284.6)    # [p] car
LOWER_FRONT = (450.0, 195.0, -841.5)    # [p] car
LOWER_WIDTH = 56.0                   # [p]
SPRING_SHARE = .714                  # [p] the spring seat lies this far along the arm from the front; the drawing c135 gives .69
UPPER_LENGTH = 420.0                 # [d] c135, 0.95 of the lower arm; the photos show at least 310
UPPER_WAY = (.55, .04, .834)         # [p] direction, from the axle forwards and outwards
SPRING_AT, SPRING_R, SPRING_WIRE = (453.0, -1158.0), 57.75, 13.5     # [p] car x, z; [s 1-072016] 129 outside, 13.5 mm wire, 315 long when free
SPRING_SMALL = 37.0                  # [p] mean radius of the coil on the lower arm; the maker's photo shows it too
SPRING_Y = (210.0, 440.0)            # [p] lower seat; [e] upper seat
SPRING_TURNS = 7.6                   # [s 1-072016] 103 when pressed solid; standing in the car that leaves the 35 to 40 between coils seen in the photos
SHOCK_LOW = (522.0, 172.0, -1369.0)  # [p] car: middle of the lower eye
SHOCK_STUD_END = -1407.0             # [p] car z
SHOCK_WAY = (-.667, 1.0, .005)       # [p] mean of both sides, which agree to 2 degrees
SHOCK_LENGTH, SHOCK_D = 398.0, 43.0  # half way between its 303 and 492 [s 42040]; [p]
SHOCK_EYES = (16.0, 37.0), (10.0, 32.0)     # [s 42040] bore and length of the lower and the upper one
BAR_D = 14.0                         # [p]
BAR = [(0, 249.9, -1437.7), (47, 248.5, -1428), (81, 247.6, -1396.5), (107, 243.5, -1371.5), (148, 243, -1362.5), (254, 242.5, -1365.5), (321, 240, -1364.5),
       (364.5, 224, -1362.5), (396.5, 197.5, -1360.5), (419.5, 173, -1356), (436, 164, -1339.5), (444.5, 155.5, -1308.5), (446, 151.5, -1248)]
#      [p] car: fitted to 111 points on its middle line in five photos, half of them within 1 mm
BAR_FRONT = (446.0, 156.0, -1047.0)  # [p] car: end of the thinner threaded part under the arm
BAR_BOLTS = [(186.5, -1229.0), (186.5, -1020.7)]     # [p] car y, z: the bolts that hold the bar's brackets inside the arm
BUMP_AT, SADDLE_Y, BUMP_Y = (520.0, -1289.0), 329.0, (333.0, 424.0)     # [p] car x, z and height of the strap on the tube; [e] the rubber above it

# === Rear brakes =====================================================================================================
DRUM_D = 228.6                       # [m] p336, new; 229.4 at most
DRUM_FRICTION = 53.0                 # [s AR6616]; the manual (p. 336) asks for 49 at least
DRUM_EDGE = 696.5                    # [p] x of the open edge
DRUM_BORE = 63.5                     # [s 201112]
SHOE_W, SHOE_ARC, LINING = 44.15, 110.0, 4.8     # [m] p336: width, degrees; lining [e], 3.48 at least with its shoe worn
CYLINDER_BORE = 20.63                # [s 980301] from 1981 on; the manual's 19 (p. 336) is for earlier cars
CYLINDER_Y, ANCHOR_Y = 86.0, -84.0   # [d] c160, from the axle's middle
PLATE_HOLE = (91.0, 183.0)           # [p] inspection hole: radius, degrees from straight ahead over the top
BRAKE_CABLE_IN = (664.0, 209.0, -1242.0)    # [p] car: the handbrake cable enters the back plate
HANDBRAKE_GRIP = (-27.5, 481.1, 109.0), (-22.2, 492.3, 204.5)      # [p] car: middle of the bar's rear and front end, from its edges in six photos (162305, 162322, 162325 and three more), 1 mm
HANDBRAKE_BAR = dict(half=(17.1, 11.3), eave=(7.9, 7.0), ridge=12.5, low=(-8.5, -13.5), ribs=(20, 121.5, 193.0))     # [p] its section is a house with a low roof, wider at the rear: half its width and
                                     # its eaves at both ends, ridge, underside and that of the last 12 at the front, which hang lower, from that middle; ribs, how many and between which z
HANDBRAKE_BUTTON = (7.3, 213.5)      # [p] radius, z of its end
HANDBRAKE_LEVER = [(72.0, -17.0, 470.2, 9.0, 5.0), (36.0, -12.0, 467.6, 9.0, 5.0), (0.0, -8.0, 465.6, 9.0, 5.2), (-30.0, -8.0, 459.0, 9.0, 8.0)]     # [e] z, middle x and y, half width and half
                                     # height of the lever inside its cover's sleeve, which the group "inside" measured in the photos
HANDBRAKE_PIVOT = (-12.0, 443.0, -75.0)     # [p] the boot ends 60 mm behind it; the height is [e]: it has to stay under that cover
HANDBRAKE_FOOT = 407.8, 403.4        # [b] top of what its front foot stands on, the edge of the crossmember, and of the tunnel under the rear one, in models/structure
HANDBRAKE_YOKE = (-6.0, 366.0, -110.0)      # [e] car: where the cables meet under the floor
CABLE_WAY = {      # [p] car: fitted to 21 points in five photos (left) and 19 in four (right), half of them within 1 mm. The photos do not
    # fix how far forward it passes the spring; there it is led clear of it along the lines of sight.
    "left": [(166, 238, -731), (191, 234, -800), (222, 228, -880), (273, 218, -960), (350, 217, -1030), (452, 217, -1072), (516, 214, -1098), (556, 211, -1150), (606, 210, -1205), (664, 209, -1242)],
    "right": [(157, 250, -731), (190, 244, -800), (217, 243, -880), (262, 239, -960), (352, 234, -1030), (455, 226, -1072), (518, 216, -1098), (556, 211, -1150), (606, 210, -1205), (664, 209, -1242)],
}


# === Worked out from the above =======================================================================================
def ratios():
    """Turns of the crankshaft for one turn of the main shaft in each gear."""
    front = TEETH["input"][1] / TEETH["input"][0]
    out = {g: front * TEETH[g][0] / TEETH[g][1] for g in "1235"}
    return {"1": out["1"], "2": out["2"], "3": out["3"], "4": 1.0, "5": out["5"], "R": front * TEETH["R"][0] / TEETH["R"][1]}


FINAL_DRIVE = RATIO_TEETH[1] / RATIO_TEETH[0]


def module(pair):
    """Transverse module that makes a pair fit the distance between the shafts."""
    return 2 * CENTRES / sum(TEETH[pair])


def idler_centre():
    """Where the reverse idler touches both its partners; x is towards the passenger's side, so it lies on the driver's."""
    to_main, to_lay = (REVERSE_MODULE * (n + IDLER) / 2 for n in TEETH["R"])
    y = (to_lay ** 2 - to_main ** 2 - CENTRES ** 2) / (2 * CENTRES)
    return -np.sqrt(to_main ** 2 - y ** 2), y


@lru_cache(None)
def engine():
    """Where the engine stands: its middle main bearing, its direction upwards and forwards, in the car."""
    file = Path(__file__).resolve().parent.parent / "engine/engine.json"
    try:
        found = json.loads(file.read_text())["motion"]["frame"]
        return np.array(found["origin"]) * 1000, np.array(found["y"]), np.array(found["z"])
    except (OSError, KeyError, ValueError):
        return tuple(np.array(ENGINE[k], float) for k in ("origin", "y", "z"))


@lru_cache(None)
def gearbox_frame(level=False):
    """Origin and axes (columns) of the gearbox's frame in the car: x to the passenger's side, y up, z backwards along the shafts.

    It leans with the engine; with level=True its y axis stands upright instead, as for the crossmember."""
    middle, up, way = engine()
    start = middle - BLOCK_REAR * way
    on_line, line = (np.array(v, float) for v in PROPSHAFT)
    line /= np.linalg.norm(line)
    gap = start - on_line
    along = gap @ line                                                    # the joint lies on the line, FRONT_JOINT_S from the block
    joint = on_line + line * (along - np.sqrt(FRONT_JOINT_S ** 2 - (gap @ gap - along ** 2)))
    back = (joint - start) / FRONT_JOINT_S
    x = np.cross((0, 1, 0) if level else up, back)
    x /= np.linalg.norm(x)
    return start, np.stack([x, np.cross(back, x), back], 1)


def lean():
    """Degrees by which the gearbox leans with the engine."""
    a, b = gearbox_frame()[1], gearbox_frame(True)[1]
    return float(np.degrees(np.arctan2(b[:, 0] @ a[:, 1], b[:, 0] @ a[:, 0])))


def gearbox_to_car(points):
    origin, axes = gearbox_frame()
    return origin + np.atleast_2d(points) @ axes.T


def car_to_gearbox(points):
    origin, axes = gearbox_frame()
    return (np.atleast_2d(points) - origin) @ axes


def engine_to_gearbox(point):
    """From the engine's frame: x to the driver's side, y up, z forward from the middle main bearing."""
    middle, up, way = engine()
    return car_to_gearbox(middle + np.stack([np.cross(up, way), up, way], 1) @ np.asarray(point, float))[0]


def pinion_frame():
    """Origin and axes (columns) of the axle casting: x to the driver's side, y up, z along the pinion, tilted nose down."""
    t = np.radians(PINION_TILT)
    return np.array(AXLE_AT), np.stack([[1.0, 0, 0], [0, np.cos(t), np.sin(t)], [0, -np.sin(t), np.cos(t)]], 1)


def pinion_to_car(points):
    origin, axes = pinion_frame()
    return origin + np.atleast_2d(points) @ axes.T


def joints():
    """Centres of the front and rear universal joints, in the car."""
    return gearbox_to_car((0, 0, FRONT_JOINT_S))[0], pinion_to_car((PINION_X, -HYPOID, REAR_JOINT))[0]


if __name__ == "__main__":
    for g, r in ratios().items():
        print(f"gear {g}: {r:.3f}  printed {PRINTED[g]}")
    print(f"axle {FINAL_DRIVE:.3f}")
    front, rear = joints()
    print("angle between crankshaft and gearbox %.2f" % np.degrees(np.arccos(-engine()[2] @ gearbox_frame()[1][:, 2])))
    way = (front - rear) / np.linalg.norm(front - rear)
    print("joints", front.round(1), rear.round(1), "apart", round(np.linalg.norm(front - rear), 1))
    for name, other in (("front", -gearbox_frame()[1][:, 2]), ("rear", pinion_frame()[1][:, 2])):
        print(f"angle in the {name} joint {np.degrees(np.arccos(way @ other)):.1f}")
