"""Pictures of the front end for checking it: assembled, exploded, over the photos and beside the catalogue's drawings.

Usage, from the project's folder: tools/heavy ~/.venvs/taunus-front/bin/python cars/1983-gt-coupe/models/front/pictures.py [views] [photos] [drawings]
They go to models/front/renders.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import draw  # noqa: E402
import measurements as M  # noqa: E402
from build_front import nodes  # noqa: E402
from parts import PARTS  # noqa: E402

OUT = here / "renders"
# Colours only for these pictures, so that neighbours can be told apart; the model itself carries plain materials
COLOURS = {
    "front-crossmember": (.47, .50, .55), "crossmember-tower-bush": (.25, .25, .27), "crossmember-leg-bush": (.25, .25, .27), "front-lower-arm": (.80, .47, .20), "front-upper-arm": (.33, .62, .40),
    "front-upper-ball-joint": (.80, .35, .52), "front-lower-ball-joint": (.80, .35, .52), "front-strut-rod": (.86, .74, .25), "front-spring": (.90, .90, .92), "front-shock-absorber": (.27, .56, .52),
    "front-bump-stop": (.30, .28, .30), "engine-mount": (.32, .27, .25), "engine-mount-bracket-left": (.62, .56, .36), "engine-mount-bracket-right": (.62, .56, .36), "front-stabiliser": (.27, .48, .78), "front-stabiliser-mounting": (.36, .40, .62), "front-stabiliser-link": (.36, .72, .80), "front-knuckle": (.56, .66, .70),
    "front-hub": (.62, .60, .57), "front-inner-bearing": (.80, .82, .86), "front-outer-bearing": (.80, .82, .86), "front-hub-nut": (.72, .68, .56), "front-wheel-studs": (.60, .58, .50),
    "front-brake-disc": (.72, .72, .73), "front-brake-caliper": (.58, .33, .28), "front-caliper-pistons": (.82, .82, .84), "front-brake-pads": (.45, .33, .25), "front-splash-shield": (.68, .60, .47), "front-brake-hose": (.24, .24, .26),
    "front-brake-hose-bracket": (.45, .60, .46), "front-caliper-pipe": (.86, .70, .36),
    "steering-wheel": (.23, .23, .25), "steering-column-tube": (.42, .44, .48), "steering-column-shaft": (.74, .74, .76), "steering-intermediate-shaft": (.60, .56, .46), "steering-rack-housing": (.66, .52, .70),
    "steering-rack-clamps": (.42, .36, .46), "steering-rack": (.84, .84, .87), "steering-gaiter": (.24, .24, .26), "steering-tie-rod": (.78, .32, .30), "steering-tie-rod-end": (.88, .52, .46),
    "steering-pump": (.62, .60, .58), "steering-pump-reservoir": (.28, .28, .31), "steering-pump-arm": (.74, .75, .74), "steering-pressure-hose": (.70, .56, .25), "steering-return-hose": (.45, .45, .40),
}
WHITE = (.955, .96, .965)


def scene(only=None, spread=0., without=(), side=None):
    out = []
    for name, kind, mesh, matrix, _ in nodes():
        if (only and kind not in only) or kind in without or (side and name.endswith({"left": "-right", "right": "-left"}[side])):
            continue
        m = matrix.copy()
        shift = np.array(PARTS[kind]["explode"], float) * 1000 * spread
        if name.endswith("-right"):
            shift[0] = -shift[0]
        m[:3, 3] += shift
        out.append(draw.actor(mesh, COLOURS[kind], matrix=m))
    return out


def save(image, name, title=None):
    im = Image.fromarray(np.asarray(image, np.uint8))
    if title:
        label(im, title)
    im.save(OUT / name, quality=90)
    print(name, im.size, flush=True)


def label(im, text, at=(14, 10), size=22, colour=(40, 40, 45)):
    ImageDraw.Draw(im).text(at, text, fill=colour, font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size))


def views():
    everything = scene()
    for name, direction in (("front-left", (.75, .42, 1.)), ("front", (0., .16, 1.)), ("below", (.25, -.75, .9)), ("rear-left", (.8, .5, -1.)), ("above", (0., 1., .02))):
        up = (0, 0, 1) if name == "above" else (0, 1, 0)
        save(draw.shoot(everything, (1800, 1200), draw.from_direction(direction, up), WHITE), f"assembled-{name}.png")
    save(draw.shoot(scene(without=("steering-wheel", "steering-column-tube", "steering-column-shaft", "steering-intermediate-shaft")), (1800, 1100), draw.from_direction((.55, .30, 1.)), WHITE), "assembled-axle.png")
    save(draw.shoot(scene(spread=1.), (2400, 1500), draw.from_direction((.55, .42, 1.)), WHITE), "exploded.png")
    save(draw.shoot(scene(spread=1., side="left", without=[k for k, v in PARTS.items() if v["sides"] == "one"]), (2000, 1300), draw.from_direction((-.35, .30, 1.)), WHITE), "exploded-left-corner.png")


def over(time, box=None, width=1600, only=None, without=()):
    """The model's outlines, and half of its colour, over a photo."""
    photo, k = draw.Photo(time), 1.
    base = photo.upright(photo.picture(k)).astype(float)
    render = photo.upright(photo.render(scene(only, without=without), k))
    mask = render.sum(2) > 0
    grey = cv2.GaussianBlur(cv2.cvtColor(render, cv2.COLOR_RGB2GRAY), (3, 3), 0)
    line = cv2.dilate((cv2.Canny(grey, 22, 55) > 0).astype(np.uint8), np.ones((2, 2))) > 0
    bright = np.clip(cv2.dilate(render, np.ones((5, 5))) * 1.25 + 40, 0, 255)
    outlined, mixed = base.copy(), base.copy()
    outlined[line] = bright[line]
    mixed[mask] = base[mask] * .35 + render[mask] * .65
    x0, y0, x1, y1 = box or (0, 0, base.shape[1], base.shape[0])
    rows = [Image.fromarray(np.clip(a[y0:y1, x0:x1], 0, 255).astype(np.uint8)) for a in (base, outlined, mixed)]
    h = round(rows[0].height * width / rows[0].width)
    sheet = Image.new("RGB", (width, h * 3))
    for i, r in enumerate(rows):
        sheet.paste(r.resize((width, h), Image.LANCZOS), (0, i * h))
    sheet.save(OUT / f"over-{time}.jpg", quality=86)
    print(f"over-{time}.jpg", sheet.size, flush=True)


CABIN = ("steering-wheel", "steering-column-tube", "steering-column-shaft")


def photos():
    over("161910", (600, 0, 2750, 1464), without=CABIN)
    over("161900", (100, 0, 2500, 1464), without=CABIN)
    over("161903", without=CABIN)
    over("161906", without=CABIN)
    over("161857", (500, 100, 2700, 1100), without=CABIN)
    over("161914", (900, 0, 2800, 1464), without=CABIN)
    over("162333", (0, 300, 1464, 2600), 1000, only=CABIN)
    over("161655", (700, 0, 2500, 1300), only=("steering-pump", "steering-pump-reservoir", "steering-pump-arm", "steering-pressure-hose", "steering-return-hose"))


def beside(page, name, direction, only, crop, spread=1., side="left", turn=0, up=(0, 1, 0), moves=None):
    """The catalogue's drawing and the same parts from about the same side."""
    drawing = Image.open(here.parents[3] / f"docs/catalogue/pages/p{page}.jpg").convert("RGB")
    if turn:
        drawing = drawing.rotate(turn, expand=True)
    w, h = drawing.size
    drawing = drawing.crop(tuple(int(v * s) for v, s in zip(crop, (w, h, w, h))))
    height = 1100
    drawing = drawing.resize((round(drawing.width * height / drawing.height), height), Image.LANCZOS)
    actors = []
    for node, kind, mesh, matrix, _ in nodes():
        if kind in only and not (side and node.endswith({"left": "-right", "right": "-left"}[side])):
            m = matrix.copy()
            shift = np.array((moves or {}).get(kind, np.array(PARTS[kind]["explode"]) * spread), float) * 1000
            m[:3, 3] += shift * ((-1, 1, 1) if node.endswith("-right") else (1, 1, 1))
            actors.append(draw.actor(mesh, COLOURS[kind], matrix=m))
    render = Image.fromarray(draw.shoot(actors, (1200, height), draw.from_direction(direction, up), WHITE))
    sheet = Image.new("RGB", (drawing.width + 1200, height), "white")
    sheet.paste(drawing, (0, 0))
    sheet.paste(render, (drawing.width, 0))
    save(sheet, name)


def drawings():
    beside(165, "drawing-165-crossmember.png", (.62, .62, 1.), ["front-crossmember", "crossmember-tower-bush", "crossmember-leg-bush", "engine-mount", "engine-mount-bracket-left", "engine-mount-bracket-right"], (.36, .10, 1., .84), side=None, turn=-90,
           moves={"front-crossmember": (0, 0, 0), "crossmember-tower-bush": (0, .12, 0), "crossmember-leg-bush": (.10, -.03, 0), "engine-mount": (-.08, .06, 0), "engine-mount-bracket-left": (0, .26, 0), "engine-mount-bracket-right": (0, .26, 0)})
    beside(120, "drawing-120-arms.png", (.55, .62, 1.), ["front-upper-arm", "front-lower-arm", "front-knuckle", "front-strut-rod", "front-lower-ball-joint", "front-upper-ball-joint"], (.10, .20, 1., .78),
           moves={"front-upper-arm": (.06, .20, 0), "front-lower-arm": (.02, -.20, 0), "front-knuckle": (.10, 0, 0), "front-strut-rod": (0, -.10, .10), "front-lower-ball-joint": (.02, -.30, 0), "front-upper-ball-joint": (.07, .13, 0)})
    beside(123, "drawing-123-spring.png", (.55, .55, 1.), ["front-spring", "front-shock-absorber", "front-stabiliser", "front-stabiliser-mounting", "front-stabiliser-link", "front-bump-stop"], (.12, .05, .85, .90),
           moves={"front-spring": (0, .16, 0), "front-shock-absorber": (0, -.36, 0), "front-stabiliser": (0, 0, .06), "front-stabiliser-mounting": (0, .14, .06), "front-stabiliser-link": (.10, .06, .06), "front-bump-stop": (.06, .12, 0)})
    beside(158, "drawing-158-hub.png", (1., .42, .95), ["front-knuckle", "front-splash-shield", "front-hub", "front-brake-disc", "front-inner-bearing", "front-outer-bearing", "front-hub-nut", "front-wheel-studs"], (.05, .08, .98, .88), .8)
    beside(156, "drawing-156-caliper.png", (1., .45, -.75), ["front-brake-caliper", "front-caliper-pistons", "front-brake-pads", "front-brake-hose-bracket", "front-caliper-pipe"], (.05, .06, .95, .80),
           moves={"front-brake-caliper": (0, 0, 0), "front-caliper-pistons": (-.02, 0, -.17), "front-brake-pads": (0, -.16, -.10), "front-brake-hose-bracket": (-.14, .03, 0), "front-caliper-pipe": (-.06, .06, 0)})
    beside(180, "drawing-180-rack.png", (.62, .62, 1.), ["front-crossmember", "steering-rack-housing", "steering-rack-clamps", "steering-gaiter", "steering-tie-rod", "steering-tie-rod-end"], (.05, .08, .95, .95), side=None,
           moves={"front-crossmember": (0, 0, 0), "steering-rack-housing": (0, .30, 0), "steering-rack-clamps": (0, .14, 0), "steering-gaiter": (0, .30, 0), "steering-tie-rod": (0, .30, 0), "steering-tie-rod-end": (0, .30, 0)})
    beside(177, "drawing-177-column.png", (-.85, .60, .55), ["steering-column-tube", "steering-column-shaft", "steering-intermediate-shaft", "steering-wheel"], (.08, .05, .99, .95),
           moves={"steering-column-tube": (0, .10, 0), "steering-column-shaft": (0, -.06, 0), "steering-intermediate-shaft": (0, -.10, -.30), "steering-wheel": (0, .16, -.10)})
    beside(189, "drawing-189-pump.png", (1., .45, .75), ["steering-pump", "steering-pump-reservoir", "steering-pump-arm", "steering-pressure-hose", "steering-return-hose"], (.10, .05, .99, .95),
           moves={"steering-pump": (0, 0, .05), "steering-pump-reservoir": (0, 0, 0), "steering-pump-arm": (.02, .02, .14), "steering-pressure-hose": (0, 0, 0), "steering-return-hose": (0, 0, 0)})


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for step in sys.argv[1:] or ("views", "photos", "drawings"):
        {"views": views, "photos": photos, "drawings": drawings}[step]()
