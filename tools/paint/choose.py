"""Decides from which photo each spot of a surface is painted, and how the light of that photo is evened out there."""
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import breadth_first_order, maximum_flow
from scipy.spatial import cKDTree

from seen import logs

DARK = 0.0008  # added to the light before its logarithm is taken
LINKS = 7  # neighbours of a spot
SEAM = 2.0  # what it costs when neighbouring spots are painted from different photos
EDGE, STRANGE = 18, 0.45  # millimetres from an outline within which other things show, and how different they look, as a logarithm
THIN, BRIGHT = 5, 0.07  # the same for edges that are thin, and how light the things behind them have to be
GREY, TINT = np.array([0.3, 0.6, 0.1]), 0.12  # shares of the colours in brightness, and how much colour the light may have
TOO_BAD = 4.5  # what a photo may cost; spots without a better one get the colour of their surroundings
UNFLAT = 0.2  # what a photo counts whose light has not been taken out, next to one where it has


def sums(groups, values, many):
    return np.column_stack([np.bincount(groups, values[:, i], many) for i in range(values.shape[1])])


def even(shown, colour, trust, rounds=30):
    """How much lighter than the others each photo is as a whole, in each colour."""
    lighter, weight = np.zeros((shown.photos, 3)), trust[:, None]
    for _ in range(rounds):
        level = colour - lighter[shown.photo]
        usual = sums(shown.spot, weight * level, shown.many) / np.maximum(np.bincount(shown.spot, weight[:, 0], shown.many), 1e-9)[:, None]
        off = colour - usual[shown.spot]
        weight = trust[:, None] / (1 + (np.abs(off - lighter[shown.photo]).max(1, keepdims=True) / 0.2) ** 2)
        lighter = sums(shown.photo, weight * off, shown.photos) / np.maximum(np.bincount(shown.photo, weight[:, 0], shown.photos), 1e-9)[:, None]
        # The copies without light are right on the whole, or if there are none, the photos in the middle
        many = np.bincount(shown.photo, trust * (shown.flat if shown.flat.any() else 1), shown.photos)
        lighter -= np.median(lighter[many > min(100, many.max() / 2)], axis=0)
    return lighter


def middle(shown, level, trust, share=0.42):
    """The usual colour at each spot: that of the photos about in the middle, when they are put in order from dark to light, but
    rather a darker one, because what is left of sunlight and gleams makes things lighter."""
    order = np.lexsort((level.mean(1), shown.spot))
    spot, weight = shown.spot[order], trust[order].astype(float)
    total = np.bincount(spot, weight, shown.many)
    running = np.cumsum(weight) - np.concatenate([[0], np.cumsum(total)])[spot]
    near = np.exp(-0.5 * (((running - weight / 2) / np.maximum(total[spot], 1e-9) - share) / 0.12) ** 2) * weight + 1e-6 * weight
    return sums(spot, near[:, None] * level[order], shown.many) / np.maximum(np.bincount(spot, near, shown.many), 1e-15)[:, None]


def neighbours(points, normals, part, reach):
    """Which spots lie side by side on the same part and face the same way: a matrix of weights that add up to 1 in a row."""
    rows, columns = [], []
    for i in np.unique(part):
        mine = np.flatnonzero(part == i)
        gap, near = cKDTree(points[mine]).query(points[mine], k=min(LINKS + 1, len(mine)), distance_upper_bound=reach)
        gap, near = gap.reshape(len(mine), -1), near.reshape(len(mine), -1)
        good = np.isfinite(gap) & (near != np.arange(len(mine))[:, None])
        row = np.repeat(np.arange(len(mine)), near.shape[1]).reshape(near.shape)[good]
        rows.append(mine[row]), columns.append(mine[near[good]])
    rows, columns = np.concatenate(rows), np.concatenate(columns)
    alike = np.einsum("ij,ij->i", normals[rows], normals[columns]) > 0.3
    links = sparse.coo_matrix((np.ones(alike.sum(), np.float32), (rows[alike], columns[alike])), shape=(len(points),) * 2).tocsr()
    links = links.maximum(links.T)
    return (sparse.diags(1 / np.maximum(np.asarray(links.sum(1)).ravel(), 1)).astype(np.float32) @ links).tocsr()


def smooth(links, values, weight, rounds):
    """Values spread along the surface, from where they are known. Gives also how well each place is reached."""
    weight = np.asarray(weight, np.float32)[:, None]
    values = np.where(weight > 0, values, 0).astype(np.float32) * weight
    for _ in range(rounds):
        values, weight = (values + links @ values) / 2, (weight + links @ weight) / 2
    return values / np.maximum(weight, 1e-12), weight[:, 0]


def smooth_each(shown, links, values, weight, rounds):
    """The same for what each photo shows, one by one."""
    found = np.zeros_like(values)
    for mine in shown.each():
        spot = shown.spot[mine]
        found[mine] = smooth(links[spot][:, spot], values[mine], weight[mine], rounds)[0]
    return found


def pick(shown, links, cost, rounds=3, fine=100):
    """The photo for each spot: a cheap one, and where possible the same as its neighbours'. Tries for one photo after the
    other which spots should all change to it, by finding the cheapest cut between them. Gives the number of its entry in
    `shown`, or -1."""
    many, photos = shown.many, shown.photos
    order = np.lexsort((-cost, shown.spot))
    entry = np.full(many, -1)
    entry[shown.spot[order]] = order
    best, now = np.where(entry >= 0, shown.photo[entry], -1), np.where(entry >= 0, cost[entry], 0).astype(float)
    one, other = links.nonzero()
    one, other = one[one < other], other[one < other]
    for _ in range(rounds):
        changed = 0
        for mine in sorted(shown.each(), key=lambda entries: entries.start - entries.stop):
            photo = shown.photo[mine.start]
            free = np.flatnonzero(best[shown.spot[mine]] != photo) + mine.start
            spot, count = shown.spot[free], len(free)
            if not count:
                continue
            number = np.full(many, -1, np.int32)
            number[spot] = np.arange(count)
            to_change, to_stay = cost[free].astype(float), now[spot].copy()
            touched = np.flatnonzero((number[one] >= 0) | (number[other] >= 0))
            a, b = one[touched], other[touched]
            for here, there in ((a, b), (b, a)):  # neighbours that can't change
                edge = (number[here] >= 0) & (number[there] < 0) & (best[there] >= 0)
                here, there = number[here[edge]], best[there[edge]]
                np.add.at(to_stay, here, SEAM * (best[spot[here]] != there))
                np.add.at(to_change, here, SEAM * (there != photo))
            both = (number[a] >= 0) & (number[b] >= 0)
            a, b = number[a[both]], number[b[both]]
            apart = SEAM * (best[spot[a]] != best[spot[b]])
            np.add.at(to_change, a, SEAM - apart)
            np.add.at(to_change, b, -SEAM)
            least = np.minimum(to_change, to_stay)
            start, end, each = count, count + 1, np.arange(count)
            rows = np.concatenate([np.full(count, start), each, b])
            columns = np.concatenate([each, np.full(count, end), a])
            widths = np.concatenate([to_stay - least, to_change - least, 2 * SEAM - apart])
            pipes = sparse.csr_matrix((np.round(widths * fine).astype(np.int32), (rows, columns)), shape=(count + 2,) * 2)
            rest = pipes - maximum_flow(pipes, start, end).flow
            rest.data = np.maximum(rest.data, 0)
            rest.eliminate_zeros()
            reached = breadth_first_order(rest, start, return_predecessors=False)
            change = reached[reached < count]
            best[spot[change]], now[spot[change]], entry[spot[change]] = photo, cost[free[change]], free[change]
            changed += len(change)
        if changed < many / 500:
            break
    return entry


class Evened:
    """The photos made to agree. `usual` is the light from each spot if it were even. For that, each entry has to be multiplied
    by the exponent of `change`, and `haze` taken away: what the surface mirrors of the sky, which lies over all its colours
    alike. `patchy` is how much is left there that the others don't show: a sharp shadow, a gleam, or another thing. `known`
    tells at which spots the photos show the surface itself, and not what lies behind it."""

    def __init__(self, shown, ground):
        links, colour = ground.links, logs(shown.light)
        trust = np.minimum(1, 1.2 / shown.size) * np.clip((shown.clear - 0.8) / 2.5, 0.02, 1) * np.where(shown.flat, 1, UNFLAT)
        lighter = even(shown, colour, trust)
        level = colour - lighter[shown.photo]
        self.spilt = self.other_things(shown, links, level, lighter, middle(shown, level, trust)) | self.strangers(shown, ground)
        trust = trust * np.where(self.spilt, 1e-4, 1)
        off = level - middle(shown, level, trust)[shown.spot]
        # What differs from its surroundings, such as rust that lies a little beside itself, must not tinge them
        trust = trust / (1 + (np.abs(off - smooth_each(shown, links, off, trust, 12)).max(1) / 0.15) ** 2)
        slow = smooth_each(shown, links, off, trust, 12)
        self.patchy, self.uneven = np.abs(off - slow).mean(1), np.abs(slow).mean(1)
        self.known = np.bincount(shown.spot, ~self.spilt & (shown.clear > 0.3), shown.many) > 0
        # The same to calculate with: there the dark counts as much as the rest
        exact = np.log(shown.light + DARK) - lighter[shown.photo]
        self.usual = middle(shown, exact, trust)
        slow = smooth_each(shown, links, exact - self.usual[shown.spot], trust, 12)
        grey = (slow @ GREY)[:, None]
        self.change = -grey - np.clip(slow - grey, -TINT, TINT) - lighter[shown.photo]
        self.usual = np.exp(self.usual)
        self.haze = smooth_each(shown, links, shown.light * np.exp(self.change) - self.usual[shown.spot], trust, 16)

    def brighten(self, light):
        """Makes the whole as light as this, where the photos themselves can't tell."""
        by = light / np.median(self.usual @ GREY)
        self.usual, self.change, self.haze = self.usual * by, self.change + np.log(by), self.haze * by

    def strangers(self, shown, ground):
        """Entries in a strong colour, such as that of a red wire or of leaves, on a part that has another colour, and grey ones
        on a part that is of one strong colour throughout, such as wood, if most of the photos of the spot don't show it, or if
        there are too few to tell. Rust is not as strong."""
        red, green, blue = shown.light.T
        strong = 1 - shown.light.min(1) / np.maximum(shown.light.max(1), 1e-6)
        vivid = (shown.light @ GREY > 0.03) & ((strong > 0.9) | ((green > red) & (strong > 0.55)) | ((blue > 1.2 * green) & (strong > 0.65)))
        count, parts = np.bincount(shown.spot, minlength=shown.many), ground.part.max() + 1

        def rare(entries):
            often = np.bincount(shown.spot, entries, shown.many)
            return entries & ~((often > 0.6 * count) & (often >= 3))[shown.spot]

        def own(entries, share):
            """Whether this is what the part of each entry mostly looks like."""
            mostly = (count > 0) & (np.bincount(shown.spot, entries, shown.many) > 0.6 * count)
            return (np.bincount(ground.part, mostly, parts) > share * np.bincount(ground.part, count > 0, parts))[ground.part[shown.spot]]

        coloured = own(strong > 0.8, 0.5) & ground.uniform[shown.spot]
        return (rare(vivid) & ~own(vivid, 0.4)) | (rare(strong < 0.55) & coloured)

    def other_things(self, shown, links, level, lighter, seen):
        """Entries near an outline that look like what is on its other side, and not like the part farther inside."""
        clear = np.zeros(shown.many)
        near = shown.size < 2.5
        np.maximum.at(clear, shown.spot[near], shown.clear[near])
        around = clear.copy()
        for _ in range(3):
            around = np.maximum(around, most(links, around))
        weight = np.clip(clear / np.maximum(around, 0.1) - 0.3, 0, 1) ** 2
        inside, reached = smooth(links, seen, weight, 50)
        from_inside = np.abs(level - inside[shown.spot]).max(1)
        behind = np.abs(level[:, None] - (logs(shown.behind) - lighter[shown.photo][:, None])).max(2)
        from_behind, bright = behind.min(1), shown.behind[np.arange(len(level)), behind.argmin(1)] @ GREY
        reach = EDGE * np.clip(from_inside / 0.8, 1, 2.5)  # the stranger it is, the farther from the edge it may be
        beyond = (shown.clear < reach) & (from_inside > STRANGE) & (from_behind < 0.6 * from_inside) & (reached[shown.spot] > 1e-4)
        # A thin edge has no inside to compare with. If it looks like the road or the sky behind it, that is what one sees
        return beyond | ((shown.clear < THIN) & (from_behind < 0.35) & (bright > BRIGHT))


def most(links, values):
    """The highest value among the neighbours of each spot."""
    found = np.zeros(len(values))
    filled = np.flatnonzero(np.diff(links.indptr))
    found[filled] = np.maximum.reduceat(values[links.indices], links.indptr[filled])
    return found


def costs(shown, ground, evened, goal):
    """What speaks against painting a spot from a photo: it is far away or seen flatly, near an outline, unevenly lit there, or
    not sharp. `goal` is how many millimetres a pixel of the image covers at each spot."""
    crisp = smooth_each(shown, ground.links, shown.crisp[:, None], np.ones(len(shown.spot)), 6)[:, 0]
    best = np.full(shown.many, 1e-3)
    good = (shown.clear > 2) & (shown.size < 2)
    np.maximum.at(best, shown.spot[good], crisp[good])
    dull = np.clip(np.log2(best[shown.spot] / np.maximum(crisp, 1e-3)), 0, 3)
    coarse = np.log2(np.maximum(shown.size / (0.8 * goal[shown.spot]), 1))
    edge = np.clip((3 - shown.clear) / 3, 0, 1) ** 2
    return 0.6 * coarse + 1.2 * edge + 3 * (shown.clear < 0.7) + 6 * evened.spilt + 1.0 * (shown.flat.any() & ~shown.flat) + np.minimum(np.maximum(evened.patchy - 0.08, 0) / 0.25, 2.5) + 0.3 * np.minimum(evened.uneven / 0.5, 2.5) + 0.6 * dull
