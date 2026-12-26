"""Every size of the car, in one place.

Frame: metres, +X the driver's side, +Y up, +Z forward, origin on the road midway between the wheels.
Unless marked otherwise, x is given for the driver's side and mirrored.
A "line" is a list of (z, value) nodes joined by a smooth curve.

Where a number comes from is noted as
  [m] measured in two or more photos, [1] measured in one photo on a known surface, [c] parts catalogue or
  published data, [g] a guess that the new photos should replace.
"""

# --- Scale and place in the level coordinates of the website's photos/cameras.json -------------------------
UNIT = 0.633                                  # metres in one unit
PLACE_TURN = (0.76330945, -5.20871769, -0.32275905)   # degrees, rotation vector: the car stands 5 degrees askew
PLACE_SHIFT = (0.15463097, -0.51413988, -2.06979177)  # units

PUBLISHED = {"length": 4.38, "width": 1.70, "height": 1.34, "wheelbase": 2.578}

# --- Wheels -------------------------------------------------------------------------------------------------
WHEELBASE = 2.578                             # [c]
HUB_Y = 0.280                                 # [m] mean of front and rear
TYRE_R, TYRE_W = 0.290, 0.178                 # [g] loaded envelope, rear sidewalls marked P185/70 R13 in 162546, 162608
RIM_R = 0.182                                 # [m] outer edge of the alloy lip
RIM_FACE_FRONT, RIM_FACE_REAR = 0.796, 0.811  # [m] x of the lip, so the track

# --- Body side ----------------------------------------------------------------------------------------------
HALF_WIDTH = [(-2.35, .826), (-2.10, .841), (-1.84, .845), (-1.29, .838), (-.54, .820), (.10, .822), (.68, .825),
              (1.10, .821), (1.40, .814), (1.65, .802), (1.85, .782), (2.05, .748)]          # [m] at SIDE_Y
SIDE_Y = .66                                  # [g] height of the widest point above the lower step
SHOULDER_IN = .042                            # [m] how far the side has turned in at the shoulder line
SHOULDER_Y = [(-2.25, .868), (-2.10, .886), (-2.0, .895), (-1.8, .908), (-1.6, .914), (-1.3, .912), (-.9, .908),
              (-.5, .903), (0., .893), (.4, .884), (.67, .875), (.9, .865), (1.1, .855), (1.3, .845), (1.5, .830),
              (1.7, .802), (1.85, .773), (2.0, .737)]   # [m] crease along the car
TUCK = [(-2.2, 2.3), (-1.95, 1.9), (-1.70, .8), (-1.4, .57), (0., .57), (1.5, .57), (1.75, .56), (1.95, .8)]   # [m] side falls in by TUCK * (SIDE_Y - y)^2
SHOULDER_ROUND = .030                         # [g]

# The step that runs along the sills and over the arches: below it the metal stands proud.
STEP_OUT = .017                               # [m]
STEP_WIDE = .021                              # [m]
STEP_Y = [(-.95, .521), (-.6, .520), (0., .514), (.5, .512), (.93, .510)]  # [m] middle of the step along the sill
STEP_ARCH_FRONT, STEP_ARCH_REAR = .409, .417  # [1] radius of its middle around the hubs
STEP_GAP = (.990, .562, .105)                 # [m] (z, y, radius): the step stops short of the front arch and starts again on it
STEP_FADES = [(1.72, .05), (-1.63, .05), (-1.95, .3)]     # [1] (z, half length) where the step melts into the side behind the bumper ends

# --- Wheel arch openings: (degrees from straight ahead, radius from the hub) ----------------------------------
ARCH_FRONT = [(-8, .450), (0, .455), (8, .452), (20, .434), (30, .404), (40, .386), (50, .373), (60, .362), (70, .352), (80, .344), (90, .341),
              (100, .342), (110, .345), (120, .352), (130, .358), (140, .364), (160, .380), (180, .395), (194, .402)]      # [1]
ARCH_REAR = [(-20, .405), (0, .398), (20, .388), (40, .377), (60, .362), (75, .353), (90, .350), (105, .352), (120, .360),
             (140, .372), (160, .384), (180, .392), (200, .398)]       # [1] weak below the bumper
REAR_ARCH_IN = .009                           # [m] return inwards from the raised step to the lip above the rear wheels
REAR_ARCH_HEIGHT = (.364, .375)               # [m] centre to lip, driver and passenger: cars/1983-gt-coupe/alignment/measured.json, arch-rear-left/right

SILL_BOTTOM = .240                            # [m] from tangents in seven photos
SILL_CURL = (.36, 1.7)                        # [m] below this height the side curls under by CURL * (height - y)^2
DOOR_BOTTOM = .315                            # [1] to about 2 cm: the shut line runs down past .34, the open door points to .31

# --- Tops: fenders and hood -----------------------------------------------------------------------------------
HOOD_CENTRE_Y = [(.60, .934), (.75, .928), (.95, .922), (1.2, .912), (1.45, .896), (1.65, .875), (1.8, .850), (1.95, .813), (2.05, .776)]   # [m] at the cowl, [1] ahead of it
HOOD_CROWN = 2.0                              # [m] how flat the crown is, from the inner edges of both fenders
HOOD_GAP_X = [(.62, .677), (1.0, .675), (1.5, .673), (1.95, .671)]    # [m] shut line between hood and fender
HOOD_REAR_Z = [(0., .885), (.3, .862), (.47, .838), (.55, .818), (.60, .800), (.65, .778), (.677, .762)]     # [1] rear edge of the hood, by x
HOOD_CREASE_X = [(.7, .405), (1.0, .385), (1.4, .350), (1.65, .325), (1.9, .302)]    # [m] from z 1.4 forwards, [g] behind
HOOD_CREASE_UP = .006                         # [g] height of that small step; it fades out over the front edge

# --- Cabin ----------------------------------------------------------------------------------------------------
BELT_X = [(-2.1, .690), (-1.9, .720), (-1.6, .742), (-1.1, .752), (-.48, .751), (.2, .753), (.55, .753), (.75, .746)]   # [m] at BELT_REF
BELT_REF = .94
DRIP = [(-1.141, 1.167), (-1.1, 1.185), (-1.0, 1.211), (-.85, 1.2375), (-.7, 1.254), (-.55, 1.267), (-.4, 1.274), (-.25, 1.276), (-.1, 1.275), (.05, 1.271), (.19, 1.2665)]   # [m] z, y
# How the sides of the cabin lean in above BELT_REF: x lost = a h + b h^2, as (z, a, b)
LEAN = [(-2.2, .55, .3), (-1.8, .66, .3), (-1.5, .57, .2), (-1.12, .41, .05), (-.7, .445, 0.), (-.3, .455, 0.), (.2, .455, 0.),
        (.6, .455, 0.)]                              # [m] ahead of the drip rail's end, [1] fitted to outlines behind it

# Windscreen: lower and upper edge of the glass opening, (x, y, z)
SCREEN_LOW = [(0., .955, .752), (.3, .952, .730), (.5, .946, .682), (.6, .942, .638), (.705, .937, .591)]     # [m]
SCREEN_TOP = [(0., 1.277, .295), (.25, 1.272, .285), (.45, 1.263, .256), (.557, 1.257, .216)]                 # [m]
SCREEN_SIDE = [(.705, .590), (.690, .536), (.675, .497), (.656, .444), (.637, .390), (.6185, .335), (.602, .288), (.588, .250)]   # [m] (x, z)
SCREEN_BULGE = .010                           # [g]

ROOF_Y = [(.45, 1.236), (.25, 1.286), (.05, 1.318), (-.2, 1.329), (-.45, 1.331), (-.7, 1.322), (-.95, 1.298), (-1.2, 1.241),
          (-1.5, 1.133), (-1.85, 1.013), (-2.0, .956), (-2.14, .898), (-2.3, .830)]    # [1] centre line, roof to boot
ROOF_CROWN = 3.0                              # [1]
# Drop of the roof from its centre line to its edge, and the half width of that edge: (z, drop, x)
ROOF_EDGE = [(.45, .022, .590), (.2, .024, .600), (0., .038, .604), (-.3, .043, .602), (-.7, .054, .612), (-1.0, .060, .638), (-1.2, .056, .653),
             (-1.5, .032, .676), (-1.8, .026, .680), (-2.2, .020, .680)]             # [1] fitted to outlines

# Window openings and shut lines. Edges running up are (y, z), edges running along are (z, y).
DOOR_FRONT = [(.20, .650), (.30, .664), (.35, .671), (.40, .680), (.45, .684), (.52, .686), (.60, .688), (.68, .688), (.74, .684),
              (.80, .681), (.84, .677), (.862, .670), (.880, .655)]                                 # [m]
DOOR_PILLAR = [(.880, .655), (.893, .615), (.912, .582), (.950, .538), (1.0, .477), (1.04, .430), (1.08, .383), (1.12, .338), (1.16, .290),
               (1.20, .2425), (1.222, .215)]                                                       # [m]
DOOR_TOP = [(.182, 1.2495), (.05, 1.2540), (-.1, 1.2575), (-.25, 1.2585), (-.4, 1.2565), (-.509, 1.2530)]             # [m]
DOOR_REAR = [(.20, -.545), (.30, -.546), (.45, -.545), (.60, -.545), (.68, -.5455), (.74, -.543), (.80, -.539), (.84, -.533),
             (.87, -.5235), (.895, -.510), (.914, -.501), (.95, -.499), (1.0, -.504), (1.08, -.510), (1.16, -.512), (1.26, -.509)]   # [m]
DOOR_BELT = [(.60, .925), (.35, .9190), (.2, .9165), (0., .9100), (-.2, .9100), (-.4, .9130), (-.5, .9145)]           # [m] top of the painted door
DOOR_GLASS = [(.525, .932), (.157, 1.2325), (-.468, 1.2260), (-.455, .932)]                         # [m] corners (z, y)
DOOR_GLASS_TOP = [(.157, 1.2325), (.05, 1.2345), (-.1, 1.2350), (-.2, 1.2340), (-.3, 1.2320), (-.4, 1.2280), (-.468, 1.2255)]     # [m]
QUARTER_FRONT = [(.9165, -.530), (.95, -.5275), (1.0, -.533), (1.08, -.539), (1.16, -.543), (1.247, -.539)]     # [m]
QUARTER_TOP = [(-.539, 1.2470), (-.6, 1.2425), (-.7, 1.2345), (-.8, 1.2240), (-.9, 1.2095), (-1.0, 1.1915), (-1.05, 1.1795), (-1.1, 1.166), (-1.135, 1.1550)]     # [m]
QUARTER_REAR = [(-1.135, 1.155), (-1.133, 1.12), (-1.124, 1.08), (-1.1085, 1.04), (-1.085, 1.0), (-1.055, .972), (-1.0, .951)]   # [m] (z, y)
QUARTER_LOW = [(-1.0, .951), (-.9, .9375), (-.8, .931), (-.7, .9235), (-.6, .9185), (-.530, .9165)]  # [m]
QUARTER_FRAME = .020                          # [1] width of its frame
REAR_GLASS = [(0., -1.187), (.300, -1.186), (.480, -1.180), (.545, -1.205), (.572, -1.270), (.594, -1.400), (.604, -1.500), (.616, -1.600), (.628, -1.700), (.636, -1.782)]   # [1] outer edge of the rubber (x, z)
BOOT_FRONT_Z = [(0., -1.808), (.3, -1.806), (.5, -1.802), (.641, -1.795)]     # [m]
BOOT_SIDE_X = [(-1.795, .641), (-1.9, .646), (-2.0, .656), (-2.1, .669), (-2.18, .678)]                   # [m]

# --- Ends ------------------------------------------------------------------------------------------------------
NOSE_Z, NOSE_SWEEP, NOSE_LEAN = 1.970, .145, .08                              # [m] z = NOSE_Z - SWEEP x^2 + LEAN (y - .62)
TAIL_Z, TAIL_SWEEP = 2.209, .012                                              # [m]
CHIN, TAIL_TUCK = 2.0, 2.6                     # [m] how far the skirts under the bumpers curl under
NOSE_CORNER, NOSE_TOP, TAIL_CORNER, TAIL_TOP = .030, .045, .040, .040     # [1] how round the edges are

# --- Nose: lamps, grille, bumper --------------------------------------------------------------------------------
HEADLAMP = (.400, .665, .555, .7235)          # [m] x from, to, y from, to
GRILLE = (.388, .567, .716)                   # [m] half width, y from, to
SLATS = (.171, .570, .688)                    # [m]
FOG_LAMP = (.2795, .631, .146, .086)          # [m] centre x, y, width, height
BADGE_FRONT = (0., .632, .122, .048)          # [1]
INDICATOR_X, INDICATOR_Y = .674, (.553, .722)           # [m] inner edge and height on the nose
INDICATOR_SIDE = [(1.855, .714), (1.824, .662), (1.788, .580), (1.790, .553)]     # [m] (z, y) its rear edge on the fender
SKIRT_FRONT = [(0., .224), (.30, .225), (.50, .229), (.60, .234), (.70, .240), (.75, .246)]   # [m] (x, y) lower edge of the air dam
SEAM_FRONT = .690                             # [g] hidden joint between front panel and fender
DAM_RECESS = (.712, .383, .56, .055, .016)    # [m] the hollow behind the bumper: half width, y from, to, corner radius, depth
DAM_BRACE = (.050, .004)                      # [1,g] centre web seen through the upper opening, width, setback in 161839
DAM_OPENING = (.298, .400, .436)              # [m] half width, y from, to
DAM_SLOTS = [((.029, .352), (.344, .354), (.348, .320), (.030, .317)), ((.463, .355), (.594, .355), (.592, .321), (.470, .321))]   # [m] corners (x, y)

BUMPER_FRONT = [(0., 2.045), (.3, 2.040), (.55, 2.018), (.735, 1.984)]            # [m] (x, z) of its face
BUMPER_FRONT_Y = (.447, .468, .508, .524, .546)         # [m] bottom, strip from, to, top edge, top at the back
BUMPER_FRONT_CAP = [(.735, 1.984), (.782, 1.962), (.815, 1.915), (.828, 1.84), (.829, 1.74), (.822, 1.612)]     # [1] (x, z)
STRIP_FRONT_FROM = .272                       # [m] the rubber strip starts here and runs outwards
OVERRIDER_FRONT = ((.190, -.318), .054, 2.070, .388, .542)  # [m] centres (this car's are not mounted evenly), width, face z, y from, to
PLATE_FRONT = (.150, .430, .554, 2.070)       # [m] half width, y from, to, z

# --- Tail: boot, lamps, bumper ------------------------------------------------------------------------------------
BOOT_LOW_Y = .619                             # [m]
BOOT_LOW_X = .678                             # [m]
BOOT_LINES = [(.846, .0035, .009), (.750, .0045, .013), (.662, .0035, .009)]      # [1] pressed lines: y, height, half width
PLATE_RECESS = (.166, .690, .853, .020)       # [1] half width, y from, to, depth
PLATE_REAR = (.150, .692, .824, -2.236, -2.194)         # [m] half width, y from, to, z at the bottom and at the top
TAIL_LAMP_X, TAIL_LAMP_Y = .685, (.656, .8545)          # [m] four even bands, the upper two orange
TAIL_LAMP_SIDE = [(-2.166, .851), (-2.140, .848), (-2.126, .835), (-2.118, .800), (-2.109, .735), (-2.097, .668), (-2.100, .657)]  # [m] (z, y)
REVERSE_LAMP = (.699, .768, .762, .804)       # [1] x from, to, y from, to
BADGE_REAR = (-.563, .806, .116, .045)        # [m]
LETTERS = (.436, .600, .764, .780)            # [m] TAUNUS: x from, to, y from, to in 162510 and 162512
BOOT_LOCK_Y = .676                            # [m]
SKIRT_REAR = [(0., .340), (.45, .345), (.60, .354), (.69, .378), (.75, .418), (.80, .478)]   # [m] (x, y)
SEAM_REAR = .745                              # [g] hidden joint between rear panel and rear fender

BUMPER_REAR = [(0., -2.264), (.4, -2.264), (.65, -2.260), (.775, -2.252)]         # [m] (x, z)
BUMPER_REAR_Y = (.539, .558, .605, .611, .622)          # [m] lower fold, rubber edges, shoulder and top at back, 162518 to 162523
BUMPER_REAR_CAP = [(.775, -2.252), (.822, -2.236), (.855, -2.194), (.866, -2.12), (.868, -1.95), (.866, -1.75), (.858, -1.585)]  # [1]
OVERRIDER_REAR = ((.360, -.315), .053, -2.300, .463, .6382)  # [m] rounded to 464 and 638 mm at the ends
EXHAUST_BORE = (.022, .026, .110)             # [1,g] 162514, 162518. Throat radius, depth of the funnel, overall length
EXHAUST = (.510, .348, -2.223, .045)          # [m] mouth x, y, z and radius, fitted to the rim in five photos
EXHAUST_PIPE = (.527, .336, -2.132)           # [m] end of the pipe in systems, inside the tip

# --- Side fittings ------------------------------------------------------------------------------------------------
HANDLE = [(-.424, .856), (-.283, .862), (-.281, .792), (-.300, .779), (-.402, .782), (-.424, .800)]     # [m] (z, y) outline of the recess
DOOR_LOCK = (-.446, .832, .016)               # [m]
MIRROR = (.768, .924, .926, 1.050, .305)      # [m] x from, to, y from, to, z of the glass
MIRROR_FOOT = [(.553, .928), (.483, .956), (.432, 1.012), (.392, 1.062), (.385, .932)]    # [m] (z, y)
# [g] Mating face of the filler neck from systems/measurements.py, before mirroring to the passenger's side.
FILLER_END, FILLER_AXIS = (.806, .728, -1.848), (.86, .50, .06)
FUEL_FLAP = [(-1.918, .808), (-1.772, .806), (-1.759, .697), (-1.910, .689)]              # [m] (z, y) passenger's side
QUARTER_KNOB = (-1.047, 1.066)                # [m]
AERIAL = (.722, .80)                          # [1] (x, z) driver's side
WIPERS = [((-.085, .771), (-.611, .560), (-.246, .688)), ((.490, .736), (-.099, .690), (.274, .700))]   # [m] pivots, [1] blades: (x, z) of the pivot, blade from, to
COWL_VENTS = [(-.356, -.111), (-.049, .065), (.120, .363)]                          # [m] three groups of slots, x from, to
COWL_VENT_Z = (.775, .822)                    # [m]
GUTTER = [(.80, .872), (.9, .857), (1.0, .839), (1.1, .828), (1.2, .819), (1.3, .812), (1.4, .805), (1.5, .797), (1.6, .786), (1.7, .776), (1.85, .762)]   # [m] (z, y) bolted flange beside the hood, from the scan
GUTTER_X = (.664, .612)                       # [m] its outer and inner edge
GUTTER_BOLTS = (.985, 1.117, 1.258, 1.415, 1.56)     # [m] z

# --- Hood hinge: the photos show how it opens ----------------------------------------------------------------------
HOOD_HINGE = (1.055, .857)                    # [m] y, z of the line it turns about: its links lift it clear of the cowl
HOOD_OPEN = 45.4                              # [m] degrees, as it stood in the photos
DOOR_HINGE = (.812, .672)                     # [g] x, z of the vertical axis: placed so that the door clears the fender
DOOR_OPEN = 48                                # [1] degrees, as it stood: fitted to two photos taken from nearly the same place
BOOT_HINGE = (1.062, -1.800)                  # [g] y, z of the line it turns about, above the lid: its hinges lift it clear of the window
BOOT_OPEN = 62                                # [g]
# [g] Inner skin of the lid is hidden in the photos. The hinge arms follow catalogue p. 94 figs. 2 and 3.
BOOT_WINDOWS = [(0, -1.992, .363, .210), (.370, -1.997, .254, .215)]
BOOT_SHOE_X = .562
BOOT_ARM_RADIUS = .176
BOOT_WELL = (.430, -1.340, .900)              # [g] height of its floor, z of the wall behind the seat, height of the parcel shelf

# --- Alloy wheel, by radius from the hub: 16 slots ------------------------------------------------------------------
SLOTS = 16                                    # [m] counted
SLOT_FROM, SLOT_TO, SPOKE = .1155, .1590, .0125         # [m] radii, width of the metal between two slots
STUDS, STUD_CIRCLE = 4, .054                  # [m], [c] 108 mm circle

# --- Tyres and rim details ---------------------------------------------------------------------------------------
# 161857, 161910 and 162611 show a P400 with stepped centre blocks. Only the right rear (162540, 161450)
# has the Formula tread. Pitch and depth are estimates; the widths below are relative to the tread centre.
TYRE_SIDES = 96                               # continuous bead and sidewall
TYRE_BLOCKS = 64                              # [g] at least two sections per block over the shoulder
TYRE_OFFSET = .012                            # [1] sidewall stands this far beyond the rim
TYRE_DEPTH = (.006, .0045)                    # [g] P400, GT1; not measurements of remaining tread
TYRE_RIBS = [(.176, .061), (.180, .075), (.183, .079), (.188, .080), (.190, .081), (.192, .081),
             (.199, .084), (.202, .085), (.203, .0862), (.204, .0856), (.221, .0887), (.234, .089),
             (.250, .086), (.251, .0867), (.252, .0855), (.255, .0847), (.257, .085), (.258, .084),
             (.263, .0815)]                    # [1,g] (radius, half width) including the bead and moulding rings
TYRE_SHOULDER = [(.035, .289), (.052, .288), (.070, .285), (.077, .279), (.082, .269), (.0815, .263)]
TYRE_BRAND = (.231, .029, .00095)             # [1,g] lettering centre, height and relief
TYRE_SIZE = (.215, .012, .00075)
WHEEL_NUT_ANGLE = 30                          # [1] degrees from up in 161450; other corners taken alike
WHEEL_HUB_R = .031                            # [1] centre bore
WHEEL_SEAT_R = .0145                           # [1] counterbore for the washer
VALVE_LENGTH = .034                           # [1] through a lower slot in 161450

# --- Lens mouldings ---------------------------------------------------------------------------------------------
# 161833, 161426: the headlamp has several fields of vertical flutes, slanted at the bottom near the grille.
# 162531, 161507: pyramids on four separate bands. Counts at the hidden returns and relief are estimates.
HEAD_FLUTES, FOG_FLUTES = 48, 29              # [1] approximate number across
LENS_WALL = .004                             # [g] glass at the rim, where the flutes die out
HEAD_GLASS = (.009, .00125)                  # [g] bow and depth of a flute
FOG_CENTRE = (.014, .011)                    # [1] raised ellipse in the yellow glass, 161833
FOG_GLASS = (.009, .00065)
INDICATOR_PRISMS = (28, 22, .00056)            # [1,g] across, up, height
TAIL_PRISMS = (44, 7, .00049)
REVERSE_PRISMS = (14, 7, .00042)
PLATE_LAMPS = (.133, .066, .607)             # [m] centre x, mounting width and foot y, 162520 and 161503. Housings in inside/electrics.py

# --- Cast badges and pressed plates ----------------------------------------------------------------------------
BADGE_RIM = .0046                             # [1] chrome outside the blue enamel, 162531
BADGE_SCRIPT = (.53, .48, .00085)             # [1,g] part of the width and height, lettering proud of the blue
PLATE_FIXINGS = (.087, .015, .007)            # [1] half separation, from top, washer radius, 161503
PLATE_FIELD = (.012, .020, .032)             # [1] pressed outline of the blank, from side, bottom, top

# --- Inside the hood, in the closed position ----------------------------------------------------------------------
# [1] 161422, 161424 and 162050 projected on a surface 28 mm under the hood after turning back about HOOD_HINGE.
# Rounded openings and slots: centre x, centre z, width, length, radius. Positive x also occurs on the other side.
HOOD_RIM = (.030, .005, .046)                 # [g] old folded envelope, depth under the openings, width of the transition
HOOD_SHOES = (.588, .949, 1.023, .026)        # [1] 161422 and 162050. Mounting strip x, rear and front screws z, width
# [m] 161418, 161420, 161422, 162058, 162107. The tip is measured with the hood open.
HOOD_ROD_FOOT = (-.44056, .77794, 1.77747)
HOOD_ROD_TIP = (-.34639, 1.59906, 1.80275)
HOOD_ROD_SLEEVES = (.358, .520)              # distance up the shaft
HOOD_ROD_CLIP = .303                          # [g] x of the clip in fig. 26 on p. 31
HOOD_STAY_SLOT = (-.349, 1.9084, .020, .013)  # [m,g] tip turned back through HOOD_OPEN, width estimated
HOOD_FRAME_DEPTH = .028                       # [g]
HOOD_FRAME = [(0, .905), (.34, .897), (.63, .819), (.637, 1.830), (.345, 1.902), (0, 1.913)]
HOOD_WINDOWS = [(0, 1.326, .575, .314, .047), (.166, 1.683, .245, .218, .036),
                (.474, 1.487, .142, .621, .032), (.161, 1.059, .238, .068, .031)]
HOOD_SLOTS = [(0., .957, .116, .015), (.195, .950, .115, .015), (.11, 1.119, .116, .015), (.11, 1.521, .116, .015),
              (0, 1.680, .020, .075), (.594, 1.160, .012, .076), (.594, 1.485, .012, .179), (.594, 1.723, .012, .072)]
HOOD_HOLES = [(.450, 1.041, .032), (.594, 1.310, .008)]
HOOD_STRIKER = (0., 1.862, .019, .077, 5.2)   # [1,g] 162111, x and z from the latch in structure, radius, free length, turns
HOOD_HOOK = (.111, 1.858, .099)               # [1,g] x, z, length
HOOD_BUTTONS = (.576, 1.796)                  # [1] pair of rubber stops
SLAM_HOLES = [(0., 1.862, .022), (.031, 1.899, .013), (-.23, 1.832, .013)]    # [1] clearance above the latch, 161422
SLAM_HOOK = (.105, 1.873, .037, .034)          # [1] cut-out for the secondary catch
SLAM_BOLTS = (.052, .194, .318, .552)          # [1,g] along the upper flange
LAMP_CLIPS = (.516, 1.881)                     # [1] bent strap above each headlamp, 161426

# --- Window edges and cowl ---------------------------------------------------------------------------------------
WIPER_ARM = (.014, .006, .0013)              # [1,g] broad end width, depth and edge radius in 161819
COWL_SLOT = (.0072, .0152, .004)             # [1] width, pitch and skew between the two ends, 161819
AERIAL_HEIGHT = .122                           # [1] collapsed, 161823
SCREEN_PATCH = (.55, 1.25, .21)               # [1] upper corner with the shortened bright insert in 161821
# [m] Mating edges from the seals, trim and latch in inside/measurements.py, in metres.
JAMB_X = [(.34, .690), (.6, .6875), (.8, .686), (.88, .678), (.95, .642), (1.05, .608), (1.10, .592), (1.16, .573), (1.221, .553)]
JAMB_FRONT = [(.358, .628), (.600, .624), (.680, .619), (.740, .604), (.790, .583), (.850, .552), (.900, .520),
              (.940, .490), (.990, .445), (1.040, .393), (1.09, .333), (1.14, .272), (1.18, .200), (1.206, .120), (1.218, .030)]
JAMB_REAR = [(.389, -.540), (.59, -.537), (.70, -.530), (.90, -.526), (1.216, -.526)]
# [g] Inner pressing fitted to the measured latch and trim on the open door, 162248.
DOOR_INNER = [(-.490, .908), (.521, .908), (.565, .834), (.611, .635), (.628, .410), (.585, .370),
              (.358, .369), (-.444, .388), (-.509, .400), (-.511, .646), (-.511, .778)]
# [m] Top of the sill and centre lines of the ribs from 162342 and structure/measurements.py.
SILL_BEADS = (-.478, -.341, -.204, -.084, .041, .204, .330, .483, .581)
DOOR_BRIGHT = (.004, .006)                    # [1] widths of bright inserts in the door and fixed window rubbers, 161447
REAR_HEATER = (-1.324, -1.637, 10)            # [1,g] visible traces in 161459, total count estimated
SILL_RETURN = (.011, .023)                    # [g] folded seam under lower sill
# [m] Torn lower edge in 162514 and 162518. The middle just clears the pipe; the tear extends towards the wheel.
SKIRT_SETBACK = .029                          # [m] the torn edge is pressed forward, from matching chips in the paint in both photos
SKIRT_BREAK = [(.410, .344), (.430, .357), (.441, .361), (.452, .368), (.459, .369), (.469, .379), (.479, .388), (.491, .394),
               (.504, .397), (.514, .397), (.518, .399), (.528, .395), (.545, .390), (.558, .390), (.569, .388), (.574, .385),
               (.582, .380), (.587, .374), (.594, .367), (.599, .365), (.607, .367), (.612, .362), (.620, .364), (.628, .362), (.639, .362)]
