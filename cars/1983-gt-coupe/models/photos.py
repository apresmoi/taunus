"""Measures in the photos of the car: where the camera stood, which line a pixel lies on, where such lines meet.

  photos.py list                                     the photos with a known camera, and what they show
  photos.py crop out.jpg 162330 [x0 y0 x1 y1]        a photo or a part of it, with a ruler of pixels at its edges
            [--width 1500] [--brighten 1.6]
  photos.py meet 162330:1200,640 162333:905,700      the point that these pixels show, and by how many pixels each misses it

In code: Photo("162330").project(points), .ray(pixels), .picture(), and meet({"162330": (1200, 640), ...}).

Places are in the car's frame (see FORMAT.md), in metres. Pixels are those of the upright photo without its lens
distortion, `width` x `height` of them, as `crop` shows them. Two photos from clearly different sides give a place to
about 5 mm, three or more also tell whether they agree. Needs numpy, scipy, opencv and Pillow.
"""
import argparse
import io
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[3] / "tools"))
from places import MINE, MORE_PHOTOS, ORIGINALS, PUBLISHED

import cv2
import numpy as np
from PIL import Image, ImageCms, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation

import frame

here = Path(__file__).resolve().parent
# The phone's lens at 1x for photos 3200 px wide, as in tools/photos.py
LENS, LENS_WIDTH = np.array([[2176.3, 0, 1600], [0, 2172.2, 747], [0, 0, 1]]), 3200
DISTORTION = np.array([0.0535, -0.0583, 0.0009, 0.0045])
TURNS = {1: (0, None), 3: (180, Image.ROTATE_180), 6: (90, Image.ROTATE_270), 8: (-90, Image.ROTATE_90)}
EXIF, ZOOM = 0x8769, 41988
SRGB = ImageCms.createProfile("sRGB")

_published = {camera["file"][9:15]: camera for camera in json.loads((PUBLISHED / "private/photos/cameras.json").read_text())}
_corrected = json.loads((MINE / "cameras.json").read_text())["cameras"]
TIMES = sorted(_published.keys() | _corrected.keys())


class Photo:
    def __init__(self, time):
        self.time = time
        self.area = _published[time]["area"] if time in _published else "Underneath"
        if time in _corrected:
            camera = _corrected[time]
            self.width, self.height, self.focal = camera["width"], camera["height"], camera["focal"]
            self.position, self.rotation = np.array(camera["position"]), np.array(camera["rotation"])
        else:
            camera = _published[time]
            turn = TURNS[camera["exifOrientation"]][0]
            size = camera["width"], camera["height"]
            self.width, self.height = size if abs(turn) != 90 else size[::-1]
            self.focal = camera["focalPx"]
            self.position = frame.level_to_car([camera["position"]])[0]
            upright = Rotation.from_quat(camera["quaternion"]) * Rotation.from_euler("z", turn, degrees=True)
            self.rotation = (frame._place.inv() * upright).as_matrix()  # its columns: right, up and back in the car

    def project(self, points):
        """The pixels of these places, and how far they are in front of the camera."""
        right, up, back = ((np.atleast_2d(points) - self.position) @ self.rotation).T
        depth = np.where(np.abs(back) > 1e-6, -back, 1e-6)
        return np.column_stack([self.width / 2 + self.focal * right / depth, self.height / 2 - self.focal * up / depth]), depth

    def ray(self, pixels):
        """The camera's place, and the directions in which these pixels look."""
        x, y = np.atleast_2d(np.asarray(pixels, float)).T
        ways = np.column_stack([x - self.width / 2, self.height / 2 - y, np.full(len(x), -self.focal)]) @ self.rotation.T
        return self.position, ways / np.linalg.norm(ways, axis=1, keepdims=True)

    def picture(self, scale=1.0):
        """The upright photo without lens distortion, `scale` times `width` wide."""
        name = f"20261224_{self.time}.jpg"
        original = Image.open(next(path for path in (ORIGINALS / name, MORE_PHOTOS / name) if path.exists()))
        exif, profile = original.getexif(), original.info.get("icc_profile")
        turn = TURNS[exif.get(274, 1)][1]
        zoomed = exif.get_ifd(EXIF).get(ZOOM, 1) > 1
        image = original.convert("RGB")
        if profile:
            image = ImageCms.profileToProfile(image, ImageCms.ImageCmsProfile(io.BytesIO(profile)), SRGB)
        lying = turn in (Image.ROTATE_90, Image.ROTATE_270)
        width, height = (self.height, self.width) if lying else (self.width, self.height)
        size = round(width * scale), round(height * scale)
        flat = np.array([[self.focal * scale, 0, size[0] / 2], [0, self.focal * scale, size[1] / 2], [0, 0, 1]])
        if zoomed:  # another lens, or only the middle of this one: the distortion is too small to matter
            focal = self.focal * image.width / width
            lens, distortion = np.array([[focal, 0, image.width / 2], [0, focal, image.height / 2], [0, 0, 1]]), np.zeros(4)
        else:
            lens, distortion = LENS.copy(), DISTORTION
            lens[:2] *= image.width / LENS_WIDTH
        maps = cv2.initUndistortRectifyMap(lens, distortion, None, flat, size, cv2.CV_32FC1)
        image = Image.fromarray(cv2.remap(np.asarray(image), *maps, cv2.INTER_CUBIC))
        return image.transpose(turn) if turn is not None else image


def meet(pixels):
    """The place that one pixel in each of several photos shows, and by how many pixels each of them misses it."""
    seen = [(Photo(time), pixel) for time, pixel in pixels.items()]
    lines = [(photo.position, photo.ray(pixel)[1][0]) for photo, pixel in seen]
    place, weights = None, np.ones(len(lines))
    for _ in range(6):  # a pixel is worth more the closer the camera was
        across = [weight * (np.eye(3) - np.outer(way, way)) for (_, way), weight in zip(lines, weights)]
        place = np.linalg.solve(sum(across), sum(m @ start for m, (start, _) in zip(across, lines)))
        weights = [1 / ((place - start) @ (place - start)) for start, _ in lines]
    return place, {photo.time: float(np.linalg.norm(photo.project(place)[0][0] - pixel)) for photo, pixel in seen}


def crop(photo, box, width, brighten):
    """Part of a photo, enlarged, with the pixels of the whole photo written along its edges."""
    left, top, right, bottom = box or (0, 0, photo.width, photo.height)
    zoom = width / (right - left)
    scale = min(zoom, 4000 / LENS_WIDTH)  # no more than the original has
    image = photo.picture(scale).crop([round(edge * scale) for edge in (left, top, right, bottom)])
    image = image.resize((width, round((bottom - top) * zoom)), Image.LANCZOS)
    if brighten != 1:
        image = image.point([round(255 * (level / 255) ** (1 / brighten)) for level in range(256)] * 3)
    draw, font = ImageDraw.Draw(image), ImageFont.load_default(14)
    step = next(step for step in (10, 20, 50, 100, 200, 500, 1000) if step * zoom >= 70)
    ink = {"fill": "yellow", "font": font, "stroke_width": 2, "stroke_fill": "black"}
    for x in range(int(np.ceil(left / step)) * step, int(right), step):
        at = (x - left) * zoom
        draw.line([(at, 0), (at, 8)], fill="yellow", width=2)
        draw.text((at + 3, 6), str(x), **ink)
    for y in range(int(np.ceil(top / step)) * step, int(bottom), step):
        at = (y - top) * zoom
        draw.line([(0, at), (8, at)], fill="yellow", width=2)
        draw.text((10, at - 8), str(y), **ink)
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    cut = commands.add_parser("crop")
    cut.add_argument("out")
    cut.add_argument("time")
    cut.add_argument("box", type=float, nargs="*")
    cut.add_argument("--width", type=int, default=1500)
    cut.add_argument("--brighten", type=float, default=1)
    commands.add_parser("meet").add_argument("pixels", nargs="+")
    given = parser.parse_args()
    if given.command == "list":
        for photo in map(Photo, TIMES):
            print(photo.time, photo.area, f"{photo.width} x {photo.height}", "from", photo.position.round(2), "looking", (-photo.rotation[:, 2]).round(2))
    elif given.command == "crop":
        crop(Photo(given.time), given.box, given.width, given.brighten).save(given.out, quality=90)
    else:
        place, misses = meet({time: tuple(map(float, pixel.split(","))) for time, pixel in (pair.split(":") for pair in given.pixels)})
        print("place", place.round(4), " misses", {time: round(miss, 1) for time, miss in misses.items()})


if __name__ == "__main__":
    main()
