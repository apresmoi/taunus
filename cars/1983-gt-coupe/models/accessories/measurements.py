"""Every size and place of the engine's accessories, in millimetres, in one place.

Two frames. ENGINE: x towards the driver's side, y up along the cylinders, z forward, origin on the crankshaft's axis at
its middle bearing, as in models/engine. CAR: the frame of cars/1983-gt-coupe/models/FORMAT.md, but in millimetres. Numbers count in the
engine's frame unless the comment says CAR.

Where a number comes from is noted as
  [m] measured in two or more photos through their solved cameras, [s] measured on the scan, [1] measured in one photo on
  a known plane, [u] measured in the photos from underneath, good to about 15 mm, [c] catalogue, manual or a maker's data,
  [d] proportion of a drawing or product photo with a known size in it, [g] estimated.
"""
import json
from pathlib import Path

import numpy as np

# --- The engine's place in the car (CAR, mm): agreed with models/engine -------------------------------------------------
_engine = Path(__file__).resolve().parent.parent / "engine/engine.json"
ORIGIN = np.array([7.5, 367.5, 1302.5])                                                        # [m] good to 5 mm
AXES = np.array([[.999707, .020083, -.013496], [-.0209, .997769, -.063398], [.012192, .063661, .997897]])   # rows: x, y, z
_u, _, _v = np.linalg.svd(AXES)
AXES = _u @ _v
if _engine.exists():
    _f = json.loads(_engine.read_text()).get("motion", {}).get("frame")
    if _f:
        _o, _a = np.array(_f["origin"]) * 1000, np.array([_f["x"], _f["y"], _f["z"]])
        if np.abs(_o - ORIGIN).max() < 6 and np.degrees(np.arccos(np.clip((_a * AXES).sum(1), -1, 1))).max() < 1:
            ORIGIN, AXES = _o, _a   # follow small corrections, not an outdated build


# The photos from underneath (161857 to 161943) sit askew to those from above. This turn (degrees) and shift (m), applied to the
# cameras of models/photos.py, puts the crankshaft's pulley in line with the belts and pulleys, and header tube 3 on itself.
# With them the crankshaft's centre comes out 3 to 10 mm from its place, without them 14 to 19 mm.
UNDERSIDE = dict(turn=(-1.0517, .2435, -1.1018), shift=(-.01043, -.04207, .00394))
# Photo 162003 has no camera in models/photos.py. This one is fitted to eight places known from other photos, 1 to 2 mm off near the carburettor.
# Metres; the rotation's columns point right, up and back in the car. Lens and size are those of photo 162000.
CAMERA_162003 = dict(like="162000", position=(0.39846, 0.70893, 1.57098), rotation=((0.913824, -0.248223, 0.321420), (0.109722, 0.912934, 0.393081), (-0.391007, -0.323940, 0.861497)))


def to_car(points):
    return np.atleast_2d(np.asarray(points, float)) @ AXES + ORIGIN


def to_engine(points):
    return (np.atleast_2d(np.asarray(points, float)) - ORIGIN) @ AXES.T


# --- What the engine model gives (models/engine/dimensions.json) ----------------------------------------------------------
HEAD_FACE = 213.8 + 1.2       # height of the cylinder head's lower face
HEAD_HALF = 76.0              # x of the exhaust and intake faces
PORT_Y = 262.0                # [m] middle between the flange bolts of the exhaust ports
PORT_Z = [197.0, 90.3, -16.5, -123.5]          # [m] the same, cylinders 1 to 4
CYLINDER_Z = [159.0, 53.0, -53.0, -159.0]
PLUG_Z = [140.5, 34.5, -71.5, -177.5]
PLUG_FOOT, PLUG_ANGLE = (-28.1, HEAD_FACE + 15.0), 42.0        # where a plug's axis enters the chamber, degrees from upright
BLOCK_FRONT, BLOCK_SIDE = 230.0, 104.0

# --- Exhaust headers (tubes in CAR, as seen in five photos) ------------------------------------------------------------------
HEADER_TUBE = 21.0            # [s] radius, 21.3 on tube 2
HEADERS = {                   # [m] centre lines within 1 to 2 mm in the photos; [g] below y 480, where they are hidden
    1: [(-111.8, 628.4, 1477.2), (-133.3, 612.3, 1456.8), (-146.4, 592.9, 1420), (-159.4, 566.7, 1380.3), (-174, 534, 1341), (-190, 496, 1301), (-208, 452, 1245), (-226, 415, 1185), (-236, 395, 1140)],
    2: [(-150, 645, 1388), (-197, 648, 1385), (-235, 639, 1358), (-240, 606, 1310), (-229, 563, 1258), (-221, 520, 1205), (-226, 470, 1165), (-236, 426, 1138)],
    3: [(-129, 615, 1291), (-163, 606, 1343), (-188, 582, 1391), (-225, 557, 1402), (-258, 529, 1383), (-265, 508, 1336), (-266, 490, 1279), (-265, 465, 1221), (-264, 428, 1175), (-261, 394, 1138)],
    4: [(-148, 610, 1175), (-201, 627, 1211), (-263, 615, 1235), (-287, 546, 1219), (-271, 488, 1189), (-264, 447, 1160), (-262, 424, 1138)],
}
COLLECTOR = [(-250, 410, 1140), (-250, 390, 1104), (-250, 372, 1066)]     # [m] entry, neck, face of the flange (CAR), good to 15 mm
COLLECTOR_R = (43.0, 31.0)    # [1]
COLLECTOR_FLANGE = dict(lobe=(-36, -46, -7), reach=58.0, r=45.0, lobe_r=15.0, thick=10.0, hole=11.0)      # [m] one lobe seen in two photos
PORT_FLANGE = dict(bolts=((27.1, -9.9), (-27.1, 9.9)), r=29.0, bolt_r=14.0, thick=10.0, gasket=1.6)       # [m] bolts, (z, y) from the port
PORT_BOLT = 10.0              # [c] catalogue 250: M10; socket heads 16 mm across in the photos

# --- Belts and pulleys ------------------------------------------------------------------------------------------------------------
PLANE_FAN = (320.5, 325.3, 320.8)                             # [m] middle of the three belts along the engine. The fan's at the crankshaft, the water pump, 1 mm, and the alternator, 2 mm: the pump's pulley stands
                                                              # 4.5 mm too far forward on this car (cars/1983-gt-coupe/alignment/measured.json, pulley-water-pump)
PLANE_AC = (338.5, 338.5, 340.0)                              # at the crankshaft [u], the idler and the compressor [m], 1 mm
PLANE_STEER = (357.7, 351.9)                                  # [m] at the crankshaft, from its upper run in five photos, 1.5 mm; at the pump, where it runs in the middle of the pulley
BELT_FAN = dict(top=10.0, bottom=5.4, high=8.0)               # [c] catalogue 260: 10 mm wide, code 391 = 993 mm long
BELT_AC = dict(top=13.0, bottom=7.0, high=9.0)                # [m] A 52 / 1321 printed on it, 13 mm wide
BELT_STEER = dict(top=13.0, bottom=7.0, high=8.5)             # [m] AVX 13 x 1100 printed on it
BELT_LENGTH = dict(fan=993.0, ac=1371.0, steer=1100.0)        # [c] outside, from the codes above; check.py compares them with the loops round the pulleys
CRANK_PULLEY = dict(r=78.5, rear=309.0, r_steer=53.5, front=360.7, hub=27.0, hub_rear=281.2, seat=308.5, bore=18.4)   # [u] rims seen from below: 79 give or take 2 with the cameras of cars/1983-gt-coupe/alignment, and
                                                              # any more would touch the pulley above it; along the engine the belts from above decide; r_steer between its 55 in the photos and the 48 that the belt's length would ask for
WATER_PULLEY = dict(at=(-1.0, 156.0), r=75.5, z=(316.3, 335.1),         # [m] its axis from its rims in seven photos, 3 mm, cars/1983-gt-coupe/alignment/measured.json; the same gives a radius of 77, 2 mm, but 77.5 is all the room above the crankshaft pulley
                    cup=42.5, face=356.2)                                # [m] rims, and the cup that reaches forward to the fan's spacer: photos 151053, 151054, 151056 and 151105 in the dark, 1 mm against the belt
IDLER = dict(at=(116.1, 240.0), r=48.4, z=(326.2, 347.4), lips=(329.0, 344.4), belt_r=47.4)      # [m] outlines of its two lips and the belt between them in five photos, 0.3 to 1 mm
STEER_PULLEY = dict(at=(285.9, 208.6), r=68.4, z=(343.6, 360.1), lean=(.0414, .0169),      # [m] both rims in four photos, 0.2 to 0.8 mm; its axis leans 2.6 degrees
                    hub=[(17.4, 10.9), (17.4, 6.5), (14.5, 5.8), (14.5, 4.6), (17.6, 3.8), (17.6, -1.4), (19.6, -2.6), (21.2, -7.3)], web=(47.8, -7.5), shaft=8.8)      # [m] (radius, height over the front rim) of hub and web, 0.5 mm
COMPRESSOR_PULLEY = dict(at=(-226.4, 277.7), r=71.0, z=(330.8, 348.4), belt_r=70.3)      # [m] both flanges and the belt in three photos, 0.5 mm
ALTERNATOR = dict(at=(-219.3, 79.5), stator_r=63.5, seams=(241.5, 262.0), front=291.0, rear=197.0, lip_r=72.0,
                  pulley_r=33.0, ears=((199.0, 211.0), (283.5, 290.5)), bolt=(-205.0, -8.3), bolt_z=(290.0, 188.0, 167.0))          # [u] two photos, 1 to 3 mm off

# --- Bracket for idler and steering pump (ENGINE; plan outline from the scan seen from above, x and z) ----------------------------
PUMP_BRACKET = dict(top=296.0, wall=12.0,                     # [s] height of its top
                    plate=[(86, 206), (120, 211), (180, 207), (206, 205), (206, 325), (186, 325), (184, 296), (138, 293), (134, 284), (180, 280), (186, 268), (178, 254), (92, 219)],   # [s]
                    window=[(120, 221), (178, 219), (180, 243), (170, 244)],    # [s] shallow window
                    beam=(184.0, 206.0, 200.0, 326.0), beam_deep=26.0, ear=15.0, hinge=(213.4, 263.9),     # [s], hinge bolt [m] three photos, 4 mm
                    ear_outline=[(184, 294), (208, 294), (228, 280), (233, 261), (230, 214), (212, 192), (156, 172), (150, 190), (176, 232), (184, 256)],     # [1] photo 151122
                    foot_z=(188.0, 226.0),                    # [g] on the side of the head, below the valve cover's flange; the arm ends there in the scan
                    idler_boss=(150.1, 266.3), idler_r=24.5, idler_boss_z=(297.0, 319.7),      # [m] round block with its bolt in the middle, four photos, 1 mm
                    lip=(150.5, 272.5, 25.0, 287.0))                                       # [m] end of the arm behind it: middle, radius and rear face, four photos, 1 mm

# --- Water pump (ENGINE) -----------------------------------------------------------------------------------------------------------
WATER_PUMP = dict(hub_z=353.6, hub_r=36.0, bolt_r=22.5, snout_r=24.7, snout=(262.0, 346.5),       # [d] shop photo DOLF615, scaled by the 82 mm bore; [m] its long snout, 1 mm: it runs into the pulley's cup, so the hub sits at the cup's bottom
                  inlet_r=19.0, heater_r=9.0, inlet=112.0)                                 # its inlet ends where the lower radiator hose of models/systems does

# --- Battery (CAR) ---------------------------------------------------------------------------------------------------------------------
BATTERY = dict(x=(-497.0, -322.0), z=(1436.0, 1678.0), y=(578.0, 744.0), lid=768.0,       # [s] rim and lid; [c] 242 x 175 case
               case=(6.0, 5.0, 8.0),                                                       # [m] how far its case is set back under the rim: sides, rear, front; three photos, 2 mm
               lean=(.0155, .0250),                                                        # [s] it leans to the engine and to the front with its tray: rim and lid agree, .3 mm
               posts=((-363.7, 768.9, 1463.3), (-363.0, 764.3, 1650.0)),                   # [m] middle of their tops: plus at the rear, three photos, 0.3 mm; [s] minus at the front
               flaps=(((-389.1, 771.1, 1496.7), (-339.6, 768.1, 1495.8), (-386.6, 828.2, 1500.4)), ((-389.0, 769.5, 1619.9), (-338.5, 765.9, 1618.7), (-383.7, 806.6, 1664.1))),
                                                                                           # [m] terminal covers, both standing open: the two ends of the hinge and the upper corner on the passenger's side, two to four photos, 1 mm
               flap=dict(deep=23.3, corner=25.0, hinge=8.2, slot=(26.0, 32.7)),            # [m] both alike, one the mirror image of the other
               handle=[(-337.7, 1571), (-337.7, 1517.4), (-355.1, 1517.9), (-385.7, 1512.6), (-416, 1511.6), (-439.5, 1515.3), (-465.4, 1520.3), (-478.2, 1520.4), (-476.4, 1563), (-468.4, 1563), (-468.4, 1538),
                       (-466, 1531.5), (-460.5, 1527.3), (-439.5, 1523.3), (-416, 1519.6), (-385.7, 1520.6), (-357, 1525.6), (-349, 1529.5), (-345.3, 1537), (-345.3, 1571)], handle_x=(-477.5, -337.7), handle_z=1566.0,      # [m] its outline from above, two photos, 0.3 mm
               minus_low=5.0,                                                              # [m] how much lower the minus clamp sits on its post, from its bolt in two photos, 2 mm
               block=(-326.0, 773.0, 1436.0))                                              # [s] lump of tape and terminals at the plus clamp
POSITIVE_CABLE = [(-325.6, 773.9, 1426.2), (-326.2, 777.6, 1410.3), (-333.8, 774.9, 1387.8), (-346.1, 770.3, 1373.4), (-360.1, 765.1, 1363.8), (-378.5, 755.7, 1354.8), (-395.6, 745.1, 1347.6),      # [m] CAR: nine points, six photos, 1 mm
                  (-406.7, 733.8, 1344.7), (-412.8, 714.6, 1346.6), (-409, 688, 1344), (-399, 645, 1334), (-376, 602, 1322), (-347, 572, 1312), (-322, 520, 1305), (-291, 452, 1297), (-249, 398, 1287), (-206, 367, 1277), (-171, 353, 1272)]        # [g] from the tenth point on: hidden, over the chassis rail and down to the starter, clear of the models of the other groups
NEGATIVE_CABLE = [(-370.5, 760, 1680), (-374.5, 754, 1687), (-386, 737, 1704), (-390, 700, 1723), (-375, 655, 1730), (-347, 607, 1732), (-325, 551, 1705), (-311, 505, 1659),    # [m] 3 mm
                  (-301, 456, 1607), (-298, 407, 1556), (-275, 372, 1509), (-228, 350, 1470), (-178, 352, 1420), (-138, 376, 1392)]        # [u]
EARTH_BOLT = (-112.0, 20.0, 88.0)                                                          # [u] ENGINE: on the side of the block
CABLE_R = dict(positive=5.0, negative=5.5)                                                 # [m] 10 mm across in the scan

# --- Alternator (ENGINE) -----------------------------------------------------------------------------------------------------------------
ALTERNATOR_BRACKET = dict(plan=[(-104.5, 171), (-104.5, 222), (-143, 236), (-150, 240), (-162, 248.5), (-174, 258), (-178, 268), (-178, 283), (-215, 283), (-213, 211.5), (-192, 209), (-178.5, 184), (-171, 169.5), (-139, 171)],      # [u] (x, z) its outline from below, from x -141 outwards, two photos, 2 mm; in front cut to clear the lower radiator hose of models/systems
                          under=[(169, -13.5), (208, -19), (283, -20)], body=(-216.0, -141.0),      # [u] (z, y) its underside, 4 mm, and between which x
                          foot=(-104.5, 56.0), foot_z=(171.0, 222.0))                      # [g] on the side of the block, above the oil pan's flange
ALTERNATOR_ADJUST = (-196.0, 152.0)                                                        # [g] slot bolt at the top, hidden

# --- Starter (ENGINE): Indiel ------------------------------------------------------------------------------------------------------------
STARTER = dict(at=(-142.6, -46.4), body_r=41.0, front=-54.0, flange=-243.3, nose=-306.0,  # [u] end cover's middle within 12 mm; [d] distance from the crankshaft from the gears; its flange stands on the engine's rear plate (models/drivetrain)
               solenoid=(-187.4, 4.2), solenoid_r=26.0, solenoid_z=(-168.0, -66.0),      # [u] battery stud seen in two photos
               pinion_r=9.5, pinion_teeth=9)                                               # [d] teeth counted in shop photo Z238; [g] diametral pitch 12

# --- Voltage regulator (CAR) ----------------------------------------------------------------------------------------------------------------
REGULATOR = dict(corner=(-507.5, 692.4, 1124.9), down=(.610, -.792, -.018), ahead=(.013, .004, 1.0),      # [m] upper rear corner of its face, on the slope of the inner wing, and the two ways along it: photos 151057, 151059 and 161545, 1 mm
                 size=(77.3, 62.0, 14.0), corners=(10.0, 5.0),                             # [m] face, and depth of the can down to a light seam; its corners above and below
                 block=(14.0, 67.0, 12.5, 18.0),                                           # [m] terminal block: along the slope from and to, how far it stands out to the rear, how far below the face
                 screws=((5.8, 73.0), (57.8, 19.0)),                                       # [m] ahead and down from the corner
                 base=(22.0, [(-1, 5), (18, -4.8), (54, -18), (62, -15), (64, -6), (63, 82), (49, 88), (32, 89), (6, 90), (-1, 84)], ((56, -9.5), (7, 83.5))))      # [1] base plate with its slanted edges where they show in photos 151057 and 151059, there 24 to 36 mm below the face, here 22 because of the inner wing in models/structure; [d] the rest and its two holes from shop photo REAZ12V

# --- Distributor (ENGINE): leans outwards, as its coil boot shows in four photos ---------------------------------------------------------
DISTRIBUTOR = dict(top=(212.0, 243.0, 118.5), axis=(.3717, .9277, .0377),                  # [m] middle of the cap's coil tower, 3 mm off; axis through it and the gear in models/engine,
                   # which leans 21.8 degrees outwards; the coil boot in the photos leans 21.1
                   cap_r=36.0, body_r=35.0, cap_high=52.0, tower_r=23.0, seat=126.6, drop=159.6,      # [d] shop photo GEN4040, scaled by the boots' spacing in the photos
                   gear=(147.8, 82.9, 112.0))                                              # where its gear meets the auxiliary shaft (models/engine)
CAP_BOOTS = {1: ((229.9, 236.9, 131.5), (241.9, 276.0, 126.2)), 3: ((191.2, 249.6, 134.3), (209.9, 289.4, 134.9)),      # [m] ENGINE: bulb and cable end
             4: ((183.0, 240.0, 85.5), (200.6, 276.0, 79.5)), 2: ((228.5, 238.0, 101.5), (246.1, 278.2, 95.4))}         # 3 mm; bulbs of 4 and 2 follow from the cap
MODULE_PLUG = dict(mouth=(249.1, 224.9, 73.6), seam=(243.1, 205.2, 71.3), foot=(228.0, 155.0, 65.3),      # [m] stands beside the cap: top of its rubber boot, its lower edge, four photos, 1 mm;
                   boot=(6.0, 8.3), body=10.7)                                             # [m] radii; [g] it is followed for 20 mm below the boot, from there down to the housing hidden
LEAD_R = 4.5                                                                               # [m] "9 mm" printed on them; the scan gives 4.4 to 4.5
LEADS = {                                                                                  # [m] CAR: first line up to the air filter's rim, by their colour in seven to ten photos, 1 mm;
                                                                                           # second line under the filter and down to the cap, three to four photos, 1 mm, at worst 2.9 mm;
                                                                                           # then moved apart where they crossed each other, up to 3.6 mm and mostly in height
    1: [(-115.9, 705.1, 1416.6), (-135, 723.6, 1404.9), (-149.2, 741.1, 1386.7), (-156.2, 756.9, 1363.4), (-154.9, 770.3, 1337.7), (-144.7, 781.1, 1312.8), (-125.8, 789.2, 1292.4), (-100.8, 794.9, 1278.7), (-73, 799.3, 1271.9), (-44, 799.3, 1272.5), (-16.2, 793, 1278.4),
        (12.5, 790.9, 1292.9), (38.9, 789.5, 1311.6), (63.8, 785.1, 1331.7), (88.4, 776.9, 1351.2), (113.7, 766.4, 1368.6), (141.5, 755.9, 1381.1), (172, 746.7, 1386.6), (202.7, 736.7, 1387.5), (227.5, 718.1, 1393.7), (245.1, 692.1, 1401.9), (247.1, 660.7, 1407.4)],
    2: [(-128.2, 706.6, 1312.3), (-140.5, 725.4, 1304.9), (-147.9, 745.3, 1294.4), (-148.7, 764.9, 1281.3), (-140.6, 782.8, 1268.1), (-124.7, 796.9, 1258), (-103.9, 806, 1251.5), (-80.6, 809.6, 1249.4), (-57.2, 807.8, 1252.5), (-35, 802.3, 1258.5), (-13.8, 793, 1263.6),
        (13.4, 789.6, 1279.5), (38.1, 787.5, 1299.1), (61.8, 782, 1319.2), (85.9, 772.5, 1337.5), (111.4, 760.9, 1351.7), (139.1, 748.5, 1360.8), (168.7, 738, 1365), (198.7, 728, 1366.3), (227, 714.1, 1368.7), (248.1, 691.4, 1372.8), (250.8, 660.8, 1376.4)],
    3: [(-134.6, 705.6, 1198.8), (-146.5, 726, 1191.6), (-151.5, 749.6, 1186.9), (-147.3, 773.7, 1186.8), (-134.5, 794.1, 1192.1), (-116.1, 809, 1199), (-94.9, 817.7, 1207.9), (-72.9, 818.5, 1219), (-51.9, 812.6, 1230.6), (-31.5, 803.1, 1240.9), (-10.5, 792.2, 1248.4),
        (19.4, 785.2, 1261.9), (49.5, 782.6, 1276.3), (78.6, 783.7, 1292.7), (106.3, 784.4, 1310.8), (133.6, 783.4, 1329.7), (160.3, 781.4, 1349.3), (186.4, 776.7, 1369.2), (209.8, 763.2, 1388.2), (224.3, 736.7, 1400.9), (223.7, 704.8, 1409.3), (214.7, 673.5, 1415.6)],
    4: [(-135.8, 718.5, 1112.5), (-131.3, 736.5, 1123), (-125.3, 752.2, 1136.1), (-117.1, 766.5, 1149.6), (-105, 777.3, 1163.5), (-90.5, 785.5, 1176.7), (-74.8, 790.7, 1190.3), (-58.4, 795, 1203.2), (-41.7, 797.6, 1216.2), (-24.6, 796.6, 1228.9), (-4.8, 793.7, 1235.8),
        (22.4, 792.5, 1254.2), (46.7, 792, 1277.1), (70.1, 788.2, 1300.5), (93.8, 784.1, 1323.1), (117.7, 779.6, 1345.5), (142.2, 772.3, 1366.3), (167.9, 762.4, 1385), (192.7, 742.7, 1396.1), (208.7, 713.1, 1393.1), (211.6, 683.3, 1378.3), (205.2, 655.6, 1361.5)]}
LEAD_COMB = [(-36.7, 797.9, 1273.5), (-29.5, 799.8, 1259.6), (-21.5, 797.8, 1244.3), (-15.2, 794.9, 1232.5)]      # [m] CAR: where the black comb holds leads 1 to 4 apart; [1] its direction, photo 151105
COIL_LEAD = [(251, 677, 1397), (250.2, 691.5, 1390.9), (268.1, 702.5, 1386.1), (291.3, 706.4, 1383.3), (326.2, 705.3, 1379), (350.8, 699.5, 1365.8), (366.3, 693.7, 1345.3), (373, 692, 1322), (369.7, 688.5, 1301), (352.9, 678.3, 1278.9),
             (326.1, 670.1, 1252.6), (288.8, 663.1, 1216.7), (250, 664.2, 1196.6), (215.9, 672.4, 1163.2), (186.8, 679.3, 1133.1), (170.4, 697.2, 1101.9), (165.5, 720, 1073.2), (166.8, 741.8, 1048), (173.4, 764, 1029.5),      # [m] sixteen photos, 1 to 3 mm; lifted up to 7 mm over the throttle cable and the ventilation hose, which it crosses
             (186, 782, 1010.5), (190.5, 790, 1001.5), (195.8, 804, 980), (202, 812, 962), (215, 822, 947), (238, 830, 939)]            # [s] seen in photo 161758, 4 mm clear of the wiper motor's cover in models/systems
COIL_LEAD_R = 3.75                                                                         # [m]
VACUUM_HOSE = [(257, 681.8, 1283), (269.4, 684.1, 1295.5), (297.4, 673.3, 1317.4), (302, 655.1, 1347.5), (312.4, 634.8, 1367.9), (320.1, 616.7, 1386.4), (327.5, 597.7, 1402.9), (321.6, 571.8, 1422.2),
               (304.9, 548.9, 1431.2)]                                                     # [m] CAR: from the carburettor's base down to the vacuum unit, eight photos, 1 to 2 mm
VACUUM_HOSE_R = 3.0                                                                        # [m]
MODULE_CABLE = [(306, 827, 965), (313, 835, 985), (320, 832, 990), (350.9, 806.5, 1003.6), (382, 784.7, 1011.5), (413, 768, 1015.7), (440.7, 752.2, 1019.7), (462.4, 732.7, 1019.3), (480.4, 711.8, 1023.5),
                (495.5, 693, 1036), (505.5, 676.6, 1059.6), (507.8, 661.6, 1090.9), (509.5, 641.3, 1126.9), (504, 632, 1154), (485, 630, 1182), (455, 616, 1207), (420.1, 603.9, 1223.9),      # [m] round the brake servo's driver's side, five photos, 1 to 2 mm, then moved up to 9 mm to clear the servo of models/systems;
                (381.4, 591.9, 1255.6), (346.9, 578.2, 1288.8), (318, 578.3, 1321.3), (298.9, 593.2, 1349), (282.8, 606.4, 1362.7), (275.2, 615.3, 1368.6), (267.8, 610.8, 1361.1)]      # [g] the 10 cm beside the servo that no photo shows, over the clutch cable;
                                                                                           # [m] from x 382 on both its edges in five photos, 0.4 mm

# --- Coil (CAR) ------------------------------------------------------------------------------------------------------------------------
COIL = dict(at=(291.0, 832.2, 936.8), axis=(.9996, .0027, .0292), r=27.5, long=107.0)      # [s] cylinder fitted to 1185 faces, 1 mm; terminals face the car's middle
COIL_BAND = (346.5, 370.5)                                                                 # [m] x of the clamp, photo 161758, 1 mm
COIL_FOOT = dict(x=(340.6, 367.0), screw=(355.7, 37.0), bolt=(358.0, 54.0))                # [1] its two ends pressed together, with a screw and the bolt to the shelf (x, distance from the coil's axis): photo 161758, 1 mm

# --- Air filter (CAR): its own frame has z along the lid's normal ----------------------------------------------------------------------------
FILTER = dict(at=(140.8, 849.4, 1316.2), axis=(.0629, .9969, .0472), r=177.5,              # [s] fitted to the lid (2304 faces, 1 mm) and the rim (854 faces, 2 mm)
              lid=[(0, 5.0), (50, 3.6), (70, 0), (90, -2.5), (118, -5.5), (126, -5.2), (133, 0), (155, .8), (160, -1.5), (167, -8), (175, -8.2), (177.5, -10)],   # [s] (radius, height)
              lid_edge=-20.0, rim=-45.5,                                                   # [s] seam; [m] lower edge of the side, six photos, 2 mm
              bottom=-60.0, well=764.5,                                                    # [1] its floor inside that edge, photo 162006, and where it sits on the carburettor (CAR, y); 3 mm: the element leaves no more room, and the valve cover only with a round corner
              hole=(-55.1, 168.2, -37.0, 10.8),                                            # [1] round hole in the side (x, y, z, radius), photo 161611
              bolt=(72.0, 1306.0), wings=((127.0, 1209.0), (53.0, 1386.0), (243.0, 1358.0)), wing_nuts=((67.0, 19.7), None, (-80.0, 12.5)),      # [s] CAR x and z; [1] how the two wing nuts stand, degrees, and how far their wings reach; the third is a hexagon nut
              element=(126.5, 157.0, 56.5))                                                # [c] 253 and 314 mm across, 62 mm high before the lid squeezes it: Wega WR-400
# Its inlet, in a frame of its own: x to the mouth, y to the rear, z square to its top face
INLET = dict(plane=(-.1837, .1351, 20.8), start=(165.0, -100.0), turn=-32.0,               # [s] top face in the filter's frame, height = a x + b y + c, 1 mm; where x starts, and its direction in degrees
             front=[(-35, 55), (-10, 54.6), (29, 53.3), (75, 51.3), (111, 49), (140, 45.3), (153, 43), (169, 39.3), (175, 36.5)],      # [m] (x, distance) of the flange's edge, photos 151019, 151122 and 161655, 3 mm
             rear=[(-35, 48), (-13, 49), (38, 57), (97, 59), (140, 56), (172, 48), (175, 47)],      # [m] photo 161642 at the height of the seam, 3 mm
             seam=-21.5, bottom=-36.0, mouth=(175.3, -.025),                               # [m] mouth from four photos, 2 mm: its height, and its x = a + b y; the seam goes on from the housing's rim
             sides=([(4.5, -20.3), (7.5, -9), (11, -3), (17, 0)], [(1.2, -20.3), (2.4, -8), (6.4, -3), (13, 0)]),      # [s] upper half behind and [m] at the mouth: (distance from the flange's edge, height)
             floor=([(4.5, -22.7), (6.5, -30), (10, -34.5), (16, -36)], [(1.2, -22.7), (2.3, -29), (6.3, -34.5), (11.3, -36)]),      # [g] lower half behind, [m] at the mouth
             grooves=(9.0, 55.0, 100.5), groove=(-38.0, 41.0, 2.5))                        # [s] their x; [m] ends, [s] depth

# --- Carburettor (CAR; it stands level) --------------------------------------------------------------------------------------------------------
CARB = dict(barrels=((174.0, 1268.0), (216.0, 1268.0)), bore=34.0,                         # [m] second throttle shaft, middle between the studs; [g] 42 mm between them; [c] Solex EIES 34, two barrels
            shaft_y=690.0, shaft_z=(1304.0, 1198.0),                                       # [m] rear end; [g] front end
            stud=(28.4, 18.0),                                                             # [m] nuts at (244, 694, 1250), three photos, and (245, 693, 1286), two photos, 5 mm: so far from the barrels, x and z
            base=(672.0, 679.0, 686.5),                                                    # [m] tops of manifold, spacer and flange, photos 162003 and 162006, 2 mm
            pad=[(254.5, 1232), (254.5, 1290), (240, 1303), (189, 1324), (150, 1318), (135, 1300), (135, 1232)],      # [m] outline of the spacer (x, z): front and driver's side; [g] the rest
            top=746.0, cover_top=762.0, horn=782.0,                                        # [m] seam and top of the cover; the horn ends at the filter's bottom
            bowl=[(166, 1360), (224, 1360), (240, 1298), (150, 1298)], nose=(179.0, 222.0, 1376.0, 1384.0), nose_y=(747.5, 761.5),      # [m] front corners, photos 162003 and 162006, 3 mm; ends and height of the nose above them; [g] rear corners
            plug=(198.5, 755.0, 1384.0), power_valve=(198.0, 696.0, 1367.5), pump=(158.3, 719.0, 1338.0),       # [m]; the pump by its seam, z 10 mm
            pump_pin=(146.0, 711.6), pump_lever=[(141.9, 709.3), (146.9, 709.3), (151.4, 702.7), (154.8, 702.1), (156.3, 699.4), (160.7, 696.0), (162.9, 690.4), (160.3, 690.4), (157.0, 696.0), (149.2, 697.4), (146.6, 702.1)],      # [1] x and y, photo 162006, 1 mm
            pump_rod=(693.1, (147.5, 153.9, 161.4, 168.0)),                                # [1] height; ends of its nut and of its spring
            choke=(129.6, 733.1, 1199.0), choke_r=20.7, choke_ear=26.8,                    # [m] middle and flange of its water cover from the setting marks on it, dome, screw in its ear: photos 161614 and 161812, 1 mm
            choke_necks=[[(118, 747, 1190), (113, 754, 1184), (112.3, 755, 1165)], [(135, 722, 1187), (147, 708, 1189), (154, 698, 1188)]],      # [m] where its two hoses start, three photos, 3 to 5 mm
            lever_pin=(196.0, 692.0, 1195.0), slot_pin=(195.0, 700.0, 1205.0), idle_screw=(240.0, 698.0, 1232.0), mixture_screw=(133.0, 683.0, 1290.0))      # [m], the last one [g]: no photo shows it
THROTTLE_CABLE = dict(end=[(195.8, 692.3, 1194.1), (218.7, 666.4, 1190.4), (243.1, 643.2, 1186.3), (267.3, 622.0, 1186.1)],      # [m] CAR: socket on the lever's ball, sleeve and spring, four photos, 1 mm
                      loop=[(280, 609, 1189), (298, 594, 1200), (315, 588, 1222), (318, 605, 1252), (303, 632, 1268), (283, 650, 1262), (272, 663, 1247)],      # [g] hidden: it has to come round from its holder
                      holder=(265.0, 666.0, 1234.0),                                       # [m] screw of the black holder, three photos, 2 mm
                      sheath=[(262, 667, 1232), (250.2, 669.3, 1205.1), (250.4, 679.8, 1166.5), (252.0, 690.8, 1128.9), (253.5, 712.2, 1094.5), (256.2, 731.3, 1057.6), (257.2, 750.2, 1020.1)])      # [m] back to its flange at the bulkhead, three photos, 1 mm, then moved 2 mm clear of the brake servo in models/systems

# --- Intake manifold (ENGINE) --------------------------------------------------------------------------------------------------------------------
INTAKE = dict(ports=[118.0, 25.0, -64.0, -142.0], port_y=257.0, face=76.0, runner=26.0,    # [m] first and last from tubes fitted to the edges of their runners in two and four photos, 4 to 7 mm; third from its rear edge; [d] second. models/engine has taken them over
              bolts=[(295.0, 144.5), (240.0, 148.0), (295.0, 64.0), (255.0, -9.0), (298.0, -70.0), (257.0, -104.0), (301.3, -177.0), (258.0, -175.0)],      # (y, z) [m] nos. 1, 3, 5 and 7, 1 to 5 mm; [1] no. 2; [d] the others
              nose=(253.0, 160.0),                                                         # (y, z) [m] the flange reaches 12 mm beyond this in front, two photos
              flange=9.0, stud=(136.6, 258.0, (-159.0, -163.0, -181.0)),                   # [m] stud that holds the dipstick's tube: it points to the rear out of a boss on the last runner; z of the boss, of its nut and of its tip, three to four photos, 1 mm
              runners=[[(108, 253, 102), (130, 253.3, 87.7), (150, 253.4, 74.7), (168, 253.5, 62), (190, 254, 42), (206, 254, 12)], [(108, 257, 23), (150, 257, 8)],      # [m] the first and the last up to x 165, 1 to 3 mm; [g] into the box under the carburettor
                       [(108, 258, -64), (132, 260, -55), (158, 260, -40)], [(108, 262.7, -127), (130, 267.5, -112.5), (152, 271, -98.7), (172, 268, -78)]])

# --- Fuel pump (ENGINE) ----------------------------------------------------------------------------------------------------------------------------
FUEL_PUMP = dict(rim=(222.5, 17.6, 157.9), rim_r=35.0, plate=(27.0, 43.9), cup=(12.3, 31.6), bottom=16.1,      # [u] rim of the cup underneath; above it the edge of the flange, below it the cup's edge and bottom (height, radius): four photos, 1 to 2 mm;
                 holes=((216.4, 169.4), (228.5, 146.4)), screws=(35.0, 54.0),              # [u] x and z of the two sunk screws in the cup; radius and first angle of the six in the flange
                 flange=(190.0, 84.0, 168.0), ears=21.0,                                   # [u] x and z, 4 mm; [d] height and bolts, from the drawing on p. 261. Its seat on the block of models/engine stands there
                 lever=[(194, 76), (158, 72), (139, 71), (125, 69.5), (116, 70), (115, 74), (117, 76.4), (129, 76.4), (139, 78), (158, 80), (194, 84)], lever_z=(160.5, 169.5),      # [d] x and y; it lies under the auxiliary shaft's eccentric, from models/engine
                 pipes=((216.4, -11.9, 115.0), (193.5, 12.9, 232.3)))                       # where the hoses of models/systems begin: the one from the tank [u] in two photos, 5 mm, the other [g]
FUEL_HOSE = [(405, 566, 1574), (368.6, 577.3, 1545.3), (357, 594.7, 1505.8), (354, 602, 1463), (354, 606, 1424), (358.5, 632, 1394), (354, 661, 1371.5), (343, 692, 1362.5), (318, 721, 1363),
             (285.5, 741, 1367), (250, 752.5, 1372)]                                       # CAR: [m] in nine photos, 1 to 2 mm; first point from models/systems
FUEL_HOSE_R = 6.3                                                                          # [m]

# --- Crankcase ventilation (ENGINE) ------------------------------------------------------------------------------------------------------------------
VENT = dict(separator=dict(at=(113.0, 122.5, -15.0), long=95.0, wide=50.0, deep=36.0, shallow=26.0, stub_r=13.0, outlet_r=10.0, outlet=15.0,      # [d] ENGINE: its socket in the block, manual fig. 99, 15 mm; sizes from there and from catalogue p. 279, 10 mm;
                           turn=20.0),                                                     # [g] hidden on this car: it leans like the distributor beside it and is turned so that the measured hose meets its outlet
            valve=(322.3, 657.4, 1330.1), axis=(.519, .848, -.108), valve_r=10.9, green=(-8.6, 3.2),      # [m] CAR: green cylinder fitted to 14 edges in four photos, 0.5 mm; its visible part along the axis
            lower=[(300.8, 625.8, 1335.1), (284.3, 604.8, 1336.5), (269, 585.6, 1333.3), (257.9, 563.3, 1322.9)], lower_r=13.1,      # [m] both its edges in four photos, 0.5 mm; hidden from there to the separator
            upper=[(337.3, 688.5, 1324.7), (342.1, 709.0, 1317.6), (333.2, 717.9, 1305.3), (324.5, 712.7, 1288.6), (311.1, 703.2, 1272.7), (298.4, 691.6, 1262.5), (293.4, 676.7, 1241.5), (291.4, 657.7, 1240)], upper_r=8.4,      # [m] two photos, 1 to 3 mm
            wing=[(323.3, 630.9, 1346.5), (327.2, 636.3, 1342.1)], screw=[(327.1, 638.3, 1327.3), (329.6, 627.9, 1332.4)])      # [m] cross bar and barrel of the lower clamp's screw, two to five photos, 1 mm
BREATHER = dict(stub=[(98.6, 769.5, 1457.1), (94.1, 774.7, 1450.8), (91.2, 780.5, 1447), (90, 787.8, 1445.6)], path=[(94.1, 774.7, 1450.8), (96, 772.5, 1453.5), (101.7, 765.9, 1461.5), (111.7, 761, 1471.1), (123.8, 758.8, 1479.1), (136.7, 758.6, 1486.5), (149.8, 759.8, 1494)], r=12.3, bore=8.0)      # [m] CAR: three photos, 0.5 mm; [g] the bent stub in the filter's floor that it sits on, hidden
LIFTING_EYE = dict(outline=[(125, 300), (124.7, 314), (126.8, 330), (131.7, 348), (139, 361), (150, 367), (161, 361), (169, 348), (174, 330), (175.5, 312), (174, 300), (166, 293.5), (156, 290)],      # [m] ENGINE (z, y): front, foot and lower edge of its hole, photo 161658; [g] its top under the air filter
                   hole=(150.0, 333.0, 13.5, 20.0), thick=4.0)                             # [m] thickness, photo 151120
SERVO_STUB = [(249, 633.3, 1279), (257, 635.8, 1282.3), (291, 645, 1296.5)]                    # CAR: hexagon and fitting for the brake servo's vacuum hose: [m] photo 162003 with the end of the hose in models/systems

# --- Water pump, filter, dipstick, senders (ENGINE) --------------------------------------------------------------------------------------------------
OIL_FILTER = dict(at=(98.0, 84.0, -95.8), r=46.5, long=134.0, lean=(1, .07, 0), edge=7.0)   # [m] sides, end and the stripes printed on it, in photos 161611, 161614, 161615 and 162003, 2 to 4 mm; its lean anywhere from 0 to 7 degrees; [c] the Wega WO-300 listed for this car is 93 x 130 mm
DIPSTICK = dict(handle=[(189.5, 733, 1098.6), (193.3, 747.3, 1098.8), (193.6, 763.6, 1097.6), (191.8, 779.5, 1091.2), (193.5, 795.0, 1088.0), (204, 800.2, 1093.2), (217.0, 795.0, 1096.4), (218.5, 786.5, 1095.6), (206.3, 775.9, 1094.6)],      # [m] CAR: flat strip, three photos, 0.4 mm
                flat=(.266, -.189, -.945), strip=(8.0, 1.6),                               # [m] the way its broad side faces; [d] section
                tube=[(191.3, 368.0, -175.7), (183.5, 320, -171.5), (167, 252, -169.7), (148, 144.5, -169.6), (134, 75, -167), (118, 4, -160)])      # [m] collar; tube down to y 145 in four photos, 1 mm; [g] the rest
OIL_SENDER = dict(at=(110.0, 286.0, -216.0), axis=(1, -.129, -.047), neck=(-6.0, 15.0, 4.9), flange=(15.0, 20.0, 24.5), can=(48.0, 57.0, 19.4),      # [m] its axis, and along it from `at`: thread, flange, can with its dome, each with a radius; four photos, 1 mm, its height 3 mm
                  tip=(191.4, 277.5, -215.8), boot_r=4.6)                                  # [m] end of the rubber boot, which leans
OIL_TEE = dict(block=((77.0, 104.0), (279.0, 293.0), (-222.4, -208.2)), arm=(89.5, 286.0, -215.3), lean=(-.04, .745, -.665))      # [m] ENGINE: T-piece, corners in photos 161614 and 161615, 1 to 4 mm; its second arm points up and to the rear, to where the pink wire starts
OIL_SWITCH = dict(hex=(26.8, 33.3, 18.0), end=(39.5, 46.5),                                # [m] small switch on that arm: hexagon from and to, width; ends of its insulator and of its plug, photos 161611 and 161615, 2 mm
                  wire=[(87.5, 321, -247.5), (80.3, 331.6, -237.4), (80.2, 344.8, -233.3), (77.9, 354.6, -229.8), (71.8, 367.6, -227.4), (63.4, 375.1, -226.9), (49.1, 376.2, -230.1), (37.6, 371.1, -236.7), (33.5, 359.9, -242.4), (37.4, 346.7, -243.4)])     # [m] pink wire, four photos, .2 mm; its loop moved up to 3 mm, so that it lies on the valve cover of models/engine and not in it
TEMPERATURE_SENDER = (68.5, 190.0, -112.0)                                                 # [d] side of the block, above the oil filter: manual p. 115

# --- Air conditioning compressor (ENGINE): Nippondenso 6P148 --------------------------------------------------------------------------------------
COMPRESSOR = dict(body_r=57.0, z=(147.0, 303.0), seam=228.0,                               # [s] body top y 335 to 338; ends seen from above
                  lugs=[(-279.6, 345.3, 183.0), (-281.0, 347.0, 282.5), (-152.3, 308.9, 184.0), (-152.3, 308.9, 281.0)], lug_wide=20.0,       # [m] the outer two from their threaded holes, 1 to 3 mm, the inner two from the bolts in their brackets
                  suction=dict(x=-164.0, y=327.0, z=(192.0, 268.0), r=14.0), discharge=dict(x=-243.0, y=352.0, z=(196.0, 252.0), r=13.0, necks=(220.5, 247.5), neck_r=13.5),      # [s] the two tubes on top; [m] the two necks under the outer one, photos 161549 and 161627, 2 mm
                  screws=[(-178.8, 341.0, 215.2), (-178.8, 341.0, 249.0), (-222.0, 343.0, 215.0), (-222.0, 343.0, 249.0)],    # [s]
                  switch=dict(at=(-245.3, 368.3, 256.9), axis=(.312, .564, .764), steps=(15.6, 23.6, 36.3), r=(14.7, 12.1), hex=14.0),      # [m] pressure switch on the discharge tube: ends of its axis in two and four photos, .5 mm; steps and widths from photo 161549
                  clutch_front=372.0, plate_r=60.0)                                       # [m] clutch
AC_BRACKET = dict(foot_x=-82.0, foot=(236.0, 282.0), z=(195.0, 291.0),                     # [g] frame below, hidden
                  lug=(-156.3, 306.9), tab_r=13.2,                                         # [m] ENGINE: middle and radius of the rear bracket's round end, two photos, 1 mm
                  rear=dict(z=(167.5, 173.0), x=(-110.5, -105.0), long=38.0, y=(287.0, 314.0), bolt=(300.0, 189.0)),      # [m] angle behind the compressor: its two legs, their upper edge and bolt, 2 mm; [g] lower edge
                  front=dict(z=(291.5, 297.5), bend=(-124.0, 294.5), end=(-78.0, 261.0), top=(321.0, 317.0, 275.0), low=(292.0, 288.0, 236.0)))      # [m] strip in front of it: upper edge from two photos, 1 to 2 mm; [g] lower edge, foot on the head
SUCTION_HOSE = dict(r=9.6, path=[(-160, 700, 1389), (-164, 695, 1351), (-175, 687, 1314), (-189, 679, 1278), (-203, 674, 1243), (-212, 672, 1205), (-213, 673, 1167), (-206, 674, 1115),      # [s] CAR, 0.3 mm
                    (-194, 678, 1100), (-165, 683, 1071), (-126, 687, 1048), (-81, 691, 1038), (-7, 694, 1022), (67, 696, 1025), (153, 698, 1035), (200, 698, 1040), (250, 694, 1046), (300, 695, 1054), (343, 701, 1060), (386, 699, 1062), (429, 700, 1062), (450, 703, 1059), (471, 706, 1053), (493, 708, 1043), (514, 710, 1027), (536, 704, 1010)])       # [m] behind the brake servo from models/systems, seven photos, 1 to 2 mm
DISCHARGE_HOSE = dict(r=11.0, pipe=[(-239, 726, 1476), (-240, 727, 1462), (-245, 726, 1448), (-252, 718, 1438), (-259, 706, 1430)],     # [m] CAR
                      path=[(-265, 694, 1424), (-279, 668, 1409), (-292, 636, 1392), (-305, 602, 1386), (-318, 566, 1397), (-320, 514, 1448), (-324, 459, 1495), (-326, 400, 1536), (-319, 381, 1605), (-317, 380, 1678), (-307, 381, 1750), (-276, 416, 1798), (-250, 482, 1792)])     # [m] to y 566, then [g] hidden: the shortest way to the condenser that clears the models of the other groups
DRIER = dict(ends=((459.7, 642.6, 1484.7), (561.7, 767.6, 1485.4)), r=33.8, can=(-6.0, 138.0),      # [s] CAR: cylinder fitted to 1211 faces, 1 mm; [m] where the can ends on it, 2 mm
             sleeve=(0.0, 69.5, 35.0), plate=((0.0, 34.0), (-5.0, 57.3), 2.0, 69.5),       # [m] bracket: sleeve from and to, radius; double plate at its side, across and along the can: four photos, 1 mm
             # its head, in a frame at the second end: x up along the top face, z out of the can
             block=((-4, 17), (-12, 13), (-15, 6)), end=((-15, -3), (-8, 12), (-10, 6)),   # [m] corners in two photos, 1 to 4 mm
             glass=(5.5, 0.3, 15.4, 10.3),                                                 # [m] sight glass, five photos, 1 mm
             nut=((17.1, -1.8, 1.0), (36.0, -8.6, -1.3)), elbow=((-19.0, 5.7, -1.7), (-29.0, 9.5, -1.0), (-33.5, 16.0, .5)))      # [m] fittings of the two lines, three photos, .5 mm
DRIER_PIPE = [(524, 797, 1471), (513, 796, 1455), (510, 786, 1436)]                        # [s] CAR
CONDENSER_LINE = dict(pipe=[(582, 760, 1499), (590, 744, 1506), (588, 730, 1515), (579, 716, 1531)],      # [s] CAR
                      hose=[(566, 700.5, 1547), (550, 684, 1560), (529, 665, 1562), (506.5, 648, 1564), (488.5, 626, 1574.5), (473, 608, 1593), (460, 593, 1620), (450.5, 584, 1640), (439.5, 575, 1652), (429.5, 566.5, 1668), (421.5, 559, 1686), (417, 550.5, 1703),      # [s] beside the expansion tank, along the line of sight of photos 151112, 151107 and 151053, 5 mm; moved up to 11 mm clear of that tank in models/systems
                            (392, 536, 1723), (365, 522, 1740), (335, 509, 1753), (304, 499, 1766), (276, 490, 1784)])      # [g] hidden: the shortest way to the condenser that clears the models of the other groups
LIQUID_HOSE = dict(r=8.1, path=[(519, 764, 1380), (522, 748, 1337), (526, 734, 1292), (530, 723, 1247), (530, 714, 1201), (530, 708, 1155), (527, 703, 1108), (525, 695, 1062), (520, 680, 1010), (505, 655, 975)])        # [s] 0.4 mm; last two [g]
CONDENSER = dict(x=(-243.0, 243.0), y=(429.0, 681.0), z=(1781.0, 1803.0),                  # [1] CAR: its fins fill the grille in photo 161833, but not above y 681; lower edge and passenger end through the slots under the bumper in photo 161839,
                 end=22.0, rows=8, pitch=5.0)                                              # 10 mm; [g] the other end, as wide to that side; depth between radiator (1775 in the scan) and grille; number of tubes

# --- Electrics (CAR) ----------------------------------------------------------------------------------------------------------------------------------
FUSE_BOX = dict(cover=[(528.6, 860.0), (558.5, 859.8), (557.6, 946.2), (526.8, 946.6)], skirt=[(526.6, 857.6), (560.6, 857.4), (560.0, 949.0), (524.8, 948.8)], y=(797.8, 813.3),      # [m] corners (x, z) of the clear cover's top and of its lower edge, and their heights: photos 161719 and 161727, .5 mm
                base=[(525.2, 954.7), (535.5, 964.4), (542.0, 968.2), (548.6, 966.7), (566.2, 954.5), (567.8, 951.4)], base_y=(781.0, 795.0),      # [m] front end of the black box, the rear one is its like; [g] height of its foot, on the panel in the scan
                screws=((542.3, 852.3), (541.2, 958.6)), screw_y=(797.0, 812.0),           # [m] on white spacers
                sockets=((870.2, 9.6), (882.1, 9.3), (893.9, 9.8), (943.8, 10.2)), socket_x=501.4,      # [m] middle and width of the four plugs along the car, .5 mm; their outer ends
                blades=((905.8, 513.5), (918.6, 515.1), (930.9, 516.4)), blade_y=793.5)    # [m] bare tongues: z and outer end
FUSE_COVER = dict(outline=[(497.0, 945.6), (528.5, 963.2), (544.4, 969.4), (565.3, 957.5), (574.1, 863.3), (556.2, 841.9), (539.1, 846.9), (505.4, 858.4)],      # [m] CAR (x, z) of the black cover: corners in three or four photos, 1 to 3 mm, one behind 6 mm
                  inner=[(497.0, 807.4, 945.6), (505.4, 806.5, 858.4), (528.5, 821.2, 963.2), (539.1, 821.9, 846.9)],      # its top is folded along the last two of these points: height of the half with the wires
                  outer=[(528.5, 821.2, 963.2), (539.1, 821.9, 846.9), (565.3, 818.3, 957.5), (574.1, 818.0, 863.3)],      # and of the other half; [s] agrees to 2 mm
                  rim=[(498.0, 944.2), (505.3, 858.2)], low=795.3)                         # [m] rim over the plugs; lower edge of the walls, two photos, 4 mm: they stand on the box
FUSES = [(867.6, "hazard lights, cigar lighter, interior lamp", "balizas, encendedor de cigarrillos, luz interior"), (879.0, "instrument lighting", "iluminación de instrumentos"),       # [m] z, and what the cover says
         (891.3, "number plate and rear side lights", "luz de patente y de posición traseras"), (904.9, "front side lights", "luces de posición delanteras"),
         (917.8, "horn, heater fan", "bocina, ventilador de calefactor"), (930.7, "reversing lights, wiper motor", "luz de retroceso, motor limpiaparabrisas"), (942.6, "indicators, brake lights", "luces de giro y de freno")]
HEADLAMP_RELAY = dict(x=(613.5, 646.0), y=(701.5, 766.0), z=(1123.5, 1192.7), plate=615.5,      # [m] CAR: rim and back of its can, which opens towards the engine, and the plate in it: photos 161704 and 161708, .3 mm
                      strap=(732.0, 751.5, 1208.7), screw=(742.0, 1203.0),                 # [m] y from and to, front end; screw (y, z)
                      angles=((748.4, 1168.8, 1186.2), (739.6, 1130.0, 1147.4)),           # [m] brass angles that hold the fuses, y and z from and to; [1] the rear one
                      fuses=((737.0, 1172.4), (735.0, 1182.0), (728.0, 1133.0), (728.0, 1143.0)),      # [m] middles of the front two, (y, z); [1] of the rear two
                      spades=((755.9, 1138.2), (755.0, 1147.9), (747.1, 1160.0), (741.1, 1163.4), (730.6, 1162.9), (725.7, 1176.7), (721.9, 1186.6)))      # [m] the first three, .1 mm; [1] the others
HORNS = ((-276.0, 482.0, 1842.0), (276.0, 482.0, 1842.0))                                  # [g] not visible in any photo; drawing p. 196

# --- Kept where the photos have them (ENGINE) -----------------------------------------------------------------------------------------------
# Until 26 December 2026 models/engine had the engine lean 1.1 degrees more and its crankshaft 7 mm further to the driver's side. What was measured in the
# car above is written in the engine's frame of that time. What stands beside the engine is put into the frame of now here, so that it stays where the photos
# and the scan show it. What is screwed into the engine or turns with it goes along: manifolds, distributor, starter, senders, water pump and their pulleys.
_then_origin = np.array([14.833, 366.85, 1305.82])
_then_axes = np.array([[.99911, .03904, -.01575], [-.0401, .99644, -.07417], [.0128, .07474, .99712]])


def stay(x, y, z):
    return to_engine(np.array([x, y, z]) @ _then_axes + _then_origin)[0].round(1).tolist()


def _way(v):
    """A direction, with the same length."""
    return tuple((np.asarray(v, float) @ _then_axes @ AXES.T).round(4).tolist())


def _plan(points, y):
    """An outline (x, z) at the height y."""
    return [(p[0], p[2]) for p in (stay(x, y, z) for x, z in points)]


def _by(z, *at):
    """Lengths along the engine, moved like the place at (x, y)."""
    return tuple(round(v + stay(*at, v)[2] - v, 1) for v in z)


_x, _y = IDLER["at"]
IDLER.update(at=tuple(stay(_x, _y, 336.8)[:2]), z=_by(IDLER["z"], _x, _y), lips=_by(IDLER["lips"], _x, _y))
PLANE_AC = PLANE_AC[0], *_by(PLANE_AC[1:2], _x, _y), *_by(PLANE_AC[2:], *COMPRESSOR_PULLEY["at"])
_x, _y = STEER_PULLEY["at"]
_l = _way((*STEER_PULLEY["lean"], 1))
STEER_PULLEY.update(at=tuple(stay(_x, _y, 360.1)[:2]), z=_by(STEER_PULLEY["z"], _x, _y), lean=(round(_l[0] / _l[2], 4), round(_l[1] / _l[2], 4)))
PLANE_STEER = PLANE_STEER[0], *_by(PLANE_STEER[1:], _x, _y)
_x, _y = COMPRESSOR_PULLEY["at"]
COMPRESSOR_PULLEY.update(at=tuple(stay(_x, _y, 339.6)[:2]), z=_by(COMPRESSOR_PULLEY["z"], _x, _y))

_B = PUMP_BRACKET
_top = stay(150, _B["top"], 265)[1]
_x0, _, _z0 = stay(_B["beam"][0], 283, _B["beam"][2])
_x1, _, _z1 = stay(_B["beam"][1], 283, _B["beam"][3])
_B.update(top=_top, plate=_plan(_B["plate"], 296), window=_plan(_B["window"], 296), beam=(_x0, _x1, _z0, _z1), hinge=tuple(stay(*_B["hinge"], 260)[:2]), ear_outline=[tuple(stay(x, y, 318)[:2]) for x, y in _B["ear_outline"]],
          idler_boss=tuple(stay(*_B["idler_boss"], 308)[:2]), idler_boss_z=_by(_B["idler_boss_z"], *_B["idler_boss"]), lip=(*stay(*_B["lip"][:2], 287)[:2], _B["lip"][2], *_by(_B["lip"][3:], *_B["lip"][:2])))

_A = ALTERNATOR
_x, _y = _A["at"]
_A.update(at=tuple(stay(_x, _y, 245)[:2]), seams=_by(_A["seams"], _x, _y), front=_by((_A["front"],), _x, _y)[0], rear=_by((_A["rear"],), _x, _y)[0], ears=tuple(_by(v, _x, _y) for v in _A["ears"]), bolt=tuple(stay(*_A["bolt"], 230)[:2]), bolt_z=_by(_A["bolt_z"], *_A["bolt"]))
_B = ALTERNATOR_BRACKET
_B.update(plan=_B["plan"][:2] + _plan(_B["plan"][2:], -10), under=[tuple(stay(-190, y, z)[:0:-1]) for z, y in _B["under"]], body=tuple(stay(x, -10, 230)[0] for x in _B["body"]))
ALTERNATOR_ADJUST = tuple(stay(*ALTERNATOR_ADJUST, 280)[:2])

_C = COMPRESSOR
_x, _y = -222, 280
_C.update(z=_by(_C["z"], _x, _y), seam=_by((_C["seam"],), _x, _y)[0], lugs=[tuple(stay(*p)) for p in _C["lugs"]], screws=[tuple(stay(*p)) for p in _C["screws"]], clutch_front=_by((_C["clutch_front"],), _x, _y)[0])
for _t in ("suction", "discharge"):
    _s = _C[_t]
    _x, _y, _ = stay(_s["x"], _s["y"], 230)
    _s.update(z=_by(_s["z"], _s["x"], _s["y"]), x=_x, y=_y)
_C["discharge"]["necks"] = _by(_C["discharge"]["necks"], -243, 352)
_C["switch"].update(at=tuple(stay(*_C["switch"]["at"])), axis=_way(_C["switch"]["axis"]))
_B = AC_BRACKET
_dx, _dy, _ = (np.array(stay(-130, 300, 230)) - (-130, 300, 230)).round(1).tolist()
_r, _f = _B["rear"], _B["front"]
_B["lug"] = tuple(stay(*_B["lug"], 230)[:2])
_r.update(x=tuple(round(v + _dx, 1) for v in _r["x"]), y=tuple(round(v + _dy, 1) for v in _r["y"]), bolt=(round(_r["bolt"][0] + _dy, 1), _r["bolt"][1]))
_f.update(bend=(round(_f["bend"][0] + _dx, 1), round(_f["bend"][1] + _dy, 1)), top=(*(round(v + _dy, 1) for v in _f["top"][:2]), _f["top"][2]), low=(*(round(v + _dy, 1) for v in _f["low"][:2]), _f["low"][2]))

FUEL_PUMP.update(rim=tuple(stay(*FUEL_PUMP["rim"])), holes=tuple(_plan(FUEL_PUMP["holes"], 2)), pipes=tuple(tuple(stay(*p)) for p in FUEL_PUMP["pipes"]))
OIL_FILTER["at"] = tuple(stay(*OIL_FILTER["at"]))
