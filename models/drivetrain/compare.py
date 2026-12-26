"""Pictures of groups of parts, laid out as in the catalogue's drawings and set beside them. Usage: compare.py [name ...]"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import look
import measurements as M
import view

HERE = Path(__file__).resolve().parent
PAGES = HERE.parent.parent / "docs/catalogue/pages"
BACK = M.gearbox_frame()[1][:, 2]              # along the gearbox, backwards
OUT, UP, REAR = np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, -1.0])

# name: (page, part of the page from left, top, right, bottom, {part: shift in metres}, seen from, width across in metres)
GROUPS = {
    "clutch": (298, (.03, .08, .98, .95), {
        "clutch-disc": -.30 * BACK, "clutch-pressure-plate": -.12 * BACK, "clutch-release-bearing": 0 * BACK, "clutch-fork": -.05 * BACK + .33 * -UP, "clutch-fork-boot": .10 * BACK - .33 * UP,
        "bell-housing": .22 * BACK, "engine-rear-plate": .10 * BACK - .0 * UP, "gearbox-case": .22 * BACK, "gearbox-cover": .22 * BACK, "input-bearing-retainer": .22 * BACK}, (.80, .42, .75), 1.15),
    "gearbox": (325, (.03, .05, .92, .88), {
        "gearbox-case": 0 * UP, "gearbox-cover": .12 * UP, "input-bearing-retainer": -.12 * BACK, "gearbox-extension": .16 * BACK, "gearbox-rear-seal": .26 * BACK, "reverse-light-switch": .16 * BACK + .05 * OUT, "speedometer-gear": .16 * BACK + .09 * OUT}, (.80, .55, .95), 1.0),
    "gears": (327, (.03, .03, .95, .86), {
        "input-shaft-bearing": -.17 * BACK, "input-shaft": -.12 * BACK, "baulk-rings-third-fourth": -.045 * BACK, "synchro-third-fourth": .0 * BACK, "gear-third": .045 * BACK, "gear-second": .09 * BACK, "baulk-rings-first-second": .135 * BACK, "synchro-first-second": .175 * BACK,
        "gear-first": .235 * BACK, "main-shaft-bearing": .275 * BACK, "gear-fifth": .33 * BACK, "synchro-fifth": .375 * BACK, "baulk-ring-fifth": .43 * BACK, "fifth-cone": .48 * BACK, "main-shaft": -.16 * UP + .1 * BACK,
        "layshaft": -.22 * UP + .02 * BACK, "layshaft-bearing": -.22 * UP + .11 * BACK, "layshaft-fifth-gear": -.22 * UP + .17 * BACK, "layshaft-pin": -.36 * UP, "reverse-idler": -.36 * UP + .15 * BACK}, (.75, .45, .8), 1.05),
    "shifting": (330, (.03, .05, .97, .9), {
        "selector-fork-third-fourth": .10 * UP - .10 * BACK, "selector-interlock": .10 * UP - .03 * BACK, "selector-fork-first-second": .10 * UP, "selector-fork-fifth": .10 * UP + .0 * BACK, "selector-rail": 0 * UP, "reverse-lever": -.10 * UP}, (.75, .55, .6), .68),
    "axle": (131, (.03, .1, .98, .85), {
        "rear-axle-housing": 0 * UP, "rear-axle-cover": .42 * REAR + .1 * UP, "crown-wheel": .22 * REAR + .06 * UP + .02 * OUT, "differential-case": .30 * REAR + .06 * UP - .05 * OUT, "pinion": -.42 * REAR, "pinion-bearing-front": -.34 * REAR, "pinion-seal": -.38 * REAR, "pinion-flange": -.50 * REAR,
        "half-shaft-left": .62 * OUT, "wheel-bearing-left": .40 * OUT}, (.55, .55, 1.0), 2.0),
    "suspension": (135, (.03, .05, .98, .95), {
        "rear-lower-arm-left": -.10 * UP, "rear-lower-arm-bushes-left": -.10 * UP + .12 * OUT, "rear-upper-arm-left": .16 * UP, "rear-upper-arm-bushes-left": .24 * UP, "rear-axle-housing": 0 * UP}, (.75, .5, .85), 1.15),
    "springs": (137, (.03, .03, .98, .95), {
        "rear-spring-left": .16 * UP, "rear-bump-rubber-left": .10 * UP, "rear-shock-left": .16 * REAR + .1 * OUT, "rear-anti-roll-bar": -.10 * UP, "rear-axle-housing": 0 * UP, "rear-lower-arm-left": 0 * UP}, (.8, .4, .8), 1.25),
    "brakes": (160, (.03, .03, .98, .95), {
        "rear-brake-back-plate-left": 0 * UP, "rear-wheel-cylinder-left": .10 * UP + .06 * OUT, "rear-brake-shoe-front-left": .15 * OUT - .05 * REAR, "rear-brake-shoe-rear-left": .15 * OUT + .05 * REAR, "rear-brake-springs-left": .22 * OUT, "rear-brake-adjuster-left": .27 * OUT + .1 * UP,
        "rear-brake-drum-left": .45 * OUT}, (1.0, .35, .75), .80),
    "handbrake": (146, (.03, .03, .98, .9), {"handbrake-lever": .10 * UP, "handbrake-cable": 0 * UP}, (.75, .55, .8), 1.75),
    "mount": (165, (.05, .62, .95, .97), {"gearbox-crossmember": 0 * UP, "gearbox-mount": .08 * UP, "gearbox-extension": .16 * UP}, (.6, -.25, -1.0), .75),
}


def picture(name, height=1100):
    page, (x0, y0, x1, y1), shifts, towards, across = GROUPS[name]
    parts = [(v + shifts[n], f, np.clip(c * .8 + .18, 0, 1)) for n, v, f, c in look.read_glb(HERE / "drivetrain.glb") if n in shifts]
    every = np.vstack([v for v, _, _ in parts])
    way = -np.asarray(towards, float)
    drawn = view.draw(parts, view.Straight((every.min(0) + every.max(0)) / 2, way, across, (1400, height)))[0]
    sheet = Image.open(PAGES / f"p{page}.jpg").convert("RGB")
    sheet = sheet.crop((int(x0 * sheet.width), int(y0 * sheet.height), int(x1 * sheet.width), int(y1 * sheet.height)))
    sheet = sheet.resize((int(sheet.width * height / sheet.height), height), Image.LANCZOS)
    out = Image.new("RGB", (sheet.width + 1400, height), "white")
    out.paste(sheet, (0, 0))
    out.paste(Image.fromarray(drawn), (sheet.width, 0))
    return out


if __name__ == "__main__":
    (HERE / "checks").mkdir(exist_ok=True)
    for name in sys.argv[1:] or GROUPS:
        file = HERE / "checks" / f"drawing-{name}.jpg"
        picture(name).save(file, quality=88)
        print(file)
