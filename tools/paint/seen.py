"""What the photos show of the models: which spots, the outlines of the parts, and the colours."""
import cv2
import numpy as np

import light

BORDER = 5  # pixels at the edge of a photo that are not used
STEEP = 0.12  # cosine of the angle at which a surface is seen too flatly
PATCH, DETAIL = 2.0, 0.6  # millimetres over which the colour at a spot is taken, and the size of fine detail
BEYOND = 3.0  # millimetres beyond an outline
STEP, JUMP, SLOPE = 2, 0.004, 0.02  # pixels between the rays for outlines, and metres that a piece has to lie behind another, plus so much of its distance


def see(view, camera, points, normals, slack=0.002, steep=STEEP):
    """Which of these places a photo shows, nothing being in front of them, and how many millimetres of the surface one of
    its pixels covers there, along the direction in which it covers most."""
    pixels, depth = camera.project(points)
    inside = np.flatnonzero((depth > 0.05) & np.all((pixels > BORDER) & (pixels < (camera.width - BORDER, camera.height - BORDER)), axis=1))
    ways = points[inside] - camera.position
    far = np.linalg.norm(ways, axis=1)
    ways /= far[:, None]
    straight = -np.einsum("ij,ij->i", ways, normals[inside])
    facing = straight > steep
    inside, ways, far, straight = inside[facing], ways[facing], far[facing], straight[facing]
    clear = view.cast(camera.position, ways)[1] > far - slack - 0.001 / straight
    return inside[clear], (1000 * depth[inside[clear]] / camera.focal / straight[clear]).astype(np.float32)


class Outlines:
    """The outlines of the parts in a photo: where a part ends in front of another, or in front of a farther piece of itself.
    `part` has the number of the part in front at each of their pixels, `places` where that is in the car, `far` how far away,
    `out` the direction out of the part. `owner` says which part each surface belongs to."""

    def __init__(self, camera, view, owner, step=STEP):
        self.camera, self.step = camera, step
        ways, shape = camera.grid(step)
        hit, far = view.cast(camera.position, ways)
        part = np.where(hit >= 0, owner[view.numbers[hit]], -1).reshape(shape)
        far = np.where(hit >= 0, far, 50).reshape(shape)
        jump = JUMP + SLOPE * far
        number, front = np.arange(part.size).reshape(shape), []
        for one, other in ((np.s_[:-1, :], np.s_[1:, :]), (np.s_[:, :-1], np.s_[:, 1:])):
            edge = (part[one] != part[other]) | (np.abs(far[one] - far[other]) > jump[one])
            front.append(np.where(far[one] <= far[other], number[one], number[other])[edge])
        front = np.unique(np.concatenate(front))
        line = np.ones(shape, np.uint8)
        line.ravel()[front] = 0
        self.away, self.label = cv2.distanceTransformWithLabels(line, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        self.edge = np.zeros(self.label.max() + 1, np.int32)
        self.edge[self.label.ravel()[front]] = front
        # The direction out of the part, from where the rest of it lies around the pixel
        rows, columns = np.unravel_index(front, shape)
        good = (rows > 3) & (rows < shape[0] - 4) & (columns > 3) & (columns < shape[1] - 4) & (part.ravel()[front] >= 0)
        rows, columns, front = rows[good], columns[good], front[good]
        down, right = (offset.ravel() for offset in np.mgrid[-3:4, -3:4])
        around = rows[:, None] + down, columns[:, None] + right
        same = (part[around] == part[rows, columns][:, None]) & (far[around] < (far + jump)[rows, columns][:, None])
        out = -np.column_stack([same @ right, same @ down]).astype(float)
        size = np.linalg.norm(out, axis=1)
        good = size > 12
        front, self.out = front[good], out[good] / size[good, None]
        self.part, self.far = part.ravel()[front], far.ravel()[front]
        self.places = camera.position + ways[front] * self.far[:, None]
        self.pixels = (np.column_stack([columns[good], rows[good]]) + 0.5 + self.out / 2) * step

    def nearest(self, pixels):
        """How many pixels it is from here to the nearest outline, and where that is."""
        column, row = (pixels / self.step).astype(int).T
        row, column = row.clip(0, self.away.shape[0] - 1), column.clip(0, self.away.shape[1] - 1)
        y, x = np.unravel_index(self.edge[self.label[row, column]], self.away.shape)
        return self.away[row, column] * self.step, (np.column_stack([x, y]) + 0.5) * self.step


class Shown:
    """What the photos show at the spots: one entry for each spot and each photo that shows it, sorted by the photo. `light` is
    the colour there, and `behind` those at two places on the other side of the nearest outline. `size` is how many millimetres a pixel
    covers, `clear` how many millimetres it is to that outline, `crisp` how much fine detail there is, and `flat` whether the
    light has been taken out of the photo. `surface` has the number of each spot's surface among those of `models`, `stood`
    which of these stood like that in each photo."""

    def __init__(self, models, stood, shots, points, normals, surface, owner, picture=light.picture):
        def look(view, i):
            shot, usable = shots[i], np.flatnonzero(stood[i][surface])
            seen, size = see(view, shot, points[usable], normals[usable])
            seen = usable[seen]
            if len(seen) < 20:
                return None
            pixels, depth = shot.project(points[seen])
            fine, images = 1000 * depth / shot.focal, light.pyramid(picture(shot.time))
            clear, nearest = Outlines(shot, view, owner).nearest(pixels)
            out, level = (nearest - pixels) / np.maximum(clear, 1)[:, None], np.log2(PATCH / fine)
            colour = light.sample_at(images, pixels, level)
            # Just beyond the outline, for something thin such as a wire, and as far beyond it as the spot is on this side
            behind = [light.sample_at(images, nearest + out * far[:, None], level) for far in (BEYOND / fine, clear + 2 / fine)]
            crisp = np.abs(logs(light.sample_at(images, pixels, np.log2(DETAIL / fine))) - logs(colour)).mean(1)
            return [seen.astype(np.int32), size] + [values.astype(np.float32) for values in (clear * fine, colour, np.stack(behind, 1), crisp)]

        found = {i: result for i, result in enumerate(models.each_view(stood, look)) if result}
        self.photo = np.concatenate([np.full(len(seen), i, np.int16) for i, (seen, *_) in found.items()])
        self.spot, self.size, self.clear, self.light, self.behind, self.crisp = (np.concatenate(parts) for parts in zip(*found.values()))
        self.flat = np.array([picture is light.picture and light.flat_file(shot.time).exists() for shot in shots])[self.photo]
        self.starts = np.searchsorted(self.photo, np.arange(len(shots) + 1))
        self.many, self.photos = len(points), len(shots)

    def find(self, spots, photo):
        """The entries of these spots in a photo, or -1 where it doesn't show them."""
        start, end = self.starts[photo], self.starts[photo + 1]
        entries = np.minimum(np.searchsorted(self.spot[start:end], spots), end - start - 1) + start
        return np.where(self.spot[entries] == spots, entries, -1)

    def each(self):
        """The entries of every photo that has some."""
        return [slice(start, end) for start, end in zip(self.starts[:-1], self.starts[1:]) if end - start > 3]


def logs(light, least=0.004):
    """Colours to compare: twice as light is as far everywhere, but in the dark it counts less."""
    return np.log(np.maximum(light, 0) + least)
