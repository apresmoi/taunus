"""How the parts move when the car is taken apart: how far, in metres (x to the driver's side, y up, z forward), and in which step each one leaves, 1 first.

First goes what sits in the doors and beside the rear bench, outwards, all of it in one step and the outermost furthest, so that nothing passes through
its neighbour; and up what hangs from the roof. Then the seats and the bench go up. After that the dashboard comes back into the empty cabin, in lanes
one above the other: panel, switches and instruments on top, then ashtray, cooler, and the console in the middle.
"""
WAYS = {
    **{f"floor-mat-rear-{side}": ((0, .18, 0), 14) for side in ("left", "right")},
    **{f"{part}-{side}": ((0, .18, 0), 14) for part in ("floor-mat-front", "mat-panel", "mat-script") for side in ("left", "right")},
    **{f"{part}-bridge": ((0, .18, 0), 14) for part in ("floor-mat", "mat-panel", "mat-script")},
    # Dashboard
    "dashboard": ((0, 0, -.10), 15), "crash-pad": ((0, .42, -.12), 11), "dash-panel": ((0, .10, -.62), 8),
    "air-vent-left": ((.10, .10, -.72), 7), "air-vent-right": ((-.10, .10, -.72), 7), "vent-panel": ((-.10, .10, -.58), 8), "glovebox-lid": ((-.04, .06, -.52), 9), "glovebox": ((-.04, .06, -.40), 12),
    "ashtray-moulding": ((0, .02, -.36), 10), "ashtray": ((0, .02, -.44), 9), "brake-warning-lamp": ((.04, .03, -.42), 7), "bonnet-release": ((.02, 0, -.42), 7),
    "hazard-switch": ((.02, .10, -.76), 7), "heated-window-switch": ((-.02, .10, -.76), 7), "dash-dimmer": ((.10, .05, -.72), 7), "cigar-lighter": ((0, .12, -.76), 7), "radio": ((-.02, .16, -.80), 7),
    # Instruments, one behind the other
    "instrument-lens": ((0, .12, -.56), 9), "instrument-housing": ((0, .11, -.50), 10),
    **{k: ((0, .10, -.42), 11) for k in ("instrument-needles", "instrument-scales", "speedometer", "fuel-gauge", "temperature-gauge", "tachometer", "indicator-lamp-left", "oil-pressure-lamp", "high-beam-lamp", "charge-lamp", "indicator-lamp-right")},
    "instrument-circuit": ((0, .08, -.33), 13), "instrument-bulbs": ((0, .07, -.26), 14), "instrument-regulator": ((0, .06, -.21), 14), "speedometer-cable": ((.02, .08, .10), 15),
    # Steering column
    "column-cover-upper": ((0, .32, -.86), 7), "column-cover-lower": ((0, -.30, -.46), 7), "light-wiper-stalks": ((-.04, -.16, -.62), 8), "indicator-stalk": ((.08, -.12, -.66), 8),
    "ignition-lock": ((0, -.12, -.50), 9), "ignition-switch": ((.04, -.12, -.36), 10),
    # Behind the dashboard, and elsewhere in the car
    "flasher-unit": ((0, -.10, -.03), 14), "wiper-relay": ((0, -.10, -.03), 14), "heated-window-relay": ((-.16, -.10, -.10), 13), "horn-relay": ((.16, .30, .16), 5),
    "demister-duct-left": ((.08, .30, .02), 13), "demister-duct-right": ((-.08, .30, .02), 13),
    # Air conditioning
    "ac-front-grille": ((0, 0, -.30), 11), "ac-front-panel": ((0, 0, -.22), 12), "ac-housing-lower": ((0, -.06, -.06), 13), "ac-evaporator-core": ((0, 0, -.13), 14),
    "ac-fan-motor": ((0, .015, -.09), 14), "ac-fan-left": ((0, .015, -.09), 14), "ac-fan-right": ((0, .015, -.09), 14), "ac-housing-upper": ((0, .06, .06), 15),
    "ac-expansion-valve": ((.10, 0, -.08), 12), "ac-low-pressure-switch": ((.14, .08, -.06), 11), "ac-hose-ends": ((.16, -.03, -.04), 13), "ac-cabin-liquid-hose": ((0, -.10, -.12), 14), "ac-cabin-suction-hose": ((0, -.06, -.16), 14),
    "ac-control-panel": ((0, .10, -.82), 8), "ac-control-box": ((0, .14, -.50), 9),
    # Console
    "console-socket": ((0, .10, -.86), 8), "oil-pressure-gauge": ((0, .2677, -.50), 8), "voltmeter": ((0, .2677, -.50), 8), "console-front": ((0, .10, -.66), 9), "console": ((0, 0, -.42), 10),
    "gear-lever-boot": ((0, .30, -.62), 6), "handbrake-cover": ((0, .02, -.34), 8), "parcel-tray": ((0, -.14, -.46), 9), "carpet": ((0, -.05, 0), 16),
    # Roof
    "interior-lamp-front": ((0, .60, 0), 1), "interior-lamp-rear": ((0, .85, 0), 1), "inside-mirror": ((0, .62, .10), 1), "inside-mirror-glass": ((0, .62, .04), 1),
    # Rear bench
    "seat-belt-rear-brown": ((0, 1.12, .22), 1), "seat-belt-rear-black": ((0, 1.12, .22), 1), "rear-seat-cushion": ((0, .95, .05), 4), "rear-seat-backrest": ((0, .85, -.10), 5), "rear-shelf": ((0, .62, -.16), 6),
    # Tail
    "number-plate-lamp-left": ((.04, .14, -.90), 2), "number-plate-lamp-right": ((-.04, .14, -.90), 2), "boot-latch": ((0, .60, -.50), 2), "boot-striker": ((0, .22, -.36), 3), "boot-seal": ((0, .34, -.26), 4),
}
# Parts that both sides have; x counts outwards, to the side on which the part sits
BOTH = {
    "front-headrest": ((0, 1.18, 0), 2), "front-seat-backrest": ((0, 1.14, 0), 3), "front-seat-cushion": ((0, 1.12, .24), 4), "front-seat-hinges": ((0, 1.0, 0), 5), "front-seat-rails": ((0, .92, 0), 6),
    "sun-visor": ((0, .55, .45), 1), "grab-handle": ((0, .70, 0), 1), "quarter-window-latch": ((0, .30, -.35), 1),
    # In the door
    "door-mirror-control": ((.26, .04, 0), 1), "window-crank-knob": ((.30, 0, 0), 1), "window-crank": ((.34, 0, 0), 1), "door-armrest": ((.38, 0, 0), 1), "door-rail": ((.42, .02, 0), 1), "door-inside-handle": ((.46, 0, 0), 1), "door-speaker": ((.46, 0, 0), 1),
    "door-trim": ((.52, 0, 0), 1), "window-winder": ((.60, 0, 0), 1), "door-latch": ((.66, 0, 0), 1), "window-channels": ((.74, .04, 0), 1), "door-lock-barrel": ((.80, 0, 0), 1),
    # Round its opening
    "door-hinge-upper": ((.34, 0, 0), 1), "door-hinge-lower": ((.34, 0, 0), 1), "door-striker": ((.50, 0, 0), 1), "door-switch": ((.30, 0, 0), 1), "door-seal": ((.20, 0, 0), 2), "sill-plate": ((.10, .10, 0), 3), "cowl-side-trim": ((-.08, 0, -.05), 12),
    # Beside the rear bench
    "seat-belt-buckle": ((0, .75, 0), 1), "seat-belt-guide": ((.20, 0, 0), 2), "seat-belt-front": ((.20, 0, 0), 2), "seat-belt-reel-cover": ((.28, 0, 0), 1), "seat-belt-reel": ((.34, 0, 0), 1),
    "rear-side-rail": ((.46, .04, 0), 1), "rear-side-trim": ((.42, 0, 0), 1),
}
BOTH["front-seat-backrest-stitching"], BOTH["front-seat-cushion-stitching"] = BOTH["front-seat-backrest"], BOTH["front-seat-cushion"]
WAYS["rear-seat-backrest-stitching"], WAYS["rear-seat-cushion-stitching"] = WAYS["rear-seat-backrest"], WAYS["rear-seat-cushion"]


WAYS["gear-lever-boot-stitching"] = WAYS["gear-lever-boot"]
WAYS["console-socket-contacts"] = WAYS["console-socket"]
WAYS["hazard-switch-sign"] = WAYS["hazard-switch"]
WAYS["heated-window-switch-sign"] = WAYS["heated-window-switch"]
WAYS["cigar-lighter-centre"] = WAYS["cigar-lighter"]


def way_of(key):
    """How far a part moves, and its step."""
    if key in WAYS:
        return WAYS[key]
    name, _, side = key.rpartition("-")
    (x, y, z), step = BOTH[name]
    return (x if side == "left" else -x, y, z), step
