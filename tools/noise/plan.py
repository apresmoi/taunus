"""Choose a fixed mic and a useful order for the other one. Run python plan.py from here."""
import json
import sys

import numpy as np

from car import ROOT, surfaces

# Possible stand positions in cm, measured in the car frame.
PLACES = {
    'battery wing': [-55, 87, 132], 'booster wing': [55, 87, 132],
    'above plugs': [-18, 98, 128], 'above filter': [15, 100, 130],
    'bulkhead': [0, 92, 98], 'radiator': [0, 102, 177],
    'starter side': [-46, 92, 100], 'booster': [38, 93, 102],
    'AC': [-35, 98, 162], 'steering': [38, 96, 163],
    'snout': [49, 92, 145], 'rear plugs': [-16, 93, 106],
    'front cover': [-8, 108, 149], 'overhead': [0, 123, 129],
    'alternator low': [-39, 9, 175], 'pump low': [39, 9, 175],
    'sump': [0, 6, 155], 'starter low': [-29, 6, 130],
    'gearbox side': [31, 7, 95], 'front centre': [0, 41, 213],
    'front AC': [-43, 52, 210], 'front pump': [43, 52, 210],
}
SUSPECTS = ('exhaust-headers', 'exhaust-front-flange', 'spark-plug-2', 'lash-adjuster-intake-1',
            'lash-adjuster-exhaust-3', 'fuel-pump', 'starter-solenoid', 'battery', 'brake-servo',
            'headlamp-relay', 'air-filter-housing', 'carburettor-body', 'alternator-pulley',
            'ac-clutch-pulley', 'steering-pump-pulley', 'idler-pulley', 'water-pump-pulley',
            'timing-belt', 'oil-pan', 'gearbox-case')


def targets():
    sys.path.insert(0, str(ROOT / 'models'))
    import frame
    old = json.loads((ROOT / 'model/noise/noise.json').read_text())
    points = list(frame.scan_to_car([n['position']['centre'] for n in old['noises'] if n['id'] in
                                     ('hiss-tick', 'steady-knock', 'left-tick', 'starter-clunk', 'stop-clicks', 'throttle-roar')]))
    clearance = np.full(len(PLACES), np.inf)
    for part, triangles in surfaces():
        name = part['node']
        a, b = triangles.min((0, 1)), triangles.max((0, 1))
        if name in SUSPECTS:
            points.append((a + b) / 2)
        if part['group'] in ('accessories', 'engine', 'systems') and any(s in name for s in ('belt', 'pulley', 'fan', 'exhaust')):
            p = np.array(list(PLACES.values())) / 100
            clearance = np.minimum(clearance, np.linalg.norm(p - np.clip(p, a, b), axis=1))
    return np.array(points), clearance


def choose():
    points, clearance = targets()
    names = [name for name, d in zip(PLACES, clearance) if d >= .20]
    places = np.array([PLACES[name] for name in names]) / 100
    rng = np.random.default_rng(27)
    # Simulate changes of source and mic position and missed pairs. Linearise
    # the range difference about each source. Minimise expected squared 3D error.
    sources = np.tile(points, (12, 1)) + rng.normal(0, .04, (12 * len(points), 3))
    diff = sources[None] - places[:, None] + rng.normal(0, .015, (len(names), len(sources), 3))
    distance = np.linalg.norm(diff, axis=2)
    unit = diff / distance[:, :, None]
    heard = rng.random(distance.shape) > np.where(places[:, 2:3] > 2, .63, np.where(places[:, 1:2] < .2, .35, .13))
    best = None
    for f, name in enumerate(names):
        if name not in ('battery wing', 'booster wing', 'above plugs', 'above filter', 'bulkhead', 'radiator'):
            continue
        gradient = (unit - unit[f]) / (.04 + .035 * (distance + distance[f]))[:, :, None]
        gain = gradient[:, :, :, None] * gradient[:, :, None, :] * heard[:, :, None, None]
        info = np.eye(3) / .26 ** 2
        picked, scores = [], []
        for _ in range(12):
            candidates = [j for j in range(len(names)) if min(np.linalg.norm(places[[f, *picked]] - places[j], axis=1)) > .23]
            errors = np.linalg.inv(info + gain[candidates]).trace(axis1=2, axis2=3).mean(1)
            j = candidates[np.argmin(errors)]
            picked.append(j)
            scores.append(np.sqrt(errors.min()))
            info = info + gain[j]
        score = np.mean(scores[2:])
        if best is None or score < best[0]:
            best = score, [name] + [names[j] for j in picked], scores
    for key in best[1]:
        print(key, PLACES[key], 'clearance cm', round(100 * clearance[list(PLACES).index(key)]))
    print('local RMS cm', np.round(np.array(best[2]) * 100, 1))
    return best[1]


if __name__ == '__main__':
    choose()
