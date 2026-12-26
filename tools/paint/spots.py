"""Spots spread evenly over the surface of parts."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

def scatter(corners, spacing, at_least=0):
    """Spots on triangles, about so far apart: the triangle of each, and the shares of its corners."""
    areas = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) / 2
    ends = np.cumsum(areas) / spacing**2
    many = int(ends[-1]) if len(ends) else 0
    chance = np.random.default_rng(len(corners))
    triangle = np.minimum(np.searchsorted(ends, np.arange(many) + chance.random(many)), len(corners) - 1)
    if at_least:
        triangle = np.sort(np.concatenate([triangle, np.repeat(np.arange(len(corners)), np.maximum(at_least - np.bincount(triangle, minlength=len(corners)), 0))]))
    # A row of numbers that fills a square evenly, folded into the triangle
    order = np.arange(len(triangle))
    first, second = (0.5 + order * 0.7548776662) % 1, (0.5 + order * 0.5698402910) % 1
    over = first + second > 1
    first[over], second[over] = 1 - first[over], 1 - second[over]
    return triangle, np.column_stack([1 - first - second, first, second])


class Spots:
    """Spots on several surfaces: `surface` is the number of each one's surface in `surfaces`."""

    def __init__(self, surfaces, spacing, at_least=0):
        found = [scatter(surface.points[surface.faces], spacing, at_least) for surface in surfaces]
        self.surfaces = surfaces
        self.surface = np.repeat(np.arange(len(surfaces)), [len(triangle) for triangle, _ in found])
        self.triangle = np.concatenate([triangle for triangle, _ in found])
        self.shares = np.vstack([shares for _, shares in found])

    def on(self, values, opened=False):
        """The value at each spot of something that is known at the corners: a function of a surface."""
        return np.vstack([
            np.einsum("ij,ijk->ik", self.shares[mine], values(surface)[surface.faces[self.triangle[mine]]])
            for surface, mine in self.each()
        ])

    def each(self):
        ends = np.searchsorted(self.surface, np.arange(len(self.surfaces) + 1))
        return [(surface, slice(start, end)) for surface, start, end in zip(self.surfaces, ends[:-1], ends[1:])]


def in_parallel(do, things, workers=6):
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(do, things))
