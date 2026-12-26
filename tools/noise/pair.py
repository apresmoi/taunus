"""Put one pair of WAVs on the fixed mic's clock and find the engine run. Used by runs.py."""
from itertools import combinations

import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import median_filter

from sound import Mic, _envelope, align, band, find_trains, to_shared_clock

RATE = 48000


def calibrate(mics, distance, speed):
    """Opposite click directions cancel flight time. Two such pairs give the rate difference."""
    start = max(m.origin for m in mics)
    end = min(m.origin + len(m.samples) / RATE for m in mics)
    windows = [(start, end)] if end-start < 75 else [(start, start+36), (end-36, end)]
    trains = [g for a, b in windows for g in find_trains(mics, a, b, RATE / speed)]
    groups = []
    for train in trains:
        spacing = np.diff([t for t, _ in train])
        if np.max(spacing) > 2.35 or np.median(spacing) > 1.6:
            continue
        gaps = [h['moving'][0] - h['fixed'][0] for _, h in train]
        groups.append((np.mean([t for t, _ in train]), np.median(gaps), len(train), train[0][0], train[-1][0]))
    pairs = []
    for a, b in combinations(groups, 2):
        separation = b[0] - a[0]
        if not 3 < separation < 18 or b[3] - a[4] < 1.8:
            continue
        error = abs((a[1] - b[1]) / 2 - (distance - .02) * RATE / speed)
        if error < 22 + 2 * separation:
            pairs.append((a, b, error + 4 * (10 - a[2] - b[2])))
    if not pairs:
        raise ValueError('No opposite click groups. Check order, file pair and mic positions.')
    first = min(pairs, key=lambda p: p[2] + .9 * (p[0][0] - start))
    later = [p for p in pairs if p[0][3] > first[1][4] + 10]
    last = min(later, key=lambda p: p[2] + 1.5 * (end - p[0][0])) if later else None
    return first, last, end


def read_pair(row, base):
    files = {k: row[k] for k in ('fixed', 'moving')}
    mics = []
    for name, mic in files.items():
        path = base / mic['file']
        info = sf.info(str(path))
        if info.samplerate != RATE or info.channels != 1 or not 12 <= info.duration <= 1200:
            raise ValueError(f'{path} must be a mono 48 kHz WAV, 12 seconds to 20 minutes')
        samples = sf.read(str(path), dtype='float32')[0]
        mics.append(Mic(name, name, np.array(mic['position'], float), samples, RATE, 0))
    a, b = mics
    if 'clock' in row:
        clock = row['clock']
        limits = row['between']
    else:
        u, v = [_envelope(base / r['file'], 0) for r in files.values()]
        rough = int(signal.correlate(v, u).argmax() - len(u) + 1) * RATE // 100
        b.origin = -rough / RATE
        distance = row.get('click_distance', np.linalg.norm(a.position - b.position))
        first, last, end = calibrate(mics, distance, row.get('speed', 346))

        def middle(pair):
            x, y = pair[:2]
            return (x[0] + y[0]) / 2, rough + (x[1] + y[1]) / 2

        t, offset = middle(first)
        if last:
            stop, second = middle(last)
            drift = (second - offset) / (stop - t)
            method = 'clicks before and after'
        else:
            records = {k: r.copy() for k, r in files.items()}
            align(records, 'fixed', base)
            if records['moving']['drift_error'] > .1:
                raise ValueError('No end clicks and no clear drift from engine. Supply clock or repeat.')
            drift = records['moving']['drift']
            method = 'opening clicks, engine drift'
        if abs(drift) > 6:
            raise ValueError('Clock drift exceeds 125 ppm. Check clicks or recording gaps.')
        checks = []
        for pair in (first, last):
            if pair:
                x, y = pair[:2]
                measured = (x[1] - y[1] + drift * (y[0] - x[0])) * .5
                checks.append(dict(time=round(x[3], 3), counts=[x[2], y[2]],
                                   pathErrorCm=round(100 * (measured * row.get('speed', 346) / RATE - distance + .02), 1)))
        error = max(abs(c['pathErrorCm']) for c in checks)
        if error > 15:
            raise ValueError('Click travel time disagrees with distance by over 15 cm. Check click positions.')
        clock = dict(offset=round(offset - drift * t, 3), drift=round(drift, 5),
                     error=round(np.hypot(4 if last else 8, error * 1.4), 2), method=method, checks=checks)
        limits = [first[1][4] + .6, last[0][3] - .6 if last else end - .2]
    b.samples = to_shared_clock(b.samples, RATE, clock['offset'], clock['drift'], 0, 0, len(a.samples) / RATE)
    b.origin = 0
    return mics, clock, limits


def engine(mics, limits):
    """Find sustained low sound between the clicks, ignoring short knocks and speech."""
    start, stop = limits
    if stop - start < 8:
        raise ValueError('Too little time between clicks')
    frame = RATE // 20
    levels = []
    for m in mics:
        chunks = []
        for t in np.arange(start, stop - .049, 20):
            x = band(m.cut(t, min(t + 20, stop)), 45, 390, RATE, 2)
            chunks.extend(np.std(x[:len(x) // frame * frame].reshape(-1, frame), axis=1))
        levels.append(20 * np.log10(np.maximum(chunks, 1e-8)))
    power = median_filter(np.mean(levels, axis=0), 9)
    busy = np.percentile(power, 75)
    quiet = min(np.percentile(power[:70], 15), np.percentile(power[-70:], 15), np.percentile(power, 4))
    edges = np.flatnonzero(np.diff(np.r_[False, power > max(busy - 27, min(busy - 13, (quiet + busy) / 2)), False]))
    spans = list(zip(edges[::2], edges[1::2]))
    if not spans or max(b - a for a, b in spans) < 120:
        raise ValueError('No sustained engine sound')
    a, b = max(spans, key=lambda span: span[1] - span[0])
    return start + a / 20, start + b / 20
