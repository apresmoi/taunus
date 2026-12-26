"""Tools to make the shapes: turned parts and bolts in CadQuery, castings and pressings as distance fields, bars as sweeps.

Everything works in millimetres, in the car's axes (x to the driver's side, y up, z forward), and ends up as a Mesh.
A distance field is a function that takes points (n, 3) and returns how far each lies outside the surface, negative inside.
Two fields joined with a radius k melt into each other as castings do.
"""
import math

import cadquery as cq
import fast_simplification
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy

vec = lambda *v: np.array(v, float)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def frame(axis, hint=(0, 1, 0)):
    """Two directions square to an axis, the first as close to the hint as it can be."""
    a = unit(axis)
    u = np.asarray(hint, float) - a * np.dot(hint, a)
    if np.linalg.norm(u) < 1e-6:
        u = np.cross(a, (0, 0, 1.) if abs(a[2]) < .9 else (1., 0, 0))
    u = unit(u)
    return u, np.cross(a, u)


class Mesh:
    def __init__(self, points, faces):
        self.points, self.faces = np.asarray(points, float).reshape(-1, 3), np.asarray(faces, int).reshape(-1, 3)

    def __add__(self, other):
        return Mesh(np.vstack([self.points, other.points]), np.vstack([self.faces, other.faces + len(self.points)]))

    def moved(self, matrix):
        points = self.points @ matrix[:3, :3].T + matrix[:3, 3]
        return Mesh(points, self.faces if np.linalg.det(matrix[:3, :3]) > 0 else self.faces[:, ::-1])

    def welded(self, tolerance=1e-3):
        """Joins points that coincide and drops triangles that collapse."""
        _, first, index = np.unique(np.round(self.points / tolerance).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        faces = index.reshape(-1)[self.faces]
        keep = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
        return Mesh(self.points[first], faces[keep])

    def shaded(self, crease=38):
        """Points, normals and triangles for drawing: smooth over soft edges, split at hard ones."""
        m = self.welded()
        p, f = m.points, m.faces
        cross = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        size = np.linalg.norm(cross, axis=1)
        f, cross, size = f[size > 1e-9], cross[size > 1e-9], size[size > 1e-9]
        n = cross / size[:, None]
        corner = f.reshape(-1)
        order = np.argsort(corner, kind="stable")
        start = np.searchsorted(corner[order], np.arange(len(p) + 1))
        limit, out = math.cos(math.radians(crease)), np.zeros((len(corner), 3))
        for v in range(len(p)):
            at = order[start[v]:start[v + 1]]
            if len(at):
                t = at // 3
                near = n[t] @ n[t].T > limit
                out[at] = near @ (n[t] * size[t, None])
        out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-12
        key = np.hstack([corner[:, None], np.round(out * 500).astype(np.int64)])
        _, first, index = np.unique(key, axis=0, return_index=True, return_inverse=True)
        return p[corner[first]], out[first], index.reshape(-1, 3)


def mirrored(mesh):
    """The same part for the other side of the car."""
    return Mesh(mesh.points * (-1, 1, 1), mesh.faces[:, ::-1])


# --- CadQuery -------------------------------------------------------------------------------------------------------
def cad(*solids, tolerance=.3, angle=.6):
    """Meshes one or more CadQuery solids."""
    out = Mesh(np.zeros((0, 3)), np.zeros((0, 3), int))
    for s in solids:
        for shape in (s.vals() if isinstance(s, cq.Workplane) else [s]):
            points, faces = shape.tessellate(tolerance, angle)
            out = out + Mesh([p.toTuple() for p in points], faces).welded()
    return out


def plane(origin, normal, x=None):
    u, _ = frame(normal, x if x is not None else (0, 1, 0))
    return cq.Plane(origin=tuple(map(float, origin)), xDir=tuple(map(float, u)), normal=tuple(map(float, unit(normal))))


def lathe(origin, axis, profile):
    """Turns a closed outline of (distance along the axis, radius) around it."""
    u, _ = frame(axis)
    normal = np.cross(u, unit(axis))
    work = cq.Workplane(cq.Plane(origin=tuple(map(float, origin)), xDir=tuple(map(float, u)), normal=tuple(map(float, normal))))
    return work.polyline([(float(r), float(h)) for h, r in profile]).close().revolve(360, (0, 0, 0), (0, 1, 0))


def rod(a, b, radius, chamfer=0.):
    a, b = np.asarray(a, float), np.asarray(b, float)
    length = np.linalg.norm(b - a)
    c = min(chamfer, radius * .6, length / 3)
    if c <= 0:
        return cq.Workplane(obj=cq.Solid.makeCylinder(float(radius), float(length), cq.Vector(*a), cq.Vector(*(b - a))))
    return lathe(a, b - a, [(0, 0), (0, radius - c), (c, radius), (length - c, radius), (length, radius - c), (length, 0)])


def ring(a, b, outer, inner, chamfer=0.):
    a, b = np.asarray(a, float), np.asarray(b, float)
    length = np.linalg.norm(b - a)
    c = min(chamfer, (outer - inner) * .45, length / 3)
    if c <= 0:
        return lathe(a, b - a, [(0, inner), (0, outer), (length, outer), (length, inner)])
    return lathe(a, b - a, [(0, inner), (0, outer - c), (c, outer), (length - c, outer), (length, outer - c), (length, inner)])


def hexagon(origin, axis, flats, height, hole=0., turn=0.):
    """A nut or a bolt head: across flats, with its edges taken off on the far side."""
    u, v = frame(axis)
    u = u * math.cos(turn) + v * math.sin(turn)
    body = cq.Workplane(plane(origin, axis, u)).polygon(6, flats / math.cos(math.pi / 6)).extrude(float(height))
    body = body.faces(cq.selectors.DirectionMinMaxSelector(cq.Vector(*unit(axis)))).edges().chamfer(min(1.2, height * .2))
    return body.cut(rod(np.asarray(origin) - unit(axis), np.asarray(origin) + unit(axis) * (height + 1), hole)) if hole else body


def bolt(seat, axis, flats, head, length, radius, washer=0.):
    """A bolt whose head sits on seat; its shank runs along the axis."""
    seat, a = np.asarray(seat, float), unit(axis)
    out = hexagon(seat - a * washer, -a, flats, head).union(rod(seat - a * (washer + .1), seat + a * length, radius, .8))
    return out.union(ring(seat - a * washer, seat, flats * .75, radius - .1)) if washer else out


# --- Sweeps ----------------------------------------------------------------------------------------------------------
def smooth(points, step=6.):
    """A smooth curve through the points (centripetal Catmull-Rom), as closely spaced points."""
    p = np.asarray(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = [p[1]]
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t = np.cumsum([0] + [max(np.linalg.norm(y - x), 1e-6) ** .5 for x, y in ((a, b), (b, c), (c, d))])
        for s in np.linspace(t[1], t[2], max(2, int(np.linalg.norm(c - b) / step) + 1))[1:]:
            mix = lambda x, y, i, j: ((t[j] - s) * x + (s - t[i]) * y) / (t[j] - t[i])
            ab, bc, cd = mix(a, b, 0, 1), mix(b, c, 1, 2), mix(c, d, 2, 3)
            out.append(mix(mix(ab, bc, 0, 2), mix(bc, cd, 1, 3), 1, 2))
    return np.array(out)


def bent(points, radius, step=5.):
    """Straight lines through the points with the corners rounded to a radius, as a pipe bender leaves them."""
    p, out = np.asarray(points, float), [np.asarray(points[0], float)]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = unit(a - b), unit(c - b)
        half = math.acos(np.clip(u @ v, -1, 1)) / 2
        if half > math.radians(89):
            out.append(b)
            continue
        cut = min(radius / math.tan(half), np.linalg.norm(a - b) * .49, np.linalg.norm(c - b) * .49)
        r = cut * math.tan(half)
        middle = b + unit(u + v) * (r / math.sin(half))
        e, f = b + u * cut - middle, b + v * cut - middle
        angle = math.acos(np.clip(unit(e) @ unit(f), -1, 1))
        for t in np.linspace(0, 1, max(3, int(angle * r / step) + 2)):
            out.append(middle + (math.sin((1 - t) * angle) * e + math.sin(t * angle) * f) / math.sin(angle))
    return np.array(out + [p[-1]])


def sweep(path, radius, sides=12, ends=True):
    """A round bar along a path. The radius may change from point to point."""
    p = np.asarray(path, float)
    keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]
    r = np.broadcast_to(np.asarray(radius, float), len(p))[keep]
    p = p[keep]
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    u, _ = frame(t[0])
    angle, rows = np.linspace(0, 2 * np.pi, sides, endpoint=False), []
    for i in range(len(p)):
        u = unit(u - t[i] * (u @ t[i]))
        rows.append(p[i] + r[i] * (np.cos(angle)[:, None] * u + np.sin(angle)[:, None] * np.cross(t[i], u)))
    points = np.vstack(rows)
    i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(sides), indexing="ij")
    a, b = (i * sides + j).ravel(), (i * sides + (j + 1) % sides).ravel()
    faces = np.vstack([np.stack([a, b, b + sides], 1), np.stack([a, b + sides, a + sides], 1)])
    if ends:
        points = np.vstack([points, p[0], p[-1]])
        n, last = len(points), (len(p) - 1) * sides
        k = np.arange(sides)
        faces = np.vstack([faces, np.stack([(k + 1) % sides, k, np.full(sides, n - 2)], 1), np.stack([last + k, last + (k + 1) % sides, np.full(sides, n - 1)], 1)])
    return Mesh(points, faces)


def coil(bottom, top, radius, wire, turns, dead=.9, sides=10, steps=26, start=0.):
    """A coil spring between two seats, its last turns closed up as on the real thing."""
    bottom, top = np.asarray(bottom, float), np.asarray(top, float)
    axis = top - bottom
    height = np.linalg.norm(axis) - wire
    u, v = frame(axis, (0, 0, 1))
    n = int(turns * steps)
    a = np.linspace(0, turns, n + 1)
    # rise per turn: the thickness of the wire in the dead turns, the rest shared by the free ones
    rate = np.where((a < dead) | (a > turns - dead), wire * 1.03, 0)
    free = rate == 0
    rate[free] = (height - np.trapezoid(rate, a)) / np.trapezoid(free.astype(float), a)
    rate = np.convolve(np.pad(rate, 6, mode="edge"), np.ones(13) / 13, "valid")
    h = np.r_[0, np.cumsum((rate[1:] + rate[:-1]) / 2 * np.diff(a))]
    h = h / h[-1] * height + wire / 2
    turn = 2 * np.pi * a + start
    return sweep(bottom + h[:, None] * unit(axis) + radius * (np.cos(turn)[:, None] * u + np.sin(turn)[:, None] * v), wire / 2, sides)


# --- Distance fields --------------------------------------------------------------------------------------------------
def ball(c, r):
    return lambda p: np.linalg.norm(p - c, axis=1) - r


def bar(a, b, ra, rb=None):
    """A round-ended bar, thicker at one end if asked."""
    a, b, rb = np.asarray(a, float), np.asarray(b, float), ra if rb is None else rb
    d = b - a

    def f(p):
        t = np.clip((p - a) @ d / (d @ d), 0, 1)
        return np.linalg.norm(p - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)
    return f


def limb(points, radii, k=8.):
    """Bars end to end, melted together: an arm of a casting."""
    return join(*(bar(a, b, r, s) for a, b, r, s in zip(points, points[1:], radii, radii[1:])), k=k)


def oval(points, wide, thick, across, k=6.):
    """A limb whose section is an ellipse, wide in the direction across."""
    across = unit(across)
    ratio = np.asarray(thick, float) / np.asarray(wide, float)

    def f(p):
        out = None
        for a, b, w, v, qa, qb in zip(points, points[1:], wide, wide[1:], ratio, ratio[1:]):
            a, b = np.asarray(a, float), np.asarray(b, float)
            d = b - a
            t = np.clip((p - a) @ d / (d @ d), 0, 1)
            e = p - a - t[:, None] * d
            s = e @ across
            q = qa + (qb - qa) * t
            rest = np.linalg.norm(e - s[:, None] * across, axis=1)
            r = w + (v - w) * t
            m = np.sqrt((s * q) ** 2 + rest ** 2 + 1e-9)                          # radius in the squeezed space
            grad = np.sqrt((s * q * q) ** 2 + rest ** 2 + 1e-9) / m
            here = (m - r * q) / np.maximum(grad, .35)
            out = here if out is None else soft_min(out, here, k)
        return out
    return f


def drum(a, b, r, edge=0.):
    """A cylinder with rounded edges."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n, half = unit(b - a), np.linalg.norm(b - a) / 2

    def f(p):
        q = p - (a + b) / 2
        h = q @ n
        return rounded(np.sqrt(np.maximum((q * q).sum(1) - h * h, 0)) - r, np.abs(h) - half, edge)
    return f


def rounded(d, e, edge=0.):
    """The corner between two faces, seen in section."""
    d, e = d + edge, e + edge
    return np.minimum(np.maximum(d, e), 0) + np.hypot(np.maximum(d, 0), np.maximum(e, 0)) - edge


def block(centre, half, axes=np.eye(3), edge=0.):
    axes, half = np.asarray(axes, float), np.asarray(half, float)

    def f(p):
        q = np.abs((p - centre) @ axes.T) - half + edge
        return np.minimum(q.max(1), 0) + np.linalg.norm(np.maximum(q, 0), axis=1) - edge
    return f


def outline(points):
    """Distance to a closed polygon in the plane, for points (n, 2)."""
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


def round_corners(points, radius, step=3):
    """The polygon with its corners rounded."""
    p, out = np.asarray(points, float), []
    for a, b, c in zip(np.roll(p, 1, 0), p, np.roll(p, -1, 0)):
        u, v = unit(a - b), unit(c - b)
        half = math.acos(np.clip(u @ v, -1, 1)) / 2
        cut = min(radius / max(math.tan(half), 1e-3), np.linalg.norm(a - b) * .49, np.linalg.norm(c - b) * .49)
        for t in np.linspace(0, 1, step + 2):
            out.append((1 - t) ** 2 * (b + u * cut) + 2 * t * (1 - t) * b + t * t * (b + v * cut))
    return np.array(out)


def sheet(origin, u, v, points, low, high, edge=0.):
    """A plate cut to an outline in the plane of u and v, from low to high along its normal."""
    u, v, inside = unit(u), unit(v), outline(points)
    n, origin = np.cross(u, v), np.asarray(origin, float)

    def f(p):
        q = p - origin
        h = q @ n
        return rounded(inside(np.stack([q @ u, q @ v], 1)), np.abs(h - (low + high) / 2) - (high - low) / 2, edge)
    return f


def turned(origin, axis, points):
    """An outline of (distance along the axis, radius) turned around it."""
    origin, axis, inside = np.asarray(origin, float), unit(axis), outline(points)

    def f(p):
        q = p - origin
        h = q @ axis
        return inside(np.stack([h, np.sqrt(np.maximum((q * q).sum(1) - h * h, 0))], 1))
    return f


def soft_min(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def join(*fields, k=0.):
    def f(p):
        out = fields[0](p)
        for g in fields[1:]:
            out = soft_min(out, g(p), k)
        return out
    return f


def cut(body, *tools, k=0.):
    def f(p):
        out = body(p)
        for g in tools:
            out = -soft_min(-out, g(p), k)
        return out
    return f


def common(*fields, k=0.):
    def f(p):
        out = fields[0](p)
        for g in fields[1:]:
            out = -soft_min(-out, -g(p), k)
        return out
    return f


def both_sides(field):
    """The field of a part that is the same left and right."""
    return lambda p: field(np.column_stack([np.abs(p[:, 0]), p[:, 1:]]))


def surface(field, low, high, step, triangles, mirror=False, polish=12):
    """Meshes a distance field inside a box and thins the mesh out to about the number of triangles asked for.

    The field is worked out on a coarse grid of blocks first, then point by point only in the blocks the surface can pass through.
    """
    low, high = np.asarray(low, float), np.asarray(high, float)
    if mirror:                                       # the box is given for the driver's side, from x = 0
        low[0] = 0.
    size = 8
    blocks = np.ceil((high - low) / step / size).astype(int)
    count = blocks * size
    axis = [low[i] + step * np.arange(count[i]) for i in range(3)]
    b = np.stack(np.meshgrid(*(np.arange(n) for n in blocks), indexing="ij"), -1).reshape(-1, 3)
    middle = field(low + (b + .5) * size * step)
    near = np.abs(middle) < size * step * 1.45
    values = np.repeat(np.repeat(np.repeat(middle.reshape(blocks), size, 0), size, 1), size, 2).astype(np.float32)
    cell = np.stack(np.meshgrid(*([np.arange(size)] * 3), indexing="ij"), -1).reshape(-1, 3)
    for part in np.array_split(b[near], max(1, near.sum() // 500)):
        at = (part[:, None] * size + cell).reshape(-1, 3)
        values[at[:, 0], at[:, 1], at[:, 2]] = field(np.stack([axis[i][at[:, i]] for i in range(3)], 1))
    walls = [(slice(None),) * i + (k,) for i in range(3) for k in ((0, -1) if not (mirror and i == 0) else (-1,))]
    if min(values[w].min() for w in walls) < 0:
        raise ValueError(f"{field.__qualname__}: the part reaches the edge of its box and would be cut off there")
    for w in walls:                                  # so that the skin is closed there in any case
        values[w] = np.maximum(values[w], step * .3)
    if mirror:
        values = np.concatenate([values[:0:-1], values], 0)
        low[0] = -step * (count[0] - 1)
    image = vtk.vtkImageData()
    image.SetDimensions(*map(int, values.shape))
    image.SetSpacing(step, step, step)
    image.SetOrigin(*low)
    image.GetPointData().SetScalars(numpy_to_vtk(values.ravel(order="F"), deep=True))
    edges = vtk.vtkFlyingEdges3D()
    edges.SetInputData(image)
    edges.SetValue(0, 0.)
    edges.ComputeNormalsOff()
    edges.ComputeGradientsOff()
    last = edges
    if polish:                                       # takes the steps of the grid off slanting edges without shrinking the part
        last = vtk.vtkWindowedSincPolyDataFilter()
        last.SetInputConnection(edges.GetOutputPort())
        last.SetNumberOfIterations(polish)
        last.SetPassBand(.12)
        last.BoundarySmoothingOff()
        last.FeatureEdgeSmoothingOff()
        last.NonManifoldSmoothingOn()
        last.NormalizeCoordinatesOn()
    last.Update()
    data = last.GetOutput()
    mesh = Mesh(vtk_to_numpy(data.GetPoints().GetData()).astype(np.float64), vtk_to_numpy(data.GetPolys().GetConnectivityArray()).reshape(-1, 3))
    mesh = biggest(mesh, step ** 3 * 60)
    a, b, c = (mesh.points[mesh.faces[:, i]] for i in range(3))
    if np.einsum("ij,ij->", a, np.cross(b, c)) < 0:
        mesh.faces = mesh.faces[:, ::-1]
    return thinned(mesh, triangles)


def thinned(mesh, triangles):
    """The same skin with about the given number of triangles. It has to stay closed, or check.py could not tell what lies inside."""
    if len(mesh.faces) <= triangles:
        return mesh
    p, f = mesh.points.astype(np.float32), mesh.faces.astype(np.int32)
    for strength, more in ((5, 1), (6, 1), (7, 1), (8, 1), (7, 1.15), (7, 1.4), (6, 2)):                      # the gentlest that gets there
        made = Mesh(*fast_simplification.simplify(p, f, target_count=int(triangles * more), agg=strength)).welded()
        if len(made.faces) <= triangles * more * 1.05 and closed(made):
            return made
    raise ValueError("thinning tore the skin open")


def closed(mesh):
    import manifold3d as mf
    try:
        return mf.Manifold(mf.Mesh(vert_properties=mesh.points.astype(np.float32), tri_verts=mesh.faces.astype(np.uint32))).num_tri() > 0
    except mf.ManifoldError:
        return False


def biggest(mesh, volume):
    """Drops loose crumbs smaller than a volume."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    f = mesh.faces
    n, label = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), shape=(len(mesh.points),) * 2), directed=False)
    a, b, c = (mesh.points[f[:, i]] for i in range(3))
    size = np.abs(np.bincount(label[f[:, 0]], np.einsum("ij,ij->i", a, np.cross(b, c)) / 6, n))
    keep = size[label[f[:, 0]]] > volume
    used = np.unique(f[keep])
    index = np.full(len(mesh.points), -1)
    index[used] = np.arange(len(used))
    return Mesh(mesh.points[used], index[f[keep]])
