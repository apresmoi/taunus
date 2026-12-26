"""Pressed sheet metal as closed solids: panels with beads, channels along a path, tubes, and cutting them with each other.

Everything is in millimetres. A shape is a manifold3d.Manifold, so holes and joints come out clean. finish() turns it into
vertices with normals for the .glb file.
"""
import numpy as np
from manifold3d import CrossSection, Manifold, Mesh, OpType
from scipy.interpolate import PchipInterpolator

UPRIGHT = np.array([[1., 0, 0], [0, 0, 1], [0, -1, 0]])       # outline in x and -z, thick along y
FINE = .22                                   # mm that a surface may move when needless triangles are taken out


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def solid(points, triangles):
    out = Manifold(Mesh(np.asarray(points, np.float32), np.asarray(triangles, np.uint32)))
    if out.status().name != "NoError":
        raise ValueError(f"not a closed shape: {out.status()}")
    return out if out.volume() > 0 else mirrored(solid(np.asarray(points) * [-1, 1, 1], triangles))


def join(*shapes):
    return Manifold.batch_boolean([s for s in shapes if s is not None], OpType.Add)


def cut(shape, *tools):
    return Manifold.batch_boolean([shape, *[t for t in tools if t is not None]], OpType.Subtract)


def lighter(shape, by=FINE):
    return shape.simplify(by)


def mirrored(shape):
    """The same part for the passenger's side."""
    return shape.mirror((1, 0, 0))


# --- curves and steps -------------------------------------------------------------------------------------------------
def line(nodes):
    """A smooth curve through (t, value) nodes that never swings past them. Values may be vectors. Constant beyond its ends."""
    nodes = sorted(nodes, key=lambda n: n[0])
    t = np.array([n[0] for n in nodes], float)
    v = np.array([n[1] if len(n) == 2 else n[1:] for n in nodes], float)
    curve = PchipInterpolator(t, v, axis=0)
    return lambda s: curve(np.clip(s, t[0], t[-1]))


def step(d, wide=8.0):
    """From 0 to 1 while d runs from 0 to `wide`, without a kink."""
    s = np.clip(np.asarray(d, float) / wide, 0, 1)
    return s * s * (3 - 2 * s)


def in_rect(x, z, x0, x1, z0, z1, r=12.0):
    """Distance to the edge of a rectangle with round corners, positive inside."""
    qx, qz = np.abs(x - (x0 + x1) / 2) - (abs(x1 - x0) / 2 - r), np.abs(z - (z0 + z1) / 2) - (abs(z1 - z0) / 2 - r)
    return r - np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) - np.minimum(np.maximum(qx, qz), 0)


def in_capsule(x, z, a, b, r):
    """Distance to the edge of a slot from a to b with half width r (one number, or one at each end), positive inside."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    r0, r1 = (r, r) if np.isscalar(r) else r
    way = b - a
    t = np.clip(((x - a[0]) * way[0] + (z - a[1]) * way[1]) / (way @ way), 0, 1)
    return r0 + (r1 - r0) * t - np.hypot(x - a[0] - way[0] * t, z - a[1] - way[1] * t)


def in_circle(x, z, at, r):
    return r - np.hypot(x - at[0], z - at[1])


def spread(*parts):
    """Grid lines: (from, to, distance) runs, joined and without doubles."""
    out = np.concatenate([np.linspace(a, b, max(2, int(np.ceil(abs(b - a) / d)) + 1)) for a, b, d in parts])
    out = np.unique(np.round(out, 3))
    return out[np.concatenate([[True], np.diff(out) > .4])]


def rounded(points, r, steps=3, closed=False):
    """A polyline with round corners. r may be a number or one per corner."""
    p = np.asarray(points, float)
    n = len(p)
    rs = np.full(n, r, float) if np.isscalar(r) else np.asarray(r, float)
    out = []
    for i in range(n):
        if (not closed and i in (0, n - 1)) or rs[i] <= 0:
            out.append(p[i])
            continue
        a, b = p[i - 1] - p[i], p[(i + 1) % n] - p[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        ua, ub = a / la, b / lb
        half = np.arccos(np.clip(ua @ ub, -1, 1)) / 2
        back = min(rs[i] / np.tan(half), .48 * la, .48 * lb) if half < np.pi / 2 - .01 else min(rs[i] * .02, .4 * la, .4 * lb)
        s, e = p[i] + ua * back, p[i] + ub * back
        for t in np.linspace(0, 1, steps + 1):
            out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * p[i] + t ** 2 * e)
    return np.array(out)


# --- solids ------------------------------------------------------------------------------------------------------------
def _facing(P):
    """Normals of a grid of points (rows, columns, 3)."""
    a = np.gradient(P, axis=0)
    b = np.gradient(P, axis=1)
    return unit(np.cross(a, b))


def skin(P, thick=1.0, both=False):
    """A sheet through a grid of points, `thick` mm thick towards its normal (rows x columns), or half to either side."""
    P = np.asarray(P, float)
    n = _facing(P)
    low, high = (P - n * thick / 2, P + n * thick / 2) if both else (P, P + n * thick)
    m, k = P.shape[:2]
    at = np.arange(m * k).reshape(m, k)
    a, b, c, d = at[:-1, :-1].ravel(), at[1:, :-1].ravel(), at[1:, 1:].ravel(), at[:-1, 1:].ravel()
    top = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]) + m * k
    under = np.vstack([np.stack([a, c, b], 1), np.stack([a, d, c], 1)])
    ring = np.concatenate([at[0, :-1], at[:-1, -1], at[-1, :0:-1], at[:0:-1, 0]])
    after = np.roll(ring, -1)
    side = np.vstack([np.stack([ring, ring + m * k, after], 1), np.stack([after, ring + m * k, after + m * k], 1)])
    return solid(np.vstack([low.reshape(-1, 3), high.reshape(-1, 3)]), np.vstack([top, under, side]))


def field(x, z, height, thick=1.0, warp=None, by=FINE):
    """A panel that lies in the car: y = height(x, z) on the grid lines x and z, `thick` mm upwards."""
    X, Z = np.meshgrid(x, z, indexing="ij")
    if warp:
        X, Z = warp(X, Z)
    return lighter(skin(np.stack([X, height(X, Z), Z], -1)[:, ::-1], thick), by)


def loft(rings):
    """A closed solid through rings with equal numbers of points."""
    P = np.asarray(rings, float)
    m, k = P.shape[:2]
    at = np.arange(m * k).reshape(m, k)
    a, b = at[:-1].ravel(), at[1:].ravel()
    c, d = np.roll(at, -1, 1)[1:].ravel(), np.roll(at, -1, 1)[:-1].ravel()
    points = np.vstack([P.reshape(-1, 3), P[0].mean(0), P[-1].mean(0)])
    first, last = np.full(k, m * k), np.full(k, m * k + 1)
    faces = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1), np.stack([first, at[0], np.roll(at[0], -1)], 1), np.stack([last, np.roll(at[-1], -1), at[-1]], 1)])
    return solid(points, faces)


def frame(way, up=(0, 1, 0)):
    """Axes with z along `way`, as columns."""
    z = unit(way)
    x = np.cross(up, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross((0, 0, 1), z)
    x = unit(x)
    return np.stack([x, np.cross(z, x), z], 1)


def placed(shape, at, axes):
    return shape.transform(np.column_stack([np.asarray(axes, float), np.asarray(at, float)]))


def slab(outline, thick, at=(0, 0, 0), axes=np.eye(3), holes=(), middle=False):
    """A flat plate: outline (a, b) in the first two axes, thick along the third. holes are outlines as well."""
    flat = _flat(outline)
    for hole in holes:
        flat = flat - _flat(hole)
    out = Manifold.extrude(flat, thick)
    return placed(out.translate((0, 0, -thick / 2)) if middle else out, at, axes)


def slot(a, b, r, count=8):
    """Outline of a slot between two points."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    turn = np.arctan2(*(b - a)[::-1])
    t = np.linspace(-np.pi / 2, np.pi / 2, count)
    ends = [c + r * np.stack([np.cos(t + turn + s), np.sin(t + turn + s)], 1) for c, s in ((b, 0), (a, np.pi))]
    return np.vstack(ends)


def rect(x0, x1, y0, y1, r=0.0, steps=3):
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return rounded(corners, r, steps, True) if r else np.array(corners, float)


def rod(a, b, r, count=24):
    """A round bar from a to b, or a drill for cutting."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    r0, r1 = (r, r) if np.isscalar(r) else r
    return placed(Manifold.cylinder(float(np.linalg.norm(b - a)), r0, r1, count), a, frame(b - a))


def box(x, y, z, r=0.0):
    """An upright block from three (from, to) pairs; r rounds its upright edges."""
    return slab(rect(x[0], x[1], -z[1], -z[0], r), y[1] - y[0], (0, y[0], 0), UPRIGHT)


def turned(profile, at, way, count=40):
    """A lathe part: (radius, along) points of a closed half section, turned about an axis."""
    p = np.asarray(profile, float)
    return placed(Manifold.revolve(_flat(p), count), at, frame(way))


def _flat(outline):
    p = np.asarray(outline, float)
    x, y = p[:, 0], p[:, 1]
    return CrossSection([p if x @ np.roll(y, -1) > y @ np.roll(x, -1) else p[::-1]])


def bolt(at, way, size=8.0, across=13.0, head=5.5, shank=0.0, washer=0.0):
    """A hexagon head standing on a face at `at`, pointing along `way`; its shank goes the other way."""
    parts = [placed(Manifold.cylinder(head, across / 2 / np.cos(np.pi / 6), across / 2 / np.cos(np.pi / 6), 6), at, frame(way))]
    if washer:
        parts.append(rod(at, np.asarray(at, float) + unit(way) * 1.6, washer / 2))
    if shank:
        parts.append(rod(np.asarray(at, float) - unit(way) * shank, np.asarray(at, float) + unit(way), size / 2, 14))
    return join(*parts)


# --- to the .glb file ---------------------------------------------------------------------------------------------------
def finish(shape, crease=32.0):
    """Vertices, normals and triangles: edges sharper than `crease` degrees stay sharp."""
    mesh = shape.to_mesh()
    v, f = np.asarray(mesh.vert_properties, float)[:, :3], np.asarray(mesh.tri_verts, np.int64)
    key = np.round(v * 500).astype(np.int64)
    _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    v, f = v[first], back.ravel()[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    size = np.linalg.norm(n, axis=1)
    f, n, size = f[size > 1e-9], n[size > 1e-9], size[size > 1e-9]
    n /= size[:, None]
    # every corner takes the mean of the faces around its vertex that lie within the crease angle
    corner = f.ravel()
    face = np.repeat(np.arange(len(f)), 3)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    angle = np.stack([np.arccos(np.clip((unit(q - p) * unit(r - p)).sum(1), -1, 1)) for p, q, r in ((a, b, c), (b, c, a), (c, a, b))], 1).ravel()
    order = np.argsort(corner, kind="stable")
    starts = np.searchsorted(corner[order], np.arange(len(v) + 1))
    limit, normals = np.cos(np.radians(crease)), np.empty((len(corner), 3))
    for i in range(len(v)):
        k = order[starts[i]:starts[i + 1]]
        m = n[face[k]]
        near = (m @ m.T) > limit
        normals[k] = (near * angle[k]) @ m
    normals = unit(normals)
    key = np.column_stack([corner, np.round(normals * 200).astype(np.int64)])
    _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return v[corner[first]], normals[first], back.reshape(-1, 3)
