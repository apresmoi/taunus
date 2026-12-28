"""Sharpens the cameras of the photos: where each stood, and how its lens was at that moment.

  tools/heavy python tools/paint/cameras.py          writes cars/<id>/paint/cameras.json, in about 4 minutes

The phone moves its lens for every photo, to focus and against shaking hands. The cameras in the website's photos/cameras.json
and models/cameras.json know nothing of that and miss by up to 60 pixels at the edges of close-ups. Here each photo has a
focal length and a middle of its own. They are found from details that several photos show (their 3D points have to agree),
and from the models, on whose surfaces these points should lie. paint.py runs it when those cameras have changed. After many
changes to the models it may be worth running again. --details lists what came out for each photo.

In code: load() gives a Camera for every photo that can be used. Needs numpy, scipy, opencv, embreex.
"""
import hashlib
import json
import sys
import time as clock
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

import car

from photos import Photo, TIMES  # noqa: E402  (car.py puts models/ on the path)

FILE = car.PHOTOGRAPHED / "cameras.json"
FLIP = np.array([[1], [-1], [-1]])  # from right, up, back to right, down, ahead
FEATURES, FARTHEST = 12000, 6  # per photo; metres
LENGTH = 512  # of what describes a detail, a list of 128 numbers
AT_ONCE = 1000  # details that are compared at a time
LIKE, CLEARLY = 0.78, 0.8  # how alike two details have to be, and how much more than the second best
ALONG = np.cos(np.radians(50))  # how much the directions may differ from which two photos see a thing
LOST, FEW = (220, 40), 100  # pixels, for photos with fewer details than this in common with others
# How far things may be from where they were: metres, radians, share of the focal length, pixels, and metres from a model
SHIFT, TURN, ZOOM, MIDDLE, SURFACE = 0.015, np.radians(1.2), 0.03, 25, 0.006


class Camera:
    """Like Photo in models/photos.py, with a lens of its own. `turn` carries the car's axes to right, down and ahead."""

    def __init__(self, time, width, height, position, turn, focal, middle):
        self.time, self.width, self.height, self.focal = time, width, height, focal
        self.position, self.turn, self.middle = np.array(position, float), np.array(turn, float), np.array(middle, float)

    def project(self, points):
        """The pixels of these places, and how far they are in front of the camera."""
        seen = (points - self.position) @ self.turn.T
        depth = np.where(np.abs(seen[:, 2]) > 1e-6, seen[:, 2], 1e-6)
        return seen[:, :2] * (self.focal / depth)[:, None] + self.middle, seen[:, 2]

    def ways(self, pixels):
        """The directions in which these pixels look."""
        ways = np.column_stack([(pixels - self.middle) / self.focal, np.ones(len(pixels))]) @ self.turn
        return ways / np.linalg.norm(ways, axis=1, keepdims=True)

    def grid(self, step):
        """The directions of every `step`-th pixel, row by row, and the shape of that picture."""
        width, height = self.width // step, self.height // step
        x, y = np.meshgrid((np.arange(width) + 0.5) * step, (np.arange(height) + 0.5) * step)
        return self.ways(np.column_stack([x.ravel(), y.ravel()])), (height, width)


def load():
    found = json.loads(FILE.read_text())["cameras"]
    return {time: Camera(time, **camera) for time, camera in found.items()}


def origin(cameras):
    """Changes when the cameras do from which this starts."""
    numbers = [[camera.time, camera.width, camera.height, *camera.position.round(5), *camera.turn.ravel().round(5), round(float(camera.focal), 2)] for camera in cameras]
    return hashlib.sha256(json.dumps(numbers).encode()).hexdigest()[:16]


def fresh():
    """Whether cameras.json is there, and made from the cameras as they are now."""
    return FILE.exists() and json.loads(FILE.read_text())["from"] == origin(first_guess())


def first_guess():
    cameras = []
    for photo in map(Photo, TIMES):
        cameras.append(Camera(photo.time, photo.width, photo.height, photo.position, photo.rotation.T * FLIP, photo.focal, (photo.width / 2, photo.height / 2)))
    return cameras


# What the photos show


def details(camera, view, dull):
    """Places in a photo that can be found again in others, and what they look like. Mirroring surfaces are left out."""
    kept = car.WORK / f"details/{camera.time}.npz"
    if kept.exists():
        return tuple(np.load(kept).values())
    ways, shape = camera.grid(4)
    hit, far = view.cast(camera.position, ways)
    mask = (dull[np.where(hit >= 0, view.numbers[hit], -1)] & (far < FARTHEST)).reshape(shape)
    mask = cv2.resize(cv2.dilate(mask.astype(np.uint8), np.ones((5, 5), np.uint8)), (camera.width, camera.height), interpolation=cv2.INTER_NEAREST)
    grey = np.asarray(Photo(camera.time).picture().convert("L"))
    points, looks = cv2.SIFT_create(FEATURES, contrastThreshold=0.013, edgeThreshold=12).detectAndCompute(grey, mask * 255)
    looks = np.zeros((0, 128)) if looks is None else np.sqrt(looks / np.maximum(looks.sum(1, keepdims=True), 1e-9))
    found = np.array([point.pt for point in points]).reshape(-1, 2) + 0.5, (looks * LENGTH).round().clip(0, 255).astype(np.uint8)
    kept.parent.mkdir(parents=True, exist_ok=True)
    np.savez(kept, *found)
    return found


def alike(ours, theirs, camera, other, reach, off):
    """Which details of one photo are which of another: within `reach` pixels of where the model has them, and less than
    `off` pixels off the line on which the other photo can show them."""
    points, looks, places = ours
    where, depth = other.project(places)
    known = np.flatnonzero((depth > 0.05) & np.all((where > -reach) & (where < (other.width + reach, other.height + reach)), axis=1))
    found = [np.zeros((0, 2), int)]
    for start in range(0, len(known) if len(known) >= 10 else 0, AT_ONCE):
        found.append(compare(looks, places, known[start:start + AT_ONCE], where, theirs, camera, other, reach, off))
    return np.vstack(found)


def compare(looks, places, known, where, theirs, camera, other, reach, off):
    """The same for some details, those in `known`, of which `where` says where the other photo should show them."""
    tree, others, their_looks = theirs
    gap, near = tree.query(where[known], k=48 if reach < 100 else 200, distance_upper_bound=reach)
    missing = np.isinf(gap)
    near[missing] = 0
    score = np.einsum("ij,ikj->ik", looks[known].astype(np.float32), their_looks[near].astype(np.float32)) / LENGTH**2
    score[missing] = -1
    if np.linalg.norm(camera.position - other.position) > 0.02:
        closer, depth = other.project(camera.position + 0.9 * (places[known] - camera.position))
        along = closer - where[known]
        across = np.column_stack([-along[:, 1], along[:, 0]]) / np.maximum(np.linalg.norm(along, axis=1), 1e-6)[:, None]
        miss = np.abs(np.einsum("ikj,ij->ik", others[near] - where[known][:, None], across))
        score[(miss > off) & (depth > 0.03)[:, None]] = -1
    row, best = np.arange(len(known)), score.argmax(1)
    pick = near[row, best]
    elsewhere = np.abs(others[near] - others[pick][:, None]).sum(2) > 5
    first, second = score[row, best], np.where(elsewhere, score, -1).max(1)
    good = (first > LIKE) & (np.sqrt(np.maximum(2 - 2 * first, 0)) < CLEARLY * np.sqrt(2 - 2 * second))
    return np.column_stack([known[good], pick[good]])


def find_pairs(cameras, models, stood, found, reach, off, lost=()):
    """All details that two photos share, as numbers in the list of all details. For `lost` photos it looks farther."""
    starts = np.concatenate([[0], np.cumsum([len(points) for points, _ in found])])

    def meet(view, i):
        """Where the details of a photo lie on the models."""
        points, looks = found[i]
        ways = cameras[i].ways(points)
        hit, far = view.cast(cameras[i].position, ways)
        return points, looks, cameras[i].position + ways * np.where(hit >= 0, far, np.nan)[:, None]

    seen = models.each_view(stood, meet)
    trees = [(cKDTree(points), points, looks) if len(points) else None for points, looks in found]

    def both(pair):
        i, j = pair
        limits = LOST if i in lost or j in lost else (reach, off)
        there, back = alike(seen[i], trees[j], cameras[i], cameras[j], *limits), alike(seen[j], trees[i], cameras[j], cameras[i], *limits)
        agreed = np.intersect1d(there[:, 0] * 2**32 + there[:, 1], back[:, 1] * 2**32 + back[:, 0])
        return np.column_stack([starts[i] + agreed // 2**32, starts[j] + agreed % 2**32]) if len(agreed) >= 10 else np.zeros((0, 2), int)

    def share(view, j):
        """Which photos before this one see enough of the same surfaces, and from a similar side."""
        camera, partners = cameras[j], []
        for i in range(j if trees[j] else 0):
            spots = seen[i][2][::25]
            spots = spots[np.isfinite(spots[:, 0])]
            if len(spots):
                ours, theirs = spots - cameras[i].position, spots - camera.position
                far = np.linalg.norm(theirs, axis=1)
                where, depth = camera.project(spots)
                inside = (depth > 0.05) & np.all((where > 0) & (where < (camera.width, camera.height)), axis=1)
                inside &= np.einsum("ij,ij->i", ours, theirs) > ALONG * far * np.linalg.norm(ours, axis=1)
                inside[inside] = view.cast(camera.position, (theirs / far[:, None])[inside])[1] > far[inside] - 0.02
                if inside.sum() > 8:
                    partners.append((i, j))
        return partners

    pairs = [pair for partners in models.each_view(stood, share) for pair in partners]
    with ThreadPoolExecutor(4) as pool:
        return np.vstack(list(pool.map(both, pairs))).astype(int)


# Solving


class Bundle:
    """All cameras and all points that several photos show, solved together. The points are free, but like to lie on the
    models; the cameras are free, but like to stay about where they were."""

    def __init__(self, cameras, found, pairs, models, stood, fixed):
        self.first = cameras
        self.turns, self.positions = np.array([c.turn for c in cameras]), np.array([c.position for c in cameras])
        self.focals, self.middles = np.array([c.focal for c in cameras], float), np.array([c.middle for c in cameras])
        self.start = self.turns.copy(), self.positions.copy(), np.array([Photo(c.time).focal for c in cameras], float), np.array([(c.width / 2, c.height / 2) for c in cameras])
        places = np.vstack([points for points, _ in found])
        photo = np.repeat(np.arange(len(cameras)), [len(points) for points, _ in found])
        # A detail with several directions is listed several times
        _, same = np.unique(np.column_stack([photo, (places * 2).round()]), axis=0, return_inverse=True)
        same = same.ravel()
        links = sparse.coo_matrix((np.ones(len(pairs)), (same[pairs[:, 0]], same[pairs[:, 1]])), shape=(same.max() + 1,) * 2)
        track = connected_components(links, directed=False)[1][same]
        used = np.unique(np.concatenate([pairs[:, 0], pairs[:, 1]]))
        _, once = np.unique(same[used], return_index=True)
        used = used[once]
        used = used[np.lexsort((photo[used], track[used]))]
        twice = (track[used][1:] == track[used][:-1]) & (photo[used][1:] == photo[used][:-1])
        used = used[~np.isin(track[used], track[used][1:][twice])]
        self.pixels, self.photo = places[used], photo[used]
        self.point = np.unique(track[used], return_inverse=True)[1]
        self.tie(models, stood, fixed)
        self.points = self.spots.copy()

    def tie(self, models, stood, fixed):
        """Where the models have each point, by the photo that sees it most squarely."""
        def look(view, i):
            mine = np.flatnonzero(self.photo == i)
            ways = self.camera(i).ways(self.pixels[mine])
            hit, far = view.cast(self.positions[i], ways)
            normals = view.facing(hit)
            square = np.where(hit >= 0, np.abs(np.einsum("ij,ij->i", normals, ways)), 0)
            return self.point[mine], square, normals, self.positions[i] + ways * np.minimum(far, 5)[:, None], (hit >= 0) & fixed[view.numbers[hit]]

        many = self.point.max() + 1
        self.spots, self.facing, self.tied, best = np.zeros((many, 3)), np.zeros((many, 3)), np.zeros(many), np.full(many, -1.0)
        for point, square, normals, spots, tied in models.each_view(stood, look):
            better = square > best[point]
            point = point[better]
            best[point], self.facing[point], self.spots[point], self.tied[point] = square[better], normals[better], spots[better], tied[better]

    def camera(self, i):
        first = self.first[i]
        return Camera(first.time, first.width, first.height, self.positions[i], self.turns[i], self.focals[i], self.middles[i])

    def seen(self, state):
        turns, positions, focals, middles, points = state
        ahead = np.einsum("kij,kj->ki", turns[self.photo], points[self.point] - positions[self.photo])
        depth = np.maximum(ahead[:, 2], 1e-3)
        return ahead, focals[self.photo, None] * ahead[:, :2] / depth[:, None] + middles[self.photo]

    @property
    def state(self):
        return self.turns, self.positions, self.focals, self.middles, self.points

    def moved(self, state):
        """How far each camera is from its start, in units of what is usual."""
        turns, positions, focals, middles, _ = state
        turned = Rotation.from_matrix(np.einsum("kij,klj->kil", turns, self.start[0])).as_rotvec()
        return np.column_stack([turned / TURN, (positions - self.start[1]) / SHIFT, np.log(focals / self.start[2]) / ZOOM, (middles - self.start[3]) / MIDDLE])

    def cost(self, state, scale):
        miss = ((self.seen(state)[1] - self.pixels) ** 2).sum(1)
        off = np.einsum("ij,ij->i", state[4] - self.spots, self.facing) / SURFACE
        return (scale**2 * np.log1p(miss / scale**2)).sum() + (self.tied * 4 * np.log1p(off**2 / 4)).sum() + (self.moved(state) ** 2).sum()

    def misses(self):
        return np.linalg.norm(self.seen(self.state)[1] - self.pixels, axis=1)

    def drop(self, limit):
        """Leaves out what is more than `limit` pixels off, and points that only one photo is left to show."""
        good = (self.misses() < limit) & (self.seen(self.state)[0][:, 2] > 0.05)
        good &= np.bincount(self.point[good], minlength=len(self.points))[self.point] >= 2
        self.pixels, self.photo = self.pixels[good], self.photo[good]
        kept, self.point = np.unique(self.point[good], return_inverse=True)
        self.points, self.spots, self.facing, self.tied = self.points[kept], self.spots[kept], self.facing[kept], self.tied[kept]

    def solve(self, rounds, scale):
        """Levenberg-Marquardt, with the points eliminated. What misses by much more than `scale` pixels hardly counts."""
        photo, point, cameras, points = self.photo, self.point, len(self.first), len(self.points)
        order = np.lexsort((point, photo))
        rows = np.concatenate([[0], np.cumsum(np.bincount(photo, minlength=cameras))])
        usual, damping, now = 1 / np.array([TURN] * 3 + [SHIFT] * 3 + [ZOOM] + [MIDDLE] * 2), 1e-4, self.cost(self.state, scale)
        for _ in range(rounds):
            ahead, pixels = self.seen(self.state)
            miss = pixels - self.pixels
            weight = 1 / (1 + (miss**2).sum(1) / scale**2)
            by_depth = 1 / np.maximum(ahead[:, 2], 1e-3)
            zoom = self.focals[photo] * by_depth
            by_place = np.zeros((len(miss), 2, 3))
            by_place[:, 0, 0] = by_place[:, 1, 1] = zoom
            by_place[:, :, 2] = -zoom[:, None] * ahead[:, :2] * by_depth[:, None]
            by_point = by_place @ self.turns[photo]
            by_camera = np.zeros((len(miss), 2, 9))
            by_camera[:, :, :3] = np.cross(ahead[:, None], by_place)
            by_camera[:, :, 3:6], by_camera[:, :, 6] = -by_point, pixels - self.middles[photo]
            by_camera[:, 0, 7] = by_camera[:, 1, 8] = 1
            weighed = by_camera * weight[:, None, None]
            cross = np.einsum("kia,kib->kab", weighed, by_point)
            camera_square, camera_slope = np.zeros((cameras, 9, 9)), np.zeros((cameras, 9))
            np.add.at(camera_square, photo, np.einsum("kia,kib->kab", weighed, by_camera))
            np.add.at(camera_slope, photo, np.einsum("kia,ki->ka", weighed, miss))
            point_square, point_slope = np.zeros((points, 3, 3)), np.zeros((points, 3))
            np.add.at(point_square, point, np.einsum("k,kia,kib->kab", weight, by_point, by_point))
            np.add.at(point_slope, point, np.einsum("k,kia,ki->ka", weight, by_point, miss))
            off = np.einsum("ij,ij->i", self.points - self.spots, self.facing) / SURFACE
            pull = self.tied / (1 + off**2 / 4) / SURFACE
            point_square += np.einsum("k,ki,kj->kij", pull / SURFACE, self.facing, self.facing)
            point_slope += (pull * off)[:, None] * self.facing
            camera_slope += self.moved(self.state) * usual
            while True:
                inverse = np.linalg.inv(point_square * (1 + damping * np.eye(3)) + 1e-6 * np.eye(3))
                shape = (9 * cameras, 3 * points)
                left = sparse.bsr_matrix((np.einsum("kab,kbc->kac", cross, inverse[point])[order], point[order], rows), shape=shape)
                right = sparse.bsr_matrix((cross[order], point[order], rows), shape=shape)
                square = -(left @ right.T).toarray()
                for i in range(cameras):
                    part = slice(9 * i, 9 * i + 9)
                    square[part, part] += camera_square[i] + np.diag(usual**2 + damping * np.diag(camera_square[i]))
                step = cho_solve(cho_factor(square), (left @ point_slope.ravel()).ravel() - camera_slope.ravel()).reshape(cameras, 9)
                move = np.einsum("kab,kb->ka", inverse, -point_slope - (right.T @ step.ravel()).reshape(points, 3))
                state = (Rotation.from_rotvec(step[:, :3]).as_matrix() @ self.turns, self.positions + step[:, 3:6], self.focals * np.exp(step[:, 6]), self.middles + step[:, 7:], self.points + move)
                new = self.cost(state, scale)
                if new < now:
                    self.turns, self.positions, self.focals, self.middles, self.points = state
                    damping = max(damping / 5, 1e-8)
                    break
                damping *= 8
                if damping > 1e4:
                    return
            if now - new < 2e-4 * now:
                return
            now = new


def main():
    started = clock.time()
    models = car.Car(road=True)
    dull = np.array([surface.material not in car.MIRRORS for surface in models.surfaces] + [True, False])
    fixed = np.array([surface.door is None and surface.material not in car.MIRRORS for surface in models.surfaces] + [False])
    cameras = first_guess()
    source = origin(cameras)
    stood = [models.stood(camera) for camera in cameras]
    found = models.each_view(stood, lambda view, i: details(cameras[i], view, dull))
    print(f"{sum(len(points) for points, _ in found)} details in {len(cameras)} photos, {clock.time() - started:.0f} s", flush=True)
    lost = set()
    for reach, off, scales in ((70, 25, ((40, 8), (15, 3), (6, 1.5))), (35, 5, ((20, 6), (8, 3), (4, 1.5), (3, 1)))):
        bundle = Bundle(cameras, found, find_pairs(cameras, models, stood, found, reach, off, lost), models, stood, fixed)
        print(f"{len(bundle.points)} points in {len(bundle.pixels)} places, typically {np.median(bundle.misses()):.2f} pixels off", flush=True)
        for limit, scale in scales:
            bundle.drop(limit)
            bundle.solve(12, scale)
        cameras = [bundle.camera(i) for i in range(len(cameras))]
        misses, count = bundle.misses(), np.bincount(bundle.photo, minlength=len(cameras))
        lost = set(np.flatnonzero(count < FEW))
        print(f"now {np.median(misses):.2f} pixels, and 4 of 5 below {np.percentile(misses, 80):.2f}, {clock.time() - started:.0f} s", flush=True)
    if "--details" in sys.argv:
        for i, camera in enumerate(cameras):
            print(camera.time, count[i], bundle.moved(bundle.state)[i].round(1), f"{np.median(misses[bundle.photo == i]) if count[i] else 0:.2f}")
    result = {
        camera.time: {"width": camera.width, "height": camera.height, "position": camera.position.round(6).tolist(), "turn": camera.turn.round(8).tolist(),
                      "focal": round(float(camera.focal), 2), "middle": camera.middle.round(2).tolist()}
        for camera in cameras
    }
    about = "Written by cameras.py. Like models/cameras.json, but each photo has a lens of its own; the rows of `turn` are right, down and ahead."
    lines = ",\n".join(f"  {json.dumps(time)}: {json.dumps(camera)}" for time, camera in result.items())
    FILE.write_text(f'{{\n "about": {json.dumps(about)},\n "from": "{source}",\n "cameras": {{\n{lines}\n }}\n}}\n')


if __name__ == "__main__":
    main()
