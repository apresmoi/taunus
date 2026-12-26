"""Small helpers to build shapes: solids with CadQuery, hoses, cables and belts as swept meshes. Millimetres."""
import cadquery as cq
import numpy as np
from scipy.interpolate import CubicSpline

V = cq.Vector
Y, Z = np.array([0.0, 1, 0]), np.array([0.0, 0, 1])


# --- Solids ------------------------------------------------------------------------------------------------------
def rod(radius, start, end):
    """A round bar between two points."""
    a, b = np.asarray(start, float), np.asarray(end, float)
    return cq.Solid.makeCylinder(radius, float(np.linalg.norm(b - a)), V(*a), V(*(b - a)))


def pipe(outer, inner, start, end):
    a, b = np.asarray(start, float), np.asarray(end, float)
    d = (b - a) / np.linalg.norm(b - a)
    return rod(outer, a, b).cut(rod(inner, a - d, b + d))


def cone(r0, r1, start, end):
    a, b = np.asarray(start, float), np.asarray(end, float)
    return cq.Solid.makeCone(r0, r1, float(np.linalg.norm(b - a)), V(*a), V(*(b - a)))


def ball(radius, centre):
    return cq.Solid.makeSphere(radius, V(*centre), V(0, 0, 1), -90, 90, 360)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def prism(points, z0, z1):
    """An outline in the x-y plane, given depth along z."""
    wire = cq.Wire.makePolygon([V(float(x), float(y), z0) for x, y in points], close=True)
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire), V(0, 0, z1 - z0))


def turned(profile, angle=360):
    """A profile of (radius, z) points, turned about the z axis."""
    wire = cq.Wire.makePolygon([V(float(r), 0, float(z)) for r, z in profile], close=True)
    return cq.Solid.revolve(cq.Face.makeFromWires(wire), angle, V(0, 0, 0), V(0, 0, 1))


def loft(rings):
    """A straight-edged solid through rings of points."""
    return cq.Solid.makeLoft([cq.Wire.makePolygon([V(*map(float, q)) for q in ring], close=True) for ring in rings], True)


def join(*solids):
    solids = flat(solids)
    return solids[0].fuse(*solids[1:]).clean() if len(solids) > 1 else solids[0]


def cut(solid, *tools):
    tools = flat(tools)
    try:
        return solid.cut(*tools)
    except ValueError:                                           # the kernel sometimes gives up on many at once
        for tool in tools:
            solid = solid.cut(tool)
        return solid


def group(*solids):
    """Several solids that count as one part."""
    return cq.Compound.makeCompound(flat(solids))


def flat(things):
    return [s for thing in things for s in (flat(thing) if isinstance(thing, (list, tuple)) else [thing])]


def round_off(solid, size, selector=None):
    """Rounds edges, as many as the shape allows."""
    work = cq.Workplane(obj=solid)
    edges = (work.edges(selector) if selector else work.edges()).vals()
    for r in (size, size * .6, size * .3):
        try:
            done = solid.fillet(r, edges)
            if done.isValid():
                return done
        except Exception:
            pass
    return solid


def bevel(solid, size, selector="<Z or >Z"):
    try:
        done = cq.Workplane(obj=solid).faces(selector).edges().chamfer(size).val()
        return done if done.isValid() else solid
    except Exception:
        return solid


def put(shape, at=(0, 0, 0), z=(0, 0, 1), x=None):
    """Moves a shape so that its origin, z axis and x axis lie as given."""
    z = np.asarray(z, float)
    z = z / np.linalg.norm(z)
    x = np.asarray(x if x is not None else ([1, 0, 0] if abs(z[0]) < .9 else [0, 1, 0]), float)
    x = x - (x @ z) * z
    plane = cq.Plane(origin=V(*map(float, at)), xDir=V(*x), normal=V(*z))
    if isinstance(shape, Mesh):
        x = x / np.linalg.norm(x)
        return shape.moved(np.stack([x, np.cross(z, x), z], 1), np.asarray(at, float))
    return shape.moved(plane.location)


# --- Outlines -----------------------------------------------------------------------------------------------------
def arc(centre, radius, start, end, steps):
    """Points along an arc, angles in degrees."""
    a = np.radians(np.linspace(start, end, steps))
    return [(centre[0] + radius * np.cos(t), centre[1] + radius * np.sin(t)) for t in a]


def hull(circles, steps=16):
    """Outline round several circles (x, y, radius), anticlockwise."""
    from scipy.spatial import ConvexHull
    a = np.linspace(0, 2 * np.pi, steps * 4, endpoint=False)
    points = np.vstack([np.c_[x + r * np.cos(a), y + r * np.sin(a)] for x, y, r in circles])
    return points[ConvexHull(points).vertices]


def rounded(x0, x1, y0, y1, r, steps=5):
    """A rectangle with round corners."""
    return (arc((x1 - r, y1 - r), r, 0, 90, steps) + arc((x0 + r, y1 - r), r, 90, 180, steps)
            + arc((x0 + r, y0 + r), r, 180, 270, steps) + arc((x1 - r, y0 + r), r, 270, 360, steps))


def polygon(sides, across_flats, turn=0):
    r = across_flats / 2 / np.cos(np.pi / sides)
    return [(r * np.cos(a), r * np.sin(a)) for a in np.radians(turn) + np.arange(sides) * 2 * np.pi / sides]


# --- Fasteners, standing on z = 0 and pointing up -------------------------------------------------------------------
def hex_head(across_flats, height, washer=0.0):
    head = prism(polygon(6, across_flats), washer and 1.6, height + (washer and 1.6))
    return join(head, rod(washer / 2, (0, 0, 0), (0, 0, 1.6))) if washer else head


def hex_bolt(size, length, across_flats=None, washer=True):
    """Head above z = 0, thread below."""
    flats = across_flats or size * 1.6
    return join(hex_head(flats, size * .65, flats * 1.35 if washer else 0), rod(size / 2 * .93, (0, 0, .5), (0, 0, -length)))


def socket_bolt(size, length):
    head = bevel(rod(size * .8, (0, 0, 0), (0, 0, size)), size * .08, ">Z")
    head = cut(head, prism(polygon(6, size * .8), size * .45, size + 1))
    return join(head, rod(size / 2 * .93, (0, 0, .5), (0, 0, -length)))


def hex_nut(size, across_flats=None, stud=0.0, washer=True):
    flats = across_flats or size * 1.6
    nut = hex_head(flats, size * .8, flats * 1.35 if washer else 0)
    return join(nut, rod(size / 2 * .93, (0, 0, 0), (0, 0, size * .8 + 1.6 + stud))) if stud else nut


# --- Meshes ------------------------------------------------------------------------------------------------------
class Mesh:
    """Points, triangles and one normal per point."""

    def __init__(self, points, faces, normals):
        self.points, self.faces, self.normals = np.asarray(points, float), np.asarray(faces, int), np.asarray(normals, float)

    def moved(self, turn, shift):
        return Mesh(self.points @ turn.T + shift, self.faces, self.normals @ turn.T)


def merge(*meshes):
    points, faces, normals, n = [], [], [], 0
    for m in flat(meshes):
        points.append(m.points); faces.append(m.faces + n); normals.append(m.normals)
        n += len(m.points)
    return Mesh(np.vstack(points), np.vstack(faces), np.vstack(normals))


def smooth(path, steps=400):
    """A smooth curve through points, evenly sampled."""
    path = np.asarray(path, float)
    if len(path) == 2:
        return path[0] + np.linspace(0, 1, steps)[:, None] * (path[1] - path[0])
    t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(path, axis=0), axis=1)))]
    fine = CubicSpline(t, path)(np.linspace(0, t[-1], steps * 4))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, s[-1], steps), s, fine[:, i]) for i in range(3)], 1)


def _stations(curve, radius, bend):
    """Picks the samples that a swept tube needs: more of them where it bends or changes its thickness."""
    d = np.gradient(curve, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    keep, last = [0], 0
    for i in range(1, len(curve) - 1):
        turn = np.degrees(np.arccos(np.clip(d[i] @ d[last], -1, 1)))
        if turn > bend or abs(radius[i] - radius[last]) > .35 or np.linalg.norm(curve[i] - curve[last]) > 60:
            keep.append(i)
            last = i
    return keep + [len(curve) - 1]


def tube(path, radius, sides=12, bend=9.0, bore=0.0, caps=True, straight=False):
    """A hose, cable or pipe along a path. radius: a number, or (share of the length, radius) pairs."""
    curve = np.asarray(path, float) if straight else smooth(path)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))] / np.linalg.norm(np.diff(curve, axis=0), axis=1).sum()
    r = np.full(len(curve), float(radius)) if np.isscalar(radius) else np.interp(s, *np.array(radius, float).T)
    k = np.arange(len(curve)) if straight else _stations(curve, r, bend)
    c, r = curve[k], r[k]
    d = np.gradient(curve, axis=0)[k]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.cross(d[0], Y if abs(d[0][1]) < .8 else Z)
    side /= np.linalg.norm(side)
    frames = []
    for i in range(len(c)):   # carried along without twisting
        side = side - (side @ d[i]) * d[i]
        side /= np.linalg.norm(side)
        frames.append((side, np.cross(d[i], side)))
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = lambda i, q: c[i] + q * (np.cos(a)[:, None] * frames[i][0] + np.sin(a)[:, None] * frames[i][1])
    out = lambda i: np.cos(a)[:, None] * frames[i][0] + np.sin(a)[:, None] * frames[i][1]

    def skin(size, inward=False):
        points = np.vstack([ring(i, q) for i, q in enumerate(size)])
        normals = np.vstack([out(i) for i in range(len(c))]) * (-1 if inward else 1)
        faces = []
        for i in range(len(c) - 1):
            for j in range(sides):
                p, q = i * sides + j, i * sides + (j + 1) % sides
                faces += [(p, q, q + sides), (p, q + sides, p + sides)]
        faces = np.array(faces)
        return Mesh(points, faces[:, ::-1] if inward else faces, normals)

    def end(i, sign, hole):
        rim, n = ring(i, r[i]), np.tile(sign * d[i], (sides, 1))
        if hole:
            inner = ring(i, hole)
            faces = [t for j in range(sides) for t in ((j, (j + 1) % sides, sides + (j + 1) % sides), (j, sides + (j + 1) % sides, sides + j))]
            faces = np.array(faces)
            return Mesh(np.vstack([rim, inner]), faces if sign > 0 else faces[:, ::-1], np.vstack([n, n]))
        faces = np.array([(0, j, j + 1) for j in range(1, sides - 1)])
        return Mesh(rim, faces if sign > 0 else faces[:, ::-1], n)

    parts = [skin(r)]
    if bore:
        parts.append(skin(np.full(len(c), float(bore)), inward=True))
    if caps:
        parts += [end(0, -1, bore), end(len(c) - 1, 1, bore)]
    return merge(*parts)


def ribbon(loop, section, closed=True, up=Z):
    """A belt or strap: a section of (outwards, along `up`) points carried round a flat loop of points."""
    loop, section, up = np.asarray(loop, float), np.asarray(section, float), np.asarray(up, float)
    n, m = len(loop), len(section)
    along = np.roll(loop, -1, 0) - np.roll(loop, 1, 0) if closed else np.gradient(loop, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    out = np.cross(along, up)
    points, normals, faces = [], [], []
    for e in range(m):   # each side of the section is a strip of its own, so that the edges stay sharp
        a, b = section[e], section[(e + 1) % m]
        base = e * 2 * n
        edge = b - a
        face_normal = np.array([edge[1], -edge[0]]) / np.linalg.norm(edge)
        for p in (a, b):
            points.append(loop + p[0] * out + p[1] * up)
            normals.append(face_normal[0] * out + face_normal[1] * up)
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            faces += [(base + i, base + n + j, base + n + i), (base + i, base + j, base + n + j)]
    mesh = Mesh(np.vstack(points), faces, np.vstack(normals))
    p = mesh.points[mesh.faces]
    turn = np.einsum("ij,ij->i", np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), mesh.normals[mesh.faces[:, 0]])
    mesh.faces[turn < 0] = mesh.faces[turn < 0][:, ::-1]
    return mesh


def belt_loop(circles, steps=14):
    """Points of a belt's path round pulleys (x, y, radius) in the x-y plane, outside of all of them, and its length."""
    outline = hull(circles, steps=90)
    length = np.linalg.norm(outline - np.roll(outline, -1, 0), axis=1).sum()
    keep, last = [0], outline[1] - outline[0]
    for i in range(1, len(outline)):
        step = outline[(i + 1) % len(outline)] - outline[i]
        angle = np.degrees(np.arccos(np.clip(step @ last / np.linalg.norm(step) / np.linalg.norm(last), -1, 1)))
        if angle > 360 / (steps * 4) or np.linalg.norm(step) > 8 or np.linalg.norm(outline[i] - outline[i - 1]) > 8:
            keep.append(i)
            last = step
    return outline[keep], float(length)
