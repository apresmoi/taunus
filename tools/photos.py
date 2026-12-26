"""Prepare the photos and their viewpoints for the website and for parts.py.

Usage: python photos.py <scene.npz> <photos-folder> <flat-folder>

scene.npz comes from colab/prepare.py. <photos-folder> is searched, with its subfolders, for the
original photos. Everything written here has its lens distortion removed, is turned upright and
carries no metadata: the originals hold GPS coordinates.

  <flat-folder>/         full-size copies, for parts.py

and in the private folder of the car's files for the website:

  photos/                thumbnails and medium-size copies
  photos/cameras.json    all photos, in coordinates in which the road is level
  photos/level.json      the turn from the coordinates of the engine's scan to these
  scan/cameras.json      the photos of the engine page, in the coordinates of its scan
  cabin/cameras.json     the photos that the inside page visits

areas.json, next to this script, says what the photos show and which pages use them, by the time in
their file names (from, to).
"""
import io
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageCms
from scipy.spatial.transform import Rotation

from places import PRIVATE, ROOT

# The lens of the Galaxy S23 Ultra at 1x for photos 3200 px wide, as solved by colab/solve.py.
SOLVED_WIDTH = 3200
LENS = np.array([[2176.3, 0, 1600], [0, 2172.2, 747], [0, 0, 1]])
DISTORTION = np.array([0.0535, -0.0583, 0.0009, 0.0045])
SIZES = {"thumbs": (320, 72), "large": (1400, 76)}  # longest side in pixels, JPEG quality
ORIENTATION, EXIF, FOCAL_35MM = 274, 0x8769, 41989
TURNS = {3: Image.ROTATE_180, 6: Image.ROTATE_270, 8: Image.ROTATE_90}
FLIP = np.diag([1.0, -1.0, -1.0])  # from cameras that look along +Z with Y down to -Z with Y up
SRGB = ImageCms.createProfile("sRGB")


def level_road(points):
    """The turn that makes the road horizontal, and its height then. Most of the low points lie on it."""
    x, y, z = points.T
    low = points[(y < -0.35) & (y > -1.1) & (abs(x) < 4) & (z > -7) & (z < 4)]
    random, best = np.random.default_rng(0), np.zeros(len(low), bool)
    for _ in range(4000):
        a, b, c = low[random.choice(len(low), 3, replace=False)]
        up = np.cross(b - a, c - a)
        if np.linalg.norm(up) < 0.5:
            continue
        up /= np.linalg.norm(up)
        if abs(up[1]) < 0.97:
            continue
        near = np.abs((low - a) @ up) < 0.02
        if near.sum() > best.sum():
            best = near
    road = low[best]
    up = np.linalg.svd(road - road.mean(0))[2][2]
    up *= np.sign(up[1])
    level = Rotation.align_vectors([[0, 1, 0]], [up])[0]
    return level, float(level.apply(road)[:, 1].mean())


def main(scene_file, photo_folder, flat_folder):
    scene, flat_folder = np.load(scene_file), Path(flat_folder)
    originals = {path.name: path for path in Path(photo_folder).rglob("*.jpg") if ROOT / "web" not in path.parents}
    chosen = json.loads(Path(__file__).with_name("areas.json").read_text())
    areas, pages = chosen["areas"], chosen["pages"]
    level, ground = level_road(scene["points"])
    for folder in (flat_folder, PRIVATE / "scan", PRIVATE / "cabin", *(PRIVATE / "photos" / size for size in SIZES)):
        folder.mkdir(parents=True, exist_ok=True)

    def within(name, spans):
        return any(start <= Path(name).stem[-6:] <= end for start, end in spans)

    def area_of(name):
        return next(area for area, spans in areas.items() if within(name, spans))

    def prepare(k):
        name = str(scene["names"][k])
        original = Image.open(originals[name])
        exif = original.getexif()
        orientation = exif.get(ORIENTATION, 1)
        zoomed = exif.get_ifd(EXIF).get(FOCAL_35MM, 23) >= 40
        profile = original.info.get("icc_profile")
        photo = original.convert("RGB")
        photo = photo.resize((SOLVED_WIDTH, round(photo.height * SOLVED_WIDTH / photo.width)), Image.LANCZOS)
        if profile:
            photo = ImageCms.profileToProfile(photo, ImageCms.ImageCmsProfile(io.BytesIO(profile)), SRGB)

        width, height = (int(v) for v in scene["size"][k])
        solved = scene["lens"][k]
        focal = float(solved[0, 0] + solved[1, 1]) / 2
        plain = np.array([[focal, 0, width / 2], [0, focal, height / 2], [0, 0, 1]])
        lens, distortion = (solved, np.zeros(4)) if zoomed else (LENS, DISTORTION)
        maps = cv2.initUndistortRectifyMap(lens, distortion, None, plain, (width, height), cv2.CV_32FC1)
        flat = Image.fromarray(cv2.remap(np.asarray(photo), *maps, cv2.INTER_LINEAR))
        if orientation in TURNS:
            flat = flat.transpose(TURNS[orientation])
        flat.save(flat_folder / name, quality=92)
        for size, (side, quality) in SIZES.items():
            copy = flat.copy()
            copy.thumbnail((side, side), Image.LANCZOS)
            Image.fromarray(np.asarray(copy)).save(PRIVATE / "photos" / size / name, quality=quality, optimize=True, progressive=True)

        camera = np.linalg.inv(scene["world_to_camera"][k])
        turn = Rotation.from_matrix(camera[:3, :3] @ FLIP)

        def row(to):
            return {
                "file": name, "area": area_of(name),
                "position": to.apply(camera[:3, 3]).round(5).tolist(), "quaternion": (to * turn).as_quat().round(6).tolist(),
                "exifOrientation": orientation, "width": width, "height": height, "focalPx": round(focal, 1),
                "distance": round(float(np.clip(scene["distance"][k], 0.15, 6)), 3),
            }

        return row(Rotation.identity()), row(level)

    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(prepare, range(len(scene["names"]))))
    order = list(areas)
    everything = sorted((leveled for _, leveled in rows), key=lambda r: (order.index(r["area"]), r["file"]))
    engine = [own for own, _ in rows if within(own["file"], pages["engine"])]
    inside = [leveled for _, leveled in rows if within(leveled["file"], pages["inside"])]
    (PRIVATE / "photos/cameras.json").write_text(json.dumps(everything, indent=0))
    (PRIVATE / "cabin/cameras.json").write_text(json.dumps(inside, indent=0))
    (PRIVATE / "scan/cameras.json").write_text(json.dumps(engine, indent=0))
    (PRIVATE / "photos/level.json").write_text(json.dumps({"rotation": level.as_quat().round(7).tolist(), "ground": round(ground, 4)}))
    print(f"{len(everything)} photos, {len(engine)} for the engine page, {len(inside)} for the inside page")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
