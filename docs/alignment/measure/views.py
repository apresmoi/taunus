"""Pictures to read by eye what no script finds: bumpers, headlamps, skirt above the exhaust tip, boot lid. views.py cameras.npz folder

Each strip is laid out flat in the body's own frame, millimetres on its left side, from one photo that looks almost straight at it.
ends.jpg   front bumper: lower edge of the rubber and lower edge of the bumper, driver's end 484 and 469, passenger's end 475 and 460.
           headlamps: lower edge of the glass, 565 on both sides. rear bumper: its bright line, against the middle of the bumper in the same photo.
gaps.jpg   boot lid against tail lamp, and the torn skirt above the exhaust tip, which all but touches the tip in 162514: 4 mm at its narrowest.
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from cam import load
from endheights import ZF, ZR, body
from spot import sample
F = ImageFont.load_default(12)


def strip(cams, M, o, t, start, along, up, wide, high, zoom, label):
    """start: upper left corner, along and up: ways on the surface. along may bend: a function of the distance gives the depth."""
    a, b = np.arange(0, wide, 1 / zoom), np.arange(0, high, 1 / zoom); X, Y = np.meshgrid(a, b); depth = up if callable(up) else None; P = np.array(start, float) + X[..., None] * np.array(along, float) - Y[..., None] * np.array([0, 1., 0])
    if depth: P[..., 2] = depth(P[..., 0])
    I = np.nan_to_num(sample(t, cams[t].project(o + P @ M))); v = I[I > 0]; lo, hi = np.percentile(v, [1, 99]) if v.size else (0, 1); im = Image.fromarray((((I - lo) / max(hi - lo, 1)).clip(0, 1) ** .6 * 255).astype(np.uint8)).convert('RGB'); d = ImageDraw.Draw(im)
    for q in range(int(start[1] - high) + 1, int(start[1])):
        y = (start[1] - q) * zoom; d.line([(0, y), (14 if q % 10 == 0 else 9 if q % 5 == 0 else 4, y)], fill='yellow')
        if q % 10 == 0: d.text((17, y - 7), str(q), fill='yellow', font=F, stroke_width=1, stroke_fill='black')
    for q in range(0, int(wide), 10): d.line([(q * zoom, 0), (q * zoom, 8)], fill='yellow')
    d.text((60, 12), label, fill='cyan', font=F, stroke_width=1, stroke_fill='black'); return im


def sheet(rows, file):
    W = max(sum(i.width + 4 for i in r) for r in rows); S = Image.new('RGB', (W, sum(max(i.height for i in r) + 4 for r in rows)), 'white'); y = 0
    for r in rows:
        x = 0
        for i in r: S.paste(i, (x, y)); x += i.width + 4
        y += max(i.height for i in r) + 4
    S.save(file, quality=90); print(file)


if __name__ == '__main__':
    cams = load(sys.argv[1]); folder = sys.argv[2]; M, o = body(cams); lamp = lambda x: 1955 - .16 * np.maximum(np.abs(x) - 400, 0); at = lambda *q, **k: strip(cams, M, o, *q, **k)
    sheet([[at('161833', (s * 600, 525, 0), (s, 0, 0), ZF, 90, 70, 5, f'front bumper, {n}') for s, n in ((1, "driver's end"), (-1, "passenger's end"))],
           [at('161833', (s * 500, 580, 0), (s, 0, 0), lamp, 90, 35, 5, f'headlamp, {n} side') for s, n in ((1, "driver's"), (-1, "passenger's"))],
           [at(t, (x, 625, 0), (s, 0, 0), ZR, 90, 80, 5, f'rear bumper, {n} {t}') for t, x, s, n in (('162518', 560, 1, "driver's end"), ('162520', -530, -1, "passenger's end"), ('162521', -560, -1, "passenger's end"))],
           [at(t, (45, 625, 0), (-1, 0, 0), ZR, 90, 80, 5, f'its middle {t}') for t in ('162518', '162520', '162521')]], f'{folder}/ends.jpg')
    sheet([[at(t, (s * 635, 800, -2200), (s, 0, 0), None, 60, 60, 6, f'boot lid and lamp, {n} {t}') for t, s, n in (('162512', 1, "driver's"), ('161507', 1, "driver's"), ('162529', -1, "passenger's"), ('161459', -1, "passenger's"))],
           [at(t, (600, 440, -2205), (-1, 0, 0), None, 190, 110, 3, f'skirt above the exhaust tip {t}') for t in ('162514', '162516', '162518')]], f'{folder}/gaps.jpg')
