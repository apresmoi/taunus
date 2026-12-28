"""Pressing on the measured cam cover and transfers around the timing belt arch."""

import runpy

from kit import (
    GT75,
    GXL,
    L74,
    MEASURED,
    SP79,
    SP81,
    SP5,
    GHIAS,
    GHIA,
    GT81,
    L81,
    Frame,
    Part,
    loft,
    merge,
    np,
    tube,
    CubicSpline,
    lru_cache,
)

# [m] Use the same correction to the crankshaft frame as the measured accessories.
A = runpy.run_path(str(MEASURED.parent / "accessories/measurements.py"))
ENGINE = Frame(A["ORIGIN"], x=A["AXES"][0], z=A["AXES"][2])


@lru_cache(None)
def pressing():
    # [p bay-l-1980-2000-elbow] raised in the same sheet. The long axis points
    # forward. Stroke weights are from the measured nose badge [m body/fittings.py].
    strokes = [
        [
            (25, 32, 0.5),
            (17, 24, 1.6),
            (12, 25, 3.6),
            (15, 33, 3.4),
            (23, 38, 2.4),
            (37, 38, 3.2),
            (56, 36, 4.8),
            (70, 40, 1.0),
        ],
        [(39, 37, 1.0), (32, 30, 3.0), (25, 18, 4.7), (16, 5, 5.0), (7, 2, 3.0), (4, 8, 3.4), (10, 16, 0.6)],
        [(20, 19, 1.0), (31, 22, 1.8), (41, 25, 1.0), (42, 29, 1.0), (39, 26, 1.3), (41, 21, 0.5)],
        [
            (45, 20, 1.0),
            (39, 19, 2.0),
            (31, 9, 4.4),
            (32, 3, 4.0),
            (38, 3, 2.0),
            (46, 13, 2.0),
            (46, 19, 1.8),
            (49, 14, 1.2),
            (54, 17, 0.8),
        ],
        [
            (51, 15, 1.0),
            (56, 19, 3.0),
            (56, 14, 3.0),
            (49, 2, 4.5),
            (59, 15, 2.0),
            (66, 20, 3.0),
            (65, 15, 3.0),
            (67, 11, 2.0),
            (74, 16, 0.9),
        ],
        [(86, 16, 1.2), (82, 20, 2.0), (74, 16, 3.8), (68, 7, 4.4), (70, 2, 3.0), (78, 6, 1.5), (84, 15, 1.0)],
        [(98, 32, 4.6), (89, 21, 4.0), (80, 6, 4.1), (82, 2, 2.7), (91, 10, 1.0)],
    ]

    def crown(x, z):
        # [m] engine/dimensions.json, valve_cover.section and head face.
        y = 213.795 + np.interp(abs(x), [0, 20, 30], [202.8, 201.2, 200.2])
        return np.c_[x, y, z]

    a = np.arange(80) * np.pi / 40
    lines = [tube(crown(26 * np.sin(a), 22 + 69 * np.cos(a)), 1.6, 8, closed=True)]
    for stroke in strokes:
        t = np.arange(len(stroke))
        u, v, w = CubicSpline(t, stroke)(np.linspace(0, t[-1], 3 * len(t))).T
        lines.append(tube(crown((v - 20) * 0.88, 22 + (u - 50) * 1.1), np.clip(w * 0.55, 0.65, 2.5), 8))
    return merge(*lines)


def transfer(label, sport):
    # [m] The outer radius is 65.91 at the crown, centre on the cam.
    # [p bay-l-1980-2000-elbow, bay-sp-early-chrome-headers] Unroll
    # the circumference in mm to set the condensed square figures [e].
    def stripe(left, right, low, high, rise):
        rows = []
        for u in np.linspace(left, right, 2 + int((right - left) / 3)):
            a = u / 66
            rows.append(
                [
                    (r * np.sin(a), 374.795 + r * np.cos(a), z)
                    for r, z in ((65.65, low), (66.4 + rise, low), (66.4 + rise, high), (65.65, high))
                ]
            )
        return loft(rows)

    def type_line(word, start, pitch):
        pieces = []
        for i, char in enumerate(word):
            # Horizontal strokes and the two halves of each upright.
            bars = {"2": "abged", "3": "abgcd", "H": "bcgef", "C": "adef"}.get(char, "abcdef")
            for bar in bars:
                x = start + i * pitch
                l, r = x, x + pitch - 3
                if bar in "agd":
                    z = dict(a=271, g=278, d=285)[bar]
                    pieces.append(stripe(l, r, z - 1.35, z + 1.35, 0.55))
                else:
                    l = l if bar in "ef" else r - 2.8
                    bottom, top = (271, 278) if bar in "bf" else (278, 285)
                    if ("a" if bottom == 271 else "g") in bars:
                        bottom += 1.35
                    if ("d" if top == 285 else "g") in bars:
                        top -= 1.35
                    pieces.append(stripe(l, l + 2.8, bottom, top, 0.55))
        return merge(*pieces)

    base = stripe(-94, 94, 265, 292, 0)
    digits, letters = type_line(label, -76, 23), type_line("OHC", 20, 19)
    if sport:
        return {"white print": base, "black plastic": merge(digits, letters)}
    return {"white print": base, "blue enamel": digits, "orange plastic": letters}


def parts():
    for versions, finish, suffix in (
        ((L74, GXL, GT75, L81, GHIA, GT81), "blue enamel", "blue"),
        ((SP79, GHIAS, SP81), "chromed metal", "bright"),
        ((SP5,), "steel", "steel"),
    ):
        yield Part(
            "valve-cover-oval-" + suffix,
            versions,
            "Embossed Ford oval",
            "Óvalo estampado de tapa de válvulas",
            {finish: pressing()},
            group="engine",
            id="valve-cover",
            place=ENGINE,
            source="Cam cover crown measured. Relief estimated from bay-l-1980-2000-elbow and bay-1980-canister-distributor.",
        )
    for versions, label in (((L74,), "2000"), ((GXL, GT75), "2300"), ((SP79,), "2300")):
        sport = SP79 in versions
        yield Part(
            "timing-band-" + label + ("-sp" if sport else ""),
            versions,
            label + " OHC transfer",
            "Calcomanía " + label + " OHC",
            transfer(label, sport),
            group="engine",
            id="timing-cover",
            place=ENGINE,
            exact="photo",
            source="Measured timing cover. Printing estimated from bay-l-1980-2000-elbow and bay-sp-early-chrome-headers.",
        )
