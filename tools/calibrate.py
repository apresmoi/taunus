"""Work out the exact lens and position of every photo, in the model's coordinates.

Apple's engine only reports rough camera positions and no lens data, which leaves photos
20-30 pixels off when they are laid over the model. This solves the cameras independently
(COLMAP), then fits that solution onto the model's surface. The overlay error drops to 1-4 pixels.

Usage: python calibrate.py <photos-folder> <model.glb> <model-cameras.json> <output-folder> [video-frame.png ...]

Writes to <output-folder>:
  cameras.json   position, rotation and focal length of each photo
  photos/        lens-corrected copies that match cameras.json. GPS data is removed.
  frames.json    the same for the video frames, to locate a phone that was filming
  solve/         the COLMAP solution, for locate.py
"""
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
import pycolmap
import trimesh
from PIL import Image
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

ORIENTATION = 274
# COLMAP cameras look along +Z with Y down. The viewer's look along -Z with Y up.
FLIP = np.diag([1.0, -1.0, -1.0])


def solve(photos, frames, work):
    """Recover every camera from matching details between the pictures."""
    images = work / "images"
    for folder in ("photo", "video"):
        (images / folder).mkdir(parents=True)
    for photo in photos:
        # Drop the rotation flag: poses describe the picture as the sensor saw it.
        Image.fromarray(np.asarray(Image.open(photo).convert("RGB"))).save(images / "photo" / photo.name, quality=96)
    for frame in frames:
        shutil.copy(frame, images / "video" / frame.name)

    database = work / "database.db"
    extraction = pycolmap.FeatureExtractionOptions()
    extraction.sift.max_num_features = 12000
    extraction.max_image_size = 3200

    def extract(names, model, params):
        reader = pycolmap.ImageReaderOptions()
        reader.camera_model = model
        reader.camera_params = params
        pycolmap.extract_features(
            database, images, image_names=names, reader_options=reader,
            camera_mode=pycolmap.CameraMode.SINGLE, extraction_options=extraction,
        )

    width, height = Image.open(photos[0]).size
    guess = 0.67 * max(width, height)  # a phone's 1x lens
    extract([f"photo/{p.name}" for p in photos], "OPENCV", f"{guess},{guess},{width / 2},{height / 2},0,0,0,0")
    if frames:
        width, height = Image.open(frames[0]).size
        extract([f"video/{f.name}" for f in frames], "SIMPLE_RADIAL", f"{0.83 * width},{width / 2},{height / 2},0")

    pycolmap.match_exhaustive(database)
    (work / "sparse").mkdir()
    solutions = pycolmap.incremental_mapping(database, images, work / "sparse")
    if not solutions:
        sys.exit("The photos don't overlap enough to locate them.")
    return max(solutions.values(), key=lambda s: s.num_reg_images())


def similarity(source, target):
    """Scale, rotation and shift that carry one set of points onto another."""
    a, b = source.mean(0), target.mean(0)
    u, d, vt = np.linalg.svd((target - b).T @ (source - a))
    sign = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))])
    rotation = u @ sign @ vt
    scale = (d * np.diag(sign)).sum() / ((source - a) ** 2).sum()
    return scale, rotation, b - scale * rotation @ a


def fit_to_surface(points, mesh, scale, rotation, shift):
    """Slide the solved points onto the model's surface."""
    surface, faces = trimesh.sample.sample_surface(mesh, 3_000_000, seed=0)
    normals, tree = mesh.face_normals[faces], cKDTree(surface)
    for _ in range(60):
        moved = scale * points @ rotation.T + shift
        distance, nearest = tree.query(moved)
        keep = distance < max(np.quantile(distance, 0.6), 0.004)
        p, normal = moved[keep], normals[nearest[keep]]
        gap = ((surface[nearest[keep]] - p) * normal).sum(1)
        centre = p.mean(0)
        jacobian = np.hstack([np.cross(p - centre, normal), normal, ((p - centre) * normal).sum(1, keepdims=True)])
        weight = 1 / (1 + (gap / 0.003) ** 2)
        step = np.linalg.lstsq(jacobian * weight[:, None], gap * weight, rcond=None)[0]
        turn, grow = Rotation.from_rotvec(step[:3]).as_matrix(), 1 + step[6]
        rotation = turn @ rotation
        shift = grow * turn @ (shift - centre) + centre + step[3:6]
        scale *= grow
    distance = tree.query(scale * points @ rotation.T + shift)[0]
    print(f"Median gap between the solved points and the model: {np.median(distance):.4f} model units")
    return scale, rotation, shift


def correct_lens(photo, camera, focal, target):
    """Save a copy without lens distortion, keeping only the colour profile and rotation flag."""
    fx, fy, cx, cy, *distortion = camera.params
    original = Image.open(photo)
    centre = [camera.width / 2, camera.height / 2]
    corrected = cv2.undistort(
        np.asarray(original.convert("RGB")),
        np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]]), np.array(distortion), None,
        np.array([[focal, 0, centre[0]], [0, focal, centre[1]], [0, 0, 1]]),
    )
    exif = Image.Exif()
    exif[ORIENTATION] = original.getexif().get(ORIENTATION, 1)
    Image.fromarray(corrected).save(target, quality=93, exif=exif, icc_profile=original.info.get("icc_profile"))


def main(photo_folder, model, apple_cameras, output, *frames):
    output, frames = Path(output), [Path(f) for f in frames]
    apple = {row["file"]: row for row in json.loads(Path(apple_cameras).read_text())}
    photos = [Path(photo_folder) / name for name in sorted(apple)]
    for name in ("solve", "photos"):
        shutil.rmtree(output / name, ignore_errors=True)
        (output / name).mkdir(parents=True)

    solution = solve(photos, frames, output / "solve")
    solved = {image.name: image for image in solution.images.values() if image.has_pose}
    placed = [p for p in photos if f"photo/{p.name}" in solved]
    print(f"Located {len(placed)} of {len(photos)} photos and {len(solved) - len(placed)} of {len(frames)} video frames")

    centres = np.array([solved[f"photo/{p.name}"].projection_center() for p in placed])
    fit = similarity(centres, np.array([apple[p.name]["position"] for p in placed]))
    points = np.array([p.xyz for p in solution.points3D.values() if p.track.length() >= 3 and p.error < 1.5])
    scale, rotation, shift = fit_to_surface(points, trimesh.load(model, force="mesh"), *fit)

    def describe(image):
        turn = rotation @ np.linalg.inv(image.cam_from_world().rotation.matrix()) @ FLIP
        return {
            "position": (scale * rotation @ image.projection_center() + shift).round(6).tolist(),
            "quaternion": Rotation.from_matrix(turn).as_quat().round(7).tolist(),
        }

    rows = []
    for photo in placed:
        image = solved[f"photo/{photo.name}"]
        camera = solution.cameras[image.camera_id]
        focal = round(float(np.mean(camera.params[:2])), 1)
        correct_lens(photo, camera, focal, output / "photos" / photo.name)
        rows.append({
            "file": photo.name, **describe(image),
            "exifOrientation": Image.open(photo).getexif().get(ORIENTATION, 1),
            "width": camera.width, "height": camera.height, "focalPx": focal,
        })
    (output / "cameras.json").write_text(json.dumps(rows, indent=1))
    (output / "frames.json").write_text(json.dumps(
        [{"file": f.name, **describe(solved[f"video/{f.name}"])} for f in frames if f"video/{f.name}" in solved], indent=1))
    solution.write(output / "solve")
    np.savez(output / "solve" / "to_model.npz", scale=scale, rotation=rotation, shift=shift)


if __name__ == "__main__":
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
