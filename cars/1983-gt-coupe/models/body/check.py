"""Lay the built model over the photos and measure how well the outlines agree.

  tools/heavy uv run --with numpy --with opencv-python-headless --with moderngl python cars/1983-gt-coupe/models/body/check.py [--no-images] [photo ...]

Reads taunus-coupe.glb, placement.json, the website's photos/cameras.json and the outlines in masks/. Draws every outside photo
with the model half transparent (yellow: outline of the car in the photo) into renders/overlay-<photo>.jpg and prints
  overlap   shared area / joint area of model and outline, openings filled
  apart     distance between the two outlines, in centimetres at the car: median and the worst tenth
Also checks each rear arch against its measured height in a section through the wheel centre.
Use --no-images for the numbers alone. Run it again after new photos or changed measurements. New photos need their open doors listed in STATES.
"""
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools"))
from places import PUBLISHED

import cv2
import moderngl
import numpy as np

here = Path(__file__).resolve().parent
photos = PUBLISHED / "private/photos"
# (first photo, last photo): what stands open, in time order
STATES = [("151019", "162140", ["hood"]), ("162234", "162457", ["passenger-door"])]
SKIP = {"162130": "bad outline", "162510": "wrong camera", "162512": "wrong camera"}
WEAK = {"161510", "161513", "161515", "161520", "161522", "161819", "161823"}
OTHER_CARS = {"161833": (0, 0, 236, 655)}      # part of the picture to leave out: x0, y0, x1, y1
SHADER = ("""#version 330
in vec3 p; in vec3 n; in vec4 c; uniform mat4 view; uniform mat4 lens; out vec3 normal; out vec4 colour; out vec3 at;
void main() { vec4 q = view * vec4(p, 1); at = q.xyz; normal = mat3(view) * n; colour = c; gl_Position = lens * q; }""", """#version 330
in vec3 normal; in vec4 colour; in vec3 at; out vec4 o;
void main() { vec3 n = normalize(normal); if (dot(n, at) > 0) n = -n;
  o = vec4(colour.rgb * (.35 + .75 * max(dot(n, normalize(vec3(.3, .7, .6))), 0)), 1); }""")
DEPTH = """#version 330
in vec3 normal; in vec4 colour; in vec3 at; out float o; void main() { o = -at.z + 0 * (normal.x + colour.x); }"""


def turn(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def about(axis, degrees):
    a, (x, y, z) = np.radians(degrees), axis
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


class Glb:
    """The file's nodes: matrix, parent, extras and triangles by material."""

    def __init__(self, path):
        raw = Path(path).read_bytes()
        size = int.from_bytes(raw[12:16], "little")
        self.doc, self.data = json.loads(raw[20:20 + size]), raw[28 + size:]
        self.nodes, self.parent = self.doc["nodes"], {}
        for i, node in enumerate(self.nodes):
            for child in node.get("children", ()):
                self.parent[child] = i

    def read(self, index):
        a = self.doc["accessors"][index]
        view = self.doc["bufferViews"][a["bufferView"]]
        kind = {5121: "u1", 5123: "u2", 5125: "u4", 5126: "f4"}[a["componentType"]]
        wide = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(self.data, kind, a["count"] * wide, start).reshape(a["count"], wide)

    def matrix(self, i, opened=()):
        node, m = self.nodes[i], np.eye(4)
        m[:3, :3] = turn(node.get("rotation", (0, 0, 0, 1))) * np.array(node.get("scale", (1, 1, 1)))
        m[:3, 3] = node.get("translation", (0, 0, 0))
        if node["name"] in opened or node.get("extras", {}).get("with") in opened:
            hinge, r = node["extras"]["hinge"], np.eye(4)
            r[:3, :3] = about(hinge["axis"], hinge["open"])
            r[:3, 3] = np.array(hinge["point"]) - r[:3, :3] @ hinge["point"]
            m = r @ m
        return self.matrix(self.parent[i], opened) @ m if i in self.parent else m

    def triangles(self, opened=()):
        points, normals, colours = [], [], []
        for i, node in enumerate(self.nodes):
            if "mesh" not in node:
                continue
            m = self.matrix(i, opened)
            for part in self.doc["meshes"][node["mesh"]]["primitives"]:
                index = self.read(part["indices"]).ravel()
                points.append(self.read(part["attributes"]["POSITION"])[index] @ m[:3, :3].T + m[:3, 3])
                normals.append(self.read(part["attributes"]["NORMAL"])[index] @ m[:3, :3].T)
                look = self.doc["materials"][part["material"]]["pbrMetallicRoughness"].get("baseColorFactor", (1, 1, 1, 1))
                shade = np.clip(np.power(look[:3], 1 / 2.2) * .8 + .16, 0, 1)      # lighter than life, to be seen on a black car
                colours.append(np.tile([*shade, 1], (len(index), 1)))
        return np.vstack(points), np.vstack(normals), np.vstack(colours)


class Camera:
    def __init__(self, row):
        self.name, self.file, self.orientation = row["file"][9:15], row["file"], row["exifOrientation"]
        scale = 1400 / max(row["width"], row["height"])
        w, h = round(row["width"] * scale), round(row["height"] * scale)
        self.size = (w, h) if self.orientation in (1, 3) else (h, w)
        self.focal, self.at = row["focalPx"] * scale, np.array(row["position"])
        upright = np.radians({1: 0, 3: 180, 6: 90, 8: -90}[self.orientation])
        c, s = np.cos(upright), np.sin(upright)
        self.turn = turn(row["quaternion"]) @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

    def matrices(self, near=.05, far=60):
        view = np.eye(4)
        view[:3, :3], view[:3, 3] = self.turn.T, -self.turn.T @ self.at
        w, h = self.size
        lens = np.array([[2 * self.focal / w, 0, 0, 0], [0, 2 * self.focal / h, 0, 0], [0, 0, -(far + near) / (far - near), -2 * far * near / (far - near)], [0, 0, -1, 0]])
        return view, lens


class Painter:
    def __init__(self):
        self.gl = moderngl.create_standalone_context()
        self.program, self.ruler = self.gl.program(*SHADER), self.gl.program(SHADER[0], DEPTH)

    def load(self, points, normals, colours):
        data = np.hstack([points, normals, colours]).astype("f4").tobytes()
        layout = [(self.gl.buffer(data), "3f 3f 4f", "p", "n", "c")]
        return self.gl.vertex_array(self.program, layout), self.gl.vertex_array(self.ruler, layout, skip_errors=True)

    def draw(self, mesh, camera, place):
        """The model as the camera sees it, and how far away each of its pixels is (in units, 0 beside the model)."""
        view, lens = camera.matrices()
        soft = self.gl.framebuffer([self.gl.renderbuffer(camera.size, 4, samples=4)], self.gl.depth_renderbuffer(camera.size, samples=4))
        hard = self.gl.simple_framebuffer(camera.size)
        far = self.gl.framebuffer([self.gl.texture(camera.size, 1, dtype="f4")], self.gl.depth_renderbuffer(camera.size))
        for target, program, shape in ((soft, self.program, mesh[0]), (far, self.ruler, mesh[1])):
            target.use()
            target.clear(0, 0, 0, 0)
            self.gl.enable(moderngl.DEPTH_TEST)
            program["view"].write((view @ place).T.astype("f4").tobytes())
            program["lens"].write(lens.T.astype("f4").tobytes())
            shape.render()
        self.gl.copy_framebuffer(hard, soft)
        w, h = camera.size
        image = np.frombuffer(hard.read(components=4), np.uint8).reshape(h, w, 4)[::-1]
        depth = np.frombuffer(far.read(components=1, dtype="f4", alignment=1), np.float32).reshape(h, w)[::-1]
        soft.release(), hard.release(), far.release()
        return image, depth


def solid(shape):
    """The shape without its holes: the engine bay and the cabin are empty on purpose and one looks through them."""
    out = shape.astype(np.uint8)
    cv2.drawContours(out, cv2.findContours(out, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, 1, -1)
    return out.astype(bool)


def outline(shape):
    """Edge pixels of a shape that are not cut off by the picture's border."""
    edge = shape & ~cv2.erode(shape.astype(np.uint8), np.ones((3, 3)), borderValue=1).astype(bool)
    edge[:9], edge[-9:], edge[:, :9], edge[:, -9:] = False, False, False, False       # some outlines stop just short of it
    return edge


def compare(model, car, depth):
    """Shared share of both shapes, and for every pixel of the car's outline the way to the model's, times its distance."""
    overlap = (model & car).sum() / max(1, (model | car).sum())
    a, b = outline(model), outline(car)
    if not a.any() or not b.any():
        return overlap, np.zeros(1)
    gap, nearest = cv2.distanceTransformWithLabels((~a).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    near = cv2.dilate(depth, np.ones((3, 3)))              # the edge pixel itself may just miss the surface
    away = np.zeros(nearest.max() + 1)
    away[nearest[a]] = near[a]
    return overlap, gap[b] * away[nearest[b]]


def check_arches(glb):
    """Height of the folded edge straight above each rear hub, measured in the exported mesh."""
    from measurements import REAR_ARCH_HEIGHT

    nodes = {node["name"]: i for i, node in enumerate(glb.nodes)}
    for side, expected in zip(("left", "right"), REAR_ARCH_HEIGHT):
        _, y, z = glb.matrix(nodes["wheel-rear-" + side])[:3, 3]
        i = nodes["rear-fender-" + side]
        m = glb.matrix(i)
        mesh = glb.doc["meshes"][glb.nodes[i]["mesh"]]
        heights = []
        for part in mesh["primitives"]:
            if glb.doc["materials"][part["material"]]["name"] != "paint":
                continue
            p = glb.read(part["attributes"]["POSITION"]) @ m[:3, :3].T + m[:3, 3]
            tri = glb.read(part["indices"]).reshape(-1, 3)
            a, b = p[tri.ravel()], p[np.roll(tri, 1, axis=1).ravel()]
            cut = (a[:, 2] < z) != (b[:, 2] < z)
            a, b = a[cut], b[cut]
            h = a[:, 1] + (z - a[:, 2]) * (b[:, 1] - a[:, 1]) / (b[:, 2] - a[:, 2]) - y
            heights.extend(h[h > 0])
        height = min(heights)
        print(f"Rear arch {side}: {height * 1000:.1f} mm above hub")
        if abs(height - expected) > .001:
            raise SystemExit(f"Expected {expected * 1000:.0f} mm above the rear {side} hub")


def main(wanted):
    glb = Glb(here / "taunus-coupe.glb")
    check_arches(glb)
    images = "--no-images" not in wanted
    wanted = [name for name in wanted if name != "--no-images"]
    spot = json.loads((here / "placement.json").read_text())
    place = np.eye(4)
    place[:3, :3], place[:3, 3] = spot["scale"] * turn(spot["quaternion"]), spot["position"]
    painter, meshes, rows = Painter(), {}, []
    if images:
        (here / "renders").mkdir(exist_ok=True)
    for row in json.loads((photos / "cameras.json").read_text()):
        camera = Camera(row)
        mask = here / "masks" / f"{Path(camera.file).stem}.png"
        if (camera.name not in wanted) if wanted else (row["area"] != "Outside" or camera.name in SKIP or not mask.exists()):
            continue
        opened = tuple(part for first, last, parts in STATES if first <= camera.name <= last for part in parts)
        if opened not in meshes:
            meshes[opened] = painter.load(*glb.triangles(opened))
        image, depth = painter.draw(meshes[opened], camera, place)
        model = image[..., 3] > 127
        if mask.exists():
            car = cv2.resize(cv2.imread(str(mask), 0), camera.size) > 127
            if camera.name in OTHER_CARS:
                x0, y0, x1, y1 = OTHER_CARS[camera.name]
                car[y0:y1, x0:x1] &= model[y0:y1, x0:x1]
            _, blobs = cv2.connectedComponents(car.astype(np.uint8))
            car = np.isin(blobs, np.setdiff1d(np.unique(blobs[model & car]), [0]))
            overlap, gap = compare(solid(model), solid(car), depth)
            cm = gap / camera.focal / spot["scale"] * 100
            rows.append((camera.name, overlap, np.median(cm), np.percentile(cm, 90)))
            print(f"{camera.name}  overlap {overlap:.3f}  apart {rows[-1][2]:4.1f} cm, worst tenth {rows[-1][3]:4.1f} cm{'  (weak camera)' if camera.name in WEAK else ''}")
        if not images:
            continue
        photo = cv2.imread(str(photos / "large" / camera.file))
        out = np.where(model[..., None], photo * .5 + image[..., 2::-1] * .5, photo).astype(np.uint8)
        if mask.exists():
            cv2.drawContours(out, cv2.findContours(car.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, (0, 255, 255), 1)
        cv2.imwrite(str(here / "renders" / f"overlay-{camera.name}.jpg"), out, [cv2.IMWRITE_JPEG_QUALITY, 88])
    good = np.array([r[1:] for r in rows if r[0] not in WEAK])
    if len(good):
        print(f"{len(good)} photos with trusted cameras: overlap {good[:, 0].mean():.3f} on average, {good[:, 0].min():.3f} at worst; outlines {np.median(good[:, 1]):.1f} cm apart")


main(sys.argv[1:])
