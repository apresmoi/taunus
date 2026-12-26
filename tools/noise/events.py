"""Find recurring and isolated sounds, their levels and their moving-minus-fixed delays for runs.py."""
import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d, median_filter

from pair import RATE
from rhythm import engine_speed
from sound import arrivals, band

BANDS = [(220, 600), (900, 2800), (2800, 5700), (5700, 10000), (10000, 18500)]
BINS = 144


def db(power):
    return 10 * np.log10(np.maximum(power, 1e-16))


def envelopes(mic, a, b):
    """Power by band every ms."""
    blocks = []
    for t in np.arange(a, b - .001, 15):
        n = int(round(min(b - t, 15) * 1000))
        x = mic.cut(t - .1, t + n / 1000 + .1)
        blocks.append(np.stack([(band(x, *bounds, RATE, 2)[4800:4800 + n * 48].reshape(n, 48)**2).mean(1)
                                for bounds in BANDS]))
    return np.concatenate(blocks, axis=1)


def idle_cycles(mics, start, stop, calm, template):
    """Fold the fixed mic at the local rpm. Line up the envelope of each turn with the shared pattern."""
    # Bound the size of the harmonic tracker on long recordings.
    cuts = np.linspace(start, stop, 1 + int(np.ceil((stop-start)/85)))
    tracks = []
    for a, b in zip(cuts, cuts[1:]):
        time, frequency = engine_speed(mics, max(a-.5, start), min(b+.5, stop), calm)
        keep = (time >= a) & (time < b)
        tracks.append((time[keep], frequency[keep]))
    time, hz = (np.concatenate(column) for column in zip(*tracks))
    rpm = hz * 30
    calm_rpm = rpm[(time >= calm[0]) & (time <= calm[1])]
    if not len(calm_rpm):
        raise ValueError('Calm period falls outside the engine run')
    ref = np.median(calm_rpm)
    idle = (abs(rpm - ref) < .17 * ref) & (time > start + 1) & (time < stop - .45)
    # Exclude brief passes through idle on the way up and down.
    idle = signal.convolve(idle.astype(int), np.ones(51, int), mode='same') >= 45
    if idle.sum() < 160:
        raise ValueError('Less than three seconds of stable idle')
    turns = np.cumsum(hz * np.diff(time, prepend=time[0]-.02) / 4)
    at = np.arange(2, turns[-1] - 1)
    centres = np.interp(at, turns, time)
    at = at[np.interp(centres, time, idle.astype(float)) > .99]
    if len(at) < 18:
        raise ValueError('Too few idle cycles')
    power = np.stack([envelopes(m, start, stop) for m in mics])
    smooth = gaussian_filter1d(power, 1.0, axis=2)
    x = np.arange(BINS) / BINS

    def fold(offsets):
        ts = np.interp(at[:, None] + x + offsets[:, None], turns, time)
        idx = np.clip(np.rint((ts - start) * 1000).astype(int), 0, power.shape[2] - 1)
        return ts, db(smooth[:, :, idx])

    offsets = np.zeros(len(at))
    _, initial = fold(offsets)
    patterns = initial[0, 1:] - np.median(initial[0, 1:], axis=2, keepdims=True)
    patterns = np.clip(patterns, -5, 15)
    if template is None:
        target = patterns.mean(1)
        # With a poor integrated speed, seed from one representative loud high-frequency burst.
        if np.ptp(target[-1]) < 3:
            strength = patterns[-1].max(1)
            target = patterns[:, np.argsort(strength)[int(.7 * len(at))]]
        broad = gaussian_filter1d(target[-1], 4, mode="wrap")
        rise = np.argmax(np.roll(broad, -4) - np.roll(broad, 3))
        target = np.roll(target, -rise, axis=1)
    else:
        target = template
    spectra = np.fft.rfft(patterns)
    for _ in range(3):
        weight = np.clip(target - target.mean(1, keepdims=True), -4, 10)
        match = np.fft.irfft((spectra * np.conj(np.fft.rfft(weight))[:, None]).sum(0))
        shifts = match.argmax(1)
        offsets = ((shifts + BINS // 2) % BINS - BINS // 2) / BINS
        # Reject isolated half-cycle slips if the neighbouring turns agree.
        for i in range(1, len(at) - 1):
            if at[i+1] - at[i-1] == 2:
                delta = (offsets[i-1:i+2] - offsets[i-1] + .5) % 1 - .5
                if abs(delta[1]) > .12 and abs(delta[2]) < .09:
                    offsets[i] = offsets[i-1] + delta[2] / 2
        ts, folded = fold(offsets)
        profile = np.median(folded, axis=2)
        new = profile[0, 1:] - np.median(profile[0, 1:], axis=1, keepdims=True)
        target = new if template is None else .7 * template + .3 * new
    likeness = np.corrcoef(target.ravel(), new.ravel())[0, 1] if np.std(new) and np.std(target) else 0
    result = dict(fromSeconds=round(float(time[0]), 3), step=.1, rpm=rpm[::5].round().astype(int).tolist(),
                  idleRpm=round(float(np.median(rpm[idle]))), idleSd=round(float(rpm[idle].std()), 1),
                  idleRange90=np.percentile(rpm[idle], [5, 95]).round().astype(int).tolist(),
                  idleSeconds=round(float(idle.sum() * .02), 1), patternMatch=round(float(likeness), 2),
                  firings=firings(folded[0, 0]))
    fast = time[(rpm > max(1.3 * ref, 1300)) & (time > start + 1) & (time < stop - 1)]
    # Put zero at the broadest high-frequency rise, even when a narrow tick is louder.
    if template is None:
        broad = gaussian_filter1d(target[-1], 4, mode='wrap')
        zero = int(np.argmax(np.roll(broad, -4) - np.roll(broad, 3)))
        target, ts, profile = (np.roll(v, -zero, axis=-1) for v in (target, ts, profile))
        result['firings'] = firings(np.roll(folded[0, 0], -zero, axis=-1))
    return result, target, ts, profile, fast, power


def firings(low):
    """Relative loudness and timing of four low-band pulses. There is no absolute ignition marker."""
    step = BINS // 4
    mean = np.median(low, axis=0)
    pulse = mean.reshape(4, step).mean(0)
    centre = int(pulse.argmax())
    offsets = np.arange(-step // 3, step // 3 + 1)
    idx = (centre + np.arange(4)[:, None] * step + offsets) % BINS
    windows = low[:, idx]
    level = db(np.mean(10 ** (windows / 10), axis=2))
    diff = level - np.median(level, axis=1, keepdims=True)
    levels = np.median(diff, axis=0)
    peaks = offsets[np.argmax(np.median(windows, axis=0), axis=1)]
    spacing = 180 + 5 * (np.roll(peaks, -1) - peaks)
    weakest = int(levels.argmin())
    clear = np.ptp(pulse) > 2 and len(low) > 25
    weak = clear and levels[weakest] < -3 and np.mean(diff[:, weakest] < -2) > .7
    return dict(firstAngle=5 * centre, relativeDb=levels.round(2).tolist(), nextDegrees=spacing.tolist(),
                contrastDb=round(float(np.ptp(pulse)), 1), clear=bool(clear),
                quieterSlot=weakest + 1 if weak else None)


def measure(mics, times, bounds, kind, speed, width=.022, background=True):
    """Average partially whitened cross spectra, optionally removing the preceding background."""
    times = np.asarray(times)
    times = times[np.linspace(0, len(times)-1, min(len(times), 180), dtype=int)]
    n = int(round(width * RATE))
    size = 1 << (2*n - 1).bit_length()
    freq = np.fft.rfftfreq(size, 1/RATE)
    inside = (freq >= bounds[0]) & (freq <= bounds[1])
    reach = int(np.ceil(RATE / speed * np.linalg.norm(mics[0].position - mics[1].position))) + 12

    def spectra(shift):
        starts = times + shift - width * .42
        samples = np.array([[m.cut(t, t + width) for t in starts] for m in mics])
        return np.fft.rfft(samples * signal.windows.tukey(n, .5), size)

    x, y = spectra(0)
    cross = y * x.conj()
    levels = db((abs(np.stack((x, y))[:, :, inside])**2).sum(2) * 2 / (size * n))
    if background:
        a, b = spectra(-width)
        cross -= b * a.conj()
    cross[:, ~inside] = 0
    lags = np.arange(-reach, reach + 1)

    def peak(c):
        avg = c.mean(0)
        strength = abs(avg)
        response = np.fft.irfft(avg / (strength + .06 * strength.max() + 1e-15)**.75)
        envelope = abs(signal.hilbert(response))[lags]
        index = envelope.argmax()
        return int(lags[index]), float(envelope[index] / (np.median(envelope) + 1e-15))

    lag, quality = peak(cross)
    scatter = 0
    if len(times) > 8:
        scatter = np.median([abs(peak(cross[i::4])[0] - lag) for i in range(4)])
    error = np.hypot(max(3, 23 / max(quality, 1)), scatter)
    if kind in ('start', 'stop'):
        first = arrivals(mics, times[0], .012)
        if len(first) == 2:
            direct = first['moving'][0] - first['fixed'][0]
            if abs(direct) <= reach:
                error = max(error, 5, min(abs(lag-direct)*.4, 18))
                lag = int(round(direct))
    return dict(kind=kind, bandHz=list(bounds), count=len(times), delay=lag if quality >= 2.3 and scatter < 25 else None,
                error=round(float(error), 2), peakRatio=round(quality, 2),
                db=np.median(levels, axis=1).round(2).tolist())


def bursts(mics, ts, profile, speed):
    """Find peaks without requiring a list of known angles. Keep their fixed-mic spectrum for matching."""
    relative = profile[:, 1:] - np.median(profile[:, 1:], axis=2, keepdims=True)
    curve = gaussian_filter1d(relative, 1, axis=2, mode='wrap').max((0, 1))
    peaks, props = signal.find_peaks(np.tile(curve, 3), prominence=2, height=2.5, distance=9)
    out = []
    for peak in peaks[(peaks >= BINS) & (peaks < 2 * BINS)] % BINS:
        shape = relative[:, :, peak].max(0)
        strongest = int(shape.argmax()) + 1
        low, high = [(900, 5200), (1800, 8200), (3900, 14500), (5600, 19000)][strongest-1]
        row = measure(mics, ts[:, peak], (low, high), 'idle', speed)
        row.update(angle=int(peak * 5), signature=relative[0, :, peak].round(1).tolist(),
                   riseDb=round(float(curve[peak]), 1))
        # A strong tick in just one mic can correlate with a different, louder source.
        if relative[:, strongest-1, peak].min() < 1.4 and row['peakRatio'] < 4:
            row['delay'] = None
        out.append(row)
    return out


def singles(mics, limits, start, stop, speed):
    """Sharp sounds close to cranking and after shutdown, timed from the sustained low sound."""
    out = []
    for kind, origin, a, b in [('start', start, max(limits[0], start - 3), start + .45),
                               ('stop', stop, stop - .35, min(stop + 3, limits[1]))]:
        if b - a < .1:
            continue
        power = np.stack([envelopes(m, a, b)[2:].sum(0) for m in mics])
        loud = db(power)
        before = np.lib.stride_tricks.sliding_window_view(np.pad(loud, ((0, 0), (45, 0)), mode='edge'), 40, axis=1)
        rise = (loud - np.median(before[:, :loud.shape[1]], axis=2)).mean(0)
        peaks = signal.find_peaks(rise, height=9, distance=40 if kind == "start" else 90)[0]
        if kind == 'start':
            peaks = [p for p in peaks if a+p*.001 <= origin+.09]
            if peaks:
                best = max(rise[peaks])
                peaks = [p for p in peaks if rise[p] >= best-12]
                peaks = peaks[:1]
        else:
            peaks = [p for p in peaks if a+p*.001 >= origin-.06]
        for p in sorted(peaks, key=lambda j: -rise[j])[:5]:
            t = a + p * .001
            row = measure(mics, [t], (1200, 17500), kind, speed, background=False)
            row.update(relativeTime=round(t-origin, 4), riseDb=round(float(rise[p]), 1),
                       signature=db(envelopes(mics[0], t-.006, t+.012)[1:].mean(1)).round(1).tolist())
            out.append(row)
    return out


def tones(mics, ts, rpm):
    """Persistent whistles can be compared by frequency but a periodic wave has many possible delays."""
    times = ts[:, 0]
    times = times[np.linspace(0, len(times)-1, min(len(times), 60), dtype=int)]
    spectra = []
    for mic in mics:
        windows = np.array([mic.cut(t-.1, t+.1) for t in times])
        power = abs(np.fft.rfft(windows * np.hanning(windows.shape[1])))**2
        spectra.append(db(np.median(power, axis=0) * 8 / windows.shape[1]**2))
    levels = np.stack(spectra)
    contrast = levels - median_filter(levels, size=(1, 41))
    curve = contrast.mean(0)
    peaks = signal.find_peaks(curve, height=10, distance=28)[0]
    out = []
    for i in sorted(peaks, key=lambda i: -curve[i]):
        if 350 <= i*5 <= 16500 and contrast[:, i].min() > 5:
            out.append(dict(kind='tone', frequencyHz=int(i*5), order=round(i*300/rpm, 2),
                            count=len(times), db=levels[:, i].round(2).tolist(), delay=None, error=None,
                            riseDb=round(float(curve[i]), 1)))
        if len(out) == 5:
            break
    return out


def analyse(mics, row, limits, span, template):
    start, stop = span
    calm = row.get('calm', (start + 1, min(start + 12, start + (stop-start) * .48)))
    speed = row.get('speed', 346)
    result, pattern, ts, profile, fast, power = idle_cycles(mics, start, stop, calm, template)
    events = bursts(mics, ts, profile, speed) + singles(mics, limits, start, stop, speed)
    events.extend(tones(mics, ts, result['idleRpm']))
    if len(fast) > 15:
        high = power[0, 2:, :].sum(0)
        index = np.clip(((fast-start)*1000).astype(int), 0, len(high)-1)
        idle = np.clip(((ts-start)*1000).astype(int), 0, len(high)-1)
        if db(np.median(high[index])) > db(np.median(high[idle])) + 2:
            events.append(measure(mics, fast, (3000, 14500), 'fast', speed, .038, False))
    return result, pattern, events
