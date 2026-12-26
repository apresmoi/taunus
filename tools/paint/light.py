"""The pictures of the photos, as light. Number plates and the plates with the car's own numbers are wiped out in all of them."""
import json
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image

import car
from photos import Photo

FLAT = car.root / "photos-flat"
LEVELS = np.arange(256) / 255
LINEAR = np.where(LEVELS <= 0.04045, LEVELS / 12.92, ((LEVELS + 0.055) / 1.055) ** 2.4).astype(np.float32)  # light for each grey level
BESIDE, FAR = 0.010, 8  # metres around a plate that are wiped out too, and up to which distance its numbers could be read


def flat_file(time):
    """The copy of a photo without sunlight, shadows and mirror images: see tools/colab/flatten.py."""
    return FLAT / f"{time}.jpg"


def picture(time):
    """The upright photo without lens distortion, as RGB: how its things look in soft, even light, if there is such a copy."""
    copy = flat_file(time)
    return wiped(np.asarray(Image.open(copy).convert("RGB")), time) if copy.exists() else original(time)


def original(time):
    """The same with the light that there was."""
    kept = car.WORK / f"pictures/{time}.jpg"
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        Photo(time).picture().save(kept, quality=96, subsampling=0)
    return wiped(np.asarray(Image.open(kept)), time)


def private():
    return json.loads((car.here / "photos.json").read_text())["private"]


@lru_cache
def plates():
    """The corners in the car of everything with a number that is nobody's business, and in which photos it can show."""
    found = [(np.array(area["corners"]), area["from"], area["to"]) for area in private() if "corners" in area]
    for surface in car.load(["body"]):
        if surface.node.endswith("-plate") and surface.material == "plate" and not surface.opened:
            low, high = surface.points.min(0), surface.points.max(0)
            back = np.sign(surface.points[:, 2].mean())  # it faces to the front or to the rear
            across = [(low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1])][::int(back)]
            slope = np.polyfit(surface.points[:, 1], surface.points[:, 2], 1)
            found.append((np.array([[x, y, np.polyval(slope, y)] for x, y in across]), "000000", "999999"))
    return found


def wiped(image, time):
    """The image without what stands on those plates: they get their average colour."""
    from cameras import load

    camera, areas = load().get(time), [np.array(area["pixels"]) for area in private() if area.get("photo") == time]
    for corners, first, last in plates() if camera else []:
        middle = corners.mean(0)
        out = np.cross(corners[1] - corners[0], corners[2] - corners[1])
        way = camera.position - middle
        if not first <= time <= last or way @ out <= 0 or np.linalg.norm(way) > FAR:
            continue
        wider = middle + (corners - middle) * (1 + 2 * BESIDE / np.linalg.norm(corners - np.roll(corners, 1, 0), axis=1).min())
        pixels, depth = camera.project(wider)
        if (depth > 0.1).all() and (pixels.max(0) > 0).all() and (pixels.min(0) < (camera.width, camera.height)).all():
            areas.append(pixels)
    for pixels in areas:
        mask = np.zeros(image.shape[:2], np.uint8)
        cv2.fillConvexPoly(mask, cv2.convexHull(np.round(pixels).astype(np.int32)), 1)
        if mask.any():
            image = image.copy()
            image[mask > 0] = image[mask > 0].mean(0)
    return image


def screen(light):
    """Light as grey levels of a screen, 0 to 255."""
    light = np.clip(light, 0, 1)
    return 255 * np.where(light <= 0.0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - 0.055)


def pyramid(image, levels=5):
    """The light in a picture, as it is and each time half as large."""
    images = [cv2.LUT(image, LINEAR)]
    while len(images) < levels:
        images.append(cv2.pyrDown(images[-1]))
    return images


def sample(image, x, y, how=cv2.INTER_LINEAR):
    """The colours of an image at any places, given in pixels from its corner; the middle of its first pixel is at 0.5."""
    shape, wide = x.shape, 8192
    if not x.size:
        return np.zeros((*shape, *image.shape[2:]), np.float32)
    x, y = (np.resize(places.ravel(), (-(-places.size // wide), wide)).astype(np.float32) - 0.5 for places in (x, y))
    found = np.concatenate([cv2.remap(image, x[i:i + wide], y[i:i + wide], how, borderMode=cv2.BORDER_REPLICATE) for i in range(0, len(x), wide)])
    return found.reshape(-1, *image.shape[2:])[:int(np.prod(shape))].reshape(*shape, *image.shape[2:]).astype(np.float32)


def sample_at(images, pixels, level, how=cv2.INTER_LINEAR):
    """The light at these pixels of a pyramid, taken from its levels: 1 is half size, and between two levels it mixes."""
    level = np.clip(level, 0, len(images) - 1)
    found = np.zeros((len(pixels), 3), np.float32)
    for number, image in enumerate(images):
        share = np.maximum(1 - np.abs(level - number), 0)
        here = np.flatnonzero(share > 0.01)
        if len(here):
            # pyrDown keeps the middle of the first pixel where it is
            places = (pixels[here] - 0.5) / 2**number + 0.5
            found[here] += share[here, None] * sample(image, places[:, 0], places[:, 1], how if number == 0 else cv2.INTER_LINEAR)
    return found
