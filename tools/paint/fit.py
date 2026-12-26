"""Finds how the real parts lie beside their models, by comparing the models with all photos at once.

  tools/heavy python tools/paint/fit.py              writes <work folder>/fit.npz for all parts, in about 20 minutes

The models miss the real parts by a few millimetres, and a photo laid over them would land beside its place. So every part
gets a net of nodes, and each node a shift. It is right when the outlines of the shifted part lie on edges in all photos that
show it, and when all of them show the same picture on its surface. Neighbouring nodes of a part shift alike, and none more
than it has to. Only the painting uses these shifts; the models stay as they are.
"""
import time as clock

import cv2
import numpy as np
from scipy import sparse
from scipy.spatial import cKDTree

import cameras
import car
import light
import spots
from seen import Outlines, see

FILE = car.WORK / "fit.npz"
# Metres between nodes, around a node and between the spots that are compared: finely for what photos show from near by
NETS = {"near": (0.014, 0.0135, 0.0022), "far": (0.035, 0.034, 0.0055)}
NEAR = 0.75  # millimetres of a surface that a pixel covers, up to which a part counts as seen from near by
ENOUGH = 140  # spots around a node
MOST = 6  # photos that are compared for a node
NOISE = 4  # grey levels
REACH, STEP = 12, 0.5  # millimetres beside an outline in which its edge is looked for, and how finely
SHARP = 25  # grey levels of an edge that counts half
CLEAR = 0.005  # metres from an outline from which on a surface counts as seen for sure
COLOURS = np.float32([1, 1.5, 1.5])  # how much brightness and the two colour differences count
EDGES, SURFACES = 1.0, 0.25  # what the outlines and the surfaces have to say
# For each round: how far and how finely the shifts are tried (millimetres), the photos' scale and blur, over how many nodes
# they vote together, and what it costs to differ from the neighbours by a millimetre, and to be a millimetre off
ROUNDS = [(12, 2.5, 4, 1.0, 1.6, 0.005, 0.0014), (3, 1.0, 2, 1.0, 0.85, 0.010, 0.0008), (1.2, 0.4, 2, 0.7, 0.65, 0.015, 0.0006)]


def ball(radius, step):
    """Shifts in all directions, up to a length, in metres."""
    line = np.arange(-(radius // step), radius // step + 1) * step
    shifts = np.stack(np.meshgrid(line, line, line, indexing="ij"), -1).reshape(-1, 3)
    return shifts[np.linalg.norm(shifts, axis=1) <= radius + 1e-6] / 1000


class Fit:
    """The shifts of all nodes. `parts` are the names of the parts, `part` is the number of each node's, `apart` how far the
    nodes of each part are from each other."""

    def __init__(self, parts, part, places, shifts, apart):
        self.parts, self.part, self.places, self.shifts, self.apart = list(parts), part, places, shifts, apart
        self.numbers = {name: number for number, name in enumerate(self.parts)}

    def save(self, path):
        np.savez(path, parts=np.array(self.parts), part=self.part, places=self.places, shifts=self.shifts, apart=self.apart)

    @staticmethod
    def load(path=FILE):
        found = np.load(path)
        return Fit(found["parts"].tolist(), *(found[name] for name in ("part", "places", "shifts", "apart")))

    def at(self, name, points):
        """How far these places on a part have to shift, in metres."""
        number = self.numbers.get(name, -1)
        mine = np.flatnonzero(self.part == number)
        if not len(mine):
            return np.zeros_like(points)
        apart = self.apart[number]
        gap, near = cKDTree(self.places[mine]).query(points, k=min(6, len(mine)))
        gap, near = gap.reshape(len(points), -1), near.reshape(len(points), -1)
        weight = np.exp(-0.5 * (gap**2 - gap[:, :1] ** 2) / (0.8 * apart) ** 2)
        shifts = np.einsum("ij,ijk->ik", weight, self.shifts[mine][near]) / weight.sum(1)[:, None]
        # Far from what the photos show, a part moves as a whole
        whole = np.exp(-0.5 * (np.maximum(gap[:, :1] - 1.5 * apart, 0) / 0.04) ** 2)
        return shifts * whole + np.median(self.shifts[mine], axis=0) * (1 - whole)


def shifted(models, fit):
    """The car with every part shifted."""
    moved = car.Car(road=models.road)
    moved.shifts = [fit.at(surface.part, surface.points) for surface in moved.surfaces]
    return moved


def profiles(outlines, image, scale, blur):
    """How sharply the picture changes across each outline, at steps of STEP millimetres from it, inside to outside."""
    by_pixel = outlines.camera.focal / scale / outlines.far / 1000  # pixels per millimetre
    across = np.arange(-REACH, REACH + STEP / 2, STEP)[None] * by_pixel[:, None]

    def look(offset):
        along = across + offset[:, None]
        return light.sample(image, outlines.pixels[:, :1] / scale + along * outlines.out[:, :1], outlines.pixels[:, 1:] / scale + along * outlines.out[:, 1:])

    width = np.maximum(blur, by_pixel * STEP)
    change = np.linalg.norm((look(width) - look(-width)) * COLOURS, axis=2)
    change = change / (change + SHARP)
    return (change - change.mean(1, keepdims=True)).astype(np.float16)


def small(time, scale, blur):
    """A photo as brightness and two colour differences, made smaller."""
    image = light.original(time)
    image = cv2.resize(image, (image.shape[1] // scale, image.shape[0] // scale), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(cv2.GaussianBlur(image, (0, 0), blur), cv2.COLOR_RGB2YCrCb)


class Net:
    """The nodes on all parts, with the spots around each, and which photos to compare for it."""

    def __init__(self, models, shots):
        self.shots, surfaces = shots, models.surfaces
        self.parts = sorted({surface.part for surface in surfaces if surface.material not in car.MIRRORS})
        number = {name: i for i, name in enumerate(self.parts)}
        self.owner = np.array([number.get(surface.part, -1) if surface.material not in car.MIRRORS else -1 for surface in surfaces] + [-1])
        self.there = np.array([models.there(shot.time) for shot in shots])
        views = [models.seen_by(shot) for shot in shots]
        kinds = self.nearness(surfaces, views)
        points, normals, owners, part = [], [], [], []
        for kind, (_, _, every) in NETS.items():
            mine = [i for i, surface in enumerate(surfaces) if self.owner[i] >= 0 and kinds.get(surface.part) == kind]
            found = spots.Spots([surfaces[i] for i in mine], every)
            where, facing = found.on(lambda surface: surface.points), found.on(lambda surface: surface.normals).astype(np.float32)
            surface, shown = np.array(mine, np.int32)[found.surface], np.zeros(len(where), bool)
            for seen, _ in self.see(views, where, facing, surface):
                shown[seen] = True
            points.append(where[shown]), normals.append(facing[shown]), owners.append(surface[shown])
        points, normals, owners = np.vstack(points), np.vstack(normals), np.concatenate(owners)
        order = np.argsort(self.owner[owners], kind="stable")
        self.points, self.normals, self.surface, self.part = points[order], normals[order], owners[order], self.owner[owners[order]]
        self.sizes = np.array([NETS[kinds.get(name, "far")][:2] for name in self.parts])
        self.place_nodes()

    def see(self, views, points, normals, surface):
        """For each photo, which of these places on surfaces it shows, and how coarsely."""
        def one(i):
            usable = np.flatnonzero(self.there[i][surface])
            seen, size = see(views[i], self.shots[i], points[usable], normals[usable], slack=0.003)
            return usable[seen].astype(np.int32), size
        return spots.in_parallel(one, range(len(self.shots)), 4)

    def nearness(self, surfaces, views):
        """Which parts photos show from near by, and which only from farther away."""
        mine = [i for i in range(len(surfaces)) if self.owner[i] >= 0]
        found = spots.Spots([surfaces[i] for i in mine], 0.012, at_least=0)
        owners = np.array(mine)[found.surface]
        best = np.full(len(owners), 99, np.float32)
        for seen, size in self.see(views, found.on(lambda surface: surface.points), found.on(lambda surface: surface.normals), owners):
            best[seen] = np.minimum(best[seen], size)
        kinds, part = {}, self.owner[owners]
        for i, name in enumerate(self.parts):
            size = best[(part == i) & (best < 99)]
            if len(size):
                kinds[name] = "near" if np.median(size) < NEAR else "far"
        return kinds

    def place_nodes(self):
        apart, reach = self.sizes[self.part].T
        cells = np.column_stack([self.part, np.floor(self.points / apart[:, None])]).astype(int)
        cell = np.unique(cells, axis=0, return_inverse=True)[1].ravel()
        count = np.bincount(cell)
        places = np.column_stack([np.bincount(cell, self.points[:, axis]) / count for axis in range(3)])
        part = np.zeros(len(count), int)
        part[cell] = self.part
        self.nodes, self.node_part = places[count > 5], part[count > 5]
        chance, self.regions = np.random.default_rng(0), [None] * len(self.nodes)
        for i in np.unique(self.node_part):
            mine, ours = np.flatnonzero(self.node_part == i), np.flatnonzero(self.part == i)
            for node, near in zip(mine, cKDTree(self.points[ours]).query_ball_point(self.nodes[mine], self.sizes[i, 1])):
                self.regions[node] = ours[np.sort(chance.permutation(near)[:ENOUGH])]

    def look(self, seen, views, points):
        """Finds what each photo shows of the spots, and which photos to compare for each node. `seen` are the outlines in
        the photos."""
        rows, sizes, clear = [], [], []
        for shot, outlines, (mine, size) in zip(self.shots, seen, self.see(views, points, self.normals, self.surface)):
            pixels, depth = shot.project(points[mine])
            rows.append(mine), sizes.append(size), clear.append(outlines.nearest(pixels)[0] * depth / shot.focal > CLEAR)
        starts = np.cumsum([0] + [len(mine) for mine in rows])
        shape, rows = (len(points), len(self.shots)), np.concatenate(rows)
        size = sparse.csc_matrix((np.concatenate(sizes), rows, starts), shape=shape).tocsr()
        self.sure = sparse.csc_matrix((np.concatenate(clear), rows, starts), shape=shape).tocsr()
        ends = np.cumsum([0] + [len(region) for region in self.regions])
        regions = sparse.csr_matrix((np.ones(ends[-1], np.float32), np.concatenate(self.regions), ends), shape=(len(self.nodes), len(points)))
        count = regions @ (size > 0).astype(np.float32)
        size = regions @ size
        self.photos = [self.choose(node, count[[node]].toarray()[0], size[[node]].toarray()[0]) for node in range(len(self.nodes))]

    def choose(self, node, count, size):
        """The photos to compare for a node: near ones, but not all from the same side."""
        usable = np.flatnonzero((count >= 30) & (count > 0.35 * len(self.regions[node])))
        if len(usable) < 2:
            return usable
        worth = count[usable] / count.max() / np.maximum(size[usable] / count[usable], 0.35)
        ways = np.array([self.nodes[node] - self.shots[i].position for i in usable])
        ways /= np.linalg.norm(ways, axis=1, keepdims=True)
        chosen, least = [], 0.12 * worth.max()
        while len(chosen) < MOST and worth.max() > least:
            best = int(worth.argmax())
            chosen.append(best)
            worth[best] = 0
            worth *= np.clip(np.degrees(np.arccos(np.clip(ways @ ways[best], -1, 1))) / 6, 0.15, 1)
        return usable[chosen]


def by_shift(camera, points):
    """The pixels of these places, and how they move with a shift."""
    ahead = (points - camera.position) @ camera.turn.T
    near = camera.focal / ahead[:, 2:]
    flat = ahead[:, :2] / ahead[:, 2:]
    return ahead[:, :2] * near + camera.middle, near * (camera.turn[0] - flat[:, :1] * camera.turn[2]), near * (camera.turn[1] - flat[:, 1:] * camera.turn[2])


def agreement(net, node, points, shifts, images, scale):
    """How alike the photos show the surface around a node, for each shift: 1 is the same picture."""
    region, photos = net.regions[node], net.photos[node]
    if len(photos) < 2:
        return np.zeros(len(shifts)), 0
    looks, shown = [], net.sure[region].toarray()[:, photos].T
    for i in photos:
        pixels, right, down = by_shift(net.shots[i], points[region])
        looks.append(light.sample(images[i], (pixels[:, :1] + right @ shifts.T) / scale, (pixels[:, 1:] + down @ shifts.T) / scale) * COLOURS)
    total, pairs = np.zeros(len(shifts)), 0
    for a in range(len(photos)):
        for b in range(a):
            both = shown[a] & shown[b]
            if both.sum() >= 25:
                one, other = looks[a][both], looks[b][both]
                one, other = one - one.mean(0), other - other.mean(0)
                noise = both.sum() * NOISE**2 * 3
                strength = (np.einsum("nmc,nmc->m", one, one) + noise) * (np.einsum("nmc,nmc->m", other, other) + noise)
                total += np.einsum("nmc,nmc->m", one, other) / np.sqrt(strength)
                pairs += 1
    return total / max(pairs, 1), pairs


def lines(net, seen, across, shifts, base):
    """For each node and shift, how much sharper the photos' edges are where the part's outlines would lie than around them."""
    total, weight = np.zeros((len(net.nodes), len(shifts)), np.float32), np.zeros(len(net.nodes))
    trees = {}
    for i in np.unique(net.node_part):
        mine = np.flatnonzero(net.node_part == i)
        trees[i] = mine, cKDTree(net.nodes[mine] + base[mine])

    def one(k):
        shot, edges, pairs = seen[k], across[k], []
        for i in np.unique(shot.part):
            if i in trees:
                ours, (mine, tree) = np.flatnonzero(shot.part == i), trees[i]
                gap, near = tree.query(shot.places[ours], k=min(3, len(mine)), distance_upper_bound=1.5 * net.sizes[i, 0])
                gap, near = gap.reshape(len(ours), -1), near.reshape(len(ours), -1)
                good = np.isfinite(gap)
                pairs.append(np.column_stack([np.broadcast_to(ours[:, None], near.shape)[good], mine[near[good]]]))
        if not pairs:
            return None
        edge, node = np.vstack(pairs).T
        _, right, down = by_shift(shot.camera, shot.places)
        way = (right * shot.out[:, :1] + down * shot.out[:, 1:]) * (shot.far / shot.camera.focal * 1000)[:, None]  # millimetres per metre
        at = way @ shifts.T / STEP + REACH / STEP
        low = np.clip(at.astype(int), 0, edges.shape[1] - 2)
        part, row = np.clip(at - low, 0, 1).astype(np.float32), np.arange(len(edges))[:, None]
        value = edges[row, low].astype(np.float32) * (1 - part) + edges[row, low + 1].astype(np.float32) * part
        order = np.argsort(node, kind="stable")
        edge, node = edge[order], node[order]
        starts = np.flatnonzero(np.concatenate([[True], np.diff(node) > 0]))
        return node[starts], np.add.reduceat(value[edge], starts, axis=0), np.diff(np.append(starts, len(edge)))

    for k in range(0, len(seen), 6):
        for result in spots.in_parallel(one, range(k, min(k + 6, len(seen)))):
            if result:
                node, value, count = result
                # A photo from near by has more pixels of the same edge, but not more to say
                total[node] += value * (np.minimum(count, 25) / count)[:, None]
                weight[node] += np.minimum(count, 25)
    return total / (weight[:, None] + 30), weight


def neighbours(net, spread, reach=2.5):
    """How much each node has to say about each other one of its part. `spread` counts in nodes."""
    rows, columns, weights = [], [], []
    for i in np.unique(net.node_part):
        mine, wide = np.flatnonzero(net.node_part == i), spread * net.sizes[i, 0]
        tree = cKDTree(net.nodes[mine])
        near = tree.sparse_distance_matrix(tree, reach * wide, output_type="coo_matrix")
        other = near.row != near.col
        rows.append(mine[near.row[other]]), columns.append(mine[near.col[other]]), weights.append(np.exp(-0.5 * (near.data[other] / wide) ** 2))
    return sparse.coo_matrix((np.concatenate(weights), (np.concatenate(rows), np.concatenate(columns))), shape=(len(net.nodes),) * 2).tocsr()


def settle(net, worth, sure, shifts, base, vote, apart, off, start):
    """The shift of every node: worth much, like its neighbours', and small. All in metres."""
    ties = neighbours(net, vote)
    known = ties @ sure + sure
    worth = (ties @ (worth * sure[:, None]) + worth * sure[:, None]) / np.maximum(known, 1e-6)[:, None] * np.minimum(known, 1)[:, None]
    ties = neighbours(net, 1)
    count = np.asarray(ties.sum(1)).ravel()
    ties = sparse.diags(1 / np.maximum(count, 1e-9)) @ ties
    grid, from_here, now = shifts * 1000, base * 1000, start * 1000
    own = off * ((grid**2).sum(1) + 2 * from_here @ grid.T)
    for turn in range(30):
        around = np.where(count[:, None] < 1e-6, now, ties @ now) - from_here
        score = worth - own - apart * ((grid**2).sum(1) - 2 * around @ grid.T)
        weight = np.exp((score - score.max(1, keepdims=True)) / max(0.03 * 0.8**turn, 0.005))
        now = from_here + weight @ grid / weight.sum(1, keepdims=True)
    return now / 1000


def fit_parts(models, shots, say=print):
    net = Net(models, shots)
    say(f"{len(net.nodes)} nodes on {len(np.unique(net.node_part))} parts")
    fit = Fit(net.parts, net.node_part, net.nodes, np.zeros_like(net.nodes), net.sizes[:, 0])
    for radius, step, scale, blur, vote, apart, off in ROUNDS:
        stand = models if not fit.shifts.any() else shifted(models, fit)
        views = [stand.seen_by(shot) for shot in shots]
        base, shifts = fit.shifts, ball(radius, step)
        points = net.points + np.vstack([fit.at(name, net.points[net.part == i]) for i, name in enumerate(net.parts)])
        total, weight, seen, images = 0, 0, [], []
        for k in range(0, len(shots), 24):  # in small lots, to need less memory
            lot = range(k, min(k + 24, len(shots)))
            outlines = spots.in_parallel(lambda i: Outlines(shots[i], views[i], net.owner, min(scale, 4)), lot, 4)
            found = spots.in_parallel(lambda i: small(shots[i].time, scale, blur), lot, 4)
            across = spots.in_parallel(lambda i: profiles(outlines[i - k], found[i - k], scale, blur), lot, 4)
            value, count = lines(net, outlines, across, shifts, base)
            total, weight = total + value * (count[:, None] + 30), weight + count
            seen, images = seen + outlines, images + found
        net.look(seen, views, points)
        edges = total / (weight[:, None] + 30)
        say(f"round of {step} mm: compared the outlines")
        found = spots.in_parallel(lambda node: agreement(net, node, points, shifts, images, scale), range(len(net.nodes)))
        alike, pairs = np.array([a for a, _ in found], np.float32), np.array([p for _, p in found])
        worth = EDGES * edges + SURFACES * alike * np.minimum(pairs / 3, 1)[:, None]
        known = np.minimum(pairs / 3, 1) * 0.5 + np.minimum(weight / 60, 1) * 0.5
        start = base.copy()
        if step == ROUNDS[0][1]:  # first each part as a whole
            for i in np.unique(net.node_part):
                mine = net.node_part == i
                together = (worth[mine] * known[mine, None]).sum(0) / max(known[mine].sum(), 1) - off * (shifts**2).sum(1) * 1e6
                start[mine] = shifts[together.argmax()]
        rest = np.flatnonzero((np.abs(shifts) < 1e-9).all(1))[0]
        fit.shifts = settle(net, worth, known, shifts, base, vote, apart, off, start)
        moved = np.linalg.norm(fit.shifts - base, axis=1) * 1000
        say(f"  outlines {edges[:, rest].mean():.3f}, at best {edges.max(1).mean():.3f}; surfaces {alike[pairs > 0, rest].mean():.2f}, at best {alike[pairs > 0].max(1).mean():.2f}; moved by {np.median(moved):.1f} mm, 9 of 10 by less than {np.percentile(moved, 90):.1f}")
    return fit


def main():
    started = clock.time()
    fit = fit_parts(car.Car(), list(cameras.load().values()), lambda text: print(f"{clock.time() - started:5.0f} s  {text}", flush=True))
    car.WORK.mkdir(parents=True, exist_ok=True)
    fit.save(FILE)


if __name__ == "__main__":
    main()
