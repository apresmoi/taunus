"""Shows the painted models, to judge them.

  look.py photo out.jpg 151046 [x0 y0 x1 y1]            a photo, or a part of it, beside what its camera sees of the models
  look.py from out.jpg 0.6 1.6 2.2  0 0.8 1.4 [35]      the models from any place towards another (metres in the car), and how
                                                        wide the view is (degrees). Several such places after another give
                                                        out.jpg, out-2.jpg and so on; then each needs its degrees
  look.py image out.jpg accessories [x0 y0 x1 y1]       the image of a group, or a part of it, on grey where it is clear

  --plain   without light: only the colours
  --only a,b   only these groups
  --hood    with the hood, which is left out otherwise because it hides the engine
  --size 1400  pixels, the longer side
"""
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import cameras
import car
import light
from glb import Glb

OUT = car.root / "models/painted"
GREY = (0.33, 0.35, 0.37)
SUN = np.array([0.35, 0.85, 0.4]) / np.linalg.norm([0.35, 0.85, 0.4])


class Scene:
    """All triangles with their colours, and the images that have been painted."""

    def __init__(self, groups, hood=False):
        points, faces, normals, places, plain, image, count = [], [], [], [], [], [], 0
        self.images = {}
        for number, group in enumerate(groups):
            path = OUT / f"{group}.glb"
            painted = path.exists()
            glb = Glb(path if painted else car.model_file(group))
            if painted:
                self.images[number] = [np.asarray(Image.open(OUT / f"{group}.webp").convert("RGBA"))]
                for _ in range(4):
                    self.images[number].append(cv2.resize(self.images[number][-1], None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA))
            for i, place in glb.places().items():
                node = glb.scene["nodes"][i]
                if "mesh" not in node or node["name"] in car.STAND_INS.get(group, ()) or node["name"].startswith("hood") and not hood:
                    continue
                for entry in glb.scene["meshes"][node["mesh"]]["primitives"]:
                    where = glb.array(entry["attributes"]["POSITION"]) @ place[:3, :3].T + place[:3, 3]
                    triangles = glb.array(entry["indices"]).reshape(-1, 3).astype(np.int64)
                    material = glb.scene["materials"][entry["material"]]
                    if material["name"] in ("glass", "clear plastic"):
                        continue
                    points.append(where), faces.append(triangles + count)
                    normals.append(glb.array(entry["attributes"]["NORMAL"]) @ np.linalg.inv(place[:3, :3]))
                    has = "TEXCOORD_0" in entry["attributes"]
                    places.append(glb.array(entry["attributes"]["TEXCOORD_0"]) if has else np.zeros((len(where), 2), np.float32))
                    plain.append(np.tile(material["pbrMetallicRoughness"].get("baseColorFactor", (1, 1, 1, 1))[:3], (len(triangles), 1)))
                    image.append(np.full(len(triangles), number if has else -1))
                    count += len(where)
        self.points, self.normals, self.places, self.faces = np.vstack(points), np.vstack(normals), np.vstack(places), np.vstack(faces)
        self.plain, self.image = np.vstack(plain), np.concatenate(image)
        self.view = car.View([self.points], [self.faces])

    def draw(self, start, ways, spread, lit):
        """The light that comes from these directions. `spread` is how far apart they are, in radians."""
        hit, far = self.view.cast(start, ways)
        seen = np.flatnonzero(hit >= 0)
        colour = np.tile(np.float32(GREY), (len(ways), 1))
        triangle, way = self.faces[hit[seen]], ways[seen]
        at = start + way * far[seen, None]
        a, b, c = (self.points[triangle[:, i]] for i in range(3))
        whole = np.cross(b - a, c - a)
        size = np.einsum("ij,ij->i", whole, whole)
        shares = np.column_stack([np.einsum("ij,ij->i", np.cross(c - b, at - b), whole), np.einsum("ij,ij->i", np.cross(a - c, at - c), whole), np.einsum("ij,ij->i", np.cross(b - a, at - a), whole)]) / np.maximum(size, 1e-30)[:, None]
        found = self.plain[hit[seen]].astype(np.float32)
        facing = np.abs(np.einsum("ij,ij->i", whole, way)) / np.sqrt(np.maximum(size, 1e-30))
        for number, images in self.images.items():
            mine = np.flatnonzero(self.image[hit[seen]] == number)
            if not len(mine):
                continue
            corners = self.places[triangle[mine]]
            side = images[0].shape[0]
            place = np.einsum("ij,ijk->ik", shares[mine], corners) * side
            one, other = (corners[:, 1] - corners[:, 0]) * side, (corners[:, 2] - corners[:, 0]) * side
            fine = np.sqrt(np.abs(one[:, 0] * other[:, 1] - one[:, 1] * other[:, 0]) / np.maximum(np.sqrt(size[mine]), 1e-12))  # pixels per metre
            level = np.log2(np.maximum(fine * far[seen[mine]] * spread / np.sqrt(np.maximum(facing[mine], 0.1)), 1))
            paint = np.zeros((len(mine), 4), np.float32)
            for step, picture in enumerate(images):
                share = np.clip(1 - np.abs(np.minimum(level, len(images) - 1) - step), 0, 1)
                here = np.flatnonzero(share)
                paint[here] += share[here, None] * light.sample(picture, place[here, 0] / 2**step, place[here, 1] / 2**step)
            paint[:, :3] = np.interp(paint[:, :3], np.arange(256), light.LINEAR)
            paint[:, 3] /= 255
            found[mine] = found[mine] * (1 - paint[:, 3:]) + paint[:, :3] * paint[:, 3:]
        if lit:
            normal = np.einsum("ij,ijk->ik", shares, self.normals[triangle])
            normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
            normal *= -np.sign(np.einsum("ij,ij->i", normal, way))[:, None]
            found *= (0.75 + 0.35 * normal[:, 1:2] + 0.45 * np.maximum(normal @ SUN, 0)[:, None] + 0.15 * facing[:, None])
        colour[seen] = found
        return colour


def picture(scene, camera, box, width, lit):
    """What a camera sees in a part of its photo, drawn finer and made smaller."""
    left, top, right, bottom = box
    fine = 2
    zoom = width / (right - left) * fine
    wide, high = round((right - left) * zoom), round((bottom - top) * zoom)
    x, y = np.meshgrid(left + (np.arange(wide) + 0.5) / zoom, top + (np.arange(high) + 0.5) / zoom)
    drawn = scene.draw(camera.position, camera.ways(np.column_stack([x.ravel(), y.ravel()])), 1 / camera.focal / zoom, lit).reshape(high, wide, 3)
    drawn = cv2.resize(drawn, (wide // fine, high // fine), interpolation=cv2.INTER_AREA)
    return light.screen(drawn).round().astype(np.uint8)


def towards(start, goal, degrees, size):
    ahead = np.array(goal, float) - start
    ahead /= np.linalg.norm(ahead)
    right = np.cross(ahead, [0, 1, 0] if abs(ahead[1]) < 0.97 else [0, 0, 1])
    right /= np.linalg.norm(right)
    height = round(size * 0.7)
    return cameras.Camera("", size, height, start, [right, np.cross(ahead, right), ahead], size / 2 / np.tan(np.radians(degrees / 2)), (size / 2, height / 2))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=["photo", "from", "image"])
    parser.add_argument("out")
    parser.add_argument("rest", nargs="+")
    parser.add_argument("--plain", action="store_true")
    parser.add_argument("--only", default="")
    parser.add_argument("--hood", action="store_true")
    parser.add_argument("--size", type=int, default=1400)
    given = parser.parse_args()
    groups = given.only.split(",") if given.only else car.GROUPS
    if given.what == "image":
        group, *box = given.rest
        found = Image.open(OUT / f"{group}.webp").convert("RGBA")
        if box:
            found = found.crop(tuple(map(int, box)))
        base = Image.new("RGBA", found.size, (128, 128, 128, 255))
        result = Image.alpha_composite(base, found).convert("RGB")
        result.thumbnail((given.size, given.size), Image.LANCZOS)
    elif given.what == "photo":
        time, *box = given.rest
        camera = cameras.load()[time]
        box = tuple(map(float, box)) or (0, 0, camera.width, camera.height)
        lying = box[2] - box[0] > 1.6 * (box[3] - box[1])
        width = given.size if lying else round(given.size / 2 * min(1, (box[2] - box[0]) / (box[3] - box[1]) * 1.4))
        drawn = picture(Scene(groups, given.hood), camera, box, width, not given.plain)
        taken = Image.fromarray(light.picture(time)).crop(tuple(map(round, box))).resize(drawn.shape[1::-1], Image.LANCZOS)
        result = Image.fromarray(np.vstack([taken, drawn]) if lying else np.hstack([taken, drawn]))
    else:
        numbers, scene, out = [*map(float, given.rest)], Scene(groups, given.hood), Path(given.out)
        for i in range(0, len(numbers), 7):
            camera = towards(np.array(numbers[i:i + 3]), numbers[i + 3:i + 6], *numbers[i + 6:i + 7] or [45], given.size)
            result = Image.fromarray(picture(scene, camera, (0, 0, camera.width, camera.height), given.size, not given.plain))
            result.save(out if i == 0 else out.with_stem(f"{out.stem}-{i // 7 + 1}"), quality=90)
        return
    result.save(given.out, quality=90)


if __name__ == "__main__":
    main()
