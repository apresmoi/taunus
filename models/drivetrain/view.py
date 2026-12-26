"""A small software renderer, so that looking at the model needs neither Blender nor much memory.

draw(parts, camera, ...) takes [(vertices in metres, faces, colour)] and returns an image, what it covers and its lines. Behind a cutting plane the
inside of a solid is painted in the part's colour, brightened, as if it had been sawn through.
"""
import numba
import numpy as np


class Straight:
    """A camera without perspective, looking along `towards`, `across` metres wide."""

    def __init__(self, centre, towards, across, size, up=(0, 1, 0)):
        z = -np.asarray(towards, float) / np.linalg.norm(towards)
        x = np.cross(up, z)
        x /= np.linalg.norm(x)
        self.turn, self.centre, self.scale, self.size = np.stack([x, np.cross(z, x), z]), np.asarray(centre, float), size[0] / across, size

    def __call__(self, points):
        p = (points - self.centre) @ self.turn.T
        return np.c_[self.size[0] / 2 + p[:, 0] * self.scale, self.size[1] / 2 - p[:, 1] * self.scale, 100 - p[:, 2]]

    def ways(self, points):
        return np.broadcast_to(self.turn[2], points.shape)


class Lens:
    """A camera with perspective: a place, a target and a field of view in degrees across."""

    def __init__(self, place, target, across, size, up=(0, 1, 0)):
        z = np.asarray(place, float) - np.asarray(target, float)
        z /= np.linalg.norm(z)
        x = np.cross(up, z)
        x /= np.linalg.norm(x)
        self.turn, self.place, self.size = np.stack([x, np.cross(z, x), z]), np.asarray(place, float), size
        self.focal = size[0] / 2 / np.tan(np.radians(across) / 2)

    def __call__(self, points):
        p = (points - self.place) @ self.turn.T
        d = np.maximum(-p[:, 2], 1e-3)
        return np.c_[self.size[0] / 2 + self.focal * p[:, 0] / d, self.size[1] / 2 - self.focal * p[:, 1] / d, np.where(-p[:, 2] < .02, -1, d)]

    def ways(self, points):
        d = self.place - points
        return d / np.linalg.norm(d, axis=1, keepdims=True)


@numba.njit(cache=True)
def _fill(screen, faces, plane, world, depth, owner, back, facing, first):
    height, width = depth.shape
    for f in range(len(faces)):
        a, b, c = faces[f]
        if screen[a, 2] <= 0 or screen[b, 2] <= 0 or screen[c, 2] <= 0:
            continue
        x0, y0, x1, y1, x2, y2 = screen[a, 0], screen[a, 1], screen[b, 0], screen[b, 1], screen[c, 0], screen[c, 1]
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if area == 0:
            continue
        u0, u1 = max(0, int(np.floor(min(x0, x1, x2)))), min(width - 1, int(np.ceil(max(x0, x1, x2))))
        v0, v1 = max(0, int(np.floor(min(y0, y1, y2)))), min(height - 1, int(np.ceil(max(y0, y1, y2))))
        for v in range(v0, v1 + 1):
            for u in range(u0, u1 + 1):
                px, py = u + .5, v + .5
                w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / area
                w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / area
                w2 = 1 - w0 - w1
                if w0 < 0 or w1 < 0 or w2 < 0:
                    continue
                q = 1 / (w0 / screen[a, 2] + w1 / screen[b, 2] + w2 / screen[c, 2])
                if q >= depth[v, u]:
                    continue
                if plane[3] < 1e8:
                    s0, s1, s2 = w0 / screen[a, 2] * q, w1 / screen[b, 2] * q, w2 / screen[c, 2] * q
                    side = -plane[3]
                    for k in range(3):
                        side += plane[k] * (s0 * world[a, k] + s1 * world[b, k] + s2 * world[c, k])
                    if side > 0:
                        continue
                depth[v, u], owner[v, u], back[v, u] = q, first + f, facing[f] < 0


def draw(parts, camera, background=(255, 255, 255), cut=None, smooth=2, lines=True, light=(.35, .8, .5)):
    """cut = (normal, offset) removes everything with normal . point > offset. smooth: supersampling."""
    size = (camera.size[0], camera.size[1])
    big = (size[0] * smooth, size[1] * smooth)
    depth = np.full((big[1], big[0]), np.inf)
    owner, back = np.full(depth.shape, -1, np.int64), np.zeros(depth.shape, np.bool_)
    plane = np.array([*cut[0], cut[1]], float) if cut else np.array([0, 0, 0, 1e9])
    light = np.asarray(light, float) / np.linalg.norm(light)
    normals, colours, part_of, first = [], [], [], 0
    for k, (vertices, faces, colour) in enumerate(parts):
        vertices, faces = np.asarray(vertices, float), np.asarray(faces, np.int64)
        if not len(faces):
            continue
        screen = camera(vertices) * [smooth, smooth, 1]
        a, b, c = vertices[faces[:, 0]], vertices[faces[:, 1]], vertices[faces[:, 2]]
        n = np.cross(b - a, c - a)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)
        ways = camera.ways((a + b + c) / 3)
        _fill(screen, faces, plane, vertices, depth, owner, back, (n * ways).sum(1), first)
        shade = .42 + .40 * np.clip(n @ light, 0, 1) + .22 * np.abs((n * ways).sum(1))
        normals.append(n)
        colours.append(np.asarray(colour, float)[None] * shade[:, None])
        part_of.append(np.full(len(faces), k))
        first += len(faces)
    if not first:
        empty = np.zeros((size[1], size[0]), np.uint8)
        return np.full((size[1], size[0], 3), background, np.uint8), empty, empty
    normals, colours, part_of = np.vstack(normals), np.vstack(colours), np.concatenate(part_of)
    image = np.empty((*depth.shape, 3))
    image[:] = background
    seen = owner >= 0
    image[seen] = colours[owner[seen]] * 255
    sawn = seen & back
    base = np.array([np.asarray(p[2], float) for p in parts])
    image[sawn] = (base[part_of[owner[sawn]]] * .55 + .42) * 255
    edge = np.zeros(depth.shape, bool)
    if lines:
        who, n = np.where(seen, part_of[np.maximum(owner, 0)], -1), np.where(seen[..., None], normals[np.maximum(owner, 0)], 0)
        d = np.where(seen, depth, 1e3)
        for axis in (0, 1):
            step = np.roll(who, 1, axis) != who
            bend = (np.roll(n, 1, axis) * n).sum(2) < .55
            jump = np.abs(np.roll(d, 1, axis) - d) > .012
            edge |= step | (bend & seen & ~sawn) | jump
        edge[0], edge[:, 0] = False, False
        image[edge] *= .45
    if smooth > 1:
        shrink = lambda a: a.reshape(size[1], smooth, size[0], smooth, *a.shape[2:]).mean((1, 3))
        image, seen, edge = shrink(image), shrink(seen), shrink(edge)
    whole = lambda a: (np.asarray(a, float) * 255).astype(np.uint8)
    return np.clip(image, 0, 255).astype(np.uint8), whole(seen), whole(edge)
