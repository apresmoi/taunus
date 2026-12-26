"""Lay out the parts for Take apart after running tools/models.py.

Usage: python tools/apart.py [--pictures folder]
On the shared Mac run through tools/heavy --light (about 650 MB).

Writes web/public/models/apart.json. The optional pictures show the units and all
their parts from 38 degrees to the side, 16 degrees above the road. The checks
are at these two stops, not a simulation of every moving part in between.
"""

import argparse
import itertools
import json
import re
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
import trimesh
from scipy.spatial import cKDTree

public = Path(__file__).resolve().parents[1] / "web/public"

# First matching prefix wins. Suggested travel in metres, before making space.
# A * makes a pair, with +X on the left. Numbers at the end are the removal sequence.
UNITS = {
    "body": [
        ("Front wheel *", "(wheel|tyre).*front-*", (1.8, -0.5, 0.6), 1),
        ("Rear wheel *", "(wheel|tyre).*rear-*", (1.8, -0.5, -0.6), 1),
        ("Driver door", "driver-door", (2, 1.5, 0), 1),
        ("Passenger door", "passenger-door", (-2, 1.5, 0), 1),
        ("Hood", "hood", (0, 2.4, 1), 1),
        ("Boot lid", "boot-lid|boot-badges|rear-plate", (0, 2.4, -1), 1),
        ("Nose", "front-panel|headlamp|fog-lamp|indicator|grille|front-bumper|front-plate|lamp-panel", (0, 1.35, 1.7), 2),
        ("Tail", "rear-panel|tail-lamp|rear-bumper|exhaust-tip", (0, 1.35, -1.7), 2),
        ("Wings *", ".*(fender|house|sill|door-frame|drip-rail|side-window)-*|fuel-flap-*", (1.1, 1.9, 0), 2),
        ("Body shell", "roof|cowl|boot-frame|boot-well|engine-bay|windscreen|rear-window|wiper|aerial", (0, 2, 0), 2),
    ],
    "engine": [
        ("Timing drive", "timing|belt|tensioner|.*sprocket|pulley|crankshaft-pulley", (0, 0.1, 2.3), 4),
        ("Cylinder head", "oil-filler|spark|valve|cam|lash|head-|cylinder-head", (0, 0.7, 1.7), 4),
        ("Pistons and rods", "piston|compression|oil-ring|connecting|rod-", (0, 0.35, 1.7), 5),
        ("Oil pump and sump", "oil-p", (0, -0.9, 1.7), 5),
        (
            "Cylinder block",
            "oil-filter|distributor|flywheel|ring-gear|pilot|front-|auxiliary|main-|rear-seal|crankshaft|core-|cylinder-block",
            (0, -0.2, 1.7),
            6,
        ),
    ],
    "accessories": [
        ("Carburettor", "air-filter|carburettor|throttle|automatic", (0.7, 0.8, 1.5), 3),
        (
            "Inlet and oil fittings",
            "oil-filter|dipstick|oil-pressure|temperature|intake|engine-lifting|fuel|pcv|breather|oil-separator",
            (0.9, 0.35, 1.5),
            4,
        ),
        ("Ignition", "distributor|spark|coil|ignition", (0.8, 0.7, 1), 3),
        ("Battery", "battery", (-1.1, 0.6, 1.1), 2),
        ("Alternator", "alternator|voltage", (-1, 0, 2), 3),
        ("Starter", "starter", (-0.7, -0.6, 1.2), 4),
        ("Pumps and belts", "water-|crankshaft|idler|pump-bracket|steering|.*belt", (0, -0.3, 2.5), 3),
        ("AC compressor", "ac-compressor|ac-clutch|ac-pressure", (-0.7, 0.3, 1.9), 3),
        ("AC condenser", "ac-", (-0.8, 0.6, 2.2), 2),
        ("Exhaust manifold", "exhaust", (-0.8, -0.1, 1.4), 4),
        ("Fuses and relays", "fuse|headlamp|horn", (1.25, 0.8, 1), 2),
    ],
    "drivetrain": [
        ("Clutch", "clutch|engine-rear|bell", (0, -0.5, 0.8), 5),
        ("Propeller shaft and handbrake", "handbrake|propshaft", (0, -0.85, 0), 4),
        ("Rear brakes *", "rear-(brake|wheel).*-*", (1.1, -0.5, -0.6), 3),
        ("Rear suspension *", "rear-(upper|lower|spring|shock|bump).*-*", (0.55, -0.9, -0.55), 4),
        ("Rear axle", "rear-|pinion|crown|differential|side-gear|cross-pin|spider|half-shaft|wheel-bearing", (0, -0.5, -0.6), 5),
        ("Gearbox", "gear|input-|reverse-|speedometer|main-shaft|synchro|baulk|fifth|layshaft|selector", (0, -0.55, 0.35), 5),
    ],
    "front": [
        ("Front brakes and hubs *", "front-(brake|caliper|hub|inner|outer|wheel|splash).*-*", (1, -0.5, 0.6), 3),
        ("Front suspension *", "front-(lower|upper|strut|spring|shock|bump|knuckle).*-*", (0.5, -0.65, 0.6), 4),
        ("Steering column", "steering-(wheel|column|intermediate)", (0.6, 0.5, 0.1), 3),
        ("Steering rack", "steering", (0, -0.85, 0.9), 4),
        ("Front crossmember", "front-(crossmember|stabiliser)|crossmember-|engine-mount", (0, -0.5, 0.6), 6),
    ],
    "systems": [
        ("Exhaust", "exhaust", (-0.3, -1.7, 0), 3),
        ("Brake and fuel lines", "brake-(pipe|control|hose)|fuel-(supply|return|filter|hose)", (0.5, -1.45, 0), 3),
        ("Fuel tank", "fuel", (0, -0.65, -1.3), 4),
        ("Brake booster", "brake-(servo(?!-pushrod)|vacuum|master|reservoir)", (1, 0.4, 0.8), 3),
        ("Pedals", "pedal|brake|clutch|accelerator", (0.85, 0.1, 0.3), 4),
        ("Radiator", "radiator|fan|thermostat|overflow", (0, 0.2, 2.8), 2),
        ("Heater", "choke-|heater", (0, 0.55, 0.55), 4),
        ("Wipers and washers", "wiper|washer", (0, 1.3, 0.9), 2),
    ],
    "inside": [
        ("Front seat *", "front-(headrest|seat).*-*", (0.65, 1, 0), 3),
        ("Rear seat and trim", "boot|number-plate|sun-|grab|quarter|inside|interior|rear-seat|rear-shelf|seat-belt-rear", (0, 1, -0.55), 3),
        ("Side trim and doors *", "(rear-side|seat-belt).*-*|(door|window|sill|cowl).*-*", (1.45, 1, 0), 2),
        (
            "Instruments",
            "column|ignition|indicator|light-wiper|flasher|.*relay|instrument|speedometer|fuel-gauge|temperature|tachometer|indicator-lamp|oil-pressure-lamp|high-beam|charge",
            (0.4, 1, 0.3),
            3,
        ),
        ("Cabin AC", "ac-", (-0.55, 0.6, 0.3), 3),
        ("Console", "console|oil-pressure|voltmeter|gear|handbrake|carpet|parcel", (0, 0.5, 0), 4),
        ("Dashboard", "dash|crash|air-vent|vent|glove|ashtray|brake-warning|bonnet|hazard|heated|cigar|radio|demister", (0, 1.05, 0.55), 4),
    ],
    "wiring": [
        ("Rear loom", "loom-(sill|tail|number|tank|rear|speakers|roof)", (-1.6, 0.2, -0.7), 3),
        ("Cabin loom", "loom-(dashboard|column|instruments|dash|console|brake|door)", (-1.6, 0.2, 0), 3),
        ("Front loom", "loom-|added-|earth-|plug-", (-1.6, 0.2, 0.8), 3),
    ],
    "structure": [
        ("Spare wheel", "spare-(tyre|wheel$|wheel-bracket)|jack$|wheel-wrench", (0.65, 0.2, -1.55), 2),
        ("Rails *", "(.*rail|sill|jacking|door-drains).*-*", (0.8, 0, 0), 5),
        (
            "Bulkhead",
            "windscreen|rear-window|rear-side|bulkhead|water|cowl|dashboard|hinge|inner|hood|battery|radiator|front-bumper",
            (0, 0.35, 0.6),
            5,
        ),
        ("Rear frame", "parcel|backrest|quarter|rear-(?!window|side)|floor-boot|spare|exhaust", (0, 0.3, -0.85), 5),
        ("Floor", "floor-|gearbox-|gear-lever|seat-rail|handbrake-", (0, 0, 0), 6),
    ],
}


# Centres in the drawing seen from the driver's side. Keep the engine together,
# the two axles in rows, and leave a strip along the bottom for the long runs.
# fmt: off
POSTER = {
    "cylinder-block": (-3.2, -.15), "cylinder-head": (-3.2, 1.55), "pistons-and-rods": (-3.2, .65),
    "timing-drive": (-3.85, -.05), "oil-pump-and-sump": (-3.2, -.85),
    "gearbox": (-1.45, -.2), "clutch": (-2.35, -.25), "propeller-shaft-and-handbrake": (.2, -.35),
    "rear-axle": (2.65, -.65), "front-crossmember": (-2.6, -1.4),
    "front-wheel-left": (-.25, -1.4), "front-wheel-right": (-4.95, -1.4),
    "front-brakes-and-hubs-left": (-1.05, -1.4), "front-brakes-and-hubs-right": (-4.15, -1.4),
    "front-suspension-left": (-1.85, -1.4), "front-suspension-right": (-3.35, -1.4),
    "rear-wheel-left": (4.95, -.65), "rear-wheel-right": (.35, -.65),
    "rear-brakes-left": (4.15, -.65), "rear-brakes-right": (1.15, -.65),
    "rear-suspension-left": (3.6, -1.3), "rear-suspension-right": (1.7, -1.3),
    "fuel-tank": (4.55, -1.6), "exhaust": (0, -2.1), "brake-and-fuel-lines": (2.8, -2),
    "steering-rack": (-2.55, -2), "steering-column": (-1.5, .7),
    "radiator": (-4.8, .15), "ac-condenser": (-4.6, 1), "ac-compressor": (-4.2, .5),
    "alternator": (-4.4, -.7), "pumps-and-belts": (-4, -.55), "starter": (-2.65, -.7),
    "battery": (-4.8, 1.65), "carburettor": (-3.9, 1.7), "ignition": (-2.55, 1.3),
    "inlet-and-oil-fittings": (-2.6, .65), "exhaust-manifold": (-3.8, .8), "fuses-and-relays": (-2.6, 2),
    "body-shell": (0, 3.3), "wings-left": (3.1, 3.25), "wings-right": (-3.1, 3.25),
    "driver-door": (4.8, 2.75), "passenger-door": (-4.8, 2.75),
    "hood": (-1.95, 3.85), "boot-lid": (2, 3.9), "nose": (-4.35, 3.8), "tail": (4.2, 3.8),
    "side-trim-and-doors-left": (3.9, 1.6), "side-trim-and-doors-right": (-2.4, 2.2),
    "dashboard": (-1.15, 1.85), "instruments": (-1, 1.15), "cabin-ac": (-1.8, 1.4),
    "front-seat-left": (.95, 1.9), "front-seat-right": (0, 1.9), "rear-seat-and-trim": (2.3, 1.8),
    "console": (.5, 1), "brake-booster": (-1.85, .6), "pedals": (-.9, .5),
    "wipers-and-washers": (-1.75, 2.5), "heater": (-1.8, 1.8),
    "floor": (.65, .25), "rails-left": (1.2, -.3), "rails-right": (0, .1),
    "bulkhead": (-1, .9), "rear-frame": (3.1, .4), "spare-wheel": (4.55, .4),
    "front-loom": (-4.1, -2), "cabin-loom": (0, 1), "rear-loom": (3.5, .6),
}


# fmt: on

# Hold the wheels, brakes and hubs on their axle line, even in the full diagram.
AXLES = {"front-crossmember": (0, -1.12, 2), "rear-axle": (0, -1.52, -1.95)}
for side, sign in [("left", 1), ("right", -1)]:
    for item, x in [("front-suspension", 0.55), ("front-brakes-and-hubs", 1.23), ("front-wheel", 1.72)]:
        AXLES[item + "-" + side] = (x * sign, -1.12, 2)
    for item, x in [("rear-brakes", 0.85), ("rear-wheel", 1.50)]:
        AXLES[item + "-" + side] = (x * sign, -1.52, -1.95)


# Follow each circuit from union to union. The breather has a loose end on this car.
ROUTES = """
accelerator-lever accelerator-cable throttle-cable throttle-linkage
fuel-sender fuel-supply-line fuel-pump fuel-hose-pump-to-filter fuel-filter fuel-hose carburettor-cover
fuel-filter fuel-return-line fuel-sender
fuel-tank fuel-filler-neck fuel-filler-seal
oil-separator pcv-hose-lower pcv-valve pcv-hose-upper intake-manifold-fittings
air-filter-housing breather-hose
ignition-coil-top coil-lead distributor-cap
distributor-vacuum-unit distributor-vacuum-hose carburettor-body
distributor-housing ignition-module-cable ignition-coil-top
battery-clamp-positive battery-cable-positive starter-solenoid
battery-clamp-negative battery-cable-negative cylinder-block
ac-compressor ac-discharge-hose ac-condenser ac-condenser-pipe ac-receiver-drier ac-liquid-hose ac-cabin-liquid-hose ac-hose-ends ac-cabin-suction-hose ac-suction-hose ac-compressor
bulkhead clutch-cable clutch-fork
handbrake-lever handbrake-cable rear-brake-back-plate-*
steering-pump-reservoir steering-pressure-hose steering-rack-housing steering-return-hose steering-pump-reservoir
exhaust-headers exhaust-front-flange exhaust-front-pipe exhaust-front-silencer exhaust-middle-pipe exhaust-joint exhaust-rear-pipe exhaust-rear-silencer exhaust-tip
brake-servo-check-valve brake-vacuum-hose intake-manifold-fittings
brake-master-cylinder brake-pipe-front-circuit brake-control-valve
brake-master-cylinder brake-pipe-adapter brake-pipe-rear-circuit brake-control-valve
brake-control-valve brake-pipe-front-* front-brake-hose-* front-caliper-pipe-* front-brake-caliper-*
brake-control-valve brake-pipe-rear brake-hose-rear brake-pipe-axle-left rear-wheel-cylinder-left brake-pipe-axle-cross rear-wheel-cylinder-right
radiator radiator-hose-upper thermostat-housing heater-hose-feed-front heater-pipe-lower heater-hose-feed heater-core
radiator radiator-hose-lower water-pump heater-hose-return-front heater-pipe-upper heater-hose-return heater-core
radiator-cap overflow-hose overflow-tank
heater-hose-feed heater-hose-bypass heater-hose-return
heater-pipe-upper choke-hose-feed automatic-choke choke-hose-return intake-manifold
heater-control heater-control-cables heater-distribution-box
washer-pump washer-hose washer-jet-*
speedometer speedometer-cable speedometer-gear
loom-engine-bay-driver loom-headlamp-relay headlamp-relay-terminals
loom-engine-bay-driver loom-front loom-lamps-left headlamp-left
loom-engine-bay-passenger loom-lamps-right headlamp-right
loom-front loom-horns horn-high
loom-horns horn-low
bulkhead loom-bulkhead loom-engine-bay-passenger
loom-bulkhead loom-heater-fan heater-blower-motor
loom-engine-bay-passenger loom-regulator voltage-regulator
loom-bulkhead loom-starter starter-solenoid
loom-engine-bay-passenger loom-alternator alternator-housing
loom-engine-bay-passenger loom-battery-plus battery-clamp-positive
loom-alternator loom-ac-clutch ac-clutch-coil
loom-ac-clutch ac-pressure-switch
loom-engine-bay-passenger loom-washer-pump washer-pump
loom-bulkhead loom-senders oil-pressure-switch
loom-senders accessories:temperature-gauge
loom-bulkhead loom-coil ignition-coil-top
loom-bulkhead loom-gearbox reverse-light-switch
bulkhead added-cables-coil added-wire-yellow
fuse-box added-fuse-box-wires
bell-housing earth-engine-strap bulkhead
battery-clamp-negative earth-battery-body front-panel
loom-engine-bay-driver plug-bulkhead-a loom-dashboard plug-bulkhead-b loom-engine-bay-driver
loom-dashboard loom-column ignition-switch
loom-dashboard loom-instruments instrument-circuit
loom-dashboard loom-dash-switches hazard-switch
loom-dashboard loom-console radio
loom-dashboard loom-brake-light brake-light-switch
loom-dashboard loom-door-driver door-switch-left
loom-door-driver door-speaker-left
loom-dashboard loom-door-passenger door-switch-right
loom-door-passenger door-speaker-right
loom-dashboard loom-roof-lamps interior-lamp-front
loom-roof-lamps interior-lamp-rear
loom-dashboard loom-sill loom-tail tail-lamp-right
loom-sill tail-lamp-left
loom-tail loom-number-plate number-plate-lamp-*
loom-sill loom-tank-sender fuel-sender
loom-dashboard loom-rear-window rear-window
loom-dashboard loom-speakers rear-shelf
distributor-cap spark-plug-lead-# spark-plug-#
"""

# Joints that matter between assemblies, including where a shaft turns inside its bearing.
JOINTS = """
hood hood-hinge-plates cowl windscreen roof rear-window boot-frame boot-lid
driver-door door-hinge-upper-left hinge-pillar-left
passenger-door door-hinge-upper-right hinge-pillar-right
front-panel radiator-support-top radiator
rear-panel rear-bumper-arms rear-beam
front-fender-* inner-wing-* bulkhead floor-front-*
door-frame-* sill-* sill-inner-* floor-front-*
wheel-front-* front-wheel-studs-* front-hub-* front-knuckle-* front-lower-ball-joint-* front-lower-arm-* front-crossmember
wheel-rear-* rear-brake-drum-* half-shaft-* rear-axle-housing rear-lower-arm-* floor-rear-seat
cylinder-head head-gasket cylinder-block oil-pan
timing-cover front-cover cylinder-block
piston-# piston-pin-# connecting-rod-# rod-bearing-upper-# crankshaft
rod-bolts-# rod-cap-# rod-bearing-lower-# crankshaft
spark-plug-# cylinder-head
air-filter-housing carburettor-cover
carburettor-throttle-body carburettor-base-gasket intake-manifold intake-manifold-gasket cylinder-head
exhaust-headers exhaust-gasket cylinder-head
distributor-housing distributor-gear
battery battery-tray
alternator-housing alternator-bracket cylinder-block
starter-nose bell-housing gearbox-case gearbox-extension propshaft-slip-yoke
ac-compressor ac-compressor-bracket cylinder-block
ac-condenser radiator-support-bottom
water-pump water-pump-gasket cylinder-block
fuse-box bulkhead
flywheel clutch-disc input-shaft
propshaft-joint-rear pinion-flange
steering-column-shaft steering-intermediate-shaft steering-rack
steering-rack-housing front-crossmember engine-mount-* engine-mount-bracket-* cylinder-block
fuel-tank fuel-tank-strap-* floor-boot
brake-servo brake-servo-bracket bulkhead pedal-bracket
heater-case bulkhead
wiper-pivot-* wiper-*
dashboard dashboard-crossmember bulkhead
instrument-housing dash-panel
ac-housing-upper dashboard
console gearbox-tunnel floor-front-*
front-seat-rails-* seat-rail-plates
rear-seat-backrest backrest-panel
spare-wheel spare-wheel-bracket spare-wheel-well
"""


# In mm from the run ends in the groups’ measurements.py files.
TIPS = {
    ("ac-liquid-hose", "ac-cabin-hoses"): (498.8, 647.5, 949.5),
    ("ac-cabin-hoses", "ac-suction-hose"): (536, 705, 981),
    ("ac-liquid-hose", "ac-cabin-liquid-hose"): (498.8, 647.5, 949.5),
    ("ac-cabin-liquid-hose", "ac-hose-ends"): (251, 573.5, 705),
    ("ac-cabin-suction-hose", "ac-suction-hose"): (536, 705, 981),
    ("ac-cabin-suction-hose", "ac-hose-ends"): (250, 585.5, 727),
    ("choke-hose-return", "automatic-choke"): (154, 698, 1188),
    ("choke-hose-return", "intake-manifold"): (165, 596, 1156),
    ("heater-hose-feed-front", "thermostat-housing"): (-87, 706, 1571),
    ("heater-hose-return-front", "water-pump"): (-46, 601.5, 1533.7),
    ("heater-hose-bypass", "heater-hose-feed"): (-242, 622, 1088),
    ("heater-hose-bypass", "heater-hose-return"): (-256, 757, 1100),
    ("choke-hose-feed", "heater-pipe-upper"): (-85, 770, 1150),
    ("choke-hose-feed", "automatic-choke"): (112.3, 755, 1165),
    ("breather-hose", "air-filter-housing"): (94.1, 774.7, 1450.8),
    ("pcv-hose-lower", "pcv-valve"): (317.8, 650.1, 1331),
    ("pcv-hose-upper", "pcv-valve"): (324.5, 661, 1329.6),
    ("pcv-hose-upper", "intake-manifold-fittings"): (291.4, 657.7, 1240),
    ("pcv-hoses", "intake-manifold-fittings"): (291.4, 657.7, 1240),
    ("clutch-cable", "bulkhead"): (437, 603, 1002),
    ("earth-battery-body", "front-panel"): (-446, 660, 1740),
    ("earth-engine-strap", "bulkhead"): (-202, 482, 973),
    ("loom-bulkhead", "bulkhead"): (262, 775, 928),
    ("loom-starter", "loom-bulkhead"): (-300, 609, 1032),
    ("loom-coil", "loom-bulkhead"): (332, 824, 883),
    ("loom-brake-light", "loom-dashboard"): (362, 727, 698),
    ("loom-rear-window", "loom-dashboard"): (570, 727, 698),
    ("loom-tank-sender", "loom-sill"): (644, 664, -1420),
    ("loom-tank-sender", "fuel-sender"): (-331, 392, -1481),
    ("loom-tail", "tail-lamp-right"): (-758, 748, -2092),
    ("loom-sill", "tail-lamp-left"): (758, 748, -2092),
    ("loom-console", "radio"): (-18, 812, 681),
    ("heater-hose-feed", "heater-core"): (-262, 672, 1080),
    ("heater-hose-return", "heater-core"): (-279, 826, 1085),
    ("radiator-hose-upper", "radiator"): (-187, 742, 1716),
    ("radiator-hose-lower", "water-pump"): (-89, 480, 1549),
    ("radiator-hose-upper", "thermostat-housing"): (-44, 725, 1599),
    ("radiator-hose-lower", "radiator"): (155, 297, 1732),
}


for side, sign in [("left", 1), ("right", -1)]:
    TIPS["brake-pipe-front-" + side, "front-brake-hose-" + side] = (525 * sign, 492, 1172)
    TIPS["front-brake-hose-" + side, "front-caliper-pipe-" + side] = (598 * sign, 290, 1150)
    TIPS["front-caliper-pipe-" + side, "front-brake-caliper-" + side] = (635 * sign, 315.7, 1190)


azimuth, elevation = np.radians([38, 16])
right = np.array([np.cos(azimuth), 0, -np.sin(azimuth)])
back = np.array([np.sin(azimuth) * np.cos(elevation), np.sin(elevation), np.cos(azimuth) * np.cos(elevation)])
view = np.array([right, np.cross(back, right)])
scale = 200  # 5 mm per pixel


def unit_for(group, node):
    if node == "fuel-flap":
        node += "-right"
    for name, pattern, travel, step in UNITS[group]:
        for side, sign in [("left", 1), ("right", -1)]:
            if re.match(pattern.replace("-*", "-" + side), node):
                return name.replace("*", side), np.array(travel, float) * [sign, 1, 1], step
    return None


def title(name):
    for side, where in [("left", "driver's side"), ("right", "passenger's side")]:
        if name.endswith(" " + side):
            name = name.removesuffix(" " + side) + ", " + where
    replacements = {
        "Driver door": "Driver's door",
        "Passenger door": "Passenger's door",
        "Front loom": "Wiring, front",
        "Rear loom": "Wiring, rear",
        "Cabin loom": "Wiring, cabin",
        "Cabin AC": "Cabin A/C",
        "Nose": "Front panel and lamps",
        "Tail": "Rear panel and lamps",
    }
    return replacements.get(name, name).replace("AC ", "A/C ").replace("Side trim and doors", "Door fittings and trim")


def vector(v):
    return v.round(5).tolist()


def silhouette(meshes, shift=None, distance=None, rate=scale):
    points = []
    for v, f in meshes:
        if shift is not None:
            v = v + shift
            v = v * (distance / (distance - v @ back))[:, None]
        points.append(np.rint(v @ view.T * rate).astype(np.int32))
    low = np.min([v.min(0) for v in points], 0)
    high = np.max([v.max(0) for v in points], 0)
    mask = np.zeros(tuple((high - low + 1)[::-1]), np.uint8)
    for xy, (_, faces) in zip(points, meshes):
        for triangle in (xy - low)[faces]:
            cv2.fillConvexPoly(mask, triangle, 1)
    return low, mask


def read():
    models = json.loads((public / "models/models.json").read_text())
    units, parts = {}, {}
    for group in UNITS:
        file = next(g["file"] for g in models["groups"] if g["id"] == group)
        scene = trimesh.load_scene(public / file, process=False)
        entries = {p["node"]: p for p in models["parts"] if p["group"] == group}
        meshes = defaultdict(list)
        # A door can own several meshes as well as a separately moving window.
        for child in sorted(scene.graph.nodes_geometry):
            transform, geometry = scene.graph[child]
            node = child
            while node not in entries:
                node = scene.graph.transforms.parents[node]
            mesh = scene.geometry[geometry]
            vertices = trimesh.transform_points(mesh.vertices, transform)
            meshes[node].append((vertices, mesh.faces))
        missing = []
        for node, entry in entries.items():
            match = unit_for(group, node)
            uid = None
            if match:
                name, travel, step = match
                uid = name.lower().replace(" ", "-")
                units.setdefault(
                    uid,
                    {
                        "id": uid,
                        "group": group,
                        "name": title(name),
                        "offset": vector(travel),
                        "alone": vector(travel * 0.5),
                        "order": (step - 1) / 5,
                    },
                )
            else:
                missing.append(group + ":" + node)
            vertices = np.vstack([v for v, f in meshes[node]])
            lo, hi = vertices.min(0), vertices.max(0)
            key = group + ":" + node
            origin, mask = silhouette(meshes[node])
            sample = vertices[:: max(1, len(vertices) // 900)].copy()
            triangles = [(v.astype(np.float32), f.astype(np.int32)) for v, f in meshes[node]]
            parts[key] = {
                "meshes": triangles,
                "origin": origin,
                "mask": mask,
                "points": sample,
                "unit": uid,
                "node": node,
                "group": group,
                "lo": lo,
                "hi": hi,
                "center": (lo + hi) / 2,
                "explode": np.array(entry["explode"]),
                "step": entry["step"],
                "stand": entry.get("standIn", False),
            }
        del scene, meshes
        if missing:
            known = [p for p in parts.values() if p["group"] == group and p["unit"] and not p["stand"]]
            cloud = np.vstack([p["points"] for p in known])
            owners = np.repeat([p["unit"] for p in known], [len(p["points"]) for p in known])
            tree = cKDTree(cloud)
            for key in missing:
                d, i = tree.query(parts[key]["points"])
                names, votes = np.unique(owners[i], return_inverse=True)
                uid = names[np.bincount(votes, weights=1 / (d + 0.003) ** 2).argmax()]
                parts[key]["unit"] = str(uid)
                print(f"No rule for {key}. Assigned to {uid} by surface proximity.")
    return list(units.values()), parts


def save(units, parts, links):
    data = {"units": units, "parts": {k: {f: p[f] for f in ("unit", "offset", "order")} for k, p in parts.items()}, "links": links}
    (public / "models/apart.json").write_text(json.dumps(data) + "\n")


def stamp(sheet, origin, mask):
    x, y = origin
    h, w = mask.shape
    region = sheet[y : y + h, x : x + w]
    np.maximum(region, mask, out=region)


def combine(images):
    low = np.min([a for a, m in images], 0)
    high = np.max([a + m.shape[::-1] for a, m in images], 0)
    sheet = np.zeros(tuple((high - low)[::-1]), np.uint8)
    for a, m in images:
        stamp(sheet, a - low, m)
    return low, sheet


def overlap(sheet, mask):
    # Cross correlation counts common pixels for every translation.
    return cv2.matchTemplate(sheet, mask, cv2.TM_CCORR)


def aim(p):
    node = p["node"]
    travel = p["explode"].copy().astype(float)
    if p["unit"] == "pistons-and-rods" and re.search(r"-[1-4]$", node):
        levels = {
            "compression-ring": 0.29,
            "compression-ring-second": 0.24,
            "oil-ring": 0.19,
            "piston": 0.10,
            "piston-pin": 0.025,
            "connecting-rod": -0.08,
            "rod-bearing-upper": -0.15,
            "rod-bearing-lower": -0.20,
            "rod-cap": -0.24,
            "rod-bolts": -0.28,
        }
        travel = np.array([0, levels.get(node[:-2], 0), (2.5 - int(node[-1])) * 0.105])
    elif p["unit"] == "cylinder-head":
        if re.search(r"-(exhaust|intake)-[1-4]$", node):
            # Two banks of four columns. Keep the spring, seal and keepers on the valve.
            side = -1 if "exhaust" in node else 1
            row = {
                "valve": 0.615,
                "valve-stem-seal": 0.72,
                "valve-spring": 0.78,
                "valve-spring-retainer": 0.835,
                "valve-keepers": 0.875,
                "lash-adjuster": 0.945,
                "cam-follower": 1.025,
            }
            column = side * 2 + int(node[-1]) - 2.5
            target = np.array([-0.79 + 0.105 * column, row.get(node.rsplit("-", 2)[0], 0.615)])
            travel = np.array([side * 0.20, target[1] - 0.4, 0])
            travel += (target - view @ (p["center"] + travel)) @ view
        elif node == "head-bolts":
            travel = np.array([0.44, 0.15, -0.04])
        elif node.startswith("camshaft"):
            travel = np.array([-0.54, 0.10 if node == "camshaft" else 0.24, 0.08])
        elif node in ("valve-cover", "valve-cover-gasket", "oil-filler-cap"):
            travel = np.array([0, {"valve-cover": 0.84, "valve-cover-gasket": 0.76, "oil-filler-cap": 0.93}[node], 0])
        elif node.startswith("spark"):
            travel = np.array([-0.2, 0, 0])
        else:
            travel -= [-0.009, 0.42, -0.027]
            travel[1] *= 1.9

    elif p["unit"] == "gearbox" and not node.startswith("gear-lev") and node != "gear-knob":
        travel -= [0, 0, -0.76]
    elif re.match("wheel|tyre", node) and p["group"] == "body":
        x = 0.37 if node.startswith("tyre") else 0.68 if "nuts" in node else -0.04
        travel = np.array([x if node.endswith("left") else -x, 0, 0])
    elif re.match("front-(hub|inner|outer|wheel|brake-disc|splash)", node):
        travel[0] -= 0.75 if node.endswith("left") else -0.75
    else:
        travel *= 0.55
    return travel


def spread(members):
    """Fit each outline near its suggested place. A sideways correction costs
    more than further travel along the preferred axis. Start with the big parts.
    """
    placed = []

    def priority(p):
        column = p["group"] == "engine" and re.search(r"-(intake|exhaust)-[1-4]$", p["node"])
        return (not column, -int(p["mask"].sum()))

    for p in sorted(members, key=priority):
        target = aim(p)
        mask = p["mask"]
        start = p["origin"] + np.rint(view @ target * scale).astype(int)
        gap = int(np.clip(max(mask.shape) * 0.05, 3, 9))
        best = np.zeros(2, int)
        if placed:
            corner, sheet = combine(placed)
            occupied = cv2.dilate(np.pad(sheet, gap), np.ones((2 * gap + 1,) * 2, np.uint8))
            corner -= gap
            radius = max(25, int(max(mask.shape) * 0.28))
            while True:
                field = np.zeros(np.array(mask.shape) + 2 * radius, np.uint8)
                x, y = corner - start + radius
                w, h = occupied.shape[::-1]
                left, top = max(0, x), max(0, y)
                right, bottom = min(x + w, field.shape[1]), min(y + h, field.shape[0])
                if left >= right or top >= bottom:
                    break
                field[top:bottom, left:right] = occupied[top - y : bottom - y, left - x : right - x]
                dy, dx = np.where(overlap(field, mask) < 0.5)
                if len(dx):
                    dx, dy = dx - radius, dy - radius
                    axis = view @ target
                    cost = dx**2 + dy**2 + 2 * (dx * axis[1] - dy * axis[0]) ** 2 / (0.001 + axis @ axis)
                    i = np.argmin(cost)
                    best = np.array([dx[i], dy[i]])
                    break
                radius *= 2
        placed.append((start + best, mask))
        p["offset"] = vector(target + (start + best - p["origin"] - view @ target * scale) @ view / scale)
    first = min(p["step"] for p in members)
    last = max(p["step"] for p in members)
    for p in members:
        p["order"] = round((p["step"] - first) / max(1, last - first), 4)


def picture(members, opened):
    images = [(p["origin"] + np.rint(view @ p["offset"] * scale).astype(int) * opened, p["mask"]) for p in members]
    origin, mask = combine(images)
    return np.rint(origin / 4).astype(int), cv2.resize(mask * 255, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA).clip(0, 1)


def poster(items, parts):
    rate = scale // 4
    half = 7 * rate
    sheet = np.zeros((2 * half, 2 * half), np.uint8)
    middle = np.zeros_like(sheet)
    by_id = {u["id"]: (u, a, m, b, c, goal) for u, a, m, b, c, goal in items}
    for uid in sorted(by_id, key=lambda name: (name not in AXLES, list(POSTER).index(name))):
        center = POSTER[uid]
        u, a, mask, b, closed, goal = by_id[uid]
        h, w = mask.shape
        target = half + np.array(center) * rate - [w / 2, h / 2]
        y, x = np.ogrid[: 2 * half - h + 1, : 2 * half - w + 1]
        cost = ((x - target[0]) ** 2 + (y - target[1]) ** 2) / rate**2
        dx = np.maximum(0, abs(x + w / 2 - half) + w / 2 - rate * 5.05)
        dy = np.maximum(0, abs(y + h / 2 - half - rate) + h / 2 - rate * 2.85)
        cost += 28 * (dx**2 + dy**2) / rate**2
        hit = overlap(sheet, mask)
        mid = overlap(middle, closed)
        x0, y0 = b - a
        bad = np.pad(mid, half, constant_values=closed.sum())[half + y0 : half + y0 + cost.shape[0], half + x0 : half + x0 + cost.shape[1]]
        cost += 6 * hit / mask.sum() + 1.5 * bad / closed.sum()
        cost += 0.09 * (hit > 0.5) + 0.05 * (bad > 0.5)
        y, x = np.unravel_index(cost.argmin(), cost.shape)
        delta = np.array([x, y]) - half - a
        members = [p for p in parts.values() if p["unit"] == uid and not p["stand"]]
        home = np.mean([p["center"] for p in members], 0)
        travel = delta / rate @ view
        depth = np.clip((home + goal) @ back * 0.32, -0.85, 1.3)
        travel += (depth - home @ back) * back
        if uid in AXLES:
            travel = np.array(AXLES[uid])
            delta = np.rint(view @ travel * rate).astype(int)
        u["offset"] = vector(travel)
        stamp(sheet, a + half + delta, mask)
        stamp(middle, b + half + delta, closed)


def arrange(units, parts, group):
    """Pack both slider stops at once. In the small drawings there is room to
    keep even the outlines clear. For the whole car we can use depth as well.
    """
    items = []
    for u in units:
        if group and u["group"] != group:
            continue
        members = [p for p in parts.values() if p["unit"] == u["id"] and (group or not p["stand"])]
        a, mask = picture(members, True)
        b, closed = picture(members, False)
        goal = np.array(u["alone"]) * 2
        if group:
            goal *= 0.48
            if group == "engine":
                goal -= [0, 0, 0.82]
        items.append((u, a, mask, b, closed, goal))
    if not group:
        return poster(items, parts)
    rate = scale // 4
    half = 5 * rate
    sheet = np.zeros((2 * half, 2 * half), np.uint8)
    middle = np.zeros_like(sheet)
    for u, a, mask, b, closed, goal in sorted(items, key=lambda item: -int(item[2].sum())):
        h, w = mask.shape
        destination = a + half + view @ goal * rate
        y, x = np.ogrid[: sheet.shape[0] - h + 1, : sheet.shape[1] - w + 1]
        cost = ((x - destination[0]) ** 2 + (y - destination[1]) ** 2) / rate**2
        hit = overlap(sheet, mask)
        cost[hit > 0.5] = np.inf
        mid = overlap(middle, closed)
        x0, y0 = b - a
        bad = np.pad(mid, ((half, half), (half, half)), constant_values=1)[
            half + y0 : half + y0 + cost.shape[0], half + x0 : half + x0 + cost.shape[1]
        ]
        cost[bad > 0.5] = np.inf
        if not np.isfinite(cost).any():
            raise ValueError(u["id"])
        y, x = np.unravel_index(cost.argmin(), cost.shape)
        delta = np.array([x, y]) - half - a
        travel = goal + (delta / rate - view @ goal) @ view
        u["alone"] = vector(travel)
        stamp(sheet, a + half + delta, mask)
        stamp(middle, b + half + delta, closed)


def layout(units, parts):
    for u in units:
        spread([p for p in parts.values() if p["unit"] == u["id"]])
    for group in [None, *UNITS]:
        arrange(units, parts, group)
        separate(units, parts, group)
    # Clearing the view can put a long rail far out in depth. Keep the most
    # compact of the last passes, allowing a little more width at the wheels.
    trials = []
    for _ in range(4):
        refine(units, parts)
        separate(units, parts, None)
        places = {u["id"]: u["offset"] for u in units}
        ends = [p[edge] + p["offset"] + places[p["unit"]] for p in parts.values() if not p["stand"] for edge in ("lo", "hi")]
        size = np.ptp(ends, axis=0)
        trials.append((np.linalg.norm(np.maximum(0, size - [6.3, 5.65, 9])), places))
    _, best = min(trials[1:], key=lambda t: t[0])
    for u in units:
        u["offset"] = best[u["id"]]
    uncover(units, parts)
    sequence(units, parts)


def sequence(units, parts):
    """Start a neighbouring part before the one being removed reaches it.

    Sweep each box after its unit is off. Where two boxes are already fitted
    together, keep the manual's removal order. The viewer spends 45% of a
    stage moving, easing in and out cubically.
    """
    by_id = {u["id"]: u for u in units}
    index = {key: i for i, key in enumerate(parts)}
    edges = {}
    for group in [None, *UNITS]:
        shown = [k for k, p in parts.items() if (p["group"] == group if group else not p["stand"])]
        members = [parts[k] for k in shown]
        travel = np.array([by_id[p["unit"]]["alone" if group else "offset"] for p in members])
        lo, hi = (np.array([p[f] for p in members]) + travel for f in ["lo", "hi"])
        for i, p in enumerate(members):
            move = np.array(p["offset"])
            inverse = 1 / np.where(abs(move) > 1.0e-8, move, 1.0e-10)
            first, last = (lo - hi[i]) * inverse, (hi - lo[i]) * inverse
            enter = np.minimum(first, last).max(1)
            leave = np.maximum(first, last).min(1)
            for j in np.flatnonzero((enter > 0) & (enter < 1) & (leave > enter)):
                t = enter[j]
                delay = (0.5 * (2 * t) ** (1 / 3) if t < 0.5 else 1 - 0.5 * (2 - 2 * t) ** (1 / 3)) * 0.45 / 0.55
                edge = index[shown[i]], index[shown[j]]
                edges[edge] = min(edges.get(edge, 1), delay)
    if edges:
        order = np.array([p["order"] for p in parts.values()])
        a, b = np.array(list(edges)).T
        delay = np.array(list(edges.values()))
        while True:
            previous = order.copy()
            np.minimum.at(order, b, previous[a] + delay)
            if np.array_equal(order, previous):
                break
        for p, start in zip(parts.values(), order):
            p["order"] = round(float(start), 4)


def connections(parts):
    keys = {p["node"]: k for k, p in parts.items() if not p["stand"]}
    keys.update({k: k for k in parts})
    trees = {k: cKDTree(p["points"]) for k, p in parts.items()}
    links, joined, between = [], set(), set()
    parent = {k: k for k in parts}

    def root(k):
        while parent[k] != k:
            k = parent[k]
        return k

    def contact(a, b):
        pts = parts[a]["points"]
        d, i = trees[b].query(pts)
        j = d.argmin()
        return d[j], (pts[j] + parts[b]["points"][i[j]]) / 2

    def hose(k):
        if parts[k]["node"] in ("brake-pipe-adapter", "ac-hose-ends"):
            return False
        return re.search(r"(^loom-|^earth-|^added-|-(hose|hoses|pipe|cables?|line|lead|neck)\b)", parts[k]["node"])

    def join(a, b, kind, at=None):
        pair = frozenset((a, b))
        if pair in joined:
            return
        joined.add(pair)
        if kind == "fit" and re.search("bolt|screw|nut|stud", a + b):
            kind = "bolt"
        if kind == "hose" and not hose(a) and not hose(b):
            kind = "fit"
        if kind == "hose":
            if not hose(a) or (hose(b) and a.startswith("wiring:loom-")):
                a, b = b, a
        elif kind == "bolt":
            if not re.search("bolt|screw|nut|stud", a):
                a, b = b, a
        elif (parts[a]["step"], np.prod(parts[a]["hi"] - parts[a]["lo"])) > (parts[b]["step"], np.prod(parts[b]["hi"] - parts[b]["lo"])):
            a, b = b, a
        if at is None:
            _, at = contact(a, b)
        if kind == "hose":
            # End of a modelled run, even where the terminal itself isn't modelled.
            names = (parts[a]["node"], parts[b]["node"])
            tip = TIPS.get(names) or TIPS.get(names[::-1])
            if tip:
                at = np.array(tip) / 1000
        link = {"parts": [a, b], "at": vector(at), "kind": kind}
        units = frozenset((parts[a]["unit"], parts[b]["unit"]))
        if len(units) == 1:
            parent[root(a)] = root(b)
        elif units not in between:
            link["units"] = True
            between.add(units)
        links.append(link)
        if kind == "hose" and hose(b):
            # Two hoses share a union. Either one can be selected on its own.
            links.append({"parts": [b, a], "kind": "hose", "at": link["at"]})

    routes = ROUTES
    if "pcv-hoses" in keys:
        routes = routes.replace("pcv-hose-lower", "pcv-hoses").replace("pcv-hose-upper", "pcv-hoses")
    if "ac-cabin-hoses" in keys:
        routes = routes.replace("ac-cabin-liquid-hose", "ac-cabin-hoses").replace("ac-cabin-suction-hose", "ac-cabin-hoses")
    for table, kind in [(JOINTS, "fit"), (routes, "hose")]:
        for line in table.strip().splitlines():
            sides = ["left", "right"] if "*" in line else ["1", "2", "3", "4"] if "#" in line else [""]
            for side in sides:
                nodes = [keys.get(n) for n in line.replace("*", side).replace("#", side).split()]
                if None in nodes:
                    print("Check connection:", line)
                for a, b in itertools.pairwise(nodes):
                    if a and b:
                        join(a, b, kind)

    # Within a unit, join neighbouring surfaces until all the pieces are connected.
    # A stand-in can hang from a part but nothing on the public car should hang from it.
    for uid in sorted({p["unit"] for p in parts.values()}):
        members = [k for k, p in parts.items() if p["unit"] == uid]
        edges = []
        for i, a in enumerate(members):
            p = parts[a]
            for b in members[:i]:
                q = parts[b]
                gap = np.maximum(0, np.maximum(p["lo"] - q["hi"], q["lo"] - p["hi"]))
                edges.append((np.linalg.norm(gap), a, b))
        candidates = []
        for gap, a, b in sorted(edges):
            if root(a) == root(b):
                continue
            if gap > 0.04:
                continue
            distance, at = contact(a, b)
            cost = distance + 0.004 * np.linalg.norm(parts[a]["center"] - parts[b]["center"])
            candidates.append((cost, a, b, at))
        for _, a, b, at in sorted(candidates) + [(d, a, b, None) for d, a, b in sorted(edges)]:
            if root(a) == root(b) or parts[a]["stand"] or parts[b]["stand"]:
                continue
            if hose(a) and hose(b) and not re.search("clamp|bracket|comb|guide|clip", a + b):
                continue
            join(a, b, "fit", at)
        for a in members:
            if parts[a]["stand"]:
                _, b, at = min((d, b, at) for b in members if not parts[b]["stand"] for d, at in [contact(a, b)])
                join(a, b, "fit", at)
    return links


def conflicts(units, parts, group, opened):
    """For parts whose outlines cross, how far along the line of sight can their
    units move before their boxes meet? The camera faces all three positive axes.
    """
    where = {u["id"]: np.array(u["alone" if group else "offset"]) for u in units}
    shown = [p for p in parts.values() if (p["group"] == group if group else not p["stand"])]
    shifts = np.array([where[p["unit"]] + np.array(p["offset"]) * opened for p in shown])
    low = np.array([p["lo"] for p in shown]) + shifts
    high = np.array([p["hi"] for p in shown]) + shifts
    start = np.array([p["origin"] for p in shown]) + np.rint(shifts @ view.T * scale).astype(int)
    end = start + np.array([p["mask"].shape[::-1] for p in shown])
    margin = 3
    for i, p in enumerate(shown):
        possible = ((start[:i] < end[i] + margin) & (end[:i] + margin > start[i])).all(1)
        mask = cv2.dilate(np.pad(p["mask"], margin), np.ones((2 * margin + 1,) * 2, np.uint8))
        for j in np.flatnonzero(possible):
            q = shown[j]
            if not opened and p["unit"] == q["unit"]:
                continue
            a = np.maximum(start[i] - margin, start[j])
            b = np.minimum(end[i] + margin, end[j])
            x, y = a - start[i] + margin
            s, t = a - start[j]
            w, h = b - a
            if not np.any(mask[y : y + h, x : x + w] & q["mask"][t : t + h, s : s + w]):
                continue
            lower = np.max((low[j] - high[i] - 0.025) / back)
            upper = np.min((high[j] - low[i] + 0.025) / back)
            if lower < upper:
                yield p["unit"], q["unit"], lower, upper


def separate(units, parts, group):
    field = "alone" if group else "offset"
    active = {u["id"]: u for u in units if not group or u["group"] == group}
    limits = defaultdict(list)
    for opened in (False, True):
        for a, b, low, high in conflicts(units, parts, group, opened):
            if a != b:
                limits[a].append((b, low, high))
                limits[b].append((a, -high, -low))
    # A long pipe can end up far from home if it is fitted last. Try the
    # widest and the most constrained units first and keep the tighter fit.
    values = np.arange(-600, 601) * 0.01
    costs, widths = {}, {}
    for uid, u in active.items():
        ps = [p for p in parts.values() if p["unit"] == uid and (group or not p["stand"])]
        lo = np.min([p["lo"] + p["offset"] for p in ps], 0) + u[field]
        hi = np.max([p["hi"] + p["offset"] for p in ps], 0) + u[field]
        widths[uid] = np.linalg.norm(hi - lo)
        costs[uid] = values**2
        if not group and uid not in AXLES:
            shifts = values[:, None] * back
            excess = np.maximum(0, hi + shifts - [2.8, 3.68, 4.45]) ** 2 + np.maximum(0, [-2.8, -1.9, -4.45] - lo - shifts) ** 2
            costs[uid] += 65 * excess.sum(1)
            if uid.endswith(("-left", "-right")):
                side = 1 if uid.endswith("-left") else -1
                costs[uid] += 6 * np.maximum(0, -side * (u[field][0] + shifts[:, 0])) ** 2

    def fit(order):
        moves, penalty = {}, 0
        for uid in sorted(active, key=lambda uid: (uid not in AXLES, order(uid))):
            score = costs[uid].copy()
            for other, low, high in limits[uid]:
                if other in moves:
                    score[(values > low + moves[other]) & (values < high + moves[other])] = np.inf
            best = score.argmin()
            penalty += score[best]
            moves[uid] = values[best]
        return penalty, moves

    orders = [lambda uid: -len(limits[uid]), lambda uid: -widths[uid], lambda uid: -costs[uid].min(), lambda uid: len(limits[uid])]
    penalty, moves = min((fit(order) for order in orders), key=lambda result: result[0])
    if not group:
        # Give the worst outlier first choice of depth, then fit the rest around it.
        first = []
        for _ in range(5):
            remaining = [k for k in active if k not in first and k not in AXLES]
            if not remaining:
                break
            worst = max(remaining, key=lambda k: costs[k][round(moves[k] * 100) + 600])
            first.append(worst)
            trial = fit(lambda k: first.index(k) if k in first else 10 - widths[k])
            if trial[0] < penalty:
                penalty, moves = trial
    if not np.isfinite(penalty):
        raise ValueError("Cannot clear all the parts in " + (group or "car"))
    for uid, move in moves.items():
        active[uid][field] = vector(active[uid][field] + move * back)


def refine(units, parts):
    """Let units slide a little in the picture to uncover small parts lost to perspective."""
    rate = scale // 4
    half = rate * 10
    sheets = [np.zeros((2 * half, 2 * half), np.float32) for _ in range(2)]
    tiles = {}
    for u in units:
        uid = u["id"]
        members = [p for p in parts.values() if p["unit"] == uid and not p["stand"]]
        origin = np.array(u["offset"]) - [0, 1, 0]
        for opened, sheet in enumerate(sheets):
            images = []
            for p in members:
                shift = origin + opened * np.array(p["offset"])
                if max(p["mask"].shape) > scale * 0.45:
                    corner, mask = silhouette(p["meshes"], shift, 12, rate)
                    weight = int(np.clip(50 / np.sqrt(max(1, mask.sum())), 1, 20))
                    images.append((corner, mask * weight))
                    continue
                factor = 12 / (12 - back @ (p["center"] + shift))
                corner = np.rint((p["origin"] / scale + view @ shift) * factor * rate).astype(int)
                size = np.maximum(1, np.rint(np.array(p["mask"].shape[::-1]) * factor / 4)).astype(int)
                mask = cv2.resize(p["mask"] * 255, tuple(size), interpolation=cv2.INTER_AREA).clip(0, 1)
                weight = int(np.clip(50 / np.sqrt(max(1, mask.sum())), 1, 20))
                images.append((corner, mask * weight))
            corner, tile = combine(images)
            tiles[uid, opened] = corner + half, tile.astype(np.float32)
            x, y = corner + half
            h, w = tile.shape
            sheet[y : y + h, x : x + w] += tile
    radius = 23
    dy, dx = np.mgrid[-radius : radius + 1, -radius : radius + 1]
    for u in units:
        uid = u["id"]
        if uid in AXLES:
            continue
        cost = (dx**2 + dy**2) / rate**2
        for opened, sheet in enumerate(sheets):
            (x, y), tile = tiles[uid, opened]
            h, w = tile.shape
            sheet[y : y + h, x : x + w] -= tile
            field = sheet[y - radius : y + h + radius, x - radius : x + w + radius]
            hit = overlap(field, tile)
            cost += (1 if not opened else 4) * hit / tile.sum()
        ps = [p for p in parts.values() if p["unit"] == uid and not p["stand"]]
        lo = np.min([p["lo"] + p["offset"] for p in ps], 0) + u["offset"]
        hi = np.max([p["hi"] + p["offset"] for p in ps], 0) + u["offset"]
        shifts = np.stack([dx, dy], 2) @ view / rate
        cost += 26 * (np.maximum(0, hi + shifts - [2.8, 3.7, 4.45]) ** 2 + np.maximum(0, [-2.8, -1.85, -4.45] - lo - shifts) ** 2).sum(2)
        goal = POSTER[uid]
        error = (np.array([x + w / 2, y + h / 2]) - half) / rate - goal + [0, 1]
        cost += 0.28 * ((dx / rate + error[0]) ** 2 + (dy / rate + error[1]) ** 2)
        cost += 12 * (
            (np.maximum(abs(x + w / 2 - half + dx) + w / 2 - 5.6 * rate, 0) / rate) ** 2
            + (np.maximum(abs(y + h / 2 - half + dy) + h / 2 - 3.25 * rate, 0) / rate) ** 2
        )
        j, i = np.unravel_index(cost.argmin(), cost.shape)
        delta = np.array([i, j]) - radius
        u["offset"] = vector(u["offset"] + delta @ view / rate)
        for opened, sheet in enumerate(sheets):
            corner, tile = tiles[uid, opened]
            x, y = corner + delta
            h, w = tile.shape
            sheet[y : y + h, x : x + w] += tile


def uncover(units, parts):
    """Move small details out from behind a panel if there is room in both drawings.

    In addition to the two perspective views, reserve each orthogonal footprint.
    That way a correction here cannot introduce a new collision in space.
    """
    positions = {u["id"]: u for u in units}
    radius = 32
    pad = 2 * radius
    dy, dx = np.mgrid[-radius : radius + 1, -radius : radius + 1]

    def sheets(group):
        field = "alone" if group else "offset"
        offsets = {
            k: np.array(positions[p["unit"]][field]) + p["offset"] for k, p in parts.items() if (p["group"] == group if group else not p["stand"])
        }
        lo = np.min([parts[k]["lo"] + v for k, v in offsets.items()], 0)
        hi = np.max([parts[k]["hi"] + v for k, v in offsets.items()], 0)
        distance = 0.9 * np.linalg.norm(hi - lo)
        result = []
        for perspective in [False, True]:
            images = {}
            for k, v in offsets.items():
                p = parts[k]
                if perspective:
                    a, mask = silhouette(p["meshes"], v - (hi + lo) / 2, distance)
                else:
                    a, mask = p["origin"] + np.rint(view @ v * scale).astype(int), p["mask"]
                images[k] = (a, mask)
            low = np.min([a for a, m in images.values()], 0) - pad
            high = np.max([a + m.shape[::-1] for a, m in images.values()], 0) + pad
            sheet = np.zeros(tuple((high - low)[::-1]), np.uint8)
            for a, m in images.values():
                a -= low
                x, y = a
                h, w = m.shape
                sheet[y : y + h, x : x + w] += m
            result.append((sheet, images))
        return result

    whole = sheets(None)
    for group in UNITS:
        alone = sheets(group)
        for k, p in parts.items():
            if p["group"] != group or max(p["mask"].shape) > scale * 0.45:
                continue
            views = alone if p["stand"] else whole + alone
            loss = 0
            for sheet, images in views[1::2]:
                (x, y), m = images[k]
                h, w = m.shape
                loss += np.sum((sheet[y : y + h, x : x + w] > 1) & (m != 0)) / m.sum()
            if loss < 0.38:
                continue
            cost = 0.38 * (dx**2 + dy**2) / radius**2
            for i, (sheet, images) in enumerate(views):
                (x, y), m = images[k]
                h, w = m.shape
                sheet[y : y + h, x : x + w] -= m
                crop = sheet[y - radius : y + h + radius, x - radius : x + w + radius]
                if i % 2:
                    cost += overlap(crop.clip(0, 1), m) / m.sum()
                else:
                    hit = overlap(cv2.dilate(crop, np.ones((9, 9), np.uint8)), m)
                    cost[hit > 0.5] = np.inf
            j, i = np.unravel_index(cost.argmin(), cost.shape)
            delta = np.array([i, j]) - radius if cost[j, i] < loss else np.zeros(2, int)
            p["offset"] = vector(p["offset"] + delta @ view / scale)
            for sheet, images in views:
                corner, m = images[k]
                corner += delta
                x, y = corner
                h, w = m.shape
                sheet[y : y + h, x : x + w] += m


def check(units, parts, group, opened, pictures):
    """Perspective silhouettes at the usual camera angle, painted farthest first.
    A part's centre gives its depth, so hidden areas are estimates, especially for pipes.
    """
    positions = {u["id"]: np.array(u["alone" if group else "offset"]) for u in units}
    shown = [p for p in parts.values() if (p["group"] == group if group else not p["stand"])]

    def place(p):
        return positions[p["unit"]] + np.array(p["offset"]) * opened

    lo = np.min([p["lo"] + place(p) for p in shown], 0)
    hi = np.max([p["hi"] + place(p) for p in shown], 0)
    target = (lo + hi) / 2
    distance = 0.9 * np.linalg.norm(hi - lo)
    rate = int(np.clip(2400 / distance, 150, 750))
    images = []
    for p in sorted(shown, key=lambda p: (p["center"] + place(p)) @ back):
        corner, mask = silhouette(p["meshes"], place(p) - target, distance, rate)
        images.append((corner, mask, p))
    low = np.min([a for a, m, p in images], 0)
    high = np.max([a + m.shape[::-1] for a, m, p in images], 0)
    frame = np.zeros(tuple((high - low)[::-1]), np.uint16)
    colors = [(247, 247, 247)]
    for i, (corner, mask, p) in enumerate(images, 1):
        x, y = corner - low
        h, w = mask.shape
        frame[y : y + h, x : x + w][mask != 0] = i
        index = next(k for k, u in enumerate(units) if u["id"] == p["unit"])
        hue = index * 43 % 180 if group else list(UNITS).index(p["group"]) * 19
        colors.append((hue, 150, 140 + (i % 6) * 17))
    if pictures:
        palette = cv2.cvtColor(np.array([colors], np.uint8), cv2.COLOR_HSV2BGR)[0]
        palette[0] = 247
        image = palette[frame[::-1]]
        name = (group or "car") + ("-parts" if opened else "-units")
        if not cv2.imwrite(str(pictures / (name + ".png")), image):
            raise OSError(name)
    visible = np.bincount(frame.ravel(), minlength=len(images) + 1)[1:]
    hidden = 1 - visible / np.array([m.sum() for a, m, p in images])
    clashes = [(a, b) for a, b, l, h in conflicts(units, parts, group, opened) if l < 0 < h]
    return clashes, hi - lo, hidden


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pictures", type=Path, help="Write both stops of each diagram here.")
    pictures = parser.parse_args().pictures
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True)
    units, parts = read()
    layout(units, parts)
    links = connections(parts)
    missing = set(parts) - {k for link in links for k in link["parts"]}
    print(f"{len(units)} units, {len(parts)} parts, {len(links)} links, {len(missing)} parts without a link")
    print("             Overlaps at half/full    Size X Y Z (m)      Hidden at full (median, count >60%)")
    close = set()
    for group in [None, *UNITS]:
        middle, _, _ = check(units, parts, group, False, pictures)
        end, size, hidden = check(units, parts, group, True, pictures)
        close.update(middle + end)
        dimensions = " x ".join(f"{v:.2f}" for v in size)
        print(f"{group or 'car':13} {len(middle):5}/{len(end):<5}        {dimensions}     {np.median(hidden):4.0%}  {sum(hidden > 0.6)}/{len(hidden)}")
    save(units, parts, links)
    for one, other in sorted(close):
        print(f"too close: something of {one} and of {other}")
    for name in sorted(missing):
        print(f"not connected with anything: {name}")


if __name__ == "__main__":
    main()
