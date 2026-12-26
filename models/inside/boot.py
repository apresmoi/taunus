"""Lock and seal of the boot."""
import numpy as np

import measurements as M
from part import Part
from shapes import Frame, box, cylinder, disc, hexagon, join, merge, outline, plate, resample, rod, slot, smooth, sweep, tube, unit


def latch():
    """The latch behind the lower edge of the lid, with the lock cylinder that works it."""
    x, y, z = M.BOOT_LATCH
    f = Frame((x, y, z), x=(1, 0, 0), y=(0, 1, 0))              # z forward, into the boot
    base = plate(outline([(-34, 14), (-34, -4), (-20, -14), (20, -14), (34, -4), (34, 14)], 6) - slot((-26, 5), (-26, 5.1), 3.4) - slot((26, 5), (26, 5.1), 3.4) - disc(11, (0, 0)), 0, 2.4)
    cheeks = [box(s * 15, s * 17.4, -12, 6, 0, 26, .6) for s in (-1, 1)]
    hook = Frame((-3, 0, 0), x=(0, 0, 1), y=(0, 1, 0)).put(plate(outline([(4, 2), (24, 2), (26, -4), (17, -6), (17, -10), (28, -11), (26, -15), (8, -15), (5, -6)], 3), -6, 0))
    pivot = rod((-18, -3, 16), (18, -3, 16), 3.6, 12)
    spring = tube(np.array([[-14 + 1.2 * k / 3, -3 + 6 * np.cos(k * .7), 16 + 6 * np.sin(k * .7)] for k in range(40)]), 1, 6, bend=20)
    barrel = join(cylinder(9.6, -24, 22, 24, 1), cylinder(13, -14, -10, 24), box(-2.4, 2.4, -12, 4, 20, 24, .6))
    bolts = [hexagon(10, 2.2, 8).translate((q, 5, 0)) for q in (-26, 26)]
    return f.put(merge(join(base, *cheeks), hook, pivot, spring, barrel, *bolts))


def striker():
    """The loop on the rear panel that the latch grips."""
    x, y, z = M.BOOT_STRIKER
    base = box(-30, 30, -3, 0, -2, 21, 1).translate((x, y - 6, z))
    loop = tube(smooth([(x - 13, y - 8, z + 9), (x - 13, y - 3, z + 9), (x - 9, y + 1, z + 9), (x + 9, y + 1, z + 9), (x + 13, y - 3, z + 9), (x + 13, y - 8, z + 9)], 4), 2.6, 10)
    bolts = [Frame((x + q, y - 6, z + 9), z=(0, 1, 0)).put(join(hexagon(10, 0, 5), cylinder(8, -.4, 1.2, 18))) for q in (-23, 23)]
    return merge(base, loop, *bolts)


def seal():
    """The rubber strip on the edge of the boot opening."""
    half = np.array(M.BOOT_SEAL, float)
    ring = np.vstack([half, half[-2:0:-1] * [-1, 1, 1]])
    line = resample(smooth(ring, 12, closed=True), 34)
    middle = line.mean(0)
    normal = unit(np.cross(line - middle, np.roll(line, -1, 0) - np.roll(line, 1, 0)))
    normal = normal * np.sign((normal * [0, .6, -.8]).sum(1))[:, None]               # out of the opening
    a = np.radians(np.arange(-130, 131, 52))
    bulb = [(7.6 * np.sin(t), 3 + 7.6 * np.cos(t)) for t in a]
    section = [(-4.6, -12), (4.6, -12), *bulb[::-1]]
    return merge(sweep(section, line, hint=normal, closed=True), crease=60)


def parts():
    yield Part("boot-latch", "Boot latch with lock cylinder", "Cerradura de baúl con cilindro", latch(), "zinc-plated steel", "drawing", "place of the lock from the photos of ../body; shape from Ford's drawing", [(94, "13"), (94, "18")], id="boot-lock")
    yield Part("boot-striker", "Boot striker", "Placa de cierre de baúl", striker(), "steel", "drawing", "on the rear panel under the latch; shape from Ford's drawing", [(94, "17")], id="boot-lock")
    yield Part("boot-seal", "Boot seal", "Burlete de baúl", seal(), "black rubber", "catalogue", "3650 mm long, p. 96; follows the opening of ../body", [(94, "10")], id="boot-lock", crease=60)
