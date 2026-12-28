"""Builds drivetrain.glb and drivetrain.json from measurements.py, and from where ../engine/engine.json puts the crankshaft.

Usage: ../../tools/heavy ~/.venvs/taunus-drivetrain/bin/python build.py [--check] [--pictures]

--check also looks for parts that go through each other, standing still and turning in every gear, and compares the model
with the points measured in the photos. --pictures draws everything in checks/. Without either it takes about 3 seconds.
Needs Python 3.12 with cadquery, manifold3d 4, scipy, numba and pillow.
"""
import json
import struct
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import axle as A
import brakes as B
import clutch as C
import gearbox as G
import measurements as M
import propshaft as P
import suspension as U
from shapes import ball, ball_bearing, cylinder, outline, prism, put, rod, turned, union, wire

HERE = Path(__file__).resolve().parent
MATERIALS = {                                      # one plain colour each, as seen (sRGB)
    "cast iron": (.36, .37, .38), "steel": (.60, .61, .63), "gear steel": (.66, .64, .60), "painted steel": (.17, .18, .19), "aluminium": (.72, .73, .74),
    "bronze": (.74, .58, .32), "rubber": (.10, .10, .11), "friction material": (.45, .36, .29), "plastic": (.14, .14, .15), "silver paint": (.70, .71, .72),
    "bearing steel": (.70, .72, .75), "wire": (.30, .31, .33), "white print": (.91, .91, .89),
}
SAY = {"scan": "scan", "manual": "manual", "catalogue": "catalogue", "drawing": "drawing", "estimated": "estimated"}


@dataclass
class Part:
    node: str
    name: str
    es: str
    body: object                                   # a closed solid in millimetres
    place: object                                  # 3x4 matrix, millimetres, into the car's frame
    material: str
    catalogue: list
    exact: str
    source: str
    explode: tuple
    step: int
    id: str = ""
    shared: bool = False
    note: str = ""


def placed(origin, axes):
    return np.c_[axes, origin]


ORIGIN, AXES = M.gearbox_frame()
BOX, BOX_LEVEL = placed(ORIGIN, AXES), placed(*M.gearbox_frame(True))
CASTING = placed(*M.pinion_frame())
LEVEL = placed(np.array(M.AXLE_AT), np.eye(3))
CAR = placed(np.zeros(3), np.eye(3))


def then(place, local):
    """First local, then place."""
    a, b = np.vstack([place, [0, 0, 0, 1]]), np.vstack([local, [0, 0, 0, 1]])
    return (a @ b)[:3]


def side_of(place, side):
    """A part drawn for the driver's side about z = outwards, put on either side by turning it about the vertical."""
    turn = np.diag([side, 1.0, side])
    return then(placed(place[:, 3], place[:, :3]), np.c_[turn, np.zeros(3)] @ np.vstack([np.array(A.CROSS_X, float), [0, 0, 0, 1]]))


def lever_line():
    """The gear lever's ball and points on its stick, in the car."""
    ball = M.gearbox_to_car((0, M.LEVER_PIVOT_Y, M.LEVER_S))[0]
    first = np.array(M.STICK[0], float)
    return [ball, ball + (first - ball) * .4 + [0, 0, -2], *M.STICK]


SIDES = ((1, "left", "driver's side", "izquierdo"), (-1, "right", "passenger's side", "derecho"))
T9 = "layout and proportions from the catalogue's drawing"


def gear_pattern():
    """Thin strokes on the flat insert. Letter sizes and gate spacing estimated from 162322 and 162325."""
    letters = {
        "R": [[(0, 0), (0, 5), (2.5, 5), (3.4, 4.2), (3.4, 3.2), (2.5, 2.5), (0, 2.5)], [(1.5, 2.5), (3.6, 0)]],
        "1": [[(.5, 4), (2, 5), (2, 0)]],
        "2": [[(0, 4), (.8, 5), (2.6, 5), (3.4, 4.2), (3.4, 3.4), (0, 0), (3.5, 0)]],
        "3": [[(0, 5), (3.4, 5), (1.4, 2.8), (2.6, 2.8), (3.4, 2), (3.4, .8), (2.6, 0), (.6, 0), (0, .7)]],
        "4": [[(2.7, 0), (2.7, 5), (0, 1.5), (3.8, 1.5)]],
        "5": [[(3.4, 5), (.3, 5), (0, 2.8), (2.6, 2.8), (3.4, 2), (3.4, .8), (2.6, 0), (.6, 0), (0, .7)]],
    }
    paths = [[(-12, 0), (12, 0)]]
    for x, high, low in zip((-12, -4, 4, 12), "R135", " 24 "):
        paths.append([(x, -4 if low.strip() else 0), (x, 4)])
        for letter, y in ((high, 5.5), (low, -10.5)):
            paths.extend(np.array(line) + [x - 1.7, y] for line in letters.get(letter, []))
    strokes = []
    for path in paths:
        for a, b in zip(np.array(path), np.array(path)[1:]):
            along = (b - a) / np.linalg.norm(b - a)
            side = np.array([-along[1], along[0]]) * .42
            a, b = a - .22 * along, b + .22 * along
            strokes.append(prism(outline([a - side, b - side, b + side, a + side]), 0, .16))
    return union(strokes)


def parts():
    out = []

    def add(node, name, es, body, place, material, figs, exact, source, explode, step, id=None, shared=False, note=""):
        figs = figs if isinstance(figs, list) else [figs]                 # (page, number, number ...), or a list of such
        out.append(Part(node, name, es, body, place, material, [{"page": page, "fig": f} for page, *numbers in figs for f in numbers], exact, source, tuple(explode), step, id or node, shared, note))

    # --- Clutch
    add("clutch-disc", "Clutch driven plate", "Disco de embrague", C.driven_plate(), BOX, "friction material", (298, "18"), "catalogue", "215 mm, six springs, 23 splines x 1 in: Wobron 67066, docs/shop/more.json", (0, 0, -.20), 9)
    add("clutch-pressure-plate", "Clutch cover and pressure plate", "Placa de presión del embrague", C.pressure_plate(), BOX, "steel", (298, "19", "15"), "drawing", "drawing, scaled with the 215.9 mm plate; bolt circle estimated", (0, 0, -.28), 8)
    add("clutch-release-bearing", "Clutch release bearing", "Collar y cojinete de desembrague", C.release_bearing(), BOX, "bearing steel", (298, "16"), "catalogue", "33.5 x 64 x 43 mm: VKC 5008, docs/shop/more.json", (0, 0, -.38), 7)
    add("clutch-fork", "Clutch release fork", "Horquilla de desembrague", C.fork(), BOX, "painted steel", (298, "11", "13"), "drawing", "drawing, scaled with the 215.9 mm plate", (.12, -.04, -.43), 7)
    add("clutch-fork-boot", "Clutch fork gaiter", "Guardapolvo de la horquilla", C.fork_boot(), BOX, "rubber", (298, "6"), "drawing", "drawing; fits the window in the bell housing", (.30, 0, -.44), 5)
    add("clutch-cable", "Clutch cable", "Cable de embrague", C.cable(), CAR, "plastic", (143, "25"), "scan", "route measured where it shows, beside the pan, over the front rail and at the bulkhead, 3 to 10 mm; under the brake servo it is estimated. Its sheath is 1250 mm long this way, about 100 more than the cable that shops sell would leave (1335 mm with its bare ends, Fremec 187, docs/shop/more.json)", (.22, .10, -.05), 3)

    add("engine-rear-plate", "Engine rear plate", "Placa trasera de motor", G.rear_plate(), BOX, "painted steel", (298, "5"), "drawing", "outline of the bell housing; the openings from the drawing", (0, -.01, -.16), 10)

    # --- Casings of the gearbox
    add("bell-housing", "Bell housing", "Cubrevolante (campana)", G.bell_housing(), BOX, "aluminium", (298, "1"), "drawing", "170 mm deep so that the standard input shaft reaches the crankshaft; bolts to the engine as in engine/dimensions.json; shape from the drawing", (0, -.02, -.56), 6)
    add("gearbox-case", "Gearbox case", "Carcasa de la caja", G.case(), BOX, "cast iron", (325, "2"), "drawing", "proportions of the section in the manual, p. 152, and of the catalogue's drawing; length follows from published distances to mount and lever", (0, -.06, -.76), 14)
    add("gearbox-cover", "Gearbox top cover", "Tapa de la caja", G.cover(), BOX, "painted steel", (325, "3", "5"), "drawing", "drawing; ten bolts, catalogue p. 326", (0, .62, -.76), 7)
    add("gearbox-extension", "Gearbox extension housing", "Extensión de la caja", G.extension(), BOX, "aluminium", (325, "11", "21"), "drawing", "777 mm overall, 730 to the lever and 533 to the mount are published for this gearbox (locust.org.uk); shape from the drawing", (0, -.06, -1.0), 8)
    add("input-bearing-retainer", "Front bearing retainer and guide sleeve", "Manguito de guía", G.retainer(), BOX, "cast iron", (325, "8", "9"), "drawing", "sleeve for the 33.5 mm release bearing, seal 28 x 40 x 8.2 mm (DBH 6682-5, docs/shop/more.json); the rest from the drawing", (0, -.02, -.64), 9)
    add("gearbox-rear-seal", "Gearbox rear oil seal", "Retén de aceite trasero", G.extension_seal(), BOX, "rubber", (325, "19"), "catalogue", "34.93 x 49.6 x 13 mm: DBH 6683-0, docs/shop/more.json", (0, -.06, -1.13), 5)
    add("reverse-light-switch", "Reversing light switch", "Interruptor de luz de retroceso", G.reverse_switch(), BOX, "plastic", (325, "23"), "drawing", "place from the manual, p. 154", (.14, .02, -1.0), 5)
    add("speedometer-gear", "Speedometer driven gear", "Engranaje conducido del velocímetro", G.speedo_gear(), BOX, "plastic", (325, "25", "26"), "drawing", "510 mm behind the engine; tooth count estimated", (.16, -.08, -1.0), 5)

    # --- Shafts and gears. They stand in line above the case when taken apart; each moves along the shaft by its place in it.
    middle = 300.0
    line = lambda s, up=.30: (0, up, -.76 - (s - middle) / 1000 * 1.0)
    aside = lambda s, out_=.30: (out_, .02, -.76 - (s - middle) / 1000 * 1.0)
    teeth = "teeth counted in the manual, p. 149-150; together they give the ratios Ford printed for the SP5. Size from the distance between the shafts, 72 mm, which is scaled from the section in the manual, p. 152"
    add("input-shaft", "Input shaft with fourth gear, 18 teeth", "Árbol primario", G.input_shaft(), BOX, "gear steel", (327, "2"), "drawing", "1 in shaft with 23 splines and 18 teeth, published for the type 9 box; " + T9, line(120), 11)
    add("input-shaft-bearing", "Input shaft ball bearing", "Cojinete de bolas del primario", ball_bearing(*M.BEARINGS["input"], 9, M.S["input bearing"][0]), BOX, "bearing steel", (327, "3"), "drawing", "standard size nearest to the section in the manual, p. 152", line(60), 11)
    add("main-shaft", "Main shaft with synchroniser hubs", "Árbol secundario", G.main_shaft(), BOX, "gear steel", [(327, "6"), (325, "24")], "drawing", T9, (0, .30, -.76), 13)
    add("gear-third", "Third gear, 21 teeth", "Piñón de 3ª velocidad", G._loose("3", "3", "3", -1, 16.1), BOX, "gear steel", (327, "13"), "manual", teeth, line(258, .42), 12, "gear-third")
    add("gear-second", "Second gear, 25 teeth", "Piñón de 2ª velocidad", G._loose("2", "2", "2", 1, 18.6, G.BIG12, G.SMALL12, 39), BOX, "gear steel", (327, "10"), "manual", teeth, line(292, .42), 12)
    add("gear-first", "First gear, 29 teeth", "Piñón de 1ª velocidad", G._loose("1", "1", "1", -1, 18.1, G.BIG12, G.SMALL12, 39), BOX, "gear steel", (327, "22"), "manual", teeth, line(410, .42), 12)
    add("gear-fifth", "Fifth gear, 19 teeth, with its synchroniser hub", "Piñón de 5ª velocidad", G.fifth_gear(), BOX, "gear steel", (327, "27"), "estimated", "the tooth count is not in any source: 19/44 gives the printed 0.82, and with a 19/33 input pair the 0.75 sold for the same gears", line(500, .42), 10)
    add("synchro-third-fourth", "Synchroniser sleeve, third and fourth gear", "Sincronizador de 3ª y 4ª", G.sleeve("34"), BOX, "gear steel", (327, "16"), "drawing", T9, line(200, .42), 12)
    add("synchro-first-second", "Synchroniser sleeve, first and second gear, with the reverse gear, 31 teeth", "Sincronizador de 1ª y 2ª con engranaje de retroceso", G.sleeve("12", G.BIG12, G.SMALL12, 39, 39.4), BOX, "gear steel", (327, "7"), "manual", teeth, line(340, .42), 12)
    add("synchro-fifth", "Synchroniser sleeve, fifth gear", "Sincronizador de 5ª", G.sleeve("5"), BOX, "gear steel", (327, "29"), "drawing", T9, line(552, .42), 10)
    add("baulk-rings-third-fourth", "Synchroniser rings, third and fourth gear", "Anillos sincronizadores de 3ª y 4ª", G.baulk_ring("4", -1) + G.baulk_ring("3", 1), BOX, "bronze", (327, "14"), "drawing", T9, line(214, .54), 12)
    add("baulk-rings-first-second", "Synchroniser rings, first and second gear", "Anillos sincronizadores de 1ª y 2ª", G.baulk_ring("2", -1, G.BIG12, G.SMALL12, 39) + G.baulk_ring("1", 1, G.BIG12, G.SMALL12, 39), BOX, "bronze", (327, "8"), "drawing", T9, line(345, .54), 12)
    add("baulk-ring-fifth", "Synchroniser ring, fifth gear", "Anillo sincronizador de 5ª", G.baulk_ring("5", 1), BOX, "bronze", (327, "32"), "drawing", T9, line(580, .42), 10)
    add("fifth-cone", "Synchroniser cone, fifth gear", "Cono sincronizador de 5ª", G.fifth_cone(), BOX, "gear steel", (327, "33"), "drawing", T9, line(620, .42), 10)
    add("main-shaft-bearing", "Main shaft ball bearing", "Cojinete de bolas del secundario", ball_bearing(*M.BEARINGS["main"], 9, M.S["rear bearing"][0]), BOX, "bearing steel", (327, "24"), "drawing", "standard size nearest to the section in the manual, p. 152", line(455, .42), 11)
    add("layshaft", "Layshaft gear cluster: 34, 29, 24, 16 and 15 teeth", "Tren fijo de engranajes", G.layshaft(), BOX, "gear steel", (327, "36", "35"), "manual", teeth, aside(300), 13)
    add("layshaft-pin", "Layshaft spindle", "Árbol intermediario", rod(M.LAY_PIN_D / 2, (0, -M.CENTRES, M.BELL + 1), (0, -M.CENTRES, 420), 28), BOX, "steel", (327, "37"), "drawing", T9, (.42, .02, -.76), 13)
    add("layshaft-bearing", "Layshaft ball bearing", "Cojinete de bolas del tren fijo", ball_bearing(*M.BEARINGS["layshaft"], 9, M.S["rear bearing"][0] + .5).translate(G.LAY), BOX, "bearing steel", (327, "38"), "drawing", "standard size nearest to the drawing", aside(390), 11)
    add("layshaft-fifth-gear", "Fifth gear on the layshaft, 44 teeth, with its nut", "Engranaje de 5ª del tren fijo", G.layshaft_fifth(), BOX, "gear steel", (327, "40", "42"), "estimated", "tooth count: see gear-fifth", aside(440), 10)
    add("reverse-idler", "Reverse idler gear", "Piñón intermedio de marcha atrás", G.idler(), BOX, "gear steel", (327, "43"), "estimated", "18 teeth estimated, they do not change the ratio; module chosen so that its two partners pass each other", (.20, -.02, -.76), 13)

    # --- Shift mechanism
    add("selector-rail", "Selector rail", "Eje de cambios", G.selector_rail(), BOX, "steel", (330, "1"), "drawing", T9 + "; height from the manual, p. 152", (0, .54, -.76), 10)
    add("selector-fork-third-fourth", "Selector fork, third and fourth gear", "Horquilla de 3ª y 4ª", G.fork("34"), BOX, "aluminium", (330, "6"), "drawing", T9, line(229, .66), 11)
    add("selector-fork-first-second", "Selector fork, first and second gear", "Horquilla de 1ª y 2ª", G.fork("12", 39.4), BOX, "aluminium", (330, "5"), "drawing", T9, line(330, .66), 11)
    add("selector-fork-fifth", "Selector fork, fifth gear", "Horquilla de 5ª", G.fork("5"), BOX, "aluminium", (330, "7"), "drawing", T9, line(470, .66), 10)
    add("reverse-lever", "Reverse relay lever", "Palanca intermedia de marcha atrás", G.reverse_lever(), BOX, "steel", (330, "9", "10", "8"), "drawing", T9, (.30, .16, -.76), 12)
    add("selector-interlock", "Selector block and interlock plate", "Palanca selectora y placa de bloqueo", G.reverse_selector(), BOX, "steel", (330, "16", "18"), "drawing", T9, line(280, .66), 11)
    lever = np.array(lever_line(), float)
    foot = M.gearbox_to_car((0, M.RAIL_UP - 12, M.LEVER_S))[0]
    stick = union([wire([*lever], 6.2, 12, 12), ball(13, lever[0], 24), rod(7, lever[0], foot, 16, 5), put(turned([(8, 0), (33, 0), (33, 4), (24, 7), (20, 18), (14, 26), (8, 26)], 40), M.gearbox_to_car((0, M.RAIL_UP + 29.1, M.LEVER_S))[0], AXES[:, 1])])
    add("gear-lever", "Gear lever", "Palanca de cambios", stick, CAR, "steel", (191, "1"), "scan", "the stick is measured in the photos 162302, 162305 and 162325; the ball joint from the drawing", (-.35, .34, 0), 2)
    top, low = np.array(M.KNOB_TOP), lever[-1]
    # Shear the upper rings towards the driver, keeping the bore on the measured stick.
    height = np.linalg.norm(top - low)
    grip = turned([(0, -7), (11, -7), (13, -5), (14, 1), (15, 23), (17, 39), (21, 53),
                   (25, 63), (26, 69), (25.6, 73), (24, 76), (21, height), (0, height)], 48)
    def on_stick(body):
        return put(body, low, top - low, (-1, 0, 0))

    def crown(p):
        x, y, z = p
        t = max(0, (z - 28) / (height - 28))
        # The insert and shoulders are a rounded square in 162325.
        gain = 1 + .13 * t * np.sin(2 * np.arctan2(y, x)) ** 2
        x, y = x * gain, y * gain
        return x, y, z + t * (.21 * x + .17 * y)

    knob = grip.warp(crown)
    knob = on_stick(knob - cylinder(6.3, -10, 1, 16))
    pattern = on_stick(gear_pattern().transform([[1, 0, 0, 0], [0, 1, 0, 0], [.21, .17, 1, height + .025]]))
    add("gear-knob", "Gear knob", "Perilla de la palanca de cambios", knob, CAR, "plastic", (191, "3"), "scan", "photos 162302, 162305, 162322 and 162325; taper and slope of the face estimated", (-.35, .46, 0), 1)
    add("gear-knob-pattern", "Gear pattern on the knob", "Diagrama de cambios de la perilla", pattern, CAR, "white print", (191, "3"), "scan", "R 1 3 5 over 2 4 in 162322 and 162325; stroke widths estimated", (-.35, .46, 0), 1)

    # --- Mount
    add("gearbox-mount", "Gearbox rubber mount", "Aislador del soporte trasero", G.mount(), BOX_LEVEL, "rubber", (165, "15", "18"), "drawing", "533 mm behind the engine (published); shape from the drawing and the photo of Gacri 70108, docs/shop/more.json", (0, -.16, -1.0), 5)
    add("gearbox-crossmember", "Gearbox crossmember", "Soporte trasero de motor", G.crossmember(), BOX_LEVEL, "painted steel", (165, "14", "21"), "drawing", "shape from the drawing; its length is estimated", (0, -.24, -1.0), 4)

    # --- Propeller shaft
    two = "The catalogue shows a shaft in two halves with a centre bearing and a rubber coupling (83BR-4602-A). In this car's photos one plain tube runs from the axle to the gearbox."
    add("propshaft", "Propeller shaft", "Árbol de transmisión (cardán)", P.shaft(), CAR, "silver paint", (127, "31"), "scan", "76 mm tube, its line and both its ends measured in eight photos, 162542 to 162608; the forks from the drawing", (-.42, -.05, 0), 3, note=two)
    cross = P.cross()
    add("propshaft-joint-front", "Universal joint, front", "Cruceta delantera", cross, P.cross_place(True), "bearing steel", (127, "32"), "catalogue", "27 mm cups, 61.85 mm across them: ETMA CR1042, docs/shop/more.json. This one is hidden in the photos", (-.28, -.02, .02), 3, "propshaft-joint", True)
    add("propshaft-joint-rear", "Universal joint, rear", "Cruceta trasera", cross, P.cross_place(False), "bearing steel", (127, "32"), "catalogue", "27 mm cups, 61.85 mm across them: ETMA CR1042, docs/shop/more.json; place from the photos", (-.28, -.02, 0), 3, "propshaft-joint", True)
    add("propshaft-slip-yoke", "Slip yoke on the gearbox", "Horquilla deslizante", P.slip_yoke(), BOX, "steel", (127, "2"), "estimated", "hidden in the photos; 34.9 mm neck to suit the seal, the splines are estimated", (-.16, -.04, -1.24), 4, note=two)

    # --- Rear axle
    add("rear-axle-housing", "Rear axle housing", "Cañonera del eje trasero", A.housing(), LEVEL, "cast iron", (131, "1"), "scan", "tubes, brackets, cover joint and nose measured in the photos, good to 3 mm; inside from the manual's section, p. 203", (0, 0, 0), 20)
    add("rear-axle-cover", "Differential cover", "Tapa del diferencial", A.cover(), LEVEL, "painted steel", (131, "17", "19", "20"), "scan", "outline, eight of its ten bolts and its depth (about 6000 points) measured in the photos, good to 2 mm", (0, 0, -.42), 6)
    add("pinion", "Drive pinion, 13 teeth", "Piñón de mando", A.pinion(), then(CASTING, np.c_[np.eye(3), [M.PINION_X, -M.HYPOID, 0]]), "gear steel", (131, "9"), "manual", "2.250 in from the axis, head 1.375 in, 1.125 in below the crown wheel: manual p. 223-224; 43/13 = 3.31", (0, -.22, .25), 12)
    add("crown-wheel", "Crown wheel, 43 teeth", "Corona", A.crown(), then(CASTING, A.CROSS_X), "gear steel", (131, "9"), "drawing", "181 mm across as in every Dana 30; ratio 3.31 from the catalogue, p. 132, for the manual gearbox from 1981", (.10, .0, -.26), 12)
    add("pinion-bearing-rear", "Pinion rear bearing", "Cojinete trasero del piñón", A.pinion_bearings("rear"), CASTING, "bearing steel", (131, "15", "16"), "drawing", "manual's section, p. 203", (0, -.22, .40), 13)
    add("pinion-bearing-front", "Pinion front bearing", "Cojinete delantero del piñón", A.pinion_bearings("front"), CASTING, "bearing steel", (131, "26", "27"), "drawing", "manual's section, p. 203", (0, -.22, .44), 12)
    add("pinion-seal", "Pinion oil seal", "Retén de aceite del piñón", A.pinion_seal(), CASTING, "rubber", (131, "24"), "catalogue", "39.42 x 80.26 x 14.25 mm: DBH 5205-5, docs/shop/more.json; place from the photos", (0, -.22, .48), 10)
    add("pinion-flange", "Pinion flange", "Brida de acople del cardán", P.pinion_flange(), CASTING, "steel", (131, "21"), "drawing", "joint 279 mm ahead of the axle in the photos; the fork from the manual's section, p. 203", (0, -.22, .54), 9)
    add("differential-case", "Differential case with the crown wheel's bolts", "Portacorona", A.diff_case(), then(CASTING, A.CROSS_X), "cast iron", (131, "3", "6"), "drawing", "manual's section, p. 203; ten bolts", (0, 0, -.26), 11)
    for side, where, whose, es in SIDES:
        s = f"-{where}"
        turn = side_of(CASTING, side)
        add("differential-bearing" + s, f"Differential bearing, {where}", f"Cojinete del diferencial {es}", None, turn, "bearing steel", (131, "10", "11"), "estimated", "size of Timken LM501349/310, which suits the manual's section, p. 203; no source names the bearing of this axle", (side * .16, 0, -.26), 12, "differential-bearing", True)
        add("side-gear" + s, f"Differential side gear, {where}, 16 teeth", f"Planetario {es}", None, turn, "gear steel", (131, "4", "5"), "drawing", "manual's section, p. 203; tooth count estimated", (side * .09, .16, -.26), 14, "side-gear", True)
    add("cross-pin", "Differential pin", "Eje de satélites", A.cross_pin(), CASTING, "steel", (131, "8"), "drawing", "manual's section, p. 203", (0, .30, -.26), 13)
    up, down = np.array([[1.0, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]]), np.array([[-1.0, 0, 0, 0], [0, 0, -1, 0], [0, -1, 0, 0]])
    for local, where, es, dy in ((up, "upper", "superior", .22), (down, "lower", "inferior", .10)):
        add(f"spider-gear-{where}", f"Differential spider gear, {where}, 10 teeth", f"Satélite {es}", None, then(CASTING, local), "gear steel", (131, "4", "7"), "drawing", "manual's section, p. 203; tooth count estimated", (0, dy, -.26), 14, "spider-gear", True)

    # --- What sits on either side of the axle
    shared = {
        "differential-bearing": A.side_bearing(), "side-gear": A.side_gear(), "spider-gear": A.spider_gear(), "half-shaft": A.half_shaft(), "wheel-bearing": A.wheel_bearing(),
        "rear-brake-drum": B.drum(), "rear-brake-shoe": B.shoe(), "rear-lower-arm": U.lower_arm(), "rear-lower-arm-bushes": U.lower_bushes(), "rear-upper-arm": U.upper_arm(),
        "rear-upper-arm-bushes": U.upper_bushes(), "rear-bump-rubber": U.bump_rubber(), "rear-spring": U.spring(),
    }
    single = {"back-plate": B.back_plate(), "cylinder": B.wheel_cylinder(), "springs": B.shoe_springs(), "adjuster": B.adjuster(), "shock": U.shock()}
    mirrored = lambda body, side: body if side > 0 else body.mirror((1, 0, 0))
    about = lambda body: body.transform(np.array(B.ABOUT_X, float))
    for side, where, whose, es in SIDES:
        s, fem = f"-{where}", es.replace("izquierdo", "izquierda").replace("derecho", "derecha")
        wheel, turning = side_of(LEVEL, side), side_of(CASTING, side)         # what turns stands with the splines of the side gears
        lift = lambda x, y=0.0, z=0.0: (side * x, y, z)
        add("half-shaft" + s, f"Half shaft, {where}", f"Palier {es}", None, turning, "steel", (131, "33", "31", "34"), "drawing", "flange at the drum measured in the photos; the rest from the drawing", lift(.46), 9, "half-shaft", True)
        add("wheel-bearing" + s, f"Rear wheel bearing, {where}", f"Cojinete del palier {es}", None, wheel, "bearing steel", (131, "30", "32"), "catalogue", "35 x 72 x 21.46 mm: Eva RW-507, docs/shop/more.json", lift(.38), 9, "wheel-bearing", True)
        add("rear-brake-drum" + s, f"Rear brake drum, {where}", f"Campana de freno trasera {fem}", None, turning, "cast iron", (160, "7"), "catalogue", "228.6 mm, 229.4 at most (manual p. 336); 70.5 mm high, friction face 53 mm wide: Raybestos AR6616, docs/shop/more.json; its open edge measured in the photos", lift(.62), 1, "rear-brake-drum", True)
        add("rear-brake-back-plate" + s, f"Rear brake back plate, {where}", f"Plato de freno trasero {es}", mirrored(about(single["back-plate"]), side), LEVEL, "painted steel", (160, "1"), "scan", "place, inspection hole and cable entry measured in the photos; shape from the drawing", lift(.10), 10, "rear-brake-back-plate")
        turn = np.array([[-1.0, 0, 0, 0], [0, 1, 0, 0], [0, 0, -1, 0]])
        flat = np.array([[1.0, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, 0]])
        front = then(LEVEL, np.c_[np.array(A.CROSS_X)[:, :3], [side * B.SHOE_X, 0, 0]])
        rear = then(front, flat)
        add("rear-brake-shoe-front" + s, f"Rear brake shoe, {where}, front", f"Zapata de freno trasera {fem}, delantera", None, front, "friction material", (160, "5", "6"), "manual", "lining 44.15 mm wide over 110 degrees, for a 228.6 mm drum: manual p. 336", lift(.24, 0, .09), 3, "rear-brake-shoe", True)
        add("rear-brake-shoe-rear" + s, f"Rear brake shoe, {where}, rear", f"Zapata de freno trasera {fem}, trasera", None, rear, "friction material", (160, "5", "6"), "manual", "lining 44.15 mm wide over 110 degrees, for a 228.6 mm drum: manual p. 336", lift(.24, 0, -.09), 3, "rear-brake-shoe", True)
        add("rear-wheel-cylinder" + s, f"Rear wheel cylinder, {where}", f"Cilindro de rueda trasero {es}", mirrored(single["cylinder"], side), LEVEL, "cast iron", (160, "2", "25"), "catalogue", "20.63 mm bore, from 1981 on: Imbasa 980301, docs/shop/more.json; shape from the photo of 12032. The manual's 19 mm is for earlier cars", lift(.24, .12), 5, "rear-wheel-cylinder")
        add("rear-brake-springs" + s, f"Rear brake shoe springs, {where}", f"Resortes de zapatas {fem}s", mirrored(single["springs"], side), LEVEL, "steel", (160, "14", "15", "9"), "drawing", "shape from the drawing and the photo of kit K-207, docs/shop/more.json; scaled with the drum", lift(.36), 2, "rear-brake-springs")
        add("rear-brake-adjuster" + s, f"Rear brake adjuster and handbrake lever, {where}", f"Registro y palanca de freno de mano {es}", mirrored(single["adjuster"], side), LEVEL, "steel", (160, "11", "12", "13"), "drawing", "lever and pawl traced from the photos of Chaja 1288 and 1289, docs/shop/more.json; strut and handbrake lever from the drawing, scaled with the drum", lift(.31), 3, "rear-brake-adjuster")

        # --- Suspension
        add("rear-lower-arm" + s, f"Rear lower arm, {where}", f"Brazo inferior trasero {es}", None, U.lower_place(side), "painted steel", (135, "1"), "scan", "both pivots and the lower edge measured in the photos (1 to 2 mm); shape from the drawing", (side * .06, -.17, .10), 6, "rear-lower-arm", True)
        add("rear-lower-arm-bushes" + s, f"Rear lower arm bushes and bolts, {where}", f"Bujes del brazo inferior {es}", None, U.lower_place(side), "rubber", (135, "3", "5", "7", "8"), "scan", "bolts M12 x 105 and M12 x 145, catalogue p. 136; ends measured in the photos", (side * .20, -.17, .10), 7, "rear-lower-arm-bushes", True)
        add("rear-upper-arm" + s, f"Rear upper arm, {where}", f"Brazo superior trasero {es}", None, U.upper_place(side), "painted steel", (135, "2"), "scan", "rear pivot and direction measured in the photos; its length, 400 mm, from the drawing", (0, .22, .10), 6, "rear-upper-arm", True)
        add("rear-upper-arm-bushes" + s, f"Rear upper arm bushes and bolts, {where}", f"Bujes del brazo superior {es}", None, U.upper_place(side), "rubber", (135, "4", "6", "8", "10"), "drawing", "bolts M12 x 76 and M12 x 108, catalogue p. 136", (side * .10, .32, .10), 7, "rear-upper-arm-bushes", True)
        add("rear-spring" + s, f"Rear coil spring, {where}", f"Espiral trasero {es}", None, then(CAR, np.c_[np.eye(3), [(side - 1) * M.SPRING_AT[0], 0, 0]]), "painted steel", (137, "1"), "catalogue", "13.5 mm wire, 129 mm outside, 315 mm long when free: AG 1-072016, docs/shop/more.json; place and the small coil at the bottom from the photos, height of the upper end estimated", (side * .02, .26, .02), 5, "rear-spring", True)
        add("rear-shock" + s, f"Rear shock absorber, {where}", f"Amortiguador trasero {es}", mirrored(single["shock"], side), CAR, "silver paint", (137, "4"), "scan", "lower eye, direction and 43 mm tube measured in the photos; 303 to 492 mm long, eyes 16 x 37 and 10 x 32 mm: Corven 42040, docs/shop/more.json. Its upper end is hidden, so it stands half way", (side * .14, .12, -.22), 4, "rear-shock")
        add("rear-bump-rubber" + s, f"Rear bump rubber, {where}", f"Tope de suspensión trasero {es}", None, then(CAR, np.c_[np.eye(3), [(side - 1) * M.BUMP_AT[0], 0, 0]]), "rubber", (137, "3"), "drawing", "above its saddle on the axle tube, which is measured in the photos; shape from the drawing", (0, .20, 0), 5, "rear-bump-rubber", True)
    for p in out:
        if p.body is None:
            p.body = shared[p.id]
    add("rear-anti-roll-bar", "Rear anti-roll bar", "Barra estabilizadora trasera", U.anti_roll_bar(), CAR, "painted steel", (137, "11", "12", "13"), "scan", "14 mm bar, measured in the photos 162542 to 162614", (0, -.06, -.30), 4)

    # --- Handbrake
    add("handbrake-lever", "Handbrake lever", "Palanca de freno de mano", B.handbrake_lever(), CAR, "painted steel", (146, "1", "2"), "scan", "grip measured in the interior photos; the mechanism under its boot from the drawing", (-.46, .20, -.30), 2)
    add("handbrake-cable", "Handbrake cable and equaliser", "Cable de freno de mano y compensador", B.handbrake_cable(), CAR, "wire", (146, "7"), "scan", "sheaths, clips and entries to the back plates measured in the photos; the front end is estimated", (0, -.13, 0), 3)
    return out


# --- Writing the files -----------------------------------------------------------------------------------------------
COARSE = {"cast iron": .18, "aluminium": .16, "painted steel": .10, "gear steel": .10, "steel": .09, "bearing steel": .10, "friction material": .12, "rubber": .14, "wire": .12}         # millimetres a surface may move when small facets are joined


def mesh_of(body, material=""):
    m = body.simplify(COARSE.get(material, .06)).to_mesh()
    return np.asarray(m.vert_properties, float)[:, :3], np.asarray(m.tri_verts, np.int64)


def with_normals(v, f, crease=32.0):
    """Splits vertices where faces meet at more than `crease` degrees, so that round things look round and edges stay sharp."""
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    area = np.linalg.norm(n, axis=1, keepdims=True)
    unit = n / np.maximum(area, 1e-12)
    corner = f.ravel()
    face = np.repeat(np.arange(len(f)), 3)
    order = np.argsort(corner, kind="stable")
    counts = np.bincount(corner, minlength=len(v))
    starts = np.r_[0, np.cumsum(counts)[:-1]]
    size = counts[corner[order]]
    first = np.repeat(np.arange(len(order)), size)                       # every corner paired with all corners at its vertex
    offset = np.arange(size.sum()) - np.repeat(np.r_[0, np.cumsum(size)[:-1]], size)
    second = np.repeat(starts[corner[order]], size) + offset
    fa, fb = face[order[first]], face[order[second]]
    near = (unit[fa] * unit[fb]).sum(1) > np.cos(np.radians(crease))
    total = np.zeros((len(corner), 3))
    np.add.at(total, order[first[near]], n[fb[near]])
    total /= np.maximum(np.linalg.norm(total, axis=1, keepdims=True), 1e-12)
    key = np.c_[corner, np.round(total * 200).astype(np.int64)]
    _, keep, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return v[corner[keep]], total[keep], back.reshape(-1, 3)


def write_glb(path, parts):
    """One node per part. Equal parts share a mesh; every other mesh lies in the car's frame already."""
    gltf = {"asset": {"version": "2.0", "generator": "taunus/models/drivetrain/build.py"}, "scene": 0, "scenes": [{"nodes": []}], "nodes": [], "meshes": [], "materials": [], "accessors": [], "bufferViews": [], "buffers": [{}]}
    blob, materials, meshes = bytearray(), {}, {}

    def store(array, target, kind, component):
        while len(blob) % 4:
            blob.append(0)
        gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": array.nbytes, "target": target})
        blob.extend(array.tobytes())
        entry = {"bufferView": len(gltf["bufferViews"]) - 1, "componentType": component, "count": len(array) if array.ndim > 1 else int(array.size), "type": kind}
        if kind == "VEC3" and target == 34962:
            entry |= {"min": array.min(0).tolist(), "max": array.max(0).tolist()}
        gltf["accessors"].append(entry)
        return len(gltf["accessors"]) - 1

    for part in parts:
        if part.material not in materials:
            colour = np.array(MATERIALS[part.material])
            linear = np.where(colour <= .04045, colour / 12.92, ((colour + .055) / 1.055) ** 2.4)
            gltf["materials"].append({"name": part.material, "pbrMetallicRoughness": {"baseColorFactor": [*linear.round(5).tolist(), 1], "metallicFactor": 0, "roughnessFactor": 1}})
            materials[part.material] = len(gltf["materials"]) - 1
        key = part.id if part.shared else part.node
        if key not in meshes:
            v, f = mesh_of(part.body, part.material)
            if not part.shared:
                v = v @ part.place[:, :3].T + part.place[:, 3]
            v, n, f = with_normals(v / 1000, f)
            index = f.astype(np.uint16 if len(v) < 65536 else np.uint32).ravel()
            primitive = {"attributes": {"POSITION": store(v.astype(np.float32), 34962, "VEC3", 5126), "NORMAL": store(n.astype(np.float32), 34962, "VEC3", 5126)},
                         "indices": store(index, 34963, "SCALAR", 5123 if index.dtype == np.uint16 else 5125), "material": materials[part.material]}
            gltf["meshes"].append({"name": key, "primitives": [primitive]})
            meshes[key] = len(gltf["meshes"]) - 1
        node = {"name": part.node, "mesh": meshes[key]}
        if part.shared:
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = part.place[:, :3], part.place[:, 3] / 1000
            node["matrix"] = m.T.ravel().round(9).tolist()
        gltf["nodes"].append(node)
        gltf["scenes"][0]["nodes"].append(len(gltf["nodes"]) - 1)
    while len(blob) % 4:
        blob.append(0)
    gltf["buffers"][0]["byteLength"] = len(blob)
    text = json.dumps(gltf, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    path.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
    return sum(gltf["accessors"][gltf["meshes"][n["mesh"]]["primitives"][0]["indices"]]["count"] // 3 for n in gltf["nodes"])


def motions():
    """How the parts turn and slide. See "how" for the convention."""
    r = M.ratios()
    (i, l), t = M.TEETH["input"], M.TEETH
    lay = -i / l
    gears = ["N", "1", "2", "3", "4", "5", "R"]
    output = {"N": 0.0, **{g: 1 / r[g] for g in "12345"}, "R": -1 / r["R"]}
    turn = lambda f: {g: round(float(f(g)), 6) for g in gears}
    unit = lambda v: (np.asarray(v, float) / np.linalg.norm(v)).round(6).tolist()
    at = lambda p: (np.asarray(p, float) / 1000).round(5).tolist()
    back = AXES[:, 2]
    ix, iy = M.idler_centre()
    pinion_o, pinion_axes = M.pinion_frame()
    axes = {
        "gearbox": {"point": at(M.gearbox_to_car((0, 0, 0))[0]), "direction": unit(back)},
        "layshaft": {"point": at(M.gearbox_to_car((0, -M.CENTRES, 0))[0]), "direction": unit(back)},
        "reverse-idler": {"point": at(M.gearbox_to_car((ix, iy, 0))[0]), "direction": unit(back)},
        "speedometer": {"point": at(M.gearbox_to_car((0, -31, M.SPEEDO_S))[0]), "direction": unit(-AXES[:, 0])},
        "propshaft": {"point": at(P.FRONT), "direction": unit(-P.WAY)},
        "pinion": {"point": at(M.pinion_to_car((M.PINION_X, -M.HYPOID, 0))[0]), "direction": unit(-pinion_axes[:, 2])},
        "rear-axle": {"point": at(pinion_o), "direction": [1.0, 0.0, 0.0]},
    }
    main = lambda g: output[g]
    turns = {"clutch-disc": ("gearbox", lambda g: 1), "clutch-pressure-plate": ("gearbox", lambda g: 1), "input-shaft": ("gearbox", lambda g: 1),
             "layshaft": ("layshaft", lambda g: lay), "layshaft-fifth-gear": ("layshaft", lambda g: lay),
             "gear-first": ("gearbox", lambda g: 1 / r["1"]), "gear-second": ("gearbox", lambda g: 1 / r["2"]), "gear-third": ("gearbox", lambda g: 1 / r["3"]), "gear-fifth": ("gearbox", lambda g: 1 / r["5"]),
             "synchro-fifth": ("gearbox", lambda g: 1 / r["5"]), "baulk-ring-fifth": ("gearbox", lambda g: 1 / r["5"]),
             "reverse-idler": ("reverse-idler", lambda g: -lay * t["R"][1] / M.IDLER if g == "R" else 0), "speedometer-gear": ("speedometer", lambda g: output[g] * 9 / 14)}
    for node in ("main-shaft", "synchro-first-second", "synchro-third-fourth", "baulk-rings-first-second", "baulk-rings-third-fourth", "fifth-cone", "propshaft-slip-yoke"):
        turns[node] = ("gearbox", main)
    turns["propshaft"] = ("propshaft", main)
    for node in ("pinion", "pinion-flange"):
        turns[node] = ("pinion", main)
    for node in ("crown-wheel", "differential-case", "cross-pin", "spider-gear-upper", "spider-gear-lower", "side-gear-left", "side-gear-right", "half-shaft-left", "half-shaft-right", "rear-brake-drum-left", "rear-brake-drum-right"):
        turns[node] = ("rear-axle", lambda g: output[g] / M.FINAL_DRIVE)
    step = back * M.SLIDE / 1000
    travel = back * (M.S["reverse teeth"][0] - M.IDLER_REST) / 1000
    rail = {"1": 1, "2": -1, "3": 1, "4": -1, "5": 1, "R": 1}
    fork = {"synchro-first-second": {"1": 1, "2": -1}, "selector-fork-first-second": {"1": 1, "2": -1}, "synchro-third-fourth": {"3": 1, "4": -1}, "selector-fork-third-fourth": {"3": 1, "4": -1},
            "synchro-fifth": {"5": 1}, "selector-fork-fifth": {"5": 1}, "selector-rail": rail, "selector-interlock": rail}
    slides = {node: {g: (step * k).round(5).tolist() for g, k in way.items()} for node, way in fork.items()}
    slides["reverse-idler"] = {"R": travel.round(5).tolist()}
    lever = lever_line()[0]
    fork_axis = lambda front: unit(P.cross_place(front)[:, 0])
    joints = {node: {"centre": at(P.FRONT if front else P.REAR), "propshaft-fork": fork_axis(front), "partner": partner}
              for node, front, partner in (("propshaft-joint-front", True, "gearbox"), ("propshaft-joint-rear", False, "pinion"))}
    tilt = float(np.degrees(np.arcsin(M.SLIDE / (M.RAIL_UP - 8 - M.LEVER_PIVOT))))
    swings = {"reverse-lever": {"point": at(M.gearbox_to_car((-M.CASE_HALF, M.LEVER_PIVOT, M.BELL + 142))[0]), "direction": unit(AXES[:, 0]), "degrees": {"R": round(tilt, 2)}}}
    pairs = {"1": ["layshaft", "gear-first", "synchro-first-second"], "2": ["layshaft", "gear-second", "synchro-first-second"], "3": ["layshaft", "gear-third", "synchro-third-fourth"],
             "4": ["synchro-third-fourth"], "5": ["layshaft", "layshaft-fifth-gear", "gear-fifth", "synchro-fifth", "fifth-cone"], "R": ["layshaft", "reverse-idler", "synchro-first-second"]}
    table = {"N": {"ratio": None, "power": []}}
    for g in gears[1:]:
        table[g] = {"ratio": round(r[g], 4), "printed": M.PRINTED[g], "teeth": [] if g == "4" else [[l, i], *([[M.IDLER, t["R"][1]], [t["R"][0], M.IDLER]] if g == "R" else [[t[g][0], t[g][1]]])],
                    "overall": round(r[g] * M.FINAL_DRIVE, 3), "power": ["input-shaft", *pairs[g], "main-shaft"]}
    return {
        "how": "For one turn of the crankshaft in its running direction a part in 'turns' makes that many turns about its axis: right-handed about 'direction', point and direction in metres in the car's frame, "
               "clutch engaged, car driving straight. 'slides' move a part (metres, car's frame) and 'swings' tilt one (degrees, right-handed about an axis) when a gear is chosen. The parts in drivetrain.glb stand in neutral with all teeth meshing; if every part turns from there, they keep meshing. "
               "teeth: [driven, driving] of each pair in the power's way. N is neutral, R reverse.",
        "gears": table, "final-drive": {"ratio": round(M.FINAL_DRIVE, 4), "teeth": [[M.RATIO_TEETH[1], M.RATIO_TEETH[0]]]},
        "differential": {"note": "In a bend the side gears turn at different speeds; the spider gears then turn on the pin.", "teeth": {"side-gear": M.DIFF_TEETH[1], "spider-gear": M.DIFF_TEETH[0]}},
        "axes": axes, "universal-joints": {
            "how": "A joint's cross stands in two forks at once. Turn 'propshaft-fork' (a direction, as the GLB shows it) with the propshaft: that is the cross's own x axis. "
                   "Its y axis is the partner's axis crossed with x, made one long, where the partner's axis is 'direction' in 'axes' with its sign turned round. Its z axis is x crossed with y. Its middle stays at 'centre'.", **joints},
        "swings": swings, "turns": {node: {"axis": axis, "per_crank_turn": turn(f)} for node, (axis, f) in turns.items()}, "slides": slides,
        "gear-lever": {"pivot": at(lever), "pattern": [["R", "1", "3", "5"], [None, "2", "4", None]], "degrees_fore_and_aft": 9, "degrees_between_gates": 6},
        "joint-angles": {"front": round(joint_angle(True), 1), "rear": round(joint_angle(False), 1), "note": "degrees, measured in the photos to about 0.5"},
        "tooth-counts-from": "1, 2, 3 and R: manual p. 149-150 (four-speed box, same pairs); input pair 18/34: published for the 2-litre type 9 and confirmed by the ratios; 5: inferred from the ratio",
    }


def joint_angle(front):
    other = -AXES[:, 2] if front else M.pinion_frame()[1][:, 2]
    return float(np.degrees(np.arccos(P.WAY @ other)))


def write_json(path, parts):
    table = {}
    for p in parts:
        entry = {"name": p.name, "es": p.es, "id": p.id, "catalogue": p.catalogue, "material": p.material, "exact": SAY[p.exact], "source": p.source, "explode": [round(float(e), 3) for e in p.explode], "step": p.step}
        if p.note:
            entry["note"] = p.note
        table[p.node] = entry
    path.write_text(json.dumps({"gearbox": {
        "type": "Ford type 9 (N), five speeds, part 839T-7003-MD", "why": [
            "The gear knob in the photos 162322 and 162325 shows R 1 3 5 over 2 4.",
            "The catalogue lists a five-speed box from 1983, pages 325 to 331, printed 28-1-83, and its gear lever (p. 192) for the Ghia and the GT SP.",
            "Its drawings show the layout of Ford's type 9: fifth gear in the extension behind the case, and one selector rail.",
            "In the photos the gear lever stands and the propshaft ends where the length of a type 9 puts them; the four-speed box is 82 to 85 mm shorter.",
            "Ford presented the SP5 on 5 April 1983 with a five-speed box as standard: 3.65, 1.97, 1.37, 1.00, 0.82, reverse 3.66.",
            "No photo shows the gearbox itself, so its number has not been read."]},
        "wheel-faces": {where: [side * M.WHEEL_FACE / 1000, M.AXLE_AT[1] / 1000, M.AXLE_AT[2] / 1000] for side, where in ((1, "left"), (-1, "right"))},
        "parts": table, "motions": motions()}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    started = time.time()
    everything = parts()
    names = [p.node for p in everything]
    assert len(names) == len(set(names)), "two parts with one name"
    triangles = write_glb(HERE / "drivetrain.glb", everything)
    write_json(HERE / "drivetrain.json", everything)
    size = (HERE / "drivetrain.glb").stat().st_size / 1e6
    print(f"{len(everything)} parts, {len({p.id for p in everything})} different ones, {triangles} triangles, {size:.1f} MB, {time.time() - started:.0f} s")
    if "--check" in sys.argv:
        import check
        import fit
        check.overlaps(everything)
        check.motion(everything, motions())
        fit.report()
    if "--pictures" in sys.argv:
        import subprocess
        for script in ("look.py", "compare.py", "overlay.py"):
            subprocess.run([sys.executable, str(HERE / script)], check=True)
