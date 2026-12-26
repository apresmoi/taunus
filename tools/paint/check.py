"""Checks what paint.py has written: python tools/paint/check.py

The copies of the models may differ from them only in places in the image, and in corners doubled for that. The images must
be small enough, clear in their corner, and carry no metadata.
"""
import json

import numpy as np
from PIL import Image

import car
import paint
from glb import Glb

SAME = 2e-5  # metres


def triangles(glb, primitive, name):
    """What the three corners of each triangle have."""
    return glb.array(primitive["attributes"][name])[glb.array(primitive["indices"]).ravel()].reshape(-1, 3, 3)


def ordered(*values):
    """Rows of numbers in an order of their own, so that two lists of the same triangles become equal."""
    rows = np.concatenate([value.reshape(len(value), -1) for value in values], axis=1).round(5) + 0.0
    return rows[np.lexsort(rows.T)]


def check(group):
    model, copy = Glb(car.model_file(group)), Glb(paint.OUT / f"{group}.glb")
    for part in ("nodes", "scenes", "materials", "extensionsUsed"):
        assert model.scene.get(part) == copy.scene.get(part), f"{part} differ"
    placed = 0
    for ours, theirs in zip(model.scene["meshes"], copy.scene["meshes"], strict=True):
        assert {**ours, "primitives": 0} == {**theirs, "primitives": 0}
        for one, other in zip(ours["primitives"], theirs["primitives"], strict=True):
            assert one["material"] == other["material"]
            before, after = (ordered(triangles(glb, entry, "POSITION"), triangles(glb, entry, "NORMAL")) for glb, entry in ((model, one), (copy, other)))
            assert before.shape == after.shape and np.abs(before - after).max(initial=0) <= SAME, "triangles differ"
            if "TEXCOORD_0" in other["attributes"]:
                places = copy.array(other["attributes"]["TEXCOORD_0"])
                assert places.min() >= 0 and places.max() <= 1, "places outside the image"
                placed += 1
    file = paint.OUT / f"{group}.webp"
    image = Image.open(file)
    assert image.size == (paint.SIZE,) * 2 and image.mode == "RGBA" and file.stat().st_size <= paint.BYTES
    assert not image.info.get("exif") and not image.info.get("xmp") and not image.info.get("icc_profile"), "metadata"
    alpha = np.asarray(image)[:, :, 3]
    assert not alpha[:16, :16].any(), "the corner isn't clear"
    parts = json.loads((paint.OUT / f"{group}.json").read_text())["parts"]
    names = {node["name"] for node in model.scene["nodes"]}
    assert not parts.keys() - names, "unknown parts"
    assert not parts.keys() & {"front-plate", "rear-plate"}, "a number plate is painted"
    print(f"{group}: {placed} shapes with places, {sum(part['seen'] > 0 for part in parts.values())} parts painted, {(alpha > 127).mean():.0%} of the image, {file.stat().st_size / 1e6:.1f} MB" + (", OUT OF DATE" if paint.changed(group) else ""))


if __name__ == "__main__":
    for group in car.GROUPS:
        check(group)
