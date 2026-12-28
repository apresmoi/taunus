"""Metres. [d] Ford Argentina manual p71 and AR06, [p] TC1 photos,
[c] parts book, [g] estimates. Shared dimensions retain their original sources.
"""

from pathlib import Path
from runpy import run_path

CARS = Path(__file__).resolve().parents[3]
FOUR = CARS / "1981-ghia-saloon/models/body"
EARLY = CARS / "1975-gt-coupe/models/body"
for folder in (FOUR, EARLY):
    globals().update({k: v for k, v in run_path(str(folder / "measurements.py")).items() if k.isupper()})

PUBLISHED = dict(length=4.346, width=1.700, height=1.339, wheelbase=2.578)  # [d] loaded
# [d] AR06 axle scale, [p] EU03,04,05. [g] crown, screen bow and rear slope.
ROOF_Y = [
    (0.45, 1.225),
    (0.24, 1.309),
    (0.06, 1.329),
    (-0.33, 1.339),
    (-0.64, 1.334),
    (-0.83, 1.321),
    (-0.991, 1.288),
    (-1.134, 1.207),
    (-1.375, 1.032),
    (-1.52, 0.948),
    (-1.77, 0.907),
    (-2.24, 0.867),
]
ROOF_EDGE = [
    (0.45, 0.022, 0.59),
    (0.2, 0.026, 0.599),
    (-0.3, 0.032, 0.604),
    (-0.81, 0.035, 0.612),
    (-1.05, 0.034, 0.625),
    (-1.52, 0.025, 0.659),
]
SCREEN_TOP = [(x, y - 0.014, z + 0.017) for x, y, z in run_path(str(FOUR / "measurements.py"))["SCREEN_TOP"]]
SCREEN_SIDE = SCREEN_SIDE[:-2] + [(0.602, 0.294), (0.588, 0.245), (0.574, 0.184)]
DOOR_PILLAR = DOOR_PILLAR[:6] + [(1.12, 0.341), (1.20, 0.245), (1.261, 0.173)]
PILLAR_ROUND_START, PILLAR_ROUND_Y = 1.217, (1.269, 1.272)
# [p] EU03,04 [d] AR06 [c] 65,76. [g] corner radii and shut lines.
FRONT_DOOR_TOP = [(0.10, 1.275), (-0.08, 1.287), (-0.30, 1.291)]
REAR_DOOR_TOP = [(-0.30, 1.291), (-0.60, 1.286), (-0.775, 1.271), (-0.854, 1.249)]
DOOR_TOP = FRONT_DOOR_TOP + REAR_DOOR_TOP[1:]
DRIP = [
    (0.18, 1.277),
    (-0.10, 1.305),
    (-0.38, 1.308),
    (-0.70, 1.296),
    (-0.882, 1.262),
    (-1.013, 1.173),
    (-1.167, 0.988),
]
CENTRE_SHUT = [(0.315, -0.29), (0.66, -0.308), (0.925, -0.281), (1.291, -0.30)]
DOOR_REAR = [
    (0.25, -0.86),
    (0.315, -0.86),
    (0.49, -0.937),
    (0.66, -1.1),
    (0.81, -1.177),
    (0.956, -1.179),
    (1.096, -1.056),
    (1.21, -0.934),
    (1.249, -0.854),
]
WINDOWS = (
    [(0.528, 0.937), (0.135, 1.247), (-0.07, 1.26), (-0.249, 1.262), (-0.225, 0.925), (0.12, 0.922)],
    [
        (-0.347, 0.928),
        (-0.365, 1.262),
        (-0.637, 1.255),
        (-0.828, 1.226),
        (-0.947, 1.141),
        (-1.087, 0.976),
        (-0.742, 0.944),
    ],
)
RADII = ([0.02, 0.051, 0.09, 0.019, 0.012, 0.12], [0.013, 0.022, 0.18, 0.125, 0.126, 0.032, 0.10])
HANDLE_SHIFT = (0.175, -0.618)
# [p] EU05 [g] rear window perimeter, deck return and hinge seats
REAR_GLASS = [
    (0, -1.006),
    (0.37, -1.015),
    (0.534, -1.045),
    (0.574, -1.094),
    (0.592, -1.18),
    (0.633, -1.39),
    (0.644, -1.46),
]
REAR_GLASS_CORNER = (0.574, -1.094)
REAR_HEATER = (-1.10, -1.408, 9)
BOOT_FRONT_Z = [(0, -1.505), (0.30, -1.501), (0.50, -1.497), (0.651, -1.495)]
BOOT_SIDE_X = [(-1.495, 0.651), (-1.85, 0.66), (-2.13, 0.671), (-2.18, 0.676)]
BOOT_SIDE_END = -2.13
BOOT_HINGE = (1.025, -1.502)
BOOT_SOCKET = (0.833, 0.836, 0.897, -1.565, -1.462)
# [d] AR06 [p] EU04,05,15 [g] cap and trim dimensions
HUBCAP_PROFILE = [(0, 0.026), (0.054, 0.025), (0.092, 0.016), (0.102, 0.006), (0.103, -0.017)]
SIDE_MOULDING = (0.737, 0.013)
TRIM_BADGE_POSITION = (-0.572, 0.76)
STRIPES = []  # the GXL could have a vinyl roof, which is not modelled

# [d] AR06 [p] EU04/05. [g] interpolate the crown into the early lamp top.
SHOULDER_Y = [
    (-2.25, 0.865),
    (-2.05, 0.874),
    (-1.75, 0.896),
    (-1.4, 0.932),
    (-1.14, 0.931),
    (-0.81, 0.901),
    (-0.52, 0.878),
    (0, 0.864),
] + SHOULDER_Y[8:]
# [p] EU05/15 [g] endpoints along each door at the side strip height
MOULDINGS = {
    "front-fender": (1.849, 0.695),
    "front-door": (0.678, -0.296),
    "rear-door": (-0.314, -1.14),
    "rear-fender": (-1.159, -2.112),
}

# [p] EU04/05 [c] 27, 94, 96 [g] sections, lettering extents and offsets
BADGES = {"l": ("L", 0.021), "gxl": ("GXL", 0.078)}
NAMEPLATE = (-0.49, 0.808), (0.235, 0.026, 0.006, 0.002)
WINDOW_INSERT = 0.005, 0.008
FLAP_TRIM = -1.755, -1.769, -1.905, -1.923
GRILLE_RIM = [(0.035, -0.01), (0.035, 0.009), (0.029, 0.014), (0, 0.014)]
GRILLE_INSERT = [(0.025, 0.014), (0.025, 0.016), (0, 0.016)]
BOOT_TRIM = (0.63, 0.85), (0.716, 0.731)
BOOT_TRIM_SECTION = 0.67, 0.002, 0.004
BOOT_CYLINDER = [(0.016, 0), (0.016, 0.011), (0, 0.011)], (0, 0.686, -2.208)
