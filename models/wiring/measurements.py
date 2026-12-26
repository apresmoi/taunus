"""Every path and size of the wiring looms, in one place.

Millimetres, in the car's axes (see ../FORMAT.md): x to the driver's side, y up, z forward, origin on the road midway
between the wheels. A run is (what it is, radius, points along its middle). Extras sit on the looms or at their ends.

Where a place comes from is noted as
  [p] the same line drawn in several photos with solved cameras: 1 to 5 mm if they look from clearly different sides,
      else 10 to 20 mm along the line of sight
  [s] seen in a photo and laid on the photographic scan of the engine bay: about 5 to 15 mm
  [1] read off one photo on a surface whose place is known: about 20 mm
  [d] route of Ford's drawings (catalogue 196 and 197, manual 268 to 272), laid along the bodywork
  [g] place given by another group of models: the component at which the loom ends
  [e] an estimate: hidden on this car, or nothing better was found

Thicknesses are measured along the visible length of each line: main looms 1 mm, single wires 0.5 mm.
The looms inside the car are hidden behind the dashboard, the trim and the carpets: only their two ends are known.
"""

# --- What the runs look like ---------------------------------------------------------------------------------------------------------
# name in the lists below: (material for the .json, colour as the photos show it, sRGB)
KINDS = {
    "sleeve": ("black PVC sleeve", (.13, .13, .14)), "grey-tube": ("grey corrugated tube", (.36, .37, .39)), "black-tube": ("black corrugated tube", (.17, .17, .18)),
    "taped": ("cloth tape", (.20, .20, .21)), "cable": ("black cable", (.11, .11, .12)), "grey-cable": ("grey cable", (.42, .43, .45)), "braid": ("bare copper braid", (.52, .45, .38)),
    "red": ("red wire", (.72, .13, .13)), "orange": ("orange wire", (.86, .45, .16)), "white": ("white wire", (.86, .86, .82)), "blue": ("blue wire", (.13, .40, .72)),
    "light-blue": ("light blue wire", (.36, .66, .82)), "yellow": ("yellow wire", (.82, .70, .20)), "violet": ("pale violet wire", (.60, .58, .80)), "green": ("green wire", (.16, .55, .42)),
    "brown": ("brown wire", (.38, .16, .15)), "pink": ("pink wire", (.88, .52, .54)), "grey": ("grey wire", (.55, .56, .57)),
    "plug": ("black plastic", (.15, .15, .16)), "grey-plug": ("grey plastic", (.44, .44, .45)), "white-plug": ("white plastic", (.80, .79, .74)),
    "rubber": ("rubber", (.17, .17, .18)), "tie": ("black plastic", (.09, .09, .10)), "metal": ("tinned brass", (.70, .68, .62)),
}

# --- Places that several looms share -------------------------------------------------------------------------------------------------
GROMMET = (601, 698, 1002)               # [p] rubber grommet in the bulkhead, driver's side, 40 mm across, in a ring of white sealant
BARE_HOLE = (262, 775, 928)              # [p] round hole without a grommet, below the coil
RUBBER_HOLE = (240, 764, 982)            # [p] rubber grommet of 65 mm beside it
TIE = (52, 726, 1007)                    # [p] cable tie in front of the heater box, round three cables
SPLIT = (-300, 609, 1032)                # [p] below the heater box: here the branches to the fan and the starter leave
CORNER = (-508, 733, 1417)               # [p] rear corner of the battery: taped bundle, branches to the clamp and the alternator
DASH_LEFT, DASH_MID, DASH_RIGHT = (570, 727, 698), (110, 727, 698), (-570, 727, 698)      # [d] main loom behind the dashboard, along the front of its crossmember

LOOMS = []


def loom(node, name, es, exact, source, runs, extras=(), catalogue=(), explode=(0, .4, 0), step=4, id="wiring"):
    LOOMS.append(dict(node=node, name=name, es=es, exact=exact, source=source, runs=runs, extras=list(extras), catalogue=list(catalogue), explode=explode, step=step, id=id))


# === Engine bay, driver's side =======================================================================================================
DRIVER = [(603, 700, 988), GROMMET, (596, 700, 1031), (595, 691, 1050), (592, 687, 1090), (590, 692, 1130), (589, 704, 1185), (586.5, 709, 1223), (582.8, 714, 1262), (582.3, 714.3, 1275), (579.7, 713.6, 1310),
          (579, 709, 1355), (578.6, 703, 1400), (580, 699, 1430), (581, 695, 1480), (588, 684, 1520), (598, 664, 1560), (602, 640, 1600), (600, 625, 1640), (592, 620, 1675), (578, 621, 1696)]         # [p] to z 1430, then [e] below the pipe and the tank
loom("loom-engine-bay-driver", "Main loom, driver's side of the engine bay", "Mazo principal del vano motor, lado conductor", "scan",
     "17.5 mm black sleeve, the same line in ten photos, among them 161704, 161708, 161713, 161642, 161647 and 151123, 1 to 5 mm. The brake pipe to the right front wheel lies on it. Further on it is hidden below the coolant's overflow tank",
     [("sleeve", 8.75, DRIVER)],
     [("grommet", GROMMET, (0, .25, 1), 8.8, 21), ("tie", (589, 704, 1188), (0, .1, 1), 9.2), ("tie", (579, 709.6, 1350), (0, -.08, 1), 9.2)], [(196, "13")], (.3, .45, 0), 4)

loom("loom-headlamp-relay", "Branch to the headlamp relay", "Ramal al relé de faros", "scan",
     "Wires, colours and spades from photos 161704 and 161708, 10 mm. None of these colours is Ford's: this loom was made new",
     [("sleeve", 9, [(589, 704, 1190), (577, 709, 1168), (569, 702, 1135), (563, 700, 1104)]),
      ("orange", 1.7, [(564, 703, 1105), (560, 711, 1094), (562, 724, 1102), (570, 739, 1126), (576, 746, 1140), (582, 749, 1137)]), ("cable", 2.8, [(582, 749, 1137), (602, 752, 1135), (616, 755, 1137)]),
      ("orange", 1.7, [(565, 702, 1105), (562, 713, 1097), (562, 728, 1112), (564, 741, 1134), (572, 750, 1156), (583, 752, 1150)]), ("cable", 2.8, [(583, 752, 1150), (601, 753, 1147), (616, 754, 1147)]),
      ("white", 1.4, [(562, 703, 1106), (559, 713, 1102), (564, 723, 1116), (574, 735, 1139), (579, 745, 1160)]), ("cable", 2.8, [(579, 745, 1160), (597, 746, 1160), (616, 747, 1159)]),
      ("red", 1.8, [(561, 702, 1106), (554, 711, 1103), (562, 727, 1126), (572, 741, 1153), (585, 735, 1162)]), ("cable", 2.8, [(585, 735, 1162), (601, 735, 1162), (614, 738, 1163)]),
      ("blue", 1.7, [(560, 700, 1106), (556, 710, 1108), (562, 723, 1129), (570, 736, 1152), (581, 723, 1161)]), ("cable", 2.8, [(581, 723, 1161), (600, 726, 1161), (614, 732, 1166)]),
      ("yellow", 1.7, [(560, 697, 1106), (557, 702, 1112), (564, 706, 1128), (572, 708, 1146), (577, 716, 1160)]), ("cable", 2.8, [(577, 716, 1160), (590, 717, 1170), (607, 722, 1176)]),
      ("violet", 1.5, [(559, 697, 1106), (554, 708, 1106), (564, 706, 1128), (577, 713, 1158), (580, 718, 1178)]), ("cable", 3.0, [(580, 718, 1178), (597, 720, 1185), (613, 719, 1187)])],
     [], [(196, "13")], (.36, .42, 0), 3)

loom("loom-front", "Loom across the front, behind the grille", "Mazo delantero, detrás de la parrilla", "drawing",
     "Its first 20 cm beside the driver's headlamp in photos 151047, 151050 and 151123, 1 to 4 mm. The way across the car is seen in no photo and follows Ford's drawings (catalogue p. 196, manual p. 268): a step down beside the headlamp, then along the lower edge of the grille, in front of the condenser",
     [("sleeve", 4.5, [(592, 616, 1675), (578, 622, 1696), (557, 624, 1704), (551, 612, 1709), (541, 602, 1713), (532, 600, 1714), (516, 602, 1713), (505, 608, 1711)]), ("sleeve", 4.5, [(592, 625, 1674), (577, 631, 1694), (558, 633, 1700), (545, 620, 1705), (532, 609, 1707), (518, 608, 1707), (505, 611, 1706)]),      # [p]
      ("sleeve", 5, [(507, 608, 1711), (498, 615, 1715), (490, 612, 1717), (480, 610, 1720), (468, 605, 1722), (452, 600, 1726), (435, 592, 1729), (411, 584, 1741), (388, 574, 1757), (366, 565, 1776), (352, 556, 1800), (340, 554, 1826), (312, 551, 1842), (270, 547, 1843), (0, 546, 1843),        # [p] to x 411, then [d]
                     (-270, 547, 1843), (-312, 551, 1842), (-340, 554, 1826), (-352, 556, 1800), (-366, 565, 1776), (-390, 578, 1757), (-416, 612, 1744), (-436, 650, 1742), (-446, 676, 1742)])],
     [("tie", (505, 608, 1711), (-1, .3, .2), 8.5)], [(196, "13")], (0, .1, .7), 4)

loom("loom-lamps-left", "Wires to the headlamp, front lamp and spotlamp on the driver's side", "Cables a faro, luz de posición y giro y faro auxiliar, lado conductor", "scan",
     "Behind the headlamp a violet wire is joined to an orange one that goes into a cream-coloured plug, and a green wire to two yellow ones: photos 151047, 151050, 151107 and 151110, 1 to 2 mm. A thin black cable leaves the front loom there, another one runs along the wing in photo 151123. Further on they are hidden: they end at the lamps of the body model",
     [("violet", 1.1, [(533, 614, 1726), (535, 621, 1721), (537, 627, 1716), (540, 633, 1713), (540, 639, 1713), (538, 643, 1715), (535, 646, 1718), (531, 646, 1723), (527, 644, 1726), (523, 641, 1730), (520, 638, 1734), (518, 635, 1738), (518, 633, 1743), (520, 632, 1752), (524, 634, 1790), (530, 641, 1838)]),
      ("orange", 1.15, [(533, 615, 1726), (534, 609, 1728), (533, 605, 1732), (529, 603, 1737), (522, 602.5, 1742), (515, 602.5, 1747), (508, 607, 1753), (502, 613, 1756), (500, 621, 1758), (500, 629, 1757.5), (503, 639, 1755), (509, 646, 1751.5), (518, 652, 1748), (529, 657, 1744.5)]),
      ("green", .9, [(580, 632, 1698), (572, 630, 1706), (566, 625, 1707), (558, 620, 1708), (552, 617, 1711), (548, 615, 1714), (541, 611, 1723)]),
      ("yellow", 1.0, [(541, 611, 1723), (538, 612, 1729), (536, 619, 1734), (537, 628, 1738), (539, 636, 1738), (542, 643, 1736), (547, 648, 1733), (553, 650, 1733), (562, 651, 1737), (592, 652, 1746), (650, 652, 1769), (706, 646, 1784)]),
      ("yellow", 1.0, [(541, 610, 1724), (536, 611, 1730), (533.5, 619, 1735), (534, 628, 1739.5), (536, 636, 1740), (540, 644, 1738), (546, 649.5, 1735), (553, 652, 1735), (562, 653, 1739), (592, 654, 1748), (650, 654, 1770), (706, 648.5, 1784)]),
      ("cable", 1.8, [(588, 700, 1490), (597, 706, 1520), (606, 694, 1560), (611, 682, 1620), (612, 668, 1700), (636, 658, 1750), (676, 652, 1774), (706, 644, 1785)]),
      ("cable", 1.8, [(505, 609, 1712), (489, 612, 1721), (479, 612, 1724), (470, 605, 1730), (463, 599, 1737), (456, 587, 1745), (452, 581, 1754), (430, 575, 1785), (395, 568, 1795), (370, 560, 1808), (362, 556, 1831), (350, 560, 1845), (320, 600, 1890), (284, 630, 1913)])],
     [("plug", (532, 644, 1746), (.1, -1, .1), (16, 13, 28), "white-plug"), ("plug", (535, 645, 1840), (0, 0, 1), (30, 26, 18), "plug"), ("plug", (707, 645, 1786), (.6, 0, .8), (18, 12, 20), "plug")], [(201, "26"), (205, "32"), (201, "20")], (.15, .2, .6), 3)

loom("loom-lamps-right", "Cable to the lamps on the passenger's side", "Cable a las luces delanteras, lado acompañante", "scan",
     "Black taped cable from the bundle behind the battery to the lamp panel in photos 151031, 151040, 151059 and 151103, 3 to 6 mm. In front of the lamp panel it is hidden: the ends are the lamps of the body model",
     [("taped", 5, [(-572, 730, 1381), (-585, 722, 1390), (-591, 717, 1404), (-590, 720, 1420), (-588, 722, 1440), (-586, 718, 1465), (-581, 712, 1489), (-572, 703, 1515), (-562, 693, 1534), (-550, 682, 1554), (-538, 669, 1576), (-527, 655, 1600), (-517, 641, 1625), (-508, 630, 1648), (-500, 623, 1667), (-488, 623, 1684), (-476, 625, 1694), (-468, 627, 1705), (-461, 628, 1714), (-455, 630, 1722), (-450, 633, 1730), (-446, 644, 1737), (-445, 660, 1741), (-446, 676, 1742)]),
      ("cable", 3.4, [(-447, 664, 1739), (-462, 680, 1762), (-500, 662, 1800), (-530, 648, 1828), (-534, 645, 1838)]),
      ("green", 1.8, [(-512, 706, 1742), (-524, 690, 1736), (-534, 668, 1728)]), ("cable", 2.2, [(-448, 660, 1738), (-490, 686, 1756), (-560, 680, 1764), (-640, 660, 1768), (-706, 646, 1784)]),
      ("cable", 2.2, [(-447, 668, 1740), (-424, 640, 1760), (-392, 590, 1785), (-366, 560, 1810), (-356, 556, 1835), (-330, 590, 1880), (-284, 630, 1913)])],
     [("plug", (-535, 645, 1840), (0, 0, 1), (30, 26, 18), "plug"), ("plug", (-520, 696, 1736), (-.5, .7, .4), (14, 12, 26), "grey-plug"), ("plug", (-707, 645, 1786), (-.6, 0, .8), (18, 12, 20), "plug")],
     [(201, "26"), (205, "32"), (201, "20")], (-.15, .3, .5), 4)

loom("loom-horns", "Wires to the horn relay and the two horns", "Cables al relé de bocina y a las bocinas", "drawing", "Hidden in every photo. From the loom on the driver's side to the relay of the inside group, from the front loom down to the horns of the accessories group, as in Ford's drawings (catalogue 196, views H and I; manual p. 269, inset 14)",
     [("sleeve", 4, [(592, 620, 1675), (606, 632, 1700), (613, 656, 1740), (611, 680, 1766), (606, 687, 1772)]), ("cable", 2, [(352, 556, 1800), (349, 532, 1811), (343, 500, 1820), (335, 460, 1821), (324, 443, 1826)]), ("cable", 2, [(-352, 556, 1800), (-353, 532, 1811), (-354, 500, 1820), (-351, 460, 1821), (-344, 443, 1826)])],
     [("plug", (601, 687, 1772), (-1, 0, 0), (36, 14, 14), "plug"), ("plug", (321, 441, 1827), (-1, 0, .1), (10, 8, 14), "plug"), ("plug", (-341, 441, 1827), (1, 0, .1), (10, 8, 14), "plug")], [(196, "36"), (196, "38"), (196, "39")], (.05, .15, .7), 5)

# === Engine bay, bulkhead and passenger's side ========================================================================================
loom("loom-bulkhead", "Bundle along the bulkhead, from the coil to the battery side", "Mazo sobre el panel parallamas, de la bobina al lado de la batería", "scan",
     "A black cable through a bare hole and a ribbed tube through a rubber grommet, below the coil; photos 161812, 161758, 161601, 161603, 161606 and 161557, 1 to 5 mm to the cable tie, then 161545 and 161547, 5 to 10 mm. Hidden for 25 cm below the thick hose of the air conditioning. Below the heater box the ribbed tube ends and its cables run on bare",
     [("cable", 2.8, [(262, 756, 928), (261, 768, 930), (256, 775.5, 937), (248, 777.5, 948), (239, 779, 958), (232, 780, 968), (224, 779, 977), (217, 779, 985), (210, 778, 992), (202, 777, 998), (193, 775, 1002), (184, 773, 1008), (165, 769, 1012), (145, 764, 1014), (125, 758, 1013), (105, 751, 1011), (90, 746, 1009), (75, 739, 1009), (59, 731, 1007), (52, 728, 1006),
                      (40, 722, 1004), (28, 714, 1002), (14, 703, 1001), (0, 687, 1000), (-22, 664, 1007), (-60, 650, 1019), (-100, 646, 1039), (-150, 647, 1055), (-205, 639, 1074), (-240, 632, 1066), (-262, 615, 1052), (-278, 607, 1040), (-304, 606, 1026), (-345, 612, 1013), (-390, 628, 1010), (-411, 641, 1017)]),
      ("black-tube", 4.2, [(243, 754, 972), (237, 760, 977), (228, 763, 984), (215, 762, 990), (200, 759, 995), (185, 758, 1004), (170, 758, 1010), (154, 757, 1014), (138, 754, 1016), (122, 748, 1015), (108, 744, 1013.5), (92, 739, 1013), (76, 732, 1012), (62, 726, 1012), (52, 722, 1012), (40, 719, 1011), (28, 712, 1010), (16, 704, 1009), (4, 693, 1008), (-8, 682, 1009), (-20, 672, 1011)]),
      ("black-tube", 5.6, [(-20, 672, 1011), (-38, 663, 1017), (-56, 660, 1025), (-100, 658, 1044), (-150, 661, 1060), (-188, 654, 1074), (-203, 645, 1078), (-217, 632, 1080), (-236, 628, 1076), (-253, 625, 1068), (-262, 620, 1059), (-260, 611, 1048)]),
      ("cable", 4.2, [(-258, 618, 1052), (-272, 604, 1046), (-304, 599, 1034), (-344, 604, 1022), (-392, 622, 1016), (-413, 638, 1021)]), ("cable", 4.2, [(-262, 616, 1054), (-280, 597, 1042), (-312, 593, 1029), (-350, 600, 1017), (-394, 620, 1009), (-409, 636, 1013)]),
      ("cable", 4.2, [(-260, 620, 1048), (-276, 608, 1036), (-306, 612, 1018), (-348, 620, 1006), (-388, 634, 1004), (-408, 645, 1014)])],
     [("grommet", RUBBER_HOLE, (0, .92, -.38), 9, 32), ("tie", TIE, (-.8, -.5, .1), 10)], [(196, "11"), (196, "13")], (-.05, .5, -.05), 3)

loom("loom-engine-bay-passenger", "Main loom, passenger's side of the engine bay", "Mazo principal del vano motor, lado acompañante", "scan",
     "Grey ribbed tube of 22 mm in photos 161545, 151059 and 151031, 5 to 10 mm. Hidden for 15 cm behind the washer tank",
     [("grey-tube", 11, [(-411, 642, 1019), (-434, 650, 1022), (-453, 659, 1024), (-470, 663, 1030), (-492, 669, 1042), (-510, 678, 1054), (-532, 689, 1074), (-554, 701, 1106), (-567, 706, 1127), (-580, 710, 1151), (-589, 711, 1188), (-594, 716, 1224), (-599, 722, 1290), (-590, 730, 1348)]),
      ("taped", 13, [(-590, 730, 1348), (-572, 735, 1370), (-552, 736, 1390), (-530, 731, 1409), CORNER, (-490, 727, 1417)])],
     [], [(196, "11"), (196, "13")], (-.3, .5, 0), 4)

loom("loom-heater-fan", "Branch to the heater fan", "Ramal al motor de calefacción", "scan", "Grey flat plug and black ribbed tube of 12 mm, photo 161545 on the scan, checked in 161547, 10 mm",
     [("black-tube", 6, [(-398, 668, 993), (-371, 657, 996), (-366, 649, 1008), (-377, 652, 1030), (-383, 648, 1055), (-374, 634, 1071), (-355, 622, 1070), (-338, 612, 1062), (-320, 611, 1050), SPLIT])],
     [("plug", (-398, 672, 994), (-.7, .55, -.1), (24, 12, 34), "grey-plug")], [(47, "9")], (-.3, .5, .1), 3)

loom("loom-regulator", "Branch to the voltage regulator", "Ramal al regulador de voltaje", "scan", "Black ribbed tube of 15 mm in photos 161545 and 151059, the same line in both, 1 mm. An orange, a red and a blue wire show at the plug",
     [("black-tube", 7.5, [(-404, 645, 1014), (-410, 658, 1015), (-421, 667, 1019), (-446, 678, 1034), (-464, 686, 1051), (-477, 689, 1075), (-483, 681, 1092), (-489, 670, 1105)]),
      ("orange", 1.1, [(-489, 670, 1105), (-503, 672, 1098), (-512, 668, 1100), (-514, 664, 1110)]), ("red", 1.3, [(-490, 667, 1105), (-505, 664, 1097), (-516, 660, 1099), (-520, 657, 1110)]),
      ("blue", 1.1, [(-491, 669, 1106), (-500, 667, 1100), (-508, 661, 1102), (-510, 658, 1111)])],
     [("plug", (-516, 662, 1112), (0, 0, 1), (38, 16, 14), "white-plug")], [(196, "14"), (196, "11")], (-.32, .5, .05), 3)

loom("loom-starter", "Loom to the starter motor", "Ramal al motor de arranque", "scan",
     "Black ribbed tube behind the headers, tied up with steel wire: photos 161545, 161547 and 161630, 3 to 8 mm. A red and a yellow wire come out of its end above the starter, photo 161551. The yellow one ends on the small terminal of the solenoid, photos 161903 and 161906, 2 mm; the red one makes a loop and most likely ends at the big stud, where a small red terminal sits (photo 161932)",
     [("black-tube", 7, [SPLIT, (-270, 588, 1034), (-229, 556, 1036), (-212, 541, 1037), (-196, 526, 1040), (-183, 508, 1044), (-174, 489, 1049), (-168, 466, 1057), (-165, 440, 1067), (-164, 420, 1078), (-163, 408, 1092), (-164, 401, 1110), (-167, 397, 1127)]),
      ("red", 1.3, [(-167, 398, 1125), (-172, 400, 1133), (-173.5, 400.5, 1137), (-167, 401, 1138.5), (-153, 401.5, 1139.5), (-146, 402, 1143), (-139.5, 402, 1149), (-134.5, 402, 1156), (-133.5, 402, 1163), (-136, 401, 1169), (-139.5, 399, 1173.5), (-142, 396, 1180), (-152, 392, 1205), (-159, 384, 1228), (-164, 372, 1244), (-169, 361, 1253)]),
      ("white", 1.5, [(-168, 396, 1125), (-173, 398, 1134), (-175, 399, 1139.5), (-167, 399.5, 1141), (-154, 400, 1142), (-147.5, 400, 1146)]),
      ("yellow", 1.0, [(-147.5, 400, 1146), (-141, 400, 1149), (-142.5, 400, 1154.5), (-149.6, 401.3, 1159.7), (-156.2, 401.7, 1164.4), (-170.9, 399.1, 1171.5), (-187.7, 392.7, 1180.5), (-200.9, 382.9, 1190.4), (-210.1, 373.9, 1202.3), (-213.2, 367.9, 1211.2), (-211.4, 358.7, 1220.1), (-212.6, 350.6, 1231), 
                      (-216.7, 343.6, 1239), (-221.8, 341.7, 1244.9), (-223.7, 344.6, 1249), (-219.6, 348.6, 1250), (-211.6, 349.4, 1250), (-203.6, 349.3, 1249), (-197.6, 352.2, 1248.1), (-194.5, 356.1, 1247.1)])],
     [("eyelet", (-171.8, 354.1, 1256.5), (0, 0, 1), (.7, .5, -.5))], [(196, "12")], (-.35, .3, 0), 5)

loom("loom-alternator", "Loom to the alternator", "Mazo del alternador", "scan",
     "Black ribbed tube from the battery's corner down behind the compressor: photos 151059, 161542, 162022 and 151118, 10 mm. Its wires at the alternator in photos 161934 and 161940, 3 mm: two thick red ones, a thin orange and a thin black one",
     [("black-tube", 8, [(-490, 727, 1417), (-462, 704, 1417), (-430, 682, 1414), (-404, 666, 1408), (-374, 652, 1396), (-342, 636, 1388), (-316, 641, 1418), (-298, 643, 1443), (-288, 628, 1466), (-284, 590, 1474), (-276, 545, 1472), (-268, 505, 1467), (-262, 484, 1465)]),
      ("red", 2.3, [(-286, 596, 1476), (-296, 562, 1512), (-302, 534, 1540), (-302, 514, 1546), (-300, 489, 1533), (-293, 455, 1518), (-285, 440, 1502)]), ("red", 2.3, [(-281, 594, 1478), (-290, 560, 1516), (-296, 532, 1544), (-297, 510, 1550), (-295, 489, 1537), (-289, 457, 1520), (-281, 441, 1503)]),
      ("cable", 4, [(-283, 440, 1502), (-268, 434, 1493), (-252, 427, 1492), (-243, 424, 1492)]),
      ("orange", 1.3, [(-262, 486, 1465), (-250, 468, 1466), (-235, 451, 1467), (-214, 419, 1468), (-198, 403, 1469), (-185, 408, 1470), (-178, 420, 1470), (-179, 436, 1471)]),
      ("cable", 1.3, [(-261, 488, 1467), (-248, 478, 1469), (-241, 452, 1469), (-238, 426, 1469), (-224, 412, 1469), (-207, 413, 1469), (-192, 432, 1470), (-185, 444, 1471)])],
     [("eyelet", (-243, 424, 1492), (0, 0, -1), (-1, .3, 0)), ("plug", (-181, 446, 1472), (0, .2, 1), (12, 22, 16), "plug")], [(196, "11")], (-.35, .1, .15), 5)

loom("loom-battery-plus", "Red wires on the battery's positive clamp", "Cables rojos en el borne positivo", "scan", "Ribbed tube with three red wires, one with tape falling apart at its lug: photos 151059, 161542 and 161549, 5 to 10 mm",
     [("black-tube", 8, [CORNER, (-477, 729, 1416), (-445, 731, 1417), (-416, 747, 1423), (-399, 760, 1429)]),
      ("red", 2.1, [(-399, 760, 1429), (-386, 768, 1436), (-374, 772, 1444), (-364, 772, 1452)]), ("red", 2.1, [(-398, 757, 1431), (-384, 762, 1440), (-372, 768, 1450)]),
      ("red", 2.1, [(-398, 762, 1428), (-384, 776, 1427), (-370, 781, 1434), (-360, 776, 1446)])],
     [("eyelet", (-360, 772, 1456), (0, 1, 0), (-.8, 0, -.6))], [(196, "7")], (-.25, .5, .2), 1)

loom("loom-ac-clutch", "Wires of the compressor's clutch and pressure switch", "Cables del embrague y del presostato del compresor", "scan",
     "Grey two-core cable from the switch down between battery and compressor, two thin wires at the clutch: photos 162022 and 151118, 5 to 10 mm. It meets the alternator's loom below the compressor",
     [("grey-cable", 3, [(-238, 762, 1545), (-222, 767, 1568), (-229, 760, 1589), (-243, 756, 1599), (-260, 760, 1604), (-274, 753, 1604), (-287, 741, 1604), (-300, 722, 1599), (-314, 690, 1580), (-319, 664, 1555), (-312, 640, 1528), (-300, 616, 1492), (-290, 604, 1488)]),
      ("cable", 1.4, [(-201, 719, 1545), (-201, 716, 1558), (-202, 718, 1577), (-203, 715, 1598)]), ("cable", 1.4, [(-230, 763, 1552), (-190, 740, 1552), (-176, 714, 1562), (-182, 713, 1586), (-196, 713, 1598)])],
     [("eyelet", (-201, 720, 1543), (0, 1, .2), (0, 0, 1))], [(196, "11a"), (228, "5")], (-.35, .45, .2), 3)

loom("loom-washer-pump", "Wires to the washer pump", "Cables a la bomba del lavaparabrisas", "scan",
     "A light blue and a grey wire come out of a black sleeve with a white band and go up to the plug on the pump: photos 151057 and 151059, 1 to 3 mm. The sleeve comes from behind the tank, where it is hidden. From there to the main loom it is an estimate",
     [("light-blue", 1.3, [(-440.5, 755.2, 1275), (-436, 753, 1284), (-435, 745, 1292), (-433.6, 733.5, 1294), (-430.8, 720.8, 1290.3), (-428.7, 707.8, 1284.5), (-427.1, 695.8, 1277.1), (-425.8, 688.7, 1269.4), (-427.5, 681.9, 1261.5), (-430.9, 675.3, 1254.5), (-435.6, 669.5, 1247.9), (-440.8, 664.8, 1240.8), (-446, 663.5, 1239.5)]),
      ("grey", 1.2, [(-440, 754, 1285.5), (-437.2, 747, 1293), (-434.2, 739.8, 1296.7), (-430.2, 732.7, 1296.6), (-424.9, 724.2, 1293.7), (-420.7, 714.7, 1288.8), (-418.9, 704.5, 1282.2), (-419.3, 694.7, 1274.9), (-420.9, 685.7, 1266.7), (-422.6, 677.7, 1258.6), (-425.1, 671.1, 1250.8), (-430.3, 665.3, 1244.6), (-436.9, 661.8, 1239.4), (-446, 662.3, 1237.4)]),
      ("white", 4.1, [(-444.5, 663.1, 1238.3), (-454.5, 663.2, 1238.6)]),
      ("sleeve", 3.6, [(-446, 663.1, 1238.3), (-454.5, 663.2, 1238.6), (-459, 663.8, 1240.5), (-464, 663, 1244), (-472, 659, 1246), (-482, 659, 1240), (-489, 664, 1224), (-494, 671, 1209), (-506, 679, 1202), (-530, 690, 1201), (-560, 702, 1204), (-580, 709, 1208), (-593, 715, 1216)])],
     [("plug", (-446.5, 755.5, 1280), (-1, 0, 0), (20, 10, 13), "plug")], [(53, "6"), (53, "12")], (-.3, .5, .15), 2)

loom("loom-senders", "Wires to the oil pressure switch and the temperature sender", "Cables al interruptor de presión de aceite y al bulbo de temperatura", "estimated",
     "The pink wire of the oil switch, which the switch in the accessories group brings along, goes behind the thick hose in photos 161611 and 161812, towards the bundle at the bulkhead. The rest and the whole wire of the temperature sender are hidden. Ford's drawing has both in one small loom (manual p. 269, inset 15). No wire leads to the big sender of the oil pressure gauge",
     [("pink", 1.0, [(38.4, 695.1, 1034.3), (39.5, 684.1, 1027.1), (42.7, 681.1, 1012.1), (47, 696, 1003), (50, 715, 1005)]),
      ("cable", 1.9, [(53, 715, 1005), (49, 698, 1001), (46, 680, 1007), (52, 666, 1018), (70, 650, 1022), (96, 628, 1026), (111.6, 606.3, 1043.9), (114.1, 586.4, 1079.8), (113.5, 570.3, 1119.5), (119.7, 558.1, 1154.3), (127.1, 552.9, 1173.1), (124.4, 551.8, 1177.9)])],
     [("plug", (118.4, 551.9, 1177.9), (-1, 0, 0), (9, 9, 12), "plug")], [(196, "13")], (.15, .5, -.1), 4)

loom("loom-coil", "Supply wires of the ignition coil", "Cables de alimentación de la bobina", "scan",
     "White and pale violet wire on the coil's + stud, the first 5 cm of the violet one in a white sleeve: photos 161758, 161433 and 161435. All three look the same way, so the line is good to 2 mm but its depth only to 20 mm. They vanish behind the coil, most likely into the black sleeve that runs from there to the recess beside the fuse box",
     [("white", 1.35, [(270, 849, 921), (267, 856, 909), (274, 862, 902), (282, 867, 897), (295, 869.5, 884), (305.5, 869.5, 884), (313.8, 865.5, 898), (318, 856, 900), (321, 845.5, 899), (326, 834, 893), (332, 824, 883)]),
      ("white", 1.5, [(270, 845, 921), (263, 845, 914), (257, 848.5, 908), (250, 853, 904), (247.5, 859, 901), (247.4, 866.5, 896)]),
      ("violet", 1.1, [(247.4, 866.5, 896), (248, 870, 893), (252, 867.5, 895), (258, 866, 899), (268, 866.5, 898.5), (279, 868.5, 897.5), (290, 867.5, 898), (299.3, 865.6, 898.5), (306, 862, 899.5), (312.6, 857, 900), (321.7, 845, 899), (327, 836, 895), (337, 819, 881)]),
      ("cable", 6, [(328, 826, 886), (352, 813, 866), (380, 805, 857), (408, 802, 854), (447, 798, 849), (481, 803, 842), (510, 812, 837), (532, 823, 833)])],
     [("eyelet", (270, 848, 926), (-1, 0, 0), (0, .5, -.9))], [(296, "1")], (.1, .5, -.1), 3)

loom("loom-gearbox", "Ribbed tubes beside and below the gearbox, for the reversing light switch", "Tubos corrugados junto a la caja, para el interruptor de marcha atrás", "scan",
     "A thin tube comes down behind the engine, most likely from the bundle there, and goes under the floor on the passenger's side: photos 161545, 161547, 161622 and 161630, 1 to 3 mm. Further on it can't be followed. A second one hangs down from the gearbox with an open end, 15 cm above the road: photos 162542, 162544, 162546 and 162556, 10 to 40 mm. Most likely it comes from the reversing light switch of the drivetrain group, and the two once belonged together",
     [("black-tube", 4.5, [(-112, 658, 1047), (-130, 630, 1046), (-149, 596, 1044), (-169, 562, 1040), (-187, 529, 1034), (-197, 513, 1032), (-207, 500, 1030), (-215, 485, 1026), (-223, 470, 1023), (-228, 453, 1018), (-235, 437, 1012), (-246, 423, 1008), (-256, 408, 1004), (-267, 400, 1002), (-280, 396, 1000), (-290, 392, 996), (-296, 380, 988),
                            (-297, 366, 978), (-297, 350, 967), (-297, 332, 955), (-298, 312, 935), (-299, 298, 912)]),
      ("black-tube", 3.5, [(84, 369, 386), (88, 350, 400), (80, 318, 425), (58, 286, 448), (30, 268, 462), (5, 262, 470), (-42, 250, 476), (-86, 240, 480), (-116, 230, 482), (-135, 223.5, 484), (-155, 217.5, 486), (-175, 210, 489), (-195, 201.5, 494), (-216, 191, 502), (-236, 177, 513), (-261, 159.5, 527), (-287, 144, 540)])],
     [("plug", (81, 368, 378.5), (-1, 0, 0), (14, 14, 18), "plug")], [(325, "23")], (-.2, -.25, 0), 7)

# === Added on this car ===============================================================================================================
loom("added-cables-coil", "Cut cable with six cores and its loose brown wire, below the coil", "Cable de seis hilos cortado y su cable marrón suelto", "scan",
     "The same lines in photos 161601, 161603, 161606, 161758 and 161812, 1 to 4 mm. The cable comes out of the cabin through the bare hole, is folded back at the cable tie and ends cut on the wiper motor's cover: green, blue, white and black. Its brown core leaves it through a slit below the coil and ends in a double spade connector that is plugged into nothing. For the yellow core see added-wire-yellow",
     [("cable", 3.5, [(265, 756, 922), (264, 768, 924), (260, 775.5, 928), (249, 778, 935), (238, 782, 945), (227, 782, 954), (216, 781, 964), (205, 780, 974), (193, 779, 984), (181, 778, 994), (168, 779, 1002), (153, 778, 1006), (140, 773, 1008), (126, 766, 1006), (113, 758, 1003), (100, 750, 1002), (87, 743, 1002), (73, 737, 1002), (59, 731, 1001),
                      (50, 725, 999), (43, 725, 993), (38, 736, 985), (34, 757, 972), (35, 788, 958), (48, 815, 951), (60, 827, 949), (72, 835, 947), (88, 840, 945), (105, 840, 943), (120, 839, 940), (136, 838, 936), (150, 837, 933), (160, 839, 930), (167, 843, 929), (172, 847, 927)]),
      ("green", 1.1, [(172, 847, 926), (171, 856, 925), (172, 865, 925)]), ("blue", 1.1, [(171, 847, 927), (169, 858, 925), (168, 868, 924)]), ("white", 1.1, [(173, 847, 928), (174, 857, 929), (172, 866, 930)]), ("cable", 1.1, [(172, 847, 927), (169, 856, 928), (168, 864, 929)]),
      ("green", 1.1, [(224, 783, 958), (214, 782.5, 967.5), (203, 781.5, 977.5), (191, 780.5, 987.5), (180, 778.5, 995.5)]), ("blue", 1.1, [(224, 780.8, 958.6), (214.2, 780.3, 968), (203.2, 779.2, 978), (191.2, 778.2, 988), (180.2, 776.2, 996)]),
      ("white", 1.1, [(226, 778.8, 957.5), (214.4, 777.8, 968.4), (203.4, 776.8, 978.4), (191.4, 775.8, 988.4), (180.4, 773.8, 996.4)]),
      ("brown", 1.2, [(224, 782, 961), (227, 784, 973), (230, 790, 977), (234, 797, 981), (238, 803, 981), (239, 806, 977), (236, 805, 971), (232, 803, 967), (226, 802, 964), (214, 803, 963), (203, 803, 962), (200, 801, 962), (197, 793, 961), (197, 786, 961), (199, 778, 965), (201, 771, 970), (201, 768, 975), (197, 768, 982),
                      (191, 768, 989), (187, 771, 993), (183, 776, 997), (178, 784, 998), (173, 788, 997), (169, 795, 994), (165, 800, 992), (159, 804, 993), (155, 806, 995)])],
     [("plug", (150, 803, 1002), (-.55, -.3, .8), (12, 4, 16), "metal")], [], (.05, .6, -.05), 2)

loom("added-wire-yellow", "Yellow wire of the cut cable, coiled up behind the engine, its plug hangs free", "Cable amarillo del cable cortado, enrollado detrás del motor, con la ficha suelta", "scan",
     "The same line in photos 161603, 161605, 161606, 161615, 161617, 161758 and 161812, 1 to 4 mm. The wire leaves the cable through its slit and runs in one black sleeve of 1 m: past the sender of the oil pressure gauge, round the dipstick's tube, back to the hole below the coil, and round once more. Its small black plug hangs 6 cm beside that sender and is plugged into nothing, see photos 161615 and 161617",
     [("yellow", 1.0, [(223, 782, 964), (222, 776, 972), (225, 773, 980), (230, 771, 984), (234, 772, 989), (236, 773, 995), (235, 771.5, 1002), (230, 768.5, 1010)]),
      ("sleeve", 2.3, [(230, 768, 1010), (226, 768, 1018), (218, 767, 1028), (212, 765, 1033), (204, 760, 1039), (198, 754, 1043), (190, 749, 1045), (182, 743, 1046), (172, 733, 1047), (161, 719, 1049), (155, 708, 1053), (153, 695, 1057), (153, 681, 1064), (157, 669, 1071), (163, 661, 1078), (172, 656, 1087), (184, 654, 1098), (192, 656, 1112),
                       (198, 661, 1129), (207, 665, 1143), (218, 668, 1149), (233, 677, 1146), (243, 690, 1138), (253, 704, 1126), (261, 713, 1110), (260, 725, 1093), (258, 739, 1080), (257, 754, 1067), (255, 771, 1056), (253, 785, 1044), (254, 797, 1027), (253, 803, 1013), (251, 805, 1003), (249, 805, 992), (246, 803, 982), (242, 800, 971),
                       (243, 795, 963), (242, 789, 955), (237, 785, 949), (230, 785, 946), (222, 785, 948), (215, 779, 953), (211, 772, 960), (208, 770, 970), (206, 773, 981), (207, 778, 992), (208, 780, 1002), (210, 782, 1013), (211, 780, 1023), (211, 776, 1035), (212, 770, 1047), (215, 760, 1057), (220, 748, 1067), (230, 740, 1072),
                       (243, 731, 1077), (257, 727, 1078), (271, 720, 1075), (286, 712, 1068), (297, 711, 1057), (305, 706, 1045), (309, 696, 1034), (304, 690, 1023), (291, 686, 1011), (277, 688, 1007), (261, 690, 1007), (248, 695, 1013), (240, 705, 1023), (237, 710, 1036), (239, 711, 1050), (246, 708, 1064), (255, 699, 1071)]),
      ("yellow", 1.0, [(255, 699, 1071), (256, 706, 1070), (259, 703, 1073), (261, 692, 1077), (261, 675, 1080), (261, 658, 1082)])],
     [("plug", (255.5, 639, 1080), (-.3, -.95, -.1), (8, 8, 37), "plug")], [], (.15, .6, 0), 2)

loom("added-fuse-box-wires", "Added wires on the fuse box", "Cables agregados en la caja de fusibles", "scan",
     "Four light blue wires from fuses 1, 2 (two of them) and 3 and a red one from fuse 7: photos 161719, 161732 and 161808, 3 to 10 mm. They dive together under the thick air hose; where they end is not visible",
     [("light-blue", 1.6, [(501, 797, 870), (494, 796, 871), (486, 793, 877), (480, 792, 888), (478, 795, 908), (481, 797, 924), (488, 797, 936), (493, 793, 944), (495, 786, 957), (493, 784.5, 976), (490, 784.5, 994), (487, 778, 1005), (485, 762, 1008)]),
      ("light-blue", 1.6, [(501, 798, 883), (493, 801, 881), (485, 806, 883), (477, 812, 889), (472, 814, 899), (469, 808, 910), (471, 802, 922), (478, 800, 932), (486, 800, 939), (491, 796, 945), (492, 787, 957), (489.5, 784.5, 975), (486.5, 784.5, 994), (483.5, 778, 1005), (482, 763, 1008)]),
      ("light-blue", 1.6, [(501, 797, 887), (492, 798, 888), (483, 797, 892), (476, 799, 901), (474, 802, 914), (477, 801, 926), (484, 799, 936), (490, 794, 943), (489.5, 788, 956), (486, 785, 974), (483, 784.5, 993), (480, 778, 1005), (479, 764, 1008)]),
      ("light-blue", 1.6, [(501, 797, 902), (495, 801, 897), (488, 807, 893), (481, 813, 893), (475, 815, 900), (473, 814, 916), (475, 809, 928), (481, 803, 937), (489, 799, 944), (493, 794, 950), (498, 786.5, 961), (497, 784.5, 978), (494, 784.5, 995), (491, 778, 1005), (489, 762, 1008)]),
      ("red", 1.8, [(501, 797, 941), (504, 802, 934), (503, 804, 918), (497, 806, 911), (489, 803, 916), (486, 800, 927), (490, 798, 938), (496, 794, 949), (501, 787, 962), (501, 784.8, 980), (498, 784.8, 996), (494.5, 778, 1005.5), (492.5, 761, 1008)])],
     [], [(196, "17")], (.3, .6, -.05), 2)

# === Earths ==========================================================================================================================
loom("earth-engine-strap", "Earth braid from the engine to the bodywork", "Malla de masa del motor a la carrocería", "scan",
     "Flat bare braid, about 13 mm wide, from the bulkhead behind the engine down to the bell housing: photos 161545, 161547 and 161622, 3 to 10 mm. Its two bolts are hidden",
     [("braid", 6.5, [(-202, 482, 973), (-203, 484, 998), (-206, 489, 1018), (-218, 507, 1034), (-222, 511, 1042), (-221, 507, 1047), (-216.6, 489, 1048.7), (-206.3, 459.9, 1043.3), (-196.2, 421.8, 1032.8), (-195.1, 393.8, 1027.3), (-196.1, 376.8, 1025.7), (-197.3, 357.7, 1029.1), (-195.4, 341.5, 1035.5), (-181.6, 330.1, 1041.9)])],
     [("eyelet", (-202, 481, 970), (0, .4, -.9), (0, .2, 1))], [], (-.3, .25, -.1), 6, "body-earth")

loom("earth-battery-body", "Earth cable from the battery to the bodywork", "Cable de masa de batería a carrocería", "scan",
     "Thinner cables under the negative clamp: photo 151103 on the scan, 10 mm. They run behind the front panel; their bolt is not visible. Ford's drawing (catalogue 196, view A) puts it on the front panel",
     [("cable", 4.5, [(-368, 764, 1660), (-387, 765, 1676), (-403, 762, 1695), (-416, 748, 1716), (-428, 722, 1732), (-438, 690, 1738), (-446, 660, 1740)])],
     [("eyelet", (-448, 652, 1743), (0, 0, 1), (0, 1, 0))], [(196, "5"), (196, "6")], (-.2, .35, .35), 2, "body-earth")

# === At the bulkhead =================================================================================================================
loom("plug-bulkhead-a", "Multiple plug at the bulkhead, 8 ways: lamps, wipers, temperature, charge lamp", "Conector múltiple del parallamas, 8 vías (A)", "drawing",
     "Hidden behind the dashboard. Ford's two eight-way plugs sit one above the other at the bulkhead beside the fuse box (manual p. 267 and 268, inset 10); whether this car still has them can't be seen",
     [], [("plug", (590, 716, 946), (0, .1, -1), (44, 20, 34), "white-plug"), ("plug", (590, 714, 918), (0, .1, -1), (40, 17, 26), "plug")], [], (.2, .25, -.5), 7)
loom("plug-bulkhead-b", "Multiple plug at the bulkhead, 8 ways: battery, starter, coil, indicators, horn", "Conector múltiple del parallamas, 8 vías (B)", "drawing",
     "Hidden behind the dashboard, below the other one",
     [], [("plug", (590, 690, 946), (0, .1, -1), (44, 20, 34), "white-plug"), ("plug", (590, 688, 918), (0, .1, -1), (40, 17, 26), "plug")], [], (.2, .1, -.5), 7)

# === Behind the dashboard ============================================================================================================
loom("loom-dashboard", "Main loom behind the dashboard", "Mazo principal detrás del tablero", "drawing",
     "Hidden. Route of Ford's drawing (catalogue 196, no. 24): from the bulkhead and the fuse box to the driver's end of the dashboard, then along its crossmember to the passenger's side",
     [("sleeve", 6, [(603, 702, 990), (599, 708, 976), (592, 715, 962)]), ("sleeve", 6, [(602, 698, 990), (598, 693, 976), (591, 690, 962)]),
      ("sleeve", 9, [(590, 713, 906), (588, 712, 860), (580, 714, 790), (572, 722, 732), DASH_LEFT]), ("sleeve", 8, [(590, 687, 906), (584, 691, 850), (573, 702, 780), (567, 717, 732), DASH_LEFT]),
      ("sleeve", 7, [(512, 759, 898), (514, 736, 868), (530, 722, 800), (550, 722, 732), DASH_LEFT]), ("taped", 6, [(263, 764, 925), (259, 744, 907), (234, 728, 850), (190, 722, 760), DASH_MID]),
      ("taped", 11, [DASH_LEFT, (500, 727, 698), (400, 727, 698), (250, 727, 698), DASH_MID]), ("taped", 9, [DASH_MID, (0, 726, 697), (-160, 726, 697), (-340, 727, 697), DASH_RIGHT])],
     [("plug", (512, 767, 900), (0, 1, 0), (20, 70, 14), "plug")], [(196, "24")], (0, .35, -.6), 7)

loom("loom-column", "Branch to the steering column switches and the ignition switch", "Ramal a las llaves de la columna y a la llave de contacto", "drawing",
     "From the main loom under the dashboard's crossmember to the column and along it under its cover (manual p. 331, catalogue 177); ends at the switches of the inside group",
     [("sleeve", 6, [(348, 727, 698), (357, 720, 688), (371, 714, 670), (375, 713, 650), (375, 720, 625), (376, 732, 600), (377, 742, 579), (369, 752, 557), (355, 762, 534), (345, 769, 508), (342, 784, 450)]),
      ("sleeve", 4.5, [(369, 751, 559), (347, 762, 548), (320, 767, 543), (296, 767.5, 537), (276, 771, 514), (264, 776, 470)]), ("sleeve", 4, [(374, 728, 607), (366, 716, 590), (353, 710, 566), (334, 706, 547), (318, 703, 536)])],
     [("plug", (345, 787, 440), (0, .3, -1), (24, 14, 20), "plug"), ("plug", (263, 777, 466), (0, .3, -1), (22, 14, 18), "plug"), ("plug", (315, 703, 534), (-.2, 0, -1), (22, 20, 10), "white-plug")],
     [(177, "8"), (177, "9"), (177, "10")], (.1, -.15, -.5), 6)

loom("loom-instruments", "Branch to the instruments", "Ramal al tablero de instrumentos", "drawing", "One plug in the middle of the printed circuit (manual p. 270, inset 22; catalogue 59, no. 25). It passes the crossmember between the pedal bracket and the demister's duct",
     [("sleeve", 6, [(278, 727, 698), (282, 746, 700), (286, 775, 700), (287, 800, 694), (291, 818, 676), (300, 827, 652)])],
     [("plug", (300, 826, 643), (0, .47, -.88), (40, 12, 12), "plug")], [(59, "25")], (0, .3, -.5), 6)

loom("loom-dash-switches", "Wires to the switches, relays, lighter, dimmer and brake lamp in the dashboard", "Cables a teclas, relés, encendedor, reóstato y luz de falla de freno", "drawing",
     "Hidden. From the main loom under or past the crossmember to the parts of the inside group: hazard and heated window switch, cigar lighter, flasher unit, wiper relay, dimmer, brake failure lamp",
     [("sleeve", 4, [(120, 727, 698), (121, 718, 684), (122, 716, 660), (123, 717, 632), (127, 730, 610), (130, 780, 600), (125, 824, 578), (123, 832, 562)]), ("sleeve", 3.4, [(127, 734, 608), (110, 780, 602), (98, 824, 576), (97, 832, 562)]), ("sleeve", 3, [(130, 776, 601), (120, 838, 606), (111, 872, 600), (107.5, 883, 582)]),
      ("cable", 3, [(108, 734, 699), (107, 760, 702), (106, 800, 702), (105, 846, 684), (104, 866, 652), (104, 870, 642)]), ("cable", 3, [(-108, 734, 699), (-114, 760, 703), (-122, 810, 705), (-128, 848, 696), (-138, 870, 678), (-154, 873, 658), (-164, 871, 645)]),
      ("sleeve", 3.4, [(586, 727, 698), (588, 718, 684), (590, 716, 656), (594, 718, 624), (597, 728, 598), (586, 744, 556), (577, 750, 530)]), ("cable", 2.4, [(597, 729, 598), (566, 770, 580), (536, 794, 548), (528, 798, 530)])],
     [("plug", (123, 832, 557), (0, .3, -1), (22, 22, 12), "plug"), ("plug", (97, 832, 557), (0, .3, -1), (22, 22, 12), "plug"), ("plug", (104, 875, 636), (0, 1, 0), (24, 20, 12), "plug"), ("plug", (-168, 872, 636), (0, 1, 0), (18, 12, 12), "plug")],
     [(59, "38"), (59, "37"), (59, "45"), (59, "41"), (55, "34"), (196, "28"), (50, "22")], (.05, .3, -.55), 6)

loom("loom-console", "Wires to the radio, the heater control, the A/C unit and the console's gauges", "Cables a radio, comandos de calefacción, aire y relojes de consola", "drawing",
     "Hidden. From the main loom to the parts of the inside and systems groups; the gauges' places are measured in photos 162305 and 162322",
     [("sleeve", 4, [(-14, 732, 702), (-20, 750, 706), (-26, 780, 706), (-27, 806, 692), (-18, 812, 681)]), ("sleeve", 3.4, [(-30, 732, 700), (-38, 750, 703), (-36, 826, 702), (-22, 855, 668), (-16, 858, 650)]),
      ("cable", 3, [(-60, 722, 700), (-61, 706, 704), (-56, 680, 706), (-49, 656, 702)]),
      ("sleeve", 5, [(140, 727, 698), (166, 716, 692), (204, 694, 684), (226, 654, 662), (228, 604, 638), (212, 552, 606), (168, 517, 581), (110, 506, 562), (70, 514, 548), (44, 528, 532)]), ("sleeve", 3.4, [(96, 506, 556), (30, 500, 552), (-40, 510, 542), (-62, 526, 530)]),
      ("sleeve", 4, [(110, 506, 561), (70, 500, 530), (20, 496, 504), (-14, 492, 488)]), ("cable", 3, [(60, 502, 526), (62, 505, 514)]), ("cable", 2.4, [(10, 495, 500), (6, 472, 486), (-4, 452, 466), (-13, 449, 444)])],
     [("plug", (-18, 812, 675), (0, 0, -1), (30, 14, 12), "plug"), ("plug", (-16, 858, 643), (0, 0, -1), (20, 10, 10), "plug"), ("plug", (-18, 491, 483), (0, 0, -1), (30, 14, 12), "plug"), ("plug", (62, 511, 503), (0, 1, 0), (24, 20, 14), "plug")],
     [(59, "52"), (225, "3"), (45, "13"), (226, "7")], (0, .1, -.6), 6)

loom("loom-brake-light", "Wires to the brake light switch", "Cables al interruptor de luz de freno", "drawing", "From the main loom to the switch above the brake pedal (manual p. 268, inset 5)",
     [("cable", 2.6, [(362, 727, 698), (356, 712, 712), (344, 690, 744), (332, 669, 770), (328, 663, 782)])], [("plug", (328, 662.5, 787), (0, 0, 1), (16, 10, 14), "plug")], [(143, "8")], (0, -.2, -.45), 6)

# === Doors and roof ==================================================================================================================
loom("loom-door-driver", "Wires to the driver's door switch and door speaker", "Cables al interruptor y al parlante de la puerta del conductor", "drawing",
     "Over the kick panel into the front pillar, where the switch sits; the speaker is measured by the inside group. Where the speaker's wires go through the pillar can't be seen. Ford's looms: catalogue 196, no. 26, and page 213",
     [("sleeve", 4, [DASH_LEFT, (590, 740, 703), (612, 746, 704), (650, 746, 706), (674, 728, 709), (685, 706, 708), (687, 670, 703), (688, 640, 700), (696, 620, 697), (714, 606, 695), (730, 602, 690), (737, 602, 683)]),
      ("cable", 2.4, [(694, 622, 698), (716, 592, 706), (746, 570, 714), (772, 560, 712)]), ("rubber", 6, [(772, 560, 712), (779, 559, 700), (781, 560, 684), (779, 562, 668)]),
      ("cable", 2.4, [(779, 562, 668), (775, 566, 640), (765, 572, 615), (752, 580, 598), (746, 598, 552), (742, 612, 500), (739, 616, 480)])],
     [("plug", (738, 602, 677), (.1, 0, -1), (12, 10, 10), "plug"), ("plug", (738, 616, 472), (-1, 0, 0), (16, 8, 10), "plug")], [(196, "25"), (196, "26")], (.45, .1, 0), 7)

loom("loom-door-passenger", "Wires to the passenger's door switch and door speaker", "Cables al interruptor y al parlante de la puerta del acompañante", "drawing",
     "The hole of the switch is seen in photo 162320. The rest as on the driver's side",
     [("sleeve", 4, [DASH_RIGHT, (-590, 740, 703), (-612, 746, 704), (-650, 746, 706), (-674, 728, 709), (-685, 706, 708), (-687, 670, 703), (-688, 640, 700), (-696, 620, 697), (-714, 606, 695), (-730, 602, 690), (-737, 602, 683)]),
      ("cable", 2.4, [(-694, 622, 698), (-716, 592, 706), (-746, 570, 714), (-772, 560, 712)]), ("rubber", 6, [(-772, 560, 712), (-779, 559, 700), (-781, 560, 684), (-779, 562, 668)]),
      ("cable", 2.4, [(-779, 562, 668), (-775, 566, 640), (-765, 572, 615), (-752, 580, 598), (-742, 598, 552), (-720, 612, 500), (-702, 616, 478)])],
     [("plug", (-738, 602, 677), (-.1, 0, -1), (12, 10, 10), "plug"), ("plug", (-696, 616, 472), (1, 0, 0), (16, 8, 10), "plug")], [(196, "25"), (196, "26")], (-.45, .1, 0), 7)

loom("loom-roof-lamps", "Wires to the two interior lamps in the roof", "Cables a las luces interiores de techo", "drawing",
     "Hidden. They end at the lamps of the inside group, which are measured in photos. Between them Ford's route: up inside the driver's windscreen pillar to the front lamp, and through the hole in the shelf panel and up the driver's rear pillar to the rear one (catalogue 197, views J and K)",
     [("cable", 3, [DASH_LEFT, (600, 748, 703), (640, 762, 698), (664, 774, 684), (684, 786, 662), (693, 806, 624), (696, 846, 590), (696, 880, 569), (699, 930, 538), (699, 1000, 488), (662, 1100, 378), (638, 1150, 325), (619, 1200, 262), (598, 1240, 214), (560, 1258, 194), (480, 1268, 186), (300, 1282, 184), (120, 1287, 182), (-30, 1286, 180), (-37, 1276, 178)]),
      ("cable", 3, [(640, 696, -1290), (650, 780, -1340), (646, 880, -1398), (640, 930, -1420), (644, 980, -1400), (650, 1030, -1372), (640, 1080, -1320), (624, 1120, -1266), (598, 1155, -1212), (558, 1185, -1160), (500, 1205, -1124), (400, 1222, -1108), (300, 1230, -1104), (120, 1236, -1101), (20, 1238, -1100), (-6, 1237, -1099)])],
     [("plug", (-37, 1271, 176), (0, -1, 0), (30, 20, 8), "plug"), ("plug", (-8, 1233, -1099), (0, -1, 0), (24, 12, 6), "plug")], [(197, "43"), (197, "45"), (197, "26")], (0, .45, 0), 7)

# === To the rear =====================================================================================================================
loom("loom-sill", "Main loom along the driver's sill to the rear", "Mazo principal por el zócalo izquierdo hacia atrás", "drawing",
     "Hidden under kick panel, sill plate and side trim. Ford's route (manual p. 267, catalogue 196 and 197, view Z): inside the driver's sill, over the wheel arch, through the opening beside the rear seat into the boot",
     [("taped", 8, [DASH_LEFT, (604, 729, 704), (640, 730, 706), (662, 727, 706), (677, 712, 701), (684, 690, 692), (685, 660, 686), (685, 620, 684), (685, 520, 684), (684, 420, 680), (683, 360, 655), (682, 330, 615), (681, 319, 555), (679, 319, 440), (679, 319, 0), (679, 319, -440), (679, 321, -700), (680, 332, -795), (684, 369, -847),
                    (693, 398, -888), (692, 500, -962), (688, 608, -1062), (672, 672, -1112), (652, 713, -1160), (645, 723, -1190), (643, 714, -1235), (640, 692, -1290), (644, 664, -1420), (650, 610, -1560), (662, 580, -1700), (680, 590, -1880), (700, 640, -2010), (738, 726, -2076), (758, 748, -2092)])],
     [("plug", (762, 752, -2096), (.2, 0, -1), (40, 30, 18), "plug")], [(196, "24"), (204, "8")], (.5, .05, 0), 7)

loom("loom-tail", "Loom across the boot to the lamp on the passenger's side", "Ramal por el baúl a la luz trasera derecha", "drawing", "Behind the boot's rear panel, as on Ford's drawing (manual p. 268); laid along the body model",
     [("taped", 6, [(700, 640, -2010), (690, 622, -2070), (640, 616, -2112), (480, 616, -2128), (0, 616, -2134), (-480, 616, -2128), (-640, 616, -2112), (-700, 640, -2080), (-740, 720, -2084), (-758, 748, -2092)])],
     [("plug", (-762, 752, -2096), (-.2, 0, -1), (40, 30, 18), "plug")], [(196, "24"), (204, "8")], (0, .3, -.45), 7)

loom("loom-number-plate", "Wires to the number plate lamps", "Cables a las luces de patente", "scan",
     "The lamps stand on the rear bumper. The loop of red wire that hangs below it: photos 162514, 162518, 162520 and 162521, 10 mm. Where it goes into the boot is hidden",
     [("sleeve", 2.0, [(144, 554, -2226), (145, 538, -2214), (143, 520, -2205), (139, 507, -2204)]), ("red", 1.4, [(139, 507, -2204), (133, 503, -2204), (118, 503, -2204), (104, 508, -2204), (94, 515, -2204)]),
      ("cable", 1.4, [(139, 504, -2203), (132, 499, -2203), (118, 499, -2203), (104, 504, -2203), (94, 512, -2203)]), ("grey-cable", 1.6, [(95, 514, -2204), (88, 523, -2205), (82, 536, -2204), (78, 556, -2186), (78, 590, -2156), (78, 614, -2136)]),
      ("grey-cable", 1.1, [(90, 519, -2204), (84, 520, -2206), (76, 512, -2208), (70, 521, -2212), (56, 544, -2224), (0, 552, -2232), (-60, 554, -2232), (-108, 552, -2230), (-122, 553, -2226)])],
     [("plug", (78, 616, -2134), (0, 1, 0), (12, 10, 14), "plug")], [(204, "15"), (205, "15")], (0, -.1, -.6), 5)

loom("loom-tank-sender", "Wires to the fuel gauge sender", "Cables al medidor de nafta", "drawing", "Ford's lead (catalogue 196, no. 47; manual p. 269, inset 16), from the wheel arch across the car behind the rear seat and down through the floor to the sender of the systems group in the tank's front wall",
     [("cable", 2.6, [(644, 664, -1420), (610, 684, -1404), (572, 672, -1398), (556, 600, -1394), (520, 566, -1390), (380, 560, -1388), (0, 560, -1388), (-240, 560, -1392), (-296, 557, -1412), (-322, 551, -1448), (-331, 538, -1474), (-332, 521, -1481), (-331, 490, -1482), (-330, 450, -1479), (-330, 412, -1475), (-331, 392, -1481)])],
     [("grommet", (-332, 521, -1481), (0, 1, 0), 3, 11), ("plug", (-331, 385.5, -1489), (0, -.34, -.94), (22, 12, 10), "plug")], [(196, "47"), (169, "2")], (-.1, .2, -.3), 7)

loom("loom-rear-window", "Wires of the heated rear window", "Cables de la luneta térmica", "drawing",
     "The two ends at the glass from photos 162428, 162430 and 162433, 5 mm. The feed runs from the relay at the driver's end of the dashboard with the sill's loom and through the hole in the shelf panel (catalogue 197, no. 71, view Y), the earth goes to a screw at the pillar in the boot (no. 68, view W)",
     [("sleeve", 4, [DASH_LEFT, (590, 716, 703), (598, 690, 706), (608, 662, 710), (626, 654, 708), (634, 655, 707)]),
      ("sleeve", 3.6, [(643, 655, 707), (656, 655, 713), (663, 676, 720), (666, 700, 722), (676, 708, 722), (681, 690, 718), (682, 600, 712), (682, 480, 706), (681, 400, 694), (679, 345, 660), (678, 312, 610), (678, 305, 540), (678, 305, 0), (678, 305, -440), (678, 307, -700), (680, 324, -800), (684, 370, -860), (694, 404, -898), (692, 500, -962),
                       (687, 610, -1060), (672, 672, -1112), (650, 724, -1168), (642, 744, -1200), (644, 780, -1270), (650, 850, -1360), (644, 905, -1405), (636, 930, -1424), (632, 1000, -1450), (620, 1050, -1474), (606, 1094, -1490)]),
      ("cable", 2.6, [(-602, 1098, -1462), (-622, 1040, -1446), (-638, 965, -1426), (-640, 930, -1420), (-645, 880, -1412), (-672, 800, -1392), (-692, 745, -1381)])],
     [("plug", (640, 663, 706), (0, 1, 0), (28, 24, 12), "plug"), ("plug", (604, 1104, -1493), (0, 1, 0), (9, 5, 16), "plug"), ("plug", (-599, 1104, -1461), (0, 1, 0), (9, 5, 16), "plug"), ("eyelet", (-700, 728, -1378), (1, 0, 0), (.3, 1, 0))],
     [(197, "71"), (197, "68"), (197, "65")], (.2, .35, -.3), 7)

loom("loom-speakers", "Wires to the rear speakers", "Cables a los parlantes traseros", "estimated", "The two speakers in the rear shelf are measured by the inside group. Their wires are hidden, their route is a guess: the passenger's sill and the hole in the shelf panel",
     [("cable", 2, [(-22, 806, 666), (-30, 782, 690), (-46, 754, 703), (-80, 740, 705), (-130, 740, 705), (-300, 740, 705), (-560, 740, 705), (-620, 742, 705), (-660, 738, 706), (-678, 714, 704), (-685, 680, 694), (-685, 600, 688), (-685, 480, 688), (-682, 400, 680), (-680, 345, 650), (-679, 320, 600), (-679, 316, 540), (-679, 316, 0), (-679, 316, -440), (-679, 320, -700),
                    (-680, 332, -800), (-684, 374, -855), (-693, 400, -890), (-691, 500, -964), (-687, 606, -1064), (-672, 668, -1114), (-650, 716, -1164), (-642, 732, -1196), (-644, 780, -1270), (-650, 850, -1360), (-645, 905, -1405), (-638, 928, -1418), (-620, 940, -1416), (-560, 941, -1408), (-265, 941, -1402), (265, 941, -1402)]),
      ("cable", 2, [(-265, 941, -1402), (-265, 950, -1401), (-265, 962, -1400)]), ("cable", 2, [(258, 941, -1402), (264, 947, -1401), (265, 962, -1400)])],
     [("plug", (-265, 967, -1400), (0, 1, 0), (12, 6, 12), "plug"), ("plug", (265, 967, -1400), (0, 1, 0), (12, 6, 12), "plug")], [], (0, .4, -.2), 7)

# === What the photos show =======================================================================================================
# Middle lines of looms as drawn by hand in the photos, in the pixels of ../photos.py. check.py tells how far the looms lie from them.
SEEN = {
    "loom-engine-bay-driver": [("161704", [(1003, 1090), (985, 1140), (975, 1190)]), ("161704", [(985, 1520), (983, 1600), (980, 1680), (973, 1790), (963, 2115), (963, 2440)]), ("161708", [(660, 810), (625, 880), (590, 950), (560, 1030), (535, 1110)]), ("151123", [(1220, 760), (1230, 1000)])],
    "loom-headlamp-relay": [("161704", [(891, 1241), (906, 1226), (934, 1223), (953, 1241), (966, 1267), (983, 1276), (1002, 1259)]), ("161708", [(345, 1181), (390, 1144), (442, 1138), (540, 1185), (592, 1260), (622, 1350), (690, 1425), (758, 1369)]), ("161704", [(861, 1265), (889, 1297), (914, 1340), (936, 1387), (957, 1421), (966, 1443)]), ("161708", [(304, 1238), (345, 1335), (412, 1410), (458, 1538), (488, 1710), (525, 1838), (540, 1890)])],
    "loom-front": [("151047", [(2406, 225), (2409, 251), (2415, 283), (2425, 386), (2440, 421), (2459, 463), (2481, 502)]), ("151050", [(2372, 784), (2378, 836), (2387, 888), (2400, 957), (2417, 1029)]), ("151123", [(890, 2674), (844, 2682), (802, 2689), (751, 2697), (700, 2707)])],
    "loom-lamps-left": [("151107", [(649, 1316), (659, 1335), (670, 1350), (675, 1365), (669, 1378), (655, 1383), (641, 1378), (629, 1363), (620, 1346), (611, 1333), (599, 1327)]), ("151110", [(548, 1056), (534, 1050), (522, 1040), (513, 1022), (504, 1002), (490, 988), (478, 982)]), ("151047", [(2400, 84), (2427, 97), (2445, 115), (2464, 141), (2480, 148), (2497, 146), (2506, 140)]), ("151050", [(2362, 672), (2381, 685), (2403, 703), (2418, 723), (2434, 739), (2456, 744)]), ("151107", [(649, 1309), (626, 1282), (609, 1268), (592, 1258), (577, 1257), (560, 1264), (551, 1279), (550, 1298), (557, 1322), (566, 1346), (573, 1369)]), ("151110", [(542, 982), (522, 960), (500, 934), (478, 916), (458, 910), (442, 912), (429, 926), (425, 948), (428, 970), (436, 994), (446, 1020)]), ("151047", [(2472, 152), (2489, 168), (2511, 190)]), ("151047", [(2374, 0), (2372, 25), (2378, 49), (2386, 66), (2396, 78), (2426, 104)]), ("151050", [(2361, 560), (2350, 580), (2346, 602), (2351, 628), (2363, 650), (2383, 664), (2397, 678)]), ("151107", [(655, 1314), (641, 1319), (624, 1329), (611, 1344), (608, 1363), (611, 1385), (617, 1404)]), ("151110", [(538, 993), (514, 1000), (496, 1012), (489, 1028), (490, 1056), (498, 1086)]), ("151047", [(2420, 254), (2432, 289), (2457, 325), (2489, 357), (2518, 370)]), ("151050", [(2386, 815), (2395, 853), (2421, 891), (2452, 916), (2478, 929)])],
    "loom-lamps-right": [("151103", [(900, 240), (800, 278), (700, 325), (600, 385), (510, 450), (400, 540), (325, 595)]), ("151059", [(1551, 653), (1433, 643), (1300, 675), (1197, 727), (1116, 793)]), ("151031", [(2025, 1134), (2200, 1140), (2375, 1130), (2525, 1085), (2663, 1000), (2788, 913), (2913, 846), (3050, 800)]), ("151040", [(1575, 1190), (1713, 1194), (1863, 1172), (2013, 1104), (2125, 1031), (2225, 988)]), ("151040", [(2438, 903), (2500, 869), (2550, 838), (2588, 815)])],
    "loom-bulkhead": [("161812", [(539, 1071), (574, 1049), (613, 1025), (653, 1001), (692, 975), (735, 951), (775, 935), (810, 923)]), ("161812", [(1418, 905), (1492, 919), (1558, 934), (1601, 946), (1645, 960), (1693, 973)]), ("161758", [(1277, 1027), (1154, 1073), (1077, 1119), (1000, 1173), (923, 1227), (846, 1281), (769, 1342), (692, 1388), (615, 1415), (538, 1442)]), ("161603", [(962, 257), (1022, 281), (1082, 311), (1127, 343), (1186, 387), (1236, 526), (1257, 635), (1269, 809), (1279, 984), (1284, 1136)]), ("161758", [(1060, 1335), (1000, 1360), (900, 1400), (800, 1440)]), ("161606", [(930, 1248), (960, 1295), (985, 1351), (1007, 1407)]), ("161601", [(1228, 529), (1230, 572), (1232, 660), (1233, 747), (1231, 899), (1229, 1000), (1233, 1100), (1243, 1200), (1256, 1300)]), ("161557", [(984, 44), (979, 89), (968, 178), (956, 267), (940, 422), (923, 500), (915, 600), (914, 700), (915, 800)]), ("161603", [(1292, 722), (1304, 897), (1310, 1071), (1313, 1200), (1315, 1300), (1326, 1400), (1333, 1450)]), ("161545", [(1182, 334), (1152, 388), (1113, 442)])],
    "loom-engine-bay-passenger": [("161545", [(822, 986), (788, 1063), (784, 1155), (799, 1231), (837, 1323), (883, 1400)]), ("151059", [(2681, 1230), (2630, 1118), (2578, 1015), (2509, 912), (2414, 834), (2311, 765)]), ("151059", [(1648, 696), (1579, 735), (1558, 800), (1571, 886)])],
    "loom-heater-fan": [("161545", [(799, 741), (899, 764), (1037, 794), (1144, 794), (1182, 771), (1152, 718), (1098, 649)]), ("161547", [(551, 1120), (578, 1202), (606, 1275), (569, 1339), (478, 1362), (359, 1348), (259, 1321)])],
    "loom-regulator": [("161545", [(780, 863), (784, 925), (822, 1024), (899, 1101), (1037, 1170), (1159, 1224), (1251, 1285), (1313, 1346)]), ("151059", [(2724, 1204), (2664, 1101), (2595, 1024), (2509, 981), (2423, 981), (2346, 998)])],
    "loom-starter": [("161545", [(1267, 511), (1313, 549), (1359, 595), (1420, 649), (1489, 683)]), ("161547", [(1061, 965), (1125, 1011), (1203, 1047)]), ("161630", [(630, 210), (685, 244), (753, 278), (821, 312), (880, 336)]), ("161551", [(1340, 1265), (1350, 1225), (1365, 1200), (1385, 1182), (1410, 1170), (1435, 1168), (1455, 1176)]), ("161630", [(920, 320), (927, 260), (945, 232), (975, 205), (1010, 188), (1040, 188), (1065, 198)]), ("161903", [(1282, 579), (1268, 590), (1243, 592), (1221, 592), (1204, 601), (1194, 615), (1198, 626), (1214, 626), (1234, 615), (1241, 597), (1236, 583)]), ("161906", [(635, 714), (622, 724), (606, 728), (589, 726), (574, 725), (553, 731), (533, 742), (524, 753), (528, 762), (542, 765), (564, 762)])],
    "loom-alternator": [("162022", [(270, 1280), (350, 1305), (430, 1370), (480, 1430), (510, 1485)]), ("151118", [(800, 1370), (850, 1440), (890, 1520), (912, 1590)]), ("151059", [(1622, 1170), (1644, 1265), (1661, 1368), (1670, 1454)]), ("161940", [(225, 480), (205, 590), (200, 780), (235, 830), (320, 870), (400, 885)]), ("161934", [(912, 245), (915, 330), (900, 450), (890, 560), (930, 640), (975, 680), (1040, 705), (1110, 730)]), ("161940", [(430, 915), (540, 960), (620, 1020), (700, 1050), (780, 1030), (830, 1015)])],
    "loom-battery-plus": [("151059", [(1571, 886), (1579, 963), (1583, 1032)]), ("161542", [(1818, 916), (1802, 1007), (1791, 1087), (1786, 1167)])],
    "loom-ac-clutch": [("162022", [(850, 1330), (845, 1420), (760, 1500), (650, 1530), (560, 1590), (500, 1660), (440, 1720), (380, 1755)]), ("151118", [(1345, 1660), (1400, 1750), (1350, 1810), (1190, 1860), (1050, 1890), (950, 1940), (850, 1920)])],
    "loom-washer-pump": [("151057", [(1690, 358), (1676, 369), (1663, 383), (1659, 398), (1659, 415), (1665, 435), (1673, 457), (1680, 480), (1690, 499), (1704, 519), (1721, 536), (1733, 543), (1742, 538)]), ("151059", [(2012, 948), (1992, 965), (1977, 992), (1977, 1015), (1986, 1044), (1997, 1080), (2018, 1109), (2044, 1129), (2062, 1138), (2074, 1129)]), ("151057", [(1665, 401), (1668, 424), (1670, 446), (1673, 471), (1679, 488), (1693, 499), (1707, 513), (1721, 524), (1735, 528)]), ("151059", [(1984, 997), (1987, 1033), (1994, 1068), (2006, 1091), (2027, 1106), (2050, 1115), (2067, 1111)])],
    "loom-coil": [("161758", [(1356, 375), (1319, 319), (1450, 200), (1562, 131), (1650, 131), (1725, 212), (1775, 369)]), ("161758", [(1356, 438), (1238, 381), (1162, 294), (1156, 188), (1238, 212), (1425, 181), (1600, 212), (1712, 288), (1781, 375)])],
    "loom-gearbox": [("161630", [(118, 112), (128, 160), (137, 210), (146, 255)]), ("161622", [(903, 960), (907, 985), (910, 1025)]), ("161547", [(772, 941), (764, 1002), (760, 1042), (754, 1083), (748, 1124), (743, 1164), (736, 1205), (728, 1246), (718, 1286), (708, 1327), (690, 1367)]), ("161622", [(918, 1184), (920, 1225), (921, 1266), (919, 1306), (914, 1347), (910, 1387)]), ("161545", [(1146, 581), (1142, 630), (1141, 662), (1139, 687)]), ("161630", [(185, 560), (205, 640), (205, 720), (190, 800), (160, 880)]), ("162556", [(1118, 855), (1060, 815), (1000, 770), (950, 735), (900, 705), (850, 683), (800, 664), (750, 649), (700, 635)]), ("162546", [(2921, 896), (2900, 878), (2880, 862), (2860, 850)]), ("162542", [(1412, 929), (1395, 917), (1378, 905)])],
    "added-cables-coil": [("161812", [(504, 1224), (609, 1156), (722, 1082), (810, 1014), (897, 949), (984, 903), (1071, 875), (1158, 870), (1231, 874), (1362, 914), (1492, 955), (1623, 980)]), ("161758", [(1292, 965), (1192, 981), (1077, 1019), (962, 1073), (769, 1196), (615, 1285), (462, 1362), (308, 1409), (154, 1446)]), ("161603", [(932, 250), (975, 308), (1073, 384), (1149, 474), (1186, 548), (1218, 635), (1233, 809), (1246, 984), (1260, 1136)]), ("161601", [(1139, 389), (1161, 425), (1173, 572), (1179, 747), (1187, 899)]), ("161812", [(1732, 1053), (1776, 1077), (1819, 1099), (1867, 1106), (1891, 1088), (1885, 1064), (1859, 1047), (1754, 1016), (1623, 1005), (1492, 1021), (1318, 1066), (1158, 1112), (1071, 1131), (984, 1136), (918, 1134)]), ("161601", [(1109, 1004), (1052, 1004), (940, 976), (855, 917), (791, 832), (748, 747), (721, 640), (719, 533), (727, 427), (737, 320), (721, 245), (689, 192)]), ("161758", [(0, 624), (160, 608), (320, 576), (432, 528), (480, 464), (480, 408)]), ("161812", [(685, 1012), (653, 997), (613, 971), (574, 942), (539, 925), (513, 923), (498, 934), (498, 949), (522, 979), (565, 1023), (594, 1060)]), ("161812", [(759, 1034), (792, 1049), (814, 1071), (823, 1097), (814, 1106)]), ("161812", [(949, 888), (984, 875), (1027, 868), (1062, 851), (1093, 840)]), ("161758", [(500, 1390), (437, 1368), (391, 1345), (353, 1310), (322, 1265), (291, 1221), (253, 1198), (192, 1187), (153, 1187)])],
    "added-wire-yellow": [("161603", [(1280, 323), (1331, 345), (1404, 401), (1451, 482), (1481, 573), (1550, 738), (1603, 785), (1655, 802), (1713, 780), (1776, 733), (1821, 705)]), ("161615", [(1034, 55), (1108, 93), (1222, 187), (1301, 309), (1345, 445), (1352, 596), (1359, 775), (1409, 811), (1481, 732), (1546, 653), (1653, 599)]), ("161615", [(1811, 535), (1861, 495), (1894, 445), (1903, 395)]), ("161617", [(1779, 953), (1784, 902), (1761, 795), (1704, 694), (1611, 622), (1510, 612), (1374, 632), (1213, 613), (1008, 601), (828, 603), (700, 626)]), ("161812", [(503, 1038), (476, 986), (448, 849), (455, 739), (500, 656), (572, 632), (620, 610), (690, 560)]), ("161758", [(1100, 1450), (1098, 1300), (1090, 1180), (1055, 1045), (1030, 1012), (975, 1020), (930, 1055), (870, 1105)]), ("161758", [(760, 1285), (730, 1350), (705, 1440)]), ("161617", [(900, 1078), (1065, 1053), (1223, 1014), (1324, 964), (1363, 859), (1372, 723), (1346, 610), (1305, 536), (1254, 464), (1192, 405), (1115, 362), (1033, 345), (956, 364), (885, 426), (828, 513), (809, 590)]), ("161812", [(792, 945), (778, 835), (792, 725), (805, 653), (723, 673), (627, 694), (531, 735), (455, 787)]), ("161615", [(1029, 111), (1129, 165), (1287, 165), (1416, 108), (1459, 79)]), ("161605", [(850, 748), (893, 757), (927, 761)]), ("161605", [(970, 740), (1013, 710), (1053, 697), (1093, 703), (1127, 717)])],
    "added-fuse-box-wires": [("161719", [(743, 519), (692, 455), (660, 415), (639, 401), (612, 423), (601, 476), (612, 524), (628, 572)]), ("161719", [(735, 599), (737, 561), (724, 529), (703, 521), (679, 535), (672, 567), (676, 599)]), ("161808", [(1461, 861), (1522, 850), (1578, 822), (1611, 778), (1594, 711), (1544, 661)])],
    "earth-engine-strap": [("161545", [(1125, 592), (1155, 582), (1185, 580), (1210, 597), (1222, 625), (1220, 660), (1214, 695), (1222, 740), (1240, 780), (1274, 822)]), ("161547", [(765, 962), (790, 964), (815, 974), (845, 995), (865, 1015), (872, 1050), (879, 1093), (890, 1120), (916, 1156), (952, 1184)])],
    "earth-battery-body": [("151103", [(610, 885), (500, 830), (410, 765), (350, 710), (315, 665)])],
    "loom-number-plate": [("162520", [(975, 505), (985, 540), (1000, 547), (1040, 549), (1100, 520), (1112, 503)])],
}
