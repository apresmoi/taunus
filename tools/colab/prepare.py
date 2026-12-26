"""On the Colab machine: turn a solution from solve.py into training data.

Usage: python prepare.py <sparse-folder> <images-folder> <engine-cameras.json> <output-folder>

Moves everything into the engine model's coordinates, using the photos both have in common, removes
lens distortion from the photos, and writes scene.npz for train.py and car_page.py.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pycolmap

sparse, images, engine, output = sys.argv[1], sys.argv[2], json.loads(Path(sys.argv[3]).read_text()), Path(sys.argv[4])
solution = pycolmap.Reconstruction(sparse)
solved = {image.name: image for image in solution.images.values() if image.has_pose}

common = [row for row in engine if row["file"] in solved]
source = np.array([solved[row["file"]].projection_center() for row in common])
target = np.array([row["position"] for row in common])


def similarity(a, b):
    """Scale, rotation and shift that carry one set of points onto another."""
    ca, cb = a.mean(0), b.mean(0)
    u, d, vt = np.linalg.svd((b - cb).T @ (a - ca))
    sign = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))])
    rotation = u @ sign @ vt
    scale = (d * np.diag(sign)).sum() / ((a - ca) ** 2).sum()
    return scale, rotation, cb - scale * rotation @ ca


keep = np.ones(len(common), bool)
for _ in range(5):  # leave out photos the two solutions disagree on
    scale, rotation, shift = similarity(source[keep], target[keep])
    miss = np.linalg.norm(scale * source @ rotation.T + shift - target, axis=1)
    keep = miss < max(3 * np.median(miss), 0.01)
print(f"Matched {keep.sum()} of {len(common)} engine photos, typically {np.median(miss):.4f} model units apart")

solution.transform(pycolmap.Sim3d(scale, pycolmap.Rotation3d(rotation), shift))
(output / "aligned").mkdir(parents=True, exist_ok=True)
solution.write(output / "aligned")
pycolmap.undistort_images(output / "dense", output / "aligned", images)

flat = pycolmap.Reconstruction(output / "dense/sparse")
rows = sorted((image for image in flat.images.values() if image.has_pose), key=lambda image: image.name)
world_to_camera, distance = [], []
for image in rows:
    matrix = np.vstack([image.cam_from_world().matrix(), [0, 0, 0, 1]])
    seen = [flat.points3D[p.point3D_id].xyz for p in image.points2D if p.has_point3D() and p.point3D_id in flat.points3D]
    world_to_camera.append(matrix)
    distance.append(np.median((np.array(seen) @ matrix[:3, :3].T + matrix[:3, 3])[:, 2]) if seen else 1.0)
cameras = [flat.cameras[image.camera_id] for image in rows]
points = [p for p in flat.points3D.values() if p.error < 2.5]
np.savez(
    output / "scene.npz",
    names=[image.name for image in rows],
    world_to_camera=np.array(world_to_camera),
    lens=np.array([camera.calibration_matrix() for camera in cameras]),
    size=np.array([[camera.width, camera.height] for camera in cameras]),
    distance=np.array(distance),
    points=np.array([p.xyz for p in points]),
    colors=np.array([p.color for p in points]),
)
print("DONE")
