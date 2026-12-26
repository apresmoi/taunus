"""Draws the engine by casting rays: small, needs no graphics card and little memory.

draw() takes meshes as (points, triangles, colour) and returns a picture. A colour is one for the mesh or one per triangle. Corners and outlines are darkened, and
places that see little of the sky get a soft shadow.
"""
import numpy as np
import trimesh


class View:
    """A camera. Looks from `eye` to `target`; `field` is the angle of view across the width, in degrees."""

    def __init__(self, eye, target, field=30, size=(1000, 800), up=(0, 1, 0)):
        self.eye, self.size = np.asarray(eye, float), size
        ahead = np.asarray(target, float) - self.eye
        ahead /= np.linalg.norm(ahead)
        side = np.cross(ahead, up)
        side /= np.linalg.norm(side)
        self.axes, self.focal = np.stack([side, np.cross(side, ahead), ahead]), size[0] / 2 / np.tan(np.radians(field) / 2)
        self.middle = np.array(size) / 2

    @classmethod
    def like(cls, eye, axes, focal, size):
        """A view with a known camera: `axes` are its right, up and forward directions, `focal` is in pixels."""
        view = cls.__new__(cls)
        view.eye, view.axes, view.focal, view.size, view.middle = np.asarray(eye, float), np.asarray(axes, float), focal, size, np.array(size) / 2
        return view

    def rays(self, fine):
        w, h = self.size[0] * fine, self.size[1] * fine
        x, y = np.meshgrid((np.arange(w) + .5) / fine - self.middle[0], self.middle[1] - (np.arange(h) + .5) / fine)
        way = np.stack([x, y, np.full(x.shape, self.focal)], -1).reshape(-1, 3).astype(np.float32) @ self.axes.astype(np.float32)
        return way / np.linalg.norm(way, axis=1, keepdims=True), (h, w)

    def project(self, points):
        local = (np.atleast_2d(points) - self.eye) @ self.axes.T
        return np.stack([self.middle[0] + self.focal * local[:, 0] / local[:, 2], self.middle[1] - self.focal * local[:, 1] / local[:, 2]], 1), local[:, 2]


def _cut_faces(meshes, at, out, step):
    """Which part each spot of a plane lies in, as a map with `step` between its cells: labels, corner, and the map's axes."""
    side = np.cross(out, [0, 1, 0] if abs(out[1]) < .9 else [1, 0, 0])
    side /= np.linalg.norm(side)
    axes, lines = np.stack([side, np.cross(side, out)]), []
    for points, faces, _ in meshes:
        d = (points - at) @ out
        above = d[faces] > 0
        crossing = above.any(1) & ~above.all(1)
        f, above = np.asarray(faces)[crossing], above[crossing]
        lone = np.where(above.sum(1) == 1, above.argmax(1), (~above).argmax(1))
        a, b, c = (f[np.arange(len(f)), (lone + i) % 3] for i in range(3))
        flat = (points - at) @ axes.T
        ends = [flat[a] + (flat[o] - flat[a]) * (d[a] / (d[a] - d[o]))[:, None] for o in (b, c)]
        lines.append(np.stack(ends, 1) / step)
    every = np.concatenate([line.reshape(-1, 2) for line in lines])
    corner = np.floor(every.min(0)) - 2
    size = (np.ceil(every.max(0)) + 3 - corner).astype(int)
    labels = np.full((size[1], size[0]), -1, np.int16)
    for i, line in enumerate(lines):
        if not len(line):
            continue
        x, y = line[..., 0] - corner[0], line[..., 1] - corner[1]
        first, last = np.ceil(y.min(1) - .5).astype(int), np.ceil(y.max(1) - .5).astype(int)
        rows = np.concatenate([np.arange(p, q) for p, q in zip(first, last)]) if (last > first).any() else np.empty(0, int)
        which = np.repeat(np.arange(len(line)), last - first)
        t = (rows + .5 - y[which, 0]) / (y[which, 1] - y[which, 0])
        columns = np.ceil(x[which, 0] + t * (x[which, 1] - x[which, 0]) - .5).astype(int)
        if not len(rows):
            continue
        low, high = np.array([rows.min(), columns.min()]), np.array([rows.max(), columns.max()]) + 1
        flips = np.zeros(high - low, np.int32)
        np.add.at(flips, (rows - low[0], columns - low[1]), 1)
        labels[low[0]:high[0], low[1]:high[1]][np.cumsum(flips, 1) % 2 == 1] = i
    return labels, corner, axes


def draw(meshes, view, fine=2, background=(246, 246, 244), section=None, shade=24, reach=None):
    """`section` hides everything on one side of a plane: (point, normal towards the hidden side)."""
    points, faces, colours, part, n = [], [], [], [], 0
    for i, (p, f, colour) in enumerate(meshes):
        points.append(p); faces.append(np.asarray(f) + n); n += len(p)
        colour = np.asarray(colour, float)
        colours.append(np.tile(colour, (len(f), 1)) if colour.ndim == 1 else colour); part.append(np.full(len(f), i))
    points, faces, colours, part = map(np.concatenate, (points, faces, colours, part))
    mesh = trimesh.Trimesh(points, faces, process=False)
    normals, solid, spread = mesh.face_normals, mesh.ray, reach or np.ptp(points, 0).max() * .06
    if section:
        at, out = np.asarray(section[0], float), np.asarray(section[1], float)
        labels, corner, plane = _cut_faces(meshes, at, out, .2)
        flat = np.array([np.asarray(c, float) if np.ndim(c) == 1 else np.mean(c, 0) for *_, c in meshes]) * .5 + np.array([212, 96, 70]) * .5
    way, (h, w) = view.rays(fine)
    sun = view.axes.T @ np.array([-.45, .62, -.64])
    sun /= np.linalg.norm(sun)
    picture = np.tile(np.asarray(background, np.float32), (h * w, 1))
    flat_n, flat_d, flat_p = np.zeros((h * w, 3), np.float32), np.full(h * w, np.inf, np.float32), np.full(h * w, -1, np.int32)
    random = np.random.default_rng(0)
    for start in range(0, h * w, 300_000):  # in strips, to need little memory
        ray = way[start:start + 300_000].astype(float)
        eye, here, sliced = np.tile(view.eye, (len(ray), 1)), np.arange(start, start + len(ray)), np.zeros(len(ray), bool)
        if section:  # start the rays on the plane, and paint them there where it cuts a part
            slope = ray @ out
            ahead = (at - view.eye) @ out / np.where(abs(slope) < 1e-9, 1e-9, slope)
            if (view.eye - at) @ out > 0:
                eye = np.where((ahead > 0)[:, None], view.eye + ray * ahead[:, None], eye)
                cell = np.floor((eye - at) @ plane.T / .2 - corner).astype(int)
                known = (ahead > 0) & (cell >= 0).all(1) & (cell < labels.shape[::-1]).all(1)
                label = np.where(known, labels[tuple(np.where(known[:, None], cell, 0).T[::-1])], -1)
                sliced = label >= 0
                picture[here[sliced]] = flat[label[sliced]]
                flat_n[here[sliced]], flat_d[here[sliced]], flat_p[here[sliced]] = out, 1e6, label[sliced] + len(meshes)
        first = solid.intersects_first(eye, ray)
        hit = (first >= 0) & ~sliced
        if not hit.any():
            continue
        t, d, normal = first[hit], ray[hit], normals[first[hit]]
        distance = ((points[faces[t, 0]] - eye[hit]) * normal).sum(1) / np.where(abs((d * normal).sum(1)) < 1e-9, 1e-9, (d * normal).sum(1))
        place = eye[hit] + d * distance[:, None]
        facing = np.where(((d * normal).sum(1) > 0)[:, None], -normal, normal)
        light = .42 + .5 * np.clip(facing @ sun, 0, 1) + .14 * np.clip(facing @ -view.axes[2], 0, 1)
        seen = np.zeros(len(t))
        for _ in range(shade):
            away = random.normal(size=facing.shape)
            away = facing * 1.02 + away / np.linalg.norm(away, axis=1, keepdims=True)
            away /= np.linalg.norm(away, axis=1, keepdims=True)
            near = solid.intersects_first(place + facing * spread * .004, away)
            blocked = near >= 0
            if blocked.any():
                c, nn, o = points[faces[near[blocked], 0]], normals[near[blocked]], away[blocked]
                gap = ((c - place[blocked]) * nn).sum(1) / np.where(abs((o * nn).sum(1)) < 1e-9, 1e-9, (o * nn).sum(1))
                seen[blocked] += np.clip(1 - gap / spread, 0, 1)
        if shade:
            light *= 1 - .75 * seen / shade
        picture[here[hit]] = np.clip(colours[t] * light[:, None], 0, 255)
        flat_n[here[hit]], flat_d[here[hit]], flat_p[here[hit]] = facing, np.linalg.norm(place - view.eye, axis=1), part[t]
    del way
    flat_n, flat_d, flat_p, edge = flat_n.reshape(h, w, 3), flat_d.reshape(h, w), flat_p.reshape(h, w), np.zeros((h, w), np.float32)
    for axis in (0, 1):
        a, b = (np.s_[:-1], np.s_[1:]) if axis == 0 else (np.s_[:, :-1], np.s_[:, 1:])
        bend = ((flat_n[a] * flat_n[b]).sum(-1) < .82) & (flat_p[a] >= 0)
        with np.errstate(invalid="ignore"):
            jump = abs(flat_d[a] - flat_d[b]) > .012 * np.minimum(flat_d[a], flat_d[b])
        edge[a] = np.maximum(edge[a], np.where((flat_p[a] != flat_p[b]) | jump, .75, np.where(bend, .38, 0)))
    picture = (picture * (1 - edge.reshape(-1, 1))).reshape(h, w, 3)
    return picture.reshape(h // fine, fine, w // fine, fine, 3).mean((1, 3)).astype(np.uint8)
