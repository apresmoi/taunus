"""Every size of the front end, in one place. Millimetres, in the car's axes (see ../FORMAT.md): x to the driver's side,
y up, z forward, origin on the road midway between the wheels. Given for the driver's side; the other side is mirrored.

Where a number comes from is noted as
  [m] measured in two or more photos of this car or in the scan (about 5 mm; 10 to 15 mm for z on the parts near the wheels),
  [1] read off one photo, next to something measured,
  [M] workshop manual with its page, [c] parts catalogue with its page,
  [w] size of the replacement sold for the Taunus, from makers and shops: cars/1983-gt-coupe/shop/more.json, with the item's code, or the web,
  [d] proportion of a catalogue or manual drawing, [g] a guess that fits between its neighbours.
"""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("body_measurements", Path(__file__).resolve().parent.parent / "body" / "measurements.py")
BODY = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BODY)

# --- Wheel ------------------------------------------------------------------------------------------------------------
HUB = (0., BODY.HUB_Y * 1000, BODY.WHEELBASE * 500)       # [m] axis of the wheel, y and z, from the bodywork
RIM_LIP = BODY.RIM_FACE_FRONT * 1000                      # [m] outer lip of the rim
WHEEL_MIDDLE = RIM_LIP - 82                               # [c 164] 5 1/2 in rim: 139.7 between its flanges, 164 over them
HUB_FACE = 752.                                           # [1] the wheel is bolted here; its nuts sit 18 mm further out
STUD_CIRCLE, STUDS = BODY.STUD_CIRCLE * 1000, 4           # [c] 108 mm circle

# The underside photos were solved a little apart from the photos of the bodywork: their rims lie 18 mm lower and 13 mm further
# back than the wheels in body/measurements.py. This shift lays the wheels over each other; every [m] below contains it.
UNDERSIDE_SHIFT = (-4.5, 18., 13.)                        # [m] both rims traced in four photos

# --- Pivots of the suspension, car standing on its wheels ---------------------------------------------------------------
LOWER_BALL = (624., 171.5, 1300.)                         # [m] from its stud and nut
UPPER_BALL = (607., 392.3, 1285.)                         # [m] from its stud; 3 deg 57' inclination and 3 +- 1 deg caster [M 306]
LOWER_PIVOT = (323., 203., 1282.)                         # [m] x and y of the bolt head; its bolt runs fore and aft
UPPER_PIVOT = (380., 412., 1287.)                         # [m] x from the arm's inner end
STRUT_ROD_TIP = (275., 257., 1633.)                         # [m] three photos: the threaded front end
STRUT_ROD_EYE = (578.5, 191.5, 1360.3)                      # [m] on the line of the drop link, 7 mm from where one pair of photos has it
TRAVEL_UP, TRAVEL_DOWN = 75., 85.                         # of the wheel from rest, for check.py: up to the bump stop; the shock absorber would allow 124 down

# --- Steering -------------------------------------------------------------------------------------------------------------
ROD_END = (635., 234., 1408.5)                            # [m] its ball: shank, lock nut and end cap in four photos, 20 degrees outside for 21 inside in a turn [M 306], and with less weight 35 to 39 mm of rack a turn, as on its sister racks [w]; z to 5 mm
ROD_END_NUT_Y = 288.                                      # [m] top of the castle nut
RACK = (251., 1377.)                                      # [m] y and z of its axis, which runs straight across; outline and surface agree within 2 mm
RACK_TUBE = (24., -262., 62., 262.)                       # [m] radius of its cylinder; x from and to; x of the end on the pinion's side
SADDLES = (107., 192.)                                    # [m] x from and to of the crossmember's two saddles under the rack
RACK_CLAMP_BOLT = 36.                                     # [m] from under its head to its end; the catalogue has M10 x 25 [c 181]
RACK_CLAMP = 165.                                         # [m] x of its two clamps, from the bolts of the driver's one
GAITER_R, GAITER = 32.5, (262., 431.)                     # [m] over the folds, from its outline; x of the large and of the small end
TIE_ROD_R, TIE_ROD_SHANK = 7., 6.3                        # [c 181] threaded M14 x 2 for the rod end; [m] its shank is 12 to 13 mm thick
TIE_ROD, TIE_ROD_THREAD = 230., 45.                       # [w] 680142: from the ball to the tip (260.5 with the joint's housing), and its thread
ROD_END_LONG = 73.5                                       # [w] 5RT1821, from the ball to its end: the middle of the lock nut at 79; the photos have it at 74 to 77
RACK_BALL = 351.7                                         # [w] from these lengths with 18 mm of the thread screwed in, which leaves the 16 mm beside the nut that the photos show
STEERING_RATIO, STEERING_TURNS = 18.7, 3.7                # [M 304]
LOCK = STEERING_TURNS * 360 / STEERING_RATIO / 2          # degrees each way, mean of both wheels

# --- Springs, shock absorbers, stabiliser bar --------------------------------------------------------------------------------
SPRING_FOOT = (486., 195., 1287.)                         # [m] middle of the lower seat, both sides laid over their photos
SPRING_HEAD = (446., 409., 1287.)                         # [m] middle of the upper seat
SPRING_OD, SPRING_WIRE, SPRING_TURNS = 130., 14.3, 8.5    # [w] 1-072015, 335 mm long when free; the photos give 124 to 130 over the coils
SHOCK_TUBE, SHOCK_COVER = 19.5, 23.5                      # [w] 99-316 062, radii from its photo; 230 mm closed, 350 open, cross bar 77 between its holes
SHOCK_EYE_TOP, SHOCK_EYE_LOW = (440., 447., 1287.), (488., 163., 1287.)    # [g] top bolt in the tower; [m] foot, seen under the arm
BAR = 9.                                                  # [c 124] 18 mm bar of the 2.3 SP, radius
BAR_PATH = [(0, 281, 1545), (150, 281, 1547), (172, 292, 1546), (200, 322, 1541), (222, 331, 1540), (300, 330, 1540.5),
            (322, 329.5, 1540.5), (374, 329.5, 1540.5), (398, 326, 1522), (420, 321, 1474), (470, 318, 1412), (520, 317, 1362)]     # [m]
BAR_EYE = (557.2, 318.2, 1331.5)                          # [m] on the line of the drop link
BAR_BUSH = 348.                                           # [m] x of its mounting
LINK = ((582., 171., 1365.), (551.6, 351., 1324.))        # [m] bolt head and nut: 187 mm apart, the catalogue has an M8 x 186 [c 124]

# --- Front crossmember -------------------------------------------------------------------------------------------------------
BEAM_LOW, BEAM_TOP = 165., 222.                           # [m] underside and top in the middle
BEAM_BACK, BEAM_FRONT, BEAM_LIP = 1302., 1408., 1455.     # [1] rearmost points seen on its underside; [m] front wall; [m] edge of the lower lip
LEG_FACE = ((162., 1467.), (340., 1648.))                 # [m] x and z along the front face of the leg, seen from above
LEG_TOP = [(162., 230.), (182., 242.), (219., 269.), (251., 294.), (284., 312.), (345., 345.)]    # [m] x and y of its upper edge
LEG_OUTER = 340.                                          # [m] x of the outer wall
ROD_HOLE = 35.5                                           # [m] half height of the opening round the strut rod's nut
ROD_WASHERS = (40., 83.)                                  # [m] the bushes' two washers, behind the bar's front end; the rear one 76 and 81 on the driver's side, 87 and 88 on the other: its nuts set the caster
TOWER_HALF = 66.                                          # [g] half depth: the spring turns inside it, the upper arm passes outside

# --- Engine mounts ------------------------------------------------------------------------------------------------------------
MOUNT = (262., 379., 1350.)                               # [m] where the rubber's stud passes the crossmember's plate, passenger's side; the other side taken as its mirror image
MOUNT_LEAN = 27.5                                         # [m] degrees the rubber's axis rises towards the engine, from the slot in the plate
MOUNT_R, MOUNT_LENGTH, MOUNT_STUD = 35., 40., 5.          # [w] 70105: 70 mm across, studs M10 by its photo; [m] length between its two plates
# Faces of the engine block that the brackets are bolted to: x = -.0201 y + .0135 z + offset, from engine/engine.glb
BLOCK_LEAN = (-.0201, .0135)
BLOCK_RIGHT, BLOCK_BOSSES = -129.7, ((442.6, 1250.), (416.3, 1301.))       # offset; y and z of its two bosses, which end where the legs were measured. The photos have one bolt at y 413, z 1323
BLOCK_LEFT_WALL, BLOCK_LEFT_BOX = 95.6, 155.6             # offsets of the two flat faces on the driver's side
BRACKET_REACH = ((372., 1277.), (446., 1277.), (400., 1353.), (446., 1353.))       # [m] y and z of the inner ends of the right bracket's legs: rear leg, front leg

# --- Hub, bearings, brakes -----------------------------------------------------------------------------------------------------
DISC_R, DISC_IN, DISC_T = 247.7 / 2, 139.8 / 2, 12.7      # [M 335]; new thickness [w], 11.4 at least [M 335]
DISC_MIDDLE = 684.                                        # [1] x of its mid-plane, just outside the splash shield
DISC_HEIGHT, DISC_BORE, DISC_BOLTS = 27., 68. / 2, 92.5 / 2       # [w] HF9058: over the hat, bore; circle of its four bolts
BEARING_IN = (26.99 / 2, 50.29 / 2, 14.22)                # [w] L44649/10: bore, outside, width of the inner bearing
BEARING_OUT = (17.46 / 2, 39.88 / 2, 13.84)               # [w] LM11749/10, the outer one
SEAL = (40. / 2, 55. / 2, 8.)                             # [w] 5175-0-DBH, the same for the hub's oil seal
SPINDLE_THREAD = 15.875 / 2                               # [c 159] 5/8 in x 18
UPRIGHT_FACE = 655.                                       # [w] 97 mm inside the hub face
CALIPER_BORE = 53.97 / 2                                  # [M 335]
CALIPER_BOLTS = 84.                                       # [m] between its two M12 bolts, from the upper one: 316 to 322 high in three photos
PAD = (98.2, 67.8, 15.4)                                  # [w] MAZ3019, the large pad: length, height, thickness with its plate
PAD_TOP = 134.6                                           # [w] from the axle to the middle of its upper edge: its lining then follows the disc's edge
PISTON = 28.9                                             # [w] 87841, length
SHIELD_R = 131.                                           # [m] from its edge and its drain hole
SHIELD_HOLE = (665., 172., 1310.)                         # [m]
# This car's shields are not quite the catalogue's: z and y of a notch in the front upper quarter and of an opening beside the steering
# arm, with a band between them that runs out to the edge
SHIELD_NOTCH = [(1317, 396), (1320, 383), (1329, 371), (1346, 359), (1372, 343), (1396, 329), (1413, 319), (1440, 330), (1440, 440), (1312, 440), (1313, 410)]      # [m] three photos, both sides, to 10 mm
SHIELD_OPENING = [(1374, 224), (1400, 228), (1408, 262), (1405, 285), (1395, 303), (1383, 315), (1368, 324), (1354, 328), (1351, 318), (1356, 305), (1367, 290), (1372, 262)]      # [m] down to y 300; [1] below, behind the tie rod end
HOSE_BRACKET = (525., 492., 1172.)                        # [g] end of the steel brake pipe: agreed with systems/measurements.py
HOSE_LONG = 420.                                          # [w] F-78187, for the Taunus L, GXL and coupe
HOSE_EAR = (598., 290., 1150.)                            # [m] ear of the bracket under the caliper's bolts, which holds the hose: x and y in four photos, z only to 30 mm
HOSE_LEAVES = (-1., .4, -.6)                              # [g] its direction there: so the hose stays clear of spring, arms and tyre wherever the wheel is
CALIPER_PORT = (635., 1190.)                              # [1] x of the union on top of the caliper, for the pipe from that ear; [g] z
BUMP_STOP = (571., 472., 530.)                            # [m] x, lower and upper end of the rubber stop over the upper arm, about 10 mm

# --- Steering wheel and column ----------------------------------------------------------------------------------------------------
WHEEL_CENTRE = (308., 851., 286.)                         # [m] fitted in three photos
WHEEL_TILT = 24.3                                         # [m] degrees the column leans
WHEEL_R = 187.                                            # [m] outside, round within 2 mm; the manual gives 375 x 350 for an older oval one [M 309]
WHEEL_TUBE = 14.5                                         # [1]
WHEEL_YAW = 2.8                                           # [m] degrees; the column runs slightly inwards going forwards
# The middle of the wheel, [m] in 162333 and 162314 laid flat on its plane, 2 to 3 mm. Millimetres off its centre: across, up, and
# behind the plane of the rim. The other half is the same mirrored.
WHEEL_FACE, WHEEL_BACK = 11., 41.                         # front and back of the centre pad
WHEEL_PAD = [(84, 51), (86.5, 30.5), (81, 26.5), (80.5, -25), (85.5, -29.5), (74, -50)]        # its edge, from the top corner down
WHEEL_FLANK = (59., 27., -24.5, 4.5)                      # between the spokes its face falls away: from there outwards, between these heights, by so much at its edge
WHEEL_SPOKES = [(76, 51), (133, 70.5), (137, 80), (149, 87), (162, 62), (163, 42), (155, 41.5), (88, 31), (76, 29)], \
               [(74, -29), (87, -29), (132, -64), (144, -67), (158, -73), (129, -118), (118, -104), (120, -93), (75, -47), (70, -47)]
WHEEL_DISH = (92., 12., 172., -12.)                       # their faces rise from so far behind the rim's plane at the pad to its front
WHEEL_SPOKE_DEEP = 28.                                    # [1] their side walls, in 162333
HORN_RADIUS = 30.2                                        # of the horn push
HORN_OVAL = (35.5, 15.)
WHEEL_HUB = 25.                                           # [g] where its hub begins behind the pad, for the column's shaft
WHEEL_COLLAR = (36., 134.)                                # [m] radius of the round collar on its back, and how far that reaches: up to the column's cover, four photos, 2 mm
COLUMN_LENGTH = 640.                                      # [g] from the wheel to the joint in the engine bay, 3 cm past the firewall
DASH_BEAM = (724., 637., 669.)                            # [g] y of the underside of the dashboard's crossmember, z of its flat part: agreed with structure/measurements.py
COLUMN_BOLTS = (234.5, 346.5)                             # [g] x of the bolts that hold the column's bracket to it: agreed with structure
COLUMN_BRACKET = (298., 418.)                             # [g] along the column, from the wheel: behind the cover and the wood panel, which the group "inside" measured in the photos
PINION_X, PINION_OFFSET = 215., 13.                       # [d] where the pinion crosses the rack, and how far behind the rack's axis it passes
COUPLING_AT = 165.                                        # [g] along the pinion, from the rack to the rubber coupling

# --- Power steering pump: all from the scan, checked in photo 161655 -----------------------------------------------------------------
# The tank stands square to the pump's shaft, so it leans a few degrees. These are its sizes before it is turned about PUMP_TURN.
PUMP_TURN = (306., 680., 1566.)
PUMP = dict(x=(262., 350.), y=(592., 710.), z=(1501., 1567.))     # [m] the tank
PUMP_FIN = (1567., 1572., 720.)                           # [m] z from and to of its upright plate, top
PUMP_CAP = (294., 1531., 23., 716., 745.)                 # [m] x, z, radius, y from and to
PUMP_UNIONS = ((300., 604.), (326., 636.))                # [g] x and y of the pressure and of the return union, behind
RETURN_HOSE = ((253., 347., 1443.), (282., 385., 1434.), (311., 440., 1414.), (333., 515., 1386.), (349., 570., 1358.), (358., 603., 1341.), (351., 626., 1349.), (339., 628., 1378.), (328., 619., 1405.),
               (323., 622., 1445.))                       # from the end of its pipe to that union: [1] its upper bend, from y 500, in 162000, 161957, 151122 and 161655; [g] below, clear of the clutch cable and of the fuel hoses
# The accessories group makes the pulley and the cast bracket on the engine; its measurements of where they meet the pump:
PUMP_PULLEY = ((296.8, 612.8, 1644.9), (.053, .093, .994))   # [m] middle of its front rim and its axis: both rims in four photos, measured by the accessories group
PUMP_HUB_BACK = 20.5                                     # [m] its hub ends this far behind the front rim: the pump's shaft reaches there
PUMP_HINGE = ((220., 653., 1483.), (221., 662., 1608.))   # [m] bolt that the pump's arm swings on, three photos
