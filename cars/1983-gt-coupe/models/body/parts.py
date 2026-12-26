"""What each node of the body is: its names, its place in Ford's parts catalogue, where its size comes from and how it
comes off the car. build_body.py writes this as body.json (see ../FORMAT.md).

The catalogue shows most panels in their 1974 to 1980 form. The front, the bumpers and the lamps have 1981 drawings.
"""

SCAN, GUESS = "scan", "estimated"
SIDES = {"left": ("left", "izquierdo", "izquierda", 1), "right": ("right", "derecho", "derecha", -1)}


def ref(page, fig):
    return {"page": page, "fig": str(fig)}


def one(name, es, material, exact, source, explode, step, catalogue=(), id=None, parent=None):
    row = {"name": name, "es": es, "id": id, "catalogue": list(catalogue), "material": material, "exact": exact, "source": source,
           "explode": explode, "step": step}
    if parent:
        row["parent"] = parent
    return row


def pair(table, id, name, es, material, exact, source, explode, step, catalogue=(), feminine=False, key="{id}-{side}"):
    """The same part on both sides; explode is given for the left. catalogue may be {side: refs}."""
    for side, (en, m, f, sign) in SIDES.items():
        refs = catalogue[side] if isinstance(catalogue, dict) else catalogue
        table[key.format(id=id, side=side)] = one(f"{name}, {en}", f"{es} {f if feminine else m}", material, exact, source,
                                                  [sign * explode[0], explode[1], explode[2]], step, refs, id)


def table():
    t = {}
    # panels
    t["hood"] = one("Hood", "Capó", "painted steel", SCAN, "Shut lines traced in five photos, frame from 161422, 161424 and 162050, pressing depth estimated", [0, .90, .15], 1, [ref(31, 1)])
    t["hood-rod"] = one("Hood support rod", "Varilla del capó", "steel and rubber", SCAN, "80BR-16C608-A. Pivot, tip and sleeves measured in 161418, 161420, 161422, 162058 and 162107. Stowed angle estimated from the crossmember", [0, .35, .20], 2, [ref(31, 24)])
    t["hood-catch"] = one("Hood striker, spring and safety hook", "Perno, resorte y gancho de seguridad del capó", "steel", GUESS, "Shape from 162111 and 161424, placed above the lock plate. Spring length estimated", [0, -.18, .15], 2, parent="hood")
    t["boot-lid"] = one("Boot lid", "Tapa de baúl", "painted steel", SCAN, "Shut lines traced in seven photos. Hinge arms from the drawing, inner pressing and cutouts estimated as the lid was shut in every photo", [0, .60, -.55], 1, [ref(94, 1), ref(94, 2), ref(94, 3)])
    for side, key in (("left", "driver-door"), ("right", "passenger-door")):
        en, m, f, sign = SIDES[side]
        who, quien = ("Driver's door", "Puerta del conductor") if sign > 0 else ("Passenger's door", "Puerta del acompañante")
        t[key] = one(who, quien, "painted steel", SCAN, "Shut lines and window triangulated on the passenger's side. Inner pressing from 162248 and the latch and trim in inside, mirrored for the driver's", [sign * .85, 0, 0], 2, [ref(63, 1)], "front-door")
        t[key + "-window"] = one(f"Door window, {en}", f"Cristal de puerta {f}", "glass", SCAN, "Traced in four photos, guide and wipe sections estimated to fit the moving glass", [sign * .18, .10, 0], 3, [ref(63, 16)], "door-window", key)
        t[key + "-handle"] = one(f"Door handle, {en}", f"Manija exterior de puerta {f}", "chromed metal", SCAN, "Seen in five photos", [sign * .15, 0, 0], 3, [ref(71, 27)], "door-handle", key)
        t[key + "-mirror"] = one(f"Door mirror, {en}", f"Espejo retrovisor exterior {m}", "black plastic", SCAN, "Seen in three photos", [sign * .22, .08, 0], 3, [ref(63, 29)], "door-mirror", key)
    pair(t, "front-fender", "Front fender", "Guardabarro delantero", "painted steel", SCAN, "Crease, step, arch and inner edge traced in up to eight photos", [.55, 0, .25], 4,
         {"left": [ref(36, 11)], "right": [ref(36, 10)]})
    pair(t, "rear-fender", "Rear quarter panel", "Panel lateral trasero", "painted steel", SCAN, "Crease, window edge and arch height measured on each side. Slope behind the window fitted to outlines. Filler cup on the right estimated to fit the neck", [.60, 0, -.25], 6,
         {"left": [ref(82, 4)], "right": [ref(82, 4), ref(82, 39)]})
    t["fuel-flap"] = one("Fuel flap", "Tapa del tubo de llenado de combustible", "painted steel", SCAN, "Outline in three photos, hinge and stops estimated from the drawing", [-.75, 0, -.25], 2, [ref(82, 19), ref(82, 20), ref(82, 22), ref(82, 23)])
    t["roof"] = one("Roof", "Techo", "painted steel", SCAN, "Edges measured, crown fitted to outlines; no photo shows it from above", [0, 1.10, 0], 6, [ref(102, 1)])
    t["cowl"] = one("Cowl panel", "Panel superior torpedo", "painted steel", SCAN, "Air slots and wiper pivots triangulated", [0, .55, .30], 5, [ref(39, 2)])
    t["front-panel"] = one("Front skirt", "Panel inferior - parrilla radiador", "painted steel", SCAN, "Slots and lower edge triangulated in four photos", [0, -.10, .45], 4, [ref(25, 6)])
    t["rear-panel"] = one("Rear skirt", "Panel trasero inferior", "painted steel", SCAN, "Lower edge triangulated in four photos, torn edge and bend beside the tail pipe from 162514 and 162518", [0, -.10, -.45], 5, [ref(98, 15)])
    pair(t, "sill", "Sill", "Zócalo", "painted steel", SCAN, "Lower edge from seven photos, top and ribs in 162342 and the structural sill measurements", [.45, -.15, 0], 6)
    # inner structure
    pair(t, "door-frame", "Door frame and seal", "Marco y burlete de puerta", "painted steel", GUESS, "Jamb joins the shut line to the measured seal in inside. Channel section estimated from 162241 and 162342", [.30, 0, 0], 7, [ref(63, 40)])
    t["boot-frame"] = one("Boot opening and seal", "Marco y burlete de baúl", "painted steel", GUESS, "Follows the lid; its section is a guess", [0, .30, -.30], 6, [ref(94, 10)])
    t["boot-well"] = one("Boot floor", "Piso de baúl", "painted steel", GUESS, "Not seen in any photo", [0, -.35, -.20], 7)
    t["engine-bay-edges"] = one("Engine bay edges", "Bordes del compartimiento motor", "painted steel", SCAN, "Meets the scan of the engine bay, slam panel holes and fasteners from 161422 and 161426", [0, .30, .10], 5, [ref(36, 37), ref(31, 25), ref(31, 26)])
    pair(t, "front-wheel-house", "Front wheel house", "Guardapolvo", "painted steel", GUESS, "Sized to clear the wheel", [.25, .10, .10], 7, {"left": [ref(36, 3)], "right": [ref(36, 2)]})
    pair(t, "rear-wheel-house", "Rear wheel house", "Pasarruedas trasero", "painted steel", GUESS, "Lip follows the measured opening. Inner wall estimated to clear the tyre and tank", [.25, .10, -.10], 7, [ref(82, 25)])
    pair(t, "drip-rail", "Drip rail", "Gotero lateral", "painted steel", SCAN, "Traced in three photos", [.25, .45, 0], 5, [ref(102, 4)])
    t["lamp-panel"] = one("Lamp panel", "Soporte de radiador", "painted steel", GUESS, "Closes the gaps around the lamps. The drilled upper flange is part of the engine bay edges", [0, 0, .20], 6, [ref(24, 1)])
    # glass
    t["windscreen"] = one("Windscreen", "Parabrisas", "glass", SCAN, "Opening traced in three photos, its bow is a guess", [0, .55, .60], 4, [ref(43, 1)])
    t["rear-window"] = one("Rear window", "Luneta", "glass", SCAN, "Opening traced in four photos", [0, .70, -.35], 4, [ref(91, 1)])
    pair(t, "rear-side-window", "Rear side window", "Ventana lateral trasera", "glass", SCAN, "Opening traced in three photos. The section of the pop-out window seal is estimated", [.45, .10, 0], 4, [ref(88, 1)], True)
    # front
    pair(t, "headlamp", "Headlamp", "Faro delantero", "clear glass", SCAN, "Corners triangulated in four photos", [.05, 0, .40], 3, [ref(201, 1)])
    pair(t, "fog-lamp", "Yellow driving lamp", "Proyector de profundidad", "yellow glass", SCAN, "Triangulated in four photos", [0, 0, .62], 2, [ref(201, 11)])
    pair(t, "indicator", "Front indicator", "Faro de giro delantero", "orange plastic", SCAN, "Outline traced in four photos", [.15, 0, .42], 3, [ref(205, 1)])
    t["grille"] = one("Grille and badge", "Parrilla de radiador y emblema", "black plastic", SCAN, "Measured in the straight front photo", [0, 0, .48], 3, [ref(28, 3), ref(28, 13)])
    t["front-bumper"] = one("Front bumper and overriders", "Paragolpe delantero y uñas", "chromed steel", SCAN, "Edges and overriders triangulated; the overriders sit unevenly on this car", [0, 0, .80], 1, [ref(28, 31), ref(28, 30), ref(28, 33)])
    t["front-plate"] = one("Front number plate holder", "Soporte de placa patente delantera", "black plastic", SCAN, "Triangulated in two photos", [0, 0, .95], 1, [ref(25, 8)], "number-plate")
    # rear
    pair(t, "tail-lamp", "Tail lamp", "Faro trasero", "orange and red plastic", SCAN, "Corners triangulated, outline on the side from two photos", [.15, 0, -.40], 3, [ref(205, 8)])
    t["rear-bumper"] = one("Rear bumper, overriders and plate lamps", "Paragolpe trasero, uñas y luces de patente", "chromed steel", SCAN, "Edges and overriders triangulated; the overriders sit unevenly on this car", [0, 0, -.75], 1, [ref(99, 23), ref(99, 22), ref(99, 25)])
    t["rear-plate"] = one("Rear number plate holder", "Soporte de placa patente trasera", "black plastic", SCAN, "Triangulated in three photos", [0, 0, -.25], 2, [ref(98, 27)], "number-plate", "boot-lid")
    t["boot-badges"] = one("Badges and boot lock", "Emblemas y cerradura de baúl", "chromed metal", SCAN, "Oval, TAUNUS and lock from three photos", [0, 0, -.18], 2, [ref(94, 36), ref(94, 28), ref(94, 18)], None, "boot-lid")
    t["exhaust-tip"] = one("Exhaust tip", "Salida de escape", "steel", SCAN, "Mouth measured in five photos, sleeve length estimated in two. A replacement part", [0, -.10, -.60], 2)
    # on the cowl
    for side, i in (("right", 1), ("left", 2)):
        en, m, f, sign = SIDES[side]
        t["wiper-" + side] = one(f"Wiper, {en}", f"Limpiaparabrisas {m}", "black metal and rubber", SCAN, "Pivot triangulated, blade seen in two photos", [0, .45, .65], 1, [ref(50, 18), ref(50, 19)], "wiper")
    t["aerial"] = one("Aerial", "Antena", "black plastic", SCAN, "Foot triangulated in two photos; not the original part", [.10, .45, .20], 1, [ref(214, 1)])
    # wheels
    for end, z in (("front", .10), ("rear", -.10)):
        for side, (en, m, f, sign) in SIDES.items():
            es = "delantera" if end == "front" else "trasera"
            t[f"wheel-{end}-{side}"] = one(f"Alloy wheel, {end} {en}", f"Llanta {es} {f}", "aluminium", SCAN, "13 x 5 1/2 in; rim and 16 slots measured in four photos", [sign * .70, 0, z], 2, [ref(163, 1)], "wheel")
            mixed = end == "rear" and side == "right"
            source = "Two wide nuts and two plain hex nuts, centre cap missing in 161450" if mixed else "Wide alloy-wheel nuts, as in 161442; cap profile estimated"
            t[f"wheel-nuts-{end}-{side}"] = one(f"Wheel nuts, {end} {en}", f"Tuercas de rueda {es} {f}", "steel", SCAN, source, [.12, 0, 0], 1, id="wheel-nuts", parent=f"wheel-{end}-{side}")
            model = "Formula GT1, 162540 and 162608" if mixed else "Pirelli P400 Touring, 161857, 161910 and 162611"
            size = "P185/70 R13 read on the rear tyres" if end == "rear" else "P185/70 R13 assumed from the rear left, front size illegible"
            t[f"tyre-{end}-{side}"] = one(f"Tyre, {end} {en}", f"Cubierta {es} {f}", "rubber", SCAN, f"{model}. {size}. 580 mm across in photos, depth estimated", [sign * .95, 0, z], 1, [ref(163, 12)], "tyre")
    for key, row in t.items():
        row["id"] = row["id"] or key
    return t
