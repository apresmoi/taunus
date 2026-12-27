"""Draws what the recordings show, for the findings in cars/1983-gt-coupe/inspection/recordings.json. In the website's colours."""
import json
from pathlib import Path

import numpy as np
from day import FILES, OUT, RATE, files
from scipy import signal
from scipy.signal import medfilt
import soundfile as sf

TARGET = Path(__file__).resolve().parents[2] / "inspection/recordings"
WIDE = 320  # pixels, as the panel that shows them
TEXT, QUIET, ACCENT, LINE = "#ededeb", "#b1b4b8", "#ff7f45", "#ffffff26"  # as in web/src/styles/base.css
TO_EXHAUST = 14 + 180 - 64  # degrees from the spark until that cylinder's exhaust valve opens: owner's manual 100, manual 13


def words(x, y, text, colour=QUIET, anchor="start", bold=False):
    return f'<text x="{x:.1f}" y="{y:.1f}" fill="{colour}" text-anchor="{anchor}"{" font-weight=\"600\"" if bold else ""}>{text}</text>'


def line(x, y, colour=ACCENT, width=1.6):
    """A line that breaks where there is no value."""
    path, pen = "", "M"
    for one, other in zip(x, y):
        if not np.isfinite(other):
            pen = "M"
            continue
        path += f"{pen}{one:.1f} {other:.1f}"
        pen = "L"
    return f'<path d="{path}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linejoin="round"/>'


def rule(y, left=0, colour=LINE):
    return f'<line x1="{left}" x2="{WIDE}" y1="{y:.1f}" y2="{y:.1f}" stroke="{colour}"/>'


def save(name, high, *shapes):
    TARGET.mkdir(exist_ok=True)
    (TARGET / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDE} {high}" font-family="system-ui, sans-serif" font-size="11">\n' + "\n".join(shapes) + "\n</svg>\n"
    )


def loudness(video, start, end):
    """Of the microphone that stayed, in dB, a hundred times a second."""
    _, [(path, clock), _] = files(video)
    first = round((start - clock["start"]) * RATE / (1 + clock["drift"]))
    sound = sf.read(path, start=first, frames=round((end - start) * RATE), dtype="float32")[0]
    sound = signal.sosfiltfilt(signal.butter(3, [300, 6000], "bandpass", fs=RATE, output="sos"), sound)
    power = 10 * np.log10((sound[: len(sound) // 480 * 480].reshape(-1, 480) ** 2).mean(1) + 1e-12)
    return signal.sosfiltfilt(signal.butter(2, 18, fs=100, output="sos"), power)


def vacuum(video, start, end, step):
    """In inHg at even times, and none where the needle can't be seen."""
    frames = json.loads((OUT / f"gauge_{list(FILES)[video - 1][-6:]}.json").read_text())["frames"]
    times, values = np.array([[time, np.nan if value is None else value] for time, value, _ in frames], float).T
    even = np.arange(start, end, step)
    found = np.full(len(even), np.nan)
    for i, time in enumerate(even):
        near = values[(abs(times - time) <= step / 2) & np.isfinite(values)]
        if len(near):
            found[i] = np.median(near)
    return even, found


def speed(video, start, end):
    """Rpm from the phone's sound."""
    stretches = json.loads((OUT / f"gauge_rpm_{list(FILES)[video - 1][-6:]}.json").read_text())["rpm"]
    times, values = np.hstack([np.array(stretch, float) for stretch in stretches])
    mine = (times >= start) & (times <= end)
    return times[mine], values[mine]


def starter():
    shapes, seconds, high = [], 3.8, 66
    for row, (name, more, start, turns, runs) in enumerate([
        ("First start of the day", "about 40 rpm", 45.4, [0.51, 1.24, 1.93, 2.70], 3.4),
        ("Again, ten seconds later", "about 400 rpm", 55.7, None, 1.45),
    ]):
        top = 18 + row * 98
        level = loudness(1, start, start + seconds)
        x, y = np.arange(len(level)) / 100 / seconds * WIDE, top + high - np.clip((level + 60) / 48, 0, 1) * high
        if turns is None:
            peaks = signal.find_peaks(level, prominence=2)[0] / 100
            turns = peaks[(peaks > 0.4) & (peaks < runs - 0.1)]
        shapes += [
            words(0, top - 6, name, TEXT, bold=True) + words(WIDE, top - 6, more, anchor="end"),
            f'<rect x="{runs / seconds * WIDE:.1f}" y="{top}" width="{WIDE - runs / seconds * WIDE:.1f}" height="{high}" fill="#ffffff14"/>',
            line(x, y, QUIET, 1.3), rule(top + high),
            *(f'<circle cx="{turn / seconds * WIDE:.1f}" cy="{y[round(turn * 100)]:.1f}" r="3.6" fill="{ACCENT}"/>' for turn in turns),
            words(WIDE - 4, top + high - 5, "it runs", anchor="end"),
        ]
    ticks = [words(max(second / seconds * WIDE, 0.5), 198, f"{second} s", anchor="middle" if second else "start") for second in range(4)]
    save("starter-labours", 224, *shapes, *ticks, f'<circle cx="4" cy="215" r="3.6" fill="{ACCENT}"/>', words(13, 219, "a piston gets over the top"))


def idle():
    start, end, left = 374.5, 391, 30
    across = lambda time: left + (time - start) / (end - start) * (WIDE - left)
    top, high = 20, 96
    up = lambda value: top + high - (value - 8) / 11 * high
    times, values = vacuum(4, start, end, 0.1)
    shapes = [words(0, 10, "Vacuum, inHg", TEXT, bold=True), f'<rect x="{left}" y="{up(18):.1f}" width="{WIDE - left}" height="{up(16) - up(18):.1f}" fill="#7fd99a40"/>', words(WIDE - 4, up(17) + 4, "as it should be", anchor="end")]
    for value in (10, 15):
        shapes += [rule(up(value), left), words(left - 6, up(value) + 4, value, anchor="end")]
    shapes.append(line(across(times), up(np.r_[values[:2], medfilt(values, 5)[2:-2], values[-2:]])))
    top2, high2 = 142, 58
    up2 = lambda value: top2 + high2 - (value - 600) / 400 * high2
    shapes.append(words(0, 132, "Speed, rpm", TEXT, bold=True))
    for value in (700, 900):
        shapes += [rule(up2(value), left), words(left - 6, up2(value) + 4, value, anchor="end")]
    times, values = speed(4, start, end)
    shapes.append(line(across(times), up2(values)))
    save("idle-vacuum-low", 218, *shapes, *(words(across(time), 214, f"{time // 60}:{time % 60:02d}", anchor="middle") for time in (375, 380, 385, 390)))


def cold():
    start, end, left = 42, 182, 22
    across = lambda time: left + (time - start) / (end - start) * (WIDE - left)
    top, high = 34, 100
    up = lambda value: top + high - value / 24 * high
    times, values = vacuum(1, start, end, 0.2)
    shapes = [words(0, 10, "Vacuum in the first video, inHg", TEXT, bold=True)]
    for value in (0, 10, 20):
        shapes += [rule(up(value), left), words(left - 6, up(value) + 4, value, anchor="end")]
    shapes.append(line(across(times), up(values), QUIET, 1.2))
    for time in (53.2, 79.7, 142, 176.4):
        shapes += [f'<line x1="{across(time):.1f}" x2="{across(time):.1f}" y1="{top - 6}" y2="{up(0):.1f}" stroke="{ACCENT}" stroke-width="1.5"/>', words(across(time), top - 10, "died", ACCENT, "middle")]
    save("dies-when-cold", 154, *shapes, *(words(across(time), 150, f"{time // 60}:{time % 60:02d}", anchor="middle") for time in (60, 90, 120, 150)))


def hiss():
    heard = json.loads((OUT / "noise.json").read_text())["spark"]["runs"]["4-278"]
    loud, first = np.array(heard["cycle"]), heard["spark"]
    top, high, before = 40, 84, 28
    across = lambda angle: (angle - first + before) / 720 * WIDE
    angles = np.arange(first - before, first - before + 720)
    level = np.interp(angles % 720, np.arange(len(loud) + 1) * 2, np.r_[loud, loud[0]])
    up = top + high - (level - level.min()) / np.ptp(level) * high
    shapes = [words(0, 10, "Hiss beside the exhaust pipes", TEXT, bold=True), words(0, 25, "Two turns of the idling engine", QUIET)]
    for spark in first + np.arange(4) * 180:
        x = across(spark)
        shapes.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{top + high}" stroke="{TEXT}" stroke-opacity=".55"/><path d="M{x - 4:.1f} {top - 8}h8l-4 7z" fill="{TEXT}"/>')
    x = across(first + TO_EXHAUST)
    shapes += [
        f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{top + high}" stroke="{QUIET}" stroke-dasharray="3 3"/>',
        rule(top + high), line(across(angles), up, width=2),
        *(words(across(first + time / heard["msPerDegree"]), top + high + 15, f"{time} ms", anchor="middle") for time in (0, 50, 100)),
        f'<path d="M0 {top + high + 29}h8l-4 7z" fill="{TEXT}"/>', words(14, top + high + 37, "a spark"),
        f'<line x1="4" x2="4" y1="{top + high + 44}" y2="{top + high + 56}" stroke="{QUIET}" stroke-dasharray="3 3"/>',
        words(14, top + high + 54, "exhaust valve opens: a leaky joint would start here"),
    ]
    save("hiss-with-spark", top + high + 60, *shapes)


def clatter():
    heard = json.loads((OUT / "noise.json").read_text())["beat"]
    first, last, top, high = 0.62, 1.38, 58, 92
    beats = np.array(heard["perTurn"])
    mine = (beats >= first) & (beats <= last)
    strong = np.array(heard["curves"]["start-clatter"])[mine]
    across = lambda beat: (beat - first) / (last - first) * WIDE
    up = lambda value: top + high - (value - strong.min()) / np.ptp(strong) * high
    shapes = [words(0, 10, "Clatter after starting", TEXT, bold=True), words(0, 25, "Beats per turn of the engine", QUIET)]
    for name, turns in (("steering pump", heard["turns"]["steering pump"]), ("A/C compressor", heard["turns"]["compressor"])):
        x = across(turns)
        shapes += [f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top + 14}" y2="{top + high}" stroke="{QUIET}" stroke-dasharray="3 3"/>', words(x, top + 8, name, anchor="middle")]
    shapes += [
        words(across(1), top - 8, "once per turn", ACCENT, "middle", bold=True),
        rule(top + high), line(across(beats[mine]), up(strong), width=2),
        *(words(across(value), top + high + 15, f"{value:g}", anchor="middle") for value in (0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.3)),
    ]
    save("starter-lets-go-late", top + high + 22, *shapes)


if __name__ == "__main__":
    starter()
    idle()
    cold()
    hiss()
    clatter()
