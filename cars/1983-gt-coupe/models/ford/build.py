"""Rebuild and check the factory overlays: python cars/1983-gt-coupe/models/ford/build.py."""
import json
from pathlib import Path

import numpy as np
import trimesh as tm

import measurements as M
from check import check
from measurements import X, Y, Z, unit
from shapes import skin, circle, bends, basis, box, curve, length, rod, tube, turned

HERE = Path(__file__).resolve().parent
scene = tm.Scene(base_frame="ford-root")
parts = {}


def part(key, change, name, es, source, meshes, refs=None, exact="estimated"):
    key = "ford-" + key
    assert key not in parts
    catalogue = M.changes[change]["catalogue"] if refs is None else [dict(page=p, fig=str(f)) for p, f in refs]
    parts[key] = dict(name=name, es=es, change=change, catalogue=catalogue, exact=exact, source=source)
    mesh = tm.util.concatenate(meshes)
    mesh.apply_scale(.001)
    mesh.visual = tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(
        name="Ford", baseColorFactor=[63, 154, 255, 255], metallicFactor=0, roughnessFactor=1))
    scene.add_geometry(mesh, geom_name=key, node_name=key)


def band(a, b, radius=M.BAND_R, width=M.BAND_WIDTH):
    v = unit(np.subtract(b, a))
    return rod(a + v*width/2, a + v*width*1.5, radius)


def filter_and_hose():
    part("fuel-filter", "fuel-filter", "FG-2 inlet filter", "Filtro de nafta FG-2",
         "Lower sketch p. 261, can about 25 × 39 mm against the pump flange. Inlet side from the 1982-on parts list. Position estimated.",
         [turned(M.FILTER, M.ALONG, M.CAN, 32)], [(261, 17)], "drawing")
    p = M.SHORT_PIPE
    part("filter-pipe", "fuel-filter", "Filter to pump pipe", "Caño del filtro a la bomba",
         "BAD9DZ-9B273-A from 1982, p. 262. Loop inferred from p. 261 and pump stub. Joint lengths estimated.",
         [tube(curve(p), M.STEEL_R), rod(p[-1], p[-2], M.HOSE_R), band(p[-1], p[-2])], [(261, 19), (261, 18)])
    p = M.DELIVERY
    path = curve(p)
    print("Pump to carburettor: %.1f mm" % length(path))
    part("delivery-hose", "fuel-filter", "Pump to carburettor hose", "Manguera de bomba a carburador",
         "81BR-9C327-A, cut to 460 ±4 mm, catalogue p. 262. Bends estimated between the pump and carburettor.",
         [tube(path, M.HOSE_R), band(*p[:2]), band(*p[:-3:-1])], [(261, 20)])


def fuel_lines():
    paths = []
    for i, (key, name, es, points, radius, refs) in enumerate([
            ("supply", "Supply", "Alimentación", M.SUPPLY, M.STEEL_R, [(169, 15), (169, 23), (261, 18)]),
            ("return", "Return", "Retorno", M.RETURN, M.RETURN_R, [(169, 27), (169, 28), (169, 22), (268, "35a")])]):
        path = curve(points)
        paths.append(path)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]

        def section(a, b):
            q = np.r_[a, s[(s > a) & (s < b)], b]
            return np.stack([np.interp(q, s, v) for v in path.T], axis=1)

        a, b = M.TANK_JOIN, s[-1]-M.END_HOSES[i]
        items = [tube(section(a, b), radius)]
        for hose in (section(0, a), section(b, s[-1])):
            items.extend([tube(hose, M.HOSE_R), band(*hose[:2]), band(*hose[:-3:-1])])
        part("fuel-"+key, "fuel-lines", name+" line with end hoses", es+" de nafta con mangueras",
             "Catalogue pp. 169–171, 262. Steel beside the surviving clip. End hoses %d and %d mm. "
             "Bends, diameters and joints estimated." % (M.TANK_JOIN, M.END_HOSES[i]) +
             (" Return via the inferred relief stub, p. 270. Rear section 80BR-9C318-D, p. 171." if i else ""), items, refs)
    clips = []
    width, gauge, drop = M.CLIP_SECTION
    for z, top in M.CLIPS:
        a, b = [np.array([np.interp(z, p[:, 2], v) for v in p.T]) for p in paths]
        mid = (a+b)/2
        span = abs(a[0]-b[0])/2 + drop
        y = min(a[1], b[1])-drop
        clips.append(box([mid[0], y, z], [2*span, gauge, width]))
        for side in (-1, 1):
            clips.append(box([mid[0]+side*span, (top+y)/2, z], [gauge, top-y, width]))
    part("fuel-clips", "fuel-lines", "Floor pipe clips", "Grapas de cañerías de nafta",
         "Rear station from the surviving clip. Others inferred from p. 169 and the floor profile.",
         clips, [(169, 19), (169, 21)])


def heater():
    for key, name, es, p in M.HEATER:
        # Two clamps in the old set were on the feed and choke hoses, away from the tees.
        clips = [band(*M.S.HOSE_FEED_FRONT[:2], 15, 10), band(*M.S.HOSE_CHOKE[:2], 13, 10)] if key == "feed" else []
        part("heater-"+key, "heater-t-pieces", name+" hose at heater", es+" del calefactor",
             "Unbranched hose as on p. 47. Diameter and both ends from the scan, bend across the missing tee inferred.",
             [tube(curve(p), M.HEATER_R, 20), band(*p[:2], *M.HEATER_BAND), band(*p[:-3:-1], *M.HEATER_BAND), *clips],
             [(47, 18), (47, 19)], "scan")


def breather():
    part("vent-filter", "breather", "Filler cap filter and elbow", "Filtro y codo del tapón de aceite",
         "D9FZ-6768-B, 1982-on inset p. 279. Filter height and elbow estimated on the measured filler cap.",
         [turned(M.CAP, M.UP, M.VENT_CAN, 32), tube(curve(M.ELBOW), M.ELBOW_R)], [(279, 12)])
    part("vent-hose", "breather", "Breather to air cleaner", "Manguera al filtro de aire",
         "81BR-6853-A, closed circuit in manual pp. 28 and 116. Bend to the 21.6 mm side hole inferred.",
         [tube(curve(M.VENT_HOSE), M.VENT_R, 20), turned(M.HOLE, M.OUT, M.VENT_SEAL, closed=True)], [(279, 7)])


def brake():
    p = M.BRAKE
    flats, depth = M.NUT
    pieces = [tube(curve(p), M.S.BRAKE_PIPE/2)]
    for a, way in [(p[0], M.side), (p[-1], unit(np.subtract(p[-1], p[-2])))]:
        pieces.append(turned(a, way, [(0, flats*.52), (depth*.12, flats/np.sqrt(3)),
                                      (depth*.8, flats/np.sqrt(3)), (depth, flats*.48)], 6))
    part("rear-brake-line", "brake-adapters", "Rear circuit pipe and flare nuts", "Caño y tuercas del circuito trasero",
         "80BR-2B253-A. 4.76 mm pipe, manual p. 336. From the bare boss to the measured valve, first bend inferred.",
         pieces)


def driveshaft():
    change = "driveshaft"
    a, b, c = M.FRONT, M.MIDDLE, M.REAR
    x, y, z = basis(M.BOX_AXIS)
    disc = [turned(a, z, M.COUPLING, 48, closed=True), turned(a, z, M.DRIVE_HUB, 32)]
    pitch, sleeve, head, reach = M.DRIVE_BOLT
    for i, (u, v) in enumerate(circle(6)):
        w = u*x+v*y
        p = a + pitch*w
        offset = (-1)**i * z * (reach-sleeve)
        disc.extend([rod(p-reach*z, p+reach*z, sleeve), rod(p+offset, p+reach*z*(-1)**i, head, 6),
                     rod(p-offset, p-reach*z*(-1)**i, head, 6), rod(a+offset, p+offset, sleeve)])
    part("flexible-coupling", change, "Six-bolt flexible coupling", "Acoplamiento elástico de seis bulones",
         "72GG-4684-BA, pp. 125, 129. Six bolts. Disc and flanges estimated against the gearbox seal.",
         disc, [(127, 6), (127, 7)])
    u, v = M.FIRST, M.SECOND
    radius = M.SHAFT_R
    w, start, end, h = M.WELD
    part("front-shaft", change, "Front propeller shaft", "Primer tramo del cardán",
         "83BR-4602-A. 2.6° from the gearbox axis within manual p. 183 limits. Split and diameter estimated.",
         [turned(b, u, [*M.JOURNAL, (np.linalg.norm(a-b)-start, radius),
                        (np.linalg.norm(a-b)-w, radius-h), (np.linalg.norm(a-b), radius-h)], 32)], [(125, 3)])
    span = np.linalg.norm(b-c)
    ends = [(w, radius-h), (start, radius+h), (end, radius)]
    part("rear-shaft", change, "Rear propeller shaft", "Segundo tramo del cardán",
         "Between the inferred middle joint and the measured pinion yoke. Tube size estimated from p. 125.",
         [turned(c, v, ends+[(span-s, r) for s, r in ends[::-1]], 32)], [(125, 3)])
    for key, at, name, es in [("middle", b, "Centre", "central"), ("rear", c, "Rear", "trasera")]:
        x, y, z = basis(v)
        joint = []
        gap, depth, width, tip = M.FORK
        for axis, way in [(x, z if key == "rear" else -z), (y, z)]:
            joint.append(rod(at-M.CROSS_HALF*axis, at+M.CROSS_HALF*axis, M.CROSS_R, 24))
            if key == "rear" and axis is y:
                continue  # the matching pinion fork stays on the axle
            joint.append(rod(at+(depth-width/2)*way, at+(depth+width/2)*way, radius))
            for sign in (-1, 1):
                p = at+axis*gap*sign
                joint += [rod(p-axis*width/2, p+axis*width/2, tip, 24),
                          box(p+way*depth/2, (width, tip*2, depth), basis(way, axis))]
        part(key+"-joint", change, name+" universal joint", "Cruceta "+es,
             "1983 manual gearbox, p. 125 fig. 3. Cross sized to the rear yoke. Fork outline estimated.", joint, [(125, 3)])
    at = M.BEARING
    bracket = [turned(at, u, profile, 40) for profile in (M.RACE, M.SUPPORT)]
    reach, width, gauge, depth = M.FOOT
    for sign in (-1, 1):
        foot = np.array([sign*reach, M.FOOT_Y-gauge/2, at[2]])
        knee = foot-sign*X*width/2-M.KNEE_DROP*Y
        shoulder = at+sign*X*M.BRACKET_START
        bracket.extend([box(foot, (width, gauge, depth)), box(knee+Y*M.KNEE_DROP/2, (gauge, M.KNEE_DROP, depth)), rod(foot-Y*2*gauge, foot, M.BRACKET_BOLT, 6),
                        box((shoulder+knee)/2, (depth, gauge, np.linalg.norm(shoulder-knee)),
                            basis(shoulder-knee, Z))])
    part("centre-bearing", change, "Centre bearing, rubber mount and support", "Rulemán central, goma y soporte",
         "71BG-4812-AA and 74BR-4843-A. Width and mount position estimated from the reference underside and floor.",
         bracket, [(127, 12), (127, 13)])


def headers():
    runs = []
    for port, path, pair in zip(M.PORTS, M.BRANCHES, [0, 1, 1, 0]):
        runs.append(tube(curve([port, *M.A.to_car(path), M.PAIRS[pair]]), M.PRIMARY_R, 22))
    at = M.SPLIT.mean(0)
    x, y, z = axes = basis(M.JOINT_AXIS, M.A.AXES[0])
    w, h, d = M.FLANGE_HALF
    bx, by, reach, r = M.FLANGE_BOLTS
    for p, q in zip(M.PAIRS, M.SPLIT):
        runs.append(rod(p, q, M.SECONDARY_R, 24))
    runs.append(box(at-d*z/2, (2*w, 2*h, d), axes))
    part("headers", "exhaust-headers", "Four into two tubular manifold", "Múltiple tubular cuatro a dos",
         "81BR-9428-A, p. 247 and reference engine. Port centres from the head. Pairing, tube sizes and bends inferred.",
         runs, [(247, 48)])
    pieces = [box(at+d*z/2, (2*w, 2*h, d), axes)]
    for p in (at-bx*x+by*y, at+bx*x+by*y, at-by*y):
        pieces.append(rod(p-z*reach, p+z*reach, r, 6))
    for q in M.SPLIT:
        pieces.append(tube(curve([q, q+z*d*3, M.Y_END]), M.SECONDARY_R, 24))
    pieces.append(rod(M.Y_END-z*d, M.Y_END+z*d, M.PIPE_R, 24))
    part("collector", "exhaust-headers", "Twin downpipe and collector", "Bajada doble y colector",
         "78BR-9A479-A. Twin flange and Y from pp. 247 and 172. Join position adapted to the available space.",
         pieces, [(247, 49), (172, 1)])


def can(front, rear, half):
    long = np.linalg.norm(front-rear)
    width, height = half
    ends = [(s, width+r) for s, r in M.RIM]
    return turned(front, rear-front, ends+[(long-s, r) for s, r in ends[::-1]], 48, height/width)


def clamp(at, way):
    x, y, z = axes = basis(way)
    h, outer = M.SLEEVE
    r, wire, drop, nut = M.U_BOLT
    parts = [rod(at-z*h, at+z*h, outer, 24)]
    loop = [at + r*(x*np.cos(t)+y*np.sin(t)) for t in np.linspace(0, np.pi, 21)]
    parts.append(tube([loop[0]-drop*y, *loop, loop[-1]-drop*y], wire, 10))
    parts.append(box(at-y*outer, (2*(r+wire), wire, 2*nut), axes))
    for side in (-1, 1):
        p = at + side*r*x
        parts.append(rod(p-outer*y, p-drop*y, nut, 6))
    return parts


def hanger(place, pipe, rear=False):
    at, hook = np.array(place["rubber"]), np.array(place["hook"])
    diameter, long = M.S.HANGER_RUBBER
    width, gauge, reach = M.HANGER_BASE
    up = (place["floor"]-at[1]-gauge/2)*Y
    axis = Z if rear else X
    foot = at+up+axis*reach/2
    r, long_bolt = M.HANGER_BOLT
    pieces = [rod(at-long/2*axis, at+long/2*axis, diameter/2, 28), tube(curve([pipe, hook, at]), M.HOOK_R),
              box(foot, (reach, gauge, width), basis(np.cross(axis, Y), axis)), rod(at, at+up, M.HOOK_R)]
    for offset in M.HANGER_FIXINGS[rear]:
        point = at+up+offset*axis
        pieces += [rod(point, point+Y*long_bolt, r), rod(point-Y*2*gauge, point, r*1.6, 6)]
    return pieces


def gearbox_hanger(at):
    h, thick, width, gauge = M.GEARBOX_CLAMP
    way = unit(M.S.ELBOW_CLAMP["way"])
    r = M.PIPE_R+thick
    pieces = [rod(at-h*way, at+h*way, r, 32)]
    path = [at, *M.S.ELBOW_BRACKET[2:], M.GEARBOX_RIB]
    for a, b in zip(path, path[1:]):
        direction = np.subtract(b, a)
        pieces.append(box(np.add(a, b)/2, (width, gauge, np.linalg.norm(direction)), basis(direction, Z)))
    return pieces


def silencers():
    s = M.S
    front = bends(M.CROSSING, s.FRONT_PIPE_BENDS)
    mid = bends(M.MID_PIPE, M.MID_BENDS)

    def on(path, z):
        return np.array([np.interp(-z, -path[:, 2], v) for v in path.T])

    ring = on(mid, s.MIDDLE_HANGER["rubber"][2])
    first = [tube(front, M.PIPE_R, 24), can(*M.FRONT_CAN), tube(mid, M.PIPE_R, 24),
             *clamp(on(front, M.FRONT_CAN[0][2]+M.SLEEVE[0]*2), unit(front[-2]-front[-1])),
             *clamp(on(mid, M.FRONT_CAN[1][2]-M.SLEEVE[0]*2), unit(mid[0]-mid[1])),
             *hanger(s.MIDDLE_HANGER, ring), *gearbox_hanger(on(front, s.ELBOW_CLAMP["at"][2]))]
    part("front-silencer", "front-silencer", "Long front silencer, pipes and hanger", "Silenciador delantero largo, caños y soporte",
         "78BR-5K214-A. Estimated from p. 172, the reference underside and tunnel. Follows the existing crossing and hanger.",
         first, [(172, 1), (172, 8), (172, 10), (172, 11), (172, 15), (172, 18)])
    tail = curve(M.TIP)
    way = unit(tail[-1]-tail[-2])
    r = M.TIP_R
    end = turned(tail[-2], way, [(0, r), (length(tail[-2:]), r), (length(tail[-2:]), r-M.WALL), (0, r-M.WALL)], 32, closed=True)
    rear = [tube(bends(M.REAR_RUN, M.REAR_BENDS), M.PIPE_R, 24), can(*M.REAR_CAN),
            tube(tail[:-1], r, 32), end, *hanger(s.REAR_HANGER, M.REAR_CAN[1], True)]
    part("rear-silencer", "tail-pipe", "SP rear silencer and plain tailpipe", "Silenciador trasero SP y caño de salida",
         "78BR-5K244-C, estimated oval from p. 172. Arch over the axle follows the car. Outlet height inferred below skirt.",
         rear, [(172, 12), (172, 18), (172, 21)])


def condenser():
    a = M.FAN
    frame = [turned(a, Z, M.RING, 72, closed=True)]
    width, height, thick = M.MOUNT
    for sign in (-1, 1):
        centre = np.array([sign*M.STRIP_X, a[1], M.cond["z"][1]+thick/2])
        frame.append(box(centre, M.MOUNT))
        for end in (-1, 1):
            corner = centre + Y*end*(height/2-width/2)
            rim = a+unit((corner-a)*[1, 1, 0])*M.FAN_R
            frame.extend([rod(corner, rim, M.ARM_R), rod(corner, corner+Z*width/2, M.SCREW_R, 6)])
    for angle in np.radians(M.STAYS):
        direction = X*np.cos(angle)+Y*np.sin(angle)
        frame.append(rod(a+Z*M.MOTOR[2][0], a+direction*M.FAN_R+Z*M.RING[3][0], M.STAY_R))
    part("fan-shroud", "condenser-fan", "Fan ring and mounting arms", "Aro y soportes del electroventilador",
         "80BR-19R924-A. Ring scaled from p. 229 against the measured condenser. Stand-off and screw positions inferred.",
         frame, [(229, 19)], "drawing")
    rotor = [turned(a, Z, M.MOTOR, 36)]
    for start in np.arange(4)*np.pi/2:
        sections = []
        for radius, chord, sweep, pitch in M.BLADE:
            t, p = start+np.radians(sweep), np.radians(pitch)
            radial = X*np.cos(t)+Y*np.sin(t)
            tangent = np.cross(Z, radial)*np.cos(p)+Z*np.sin(p)
            sections.append(a+radius*M.BLADE_SCALE*radial+circle(16) @ [chord*tangent, np.cross(radial, tangent)])
        rotor.append(skin(np.array(sections)))
    part("condenser-fan", "condenser-fan", "Electric fan and motor", "Electroventilador y motor",
         "80BR-19S924-A and 80BR-19T924-A. Four blades as drawn on p. 229. Pitch, motor depth and profile estimated.",
         rotor, [(229, 20), (229, 21)])


def battery():
    for key, name, es, at, axis, fig, path in M.CABLES:
        r, long = M.CRIMP
        parts = [turned(at, Y, M.CLAMP, closed=True), turned(path[-1], axis, M.LUG, closed=True),
                 rod(path[0], path[0]+long*unit(path[1]-path[0]), r), tube(curve(path), M.A.CABLE_R[key])]
        if key == "negative":
            r, depth, head, high = M.EARTH_FASTENER
            parts.extend([rod(M.EARTH, M.EARTH-axis*depth, r), rod(M.EARTH, M.EARTH+axis*high, head, 6)])
        part("battery-"+key, "battery-cables", name, es,
             "Single lead as on p. 196. Posts and route from this car, concealed bends and factory terminals estimated.",
             parts, [(196, fig)])


def wheel():
    items = []
    for p in M.NUTS:
        items.extend([turned(p, -X, M.WASHER, 20), turned(p, -X, M.HEX, 6)])
    part("wheel-nuts", "wheel-nuts", "Wide wheel nuts, right rear", "Tuercas anchas, rueda trasera derecha",
         "75EB-1012-AB. Profile of the other wide nuts, on the 108 mm stud circle.", items, [(163, 4)], "scan")
    part("centre-cap", "wheel-nuts", "Right rear centre cap", "Tapa central trasera derecha",
         "78BB-1000-AA. Profile estimated as on the other wheels, fitted to the 62 mm centre bore.",
         [turned(M.HUB, -X, M.CENTRE_CAP, 40)], [(163, 16)])


def radio():
    axes = basis(M.DASH_NORMAL, -X)
    x, y, z = axes
    at = M.RADIO
    # The face alone leaves the speaker lead and console plug behind the dash unsupported.
    width, height, _ = M.RADIO_SIZE
    pieces = [box(at, M.RADIO_SIZE, axes), box(at-82*z, (width-4, height-2, 154), axes),
              box(np.array([-20, 810, 664]), (34, 18, 13))]
    for sign in (-1, 1):
        pieces.append(turned(at+sign*M.KNOB_OFFSET*x, z, M.KNOB, 24))
    for u, v, w, *size in M.DIAL:
        pieces.append(box(at+np.array([u, v, w])@axes, size, axes))
    count, pitch, height, size = M.BUTTONS
    for i in range(count):
        pieces.append(box(at+x*pitch*(i-(count-1)/2)+z*height, size, axes))
    part("cassette", "radio", "Cassette radio", "Radio pasacasete",
         "82BR-18805-A, p. 209 fig. 1a, scaled to the measured opening. Case depth estimated to reach the console plug.",
         pieces, [(209, "1a"), (209, 6)], "drawing")
    w, h, depth = M.GRILLE
    count, rib, edge = M.SLATS
    for side, en, es in [(1, "left", "izquierda"), (-1, "right", "derecha")]:
        centre = np.array([side*(M.I.DOOR_TRIM_X-depth/2), np.mean(M.I.SPEAKER[2:]), np.mean(M.I.SPEAKER[:2])])
        # The plugs lie at different depths behind the two door cards.
        axis = side*X
        seat = centre+axis*depth/2
        grille = [box(centre, (depth, rib, w)),
                  turned(seat, axis, [(-1, 50), (4, 50), (26, 34), (28, 27), (46, 27)], 32, across=Z)]
        for sign in (-1, 1):
            grille.extend([box(centre+Y*sign*(h-edge)/2, (depth, edge, w)),
                           box(centre+Z*sign*(w-edge)/2, (depth, h, edge))])
        for offset in np.linspace(-w/2+edge, w/2-edge, count+2)[1:-1]:
            grille.append(box(centre+offset*Z, (depth, h-edge, rib)))
        part("grille-"+en, "radio", "Door speaker grille, "+en, "Rejilla de parlante, puerta "+es,
             "P. 210 fig. 36. Grille scaled to the measured frame. Speaker depth estimated to meet the door wiring.", grille, [(210, 36)])
    foot = M.AERIAL
    r, d, drop = M.DRUM
    hub = foot-Y*drop+Z*r
    radius, tall = M.MOTOR_SIZE
    drive = [turned(foot, Y, M.FOOT_PROFILE), turned(foot, -Y, M.MAST),
             rod(hub-X*d, hub+X*d, r, 36), rod(hub+Y*radius, hub+Y*(radius+tall), radius)]
    part("aerial", "radio", "Retracted electric aerial", "Antena eléctrica retraída",
         "82BR-18828-A, pp. 214–215 and owner's manual p. 61. Measured wing foot. Hidden motor and spool estimated.",
         drive, [(214, 1)])


def build():
    filter_and_hose()
    fuel_lines()
    heater()
    breather()
    brake()
    driveshaft()
    headers()
    silencers()
    condenser()
    battery()
    wheel()
    radio()
    data = scene.export(file_type="glb", include_normals=True)
    check(data, parts)
    (HERE / "ford.glb").write_bytes(data)
    (HERE / "ford.json").write_text(json.dumps(dict(parts=parts), ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    build()
