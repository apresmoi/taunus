"""Test runs.py on pairs of short artificial WAVs. Usage: python simulate_runs.py /tmp/pairs 1 2 3"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from pair import RATE
from simulate import click
from sound import to_shared_clock

HERE = Path(__file__).resolve().parent
SOURCES = {'hiss-tick': [-.25, .43, 1.09], 'steady-knock': [.06, .70, 1.34], 'left-tick': [-.14, .58, 1.25],
           'starter-clunk': [-.17, .35, 1.18], 'stop-clicks': [.37, .71, 1.08],
           'throttle-roar': [.32, .78, 1.43], 'new': [.27, .59, 1.64]}


def make(row, rng, folder, fixed_error):
    length = 42
    t = np.arange(length * RATE) / RATE
    speed = rng.uniform(342, 355)
    mics = np.array([row[k]['position'] for k in ('fixed', 'moving')])
    mics += [fixed_error, rng.normal(0, .015, 3)]
    tracks = rng.normal(0, .0002, (2, len(t))).astype('float32')
    ref = mics.copy()
    if 'click_distance' in row:
        ref[1] = ref[0] + [.4, 0, 0]

    def play(x, pos, at=0, reference=False):
        for j, mic in enumerate(ref if reference else mics):
            impulse = np.zeros(2200)
            blocked = not reference and j == 1 and rng.random() < .16
            direct = np.linalg.norm(pos-mic)
            for axis, wall in [(None, 0), (1, 0), (2, .92), (0, -.68), (0, .68), (1, 1.3)]:
                image = np.array(pos, float)
                if axis is not None:
                    image[axis] = 2*wall - image[axis]
                distance = max(direct, np.linalg.norm(image-mic))
                delay = distance * RATE / speed
                gain = 1 / max(.05, distance)
                if axis is not None:
                    gain *= rng.uniform(.17, .58)
                    delay += rng.uniform(2, 15)
                elif blocked:
                    gain *= .18
                    delay += rng.uniform(10, 35)
                i = int(delay)
                taps = np.arange(max(0, i-10), i+11)
                impulse[taps] += gain * np.sinc(taps-delay) * np.hanning(21)[-len(taps):]
            impulse[200:] += rng.normal(0, .022, 2000) * np.exp(-np.arange(2000)/550)
            begin = int(at*RATE)
            tracks[j, begin:begin+len(x)] += signal.oaconvolve(x, impulse)[:len(x)]

    for a in (2, 30):
        for j in range(2):
            for k in range(5):
                play(np.pad(click(rng), (0, 3000)), ref[j]+[0,.02,0], a+6*j+.75*k+rng.uniform(-.07,.07), True)
    play(np.pad(click(rng), (0, 2000)), SOURCES['starter-clunk'], 14.9)
    play(np.pad(click(rng), (0, 2000)), SOURCES['stop-clicks'], 27.25)
    idle = rng.uniform(790, 960)
    push = np.interp(t, [21, 21.7, 23.3, 24], [0, 1, 1, 0])
    rpm = idle + push*(1900-idle) + 14*np.sin(t*3) + 8*np.sin(t*7)
    phase = np.cumsum(rpm/120)/RATE
    on = (t>=15) & (t<27)
    hum = sum(.025/k*np.sin(2*np.pi*phase*4*k) for k in range(1, 5))
    def gas(lo, hi):
        return signal.sosfilt(signal.butter(3, [lo, hi], fs=RATE, btype='bandpass', output='sos'), rng.normal(size=len(t)))
    def burst(deg, width):
        return on * np.exp(-.5*((((720*phase-deg+360)%720)-360)/width)**2)
    four = sum(burst(95+180*k, 24)*(.35 if k == 2 else 1) for k in range(4))
    play(on*hum + four*gas(140, 460)*.09, [0,.52,1.26])
    play(gas(5500, 19000)*burst(25, 28)*.027, SOURCES['hiss-tick'])
    play(gas(3000, 14500)*push*four*.05, SOURCES['throttle-roar'])
    for name, angle, freq in [('steady-knock', 358, 1900), ('left-tick', 490, 4200), ('new', 620, 7600)]:
        ring = np.zeros(len(t))
        u = np.arange(480)/RATE
        shape = np.sin(2*np.pi*freq*u)*np.exp(-u/.0018)*.07
        shape[:5] += [.02, -.03, .02, .03, .02]
        for i in np.flatnonzero(np.diff(np.floor(phase-angle/720)) * on[1:]):
            ring[i:i+len(shape)] += shape*rng.uniform(.8, 1.2)
        if name != 'new' or not row.get('belt_off'):
            play(ring, SOURCES[name])
    play(gas(800, 14000)*on*.004, [.02,.57,1.6])
    shift = int(rng.uniform(-.65, .65)*RATE)
    drift = rng.uniform(-2, 2)
    for j, key in enumerate(('fixed', 'moving')):
        wav = folder / (key+'.wav')
        x = tracks[j] if not j else to_shared_clock(tracks[j], RATE, -shift, -drift, 0, 0, length)
        sf.write(str(wav), .2*x, RATE, subtype='PCM_24')
        row[key]['file'] = str(wav)
    return shift, drift, idle


if __name__ == '__main__':
    import runs
    from car import Car
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    car = Car()
    for seed in (sys.argv[2:] or ['1']):
        rows = json.loads((HERE / 'runs-next.json').read_text())['runs']
        rng = np.random.default_rng(int(seed))
        fixed = rng.normal(0, .015, 3)
        results, template, errors = [], None, []
        for i, row in enumerate(rows):
            shift, drift, idle = make(row, rng, folder, fixed)
            found, template = runs.process(row, folder, template)
            results.append(found)
            c = found['clock']
            errors.append([max(abs(c['offset']-shift+t*(c['drift']-drift)) for t in (15, 27)),
                           abs(found['engine']['idleRpm']-idle)])
            print(i+1, np.round(errors[-1], 2), found['engine']['firings']['quieterSlot'], flush=True)
            if i+1 in (2, 6, 12):
                report = runs.combine(results, car)
                scores = {}
                for n in report['noises']:
                    name = 'new' if n['id'].startswith('idle-') and abs(n['events'][0]['angle']-620)<45 else n['id']
                    if name in SOURCES and name not in scores and n['position']:
                        p = n['position']
                        scores[name] = [round(100*np.linalg.norm(np.array(p['bestPoint'])-SOURCES[name]), 1),
                                        p['radius68Cm'], n['baselines']]
                print(seed, i+1, json.dumps(scores), flush=True)
                summary = dict(seed=seed, count=i+1, scores=scores, clockAndRpmErrors=errors,
                               quieterSlots=[r['engine']['firings']['quieterSlot'] for r in results],
                               running=[[r['engine']['start'], r['engine']['stop']] for r in results])
                (folder / f'{seed}-{i+1}.json').write_text(json.dumps(summary, indent=1))

        # Same position and idle speed. Remove the extra tick from the second recording.
        pair, pattern = [], None
        for off in (False, True):
            row = dict(rows[10], id=str(off), belt_off='steering' if off else None)
            make(row, np.random.default_rng(7), folder, np.zeros(3))
            found, pattern = runs.process(row, folder, pattern)
            pair.append(found)
        report = runs.combine(pair, car)
        missing = report['belts'][0]['disappeared']
        assert any(n['id'] in missing and abs(n['events'][0].get('angle', 0)-620)<45 for n in report['noises'])
        assert all(r['engine']['firings']['quieterSlot']==3 for r in pair)
        print('Belt and quieter firing checks passed')
