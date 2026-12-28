"""Every size of the inside of the car, in one place.

Millimetres, in the car's axes (see ../FORMAT.md): x to the driver's side, y up, z forward, origin on the road midway between
the wheels. Things that the car has on both sides are given for the driver's side and mirrored.

Where a number comes from is noted as
  [p] seen in two or more photos with solved cameras, good to 5 mm unless it says otherwise
  [1] read off one photo, on a surface whose place is known
  [c] parts catalogue with its page          [d] proportion of a catalogue drawing
  [w] the web: size of the part as shops and owners give it          [a] given by another group of models
  [e] an estimate: hidden on this car, or nothing better was found

The cameras of the cabin photos are those of the website's photos/cameras.json. Matching 27,000 points between the photos moved each
of them by 0.3 to 5 mm; that is how well they agree with each other. In these photos the middle of the cabin lies 10 to 13 mm
to the passenger's side of the bodywork's middle. The parts stay where the photos show them, as those of the other groups do.
"""

# === Dashboard ========================================================================================================
# A plane is given by its normal, its distance from the origin along it, and the height at which its drawing begins.
DASH_PLANE = ((0, .3127, -.9498), -222.6, 787.0)      # [p] front of the wood panel, glovebox lid and vent panel: 2 mm over 15000 points
PANEL = [(-119, 787), (-119, 920), (536, 920), (575, 900), (588, 860), (594, 787)]     # [p] (x, y) the wood panel; its driver's end [p] 10 mm
PANEL_ROUND = (3, 4, 26, 26, 10, 3)
WINDOW = (146.0, 461.0, 810.0, 910.0)         # [p] x from, to, y from, to of the opening for the instruments
LIGHTER = (107.5, 887.5, 17.0)                # [p] x, y, outer radius
SWITCHES = (83.5, 136.5, 810.0, 859.5)        # [p] x from, to, y from, to of the plate with the two rocker switches
HEATER_OPENING = (-111.0, 67.0, 868.5, 912.0) # [p] behind it lies the heater control of ../systems
RADIO = (-112.0, 70.5, 811.0, 861.5)          # [p] frame of the radio
PANEL_SCREWS = [(124, 797), (-85, 798), (478, 799)]    # [p] two; the third [c 59, fig 34], hidden by the steering wheel
VENT_LEFT, VENT_RIGHT, VENT_R = (522.0, 862.0), (-570.0, 835.0), 32.0      # [p] middles 10 mm and 5 mm; radius 1 mm
DIMMER = (528.0, 805.0, 8.0)                  # [d 59] knob below the vent, hidden by the steering wheel in the photos
LID = (-514.0, -122.0, 783.0, 885.0)          # [p] glovebox lid
LID_KNOB = (-323.0, 858.0, 20.0, 27.0)        # [p] x, y, radius, how far it stands out
VENT_PANEL = [(-519, 783), (-519, 886), (-572, 887), (-592, 868), (-612, 784)]       # [p] (x, y) the panel round the passenger's vent
GLOVEBOX_DEEP = 160.0                         # [e] just clears the water channel of ../structure

# Section of the lower steel panel, (z, y) from the top of its lip to the lower edge
STEEL = [(512, 789), (497, 784), (491.5, 775), (491, 757), (505, 744), (530, 724), (583, 685), (602, 673)]      # [p]
# At both ends it bends forwards to the door's seal: by height, how far from the car's middle that begins, driver's side [1], passenger's [p]
STEEL_BENDS = {1: [(672, 627), (700, 619), (730, 604), (780, 588)], -1: [(672, 657), (693, 655), (730, 648), (770, 641.5)]}
DASH_SEAL = [(675, 608), (700, 603), (740, 592), (777, 575), (800, 564), (840, 545), (880, 520), (920, 490), (950, 463)]      # (y, z) where the dashboard meets it [p], and the seals of ./doors.py lie
DASH_SEAL_X = {1: [(675, 687), (840, 684), (880, 677), (920, 663), (950, 648)], -1: [(675, 697), (777, 694.5), (840, 689.5), (880, 684), (920, 677), (950, 671)]}     # [p] at the passenger's door, three photos. Driver's: the seal
COLUMN_NOTCH = [(425, 822), (420, 762), (440, 712), (468, 660), (468, 600), (150, 600), (150, 660), (172, 712), (196, 760), (214, 789), (214, 822)]     # [1] (x, y)
PANEL_NOTCH = [(214, 780), (222, 806), (392, 806), (400, 780)]                 # [d 59] (x, y) in the lower edge of the wood panel, behind the column's cover
BRAKE_LAMP = (574.0, 746.5)                   # [1] x, y on the steel panel
LEVER_STRIP = (447.0, 474.0, 750.0, 706.0)    # [1] x from, to, y from, to: bonnet release handle [c 31, fig 20]

# Crash pad: heights and places of its edges
PAD_TOP = [(-640, 958), (-300, 963), (-170, 963), (-110, 972), (300, 973), (640, 966)]      # [p] (x, y) at the front of the pad, z 480
PAD_FALL = [(440, 0), (560, 0), (680, 20), (760, 36)]    # [p] (z, how much lower than that the top is further forward)
PAD_LIP = [(-640, 900), (-560, 906), (-172, 907), (-146, 928), (-112, 951), (560, 952), (640, 940)]      # [p] (x, y) lower edge of its lip
PAD_FRONT = [(-645, 474), (-560, 466), (-300, 455), (560, 455)]        # [p] (x, z) of that lip
PAD_RISE = .40                                # [p] its underside falls by this towards the panel: 32 mm over 80
PAD_LOW = 776.0                               # [p] y of the lower edge of its ends
# Each end comes down beside the panels. By height: from where to where, off the car's middle, its lip goes, how far forward (z) that
# stands, and where the cheek behind it meets the panel. Driver's end: lip [p] in six photos, 2 mm among each other, the wood panel's edge
# [p] in two, 5 mm. Passenger's: lip [p] in two, 3 mm, and the edge of the vent panel
PAD_ENDS = {
    1: {"inner": [(783, 600), (820, 590.5), (860, 580), (900, 569), (930, 560)], "outer": [(783, 613), (820, 610), (860, 603.5), (900, 593.5), (930, 583.5)],
        "z": [(783, 488), (860, 472), (930, 458)],
        "panel": [(787, 590), (803, 587), (820, 584), (850, 578), (860, 575.5), (877, 569.5), (889, 562), (896, 555), (902, 546), (909, 530)]},
    -1: {"inner": [(783, 630.5), (860, 630.5), (880, 626.5), (900, 616)], "outer": [(783, 641.5), (860, 641.5), (880, 638), (900, 628)],
         "z": [(785, 488.5), (820, 482), (860, 476.5), (900, 470)], "panel": [(784, 614), (868, 594), (887, 575)]},
}
PAD_REAR = [(0, 704), (300, 688), (500, 632), (600, 584), (690, 556)]              # [e] (x, z) where it ends, ahead of the windscreen's rubber and the water channel

# Ashtray and the moulding round it (catalogue 55, figs 22 and 35)
MOULDING_X = 189.0                            # [p] its left end
MOULDING_FRONT = [(495, 760.5), (499, 748), (500, 700), (499, 684), (506, 678), (560, 675), (577, 675)]          # [p] section (z, y)
MOULDING_END = [(675, -207.6), (692, -207.6), (724, -211), (745, -214.5), (760.5, -217.5)]     # [p] (y, x) its right end, three photos, 1 to 2 mm
MOULDING_ROUND = [(675, 42), (692, 34), (724, 16), (745, 8), (760.5, 3)]                       # [p] (y, radius) of the corner there
MOULDING_LOW = [(440, 688), (620, 667.5)]     # [p] (z, y) line of its lower edge
ASHTRAY = (-96.0, 43.0, 704.5, 760.0)         # [p] x from, to, y from, to
ASHTRAY_GRIP = (-79.0, 41.0, 712.0)           # [p] x from, to, top of the recess for the fingers

# === Instruments ======================================================================================================
FACE_PLANE = ((0, .4699, -.8827), -94.8, 795.0)       # [p] grey front plate round the dials: 3 mm over 30000 points
FACE_X, FACE_Y = (147.0, 453.0), (796.0, 889.0)       # [p] its right end is hidden
SPEEDOMETER, TACHOMETER, MIDDLE_DIAL = (392.0, 843.5, 44.0), (202.0, 842.5, 44.5), (299.5, 854.0, 33.5)          # [p] x, y, radius
LAMPS_X, LAMPS_Y, LAMP_SIZE = (339.0, 319.5, 300.0, 281.0, 262.0), 811.5, (13.0, 19.0)       # [p] left indicator, oil, high beam, charge, right indicator
RESET_KNOB = (430.0, 808.5, 22.0)             # [p] x, y, length
DIAL_BEHIND = 12.0                            # [1] photo 162335: at this depth the marks of both dials lie on circles about their middles, 0.3 mm
SPEED_SCALE = [(0, 221), (20, 200), (40, 172), (60, 144.5), (80, 116.5), (100, 88), (120, 59.5), (140, 31.5), (160, 3.5), (180, -24.5), (200, -52.5)]     # [1] km/h, degrees from the right, anticlockwise as the driver sees it; 0 to 100 measured, the rest goes on evenly
REVS_SCALE = [(0, 216), (5, 205), (10, 188.7), (20, 151.8), (30, 114.6), (40, 77.8), (50, 41), (60, 4), (70, -33)]              # [1] 0 to 40 measured
COUNTERS = ((-14.3, 24.8, 5.0, 5.2), (12.2, 24.2, 4.6, 6.0))          # [1] total and trip: height over the middle of the dial, width of the window, height and distance of the figures
NEEDLE_SPEED, NEEDLE_TACHO = (217.0, 44.0), (213.3, 43.0)             # [1] degrees, length
SMALL_DIAL = dict(plate=12.0, strip=4.5, front=-1.5, back=-9.0)       # [1] fuel and temperature: their plates begin this far from the middle, with a strip between two dark slots; depths
SMALL_NEEDLES = [(0, 0), (1, 47)]             # [e] from empty or cold to full or hot, millimetres up their slots
CASE_DEEP = 62.0                              # [d 59] of the rear housing, behind the front plate
SPEEDO_DRIVE = (83.7, 284.4, 549.1)           # [a] outer end of `speedometer-gear` in ../drivetrain
# [e] beside the clutch pedal, along the toe board below the pedals, through the hole that ../structure has in it, with the one grommet of Ford's drawing, and back along the gearbox
SPEEDO_CABLE = [(400, 842, 640), (446, 806, 676), (466, 752, 714), (470, 690, 780), (470, 600, 850), (466, 520, 892), (440, 455, 902), (390, 408, 887), (340, 374, 871), (296, 346, 860), (264, 322, 860), (249, 303, 860),
                (234, 280, 846), (206, 263, 808), (184, 262, 776), (172, 270, 713), (160, 280, 660), (147, 284, 607)]
SPEEDO_GROMMET = (249, 303, 860)             # [a] hole in the toe board of ../structure

# === Doors ============================================================================================================
DOOR_HINGES = {"driver": {"point": [.812, .6, .672], "axis": [0, -1, 0], "open": 48}, "passenger": {"point": [-.812, .6, .672], "axis": [0, 1, 0], "open": 48}}       # [a] as body/taunus-coupe.glb has them

# === Console and air conditioning =====================================================================================
CONSOLE_PLANE = ((0, .4719, -.8815), -130.1, 460.0)   # [p] grey front of the console: 5 mm over 53000 points

# === Steering column: cover, lock and stalks ==========================================================================
# The column's line is that of ../front: from the middle of the steering wheel, leaning down and slightly inwards.
COLUMN_AT, COLUMN_LEAN, COLUMN_YAW = (308.0, 851.0, 286.0), 24.3, 2.8         # [a]
# Edges of the cover, by distance along the column from the wheel's middle: across (+ to the driver's side) and up from the line
COVER_RIGHT = [(133, -46), (146, -52), (160, -60), (180, -69), (200, -72), (225, -78), (250, -88), (270, -93), (320, -95)]       # [p] 3 mm
COVER_LEFT = [(133, 50), (150, 58), (170, 78), (200, 88), (250, 92), (320, 94)]        # [1] from its outline before the steel panel
COVER_TOP = [(133, 40), (146, 42), (165, 43), (200, 45), (320, 47)]                    # [p] 3 mm
COVER_LOW = [(133, -52), (146, -59), (165, -70), (200, -76), (250, -80), (320, -78)]   # [p] 4 mm
COVER_FROM, COVER_TO, COVER_SPLIT = 136.5, (248.0, 296.0), -2.5      # [p] right behind the collar of the wheel, [e] hidden behind the dashboard, [p] height of the joint between its halves
LOCK_AT, LOCK_WAY = (247.5, 715.5, 489.0), (-.93, .15, -.33)                   # [p] twelve photos, 3 mm; [1] its direction, 8 degrees
LOCK_R, LOCK_CORE_R = 15.8, 11.2              # [1]
LOCK_LONG = 74.0                              # [d 177]
STALK_WIPER = [(262, 786, 432), (243, 790, 425), (178, 805, 396), (112, 824, 371)]          # [p] tip 5 mm, root 10 mm
STALK_LIGHT = [(258, 762, 458), (234, 770, 453), (200, 781, 446), (130, 803, 437)]          # [p] 5 mm
STALK_INDICATOR = [(352, 795, 420), (374, 798, 412), (440, 800, 394), (537, 802, 374)]      # [p] tip 10 mm

# === Electrical parts =================================================================================================
PLATE_LAMP = (133.0, 607.0, -2245.0, 64.0, 19.0, 40.0)      # [p] middle x, foot y, middle z, width, height, depth: clipped onto the top of the rear bumper
FLASHER = (-168.0, 924.0, 636.0)              # [d 196, view F] hangs from the shelf behind the dashboard, about in the middle
WIPER_RELAY = (104.0, 924.0, 640.0)           # [e] hidden; hangs from the same shelf
WINDOW_RELAY = (640.0, 716.0, 706.0)          # [d 197, view Y] at the driver's end, beside the door pillar
HORN_RELAY = (572.0, 700.0, 1772.0)           # [d 196, view H] under the front end of the driver's inner wing
DEMISTER = dict(top=917.0, slit=(78.0, 298.0), z=(694.0, 708.0), neck=(136.0, 806.0, 742.0), way=[(112, 752, 756), (78, 700, 766)], foot=(56.0, 646.0, 784.0))      # [d 47] driver's side; the other one mirrored about the heater box
DEMISTER_RIGHT = dict(top=917.0, slit=(-78.0, -298.0), z=(694.0, 708.0), neck=(-206.0, 806.0, 742.0), way=[(-208, 752, 758), (-212, 700, 768)], foot=(-216.0, 646.0, 786.0))

# Evaporator unit. Its front is flat and leans back, and the whole unit is tilted nose up. All of its front [p] four to six photos, 1 to 2 mm
AC_JOINT, AC_TILT = (622.0, 542.0), 18.3      # [p] y, z in the middle of the joint between the grey front and the black housing; tilt from that joint and from the housing's flange, degrees
AC_FRONT_X = (-146.5, 165.0)                  # x between which the front's section stays the same
AC_FRONT = [(556, 668), (515, 676), (506, 674.5), (502.5, 670.3), (479.7, 630.5), (476.3, 623.5), (476.2, 619), (479, 616.3), (487, 605.5), (496, 595), (508, 584), (517, 578), (527.4, 577.5)]        # section (z, y) from the joint over the top, down the front and back underneath
AC_NOSE = {-146.6: [(556, 668), (520, 674), (514, 671), (510.8, 666.3), (491, 623.9), (480, 621.5), (477.5, 618.2), (480, 615.8), (487, 605.5), (496, 595), (508, 584), (517, 578), (527.4, 577.5)],        # x: section, where the front turns to the passenger
           -199.2: [(556.5, 665.6), (541, 664.5), (535.5, 660.5), (532.5, 656.1), (511.9, 614.3), (509.5, 611.9), (509.2, 609.9), (510.4, 607.8), (512, 602), (515, 594), (518, 586), (522, 580.5), (527.4, 578.3)],
           -208.4: [(556.6, 665.2), (546, 662), (540.5, 659.5), (538.1, 656.8), (514.2, 609.3), (513.9, 607.6), (514.3, 606), (515.5, 604), (516.5, 599), (518, 592), (520.5, 586), (523.5, 581.5), (527.4, 578.6)]}
AC_MESH = (-129.5, 92.5, 631.5, 668.0)        # x, y of the perforated band
AC_NAME = (-125.0, 91.5, 647.5, 652.5, (-0.5, -36.5))         # x, y of the flat strip across it; x where the word NIPPONDENSO begins and ends
AC_VENT = (113.5, 160.5, 623.5, 668.0)        # x, y of the opening at the left end
AC_VENT_PLATE = [(120.4, 665.9, 501.3), (117.5, 630.4, 481.9), (151.3, 625.0, 487.3), (153.8, 661.0, 507.4)]         # corners of the perforated plate that closes it, from top right clockwise
AC_POST = [(509.7, 662), (498.6, 617.3)]      # (z, y) line of the thin post at the left end
AC_OPENING = [(-143.5, 666.3, 510.8), (-199.2, 656.1, 532.5), (-198.6, 614.3, 511.9), (-143.3, 623.9, 491.0)]        # corners of the louvre's opening at the right end
AC_NOZZLE = [(-151.2, 662.6, 512.5), (-196.4, 658.7, 522.8), (-194.7, 618.4, 507.7), (-148.7, 624.4, 494.4)]         # corners of the louvre itself
# The rest in the unit's own directions: u up and b back from the middle of that joint
AC_HOUSING = dict(x=(-210.0, 166.0), side=[(0, 46), (0, -44.5), (103, -70), (111, -56), (113, 52), (14, 52)], strip=(-12.0, 0.0))        # (b, u) [p] right side: four photos, 2 mm; its top [e] and left end [e] are hidden
AC_SCREWS = [(12.0, -5.0), (91.0, -5.5)]      # (b, u) [p] of the flange
AC_BRACKET = dict(bolt=(40.3, 42.5), plate=[(10.5, 71), (24, 55), (28, 37), (34, 30), (44, 28.5), (62, 31), (88, 36), (88, 71)])         # (b, u) [p] bolt and front edge; its rear edge is [e]
AC_FAN = (102.0, -10.0, 36.0)                 # [d 226] b and u of the fans' axis, radius of the wheels; the round backs of the housing are 8 mm more
AC_CORE = dict(x=(-180.0, 136.0), u=(-38.0, 42.0), b=(8.0, 56.0))              # [d 226]
# Its hoses cross the footwell in front of the pedals [c 225]. The lower one: ferrule and x 300 to 325 [p] two photos, 5 to 10 mm; to x 460 [p] 30 mm; the rest [e]
AC_LIQUID = [(498.8, 647.5, 949.5), (493, 640, 920), (487, 628, 862), (482, 614, 800), (468, 606, 745), (440, 603, 712), (400, 601, 697), (360, 597, 687), (324, 593, 685), (313, 586, 697), (300, 577, 712), (280, 574, 716), (264, 573, 713), (251, 573.5, 705)]
AC_FERRULE = [(251, 573.5, 705), (217, 577.5, 678), 8.6]
AC_SUCTION = [(536, 705, 981), (533, 700, 950), (525, 687, 905), (512, 666, 855), (496, 643, 800), (478, 623, 757), (444, 613, 733), (402, 609, 719), (362, 606, 712), (326, 603, 712), (301, 592, 731), (278, 586, 738), (264, 585, 735), (250, 585.5, 727)]         # [e] beside and behind it
AC_HOSE_R = (8.1, 9.6)                        # from ../accessories

# Console
CONSOLE_FACE = [(112, 602), (-139, 602), (-118, 456), (88, 456)]               # [p] (x, y) corners of its grey front, 3 mm
CONSOLE_RIM = 7.0                             # [p] the rim of the console round that front
CONSOLE_NEEDLES = dict(oil=[(0, 60), (7, -60)], volts=[(8, 60), (16, -60)])      # [e] bar and volts, degrees from upright, anticlockwise
CONSOLE_GAUGES = ((41.0, 557.0), (-65.0, 556.0), 27.0)                         # [p] x, y; radius
CONSOLE_RECESS = [(58, 519), (-83, 519), (-78, 462), (46, 462)]                # [p] (x, y)
CONSOLE_CONTROL = [(26, 513), (-62, 513), (-75, 488), (12, 488)]               # [p] (x, y) window of the cooler's sliders
CONSOLE_USB = (-43.0, 484.0, 16.0)            # [p]
CONSOLE_PLAN = [(209, 28), (214, 34), (262, 98), (270, 101), (360, 106), (450, 109), (560, 118), (620, 122)]          # [p] (z, half width at y 456) right side 4 mm; the left one is hidden by the seat and taken to be the same
CONSOLE_LEAN = .27                            # [p] above y 470 its sides lean out by this
CONSOLE_MIDDLE = [(209, -1), (270, -4), (400, -10), (470, -14)]                # [p] (z, x)
CONSOLE_TOP = [(209, 466), (240, 473), (300, 471), (380, 459), (391.5, 458), (471, 605), (480, 596), (530, 546), (565, 520), (620, 488)]        # [p] (z, y) 4 mm
CONSOLE_LOW = [(200, 436), (330, 418), (430, 424), (520, 428), (620, 448)]     # [p] 5 mm
BOOT_BASE = [(37, 247), (-50, 231), (-85, 257), (-82, 366), (-74, 384), (62, 384), (72, 366), (74, 268)]      # [p] (x, z) right side and rear 8 mm; the rest [e]
BOOT_COLLAR = (-3.0, 566.0, 297.0, 15.0)      # [p] round the gear lever
# Handbrake cover: a flat box on three steps, out of which the lever's sleeve rises. All [p] three to five photos, 3 to 6 mm; its driver's side and what the seats hide [e]
HANDBRAKE_COVER = dict(x=(-60.0, 10.0), z=(-130.0, 62.0), top=(457.0, 473.0), steps=[(4.5, 449.0), (8.5, 437.0), (12.0, 425.0)], foot=416.0,            # box: x and z from, to; y of its flat top at both edges; how far each step stands out and y of its top
                       sleeve={-60: [(9, 470), (-2, 470.5), (-14, 470), (-22, 458), (9, 455)], 0: [(8, 475), (-7, 476.5), (-22, 477), (-30, 458), (6, 455)], 72: [(0, 479), (-15, 481.5), (-31, 480), (-34, 462), (-1, 460)],
                               100: [(-4.5, 490.5), (-26, 497.3), (-49, 489.8), (-47.5, 467.5), (-5.5, 467.5)], 113: [(-5, 492.5), (-26.5, 498.8), (-48.5, 491.8), (-47, 468.5), (-6, 468.5)]})      # z: (x, y) of the corners of the sleeve's section. At its mouth it lies round
                       # the bar of ../drivetrain, whose roof shape it takes on there
TRAY = dict(lip=[(-264, 670, 604), (-264, 620, 612), (-272, 577, 618), (-300, 548, 622), (-440, 548, 620), (-560, 548, 632), (-614, 556, 637), (-639, 588, 636), (-645, 640, 634)], deep=155.0)       # [p] 5 mm along its front edge, sideways 15 mm; depth [e]

# Carpet
FLOOR = [(-590, 238), (-47, 238), (-24, 269), (96, 269), (119, 238), (620, 238), (720, 250), (800, 277), (850, 311), (880, 344), (906, 400), (926, 470), (936, 540)]      # [p] (z, y) from z 400 to 870, 5 mm; [a] over the front crossmember of ../structure; [e] the rest
TUNNEL = [(-590, 361), (-500, 361), (-380, 364), (-330, 367), (-280, 374), (-240, 382), (-200, 394), (-150, 409), (-100, 418), (-47, 419.5), (-24, 436), (96, 436), (119, 421), (160, 421), (260, 425), (400, 427), (460, 429), (520, 436), (580, 445), (620, 454), (640, 462), (700, 467), (780, 475), (850, 481), (906, 520), (936, 566)]                   # [a] (z, y) its top: 9 above the tunnel of ../structure, which measured it in the rear and laid it under this carpet in front
TUNNEL_REAR = (151.0, 2.7)                    # [a] behind the seats: half its width at the foot, roundness of its section (2 is an ellipse)
TUNNEL_SIDE = [(0, 1), (78, 1), (95, .92), (113, .75), (138, .57), (168, .43), (208, .34), (240, .25), (253, .06), (262, 0)], [(0, 1), (84, 1), (102, .92), (124, .74), (163, .47), (203, .23), (238, .14), (300, 0)]      # [a] between the seats, [p] ahead of them: (distance from the middle, share of its height)
CARPET_SIDE = dict(sill=[(636, 0), (664, 72)], crossmember=[(586, 0), (626, 46)], toe=(866.0, 900.0, .905))        # [p] it rises along the sill and ends under the sill plate; [a] over the turned-up ends of the crossmember; narrower at the toe board: z from, to, by this factor
CARPET_EDGE = 664.0                           # [p] x
DOOR_TRIM_X, DOOR_TRIM_THICK = 689.0, 4.0     # [p] face of the trim panel, 4 mm
MIRROR_CONTROL = (727.0, 943.0, 420.0)        # [p] y and z in four photos, 8 mm, on the black triangle of ../body behind the mirror
DOOR_TRIM = [(-475, 860), (-481, 409), (-440, 404), (-70, 394), (82, 386.5), (379, 379), (519, 376), (569, 380), (596, 392), (606, 416), (603, 480), (597, 560), (584, 680), (546, 830), (512, 860)]      # [p] (z, y) 5 mm; its lower edge from the passenger's door, 6 mm
DOOR_TRIM_ROUND = (0, 14, 60, 0, 0, 0, 30, 20, 16, 16, 0, 0, 0, 0, 0)
# The three padded bands between pairs of seams: upper and lower edge, (z, y)
DOOR_BANDS = [([(-470, 791), (-234, 786), (184, 783), (300, 781), (345, 786), (385, 780), (418, 760), (440, 736), (451, 700), (453, 672)],
               [(-470, 762), (-234, 757), (187, 752), (308, 750), (350, 752), (384, 742), (404, 722), (414, 700), (417, 676)]),
              ([(-475, 688), (-206, 670), (140, 666), (408, 661)], [(-475, 673), (-201, 655), (274, 651), (408, 647)]),
              ([(-478, 474), (-160, 488), (52, 507), (260, 524), (340, 531), (386, 542), (410, 557)], [(-478, 447), (-158, 457), (54, 475), (263, 492), (370, 504), (410, 522), (436, 553)])]      # [p] 3 mm
DOOR_RAIL = dict(z=(-468.0, 538.0), section=[(733, 918), (700, 916), (683, 911), (672, 902), (667.5, 888), (667.5, 834), (670, 829), (689, 828), (689, 900), (733, 904)])         # [p] section (x, y), 4 mm
DOOR_RAIL_SCREWS = [(-452, 876), (12, 866), (471, 875)]                        # [p] (z, y)
LOCK_BUTTON = (703.0, 915.0, -430.0, 25.0)    # [p] x, foot, z, height
ARMREST = dict(z=(-138.0, 224.0), step=98.0, y=(577.0, 606.0, 614.0, 653.0), out=(66.0, 61.0))        # [p] from, to; where the pad ends; underside, seam, top of the grip, top of the pad; how far pad and grip stand out: 4 mm
INSIDE_HANDLE = (284.0, 371.0, 574.0, 615.0)  # [p] z from, to, y from, to of its cup
WINDER = (337.0, 778.0)                       # [p] z, y of its axis
WINDER_HANDLE = dict(long=98.0, turn=dict(driver=-117.0, passenger=118.0))       # [p] length 4 mm; degrees at which the two stood
SPEAKER = (411.0, 533.0, 556.0, 674.0)        # [p] z from, to, y from, to
DOOR_DEEP = 742.0                             # [a] x of the inner side of the bodywork's door
LATCH_FACE = -512.0                           # [p] z of the rear face of the door, where the latch sits
LATCH_SCREWS = [(707, 751), (758, 734), (749, 670)]        # [p] (x, y) 5 mm
STRIKER = dict(z=-536.0, pin=(752.0, 706.0), block=(757.0, 752.0))             # [p] in photo 162401, good to 10 mm
# Flange round the door opening that carries the seal, both sides alike: (z, y) and, by height, x. Rear edge: passenger's side, two photos, 5 mm; front edge: both sides, three
# photos each, 10 mm; along the sill: stereo reconstruction, 5 mm; windscreen pillar and roof follow the shut line of ../body, 25 mm: the photos
# of the two sides miss it by that much in opposite directions
SEAL_LINE = [(-540, 389), (628, 358), (624, 600), (619, 680), (604, 740), (583, 790), (552, 850), (520, 900), (490, 940), (445, 990), (393, 1040), (333, 1090), (272, 1140), (200, 1180), (120, 1206), (30, 1218),
             (-150, 1221), (-526, 1216), (-526, 900), (-530, 700), (-537, 590)]          # [p]
SEAL_ROUND = {0: 85.0, 1: 80.0, 17: 45.0}     # [p] radius of its corners: rear and front at the sill, rear at the roof
SEAL_X = [(340, 690), (600, 687.5), (800, 686), (880, 678), (950, 642), (1050, 608), (1100, 592), (1160, 573), (1221, 553)]          # [p] (y, x) 15 mm: in the photos one side lies 25 mm nearer to the middle than the other
GLASS = dict(front=[(470, 590), (700, 560), (905, 532), (1000, 430), (1100, 312), (1190, 206)], top=[(168, 1224), (100, 1236), (-100, 1239), (-300, 1236), (-440, 1231)], rear=[(470, -474), (700, -472), (905, -470), (1050, -474), (1190, -474)],
             deep=17.0, sill=(-468.0, 530.0))        # [a] edges of the glass of ../body, (y, z) up the front and the rear, (z, y) along the top; how far it lies behind the skin
HINGES = (738.0, 446.0)                       # [1] heights in photo 162320, 20 mm
DOOR_SWITCH, DOOR_SWITCH_WAY = (742.0, 602.0, 640.0), (.35, 0, -.94)           # [1] the hole in the passenger's pillar in photo 162320, 25 mm
# Plate over the edge of the carpet along the sill (catalogue 21, fig 16): section (x, y) from the seal down
SILL_PLATE = dict(z=(-405.0, 538.0), line=[(682.4, 367.2), (669, 357), (667.4, 354.5), (665.6, 353), (665.6, 350.5), (667, 349), (667, 330), (665.4, 328.5), (665.4, 326), (667, 324.5), (667, 303)], screw=(343.0, 505.0))      # [p] section and front end: four photos of the driver's side, 5 mm; rear end [1] on the passenger's; screw: y, z in five photos
# Trim of the cowl side, ahead of the door (catalogue 39, figs 12 and 13): (z, y)
COWL_TRIM = [(545, 312), (587, 304), (640, 292), (704, 277), (760, 285), (800, 301), (850, 334), (880, 368), (902, 422), (912, 480), (916, 545), (916, 634), (634, 634), (629, 600), (628, 480), (624, 440), (612, 404), (594, 372), (575, 360), (545, 353)]      # [p] edges beside the seal and over the carpet: three photos, 8 mm; [e] the rest
COWL_TRIM_X, COWL_TRIM_SCREW = 661.0, (615.0, 369.0)                # [1] 20 mm, [a] in front of the wires of ../wiring; [p] (z, y) in four photos, 5 mm

# === Seats ============================================================================================================
# Shapes and places of both front seats: fitted together to their outlines and seams in nine photos, 1 to 4 mm. Both seats are taken to be alike;
# all photos look from the passenger's side, so that sideways the driver's seat is good to 10 mm only
SEAT_PLACES = dict(left=dict(cushion=(337.0, 6.5, 2.0), backrest=(341.5, 4.0, -9.0), headrest=(352.5, -1.5, -5.5)),
                   right=dict(cushion=(-361.5, 15.0, 7.0), backrest=(-369.5, 11.5, .5), headrest=(-361.0, 14.5, -1.5)))         # [p] how far each part stands from the seat's own middle
# Backrest of a front seat, in its own frame: up from its foot (s), forward from its middle plane (t), sideways from its middle (u)
BACK_FOOT, BACK_LEAN = (462.0, -185.0), 16.6  # [p] y and z of its foot; degrees it leans back
BACK_HALF = [(0, 268), (60, 252.5), (130, 252), (400, 223), (520, 213)]          # [p] (s, half width)
BACK_TOP, BACK_CORNER = 494.0, 92.0           # [p] its height; how round its upper corners are
BACK_SEAM = [(17, 28), (93, 38), (185, 50), (257, 54), (349, 45), (421, 36), (480, 34.5)]          # [p] (s, t) of the seam along its sides
BACK_BOLSTER = [(0, 60), (54, 58), (112, 66.5), (200, 66.5), (300, 56.5), (400, 33), (500, 30)]            # [p] crest of its side cushions
BACK_MIDDLE = [(0, 10), (161, 11), (340, 9), (385, 20), (440, 36), (500, 40)]   # [p] the quilted panel between them, and the plain one above it
BACK_REAR = [(0, -112), (100, -117), (197, -118), (304, -113), (386, -110.5), (442, -111.5), (512, -122)]         # [p]
BACK_REAR_SIDE = [(0, -96), (384, -111.5), (420, -108), (464, -91), (490, -66)]    # [p] the same at its sides
BACK_FOOT_LOW = (-12.0, 16.0, .18)            # [p] its lower edge: s, at which t, and how much it rises towards the rear
BACK_QUILT = [(28, 112), (200, 124), (372, 132)]                                # [p] (s, half width) of the quilted panel, 10 mm
QUILT_BACK, QUILT_CUSHION = (46.0, 56.0), (48.5, 45.0)                          # [p] half diagonals of the diamonds, sideways and along: 8 mm, 2 mm
QUILT_BACK_AT, QUILT_CUSHION_AT = 106.0, 8.0 # [e] s, and [p] z, of a crossing on the middle line: 6 mm
# Cushion of a front seat: (z, y) or (z, half width)
CUSHION_BOLSTER = [(-190, 438), (-110, 451), (-30, 479), (50, 499), (110, 513), (160, 515), (205, 503), (240, 499)]      # [p] (z, y) of the piping on its side cushions
CUSHION_MIDDLE = [(-190, 428), (-110, 446), (-30, 471), (50, 493), (110, 506), (160, 520), (205, 522), (240, 503)]        # [p] its front part between outlines and stereo reconstruction, 6 mm
CUSHION_SEAM = [(-190, 432), (-110, 455), (-30, 492), (50, 522), (110, 532), (160, 530), (205, 512), (240, 508)]           # [p] of the seam round its edge
CUSHION_HALF = [(-196, 172), (-150, 208), (-110, 243), (-70, 266), (-20, 284), (40, 302), (100, 296), (150, 282)]       # [p] (z, half width) at that seam
CUSHION_FRONT, CUSHION_CREST = (288.0, 2.55), .58      # [p] z of its front edge, and the power of the rounded front (2 is an ellipse); where the piping runs between quilt and edge
CUSHION_TUCK = [(0, 0), (25, 26), (60, 28), (120, 48)]           # [p] (below the seam, how far the side is drawn in)
CUSHION_LOW = 388.0                           # [1] lower edge of its cover
CUSHION_QUILT = [(-190, 160), (-70, 156), (88, 146)]         # [p] (z, half width) of the quilted panel, 6 mm
# Headrest: (y, z) and (y, half width)
HEADREST_REAR = [(912, -426), (980, -408), (1030, -397), (1100, -378), (1136, -365), (1162, -344)]              # [p]
HEADREST_SPLIT = [(912, -350), (935, -347), (1144, -333)]     # [p] joint between shell and pad
HEADREST_FRONT = [(930, -300), (960, -296), (1030, -284), (1100, -281), (1140, -292)]           # [p]
HEADREST_HALF = [(912, 128), (960, 138), (1030, 125), (1090, 102), (1134, 81), (1163, 52)]       # [p]
HEADREST_TOP, HEADREST_LOW = 1163.0, (910.0, 936.0)           # [p]; lower edge of the shell and of the pad
HEADREST_RECESS = (62.0, 966.0, 1098.0, 9.0)  # [p] in the back of the shell: half width, y from, to, depth
# Hinges and rails, outer side of a seat: (y, z)
SEAT_ARM = [(587, -274), (595, -246), (472, -197), (402, -195), (402, -231), (462, -251)]       # [p] (y, z) both seats, 6 mm
SEAT_ARM_X, SEAT_ARM_BOLTS = 222.5, [(579, -256), (480, -225)]                   # [p] sideways: the driver's inner bolts in four photos, 4 mm
SEAT_HINGE_COVER = [(473, -250), (480, -203), (364, -135), (346, -137), (322, -196), (330, -235), (383, -268), (414, -276), (461, -261)]           # [p] 5 mm, both sides alike
SEAT_LEVER = [(368, -178), (398, -134), (400, -114), (387, -92)]            # [p] ends in a flat knob
SEAT_KNOB = (383.0, -75.0, 17.0, 24.0)        # [p] y, z, half its height and length
SEAT_FRAME = dict(y=(347.0, 390.0), z=(-150.0, 170.0), bolts=[(365, -128), (380, -54)])        # [p] flange of the cushion's frame on the outer side; how far forward [e]
SEAT_RAILS = dict(x=165.0, y=(343.0, 375.0), z=(-282.0, 250.0))            # [p] front end of the driver's inner rail in three photos, 20 mm; the rest [e]

# Rear bench, from its middle at BENCH_X
BENCH_X = -13.0                               # [p]
BENCH_BACK_FOOT, BENCH_BACK_LEAN = (450.0, -959.0), 16.1      # [p] plane of the upper half of the quilted panels, 4 mm
BENCH_BACK_BELLY = [(-30, 38), (30, 37), (70, 36), (110, 33), (150, 28), (190, 22), (230, 17), (270, 11), (310, 6), (350, 3), (390, 1), (430, -1), (600, -2)]        # [p] (s, how far its front stands out from that plane): stereo reconstruction, eight photos, 4 mm
BENCH_BACK_SIDE = [(-30, 43), (70, 39), (150, 35), (190, 33), (230, 27), (270, 22), (310, 16), (350, 11), (430, 10), (510, 8), (590, 4)]           # [p] (s, how much further its side cushions stand out), 8 mm
BENCH_BACK_TOP, BENCH_HALF = 590.0, 648.0     # [p] height along the backrest 10 mm; half width 10 mm
BENCH_QUILT = dict(s=(45.0, 463.0), inner=[(45, 172), (370, 174), (463, 152)], outer=[(45, 540), (250, 527), (400, 524), (463, 540)])        # [p] 5 mm
BENCH_CENTRE = [(0, 109), (350, 108), (420, 122), (463, 150), (510, 118), (590, 80)]            # [p] (s, half width) of the middle panel
BENCH_SEAT = (428.8, -950.0, 22.8)            # [p] y and z where cushion and backrest meet, degrees the cushion rises: 4 mm over 160,000 points
BENCH_SEAT_CENTRE = [(-950, 122), (-777, 111), (-687, 126), (-628, 168), (-600, 190)]           # [p] (z, half width)
BENCH_SEAT_QUILT = dict(z=(-930.0, -710.0), inner=[(-930, 178), (-710, 178)], outer=[(-930, 560), (-710, 524)])             # [p] 6 mm
# Quilting of each half, 1 the driver's in the frame of the backrest and the passenger's in that of the cushion: half diagonals of the diamonds sideways and along, and one crossing of
# the threads, sideways from the bench's middle and up or forwards along it. [p] fitted to 65,000 pixels of the red thread in five photos: 2 mm
QUILT_BENCH_BACK = {1: (47.3, 53.8, 251.7, 345.7), -1: (48.7, 54.6, 258.5, 359.3)}
QUILT_BENCH_SEAT = {1: (49.8, 40.4, 348.2, 189.1), -1: (50.2, 43.0, 340.0, 176.3)}
BENCH_EDGE, BENCH_NOSE = (579.0, -521.0), (560.0, -492.0)     # [p] (y, z) of the seam along the front edge, 4 mm, and of the edge itself, 10 mm
BENCH_LOW = [(-962, 388), (-930, 346), (-900, 312), (-880, 292), (-480, 292)]            # [a] (z, y) underside, above the floor of ../structure
BENCH_LOW_MIDDLE = [(0, 372), (60, 371), (100, 359), (140, 332), (165, 298), (200, 287)]              # [a] (distance from the middle, y) over the tunnel and its crossmember
BENCH_LOW_MOUNT = (328.0, 92.0, -855.0, 430.0, 8.0)     # [a] over the mountings of the upper arms, whose height is an estimate of ../structure: distance from the middle, half width, z from there back, y; but the cushion stays this thick
WHEEL_HOUSE = (280.0, -1289.0, 404.0, 566.0)  # [a] y, z and radius of the rear wheel house of ../body, and the x where it begins
SHELF = dict(y=(972.0, 1000.0), z=(-1168.0, -1742.0), half=(600.0, 628.0))      # [e] parcel shelf behind the bench: only its speakers show, in photo 162430
SHELF_SPEAKERS = (265.0, -1400.0, 82.0)       # [1] half their distance, z, radius: 30 mm

# === Rear side trim and belts =========================================================================================
SIDE_TRIM_X = [(-1075, 655), (-980, 664), (-900, 676), (-800, 684), (-510, 686)]           # [p] (z, x) its face, 4 mm
SIDE_TRIM = [(-512, 834), (-523, 664), (-534, 554), (-551, 378), (-836, 378), (-900, 432), (-955, 530), (-1010, 612), (-1072, 700), (-1092, 874), (-991, 871), (-919, 855), (-822, 852), (-634, 838)]       # [p] (z, y) front and upper edge 4 mm; the rest hidden by the bench
SIDE_BAND = ([(-516, 787), (-872, 787)], [(-516, 760), (-872, 761)])           # [p] padded band between two seams, 3 mm
SIDE_BUTTONS = dict(left=[(-966, 852), (-860, 841), (-687, 830)], right=[(-892, 846), (-645, 821)])        # [p] (z, y), 2 mm; the passenger's side has screws there
SIDE_SPEAKER = (-988.0, -865.0, 702.0, 814.0)                # [p] z from, to, y from, to
SIDE_ASHTRAY = (-838.0, -742.0, 696.0, 753.0)                 # [p]
SIDE_ARMREST = (-916.0, -698.0, 580.0, 606.0, 642.0, 60.0)    # [p] z from, to, y of its underside, seam and top, how far it stands out
SIDE_RAIL = dict(x=[(-1145, 655), (-1060, 660), (-900, 667), (-514, 668)], top=[(-1140, 946), (-1040, 961), (-927, 932), (-802, 921), (-680, 917), (-549, 912), (-514, 908)],
                 low=[(-1140, 890), (-1105, 882), (-991, 869), (-919, 853), (-793, 844), (-634, 837), (-514, 833)])         # [p] (z, x), (z, y): 4 mm
SIDE_RAIL_SCREWS = [(-1064, 914), (-803, 882), (-529, 874)]   # [p] (z, y)
REEL_COVER = [(-722, 768), (-574, 787), (-558, 640), (-600, 612), (-655, 618), (-722, 676)]            # [p] (z, y) where it meets the trim, 5 mm
REEL_OUT = 58.0                               # [p] how far it stands out, 8 mm
BELT_SLOT = ((673.0, 767.0, -632.0), 47.0)    # [p] middle of the slot from which the belt comes, 3 mm; width of the webbing
BELT_GUIDE = dict(top=(576.0, 1100.0, -532.0), ring=(601.0, 1053.0, -535.0), half=35.0)                # [p] cap and ring on the door pillar, 5 mm; sideways 15 mm
BELT_TONGUE = ((621.0, 882.0, -519.0), (579.0, 875.0, -463.0))                 # [p] both ends of its plate, 4 mm
BELT_TONGUE_UP = ((602.0, 1008.0, -562.0), (571.0, 1000.0, -503.0))            # [1] the passenger's, close under the ring, 20 mm
BELT_FLOOR = (664.0, 333.0, -445.0)           # [1] where a bar holds the belt at the sill: photo 162342, passenger's side, 20 mm
# The passenger's belt hangs slack, its tongue up at the ring: its middle line and the way it is wide, three photos, 5 mm from y 880 to 600; below that [1]
BELT_SLACK = [((585, 975, -528), (-.45, 0, .89)), ((553, 880, -531), (-.45, 0, .89)), ((555, 800, -518), (-.42, 0, .90)), ((552, 700, -497), (-.42, 0, .90)), ((547, 600, -470), (-.5, .1, .85)), ((545, 500, -456), (-.75, .5, .3)), ((575, 462, -425), (-.3, .95, 0)),
              ((620, 466, -412), (.1, .8, .6)), ((650, 487, -422), (0, .1, 1)), ((657, 420, -434), (0, 0, 1)), (BELT_FLOOR, (0, 0, 1))]
REEL_SWUNG = (27.0, (768.0, -631.0), (-30.0, -2.0))      # [p] the cover of the passenger's reel hangs down: degrees, about which y and z, and how far it has moved in y and z: slot in three photos, 4 mm
BUCKLES = dict(driver=((38.0, 458.0, -109.0), (.14, .02, .99), (0, 1, 0)), passenger=((-72.0, 471.0, -156.0), (0, 1, .05), (-.58, 0, .81)))          # [p] middle, 8 mm; where its mouth points; where its flat side points. The driver's lies, the passenger's stands
BUCKLE_STALK = dict(driver=[(34, 457, -139), (41, 446, -150), (50, 421, -180)], passenger=[(-72, 441, -157), (-70, 428, -166), (-66, 413, -186)])      # [1] the driver's in photo 162310, 15 mm
BUCKLE_FOOT = (60.0, -262.0)                  # [e] x and z on the tunnel
REAR_BELT_BROWN = [(-150, 472, -897), (-90, 478, -893), (11, 480, -892), (102, 478, -890), (132, 485, -875)]        # [p] the faded brown belt lies across the middle, 20 mm
REAR_BUCKLE_BROWN, REAR_TONGUE = (152.0, 478.0, -878.0), (-190.0, 470.0, -885.0)            # [p]
REAR_BELT_BLACK = [(-516, 477, -899), (-450, 489, -881), (-376, 487, -884)]     # [p] a crumpled end of the black one, 20 mm
REAR_BUCKLES_BLACK = ((-322.0, 480.0, -890.0), (446.0, 490.0, -866.0))         # [p] 10 mm

# === Roof =============================================================================================================
VISOR_LEFT = dict(front=((113, 1226, 283), (506, 1231, 262)), rear=((118, 1176, 116), (516, 1181, 96)))          # [p] corners of the driver's visor, whose rear edge hangs down a little: inner end 5 mm, the rest 15 mm
VISOR_RIGHT = dict(front=((113, 1231, 288), (506, 1224, 266)), rear=((144, 1243, 116), (516, 1226, 92)))         # [p] the passenger's, folded up, given with x mirrored: 15 mm
VISOR_THICK = 15.0                            # [1]
VISOR_NOTCH = (52.0, 30.0)                    # [1] cut-out for the clip at the inner front corner
MIRROR = ((102.0, 1192.8, 314.0), (96.0, 1140.5, 307.5), (-79.0, 1141.0, 279.0), (-69.0, 1189.9, 273.5))         # [p] corners of its glass, 4 mm
MIRROR_HINGE, MIRROR_FOOT = (-2.0, 1175.6, 371.0), (-26.0, 1180.0, 423.0)      # [p] 10 mm; the foot is glued to the windscreen of ../body
LAMP_FRONT, LAMP_REAR = (-37.0, 1254.0, 175.0), (-8.0, 1210.0, -1104.0)        # [p] middle; height taken from the roof of ../body, 10 mm
LAMP_SIZE_ROOF = (87.0, 38.0, 13.0)           # [p] 3 mm
# The side of a grab handle, (z, y) and the radius of each corner: along its lower edge from the front end back, and along the upper one forwards
GRAB_HANDLE = [(-595, 1243, 4), (-595, 1228, 5), (-647, 1194, 14), (-772, 1185, 14), (-799, 1217, 4.5), (-798, 1229, 4), (-774, 1229, 4), (-751, 1204, 9), (-650, 1213, 9), (-622, 1243, 4)]       # [p] corners in three photos, 4 mm
GRAB_X, GRAB_THICK = 540.0, 21.0              # [p] its middle, 8 mm; [1]
GRAB_CAPS = [(-606, 1229, 33.0), (-789, 1212, 128.0)]                          # [1] (z, y) of the middle of the caps over its two screws, and which way they lie
QUARTER_PLATE = [(-1242, 1073), (-1173, 1075), (-1132, 1008), (-1196, 1009)]   # [p] (z, y) of the plate behind the quarter window, at x 645: 6 mm
QUARTER_LATCH = [(650, 1044, -1150), (657, 1036, -1118), (666, 1044, -1086), (688, 1066, -1047)]                 # [p] from the plate to the knob on the glass of ../body, 8 mm

# === Boot =============================================================================================================
BOOT_SEAL = [(0, 643, -2175), (263, 643, -2174), (467, 643, -2171), (618, 645, -2168), (644, 672, -2170), (647, 747, -2171), (643, 850, -2165), (638, 880, -2110), (630, 891, -2053), (618, 918, -1952),
             (611, 955, -1848), (596, 968, -1824), (513, 973, -1821), (374, 980, -1825), (223, 982, -1827), (0, 983, -1828)]         # [a] half of the line on which the lid of ../body closes; 3650 mm long in all [c 96]
BOOT_LATCH = (0.0, 676.0, -2177.5)            # [p] x and y of the lock seen from outside; behind it the inner side of the lid
BOOT_STRIKER = (0.0, 665.0, -2172.0)          # [a] top of the rear panel of ../body

# [e] Rubber mats, estimated against the footwells and the tunnel in 162255, 162257, 162319, 162320 and 162442.
# Inner and outer edges, rear and front ends, then the level of the flat carpet underneath.
MAT_FRONT = (300, 620, 145, 840, 238)
MAT_REAR = (170, 610, -474, -282, 238)
MAT_PITCH = 17.                                  # distance between the points of neighbouring diamonds
MAT_BADGE = (140, 54)                            # width and height of the recessed panel
MAT_BRIDGE = (156, -455, -330)                   # half width and ends over the rear tunnel
