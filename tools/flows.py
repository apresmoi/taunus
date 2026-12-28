"""Publish centre lines after models.py, in car metres. Run with no arguments for all bodies."""
import ast
import json
import re
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import fitted

ROOT = fitted.ROOT
PUBLIC = ROOT / 'web/public/cars'
MODELS = ROOT / 'cars' / fitted.MEASURED / 'models'
accessories, systems, wiring = [
    runpy.run_path(str(MODELS / name / 'measurements.py')) for name in ('accessories', 'systems', 'wiring')]
engine = json.loads((MODELS / 'engine/dimensions.json').read_text())
exhausts = json.loads((ROOT / 'cars/fitted/engine/exhausts.json').read_text())
car_frame = accessories['to_car']
# Use the pipe bender without loading the solid modelling libraries.
shapes = MODELS / 'systems/shapes.py'
tree = ast.parse(shapes.read_text())
tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in ('unit', 'thin', 'bends', 'frame')]
geometry = {'np': np}
exec(compile(tree, str(shapes), 'exec'), geometry)
bends = geometry['bends']
unit = geometry['unit']


def factory():
    """Read just the public routes. The rest of ford/measurements also loads private alignment data."""
    source = MODELS / 'ford/measurements.py'
    definitions = ast.parse(source.read_text())
    names = set('X Y Z PUMP_IN FILTER ALONG INLET SHORT_PIPE C CARB_IN CARB_OUT DELIVERY SUPPLY RETURN HEATER '
                'positive STUD EARTH CABLES F PORTS'.split())
    definitions.body = [node for node in definitions.body if isinstance(node, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id in names
                                for target in ast.walk(node.targets[0]))]
    context = dict(np=np, A=SimpleNamespace(**accessories), S=SimpleNamespace(**systems),
                   car=lambda point: car_frame(point)[0])
    exec(compile(definitions, str(source), 'exec'), context)
    return context


ford = factory()


def port(kind, index):
    """Valve seat to the manifold face, from engine/top_end._port and engine/kinematics."""
    head = {key: value['value'] for key, value in engine['head'].items() if 'value' in value}
    valves = {key: value['value'] for key, value in engine['valves'].items() if 'value' in value}
    side = 1 if kind == 'intake' else -1
    centre = (1.5-index)*engine['cylinders']['spacing']['value']
    tilt = np.radians(valves['tilt'])
    seat = head['seat_height'] + valves[kind+'_seat_width']*np.sin(np.radians(valves['seat_angle']))
    points = [(side*(valves['foot']+height*np.sin(tilt)), height*np.cos(tilt), centre-side*valves['half_spacing'])
              for height in (seat, head[kind+'_turn'])]
    if side < 0:
        points.append(np.add(head['exhaust_bend'], [0, 0, centre]))
    elif index == 0:
        x, z, _ = head['intake_port_1_bend']
        points.append((x, head['port_height'], z))
    return car_frame(np.add(points, [0, accessories['HEAD_FACE'], 0]))


def tank_rings():
    """Sample the same pressed corners and rising floor as systems/fuel.py."""
    source = MODELS / 'systems/fuel.py'
    definitions = ast.parse(source.read_text())
    functions = {'rise', 'flange_height', 'outline', 'level'}
    definitions.body = [node for node in definitions.body
                        if isinstance(node, ast.FunctionDef) and node.name in functions]
    scope = dict(np=np, M=SimpleNamespace(**systems), unit=unit)
    exec(compile(definitions, str(source), 'exec'), scope)
    floor = systems['TANK_FLOOR']
    base = np.array([floor[key] for key in ('front', 'passenger', 'rear', 'driver')])
    level = scope['level']
    rings = [level(base, lambda x, z: floor['y'] + scope['rise'](z)),
             level(base - 32, lambda x, z: floor['y'] + 14 + scope['rise'](z)),
             level([24] * 4, scope['flange_height'])]
    for height, *inset in systems['TANK_WALL'][-6::2]:
        rings.append(level(inset, height))
    # Equally many vertices in each corner and straight run. Metres as for the hoses.
    return np.round(np.array(rings)[:, ::3] / 1000, 4).reshape(len(rings), -1).tolist()


def sump_rings():
    """Inside the deep well, up to the step. Same profile as oil_side._pan."""
    pan = {key: item['value'] for key, item in engine['oil_pan'].items()}
    sheet = pan['sheet']
    half = pan['half_width'] - sheet - pan['deep_inset']
    rear = sheet - engine['block']['rear']['value']
    shallow, deep = pan['shallow_y'] + sheet, pan['deep_y'] + sheet
    front, toe = np.array(pan['step_z']) - sheet
    bevel, rise = pan['deep_edge']
    rings = []
    for height, back in [(deep, rear + bevel), (deep + rise, rear), (shallow, rear)]:
        end = np.interp(height, [deep, shallow], [toe, front])
        corners = [(-half, height, back), (half, height, back), (half, height, end), (-half, height, end)]
        rings.append(np.round(car_frame(corners) / 1000, 4).flatten().tolist())
    return rings


def paths(car, version, add):
    # Bore radii and connections inside closed castings are estimates unless specified by the model.
    own = version == 'own'
    single = version == 'l'
    carb = accessories['CARB']
    pump = car_frame(accessories['FUEL_PUMP']['rim'])[0]
    bowl = (195, 731, 1329)
    needle = [(196, 754, 1372), (196, 754, 1347), (196, 746, 1347)] if single else []
    add('petrol', 'tank', 'fuel-tank', 1, [(-530, 280, -1970), (-135, 485, -1545)])
    add('petrol', 'bowl', 'carburettor-body', 1, [(166, 711 if single else 706, 1303), (224, 746, 1354)])
    axes = geometry['frame']((0, .32, .95))
    sender = np.array(systems['SENDER'])
    # The pickup and the return nipple use the tilted sender frame of systems/fuel.py.
    pickup = [(0, -84, -73), (0, -66, -72), (6, -30, -60), (12, 2, -30), (12, 6, 0)]
    add('petrol', 'pickup', 'fuel-sender', 3.9, [*(sender + np.array(pickup) @ axes.T), systems['SUPPLY_HOSE'][0]])
    add('petrol', 'back', 'fuel-sender', 3, [systems['RETURN_HOSE'][-1], sender + axes @ (-20, 8, 2)])
    if own:
        ports = systems['FILTER_PORTS']
        centre = systems['FILTER']['at']
        add('petrol', 'supply', 'fuel-supply-line', 3.9, [*systems['SUPPLY_HOSE'], pump])
        add('petrol', 'delivery', 'fuel-hose-pump-to-filter', 3.9, [pump, *systems['PUMP_HOSE'][::-1], ports['pump'][0], centre])
        add('petrol', 'filter', 'fuel-filter', 14, [centre, ports['carburettor'][0]])
        add('petrol', 'hose', 'fuel-hose', 3.9, [ports['carburettor'][0], *accessories['FUEL_HOSE'], ford['CARB_IN'], bowl])
        add('petrol', 'return', 'fuel-return-line', 3, [centre, ports['tank'][0], *systems['RETURN_HOSE']])
    else:
        add('petrol', 'supply', 'fuel-supply-pipe', 3.9, ford['SUPPLY'])
        add('petrol', 'filter', 'fuel-inlet-filter', 9, [ford['SUPPLY'][-1], ford['SHORT_PIPE'][-1]])
        add('petrol', 'feed', 'fuel-filter-pipe', 3.9, [*ford['SHORT_PIPE'][::-1], pump])
        add('petrol', 'delivery', 'fuel-delivery-hose', 3.9, [pump, *ford['DELIVERY'], *needle, bowl])
        add('petrol', 'return', 'fuel-return-pipe', 3, [bowl, *ford['RETURN'][::-1]])
    # The diaphragm is clamped between the two flanges in accessories/air_fuel.py.
    rim = np.array(accessories['FUEL_PUMP']['rim'])
    height = accessories['FUEL_PUMP']['plate'][0]
    add('petrol', 'diaphragm', 'fuel-pump', 29, car_frame([rim+[0, height-3, 0], rim+[0, height, 0]]))
    # Estimated check discs inside the cup, either side of the plunger.
    for index, offset in enumerate((-13, 13)):
        disc = rim + [0, height - 13, offset]
        add('petrol', 'check', 'fuel-pump', 7, car_frame([disc, disc + [0, 2, 0]]), index, True)
    add('petrol', 'plunger', 'fuel-pump', 3, car_frame([rim+[0, height, 0], rim+[0, 56, 0]]))
    add('petrol', 'spring', 'fuel-pump', 1, car_frame([rim+[0, height+1, 0], rim+[0, 51, 0]]))
    add('petrol', 'float', 'carburettor-body', 8, [(174, 727, 1333), (216, 727, 1333)])
    add('petrol', 'needle', 'carburettor-body', 2, [(196, 735, 1347), (196, 749, 1347)])
    # The single barrel and the oil bath elbow are from fitted/engine/intake.py.
    plenum = (195, 630, 1268)
    throat = (195, 805, 1268)
    if car in fitted.EARLY:
        start = np.array([351, 731, 1520])
        end = start + unit(np.array([-96, 51, -54])) * 144
        duct = [start, end, (207, 811, 1417), (198, 824, 1373), (195, 821, 1344), (195, 821, 1326)]
        housing = 'air-filter-hose-bath'
    else:
        lid = accessories['FILTER']
        up = unit(np.array(lid['axis']))
        right = unit(np.array([1, 0, 0]) - up[0] * up)
        axes = np.stack([right, np.cross(up, right), up])
        if own or version in ('sp', 'sp5', 'ghia-s'):
            inlet = accessories['INLET']
            angle = np.radians(inlet['turn'])
            slope, fall, height = inlet['plane']
            local = []
            for distance, _ in reversed(inlet['front']):
                x, y = inlet['start'] + distance * np.array([np.cos(angle), np.sin(angle)])
                local.append((x, y, slope*x + fall*y + height + inlet['seam']))
            housing = 'air-filter-housing'
        else:
            local = [(-x, y, -34) for x, y in [(371, -40), (354, -35), (297, -22), (184, -4), (150, 0)]]
            housing = 'air-filter-housing-cross-' + ('single' if single else 'twin')
        duct = list(np.array(local) @ axes + lid['at'])
    add('mixture', 'snorkel', housing, 32 if car in fitted.EARLY else 13, [*duct, throat])
    for i, (x, z) in enumerate([(195, 1268)] if single else carb['barrels'][::-1]):
        add('mixture', 'barrel', 'carburettor-body', carb['bore']/2, [throat, (x, carb['horn'], z), (x, 672, z), plenum], i)
        for name, height in [('idle', 694 if single else 684), ('main', 742), ('squirt', 760)]:
            add('petrol', name, 'carburettor-body', 1, [bowl, (x, 719, 1290 if single else 1307), (x, height, z+17), (x, height, z)], i)
    for i, piece in enumerate(exhausts['intake'].values()):
        add('mixture', 'runner', 'intake-manifold', piece['diameter']*500, [plenum, *np.array(piece['points'][::-1])*1000, *port('intake', i)[::-1]], i)
    if own:
        for number, path in accessories['HEADERS'].items():
            add('exhaust', 'port', 'exhaust-headers', 19, [*port('exhaust', number-1), ford['PORTS'][number-1], *path, accessories['COLLECTOR'][0]], number-1)
        front = [*accessories['COLLECTOR'][:-1], *bends(systems['FRONT_PIPE'], systems['FRONT_PIPE_BENDS'])]
        middle = bends(systems['MIDDLE_PIPE'], systems['MIDDLE_PIPE_BENDS'])
        rear = bends(systems['REAR_PIPE'], systems['REAR_PIPE_BENDS'])
        tail = systems['TAIL_PIPE']
        for name, part, path in [('front', 'front-pipe', front), ('frontBox', 'front-silencer', [front[-1], middle[0]]),
                                 ('middle', 'middle-pipe', middle), ('arch', 'rear-pipe', rear),
                                 ('rearBox', 'rear-silencer', [rear[-1], tail[0]]), ('tail', 'rear-silencer', tail)]:
            add('exhaust', name, 'exhaust-'+part, 23.5, path)
    else:
        style = exhausts['versions'][car+'/'+version]
        manifold = 'manifold-cast' if style == 'standard' else 'headers-sp'
        parts = dict(front='front-pipe-'+style, frontBox='front-silencer-ford', middle='middle-pipe-ford',
                     arch='rear-pipe-ford', rearBox='rear-silencer-'+style, tail='tail-pipe-'+style)
        for name, piece in exhausts[style]['pieces'].items():
            is_port = name.startswith('port')
            path = np.array(piece['points'])*1000
            if is_port:
                path = [*port('exhaust', int(name[-1])-1), *path]
            add('exhaust', 'port' if is_port else name, 'exhaust-'+parts.get(name, manifold),
                piece['diameter']*500, path, int(name[-1])-1 if is_port else 0)
    electrical(own, add)
    cooling(own, add)
    lubrication(add)


def electrical(own, add):
    centre = car_frame(accessories['DISTRIBUTOR']['top'])[0]
    coil = accessories['COIL']['at']

    add('ignition', 'coil', 'coil-lead', 2, [coil, *accessories['COIL_LEAD'][::-1], centre])
    add('ignition', 'field', 'ignition-coil', 27, [coil, coil + np.array(accessories['COIL']['axis'])*accessories['COIL']['long']])
    # Measured cap frame and breaker wire from fitted/engine/ignition.py.
    distributor = accessories['DISTRIBUTOR']
    up = unit(np.array(distributor['axis']))
    right = unit(np.array([1, 0, 0]) - up[0]*up)
    frame = np.stack([right, np.cross(up, right), up])

    def in_cap(points):
        return car_frame(np.array(points) @ frame + distributor['top'])

    # Rotor strip and brass inserts in fitted/engine/ignition.py.
    angle = np.radians(-35.31)
    tip = [(radius * np.cos(angle), radius * np.sin(angle), -22) for radius in (0, 22.3)]
    add('ignition', 'rotor', 'distributor-cap', 1.4, in_cap(tip))
    terminals = in_cap([(45, -12, -57), (29, -29, -81)])
    wire = accessories['MODULE_CABLE']
    if own:
        add('ignition', 'module', 'ignition-module-cable', 1.5, wire)
    else:
        add('ignition', 'contact', 'breaker-moving-point', 1.9, in_cap([(11, 12, -55), (13, 12, -55)]))
        add('ignition', 'condenser', 'breaker-condenser', 6.5, in_cap([(-20, -12, -53), (-20, 11, -53)]))
        add('ignition', 'points', 'breaker-coil-wire', 1, [(282, 832, 953), (284, 824, 963), (295, 828, 967), *wire[:-2], *terminals])
    for number, lead in accessories['LEADS'].items():
        foot = car_frame([*accessories['PLUG_FOOT'], accessories['PLUG_Z'][number-1]])[0]
        boot = car_frame(accessories['CAP_BOOTS'][number][0])[0]
        add('ignition', 'lead', f'spark-plug-lead-{number}', 2, [boot, *lead[::-1], foot], number-1)
        # From the centre electrode to the inside of the bent strap in top_end.spark_plug.
        plug = engine['spark_plug']
        angle = np.radians(accessories['PLUG_ANGLE'])
        start = plug['centre_profile']['value'][0][1]
        end = plug['strap_thickness']['value'] - plug['electrode']['value']
        axis = np.array([-np.sin(angle), np.cos(angle), 0])
        base = np.array([*accessories['PLUG_FOOT'], accessories['PLUG_Z'][number - 1]])
        gap = car_frame([base + start * axis, base + end * axis])
        add('ignition', 'spark', f'spark-plug-{number}', .35, gap, number - 1)
    for sign, *_, cable in ford['CABLES']:
        earth = sign == 'negative'
        add('current', 'earth' if earth else 'starter', 'battery-earth-cable' if earth else 'battery-starter-cable', 4, cable[::-1] if earth else cable)
    for loom in wiring['LOOMS']:
        name = loom['node'].removeprefix('loom-')
        if name in ('engine-bay-driver', 'engine-bay-passenger', 'bulkhead', 'battery-plus', 'alternator', 'starter', 'lamps-left', 'lamps-right', 'headlamp-relay', 'front', 'coil', 'regulator', 'column'):
            for i, (_, radius, points) in enumerate(loom['runs']):
                if name == 'bulkhead' and i:
                    continue
                add('current', name+'Wire', loom['node'], radius*.65, points[::-1] if name in ('alternator', 'battery-plus', 'engine-bay-passenger', 'bulkhead') else points, i)


def head_passages(add, neck):
    """The passages in top_end.py and the sixteen holes in the gasket."""
    head = {key: item['value'] for key, item in engine['head'].items()}
    block = {key: item['value'] for key, item in engine['block'].items()}
    face = accessories['HEAD_FACE']
    back = head['water_end'] - head['rear']
    front = head['front'] - head['water_end']
    spacing = engine['cylinders']['spacing']['value']
    liner = engine['cylinders']['bore']['value'] / 2 + block['liner_wall']
    offset = (liner + block['jacket_width'] / 2) / np.sqrt(2)
    for index, side in enumerate((-1, 1)):
        across, up = head['water_low']
        x = side * np.mean(across)
        y = face + np.mean(up)
        line = car_frame([(x, y, back), (x, y, front)])
        add('water', 'head', 'cylinder-head', np.ptp(up) / 2, line, index)
        add('water', 'outletNeck', 'cylinder-head', 8, [line[-1], neck], index, True)
        for number in range(8):
            z = spacing * (1.5 - number // 2) + (-offset if number % 2 else offset)
            # Estimated short turn from each gasket hole into the lower passage.
            path = [(side * offset, face - 14, z), (side * offset, face, z), (x, y, z)]
            add('water', 'deck', 'cylinder-head', block['water_hole'] / 2,
                car_frame(path), index * 8 + number, True)
    across, up = head['water_high']
    x = np.mean(across)
    y = face + np.mean(up)
    high = car_frame([(x, y, back), (x, y, front)])
    add('water', 'head', 'cylinder-head', np.ptp(up) / 2, high, 2)
    for index, z in enumerate((back, front)):
        add('water', 'riser', 'cylinder-head', 5, car_frame([(x, face + 12, z), (x, y, z)]), index, True)


def cooling(own, add):
    upper = systems['UPPER_HOSE']
    lower = bends(systems['LOWER_HOSE'], systems['LOWER_HOSE_BENDS'])[::-1]
    neck = systems['THERMOSTAT_NECK']
    radiator = systems['RADIATOR']
    tubes = systems['RADIATOR_TUBES']
    bottom, top = radiator['core']
    z = np.mean(tubes['z'])
    add('water', 'valve', 'thermostat-housing', 15, [neck[0], np.add(neck[0], [0, 0, 2])])
    add('water', 'upper', 'radiator-hose-upper', 16, [*neck[:-1], *upper, (upper[-1][0], top+15, z)])
    add('water', 'lower', 'radiator-hose-lower', 16, [(lower[0][0], bottom-15, z), *lower])
    for i, y in enumerate([top+15, bottom-15]):
        add('water', 'header', 'radiator', 14, [((-1 if i else 1)*x, y, z) for x in (-250, 250)], i)
    # The 2 by 32 mm flat tubes of systems/cooling.py have an estimated 0.3 mm wall.
    x = tubes['one_at'] - 24*tubes['pitch']
    add('water', 'core', 'radiator', .7, [(x, top+15, z), (x, bottom-15, z)])
    # The block cavity is generated around the liners in the viewer. The paths
    # here supply its inlet and the estimated passages up into the head.
    for side in (-1, 1):
        jacket = car_frame([(side*57, y, z) for y, z in [(121, 192), (155, 176)]])
        add('water', 'jacket', 'cylinder-block', 11, [lower[-1], *jacket], int(side > 0), True)
    head_passages(add, neck[0])
    for name, key in [('choke-hose-feed', 'HOSE_CHOKE'), ('choke-hose-return', 'HOSE_CHOKE_BACK')]:
        inlet, outlet = accessories['CARB']['choke_necks']
        path = [*systems['HEATER_BRANCH'][:-1], *systems[key], *inlet[-2::-1], *outlet] if key == 'HOSE_CHOKE' else systems[key]
        add('water', 'heater', name, 7, path)
    core = systems['HEATER_CORE']
    x, z = core['way']
    shift = unit((x, 0, z))*core['long']/2
    top_stub, bottom_stub = systems['CORE_STUBS']
    add('water', 'heater', 'heater-core', 8, [bottom_stub, bottom_stub-shift, top_stub-shift, top_stub])
    if own:
        add('water', 'heater', 'heater-hose-bypass', 6, systems['HOSE_BYPASS'][::-1])
    add('water', 'heater', 'heater-hose-feed-front', 8, [neck[1], systems['HOSE_FEED_FRONT'][-1]])
    add('water', 'heater', 'heater-hose-return-front', 8, [systems['HOSE_RETURN_FRONT'][-1], lower[-1]], estimated=True)
    for direction, _, _, path in ford['HEATER']:
        feed = direction == 'feed'
        if own:
            path = [*systems['HOSE_FEED_U'], *systems['HOSE_FEED_JOINT']] if feed else [*systems['HOSE_RETURN_U'], *systems['HOSE_RETURN_A']]
        pipe = systems['HEATER_PIPE_LOWER' if feed else 'HEATER_PIPE_UPPER']
        full = [*path, *pipe, *systems['HOSE_'+direction.upper()+'_FRONT']]
        part = direction if own else ('inlet' if feed else 'outlet')
        add('water', 'heater', 'heater-hose-'+part, 8, full[::-1] if feed else full)


def lubrication(add):
    # Ford four-cylinder lubrication, repair manual section 3-2, https://studylib.net/doc/27149998/1986---1998-omc-manual
    # Estimated drillings between the model's pump, filter, five mains and rear head pressure sender.
    pickup = engine['oil_pump']['pickup_path']['value'][::-1]
    spacing = engine['cylinders']['spacing']['value']
    rear = -2*spacing
    cam = accessories['HEAD_FACE'] + engine['camshaft']['height']['value']
    outlet = accessories['OIL_FILTER']['at']
    add('oil', 'pickup', 'oil-pickup', 8, car_frame(pickup))
    add('oil', 'pump', 'oil-pump-body', 6, car_frame([pickup[-1], (91, 0, 86), (90, 84, 86), outlet]), estimated=True)
    add('oil', 'filter', 'oil-filter', 34, car_frame([outlet, np.array(outlet)+[120, 8, 0]]))
    add('oil', 'gallery', 'cylinder-block', 5, car_frame([outlet, (68, 75, -96), (68, 75, -rear)]), estimated=True)
    add('oil', 'cam', 'cylinder-head', 4, car_frame([(68, 75, -96), (68, 75, rear), (68, 286, rear), (0, cam, rear), (0, cam, -rear)]), estimated=True)
    for i in range(5):
        z = rear + i*spacing
        add('oil', 'bearing', 'crankshaft', 3, car_frame([(68, 75, z), (0, 0, z)]), i, True)
    for i in range(4):
        z = (1.5-i)*spacing
        throw = engine['cylinders']['stroke']['value']/2 * (1 if i in (0, 3) else -1)
        main = z + (spacing/2 if i < 2 else -spacing/2)
        add('oil', 'crankpin', 'crankshaft', 3, car_frame([(0, 0, main), (0, throw, z)]), i, True)
        add('oil', 'drain', 'cylinder-head', 2, car_frame([(0, cam, z), (-62, 270, z), (-69, 30, z), (-55, -90, z)]), i, True)
    add('oil', 'sump', 'oil-pan', 1, car_frame([(-72, -177, -180), (72, -108, -25)]))


def publish(car, folder=None):
    folder = folder or PUBLIC / car / 'models'
    def read(path):
        return json.loads((path / 'models.json').read_text())
    data = read(folder)
    parts = data['parts']
    if 'base' in data:
        base = data['base']
        parts += [part for part in read(PUBLIC / base['car'] / 'models')['parts']
                  if re.search('|'.join(base['fits']), part['group']+'/'+part['node'])]
    if 'sold' in data:
        parts += read(folder / 'sold')['parts']
    private = folder.parent / 'private/models'
    if (private / 'models.json').exists():
        parts += read(private)['parts']
    names = {part['node']: part['group']+'/'+part['node'] for part in parts if not part.get('standIn')}
    lines = {}
    versions = list(fitted.VERSIONS[car])
    if car == fitted.MEASURED and (private / 'models.json').exists():
        versions.append('own')
    for version in versions:
        def add(kind, name, part, radius, points, index=0, estimated=False):
            if version == 'l' and part == 'carburettor-body':
                part += '-galileo'
            elif part == 'carburettor-body' and version in ('gxl', 'gt', 'ghia'):
                part = 'carburettor-venturi-primary'
            if part.startswith('choke-hose') and version != 'own' and version not in fitted.having('systems/'+part, car):
                return
            if part not in names:
                raise ValueError(f'{car}/{version} has no published {part}')
            if name in ('header', 'core'):
                angle = np.radians(systems['LEAN'])
                y, z = systems['LEAN_AT']
                rotation = [[1, 0, 0], [0, np.cos(angle), -np.sin(angle)], [0, np.sin(angle), np.cos(angle)]]
                points = (np.array(points)-[0, y, z]) @ rotation + [0, y, z]
            path = np.round(np.asarray(points)/1000, 4)
            path = path[np.r_[True, np.linalg.norm(np.diff(path, axis=0), axis=1) > .0001]].flatten().tolist()
            key = kind, name, part, index, tuple(path)
            if key not in lines:
                lines[key] = dict(id=len(lines), kind=kind, name=name, part=names[part],
                                  radius=round(float(radius)/1000, 4), path=path, versions=[])
                if name == 'core':
                    lines[key]['repeat'] = [48, systems['RADIATOR_TUBES']['pitch']/1000]
                if index:
                    lines[key]['index'] = index
                if estimated:
                    lines[key]['estimated'] = True
            lines[key]['versions'].append(version)
        paths(car, version, add)
    for line in lines.values():
        if line['versions'] == versions:
            del line['versions']
    systems_by_kind = {}
    for line in lines.values():
        systems_by_kind.setdefault(line.pop('kind'), []).append(line)
    for line in systems_by_kind['petrol']:
        if line['name'] == 'tank':
            line['rings'] = tank_rings()
    for line in systems_by_kind['oil']:
        if line['name'] == 'sump':
            line['rings'] = sump_rings()
    output = json.dumps(systems_by_kind, separators=(',', ':'))
    print(car, len(lines), len(output))
    assert len(output) < 80000
    (folder / 'flows.json').write_text(output)


if __name__ == '__main__':
    for body in sys.argv[1:] or fitted.VERSIONS:
        publish(body)
