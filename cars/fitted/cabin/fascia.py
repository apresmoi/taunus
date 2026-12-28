"""Dashboard fittings of the Argentine saloons and coupés."""
from functools import partial

from kit import *
import dashboard as dash
import instruments as gauges

BLACK = "black plastic"
BRIGHT = "bright trim"
BASE = (L74, L81)
DELUXE = (GXL, GT75, SP79)


def bead(edge, height=0):
    """The 2 mm plated half-round follows the edge [p test-L77-vent, e]."""
    edge = edge.simplify(.45)
    ring = edge - grown(edge, -2).simplify(.45)
    return layered(ring, [(height - .1, 0), (height + .75, .32), (height + 1, .8)])


def panel(material, early, single, extra):
    # [m] Keep the steel panel's reveal and column cutout. [c 59] The L has one rocker.
    edge = outline(DASH.outline(M.PANEL)[::-1], M.PANEL_ROUND[::-1], 2)
    window, lighter, switches, heater, radio, vent = [hole.simplify(.28) for hole in dash.openings()]
    if single:
        a, b, c, d = M.SWITCHES
        switches = dash.opening((a + b) / 2, b, c, d).simplify(.2)
    field = dash.opening(-114, 73, 809, 914, 3).simplify(.2)  # [p TaunusGT75-Tablero, e]
    switch_plate = dash.opening(81, 139, 808, 862).simplify(.2)
    face = edge - window - lighter - switch_plate - field - vent - dash.round_hole(M.DIMMER, 3.3, 10)
    cut = dash.from_front(M.PANEL_NOTCH, 400, 800)
    body = DASH.put(plate(face, -4, 0)) - cut
    inserts = [plate(field - heater - radio, -4, 0), plate(switch_plate - switches, -4, 0)]
    inserts.extend(cylinder(4, 0, 1.5, 10).translate((*DASH.uv(x, y), 0)) for x, y in M.PANEL_SCREWS)
    result = {material: body, BLACK: DASH.put(merge(*inserts))}
    if early:
        lines = [bead(grown(edge, -2)), bead(dash.opening(*M.WINDOW, 6, 2))]
        if extra:
            # [p TaunusL74-Tablero, test-L77-vent] The four fields share a baseline.
            compartment = grown(edge, -7) ^ dash.opening(467, 600, 808, 920)
            lines += [bead(compartment), bead(dash.opening(78, 142, 807, 914)),
                      bead(dash.opening(-116, 75, 807, 915))]
        result[BRIGHT] = merge(*(DASH.put(line) - cut for line in lines))
    return result


def vent_panel(material, early):
    # [m] Ford's dished passenger end, with the early plated perimeter.
    result = {material: dash.vent_panel()}
    if early:
        edge = outline(DASH.outline(M.VENT_PANEL)[::-1], (3, 6, 16, 6, 3), 3)
        # The vent interrupts the plated border on the tapered end [m].
        relief = plate(dash.round_hole(M.VENT_RIGHT, M.VENT_R + 1), -8, 4)
        result[BRIGHT] = DASH.put(bead(grown(edge, -3)) - relief)
    return result


def badge():
    # [p SP79-5, SP81-6] Dimensions estimated from the lid. The two rows alternate.
    place = DASH.moved(*DASH.uv(-473, 816), 3.6)
    s = gauges.line_of([(-3, 10), (-15, 10), (-15, 5), (-3, 5), (-3, 0), (-15, 0)], 2.5)
    p = gauges.line_of([(3, -1), (3, 10), (15, 10), (15, 4), (3, 4)], 2.5)
    checks = [box(x, x + 3.9, y, y + 3.9, 2, 3) for j, y in enumerate((-12, -8)) for x in range(-16 + j*4, 16, 8)]
    return {BRIGHT: place.put(plate(rect(-19, 19, -14, 14, 1), 0, 2, .6)),
            "red print": place.put(plate(s + p, 2, 3)), BLACK: place.put(merge(*checks))}


def lid(material, early):
    # [m, c 55 figs 15–16] The early pull has a solid face and a fluted grip.
    x, y, r, depth = M.LID_KNOB
    place = DASH.moved(*DASH.uv(x, y), 0)
    result = {}
    if early:
        grip = turned([(0, 3.6), (13, 3.6), (13, 10), (r, 13), (r, depth-3),
                       (r-3, depth), (0, depth)], 24)
        ribs = [box(r-1, r+1, -1, 1, 14, depth-3).rotate((0, 0, a)) for a in range(0, 360, 15)]
        result[BLACK] = place.put(merge(grip, *ribs))
        # [p test-GT75-dash] The early lid lacks the later raised end rib.
        result[material] = DASH.put(plate(dash.opening(*M.LID, 5), -9, 3.6, 3, 1))
        result[BRIGHT] = DASH.put(bead(dash.opening(*M.LID, 6, -4), 3.6))
    else:
        # [p SP81-6] A recessed chrome barrel in a round black bezel.
        result[material] = dash.glovebox_lid()
        bezel = turned([(0, 3.6), (15, 3.6), (r, 11), (r, depth-4), (r-3, depth),
                        (11, depth), (9, depth-5), (0, depth-5)], 24)
        result[BLACK] = place.put(bezel)
        result[BRIGHT] = place.put(plate(disc(8, sides=20) - slot((0, -4), (0, 4), 1.2, 8), depth-5, depth-2))
    return result


def radio(style):
    # [m] The case fits inside the steel aperture. Dimensions on the face are
    # estimates from [p TaunusGT75-Tablero, tablero_L, interiorGT83-01].
    a, c, b, d = dash.opening(*M.RADIO).bounds()
    place = DASH.moved((a+b)/2, (c+d)/2, 0)
    early, tape = style == "early", style == "cassette"
    edge = rect((a-b)/2+1, (b-a)/2-1, -(d-c)/2+1, (d-c)/2-1, 2, 2)
    face = plate(edge, -7, 2, 1, steps=1)
    metal = [box(-84, 84, -21, 21, -144, -7)]
    dark, keys = [], []
    if tape:
        slot_edge = rect(-52, 52, -4, 9, 2, 2)
        face = face - plate(slot_edge, -5, 4)
        dark.append(plate(slot_edge, -5, -2))
        metal.append(plate(grown(slot_edge, 1) - slot_edge, 2, 3))
    radius = 14 if early else 10
    for x in (-67, 67):
        metal.append(turned([(radius-3, 2), (radius+1, 2), (radius+1, 7), (radius, 9),
                             (radius-3, 9)], 16).translate((x, 0, 0)))
        keys.append(cylinder(radius-3, 2, 17, 16, 1.6).translate((x, 0, 0)))
    y = 16 if tape else 8
    h = 4 if tape else 8
    dark.append(box(-44, 44, y-h, y+h, 2, 3))
    # The cassette must pass between the sides of the bezel [p tablero_Ghia].
    width = 55 if tape else 47
    metal.append(plate(rect(-width, width, -20, y+h+2, 2, 2) - rect(2-width, width-2, -18, y+h+1), 2, 4))
    count = 7 if tape else 5
    for x in np.linspace(-35, 35, count):
        half = 5 if tape else 8
        keys.append(plate(rect(x-half, x+half, -16, -7 if tape else -3, 0), 2, 10, 1, steps=1))
    marks = [box(x-.4, x+.4, y-2, y+(2 if x % 20 else h-1), 3, 4) for x in range(-40, 41, 5)]
    marks.append(box(-42, 42, y-3, y-2, 3, 4))
    return {BLACK: place.put(face), "black rubber": place.put(merge(*dark)),
            "grained black": place.put(merge(*keys)), BRIGHT: place.put(merge(*metal)),
            "white print": place.put(merge(*marks)), "red print": place.put(box(9, 11, y-h, y+h, 3, 5))}


def ashtray():
    # [p TaunusGXL74-Tablero, m] Follow the bends in the uncut steel below the radio.
    x0, x1, low, high = M.ASHTRAY
    line = [(491, high), *M.STEEL[3:6], (556.5, low)]
    cover = dash.along_x([(z-3, y) for z, y in line] + line[::-1], x1, x0)
    lip = dash.along_x([(552, low), (538, low), (538, low+3), (551, low+4)], x1-4, x0+4)
    return merge(cover, lip)


def cubby():
    # [p interiorL-01, e] The mouth is about one and a half radio widths.
    # The swept sides follow the slope under the ashtray [m].
    outer = rect(-159, 111, 584, 688, 17, 5)
    inner = rect(-151, 103, 594, 673, 10, 5)
    shell = plate(outer, 470, 637, 6, 4) - plate(inner, 460, 627, 8)
    (z0, y0), (z1, y1) = M.MOULDING_LOW
    top = dash.along_x([(z0, y0), (z1, y1), (650, 664), (650, 570), (z0, 570)], 120, -170)
    return shell ^ top


def dial_plate():
    """[m] Mate the sloping instrument face to the common dashboard tunnel."""
    edge = gauges.face_outline().simplify(.25)
    face = edge
    rims = []
    for u, v, r in (gauges.SPEED, gauges.TACHO, gauges.MIDDLE):
        hole = disc(r, (u, v), 28)
        face -= hole
        rims.append(plate(disc(r+2, (u, v), 28) - hole, 0, 1.6))
    for spot in gauges.lamp_spots():
        face -= gauges.lamp_window(spot).simplify(.25)
    a, c, b, d = edge.bounds()
    far = FACE(np.array([(u, v, -2.4) for u in (a, b) for v in (c, d)]))
    near = DASH(np.array([(*DASH.uv(x, y), -4) for x in M.WINDOW[:2] for y in M.WINDOW[2:]]))
    centre = far.mean(0)
    corners = np.vstack([near, far])
    tunnel = Manifold.hull_points((corners-centre)*[1.02, 1.02, 1]+centre)
    bore = Manifold.hull_points(np.vstack([corners, near+6*DASH.axes[:, 2], far+6*gauges.WAY_BACK]))
    return merge(FACE.put(join(plate(face, -2.4, 0), *rims)), tunnel-bore)


def medallion():
    # [c 59 figs 2, 6] The L carries a medallion in the centre aperture.
    # The shield and crown follow TaunusL74-Tablero [e].
    u, v, r = gauges.MIDDLE
    place = FACE.moved(u, v, 0)
    shield = outline([(-18, 13), (18, 13), (17, -8), (0, -21), (-17, -8)])
    chevron = gauges.line_of([(-13, -7), (0, 7), (13, -7)], 3)
    crest = (shield - grown(shield, -2)) + chevron
    for x in (-10, 0, 10):
        crest += outline([(x-3, 17), (x-3, 22), (x, 19), (x+3, 22), (x+3, 17)])
    return merge(place.put(cylinder(r+1, -4, -2.4, 32)),
                 place.put(cylinder(r, -2.4, .5, 32)),
                 place.put(plate(crest, .5, 2.5)))


def housing():
    return merge(dial_plate(), gauges.reset_knob())


def combined():
    # [p comb_L, c 59 figs 8, 10] Both scales occupy the former rev counter opening.
    u, v, r = gauges.TACHO
    place = FACE.moved(u, v, gauges.DIAL)
    dial = cylinder(r+1.4, -18, 0, 40)
    rim = plate(disc(r+1.4, sides=40) - disc(r+.3, sides=40), 0, 9)
    marks, limits = [], []
    for sign in (1, -1):
        for i in range(-2, 3):
            angle = sign * (90 - 12*i)
            danger = i == -2*sign
            (limits if danger else marks).append(gauges.tick((0, 0), angle, 33, 41, 4 if danger else 1.6))
    pump = (rect(-4, 1, 12, 20) - rect(-3, 0, 16, 19)) + gauges.line_of([(1, 19), (4, 17), (4, 12)], 1)
    heat = disc(2, (0, -18), 10) + rect(-.7, .7, -18, -11) + rect(0, 3, -13, -12)
    marks.extend((pump, heat, gauges.line_of([(-5, -22), (-2, -21), (2, -22), (5, -21)], 1)))
    return {BLACK: place.put(join(dial, rim)),
            "white print": place.put(merge(*(plate(s, 0, 1) for s in marks))),
            "red print": place.put(merge(*(plate(s, 0, 1) for s in limits)))}


# Degrees of the two tips, and of both scales from empty or cold to full or hot, as in combined().
TIPS = (109, -116)
SCALES = ([(0, 114), (1, 66)], [(0, -114), (1, -66)])


def pointers():
    # [p comb_L, veloc_L] Only the tips show in the two crescent windows.
    petrol, water = (plate(gauges.tick(gauges.TACHO, a, 30, 42, 2), gauges.DIAL+2, gauges.DIAL+3) for a in TIPS)
    return {"speed": FACE.put(gauges.needle(gauges.SPEED, *M.NEEDLE_SPEED)), "petrol": FACE.put(petrol), "water": FACE.put(water)}


def marked(shapes, material):
    """Each of them moves by itself."""
    return {f"{material} @{mark}": shape for mark, shape in shapes().items()}


def speed_scale():
    # [m, p veloc_L] The borrowed part is the bare dial. The five lamp symbols
    # also belong to the separate print layer. The odometer reading is illustrative.
    u, v, _ = gauges.SPEED
    marks = []
    for value, angle in M.SPEED_SCALE:
        a = np.radians(angle)
        marks.append(gauges.tick(gauges.SPEED, angle, 39, 43, 1.6))
        marks.append(gauges.printed(str(value), (u+33*np.cos(a), v+33*np.sin(a)), 4.8))
    for first, second in zip(M.SPEED_SCALE, M.SPEED_SCALE[1:]):
        marks.append(gauges.tick(gauges.SPEED, (first[1]+second[1])/2, 41, 43, 1))
    layer = [plate(s.simplify(.13), gauges.DIAL, gauges.DIAL+1) for s in marks]
    return FACE.put(merge(*layer))


def counter_print():
    """[m] Both counters and the row of warning symbols sit behind the dial rims."""
    u, v, _ = gauges.SPEED
    layer = [plate(gauges.printed("km/h", (u, v-26), 3).simplify(.13), gauges.DIAL, gauges.DIAL+1)]
    for (up, _, high, pitch), word in zip(M.COUNTERS, ("00012", "0000")):
        layer.append(plate(gauges.printed(word, (u, v+up), high, .13, pitch).simplify(.12), gauges.DIAL-.8, gauges.DIAL-.2))
    for k, (x, y) in enumerate(gauges.lamp_spots()):
        layer.append(plate(gauges.sign(k).simplify(.15).translate((x, y-1.5)), gauges.LAMP, gauges.LAMP+1))
    return FACE.put(merge(*layer))


def parts():
    for suffix, versions, material, photo in (
        ("l74", (L74,), "grained black", "TaunusL74-Tablero and test-L77-vent"),
        ("light", (GXL, GT75), "light veneer", "TaunusGXL74-Tablero and TaunusGT75-Tablero"),
        ("dark", (SP79,), "dark veneer", "SP79-5 and SP79-9"),
        ("l81", (L81,), "silver plastic", "tablero_L and interiorL-01"),
        ("red", (GHIA, GHIAS, SP81), "red veneer", "tablero_Ghia, GHIA-1981-B4-HABANO-CUERO and SP81-6"),
    ):
        early = versions[0] in EARLY
        side = "slate plastic" if versions == (L81,) else material
        source = f"Measured 1983 outlines and openings. Finish and trim estimated from {photo}."
        yield Part("dash-panel-"+suffix, versions, "Instrument panel surround", "Marco del tablero",
                   partial(panel, material, early, versions[0] in BASE, versions == (L74,)),
                   exact="photo", source=source, catalogue=[(59, "33")], id="dash-panel")
        yield Part("vent-panel-"+suffix, versions, "Right vent surround", "Moldura de tobera derecha",
                   partial(vent_panel, side, early), exact="photo", source=source, catalogue=[(55, "26")], id="vent-panel")
        yield Part("glovebox-lid-"+suffix, versions, "Glovebox lid with catch", "Tapa de guantera con cierre",
                   partial(lid, side, early), exact="photo", source=source, catalogue=[(55, "9"), (55, "15" if early else "16")],
                   id="glovebox-lid")
    yield Part("glovebox-badge-sp", (SP79, SP81), "SP glovebox badge", "Emblema SP de guantera", badge,
               exact="photo", source="SP79-5 and SP81-6, scaled against the glovebox lid.", id="glovebox-badge")
    for version, suffix, material, colour, photo in (
        (L74, "l74", "grained black", "red print", "TaunusL74-Tablero"),
        (L81, "l81", "dark grey plastic", "orange plastic", "tablero_L and comb_L"),
    ):
        source = f"Measured window, dial and warning lamp positions. Relief and colours estimated from {photo}."
        yield Part("instrument-housing-"+suffix, (version,), "Instrument housing", "Carcasa del tablero",
                   partial(housing), material, "photo", source, [(59, "2"), (59, "6")], id="instrument-housing")
        yield Part("instrument-needles-"+suffix, (version,), "Instrument needles", "Agujas del tablero",
                   partial(marked, pointers, colour), colour, "photo", source, id="instrument-needles",
                   moves={"speed": turning(FACE, gauges.SPEED[:2], M.NEEDLE_SPEED[0], M.SPEED_SCALE),
                          **{mark: turning(FACE, gauges.TACHO[:2], tip, scale) for mark, tip, scale in zip(("petrol", "water"), TIPS, SCALES)}})
    yield Part("instrument-medallion-l", BASE, "Instrument panel medallion", "Escudo del tablero",
               medallion, BLACK, "photo", "Centre relief estimated from TaunusL74-Tablero and tablero_L.", id="instrument-housing")
    yield Part("fuel-gauge-l", BASE, "Combined fuel and temperature gauge", "Indicador de combustible y temperatura",
               combined, exact="photo", source="comb_L, scaled to the measured right dial.", catalogue=[(59, "8"), (59, "10")], id="fuel-gauge")
    yield Part("instrument-scales-l", BASE, "Speedometer scale", "Escala del velocímetro",
               speed_scale, "white print", "photo", "veloc_L and measured speedometer.", [(59, "16")], id="instrument-scales")
    yield Part("instrument-symbols-l", BASE, "Counter figures and lamp symbols", "Cifras del odómetro y símbolos de testigos",
               counter_print, "white print", "photo", "Measured lamp and odometer windows, illustrative reading.", [(59, "14")], id="instrument-scales")
    for style, versions, photo in (("early", EARLY, "TaunusGT75-Tablero"), ("plain", (L81,), "tablero_L"),
                                   ("cassette", LATE[1:], "interiorGT83-01 and tablero_Ghia")):
        tape = style == "cassette"
        yield Part("radio-"+style+("-late" if tape else ""), versions, "Radio cassette player" if tape else "Radio", "Radiocasete" if tape else "Radio",
                   partial(radio, style), exact="photo", source=f"Measured case opening. Knobs, buttons and scale estimated from {photo}.", id="radio")
    for versions, suffix, colour in (((L74,), "l74", "red plastic"), (DELUXE, "early", BLACK)):
        yield Part("hazard-switch-"+suffix, versions, "Hazard light switch", "Tecla de balizas",
                   {colour: dash.rocker(True), "white print": dash.rocker(True, True)}, exact="photo",
                   source="Measured rocker with finish from TaunusL74-Tablero and TaunusGT75-Tablero.", catalogue=[(59, "38")], id="hazard-switch")
    a, b, c, d = M.SWITCHES
    yield Part("switch-blank-early", DELUXE, "Switch blank", "Tapa ciega de tecla",
               DASH.put(plate(dash.opening(a+.5, (a+b)/2-.5, c+.5, d-.5, 2), -3, 1, 1)), BLACK,
               "photo", "Measured second switch opening, blank as in TaunusGT75-Tablero.", id="switch-blank")
    yield Part("ashtray-early", EARLY, "Dashboard ashtray", "Cenicero del tablero", ashtray, BLACK,
               "photo", "TaunusGXL74-Tablero, fitted to the measured steel bends.", [(55, "22")], id="ashtray")
    yield Part("dash-cubby-l81", (L81,), "Dashboard storage shelf", "Portaobjetos bajo tablero", cubby, "slate plastic",
               "photo", "Width and depth estimated from interiorL-01, below the measured ashtray.", id="dash-cubby")
