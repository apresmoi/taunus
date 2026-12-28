"""Lay out the parts for Take apart after running tools/models.py.

Usage: python tools/apart.py [--pictures folder]
On the shared Mac run through tools/heavy --light (about 650 MB).

Writes the outline, plans, assemblies and connections for the parts viewer.
Optional drawings use the usual view, 38 degrees to the side and 16 above the road.
"""

import argparse
import itertools
import json
import re
from collections import defaultdict
from fnmatch import fnmatchcase
from pathlib import Path

import cv2
import numpy as np
import trimesh
from scipy.spatial import cKDTree

from model_meshes import meshes_of
from places import MODELS, PRIVATE, PUBLISHED

# Follow each circuit from union to union. The breather has a loose end on this car.
ROUTES = """
accelerator-lever accelerator-cable throttle-cable throttle-linkage
fuel-tank fuel-filler-neck fuel-filler-seal
oil-separator pcv-hose-lower pcv-valve pcv-hose-upper intake-manifold-fittings
ignition-coil-top coil-lead distributor-cap
distributor-vacuum-unit distributor-vacuum-hose carburettor-body
distributor-housing ignition-module-cable ignition-coil-top
ac-compressor ac-discharge-hose ac-condenser ac-condenser-pipe ac-receiver-drier ac-liquid-hose ac-cabin-liquid-hose ac-hose-ends ac-cabin-suction-hose ac-suction-hose ac-compressor
bulkhead clutch-cable clutch-fork
handbrake-lever handbrake-cable rear-brake-back-plate-*
steering-pump-reservoir steering-pressure-hose steering-rack-housing steering-return-hose steering-pump-reservoir
brake-servo-check-valve brake-vacuum-hose intake-manifold-fittings
brake-master-cylinder brake-pipe-front-circuit brake-control-valve
brake-control-valve brake-pipe-front-* front-brake-hose-* front-caliper-pipe-* front-brake-caliper-*
brake-control-valve brake-pipe-rear brake-hose-rear brake-pipe-axle-left rear-wheel-cylinder-left brake-pipe-axle-cross rear-wheel-cylinder-right
radiator-cap overflow-hose overflow-tank
heater-pipe-upper choke-hose-feed automatic-choke choke-hose-return intake-manifold
heater-control heater-control-cables heater-distribution-box
washer-pump washer-hose washer-jet-*
speedometer speedometer-cable speedometer-gear
loom-engine-bay-driver loom-headlamp-relay headlamp-relay-terminals
loom-engine-bay-driver loom-front loom-lamps-left headlamp-left
loom-engine-bay-passenger loom-lamps-right headlamp-right
loom-lamps-* indicator-*
loom-lamps-* fog-lamp-*
loom-front loom-horns horn-high
loom-horns horn-low
loom-horns horn-relay
loom-dash-switches flasher-unit
loom-dash-switches wiper-relay
loom-rear-window heated-window-relay
bulkhead loom-bulkhead loom-engine-bay-passenger
loom-bulkhead loom-heater-fan heater-blower-motor
loom-engine-bay-passenger loom-regulator voltage-regulator
loom-bulkhead loom-starter starter-solenoid
loom-engine-bay-passenger loom-alternator alternator-housing
loom-alternator loom-ac-clutch ac-clutch-coil
loom-ac-clutch ac-pressure-switch
loom-engine-bay-passenger loom-washer-pump washer-pump
loom-bulkhead loom-senders oil-pressure-switch
loom-senders accessories:temperature-gauge
loom-bulkhead loom-coil ignition-coil-top
loom-bulkhead loom-gearbox reverse-light-switch
bell-housing earth-engine-strap bulkhead
loom-engine-bay-driver plug-bulkhead-a loom-dashboard plug-bulkhead-b loom-engine-bay-driver
loom-dashboard loom-column ignition-switch
loom-column indicator-stalk
loom-column light-wiper-stalks
loom-dashboard loom-instruments instrument-circuit
loom-dashboard loom-dash-switches hazard-switch
loom-dash-switches heated-window-switch
loom-dash-switches cigar-lighter
loom-dash-switches dash-dimmer
loom-dash-switches brake-warning-lamp
loom-console heater-control
loom-console ac-control-panel
loom-console inside:oil-pressure-gauge
loom-console voltmeter
loom-console console-socket
loom-dashboard loom-brake-light brake-light-switch
loom-dashboard loom-door-driver door-switch-left
loom-dashboard loom-door-passenger door-switch-right
loom-dashboard loom-roof-lamps interior-lamp-front
loom-roof-lamps interior-lamp-rear
loom-dashboard loom-sill loom-tail tail-lamp-right
loom-sill tail-lamp-left
loom-tail loom-number-plate number-plate-lamp-*
loom-sill loom-tank-sender fuel-sender
loom-dashboard loom-rear-window rear-window
distributor-cap spark-plug-lead-# spark-plug-#
"""

OWNER_ROUTES = """
fuel-sender fuel-supply-line fuel-pump fuel-hose-pump-to-filter fuel-filter fuel-hose carburettor-cover
fuel-filter fuel-return-line fuel-sender
air-filter-housing breather-hose
battery-clamp-positive battery-cable-positive starter-solenoid
battery-clamp-negative battery-cable-negative cylinder-block
exhaust-headers exhaust-front-flange exhaust-front-pipe exhaust-front-silencer exhaust-middle-pipe exhaust-joint exhaust-rear-pipe exhaust-rear-silencer exhaust-tip
brake-master-cylinder brake-pipe-adapter brake-pipe-rear-circuit brake-control-valve
radiator radiator-hose-upper thermostat-housing heater-hose-feed-front heater-pipe-lower heater-hose-feed heater-core
radiator radiator-hose-lower water-pump heater-hose-return-front heater-pipe-upper heater-hose-return heater-core
heater-hose-feed heater-hose-bypass heater-hose-return
loom-engine-bay-passenger loom-battery-plus battery-clamp-positive
bulkhead added-cables-coil added-wire-yellow
fuse-box added-fuse-box-wires
battery-clamp-negative earth-battery-body front-panel
loom-dashboard loom-console radio
loom-door-driver door-speaker-left
loom-door-passenger door-speaker-right
radio loom-speakers rear-shelf
"""

FORD_ROUTES = """
fuel-sender fuel-supply-pipe fuel-inlet-filter fuel-filter-pipe fuel-pump fuel-delivery-hose carburettor-cover
carburettor-cover fuel-return-pipe fuel-sender
oil-filler-cap breather-filter breather-inlet-hose air-filter-housing
battery battery-starter-cable starter-solenoid-cap
battery battery-earth-cable cylinder-block
loom-engine-bay-passenger loom-battery-plus battery-starter-cable
battery-earth-cable earth-battery-body front-panel
brake-master-cylinder brake-pipe-master-rear brake-control-valve
radiator radiator-hose-upper thermostat-housing heater-hose-feed-front heater-pipe-lower heater-hose-inlet heater-core
radiator radiator-hose-lower water-pump heater-hose-return-front heater-pipe-upper heater-hose-outlet heater-core
loom-dashboard loom-console radio-cassette loom-speakers rear-shelf
loom-door-driver door-speaker-grille-left
loom-door-passenger door-speaker-grille-right
"""

# Explicit contacts within subassemblies. The other joints come from the meshes.
JOINTS = """
rear-anti-roll-bar rear-lower-arm-*
ignition-coil-bracket ignition-coil
ac-low-pressure-switch ac-hose-ends
sill-plate-* carpet
mat-script-left mat-panel-left
mat-script-right mat-panel-right
cowl-side-trim-* sill-plate-*
grab-handle-* roof
sun-visor-* roof
handbrake-cover handbrake-lever
parcel-tray bulkhead
seat-belt-rear-black floor-rear-seat
seat-belt-rear-brown floor-rear-seat
dashboard-crossmember hinge-pillar-*
front-rail-* inner-wing-*
jack floor-boot-right
wheel-wrench floor-boot-right
seat-rail-plates floor-front-*
heater-blower-resistor heater-control
oil-ring-# piston-#
compression-ring-# piston-#
compression-ring-second-# piston-#
valve-keepers-intake-# valve-spring-retainer-intake-# valve-spring-intake-# cylinder-head
valve-keepers-exhaust-# valve-spring-retainer-exhaust-# valve-spring-exhaust-# cylinder-head
valve-stem-seal-intake-# valve-intake-# cylinder-head
valve-stem-seal-exhaust-# valve-exhaust-# cylinder-head
camshaft cam-follower-intake-# lash-adjuster-intake-#
camshaft cam-follower-exhaust-# lash-adjuster-exhaust-#
cylinder-head engine-lifting-eye
hood-catch front-panel
oil-filter cylinder-block
dipstick-tube cylinder-block
accessories:oil-pressure-gauge cylinder-block
rear-shock-* rear-axle-housing
rear-spring-* rear-lower-arm-*
rear-bump-rubber-* rear-rail-*
front-bump-stop-* front-crossmember
heater-pipe-clips heater-pipe-upper
door-hinge-lower-left driver-door driver-door-handle
door-hinge-lower-right passenger-door passenger-door-handle
driver-door-mirror driver-door
door-mirror-control-left driver-door-mirror
door-mirror-control-right passenger-door-mirror
passenger-door-mirror passenger-door
door-drains-left driver-door driver-door-window
door-drains-right passenger-door passenger-door-window
window-winder-* window-channels-*
door-latch-left driver-door
door-latch-right passenger-door
seat-belt-reel-* seat-belt-front-*
seat-belt-buckle-* gearbox-tunnel
demister-duct-* heater-distribution-box
cowl windscreen roof rear-window boot-frame
door-frame-* sill-*
driver-door door-hinge-upper-left
passenger-door door-hinge-upper-right
front-hub-* front-knuckle-* front-lower-ball-joint-* front-lower-arm-*
half-shaft-* rear-axle-housing
cylinder-head head-gasket
piston-# piston-pin-# connecting-rod-# rod-bearing-upper-# rod-bearing-lower-# rod-cap-# rod-bolts-#
spark-plug-# cylinder-head
carburettor-throttle-body carburettor-base-gasket
intake-manifold intake-manifold-gasket
alternator-housing alternator-bracket
ac-compressor ac-compressor-bracket
water-pump water-pump-gasket
gearbox-case gearbox-extension
steering-column-shaft steering-intermediate-shaft
engine-mount-* engine-mount-bracket-*
fuel-tank fuel-tank-strap-*
brake-servo brake-servo-bracket
wiper-pivot-* wiper-*
spare-wheel spare-wheel-bracket
"""

OWNER_JOINTS = """
aerial front-fender-left
exhaust-hanger-plate exhaust-middle-hanger
exhaust-middle-hanger exhaust-middle-pipe
exhaust-headers exhaust-gasket
propshaft-joint-rear propshaft
"""

FORD_JOINTS = """
aerial-electric front-fender-left
gearbox-rear-seal propshaft-coupling propshaft-front propshaft-joint-middle propshaft-rear propshaft-joint-rear pinion-flange
propshaft-front propshaft-centre-bearing gearbox-tunnel
exhaust-gasket exhaust-port-flange-# exhaust-manifold
exhaust-manifold exhaust-front-collector exhaust-front-box exhaust-joint exhaust-rear-box
exhaust-hanger-plate exhaust-front-box gearbox-case
ac-condenser ac-condenser-shroud ac-condenser-fan
fuel-supply-pipe fuel-pipe-clips fuel-return-pipe
wheel-cap-rear-right wheel-rear-right wheel-nuts-rear-right
"""


# In mm from the run ends in the groups’ measurements.py files.
TIPS = {
    ("loom-console", "radio-cassette"): (-18, 812, 681),
    ("loom-speakers", "radio-cassette"): (-22, 806, 666),
    ("loom-door-driver", "door-speaker-grille-left"): (738, 616, 472),
    ("loom-door-passenger", "door-speaker-grille-right"): (-696, 616, 472),
    ("fuel-filter-pipe", "fuel-pump"): (233, 372, 1418),
    ("fuel-delivery-hose", "fuel-pump"): (211, 405, 1533),
    ("fuel-delivery-hose", "carburettor-cover"): (234, 754, 1374),
    ("fuel-return-pipe", "carburettor-cover"): (250, 759, 1294),
    ("brake-pipe-master-rear", "brake-master-cylinder"): (403, 757, 1288),
    ("battery-earth-cable", "cylinder-block"): (-104, 391, 1391),
    ("battery-starter-cable", "starter-solenoid-cap"): (-189, 375, 1250),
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


def vector(v):
    return v.round(5).tolist()


# The assembly that stays put and the rows as seen from the driver's side.
# Within a row the nose of the car is to the left, the driver's side to the right.
ROWS = {
    "body": ("roof", "hood roof boot-lid / side-right side-left / front door-right door-left rear"),
    "cabin": ("dashboard", "instruments dashboard column-switches roof-trim / seat-right console seat-left rear-seat / seat-belts carpet side-trim"),
    "frame": ("floor", "bulkhead floor rear-frame / rail-right spare-wheel rail-left"),
    "engine": ("block", "timing cylinder-head pistons / belts block flywheel / sump mounts"),
    "fuel": ("carburettor", "air-filter carburettor accelerator breather / intake-manifold fuel-pump fuel-lines fuel-tank"),
    "exhaust": ("headers", "headers exhaust-front / exhaust-middle exhaust-rear"),
    "cooling": ("radiator", "overflow thermostat heater-pipes / radiator fan water-pump"),
    "climate": ("heater", "condenser compressor ac-hoses / heater demister evaporator climate-controls"),
    "electrics": ("battery", "washer wipers fuses reversing / battery alternator starter ignition / loom-front loom-cabin loom-rear"),
    "drive": ("gearbox", "gear-lever gearbox speedometer-drive / clutch driveshaft rear-axle"),
    "steering": (
        "crossmember",
        "steering-pump steering-rack steering-column / wheel-front-right suspension-front-right crossmember suspension-front-left wheel-front-left / wheel-rear-right suspension-rear-right anti-roll-bar suspension-rear-left wheel-rear-left",
    ),
    "brakes": ("brake-booster", "brake-front-right brake-booster pedals brake-front-left / brake-lines handbrake / brake-rear-right brake-rear-left"),
}


# Enlargements in a plan. The parts of an opened assembly are always life size.
SCALES = {
    "body": {1.5: "boot-lid"},
    "cabin": {3: "instruments column-switches", 1.5: "dashboard console"},
    "engine": {1.5: "flywheel pistons cylinder-head block", 2: "mounts"},
    "fuel": {2: "air-filter breather accelerator fuel-pump", 3: "carburettor intake-manifold"},
    "exhaust": {2: "headers"},
    "cooling": {2: "water-pump", 1.5: "thermostat overflow heater-pipes"},
    "climate": {2: "compressor evaporator", 1.5: "demister"},
    "electrics": {1.5: "fuses", 2: "battery alternator washer ignition wipers", 3: "starter", 5: "reversing"},
    "drive": {1.5: "clutch gearbox", 2: "gear-lever"},
    "steering": {1.5: "steering-pump"},
    "brakes": {2: "brake-front-left brake-front-right pedals", 3: "brake-booster brake-rear-left brake-rear-right"},
}


# Keep repeated sets in columns, shafts and their gears in rows.
# Slashes separate rows. Brackets and stars work as in plans.json.
PART_ROWS = {
    "driveshaft": "propshaft-slip-yoke propshaft-joint-front propshaft-coupling propshaft-front propshaft-centre-bearing / "
    "propshaft propshaft-joint-middle propshaft-rear propshaft-joint-rear",
    "fuel-lines": "fuel-supply-* / fuel-pipe-clips / fuel-return-*",
    "fuel-pump": "fuel-inlet-filter fuel-filter-pipe fuel-pump fuel-hose-pump-to-filter fuel-filter fuel-hose fuel-delivery-hose",
    "condenser": "ac-condenser-fan ac-condenser-shroud ac-condenser / ac-receiver-drier* ac-sight-glass",
    "cylinder-head": "oil-filler-cap valve-cover valve-cover-gasket / "
    "camshaft-seal camshaft-bearing-1 camshaft-bearing-2 camshaft camshaft-bearing-3 camshaft-bearing-4 camshaft-plate / "
    "cam-follower-* / lash-adjuster-* / valve-keepers-* / valve-spring-retainer-* / valve-spring-?*-? / "
    "valve-stem-seal-* / valve-exhaust-* valve-intake-* / spark-plug-* head-bolts cylinder-head head-gasket engine-lifting-eye",
    "pistons": "compression-ring-? / compression-ring-second-* / oil-ring-* / piston-? / piston-pin-* / connecting-rod-* / "
    "rod-bearing-upper-* / rod-bearing-lower-* / rod-cap-? / rod-bolts-*",
    "block": "distributor-gear auxiliary-shaft-seal auxiliary-shaft-cover auxiliary-shaft-plate auxiliary-bearing-front auxiliary-shaft auxiliary-bearing-rear / "
    "front-cover core-plug-side-* cylinder-block core-plug-rear / main-bearing-upper-* / front-seal crankshaft rear-seal / "
    "main-bearing-lower-* / main-cap-? / main-cap-bolts-*",
    "gearbox": "selector-interlock selector-fork-* selector-rail reverse-lever / "
    "input-bearing-retainer input-shaft-bearing input-shaft main-shaft main-shaft-bearing / "
    "synchro-third-fourth baulk-rings-third-fourth gear-third gear-second baulk-rings-first-second synchro-first-second gear-first / "
    "reverse-idler layshaft-pin layshaft-bearing layshaft layshaft-fifth-gear gear-fifth synchro-fifth baulk-ring-fifth fifth-cone / "
    "gearbox-cover gearbox-case gearbox-extension gearbox-rear-seal / gearbox-crossmember gearbox-mount",
    "rear-axle": "rear-axle-cover spider-gear-upper cross-pin spider-gear-lower / "
    "differential-bearing-right side-gear-right differential-case crown-wheel side-gear-left differential-bearing-left / "
    "wheel-bearing-right half-shaft-right rear-axle-housing half-shaft-left wheel-bearing-left / "
    "pinion-flange pinion-seal pinion-bearing-front pinion pinion-bearing-rear",
    "loom-front": "loom-headlamp-relay loom-lamps-right loom-front loom-lamps-left loom-horns / "
    "loom-regulator loom-battery-plus loom-alternator loom-ac-clutch loom-washer-pump / "
    "loom-engine-bay-passenger loom-bulkhead loom-engine-bay-driver / "
    "earth-* loom-starter loom-gearbox loom-heater-fan loom-senders loom-coil / plug-* added-*",
    "door": "*-door-mirror door-mirror-control-* *-door-window window-channels-* door-rail-* / "
    "door-hinge-upper-* *-door door-seal-* door-trim-* door-hinge-lower-* / "
    "door-speaker-* door-armrest-* door-inside-handle-* window-winder-* window-crank-* / "
    "door-switch-* door-latch-* door-lock-barrel-* *-door-handle door-drains-*",
    "fuses": "wiper-relay flasher-unit heated-window-relay horn-relay horn-high horn-low / "
    "fuse-box-splash-cover fuse-box fuse-box-cover / fuse-? / headlamp-relay-plate headlamp-relay headlamp-relay-terminals headlamp-relay-fuses",
    "ignition": "spark-plug-lead-? / spark-plug-lead-comb distributor-cap coil-lead ignition-coil-top / "
    "distributor-vacuum-hose distributor-vacuum-unit distributor-rotor distributor-housing ignition-coil ignition-coil-bracket / "
    "distributor-pickup distributor-shaft distributor-clamp ignition-module-cable",
    "rear": "tail-lamp-right rear-panel tail-lamp-left / number-plate-lamp-right rear-bumper number-plate-lamp-left",
    "heater-pipes": "choke-hose-* heater-pipe-clips / heater-hose-return-front heater-pipe-upper heater-hose-return heater-hose-outlet / "
    "heater-hose-feed-front heater-pipe-lower heater-hose-feed heater-hose-inlet / heater-hose-clamps heater-hose-bypass",
}


def read(folder):
    spec = json.loads((MODELS / "plans.json").read_text())["plans"]
    plans = [{k: plan[k] for k in ("id", "name", "es")} for plan in spec]
    units, rules, parts = {}, [], {}
    for plan in spec:
        for assembly in plan["assemblies"]:
            uid = assembly["id"]
            if uid in units:
                raise ValueError(f"Repeated assembly {uid}")
            units[uid] = {"id": uid, "name": assembly["name"], "plan": plan["id"]}
            rules.extend((pattern, uid) for pattern in assembly["parts"])

    models = json.loads((folder / "models.json").read_text())
    private = folder.parent == PRIVATE
    # Where the owner's own car stands beside Ford's versions, it is that one which is laid out.
    entries = {(p["group"], p["node"]): p for p in models["parts"] if p["group"] != "own" and (not private or "own" in p.get("versions", ["own"]))}
    meshes = defaultdict(list)
    for key, mesh, transform in meshes_of(MODELS, entries, private):
        vertices = trimesh.transform_points(mesh.vertices, transform)
        meshes[key].append((vertices.astype(np.float32), mesh.faces.astype(np.int32)))
    for (group, node), entry in entries.items():
        if entry.get("standIn"):
            continue
        key = group + ":" + node
        uid = next((uid for pattern, uid in rules if fnmatchcase(key if ":" in pattern else node, pattern)), None)
        points = np.vstack([v for v, f in meshes[group, node]])
        sample = points[:: max(1, len(points) // 900)].astype(float)
        parts[key] = {
            "unit": uid,
            "node": node,
            "meshes": meshes[group, node],
            "points": sample,
            "lo": points.min(0),
            "hi": points.max(0),
            "center": (points.max(0) + points.min(0)) / 2,
            "step": entry.get("step", 1),
            "explode": np.array(entry.get("explode", [0, 0, 0]), float),
        }


    missing = [k for k, p in parts.items() if not p["unit"]]
    if missing:
        known = [p for p in parts.values() if p["unit"]]
        tree = cKDTree(np.vstack([p["points"] for p in known]))
        owners = np.repeat([p["unit"] for p in known], [len(p["points"]) for p in known])
        for key in missing:
            d, i = tree.query(parts[key]["points"])
            names, votes = np.unique(owners[i], return_inverse=True)
            uid = names[np.bincount(votes, weights=1 / (d + 0.003) ** 2).argmax()]
            parts[key]["unit"] = str(uid)
            print(f"No pattern for {key}. Assigned to {uid} by surface proximity.")
    return plans, units, parts


def silhouette(meshes, axes, rate, shift=None, distance=None, scale=1):
    points = []
    for vertices, _ in meshes:
        if shift is not None:
            vertices = vertices * scale + shift
            vertices *= (distance / (distance - vertices @ back))[:, None]
        points.append(np.rint(vertices @ axes.T * rate).astype(np.int32))
    low = np.min([v.min(0) for v in points], 0)
    high = np.max([v.max(0) for v in points], 0)
    mask = np.zeros(tuple((high - low + 1)[::-1]), np.uint8)
    for xy, (_, faces) in zip(points, meshes):
        for triangle in (xy - low)[faces]:
            cv2.fillConvexPoly(mask, triangle, 1)
    return low, mask


def outline(parts):
    def trace(meshes, tolerance):
        low, mask = silhouette(meshes, np.eye(3)[[0, 2]], 250)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        edge = cv2.approxPolyDP(max(contours, key=cv2.contourArea), tolerance, True)[:, 0]
        return ((np.vstack([edge, edge[0]]) + low) / 250).tolist()

    body = [mesh for k, p in parts.items() if k.startswith("body:") and not re.search("wheel-|tyre-|mirror|aerial|wiper", k) for mesh in p["meshes"]]
    lines = [trace(parts["body:" + k]["meshes"], 1) for k in ("hood", "windscreen", "roof", "rear-window", "boot-lid")]
    return trace(body, 1.2), lines


def measure(members):
    """Limits in the drawing and along the sight line, from the actual vertices."""
    axes = np.vstack([view, back])
    bounds = [v @ axes.T for p in members for v, f in p["meshes"]]
    lo = np.min([v.min(0) for v in bounds], 0)
    hi = np.max([v.max(0) for v in bounds], 0)
    return (lo + hi) / 2, hi - lo


def distribute(rows, sizes, gaps, plan=None):
    """Pack rows from their centres out, leaving a clear band above every one."""
    heights = [max(sizes[k][1] for k in row) for row in rows]
    widths = {k: s[0] for k, s in sizes.items()}
    ygap = [max(gaps[k] for k in row) for row in rows]
    column = {k: 0 for k in widths}
    for row in rows:
        for a, b in itertools.pairwise(row):
            column[b] = max(gaps[a], gaps[b]) if plan else min(gaps[a], gaps[b])
    bands = [max(a, b) if plan else min(a, b) for a, b in itertools.pairwise(ygap)]
    h = sum(heights) + sum(bands)
    # The rows leave a strip above them for the names, which have two lines.
    strip = 0.09 if plan else 0.055
    for _ in range(20):
        h = sum(heights) + sum(max(b, h * strip) for b in bands)
    bands = [max(b, h * strip) for b in bands]
    # A small clip between two large neighbours must still leave those two
    # their own clearance.
    for row in rows:
        ends = {}
        x = 0
        for k in row:
            left = max((end + min(gaps[j], gaps[k]) for j, end in ends.items()), default=0)
            column[k] = max(column[k], left - x)
            x += column[k] + widths[k]
            ends[k] = x
    lengths = [sum(widths[k] + column[k] for k in row) for row in rows]
    w = max(lengths)
    if plan and len(rows) > 1:
        # The viewer fits the corners of a box around each assembly. Long
        # looms and pipes have deep boxes and need a little more width.
        aspect = {"exhaust": 2.5, "fuel": 2.8, "cabin": 2.25, "electrics": 2.3, "frame": 2.18}.get(plan, 2)
        w = max(w, aspect * h)
    pos = {}
    y = 0
    for i, row in enumerate(rows):
        extra = (w - lengths[i]) / max(1, len(row) - 1) if plan else 0
        # Centre short rows under the columns above, instead of sending
        # their ends to opposite sides of the page.
        if plan and len(row) == 2 and len(rows) > 2:
            extra = min(extra, w * 0.19)
        x = -(lengths[i] + extra * (len(row) - 1)) / 2
        for k in row:
            x += column[k]
            pos[k] = np.array([x + widths[k] / 2, y - heights[i] / 2])
            x += widths[k] + extra
        if i < len(bands):
            y -= heights[i] + bands[i]
    return pos


def place(items, centers, positions, anchor):
    # The principal part stays in its seat. Keep the centres in one plane so
    # the parts nearest the camera don't grow across their neighbours.
    for k, p in items.items():
        shift = np.append(positions[k] - positions[anchor], 0) + centers[anchor] - centers[k]
        p["offset"] = vector(shift @ np.vstack([view, back]))


def bounds(parts):
    return np.array([np.min([p["lo"] for p in parts], 0), np.max([p["hi"] for p in parts], 0)])


def plan_layout(plan, units, members):
    anchor, pattern = ROWS.get(plan, (next(iter(units)), " ".join(units)))
    rows = [[k for k in row.split() if k in units] for row in pattern.split("/")]
    rows = [r for r in rows if r]
    for k in units:
        if not any(k in row for row in rows):
            min(rows, key=len).append(k)
    centers, sizes, gaps = {}, {}, {}
    scales = {uid: factor for factor, names in SCALES.get(plan, {}).items() for uid in names.split()}
    for k, u in units.items():
        parts = members[k].values()
        center, size = measure(parts)
        # Scale about the box in car coordinates, just as the viewer does.
        pivot = np.vstack([view, back]) @ bounds(parts).mean(0)
        factor = u["scale"] = scales.get(k, 1)
        centers[k] = pivot + factor * (center - pivot)
        sizes[k] = factor * size
        gaps[k] = 0.51 if max(sizes[k]) > 0.75 else 0.31
    pos = distribute(rows, sizes, gaps, plan)
    place(units, centers, pos, anchor)
    reach = max(np.linalg.norm(p - pos[anchor]) for p in pos.values())
    for k, u in units.items():
        u["order"] = round(1 - np.linalg.norm(pos[k] - pos[anchor]) / reach, 4) if reach else 0


def part_rows(uid, parts, centers, sizes):
    pattern = PART_ROWS.get("door" if uid in ("door-left", "door-right") else uid)
    if pattern:
        rows, remaining = [], set(parts)
        for line in pattern.split("/"):
            row = []
            for term in line.split():
                matches = sorted(k for k in remaining if fnmatchcase(parts[k]["node"], term))
                row.extend(matches)
                remaining.difference_update(matches)
            if row:
                rows.append(row[::-1] if uid == "door-right" else row)
        if remaining:
            rows.append(sorted(remaining))
        return rows
    # Use the original removal directions as a guide to the order across a row.
    aim = {k: centers[k][:2] + view @ p["explode"] for k, p in parts.items()}

    def split(n):
        ordered = sorted(parts, key=lambda k: -aim[k][1])
        rows = np.array_split(ordered, n)
        return [sorted(row.tolist(), key=lambda k: aim[k][0]) for row in rows]

    def shape(rows):
        width = max(sum(sizes[k][0] + 0.1 for k in row) for row in rows)
        height = sum(max(sizes[k][1] for k in row) + 0.1 for row in rows)
        return abs(np.log(width / height / 1.55))

    return min((split(n) for n in range(1, min(12, len(parts)) + 1)), key=shape)


def part_gap(key, part):
    if re.search("bolt|clip|seal|nut|screw|clamp", key):
        return 0.04
    return np.clip(max(part["hi"] - part["lo"]) / 3, 0.06, 0.25)


def assembly_layout(uid, parts):
    centers, sizes, gaps = {}, {}, {}
    for k, p in parts.items():
        centers[k], sizes[k] = measure([p])
        # Perspective brings the nearer edge towards the neighbouring column.
        sizes[k][:2] += sizes[k][2] * 0.24
        gaps[k] = part_gap(k, p) + 0.015
    rows = part_rows(uid, parts, centers, sizes)
    pos = distribute(rows, sizes, gaps)
    # Identical pitch on every tier keeps the valve train, pistons and main
    # bearings in line, even where their projected widths differ.
    count = {"cylinder-head": 8, "pistons": 4, "block": 5}.get(uid)
    sets = [row for row in rows if len(row) == count and all(k[-1].isdigit() for k in row)]
    if sets:
        span = max(max(pos[k][0] for k in row) - min(pos[k][0] for k in row) for row in sets)
        height = np.ptp([v[1] for v in pos.values()])
        for row in sets:
            for k, t in zip(row, np.linspace(-0.5, 0.5, count)):
                pos[k][0] = t * max(span, height * 1.1)
    anchor = max(parts, key=lambda k: sizes[k][0] * sizes[k][1])
    place(parts, centers, pos, anchor)
    first = min(p["step"] for p in parts.values())
    last = max(p["step"] for p in parts.values())
    for p in parts.values():
        p["order"] = round((p["step"] - first) / max(1, last - first), 4)


def connections(parts):
    keys = {}
    for k, p in parts.items():
        node = p["node"]
        # Require group:node for duplicates such as the oil pressure gauge.
        keys[node] = k if node not in keys else None
    keys.update({k: k for k in parts})
    trees = {k: cKDTree(p["points"]) for k, p in parts.items()}
    links, joined = [], set()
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
        if "drivetrain:rear-anti-roll-bar" in pair:
            kind = "bolt"
        if kind == "fit" and re.search("bolt|screw|nut|stud", a + b):
            kind = "bolt"
        if kind == "hose" and not hose(a) and not hose(b):
            kind = "fit"
        if kind == "hose":
            if not hose(a) or (hose(b) and a.startswith("wiring:loom-")):
                a, b = b, a
        elif kind == "bolt":
            if not re.search("bolt|screw|nut|stud|anti-roll-bar", a):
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

        links.append(link)
        if kind == "hose" and hose(b):
            # Two hoses share a union. Either one can be selected on its own.
            links.append({"parts": [b, a], "kind": "hose", "at": link["at"]})

    factory = "propshaft-coupling" in keys
    routes = ROUTES + (FORD_ROUTES if factory else OWNER_ROUTES)
    joints = JOINTS + (FORD_JOINTS if factory else OWNER_JOINTS)
    if "pcv-hoses" in keys:
        routes = routes.replace("pcv-hose-lower", "pcv-hoses").replace("pcv-hose-upper", "pcv-hoses")
    if "ac-cabin-hoses" in keys:
        routes = routes.replace("ac-cabin-liquid-hose", "ac-cabin-hoses").replace("ac-cabin-suction-hose", "ac-cabin-hoses")
    for table, kind in [(joints, "fit"), (routes, "hose")]:
        for line in table.strip().splitlines():
            sides = ["left", "right"] if "*" in line else ["1", "2", "3", "4"] if "#" in line else [""]
            for side in sides:
                nodes = [keys.get(n) for n in line.replace("*", side).replace("#", side).split()]
                if None in nodes:
                    print("Check connection:", line)
                for a, b in itertools.pairwise(nodes):
                    if a and b:
                        join(a, b, kind)

    # Join adjacent surfaces within each assembly. Independent pieces, such
    # as the pistons, share a drawing but need no line between them.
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
            if distance > 0.018 or (uid == "pistons" and a[-1] != b[-1]):
                continue
            cost = distance + 0.004 * np.linalg.norm(parts[a]["center"] - parts[b]["center"])
            candidates.append((cost, a, b, at))
        for _, a, b, at in sorted(candidates):
            if root(a) == root(b):
                continue
            if hose(a) and hose(b) and not re.search("clamp|bracket|comb|guide|clip", a + b):
                continue
            join(a, b, "fit", at)
    return links


def draw_title(image, text, x, y):
    font = cv2.FONT_HERSHEY_SIMPLEX

    def width(line):
        return cv2.getTextSize(line, font, 0.43, 1)[0][0]

    words = text.split()
    lines = [text]
    if width(text) > 122 and len(words) > 1:
        options = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
        lines = min(options, key=lambda pair: max(map(width, pair)))
    cv2.rectangle(image, (x - 65, y - 36), (x + 65, y), (225,) * 3, -1)
    for i, line in enumerate(lines):
        cv2.putText(image, line, (x - width(line) // 2, y + 16 * (i - len(lines) + 1) - 5), font, 0.43, (34,) * 3, 1, cv2.LINE_AA)


def check_titles(name, images, titles, frame):
    pixels = frame
    occupied = np.zeros_like(frame)
    for i, (_, _, mask, k) in enumerate(images, 1):
        x, y = titles[k]
        box = np.s_[y : y + 36, x - 65 : x + 65]
        if x < 65 or x > 1215 or y > 604 or y < 0 or occupied[box].any() or np.any((pixels[box] != 0) & (pixels[box] != i)):
            print("Check title", name, k)
        occupied[box] = 1
        share = max(mask.shape[0] / 640, mask.shape[1] / 1280)
        if share < 0.115 or share > 0.355:
            print(f"  {k} fills {share:.1%}")
    rows, cols = np.where((pixels != 0) | (occupied != 0))
    print(f"  {name} fills {np.ptp(cols) / 1280:.0%} x {np.ptp(rows) / 640:.0%}")


def check(name, items, members, pictures, plan, links):
    """Test clearance with orthogonal bounds, then count hidden pixels in perspective."""
    groups = {k: list(members[k].values()) if plan else [p] for k, p in items.items()}
    shifts = {k: np.array(p["offset"]) for k, p in items.items()}
    scales = {k: p.get("scale", 1) for k, p in items.items()}
    room = {}
    for k, ps in groups.items():
        box = bounds(ps)
        shifts[k] += (1 - scales[k]) * box.mean(0)
        room[k] = box * scales[k] + shifts[k]
    lo = np.min([a for a, b in room.values()], 0)
    hi = np.max([b for a, b in room.values()], 0)
    # Match Plans.corners and Orbit.viewOfAll for the 1280 x 640 window.
    headroom = np.array([0, 0.09 * (hi[1] - lo[1]) if plan else 0, 0])
    target = (lo + hi + headroom) / 2
    corners = [c for a, b in room.values() for c in itertools.product(*zip(a, b + headroom))]
    x, y, z = np.vstack([view, back]) @ (np.array(corners) - target).T
    fit = max(z + np.maximum(abs(x), 2 * abs(y)) / (0.94 * np.tan(np.pi / 8)))
    distance = np.clip(fit, 0.12, 40)
    rate = 640 / (distance * np.tan(np.pi / 8))
    images, boxes = [], []
    for k, ps in groups.items():
        center, size = measure(ps)
        center = center * scales[k] + np.vstack([view, back]) @ shifts[k]
        size *= scales[k]
        needed = (0.5 if max(size) > 0.75 else 0.3) if plan else part_gap(k, ps[0])
        boxes.append((center, size, needed, k))
        corner, mask = silhouette([mesh for p in ps for mesh in p["meshes"]], view, rate, shifts[k] - target, distance, scales[k])
        images.append((center[2], corner, mask, k))
    gaps = []
    for (c, s, a, one), (d, t, b, other) in itertools.combinations(boxes, 2):
        gap = np.max(abs(c - d) - (s + t) / 2)
        gaps.append(gap)
        required = max(a, b) if plan else min(a, b)
        if gap < required - 1e-5:
            print(f"Short of clearance in {name}, {one} and {other}, {gap:.3f} m of {required:.3f} m")
    images.sort(key=lambda x: x[0])
    low = np.array([-640, -320])
    frame = np.zeros((640, 1280), np.uint16)
    colors = [(0, 0, 247)]
    for i, (_, corner, mask, k) in enumerate(images, 1):
        x, y = corner - low
        h, w = mask.shape
        frame[y : y + h, x : x + w][mask != 0] = i
        colors.append((i * 43 % 180, 140, 175 + (i % 4) * 15))
    titles = {}
    if plan:
        # The title ends at the top centre of the assembly's box.
        for k, (a, b) in room.items():
            top = (a + b) / 2 - target
            top[1] = b[1] - target[1]
            x, y = np.rint(view @ top * (rate * distance / (distance - top @ back)) - low).astype(int)
            titles[k] = (x, y)
        check_titles(name, images, titles, frame)
    if pictures:
        palette = cv2.cvtColor(np.array([colors], np.uint8), cv2.COLOR_HSV2BGR)[0]
        image = palette[frame[::-1]]
        if plan:
            for k, (x, y) in titles.items():
                draw_title(image, items[k]["name"], x, 640 - y)
        else:
            # Draw each union once. Keep the arrows out of the visibility test.
            def endpoint(k, at):
                point = np.array(at) + shifts[k] - target
                x, y = np.rint(view @ point * (rate * distance / (distance - point @ back)) - low).astype(int)
                return x, frame.shape[0] - y - 1

            seen = set()
            for link in links:
                a, b = link["parts"]
                if a in items and b in items and (b, a) not in seen:
                    seen.add((a, b))
                    cv2.arrowedLine(image, endpoint(a, link["at"]), endpoint(b, link["at"]), (190, 185, 180), 1, cv2.LINE_AA, tipLength=0.035)
            inside = frame[::-1] != 0
            image[inside] = palette[frame[::-1][inside]]
        if not cv2.imwrite(str(pictures / (name + ".png")), image):
            raise OSError(name)
    visible = np.bincount(frame.ravel(), minlength=len(images) + 1)[1:]
    hidden = 1 - visible / np.array([m.sum() for _, _, m, _ in images])
    return sum(x < 0 for x in gaps), min(gaps, default=np.inf), hi - lo, hidden


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pictures", type=Path, help="Write the plans and assemblies here.")
    pictures = parser.parse_args().pictures
    for root in (PUBLISHED, PRIVATE):
        if (root / "models/models.json").exists():
            print(root / "models")
            draw(root / "models", pictures / "private" if pictures and root == PRIVATE else pictures)


def draw(folder, pictures):
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True)
    plans, units, parts = read(folder)
    members = defaultdict(dict)
    for k, p in parts.items():
        members[p["unit"]][k] = p
    empty = set(units) - members.keys()
    if empty:
        raise ValueError(f"No parts in {sorted(empty)}")
    layouts = {plan["id"]: {k: u for k, u in units.items() if u["plan"] == plan["id"]} for plan in plans}
    for name, items in layouts.items():
        plan_layout(name, items, members)
    for uid, items in members.items():
        assembly_layout(uid, items)
    links = connections(parts)
    edge, lines = outline(parts)
    data = {
        "plans": plans,
        "units": list(units.values()),
        "parts": {k: {f: p[f] for f in ("unit", "offset", "order")} for k, p in parts.items()},
        "links": links,
        "outline": edge,
        "lines": lines,
    }
    (folder / "apart.json").write_text(json.dumps(data) + "\n")
    missing = set(parts) - {key for link in links for key in link["parts"]}
    print(f"{len(plans)} plans, {len(units)} assemblies, {len(parts)} parts, {len(links)} links, {len(missing)} without a link", *sorted(missing))
    for plan, drawings in [(True, layouts), (False, members)]:
        results = [check(("plan-" if plan else "assembly-") + name, items, members, pictures, plan, links) for name, items in drawings.items()]
        loss = np.concatenate([r[3] for r in results])
        size = np.max([r[2] for r in results], 0)
        print(
            "Plans" if plan else "Assemblies",
            f"{sum(r[0] for r in results)} overlapping, closest {min(r[1] for r in results):.3f} m, "
            f"largest X Y Z {size.round(2)} m, hidden median {np.median(loss):.1%}, worst {max(loss):.1%}, {sum(loss > 0.6)} over 60%",
        )
        for name, (n, gap, extent, hidden) in zip(drawings, results):
            if n or max(hidden) > 0.01:
                print(f"  {name} overlaps {n}, worst hidden {max(hidden):.1%}")


if __name__ == "__main__":
    main()
