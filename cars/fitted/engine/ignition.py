"""Breaker ignition. Dimensions below in mm from the cap roof, +Z up its shaft.

Looking down the shaft, turn the rotor and cam clockwise at half crank speed.
The four measured boots are not quite square. Centre each spark on the corresponding
brass sector at -35.31 degrees minus successive quarter turns, order 1-3-4-2. At rest the rotor faces 1. Rotate
the arm and moving point about (14,-16,-57) parallel to Z, 0 to -0.82 degrees
for 0.40 mm separation [e]. The rubbing block travels 0.23 mm. The plate and
both points follow vacuum advance together. Flyweights pivot at (+/-18,0)
outwards up to 8 degrees [e], independently of shaft rotation.
"""

from covers import A, ENGINE
from kit import (
    VERSIONS,
    Frame,
    Part,
    at,
    box,
    cylinder,
    disc,
    merge,
    np,
    outline,
    plate,
    rect,
    rod,
    slot,
    smooth,
    sweep,
    tube,
    turned,
)

# [m] accessories/ignition.py. The cap lip is at -52, shaft radius 6.
D = A["DISTRIBUTOR"]
LOCAL = Frame(D["top"], z=D["axis"], x=(1, 0, 0)).moved(0, 0, -25)
DIST = Frame(ENGINE(LOCAL.origin), x=ENGINE.way(LOCAL.axes[:, 0]), z=ENGINE.way(LOCAL.axes[:, 2]))
TOWERS = {k: np.arctan2(*LOCAL.local(b)[1::-1]) for k, (b, _) in A["CAP_BOOTS"].items()}
METAL = "brass"
DARK = "black painted steel"


def radial(shape, a):
    return at(shape, (0, 0, 0), x=(np.cos(a), np.sin(a), 0))


def parts():
    # [c 290-297] Internals scaled to the measured cap and shaft [e].
    def item(key, en, es, shape, material="", identity="distributor"):
        return Part(
            "breaker-" + key,
            VERSIONS,
            en,
            es,
            shape,
            material,
            group="accessories",
            place=DIST,
            id=identity,
            source="Ford drawings 290–297 and workshop manual 257–260. Measured shaft, cap and boots. Internal dimensions estimated.",
        )

    # Omit the electronic socket cast into the owner's housing. [m] Vacuum
    # flange and the stepped spigot match the measured clamp and diaphragm.
    bowl = turned([(12, -86), (24, -86), (33, -74), (35, -70), (35, -52), (32, -52), (32, -69), (29, -72), (12, -76)], 48)
    neck = turned([(7, -127.6), (13.4, -127.6), (13.4, -95.1), (19, -95.1), (22, -85), (7, -85)])
    yield item(
        "housing",
        "Distributor body",
        "Cuerpo del distribuidor",
        bowl + neck + radial(box(29, 41, -11, 11, -70, -58), np.radians(-8.6)),
        "brushed aluminium",
    )

    # Carbon brush, sprung central strip and four inserts. A 0.8 mm air gap
    # separates the tip at R21.5 from the inner faces at R22.3.
    yield item(
        "terminals",
        "Cap electrodes and carbon brush",
        "Electrodos y carbón de la tapa",
        {
            METAL: merge(
                *(radial(box(22.3, 28, -4, 4, -26, -4), TOWERS[1] - i * np.pi / 2) for i in range(4)),
                *(
                    rod(
                        (25 * np.cos(TOWERS[1] - i * np.pi / 2), 25 * np.sin(TOWERS[1] - i * np.pi / 2), -6),
                        (23 * np.cos(a), 23 * np.sin(a), 5),
                        2.8,
                    )
                    for i, a in enumerate(TOWERS.values())
                ),
            ),
            "black plastic": cylinder(3, -22.4, -3, 20),
        },
    )
    rotor = cylinder(11, -46, -24) - cylinder(6.3, -47, -32)
    yield item(
        "rotor",
        "Distributor rotor",
        "Rotor del distribuidor",
        {
            "black plastic": radial(rotor + plate(slot((0, 0), (13, 0), 7), -32, -24), TOWERS[1]),
            METAL: radial(plate(rect(-14, 21.5, -3.2, 3.2, 1), -24, -22.4), TOWERS[1]),
        },
    )

    # Two slotted mounting ears and a through bush for the cam.
    bed = disc(32, sides=48) - disc(10.7)
    bed -= slot((-14, -16), (-6, -21), 3.5)
    bed -= slot((-2, -17), (6, -16), 2.4)
    for s in (-1, 1):
        bed -= slot((-4, s * 26), (4, s * 26), 1.8)
    yield item(
        "plate",
        "Breaker plate",
        "Placa portaplatinos",
        merge(
            plate(bed, -62, -60),
            rod((14, -16, -60), (14, -16, -50), 2),
            *(rod((0, s * 26, -60), (0, s * 26, -58), 3.4) for s in (-1, 1)),
        ),
        "steel",
    )
    t = np.arange(80) * np.pi / 40
    r = 10 + 0.115 * (1 - np.cos(4 * t))
    cam = outline(np.c_[r * np.cos(t), r * np.sin(t)]) - disc(6.1)
    yield item("cam", "Four-lobe cam", "Leva de cuatro lóbulos", plate(cam, -64, -46, 0.45), DARK)
    arm = slot((14, -16), (14, 12), 2.2) - disc(2.03, (14, -16), 16)
    yield item(
        "arm",
        "Breaker arm and rubbing block",
        "Martillo de platinos",
        {
            "steel": merge(
                plate(arm, -58, -54),
                turned([(2.05, -60), (3.5, -60), (3.5, -52), (2.05, -52)], 20).translate((14, -16, 0)),
                box(13, 15, 9, 15, -58, -51),
            ),
            "dark grey plastic": plate(rect(10, 13, -2, 2, 0.8), -59, -53),
        },
    )
    yield item(
        "moving-point", "Moving contact", "Platino móvil", rod((11, 12, -55), (13, 12, -55), 1.9), "polished aluminium"
    )
    yield item(
        "fixed-point",
        "Stationary contact",
        "Platino fijo",
        merge(
            rod((8, 12, -55), (11, 12, -55), 1.9),
            box(6, 8, 10, 17, -60, -52),
            plate(slot((7, 16), (7, 22), 3), -60, -58),
            rod((7, 21, -58), (7, 21, -56), 2),
        ),
        "polished aluminium",
    )
    yield item(
        "spring",
        "Contact spring",
        "Fleje de platinos",
        sweep(
            [(-0.3, -2), (0.3, -2), (0.3, 2), (-0.3, 2)],
            smooth([(16, 10, -56), (20, 1, -56), (22, -10, -56), (20, -17, -56)], 2),
            hint=(0, 0, 1),
        ),
        "steel",
    )

    for s, side in ((1, "a"), (-1, "b")):
        weight = outline([(13, -3), (22, -4), (25, 2), (21, 12), (13, 19), (4, 21), (4, 14), (12, 9)], 2)
        yield item(
            "weight-" + side,
            "Centrifugal weight",
            "Contrapeso de avance",
            radial(plate(weight - disc(2, (18, 0), 16), -69, -65, 0.5), 0 if s == 1 else np.pi),
            DARK,
        )
        t = np.linspace(0, 16 * np.pi, 81)
        path = np.c_[s * np.linspace(-11, 10, len(t)), s * (20 + 1.15 * np.cos(t)), -64 + 1.15 * np.sin(t)]
        yield item("return-" + side, "Advance spring", "Resorte de avance", tube(path, 0.34, 6), "steel")
    yield item(
        "carrier",
        "Advance weight carrier",
        "Portacontrapesos",
        merge(
            plate(disc(23) - disc(9.1), -71, -69),
            *(
                rod((s * x, s * y, -70), (s * x, s * y, -63), r, 12)
                for s in (-1, 1)
                for x, y, r in ((18, 0, 2), (-11, 20, 1), (10, 20, 1))
            ),
        ),
        "steel",
    )

    # [e] Rolled can, insulated end, earth clip and flexible lead.
    yield item(
        "condenser",
        "Ignition condenser",
        "Condensador del distribuidor",
        {
            "steel": merge(
                rod((-20, -12, -53), (-20, 11, -53), 6.4, 24),
                rod((-20, 10, -53), (-20, 12, -53), 6.9, 24),
                at(turned([(6.4, -3), (7.2, -3), (7.2, 3), (6.4, 3)], 24), (-20, 0, -53), (0, 1, 0)),
            ),
            "black rubber": merge(
                rod((-20, 12, -53), (-20, 14, -53), 4),
                tube(
                    smooth(
                        [
                            (-20, 14, -53),
                            (-13, 22, -53),
                            (0, 26, -52),
                            (15, 21, -52),
                            (24, 10, -54),
                            (26, -5, -54),
                            (20, -17, -56),
                        ],
                        3,
                    ),
                    1,
                ),
            ),
        },
    )
    stud = (24, -24, -56)
    yield item(
        "terminal",
        "Insulated primary terminal",
        "Borne aislado del distribuidor",
        {
            "black rubber": rod((21, -21, -56), (27, -27, -56), 3.5),
            "steel": merge(rod((20, -17, -56), stud, 1.2), rod(stud, (29, -29, -56), 1.6)),
        },
    )
    # [m] Follow the measured harness past the servo. The violet resistance
    # lead is already in wiring/loom-coil (manual p257), on the rear stud.
    path = [
        (282, 832, 953),
        (284, 824, 963),
        (295, 828, 967),
        *A["MODULE_CABLE"][:-2],
        DIST(45, -12, -32),
        DIST(29, -29, -56),
    ]
    yield Part(
        "breaker-coil-wire",
        VERSIONS,
        "Coil negative lead",
        "Cable de bobina a platinos",
        tube(smooth(path, 6), 1.6, 8),
        "black rubber",
        group="accessories",
        id="ignition-module-cable",
        source="Measured coil negative stud and harness route. Single wire and ends estimated, manual 257.",
    )
