"""Read the white needle on the Taunus vacuum gauge, one reading per video frame."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

# Crop after the phone's rotation. The second shot of the last film points much lower.
CROPS = {
    "202955": (1060, 494, 328, 248),
    "203414": (1030, 344, 634, 540),
    "204357": (886, 396, 340, 268),
    "205020": (846, "if(lt(t\\,163)\\,388\\,32)", 380, 276),
}

# Hands crossing the edge of the face can leave enough print for a misleading match.
HANDS = {
    "202955": [(25.1, 25.7), (28.9, 29.3), (30.8, 31.2)],
    "203414": [(12.85, 14.2), (17, 17.6), (19, 20), (20.9, 21.7), (73.7, 74.6), (75.6, 76.1)],
    "204357": [(4.9, 5.9), (7.2, 8.1), (10.1, 11), (12.3, 12.8), (14.7, 15.45), (357.5, 358.6), (374, 376.6)],
    "205020": [(4.2, 7.4), (8.8, 10), (11.7, 12.2), (12.8, 13.3), (14.3, 17.6),
               (52, 53.45), (56.75, 58.4), (82.3, 86.5), (87.8, 89), (149.65, 150.1)],
}

# Approximate positions of the ends of the horizontal and vertical radii of the
# printed circle, relative to its centre. Only used to find the face again.
VIEWS = {
    "202955": [(0, [-48, 24, -30, -42]), (90, [-44, 28, -36, -36]), (148, [-36, 38, -44, -26])],
    "203414": [(0, [-36, 38, -44, -26]), (60, [-34, 41, -46, -24])],
    "204357": [(0, [42, 22, -19, 38]), (38, [37, 20, -5, 35]), (42, [34, 20, -2, 34]),
               (49, [31, 22, 1, 33]), (54, [29, 22, 3, 31]), (356, [39, 24, -19, 35])],
    "205020": [(0, [39, 24, -19, 35]), (32, [38, 20, -5, 35]), (43, [33, 22, -5, 34]),
               (53, [46, 6, -9, 42]), (56, [44, 16, -14, 38]), (58, [41, 23, -21, 34]), (100, [39, 24, -17, 33]),
               (163, [43, -1, 9, 47]), (280, [42, 2, 7, 47])],
}

# From the two straightened faces, clockwise from the right, at 0, 5, ... 25 inHg.
MARKS = np.mean([[195.7, 158.3, 121.2, 84.1, 48.6, 12.5],
                 [195.5, 157.9, 120.9, 84.0, 48.8, 12.7]], axis=0)
Y, X = np.indices((160, 160)) - 80
R = np.hypot(X, Y)
PRINT = ((R < 70) & (R > 15) & ((abs(Y - X * .28) > 6) | (X > 44))).astype('uint8')


def face(folder):
    """Map the scale ellipse to a circle, then move the pivot to its centre while keeping it round."""
    photos = []
    for name, x, y, cx, cy, w, h, angle, px, py in [
        ("205914", 1035, 1985, 413, 439, 575, 586, 134, 429, 425),
        ("205916", 930, 1910, 405, 438, 564, 575, 137, 424, 424),
    ]:
        image = cv.imread(str(folder / f"20261226_{name}.jpg"), 0)
        if image is None:
            raise FileNotFoundError(f"Missing gauge photograph {name}")
        crop = cv.resize(image[y-850:y+850, x-850:x+850], (850, 850), interpolation=cv.INTER_AREA)
        a = np.deg2rad(angle)
        rot = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        ellipse = rot @ np.diag([w / 2, h / 2]) @ rot.T
        v = np.linalg.solve(ellipse, [px-cx, py-cy])
        z = np.sqrt(1 - v @ v)
        move = np.eye(3)
        move[:2, :2] = z * np.eye(2) + np.outer(v, v) / (1 + z)
        move[:2, 2] = move[2, :2] = v
        scale = np.eye(3)
        scale[:2, :2], scale[:2, 2] = ellipse, [cx, cy]
        grid = np.array([[1, 0, -320], [0, 1, -320], [0, 0, 220]])
        straight = cv.warpPerspective(crop, scale @ move @ grid, (640, 640), flags=cv.WARP_INVERSE_MAP | cv.INTER_LINEAR)
        photos.append(cv.resize(straight, (160, 160), interpolation=cv.INTER_AREA))
    return cv.addWeighted(photos[0], .5, photos[1], .5, 0)


def frames(video, crop):
    # The phone writes one packet per frame. Decode in display order, including short frames.
    pts = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                   "-show_entries", "packet=pts_time", "-of", "csv=p=0", video])
    times = sorted(float(line.split(b",")[0]) for line in pts.splitlines() if line)
    x, y, width, height = crop
    accel = ["-hwaccel", "videotoolbox"] if sys.platform == "darwin" else []
    args = ["ffmpeg", "-v", "error", *accel, "-i", video, "-an", "-vf", f"crop={width}:{height}:{x}:{y}",
            "-fps_mode", "passthrough", "-enc_time_base", "1:90000", "-pix_fmt", "gray", "-f", "rawvideo", "-"]
    with subprocess.Popen(args, stdout=subprocess.PIPE) as proc:
        try:
            for t in times:
                data = proc.stdout.read(width * height)
                if len(data) != width * height:
                    raise ValueError(f"Short video at {t}")
                yield t, np.frombuffer(data, np.uint8).reshape(height, width)
            if proc.stdout.read(1) or proc.wait():
                raise ValueError("Video and timestamps disagree")
        finally:
            if proc.poll() is None:
                proc.kill()


def detail(im):
    raw = im.astype('float32')
    return np.clip((raw - cv.GaussianBlur(raw, (0, 0), 4)) * 1.5 + 127, 0, 255).astype('uint8')


def warp(im, matrix):
    return cv.warpAffine(im, matrix, (160, 160), flags=cv.WARP_INVERSE_MAP | cv.INTER_LINEAR)


class Dial:
    def __init__(self, ref, views):
        self.ref = detail(ref)
        self.points = cv.goodFeaturesToTrack(self.ref, 120, .005, 7, mask=PRINT, blockSize=5)
        self.templates = []
        for start, radii in views:
            linear = np.reshape(radii, (2, 2)) / 55
            matrix = np.c_[linear, 75 - linear @ [80, 80]]
            template = cv.warpAffine(self.ref, matrix, (150, 150), borderValue=127)
            self.templates.append((start, matrix, cv.resize(template, (75, 75), interpolation=cv.INTER_AREA)))
        self.matrix = None

        # Once wedged against the leads the face keeps its slant. There are
        # too few pixels across the short axis for a free affine fit.
        self.lean = self.fixed([[24.6, 24.2], [3.5, 30.9]])
        self.rest = self.fixed([[26, 24], [1, 32]])

    def fixed(self, radii):
        linear = np.array(radii) / 55
        tilt = np.c_[linear, 65 - linear @ [80, 80]]
        patch = cv.warpAffine(self.ref, tilt, (130, 130)).astype('float32') - 127
        mask = cv.warpAffine(PRINT, tilt, (130, 130))
        return tilt, patch, mask

    def slanted(self, im, t):
        tilt, patch, mask = self.lean if t < 231.5 else self.rest
        minimum = .16 if t < 231.5 else .19
        region = detail(im[50:212, 136:296]).astype('float32') - 127
        scores = cv.matchTemplate(region, patch, cv.TM_CCORR_NORMED, mask=mask)
        score, pos = cv.minMaxLoc(scores)[1::2]
        if score < minimum:
            return None, 0
        matrix = tilt.copy()
        matrix[:, 2] += np.add([136, 50], pos)
        g = warp(im, matrix)
        cc = cv.computeECC(self.ref, detail(g), PRINT)
        return (g, cc) if cc >= minimum - .005 else (None, 0)

    def find(self, im, t):
        small = cv.resize(detail(im), None, fx=.5, fy=.5, interpolation=cv.INTER_AREA)
        best = .10
        for n, (start, matrix, patch) in enumerate(self.templates):
            if t < start - 6 or (n + 1 < len(self.templates) and t > self.templates[n+1][0] + 20):
                continue
            score, pos = cv.minMaxLoc(cv.matchTemplate(small, patch, cv.TM_CCOEFF_NORMED))[1::2]
            if score > best:
                best = score
                self.matrix = matrix.copy()
                self.matrix[:, 2] += np.multiply(2, pos)

    def track(self, im, t):
        lost = self.matrix is None
        if lost:
            self.find(im, t)
        matrix, self.matrix = self.matrix, None
        if matrix is None:
            return None, 0
        # Always start the flow on the same print, to avoid accumulating drift.
        for _ in range(3 if lost else 1):
            g = warp(im, matrix)
            dst, ok, error = cv.calcOpticalFlowPyrLK(self.ref, detail(g), self.points, None,
                                                     winSize=(15, 15), maxLevel=1, criteria=(3, 10, .03))
            good = (ok.ravel() > 0) & (error.ravel() < 70)
            if good.sum() < 20:
                return None, 0
            move, inliers = cv.estimateAffine2D(self.points[good], dst[good], ransacReprojThreshold=2, maxIters=100)
            if move is None or inliers.sum() < 22:
                return None, 0
            matrix = matrix @ np.vstack([move, [0, 0, 1]])
        g = warp(im, matrix)
        cc = cv.computeECC(self.ref, detail(g), PRINT)
        if cc < (.25 if abs(np.linalg.det(matrix[:, :2])) < .50 else .31) or not np.isfinite(cc):
            return None, 0
        self.matrix = matrix
        return g, cc


# Sample both arms of the needle. Parallax can put the needle a few pixels
# to the side of the printed centre, especially on the valve cover.
ANGLES = np.arange(-30, 225, dtype='float32')
OFFSET = np.arange(-6, 7, dtype='float32')
LENGTH = np.r_[12:60:3, -12:-39:-3].astype('float32')


def rays():
    a = np.deg2rad(ANGLES[:, None, None])
    x = 80 + np.cos(a) * LENGTH - np.sin(a) * OFFSET[:, None]
    y = 80 + np.sin(a) * LENGTH + np.cos(a) * OFFSET[:, None]
    return cv.convertMaps(x.reshape(-1, len(LENGTH)), y.reshape(-1, len(LENGTH)), cv.CV_16SC2)


MAP = rays()


def needle(g):
    values = cv.remap(g, *MAP, cv.INTER_LINEAR).reshape(len(ANGLES), len(OFFSET), -1).astype('float32')
    long = values[:, :, :16].mean(2)
    short = values[:, :, 16:].mean(2)

    def contrast(arm, gap):
        return arm - .27 * (np.roll(arm, gap, 0) + np.roll(arm, -gap, 0))

    score = contrast(long, 10) + .75 * contrast(short, 19) - .6 * OFFSET**2
    score += .65 * (values[:, :, 10:16].mean(2) - long) - .6 * values.std(2)
    score[:20] = score[-24:] = 0
    i, j = np.unravel_index(score.argmax(), score.shape)
    if ANGLES[i] < 23 or ANGLES[i] > 166:
        opposite = i + (180 if ANGLES[i] < 23 else -180)
        # Print beyond the weight can look white too. Check the taper on both sides.
        def taper(k, h):
            a = np.deg2rad(ANGLES[k])
            s = np.array([-4, -3, 3, 4], 'float32')[:, None] + OFFSET[h]
            x = 80 + np.cos(a) * LENGTH - np.sin(a) * s
            y = 80 + np.sin(a) * LENGTH + np.cos(a) * s
            sides = cv.remap(g, x, y, cv.INTER_LINEAR)
            return sides[:, 16:].mean() - sides[:, :10].mean() + values[k, h, 10:16].mean()
        lo = max(20, opposite - 5)
        hi = min(len(ANGLES) - 24, opposite + 6)
        if lo < hi:
            k, h = np.unravel_index(score[lo:hi].argmax(), score[lo:hi].shape)
            if taper(k+lo, h) > taper(i, j):
                i, j = k+lo, h
    # Fit the centre line to bright pixels across the shaft and the wider weight.
    a = np.deg2rad(ANGLES[i])
    b = OFFSET[j]
    cross = np.arange(-8, 9, dtype='float32')[:, None]
    x = 80 + np.cos(a) * LENGTH - np.sin(a) * (cross + b)
    y = 80 + np.sin(a) * LENGTH + np.cos(a) * (cross + b)
    strip = cv.remap(g, x, y, cv.INTER_LINEAR).astype('float32')
    weights = np.maximum(strip - .82 * strip.max(0), 0) * (abs(cross) <= np.where(LENGTH < 0, 7, 5))
    centres = (cross * weights).sum(0) / (weights.sum(0) + .01)
    slope = (centres[:16].mean() - centres[16:].mean()) / 58.5
    angle = ANGLES[i] + np.rad2deg(np.arctan(slope))
    offset = b + centres[16:].mean() + slope * 24
    # The thin end alone reaches the outer ticks.
    tip = values[i, j, 10:16].mean()
    quality = min((score[i, j] - 115) / 130, (tip - 75) / 110,
                  (short[i, j] - 85) / 105, (65 - values[i, j].std()) / 45)
    vacuum = np.interp(-angle, -np.r_[MARKS, -8.5], [0, 5, 10, 15, 20, 25, 28])
    return float(vacuum), float(quality), float(offset)


def read(video, sample=None):
    name = video.stem.split('_')[-1]
    dial = Dial(face(video.parent), VIEWS[name])
    rows = []
    for t, im in frames(video, CROPS[name]):
        tilted = name == "204357" and 59.5 <= t < 356
        g, match = dial.slanted(im, t) if tilted else dial.track(im, t)
        vacuum, quality, offset = None, 0, 0
        if g is not None:
            value, strength, offset = needle(g)
            quality = min(1., match / .65, strength)
            if quality >= (.24 if tilted else .40):
                vacuum = 0.0 if value < .25 else round(value, 1)
        if sample is not None:
            sample(t, g, vacuum, quality, offset)
        rows.append([t, vacuum, round(quality, 2) if vacuum is not None else 0])
    return reject(rows, name)


def reject(rows, name):
    """Drop uncertain edges of obstructions and brief end-for-end reversals. Never fill a gap."""
    times, values, q = np.array(rows, float).T
    for a, b in HANDS[name]:
        q[(times >= a) & (times <= b)] = 0
    keep = q > 0
    use = np.flatnonzero(keep)
    steps = np.diff(values[use])
    jumps = np.flatnonzero((abs(steps) > 10) & (np.diff(times[use]) < .07))
    for left, right in zip(jumps, jumps[1:]):
        if steps[left] > 0 > steps[right] and times[use[right+1]] - times[use[left]] < .13:
            keep[use[left+1:right+1]] = False
    gaps = np.flatnonzero(np.diff(np.r_[False, q == 0, False]))
    for a, b in gaps.reshape(-1, 2):
        if b - a >= 4:
            for j in (a-2, a-1, b, b+1):
                if 0 <= j < len(rows) and q[j] < .7 and values[j] < 7:
                    keep[j] = False
    edges = np.flatnonzero(np.diff(np.r_[False, keep, False]))
    for a, b in edges.reshape(-1, 2):
        if b - a < 3:
            keep[a:b] = False
    for j in np.flatnonzero(~keep):
        rows[j][1:] = [None, 0]
    return rows


def summary(rows):
    times, values, quality = np.array(rows, float).T
    good = quality > 0
    changes = np.flatnonzero(np.diff(np.r_[False, ~good, False]))
    gaps = [[times[a], times[b-1]] for a, b in changes.reshape(-1, 2) if times[b-1] - times[a] >= .5]
    return dict(frames=len(rows), read=int(good.sum()), missing_over_half_second=gaps,
                range_inHg=[float(values[good].min()), float(values[good].max())] if good.any() else [])


def save(output, video, rows):
    data = dict(video=video.name, columns=["seconds", "inHg", "quality"], summary=summary(rows), frames=rows)
    output.write_text(json.dumps(data, allow_nan=False) + "\n")
    print(video.name, json.dumps(data["summary"]), flush=True)


def tile(g, time, vacuum, quality, offset):
    out = cv.cvtColor(cv.resize(g, (320, 320), interpolation=cv.INTER_CUBIC), cv.COLOR_GRAY2BGR)
    a = np.deg2rad(np.interp(vacuum, [0, 5, 10, 15, 20, 25, 28], np.r_[MARKS, -8.5]))
    ray = np.array([np.cos(a), np.sin(a)])
    pivot = 160.5 + 2 * offset * np.array([-ray[1], ray[0]])
    start, end = [tuple(np.rint(pivot + r * ray).astype(int)) for r in [14, 119]]
    cv.line(out, start, end, (30, 65, 255), 1, cv.LINE_AA)
    cv.circle(out, end, 5, (30, 65, 255), 1, cv.LINE_AA)
    out = cv.copyMakeBorder(out, 0, 32, 0, 0, cv.BORDER_CONSTANT, value=(40, 30, 22))
    text = f"{time:.2f}s    {vacuum:.1f} inHg    q {quality:.2f}"
    cv.putText(out, text, (10, 342), cv.FONT_HERSHEY_SIMPLEX, .55, (245, 245, 245), 1, cv.LINE_AA)
    return out


def sheet(path, tiles):
    if not tiles:
        raise ValueError("No readable check frames")
    while len(tiles) % 4:
        tiles.append(np.zeros_like(tiles[0]))
    if not cv.imwrite(str(path), np.vstack([np.hstack(tiles[i:i+4]) for i in range(0, len(tiles), 4)])):
        raise OSError(f"Could not write {path}")


def plot(output, rows, rpm):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator

    t, v, q = np.array(rows, float).T
    fig, (a, b) = plt.subplots(2, 1, figsize=(17, 6.1), sharex=True,
                               gridspec_kw={"height_ratios": [1.3, 1], "hspace": .1})
    fig.subplots_adjust(left=.06, right=.985, top=.85, bottom=.13)
    fig.text(.06, .924, "Taunus 2.3   /   " + output.stem.split('_')[-1], fontsize=18, weight="bold", color="#1a3042")
    fig.text(.985, .927, "26 Dec 2026     •     Shared video time     •     Gaps indicate missing readings",
             fontsize=11, color="#425e73", ha="right")
    for ax in (a, b):
        ax.grid(True, c="#dbe5e9", linewidth=.7)
        ax.set_axisbelow(True)
        ax.tick_params(axis="both", colors="#425e73", length=0, pad=6)
        ax.spines[:].set_visible(False)
        ax.set_facecolor("#f6f9fa")
    a.set_ylim(-1, 26)
    a.set_yticks(range(0, 26, 5))
    a.set_ylabel("Vacuum  ·  inHg", weight="bold", color="#116256")
    a.plot(t, v, color="#0a8278", lw=.75, marker=".", ms=.7)
    low = (q > 0) & (q < .45)
    if low.any():
        a.scatter(t[low], v[low], color="#be6614", s=.6, zorder=3, label="Lower confidence")
        a.legend(loc="upper right", frameon=False, markerscale=7, fontsize=9)
    for x, r in rpm:
        b.plot(x, r, c="#4d60a6", lw=.95)
    b.set_ylabel("Speed  ·  rpm", weight="bold", color="#4d60a6")
    b.set_ylim(0, 3000)
    b.set_xlim(0, t[-1])
    b.xaxis.set_major_locator(MultipleLocator(10 if t[-1] < 250 else 20))
    b.xaxis.set_minor_locator(MultipleLocator(5))
    b.set_xlabel("Seconds from start of video", color="#425e73", labelpad=9)
    fig.savefig(output, dpi=145)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rpm", type=Path, help="Plot with phone speed estimates from this JSON")
    parser.add_argument("--check", type=float, nargs="+", help="Show the next readable frame within 0.2 s of each time")
    args = parser.parse_args()
    cv.setNumThreads(1)
    want = sorted(args.check or [])
    tiles = []

    def sample(t, g, vacuum, quality, offset):
        while want and t > want[0] + .2:
            print(f"No reading near {want.pop(0)} s")
        if want and t >= want[0] and vacuum is not None:
            tiles.append((t, tile(g, t, vacuum, quality, offset)))
            want.pop(0)

    rows = read(args.video, sample)
    save(args.output, args.video, rows)
    if args.check:
        valid = {t for t, v, q in rows if q > 0}
        sheet(args.output.with_name(args.output.stem + "_check.png"), [im for t, im in tiles if t in valid])
    if args.rpm:
        plot(args.output.with_suffix(".png"), rows, json.loads(args.rpm.read_text())["rpm"])


if __name__ == "__main__":
    main()
