"""Locate sounds across engine runs. Usage: python runs.py "$noise/runs-next.json" (see README.md)."""
import json
import sys
from pathlib import Path

import numpy as np

from car import Car
from sound import recording
from events import analyse
from pair import engine, read_pair


def process(row, base, template):
    for key in ('fixed', 'moving'):
        p = np.asarray(row[key]['position'], float)
        if p.shape != (3,) or not np.isfinite(p).all() or abs(p).max() > 4:
            raise ValueError('Mic positions must be three car coordinates in metres')
    if not 310 <= row.get('speed', 346) <= 380:
        raise ValueError('Check speed of sound in metres per second')
    mics, clock, limits = read_pair(row, base)
    span = row.get('running') or engine(mics, limits)
    if not limits[0] <= span[0] < span[1] <= limits[1] or span[1]-span[0] < 6:
        raise ValueError('Check running span against recording limits')
    result, pattern, events = analyse(mics, row, limits, span, template)
    result.update(start=round(span[0], 3), stop=round(span[1], 3))
    return dict(id=row['id'], notes=row.get('notes', ''), belt_off=row.get('belt_off'),
                speed=row.get('speed', 346), fixed=row['fixed']['position'], moving=row['moving']['position'],
                clock=clock, engine=result, events=events), pattern if template is None else template


def difference(a, b):
    if a['kind'] != b['kind']:
        return np.inf
    if a['kind'] == 'tone':
        return min(abs(a['frequencyHz']-b['frequencyHz'])/20, abs(a['order']/b['order']-1)/.025)
    if a['kind'] == 'fast':
        return 0
    x, y = [np.array(r['signature']) for r in (a, b)]
    colour = np.linalg.norm((x-x.mean()) - (y-y.mean()))
    if a['kind'] == 'idle':
        gap = abs((a['angle']-b['angle']+360)%720-360)
        return np.hypot(gap/43, colour/17)
    return np.hypot((a['relativeTime']-b['relativeTime'])/.22, colour/20)


def match(results):
    """At most one observation per run per sound. Preserve unmatched sounds for inspection."""
    groups = []
    for r in results:
        for e in r['events']:
            candidates = [(difference(g[0], e), i) for i, g in enumerate(groups) if g[-1]['run'] != r['id']]
            distance, i = min(candidates, default=(np.inf, None))
            if distance > 1:
                groups.append([])
                i = -1
            groups[i].append(dict(e, run=r['id']))
    return sorted(groups, key=len, reverse=True)


def label(group, used):
    e = group[0]
    kind = e['kind']
    if kind == 'tone':
        return f"tone-{e['frequencyHz']}Hz-{len(used)+1}"
    if kind == 'idle':
        angle = e['angle']
        for name, expected, bands in [('hiss-tick', 25, (2, 3)), ('steady-knock', 365, (0, 1)),
                                       ('left-tick', 495, (1, 2))]:
            if abs((angle-expected+360)%720-360) < 55 and np.argmax(e['signature']) in bands and name not in used:
                return name
    else:
        name = dict(start='starter-clunk', stop='stop-clicks', fast='throttle-roar')[kind]
        if name not in used:
            return name
    return f'{kind}-{len(used)+1}'


def belts(results, noises):
    out = []
    for r in results:
        if not r['belt_off']:
            continue
        controls = [c for c in results if not c['belt_off'] and c['moving'] == r['moving']
                    and c['fixed'] == r['fixed'] and abs(c['engine']['idleRpm']/r['engine']['idleRpm']-1)<.09]
        row = dict(run=r['id'], removed=r['belt_off'], controls=[c['id'] for c in controls], disappeared=[], quieter=[])
        if not controls:
            row['warning'] = 'No control with the same microphones and similar idle speed'
        for noise in noises:
            events = {e['run']: e for e in noise['events'] if e['kind'] in ('idle', 'tone')}
            before = [events[c['id']]['db'] for c in controls if c['id'] in events]
            if not before:
                continue
            if r['id'] not in events:
                row['disappeared'].append(noise['id'])
            else:
                loss = np.median(before, axis=0) - events[r['id']]['db']
                if min(loss) > 5:
                    row['quieter'].append(dict(id=noise['id'], dropDb=loss.round(1).tolist()))
        out.append(row)
    return out


def balance(results, first_cylinder=None):
    """Align the four pulse slots across the 0/180 degree boundary."""
    good = [r['engine']['firings'] for r in results if r['engine']['firings']['clear']
            and r['engine']['patternMatch'] > .45 and not r['belt_off']]
    if not good:
        return {'runs': 0, 'finding': 'No clear four-pulse pattern'}
    angle = good[0]['firstAngle']
    levels, gaps, votes = [], [], []
    for f in good:
        shift = round((f['firstAngle'] - angle) / 180)
        levels.append(np.roll(f['relativeDb'], shift))
        gaps.append(np.roll(f['nextDegrees'], shift))
        votes.append((f['quieterSlot']-1+shift) % 4 if f['quieterSlot'] else -1)
    quiet = int(np.argmin(np.median(levels, axis=0)))
    persistent = votes.count(quiet) >= max(2, .7*len(good))
    report = dict(runs=len(good), firstAngle=angle, relativeDb=np.median(levels, axis=0).round(2).tolist(),
                  nextDegrees=np.median(gaps, axis=0).tolist(), quieterSlot=quiet+1 if persistent else None,
                  finding='Repeatedly quieter pulse' if persistent else 'No consistent quieter pulse established')
    if first_cylinder is not None:
        order = [1, 3, 4, 2]
        i = order.index(first_cylinder)
        report['cylinders'] = order[i:] + order[:i]
    return report


def combine(results, car, first_cylinder=None):
    runs = {r['id']: r for r in results}
    noises = []
    for group in match(results):
        name = label(group, {n['id'] for n in noises})
        noises.append(dict(id=name, events=group, **car.locate(group, runs)))
    return dict(runs=[{k:v for k,v in r.items() if k!='events'} for r in results], noises=noises,
                belts=belts(results, noises), balance=balance(results, first_cylinder), firingOrder=[1, 3, 4, 2],
                notes=['Angles start at an acoustic rise. Cylinder numbers are unknown up to cyclic rotation.',
                       'Names are candidate matches. A missing detection does not prove the sound stopped.',
                       'Part shares use surface area within the search box. Omitted shares round to zero.'])


def main(path):
    path = Path(path).resolve()
    config = recording(path)
    folder = path.parent / config['output']
    folder.mkdir(parents=True, exist_ok=True)
    results, rejected, template = [], [], None
    for row in config['runs']:
        if not any(row[k]['file'] for k in ('fixed', 'moving')):
            continue
        print('Run', row['id'], row.get('notes', ''), flush=True)
        if any(r['id'] == row['id'] for r in results):
            raise ValueError('Each run needs a unique id')
        try:
            result, template = process(row, path.parent, template)
            results.append(result)
        except (ValueError, RuntimeError, OSError) as error:
            rejected.append(dict(id=row['id'], reason=str(error)))
            print('Skipped:', error)
    if not results:
        raise SystemExit('No usable recordings')
    report = combine(results, Car(), config.get('first_cylinder'))
    report['rejected'] = rejected
    (folder / 'noise.json').write_text(json.dumps(report, indent=1, allow_nan=False)+'\n')
    for n in report['noises']:
        print(n['id'], n['baselines'], n['position'])


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
