"""Building blocks of the looms: sleeves, corrugated tubes, wires and straps along a path, plugs, eyelets, grommets, ties.

Millimetres, in the car's axes. Every function returns (vertices, faces) of closed surfaces that look outwards.
"""
import numpy as np
from scipy.interpolate import CubicSpline, splev, splprep


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def join(*pieces):
    starts = np.cumsum([0] + [len(v) for v, _ in pieces[:-1]])
    return np.vstack([v for v, _ in pieces]), np.vstack([f + s for (_, f), s in zip(pieces, starts)])


def axes(way, near=(0, 1, 0)):
    """Axes as columns: z along `way`, y as close to `near` as it can be."""
    z = unit(way)
    near = np.asarray(near, float)
    if abs(z @ unit(near)) > .98:
        near = np.eye(3)[np.argmin(np.abs(z))]
    y = unit(near - z * (near @ z))
    return np.stack([np.cross(y, z), y, z], 1)


# --- Paths ----------------------------------------------------------------------------------------------------------------
def curve(points, slack=0.0, turn=10.0, longest=60.0):
    """A smooth line through the points. slack: millimetres by which it may miss them, for measured ones."""
    p = np.asarray(points, float)
    p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > .5]]
    if len(p) == 2:
        return np.linspace(p[0], p[1], max(2, int(np.ceil(np.linalg.norm(p[1] - p[0]) / longest)) + 1))
    along = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(p, axis=0), axis=1)))]        # centripetal: no loops where points crowd
    length = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
    fine = np.linspace(0, along[-1], max(20, int(length / 2)))
    if slack and len(p) > 4:
        hold = np.ones(len(p))
        hold[[0, -1]] = 20
        tck, _ = splprep(p.T, w=hold, u=along, s=len(p) * slack ** 2)
        dense = np.stack(splev(fine, tck), 1)
    else:
        dense = CubicSpline(along, p, bc_type="natural")(fine)
    return thin(dense, turn, longest)


def thin(path, turn, longest):
    """Drops points of a dense line as long as it turns less than `turn` degrees between those that stay."""
    path = path[np.r_[True, np.linalg.norm(np.diff(path, axis=0), axis=1) > .02]]
    steps = np.diff(path, axis=0)
    long = np.linalg.norm(steps, axis=1)
    way = steps / long[:, None]
    keep, last, run = [0], way[0], 0.0
    for i in range(1, len(path) - 1):
        run += long[i - 1]
        if way[i] @ last < np.cos(np.radians(turn)) or run > longest:
            keep.append(i)
            last, run = way[i], 0.0
    return path[keep + [len(path) - 1]]


def evenly(path, step):
    """The same line with points at equal distances."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    at = np.linspace(0, s[-1], max(2, int(round(s[-1] / step)) + 1))
    return np.stack([np.interp(at, s, path[:, k]) for k in range(3)], 1)


def frames(path):
    """Side and up across the path at each of its points, without twist."""
    steps = np.diff(path, axis=0)
    ways = steps / np.linalg.norm(steps, axis=1)[:, None]
    tangent = np.vstack([ways[0], ways[:-1] + ways[1:], ways[-1]])
    tangent /= np.maximum(np.linalg.norm(tangent, axis=1), 1e-9)[:, None]
    ups = [axes(tangent[0], np.eye(3)[np.argmin(np.abs(tangent[0]))])[:, 1]]
    for a, b in zip(tangent[:-1], tangent[1:]):
        axis, c, up = np.cross(a, b), a @ b, ups[-1]
        up = up * c + np.cross(axis, up) + axis * (axis @ up) / (1 + c) if c > -.99 else up
        ups.append(unit(up - b * (up @ b)))
    ups = np.array(ups)
    return np.cross(ups, tangent), ups


# --- Along a path -----------------------------------------------------------------------------------------------------------
def skin(rings):
    """A surface over rings of equally many points, closed at both ends."""
    n, count = len(rings[0]), len(rings)
    vertices = np.vstack([rings[0].mean(0)[None], *rings, rings[-1].mean(0)[None]])
    i = np.arange(n)
    j = (i + 1) % n
    faces = [np.stack([np.zeros(n, int), 1 + j, 1 + i], 1)]
    for k in range(count - 1):
        a, b = 1 + k * n, 1 + (k + 1) * n
        faces += [np.stack([a + i, a + j, b + j], 1), np.stack([a + i, b + j, b + i], 1)]
    last = 1 + (count - 1) * n
    faces.append(np.stack([np.full(n, len(vertices) - 1), last + i, last + j], 1))
    faces = np.vstack(faces)
    volume = np.einsum("ij,ij->i", vertices[faces[:, 0]], np.cross(vertices[faces[:, 1]], vertices[faces[:, 2]])).sum()
    return vertices, faces if volume > 0 else faces[:, ::-1]


def tube(path, radius, sides=None):
    """A round sleeve, cable or wire. radius: one number, or one for each point."""
    radius = np.broadcast_to(np.asarray(radius, float), len(path))
    sides = sides or (6 if radius.max() < 2.6 else 8 if radius.max() < 6 else 10 if radius.max() < 9 else 12)
    side, up = frames(path)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    return skin([p + r * (np.cos(a)[:, None] * s + np.sin(a)[:, None] * u) for p, r, s, u in zip(path, radius, side, up)])


def corrugated(path, radius, pitch=5.5):
    """The split, ribbed tube that car electricians use."""
    path = evenly(path, pitch / 2)
    return tube(path, np.where(np.arange(len(path)) % 2, radius * .86, radius), 10)


def strap(path, width, thick, across):
    """A flat braid along a path, its width along `across`."""
    path = np.asarray(path, float)
    way = np.gradient(path, axis=0)
    out = np.cross(way, unit(across))
    out /= np.linalg.norm(out, axis=1)[:, None]
    w, t = unit(across) * width / 2, out * thick / 2
    return skin([np.array([p + w + q, p - w + q, p - w - q, p + w - q]) for p, q in zip(path, t)])


# --- At its ends -------------------------------------------------------------------------------------------------------------
def turned(line, at, way, sides=20):
    """A body turned about an axis. line: (distance along the axis, radius), from one end to the other, or round a ring's section."""
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    m = axes(way)
    ring = line[0] == line[-1]
    rows = [np.stack([r * np.cos(a), r * np.sin(a), np.full(sides, z)], 1) @ m.T + np.asarray(at, float) for z, r in (line[:-1] if ring else line)]
    if not ring:
        return skin(rows)
    i, count = np.arange(sides), len(rows)
    j = (i + 1) % sides
    faces = np.vstack([f for k in range(count) for a0, b0 in [(k * sides, (k + 1) % count * sides)] for f in (np.stack([a0 + i, a0 + j, b0 + j], 1), np.stack([a0 + i, b0 + j, b0 + i], 1))])
    vertices = np.vstack(rows)
    volume = np.einsum("ij,ij->i", vertices[faces[:, 0]] - at, np.cross(vertices[faces[:, 1]] - at, vertices[faces[:, 2]] - at)).sum()
    return vertices, faces if volume > 0 else faces[:, ::-1]


def plug(at, way, size, near=(0, 1, 0)):
    """A plug housing: its middle, the way it is pushed on, its width, height and length."""
    w, h, l = (s / 2 for s in size)
    c = min(w, h) * .25
    outline = lambda s: np.array([(w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c), (-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c)]) * s
    rows = [(-l, .8), (-l * .72, 1), (l, 1)]
    m = axes(way, near)
    return skin([np.column_stack([outline(s), np.full(8, z)]) @ m.T + np.asarray(at, float) for z, s in rows])


def eyelet(at, way, along, hole=4.2, radius=8.0):
    """A ring terminal under a screw. way: the screw's direction, along: where the cable comes from."""
    ring = turned([(-.8, hole), (.8, hole), (.8, radius), (-.8, radius), (-.8, hole)], at, way, 16)
    along = unit(along)
    at = np.asarray(at, float)
    return join(ring, tube(np.array([at + along * radius * .8, at + along * (radius + 14)]), 3.0), turned([(0, radius * .85), (radius * .7, radius * .85)], at + unit(way) * .8, way, 6))


def grommet(at, way, inner, outer, thick=9.0):
    """A rubber ring in a hole of the bodywork."""
    h = thick / 2
    return turned([(-h, inner), (-h, outer * .86), (-h * .3, outer), (h * .3, outer), (h, outer * .8), (h * .6, inner), (-h, inner)], at, way, 28)


def tie(at, way, radius):
    """A cable tie round a loom."""
    m = axes(way)
    at = np.asarray(at, float)
    head = plug(at + m[:, 1] * (radius + 2.5), way, (6, 5, 6), m[:, 1])
    return join(turned([(-2.2, radius), (2.2, radius), (2.2, radius + 1.4), (-2.2, radius + 1.4), (-2.2, radius)], at, way, 16), head)


# --- For drawing ----------------------------------------------------------------------------------------------------------------
def finish(mesh, sharp=40.0):
    """Vertices, normals and faces: round where the surface bends little, crisp along edges sharper than `sharp` degrees."""
    import trimesh
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    m = trimesh.Trimesh(np.asarray(mesh[0]).round(4), mesh[1], process=False)
    m.update_faces(m.nondegenerate_faces(height=1e-5))
    faces, count = m.faces, len(m.faces)
    corner = lambda f, v: f * 3 + (faces[f] == v[:, None]).argmax(1)
    soft = m.face_adjacency_angles < np.radians(sharp)
    pairs, edges = m.face_adjacency[soft], m.face_adjacency_edges[soft]
    a = np.concatenate([corner(pairs[:, 0], edges[:, k]) for k in (0, 1)])
    b = np.concatenate([corner(pairs[:, 1], edges[:, k]) for k in (0, 1)])
    _, group = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(3 * count,) * 2), directed=False)
    vertices = np.zeros((group.max() + 1, 3))
    vertices[group] = m.vertices[faces.ravel()]
    weight = (m.face_normals[:, None] * m.face_angles[:, :, None]).reshape(-1, 3)
    normals = np.zeros_like(vertices)
    np.add.at(normals, group, weight)
    normals /= np.maximum(np.linalg.norm(normals, axis=1), 1e-9)[:, None]
    return vertices, normals, group.reshape(-1, 3)
