"""Early shell in metres. [d] Ford 13, [p] AR/European reference numbers,
[c] Argentina parts book, [g] interpolation or estimate. Unchanged lines
retain their sources in the measured coupé. Heights use its unladen stance.
"""

from pathlib import Path
import runpy

SHARED = Path(__file__).resolve().parents[3] / "1983-gt-coupe/models/body"
globals().update({k: v for k, v in runpy.run_path(str(SHARED / "measurements.py")).items() if k.isupper()})

PUBLISHED = dict(length=4.346, width=1.700, height=1.313, wheelbase=2.578)  # [d] manual p71, loaded
# [p] AR71,10, EU06, [g] transverse crown and returns
HALF_WIDTH = [
    (-2.35, 0.805),
    (-2.15, 0.824),
    (-1.65, 0.833),
    (-1.29, 0.836),
    (-0.65, 0.825),
    (0, 0.822),
    (0.68, 0.825),
    (1.29, 0.836),
    (1.69, 0.827),
    (1.95, 0.809),
]
SHOULDER_Y = [
    (-2.25, 0.873),
    (-2.05, 0.909),
    (-1.7, 0.928),
    (-1.37, 0.947),
    (-1.12, 0.943),
    (-0.82, 0.916),
    (-0.53, 0.893),
    (0, 0.882),
    (0.65, 0.878),
    (1.2, 0.866),
    (1.65, 0.837),
    (1.96, 0.79),
]
STEP_OUT, STEP_WIDE = 0.014, 0.017
STEP_Y = [(-0.95, 0.505), (-0.55, 0.496), (0, 0.489), (0.69, 0.486), (0.96, 0.488)]
SILL_CURL = (0.35, 1.35)
REAR_ARCH_HEIGHT = (0.35, 0.35)
# [p] EU03/04/06 central prow. [g] rake, centre projection, radii
HOOD_CENTRE_Y = [
    (0.60, 0.934),
    (0.75, 0.928),
    (0.95, 0.915),
    (1.3, 0.899),
    (1.65, 0.875),
    (1.85, 0.857),
    (2.05, 0.82),
]
HOOD_GAP_X = [(0.62, 0.677), (0.763, 0.677), (1.15, 0.692), (1.65, 0.718), (1.92, 0.728)]
HOOD_CREASE_X = [(0.7, 0.354), (1.25, 0.262), (1.7, 0.195), (2.05, 0.158)]
HOOD_CREASE_UP = 0
RIDGE, PROW, PROW_WIDTH = 0.027, 0.065, 0.18
NOSE_Z, NOSE_SWEEP, NOSE_LEAN = 1.958, 0.105, 0.065
NOSE_TOP, NOSE_CORNER = 0.041, 0.035
DAM_RECESS = (0.712, 0.383, 0.56, 0.055, 0)
# [d] AR13, [p] AR00, [c] 27,201,205. [g] lamp depth and aperture corners
HEADLAMP = (0.458, 0.698, 0.563, 0.714)
DRIVING = (0.364, 0.638, 0.076)
INDICATOR_X, INDICATOR_Y = 0.728, (0.542, 0.7305)
INDICATOR_SIDE = [(1.868, 0.7305), (1.86, 0.66), (1.847, 0.542)]
SEAM_FRONT = 0.728
SKIRT_FRONT = [(0, 0.265), (0.5, 0.27), (0.75, 0.286)]
DAM_SLOTS = []
HEAD_FLUTES, INDICATOR_PRISMS = 26, (13, 16, 0.0005)
# [p] AR10 vertical corners, [g] lamp return, lid pressing
TAIL_LAMP_X, TAIL_LAMP_Y = 0.681, (0.624, 0.858)
TAIL_LAMP_SIDE = [(-2.155, 0.858), (-2.15, 0.786), (-2.144, 0.702), (-2.136, 0.624)]
REVERSE_LAMP = (0.698, 0.787, 0.742, 0.776)
TAIL_PRISMS = (22, 4, 0.00045)
BOOT_LINES = [(0.833, 0.003, 0.008), (0.657, 0.003, 0.008)]
PLATE_RECESS = (0.166, 0.690, 0.81, 0)
SKIRT_SETBACK = 0
# [d] total length, [p] AR10,71 and [c] 27,98. [g] overhang split and sections
BUMPER_FRONT = [(0, 2.058), (0.28, 2.036), (0.55, 2.008), (0.738, 1.984)]
BUMPER_FRONT_CAP = [(0.738, 1.984), (0.8, 1.958), (0.837, 1.904), (0.84057, 1.825), (0.84, 1.775)]
BUMPER_FRONT_Y = (0.431, 0.449, 0.485, 0.51, 0.522)
BUMPER_REAR = [(0, -2.267), (0.4, -2.264), (0.65, -2.258), (0.766, -2.242)]
BUMPER_REAR_CAP = [(0.766, -2.242), (0.821, -2.222), (0.8396, -2.18), (0.84004, -2.109), (0.84, -2.032)]
BUMPER_REAR_Y = (0.506, 0.524, 0.562, 0.586, 0.598)
PLATE_LAMPS = (0.133, 0.066, 0.582)
OVERRIDER_REAR = ((0.413, -0.413), 0.047, -2.288, 0.457, 0.62)
# [p] AR71 [c] decal rolls p234–236 [g] endpoints and heights
STRIPES = [
    dict(versions=["gt-sp"], place=place, height=height, along=along, colour=colour)
    for place, height, along, colour in [
        ("side", [0.24, 0.446], [-2.19, 1.94], "second"),
        ("side", [0.446, 0.456], [-2.19, 1.94], "#f2f2ee"),
        ("side", [0.456, 0.494], [-2.19, 1.94], "second"),
        ("hood", [0.73, 0.95], [0.763, 2.04], "second"),
        ("boot-lid", [0.86, 1.01], [-2.209, -1.795], "second"),
    ]
]
# [p] AR71,10 pressed steel wheel. [g] slot depth and simplified road tyre
SLOTS, SLOT_FROM, SLOT_TO, SPOKE = 8, 0.092, 0.152, 0.04
TYRE_SIDES, TYRE_BLOCKS = 64, 32
# [c] 27 / AR00,13 [g] bar pitch and surround, badges, license brackets
GRILLE_EDGE = (-0.729, 0.729, 0.54, 0.733)
BARS = (0.562, 0.711, 8)

# [g] clearance between the deep draw and the new centre ridge
HOOD_RIM = (0.030, 0.021, 0.046)
HOOD_FRAME_DEPTH = 0.038
# [d] AR13, [p] AR10. Brackets hang below blades. [g] transverse returns
PLATES = [(0.378, 2.051), (0.437, -2.277)]
OVERRIDER_FRONT = ((0.437, -0.437), 0.047, 2.058, 0.373, 0.549)
SKIRT_REAR = [(0, 0.302), (0.4, 0.307), (0.60, 0.321), (0.69, 0.340), (0.75, 0.396), (0.80, 0.464)]
TAIL_TUCK = 1.65
# [g] closing panels behind front wheels
WELL_BACK = (0.640, 0.385, 0.252)
# [g] blend to the measured skin before the lowest belt seal
GLASS_SEAT = (0.795, 0.898, -1.105, 0.763, 0.58)
