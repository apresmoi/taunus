"""Raised moulded and cast lettering. Outlines are in a 10 by 10 square, read from the finished side."""
import numpy as np

from mesh import _triangulate, unit

# Most letters have one outline. The second and third outlines are holes.
ROUND = [(0, 2), (2, 0), (8, 0), (10, 2), (10, 8), (8, 10), (2, 10), (0, 8)]
COUNTER = [(3, 3), (4, 2), (6, 2), (7, 3), (7, 7), (6, 8), (4, 8), (3, 7)]
BOWL = [(3, 6), (7, 6), (7, 8), (3, 8)]
LETTERS = {
    "P": [[(0, 0), (3, 0), (3, 4), (8, 4), (10, 6), (10, 8), (8, 10), (0, 10)], BOWL],
    "I": [[(0, 0), (10, 0), (10, 10), (0, 10)]],
    "R": [[(0, 0), (3, 0), (3, 4), (5, 4), (7, 0), (10, 0), (8, 4), (10, 6), (10, 8), (8, 10), (0, 10)], BOWL],
    "E": [[(0, 0), (10, 0), (10, 2), (3, 2), (3, 4), (8, 4), (8, 6), (3, 6), (3, 8), (10, 8), (10, 10), (0, 10)]],
    "L": [[(0, 0), (10, 0), (10, 2), (3, 2), (3, 10), (0, 10)]],
    "F": [[(0, 0), (3, 0), (3, 4), (8, 4), (8, 6), (3, 6), (3, 8), (10, 8), (10, 10), (0, 10)]],
    "O": [ROUND, COUNTER],
    "M": [[(0, 0), (2.5, 0), (2.5, 6), (4.3, 0), (5.7, 0), (7.5, 6), (7.5, 0), (10, 0), (10, 10), (6.5, 10), (5, 5), (3.5, 10), (0, 10)]],
    "U": [[(0, 2), (2, 0), (8, 0), (10, 2), (10, 10), (7.5, 10), (7.5, 3), (6.5, 2), (3.5, 2), (2.5, 3), (2.5, 10), (0, 10)]],
    "A": [[(0, 0), (2.6, 0), (3.2, 2), (6.8, 2), (7.4, 0), (10, 0), (6.6, 10), (3.4, 10)], [(3.8, 4), (6.2, 4), (5, 8)]],
    "G": [[(0, 2), (2, 0), (10, 0), (10, 6), (5, 6), (5, 4), (7, 4), (7, 2), (4, 2), (3, 3), (3, 7), (4, 8), (10, 8), (10, 10), (2, 10), (0, 8)]],
    "T": [[(3.8, 0), (6.2, 0), (6.2, 8), (10, 8), (10, 10), (0, 10), (0, 8), (3.8, 8)]],
    "N": [[(0, 0), (2.3, 0), (2.3, 6.7), (7.4, 0), (10, 0), (10, 10), (7.7, 10), (7.7, 3.3), (2.6, 10), (0, 10)]],
    "S": [[(0, 0), (8, 0), (10, 2), (10, 4.5), (8.5, 6), (2.4, 6), (2.4, 8), (10, 8), (10, 10), (2, 10), (0, 8), (0, 5.5), (1.5, 4), (7.6, 4), (7.6, 2), (0, 2)]],
    "0": [ROUND, COUNTER],
    "1": [[(3, 0), (8, 0), (8, 10), (4, 10), (0, 8), (0, 6), (3, 7)]],
    "3": [[(0, 0), (8, 0), (10, 2), (10, 4), (9, 5), (10, 6), (10, 8), (8, 10), (0, 10), (0, 8), (7, 8), (7, 6), (2, 6), (2, 4), (7, 4), (7, 2), (0, 2)]],
    "4": [[(5, 0), (8, 0), (8, 2), (10, 2), (10, 4), (8, 4), (8, 10), (5, 10), (0, 4), (0, 2), (5, 2)], [(2.5, 4), (5, 7), (5, 4)]],
    "5": [[(0, 0), (8, 0), (10, 2), (10, 4), (8, 6), (3, 6), (3, 8), (10, 8), (10, 10), (0, 10), (0, 4), (7, 4), (7, 2), (0, 2)]],
    "7": [[(2, 0), (5, 0), (10, 8), (10, 10), (0, 10), (0, 8), (7, 8)]],
    "8": [ROUND, BOWL, [(3, 2), (7, 2), (7, 4), (3, 4)]],
    "/": [[(0, 0), (3, 0), (10, 10), (7, 10)]],
}


def cast(part, material, loops, place, lift, depth):
    """The face and a sloping shoulder. place maps a line on the lettering to points and outward normals."""
    border = np.vstack(loops)
    index = np.split(np.arange(len(border)), np.cumsum(list(map(len, loops)))[:-1])
    tri = _triangulate(border, index)
    p, n = place(border)
    face = p + n * (lift + depth)
    a, b, c = face[tri].transpose(1, 0, 2)
    flip = (np.cross(b - a, c - a) * n[tri].sum(1)).sum(1) < 0
    tri[flip] = tri[flip][:, ::-1]
    part.add(material, face, n, tri)
    for i, loop in enumerate(index):
        q = border[loop]
        area = (q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1)).sum()
        if (area < 0) != (i > 0):
            loop = loop[::-1]
        t = unit(np.roll(face[loop], -1, 0) - np.roll(face[loop], 1, 0))
        base = p[loop] + n[loop] * lift + np.cross(t, n[loop]) * min(depth * .33, .00045)
        part.loft(material, [base, face[loop]], True, False, 45)


# The squared-off A and the wide crossbar of the boot lettering in 162510.
BOOT = {
    "A": [[(0, 0), (2.9, 0), (2.9, 3), (7.1, 3), (7.1, 0), (10, 0), (10, 8.8), (9.2, 10), (.8, 10), (0, 8.8)],
          [(2.9, 4.6), (7.1, 4.6), (7.1, 8), (2.9, 8)]],
    "T": [[(3.4, 0), (6.6, 0), (6.6, 8), (10, 8), (10, 10), (0, 10), (0, 8), (3.4, 8)]],
}


def letters(part, material, text, place, width, height, lift, depth, slant=0., gap=.16):
    """One line centred on the origin of the surface."""
    widths = [{"I": .34, " ": .38, "1": .57, "/": .6}.get(c, 1.) for c in text]
    scale = width / (sum(widths) + gap * (len(text) - 1))
    left = -width / 2
    for c, w in zip(text, widths):
        if c != " ":
            loops = []
            glyph = BOOT.get(c, LETTERS[c]) if text == "TAUNUS" else LETTERS[c]
            for path in glyph:
                x, y = (np.array(path) / 10).T
                loops.append(np.stack([left + x * w * scale + (y - .5) * slant, (y - .5) * height], 1))
            cast(part, material, loops, place, lift, depth)
        left += (w + gap) * scale
