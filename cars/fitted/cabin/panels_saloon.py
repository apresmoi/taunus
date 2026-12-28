"""Four-door saloons. The drawings use z along the door, y up and depth towards the seats."""
from kit import *
import doors
import trimesh


def board(rear, late):
    # [m] Sections of the inner sheets every 80 mm, inset about 30 mm at the edges [e].
    # The back edge of the rear door turns round the wheel housing.
    if rear:
        b = -364 if late else -342
        points = [(-840, 360), (b + 14, 360), (b, 575), (b, 710), (b + 23, 910),
                  (-1166 if late else -1158, 910), (-1154, 860), (-1137, 800),
                  (-1104, 720), (-1066, 660), (-975, 586), (-898, 505), (-857, 424)]
    else:
        b = -298 if late else -276
        points = [(b + 16, 360), (636, 360), (654, 480), (651, 730), (633, 853),
                  (563, 910), (b + 18, 910), (b, 678)]
    return outline(points, 19, 3)


def backing(shape, rear):
    # [m] The exposed returns reach from the board to the inner door skin, which narrows at the sill.
    depths = [(350, 76), (480, 112), (700, 118), (800, 105), (870, 65), (920, 50)]
    section = outline([(340, 0), *[(y, -w) for y, w in depths], (930, 0)])
    across = Frame((-1200, 0, 0), x=(0, 1, 0), y=(0, 0, 1))
    shell = across.put(plate(section, 0, 1900))
    if rear:
        # [e] Allow for both the inclined trim and the flare above the rear wheel.
        shell = shell.transform([[1, 0, 0, 0], [0, 1, 0, 0], [.05, 0, 1, 17]])
    return plate(shape, -170, 0, 3) ^ shell


def trim(rear, late, style, handle):
    shape = board(rear, late)
    z, y = handle
    hole = rect(z - 43, z + 43, y - 20, y + 20, 6)
    body = backing(shape, rear) - plate(hole, -29, 20)
    # [p test-GXL74-seats, interiorL-01, cloth-GHIA-1981-B7-BORGONIA] Weld heights and loft are estimates.
    bands = {'gxl': [364, 453, 545, 649, 787, 907], 'l74': [364, 546, 652, 787, 907],
             'l81': [364, 545, 662, 791, 907], 'ghia': [364, 511, 655, 855]}[style]
    pads = []
    keep = plate(grown(shape, -4), -3, 20) - plate(hole, -4, 22)
    for low, high in zip(bands, bands[1:]):
        puff = style == 'gxl' or (style == 'l74' and low == 787)
        h = 12 if puff else 5
        roll = 36 if puff else 8
        # The weld is lower than the crown, with a broad radius approaching the seam.
        edge = [(2, 0), (3, .33*h), (.35*roll + 3, .78*h), (roll, h)]
        profile = [(low+2, -2), (high-2, -2), *[(high-t, w) for t, w in edge],
                   *[(low+t, w) for t, w in reversed(edge)]]
        across = Frame((-1200, 0, 0), x=(0, 1, 0), y=(0, 0, 1))
        pads.append(across.put(plate(outline(profile), 0, 1900)) ^ keep)
    if style == 'ghia':
        return {'panel cover': merge(body, pads[1]), 'panel carpet': pads[0], 'panel cloth': pads[2]}
    return {'black vinyl' if style == 'l81' else 'panel cover': merge(body, *pads, crease=65)}


def release(late):
    # [m] The measured cup and pivot. The earlier bright surround is rounder [p test-GXL74-dash].
    r = 7 if late else 12
    outer = rect(-49, 49, -25, 25, r, 3)
    inner = rect(-41, 41, -18, 18, 5, 3)
    cup = plate(rect(-43, 43, -20, 20, 6, 3), -29, 12) - plate(inner, -26, 16)
    rim = plate(outer - inner, 4 if late else 9, 15, 1.5)
    lever = hull(box(-35, -26, -13, 13, -14, -7), box(-18, 20, -13, 13, -1, 6, 1.5))
    lever += box(-35, -30, -13, 13, -27, -10)
    return {'black plastic': merge(cup, rim) if late else cup,
            'chromed metal': lever if late else merge(lever, rim)}


def small_rest(plain):
    # [c 63, 75] 71BB-T24180, length about 200 mm. The GXL has a raised cushion [p test-GXL74-seats].
    base = plate(rect(-101, 101, -24, 19, 15), 0, 57, 10, steps=4)
    if plain:
        return base
    # Fingers fit through the opening behind the raised front lip [e].
    body = plate(rect(-102, 102, -25, 10, 14), 0, 59, 11, steps=4)
    body -= box(-68, 68, -32, 18, -3, 39, 5)
    pad = plate(rect(-101, 101, 8, 32, 11), 0, 60, 10, steps=4)
    pad -= box(-68, 68, 4, 39, -3, 39, 5)
    return merge(body, pad)


def ashtray():
    # [c 75 figs 22, 23] The closed lid, its surround and the projecting lip are sized by eye.
    face = rect(-45, 45, -24, 24, 6, 3)
    return {'black plastic': plate(face, 0, 15, 2),
            'bright trim': merge(plate(grown(face, -3), 14, 18, 1.5),
                                 box(-29, 29, 8, 13, 17, 24, 1.5))}


def seal(rear, late):
    # [m] Follow the sill, centre pillar, roof edge and the edges of the two door shells.
    b = -332 if late else -309
    if rear:
        top = (-930, 1280) if late else (-775, 1260)
        path = [(-857, 363), (b-23, 363), (b-23, 650), (b-6, 984), (b-33, top[1]),
                top, (-1015, 1150), (-1180, 960), (-1192, 866), (-1135, 715),
                (-1090, 640), (-932, 494)]
    else:
        path = [(b+23, 363), (661, 363), (678, 585), (669, 851), (460, 1000),
                (168, 1269 if late else 1254), (b+9, 1270 if late else 1260),
                (b+52, 984), (b+23, 650)]
    ring = round_corners(path, 53, 4)
    # Preserve the corner tangencies while subdividing the long runs up the pillars.
    ring = np.vstack([resample([a, b], 87)[:-1] for a, b in zip(ring, np.roll(ring, -1, 0))])
    z, y = ring.T
    x = np.interp(y, [360, 490, 760, 910, 1000, 1150, 1280], [735, 761, 762, 707, 678, 610, 551])
    # [m] A flattened retaining flange and the compressible bead of the measured seal.
    on = unit(np.roll(ring, -1, 0) - np.roll(ring, 1, 0))
    section = [(-11, -4), (10, -4), (10, 2), (5, 2), (9, 9), (7, 16), (0, 19), (-7, 16), (-9, 9), (-5, 2), (-11, 2)]
    return loft([[(a+d, h-u*w, t+v*w) for w, d in section] for a, h, t, (u, v) in zip(x, y, z, on)], closed_path=True)


def parts():
    # [m] Bring the measured fittings back into the drawing plane before repositioning them.
    def local(mesh, z, y):
        return merge(mesh).moved(doors.SIDE.axes.T, (-z, -y, M.DOOR_TRIM_X))

    # [m] Keep the measured grip opening and pad seam at the cabin's smaller triangle budget.
    rest_mesh = doors.armrest()
    # Weld the coincident vertices left by the field mesher before reducing the grip.
    welded = trimesh.Trimesh(rest_mesh.points, rest_mesh.faces)
    points, faces = fast_simplification.simplify(np.array(welded.vertices), np.array(welded.faces, np.int32),
                                                target_count=1450, agg=7)
    long_rest = local(Mesh(points, faces), 43, 610)
    grille = local(doors.speaker(False), 472, 615)
    short = small_rest(False)
    for rear in (False, True):
        # [e] The rear face comes in 20 mm towards the wheel arch.
        slope = .025 if rear else 0
        plane = Frame((M.DOOR_TRIM_X + 340*slope, 0, 0), x=(slope, 0, 1), y=(0, 1, 0))
        handle = (-480, 598) if rear else (325, 598)
        rest = (-737, 610) if rear else (69, 610)
        pivot = (-474, 731) if rear else (356, 750)
        turn = 139 if rear else -37  # [p test-GXL74-seats, cloth-GHIA-1981-B7-BORGONIA]
        prefix = 'rear-' if rear else ''

        def pair(key, versions, name, es, shape, material, source, refs, kind, suffix='', pos=(0, 0, 0), fixed=False):
            left = {}
            for mat, item in solid_list(shape, material).items():
                mesh = merge(item)
                left[mat] = mesh if fixed else plane.put(mesh.moved(np.eye(3), pos))
            for side in ('left', 'right'):
                door = 'rear-door-' + side if rear else ('driver-door' if side == 'left' else 'passenger-door')
                where = ('rear ' if rear else 'front ') + side
                place = ('trasera' if rear else 'delantera') + (' izquierda' if side == 'left' else ' derecha')
                yield Part(f'{prefix}{key}-{side}{suffix}', versions, f'{name}, {where}', f'{es} de puerta {place}',
                           left if side == 'left' else {m: s.mirrored() for m, s in left.items()},
                           source=source, catalogue=refs, id=kind, door='' if fixed else door)

        for style, versions, ref in [('l74', (L74,), 'catalogue p63 fig 43 and p75'), ('gxl', (GXL,), 'test-GXL74-seats'),
                                     ('l81', (L81,), 'interiorL-01'), ('ghia', (GHIA, GHIAS), 'cloth-GHIA-1981-B7-BORGONIA and B8-VICUNA')]:
            yield from pair('door-trim', versions, 'Door trim', 'Panel tapizado', trim(rear, versions[0] in LATE, style, handle),
                            '', 'Outline from the saloon door, welds estimated from '+ref, [(75,'21') if rear else (63,'43')], 'door-trim', '-'+style)
        for late, versions, tag in [(False, (L74,GXL), '-74'), (True, (L81,GHIA,GHIAS), '-81')]:
            yield from pair('door-seal', versions, 'Door seal', 'Burlete', seal(rear, late), 'black rubber',
                            'Saloon opening, section estimated from the measured coupé', [(63,'40')], 'door-seals', tag, fixed=True)
            yield from pair('door-inside-handle', versions, 'Inside handle', 'Manija interior', release(late), '',
                            'Measured cup, rim from test-GXL74-dash and interiorghia', [(71,'21'),(71,'22')], 'door-inside-handle', tag, (*handle,0))
        for versions, shape, tag in [((L74,), small_rest(True), 'plain'), ((GXL,L81), short, 'small'), ((GHIA,GHIAS), long_rest, 'ghia')]:
            yield from pair('door-armrest', versions, 'Armrest', 'Apoyabrazo', shape, 'trim plastic',
                            'Measured long grip or short bar estimated from test-GXL74-seats and interiorL-01', [(63,'36')], 'door-armrest', '-'+tag, (*rest,0))
        for key, make, mat, name, es in [('window-crank', doors.winder, 'chromed metal', 'Window crank', 'Manija levantavidrio'),
                                        ('window-crank-knob', doors.winder_knob, 'black plastic', 'Window crank knob', 'Perilla de manija levantavidrio')]:
            fitting = local(make(turn), *M.WINDER)
            if make is doors.winder:
                fitting = merge(fitting, cylinder(17, -5, 5, 20, 1))
            yield from pair(key, SALOONS, name, es, fitting, mat, 'Measured crank, location from test-GXL74-seats',
                            [(71,'4')], 'window-winder', pos=(*pivot, 9))
        x,y,z,_ = M.LOCK_BUTTON
        yield from pair('door-lock-button', SALOONS, 'Lock button', 'Seguro', local(doors.lock_button(),z,y), 'black plastic',
                        'Measured button, position from test-GXL74-door', [(71,'19')], 'door-latch', pos=(-1010 if rear else -190,910,0))
        rail = plate(board(rear, True) ^ rect(-1200, 700, 858, 906), -2, 13, 6, steps=3)
        yield from pair('door-rail', (GHIA,GHIAS), 'Wood door rail', 'Bagueta de madera', rail, 'red veneer',
                        'Height estimated from cloth-GHIA-1981-B1-AZUL and interiorGhiaS-2', [(63,'49')], 'door-rail', '-ghia')
        if rear:
            yield from pair('door-ashtray', SALOONS, 'Ashtray', 'Cenicero', ashtray(), '', 'Catalogue p75, position estimated',
                            [(75,'22'),(75,'23')], 'door-ashtray', pos=(-946,715,0))
        else:
            yield from pair('door-speaker', (GHIA,GHIAS), 'Speaker grille', 'Rejilla de parlante', grille, 'black plastic',
                            'Measured passenger grille, location from cloth-GHIA-1981-B7-BORGONIA', [(208,'9')], 'door-speaker', '-ghia', (490, 591, 3))
