"""Tools to make the shapes, in millimetres.

Crisp parts are solids of the manifold3d library: outlines pushed out to a plate, turned profiles, joined and cut. Soft parts,
such as the seats and the crash pad, are distance fields: functions that tell for any point how far it lies outside the
surface. Belts, seals and cables are sections carried along a path. All of them end up as a Mesh.
"""
import math

import fast_simplification
import numpy as np
import vtk
from manifold3d import CrossSection, JoinType, Manifold, OpType, triangulate
from scipy.interpolate import CubicSpline
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy

ROUND = 5                                                       # points on a quarter of a rounded corner


def vec(*v):
    return np.array(v, float)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-15)


class Mesh:
    """Points, triangles and, where the exact ones are known, normals."""

    def __init__(self, points, faces, normals=None):
        self.points, self.faces = np.asarray(points, float).reshape(-1, 3), np.asarray(faces, int).reshape(-1, 3)
        self.normals = None if normals is None else np.asarray(normals, float)

    def moved(self, turn, shift=(0, 0, 0)):
        turn = np.asarray(turn, float)
        faces = self.faces if np.linalg.det(turn) > 0 else self.faces[:, ::-1]
        return Mesh(self.points @ turn.T + shift, faces, None if self.normals is None else unit(self.normals @ np.linalg.inv(turn)))

    def mirrored(self):
        """The same part for the other side of the car."""
        return self.moved(np.diag([-1., 1, 1]))

    def shaded(self, crease=50):
        """With normals: smooth over soft edges, split at hard ones. Large faces count more, so that they stay flat."""
        if self.normals is not None:
            return self
        p, f = self.points, self.faces
        _, first, index = np.unique(np.round(p * 1000).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        p, f = p[first], index.reshape(-1)[f]
        cross = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        size = np.linalg.norm(cross, axis=1)
        f, cross, size = f[size > 1e-6], cross[size > 1e-6], size[size > 1e-6]
        n = cross / size[:, None]
        corner = f.reshape(-1)
        order = np.argsort(corner, kind="stable")
        start = np.searchsorted(corner[order], np.arange(len(p) + 1))
        limit, out = math.cos(math.radians(crease)), np.zeros((len(corner), 3))
        for v in range(len(p)):
            at = order[start[v]:start[v + 1]]
            t = at // 3
            out[at] = (n[t] @ n[t].T > limit) @ cross[t]
        out = unit(out)
        key = np.hstack([corner[:, None], np.round(out * 200).astype(np.int64)])
        _, first, index = np.unique(key, axis=0, return_index=True, return_inverse=True)
        return Mesh(p[corner[first]], index.reshape(-1, 3), out[first])


def merge(*things, crease=50):
    """Several solids and meshes as one mesh with normals."""
    points, faces, normals, n = [], [], [], 0
    for thing in things:
        m = (thing if isinstance(thing, Mesh) else mesh_of(thing)).shaded(crease)
        points.append(m.points); faces.append(m.faces + n); normals.append(m.normals)
        n += len(m.points)
    return Mesh(np.vstack(points), np.vstack(faces), np.vstack(normals))


def mesh_of(solid):
    m = solid.to_mesh()
    return Mesh(m.vert_properties[:, :3], m.tri_verts)


# --- Outlines ------------------------------------------------------------------------------------------------------
def outline(points, radius=0., steps=ROUND):
    """A closed outline; radius rounds its corners, one number for all of them or one for each."""
    p = np.asarray(points, float)
    if np.any(radius):
        p = round_corners(p, radius, steps)
    return CrossSection.non_zero(p)


def round_corners(points, radius, steps=ROUND):
    p, out = np.asarray(points, float), []
    radii = np.broadcast_to(np.asarray(radius, float), len(p))
    for a, b, c, r in zip(np.roll(p, 1, 0), p, np.roll(p, -1, 0), radii):
        u, v = unit(a - b), unit(c - b)
        half = math.acos(np.clip(u @ v, -1, 1)) / 2
        if r <= 0 or half > math.radians(88):
            out.append(b)
            continue
        cut = min(r / math.tan(half), np.linalg.norm(a - b) * .49, np.linalg.norm(c - b) * .49)
        middle, r = b + unit(u + v) * cut / math.cos(half), cut * math.tan(half)
        e, g = b + u * cut - middle, b + v * cut - middle
        angle = math.acos(np.clip(unit(e) @ unit(g), -1, 1))
        for t in np.linspace(0, 1, max(2, int(round(steps * angle / (math.pi / 2))) + 1)):
            out.append(middle + (math.sin((1 - t) * angle) * e + math.sin(t * angle) * g) / math.sin(angle))
    return np.array(out)


def rect(x0, x1, y0, y1, radius=0., steps=ROUND):
    return outline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], radius, steps)


def disc(radius, centre=(0, 0), sides=32):
    a = np.arange(sides) * 2 * np.pi / sides
    return CrossSection.non_zero(np.c_[centre[0] + radius * np.cos(a), centre[1] + radius * np.sin(a)])


def slot(a, b, radius, sides=16):
    """A long hole or bar with round ends."""
    return CrossSection.batch_hull([disc(radius, a, sides), disc(radius, b, sides)])


def grown(section, by, sides=16):
    return section.offset(by, JoinType.Round, 2., sides)


# --- Solids, built looking at the x-y plane with z towards the viewer ----------------------------------------------------
def plate(section, low, high, edge=0., under=0., steps=2):
    """An outline pushed out from low to high. edge rounds the rim at the top, under the one at the bottom."""
    levels = []
    for e, z, way in ((under, low, 1), (edge, high, -1)):
        turn = np.linspace(0, np.pi / 2, steps + 1) if e else [0.]
        levels += [(z + way * e * (1 - math.sin(t)), e * (1 - math.cos(t))) for t in turn]
    return layered(section, sorted(levels))


def layered(section, levels):
    """A solid with this outline at every level; levels: (z, how far the outline has shrunk there), from the bottom up."""
    contours = [np.asarray(c, float) for c in section.to_polygons()]
    points, faces = [], []
    total = sum(map(len, contours))
    for z, by in levels:
        points += [np.c_[shrunk(c, by), np.full(len(c), z)] for c in contours]
    for k in range(len(levels) - 1):
        start = 0
        for c in contours:
            i = np.arange(len(c)) + start
            j = np.roll(i, -1)
            a, b = k * total, (k + 1) * total
            faces += [np.stack([i + a, j + a, j + b], 1), np.stack([i + a, j + b, i + b], 1)]
            start += len(c)
    for level, turn in ((0, -1), (len(levels) - 1, 1)):
        lid = np.asarray(triangulate([shrunk(c, levels[level][1]) for c in contours]), int) + level * total
        faces.append(lid[:, ::turn])
    return as_solid(Mesh(np.vstack(points), np.vstack(faces)))


def shrunk(contour, by):
    """A contour moved into its material, point by point."""
    if not by:
        return contour
    back, on = unit(contour - np.roll(contour, 1, 0)), unit(np.roll(contour, -1, 0) - contour)
    n0, n1 = np.c_[back[:, 1], -back[:, 0]], np.c_[on[:, 1], -on[:, 0]]
    middle = unit(n0 + n1)
    return contour - middle * (by / np.maximum((middle * n0).sum(1), .35))[:, None]


def as_solid(mesh):
    """A closed mesh as a solid that can be cut and joined."""
    from manifold3d import Mesh as Raw
    out = Manifold(Raw(np.asarray(mesh.points, np.float32), np.asarray(mesh.faces, np.uint32)))
    if out.is_empty():
        raise ValueError(f"not a closed shape: {out.status()}")
    return out


def box(x0, x1, y0, y1, z0, z1, edge=0.):
    """A block; edge takes its edges off."""
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    if not edge:
        return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
    lo, hi, points = vec(x0, y0, z0), vec(x1, y1, z1), []
    for corner in np.ndindex(2, 2, 2):
        at, way = np.where(corner, hi, lo), np.where(corner, -1, 1)
        for k in range(3):
            inwards = way * edge
            inwards[k] = 0
            points.append(at + inwards)
    return Manifold.hull_points(points)


def cylinder(radius, low, high, sides=32, edge=0., top=None):
    """A round bar along z."""
    top = radius if top is None else top
    if not edge:
        return Manifold.cylinder(high - low, radius, top, sides).translate((0, 0, low))
    return turned([(0, low), (radius - edge, low), (radius, low + edge), (top, high - edge), (top - edge, high), (0, high)], sides)


def turned(profile, sides=32):
    """A closed outline of (radius, z) points, turned about z."""
    return CrossSection.non_zero(np.asarray(profile, float)).revolve(sides)


def area(points):
    """Area of a closed outline, positive when it runs anticlockwise."""
    p = np.asarray(points, float)
    return float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) / 2)


def rod(a, b, radius, sides=16, end=None):
    """A bar between two points; end is its radius there, if it tapers."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return at(Manifold.cylinder(float(np.linalg.norm(b - a)), radius, radius if end is None else end, sides), a, b - a)


def ball(centre, radius, sides=16):
    return Manifold.sphere(radius, sides).translate(tuple(map(float, centre)))


def hexagon(flats, low, high):
    a = np.radians(np.arange(6) * 60 + 30)
    r = flats / 2 / math.cos(math.pi / 6)
    return plate(outline(np.c_[r * np.cos(a), r * np.sin(a)]), low, high)


def screw(radius, high=1.6):
    """A flat round head with a cross in it, standing on z = 0."""
    head = turned([(0, 0), (radius, 0), (radius * .94, high * .55), (radius * .6, high), (0, high)], 16)
    cross = [box(-radius * .5, radius * .5, -radius * .1, radius * .1, high * .45, high + 1), box(-radius * .1, radius * .1, -radius * .5, radius * .5, high * .45, high + 1)]
    return head - join(*cross)


def join(*solids):
    return Manifold.batch_boolean(list(solids), OpType.Add) if len(solids) > 1 else solids[0]


def hull(*solids):
    return Manifold.batch_hull(list(solids))


# --- Placing -----------------------------------------------------------------------------------------------------------
class Frame:
    """Where and how a shape sits: its origin, and which way its x, y and z axes point."""

    def __init__(self, origin, x=None, y=None, z=None):
        given = [None if v is None else unit(v) for v in (x, y, z)]
        self.origin = np.asarray(origin, float)
        if given[2] is None:
            given[2] = unit(np.cross(given[0], given[1]))
        if given[0] is None and given[1] is None:
            given[0] = vec(1, 0, 0) if abs(given[2][0]) < .9 else vec(0, 1, 0)
        if given[0] is not None:
            given[0] = unit(given[0] - given[2] * (given[0] @ given[2]))
            given[1] = np.cross(given[2], given[0])
        else:
            given[1] = unit(given[1] - given[2] * (given[1] @ given[2]))
            given[0] = np.cross(given[1], given[2])
        self.axes = np.stack(given, 1)                          # columns

    def __call__(self, *points):
        """Local coordinates to the car's: either an array (n, 3) or x, y, z."""
        p = np.asarray(points if len(points) == 3 else points[0], float)
        return p @ self.axes.T + self.origin

    def local(self, p):
        return (np.asarray(p, float) - self.origin) @ self.axes

    def way(self, *d):
        return self.axes @ np.asarray(d if len(d) == 3 else d[0], float)

    def put(self, shape):
        if isinstance(shape, Mesh):
            return shape.moved(self.axes, self.origin)
        return shape.transform(np.c_[self.axes, self.origin])

    def moved(self, *d):
        """The same frame, shifted along its own axes."""
        out = Frame.__new__(Frame)
        out.origin, out.axes = self(*d), self.axes
        return out


def at(shape, origin, z=(0, 0, 1), x=None, y=None):
    return Frame(origin, x=x, y=y, z=z).put(shape)


# --- Paths ---------------------------------------------------------------------------------------------------------------
def smooth(points, step=8., closed=False):
    """A smooth curve through points, evenly divided."""
    p = np.asarray(points, float)
    if closed:
        p = np.vstack([p, p[:1]])
    if len(p) == 2:
        n = max(2, int(np.linalg.norm(p[1] - p[0]) / step) + 1)
        return p[0] + np.linspace(0, 1, n)[:, None] * (p[1] - p[0])
    t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(p, axis=0), axis=1)))]
    fine = CubicSpline(t, p, bc_type="periodic" if closed else "not-a-knot" if len(p) > 3 else "natural")(np.linspace(0, t[-1], 60 * len(p)))
    return resample(fine, step)[:-1] if closed else resample(fine, step)


def resample(path, step):
    path = np.asarray(path, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    n = max(2, int(round(s[-1] / step)) + 1)
    return np.stack([np.interp(np.linspace(0, s[-1], n), s, path[:, k]) for k in range(path.shape[1])], 1)


def thinned(path, bend=9., longest=120.):
    """Leaves out points where a path runs straight."""
    p = np.asarray(path, float)
    keep, last = [0], unit(p[1] - p[0])
    for i in range(1, len(p) - 1):
        way = unit(p[i + 1] - p[i])
        if way @ last < math.cos(math.radians(bend)) or np.linalg.norm(p[i] - p[keep[-1]]) > longest:
            keep.append(i)
            last = way
    return p[keep + [len(p) - 1]]


def carried(path, hint=(0, 1, 0), closed=False, fixed=False):
    """Two directions square to a path at each of its points. fixed: the second stays as close to the hint as it can;
    otherwise the pair is carried along without twisting."""
    p = np.asarray(path, float)
    along = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else unit(np.gradient(p, axis=0))
    hints = np.broadcast_to(np.asarray(hint, float), p.shape)
    up = hints[0] - along[0] * (hints[0] @ along[0])
    if np.linalg.norm(up) < 1e-3:
        up = np.cross(along[0], (0, 0, 1.) if abs(along[0][2]) < .9 else (1., 0, 0))
    ups = []
    for i, a in enumerate(along):
        up = hints[i] - a * (hints[i] @ a) if fixed else up - a * (up @ a)
        up = unit(up)
        ups.append(up)
    ups = np.array(ups)
    return np.cross(ups, along), ups


def sweep(section, path, hint=(0, 1, 0), closed=False, fixed=True, caps=True, scale=None):
    """A closed outline of (across, up) points carried along a path."""
    path, section = np.asarray(path, float), np.asarray(section, float)
    if area(section) < 0:
        section = section[::-1]
    across, up = carried(path, hint, closed, fixed)
    scale = np.ones(len(path)) if scale is None else np.asarray(scale, float)
    rows = path[:, None] + (section[None, :, :1] * across[:, None] + section[None, :, 1:] * up[:, None]) * scale[:, None, None]
    return loft(rows, closed_path=closed, caps=caps)


def loft(rows, closed_path=False, caps=True, closed_rows=True):
    """A skin over outlines that all have the same number of points."""
    rows = np.asarray(rows, float)
    n, m = rows.shape[:2]
    i, j = np.meshgrid(np.arange(n if closed_path else n - 1), np.arange(m if closed_rows else m - 1), indexing="ij")
    a, b = (i * m + j).ravel(), (i * m + (j + 1) % m).ravel()
    c, d = (((i + 1) % n) * m + (j + 1) % m).ravel(), (((i + 1) % n) * m + j).ravel()
    faces = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    if caps and not closed_path and closed_rows:
        faces = np.vstack([faces, _cap(rows[0])[:, ::-1], _cap(rows[-1]) + (n - 1) * m])
    out = Mesh(rows.reshape(-1, 3), faces)
    volume = np.einsum("ij,ij->i", out.points[faces[:, 0]], np.cross(out.points[faces[:, 1]], out.points[faces[:, 2]])).sum()
    if closed_rows and (caps or closed_path) and volume < 0:
        out.faces = out.faces[:, ::-1]
    return out


def _cap(ring):
    """Triangles that close a flat ring, which need not be convex."""
    c = ring.mean(0)
    n = np.linalg.svd(ring - c, full_matrices=False)[2]
    flat = (ring - c) @ n[:2].T
    if area(flat) < 0:
        flat = flat * [-1, 1]
    return triangles(flat)


def triangles(polygon):
    """Ear clipping by the library, for one polygon without holes."""
    return np.asarray(triangulate([np.asarray(polygon, float)]), int)


def tube(path, radius, sides=10, bore=0., closed=False, bend=9.):
    """A hose, cable or wire. radius may change from point to point."""
    path = np.asarray(path, float)
    if np.isscalar(radius) and not closed:
        path = thinned(path, bend)
    a = np.arange(sides) * 2 * np.pi / sides
    ring = np.c_[np.cos(a), np.sin(a)]
    radius = np.broadcast_to(np.asarray(radius, float), len(path))
    out = sweep(ring, path, closed=closed, fixed=False, scale=radius)
    if bore:
        inner = sweep(ring, path, closed=closed, fixed=False, scale=np.full(len(path), bore), caps=False)
        return Mesh(np.vstack([out.points, inner.points]), np.vstack([out.faces, inner.faces[:, ::-1] + len(out.points)]))
    return out


# --- Distance fields -------------------------------------------------------------------------------------------------------
def soft_min(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def soft_max(a, b, k):
    return -soft_min(-a, -b, k)


def ease(t):
    """From 0 to 1, starting and ending gently."""
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def curve(nodes):
    """A smooth function through (t, value) nodes, constant beyond its ends."""
    nodes = np.array(sorted(nodes), float)
    if len(nodes) < 3:
        return lambda t: np.interp(t, nodes[:, 0], nodes[:, 1])
    from scipy.interpolate import PchipInterpolator
    f = PchipInterpolator(nodes[:, 0], nodes[:, 1])
    return lambda t: f(np.clip(t, nodes[0, 0], nodes[-1, 0]))


def flat_distance(points):
    """Distance to a closed outline in the plane, negative inside, for points (n, 2)."""
    v = np.asarray(points, float)
    w = np.roll(v, 1, 0)

    def f(q):
        best, inside = np.full(len(q), 1e18), np.zeros(len(q), bool)
        for a, b in zip(v, w):
            e, d = b - a, q - a
            t = np.clip(d @ e / (e @ e + 1e-12), 0, 1)
            best = np.minimum(best, ((d - t[:, None] * e) ** 2).sum(1))
            crosses = (a[1] > q[:, 1]) != (b[1] > q[:, 1])
            inside ^= crosses & (d[:, 0] < e[0] * d[:, 1] / (e[1] if abs(e[1]) > 1e-12 else 1e-12))
        return np.where(inside, -1, 1) * np.sqrt(best)
    return f


def block_distance(p, half, edge):
    """Distance to a block around the origin with rounded edges."""
    q = np.abs(p) - np.asarray(half, float) + edge
    return np.minimum(q.max(1), 0) + np.linalg.norm(np.maximum(q, 0), axis=1) - edge


def skin(field, low, high, step, count, solid=False):
    """Meshes a distance field inside a box and thins it out to about `count` triangles, with the field's own normals.
    solid: returns it as a body that can be cut and joined.

    The field is worked out in coarse blocks first and then only in those that the surface can pass through.
    """
    low, high = np.asarray(low, float), np.asarray(high, float)
    size = 8
    blocks = np.ceil((high - low) / step / size).astype(int)
    total = blocks * size
    axis = [low[i] + step * np.arange(total[i]) for i in range(3)]
    b = np.stack(np.meshgrid(*(np.arange(n) for n in blocks), indexing="ij"), -1).reshape(-1, 3)
    middle = field(low + (b + .5) * size * step)
    near = np.abs(middle) < size * step * 1.7
    values = np.repeat(np.repeat(np.repeat(middle.reshape(blocks), size, 0), size, 1), size, 2).astype(np.float32)
    cell = np.stack(np.meshgrid(*([np.arange(size)] * 3), indexing="ij"), -1).reshape(-1, 3)
    for part in np.array_split(b[near], max(1, near.sum() // 400)):
        i = (part[:, None] * size + cell).reshape(-1, 3)
        values[i[:, 0], i[:, 1], i[:, 2]] = field(np.stack([axis[k][i[:, k]] for k in range(3)], 1))
    image = vtk.vtkImageData()
    image.SetDimensions(*map(int, values.shape))
    image.SetSpacing(step, step, step)
    image.SetOrigin(*low)
    image.GetPointData().SetScalars(numpy_to_vtk(values.ravel(order="F"), deep=True))
    edges = vtk.vtkFlyingEdges3D()
    edges.SetInputData(image)
    edges.SetValue(0, 0.)
    edges.ComputeNormalsOff()
    edges.Update()
    found = edges.GetOutput()
    points = vtk_to_numpy(found.GetPoints().GetData()).astype(np.float32)
    faces = vtk_to_numpy(found.GetPolys().GetConnectivityArray()).reshape(-1, 3).astype(np.int32)
    for push in (4, 5, 6, 7, 8, 9):                              # the harder it pushes, the closer it comes to the count
        if len(faces) > count * 1.08:
            points, faces = fast_simplification.simplify(points, faces, 1 - count / len(faces), agg=push)
            faces = faces.astype(np.int32)
    points = points.astype(float)
    e = step * .35
    slope = lambda q: np.stack([field(q + np.eye(3)[k] * e) - field(q - np.eye(3)[k] * e) for k in range(3)], 1) / (2 * e)
    for _ in range(2):                                          # back onto the surface, from which thinning has moved them
        g = slope(points)
        points = points - np.clip(field(points) / np.maximum((g * g).sum(1), .2), -step, step)[:, None] * g
    out = Mesh(points, faces)
    cross = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    normal = unit(slope(points))
    if (cross * normal[faces[:, 0]]).sum() < 0:
        out.faces = out.faces[:, ::-1]
        cross = -cross
    if solid:
        return as_solid(out)
    keep = np.linalg.norm(cross, axis=1) > 1e-4
    return Mesh(points, out.faces[keep], normal)
