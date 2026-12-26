"""Recordings on one shared clock, and the exact moment a sound first reaches each microphone.

First arrivals are used wherever possible: an echo always travels further than the direct sound,
so it can blur what follows but it cannot arrive before it.
"""
import hashlib
import json
import sys
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
from scipy.linalg import solve_toeplitz

sys.path.append(str(Path(__file__).resolve().parents[1]))
from places import AUDIO, ORIGINALS, PRIVATE, RESULTS


def recording(path):
    """Paths in a recording can start with a folder from places.py. Others are relative to the file."""
    folders = {"$AUDIO": AUDIO, "$ORIGINALS": ORIGINALS, "$PRIVATE": PRIVATE, "$RESULTS": RESULTS}

    def paths(row):
        for key in ("file", "model", "parts", "output"):
            if isinstance(row.get(key), str):
                folder, _, name = row[key].partition("/")
                if folder in folders:
                    row[key] = str(folders[folder] / name)
        return row

    return json.loads(path.read_text(), object_hook=paths)


SINC = 32          # half-length of the resampling filter
BLOCK = 4096       # the clock drifts far less than 0.1 sample within one block


@dataclass
class Mic:
    """One microphone. Several can share a recorder, and then they share its clock."""

    name: str
    recorder: str
    position: np.ndarray
    samples: np.ndarray    # on the shared clock, but for the recorder's unknown constant offset
    rate: int
    origin: float          # shared time of samples[0]

    def cut(self, start, end, shift=0.0):
        """Sound between two shared times. `shift` is this recorder's clock offset in samples."""
        first = int(round((start - self.origin) * self.rate + shift))
        out = np.zeros(int(round((end - start) * self.rate)))
        a, b = max(first, 0), min(first + len(out), len(self.samples))
        if b > a:
            out[a - first:b - first] = self.samples[a:b]
        return out


def to_shared_clock(samples, rate, start, drift, zero, t0, t1):
    """Resample a recording so that sample k was recorded at t0 + k / rate on the shared clock."""
    count = int((t1 - t0) * rate)
    out, taps = np.zeros(count, "float32"), np.arange(-SINC + 1, SINC + 1)
    for a in range(0, count, BLOCK):
        n = min(BLOCK, count - a)
        t = t0 + (a + n / 2) / rate
        where = start + rate * (t0 + a / rate) + drift * (t - zero)
        first, fraction = int(np.floor(where)), where % 1
        i, j = first - SINC + 1, first + n + SINC
        if i < 0 or j > len(samples):
            continue
        kernel = np.sinc(taps - fraction) * np.cos(np.pi * (taps - fraction) / (2 * SINC + 1)) ** 2
        out[a:a + n] = np.convolve(samples[i:j], kernel[::-1], "valid")[:n]
    return out


def audio_file(base, recorder):
    """Path of a recorder's sound. The sound of a video is unpacked once, into the temporary folder."""
    path = (Path(base) / recorder["file"]).resolve()
    if path.suffix.lower() in (".wav", ".flac", ".aif", ".aiff"):
        return str(path)
    stamp = hashlib.sha1(f"{path}{path.stat().st_mtime}".encode()).hexdigest()[:12]
    wav = Path(tempfile.gettempdir()) / f"noise-{stamp}.wav"
    if not wav.exists():
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path, "-vn", "-c:a", "pcm_s24le", wav], check=True)
    return str(wav)


def load(recorders, base="."):
    """Read every recorder. `start` is the sample at shared time 0, `drift` the surplus samples per second."""
    files = {name: sf.info(audio_file(base, r)) for name, r in recorders.items()}
    starts = {name: -r.get("start", 0) / files[name].samplerate for name, r in recorders.items()}
    t0 = min(starts.values())
    t1 = max(starts[n] + files[n].duration for n in files)
    mics = []
    for name, r in recorders.items():
        rate = files[name].samplerate
        channels = r.get("channels") or [{"name": name, "position": r["position"]}]
        for index, channel in enumerate(channels):
            raw = sf.read(audio_file(base, r), dtype="float32", always_2d=True)[0][:, channel.get("index", index)]
            clock = r.get("start", 0), r.get("drift", 0.0), r.get("drift_zero", 0.0)
            mics.append(Mic(channel["name"], name, np.array(channel["position"], float),
                            to_shared_clock(raw, rate, *clock, t0, t1), rate, t0))
    if len({m.rate for m in mics}) > 1:
        raise SystemExit("All recordings need the same sample rate. Convert them first.")
    return mics


def band(x, low, high, rate, order=4):
    high = min(high, 0.48 * rate)
    return signal.sosfiltfilt(signal.butter(order, [low, high], "bandpass", fs=rate, output="sos"), x)


def highpass(x, low, rate, order=2):
    return signal.sosfiltfilt(signal.butter(order, low, "highpass", fs=rate, output="sos"), x)


def level(x, width):
    """Running loudness in dB."""
    return 10 * np.log10(np.maximum(signal.oaconvolve(x ** 2, np.ones(width) / width, "same"), 1e-18))


def noise_filter(noise, order=32):
    """Filter that turns this background noise into plain hiss of strength 1.

    It only looks backwards in time, so it never smears a sound to before it started."""
    noise = noise - noise.mean()
    r = signal.correlate(noise, noise, "full", method="fft")[len(noise) - 1:len(noise) + order] / len(noise)
    if r[0] <= 0:
        return np.array([1.0])
    r[0] *= 1 + 1e-6
    taps = np.r_[1.0, -solve_toeplitz(r[:order], r[1:order + 1])]
    spread = np.std(signal.lfilter(taps, 1, noise)[order:])
    return taps / max(spread, 1e-12)


def first_arrival(x, begin, end, noise, floor=5.0, depth=30.0):
    """Index in x[begin:end] where a sound rises out of the noise, and how far it rises (in noise units).

    `noise` is the slice of x that holds only background. `depth` is how many dB below its peak a
    sound may start: enough for a direct sound that is weaker than its echoes, but not for a faint
    unrelated sound just before it. Returns (None, 0) if nothing stands out."""
    y = np.abs(signal.lfilter(noise_filter(x[noise]), 1, x))
    peak = y[begin:end].max()
    if peak < 1.6 * floor:
        return None, 0.0
    # Two samples above the threshold close together, so that a lone outlier does not count.
    over = np.flatnonzero(y[begin:end] > max(floor, peak * 10 ** (-depth / 20))) + begin
    near = np.flatnonzero(np.diff(over) <= 12)
    if len(near) == 0:
        return None, 0.0
    # Digital filters ring faintly before a loud click. A quarter of the first wave's own height is past that.
    crossing = over[near[0]]
    first_wave = y[crossing:crossing + 25]
    return int(crossing + np.argmax(first_wave >= max(floor, first_wave.max() / 4))), float(peak)


def arrivals(mics, t, reach, shifts=None, low=1500, **options):
    """First arrival of one loud sound near shared time t in every mic: {mic: (samples after t, strength)}."""
    out = {}
    for m in mics:
        rate, pad = m.rate, 0.11
        x = m.cut(t - reach - pad, t + reach, (shifts or {}).get(m.recorder, 0.0))
        x = signal.sosfilt(signal.butter(2, low, "highpass", fs=rate, output="sos"), x)
        begin = int(pad * rate)
        i, strength = first_arrival(x, begin, len(x), slice(int(0.01 * rate), begin - 20), **options)
        if i is not None:
            out[m.name] = (i - (reach + pad) * rate, strength)
    return out


# ---------------------------------------------------------------- deliberate clicks

def find_clicks(mics, start, end, low=2500, high=16000, attack=9.0):
    """Shared times of all sharp sounds that several mics hear: a sudden jump in loudness after relative quiet."""
    rate = mics[0].rate
    step = rate // 4000
    total = None
    for m in mics:
        jumps = []
        for a in np.arange(start, end, 20.0):
            b = min(a + 20.0, end)
            x = band(m.cut(a - 0.1, b + 0.1), low, high, rate)
            loud = level(x, rate // 1000)[::step]
            back = int(0.045 * rate / step)
            before = np.array(np.lib.stride_tricks.sliding_window_view(np.r_[np.full(back, loud[0]), loud], back).max(1))[:len(loud)]
            shifted = np.roll(before, int(0.002 * rate / step))       # what was there until 2 ms ago
            pad = int(0.1 * rate / step)
            jumps.append(np.clip(loud - shifted, 0, 30)[pad:pad + int(round((b - a) * rate / step))])
        jump = np.concatenate(jumps)
        width = int(0.02 * rate / step)                                # clocks may still differ by a few ms
        jump = np.lib.stride_tricks.sliding_window_view(np.pad(jump, width, mode="edge"), 2 * width + 1).max(1)
        jump = np.where(jump >= attack, jump, 0)
        total = jump if total is None else total[:len(jump)] + jump[:len(total)]
    heard = signal.find_peaks(total, height=2 * attack, distance=int(0.2 * rate / step), plateau_size=1)[0]
    return start + heard * step / rate


def find_trains(mics, start, end, samples_per_unit, count=5, spacing=(0.45, 1.9), agree=14.0):
    """Groups of clicks made on one spot: evenly spread in time, and with the same delays between the mics.

    The equal delays are what tells them from footsteps, doors and birds."""
    clicks = []
    for t in find_clicks(mics, start, end):
        heard = arrivals(mics, t, 0.03)
        if len(heard) >= 2 and _possible(heard, mics, samples_per_unit) and _sudden(mics, t, heard):
            clicks.append((t, heard))

    def typical(members):
        """Median delays of a group, relative to the first mic that heard them all."""
        shared = [m.name for m in mics if all(m.name in clicks[i][1] for i in members)]
        return {k: np.median([clicks[i][1][k][0] - clicks[i][1][shared[0]][0] for i in members]) for k in shared}

    def fits(i, members):
        known = typical(members)
        shared = [k for k in known if k in clicks[i][1]]
        if len(shared) < 2:
            return False
        gaps = np.array([clicks[i][1][k][0] - known[k] for k in shared])
        return np.sum(np.abs(gaps - np.median(gaps)) <= agree) >= max(2, len(shared) - (len(shared) > 3))

    trains, free = [], set(range(len(clicks)))
    while True:
        best = None
        for i in sorted(free):
            members = [i]
            for j in sorted(k for k in free if k > i):
                gap = clicks[j][0] - clicks[members[-1]][0]
                usual = np.median(np.diff([clicks[k][0] for k in members])) if len(members) > 1 else None
                if gap > (3.3 * usual if usual else 2 * spacing[1]) or len(members) == count:
                    break
                if gap >= max(spacing[0], 0.5 * (usual or 0)) and fits(j, members):
                    members.append(j)
            tidy = np.ptp(np.diff([clicks[k][0] for k in members])) if len(members) > 2 else 9.0
            if best is None or (len(members), -tidy) > best[0]:
                best = (len(members), -tidy), members
        if best is None or best[0][0] < max(3, count - 2):
            break
        free -= set(best[1])
        trains.append([clicks[i] for i in best[1]])
    return sorted(trains, key=lambda t: t[0][0])


def _possible(heard, mics, samples_per_unit):
    """Two mics on one recorder share a clock, so their delay cannot exceed the time sound needs between them."""
    for i, a in enumerate(mics):
        for b in mics[i + 1:]:
            if a.recorder == b.recorder and a.name in heard and b.name in heard:
                if abs(heard[a.name][0] - heard[b.name][0]) > 1.15 * samples_per_unit * np.linalg.norm(a.position - b.position) + 6:
                    return False
    return True


def _sudden(mics, t, heard):
    """A click is over almost at once. A chirp or a voice swells and lasts."""
    m = max((m for m in mics if m.name in heard), key=lambda m: heard[m.name][1])
    begin, pad = t + heard[m.name][0] / m.rate, int(0.05 * m.rate)
    loud = level(band(m.cut(begin - 0.05, begin + 0.1), 1500, 20000, m.rate), m.rate // 2000)[pad:]
    return loud[:int(0.004 * m.rate)].max() > np.median(loud[int(0.008 * m.rate):int(0.04 * m.rate)]) + 10


def train_delays(train):
    """Typical arrival per mic over a train, relative to the mic that hears it best: {mic: (samples, error)}."""
    names = {k for _, heard in train for k in heard}
    best = max(names, key=lambda k: (sum(k in h for _, h in train), np.median([h[k][1] for _, h in train if k in h])))
    out = {}
    for k in names:
        gaps = np.array([h[k][0] - h[best][0] for _, h in train if k in h and best in h])
        if len(gaps) < 2:
            continue
        middle = np.median(gaps)
        scatter = 1.48 * np.median(np.abs(gaps - middle)) / np.sqrt(len(gaps))
        out[k] = (float(middle), float(np.hypot(2.0, scatter)))
    return out


# ---------------------------------------------------------------- lining up separate recordings

def align(recorders, master, base="."):
    """Fill in missing `start` and `drift` values by comparing every recording with the master's."""
    missing = [n for n, r in recorders.items() if n != master and "start" not in r]
    recorders[master].setdefault("start", 0)
    if not missing:
        return
    envelopes = {n: _envelope(audio_file(base, recorders[n]), recorders[n].get("channels", [{}])[0].get("index", 0))
                 for n in [master, *missing]}
    reference = envelopes[master]
    for n in missing:
        match = signal.correlate(envelopes[n], reference, "full", method="fft")
        frames = match.argmax() - (len(reference) - 1)
        rate = sf.info(audio_file(base, recorders[n])).samplerate
        recorders[n]["start"] = frames * rate / 100 + recorders[master]["start"]
    # The clocks run at slightly different speeds. A steady noise like the engine gives the same correlation pattern all
    # the time, so with the right drift the patterns add up, and with a wrong one they cancel.
    mics = load(recorders, base)
    first = {n: next(m for m in mics if m.recorder == n) for n in [master, *missing]}
    for n in missing:
        a, b = first[master], first[n]
        rate, size, reach = a.rate, a.rate // 2, 1600
        begin = max(-recorders[n]["start"], 0) / rate + 1
        end = min(_duration(base, recorders[master]), (_duration(base, recorders[n]) * rate - recorders[n]["start"]) / rate) - 1
        times = np.linspace(begin, end - 0.5, min(int(end - begin), 400))
        freq = np.fft.rfftfreq(2 * size, 1 / rate)
        keep = (freq > 700) & (freq < 9000)
        rows = []
        for t in times:
            x, y = (np.fft.rfft(m.cut(t, t + 0.5) * np.hanning(size), 2 * size) for m in (b, a))
            c = np.fft.irfft(x * np.conj(y) / (np.abs(x * y) + 1e-15) * keep)
            rows.append(np.r_[c[-reach:], c[:reach]])
        rows = np.array(rows)
        spectra, cycles, single = np.fft.rfft(rows, axis=1), np.fft.rfftfreq(2 * reach), (rows ** 2).sum(1).mean()
        middle = times.mean()

        def total(d):
            return np.fft.irfft((spectra * np.exp(2j * np.pi * np.outer(d * (times - middle), cycles))).mean(0))

        survives = lambda d: (total(d) ** 2).sum() / single              # 1 / len(times) if nothing adds up
        best = 0.0
        for width, step in ((4.0, 0.04), (0.06, 0.004)):
            best = max(np.arange(best - width, best + width + step / 2, step), key=survives)
        sure = survives(best) > max(6 / len(times), 2 * survives(best + 0.8), 2 * survives(best - 0.8))
        lump = np.convolve(total(best) ** 2, np.ones(330), "same")       # direct sound can only fill a window this wide
        recorders[n].update(start=float(recorders[n]["start"] + lump.argmax() - reach), drift=float(round(best, 4)) if sure else 0.0,
                            drift_zero=float(middle), drift_error=0.01 if sure else 1.0)


def _duration(base, recorder):
    return sf.info(audio_file(base, recorder)).duration


def _envelope(path, channel):
    """Loudness at 100 frames per second, relative to its surroundings."""
    info, out = sf.info(str(path)), []
    frame = info.samplerate // 100
    for block in sf.blocks(str(path), blocksize=frame * 3000, dtype="float32", always_2d=True):
        x = band(block[:, channel], 500, 8000, info.samplerate, 2)
        x = x[:len(x) // frame * frame].reshape(-1, frame)
        out.append(np.log(np.abs(x).mean(1) + 1e-6))
    loud = np.concatenate(out)
    return loud - signal.medfilt(loud, 101)
