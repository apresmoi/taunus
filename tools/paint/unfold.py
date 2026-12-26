"""Unfolds the surface of parts and gives every piece of it a place in one square image.

The pieces of a part stay together, so that where a graphics card makes the image smaller, a part mixes with itself before it
mixes with its neighbours. Triangles that are not wanted in the image all go to one empty spot in its corner.
"""
import cv2
import numpy as np
import xatlas
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from scipy import sparse
from scipy.sparse.csgraph import connected_components

GAP, MARGIN = 3, 5  # pixels between the pieces of a part, and around each part
FULL, TINY, GAIN = 0.7, 900, 0.85  # when a piece is not cut further: so full, so few pixels, or less room gained than this
EMPTY = 12  # pixels, the side of the empty spot


class Unfolded:
    """Where a shape's triangles are in the image. `corners` are the old numbers of its new corners, `places` their pixels.
    `triangles` stand in the order `kept`: first the `inside` ones that have a place, then those on the empty spot."""

    def __init__(self, corners, triangles, places, kept, inside):
        self.corners, self.triangles, self.places, self.kept, self.inside = corners, triangles, places, kept, inside


def cut(points, normals, faces):
    """Cuts a shape into flat pieces that fill their rectangles well. `points` are in pixels. Gives for each piece which of
    the faces it has, the places of their corners in it, and its size."""
    used, triangles = np.unique(faces, return_inverse=True)
    atlas, packing = xatlas.Atlas(), xatlas.PackOptions()
    atlas.add_mesh(points[used].astype(np.float32), triangles.reshape(-1, 3).astype(np.uint32), normals[used].astype(np.float32))
    options = xatlas.ChartOptions()
    options.max_iterations, options.max_cost, options.normal_seam_weight, options.normal_deviation_weight = 3, 16, 0.5, 1
    packing.texels_per_unit = 1
    atlas.generate(options, packing)
    _, triangles, places = atlas.get_mesh(0)
    triangles = triangles.reshape(-1, 3).astype(int)
    places = (places * (atlas.width, atlas.height))[triangles]
    pieces = []
    for mine in together(triangles):
        pieces += divide(mine, places[mine], triangles[mine])[1]
    return pieces


def together(triangles):
    """Groups of triangles that hang together."""
    count = triangles.max() + 1
    links = sparse.coo_matrix((np.ones(2 * len(triangles)), (triangles[:, :2].ravel(), triangles[:, 1:].ravel())), shape=(count, count))
    group = connected_components(links, directed=False)[1][triangles[:, 0]]
    order = np.argsort(group, kind="stable")
    return np.split(order, np.flatnonzero(np.diff(group[order])) + 1)


def divide(faces, places, triangles):
    """Lays a piece straight, or cuts it in two where that takes less room, such as a ring, and each half again."""
    flat = places.reshape(-1, 2)
    _, _, angle = cv2.minAreaRect(flat.astype(np.float32))
    turn = np.radians(angle)
    straight = places @ np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
    low = straight.min((0, 1))
    size = straight.max((0, 1)) - low
    whole = (size[0] + GAP) * (size[1] + GAP), [(faces, straight - low, size)]
    one, other = places[:, 1] - places[:, 0], places[:, 2] - places[:, 0]
    area = np.abs(one[:, 0] * other[:, 1] - one[:, 1] * other[:, 0]).sum() / 2
    if len(faces) < 4 or whole[0] < TINY or area > FULL * size[0] * size[1]:
        return whole
    along = straight.mean(1)[:, size.argmax()]
    first = along < (along.min() + along.max()) / 2
    if first.all() or not first.any():
        return whole
    room, pieces = 0, []
    for half in (first, ~first):
        for mine in together(triangles[half]):
            mine = np.flatnonzero(half)[mine]
            needed, parts = divide(faces[mine], places[mine], triangles[mine])
            room, pieces = room + needed, pieces + parts
    return (room, pieces) if room < GAIN * whole[0] else whole


def lay(sizes, width, gap, first=()):
    """Puts rectangles side by side on a board of this width, the highest first, each as low as it goes. `first` goes to the
    corner. Gives the left and the top of each, whether it lies on its side, and the height they take."""
    sizes = np.ceil(sizes).astype(int) + gap
    spots, turned = np.zeros((len(sizes), 2), int), np.zeros(len(sizes), bool)
    lefts, heights = [0], [0]  # the upper edge of what is there, as steps from left to right
    for number in [*first, *(i for i in np.lexsort((-sizes.max(1), -sizes.min(1))) if i not in first)]:
        best = None
        for side in (False, True):
            wide, high = sizes[number][::-1] if side else sizes[number]
            for step, left in enumerate(lefts):
                if left + wide > width:
                    break
                top, last = 0, step
                while last < len(lefts) and lefts[last] < left + wide:
                    top = max(top, heights[last])
                    last += 1
                if best is None or (top + high, left) < best[0]:
                    best = (top + high, left), side, step, last, top, wide
        (bottom, left), turned[number], step, last, top, wide = best
        spots[number] = left, top
        end = left + wide
        rest = [(end, heights[last - 1])] if (lefts[last] if last < len(lefts) else width) > end else []
        lefts[step:last] = [left, *[at for at, _ in rest]]
        heights[step:last] = [bottom, *[height for _, height in rest]]
    return spots, turned, max(heights)


def unfold(shapes, size, say=print):
    """Gives each shape its places in an image of `size` x `size` pixels. A shape is (points in millimetres, normals, faces,
    which faces are wanted, millimetres per pixel for each of these). When not all fit, everything becomes smaller."""
    shrink = 1.0
    while True:
        parts, blocks = [], []
        for points, normals, faces, wanted, fine in shapes:
            usual, pieces = np.median(fine), []
            corners = points[faces[wanted]]
            areas = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
            for mine, places, extent in cut(points * (shrink / usual), normals, faces[wanted]):
                # A piece gets as much room as the finest quarter of it needs
                order = np.argsort(fine[mine])
                share = np.cumsum(areas[mine][order])
                zoom = usual / fine[mine][order[min(np.searchsorted(share, 0.25 * share[-1]), len(order) - 1)]]
                pieces.append((mine, places * zoom, extent * zoom))
            sizes = np.array([piece[2] for piece in pieces])
            room = np.prod(sizes + GAP, axis=1).sum()
            tries = [int(max(np.sqrt(room) * share, sizes.min(1).max() + GAP + 1)) for share in (0.7, 0.85, 1, 1.15, 1.4)]
            laid = [(lay(sizes, width, GAP), width) for width in sorted(set(tries))]
            (spots, turned, height), width = min(laid, key=lambda found: found[0][2] * found[1])
            parts.append((pieces, spots, turned))
            blocks.append((width, height))
        spots, turned, height = lay(np.array([*blocks, (EMPTY, EMPTY)]), size, 2 * MARGIN, [len(blocks)])
        say(f"  {height / size:.0%} of the image's height with everything {shrink:.0%} as large as wanted")
        if height <= size:
            break
        shrink *= min(0.99, (size / height) ** 0.5 * 1.003)
    empty = spots[-1] + MARGIN + EMPTY / 2
    unfolded = []
    for (_, _, faces, wanted, _), (pieces, inner, sideways), corner, over in zip(shapes, parts, spots, turned):
        inside, places = np.concatenate([piece[0] for piece in pieces]), []
        for (_, flat, _), spot, side in zip(pieces, inner, sideways):
            places.append((flat[:, :, ::-1] if side else flat) + spot)
        places = np.vstack(places)
        places = (places[:, :, ::-1] if over else places) + corner + MARGIN + GAP / 2
        number = np.repeat(np.arange(len(pieces)), [len(piece[0]) for piece in pieces])
        old = np.flatnonzero(wanted)[inside]
        # One new corner for each old one in each piece
        keys, first, triangles = np.unique((number[:, None] * (faces.max() + 1) + faces[old]).ravel(), return_index=True, return_inverse=True)
        rest, others = np.unique(faces[~wanted], return_inverse=True)
        corners = np.concatenate([keys % (faces.max() + 1), rest])
        triangles = np.vstack([triangles.reshape(-1, 3), others.reshape(-1, 3) + len(keys)]).astype(np.int32)
        places = np.vstack([places.reshape(-1, 2)[first], np.broadcast_to(empty, (len(rest), 2))])
        unfolded.append(Unfolded(corners, triangles, places, np.concatenate([old, np.flatnonzero(~wanted)]), len(old)))
    return unfolded


def texels(places, triangles, size):
    """Which triangle each pixel of the image is on, or -1, and where on it: the shares of its corners. Pixels that a triangle
    only touches count too."""
    scene = rtcore_scene.EmbreeScene()
    TriangleMesh(scene, np.column_stack([places, np.zeros(len(places))]).astype(np.float32), triangles.astype(np.int32))
    x, y = np.meshgrid(np.arange(size) + 0.5, np.arange(size) + 0.5)
    starts = np.column_stack([x.ravel(), y.ravel(), np.ones(x.size)]).astype(np.float32)
    found = scene.run(starts, np.broadcast_to(np.float32([0, 0, -1]), starts.shape).copy(), output=1)
    triangle, shares = found["primID"].copy(), np.stack([1 - found["u"] - found["v"], found["u"], found["v"]], -1)
    for corner in range(3):
        start, end = places[triangles[:, corner]], places[triangles[:, (corner + 1) % 3]]
        steps = np.ceil(np.linalg.norm(end - start, axis=1) * 2).astype(int) + 1
        which = np.repeat(np.arange(len(triangles)), steps)
        along = (np.arange(len(which)) - np.repeat(np.cumsum(steps) - steps, steps)) / np.maximum(steps - 1, 1)[which]
        pixel = np.floor(start[which] + (end - start)[which] * along[:, None]).astype(int)
        good = np.all((pixel >= 0) & (pixel < size), axis=1)
        pixel, which, along = pixel[good, 1] * size + pixel[good, 0], which[good], along[good]
        pixel, first = np.unique(pixel, return_index=True)
        free = triangle[pixel] < 0
        pixel, first = pixel[free], first[free]
        triangle[pixel] = which[first]
        shares[pixel] = 0
        shares[pixel, corner], shares[pixel, (corner + 1) % 3] = 1 - along[first], along[first]
    return triangle.reshape(size, size), shares.reshape(size, size, 3)
