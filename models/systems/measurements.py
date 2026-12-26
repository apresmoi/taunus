"""Every size of the exhaust, fuel, brake, pedal, cooling, heater, wiper and washer parts, in one place.

Millimetres, in the car's axes (see ../FORMAT.md): x to the driver's side, y up, z forward, origin on the road midway
between the wheels. A path is a list of points along the middle of a pipe or hose.

Where a number comes from is noted as
  [s] measured on the photographic scan of the engine bay, good to about 3 mm
  [p] seen in two or more photos with solved cameras, good to 5 mm unless it says otherwise
  [1] read off one photo next to something measured
  [M] workshop manual with its page          [c] parts catalogue with its page
  [d] proportion of a drawing                [w] the web            [a] given by the engine accessories group
  [e] an estimate: hidden on this car, or nothing better was found

The underside photos needed care. The rear ones (162540 to 162614) are 0.5 to 0.9 degrees off in the website's photos/cameras.json,
and four of them were taken with zoom (162552 at 2x; 162556, 162559 and 162602 at 3x). They were solved again together, so that
the front tyres stand where body/measurements.py has them and the rear axle where the drivetrain group has it. The front ones
(161857 to 161943) carry the shift that front/measurements.py found, (-4.5, 18, 13).
"""

# === Exhaust ==========================================================================================================
PIPE = 50.8                                   # [p] 2 in outside: 48 to 53 in the fits
HEADER_FLANGE = dict(at=(-250.0, 372.0, 1066.0), way=(0, -.43, -.90), across=(-.61, -.78, -.12), half=58.0)     # [a] good to 15 mm
FRONT_PIPE = [(-250, 372, 1066), (-249, 353, 1026), (-170, 197, 850), (-185, 175, 645), (121, 192, 368), (149, 207, 236)]     # [p] good to 10 mm
FRONT_PIPE_BENDS = [45, 100, 72, 90]          # [p] radii of the bends
# Front silencer: an oval can. (middle of the front and rear rim, half width, half height, degrees its passenger's side is higher)
FRONT_SILENCER = dict(front=(151.6, 215.9, 240), rear=(138, 215.9, -105), half=(79, 56), roll=-1.0, power=2.16)      # [p] both ends in five photos from behind, half of 90 points within 1.4 pixels; its length in 161900 and 161903, 15 mm
MIDDLE_PIPE = [(84, 202, -100), (65, 188.2, -188), (83.8, 181.8, -864.8), (257, 227, -1092)]        # [p] from the front silencer to the joint: outlines in six photos, half of 72 points within 1.7 pixels
MIDDLE_PIPE_BENDS = [185, 221]                # [p]
MIDDLE_STUB = (55.5, 62.0)                    # [p] the silencer's own piece of pipe, slotted, into which the middle pipe is pushed: across, long
BRAZED_RING = -704.9                          # [p] z of the copper coloured joint in it
JOINT = dict(at=(257.0, 227.0, -1092.0), way=(-.459, -.107, .881), bolt=(-.887, .05, -.458), half=37.0)      # [p]; which way from the middle its visible bolt lies [p], how far [1]
REAR_PIPE = [(257, 227, -1092), (353.6, 281.8, -1179.9), (301.5, 467.2, -1176.2), (239.9, 479.4, -1350.7), (219.1, 318.2, -1410.7), (548, 299, -1624)]      # [p] over the axle; its highest part, 20 mm
REAR_PIPE_BENDS = [75, 60, 60, 90]            # [p]
REAR_SILENCER = dict(front=(567.4, 319.1, -1640), rear=(594.1, 377.1, -2050), across=122.4)       # [p] fitted to its outline in four photos
TAIL_PIPE = [(590, 346, -2030), (580, 341, -2060), (538, 332, -2086), (527, 336, -2132)]     # [p] outlines in four photos, 5 mm: it leaves the silencer low and turns at once towards the tip that the body group has
# Both hangers are a rubber cylinder between a bracket on the body and a hook on the exhaust [c 172, views B and C].
HANGER_RUBBER = (40.0, 32.0)                  # [p] across, long: seen from behind in 162552, 162602, 162611 and 162614
MIDDLE_HANGER = dict(rubber=(152, 180, -648), hook=(136, 161, -627), floor=201.0)              # [p] in the same photos, 3 mm: beside the middle pipe; floor of the structure group
REAR_HANGER = dict(rubber=(588, 457, -2010), hook=(590, 424, -2050), floor=495.0)              # [e] hidden in every photo; between the silencer's end and the structure group's rear rail
ELBOW_CLAMP = dict(at=(-181.5, 180.5, 690), way=(.07, .10, .99))               # [1] band clamp and yellow bracket beside the elbow
ELBOW_BRACKET = [(-222, 170, 688), (-212, 158, 705), (-120, 163, 735), (-72, 200, 772)]     # [e] its far end, on the gearbox [c 172, view A]

# === Fuel =============================================================================================================
TANK_LITRES = 54.0                            # [w] lacapitalmdp.com on the Taunus coupe, and what shops give for a new tank; only used to check the shape
# The tank is a lower and an upper pressing with a flange between them. Its driver's side slants, to pass under the rim of the spare wheel well.
# Flange, seen from above: (x, z) of its corners as if they were sharp, and their radii. Order: front driver's, front passenger's, rear passenger's, rear driver's.
TANK_FLANGE = [(18, -1482), (-655, -1482), (-655, -2062), (-144.4, -2062)]          # [p] driver's edge at eight places from z -1564 to -2036 in 162544, 162516 and 162526, 10 mm; front and passenger's edge 15 mm; the skirt hides the rear edge: 20 mm, from the way the straps climb to it in 162526
TANK_CORNERS = [85, 230, 80, 60]              # [p], [p], [e], [e]
TANK_FLANGE_LEFT = [(-1482, 283), (-1564, 292), (-1636, 300), (-1699, 306.5), (-1776, 310), (-1842, 316.5), (-1901, 327), (-1958, 338), (-2010, 346), (-2062, 352)]     # [p] height of the driver's edge: (z, y); laid 4 lower beside the well, which it would touch otherwise
TANK_FLANGE_RIGHT = [(-1482, 337), (-1700, 350), (-2062, 373)]        # [p] height of the passenger's edge
TANK_FLOOR = dict(y=266.0, front=63.0, passenger=185.0, rear=60.0, driver=57.0)     # [p] flat part of the bottom: its height, and how far it lies inside the flange
TANK_RISE = [(-1700, 0), (-1740, 5), (-1840, 19), (-1934, 46), (-1970, 55), (-2004, 66), (-2023, 81), (-2062, 91)]       # [p] how much higher the bottom lies towards the rear: (z, height), along both straps
TANK_TOP = 515.0                              # [e] 15 mm. Between the measured floor and sides the tank and its neck then hold 50 of the 54 litres; higher would lift the boot floor to the level of its raised sides
# How far the upper pressing lies inside the flange on its front, passenger's, rear and driver's side, at a height above the flange or, from 300 up, above the road.
# [d] slopes from the drawing [c 169]; the driver's side goes round the spare wheel well and the passenger's side round the rail, as the structure group has them.
TANK_WALL = [(12, 19, 19, 19, 43), (24, 22, 23, 22, 60), (36, 24, 27, 24, 71), (55, 26, 32, 26, 82), (440, 31, 43, 31, 95), (458, 32, 62, 32, 98), (470, 33, 84, 33, 100), (479, 35, 102, 35, 102), (499, 37, 105, 37, 105), (510, 45, 112, 45, 113)]
TANK_CORNER_TOP = [(440, 193), (479, 330)]    # [e] radius of its front corner on the passenger's side grows with height, for the rail crosses above it: (height, radius); the drawing shows it cut off as much
TANK_STRAPS = (-187.0, -545.0)                # [p] x of their middles
TANK_STRAP_W = 37.0                           # [p]
SENDER = (-330.0, 394.0, -1511.0)             # [d] c169: in the front wall, above the flange
FILLER = [(-585, 398, -1992), (-630, 412, -1980), (-671, 446, -1960), (-706, 533, -1931), (-785, 685, -1862), (-806, 728, -1848)]       # [e] from the tank round the rail, through the hole in the boot floor, to behind the flap that body/ has at z -1840
FILLER_D, FILLER_CAP_WAY = 52.0, (-.86, .50, .06)                              # [e]
FUEL_HOSE_D = 14.0                            # [p] about 14 outside; printed "Fuel injection hose SAE J30R9 5/16"
# The catalogue has steel pipes along the car. This car has two rubber hoses, tied up with wire on the passenger's side.
SUPPLY_HOSE = [(-318, 414, -1481), (-315, 411, -1448), (-302, 391, -1352), (-294, 369, -1243), (-287, 343, -1125), (-284, 317, -1029), (-286, 298, -966), (-291, 281, -914), (-300, 257, -853),
               (-313, 234, -771), (-324, 199, -707), (-329, 192, -677), (-342, 193, -611), (-379, 190, -461), (-387, 190, -407), (-389, 190, -363), (-384, 190, -275), (-355, 188, 0), (-351, 189, 320),
               (-339, 181, 696), (-333, 180, 761), (-322, 180, 801), (-303, 178, 839), (-276, 176, 871), (-234, 172, 901), (-194, 169, 917), (-152, 166, 927), (-21, 165, 940), (43, 167, 953),
               (73, 170, 964), (100, 174, 979), (138, 182, 1013), (156, 189, 1039), (168, 197, 1067), (183, 217, 1127), (188, 243, 1198), (186, 266, 1270), (184, 286, 1335), (188, 311, 1374), (196, 337, 1388), (206, 350, 1395), (218, 364, 1406),
               (233, 372, 1418)]     # [p] z -950 to 800: fitted in four photos within 1.3 pixels, moved up to 15 mm where the structure group's floor and rail need it. Over the axle, and from z 800 under the engine, [e], laid clear of its neighbours;
               # its last 45 mm to the pump [p] in 161906 and 161932, 5 mm
RETURN_HOSE = [(460, 602, 1545), (434, 583, 1515), (412, 571, 1499), (392, 562, 1493), (376, 557.5, 1493), (363, 557, 1492), (346, 549, 1491), (326, 508, 1497), (303, 450, 1503), (274, 406, 1500),
               (257, 382, 1491), (245, 362, 1484), (223, 330, 1465), (207, 319, 1436), (196, 309, 1405), (181, 296, 1372), (170, 278, 1338), (166, 253, 1298), (170, 220, 1196), (173, 195, 1113), (169, 180, 1061), (160, 174, 1030),
               (150, 172, 1011), (126, 169, 977), (103, 166, 956), (77, 165, 939), (48, 164, 927), (-16, 163, 914), (-169, 163, 899), (-210, 163, 888), (-240, 163, 875), (-276, 163, 853),
               (-299, 163, 832), (-317, 164, 807), (-330, 164, 779), (-339, 165, 738), (-344, 165, 683), (-350, 172, 341), (-361, 172, -13), (-376, 169, -200), (-397, 177, -398), (-396, 187, -485),
               (-394, 191, -562), (-388, 192, -616), (-377, 193, -669), (-369, 198, -699), (-357, 223, -740), (-350, 234, -767), (-330, 257, -856), (-319, 298, -927), (-312, 325, -1009),
               (-314, 354, -1127), (-318, 386, -1300), (-322, 399, -1376), (-342, 412, -1448), (-350, 415, -1483)]     # [s] at the filter, [p] over the front rail, where its print is legible in 161957 and 162000, 3 mm, and past the steering rack (z 1477 to 1350), 1 cm; along the floor as the other hose; crossing under the engine and over the axle [e]
FUEL_CLIP = (-306, 250, -823)                 # [p] one of Ford's clips still holds the supply hose
FUEL_TIES = [-361, -29, 267, 790]             # [p] z of the wires that tie both hoses together
FILTER = dict(at=(423.4, 572.0, 1608.7), way=(.63, .29, -.72), length=70.0, across=39.0, flange=48.0)      # [p]
FILTER_PORTS = dict(carburettor=((409, 571, 1587), (405, 566, 1574)), pump=((446, 603, 1572), (437, 597, 1561)), tank=((465, 604, 1553), (458, 601, 1543)))  # [s]
PUMP_HOSE = [(437, 597, 1561), (430, 592, 1553), (414, 587, 1530), (400, 584, 1514), (385, 582, 1499), (369, 577, 1482), (356, 569, 1465), (342, 557, 1450), (322, 542, 1446), (292, 517, 1466), (262, 476, 1520), (232, 425, 1566), (213, 405, 1558), (210, 404, 1534)]  # [p] over
               # the front rail to z 1446: 151122, 161655 and 161957, 3 mm; then [e] to the pump's front stub [a]

# === Brake hydraulics =================================================================================================
SERVO = dict(at=(376.9, 688.3, 1130.0), way=(.0128, .2869, .9579))             # [s] its axis leans 16.7 degrees
# Outline of the servo: (distance along the axis from "at", radius). 243 across the band, 230 the front shell. The manual's 175 (p. 334) is an older, smaller one.
SERVO_LINE = [(-36.5, 0), (-36.5, 84), (-33.5, 92.5), (-29, 99.5), (-24, 105), (-17.5, 111), (-7.5, 117), (-4, 121.5), (8, 121.7), (12, 118.5),
              (15, 115.3), (50, 115), (58, 113.6), (63, 110), (66.5, 104), (68, 95), (72.5, 74), (77, 57), (79, 40), (79, 0)]      # [s]; its flat back [p] from its outline in five photos and the nuts on it
MASTER_FLANGE, MASTER_END = 80.0, 268.0       # [s] along the servo's axis
MASTER_STUD = 44.7                            # [p] either side, across the car
MASTER_BORE = 20.6                            # [M 335]
RESERVOIRS = dict(front=(388.2, 800.0, 1319.0), rear=(388.1, 772.5, 1236.4), way=(-.050, .998, .040))     # [s] on the axis of each, level with its cap's lower edge
RESERVOIR_LINE = dict(body=[(-51, 17), (-40, 30), (-28, 35.2), (-22, 30.8), (-15, 34.5), (0, 35.8)], cap=40.6, cap_from=6.0, cap_to=27.0, top=33.5)       # [s] radii
FRONT_OUTLET, REAR_OUTLET = (402.8, 769.4, 1374.3), (454.2, 757.4, 1285.3)     # [p] ends of the pipe nuts
REAR_ADAPTER = (416.0, 760.7, 1286.6)         # [p] middle of the brass adapter
CHECK_VALVE = dict(at=(424, 640, 1207), way=(.0128, .2869, .9579), out=(441, 654, 1231))      # [p] black elbow low on the driver's side
VACUUM_HOSE_D = 22.0                          # [s]
VACUUM_HOSE = [(441, 654, 1231), (466, 669, 1231), (489, 675, 1240), (499, 682, 1262), (503, 682, 1283), (495, 679, 1299), (474, 673, 1316), (446, 665, 1328),
               (417, 655, 1331), (382, 650, 1329), (347, 646, 1317), (318, 644, 1302), (292, 643.5, 1296), (264, 642, 1291)]      # [s] to x 417, then [1] along its line in 162000 to the hexagon on the manifold [a]
BRAKE_PIPE = 4.76                             # [M 336] 3/16 in
# Control valve 81BR-2B382-B: a flat casting that lies parallel to the inner wing. Its own axes start at "at": forward, up along the wing, away from the wing; its flat face lies at 0 of the last.
VALVE = dict(at=(500.0, 662.0, 1380.0), up=(.703, .711, 0), thick=21.0,       # [p] 25 corners in 161642, 161647 and 161713, 1 to 3 mm
             outline=[(-24, -72), (-7, -72), (-7, -55), (15, -55), (15, -34.5), (8, -34.5), (8, -21), (16, -21), (16, -6.5), (9, -6.5), (9, 1), (16, 1), (16, 21), (-17, 21), (-17, 0), (-11, 0), (-11, -21.5), (-32, -21.5), (-32, -43), (-24, -43)],
             block=[(20, 0), (28.5, 0), (41.5, -18.5), (38, -22), (20, -22)], block_x=(-8.0, 24.0), step=[(20, 0), (24.5, 0), (36, -17), (33, -21), (20, -21)],        # [p] the block with the round plug: (up, away), and its narrower rear end
             plug=(2.2, 38.8, -14.8), limiter=(-31.0, -11.5), switch=(-8.0, -9.5),        # [p] plug; axes (up, away) of the pressure limiter for the rear wheels and of the switch
             strap=dict(x=(-70.0, 10.0), y=(-26.0, 1.0), z=-28.6, hole=(-54.0, -12.7, 5.0), rivet=(-33.0, -12.7)), wing=43.0)       # [p] the strap that carries it and runs out behind it, 5 mm; [e] how it stands on the wing
FRONT_CIRCUIT = [(403, 769.4, 1374.3), (424.6, 772, 1369.7), (443, 772.5, 1365.5), (459, 773.2, 1367.2), (470.4, 776, 1374), (475.5, 777.5, 1386), (476, 773.5, 1409), (475.5, 772, 1430), (475, 758, 1439), (474.2, 730, 1441), (472, 709, 1438),
                 (469, 690, 1433), (469.5, 672, 1431), (474, 655, 1433), (476, 636, 1434), (474.5, 619, 1430), (473, 614.5, 1421), (473.5, 619, 1413), (474, 626.5, 1403)]    # [p] four photos, median half a pixel
REAR_CIRCUIT = [(453.5, 755.5, 1285), (473, 753.5, 1284.5), (488, 754.5, 1285.7), (497, 754, 1291), (503, 759, 1304), (505, 768, 1321), (498, 770, 1342), (492, 772, 1365), (491, 780, 1388), (492.5, 782.5, 1406), (490, 772, 1418), (485.5, 756, 1420), (477, 738, 1424),
                (466, 719, 1428.5), (471, 700, 1428.5), (481, 685, 1429), (489, 674, 1431.5), (498, 666, 1432), (505.5, 661.5, 1428.5), (510, 662, 1421), (512.5, 666, 1412), (513, 668, 1398)]    # [p] four photos, median half a pixel
PIPE_LEFT_FRONT = [(530, 676, 1362), (528.5, 674.5, 1340), (526, 671, 1326), (525, 668, 1315), (522, 665, 1310), (516, 661, 1308), (505, 652, 1305), (493, 645, 1303), (472, 643, 1301), (451, 644, 1297), (430, 645, 1296),
                   (423, 645, 1295), (409, 648, 1291), (381, 651, 1286), (374, 650, 1285), (362, 642, 1282), (354, 631, 1284), (349, 612, 1282), (346, 592, 1276), (343, 570, 1273), (340, 548, 1270),
                   (339, 532, 1262), (338, 517, 1251), (339, 509, 1241), (339, 502, 1231), (344, 496, 1221), (348, 494, 1217), (358, 490, 1209), (380, 486, 1197), (430, 492, 1188), (470, 510, 1182),
                   (496, 526, 1177), (514, 526, 1173), (524, 512, 1172), (525, 492, 1172)]     # [p] from the valve across the front rail to its hairpin beside the engine and 4 cm down again, in five photos, 5 mm; then behind the crossmember to the wheel arch [e]
PIPE_RIGHT_FRONT = [(530.5, 676, 1404.5), (531.5, 677.5, 1413), (537, 688, 1424), (543.5, 697, 1437), (549, 698, 1453), (552.5, 698.5, 1465), (557, 700, 1470), (559.4, 719.3, 1458), (566.5, 737.8, 1447.7), (578.3, 752.9, 1435), (589, 765.8, 1414.6), (595.3, 772.9, 1386.7),
                    (593.6, 768.7, 1354.8), (588.3, 754.7, 1323), (581.8, 735.1, 1294.5), (562.9, 714.1, 1280.6), (546.7, 687.2, 1279.6), (523.7, 667.5, 1280), (492, 656, 1283), (476, 641, 1284), (443, 632, 1286), (424, 624, 1282), (404, 607, 1271),
                    (388, 589, 1257), (378, 581, 1248), (364, 573, 1236), (355, 569, 1227), (350, 564, 1216), (345, 557, 1198), (342, 553, 1179), (340, 551, 1158), (338, 551, 1131), (337, 554, 1103),
                    (335, 558, 1083), (330, 565, 1057), (326, 570, 1046), (321, 575, 1036), (310, 583, 1025), (300, 588, 1019), (289, 592, 1015), (277, 596, 1013), (258, 599, 1011), (230, 602, 1011),
                    (202, 603, 1011), (139, 601, 1011), (-51, 594, 1012), (-129, 592, 1011), (-319, 588, 1018), (-368, 587, 1023), (-408, 587, 1030), (-429, 598, 1032), (-441, 597, 1038),
                    (-447, 594, 1043), (-469, 584, 1064), (-485, 566, 1086), (-497, 554, 1109), (-507, 538, 1129), (-514, 520, 1149), (-525, 492, 1172)]     # [p] the loop above the wing, over the loom, in nine photos, 1 to 2 mm, and on across the front rail to (387, 588, 1256), in six, 5 mm; then along the bulkhead and down as the manual's p. 351 to 353 tells it [e]
PIPE_REAR = [(495, 624, 1338), (493, 625, 1331), (488, 626, 1327), (477, 630, 1319), (471, 631, 1316), (438, 643, 1312), (410, 648, 1309), (389, 648, 1308), (376, 650, 1307), (362, 647, 1307),
             (352, 637, 1308), (349, 623, 1306), (345, 589, 1303), (344, 575, 1300), (342, 563, 1297), (339, 544, 1289), (338, 533, 1282), (336, 522, 1274), (336, 513, 1265), (335, 505, 1254),
             (334, 497, 1243), (333, 488, 1224), (333, 477, 1199), (329, 435, 1087), (327, 421, 1055), (325, 405, 1024), (322, 391, 1000), (320, 375, 976), (310, 318, 897), (308, 288, 862),
             (314, 254, 846), (325, 216, 828), (334, 196, 812), (337.8, 191, 780), (336.7, 191, 700), (335.7, 191, 600), (334.6, 190, 480), (334.3, 190, 360), (334.9, 190, 250), (338.3, 191, 150),
             (347.6, 191, 50), (361.5, 191, -60), (375.8, 191, -200), (382.9, 190, -330), (385.2, 190, -460), (384.7, 190, -590), (383.5, 191, -670), (382.6, 195, -712), (379, 210, -765),
             (379, 222, -805), (379, 229, -825), (379, 238, -844), (378, 255, -873), (378, 272, -895), (377, 296, -921), (374, 375, -991), (373, 400, -1015), (372, 427, -1047), (372, 454, -1088)]     # [p] from the valve to its hairpin in five photos, 5 mm; [e] down the bulkhead; [p] along the inner side of the driver's centre rail in 162602, as far as z -842; then beside the rear rail to the hose [e]
PIPE_UNION = 806.0                            # [p] z of the union in the rear pipe, at the open end of the rail: the knob in 162602 [M 353], good to 60
PIPE_GROMMET = -460.0                         # [M 353] x where the right pipe leaves the engine bay through a rubber grommet; place [e], where it meets the structure group's inner wing
PIPE_CLIPS = [-185.0, 200.0]                  # [p] z of the clips that hold it in the rail
REAR_HOSE = [(372, 454, -1088), (373, 447, -1113), (373, 442, -1120), (374, 406, -1168), (371, 379, -1201), (366, 362, -1219), (360, 351, -1231), (349, 334, -1247), (337, 319, -1264)]     # [e] hidden in every photo; its lower end [p]
AXLE_PIPE_LEFT = [(337, 319, -1264), (337.5, 316, -1274), (338, 316, -1284), (341.6, 315.2, -1303), (344.9, 304.7, -1318), (352, 296, -1324), (385, 288, -1325), (566, 293, -1329), (598, 300, -1338), (612, 328, -1346), (632, 356, -1330), (660, 366, -1304), (676, 366, -1291)]   # [p]
AXLE_PIPE_RIGHT = [(676, 372, -1283), (655, 374, -1296), (628, 356, -1340), (604, 312, -1352), (585, 289, -1332), (566, 286.5, -1331), (491, 285, -1331), (385, 281.5, -1326), (228, 277, -1326.5), (209, 281, -1327), (178, 304, -1328), (135, 337, -1333),
                   (107, 372, -1342), (60, 421, -1345), (0, 428, -1345), (-70, 419, -1345), (-120, 360, -1347), (-160, 306, -1347), (-184, 288, -1345), (-260, 290, -1331), (-492, 304, -1322), (-585, 308, -1322),
                   (-603, 316, -1322), (-619, 336, -1321), (-640, 360, -1312), (-676, 366, -1291)]    # [p] both tubes and the clip at the cover's bolt; over the casting [1]
FRONT_HOSE_BRACKET = (525.0, 492.0, 1172.0)     # [e] agreed with the front group, which makes the hoses from here to the calipers
SERVO_BELLOWS = [(-101, 0), (-101, 9), (-99, 14), (-88, 17.5), (-74, 19), (-49, 20), (-48, 23.5), (-37, 23.5), (-37, 0)]      # [p] round the push rod: its rear end and its collar in three photos
SERVO_STUDS = (46.3, 49.5)                    # [p] two photos: either side of its axis and above it; the lower pair [d] c153
# Two strips of steel on edge, bent to a U, hold the servo to the bulkhead [c 153, fig. 29]. x of the middle of both arms, middle of the front bar along the servo's axis, z at the bulkhead, how much the arms climb to the rear and how much lower than the bar they start.
SERVO_BRACKET = dict(x=(315.5, 441.9), along=-38.6, z=1003.5, rise=.14, drop=1.8, foot=30.0, high=19.0, thick=3.0)      # [p] the upper one in five photos, 2 mm; the lower one [d], its inner bolt seen where that puts it

# === Pedals ===========================================================================================================
PEDAL_RADIUS, PUSHROD_RADIUS = 296.0, 67.0    # [M 334] from the pivot to the foot and to the servo's rod
PEDAL_PIVOT = (686.0, 888.0)                  # y, z: where those two radii, the pads and the servo's axis meet
BRAKE_PAD, CLUTCH_PAD = (318.0, 428.0, 742.0), (405.0, 438.0, 722.0)           # [p] middles, seen in three photos, 15 mm in depth
PEDAL_PAD = (57.0, 58.0)                      # [p] width, height
ACCELERATOR = dict(top=(206, 487, 722), foot=(214, 416, 694), width=34.0)      # [1] its corners in two photos from nearly the same place, laid at the depth of the other pads
ACCELERATOR_PIVOT = (270.0, 728.0, 973.0)     # [e] lever on its bracket at the bulkhead [c 139], beside the wiper motor's recess and below the big grommet of ../wiring
THROTTLE_CABLE = [(270, 758, 956), (268, 751, 972), (264, 748, 988), (259, 748.5, 1004), (257, 750, 1020)]          # [e] cabin end; [a] the flange where it leaves the bulkhead, measured in three photos, 2 mm

# === Cooling ==========================================================================================================
# Radiator and shroud lean: their bottom stands further forward, about parallel to the fan. Their sizes are given as if they stood
# upright; cooling.py then turns them about the line y, z of LEAN_AT. Things whose real place is known are marked "real".
LEAN, LEAN_AT = 3.7, (750.0, 1716.0)          # [p] degrees, good to 0.7: 19 tubes of its core seen through the slots under the bumper in 161833 and 161839, their front edge at z 1773 to 1783 at y 432 to 401; the shroud's edge in 162014 and 161655 says 4.3
RADIATOR = dict(half=262.0, z=(1716.0, 1766.0), top=[(0, 772), (190, 772), (222, 757), (262, 748)], tank=46.0, core=(318.0, 726.0), foot=264.0, foot_z=(1716.0, 1758.0))     # [s] top tank; the lower tank [e] so that it takes the hose's end
RADIATOR_TUBES = dict(pitch=10.13, one_at=2.8, z=(1725.0, 1757.0))           # [p] pitch, place across the car and front edge from those two photos, 0.4 pixel; their rear edge [e]
RADIATOR_RIBS = [40, 5, -30, -66, -102, -138, -172, 158, 190]                  # [s] x of the ribs across the top tank
RADIATOR_CAP = dict(at=(86.5, 797.0, 1737.0), r=33.0, ears=39.0)               # [s]
RADIATOR_INLET, RADIATOR_OUTLET = (-187.0, 742.0, 1716.0), (155.0, 297.0, 1732.0)     # real: [s]; [p] end of the lower hose, just where the shroud hides it
SHROUD = dict(half=252.0, z=1705.0, ring_z=1634.0, y=531.0, r=236.0, low=264.0, cut=((100, 1634), (236, 1663)), cut_right=((-152, 1634), (-200, 1688)))       # [s] an arch round the fan, fitted to the arc seen from above; its rear edge recedes (x, z) towards both sides
# Below the arch it goes straight down on either side, and its depth runs out towards the bottom: height and z of the rear edge.
SHROUD_SIDE = dict(x=215.0, edge=[(645, 1656.5), (600, 1659.5), (560, 1661), (538, 1662), (515, 1663), (503, 1665), (480, 1667), (464, 1670), (443, 1674), (411, 1679), (357, 1690), (316, 1698), (262, 1706)])       # [p] driver's side: 162014 and 161655 agree within 2 mm; the passenger's side is taken as its mirror image [e]
FAN = dict(at=(7.2, 543.8, 1617.2), way=(.0122, .0637, .9979), back=1648.1, spacer=45.0, z=(1666.5, 1704.5), across=400.0, hub=118.0, blades=6)   # [a] middle of the water pump's pulley, its axis, and z of its face; [p] radius of the spacer, and z of the fan from the spacer's front: photos 151053, 151054, 151056, 1 mm; blades from a shop photo [w]; size [e]: it has to clear the steering belt and the radiator
UPPER_HOSE_D, LOWER_HOSE_D = 41.5, 40.0       # [s]; [p]
UPPER_HOSE = [(-41, 722, 1600), (-45, 732, 1601), (-57, 743, 1601), (-82.5, 757, 1605), (-119, 778, 1610), (-150, 781, 1625), (-171, 764, 1648), (-184, 746.5, 1681), (-187.5, 742, 1700)]       # [s] residual 1 mm
LOWER_HOSE = [(-89, 480, 1549), (-115.5, 447.5, 1567), (-147, 289, 1594), (16.6, 272.5, 1600.5), (101.6, 298.8, 1639.4), (184.8, 347, 1671.4), (163, 310, 1704), (155, 297, 1732)]    # [p] outlines in six photos, median 1 mm; its end at the pump [a]
LOWER_HOSE_BENDS = [28, 70, 90, 100, 34, 30]
THERMOSTAT_FLANGE = (-42.3, 645.0, 1517.4)    # [e] hidden in every photo: on the front face of the engine group's cylinder head, below the ear that holds the valve cover's front bolt and beside the belt cover
THERMOSTAT_BOLT = (-19.0, 18.0)               # [e] its upper bolt from the middle, to the driver's side and up; the lower one lies opposite
THERMOSTAT_NECK_D = 33.5                      # [e] outside, so that it passes between belt cover and compressor belt, 36 apart, and into the hose
THERMOSTAT_NECK = [(-42.4, 646.0, 1533.0), (-43, 652, 1555), (-48.5, 685, 1584.5), (-46.5, 706, 1593.6), (-44, 725, 1599)]         # [e] up to the hose's end [s]
HEATER_NIPPLE = [(-54, 674, 1575), (-70, 679, 1581), (-80, 689, 1582), (-87, 706, 1571)]         # [e] feed of the heater, up to its hose's end [s]
OVERFLOW_TANK = dict(x=(453.0, 575.0), z=(1578.0, 1697.0), y=(634.0, 795.0), hole=(512.0, 1637.0), hole_r=15.0)        # [s]; its bottom [e]. No cap on this car
OVERFLOW_HOSE = [(118, 764, 1737), (140, 767, 1737), (180, 769, 1741), (220, 765, 1753), (270, 756, 1764), (330, 756, 1760), (395, 768, 1736), (447, 789, 1695), (490, 806, 1654), (508, 803, 1639), (512, 775, 1637)]   # [s]

# === Heater ===========================================================================================================
HEATER_PLAN = [(78, 868), (78, 960), (28, 979), (-45, 1013), (-100, 1033), (-205, 1062), (-226, 1090), (-289, 1049), (-289, 1000), (-300, 986), (-500, 955), (-524, 940), (-526, 868)]     # [s] outline (x, z) from above
HEATER_TOP = [(-526, 805), (-500, 823), (-460, 847), (-420, 854), (-340, 861), (-260, 865), (-100, 865), (-58, 858), (-20, 820), (20, 776), (78, 710)]      # [s] (x, y) at its back, z 868
HEATER_FALL = [(-526, 0), (-260, .01), (-100, .03), (-58, .155), (78, .17)]      # [s] x, how much that edge falls per mm towards the front
HEATER_BOTTOM = 640.0                         # [s]
BLOWER = dict(at=(-417.0, 738.0, 967.5), way=(-.155, 0, .988), plate_r=102.0, dome_r=(55.0, 41.0), dome=30.0)    # [s] on the case's front, which is turned by 9 degrees; radius of the dome at its foot and at its face
BLOWER_WHEEL = dict(across=150.0, long=62.0)  # [d] c47
HEATER_CORE = dict(plate=(-257.5, 1069.5), way=(-.545, .838), long=168.0, thick=50.0, y=(652.0, 848.0))    # [s] it stands diagonally: middle of its cover plate (x, z) and the way it slides out; how far it reaches in [d] c47
CORE_STUBS = ((-279, 826, 1085), (-262, 672, 1080))     # [s] upper and lower
HEATER_PIPE_D = 17.0                          # [s] both rigid pipes measure 15 to 19; moved 2 and 6 mm outwards to clear the engine group's valve cover
# From 1981 two rigid pipes run along the rocker cover [c 47, figs. 36 and 37]; this car has them.
HEATER_PIPE_UPPER = [(-124, 755, 1108), (-104, 750, 1125), (-82, 747, 1160), (-76, 747, 1187), (-71, 751.5, 1255), (-69, 759, 1326), (-66, 766, 1397), (-73, 772.5, 1457), (-105, 771, 1491), (-135.6, 747.6, 1522),
                     (-137, 706, 1532), (-134, 668, 1536)]                      # [s] to y 706, then [1]
HEATER_PIPE_LOWER = [(-186, 652, 1098), (-150, 663, 1090), (-114, 674, 1083), (-94, 682, 1085), (-83, 688, 1098), (-80, 692, 1118), (-80, 696, 1147), (-77, 700, 1213), (-75, 706, 1278), (-73, 712, 1342), (-70.5, 717, 1406), (-78, 726, 1469), (-84, 727.5, 1494)]     # [s]
HEATER_BRANCH = [(-76, 750, 1176), (-82, 764, 1163), (-85, 770, 1150)]         # [s] stub on the upper pipe for the choke's hose
HEATER_HOSE_D, HEATER_BYPASS_D = 23.5, 14.0   # [s] 20 to 25 in the scan and in 161551
HOSE_RETURN_U = [(-279, 826, 1085), (-289, 834, 1080), (-306, 839, 1083), (-322, 831, 1098), (-328, 821, 1115), (-321, 808, 1130), (-305, 799, 1136), (-285, 793, 1136), (-268, 790, 1133)]      # [s]
HOSE_RETURN_A = [(-242, 780, 1133), (-215, 775.6, 1131), (-189, 772.8, 1124), (-164, 766, 1117), (-124, 755, 1108)]                 # [s]
HOSE_FEED_U = [(-262, 672, 1080), (-272, 668, 1088), (-287, 662, 1099), (-298, 654, 1115), (-292, 645, 1131), (-275, 638, 1138), (-256, 634, 1134), (-240, 633, 1124)]                          # [s]
HOSE_FEED_JOINT = [(-218, 637, 1111), (-205, 641, 1103), (-190, 650, 1098), (-172, 659, 1103)]      # [1] short piece with clamps between lower pipe and tee, mostly hidden by the big hose
TEE_RETURN = ((-268, 790, 1133), (-242, 780, 1133), (-256, 757, 1100))         # [s] both ends and the branch
TEE_FEED = ((-240, 633, 1124), (-210, 638, 1106), (-242, 622, 1088))           # [s]
HOSE_BYPASS = [(-256, 757, 1100), (-255, 744, 1082), (-272, 735, 1070), (-291, 716, 1065), (-305, 683, 1058), (-307, 645, 1056), (-294, 618, 1056), (-270, 610, 1066), (-242, 622, 1088)]       # [s]
HOSE_FEED_FRONT = [(-84, 727.5, 1494), (-88, 728.5, 1515), (-90, 728, 1540), (-88.5, 722, 1560), (-87, 706, 1571)]                 # [s]
HOSE_RETURN_FRONT = [(-134, 668, 1536), (-119, 644, 1534), (-96, 623, 1531), (-46, 601.5, 1533.7)]     # [e] between the pipe's end [1] and the pump's stub [a]
HOSE_CHOKE = [(-85, 770, 1150), (-86, 779, 1132), (-84, 786, 1112), (-80, 788, 1103), (-64, 789, 1090), (-45, 789, 1083), (-25, 787, 1078), (34, 781, 1073), (62, 776, 1076), (82, 762, 1085), (95, 747, 1098), (102, 740, 1109), (109, 742, 1127), (113, 746, 1145), (112.3, 755, 1165)]     # [s] to x 62, moved up to 6 mm to clear the valve cover; from x 102 on [a], fitted in three photos
HOSE_CHOKE_BACK = [(154, 698, 1188), (162, 690.5, 1188), (170, 685, 1187), (178, 673, 1177), (187, 659, 1164), (188, 650, 1147), (185, 637, 1140), (177, 622, 1143), (170, 608, 1148), (165, 596, 1156)]      # [a] to z 1144, three photos, 3 mm; its end under the manifold is hidden [e]
CONTROL = dict(top=(63.3, 911.8, 530.7), low=(57.8, 872.1, 512.9), far=(-107.6, 867.7, 527.9), deep=24.0)      # [p] corners of the opening in the dashboard, within 1 mm: 166 x 44; its face lies 24 deeper
CONTROL_KNOBS = [(45.1, 895.9, 535.7), (-58.1, 878.2, 532.8), (-95.0, 893.0, 546.0)]     # [p], [p], third [d] c45
CABIN_BOX = dict(x=(-190.0, 34.0), side=[(970, 636), (752, 636), (712, 600), (704, 505), (730, 478), (800, 482), (868, 584), (970, 592)], outlets=(690.0, 560.0))         # [e] air distribution box behind the dashboard, (z, y) seen from the side [d] c47; clear of the bell housing
CONTROL_CABLES = [[(20, 884, 560), (30, 862, 640), (24, 760, 702), (38, 690, 718), (40, 600, 740)], [(-30, 884, 560), (-19, 865, 605), (-8, 843, 640), (0, 818, 662), (6, 773, 696), (9, 736, 714), (27, 639, 722), (41, 560, 740)],
                  [(-60, 886, 560), (-80, 866, 632), (-105, 780, 702), (-125, 700, 707), (-130, 606, 709)]]      # [e] to the flaps of the box under the dashboard, behind its crossmember

# === Wipers and washer ================================================================================================
WIPER_PIVOTS = ((490.0, 906.0, 736.0), (-85.0, 906.0, 771.0))                  # body/measurements.py, where they come through the cowl
WIPER_MOTOR = dict(at=(166.2, 813.5, 880.0), way=(-.162, -.631, .758), across=74.0, long=112.0)     # [s] the axis of the cover over it
WIPER_COVER = dict(r=50.0, length=139.0, lobe=(137.0, 861.0, 865.0), lobe_way=(0, .8, .6), lobe_r=60.5, lobe_end=(861.5, 857.0))      # [s] cylinder fitted to its barrel, half of 1440 triangles within 0.3; the lobe over the gear within 2: middle of its top,
                                              # axis, radius, and the y and z where it goes under the cowl
WIPER_GEAR = (118.0, 814.0, 865.0)            # [e] under that lobe
WIPER_CRANK = (118.0, 843.0, 844.0)           # [e] end of the gear's shaft behind the bracket
WASHER_TANK = dict(x=(-545.0, -451.0), z=(1215.0, 1365.0), y=(684.0, 838.0), front_drop=15.0, bottom_drop=22.0, recess=(1258.0, 1299.0, 781.0, 31.0), cap=(-499.0, 847.0, 1290.5), cap_r=20.0)       # [s]; [p] its bottom and the
                                              # recess for the pump in the side towards the engine, 151057 and 151059, 2 mm: z from, to, roof, depth
WASHER_PUMP = dict(at=(-466.0, 709.0, 1275.0), r=14.5, half=33.0, plug=(-441.0, 753.5, 1280.5))         # [p] a black barrel upright in that recess, with the mouth of its plug at the top; its lower end [e]
WASHER_HOSE = [(-466, 672, 1275), (-465, 657, 1270), (-461, 649, 1252), (-456, 654, 1226), (-454, 674, 1204), (-456, 704, 1194), (-468, 734, 1180), (-505, 738, 1150), (-520, 742, 1090), (-545, 772, 1010), (-552, 815, 930), (-545, 840, 872), (-515, 846, 835), (-460, 862, 822), (-300, 878, 832), (0, 886, 846), (120, 888, 850)]     # [1] coil on the metal box beside the tank in 161545; to the jets [e]
WASHER_JETS = ((-250.0, 929.0, 852.0), (250.0, 929.0, 852.0))                  # [e] not seen in any photo
