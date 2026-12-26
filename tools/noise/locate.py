"""Find out where the noises of a running engine come from, using microphones at known positions.

Usage: python locate.py config.json

Sound needs 3 ms per metre, so every noise reaches the microphones at slightly different moments, and those differences
give its position. Separate recorders have separate clocks. Clicks made at known spots reveal how far these are apart.

The config lists the recordings with their microphone positions, the known clicks (if any) and the noises to place.
README.md explains every field. Results go to the config's `output` folder:
  noise.json     clocks, how far off the known clicks were placed, engine speed, and one entry per noise
  <id>.heat      one byte per vertex of the 3D model: how well that point explains the noise
  <id>.m4a       a short excerpt, filtered so that the noise stands out (left mic in the left ear)
"""
import json
import shutil
import struct
import subprocess
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.spatial.transform import Rotation

from geometry import best_misfit, clock_from_pairs, grid, log_likelihood, solve_clocks, summarise
from rhythm import burst_onsets, engine_cycle, engine_speed, hissing_burst, repeated_sound, running_spans
from sound import align, arrivals, band, find_trains, load, train_delays

SPEED_OF_SOUND = 346.0        # m/s at 25 degrees


# ---------------------------------------------------------------- the 3D model

def read_model(path):
    """Vertices of a .glb in the file's own order, in world coordinates, and its triangles."""
    data = Path(path).read_bytes()
    size = struct.unpack("<I", data[12:16])[0]
    info, blob = json.loads(data[20:20 + size]), data[28 + size:]

    def read(index):
        a = info["accessors"][index]
        view = info["bufferViews"][a["bufferView"]]
        kind = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
        width = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(blob, kind, a["count"] * width, start).reshape(-1, width)

    vertices, triangles, seen = [], [], 0
    for node in info["nodes"]:
        if "mesh" not in node:
            continue
        turn = Rotation.from_quat(node.get("rotation", [0, 0, 0, 1])).as_matrix()
        for part in info["meshes"][node["mesh"]]["primitives"]:
            v = read(part["attributes"]["POSITION"]).astype(float) * node.get("scale", [1, 1, 1])
            vertices.append(v @ turn.T + node.get("translation", [0, 0, 0]))
            triangles.append(read(part["indices"]).reshape(-1, 3).astype(int) + seen)
            seen += len(v)
    return np.concatenate(vertices), np.concatenate(triangles)


class Model:
    """The engine bay's surface with its named parts."""

    def __init__(self, path, parts):
        self.vertices, triangles = read_model(path)
        corners = self.vertices[triangles]
        area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) / 2
        self.area = np.bincount(triangles.ravel(), np.repeat(area / 3, 3), len(self.vertices))
        self.names, self.part = [], np.full(len(self.vertices), -1)
        if parts:
            known = np.load(parts, allow_pickle=True)
            self.names, label = [str(n) for n in known["names"]], known["labels"]
            for i in range(len(self.names)):
                self.part[triangles[label == i].ravel()] = i

    def rank_parts(self, logs, least=0.05):
        """How well the best spot on each part explains the sound, relative to the best spot anywhere (0-1)."""
        p, rows = np.exp(logs), []
        total = (p * self.area).sum()
        for i, name in enumerate(self.names):
            on = self.part == i
            if on.any():
                rows.append({"name": name, "score": round(float(np.quantile(p[on], 0.98)), 2),
                             "share": round(float((p * self.area)[on].sum() / total), 3)})
        return sorted((r for r in rows if r["score"] >= least), key=lambda r: -r["score"])


# ---------------------------------------------------------------- clocks

def match_references(mics, master, references, trains, **solving):
    """Decide which group of clicks belongs to which known spot. Both are in order of time; extra or missing groups are allowed."""
    if all("time" in r for r in references):
        pairs = [(r, min(trains, key=lambda t: abs(t[0][0] - r["time"]))) for r in references if trains]
        return [(r, t) for r, t in pairs if abs(t[0][0] - r["time"]) < 6]
    n, best = min(len(trains), len(references)), None
    for some in combinations(range(len(trains)), n):
        for which in combinations(range(len(references)), n):
            spots = [(references[j], trains[i]) for i, j in zip(some, which)]
            misfit = solve_clocks(mics, master, as_spots(spots), **solving).misfit
            if best is None or misfit < best[0]:
                best = misfit, spots
    return best[1] if best else []


def as_spots(matched):
    return [{"name": r["name"], "position": r["position"], "time": t[len(t) // 2][0], "delays": train_delays(t)} for r, t in matched]


def clocks_from_clicks(config, mics, master, model, report):
    """Solve the clocks from the known clicks, then check: place every spot using only the other ones."""
    solving = {"per_unit": report["samplesPerUnit"], "per_unit_error": config.get("scale_error", 0.03),
               "drift_errors": {n: r.get("drift_error", 0.0) for n, r in config["recorders"].items()}}
    clicks = config.get("clicks", {})
    window = clicks.get("between", [mics[0].origin, mics[0].origin + len(mics[0].samples) / mics[0].rate])
    trains = find_trains(mics, *window, samples_per_unit=report["samplesPerUnit"], count=clicks.get("count", 5))
    print(f"Found {len(trains)} groups of clicks at", [round(float(t[0][0]), 1) for t in trains])
    matched = match_references(mics, master, config["references"], trains, **solving)
    if len(matched) < 2:
        raise SystemExit("Too few click groups found. Give each reference a `time` (seconds in the master recording).")
    spots = as_spots(matched)
    clock = solve_clocks(mics, master, spots, **solving)
    print(f"Clock offsets (samples): { {k: round(float(v), 1) for k, v in clock.shifts().items()} }, misfit {clock.misfit:.2f}")
    for name in {m.recorder for m in mics}:                            # which end of the phone is which channel is easily mixed up
        pair = [m for m in mics if m.recorder == name]
        if len(pair) == 2:
            pair[0].position, pair[1].position = pair[1].position, pair[0].position
            swapped = solve_clocks(mics, master, spots, **solving).misfit
            pair[0].position, pair[1].position = pair[1].position, pair[0].position
            if swapped < 0.5 * clock.misfit:
                report["warning"] = f"The clicks fit much better with the two channels of '{name}' swapped. Exchange their positions in the config."
                print("WARNING:", report["warning"])
    ends = np.concatenate([model.vertices, [m.position for m in mics]])
    room, scale = grid(ends.min(0) - 0.15, ends.max(0) + 0.15, 0.03), report["metresPerUnit"]
    checks = []
    for i, (spot, (_, train)) in enumerate(zip(spots, matched)):
        row = {"name": spot["name"], "time": round(float(train[0][0]), 2), "clicks": len(train), "leftoverSamples": clock.leftovers[spot["name"]]}
        if len(spots) >= 3:
            others, truth = solve_clocks(mics, master, spots[:i] + spots[i + 1:], **solving).at(spot["time"]), np.array(spot["position"])
            free = log_likelihood(room, spot["delays"], mics, [others])
            skin = log_likelihood(model.vertices, spot["delays"], mics, [others])
            centre, spread = summarise(room, free)
            off = lambda point: round(100 * scale * float(np.linalg.norm(point - truth)), 1)
            touches = np.linalg.norm(model.vertices - truth, axis=1).min() < 0.15        # the phone hangs in the air
            surface = off(model.vertices[skin.argmax()]) if touches else None
            row["placedFromTheOthers"] = {
                "offByCm": off(centre), "offByCmOnSurface": surface,
                "offByCmLeftRight": round(100 * scale * float(centre[0] - truth[0]), 1),
                "expectedErrorCm": [round(100 * scale * float(s), 1) for s in spread]}
            print(f"  {spot['name']}: placed {off(centre)} cm off using only the other clicks "
                  f"({abs(row['placedFromTheOthers']['offByCmLeftRight'])} cm left-right)" + (f", {surface} cm if it must lie on a surface" if touches else ""))
        checks.append(row)
    report["checks"], report["clockMisfit"] = checks, round(clock.misfit, 2)
    return [clock]


def clocks_from_config(config, mics, master, per_unit):
    """Clock offsets that were estimated elsewhere, possibly as several scenarios with weights."""
    recorders = list(dict.fromkeys(m.recorder for m in mics))
    error = per_unit * config.get("scale_error", 0.03)
    if "clock_offsets" not in config:
        print("No reference clicks and no known offsets: positions will be undetermined.")
        wide = [{"later": r, "than": master, "samples": 0, "error": 300} for r in recorders if r != master]
        return [clock_from_pairs(recorders, master, wide, per_unit, error)]
    return [clock_from_pairs(recorders, master, s["pairs"], per_unit, error, s.get("weight", 1.0)) for s in config["clock_offsets"]]


# ---------------------------------------------------------------- one noise

def measure(noise, mics, cycle, shifts):
    """Arrival times of a noise in each mic, {mic: (samples, error)}, clock offsets included. Empty if it cannot be timed."""
    how, by_name = noise.get("how", "none"), {m.name: m for m in mics}
    details = {}
    if how == "given":                                                 # read off by hand, clock offsets already removed
        return {k: (v + shifts.get(by_name[k].recorder, 0.0), e) for k, (v, e) in noise["delays"].items()}, details
    if how == "single":
        rows = [arrivals(mics, t, noise.get("reach", 0.012), shifts, low=noise.get("low", 1500)) for t in noise["times"]]
        rows = [r for r in rows if len(r) >= 2]
        delays = {k: [v[0], max(v[1], 4.0)] for k, v in train_delays(list(enumerate(rows))).items()} if len(rows) > 1 else \
                 {k: [v[0], 4.0 if v[1] > 25 else 9.0] for k, v in (rows[0] if rows else {}).items()}
    elif how == "knock":
        for step in (0, -12, 12, -24):                                   # the angle only needs to be roughly right
            moments = cycle.moments(noise["angle"] + step, noise["spans"])
            delays, _, likeness = repeated_sound(mics, moments, noise["band"], shifts, window=noise.get("window", (-0.004, 0.007)))
            if len(delays) == len(mics):
                break
        details = {"repetitions": len(moments), "alike": {k: round(v, 2) for k, v in likeness.items()}}
    elif how == "hiss":
        reference = by_name[noise["reference"]]
        moments = np.concatenate([cycle.moments(a, noise["spans"]) for a in np.atleast_1d(noise["angle"])])
        onsets = burst_onsets(reference, moments, noise["band"], shifts.get(reference.recorder, 0.0), rise=noise.get("rise", 3.0))
        if len(onsets) < 10:
            return {}, details
        onsets = onsets[onsets[:, 1] > np.quantile(onsets[:, 1], 0.3), 0]
        delays = hissing_burst(mics, reference, onsets, shifts)
        details = {"repetitions": len(onsets)}
    else:
        return {}, details
    return {k: (v[0] + shifts.get(by_name[k].recorder, 0.0), v[1]) for k, v in delays.items()}, details


def widen(points, delays, mics, clocks):
    """Enlarge the timing errors if no point of the model explains all arrival times within them."""
    spare = max(len(delays) - 1, 1)
    factor = np.sqrt(max(best_misfit(points, delays, mics, clocks[0]) / spare, 1.0))
    return {k: (v, e * factor) for k, (v, e) in delays.items()}, float(factor)


def excerpt(noise, mics, listen, shifts, cycle, target):
    """Stereo excerpt: the noise's own frequency band, with everything between its repetitions turned down."""
    plan = noise.get("excerpt")
    if not plan:
        return None
    rate, pieces = mics[0].rate, []
    ears = [next(m for m in mics if m.name == n) for n in listen]
    for a, b in plan["spans"]:
        x = np.stack([m.cut(a - 0.1, b + 0.1, shifts.get(m.recorder, 0.0)) for m in ears], 1)
        x = np.stack([band(c, *plan["band"], rate) for c in x.T], 1)[int(0.1 * rate):-int(0.1 * rate)]
        if plan.get("gate") and cycle:
            gain, t = np.full(len(x), 10 ** (-plan["gate"] / 20)), a + np.arange(len(x)) / rate
            for angle in np.atleast_1d(noise["angle"]):
                for m in cycle.moments(angle, [(a, b)]):
                    gain[(t > m + plan["open"][0]) & (t < m + plan["open"][1])] = 1
            x *= np.convolve(np.pad(gain, 96, mode="edge"), np.hanning(193) / np.hanning(193).sum(), "valid")[:, None]
        fade = np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1]) / (0.02 * rate))
        pieces += [x * fade[:, None], np.zeros((int(plan.get("pause", 0) * rate), 2))] * plan.get("times", 1)
    x = np.concatenate(pieces)
    loud = np.quantile(np.abs(x), 0.9995)
    x = np.tanh(1.2 * x / loud) * 0.8
    wav = target.with_suffix(".wav")
    sf.write(wav, x, rate)
    if shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-c:a", "aac", "-b:a", "160k", target.with_suffix(".m4a")], check=True)
        wav.unlink()
        return target.with_suffix(".m4a").name
    return wav.name


def place(noise, mics, clocks, model, scale, delays):
    """Position probability of one noise over the model's surface."""
    if len(delays) < 2:
        return np.zeros(len(model.vertices)), {"determined": "not at all"}, 1.0
    delays, factor = widen(model.vertices, delays, mics, clocks)
    logs = log_likelihood(model.vertices, delays, mics, clocks)
    centre, spread = summarise(model.vertices, logs, model.area)
    p = np.exp(logs) * model.area
    order = np.argsort(-logs)
    x = np.sort(model.vertices[:, 0])
    sides = np.argsort(model.vertices[:, 0])
    share = np.cumsum(p[sides]) / p.sum()
    left, middle, right = (float(x[np.searchsorted(share, q)]) for q in (0.16, 0.5, 0.84))
    area68 = float(model.area[order][np.cumsum(p[order]) <= 0.68 * p.sum()].sum() / model.area.sum())
    return logs, {
        "leftRight": {"x": round(middle, 3), "from": round(left, 3), "to": round(right, 3),
                      "cmFromMiddle": round(100 * scale * middle), "uncertaintyCm": round(50 * scale * (right - left), 1)},
        "centre": centre.round(3).tolist(), "spreadCm": (100 * scale * spread).round(1).tolist(),
        "bestPoint": model.vertices[order[0]].round(3).tolist(), "surfaceShare68": round(area68, 3),
        "timingErrorFactor": round(factor, 2)}, area68


def main(path):
    path = Path(path).resolve()
    config, base = json.loads(path.read_text()), path.parent
    output = (base / config["output"]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    master = config.get("master") or next(iter(config["recorders"]))
    model = Model(base / config["model"], base / config["parts"] if config.get("parts") else None)
    align(config["recorders"], master, base)
    mics = load(config["recorders"], base)
    scale = config["metres_per_unit"]
    per_unit = scale / config.get("speed_of_sound", SPEED_OF_SOUND) * mics[0].rate
    report = {"model": Path(config["model"]).name, "vertices": len(model.vertices), "metresPerUnit": scale, "samplesPerUnit": round(per_unit, 2)}
    if config.get("references"):
        clocks = clocks_from_clicks(config, mics, master, model, report)
    else:
        clocks = clocks_from_config(config, mics, master, per_unit)
    if any(clocks[0].drifts.values()):                                 # the clicks also showed how fast the clocks drift apart
        for name, d in clocks[0].drifts.items():
            r = config["recorders"][name]
            r["start"] -= d * (clocks[0].middle - r.get("drift_zero", 0.0))
            r["drift"] = r.get("drift", 0.0) + d
        mics = load(config["recorders"], base)
        clocks[0].drifts = {}
    shifts = clocks[0].shifts()
    report["recorders"] = {n: {k: round(r[k], 4) for k in ("start", "drift", "drift_zero") if k in r} for n, r in config["recorders"].items()}
    report["clockOffsets"] = {r: {"samples": round(float(o), 1), "error": round(clocks[0].error(r, master), 1)}
                              for r, o in shifts.items() if r != master}

    cycle = None
    engine = config.get("engine")
    if engine:
        spans = engine.get("running") or running_spans(mics, mics[0].origin, mics[0].origin + len(mics[0].samples) / mics[0].rate)
        speed = engine_speed(mics, min(a for a, _ in spans) - 0.5, max(b for _, b in spans) + 0.5, engine["calm"], engine.get("idle_rpm", (600, 1200)))
        cycle, _ = engine_cycle(mics, spans, speed, shifts, engine["calm"])
        t = np.arange(spans[0][0], spans[-1][1], 0.1)
        rpm = cycle.rpm(t)
        report["engineSpeed"] = {"from": round(float(t[0]), 1), "step": 0.1, "rpm": [None if np.isnan(v) else int(round(v)) for v in rpm]}
        print("Engine speed, rpm (5%, median, 95%):", np.nanpercentile(rpm, [5, 50, 95]).round())

    report.update({k: config[k] for k in ("notes", "otherSounds") if k in config})
    report["noises"] = []
    for noise in config.get("noises", []):
        delays, details = measure(noise, mics, cycle, shifts)
        logs, position, area68 = place(noise, mics, clocks, model, scale, delays)
        peak = 255 * np.clip(1.1 - 1.3 * area68, 0.15, 1.0)              # the vaguer the position, the paler the map
        (np.exp(logs) * peak).round().astype("uint8").tofile(output / f"{noise['id']}.heat")
        entry = {k: noise[k] for k in ("id", "name", "description", "sound", "times", "evidence", "candidates", "wouldConfirm") if k in noise}
        entry.update(position=position, heat=f"{noise['id']}.heat", parts=model.rank_parts(logs)[:8] if len(delays) > 1 else [],
                     arrivals={k: [round(float(v[0]), 1), round(float(v[1]), 1)] for k, v in delays.items()}, **details)
        audio = excerpt(noise, mics, config["listen"], shifts, cycle, output / noise["id"])
        if audio:
            entry["audio"] = audio
        report["noises"].append(entry)
        side = position.get("leftRight")
        print(f"{noise['id']}: " + (f"x = {side['x']} ({side['from']} to {side['to']}), " if side else "position unknown, ")
              + ", ".join(f"{p['name']} {p['score']}" for p in entry["parts"][:4]))
    (output / "noise.json").write_text(json.dumps(report, indent=1))
    return report, clocks, mics, model


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
