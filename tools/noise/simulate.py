"""Test locate.py on a made-up recording whose truth is known.

Usage: python simulate.py <work-folder> [--clicks-only] [seed ...]

Builds three separate recordings (left mic, right mic, stereo phone) of an engine bay: clicks at known spots, footsteps and
a bird in between, then a running engine with three hidden noises. It adds what makes the real thing hard: clocks that start
apart and drift, echoes from the hood, fenders, firewall and ground, a long reverberation tail, parts that block the direct
sound, background noise, a model scale that is 2% off and positions that are 1 cm off. Then it runs locate.py and compares.
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

import locate
from sound import to_shared_clock

RATE = 48000
SCALE, TRUE_SCALE = 0.62, 0.632
HERE = Path(__file__).resolve().parent
MICS = {"left": (-0.948, 0.754, -0.338), "right": (0.929, 0.765, -0.154),
        "phone bottom": (-0.347, 1.586, 0.421), "phone top": (-0.093, 1.644, 0.462)}
SPOTS = {"left mic": (-0.91, 0.76, -0.34), "right mic": (0.89, 0.77, -0.15), "phone": (-0.20, 1.60, 0.49),
         "air filter bolt": (0.078, 0.825, -0.027), "radiator cap": (0.041, 0.750, 0.648)}
HIDDEN = {"hiss": (-0.42, 0.45, 0.02), "knock": (0.02, 0.62, 0.20), "intake": (0.30, 0.62, 0.02)}
WALLS = [(0, -1.07, 0.55), (0, 1.07, 0.55), (2, -0.87, 0.6), (2, 0.87, 0.35), (1, -0.75, 0.5)]   # axis, position, reflection
HOOD = np.array([0.0, 1.9, -0.3]), np.array([0.0, -0.80, 0.60]), 0.75                                     # point, normal, reflection


def response(source, mic, rng, blocked=0.0, detour=0.0):
    """What one mic hears of a sharp click: direct sound, first and second echoes, then a tail. In true samples."""
    per_unit = TRUE_SCALE / 347.5 * RATE
    images = [(np.array(source, float), 1.0)]
    for axis, wall, bounce in WALLS:
        for p, g in list(images)[:6]:
            q = p.copy()
            q[axis] = 2 * wall - q[axis]
            images.append((q, g * bounce))
    point, normal, bounce = HOOD
    for p, g in list(images)[:8]:
        images.append((p - 2 * ((p - point) @ normal) * normal, g * bounce))
    out, taps = np.zeros(9000), np.arange(-24, 25)
    for n, (p, g) in enumerate(images):
        far = np.linalg.norm(p - mic)
        delay = far * per_unit + (detour if n == 0 else rng.uniform(0, 3)) + 100
        gain = g / max(far, 0.03) * (10 ** (-blocked / 20) if n == 0 else rng.uniform(0.5, 1.0))
        i = int(delay)
        out[i + taps] += gain * np.sinc(taps - delay % 1) * np.hanning(51)[1:-1]
    start = int(np.linalg.norm(np.array(source) - mic) * per_unit) + 150
    tail = rng.normal(size=9000 - start) * np.exp(-np.arange(9000 - start) / 900) * 0.10
    out[start:] += tail
    return out


def click(rng):
    """Metal on metal: a snap and a few ringing tones."""
    t = np.arange(1500) / RATE
    tones = sum(rng.uniform(0.3, 1) * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / rng.uniform(0.0008, 0.003))
                for f in rng.uniform(2500, 13000, 5))
    tones[:3] += rng.normal(size=3) * 2
    return tones * 0.02


def world(rng, clicks_only):
    """Every mic's signal on the true time axis, plus the truth."""
    length = 52 if clicks_only else 125
    heard = {m: np.zeros(length * RATE, "float32") for m in MICS}
    true_mics = {m: np.array(p) + rng.normal(0, 0.006, 3) for m, p in MICS.items()}

    def play(sound, where, blocked=None):
        for m, p in true_mics.items():
            b, d = (blocked or {}).get(m, (0, 0))
            # Long sounds are laid down in blocks to save memory.
            ir = response(where, p, rng, b, d)
            busy = np.flatnonzero(np.abs(sound) > 0)
            a, z = busy[0], busy[-1] + 1
            for i in range(a, z, 20 * RATE):
                part = signal.oaconvolve(sound[i:min(i + 20 * RATE, z)], ir)
                stop = min(i - 100 + len(part), len(heard[m]))
                heard[m][i - 100:stop] += part[:stop - (i - 100)]

    times = {}
    t = 4.0 + rng.uniform(0, 1)
    for name, spot in SPOTS.items():
        track = np.zeros(length * RATE)
        times[name] = t
        for _ in range(5):
            c = click(rng) * rng.uniform(0.6, 1.5)
            i = int(t * RATE)
            track[i:i + len(c)] += c
            t += rng.uniform(0.8, 1.25)
        play(track, np.array(spot) + rng.normal(0, 0.004, 3), {"left": (9, 8)} if name == "radiator cap" else None)
        t += rng.uniform(3.0, 4.5)
    for _ in range(14):                                                # footsteps and small knocks around the car
        track = np.zeros(length * RATE)
        i = int(rng.uniform(2, 47) * RATE)
        n = int(rng.uniform(0.01, 0.05) * RATE)
        track[i:i + n] = signal.sosfilt(signal.butter(2, rng.uniform(800, 5000), "lowpass", fs=RATE, output="sos"), rng.normal(size=n)) * np.exp(-np.arange(n) / n * 4) * 0.05
        play(track, (rng.uniform(-3, 3), -0.7, rng.uniform(1, 4)))
    track = np.zeros(length * RATE)
    for t in rng.uniform(1, 48, 25):                                   # a bird
        n = int(0.08 * RATE)
        track[int(t * RATE):int(t * RATE) + n] = np.sin(2 * np.pi * np.cumsum(np.linspace(3500, 4600, n)) / RATE) * np.hanning(n) * 0.1
    play(track, (-9, 5, 7))

    truth = {"clicks": times}
    if not clicks_only:
        t = np.arange(length * RATE) / RATE
        wander = np.interp(t, np.arange(0, length + 1, 1.0), rng.normal(0, 12, length + 1).cumsum() * 0.35)
        rpm = 840 + np.clip(wander, -50, 50) + np.interp(t, [92, 94, 96, 97, 99, 101, 103, 105], [0, 900, 500, 1100, 300, 900, 100, 0])
        phase = np.cumsum(rpm / 120) / RATE
        on = (t > 54) & (t < 122)
        push = np.interp(t, [91, 93, 103, 106], [0, 1, 1, 0])
        angle = (phase % 1) * 720
        burst = lambda at, rise, fall: np.where((angle - at) % 720 < rise, ((angle - at) % 720) / rise, np.exp(-((angle - at) % 720 - rise) / fall))
        hum = sum(a * np.sin(2 * np.pi * phase * k) for k, a in ((2, 0.3), (4, 1.0), (6, 0.25), (8, 0.6), (12, 0.3), (16, 0.3)))
        play(on * hum * 0.12, (0.0, 0.3, 0.1))
        gas = lambda low, high: signal.sosfilt(signal.butter(3, [low, high], "bandpass", fs=RATE, output="sos"), rng.normal(size=len(t)))
        cycles = np.floor(phase)
        strength = rng.uniform(0.6, 1.5, int(cycles[-1]) + 2)[cycles.astype(int)]
        play(on * gas(4500, 21000) * burst(40, 35, 45) * strength * 0.10 * (1 - 0.6 * push), HIDDEN["hiss"], {"right": (8, 10), "phone top": (3, 3)})
        four = sum(burst(20 + 180 * k, 25, 40) for k in range(4))
        play(on * push * gas(2500, 18000) * four * 0.15, HIDDEN["intake"], {"left": (8, 9)})
        ring = np.zeros(len(t))
        shape = click(np.random.default_rng(5)) * np.exp(-np.arange(1500) / 200)
        shape = signal.sosfilt(signal.butter(2, [1500, 5000], "bandpass", fs=RATE, output="sos"), np.pad(shape, (0, 300)))
        for i in np.flatnonzero(np.diff(((angle - 385) % 720 < 360).astype(int)) == 1):
            if on[i]:
                ring[i:i + len(shape)] += shape * rng.uniform(0.7, 1.3)
        play(ring * 4, HIDDEN["knock"], {"left": (4, 4), "right": (4, 4)})
        for p in ((-0.2, 0.3, 0.3), (0.2, 0.2, -0.1), (0.0, 0.5, 0.5)):   # fan, belts and everything else
            play(on * gas(200, 16000) * 0.008 * (1 + push), p)
        truth["rpm"] = (t[::RATE // 10], rpm[::RATE // 10])
    for m in heard:
        rumble = signal.sosfilt(signal.butter(1, 400, "lowpass", fs=RATE, output="sos"), rng.normal(size=len(heard[m])))
        heard[m] += (rumble * 0.006 + rng.normal(size=len(heard[m])) * 0.0004).astype("float32")
    return heard, truth


def run(folder, seed, clicks_only):
    rng = np.random.default_rng(seed)
    folder = Path(folder) / f"seed-{seed}"
    folder.mkdir(parents=True, exist_ok=True)
    heard, truth = world(rng, clicks_only)
    clocks = {"left": (rng.uniform(0.2, 2.0), rng.uniform(-25, 25)), "right": (rng.uniform(0.2, 2.0), rng.uniform(-25, 25)), "phone": (2.5, rng.uniform(-25, 25))}
    tracks = {"left": ["left"], "right": ["right"], "phone": ["phone bottom", "phone top"]}
    seconds = len(heard["left"]) / RATE - 4
    for r, (begin, ppm) in clocks.items():                             # each recorder starts at its own time and runs at its own speed
        cut = [to_shared_clock(heard[m], RATE, begin * RATE, -ppm * 1e-6 * RATE, 0, 0, seconds) for m in tracks[r]]
        sf.write(folder / f"{r}.wav", np.clip(0.2 * np.stack(cut, 1), -1, 1), RATE, subtype="PCM_24")
    drifts = {r: round((ppm - clocks["phone"][1]) * 1e-6 * RATE, 4) for r, (_, ppm) in clocks.items()}
    (folder / "truth.json").write_text(json.dumps({"clocks": clocks, "drifts": drifts, "clicks": truth["clicks"], "hidden": HIDDEN}, indent=1))
    del heard, cut
    off = lambda p: [round(float(v), 4) for v in np.array(p) + rng.normal(0, 0.012, 3)]
    config = {
        "recorders": {"phone": {"file": "phone.wav", "channels": [{"name": "phone bottom", "position": MICS["phone bottom"]}, {"name": "phone top", "position": MICS["phone top"]}]},
                      "left": {"file": "left.wav", "position": MICS["left"]}, "right": {"file": "right.wav", "position": MICS["right"]}},
        "master": "phone", "listen": ["left", "right"], "metres_per_unit": SCALE, "scale_error": 0.03,
        "model": str(HERE.parents[1] / "web/public/cars/1983-gt-coupe/private/scan/engine-bay.glb"), "parts": str(HERE.parents[1] / "model/noise/parts.npz"), "output": "result",
        "clicks": {"count": 5, "between": [0, 48]}, "references": [{"name": n, "position": off(p)} for n, p in SPOTS.items()]}
    if not clicks_only:
        config["engine"] = {"running": [[52.0, 119.0]], "calm": [56.0, 86.0]}
        calm, busy = [[55.0, 87.0], [104.5, 118.0]], [[91.5, 100.0]]
        config["noises"] = [
            {"id": "hiss", "how": "hiss", "angle": 0, "reference": "left", "band": [6000, 20000], "spans": calm, "excerpt": {"spans": [[60, 63]], "band": [6000, 20000]}},
            {"id": "knock", "how": "knock", "angle": 335, "band": [1500, 5000], "spans": calm, "excerpt": {"spans": [[60, 63]], "band": [1500, 5000], "gate": 12, "open": [-0.004, 0.02]}},
            {"id": "intake", "how": "hiss", "angle": [160, 340, 520], "reference": "right", "band": [4000, 20000], "spans": busy}]
    (folder / "config.json").write_text(json.dumps(config, indent=1))
    report, found, _, model = locate.main(folder / "config.json")

    print(f"\n--- seed {seed}: compared with the truth")
    result = {"seed": seed, "checks": {c["name"]: c["placedFromTheOthers"] for c in report["checks"]}}
    index = lambda r, true_time: (true_time - clocks[r][0]) * RATE * (1 + clocks[r][1] * 1e-6)
    for r in ("left", "right"):
        errors = []
        for true_time in np.linspace(6, seconds - 2, 9):
            t = index("phone", true_time) / RATE
            guess = report["recorders"][r]["start"] + RATE * t + report["recorders"][r]["drift"] * (t - report["recorders"][r]["drift_zero"]) + report["clockOffsets"][r]["samples"]
            errors.append(guess - index(r, true_time))
        result[r] = [round(float(np.min(errors)), 1), round(float(np.max(errors)), 1)]
        print(f"{r} clock: off by {result[r][0]} to {result[r][1]} samples over the recording (claimed error {report['clockOffsets'][r]['error']})")
    print("scale found:", round(found[0].per_unit * 346 / RATE, 4), "m per unit (as the tool counts, truth", round(TRUE_SCALE * 346 / 347.5, 4), ")")
    if not clicks_only:
        t = np.arange(len(report["engineSpeed"]["rpm"])) * 0.1 + report["engineSpeed"]["from"]
        real = np.interp((t / (1 + clocks["phone"][1] * 1e-6)) + clocks["phone"][0], *truth["rpm"])
        gap = np.array([np.nan if v is None else v for v in report["engineSpeed"]["rpm"]]) - real
        result["rpm"] = [round(float(np.nanmedian(np.abs(gap))), 1), round(float(np.nanpercentile(np.abs(gap), 95)), 1)]
        print("engine speed error, rpm (median, 95%):", result["rpm"])
        for n in report["noises"]:
            p = n["position"]
            if "leftRight" not in p:
                print(n["id"], "could not be timed")
                continue
            real = np.array(HIDDEN[n["id"]])
            row = {"leftRightCm": round(100 * SCALE * (p["leftRight"]["x"] - real[0]), 1), "claimedCm": p["leftRight"]["uncertaintyCm"],
                   "bestPointCm": round(100 * SCALE * float(np.linalg.norm(np.array(p["bestPoint"]) - real)), 1), "spreadCm": p["spreadCm"]}
            result[n["id"]] = row
            print(f"{n['id']}: left-right off by {row['leftRightCm']} cm (claimed +-{row['claimedCm']}), best surface point {row['bestPointCm']} cm from the source, spread {row['spreadCm']}, arrivals {n['arrivals']}")
    return result


if __name__ == "__main__":
    words = [a for a in sys.argv[1:] if a != "--clicks-only"]
    if not words:
        sys.exit(__doc__)
    results = [run(words[0], int(s), "--clicks-only" in sys.argv) for s in (words[1:] or ["1"])]
    (Path(words[0]) / "summary.json").write_text(json.dumps(results, indent=1))
