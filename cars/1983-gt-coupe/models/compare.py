"""Draws the models as a photo's camera sees them, below the photo, to see whether they fit.

Usage: tools/heavy python cars/1983-gt-coupe/models/compare.py out.jpg 161622 [162022 ...] [--groups engine,accessories] [--body] [--mix]

  --groups  only these folders; otherwise all of them but the bodywork
  --body    the bodywork as well, which hides most of the rest
  --mix     lays the models over the photo instead of showing them below it

Needs numpy, scipy, opencv, Pillow, trimesh and embreex.
"""
import argparse
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from trimesh.ray.ray_pyembree import RayMeshIntersector

from photos import Photo

here = Path(__file__).resolve().parent
WIDTH = 900  # of each picture, in pixels
SKY = (232, 234, 236)


def load(groups):
    """All triangles in the car's frame, with the colour of each."""
    points, faces, colours, count = [], [], [], 0
    for group in groups:
        for file in (here / group).glob("*.glb"):
            scene = trimesh.load(file)
            for node in scene.graph.nodes_geometry:
                place, name = scene.graph[node]
                mesh = scene.geometry[name]
                colour = getattr(mesh.visual, "material", None)
                colour = np.array(colour.main_color[:3] if colour is not None else (160, 160, 160), float)
                points.append(trimesh.transform_points(mesh.vertices, place))
                faces.append(mesh.faces + count)
                colours.append(np.tile(colour, (len(mesh.faces), 1)))
                count += len(mesh.vertices)
    return trimesh.Trimesh(np.vstack(points), np.vstack(faces), process=False), np.vstack(colours)


def draw(photo, car, colours, width):
    """What the photo's camera would see of the models, and where it sees nothing."""
    height = round(width * photo.height / photo.width)
    scale = photo.width / width
    x, y = np.meshgrid((np.arange(width) + 0.5) * scale, (np.arange(height) + 0.5) * scale)
    start, ways = photo.ray(np.column_stack([x.ravel(), y.ravel()]))
    hit = RayMeshIntersector(car).intersects_first(np.tile(start, (len(ways), 1)), ways)
    seen = hit >= 0
    picture = np.tile(np.array(SKY, float), (len(ways), 1))
    facing = np.abs(np.einsum("ij,ij->i", car.face_normals[hit[seen]], ways[seen]))
    picture[seen] = (colours[hit[seen]] * 0.75 + 60) * (0.35 + 0.65 * facing[:, None])
    return Image.fromarray(picture.clip(0, 255).astype(np.uint8).reshape(height, width, 3)), seen.reshape(height, width)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out")
    parser.add_argument("times", nargs="+")
    parser.add_argument("--groups", default="")
    parser.add_argument("--body", action="store_true")
    parser.add_argument("--mix", action="store_true")
    given = parser.parse_args()
    groups = given.groups.split(",") if given.groups else sorted(file.parent.name for file in here.glob("*/*.glb") if file.parent.name != "body")
    car, colours = load(groups + ["body"] * given.body)
    columns = []
    for time in given.times:
        photo = Photo(time)
        width = WIDTH if photo.width > photo.height else round(WIDTH * photo.width / photo.height)
        drawn, seen = draw(photo, car, colours, width)
        taken = photo.picture(width / photo.width).resize(drawn.size)
        if given.mix:
            over = Image.composite(Image.blend(taken, drawn, 0.55), taken, Image.fromarray((seen * 255).astype(np.uint8)))
            columns.append([over])
        else:
            columns.append([taken, drawn])
    sheet = Image.new("RGB", (sum(c[0].width for c in columns), max(sum(p.height for p in c) for c in columns)), "white")
    left = 0
    for column in columns:
        top = 0
        for picture in column:
            sheet.paste(picture, (left, top))
            top += picture.height
        left += column[0].width
    sheet.save(given.out, quality=90)


if __name__ == "__main__":
    main()
