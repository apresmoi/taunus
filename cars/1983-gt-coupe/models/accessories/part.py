"""What is known about one part of the group."""
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class Part:
    key: str                    # node in the .glb
    name: str
    es: str
    build: Callable             # returns a shape, a mesh, or a list of both
    material: str
    exact: str                  # manual, catalogue, scan, drawing or estimated
    source: str
    apart: tuple                # mm in the car's frame, when the car is taken apart
    step: int
    catalogue: list = field(default_factory=list)     # (page, figure)
    frame: str = "engine"       # in which frame build() counts: engine or car
    place: Any = None           # (origin, z axis, x axis) in that frame, for shapes used several times
    id: str = ""                # shared by equal parts; where the diagnosis guide knows the part, IN_THE_GUIDE below counts
    chord: float = .18          # how far a facet may stray from the true surface, mm
    turn: float = .42           # and by which angle, radians


# What the diagnosis guide (cars/1983-gt-coupe/guide) calls a part, and the nodes that make it up. "carburettor-cover", "ac-belt",
# "distributor-pickup" and "ignition-module-cable" keep their own names: the guide asks for them by these.
IN_THE_GUIDE = {
    "alternator": ("alternator-housing", "alternator-stator", "alternator-rotor", "alternator-fan", "alternator-pulley"),
    "alternator-belt": ("fan-belt",),
    "starter-motor": ("starter-nose", "starter-drive", "starter-armature", "starter-solenoid", "starter-solenoid-cap"),
    "battery-clamps": ("battery-clamp-positive", "battery-clamp-negative", "battery-positive-cover", "battery-cable-positive"),
    "engine-earth-cable": ("battery-cable-negative",),
    "fuse-box": ("fuse-box-cover", "fuse-box-splash-cover", *[f"fuse-{k}" for k in range(1, 8)]),
    "oil-pressure-gauge": ("oil-pressure-switch",),
    "headlamp-relay": ("headlamp-relay-plate", "headlamp-relay-terminals", "headlamp-relay-fuses"),
    "ignition-coil": ("ignition-coil-top",),
    "distributor": ("distributor-cap", "distributor-rotor", "distributor-housing", "distributor-shaft", "distributor-clamp"),
    "vacuum-advance": ("distributor-vacuum-unit",),
    "vacuum-hoses": ("distributor-vacuum-hose",),
    "spark-plug-leads": ("spark-plug-lead-1", "spark-plug-lead-2", "spark-plug-lead-3", "spark-plug-lead-4", "spark-plug-lead-comb", "coil-lead"),
    "air-filter": ("air-filter-lid", "air-filter-element", "air-filter-housing", "air-filter-wing-nuts"),
    "carburettor": ("carburettor-body", "carburettor-throttle-body", "carburettor-cover-gasket", "carburettor-idle-screws", "throttle-valves"),
    "accelerator-pump": ("carburettor-accelerator-pump",),
    "power-valve": ("carburettor-power-valve",),
    "throttle-cable": ("throttle-linkage",),
    "inlet-manifold": ("intake-manifold", "intake-manifold-gasket", "intake-manifold-bolts", "intake-manifold-fittings", "carburettor-base-gasket"),
    "exhaust-headers": ("exhaust-gasket", "exhaust-flange-bolts", *[f"exhaust-port-flange-{k}" for k in (1, 2, 3, 4)]),
    "crankcase-breather": ("oil-separator", "pcv-valve", "pcv-hose-lower", "pcv-hose-upper", "pcv-hose-clamps", "breather-hose"),
    "fuel-hoses": ("fuel-hose",),
    "engine-oil": ("dipstick", "dipstick-tube"),
    "water-pump": ("water-pump-shaft", "water-pump-gasket", "water-pump-pulley"),
    "power-steering-belt": ("steering-belt", "steering-pump-pulley"),
    "ac-clutch": ("ac-clutch-pulley", "ac-clutch-plate", "ac-clutch-coil"),
    "ac-receiver-drier": ("ac-sight-glass", "ac-receiver-drier-bracket"),
    "ac-hoses": ("ac-suction-hose", "ac-discharge-hose", "ac-liquid-hose", "ac-condenser-pipe"),
    "horns": ("horn-high", "horn-low"),
}
GUIDE_ID = {key: name for name, keys in IN_THE_GUIDE.items() for key in keys}
