"""Every size of the body structure, in one place. Millimetres, in the car's axes (see ../FORMAT.md): x to the driver's side, y up,
z forward, origin on the road midway between the wheels. Given for the driver's side; the other side is mirrored unless a table says so.

Where a number comes from is noted as
  [p] measured in two or more photos with solved cameras: about 5 mm near the camera, and 5 mm in y but up to 40 mm in z on the
      floor ahead of the rear axle, which the photos show at a very flat angle
  [1] read off one photo on a surface whose place is known
  [s] measured on the scan of the engine bay, good to about 3 mm
  [w] taken from pictures of the pressings that Ex-Pressed Steel sells for the same floor (Cortina Mk3 to Mk5: C3F1 to C3F21), laid over
      the drains measured on this car: 6.0 mm for one of their pixels on the front floor, 5.3 on the boot floor
  [c] parts catalogue with its page           [d] proportion of a catalogue drawing
  [b] given by the bodywork or by another group: the part has to meet it
  [e] an estimate: hidden on this car, and nothing better was found
"""
import importlib.util
import math
from pathlib import Path

_spec = importlib.util.spec_from_file_location("body_measurements", Path(__file__).resolve().parent.parent / "body" / "measurements.py")
BODY = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BODY)

SHEET = 1.0                                   # [e] floor and panels; Ford used about 0.8 to 0.9
THICK = 1.8                                   # [e] rails and brackets, 1.5 to 2
HUB_Y, AXLE = BODY.HUB_Y * 1000, BODY.WHEELBASE * 500     # [b]

# === Floor ============================================================================================================
# Underside of the front floor by z, between tunnel and sill. Rails and drains [p]: 189 to 193 at the rims of four drains, which are
# pressed 8 to 10 mm down. Ahead of z 500 from the mats in the photos from inside, less 25 for mat and carpet [p]; the group "inside" measured the
# same slope, and its carpet lies on this floor.
FLOOR_Y = [(-690, 203), (-560, 203), (-400, 201), (0, 202), (300, 200), (450, 203), (600, 217), (700, 231), (760, 244), (775, 250)]
FLOOR_FROM, FLOOR_TO = -690.0, 775.0          # [w] ends of the panel; the rear one is the step under the rear seat [p]
FLOOR_SIDE = 688.4                            # [p] from 162342: it turns up here to be welded to the sill
FLOOR_EDGE = [(545, 0), (580, 4), (620, 13), (650, 22), (688, 34)]     # [p] how it climbs towards the sill, x and height: the outline against the light in 162549, 162602 and 162614 grazes it on
                                              # the driver's side and leaves no room for less on the passenger's; 5 either way
STEP_Z = (-692.0, -716.0)                     # [p] four photos: the floor steps up under the front edge of the rear seat
SEAT_FLOOR_Y = [(-716, 247), (-746, 249), (-885, 273), (-923, 284), (-940, 290)]     # [p] torn hole and scratches, four photos within 5 pixels
KICK = [(-940, 290), (-962, 335), (-990, 425), (-1012, 445), (-1060, 470), (-1130, 512)]      # [e] rises behind the seat, over the upper arms, exhaust and axle
AXLE_FLOOR = 512.0                            # [e] clears the exhaust pipe, whose top is at 502, and the axle in full bump
SEAT_FLOOR_TO = -1120.0                       # [w] rear end of the front panel

# Drains and holes with rubber plugs in the front floor: x, z, radius of the hole, how deep their dish is pressed down
DRAINS = [(279, -478, 19, 9), (268, 360, 19, 8), (495, -359, 19, 9), (519, 422, 19, 8)]    # [p] x to 10; z of -478 is the mean of both sides; the last [w]
HOLES = [(395, 88, 16, 0), (372, 520, 16, 0), (405, -40, 16, 0), (428, -598, 16, 0)]       # [w] 1.25 in holes over the rail [c 23]
SEAT_HOLES = [(240, -845, 19, 7)]             # [w]
PLUG_LIP = 4.5                                # [e] the plug is this much wider than its hole
OUTER_DISH = (456, 628, -598, -306, 3)        # [w] flat field pressed in beside the rail: x from, to, z from, to, depth; the same outline allows no more than 3
SEAT_HUMP = (478, 634, -280, -40, 26)         # [w] raised box under the outer seat rail
RAIL_BEAD = (58, 650, 24, 9)                  # [w] raised channel over the rail: z from, to, half width, height
TORN_HOLE = [(-225, -741), (-236, -737), (-252, -742), (-268, -738), (-289, -745), (-281, -752), (-262, -749), (-247, -755), (-232, -750)]     # [p] passenger's side, five photos

# Tunnel: z, height of its crest (underside), half width at its foot
TUNNEL = [(-1000, 352, 158), (-900, 350, 158), (-716, 346, 156), (-500, 350, 142), (-330, 354, 132), (-262, 364, 136), (-205, 380, 164), (-150, 397, 236), (-105, 404, 250), (-20, 405, 250),
          (150, 408, 250), (250, 410, 248), (325, 411, 236), (395, 412, 236), (450, 416, 250), (600, 435, 262), (700, 455, 264), (760, 462, 264), (850, 468, 264), (878, 478, 264), (900, 494, 264), (935, 539, 264), (960, 556, 264), (1002, 570, 264)]
#      [p] crest at z -370 from the rear mat: 370 less 18 for mat and carpet. Foot: at z -750 in 162542, at z -273 from the bolt that stands beside it. The hump begins ahead of those bolts.
#      Its foot [b] beside the silencer and the drain, and at z -205 inside the rail of the driver's seat. Under the handbrake [b] drivetrain. Ahead of z 280 its crest [b] lies under console and carpet of the group "inside" and over the gearbox
TUNNEL_SHAPE = 2.7                            # [w] behind z -262 its section: 2 is an ellipse, more is squarer
TUNNEL_SIDE_MID = [(0, 1), (.27, 1), (.325, .93), (.38, .79), (.42, .71), (.52, .59), (.64, .47), (.80, .34), (.93, .22), (.976, .05), (1, 0)]       # [w] and [b] from z -150 to 320, between silencer and the hinges of the front seats: share of the foot's width, share of the height
TUNNEL_SIDE = [(0, 1), (.32, 1), (.38, .93), (.49, .66), (.61, .42), (.76, .20), (.91, .10), (.977, .03), (1, 0)]     # [b] ahead of z 520: the group "inside" measured the carpet over it in the photos
TUNNEL_BULGE = (452.0, 611.0, .72, .20, .12)   # [b] room for the ends of the gearbox crossmember: z from, to, share of the foot's width, half width of the bulge, extra share of the height
CABLE_EXIT = ((146.0, 266.0, -640.0), (178.0, 230.0, -768.0), 17.0)     # [b] drivetrain: where the handbrake cable leaves the tunnel: from, to, radius
HANDBRAKE_OPENING = (-40.0, 16.0, -122.0, -30.0)     # [b] drivetrain: between the feet of the handbrake lever, whose tongue reaches the cable below: x, x, z, z
LEVER_OPENING = (-62, 66, 236, 404, 40)       # [e] round the gear lever and its housing on the gearbox: x from, to, z from, to, corner radius
LEVER_COVER = (-82, 86, 212, 428, 30)         # [e] the plate over it, with a hole of this radius
LEVER_HOLE = (0, 317, 33)                     # [b] drivetrain: where the lever comes through

# Boot floor
BOOT_FLOOR_Y = 521.0                          # [b] just over the fuel tank, whose top the systems group works out from its 54 litres and its measured bottom: 15 either way. That makes
                                              # the floor run on level behind the axle, as the pressing [w] does, and the spare tyre lie almost flush
BOOT_FROM = -1478.0                           # [e] where it has reached that height
TAIL = -2184.0                                # [b] inside of the rear skirt
PLATFORM_Y = 564.0                            # [e] raised sides over the rear rails: the walls in the picture of the pressing are about 45 high
PLATFORM_X = [(-2200, 554), (-1730, 542), (-1648, 500), (-1560, 459), (-1430, 428)]     # [w] foot of the raised sides by z; [b] the rear rail runs under them
PLATFORM_OUT = [(-2200, 696), (-2184, 704), (-2174, 740), (-2142, 764), (-2060, 786), (-1720, 798), (-1690, 770)]     # [w] its outer edge, as wide as the bodywork's fender leaves room
WELL = dict(at=(178.0, -1801.0), y=317.0, slope=-.054, r=315.0, top=334.0, corner=70.0)     # [p] outlines in three photos taken 0.5 m away, within 7 pixels, and three drains; it just clears the skirt; top [w]
WELL_DRAINS = [(179, -1583, 19), (164, -2042, 19), (8, -1968, 19)]         # [p] the first within 5 mm, the other two 15
WELL_RIB = ((178, -1700), (178, -1880), 14, 14)     # [w] ridge that carries the wheel's bracket: from, to, half width, height
TANK_RIBS = [(-222, -1505, -2110), (-326, -1505, -2110), (-428, -1690, -2110)]     # [w] x, z from, to
BOOT_HOLES = [(492, -2142, 16), (-148, -2142, 16)]  # [w]
PLATFORM_HOLES = [(690, -2030, 17), (686, -2132, 17), (521, -1502, 17)]    # [w]
FILLER_HOLE = (-722, -1917, 47)               # [b] round the filler neck of the systems group; the pressing [w] has it at -700, -1918
SENDER_HOLE = (-332.0, -1481.0, 8.0)          # [b] wiring: lead of the fuel sender, x, z, r
PLATE_LAMP_HOLE = (77.5, 579.0, 8.0)          # [b] wiring: lead of the number plate lamps through the rear beam, x, y, r
FILLER_COLLAR = dict(way=(-.427, .822, .373), long=112.0, r=44.0, flange=68.0)     # [b] along the filler neck; [d] c21 fig 18: the tube that stands on that hole

# Crossmembers and small parts on the floor
CROSS_FRONT = dict(z=(-14.0, 86.0), high=52.0, out=655.0, end=92.0, flange=16.0)       # [d] c21 fig 9: a hat over the tunnel, its ends turned up; [w] place
CROSS_REAR = dict(z=(-664.0, -582.0), high=74.0, out=664.0, end=62.0, flange=14.0)     # [d] c21 fig 10; [w] place: under the front edge of the rear seat
CROSS_HOLES = [300, 420, 545]                 # [d] c21: oval holes in both, x
SEAT_PLATE = (262.0, -372.0, 62.0, 27.0)      # [d] c21 figs 7 and 8: x, z, half its foot, height
CABLE_GUIDE = dict(left=(166.0, 238.0, -731.0), right=(157.0, 250.0, -731.0), r=14.0)      # [b] drivetrain: the handbrake cable's eyes, seen in five photos
MOUNT_BRACKET = dict(x=152.0, y=270.0, z=(490.0, 573.0), bolts=((175.0, 510.0), (175.0, 551.0)))     # [b] drivetrain: ends of the gearbox crossmember; [d] c21 figs 3 and 4
HANGER_PLATE = dict(x=242.0, z=(-656.0, -612.0), high=60.0, bolts=((200.0, -648.0), (226.0, -648.0)))     # [b] systems: the exhaust's hanger is bolted through the floor here; [d] c172 fig 13: angle against the tunnel
BELT_STUDS = [(-147, -273), (-215, -275)]     # [p] five photos: two bolts through the passenger's floor
BELT_STUD_Y = 195.0                           # [p] their lower ends
# Side extension of the boot floor (c21 fig 13): closes the gap between the raised side and the rear fender behind the wheel. z, x and y of its lower edge
SIDE_EXTENSION = [(-1692, 778, 410), (-1760, 760, 412), (-1820, 748, 418), (-1880, 731, 430), (-1940, 721, 434), (-2000, 726, 450), (-2060, 735, 462), (-2100, 731, 472), (-2146, 726, 484)]      # [b] just inside the fender's lower edge
SIDE_EXTENSION_BULGE = 8.0                    # [d] its middle bulges inwards by this
SIDE_EXTENSION_ENDS = ([(816, 562), (806, 480), (789, 424), (782, 411)], [(790, 562), (776, 540), (758, 520), (744, 500), (738, 485)])      # [b] its closed ends follow the inside of the fender: x, y, front and rear
SIDE_EXTENSION_DRAIN = (-1770.0, 9.0)         # [c 23 fig 25] it has a plugged drain; place and size [e]

# === Sills ==============================================================================================================
SILL_FROM, SILL_TO = -866.0, 868.0            # [b] between the wheel arches
# Section (x, y), driver's side. The inner wall and the flange on top [p]; the step for the door lies under the bodywork's door frame.
SILL_INNER = [(723.5, 236), (723.5, 249), (706, 251.5), (690, 259), (690, 340), (690, 372), (711, 364.5)]
SILL_OUTER = [(725.5, 236), (725.5, 253), (726, 300), (731, 310), (746, 311.5), (747, 314), (703, 328.5), (712.5, 361), (711.5, 363)]
# The step for the door really lies at 358: [p] four photos, x 715 to 750. The door in models/body reaches down to 318 there, so it is drawn 32 lower
STEP_BEADS = [-478, -341, -204, -84, 41, 204, 330, 483, 581]     # [p] z of the ridges across the step; 330 [e]
SILL_HOLES = [-628, -473, -317, -115, 35, 156]     # [w] z of the holes in the inner wall
JACK_FRONT, JACK_REAR = 690.0, -790.0         # [w] z of the half round notches for the jack
JACK_NOTCH = 17.0                             # [w] radius
JACK_PLATE = dict(half=36.0, y=(251.0, 306.0), x=721.5, hexagon=(282.0, 14.0, 4.0))     # [d] c21 figs 27 and 30: plate inside the box at each notch, with a pressed hexagon (y, half width, depth) and a
                                              # curved end that reaches to the inner wall; drawn large by Ford, here as large as the box allows

# === Rails ================================================================================================================
# Centre rail (c19 figs 5 and 6): z, inner wall x, outer wall x, bottom y. An open channel under the floor, straight ahead of an S-bend, that ends open.
CENTRE_RAIL = [(-735, 386, 474, 177), (-620, 389, 466, 176), (-500, 390, 460, 176), (-300, 387, 455, 176), (-185, 380, 448, 176), (-50, 366, 432, 175), (100, 348, 409, 175), (220, 340, 394, 174), (400, 339, 390, 173),
               (600, 340, 390, 172), (790, 342, 392, 172)]
#      [p] both lower edges traced in 162602, checked in 162546, 162549 and 162614: 5 to 10 mm. Its open front end in seven photos from behind and in 161910 from the front, which agree
#      at z 790, good to 60: from behind it is seen at so flat an angle that 10 mm in height look like 300 in length. In Ford's drawing the front ends turn up along the toe panel; here both are cut straight
CENTRE_RAIL_RIGHT = [(-735, 412, 476, 177), (-620, 411, 467, 177), (-480, 408, 456, 177), (-355, 401, 449, 177), (-188, 384, 438, 177), (-29, 369, 429, 176), (100, 365, 420, 175), (300, 361, 409, 174), (500, 354, 403, 173),
                     (790, 353, 402, 172)]
#      [p] outer edge and front corner in 162542, 162544 and 162556 within 8 pixels; the inner wall [b] behind the fuel hoses, which the systems group measured. It is not the mirror image of
#      the driver's: Ford gave it new part numbers for 1980 and 1983 [c 20], the left one never changed
RAIL_FLANGE = 14.0                            # [1] width of the welded edges
RAIL_NOTCHES = [(-185.0, 9.0), (200.0, 9.0)]  # [p] cuts in the inner wall of the driver's rail: z, half length
# Front rail (c19 figs 3 and 4): z, top y, bottom y, inner x, outer x
FRONT_RAIL = [(1040, 558, 474, 357, 408), (1100, 558, 482, 357, 410), (1200, 558, 512, 356, 416), (1262, 558, 514, 355, 420), (1350, 558, 514, 355, 416), (1420, 557, 480, 354, 408), (1500, 545, 414, 353, 405),
              (1560, 520, 405, 352, 404), (1610, 501, 405, 352, 404), (1660, 496, 405, 352, 404), (1766, 491, 405, 352, 404), (1815, 491, 405, 352, 404)]
#      [s] top 558 and its edges at 357 and 405; the fall from z 1500 to 1610 [s]; bottom [b] above the crossmember's rubbers and at the anti-roll bar's straps, [e] elsewhere; front end [d], where the horns [b] leave room
# Its leg down the bulkhead: y, z of its front face, inner x, outer x
RAIL_LEG = [(500, 1050, 357, 408), (440, 1020, 354, 405), (380, 978, 350, 401), (330, 930, 346, 396), (292, 875, 343, 393)]     # [d] c19, ending over the centre rail's front end
LEG_DEPTH = 46.0                              # [d]
TOWER_BOLT, LEG_BOLT = (382.0, 1262.0), (375.0, 1662.0)     # [b] front group: the rubbers of its crossmember, x and z
LEG_HANGER = dict(z=(1604.0, 1716.0), y=296.0)     # [d] c19: the bracket under the rail that takes the crossmember's front leg; [b] its rubber
# Rear rail (c19 figs 7 and 8): z, inner x, outer x, bottom y, floor above it
REAR_RAIL = [(-735, 388, 472, 178, 246), (-790, 398, 488, 174, 255), (-841, 402, 498, 170, 265), (-866, 400, 502, 176, 270), (-896, 397, 508, 258, 296), (-960, 390, 518, 322, 372), (-1020, 387, 526, 396, 446),
             (-1070, 385, 531, 436, 484), (-1110, 384, 533, 442, 503), (-1163, 384, 534, 442, 511), (-1240, 386, 536, 442, 511), (-1270, 392, 548, 428, 511), (-1330, 406, 555, 428, 511), (-1400, 428, 556, 446, 512), (-1470, 446, 556, 466, 540)]
#      [b] arms, springs and bump rubbers of the drivetrain; inner edge as far as z -1040 [p] in 162602; the rest [d]
SPRING_SEAT = dict(at=(453.0, -1158.0), y=440.5, r=71.0, dish=33.0)        # [b] drivetrain; form [d] c19
LOWER_PIVOT = (195.0, -841.5)                 # [b] drivetrain, which measured it in the photos: y, z of the lower arm's front bolt
UPPER_PIVOT = dict(at=(322.3, 388.8, -934.0), way=(.835, 0.0, -.55), half=45.3, hole=14.4)     # [b] drivetrain: front eye of the upper arm, the way of its bolt, half the room between its ears
ARM_POCKET = (238.0, 410.0, -1100.0, -854.0, 420.0)      # [e] the floor is raised over that eye: x, x, z, z, height, as low as the eye allows, because the seat lies on it [b]
SHOCK_TOP = dict(at=(301.2, 503.1, -1367.3), r=17.0, half=32.0, raise_=20.0)     # [b] drivetrain: upper eye of the rear shock absorber, half the room between its ears; the floor is raised over it
SHOCK_PLATE = [(414, -1468), (190, -1468), (199, -1420), (222, -1370), (258, -1325), (305, -1295), (360, -1282), (400, -1280), (414, -1400)]     # [d] c19 figs 7 and 8: the plate under the floor that Ford's rear rail carries towards
                                              # the middle, x and z, scaled on the rail's width: it holds the shock absorber
RAIL_END = [(-1470, 446, 556, 466), (-1560, 478, 556, 473), (-1648, 520, 600, 478), (-1730, 562, 642, 482), (-1985, 569, 648, 497), (-2178, 580, 660, 508)]
#      [d] rear rail extension (c19 figs 9 and 10): z, x, x, bottom y. It passes behind the wheel arch and under the raised side of the boot floor; its end [p] at the hole in the skirt for the bumper's arm
TOW_EYE = dict(at=(678.0, 508.5, -2262.0), across=61.0, bar=9.0, neck=[(-2236, 679, 13, 509), (-2215, 689, 16, 513), (-2178, 684, 19, 519)])     # [1] 162518: a rusty eye under the bumper on the driver's side only; its length [e]. neck: z, x, half width, y

# === Bulkhead ===============================================================================================================
TOE = [(250, 775), (264, 801), (297, 851.5), (327, 881.5), (362, 902), (400, 920), (440, 945), (490, 972), (530, 990), (600, 1001)]     # y, z: [b] the carpet of the group "inside", measured in the photos as far as z 870, lies on it; then [e] up to the wall
TOE_ARCH = (440.0, 500.0, 22.0)               # [b] towards the wheel arch the panel stands further back: x from, to, by
WALL_Z = 1001.0                               # [s] front face of the wall under both ledges
LEDGE = [(96, 638.0), (150, 671), (188, 696), (207, 716), (224, 767), (252, 775), (300, 781)]     # [s] x, height of the shelf: low under the heater, high on the driver's side, where it falls a little towards the middle; between them [b] under the wiper motor's cover
REAR_WALL = [(0, 855.5), (150, 855), (250, 851), (320, 846), (400, 836), (460, 826), (520, 815), (600, 803), (690, 792)]      # [s] x, z of the wall behind the shelf, at its foot
REAR_WALL_LEAN = (.0, .16)                   # [s] it leans forward by this much per mm of height, passenger's and driver's side
WIPER_BOX = (24.0, 242.0, 811.0)              # [d] c39 fig 31, [b] systems: recess behind the wiper motor: x from, to, z of its wall
WALL_TOP = 845.0                              # [b] it ends under the bodywork's strip for the hood's rubber, whose edge the scan has at 862
HEATER_HOLES = dict(blower=(-420.0, 921.0, 60.0), air=(-196.0, -36.0, 902.0, 968.0), left=(-300.0, -224.0, 905.0, 965.0))      # [d] c39: openings in the shelf under the heater
WALL_HOLES = dict(servo=(374, 650, 32), clutch=(437, 603, 12), speedometer=(474, 541, 14), aircon=(538, 703, 15), aircon_liquid=(517, 675, 12), throttle=(259, 748.5, 6.5), wiring=(601, 698, 20))      # [b] what the other groups measured passing through: x, y, r
SHELF_HOLES = [(241, 976, 19), (264, 926, 9)]     # [b] wiring, [s]: in the driver's shelf, one with a rubber grommet and one bare: x, z, r
TUNNEL_HOLE = ((236.0, 301.0, 842.0), (258.0, 307.0, 875.0), 11.0)     # [b] inside: where the speedometer cable leaves the tunnel: from, to, r
STEERING_HOLE = (262.0, 545.0, 48.0)          # [b] front group: where the steering shaft goes through the toe panel, x, y, r
COWL_FLOOR = 803.0                            # [e] floor of the water channel; the wiper linkage above it needs [b] 815
COWL_FRONT_Z = [(0, 738), (100, 733), (200, 726), (300, 714), (400, 696), (500, 664), (600, 619), (660, 590)]      # [b] x, z of the lower edge of the windscreen, inside the cowl panel
COWL_TOP = [(0, 927), (200, 926), (300, 925), (400, 922), (500, 919), (600, 916), (660, 913)]     # [b] x, y of that edge
COWL_SIDE = 630.0                             # [e]
COWL_DRAIN = (602.0, 736.0, 17.0)             # [e] x, z, r of the drain at either end
DASH_BEAM = dict(y=(724.0, 748.0), z=(634.0, 672.0), out=676.0)      # [e] channel under the front of the water channel that carries the dashboard and the steering column
PILLAR_X = [(236, 690), (420, 694), (600, 692), (760, 684), (850, 676)]     # [e] y, x of the panel beside the footwell
PILLAR_Z = (706.0, 888.0)                     # [b] between door frame and wheel arch
PILLAR_BEADS = [((730, 640), (800, 720)), ((735, 420), (850, 575)), ((735, 325), (812, 402))]     # [d] c39: slanting beads, z, y

# === Inner wings ==============================================================================================================
# Height of the arch beside the wall, by z, and how the slope from the rail climbs to it. [s] both sides; hidden places [e]. Under the brake valve, driver's side, z 1310 to 1326, it stays
# below 628 [b]: the systems group saw a shadow gap under the valve's strap in three photos. Under the brake servo, driver's side, z 1100 to 1200, there is room for the clutch cable [b]
WING_ARCH = {"left": [(1060, 662), (1080, 672), (1120, 675), (1160, 680), (1200, 688), (1250, 692), (1300, 692), (1350, 690), (1400, 687), (1440, 683), (1480, 677), (1520, 655), (1560, 619), (1600, 595), (1640, 583), (1690, 580), (1752, 578)],
             "right": [(1060, 655), (1080, 664), (1120, 672), (1160, 676), (1200, 696), (1250, 706), (1300, 708), (1350, 708), (1400, 706), (1440, 704), (1480, 690), (1520, 668), (1560, 660), (1600, 648), (1650, 633), (1700, 615), (1752, 600)]}
WING_X = [408, 428, 452, 480, 512, 548, 584, 601]     # x at which the slope is given
WING_RISE = {"left": {1060: (0, .16, .30, .48, .68, .90, 1, 1), 1120: (0, .07, .15, .26, .45, .86, 1, 1), 1180: (0, .08, .15, .25, .45, .84, 1, 1), 1310: (0, .10, .20, .32, .47, .80, .97, 1), 1345: (0, .10, .21, .32, .35, .68, .97, 1),
                      1440: (0, .10, .21, .32, .35, .68, .97, 1), 1480: (0, .12, .28, .46, .62, .80, .98, 1), 1520: (0, .12, .27, .48, .72, .92, 1, 1), 1560: (0, .10, .22, .40, .74, .94, 1, 1), 1752: (0, .10, .22, .40, .66, .84, 1, 1)},
             "right": {1060: (0, .16, .32, .52, .70, .86, 1, 1), 1170: (0, .15, .29, .45, .65, .85, 1, 1), 1206: (0, .16, .32, .37, .38, .39, .95, 1), 1372: (0, .16, .32, .36, .37, .38, .95, 1),
                       1410: (0, .04, .06, .07, .08, .80, 1, 1), 1690: (0, .04, .06, .08, .14, .84, 1, 1), 1752: (0, .30, .45, .62, .80, .94, 1, 1)}}
WING_SLOTS = {"left": (637.0, [985, 1106, 1243, 1415, 1560]), "right": (627.0, [978, 1115, 1254, 1395, 1536, 1675])}     # [1] square holes under the fender's bolts, x and z: 161640 and 161540; 985, 1415 and 1560 [b] bodywork
WING_PIPES = {"left": (513.0, 1265.0), "right": (459.0, 1055.0)}     # [b] systems: the front brake pipes go through in rubber grommets of 16, x and z; the right one's place is a guess
WING_FLANK = [(667, 1060), (640, 1036), (600, 1012), (550, 988), (500, 965), (450, 942), (400, 923), (352, 906)]      # [b] y, z of the arch behind the wheel: clears the tyre by 100
WING_WALL_X = {"left": [(860, 618), (1100, 618), (1118, 650), (1320, 650), (1400, 621), (1752, 618)], "right": [(860, 608), (1752, 608)]}     # [s] z, x of the upright wall outside the arch;
                                              # on the driver's side it stands further out behind the headlamp relay, whose back [b] is at 646
WING_WALL_TOP_X = 614.0                       # [b] at its top it passes outside the lip of the bodywork's flange
WING_FLANGE_X = 660.0                         # [b] outer edge of the bolted flange beside the hood
WING_FROM, WING_TO = 860.0, 1752.0            # [d] c36
HINGE_PLATE = dict(z=(872.0, 1109.0), y=(748.0, 838.0), bolts=((788.0, 944.0), (785.0, 1037.0)))     # [s], [d] c36 figs 4 and 5: plate for the hood hinge, on the wall; its front edge and the hinge's two bolts [1] 162136: y, z
BATTERY_TRAY = dict(x=(-514.0, -306.0), z=(1427.0, 1687.0), y=572.0, rim=16.0)      # [s] under the battery of the accessories group, which stands at 578

# === Radiator support ============================================================================================================
TOP_RAIL = [(0, 777, 1774), (150, 778, 1775), (262, 774, 1776), (300, 771, 1774), (345, 768, 1769), (385, 766, 1757), (430, 765, 1748), (520, 763, 1734), (606, 760, 1722)]      # [s] x, height, z of its rear edge: it bends round the radiator
TOP_RAIL_FRONT = 1809.0                       # [b] where the strip over the lamps begins
TOP_RAIL_DEEP = 30.0                          # [s]
LATCH_PLATE = dict(half=74.0, y=738.0, z=(1800.0, 1908.0), hole=(0.0, 1862.0, 16.0))       # [s] pressed plate with the hole for the hood's striker
TOP_HOLE = (402.0, 1794.0, 12.0)              # [s] x, z, r: a round hole on the driver's side
LAMP_PANEL_Z = 1838.0                         # [b] behind the headlamps, whose bodies end at 1845
LAMP_PANEL = (393.0, 688.0, 540.0, 727.0)     # [b] x from, to, y from, to; its lower edge clears the horn
LAMP_OPENING = (402.0, 662.0, 556.0, 716.0, 30.0)     # [b] x, x, y, y, corner radius
RADIATOR_SIDE_X = 297.0                       # [b] x of the upright beside the radiator, whose ears end at 282
RADIATOR_SIDE = dict(z=(1700.0, 1814.0), y=(413.0, 735.0))      # [d] c25 figs 3 and 4; it ends on the crossmember below, whose height is measured
# Crossmember under the radiator (c25 fig 5; the older one in c24 fig 5 shows how it is meant): an upright wall with three sunken openings, and on its upper edge a tray with six ovals that
# rises forwards to the skirt. All [p] through the slots of the skirt in 161833, 161837, 161839 and 161841: 1 to 2 in y, 15 in z, 5 in x
BEAM_WALL = dict(z=1811.0, y=(332.0, 413.0), out=255.0)      # its front face, 8 further forward than measured, to clear the radiator of the systems group
BEAM_OPENINGS = dict(x=[(-211.0, -89.0), (-46.0, 46.0), (89.0, 211.0)], y=(348.0, 403.0), r=15.0, rim=10.0)
BEAM_TRAY = [(1811, 413), (1824, 409), (1837, 405), (1848, 410.8), (1862, 414), (1882, 424.5), (1903, 436), (1921, 449.5), (1930, 451)]     # z, y
BEAM_TRAY_OUT = 351.0
BEAM_TRAY_END = [(248, 0), (275, 26), (290, 30), (312, 40), (335, 62), (351, 80)]     # [p] beyond the wall the tray's rear edge comes forward and so climbs: x, by how much
BEAM_OVALS = [(23.0, 107.0, 1862.0, 1903.0, 14.0), (136.0, 219.0, 1862.0, 1903.0, 14.0), (250.0, 316.0, 1887.0, 1904.0, 8.0)]      # either side: x from, to, z from, to, corner radius
BEAM_SCREW = (281.0, 1866.0, 6.5)             # x, z, r of a hole at either end, 2 pixels in three photos

# === Bumper brackets ==============================================================================================================
FRONT_ARM = dict(x=(354.5, 401.0), y=(444.0, 487.0), z=(1680.0, 2024.0), rise=(1946.0, 466.0), plate=(286.0, 476.0, 464.0, 522.0))      # [p] x and underside, which rises from `rise` on, in 161833, 161839 and 161841 through the notch in the skirt,
                                              # 2 pixels: the arm lies in the end of the front rail. [d] c28 fig 20: its height and the plate inside the bumper [b]
FRONT_ARM_BOLTS = (1722.0, 1778.0)            # [d] c19 and c28: two bolts hold it to the rail, z
REAR_ARM = dict(x=(613.0, 651.0), y=(514.5, 549.0), z=(-2218.0, -2010.0), plate=(540.0, 724.0, 534.0, 604.0))      # [1] the holes in the skirt for it in 162518 and 162523, 20 in x; [d] c99 fig 21: the arm in the rear rail's end
REAR_ARM_BOLTS = (-2130.0, -2050.0)           # [d] c99: two bolts through the raised side of the boot floor, the rail and the arm, z

# === Behind the seats ==============================================================================================================
SHELF = dict(y=930.0, high=44.0, z=(-1236.0, -1742.0), riser=(-1478.0, -1502.0), half=515.0, end=702.0, rear=(-1784.0, 1006.0), flange=71.0)     # [d] c91 fig 13: it steps up behind its middle;
                                              # height [b] just under the trim that the group "inside" measured, rear edge under the window; its ends, c91 fig 14, reach the inner side panels
SPEAKER = (330.0, -1540.0, 124.0, 88.0)       # [1] 162430: two loudspeakers are let into it: x, z, length, width
SHELF_END = dict(foot=(606.0, 652.0), opening=[(548, 903), (668, 903), (676, 742), (640, 700), (616, 704), (556, 806)])      # [d] c91 fig 14: the plate under the shelf's end that stands on the wheel arch: x, y
BACKREST = dict(top=(-1231.0, 924.0), foot=(-1130.0, 524.0), half=[(524, 487), (716, 465), (738, 468), (772, 494), (850, 492), (924, 470)], corner=(345.0, 37.0), notch=(-113.0, 33.0, 25.0))      # [d] c91 fig 16:
                                              # leaning board; (z, y) of both edges; y, half width; its corners are cut lower; the notch over the tunnel
BRACE = ((242.0, 906.0), (474.0, 531.0))      # [d] c91 figs 17 and 18: bars before that board, from the shelf outwards to the floor: x, y of both ends
HINGE_PANEL = dict(x=612.0, top=(-1652.0, -1522.0, 966.0), foot=(-1546.0, -1430.0))     # [d] c91 fig 15 and c163: from the shelf's end down to the wheel arch, it carries the hinge of the boot lid: z, z, y; z, z
HINGE_PANEL_HOLES = [[(-1606, 866), (-1528, 852), (-1524, 832), (-1602, 846)], [(-1584, 806), (-1520, 795), (-1494, 742), (-1500, 706), (-1558, 716)]]      # [d] z, y
REAR_BEAM = dict(y=(523.0, 612.0), z=-2176.0, half=748.0, ends=(692.0, 650.0))       # [d] c21 fig 11, [w] C3F14: upright panel across the rear end of the boot floor, up to the bodywork's boot frame;
                                              # beyond x 692 its ends stand higher
WHEELHOUSE = (-1289.0, 290.0, 375.0)          # [b] roof of the bodywork's inner wheel arch, a circle: z, y, r
QUARTER_X = 706.0                             # [b] between trim and fender
QUARTER = [(-1655, 868), (-585, 868), (-585, 846), (-640, 818), (-716, 800), (-716, 562), (-742, 512), (-792, 500), (-850, 432), (-906, 430)]     # [d] c82 fig 16: inner panel under the rear side window, z, y; from
                                              # there along the wheel arch and back under the window, see QUARTER_BACK
QUARTER_BACK = [(-1126, 700), (-1142, 784), (-1642, 784)]
QUARTER_HOLES = [[(-738, 770), (-768, 815), (-802, 820), (-905, 690), (-888, 668), (-818, 650), (-750, 692)], [(-902, 795), (-918, 817), (-1018, 806), (-1057, 758), (-1050, 731), (-967, 706)],
                 [(-764, 600), (-776, 612), (-852, 610), (-856, 512), (-842, 500), (-764, 536)], [(-918, 625), (-1022, 664), (-1034, 652), (-1034, 622), (-955, 530), (-918, 530)],
                 [(-1200, 812), (-1290, 812), (-1290, 836), (-1200, 836)]]      # [d] its openings
QUARTER_ROUND = [(-698, 838), (-972, 842), (-1130, 840)]     # [d] round holes along its upper edge, r 12
QUARTER_RAIL = ((-557.0, 601.0), (-1052.0, 688.0), 72.0, 22.0)      # [d] c82 fig 17: channel from the door post to the wheel arch, behind the web between the openings: z, y of both ends, width, depth
PILLAR_STRUT = dict(z=-552.0, y=(478.0, 562.0), x=746.0)      # [d] c82 fig 18: strut from the door post to the wheel arch

# === Rubber ===========================================================================================================================
SEAL_GLASS = 5.0                              # [e] thickness of the glass
SEAL_LIP, SEAL_DEEP = 9.0, 15.0               # [c 91] section drawn beside fig 2: grips the glass on one side, the body's edge on the other
DOOR_DRAIN_Z = [(560, 500), (62, 2), (-390, -450)]     # [d] c63 fig 23: slots in the door's lower edge with their rubber strip, z from, to

# === Spare wheel and jack ===============================================================================================================
SPARE = dict(at=(179.0, -1801.0), low=341.0, tilt=-3.1)      # [e] lies in the well on its ridge, outer side up as in c163
SPARE_TYRE = (290.0, 178.0)                   # [b] as the wheels on the road
SPARE_SLOTS = (BODY.SLOTS, BODY.SLOT_FROM * 1000, BODY.SLOT_TO * 1000, BODY.SPOKE * 1000)      # [b] the fifth of the car's alloy wheels, as c163 lists it for the GT from 1981
JACK = dict(at=(-664.0, -1716.0), lean=30.0, long=385.0, column=(46.0, 40.0), base=(180.0, 72.0, 24.0))      # [d] c163 fig 7 and its view of the boot: a pillar jack stands before the fuel filler and leans forwards; 30 to 50 in x and z
WRENCH = ((-520.0, -1445.0), (-652.0, -1662.0), 7.0)      # [d] c163 fig 8 and view A: the wheel wrench in two clips beside the wheel arch: x, z of both ends, r


def arch(y, r=392.0, hub=AXLE):
    """How far from the hub, along z, a circle around the wheel is at height y."""
    return math.sqrt(max(r * r - (y - HUB_Y) ** 2, 0))
