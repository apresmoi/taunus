"""Overrides for the Argentine four-door. Coordinates are metres in the coupé frame."""
from runpy import run_path
from pathlib import Path

COUPE = Path(__file__).resolve().parents[3] / "1983-gt-coupe/models/body"
globals().update({key: value for key, value in run_path(str(COUPE / "measurements.py")).items()
                  if not key.startswith("__")})

PUBLISHED = {"length": 4.403, "width": 1.706, "height": 1.350, "wheelbase": 2.578}  # [d] Ford owner manual p. 99
# [d] Ford view 35, scaled from the axle centres and road. [g] crown across the roof.
ROOF_Y = [(.45, 1.234), (.24, 1.323), (.04, 1.347), (-.30, 1.350), (-.65, 1.347),
          (-.88, 1.341), (-1.00, 1.322), (-1.11, 1.250), (-1.30, 1.082),
          (-1.51, .963), (-1.66, .895), (-2.24, .855)]
ROOF_EDGE = [(.45, .022, .590), (.20, .025, .590), (-.30, .027, .598),
             (-.85, .027, .621), (-1.03, .027, .626), (-1.56, .027, .654)]  # [g] roof crown and transverse section
SCREEN_TOP = [(0., 1.315, .231), (.25, 1.309, .222), (.45, 1.300, .188), (.557, 1.292, .153)]  # [d,g] 35, transverse bow
SCREEN_SIDE = SCREEN_SIDE[:-2] + [(.602, .278), (.588, .222), (.574, .166)]  # [d,g] 35, transverse taper
DOOR_PILLAR = DOOR_PILLAR[:6] + [(1.12, .345), (1.20, .252), (1.249, .198), (1.278, .164)]  # [d] 35
FRONT_DOOR_TOP = [(.10, 1.289), (-.05, 1.302), (-.28, 1.304), (-.347, 1.304)]  # [d] 35
REAR_DOOR_TOP = [(-.347, 1.304), (-.65, 1.302), (-.85, 1.300), (-.927, 1.294)]  # [d] 35
DRIP = [(.175, 1.298), (-.05, 1.320), (-.40, 1.322), (-.80, 1.317), (-.98, 1.310)]  # [d] 35
CENTRE_SHUT = [(.315, -.31), (.66, -.332), (.94, -.313), (1.304, -.347)]  # [d] 35
DOOR_REAR = [(.25, -.86), (.315, -.863), (.49, -.937), (.66, -1.100),
             (.81, -1.177), (.936, -1.200), (1.12, -1.059), (1.294, -.927)]  # [d] 35 and [p] 14
REAR_SILL_END = -.86  # [d] 35
WINDOWS = (
    [(.535, .937), (.132, 1.271), (-.301, 1.278), (-.266, .936)],
    [(-.390, .936), (-.410, 1.277), (-.899, 1.271), (-1.121, .942)],
)  # [d] 35, [c] independent panes and guides
REAR_GLASS = [(0, -1.018), (.40, -1.015), (.565, -1.039), (.594, -1.100),
              (.612, -1.27), (.636, -1.47), (.649, -1.553)]  # [d] 35 slope, [p] 14 and Europe 13 plan proportions
REAR_GLASS_CORNER = (.594, -1.100)  # [p,g] 14, transverse corner estimate
REAR_HEATER = (-1.14, -1.49, 9)  # [g] line count and extents
BOOT_FRONT_Z = [(0, -1.590), (.30, -1.585), (.50, -1.580), (.651, -1.576)]  # [d,p] 35 and 14
BOOT_SIDE_X = [(-1.576, .651), (-1.85, .660), (-2.13, .671), (-2.24, .676)]  # [p,g] 14
BOOT_SIDE_END = -2.20  # [p,g] 14
BOOT_HINGE = (1.011, -1.585)  # [g] Estimated pivot over lid front
TAIL_Z = 2.287  # [d,g] 35, from the rear extremity less bumper projection
BOOT_LINES = ()  # [p] 14, plain rear panel
SKIRT_SETBACK = 0  # [p] 14, undamaged skirt
TAIL_LAMP_X = .680  # [p,g] 14
TAIL_LAMP_SIDE = [(z - .073, y) for z, y in TAIL_LAMP_SIDE]  # [p,g] 14, scaled placement near rear corner
TAIL_PRISMS = (15, 3, .00049)  # [g] simplified flute detail; preserve the triangle budget
REVERSE_LAMP = (.686, .742, .755, .793)  # [p,g] 14, inboard clear patch
BUMPER_REAR = [(x, z - .053) for x, z in BUMPER_REAR]  # [d,p] 35 and 14
BUMPER_REAR_CAP = [(min(x, .842), z - .053) for x, z in BUMPER_REAR_CAP]  # [p,g] 14
PLATE_REAR = (.150, .684, .814, -2.291, -2.291)  # [p,g] 14
HANDLE_SHIFT = (.14, -.57)  # [d] 35, front and rear offset relative to shared handle profile
SIDE_MOULDING = (.576, .024)  # [d,p] 35 and Europe 13, height and thickness
STEEL_PROFILE = [(0, .010), (.052, .010), (.061, .003), (.132, -.025),
                 (.157, -.013), (.168, -.002), (.174, 0), (.180, -.003)]  # [p,g] 14
HUBCAP_PROFILE = [(0, .022), (.037, .022), (.052, .017), (.057, .007)]  # [p,g] 14
PILLAR_ROUND_START = 1.236  # [d] 35
PILLAR_ROUND_Y = (1.285, 1.289)  # [d] 35
DOOR_TOP = FRONT_DOOR_TOP + REAR_DOOR_TOP[1:]  # [d] 35
TRIM_BADGE_POSITION = (.378, .790)  # [p,g] 14, side and approximate placement
VINYL_EDGE, VINYL_THICKNESS = 1.296, .001  # [c,g] p. 106 option, estimated edge and thickness
EXTRACTOR_LINE = [(-1.004, 1.270), (-1.108, 1.120), (-1.235, .961)]  # [p,g] 14, Europe 13 and catalogue p. 86
EXTRACTOR_WIDTH = .027  # [p,g] 14, thin rectangular trim on the C-pillar
TYRE_SIDES, TYRE_BLOCKS = 64, 24  # [g] mesh resolution and simplified tread
REAR_WIDTH_REDUCTION = .004  # [d,g] constrain rear shoulder to published overall width
BOOT_SOCKET = (.833, .836, .897, -1.642, -1.538)  # [g] hinge socket below the saloon parcel shelf
GRILLE_FOG_PODS = False  # [d] 35, continuous horizontal grille on the saloon
SLATS = (.371, .570, .708)  # [d,g] 35, slats continue across the full shared grille opening
OVERRIDER_REAR = (OVERRIDER_REAR[0], OVERRIDER_REAR[1], -2.324, *OVERRIDER_REAR[3:])  # [p,g] 14, shallow exposed guards
