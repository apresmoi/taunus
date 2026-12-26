"""Building blocks: pipes and hoses along a path, turned parts, lofts, bolts and clamps, and CadQuery solids as meshes.

Millimetres, in the car's axes. Every function returns a closed trimesh mesh, or several closed ones laid together.
"""
import cadquery as cq
import numpy as np
import trimesh
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def mesh(vertices, faces):
    return trimesh.Trimesh(np.asarray(vertices, float), np.asarray(faces, int), process=False)


def join(*meshes):
    meshes = [m for m in meshes if m is not None]
    starts = np.cumsum([0] + [len(m.vertices) for m in meshes[:-1]])
    return mesh(np.vstack([m.vertices for m in meshes]), np.vstack([m.faces + s for m, s in zip(meshes, starts)]))


def outwards(m):
    """Turns a closed mesh's faces so that they look outwards."""
    if m.volume < 0:
        m.faces = m.faces[:, ::-1]
    return m


def frame(way, near=(0, 1, 0)):
    """Axes as columns: z along `way`, y as close to `near` as it can be."""
    z = unit(way)
    y = np.asarray(near, float) - z * np.dot(near, z)
    if np.linalg.norm(y) < 1e-3:
        y = np.array([1.0, 0, 0]) - z * z[0]
    y = unit(y)
    return np.stack([np.cross(y, z), y, z], 1)


def put(m, at, way=(0, 0, 1), near=(0, 1, 0)):
    """Moves a mesh made around the origin, with its axis along z, to its place."""
    return mesh(np.asarray(m.vertices) @ frame(way, near).T + np.asarray(at, float), m.faces)


# --- Paths ----------------------------------------------------------------------------------------------------------------
def bends(corners, radii, turn=9.0):
    """Straight lines between the corners, rounded to the radii, as a pipe bender leaves them."""
    p = np.asarray(corners, float)
    radii = radii if hasattr(radii, "__len__") else [radii] * (len(p) - 2)
    out = [p[0]]
    for a, b, c, radius in zip(p[:-2], p[1:-1], p[2:], radii):
        u, v = unit(a - b), unit(c - b)
        bend = np.pi - np.arccos(np.clip(u @ v, -1, 1))
        if bend < .02:
            out.append(b)
            continue
        reach = min(radius * np.tan(bend / 2), .49 * np.linalg.norm(a - b), .49 * np.linalg.norm(c - b))
        middle = b + unit(u + v) * np.hypot(reach, reach / np.tan(bend / 2))
        s, e = b + u * reach - middle, b + v * reach - middle
        for t in np.linspace(0, 1, max(2, int(np.ceil(np.degrees(bend) / turn)) + 1)):
            out.append(middle + (np.sin((1 - t) * bend) * s + np.sin(t * bend) * e) / np.sin(bend))
    out.append(p[-1])
    return thin(np.array(out), 0.0)


def thin(path, turn, longest=1e9):
    """Drops points of a dense path as long as it turns less than `turn` degrees between those that stay."""
    path = path[np.r_[True, np.linalg.norm(np.diff(path, axis=0), axis=1) > .05]]
    steps = np.diff(path, axis=0)
    way = steps / np.linalg.norm(steps, axis=1)[:, None]
    keep, last, run = [0], way[0], 0.0
    for i in range(1, len(path) - 1):
        run += np.linalg.norm(steps[i - 1])
        if np.degrees(np.arccos(np.clip(way[i] @ last, -1, 1))) > turn or run > longest:
            keep.append(i)
            last, run = way[i], 0.0
    return path[keep + [len(path) - 1]]


def flow(points, turn=9.0, longest=120.0):
    """A smooth curve through the points, as a hose lies."""
    p = np.asarray(points, float)
    s = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(p, axis=0), axis=1)))]        # centripetal: no loops where points crowd
    curve = CubicSpline(s, p, bc_type="natural")
    length = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
    return thin(curve(np.linspace(0, s[-1], max(20, int(length / 1.5)))), turn, longest)


def rings_along(path, near=None):
    """Origin, side and up of the plane across the path at each of its points, without twist."""
    path = np.asarray(path, float)
    steps = np.diff(path, axis=0)
    ways = steps / np.linalg.norm(steps, axis=1)[:, None]
    tangent = np.vstack([ways[0], ways[:-1] + ways[1:], ways[-1]])
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    up = frame(tangent[0], near if near is not None else np.eye(3)[np.argmin(np.abs(tangent[0]))])[:, 1]
    ups = [up]
    for a, b in zip(tangent[:-1], tangent[1:]):
        axis, c = np.cross(a, b), a @ b
        up = up * c + np.cross(axis, up) + axis * (axis @ up) / (1 + c)
        ups.append(unit(up - b * (up @ b)))
    ups = np.array(ups)
    return path, np.cross(ups, tangent), ups, tangent


def pipe(path, across, sides=None, wall=None, open_ends=(True, True)):
    """A round pipe or hose along a path. Open ends show its wall and a short way into it."""
    r = across / 2
    sides = sides or int(np.clip(round(6 + across * .55), 8, 40))
    wall = wall or max(.7, across * .06)
    origin, side, up, tangent = rings_along(path)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    circle = np.cos(a)[:, None, None] * side + np.sin(a)[:, None, None] * up             # sides, points, 3
    rows = [origin + r * circle]
    ring = lambda i, radius, shift=0.0: origin[i] + tangent[i] * shift + radius * circle[:, i]
    stack = [rows[0][:, i] for i in range(len(origin))]
    if open_ends[0]:
        stack = [ring(0, r - wall, 1.6 * across), ring(0, r - wall)] + stack
    if open_ends[1]:
        stack = stack + [ring(-1, r - wall), ring(-1, r - wall, -1.6 * across)]
    return loft(stack)


def strap(path, width, thick, across=(1, 0, 0), chamfer=False):
    """A flat strip along a path; its width lies along `across`."""
    path = np.asarray(path, float)
    steps = np.diff(path, axis=0)
    ways = steps / np.linalg.norm(steps, axis=1)[:, None]
    tangent = np.vstack([ways[0], ways[:-1] + ways[1:], ways[-1]])
    across = unit(across)
    out = np.cross(tangent, across)
    length = np.linalg.norm(out, axis=1)[:, None]
    out = out / length
    miter = np.r_[1.0, [1 / max(.5, np.sqrt((1 + a @ b) / 2)) for a, b in zip(ways[:-1], ways[1:])], 1.0][:, None]
    w, t = across * width / 2, out * thick / 2 * miter
    return loft([np.array([p + w + q, p - w + q, p - w - q, p + w - q]) for p, q in zip(path, t)])


def ribbon(path, across, width, thick):
    """A flat strip like strap(), but its width may point another way at every point of the path."""
    path, across = np.asarray(path, float), np.asarray(across, float)
    steps = np.diff(path, axis=0)
    ways = steps / np.linalg.norm(steps, axis=1)[:, None]
    tangent = np.vstack([ways[0], ways[:-1] + ways[1:], ways[-1]])
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    across = across - tangent * (across * tangent).sum(1)[:, None]
    w = across / np.linalg.norm(across, axis=1)[:, None]
    t = np.cross(tangent, w) * thick / 2
    w = w * width / 2
    return loft([np.array([p + a + b, p - a + b, p - a - b, p + a - b]) for p, a, b in zip(path, w, t)])


# --- Lofts and turned parts ----------------------------------------------------------------------------------------------------
def loft(rings, caps=True):
    """A skin over rings of equally many points; a ring that is a single point closes the end."""
    vertices, faces, starts, count = [], [], [], 0
    rings = [np.atleast_2d(np.asarray(r, float)) for r in rings]
    if caps:
        rings = ([rings[0].mean(0)[None]] if len(rings[0]) > 1 else []) + rings + ([rings[-1].mean(0)[None]] if len(rings[-1]) > 1 else [])
    for r in rings:
        starts.append(count)
        vertices.append(r)
        count += len(r)
    for (r, s), (q, t) in zip(zip(rings[:-1], starts[:-1]), zip(rings[1:], starts[1:])):
        n = max(len(r), len(q))
        i = np.arange(n)
        j = (i + 1) % n
        if len(r) == 1:
            faces.append(np.stack([np.full(n, s), t + j, t + i], 1))
        elif len(q) == 1:
            faces.append(np.stack([s + i, s + j, np.full(n, t)], 1))
        else:
            faces += [np.stack([s + i, s + j, t + j], 1), np.stack([s + i, t + j, t + i], 1)]
    return outwards(mesh(np.vstack(vertices), np.vstack(faces)))


def turned(line, at=(0, 0, 0), way=(0, 0, 1), sides=48, near=(0, 1, 0)):
    """A body turned about an axis. line: (distance along the axis, radius), from one end to the other."""
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False) + np.pi / sides
    rings = [np.array([[0, 0, z]]) if r <= 1e-6 else np.stack([r * np.cos(a), r * np.sin(a), np.full(sides, z)], 1) for z, r in line]
    return put(loft(rings, caps=False) if line[0][1] <= 1e-6 and line[-1][1] <= 1e-6 else loft(rings), at, way, near)


def band(inner, outer, z0, z1, at=(0, 0, 0), way=(0, 0, 1), sides=36, near=(0, 1, 0)):
    """A flat ring."""
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    rings = [np.stack([r * c, r * s, np.full(sides, z)], 1) for r, z in ((inner, z0), (outer, z0), (outer, z1), (inner, z1))]
    vertices = np.vstack(rings)
    i = np.arange(sides)
    j = (i + 1) % sides
    faces = [np.stack([sides * k + a0, sides * k + a1, sides * ((k + 1) % 4) + a2], 1) for k in range(4) for a0, a1, a2 in ((i, j, j),)]
    faces += [np.stack([sides * k + i, sides * ((k + 1) % 4) + j, sides * ((k + 1) % 4) + i], 1) for k in range(4)]
    return put(outwards(mesh(vertices, np.vstack(faces))), at, way, near)


def oval(half_width, half_height, power=2.6, sides=48):
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    return np.stack([half_width * np.sign(c) * np.abs(c) ** (2 / power), half_height * np.sign(s) * np.abs(s) ** (2 / power)], 1)


def rounded(x0, x1, y0, y1, r, steps=5):
    """Outline of a rectangle with round corners, always with the same number of points."""
    r = min(r, .499 * (x1 - x0), .499 * (y1 - y0))
    out = []
    for cx, cy, start in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        a = np.radians(np.linspace(start, start + 90, steps + 1))
        out.append(np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1))
    return np.vstack(out)


def slab(outline, z0, z1, at=(0, 0, 0), way=(0, 0, 1), near=(0, 1, 0), holes=(), edge=0.0):
    """A plate with the given outline. holes: (x, y, radius). edge: size of the round along its rims."""
    w = cq.Workplane("XY").polyline([tuple(map(float, p)) for p in outline]).close().extrude(float(z1 - z0))
    if edge:
        w = w.edges("#Z").chamfer(edge)
    for x, y, r in holes:
        w = w.cut(cq.Workplane("XY").center(x, y).circle(r).extrude(float(z1 - z0)))
    return put(solid(w.translate((0, 0, float(z0)))), at, way, near)


def hull(circles, sides=40):
    """Outline round several circles (x, y, radius), like a flange round its bolts."""
    from scipy.spatial import ConvexHull
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    p = np.vstack([np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1) for x, y, r in circles])
    return p[ConvexHull(p).vertices]


def solid(shape, fine=.25, angle=.35):
    """A CadQuery solid as a mesh."""
    shapes = shape.vals() if isinstance(shape, cq.Workplane) else [shape]
    out = []
    for s in shapes:
        points, faces = s.tessellate(fine, angle)
        m = mesh([p.toTuple() for p in points], faces)
        m.vertices = m.vertices.round(5)
        m.merge_vertices()
        out.append(outwards(mesh(m.vertices, m.faces)))
    return join(*out)


def box(x, y, z, r=0.0):
    """A block between (x from, to), (y from, to), (z from, to) with rounded edges."""
    w = cq.Workplane("XY").box(x[1] - x[0], y[1] - y[0], z[1] - z[0]).translate(((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2))
    return solid(w.edges().fillet(r) if r else w)


# --- Small parts -----------------------------------------------------------------------------------------------------------------
def hexagon(flats, z0, z1, at=(0, 0, 0), way=(0, 0, 1), near=(0, 1, 0)):
    return turned([(z0, 0), (z0, flats / np.sqrt(3)), (z1, flats / np.sqrt(3)), (z1, 0)], at, way, 6, near)


def bolt(at, way, across, long, nut=None, near=(0, 1, 0)):
    """A hexagon bolt: its head sits at `at`, its shank runs along `way`. nut: distance of the nut's far face from the head."""
    parts = [hexagon(across * 1.6, -across * .65, 0, at, way, near), turned([(0, 0), (0, across / 2), (long, across / 2), (long, 0)], at, way, 12, near)]
    if nut:
        parts.append(hexagon(across * 1.6, nut - across * .8, nut, at, way, near))
    return join(*parts)


def worm_clamp(around, wide=11.0, sides=32):
    """A hose clamp round the z axis, its screw on top (+y)."""
    r = around / 2
    housing = box((-8, 8), (r + .4, r + 8.4), (-wide * .62, wide * .62), 1.2)
    screw = turned([(-13, 0), (-13, 3.4), (-9.5, 3.4), (-9.5, 2.4), (13, 2.4), (13, 0)], (0, r + 5.2, 0), (1, 0, 0), 10)
    return join(band(r, r + .9, -wide / 2, wide / 2, sides=sides), housing, screw)


def finish(m, sharp=33.0):
    """Vertices, normals and faces for drawing: round where the surface bends little, crisp along edges sharper than `sharp` degrees."""
    m = trimesh.Trimesh(np.asarray(m.vertices).round(4), m.faces, process=False)
    m.merge_vertices()
    m.update_faces(m.nondegenerate_faces(height=1e-5))
    m.update_faces(m.unique_faces())
    faces, count = m.faces, len(m.faces)
    corner = lambda f, v: f * 3 + (faces[f] == v[:, None]).argmax(1)
    soft = m.face_adjacency_angles < np.radians(sharp)
    pairs, edges = m.face_adjacency[soft], m.face_adjacency_edges[soft]
    a = np.concatenate([corner(pairs[:, 0], edges[:, k]) for k in (0, 1)])
    b = np.concatenate([corner(pairs[:, 1], edges[:, k]) for k in (0, 1)])
    _, group = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(3 * count,) * 2), directed=False)
    flat = faces.ravel()
    vertices = np.zeros((group.max() + 1, 3))
    vertices[group] = m.vertices[flat]
    weight = (m.face_normals[:, None] * m.face_angles[:, :, None]).reshape(-1, 3)
    normals = np.zeros_like(vertices)
    np.add.at(normals, group, weight)
    normals /= np.maximum(np.linalg.norm(normals, axis=1), 1e-9)[:, None]
    return vertices, normals, group.reshape(-1, 3)
