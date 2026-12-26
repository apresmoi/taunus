"""Engine speed, the position within the engine cycle at every moment, and the timing of sounds that recur in it.

For a 4-cylinder 4-stroke. One engine cycle is two crank turns or one camshaft turn, counted as 0-720 degrees of crank.
Zero is where the strongest once-per-cycle burst of high-frequency sound begins, so it is not top dead centre.
"""
import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d, median_filter, uniform_filter1d

from sound import band, first_arrival, level

FRAMES = 500                 # loudness frames per second for the cycle tracker
BINS, FINE = 48, 8           # pattern resolution, and tracker steps per pattern bin
WANDER = 6                   # tracker steps the phase may deviate per frame


def running_spans(mics, start, end):
    """Stretches in which the engine runs, judged by low-frequency loudness."""
    m, step = mics[0], 0.5
    times = np.arange(start, end - step, step)
    loud = np.array([level(band(m.cut(t, t + step), 60, 400, m.rate, 2), m.rate // 4).mean() for t in times])
    quiet, busy = np.percentile(loud[loud > -120], [5, 80])              # below that the recorder was not running yet
    on = median_filter((loud > (quiet + busy) / 2).astype(int), 5)
    edges = np.flatnonzero(np.diff(np.r_[0, on, 0]))
    return [(times[a] + 0.5, times[b - 1]) for a, b in zip(edges[::2], edges[1::2]) if b - a > 6]


def engine_speed(mics, start, end, calm, idle=(600, 1200)):
    """Firing frequency over time (two per crank turn), followed through its harmonics in all mics.

    Harmonics alone cannot tell 800 from 1600 rpm for sure, so the `calm` stretch must run at an idle speed (rpm)."""
    rate = mics[0].rate
    slow = rate / 16
    size, hop, points = int(0.36 * slow), int(0.02 * slow), 16384
    freq = np.fft.rfftfreq(points, 1 / slow)
    freq = freq[freq < 260]
    window, count, clear = np.hanning(size), None, 0
    for m in mics:
        parts = []
        for a in np.arange(start, end, 30.0):
            b = min(a + 30.0, end)
            x = signal.decimate(signal.decimate(m.cut(a - 0.5, b + 0.5), 4, ftype="fir"), 4, ftype="fir")
            parts.append(x[int(0.5 * slow):int(0.5 * slow) + int(round((b - a) * slow))])
        x = np.concatenate(parts)
        count = (len(x) - size) // hop
        for i in range(0, count, 400):
            frames = np.stack([x[j * hop:j * hop + size] * window for j in range(i, min(i + 400, count))])
            loud = np.log(np.abs(np.fft.rfft(frames, points, axis=1))[:, :len(freq)] + 1e-9)
            tones = (loud - uniform_filter1d(loud, int(24 / freq[1]), axis=1)) / len(mics)
            if i == 0:
                sheet = np.zeros((count, len(freq)), "float32")
            sheet[i:i + len(frames)] = tones
        clear = clear + sheet
    times = start + (np.arange(count) * hop + size / 2) / slow
    candidates = np.arange(17, 95, 0.1)
    score = np.zeros((count, len(candidates)), "float32")

    def line(order):
        """How far the tone at this multiple of every candidate frequency stands out."""
        where = candidates * order / freq[1]
        i = np.minimum(where.astype(int), len(freq) - 2)
        inside, part = where < len(freq) - 1, where - i
        return inside * (clear[:, i] * (1 - part) + clear[:, i + 1] * part)

    for order, share in {1.0: 1.0, 2.0: 0.8, 1.5: 0.25, 0.75: 0.2, 1.25: 0.2, 0.5: 0.15, 3.0: 0.3}.items():
        score += share * np.clip(line(order), -1.0, 2.0)
    # The firing frequency is the engine's strongest tone. A stronger one at half the frequency means this is its overtone.
    score -= 1.6 * np.clip(line(0.5) - line(1.0), 0.0, 2.0)
    outside = (candidates < idle[0] / 30) | (candidates > idle[1] / 30)
    score[np.ix_((times > calm[0]) & (times < calm[1]), outside)] = -9
    reach = 16                                                        # at most 1.6 Hz per 20 ms
    penalty = (np.arange(-reach, reach + 1) / 7.0) ** 2 * 0.35
    best, back = score[0], np.zeros((count, len(candidates)), "int16")
    for i in range(1, count):
        padded = np.pad(best, reach, constant_values=-1e9)
        options = np.lib.stride_tricks.sliding_window_view(padded, 2 * reach + 1) - penalty
        j = options.argmax(1)
        best, back[i] = options[np.arange(len(candidates)), j] + score[i], j - reach
    path = np.zeros(count, int)
    path[-1] = best.argmax()
    for i in range(count - 1, 0, -1):
        path[i - 1] = np.clip(path[i] + back[i, path[i]], 0, len(candidates) - 1)
    return times, signal.savgol_filter(candidates[path], 15, 2)


def _loudness(mics, start, end, shifts):
    """High-frequency loudness of every mic, relative to its surroundings, on a common clock."""
    columns = []
    for m in mics:
        parts, step = [], m.rate // FRAMES
        for a in np.arange(start, end, 20.0):
            b = min(a + 20.0, end)
            x = band(m.cut(a - 0.1, b + 0.1, shifts.get(m.recorder, 0.0)), 6000, 20000, m.rate)
            parts.append(level(x, 2 * step)[int(0.1 * m.rate) + step // 2::step][:int(round((b - a) * FRAMES))])
        loud = np.concatenate(parts)
        columns.append(np.clip(loud - median_filter(loud, size=301), -6, 12).astype("float32"))
    n = min(map(len, columns))
    return np.stack([c[:n] for c in columns], 1)


def _follow(loud, steps, patterns, rounds):
    """Best path of the cycle phase through the loudness, given one or two candidate patterns.

    The patterns are re-learned from the path after every round."""
    n, fine, kinds = len(loud), BINS * FINE, len(patterns)
    turn = (np.arange(-WANDER, WANDER + 1) / 2.0) ** 2 * 0.5
    spread = 3.0
    moves = np.diff(np.round(np.r_[0, np.cumsum(steps)]).astype(int))
    patterns = [p.copy() for p in patterns]
    for _ in range(rounds):
        fits = []
        for p in patterns:
            smooth = np.stack([np.interp(np.arange(fine) / FINE, np.arange(BINS + 1), np.r_[p[:, c], p[0, c]])
                               for c in range(loud.shape[1])], 1).astype("float32")
            fits.append(-0.175 * sum(((loud[:, c, None] - smooth[None, :, c]) / spread) ** 2 for c in range(loud.shape[1])))
        best = np.zeros((kinds, fine))
        back = np.zeros((kinds, n, fine), "int8")
        other = np.zeros((kinds, n, fine), bool)
        for i in range(1, n):
            fresh = []
            for q in range(kinds):
                source = best[q]
                if kinds == 2:
                    other[q, i] = best[1 - q] - 2.0 > source
                    source = np.maximum(source, best[1 - q] - 2.0)
                options = np.stack([np.roll(source, moves[i] + d) - turn[d + WANDER] for d in range(-WANDER, WANDER + 1)])
                j = options.argmax(0)
                fresh.append(options[j, np.arange(fine)] + fits[q][i])
                back[q, i] = j - WANDER
            best = np.array(fresh)
        q, p = np.unravel_index(best.argmax(), best.shape)
        path, kind = np.zeros(n, int), np.zeros(n, int)
        path[-1], kind[-1] = p, q
        for i in range(n - 1, 0, -1):
            before = (p - moves[i] - back[q, i, p]) % fine
            q = 1 - q if other[q, i, before] else q
            p = before
            path[i - 1], kind[i - 1] = p, q
        bins = path * BINS // fine
        for q in range(kinds):
            of = kind == q
            if of.sum() > 3 * FRAMES:
                hits = np.maximum(np.bincount(bins[of], minlength=BINS), 1)
                new = np.stack([np.bincount(bins[of], loud[of, c], BINS) / hits for c in range(loud.shape[1])], 1)
                new = gaussian_filter1d(new, 0.8, axis=0, mode="wrap")
                patterns[q] = new - new.mean(0)
    return np.unwrap(path / fine * 2 * np.pi) / (2 * np.pi), kind, patterns, best.max() / n


class Cycle:
    """Position in the engine cycle: at(time) in cycles, when(cycle) in seconds."""

    def __init__(self, stretches, zero):
        self.stretches, self.zero = stretches, zero                    # [(times, cycles, pattern kind)]

    def at(self, t):
        t, out = np.atleast_1d(np.asarray(t, float)), np.full(np.size(t), np.nan)
        for times, cycles, _ in self.stretches:
            inside = (t >= times[0]) & (t <= times[-1])
            out[inside] = np.interp(t[inside], times, cycles) - self.zero
        return out

    def rpm(self, t):
        t, out = np.atleast_1d(np.asarray(t, float)), np.full(np.size(t), np.nan)
        for times, cycles, _ in self.stretches:
            inside = (t >= times[0]) & (t <= times[-1])
            out[inside] = np.interp(t[inside], times, signal.savgol_filter(np.gradient(cycles), 101, 2) * FRAMES * 120)
        return out

    def moments(self, angle, spans):
        """Shared times at which the engine passes this angle, within the given spans."""
        out = []
        for times, cycles, _ in self.stretches:
            c = cycles - self.zero
            t = np.interp(np.arange(np.ceil(c[0] - angle / 720), c[-1] - angle / 720) + angle / 720, c, times)
            out.extend(t[np.any([(t > a) & (t < b) for a, b in spans], 0)])
        return np.array(sorted(out))

    def open_throttle(self):
        """Stretches in which all four cylinders make a burst, instead of one per cycle."""
        out = []
        for times, _, kind in self.stretches:
            edges = np.flatnonzero(np.diff(np.r_[0, kind, 0]))
            out += [(times[a], times[b - 1]) for a, b in zip(edges[::2], edges[1::2]) if times[b - 1] - times[a] > 0.35]
        return out


def engine_cycle(mics, spans, speed, shifts, calm):
    """Follow the engine cycle through `spans`. `calm` is a steady stretch at idle, where the pattern is learned."""
    rate_of = lambda t: np.interp(t, *speed) / 4                       # cycles per second
    frames = lambda a, n: a + (np.arange(n) + 0.5) / FRAMES
    loud = _loudness(mics, *calm, shifts)
    steps = rate_of(frames(calm[0], len(loud))) / FRAMES * BINS * FINE
    x = np.arange(BINS)
    bump = lambda centre, width: np.exp(-0.5 * (((x - centre + BINS / 2) % BINS - BINS / 2) / width) ** 2)
    best = None
    for c in range(len(mics)):                                         # which mic hears the once-per-cycle burst best?
        seed = np.zeros((BINS, len(mics)))
        seed[:, c] = 4 * bump(6, 3.0)
        result = _follow(loud, steps, [seed - seed.mean(0)], 3)
        if best is None or np.ptp(result[2][0], 0).max() > np.ptp(best, 0).max():
            best = result[2][0]
    once = best
    loudest = np.ptp(once, 0).argmax()
    peak = int(once[:, loudest].argmax())
    four = sum(4.5 * bump(peak + 12 * j, 2.2) for j in range(4))[:, None] * np.ones(len(mics))
    stretches = []
    pieces = [(a + i * (b - a) / n, a + (i + 1) * (b - a) / n) for a, b in spans for n in [int(np.ceil((b - a) / 60))] for i in range(n)]
    for a, b in pieces:                                                # a minute at a time, to save memory
        loud = _loudness(mics, a, b, shifts)
        t = frames(a, len(loud))
        cycles, kind, patterns, _ = _follow(loud, rate_of(t) / FRAMES * BINS * FINE, [once, four - four.mean(0)], 4)
        stretches.append((t, cycles, kind))
    # Zero: the steepest rise of the once-per-cycle burst in the mic that hears it best.
    fine = np.interp(np.arange(0, 2 * BINS, 0.1) % BINS, np.arange(BINS + 1), np.r_[once[:, loudest], once[0, loudest]])
    top = int(peak * 10) + BINS * 10
    rise = np.diff(fine[top - 140:top + 1])
    return Cycle(stretches, ((top - 140 + rise.argmax()) / 10 % BINS) / BINS), once


# ---------------------------------------------------------------- timing of recurring sounds

def repeated_sound(mics, moments, bandwidth, shifts, window=(-0.004, 0.007), slack=0.0035):
    """First arrivals of a knock that has the same waveform every time, for example metal on metal.

    Lines up all repetitions on all mics together, averages them (which removes unrelated noise) and reads the first
    motion. Returns {mic: (samples, error)}, the average waveforms, and how alike the repetitions are (0-1)."""
    rate = mics[0].rate
    edge, half = int(slack * rate), int(0.03 * rate)
    a, b = int(window[0] * rate), int(window[1] * rate)
    raw = {m.name: np.array([m.cut(t - 0.03, t + 0.03, shifts.get(m.recorder, 0.0)) for t in moments]) for m in mics}
    tuned = {k: band(x, *bandwidth, rate) for k, x in raw.items()}
    tuned = {k: x / np.sqrt((x ** 2).mean(1, keepdims=True) + 1e-20) for k, x in tuned.items()}
    taper = signal.windows.tukey(b - a, 0.3)

    def alike(x):
        spectra = np.fft.rfft(x[:, half + a:half + b] * taper, 4 * (b - a), axis=1)
        spectra /= np.sqrt((np.abs(spectra) ** 2).sum(1, keepdims=True)) + 1e-20
        some = range(0, len(x), max(1, len(x) // 80))
        return np.array([np.fft.irfft(spectra * np.conj(spectra[i]), axis=1).max(1).mean() for i in some]) * 2 * (b - a), list(some)

    scores = {k: alike(x) for k, x in tuned.items()}
    first = max(scores, key=lambda k: scores[k][0].max())
    pick = scores[first][1][scores[first][0].argmax()]
    models = {first: tuned[first][pick, half + a:half + b] * taper}
    for _ in range(8):
        match = 0
        for k, model in models.items():
            match = match + signal.oaconvolve(tuned[k][:, half + a - edge:half + b + edge], model[None, ::-1], "valid", axes=1)
        shift, quality = match.argmax(1) - edge, match.max(1)
        weight = np.clip(quality - np.quantile(quality, 0.2), 0, None)
        weight /= weight.sum()
        models = {k: weight @ np.array([x[i, half + a + s:half + b + s] for i, s in enumerate(shift)]) * taper
                  for k, x in tuned.items()}
    room, out, average = int(0.022 * rate), {}, {}
    smooth = signal.butter(2, 0.4 * bandwidth[0], "highpass", fs=rate, output="sos")
    for m in mics:
        x = signal.sosfiltfilt(smooth, raw[m.name], axis=1)
        mean = weight @ np.array([x[i, half + s - room:half + s + room] for i, s in enumerate(shift)])
        average[m.name] = mean
        i, strength = first_arrival(mean, room - int(0.007 * rate), room + int(0.006 * rate), slice(60, room - int(0.008 * rate)), floor=4.5)
        if i is not None and i > room - int(0.0067 * rate):              # at the very edge it would be something earlier
            out[m.name] = (float(i - room), 4.0 if strength > 12 else 9.0)
    unit = {k: np.array([x[i, half + a + s:half + b + s] for i, s in enumerate(shift)]) for k, x in tuned.items()}
    likeness = {k: float(np.median(u @ models[k] / (np.linalg.norm(u, axis=1) * np.linalg.norm(models[k]) + 1e-20))) for k, u in unit.items()}
    return out, average, likeness


def burst_onsets(mic, moments, bandwidth, shift, search=(-0.012, 0.012), rise=3.0):
    """For each expected burst, the shared time at which its loudness climbs fastest."""
    rate, out, w = mic.rate, [], int(0.002 * mic.rate)
    for t in moments:
        x = level(band(mic.cut(t + search[0] - 0.03, t + search[1] + 0.03, shift), *bandwidth, rate), rate // 1000)
        total = np.r_[0, np.cumsum(x)]
        i = np.arange(int(0.03 * rate), len(x) - int(0.03 * rate), 4)
        climb = (total[i + w] - total[i]) / w - (total[i] - total[i - w]) / w
        j = i[climb.argmax()]
        if x[j:j + int(0.005 * rate)].mean() - x[j - int(0.015 * rate):j - w].mean() > rise:
            out.append((t + search[0] - 0.03 + j / rate, climb.max()))
    return np.array(out).reshape(-1, 2)


def hissing_burst(mics, reference, onsets, shifts, reach=460):
    """Arrival differences of a burst that is new random noise every time, for example escaping gas.

    Averages over all bursts how each mic's sound follows from what the reference mic hears, after subtracting the same
    for moments between the bursts. The reference should be the mic closest to the source: its own echoes then cancel out,
    and the first peak of every response is the direct sound.
    Returns {mic: (samples later than the reference, error)}. A mic in which nothing stands out is left out, and one with
    a doubtful peak gets a large error."""
    found, peaks = ({m.name: [] for m in mics if m is not reference} for _ in range(2))
    for after in (0.003, 0.004, 0.0055):
        lags, responses = burst_responses(mics, reference, onsets, shifts, 0.002, after, reach)
        for k, strength in responses.items():
            lag = first_peak(lags, strength)
            if lag is not None:
                found[k].append(lag)
                peaks[k].append(strength[np.abs(lags - lag).argmin()])
    out = {reference.name: (0.0, 3.0)}
    for k, some in found.items():
        middle = np.median(some) if some else 0
        close = [v for v in some if abs(v - middle) <= 12]
        if len(close) >= 2:
            weak = len(close) < 3 or min(peaks[k]) < 6
            out[k] = (float(np.mean(close)), float(np.hypot(60.0 if weak else 5.0, np.ptp(close))))
    return out


def burst_responses(mics, reference, onsets, shifts, before, after, reach, low=4500, high=19500):
    """Response of every other mic to the reference mic during the bursts. 1 is the typical noise in it."""
    rate, points = reference.rate, 8192
    freq = np.fft.rfftfreq(points, 1 / rate)
    keep = 1 / (1 + (low / np.maximum(freq, 1)) ** 14) / (1 + (freq / high) ** 40)
    tidy = signal.butter(4, low / 2, "highpass", fs=rate, output="sos")
    others, n, pad = [m for m in mics if m is not reference], int((before + after) * rate), (reach + 200) / rate
    taper = signal.windows.tukey(n, 0.2)

    def spectra(moments):
        power, cross = 0, {m.name: 0 for m in others}
        for t in moments:
            x = signal.sosfiltfilt(tidy, reference.cut(t - before - 0.004, t + after + 0.004, shifts.get(reference.recorder, 0.0)))
            head = np.fft.rfft(x[int(0.004 * rate):int(0.004 * rate) + n] * taper, points)
            power = power + np.abs(head) ** 2
            for m in others:
                y = signal.sosfiltfilt(tidy, m.cut(t - before - pad, t + after + pad, shifts.get(m.recorder, 0.0)))
                cross[m.name] = cross[m.name] + np.fft.rfft(y[200:200 + 2 * reach + n], points) * np.conj(head)
        return power, cross

    power, cross = spectra(onsets)
    quiet_power, quiet_cross = spectra(onsets + 0.045)
    clean = np.maximum(uniform_filter1d(power - quiet_power, 21), 0.05 * uniform_filter1d(power, 41))
    lags, out = np.arange(8 * reach) / 4 - reach, {}
    for k in cross:
        ratio = (cross[k] - quiet_cross[k]) / clean
        ratio = ratio / np.sqrt(uniform_filter1d(np.abs(ratio) ** 2, 161)) * keep
        strength = np.abs(signal.hilbert(np.fft.irfft(np.pad(ratio, (0, 3 * points // 2)), 4 * points)[:8 * reach]))
        out[k] = strength / np.sqrt(np.mean(strength[lags < -200] ** 2))
    return lags, out


def first_peak(lags, strength, least=5.0, share=0.45):
    """Lag of the first peak that is clear of the noise and not dwarfed by what follows within 1.5 ms."""
    peaks = signal.find_peaks(strength, height=least, distance=8)[0]
    for p in peaks[(lags[peaks] > -190) & (lags[peaks] < 260)]:
        if strength[p] > share * strength[p:p + 280].max():
            return float(lags[p])
    return None
