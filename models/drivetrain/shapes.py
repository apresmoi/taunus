"""Building blocks. Everything is in millimetres; a finished shape is a manifold3d.Manifold, a closed solid.

Castings and pressings are drawn with CadQuery and turned into closed meshes by solid(). Turned parts, gear teeth and
springs are meshed directly, which keeps the number of triangles in hand. Booleans between finished shapes are exact.
"""
import cadquery as cq
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, Mesh, OpType

TAU = 2 * np.pi


# --- From CadQuery, from bare meshes ---------------------------------------------------------------------------------
def closed(vertices, faces):
    """A Manifold from a triangle mesh whose vertices may be doubled along edges."""
    v = np.asarray(vertices, float)
    keys, first, back = np.unique(np.round(v, 4), axis=0, return_index=True, return_inverse=True)
    f = back.reshape(-1)[np.asarray(faces)]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    m = Manifold(Mesh(vert_properties=np.asarray(v[first], np.float32), tri_verts=f.astype(np.uint32)))
    assert m.status().name == "NoError", m.status()
    return m if m.volume() > 0 else Manifold(Mesh(vert_properties=np.asarray(v[first], np.float32), tri_verts=f[:, ::-1].astype(np.uint32)))


def solid(shape, tolerance=.12, angle=.28):
    """A CadQuery solid as a closed mesh."""
    shape = shape.val() if isinstance(shape, cq.Workplane) and shape.size() == 1 else shape
    if isinstance(shape, cq.Workplane):
        shape = cq.Compound.makeCompound(shape.vals())
    vertices, faces = shape.tessellate(tolerance, angle)
    return closed([(p.x, p.y, p.z) for p in vertices], faces)


# --- Simple bodies, standing on z ------------------------------------------------------------------------------------
def turned(profile, segments=48):
    """A closed profile of (radius, z) points turned about z."""
    p = np.asarray(profile, float)
    return Manifold.revolve(outline(p), segments)


def cylinder(radius, z0, z1, segments=32, top=None):
    lo, hi = min(z0, z1), max(z0, z1)
    return Manifold.cylinder(hi - lo, radius, radius if top is None else top, segments).translate((0, 0, lo))


def tube(outer, inner, z0, z1, segments=48):
    return cylinder(outer, z0, z1, segments) - cylinder(inner, z0 - 1, z1 + 1, segments)


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def ball(radius, centre=(0, 0, 0), segments=16):
    return Manifold.sphere(radius, segments).translate(tuple(centre))


def outline(points, round_by=0, segments=16):
    """A flat outline, with its corners rounded if asked."""
    p = np.asarray(points, float)
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    c = CrossSection([p if area > 0 else p[::-1]])
    if round_by:
        c = c.offset(-round_by, JoinType.Round, 2, segments).offset(2 * round_by, JoinType.Round, 2, segments).offset(-round_by, JoinType.Round, 2, segments)
    return c


def disc(radius, centre=(0, 0), segments=32):
    return CrossSection.circle(radius, segments).translate(tuple(centre))


def prism(shape, z0, z1, taper=1.0):
    shape = shape if isinstance(shape, CrossSection) else outline(shape)
    return shape.extrude(z1 - z0, scale_top=(taper, taper)).translate((0, 0, z0))


def hexagon(across_flats, z0, z1):
    """A bolt head or nut with chamfered corners."""
    r = across_flats / np.sqrt(3)
    return cylinder(r, z0, z1 - .16 * r, 6) + cylinder(r, z1 - .16 * r, z1, 6, .86 * r)


def bolt(size, length, head=None, washer=0):
    """A hexagon bolt along z: underside of the head at 0, shank towards +z."""
    head = head or size * 1.55
    parts = [cylinder(size / 2, 0, length, 14), hexagon(head, -.65 * size, 0)]
    if washer:
        parts.append(cylinder(washer / 2, 0, .2 * size, 20))
    return union(parts)


def nut(size, z0=0, washer=0):
    parts = [hexagon(size * 1.55, z0, z0 + .8 * size)]
    if washer:
        parts.append(cylinder(washer / 2, z0 - .2 * size, z0, 20))
    return union(parts)


def union(parts):
    return Manifold.batch_boolean([p for p in parts if p is not None], OpType.Add)


def cut(body, *tools):
    tools = [t for group in tools for t in (group if isinstance(group, (list, tuple)) else [group])]
    return body - union(tools)


# --- Placing ---------------------------------------------------------------------------------------------------------
def frame(origin, z, x=None):
    """A 3x4 matrix that carries local coordinates to a frame with the given z axis (and x axis, as nearly as it can)."""
    z = np.asarray(z, float) / np.linalg.norm(z)
    x = np.asarray(x if x is not None else ((1, 0, 0) if abs(z[0]) < .9 else (0, 1, 0)), float)
    x = x - z * (x @ z)
    x /= np.linalg.norm(x)
    return np.c_[x, np.cross(z, x), z, np.asarray(origin, float)]


def put(body, origin, z=(0, 0, 1), x=None):
    return body.transform(frame(origin, z, x))


def rod(radius, a, b, segments=20, end=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return put(cylinder(radius, 0, np.linalg.norm(b - a), segments, end), a, b - a)


def around(body, count, start=0.0):
    """Copies spaced evenly about z."""
    return [body.rotate((0, 0, start + 360 * k / count)) for k in range(count)]


# --- Sweeps ----------------------------------------------------------------------------------------------------------
def smooth_path(points, step=8.0, corner=None):
    """Points along a curve through the given ones (Catmull-Rom), about one step apart."""
    p = np.asarray(points, float)
    if len(p) == 2:
        n = max(2, int(np.linalg.norm(p[1] - p[0]) / step) + 1) if corner else 2
        return p[0] + np.linspace(0, 1, n)[:, None] * (p[1] - p[0])
    ends = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        t = np.linspace(0, 1, max(2, int(np.ceil(np.linalg.norm(c - b) / step))) + 1)[:-1, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack([*out, p[-1:]])


def swept(path, section, close_ends=True):
    """A cross-section (points in the plane across the path) carried along a path without twisting."""
    path, section = np.asarray(path, float), np.asarray(section, float)
    along = np.gradient(path, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.cross(along[0], (0, 1, 0) if abs(along[0][1]) < .9 else (1, 0, 0))
    side /= np.linalg.norm(side)
    rings = []
    for here, way in zip(path, along):
        side = side - way * (side @ way)
        side /= np.linalg.norm(side)
        up = np.cross(way, side)
        rings.append(here + section[:, :1] * side + section[:, 1:] * up)
    n, m = len(rings), len(section)
    vertices = np.vstack([*rings, rings[0].mean(0), rings[-1].mean(0)])
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    a, b = (i * m + j).ravel(), (i * m + (j + 1) % m).ravel()
    faces = [np.c_[a, b, b + m], np.c_[a, b + m, a + m]]
    k = np.arange(m)
    faces += [np.c_[(k + 1) % m, k, np.full(m, n * m)], np.c_[(n - 1) * m + k, (n - 1) * m + (k + 1) % m, np.full(m, n * m + 1)]]
    return closed(vertices, np.vstack(faces))


def ring_points(radius, count=12):
    a = np.linspace(0, TAU, count, endpoint=False)
    return np.c_[radius * np.cos(a), radius * np.sin(a)]


def thinned(path, by=.2):
    """Leaves out points of a path that lie within `by` of a straight line between the ones kept."""
    p = np.asarray(path, float)
    keep, work = {0, len(p) - 1}, [(0, len(p) - 1)]
    while work:
        a, b = work.pop()
        if b - a < 2:
            continue
        way = (p[b] - p[a]) / max(np.linalg.norm(p[b] - p[a]), 1e-9)
        off = p[a + 1:b] - p[a]
        far = np.linalg.norm(off - (off @ way)[:, None] * way, axis=1)
        if far.max() > by:
            k = a + 1 + int(far.argmax())
            keep.add(k)
            work += [(a, k), (k, b)]
    return p[sorted(keep)]


def wire(points, radius, step=8.0, count=12):
    """A round bar, cable or pipe through the given points."""
    return swept(thinned(smooth_path(points, step)), ring_points(radius, count))


def pull_spring(a, b, radius, wire_radius, coil_length, turns, per_turn=8):
    """A tension spring with hooked ends between two points."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    length = np.linalg.norm(b - a)
    start = (length - coil_length) / 2
    t = np.linspace(0, turns * TAU, int(turns * per_turn) + 1)
    middle = np.c_[radius * np.cos(t), radius * np.sin(t), start + coil_length * t / t[-1]]
    path = np.vstack([[[-2 * radius * .7, 0, 1.5 * radius], [0, 0, 0], [0, 0, start * .6]], middle, [[0, 0, length - start * .6], [0, 0, length], [2 * radius * .7, 0, length - 1.5 * radius]]])
    return put(swept(path, ring_points(wire_radius, 5)), a, b - a)


# --- Teeth -----------------------------------------------------------------------------------------------------------
def involute(angle):
    return np.tan(angle) - angle


def tooth_outline(teeth, module, shift=0.0, pressure=20.0, addendum=1.0, dedendum=1.2, backlash=.10, points=3):
    """Transverse outline of an external gear with a tooth centred on +x. module is the transverse one."""
    a = np.radians(pressure)
    pitch, base = teeth * module / 2, teeth * module / 2 * np.cos(a)
    tip, root = pitch + module * (addendum + shift), pitch - module * (dedendum - shift)
    half = (np.pi / 2 + 2 * shift * np.tan(a)) / teeth - backlash / (2 * pitch) + involute(a)  # half angle at the base circle
    start = max(base, root)
    radii = np.linspace(start, tip, points)
    flank = np.array([half - involute(np.arccos(min(1, base / r))) for r in radii])
    flank = np.maximum(flank, .15 / tip)
    side = [(root, min(half + .02, np.pi / teeth * .96))] if root < base - .05 else []
    side += list(zip(radii, flank))
    one = [(r, -t) for r, t in side] + [(r, t) for r, t in reversed(side)]
    out = []
    for k in range(teeth):
        out += [(r * np.cos(t + TAU * k / teeth), r * np.sin(t + TAU * k / teeth)) for r, t in one]
    return np.array(out)


def gear(teeth, module, z0, z1, helix=0.0, shift=0.0, phase=0.0, bevel=.8, layers=None, **kw):
    """A solid gear between z0 and z1. helix in degrees, right-handed positive; phase turns it, in degrees, at its middle."""
    shape = tooth_outline(teeth, module, shift, **kw)
    width, pitch = z1 - z0, teeth * module / 2
    twist = np.degrees(width * np.tan(np.radians(helix)) / pitch)
    layers = layers or max(1, int(abs(twist) // 5) + 1)
    body = CrossSection([shape]).extrude(width, layers - 1, twist)
    body = body.rotate((0, 0, phase - twist / 2)).translate((0, 0, z0))
    tip = pitch + module * (kw.get("addendum", 1.0) + shift)
    if bevel:                                                            # one flat per tooth and end, square to the tooth's middle
        wide = 1 / np.cos(np.pi / teeth)
        flat = lambda z, way: turned([(0, z), ((tip - bevel) * wide, z), ((tip + 2) * wide, z + way * (bevel + 2)), ((tip + 2) * wide, z + way * (width + 1)), (0, z + way * (width + 1))], teeth)
        body = body ^ flat(z0, 1).rotate((0, 0, phase - twist / 2 - 180 / teeth)) ^ flat(z1, -1).rotate((0, 0, phase + twist / 2 - 180 / teeth))
    return body


def splined(teeth, outer, inner, z0, z1, play=0.0):
    """A shaft with straight splines; as a tool that cuts a bore it needs some play, as a share of the pitch."""
    a = np.linspace(0, TAU, teeth, endpoint=False)
    p = TAU / teeth
    points = [(r * np.cos(t + d * p), r * np.sin(t + d * p)) for t in a for r, d in ((inner, -.30 - play), (outer, -.18 - play), (outer, .18 + play), (inner, .30 + play))]
    return prism(outline(points), z0, z1)


def dogs(teeth, outer, inner, z0, z1, pointed=1):
    """A ring of small dog teeth with pointed ends, as on synchromesh gears. pointed: +1 at z1, -1 at z0."""
    body = splined(teeth, outer, inner, z0, z1)
    tip = min(1.6, (z1 - z0) / 2)
    ends = [(0, z0), (outer, z0), (outer, z1 - tip), (inner, z1), (0, z1)] if pointed > 0 else [(0, z0), (inner, z0), (outer, z0 + tip), (outer, z1), (0, z1)]
    return body ^ turned(ends, 48)


# --- Bearings --------------------------------------------------------------------------------------------------------
def ball_bearing(bore, outside, width, balls=9, z0=0.0, sealed=False):
    """A deep-groove ball bearing standing on z0."""
    ri, ro, w = bore / 2, outside / 2, width
    mid, size = (ri + ro) / 2, (ro - ri) * .30
    lip = (ro - ri) * .26
    ring = lambda r0, r1: turned([(r0, 0), (r1, 0), (r1, w), (r0, w)], 40)
    race = Manifold.revolve(CrossSection.circle(size * 1.03, 12).translate((mid, w / 2)), 40)
    if sealed:
        parts = [ring(ri, ri + lip), ring(ro - lip, ro)]
        parts.append(turned([(ri + lip - .3, .8), (ro - lip + .3, .8), (ro - lip + .3, w - .8), (ri + lip - .3, w - .8)], 40))
    else:
        parts = [ring(ri, ri + lip) - race, ring(ro - lip, ro) - race]
        parts += around(ball(size, (mid, 0, w / 2), 10), balls)
        parts.append(turned([(mid - .6, w * .28), (mid + .6, w * .28), (mid + .6, w * .72), (mid - .6, w * .72)], 40))  # cage
    return union(parts).translate((0, 0, z0))


def taper_bearing(bore, outside, width, rollers=16, z0=0.0, small_end=1, angle=14.0):
    """A taper roller bearing; the rollers' small ends point to +z (small_end 1) or -z."""
    ri, ro, w = bore / 2, outside / 2, width
    t = np.tan(np.radians(angle))
    size = (ro - ri) * .24
    mid = (ri + ro) / 2
    cone = lambda z: mid + (w / 2 - z) * t  # radius of the rollers' centres
    cup = turned([(ro, w * .16), (ro, w), (cone(w) + size * .9, w), (cone(w * .16) + size * 1.02, w * .16)], 48)
    inner = turned([(ri, 0), (cone(0) - size * .2, 0), (cone(0) - size * .2, w * .10), (cone(w * .10) - size * 1.02, w * .10),
                    (cone(w * .88) - size * .95, w * .88), (cone(w * .88) - size * .6, w * .88), (cone(w * .88) - size * .6, w * .92), (ri, w * .92)], 48)
    roller = put(cylinder(size * 1.0, 0, w * .74, 8, size * .82), (cone(w * .12), 0, w * .12), (-t, 0, 1))
    body = union([cup, inner, *around(roller, rollers)])
    body = body if small_end > 0 else body.rotate((180, 0, 0)).translate((0, 0, w))
    return body.translate((0, 0, z0))


# --- Castings: outlines joined along z -------------------------------------------------------------------------------
def rays(points, centre=(0, 0), count=72):
    """An outline sampled where evenly spaced rays from the centre meet it, so that different outlines can be joined."""
    p = np.asarray(points, float) - centre
    q = np.roll(p, -1, axis=0)
    a = np.linspace(0, TAU, count, endpoint=False)
    way = np.c_[np.cos(a), np.sin(a)]
    edge = q - p
    cross = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
    bottom = cross(way[:, None], edge[None])
    with np.errstate(divide="ignore", invalid="ignore"):
        far, share = cross(p[None], edge[None]) / bottom, cross(p[None], way[:, None]) / bottom
    far = np.where((share >= -1e-9) & (share <= 1 + 1e-9) & (far > 0), far, -np.inf).max(1)
    return way * far[:, None] + centre


def both(half):
    """Points of the right half of an outline, from top to bottom, completed with their mirror image."""
    return [(x, y) for x, y in reversed(half)] + [(-x, y) for x, y in half if abs(x) > 1e-9]


def eased(points, by=8, count=72, centre=(0, 0)):
    """An outline with rounded corners, sampled by rays."""
    return rays(outline(points, by).to_polygons()[0], centre, count)


def loft(sections, centres=None):
    """Joins outlines with equal numbers of points: [(z, points), ...]."""
    n, m = len(sections), len(sections[0][1])
    rings = [np.c_[np.asarray(p, float), np.full(m, float(z))] for z, p in sections]
    vertices = np.vstack([*rings, rings[0].mean(0), rings[-1].mean(0)])
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    a, b = (i * m + j).ravel(), (i * m + (j + 1) % m).ravel()
    k = np.arange(m)
    faces = [np.c_[a, b, b + m], np.c_[a, b + m, a + m], np.c_[(k + 1) % m, k, np.full(m, n * m)],
             np.c_[(n - 1) * m + k, (n - 1) * m + (k + 1) % m, np.full(m, n * m + 1)]]
    return closed(vertices, np.vstack(faces))


def inset(points, by, centre=(0, 0)):
    """The same outline, `by` further in, along the rays from its centre."""
    p = np.asarray(points, float) - centre
    r = np.linalg.norm(p, axis=1, keepdims=True)
    return p * (r - by) / r + centre


def skin(rings):
    """Joins closed rings of equally many points in space, like loft(), and closes the ends."""
    rings = [np.asarray(r, float) for r in rings]
    n, m = len(rings), len(rings[0])
    vertices = np.vstack([*rings, rings[0].mean(0), rings[-1].mean(0)])
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    a, b, k = (i * m + j).ravel(), (i * m + (j + 1) % m).ravel(), np.arange(m)
    faces = [np.c_[a, b, b + m], np.c_[a, b + m, a + m], np.c_[(k + 1) % m, k, np.full(m, n * m)],
             np.c_[(n - 1) * m + k, (n - 1) * m + (k + 1) % m, np.full(m, n * m + 1)]]
    return closed(vertices, np.vstack(faces))


def hull(*bodies):
    return Manifold.batch_hull(list(bodies))


def bevel_gear(teeth, partner, module, face, backlash=.25, pressure=22.5, points=4):
    """Teeth of a straight bevel gear on the z axis, its apex at the origin, the large end towards +z. Shafts at 90 degrees."""
    delta = np.arctan2(teeth, partner)
    pitch, a = teeth * module / 2, np.radians(pressure)
    virtual = teeth / np.cos(delta) * module / 2                          # radius of the equivalent spur gear
    base, tip, root = virtual * np.cos(a), virtual + module * .92, virtual - module * 1.12
    half = np.pi * module / 4 - backlash / 2                              # half a tooth along the pitch circle
    radii = np.linspace(max(base, root), tip, points)
    flank = [(r, r * (half / virtual + involute(a) - involute(np.arccos(min(1, base / r))))) for r in radii]
    if root < base:
        flank.insert(0, (root, flank[0][1] * root / base))
    flat = [(r - virtual, -s) for r, s in flank] + [(r - virtual, s) for r, s in reversed(flank)]
    ring = []
    for k in range(teeth):
        for h, s in flat:
            r = pitch + h * np.cos(delta)
            t = s / r + TAU * k / teeth
            ring.append((r * np.cos(t), r * np.sin(t), pitch / np.tan(delta) - h * np.sin(delta)))
    ring = np.array(ring)
    cone = pitch / np.sin(delta)
    return skin([ring * (1 - face / cone), ring])
