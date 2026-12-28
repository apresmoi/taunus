"""What every part is called, where it is in Ford's catalogue, what it is made of, how its size is known and how it comes off.

The driver's side is built; "pair" parts are mirrored for the passenger's side. A part that is the same on both sides is drawn
twice from one mesh: "twin" names the plane it is symmetrical about, so that a turn puts it on the other side.
"""
import measurements as M

HUB_Z = M.HUB[2]
TOWER_Z = HUB_Z - 2

# name: colour (linear) for the plain material
MATERIALS = {
    "pressed steel, painted": (.050, .050, .055), "forged steel": (.170, .160, .150), "cast iron": (.150, .145, .140), "machined cast iron": (.330, .330, .335),
    "steel": (.360, .355, .340), "bearing steel": (.460, .465, .470), "spring steel, painted": (.085, .085, .095), "rubber": (.022, .022, .024),
    "rubber and steel": (.060, .058, .056), "aluminium": (.500, .500, .490), "black plastic": (.030, .030, .033), "friction material on steel": (.130, .095, .070),
}

P165, P120, P123, P156, P158, P152 = 165, 120, 123, 156, 158, 152
P175, P177, P180, P182, P186, P189 = 175, 177, 180, 182, 186, 189


def ref(page, *figs):
    return [{"page": page, "fig": str(f)} for f in figs]


def part(name, es, build, material, exact, source, explode, step, catalogue, sides="pair", twin=None, id=None):
    return dict(name=name, es=es, build=build, material=material, exact=exact, source=source, explode=explode, step=step, catalogue=catalogue, sides=sides, twin=twin, id=id)


HUB_PLANE = ((0, 0, HUB_Z), (0, 0, 1))
DISC_PLANE = ((M.DISC_MIDDLE, 0, 0), (1, 0, 0))
TOWER_PLANE = ((0, 0, TOWER_Z), (0, 0, 1))

# What a part moves with when a wheel rises or the steering turns; parts made of several pieces name it in their build function
MOVES = {
    "front-lower-arm": "lower-arm", "front-strut-rod": "lower-arm", "front-upper-arm": "upper-arm", "front-spring": "spring", "front-stabiliser": "bar", "front-stabiliser-link": "link",
    "front-knuckle": "knuckle", "front-hub": "knuckle", "front-inner-bearing": "knuckle", "front-outer-bearing": "knuckle", "front-hub-nut": "knuckle", "front-wheel-studs": "knuckle",
    "front-brake-disc": "knuckle", "front-brake-caliper": "knuckle", "front-caliper-pistons": "knuckle", "front-brake-pads": "knuckle", "front-splash-shield": "knuckle", "front-brake-hose": "hose",
    "front-brake-hose-bracket": "knuckle", "front-caliper-pipe": "knuckle",
    "steering-rack": "rack", "steering-tie-rod": "rod", "steering-gaiter": "gaiter",
}

# Parts that the diagnosis guide (cars/1983-gt-coupe/guide) knows, by its ids
GUIDE = {
    "front-lower-arm": "front-arms",
    "front-upper-arm": "front-arms",
    "front-upper-ball-joint": "front-ball-joints",
    "front-lower-ball-joint": "front-ball-joints",
    "front-strut-rod": "strut-rods",
    "front-spring": "front-springs",
    "front-shock-absorber": "front-shock-absorbers",
    "front-stabiliser": "front-stabiliser",
    "front-stabiliser-mounting": "front-stabiliser",
    "front-stabiliser-link": "front-stabiliser",
    "front-inner-bearing": "front-wheel-bearings",
    "front-outer-bearing": "front-wheel-bearings",
    "front-hub-nut": "front-wheel-bearings",
    "front-brake-disc": "brake-discs",
    "front-brake-caliper": "brake-calipers",
    "front-caliper-pistons": "brake-calipers",
    "front-brake-pads": "brake-pads",
    "front-brake-hose": "brake-hoses",
    "front-caliper-pipe": "brake-pipes",
    "steering-intermediate-shaft": "steering-joint",
    "steering-rack-housing": "steering-rack",
    "steering-rack-clamps": "steering-rack",
    "steering-gaiter": "rack-gaiters",
    "steering-tie-rod": "tie-rods",
    "steering-tie-rod-end": "tie-rods",
    "steering-pump": "power-steering-pump",
    "steering-pump-reservoir": "power-steering-reservoir",
    "steering-pressure-hose": "steering-hoses",
    "steering-return-hose": "steering-hoses",
}

PARTS = {
    # --- suspension
    "front-crossmember": part("Front crossmember", "Bastidor delantero (travesaño)", ["suspension.crossmember", "suspension.tow_eye"], "pressed steel, painted", "scan",
        "Leg faces, lower lip, saddles and bolt holes measured in five photos from below; towers and mounting ears after the drawing", [0, .12, -.42], 20, ref(P165, 1), "one"),
    "crossmember-tower-bush": part("Crossmember mounting bush, on the tower", "Aislador superior del bastidor", ["suspension.tower_mounting"], "rubber and steel", "drawing",
        "Placed after the drawing on p. 165, where it is called front upper; hidden in the photos", [.06, .26, -.42], 19, ref(P165, 2, 4, 5, 6)),
    "crossmember-leg-bush": part("Crossmember mounting bush, on the front leg", "Aislador inferior del bastidor", ["suspension.leg_mounting"], "rubber and steel", "drawing",
        "Placed after the drawing on p. 165, where it is called rear lower although its leg points forwards", [.20, .02, -.20], 19, ref(P165, 3, 4, 5, 6)),
    "front-lower-arm": part("Lower arm, front", "Brazo inferior de suspensión delantera", ["suspension.lower_arm"], "pressed steel, painted", "scan",
        "Pivot bolt, skirt and bolts measured in four photos; collar and holes after the replacement arm FO026", [.20, -.03, -.16], 17, ref(P120, 8, 9, 10, 11)),
    "front-upper-arm": part("Upper arm, front", "Brazo superior de suspensión delantera", ["suspension.upper_arm"], "pressed steel, painted", "scan",
        "Outline and ball joint plate measured in photos; M14 x 227 pivot bolt from the catalogue, bushes 14 x 37 x 41 mm (RSF272)", [.16, .30, 0], 16, ref(P120, 1, 2, 4, 5, 6)),
    "front-upper-ball-joint": part("Upper ball joint, front", "Rótula superior de suspensión delantera", ["suspension.upper_ball_joint"], "steel", "scan",
        "Stud, nut and three plate bolts measured in two photos: a bolted replacement for the original riveted one", [.26, .20, 0], 15, ref(P120, 1, 12, 14)),
    "front-lower-ball-joint": part("Lower ball joint, front", "Rótula inferior de suspensión delantera", ["suspension.lower_ball_joint"], "steel", "scan",
        "Stud, nut and front bolt measured in photos; plate after the replacement TRC11704", [.30, -.05, -.02], 15, ref(P120, 8, 12, 14)),
    "front-strut-rod": part("Strut rod, front", "Tensor de suspensión delantera", ["suspension.strut_rod"], "forged steel", "scan",
        "Traced in four photos; M18 x 1.5 front thread and M12 x 38 bolts from the catalogue", [.10, -.02, .30], 13, ref(P120, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25)),
    "front-spring": part("Coil spring, front", "Espiral de suspensión delantera", ["suspension.spring"], "spring steel, painted", "scan",
        "Seats measured in photos of both sides; 14.3 mm wire, 130 mm across, 335 mm long when free (replacement 1-072015)", [.18, .06, -.30], 14, ref(P123, 1), twin=TOWER_PLANE),
    "front-shock-absorber": part("Shock absorber, front", "Amortiguador delantero", ["suspension.shock_absorber"], "pressed steel, painted", "scan",
        "Foot measured from below; widths and 230 to 350 mm range of the replacement 99-316 062; upper bolt hidden", [.18, -.06, -.46], 12, ref(P123, 5, 6, 7, 8), twin=TOWER_PLANE),
    "front-bump-stop": part("Bump stop, front", "Tope de suspensión delantera", ["suspension.bump_stop"], "rubber", "scan",
        "Read in one photo, to about 10 mm; shape after the drawing", [.12, .20, -.20], 18, ref(P123, 2, 3, 4), twin=TOWER_PLANE),
    "front-stabiliser": part("Stabiliser bar, front", "Barra estabilizadora delantera", ["suspension.stabiliser_bar"], "spring steel, painted", "scan",
        "Traced in four photos; 18 mm bar of the 2.3 SP from the catalogue", [0, .05, .42], 11, ref(P123, 9), "one"),
    "front-stabiliser-mounting": part("Stabiliser bar mounting", "Soporte y buje de barra estabilizadora", ["suspension.stabiliser_mounting"], "rubber and steel", "scan",
        "Place measured in two photos; bracket after the drawing", [0, .14, .46], 10, ref(P123, 15, 16, 17, 18, 19)),
    "front-stabiliser-link": part("Stabiliser bar link", "Bieleta de barra estabilizadora", ["suspension.stabiliser_link"], "rubber and steel", "scan",
        "Both ends measured, 187 mm apart; M8 x 186 bolt in the catalogue", [.16, .02, .34], 9, ref(P123, 10, 11, 12, 13, 14)),
    "front-knuckle": part("Steering knuckle, front", "Punta de eje delantera", ["suspension.knuckle"], "forged steel", "scan",
        "Eyes and steering arm measured in photos, stub axle after the bearings; the rest after the drawing", [.40, 0, 0], 14, ref(P120, 13)),
    # --- engine mounts, on the crossmember
    "engine-mount": part("Engine mount", "Soporte elástico de motor", ["suspension.engine_mount"], "rubber and steel", "scan",
        "Right one measured in two photos, left one taken as its mirror image; 70 mm across (replacement 70105)", [.10, -.20, .04], 9, ref(P165, 9, 10, 11), id="engine-mounts"),
    "engine-mount-bracket-left": part("Engine mount bracket, left", "Ménsula de soporte de motor, izquierda", ["suspension.bracket_left"], "pressed steel, painted", "estimated",
        "In no photo: shape after the drawing, fitted between the mount and the engine block", [.12, -.02, .02], 8, ref(P165, 8, 12, 13), "one", id="engine-mount-bracket"),
    "engine-mount-bracket-right": part("Engine mount bracket, right", "Ménsula de soporte de motor, derecha", ["suspension.bracket_right"], "pressed steel, painted", "scan",
        "Plate and legs measured in two photos; its third bolt is left out", [-.12, -.02, .02], 8, ref(P165, 7, 12, 13), "one", id="engine-mount-bracket"),
    # --- hubs and brakes
    "front-hub": part("Wheel hub, front", "Maza de rueda delantera", ["brakes.hub"], "cast iron", "estimated",
        "Bolt circles from the catalogue and Brembo, seats after the bearings; shape after the replacement Z1187", [.80, 0, 0], 6, ref(P158, 1), twin=HUB_PLANE),
    "front-inner-bearing": part("Inner wheel bearing and seal, front", "Rulemán interior y retén de rueda delantera", ["brakes.inner_bearing", "brakes.oil_seal"], "bearing steel", "estimated",
        "L44649/10, 26.99 x 50.29 x 14.22 mm, and seal 40 x 55 x 8 mm, as sold for the Taunus", [.60, 0, 0], 8, ref(P158, 2, 4), twin=HUB_PLANE),
    "front-outer-bearing": part("Outer wheel bearing, front", "Rulemán exterior de rueda delantera", ["brakes.outer_bearing"], "bearing steel", "estimated",
        "LM11749/10, 17.46 x 39.88 x 13.84 mm, as sold for the Taunus", [.92, 0, 0], 5, ref(P158, 3), twin=HUB_PLANE),
    "front-hub-nut": part("Hub nut, washer, lock and grease cap, front", "Tuerca de maza y tapa de grasa", ["brakes.hub_nut"], "steel", "catalogue",
        "5/8 in x 18 thread from the catalogue, the rest after the drawing", [1.02, 0, 0], 4, ref(P158, 5, 6, 7, 8, 9), twin=HUB_PLANE),
    "front-wheel-studs": part("Wheel studs, front", "Bulones de rueda delantera", ["brakes.studs"], "steel", "catalogue",
        "Four on a 108 mm circle; length estimated", [.70, 0, 0], 7, ref(P158, 13), twin=HUB_PLANE),
    "front-brake-disc": part("Brake disc, front", "Disco de freno delantero", ["brakes.disc"], "machined cast iron", "manual",
        "247.7 and 139.8 mm across its working face, manual p. 335; 12.7 mm thick when new and 27 mm high, Brembo", [.52, 0, 0], 8, ref(P158, 1, 14, 15), twin=HUB_PLANE),
    "front-brake-caliper": part("Brake caliper, front", "Cáliper de freno delantero", ["brakes.caliper"], "cast iron", "drawing",
        "Bore 53.97 mm, manual p. 335; upper bolt, ear and inner cylinder measured in photos, the body after the drawing, to fit round the pads and inside the wheel", [.40, .02, -.42], 2, ref(P156, 1, 3, 4, 5)),
    "front-caliper-pistons": part("Caliper pistons, front", "Pistones de cáliper delantero", ["brakes.pistons"], "bearing steel", "manual",
        "53.97 mm bore, manual p. 335; 28.9 mm long (replacement 87841)", [.40, .02, -.62], 3, ref(P156, 7, 8), twin=DISC_PLANE),
    "front-brake-pads": part("Brake pads, front", "Pastillas de freno delanteras", ["brakes.pads"], "friction material on steel", "estimated",
        "The large pad, 98.2 x 67.8 x 15.4 mm (Mazfren MAZ3019); that this car has it is likely, not checked", [.40, .02, -.80], 1, ref(P156, 9), twin=DISC_PLANE),
    "front-splash-shield": part("Brake splash shield, front", "Guardapolvo de disco delantero", ["brakes.shield"], "pressed steel, painted", "scan",
        "Place, drain hole, front notch and opening beside the steering arm measured in photos, the rest after the drawing; the bent-up tip above the notch is left out", [.46, 0, 0], 9, ref(P158, 10, 11, 12)),
    "front-brake-hose": part("Brake hose, front", "Flexible de freno delantero", ["brakes.brake_hose"], "rubber", "estimated",
        "420 mm long (replacement F-78187), its end at the caliper seen in photos; its other end and its curve are a guess", [.22, .16, -.42], 2, ref(P152, 14)),
    "front-brake-hose-bracket": part("Brake hose bracket on the caliper, front", "Soporte de flexible en cáliper delantero", ["brakes.hose_bracket"], "pressed steel, painted", "scan",
        "Its bolts and its ear measured in four photos, the shape between them after the drawing", [.28, .02, -.42], 2, ref(P156, 2) + ref(P152, 16, 17, 21, 22)),
    "front-caliper-pipe": part("Brake pipe on the caliper, front", "Caño de freno de cáliper delantero", ["brakes.caliper_pipe"], "steel", "estimated",
        "Its union on the caliper and its first bend seen in a photo; the rest a guess after the drawing", [.34, .12, -.42], 2, ref(P152, 18, 19)),
    # --- steering
    "steering-wheel": part("Steering wheel", "Volante de dirección", ["steering.steering_wheel"], "black plastic", "scan",
        "Fitted in three photos: 374 mm across, column leaning 24 degrees. Pad and spokes measured in two of them laid flat, 3 mm", [0, .22, -.42], 1, ref(P175, 4, 14), "one"),
    "steering-wheel-emblem": part("Horn button emblem", "Óvalo del pulsador de bocina", ["steering.horn_oval"], "aluminium", "estimated",
        "Oval measured on the horn button in 162333, 1 mm; its lettering drawn after it", [0, .22, -.42], 1, ref(P175, 4, 14), "one"),
    "steering-column-tube": part("Steering column tube", "Tubo de columna de dirección", ["steering.column_tube"], "pressed steel, painted", "drawing",
        "Line of the column from the steering wheel; lengths after the drawing", [0, .30, -.18], 3, ref(P177, 1, 3, 13, 14, 5), "one"),
    "steering-column-shaft": part("Steering column shaft", "Eje de columna de dirección", ["steering.column_shaft"], "steel", "drawing",
        "Line of the column from the steering wheel; lengths after the drawing", [0, .46, -.18], 4, ref(P177, 20, 21, 22) + ref(P175, 5), "one"),
    "steering-intermediate-shaft": part("Intermediate steering shaft with joints", "Eje intermedio con cardán y acople de goma", ["steering.intermediate_shaft"], "steel", "estimated",
        "Runs from the column's line to the pinion; both ends hidden in the photos, shape after the drawing", [.10, .30, 0], 5, ref(P177, 31, 32, 33, 34), "one"),
    "steering-rack-housing": part("Power steering rack housing", "Caja de dirección de potencia", ["steering.rack_housing"], "aluminium", "scan",
        "Cylinder measured in photos: 48 mm across, y 251, z 1377; pinion and valve after the drawing", [0, .24, .30], 9, ref(P186, 1, 2, 3, 41) + ref(P180, 1), "one"),
    "steering-rack-clamps": part("Steering rack clamps", "Grampas de fijación de caja de dirección", ["steering.rack_clamps"], "rubber and steel", "scan",
        "Bolts of the driver's one measured; M10 x 25 bolts from the catalogue", [0, .40, .30], 8, ref(P180, 2, 3, 4, 5, 6, 7), "one"),
    "steering-rack": part("Steering rack", "Cremallera de dirección", ["steering.rack_bar"], "bearing steel", "drawing",
        "Inside the housing; length from the tie rods, 25 teeth from the manual p. 306", [0, .32, .56], 10, ref(P186, 24), "one"),
    "steering-gaiter": part("Steering gaiter", "Fuelle de caja de dirección", ["steering.gaiter"], "rubber", "scan",
        "65 mm over its folds and both ends measured in photos", [.14, .10, .44], 8, ref(P182, 25, 26, 28)),
    "steering-tie-rod": part("Tie rod", "Barra de acoplamiento de dirección", ["steering.tie_rod"], "steel", "scan",
        "Line measured in four photos; M14 x 2 thread from the catalogue, 230 mm from the ball to its tip (replacement 680142)", [.26, .04, .44], 7, ref(P182, 18) + ref(P180, 8)),
    "steering-tie-rod-end": part("Tie rod end", "Extremo de dirección", ["steering.rod_end"], "forged steel", "scan",
        "Traced in four photos; 73.5 mm from the ball to its end (replacement 5RT1821)", [.40, .04, .40], 6, ref(P180, 9, 10, 12, 13, 14)),
    "steering-pump": part("Power steering pump", "Bomba de dirección de potencia", ["steering.pump"], "steel", "scan",
        "Line of the shaft measured in five photos by the accessories group, which has the pulley; housing after the photos", [.16, .34, .13], 7, ref(P189, 1), "one"),
    "steering-pump-reservoir": part("Power steering reservoir and cap", "Depósito y tapa de la dirección hidráulica", ["steering.reservoir"], "black plastic", "scan",
        "Tank, fin and cap from the scan of the engine bay", [.16, .34, .02], 7, ref(P189, 29, 31), "one"),
    "steering-pump-arm": part("Power steering pump arm", "Soporte de bomba de dirección", ["steering.pump_arm"], "aluminium", "scan",
        "Hinge and front face measured, outline read in two photos; the bracket on the engine belongs to the accessories", [.16, .34, .20], 6, ref(P189, 16), "one"),
    "steering-pressure-hose": part("Power steering pressure hose", "Manguera de presión de dirección", ["steering.pressure_hose"], "rubber", "scan",
        "Lower pipe traced in two photos; the hose above it is drawn to meet the pump", [.10, .10, .44], 5, ref(P189, 11), "one"),
    "steering-return-hose": part("Power steering return hose", "Manguera de retorno de dirección", ["steering.return_hose"], "rubber", "scan",
        "Lower pipe traced in two photos; the hose above it is drawn to meet the pump", [.20, .10, .52], 5, ref(P189, 12), "one"),
}

for _name, _id in GUIDE.items():
    PARTS[_name]["id"] = _id
