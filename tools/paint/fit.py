"""Finds how the real parts lie beside their models, by comparing the models with all photos at once.

  tools/heavy python tools/paint/fit.py body inside          writes models/painted/fits/<group>.npz, in 2 to 6 minutes each

paint.py does it by itself for a group whose models or cameras have changed.

The models miss the real parts by a few millimetres, and a photo laid over them would land beside its place. So every part
gets a net of nodes, and each node a shift. It is right when the outlines of the shifted part lie on edges in all photos that
show it, and when all of them show the same picture on its surface. Neighbouring nodes of a part shift alike, and none more
than it has to. Only the painting uses these shifts; the models stay as they are.
"""
import hashlib
import re
import sys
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

FOLDER = car.root / "models/painted/fits"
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


def home(part):
    """What a part shifts together with: seams with the leather, and the dials with their print and needles as a whole."""
    return re.sub("(?<=/)(instrument-.*|speedometer|tachometer|fuel-gauge|temperature-gauge)$", "instruments", part.replace("-stitching", ""))


class Fit:
    """The shifts of the nodes on the parts of a group. `parts` are their names, `part` is the number of each node's, `apart`
    how far the nodes of each part are from each other."""

    def __init__(self, parts, part, places, shifts, apart):
        self.parts, self.part, self.places, self.shifts, self.apart = list(parts), part, places, shifts, apart
        self.numbers = {name: number for number, name in enumerate(self.parts)}

    def at(self, name, points):
        """How far these places on a part have to shift, in metres."""
        number = self.numbers.get(home(name), -1)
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


def mark(group):
    """Changes when the models of a group or the cameras do."""
    return hashlib.sha256(car.model_file(group).read_bytes() + cameras.origin(cameras.load().values()).encode()).hexdigest()[:16]


def load(group):
    """The fit of a group, or None if there is none for its models as they are now."""
    path = FOLDER / f"{group}.npz"
    if not path.exists():
        return None
    found = np.load(path)
    if str(found["mark"]) != mark(group):
        return None
    return Fit(found["parts"].tolist(), *(found[name] for name in ("part", "places", "shifts", "apart")))


def save(group, fit, mark):
    FOLDER.mkdir(parents=True, exist_ok=True)
    np.savez(FOLDER / f"{group}.npz", mark=mark, parts=np.array(fit.parts), part=fit.part, places=fit.places, shifts=fit.shifts, apart=fit.apart)


def shifted(fits):
    """The car with every part shifted for which one of these fits, by group, knows how."""
    models = car.Car()
    models.shifts = [fits[surface.group].at(surface.part, surface.points) if fits.get(surface.group) else 0 for surface in models.surfaces]
    return models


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
    """The nodes on the parts of a group, with the spots around each, and which photos to compare for it."""

    def __init__(self, models, shots, group):
        self.shots, surfaces = shots, models.surfaces
        ours = [surface.group == group and surface.material not in car.MIRRORS for surface in surfaces]
        names = sorted({surface.part for surface, own in zip(surfaces, ours) if own})
        self.parts = sorted({home(name) for name in names})
        self.homes = np.array([self.parts.index(home(name)) for name in names] + [-1])
        # Which part each surface belongs to, counting those on another part separately or together
        self.each = np.array([names.index(surface.part) if own else -1 for surface, own in zip(surfaces, ours)] + [-1])
        self.owner = self.homes[self.each]
        self.stood = [models.stood(shot) for shot in shots]
        kinds, useful = self.nearness(models)
        self.shots, self.stood = [shots[i] for i in useful], [self.stood[i] for i in useful]
        points, normals, owners, part = [], [], [], []
        for kind, (_, _, every) in NETS.items():
            mine = [i for i, surface in enumerate(surfaces) if self.owner[i] >= 0 and kinds.get(home(surface.part)) == kind]
            found = spots.Spots([surfaces[i] for i in mine], every)
            where, facing = found.on(lambda surface: surface.points), found.on(lambda surface: surface.normals).astype(np.float32)
            surface, shown = np.array(mine, np.int32)[found.surface], np.zeros(len(where), bool)
            for seen, _ in self.see(models, where, facing, surface):
                shown[seen] = True
            points.append(where[shown]), normals.append(facing[shown]), owners.append(surface[shown])
        points, normals, owners = np.vstack(points), np.vstack(normals), np.concatenate(owners)
        order = np.argsort(self.owner[owners], kind="stable")
        self.points, self.normals, self.surface, self.part = points[order], normals[order], owners[order], self.owner[owners[order]]
        self.sizes = np.array([NETS[kinds.get(name, "far")][:2] for name in self.parts])
        self.place_nodes()

    def see(self, models, points, normals, surface):
        """For each photo, which of these places on surfaces it shows, and how coarsely."""
        def one(view, i):
            usable = np.flatnonzero(self.stood[i][surface])
            seen, size = see(view, self.shots[i], points[usable], normals[usable], slack=0.003)
            return usable[seen].astype(np.int32), size
        return models.each_view(self.stood, one)

    def nearness(self, models):
        """Which parts photos show from near by, and which only from farther away. Also which photos show any of them."""
        surfaces = models.surfaces
        mine = [i for i in range(len(surfaces)) if self.owner[i] >= 0]
        found = spots.Spots([surfaces[i] for i in mine], 0.012)
        owners = np.array(mine)[found.surface]
        best, looks = np.full(len(owners), 99, np.float32), self.see(models, found.on(lambda surface: surface.points), found.on(lambda surface: surface.normals), owners)
        for seen, size in looks:
            best[seen] = np.minimum(best[seen], size)
        kinds, part = {}, self.owner[owners]
        for i, name in enumerate(self.parts):
            size = best[(part == i) & (best < 99)]
            if len(size):
                kinds[name] = "near" if np.median(size) < NEAR else "far"
        return kinds, [i for i, (seen, _) in enumerate(looks) if len(seen) > 20]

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

    def look(self, looks, points):
        """Which photos to compare for each node, by what each photo shows of the spots: which, how coarsely, and whether they
        are clear of all outlines."""
        starts = np.cumsum([0] + [len(seen) for seen, _, _ in looks])
        shape, rows = (len(points), len(self.shots)), np.concatenate([seen for seen, _, _ in looks])
        size, self.sure = (sparse.csc_matrix((np.concatenate(values), rows, starts), shape=shape).tocsr() for values in list(zip(*looks))[1:])
        ends = np.cumsum([0] + [len(region) for region in self.regions])
        regions = sparse.csr_matrix((np.ones(ends[-1], np.float32), np.concatenate(self.regions), ends), shape=(len(self.nodes), len(points)))
        count, size = (regions @ (size > 0).astype(np.float32)).toarray(), (regions @ size).toarray()
        self.photos = [self.choose(node, count[node], size[node]) for node in range(len(self.nodes))]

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
        return np.zeros(len(shifts), np.float32), 0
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
    return (total / max(pairs, 1)).astype(np.float32), pairs


def lines(net, trees, outlines, across, shifts):
    """For each node and shift, how much sharper a photo's edges are where the part's outlines would lie than around them: the
    nodes, the sums over the pixels of the outlines, and how many these are."""
    pairs = []
    for i in np.unique(outlines.part):
        if i in trees:
            ours, (mine, tree) = np.flatnonzero(outlines.part == i), trees[i]
            gap, near = tree.query(outlines.places[ours], k=min(3, len(mine)), distance_upper_bound=1.5 * net.sizes[i, 0])
            gap, near = gap.reshape(len(ours), -1), near.reshape(len(ours), -1)
            good = np.isfinite(gap)
            pairs.append(np.column_stack([np.broadcast_to(ours[:, None], near.shape)[good], mine[near[good]]]))
    if not sum(map(len, pairs)):
        return None
    edge, node = np.vstack(pairs).T
    _, right, down = by_shift(outlines.camera, outlines.places)
    way = (right * outlines.out[:, :1] + down * outlines.out[:, 1:]) * (outlines.far / outlines.camera.focal * 1000)[:, None]  # millimetres per metre
    value = np.empty((len(way), len(shifts)), np.float32)
    for k in range(0, len(way), 4000):
        at = (way[k:k + 4000] @ shifts.T / STEP + REACH / STEP).astype(np.float32)
        low = np.clip(at.astype(np.int32), 0, across.shape[1] - 2)
        part, edges = np.clip(at - low, 0, 1), across[k:k + 4000].astype(np.float32)
        value[k:k + 4000] = np.take_along_axis(edges, low, 1) * (1 - part) + np.take_along_axis(edges, low + 1, 1) * part
    order = np.argsort(node, kind="stable")
    node, count = np.unique(node[order], return_counts=True)
    ends = np.concatenate([[0], np.cumsum(count)])
    sums = sparse.csr_matrix((np.ones(len(edge), np.float32), edge[order], ends), shape=(len(node), len(value))) @ value
    return node, sums, count


def neighbours(net, spread, reach=2.5):
    """How much each node has to say about each other one of its part. `spread` counts in nodes."""
    rows, columns, weights = [], [], []
    for i in np.unique(net.node_part):
        mine, wide = np.flatnonzero(net.node_part == i), spread * net.sizes[i, 0]
        tree = cKDTree(net.nodes[mine])
        near = tree.sparse_distance_matrix(tree, reach * wide, output_type="coo_matrix")
        other = near.row != near.col
        rows.append(mine[near.row[other]]), columns.append(mine[near.col[other]]), weights.append(np.exp(-0.5 * (near.data[other] / wide) ** 2).astype(np.float32))
    return sparse.coo_matrix((np.concatenate(weights), (np.concatenate(rows), np.concatenate(columns))), shape=(len(net.nodes),) * 2).tocsr()


def settle(net, worth, sure, shifts, base, vote, apart, off, start):
    """The shift of every node: worth much, like its neighbours', and small. All in metres."""
    ties, sure = neighbours(net, vote), sure.astype(np.float32)
    known = ties @ sure + sure
    worth = worth * sure[:, None]
    worth = (ties @ worth + worth) * (np.minimum(known, 1) / np.maximum(known, 1e-6))[:, None]
    ties = neighbours(net, 1)
    count = np.asarray(ties.sum(1)).ravel()
    ties = sparse.diags(1 / np.maximum(count, 1e-9)) @ ties
    grid, from_here, now = ((values * 1000).astype(np.float32) for values in (shifts, base, start))
    own = off * ((grid**2).sum(1) + 2 * from_here @ grid.T)
    for turn in range(30):
        around = np.where(count[:, None] < 1e-6, now, ties @ now) - from_here
        score = worth - own - apart * ((grid**2).sum(1) - 2 * around @ grid.T)
        score = np.exp((score - score.max(1, keepdims=True)) / max(0.03 * 0.8**turn, 0.005))
        now = from_here + score @ grid / score.sum(1, keepdims=True)
    return now.astype(float) / 1000


def fit_group(group, shots, say=print):
    before = mark(group)  # should the models change meanwhile, this fit doesn't count
    others = {name: load(name) for name in car.GROUPS if name != group}
    net = Net(shifted(others), shots, group)
    shots = net.shots
    say(f"{group}: {len(net.nodes)} nodes on {len(np.unique(net.node_part))} parts, seen in {len(shots)} photos")
    fit = Fit(net.parts, net.node_part, net.nodes, np.zeros_like(net.nodes), net.sizes[:, 0])
    for radius, step, scale, blur, vote, apart, off in ROUNDS:
        models = shifted({**others, group: fit})
        base, shifts, images = fit.shifts, ball(radius, step), [None] * len(shots)
        points = net.points + np.vstack([fit.at(name, net.points[net.part == i]) for i, name in enumerate(net.parts)])

        def look(view, i):
            """What a photo shows, and how sharp it is across the outlines there."""
            usable = np.flatnonzero(net.stood[i][net.surface])
            seen, size = see(view, shots[i], points[usable], net.normals[usable], slack=0.003)
            seen, outlines, images[i] = usable[seen].astype(np.int32), Outlines(shots[i], view, net.each, scale), small(shots[i].time, scale, blur)
            outlines.part = net.homes[outlines.part]
            pixels, depth = shots[i].project(points[seen])
            clear = outlines.nearest(pixels)[0] * depth / shots[i].focal > CLEAR
            return (seen, size, clear), lines(net, trees, outlines, profiles(outlines, images[i], scale, blur), shifts)

        trees = {i: (np.flatnonzero(net.node_part == i), cKDTree((net.nodes + base)[net.node_part == i])) for i in np.unique(net.node_part)}
        total, weight, looks = np.zeros((len(net.nodes), len(shifts)), np.float32), np.zeros(len(net.nodes)), []
        for seen, found in models.each_view(net.stood, look):
            looks.append(seen)
            if found:
                node, value, count = found
                # A photo from near by has more pixels of the same edge, but not more to say
                total[node] += value * (np.minimum(count, 25) / count)[:, None]
                weight[node] += np.minimum(count, 25)
        net.look(looks, points)
        edges = total / (weight[:, None] + 30)
        say(f"  steps of {step} mm: compared the outlines")
        found = spots.in_parallel(lambda node: agreement(net, node, points, shifts, images, scale), range(len(net.nodes)))
        alike, pairs = (np.array(values) for values in zip(*found))
        del found, images
        worth = (EDGES * edges + SURFACES * alike * np.minimum(pairs / 3, 1)[:, None]).astype(np.float32)
        known = np.minimum(pairs / 3, 1) * 0.5 + np.minimum(weight / 60, 1) * 0.5
        start = base.copy()
        if not base.any():  # first each part as a whole
            for i in np.unique(net.node_part):
                mine = net.node_part == i
                together = (worth[mine] * known[mine, None]).sum(0) / max(known[mine].sum(), 1) - off * (shifts**2).sum(1) * 1e6
                start[mine] = shifts[together.argmax()]
        rest = np.flatnonzero((np.abs(shifts) < 1e-9).all(1))[0]
        fit.shifts = settle(net, worth, known, shifts, base, vote, apart, off, start)
        moved = np.linalg.norm(fit.shifts - base, axis=1) * 1000
        say(f"  outlines {edges[:, rest].mean():.3f}, at best {edges.max(1).mean():.3f}; surfaces {alike[pairs > 0, rest].mean():.2f}, at best {alike[pairs > 0].max(1).mean():.2f}; moved by {np.median(moved):.1f} mm, 9 of 10 by less than {np.percentile(moved, 90):.1f}")
    save(group, fit, before)


def main():
    started = clock.time()
    for group in sys.argv[1:] or car.GROUPS:
        fit_group(group, list(cameras.load().values()), lambda text: print(f"{clock.time() - started:5.0f} s  {text}", flush=True))


if __name__ == "__main__":
    main()
