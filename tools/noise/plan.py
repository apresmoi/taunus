"""Suggest a fixed mic and an order for the other one. Run python plan.py from here.

PLAN.md has the order that did best in simulate_runs.py among several like it.
"""
import json
import sys

import numpy as np

from car import surfaces
from places import MODELS, RESULTS

# Where a magnet holds on the bodywork, or a mic can lie on the ground and be reached from the front. In cm, in the
# car's frame. The mic lies flat, so its opening is about 1.5 cm above the steel.
PLACES = {
    'driver ledge middle': [60, 83, 118], 'driver ledge front': [63, 80, 160],  # the first where a mic was on 24 December
    'battery ledge middle': [-59, 83, 117], 'battery ledge front': [-63, 80, 160],  # and so here
    'crossbar battery': [-48, 77.5, 180], 'crossbar middle': [-10, 77.5, 182], 'crossbar driver': [48, 77.5, 180],
    'cowl battery': [-40, 92.5, 84], 'cowl middle': [0, 94, 87], 'cowl driver': [40, 92.5, 84],
    'alternator low': [-39, 3, 175], 'pump low': [39, 3, 175], 'sump low': [0, 3, 155],
}
SUSPECTS = ('exhaust-headers', 'exhaust-front-flange', 'spark-plug-2', 'lash-adjuster-intake-1',
            'lash-adjuster-exhaust-3', 'fuel-pump', 'starter-solenoid', 'battery', 'brake-servo',
            'headlamp-relay', 'air-filter-housing', 'carburettor-body', 'alternator-pulley',
            'ac-clutch-pulley', 'steering-pump-pulley', 'idler-pulley', 'water-pump-pulley',
            'timing-belt', 'oil-pan', 'gearbox-case')


def targets():
    sys.path.insert(0, str(MODELS))
    import frame
    old = json.loads((RESULTS / 'noise/noise.json').read_text())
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
    # The crossbar is in front of the radiator, which keeps the fan and the belts away from it.
    names = [name for name, d in zip(PLACES, clearance) if d >= .20 or 'crossbar' in name]
    places = np.array([PLACES[name] for name in names]) / 100
    rng = np.random.default_rng(27)
    # Simulate changes of source and mic position and missed pairs. Linearise
    # the range difference about each source. Minimise expected squared 3D error.
    sources = np.tile(points, (12, 1)) + rng.normal(0, .04, (12 * len(points), 3))
    diff = sources[None] - places[:, None] + rng.normal(0, .015, (len(names), len(sources), 3))
    distance = np.linalg.norm(diff, axis=2)
    unit = diff / distance[:, :, None]
    heard = rng.random(distance.shape) > np.where(places[:, 1:2] < .2, .35, .13)
    best = None
    for f, name in enumerate(names):
        if 'ledge' not in name and 'cowl' not in name:
            continue
        gradient = (unit - unit[f]) / (.04 + .035 * (distance + distance[f]))[:, :, None]
        gain = gradient[:, :, :, None] * gradient[:, :, None, :] * heard[:, :, None, None]
        info = np.eye(3) / .26 ** 2
        picked, scores = [], []
        for _ in range(12):
            candidates = [j for j in range(len(names)) if min(np.linalg.norm(places[[f, *picked]] - places[j], axis=1)) > .25]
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
