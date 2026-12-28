"""Shared 74/80 front. Install before panels are sampled on either body."""

import numpy as np
import measurements as M
import shell as S

base_deck, base_nose = S.deck_y, S.nose_z


def ridge(z, x):
    raised = S.smooth_step((S.hood_crease_x(z) + 0.027 - np.abs(x)) / 0.054)
    return base_deck(z, x) + M.RIDGE * S.smooth_step((z - 0.78) / 0.5) * raised


def prow(x, y):
    point = S.smooth_step(1 - np.abs(x) / M.PROW_WIDTH)
    return base_nose(x, y) + M.PROW * point * S.smooth_step((y - 0.46) / 0.09)


S.deck_y, S.nose_z = ridge, prow
import fittings as F
from mesh import Part, unit


def face(uv):
    x, y = uv.T
    q = np.column_stack((x, y, prow(x, y)))
    return q, unit(
        np.column_stack(
            ((prow(x - 0.0001, y) - prow(x + 0.0001, y)) / 0.0002, np.full_like(x, -M.NOSE_LEAN), np.ones_like(x))
        )
    )


def driving():
    # [c] p201, [g] reflector section and clear lens bow
    x, y, r = M.DRIVING
    p, n = face(np.array([[x, y]]))
    part = Part()
    for mat, section in [
        (
            "chrome",
            [
                (r, -0.04),
                (r, 0.005),
                (r - 0.003, 0.01),
                (r - 0.01, 0.01),
                (r - 0.011, 0.005),
                (r - 0.018, -0.014),
                (0.035, -0.031),
                (0, -0.034),
            ],
        ),
        ("clear", [(r - 0.009, 0.007), (0.055, 0.014), (0.036, 0.019), (0, 0.022)]),
    ]:
        part.lathe(mat, section, 40, p[0], n[0], 50)
    return part


def grille(trim="gt"):
    # [c] p27 fig 3. [p] AR00, EU06. [g] backing depth and centre plaque
    p = Part()
    bright = trim == "gxl"
    for y in np.linspace(*M.BARS):
        cx, cy, radius = M.DRIVING
        half = np.sqrt(max(0, radius**2 - (y - cy) ** 2))
        for start, end, samples in [(-0.458, -cx - half, 3), (-cx + half, cx - half, 25), (cx + half, 0.458, 3)]:
            x = np.linspace(start, end, samples)
            q, n = face(np.column_stack((x, np.full_like(x, y))))
            p.sweep(
                "chrome" if bright else "trim",
                [(-0.003, -0.009), (0.003, -0.009), (0.003, 0.001), (-0.003, 0.001)],
                q,
                n,
            )
    x = np.linspace(-0.73, 0.73, 51)
    rows = [face(np.column_stack((x, np.full_like(x, y))))[0] - [0, 0, 0.075] for y in (0.536, 0.741)]
    p.loft("dark", rows, False)
    edge = F.rect(*M.GRILLE_EDGE, 0.022)
    F.frame(p, "trim", F.P.dense(edge, 0.045), face, 0.022, 0.002, 0.05)
    F.frame(p, "chrome", F.P.dense(edge, 0.045), face, 0.007, 0.006, 0.01)
    if not bright:
        F.frame(
            p,
            "chrome" if trim == "gt" else "trim",
            F.rect(-0.059, 0.059, 0.608, 0.668, 0.009),
            face,
            0.005,
            0.012,
            0.006,
        )
        F.letters(
            p,
            "red" if trim == "gt-sp" else "chrome",
            "GT",
            lambda uv: face(uv + [0, 0.638]),
            0.071,
            0.032,
            0.013,
            0.003,
        )
    return p


def plate(front):
    y, z = M.PLATES[0 if front else 1]
    p = Part().block("plate", (-0.16, y - 0.06, z - 0.004), (0.16, y + 0.06, z + 0.004), 0.003)

    # [g] hidden steel hangers behind the blank plate
    for x in (-0.095, 0.095):
        z0, z1 = sorted((z, z - (0.027 if front else -0.027)))
        p.block("steel", (x - 0.009, y, z0), (x + 0.009, y + 0.09, z1), 0.002)
    return p


def install():
    F.P.front_panel = valance
    F.bumper = blade
    F.P.wheel_house = wheel_house
    F.nose, F.fog_lamp, F.grille, F.plate = face, driving, grille, plate
    F.P.lamp_panel = lambda: Part().block("inner", (-0.72, 0.538, 1.807), (0.72, 0.731, 1.815), 0.002)


def blade(front):
    # [c] 27,98 and [p] AR10, EU02. Chrome returns and rubber impact strip.
    p = original_bumper(front)
    ends = p.faces["trim"]
    for i in reversed(range(len(ends))):
        points, _, _ = ends[i]
        if np.min(np.abs(points[:, 0])) > 0.65:
            p.faces["chrome"].append(ends.pop(i))
    return p


original_bumper = F.bumper

original_well = F.P.wheel_house


def wheel_house(front, right=False):
    part = original_well(front, right)
    if front:
        x, r, low = M.WELL_BACK
        a = np.radians(F.P.steps(4, 183, 6))
        z = M.WHEELBASE / 2 + r * np.cos(a)
        upper = np.column_stack((np.full_like(a, x), M.HUB_Y + r * np.sin(a), z))
        lower = upper.copy()
        lower[:, 1] = low - 0.061 * np.sin(a) ** 2  # [g] stay above skirt ends
        part.loft("inner", [lower, upper], False)
    return part


original_panel = F.P.front_panel


def valance():
    # [g] dark backing in the intake, inboard of the curved chin
    p = original_panel()
    w, lo, hi = M.DAM_OPENING
    z = float(prow(w, lo)) - 0.035
    return p.block("dark", (-w - 0.01, lo - 0.008, z), (w + 0.01, hi + 0.008, z + 0.003))
