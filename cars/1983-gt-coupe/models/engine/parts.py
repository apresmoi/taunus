"""Every part of the engine: its shape, where it stands with cylinder 1 at the top, its names and how it comes apart.

Places and distances are in the engine's frame, in millimetres (see kinematics.py). build_engine.py turns them into the
car's frame.
"""
from dataclasses import dataclass, field

import numpy as np
from scipy.spatial.transform import Rotation

import block
import bottom_end
import covers
import kinematics as K
import oil_side
import timing
import top_end
from sizes import S

COLOURS = {  # one plain colour per material
    "cast iron": (108, 116, 126), "forged steel": (150, 153, 158), "steel": (172, 175, 180), "hardened steel": (138, 141, 150),
    "sheet steel": (124, 130, 138), "aluminium alloy": (205, 207, 210), "white metal on steel": (196, 176, 142), "spring steel": (90, 98, 112),
    "sintered steel": (128, 126, 122), "rubber": (52, 52, 56), "belt rubber": (38, 38, 42), "cork": (150, 118, 84), "steel and asbestos": (98, 92, 86),
    "chromed sheet steel": (198, 204, 212), "ceramic and steel": (226, 224, 216), "plastic": (60, 62, 68), "painted steel": (214, 92, 40),
}


@dataclass
class Shape:
    """A mesh that one or more parts share: how to build it, and how finely to cut it into triangles."""
    build: object
    chord: float = .12  # millimetres between a curve and its chords
    turn: float = .35   # radians between two chords


@dataclass
class Part:
    key: str
    shape: str
    name: str
    es: str
    material: str
    exact: str
    source: str
    at: tuple = (0, 0, 0)
    turned: Rotation = field(default_factory=Rotation.identity)
    apart: tuple = (0, 0, 0)
    step: int = 1
    catalogue: tuple = ()
    id: str = ""
    motion: dict = None


def about(axis, degrees):
    return Rotation.from_rotvec(np.array({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis], float) * degrees, degrees=True)


def upright(kind):
    """The valve's own axes: y up along its stem."""
    return about("z", -K.SIDE[kind] * S.valves.tilt)


LEAN = about("z", -np.degrees(oil_side.lean))
PLUG = about("z", S.head.plug_angle)
FACE = np.array([0, K.head, 0])

SHAPES = {
    "cylinder-block": Shape(block.cylinder_block, .07, .25),
    "core-plug-side": Shape(lambda: block.core_plug("side"), .15, .4),
    "core-plug-rear": Shape(lambda: block.core_plug("rear"), .15, .4),
    "crankshaft": Shape(bottom_end.crankshaft, .1, .3),
    "main-bearing-upper": Shape(lambda: bottom_end.main_shell("upper"), .06, .25),
    "main-bearing-lower": Shape(lambda: bottom_end.main_shell("lower"), .06, .25),
    "thrust-bearing-upper": Shape(lambda: bottom_end.main_shell("upper", True), .06, .25),
    "thrust-bearing-lower": Shape(lambda: bottom_end.main_shell("lower", True), .06, .25),
    "main-cap": Shape(lambda: bottom_end.main_cap(2), .1, .3),
    "main-cap-rear": Shape(lambda: bottom_end.main_cap(5), .1, .3),
    "main-cap-bolts": Shape(bottom_end.main_cap_bolts, .15, .5),
    "rear-seal": Shape(bottom_end.rear_seal, .15, .35),
    "connecting-rod": Shape(bottom_end.connecting_rod, .1, .3),
    "rod-cap": Shape(bottom_end.rod_cap, .1, .3),
    "rod-bolts": Shape(bottom_end.rod_bolts, .15, .5),
    "rod-bearing-upper": Shape(lambda: bottom_end.rod_shell("upper"), .06, .25),
    "rod-bearing-lower": Shape(lambda: bottom_end.rod_shell("lower"), .06, .25),
    "piston": Shape(bottom_end.piston, .1, .25),
    "piston-pin": Shape(bottom_end.piston_pin, .1, .4),
    "compression-ring": Shape(lambda: bottom_end.ring("top"), .06, .2),
    "compression-ring-second": Shape(lambda: bottom_end.ring("second"), .06, .2),
    "oil-ring": Shape(lambda: bottom_end.ring("oil"), .1, .3),
    "cylinder-head": Shape(top_end.cylinder_head, .15, .4),
    "head-gasket": Shape(top_end.head_gasket, .15, .3),
    "head-bolts": Shape(top_end.head_bolts, .1, .5),
    "valve-intake": Shape(lambda: top_end.valve("intake"), .08, .35),
    "valve-exhaust": Shape(lambda: top_end.valve("exhaust"), .08, .35),
    "valve-spring": Shape("spring"),
    "valve-spring-retainer": Shape(top_end.retainer, .1, .4),
    "valve-keepers": Shape(top_end.keepers, .1, .5),
    "valve-stem-seal": Shape(top_end.stem_seal, .1, .5),
    "lash-adjuster": Shape(top_end.lash_adjuster, .05, .35),
    "cam-follower": Shape(top_end.cam_follower, .06, .35),
    "camshaft": Shape(top_end.camshaft, .06, .3),
    "camshaft-bearing": Shape(top_end.cam_bearing, .06, .25),
    "camshaft-bearing-front": Shape(lambda: top_end.cam_bearing(True), .06, .25),
    "camshaft-plate": Shape(top_end.cam_plate, .15, .4),
    "spark-plug": Shape(top_end.spark_plug, .1, .45),
    "valve-cover": Shape(covers.valve_cover, .15, .35),
    "valve-cover-gasket": Shape(covers.cover_gasket),
    "oil-filler-cap": Shape(covers.filler_cap, .15, .4),
    "large-sprocket": Shape(timing.large_sprocket, .1, .35),
    "crankshaft-sprocket": Shape(timing.crank_sprocket, .1, .35),
    "timing-belt": Shape(timing.belt, .1, .35),
    "belt-guide-rear": Shape(lambda: timing.guide("camshaft"), .1, .25),
    "belt-guide-front": Shape(lambda: timing.guide("crankshaft"), .1, .25),
    "tensioner-roller": Shape(timing.tensioner_roller, .1, .35),
    "tensioner-plate": Shape(timing.tensioner_plate, .15, .4),
    "tensioner-bolts": Shape(timing.tensioner_bolts, .15, .5),
    "sprocket-bolt": Shape(timing.sprocket_bolt, .15, .4),
    "timing-cover": Shape(covers.timing_cover, .15, .35),
    "timing-cover-plug": Shape(covers.cover_plug, .15, .4),
    "front-cover": Shape(covers.front_cover, .15, .35),
    "oil-seal": Shape(covers.oil_seal, .15, .4),
    "auxiliary-shaft-cover": Shape(covers.aux_cover, .15, .4),
    "auxiliary-shaft": Shape(oil_side.auxiliary_shaft, .1, .35),
    "auxiliary-bearing-front": Shape(lambda: oil_side.aux_bearing("front"), .06, .25),
    "auxiliary-bearing-rear": Shape(lambda: oil_side.aux_bearing("rear"), .06, .25),
    "auxiliary-shaft-plate": Shape(oil_side.aux_plate, .15, .4),
    "distributor-gear": Shape(oil_side.drive_gear, .1, .4),
    "distributor": Shape(oil_side.distributor, .15, .35),
    "oil-pump-shaft": Shape(oil_side.pump_shaft, .1, .5),
    "oil-pump-body": Shape(oil_side.pump_body, .12, .35),
    "oil-pump-inner-rotor": Shape(oil_side.inner_rotor, .08, .35),
    "oil-pump-outer-rotor": Shape(oil_side.outer_rotor, .08, .25),
    "oil-pump-cover": Shape(oil_side.pump_cover, .12, .35),
    "oil-pump-bolts": Shape(oil_side.pump_bolts, .15, .5),
    "oil-pickup": Shape(oil_side.pickup, .15, .35),
    "oil-pan": Shape(oil_side.oil_pan, .15, .35),
    "oil-pan-bolts": Shape(oil_side.pan_bolts, .2, .7),
    "oil-filter": Shape(oil_side.oil_filter, .15, .3),
    "crankshaft-pulley": Shape(covers.crank_pulley, .12, .25),
    "pulley-bolt": Shape(covers.pulley_bolt, .15, .4),
    "flywheel": Shape(covers.flywheel, .15, .2),
    "ring-gear": Shape(covers.ring_gear, .2, .15),
    "flywheel-bolts": Shape(covers.flywheel_bolts, .15, .5),
    "pilot-bearing": Shape(covers.pilot_bearing, .15, .4),
}

PARTS = []


def add(key, shape, name, es, material, exact, source, catalogue=(), id="", **rest):
    """`id` is that of the diagnosis guide (cars/1983-gt-coupe/guide) where it has the part."""
    PARTS.append(Part(key, shape, name, es, material, exact, source, catalogue=tuple(catalogue), id=id or shape, **rest))


# --- Outside -----------------------------------------------------------------------------------------------------
spins = lambda ratio, axis=(0, 0, 1): {"move": "turn", "axis": axis, "ratio": ratio}
along_drive = lambda t: tuple(np.array(t) * np.array(oil_side._up.tolist() + [0]))

add("oil-filler-cap", "oil-filler-cap", "Oil filler cap", "Tapa de llenado de aceite", "plastic", "scan", "place and size measured on the scan", [(279, "1")], at=FACE, apart=(0, 850, 0), step=1)
for c in K.CYLINDERS:
    x, y = top_end.plug_line(0)
    add(f"spark-plug-{c}", "spark-plug", f"Spark plug, cylinder {c}", f"Bujía, cilindro {c}", "ceramic and steel", "manual", "14 mm thread manual p. 32, 16 mm hexagon manual p. 420, angle and reach from the drawing on manual p. 113",
        [(296, "10")], at=(x, K.head + y, K.cylinder_z(c) - S.valves.half_spacing), turned=PLUG, apart=(-107, 119, 0), step=1, id="spark-plugs")
add("oil-filter", "oil-filter", "Oil filter", "Filtro de aceite", "painted steel", "scan", "place measured in three photos, good to 2 mm; 93 x 130 mm, the shop's Wega WO-300", [(255, "2")], at=(S.block.filter_face, S.block.filter_y, S.block.filter_z), apart=(170, 0, 0), step=1)
add("distributor", "distributor", "Distributor (simplified)", "Distribuidor (simplificado)", "plastic", "scan", "top of the cap measured on the scan, the rest simplified", [(290, "1")], at=oil_side.drive(0), turned=LEAN, apart=(330, 150, 0), step=1)
add("distributor-gear", "distributor-gear", "Distributor gear, drives the oil pump", "Engranaje del distribuidor, mueve la bomba de aceite", "hardened steel", "estimated", "place from the scan, size from the drawing on catalogue p. 290",
    [(290, "28")], at=oil_side.drive(0), turned=LEAN, apart=(330, 60, 0), step=1, motion=spins(-.5, (*oil_side._up.tolist(), 0)))

# --- Timing drive --------------------------------------------------------------------------------------------------
add("pulley-bolt", "pulley-bolt", "Crankshaft pulley bolt and washer", "Bulón y arandela de la polea del cigüeñal", "steel", "drawing", "catalogue p. 259", [(259, "4"), (259, "3")], apart=(0, 0, 420), step=2, motion=spins(-1))
add("crankshaft-pulley", "crankshaft-pulley", "Crankshaft pulley", "Polea del cigüeñal", "cast iron", "scan", "simplified; rim and grooves measured in the photos", [(259, "2")], apart=(0, 0, 340), step=2, motion=spins(-1))
add("timing-cover-plug", "timing-cover-plug", "Plug over the timing mark", "Tapón de la marca de distribución", "rubber", "drawing", "catalogue p. 251, manual p. 41", [(251, "12")], apart=(0, 0, 290), step=3)
add("timing-cover", "timing-cover", "Timing belt cover", "Tapa de la correa de distribución", "chromed sheet steel", "scan", "depth and clearance round the belt measured on the scan, outline follows the belt", [(251, "8")], apart=(0, 0, 250), step=3)
add("belt-guide-front", "belt-guide-front", "Timing belt guide disc, crankshaft", "Disco guía de la correa, cigüeñal", "sheet steel", "drawing", "catalogue p. 245", [(245, "11")], at=(0, 0, S.timing.plane + S.timing.sprocket_width / 2), apart=(0, 0, 200), step=4, motion=spins(-1))
add("timing-belt", "timing-belt", "Timing belt", "Correa de distribución", "belt rubber", "catalogue", "129 teeth and 22 mm from the shop listing G41129X22, path from the photo on manual p. 23", [(245, "10")], at=(0, 0, S.timing.plane), apart=(0, 0, 165), step=4, motion={"move": "belt"})
add("tensioner-bolts", "tensioner-bolts", "Belt tensioner bolts", "Bulones del tensor", "steel", "drawing", "place from the photo on manual p. 23", [(245, "13"), (245, "14")], at=(*timing._pivot, S.timing.plane), apart=(0, 0, 150), step=5)
r = -S.timing.crank_teeth * S.timing.pitch / 2 / np.pi / (S.timing.tensioner_radius + timing.back)
add("tensioner-roller", "tensioner-roller", "Belt tensioner roller", "Rodillo tensor de la correa", "steel", "drawing", "photo on manual p. 23, good to 2 mm", [(245, "12")], at=(*K.tensioner, S.timing.plane), apart=(0, 0, 125), step=5, motion=spins(-r))
add("tensioner-plate", "tensioner-plate", "Belt tensioner arm", "Placa del tensor de la correa", "steel", "drawing", "photo on manual p. 23 and catalogue p. 245", [(245, "12")], at=(*timing._pivot, S.timing.plane), apart=(0, 0, 90), step=5)
for key, name, es, at, turn in (("camshaft", "camshaft", "árbol de levas", (*K.cam_axis, S.timing.plane), 0.0), ("auxiliary-shaft", "auxiliary shaft", "árbol auxiliar", (S.timing.aux_x, S.timing.aux_y, S.timing.plane), timing.aux_turn())):
    figs = ("8", "7") if key == "camshaft" else ("6", "5")
    add(f"{key}-sprocket-bolt", "sprocket-bolt", f"Bolt and washer, {name} sprocket", f"Bulón y arandela, piñón del {es}", "steel", "drawing", "catalogue p. 245", [(245, f) for f in figs], at=at, apart=(0, 0, 130), step=5, motion=spins(-.5))
    add(f"{key}-sprocket", "large-sprocket", f"Belt sprocket, {name}", f"Piñón del {es}", "sintered steel", "manual", "38 teeth counted in the photo on manual p. 23", [(245, "2")], at=at, turned=about("z", turn), apart=(0, 0, 80), step=6, motion=spins(-.5))
add("belt-guide-rear", "belt-guide-rear", "Timing belt guide disc, camshaft", "Guía de la correa, árbol de levas", "sheet steel", "scan", "62 mm radius measured on the scan", [(245, "3")], at=(*K.cam_axis, S.timing.plane - S.timing.sprocket_width / 2), apart=(0, 0, 50), step=6, motion=spins(-.5))
add("crankshaft-sprocket", "crankshaft-sprocket", "Belt sprocket, crankshaft", "Piñón del cigüeñal", "sintered steel", "manual", "19 teeth counted in the photo on manual p. 23", [(245, "1")], at=(0, 0, S.timing.plane), apart=(0, 0, 115), step=6, motion=spins(-1))

# --- Valve gear ------------------------------------------------------------------------------------------------------
add("valve-cover", "valve-cover", "Valve cover", "Tapa de balancines", "sheet steel", "scan", "walls, flange, bolts and rounded ends measured in five photos and on the scan, good to 3 mm; its rear end stands 5 mm too far back, to clear the camshaft", [(247, "21")], at=FACE, apart=(0, 720, 0), step=7)
add("valve-cover-gasket", "valve-cover-gasket", "Valve cover gasket", "Junta de la tapa de balancines", "cork", "estimated", "follows the rail of the head", [(247, "22")], at=FACE, apart=(0, 690, 0), step=7)
HEAD = 420  # how far the head lifts; everything in it moves as far or a little less or more
flip = {"intake": Rotation.identity(), "exhaust": about("y", 180)}
for c in K.CYLINDERS:
    for kind, es in (("exhaust", "escape"), ("intake", "admisión")):
        up, z = np.array([*K.valve_axis(kind)[1], 0]), K.valve_z(c, kind)
        foot = np.array([*K.valve_axis(kind)[0], z])
        centre = K.follower(kind)[0]
        moves = {"cylinder": c, "valve": kind}
        where, dónde = f"{kind}, cylinder {c}", f"{es}, cilindro {c}"
        lifted = lambda d: tuple(np.array([0, HEAD, 0]) + d * up)
        add(f"cam-follower-{kind}-{c}", "cam-follower", f"Cam follower, {where}", f"Balancín, {dónde}", "hardened steel", "estimated", "shape from the drawing on manual p. 120, lever ratio 1.64", [(247, "6")],
            at=(*centre, z), turned=flip[kind], apart=(0, HEAD + 125, 0), step=8, motion={"move": "follower", **moves})
        add(f"lash-adjuster-{kind}-{c}", "lash-adjuster", f"Hydraulic lash adjuster, {where}", f"Compensador hidráulico (botador), {dónde}", "hardened steel", "manual", "21.40 mm across manual p. 16, shape from the drawing on manual p. 25", [(247, "7")],
            at=(-K.SIDE[kind] * S.head.adjuster_offset, K.head, z), apart=(0, HEAD + 75, 0), step=9, id="lash-adjusters")
        add(f"valve-keepers-{kind}-{c}", "valve-keepers", f"Valve keepers, {where}", f"Trabas del resorte, {dónde}", "hardened steel", "estimated", "fit the stem and the retainer", [(247, "20")], at=foot, turned=upright(kind), apart=lifted(100), step=9, motion={"move": "valve", **moves})
        add(f"valve-spring-retainer-{kind}-{c}", "valve-spring-retainer", f"Valve spring retainer, {where}", f"Retén del resorte, {dónde}", "steel", "estimated", "fits the spring", [(247, "19")], at=foot, turned=upright(kind), apart=lifted(80), step=9, motion={"move": "valve", **moves})
        add(f"valve-spring-{kind}-{c}", "valve-spring", f"Valve spring, {where}", f"Resorte de válvula, {dónde}", "spring steel", "manual", "installed length manual p. 118; wire and coil follow from the loads on manual p. 16", [(247, "18")],
            at=foot + top_end.spring_seat * up, turned=upright(kind), apart=lifted(55), step=9, motion={"move": "spring", **moves})
        add(f"valve-stem-seal-{kind}-{c}", "valve-stem-seal", f"Valve stem seal, {where}", f"Sello del vástago, {dónde}", "rubber", "drawing", "manual p. 118", [(247, "17")], at=foot, turned=upright(kind), apart=lifted(35), step=9, id="valve-stem-seals")
        size = {"intake": "44.6 mm across, stem 8.70 mm", "exhaust": "38.1 mm across, stem 8.67 mm"}[kind]
        add(f"valve-{kind}-{c}", f"valve-{kind}", f"{kind.capitalize()} valve, cylinder {c}", f"Válvula de {es}, cilindro {c}", "hardened steel", "manual", f"{size}, manual p. 14 and p. 15", [(247, "14" if kind == "intake" else "16")],
            at=foot, turned=upright(kind), apart=lifted({"intake": -42, "exhaust": -75}[kind]), step=9, motion={"move": "valve", **moves})
add("camshaft-plate", "camshaft-plate", "Camshaft retaining plate", "Placa retén del árbol de levas", "steel", "drawing", "manual p. 117", [(247, "3")], at=(*K.cam_axis, 0), apart=(0, HEAD, -60), step=8)
add("camshaft-seal", "oil-seal", "Front oil seal, camshaft", "Sello de aceite delantero, árbol de levas", "rubber", "drawing", "catalogue p. 247", [(247, "5")], at=(*K.cam_axis, S.head.front), apart=(0, HEAD, 60), step=8, id="front-oil-seals")
add("camshaft", "camshaft", "Camshaft", "Árbol de levas", "hardened steel", "manual", "journals manual p. 12; lobes worked out from the lift and timing on manual p. 13, which belong to the camshaft D4FZ-6250-A. The SP engine has its own, 78BR-6250-A, catalogue p. 248, for which neither book gives them", [(247, "1")], at=(*K.cam_axis, 0), apart=(0, HEAD + 185, 0), step=8, motion=spins(-.5))
for i, z in enumerate((sum(S.camshaft.front_bearing) / 2, K.main_z(2), K.main_z(4), -S.camshaft.rear_journal), 1):
    add(f"camshaft-bearing-{i}", "camshaft-bearing-front" if i == 1 else "camshaft-bearing", f"Camshaft bearing {i}", f"Cojinete del árbol de levas {i}", "white metal on steel", "manual", "45.05 mm bore, manual p. 13", [(247, "2")], id="camshaft-bearing",
        at=(*K.cam_axis, z), apart=(0, HEAD + 65, 0), step=9)
add("head-bolts", "head-bolts", "Cylinder head bolts (10)", "Bulones de la tapa de cilindros (10)", "steel", "estimated", "ten bolts manual p. 51, places from the drawings on catalogue p. 240 and p. 247", [(247, "12")], at=FACE, apart=(0, HEAD + 230, 0), step=9)
add("cylinder-head", "cylinder-head", "Cylinder head", "Tapa de cilindros", "cast iron", "drawing", "section on manual p. 113; chamber 65.2 cm3 manual p. 9; bearings, guides and seats manual p. 13 and p. 14; ports where the manifolds in the photos meet the head", [(247, "8")], at=FACE, apart=(0, HEAD, 0), step=9)
add("head-gasket", "head-gasket", "Cylinder head gasket", "Junta de la tapa de cilindros", "steel and asbestos", "manual", "1.2 mm thick, manual p. 13", [(247, "11")], at=(0, K.deck, 0), apart=(0, 385, 0), step=9)

# --- Oil side ----------------------------------------------------------------------------------------------------------
add("oil-pan-bolts", "oil-pan-bolts", "Oil pan bolts", "Tornillos del cárter", "steel", "estimated", "sizes catalogue p. 256, places estimated", [(255, "9")], apart=(0, -470, 0), step=10)
add("oil-pan", "oil-pan", "Oil pan", "Cárter", "sheet steel", "drawing", "catalogue p. 255", [(255, "1")], apart=(0, -400, 0), step=10, id="oil-sump")
add("oil-pickup", "oil-pickup", "Oil pump pickup and strainer", "Colector de la bomba de aceite", "steel", "drawing", "catalogue p. 253, path estimated", [(253, "13")], apart=(60, -230, 0), step=11, id="oil-pump")
pump = lambda t: (float(100 - t * np.sin(oil_side.lean)), float(-60 - t * np.cos(oil_side.lean)), 0.0)
turns = spins(-.5, (*oil_side._up.tolist(), 0))
across = np.array([oil_side._up[1], -oil_side._up[0], 0]) * S.oil_pump.eccentricity
add("oil-pump-cover", "oil-pump-cover", "Oil pump cover", "Tapa de la bomba de aceite", "cast iron", "drawing", "catalogue p. 253", [(253, "4")], at=oil_side.drive(0), turned=LEAN, apart=pump(150), step=11, id="oil-pump")
add("oil-pump-outer-rotor", "oil-pump-outer-rotor", "Oil pump outer rotor", "Rotor exterior de la bomba de aceite", "sintered steel", "manual", "40 mm high manual p. 20, five hollows manual p. 26, width estimated", [(253, "3")], at=tuple(np.array(oil_side.drive(0)) + across), turned=LEAN, apart=pump(110), step=11,
    motion=spins(-.5 * S.oil_pump.inner_lobes / S.oil_pump.outer_hollows, (*oil_side._up.tolist(), 0)), id="oil-pump")
add("oil-pump-inner-rotor", "oil-pump-inner-rotor", "Oil pump inner rotor and shaft", "Rotor interior y eje de la bomba de aceite", "hardened steel", "manual", "40 mm high manual p. 20, four lobes manual p. 26, width estimated", [(253, "3")], at=oil_side.drive(0), turned=LEAN, apart=pump(60), step=11, motion=turns, id="oil-pump")
add("oil-pump-body", "oil-pump-body", "Oil pump body", "Cuerpo de la bomba de aceite", "cast iron", "drawing", "catalogue p. 253", [(253, "1")], at=oil_side.drive(0), turned=LEAN, apart=pump(0), step=11, id="oil-pump")
add("oil-pump-bolts", "oil-pump-bolts", "Oil pump bolts (2)", "Bulones de la bomba de aceite (2)", "steel", "estimated", "two bolts manual p. 64, places from the drawing on manual p. 110", at=oil_side.drive(0), turned=LEAN, apart=pump(200), step=11, id="oil-pump")
add("oil-pump-shaft", "oil-pump-shaft", "Oil pump drive shaft", "Eje intermedio de la bomba de aceite", "steel", "drawing", "catalogue p. 253, manual p. 65", [(253, "7")], at=oil_side.drive(0), turned=LEAN, apart=pump(-55), step=11, motion=turns, id="oil-pump")

# --- Pistons and rods ----------------------------------------------------------------------------------------------------
for c in K.CYLINDERS:
    z, pin_y, crank = K.cylinder_z(c), float(K.piston_pin(c, 0)), K.crankpin(c, 0)
    out = 255 + (0 if crank[1] > 0 else 2 * K.throw)  # so that all four come to rest in one row
    big, small = (*crank, z), (0, pin_y, z)
    way, of, de = {"cylinder": c}, f"cylinder {c}", f"cilindro {c}"
    add(f"piston-{c}", "piston", f"Piston, {of}", f"Pistón, {de}", "aluminium alloy", "manual", "95.96 mm across manual p. 16, weight manual p. 18; heights estimated", [(242, "10")], at=small, apart=(0, out + 88, 0), step=12, motion={"move": "piston", **way})
    add(f"piston-pin-{c}", "piston-pin", f"Piston pin, {of}", f"Perno de pistón, {de}", "hardened steel", "manual", "diameter, length and weight manual p. 18", [(242, "4")], at=small, apart=(0, out + 36, 0), step=12, motion={"move": "piston", **way})
    for i, (which, shape, name, es) in enumerate((("top", "compression-ring", "Top compression ring", "Aro de compresión superior"), ("second", "compression-ring-second", "Second compression ring", "Aro de compresión inferior"), ("oil", "oil-ring", "Oil control ring", "Aro de control de aceite"))):
        how = ("drawing", "manual p. 91; gap manual p. 18") if which == "oil" else ("manual", "1.97 mm thick, gap 0.38 mm, manual p. 18")
        add(f"{shape}-{c}", shape, f"{name}, {of}", f"{es}, {de}", "cast iron", *how, [(242, "11")], at=(0, pin_y + bottom_end.RING_HEIGHT[which], z), apart=(0, out + 88 + (62, 48, 34)[i], 0), step=12, motion={"move": "piston", **way})
    rod = {"motion": {"move": "rod", **way}, "at": big, "step": 12}
    add(f"connecting-rod-{c}", "connecting-rod", f"Connecting rod, {of}", f"Biela, {de}", "forged steel", "manual", "length and bores manual p. 18 and p. 19; outline made to match the weight on manual p. 19", [(242, "12")], apart=(0, out, 0), **rod)
    add(f"rod-bearing-upper-{c}", "rod-bearing-upper", f"Connecting rod bearing, upper half, {of}", f"Cojinete de biela, mitad superior, {de}", "white metal on steel", "manual", "clearance and bores manual p. 19", [(242, "15")], id="rod-bearing", apart=(0, out - 9, 0), **rod)
    add(f"rod-bearing-lower-{c}", "rod-bearing-lower", f"Connecting rod bearing, lower half, {of}", f"Cojinete de biela, mitad inferior, {de}", "white metal on steel", "manual", "clearance and bores manual p. 19", [(242, "15")], id="rod-bearing", apart=(0, out - 22, 0), **rod)
    add(f"rod-cap-{c}", "rod-cap", f"Connecting rod cap, {of}", f"Tapa de biela, {de}", "forged steel", "manual", "bore manual p. 19; outline made to match the weight on manual p. 19", [(242, "12")], apart=(0, out - 32, 0), **rod)
    add(f"rod-bolts-{c}", "rod-bolts", f"Connecting rod bolts and nuts, {of}", f"Bulones y tuercas de biela, {de}", "steel", "estimated", "catalogue p. 242", [(242, "13"), (242, "14")], apart=(0, out - 46, 0), **rod)

# --- Rear end --------------------------------------------------------------------------------------------------------------
for key, name, es, material, exact, source, fig, back in (
        ("flywheel-bolts", "Flywheel bolts (6)", "Bulones del volante (6)", "steel", "manual", "six bolts manual p. 59, size estimated", "21", -280),
        ("ring-gear", "Starter ring gear", "Corona de arranque", "hardened steel", "catalogue", "132 teeth, 286 mm across: Traxion M-552, sold for the Taunus 2.0 and 2.3", "22", -190),
        ("flywheel", "Flywheel", "Volante", "cast iron", "drawing", "catalogue p. 298, size estimated", "20", -140)):
    add(key, key, name, es, material, exact, source, [(298, fig)], apart=(0, 0, back), step=13, motion=spins(-1))
add("pilot-bearing", "pilot-bearing", "Clutch pilot bearing", "Cojinete piloto", "steel", "manual", "21.0 mm bore manual p. 12, 4.25 mm deep manual p. 123", apart=(0, 0, -90), step=13, motion=spins(-1))

seal_face = S.block.front + S.front_cover.depth

# --- Front covers, crankshaft --------------------------------------------------------------------------------------------------
add("front-seal", "oil-seal", "Front oil seal, crankshaft", "Sello de aceite delantero, cigüeñal", "rubber", "drawing", "catalogue p. 251, the same seal as on the camshaft", [(251, "6")], at=(0, 0, seal_face), apart=(0, 0, 110), step=14, id="front-oil-seals")
add("front-cover", "front-cover", "Crankshaft seal cover", "Placa soporte del sello del cigüeñal", "aluminium alloy", "drawing", "catalogue p. 251", [(251, "1")], apart=(0, 0, 70), step=14)
aux = (S.timing.aux_x, S.timing.aux_y, 0)
ASIDE = 220  # the auxiliary shaft and what is on it move clear of the timing drive
add("auxiliary-shaft-seal", "oil-seal", "Front oil seal, auxiliary shaft", "Sello de aceite delantero, árbol auxiliar", "rubber", "drawing", "catalogue p. 251, the same seal as on the camshaft", [(251, "5")], at=(*aux[:2], seal_face), apart=(ASIDE, 0, 215), step=14, id="front-oil-seals")
add("auxiliary-shaft-cover", "auxiliary-shaft-cover", "Auxiliary shaft seal cover", "Placa soporte del sello del árbol auxiliar", "aluminium alloy", "drawing", "catalogue p. 251", [(251, "2")], at=aux, apart=(ASIDE, 0, 190), step=14)
for b in range(1, 6):
    z, rear = K.main_z(b), b == 5
    kind = "thrust-bearing" if b == 3 else "main-bearing"
    label, es = (f"Main bearing {b}", f"Cojinete de bancada {b}") if b != 3 else ("Main bearing 3, takes the thrust", "Cojinete de bancada central")
    fig = [(242, "3" if b == 3 else "2")]
    add(f"main-cap-bolts-{b}", "main-cap-bolts", f"Main bearing cap bolts {b}", f"Bulones de la tapa de bancada {b}", "steel", "estimated", "catalogue p. 240", [(240, "3")], at=(0, 0, z), apart=(0, -330, 0), step=15)
    add(f"main-cap-{b}", "main-cap-rear" if rear else "main-cap", f"Main bearing cap {b}", f"Tapa de bancada {b}", "cast iron", "manual", "bore manual p. 10; outline from the drawing on catalogue p. 240", [(240, "1")], id="main-cap", at=(0, 0, z), apart=(0, -245, 0), step=15)
    for half, mitad, move in (("lower", "inferior", -215), ("upper", "superior", -75)):
        add(f"main-bearing-{half}-{b}", f"{kind}-{half}", f"{label}, {half} half", f"{es}, mitad {mitad}", "white metal on steel", "manual", "bores and clearance manual p. 10 to p. 12, oil groove in the upper half manual p. 12", fig, at=(0, 0, z), apart=(0, move, 0), step=15, id="crank-bearings")
add("rear-seal", "rear-seal", "Crankshaft rear oil seal", "Sello trasero del cigüeñal", "rubber", "drawing", "manual p. 94, catalogue p. 242", [(242, "17")], apart=(0, 0, -80), step=15, id="rear-oil-seal")
add("crankshaft", "crankshaft", "Crankshaft", "Cigüeñal", "forged steel", "manual", "journals, stroke and endplay manual p. 11; webs and counterweights from the drawing on catalogue p. 242", [(242, "1")], apart=(0, -150, 0), step=15, motion=spins(-1))

# --- Auxiliary shaft and block ----------------------------------------------------------------------------------------------------
add("auxiliary-shaft-plate", "auxiliary-shaft-plate", "Auxiliary shaft retaining plate", "Placa retén del árbol auxiliar", "steel", "drawing", "manual p. 110", [(242, "7")], at=aux, apart=(ASIDE, 0, 170), step=16)
add("auxiliary-shaft", "auxiliary-shaft", "Auxiliary shaft: drives distributor, oil pump and fuel pump", "Árbol auxiliar: mueve distribuidor, bomba de aceite y bomba de nafta", "hardened steel", "manual", "journals manual p. 11; order of its parts manual p. 110; place from the photo on manual p. 23 and the scan", [(242, "5")],
    at=aux, turned=about("z", timing.aux_turn()), apart=(ASIDE, 0, 100), step=16, motion=spins(-.5))
for which, delantero, fig in (("front", "delantero", "9"), ("rear", "trasero", "6")):
    add(f"auxiliary-bearing-{which}", f"auxiliary-bearing-{which}", f"Auxiliary shaft bearing, {which}", f"Cojinete {delantero} del árbol auxiliar", "white metal on steel", "manual", "42.02 mm bore, manual p. 11", [(242, fig)], at=aux, apart=(ASIDE, 0, -30 if which == "front" else 0), step=16)
for i, (z, where) in enumerate(zip(S.block.core_plug_z, ("front", "middle", "rear")), 1):
    how = ("drawing", "38 mm bore manual p. 10; hidden in the photos, place from the drawing on catalogue p. 240") if where == "front" else ("scan", "38 mm bore manual p. 10; place measured in the photos")
    add(f"core-plug-side-{i}", "core-plug-side", f"Core plug, side, {where}", f"Tapón del bloque, lateral {('delantero', 'central', 'trasero')[i - 1]}", "sheet steel", *how, [(240, "4")],
        at=(-S.block.core_plug_face, S.block.core_plug_y, z), turned=about("y", 90), apart=(-70, 0, 0), step=17, id="core-plugs")
add("core-plug-rear", "core-plug-rear", "Core plug, rear face", "Tapón del bloque, cara trasera", "sheet steel", "manual", "52 mm bore manual p. 10", [(240, "5")], at=(0, S.block.core_plug_rear_y, -S.block.rear), apart=(0, 0, -70), step=17, id="core-plugs")
add("cylinder-block", "cylinder-block", "Cylinder block", "Bloque de cilindros", "cast iron", "manual", "bores and bearing seats manual p. 8 to p. 10; outside simplified from catalogue p. 240", [(240, "1")], step=18)
