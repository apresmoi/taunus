"""Make the private Engine / Noises files from run.py and the original website."""
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy import signal

from day import OUT, RATE
from car import surfaces
from listen import channels
from locate import Model
from maps import surface_score
from places import MODELS, PRIVATE
from sound import band
from starts import density
from ticks import score

sys.path.append(str(MODELS))
from frame import car_to_scan, scan_to_car

SITE = PRIVATE / 'noise'
BACKUP = OUT.parent / '20261224-website'
SCAN = PRIVATE / 'scan/engine-bay.glb'

# What the page calls the places of the microphones
MICS = {'fixed': 'Mic on the driver’s ledge', 'battery': 'Mic on the battery ledge', 'cowl': 'Mic below the windscreen',
        'crossbar': 'Mic on the crossbar', 'corner': 'Mic beside the radiator', 'exhaust': 'Mic beside the exhaust',
        'bumper': 'Mic under the front bumper'}

# Noises that were timed against the spark
AFTER = {'hiss-tick': 'hissAfterMs', 'steady-knock': 'knockAfterMs'}

# Mic index, band, attenuation between pulses (dB), time open about each
# pulse (ms), then the run and cut points in phone seconds.
CUTS = {
    'hiss-tick': (1, (6000, 18000), 10, (-8, 30),
                  [('4-278', 298.59, 304.17), ('3-257', 313, 319)]),
    'steady-knock': (1, (1300, 4000), 12, (-7, 17), [('4-92', 99, 111)]),
    'driver-pulse': (0, (900, 2800), 10, (-11, 13), [('3-257', 311.5, 323.5)]),
    'starter-clunk': (1, (300, 14000), 0, None, [
        ('1-48.5', 45.26, 47.7), ('1-56.6', 55.6, 57.55), ('2-90.2', 87.02, 89.63),
        ('3-41', 38.00, 40.1), ('3-230.6', 229.99, 231.57)]),
    'stop-clicks': (0, (2000, 16000), 0, None, [
        ('1-48.5', 53.38, 55.03), ('1-56.6', 79.84, 81.45), ('1-145', 176.85, 178.55),
        ('3-176', 227.39, 229.12), ('4-314', 354.91, 356.6), ('4-372.2', 392.23, 393.98)]),
    'start-clatter': (1, (300, 14000), 0, None, [('3-230.6', 230.15, 235.05), ('4-357.4', 356.85, 363.1)]),
    'fast-ticks': (0, (1500, 16000), 0, None, [
        ('1-82.5', 86.8, 87.9), ('1-82.5', 88.5, 89.9), ('1-82.5', 90.2, 91.6), ('1-82.5', 97.6, 99.2),
        ('1-82.5', 101.2, 102.5), ('1-82.5', 109.6, 110.7), ('1-82.5', 116.0, 117.3)]),
}


def read(path):
    return json.loads(path.read_text())


def original():
    """Snapshot only the old catalog and the assets named by its entries."""
    if not BACKUP.exists():
        catalog = read(SITE / 'noise.json')
        if any(e.get('recorded') for e in catalog['noises']):
            raise ValueError('Restore the original website backup before rebuilding')
        with TemporaryDirectory(dir=OUT.parent) as tmp:
            stage = Path(tmp)
            for e in catalog['noises']:
                for key in ('heat', 'audio'):
                    shutil.copy2(SITE / e[key], stage / e[key])
            shutil.copy2(SITE / 'noise.json', stage)
            stage.rename(BACKUP)
    return read(BACKUP / 'noise.json')


def heat(logs, area, radius_cm):
    """Same visible surface rule as locate.place, in the original vertex order."""
    strength = np.exp(logs - logs.max())
    order = np.argsort(-logs)
    mass = (strength * area)[order]
    share = area[order][mass.cumsum() <= .68 * mass.sum()].sum() / area.sum()
    # A tight patch on the visible skin can still be a poor fix in depth.
    # Cap it at half brightness if the 68% radius is half a metre.
    peak = 255 * min(np.clip(1.1 - 1.3 * share, .15, 1.), 25 / max(radius_cm, 1))
    return np.rint(peak * strength).astype('uint8'), float(share)


def piece(mic, a, b, bounds, times, gate, window):
    x = band(mic.cut(a-.1, b+.1), *bounds, RATE)[4800:-4800]
    if gate:
        gain = np.full(len(x), 10**(-gate/20))
        for t in times:
            lo, hi = np.rint((t-a + np.array(window)/1000)*RATE).astype(int)
            if hi > 0 and lo < len(x):
                gain[max(0, lo):hi] = 1
        smooth = np.hanning(193)
        x *= np.convolve(np.pad(gain, 96, mode='edge'), smooth/smooth.sum(), 'valid')
    fade = np.minimum(np.arange(len(x)), np.arange(len(x))[::-1]) / (.02*RATE)
    x *= np.minimum(fade, 1)
    return np.tanh(1.2 * x / np.quantile(abs(x), .9995))


def encode(x, target):
    """Check the decoded AAC including peaks between samples."""
    level = .8
    for _ in range(3):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(RATE),
                        '-ac', '1', '-i', '-', '-c:a', 'aac', '-b:a', '160k', target],
                       input=(level*x).astype('<f4').tobytes(), check=True)
        data = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', target, '-f', 'f32le', '-'])
        decoded = np.frombuffer(data, '<f4')
        peak = np.max(abs(signal.resample_poly(decoded, 4, 1)))
        if 0 < peak <= .9 and 10 <= len(decoded)/RATE <= 15:
            return
        level *= .86 / peak
    raise ValueError(f'Check duration and level of {target}')


def sound(noise, runs, sol, target):
    index, bounds, gate, window, cuts = CUTS[noise['id']]
    pieces = []
    for key, a, b in cuts:
        if pieces:
            pieces.append(np.zeros(RATE//4))
        mic = channels(sol, runs[key]['video'], a-.2, b+.2)[index]
        times = next(e['times'] for e in noise['events'] if e['run']==key) if gate else []
        pieces.append(piece(mic, a, b, bounds, times, gate, window))
    encode(np.concatenate(pieces), target)
    return dict(mic=['fixed','moving'][index], bandHz=bounds, gateDb=gate, openMs=window,
                cuts=[dict(video=runs[k]['video'], place=runs[k]['place'] if index else 'fixed',
                           start=a, end=b) for k,a,b in cuts])


def source(fields, hottest):
    """The label at the likely source: the middle of the part that the texts name, or else where the map is hottest."""
    label = fields.pop('source')
    node = label.get('node')
    if node:
        hottest = next(t.reshape(-1, 3).mean(0) for part, t in surfaces() if f"{part['group']}/{part['node']}" == node)
    return dict(name=label['name'], position=car_to_scan([hottest])[0].round(4).tolist())


def publish():
    old = original()
    data, sol, texts = (read(OUT / f'{name}.json') for name in ('noise', 'places', 'texts'))
    runs = {r['id']: r for r in data['runs']}
    noises = {n['id']: n for n in data['noises']}
    saved = {n['id']: n for n in old['noises']}
    model = Model(SCAN, None)
    pts = scan_to_car(model.vertices)
    if len(pts) != old['vertices'] or texts.keys() != saved.keys() | CUTS.keys():
        raise ValueError('Check the old scan and catalog against the private texts')
    catalog = dict(model=SCAN.name, vertices=len(pts), noises=[])
    with TemporaryDirectory(dir=OUT) as tmp:
        stage = Path(tmp)
        for key, fields in texts.items():
            if key in CUTS:
                n = noises[key]
                run = runs[n['events'][0]['run']]
                if 'arrivals' in n:
                    logs = score(pts, n['arrivals'], run['speed'])
                elif 'draws' in n:
                    logs = density(pts, n['draws'])
                else:
                    logs = surface_score(pts, n['delays'], n['levelDifferencesDb'], runs, run)
                values, share = heat(logs, model.area, n['position']['radius68Cm'])
                row = dict(id=key, recorded='2026-12-26', heat=key+'.heat', audio=key+'.m4a',
                           position=dict(n['position'], surfaceShare68=round(share, 4), frame='car'),
                           parts=n['parts'][:8])
                values.tofile(stage / row['heat'])
                row['excerpt'] = sound(n, runs, sol, stage / row['audio'])
                row['microphones'] = [dict(name=MICS[place], position=car_to_scan([sol['places'][place]['capsule']])[0].round(4).tolist())
                                      for place in dict.fromkeys(cut['place'] for cut in row['excerpt']['cuts'])]
                numbers = dict(radius=round(n['position']['radius68Cm']), starts=len(data['episodes']), away=n.get('awayCm'), best=n.get('fitsBest'), off=n.get('offCm'))
                if key in data['strength']:
                    numbers['strength'] = abs(round(data['strength'][key]))
                if key in AFTER:
                    numbers['spark'] = round(data['spark'][AFTER[key]])
                if 'exhaust' in n.get('levelDifferencesDb', {}):
                    numbers['exhaust'] = round(n['levelDifferencesDb']['exhaust'])
                if n.get('withoutStand'):
                    numbers['shift'] = round(max(s['changeCm'] for s in n['withoutStand'].values()))
                fields = {k: [s.format_map(numbers) for s in v] if isinstance(v,list) else v if isinstance(v,dict)
                          else v.format_map(numbers) for k,v in fields.items()}
                print(key, round(share, 3), values.max(), pts[values.argmax()].round(2))
            else:
                row = dict(saved[key], recorded='2026-12-24')
                for attr in ('heat','audio'):
                    shutil.copy2(BACKUP / row[attr], stage / row[attr])
            row['position']['words'] = fields.pop('words')
            if 'source' in fields:
                row['source'] = source(fields, pts[values.argmax()])
            row.update(fields)
            catalog['noises'].append(row)
        for row in catalog['noises']:
            if (stage / row['heat']).stat().st_size != len(pts) or not (stage / row['audio']).stat().st_size:
                raise ValueError(row['id'])
        assets = list(stage.iterdir())
        manifest = stage / 'noise.json'
        manifest.write_text(json.dumps(catalog, indent=1, ensure_ascii=False, allow_nan=False)+'\n')
        for asset in assets:
            target = SITE / asset.name
            if not target.exists() or target.read_bytes() != asset.read_bytes():
                asset.replace(target)
        manifest.replace(SITE / manifest.name)


if __name__ == '__main__':
    publish()
