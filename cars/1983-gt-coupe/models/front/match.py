"""How far the model lies from the spots read in the photos (photo-spots.json).

Usage: ~/.venvs/taunus-front/bin/python cars/1983-gt-coupe/models/front/match.py

For every spot: where its photos put it, how far their lines of sight miss each other, and how far the same feature of the
model is away, in millimetres and in pixels of a photo 3131 wide.
"""
import json

import numpy as np

import measurements as M
from draw import Photo, here
from shapes import vec
from steering import INNER, ROD, ROD_END, pressure_line, return_line
from suspension import (JOINT_BOLTS, KINGPIN, LINK_AXIS, LINK_LOW, LINK_TOP, LOWER, MOUNT, MOUNT_IN, MOUNT_UP, PLATE_BOLTS, PLATE_UP, RACK_BOLTS_Z, SADDLE, TIP, UPPER, X, Y, Z)

_plate = MOUNT + MOUNT_IN * (6.2 + M.MOUNT_LENGTH)
SPOTS = {
    "tie-rod-end-cap": ROD_END - KINGPIN * 15, "tie-rod-lock-nut": INNER + ROD * (np.linalg.norm(ROD_END - INNER) - M.ROD_END_LONG - 5.7), "upper-ball-stud-end": UPPER - KINGPIN * 64,
    "lower-ball-nut": LOWER + KINGPIN * 59, "lower-ball-plate-bolt": JOINT_BOLTS[0] + Y * 5, "stabiliser-link-bolt": LINK_LOW + LINK_AXIS * 1, "stabiliser-link-top": LINK_TOP + LINK_AXIS * 2,
    "upper-plate-bolt-front": PLATE_BOLTS[0] - PLATE_UP * 9, "upper-plate-bolt-rear": PLATE_BOLTS[1] - PLATE_UP * 9, "upper-plate-bolt-outer": PLATE_BOLTS[2] - PLATE_UP * 9,
    "shield-drain-hole": vec(*M.SHIELD_HOLE), "lower-arm-pivot-bolt": vec(*M.LOWER_PIVOT) + Z * 58, "strut-rod-front-end": TIP, "stabiliser-mounting-collar": vec(M.BAR_BUSH + 24, *M.BAR_PATH[6][1:]),
    "rack-clamp-bolt": vec(M.RACK_CLAMP, SADDLE + 9, RACK_BOLTS_Z[1]), "rack-clamp-bolt-end": vec(M.RACK_CLAMP, SADDLE + 4 - M.RACK_CLAMP_BOLT, RACK_BOLTS_Z[1]),
    "engine-mount-stud-end": MOUNT - MOUNT_IN * 11.8, "engine-mount-nut": MOUNT - MOUNT_IN * 4, "mount-bracket-corner": _plate - MOUNT_UP * 43 - Z * 51,
    "mount-bracket-rear-leg": vec(121, *M.BRACKET_REACH[0]),
    "mount-bracket-front-leg": vec(126, *M.BRACKET_REACH[3]),
    "pressure-pipe-bend": pressure_line, "pressure-pipe-slope": pressure_line, "pressure-pipe-sleeve": pressure_line, "return-pipe-bend": return_line, "return-pipe-level": return_line,
}


def main():
    rows, photos = [], {}
    for spot in json.loads((here / "photo-spots.json").read_text())["spots"]:
        side = 1 if spot["side"] == "left" else -1
        a, b, lines = np.zeros((3, 3)), np.zeros(3), []
        for time, pixel in spot["pixels"].items():
            p = photos.setdefault(time, Photo(time))
            d = p.ray(pixel)
            m = np.eye(3) - np.outer(d, d)
            a, b = a + m, b + m @ p.position
            lines.append((p, d, pixel))
        seen = np.linalg.solve(a, b)
        model = SPOTS[spot["spot"]]
        if callable(model):                                     # a pipe: the nearest point of its middle line
            line = model()
            model = line[np.argmin(np.linalg.norm(line - seen, axis=1))]
        else:
            model = model * (side, 1, 1)
        miss = max(np.linalg.norm(np.cross(seen - p.position, d)) for p, d, _ in lines)
        off = np.mean([np.linalg.norm(p.pixel(model) - q) for p, _, q in lines])
        rows.append((np.linalg.norm(model - seen), off))
        print(f"{spot['spot']:27} {spot['side']:5} seen at {np.array2string(seen.round(0), precision=0):24} lines miss by {miss:4.1f}   model {np.array2string((model - seen).round(0)):18} = {rows[-1][0]:5.1f} mm, {off:5.1f} px")
    mm, px = np.array(rows).T
    print(f"{len(rows)} spots: median {np.median(mm):.1f} mm and {np.median(px):.0f} pixels; nine in ten within {np.percentile(mm, 90):.0f} mm and {np.percentile(px, 90):.0f} pixels")


if __name__ == "__main__":
    main()
