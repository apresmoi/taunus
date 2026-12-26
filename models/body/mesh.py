"""Mesh building: panels cut from the shell with folded edges, and the simple solids the fittings are made from.

A Part collects triangles by material, always with exact normals. Panels are triangulated in a flat map of the
surface (constrained Delaunay) and refined where the surface bends, so flat areas stay cheap and creases crisp.
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import shell as S

MIRROR = np.array([-1., 1., 1.])


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


class Part:
    """Triangles of one node, by material: {material: [(points, normals, triangles), ...]}."""

    def __init__(self):
        self.faces = {}

    def add(self, material, points, normals, triangles):
        if len(triangles):
            self.faces.setdefault(material, []).append(
                (np.asarray(points, float), unit(normals), np.asarray(triangles, int)))
        return self

    def extend(self, other, mirror=False):
        for material, blocks in other.faces.items():
            for p, n, t in blocks:
                self.add(material, p * MIRROR if mirror else p, n * MIRROR if mirror else n, t[:, ::-1] if mirror else t)
        return self

    def mirrored(self):
        return Part().extend(self, True)

    def both(self):
        """The part together with its twin on the passenger's side."""
        return Part().extend(self).extend(self, True)

    def moved(self, turn=np.eye(3), shift=(0, 0, 0)):
        out = Part()
        for material, blocks in self.faces.items():
            for p, n, t in blocks:
                out.add(material, p @ np.asarray(turn).T + shift, n @ np.asarray(turn).T, t)
        return out

    def count(self):
        return sum(len(t) for blocks in self.faces.values() for _, _, t in blocks)

    def points(self):
        return np.vstack([p for blocks in self.faces.values() for p, _, _ in blocks])

    # --- solids -------------------------------------------------------------------------------------------
    def soup(self, material, points, faces, smooth=35):
        """Faces given by corner numbers; edges sharper than `smooth` degrees stay sharp."""
        points = np.asarray(points, float)
        tri = np.array([(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)], int)
        a, b, c = points[tri[:, 0]], points[tri[:, 1]], points[tri[:, 2]]
        n = np.cross(b - a, c - a)
        keep = np.linalg.norm(n, axis=1) > 1e-12
        tri, n = tri[keep], n[keep]
        flat, key = unit(n), {}
        merged = np.array([key.setdefault(tuple(np.round(p, 6)), len(key)) for p in points])
        around = [[] for _ in key]
        for i, t in enumerate(tri):
            for v in t:
                around[merged[v]].append(i)
        limit = math.cos(math.radians(smooth))
        out_n = np.zeros((len(tri), 3, 3))
        for i, t in enumerate(tri):
            for k, v in enumerate(t):
                near = around[merged[v]]
                near = [j for j in near if flat[j] @ flat[i] > limit]
                out_n[i, k] = n[near].sum(0)
        self.add(material, points[tri].reshape(-1, 3), out_n.reshape(-1, 3), np.arange(len(tri) * 3).reshape(-1, 3))
        return self

    def loft(self, material, rings, closed=True, caps=False, smooth=35):
        """Skin over a list of rings with the same number of points."""
        rings = [np.asarray(r, float) for r in rings]
        m, pts = len(rings[0]), np.vstack(rings)
        faces = []
        for i in range(len(rings) - 1):
            for j in range(m if closed else m - 1):
                k = (j + 1) % m
                faces.append((i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j))
        if caps:
            faces.append(tuple(range(m))[::-1])
            faces.append(tuple((len(rings) - 1) * m + j for j in range(m)))
        return self.soup(material, pts, faces, smooth)

    def sweep(self, material, profile, path, out, closed=True, caps=True, smooth=35, scale=None):
        """Carry a profile [(across, outward)] along a path; `out` is the outward direction at each point."""
        path, out = np.asarray(path, float), unit(out)
        t = unit(np.gradient(path, axis=0))
        across = unit(np.cross(out, t))
        out = np.cross(t, across)
        scale = np.ones(len(path)) if scale is None else np.asarray(scale, float)
        profile = np.asarray(profile, float)
        rings = [p + s * (profile[:, :1] * a + profile[:, 1:] * o) for p, a, o, s in zip(path, across, out, scale)]
        return self.loft(material, rings, closed, caps and closed, smooth)

    def tube(self, material, path, radius, sides=8, caps=True):
        path = np.asarray(path, float)
        t = unit(np.gradient(path, axis=0))
        ref = np.array([0, 1., 0]) if abs(t[:, 1]).max() < .9 else np.array([1., 0, 0])
        u = unit(np.cross(t, ref))
        v = np.cross(t, u)
        a = np.arange(sides) * 2 * np.pi / sides
        radius = np.broadcast_to(radius, len(path))
        rings = [p + r * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) for p, r, x, y in zip(path, radius, u, v)]
        return self.loft(material, rings, True, caps, 50)

    def lathe(self, material, profile, sides=32, centre=(0, 0, 0), axis=(1, 0, 0), smooth=30):
        """Turn a profile [(radius, along)] about an axis."""
        axis = unit(axis)
        ref = np.array([0, 1., 0]) if abs(axis[1]) < .9 else np.array([0, 0, 1.])
        u = unit(np.cross(ref, axis))
        v = np.cross(axis, u)
        a = np.arange(sides) * 2 * np.pi / sides
        ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v
        return self.loft(material, [np.asarray(centre) + r * ring + h * axis for r, h in profile], True, False, smooth)

    def block(self, material, low, high, bevel=0, turn=np.eye(3), at=(0, 0, 0), smooth=50, steps=2):
        """A box with rounded edges."""
        low, high = np.asarray(low, float), np.asarray(high, float)
        bevel = min(bevel, (high - low).min() * .49)
        c, h = (low + high) / 2, (high - low) / 2 - bevel
        a = np.linspace(0, np.pi / 2, steps + 1) if bevel else np.array([np.pi / 4])
        rows = np.r_[-a[::-1], a] if bevel else np.array([-1., 1.])
        rings = []
        for b in rows:
            ring = []
            for q in range(4):
                for t in (a if bevel else [0]):
                    ang = q * np.pi / 2 + t
                    sx, sz = (1 if q in (0, 3) else -1), (1 if q in (0, 1) else -1)
                    if bevel:
                        ring.append((sx * h[0] + bevel * math.cos(ang) * math.cos(b), math.copysign(h[1], b) + bevel * math.sin(b),
                                     sz * h[2] + bevel * math.sin(ang) * math.cos(b)))
                    else:
                        ring.append((sx * h[0], b * h[1], sz * h[2]))
            rings.append((np.array(ring) + c) @ np.asarray(turn).T + at)
        return self.loft(material, [r[::-1] for r in rings], True, True, smooth)


    def bar(self, material, path, out, section, caps=True, smooth=35):
        """A section [(outward, height)] carried along a level path [(x, z)]; `out` is its outward direction (x, z)."""
        rings = [np.stack([np.full(len(section), x) + o[0] * np.array([s[0] for s in section]), [s[1] for s in section],
                           np.full(len(section), z) + o[1] * np.array([s[0] for s in section])], 1) for (x, z), o in zip(path, out)]
        return self.loft(material, rings, True, caps, smooth)

    def extrude(self, material, outline, low, high, frame, bevel=0, smooth=35, steps=2):
        """Pull a convex outline [(a, b)] from `low` to `high`; frame(a, b, h) places a point. Both ends are bevelled."""
        outline = np.asarray(outline, float)
        # Offset the sides in parallel. Scaling the polygon pinches a radius at the end of a long strip.
        t = unit(np.roll(outline, -1, 0) - outline)
        inward = np.stack([-t[:, 1], t[:, 0]], 1)
        inward *= np.sign(((outline.mean(0) - outline) * inward).sum())
        prev = np.roll(inward, 1, 0)
        offset = (inward + prev) / np.maximum(.5, 1 + (inward * prev).sum(1, keepdims=True))
        rows = []
        for i in range(steps + 1):
            t = i / steps * np.pi / 2
            rows.append((low + bevel * (1 - math.sin(t)), bevel * (1 - math.cos(t))) if bevel else (low, 0))
        rows = rows[::-1] if bevel else rows[:1]
        rows += [(high + low - h, cut) for h, cut in rows[::-1]]
        rings = []
        for h, cut in rows:
            q = outline + cut * offset
            rings.append(np.array([frame(a, b, h) for a, b in q]))
        face = rings[-1] - rings[-1].mean(0)
        if np.cross(face, np.roll(face, -1, 0)).sum(0) @ (rings[-1] - rings[0]).mean(0) < 0:
            rings = [r[::-1] for r in rings]
        return self.loft(material, rings, True, True, max(52, smooth))

    def dome(self, material, outline, place, lift=0., bulge=.006, rings=(1, .95, .8, .55, .28), skirt=.008, power=2.4):
        """A lens: place(uv) gives points and normals of the base; it rises to `bulge` in the middle, evenly over its
        whole face and not only towards one point."""
        outline = np.asarray(outline, float)
        low, high = outline.min(0), outline.max(0)
        mid, half = (low + high) / 2, (high - low) / 2

        def at(uv):
            q = np.minimum(np.abs((uv - mid) / half), 1)
            p, n = place(uv)
            return p + n * (lift + bulge * ((1 - q ** power).prod(1)))[:, None], n
        rows, normals, e = [], [], 1e-4
        for t in (*rings, 0):
            uv = mid + (outline - mid) * t
            p, n = at(uv)
            m = np.cross(at(uv + [e, 0])[0] - at(uv - [e, 0])[0], at(uv + [0, e])[0] - at(uv - [0, e])[0])
            rows.append(p)
            normals.append(unit(m * np.sign((m * n).sum(1))[:, None]))
        count, tri = len(outline), []
        for i in range(len(rows) - 1):
            for j in range(count):
                k = (j + 1) % count
                a, b, c, d = i * count + j, i * count + k, (i + 1) * count + k, (i + 1) * count + j
                tri += [(a, b, c), (a, c, d)] if i < len(rows) - 2 else [(a, b, c)]
        p, n, tri = np.vstack(rows), np.vstack(normals), np.array(tri)
        g = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
        flip = (g * n[tri].sum(1)).sum(1) < 0
        tri[flip] = tri[flip][:, ::-1]
        self.add(material, p, n, tri)
        if skirt:
            base, n = place(outline)
            self.loft(material, [base + n * (lift - skirt), rows[0]], True, False, 60)
        return self


# --- flat maps of the shell -------------------------------------------------------------------------------
class Chart:
    """A map (u, v) -> point on a surface and back. `scale` turns u and v into rough metres so that triangles come out even."""

    def __init__(self, fn, inverse, scale=(1, 1), normal=None, field=S.inside):
        self.fn, self.inverse, self.scale, self.field = fn, inverse, np.asarray(scale, float), None if normal else field
        self.normal = normal or (lambda p: S.normal(p, field))

    def at(self, uv):
        uv = np.asarray(uv, float) / self.scale
        return self.fn(uv[:, 0], uv[:, 1])

    def locate(self, points):
        return np.stack(self.inverse(np.asarray(points, float)), 1) * self.scale


# The body bends little along the car and much around it, so the maps squeeze its length: triangles come out long.
SQUEEZE = .45


def side_chart(squeeze=SQUEEZE, field=S.inside):
    def fn(z, y):
        return S.hit(np.stack([np.full_like(z, 1.2), y, z], -1), (-1, 0, 0), 0, 1.19, field)
    return Chart(fn, lambda p: (p[:, 2], p[:, 1]), (squeeze, 1), field=field)


def top_chart(squeeze=1):
    return Chart(S.from_top, lambda p: (p[:, 0], p[:, 2]), (squeeze, 1))


def front_chart(squeeze=SQUEEZE):
    return Chart(S.from_front, lambda p: (p[:, 0], p[:, 1]), (squeeze, 1))


def back_chart(squeeze=SQUEEZE):
    return Chart(S.from_back, lambda p: (p[:, 0], p[:, 1]), (squeeze, 1))


def wrap_chart(axis, ends, radius=.32, fan=2.5, squeeze=SQUEEZE, field=S.inside):
    """Rays leaving a line inside the car at every angle (0 towards the side, 90 degrees up). Past the `ends` of the
    line they fan out forwards and backwards, so the map also covers the corners of the car. `field` may be another
    surface than the shell itself, such as a lens that stands proud of it."""
    ax, ay = axis

    def fn(s, a):
        base = np.clip(s, *ends)
        o = np.stack([np.full_like(s, ax), np.full_like(s, ay), base], -1)
        d = unit(np.stack([np.cos(a), np.sin(a), (s - base) * fan], -1))
        return S.hit(o + 1.6 * d, -d, 0, 1.55, field)

    def inverse(p):
        base = np.clip(p[:, 2], *ends)
        r = np.hypot(p[:, 0] - ax, p[:, 1] - ay)
        return base + (p[:, 2] - base) / (r * fan), np.arctan2(p[:, 1] - ay, p[:, 0] - ax)
    return Chart(fn, inverse, (squeeze, radius), field=field)


# --- outlines ---------------------------------------------------------------------------------------------
class Edge:
    """How a stretch of a panel's outline ends. gap: distance to the outline; round: edge radius; deep: height of the
    folded edge; lip: width of the flange behind it. A weld has none of these: the next panel continues the skin."""

    def __init__(self, gap=.0022, round=.0018, deep=.014, lip=.010):
        self.gap, self.round, self.deep, self.lip = gap, round, deep, lip


SHUT = Edge()
WELD = Edge(0, 0, 0, 0)


def resample(p, step, bend=9, least=.0015):
    """Points along a polyline about `step` apart, closer where it bends but never closer than `least`."""
    p = np.asarray(p, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    fine = np.linspace(0, d[-1], max(3, int(d[-1] / .0015) + 1))
    q = np.stack([np.interp(fine, d, p[:, k]) for k in range(p.shape[1])], 1)
    k = max(1, len(q) // 200)
    t = unit(np.gradient(q, axis=0))
    turn = np.r_[0, np.degrees(np.arccos(np.clip((t[1:] * t[:-1]).sum(1), -1, 1)))]
    if k > 1:
        turn = np.convolve(turn, np.ones(k) / k, "same")
    along = np.gradient(fine)
    cost = np.cumsum(np.minimum(along / step + turn / bend, along / least))
    cost -= cost[0]
    n = max(1, int(math.ceil(cost[-1] - .2)))
    at = np.interp(np.linspace(0, cost[-1], n + 1), cost, fine)
    return np.stack([np.interp(at, fine, q[:, k]) for k in range(p.shape[1])], 1)


def rounded(points, radius, steps=5):
    """Closed polygon (2D or 3D corners) with its corners rounded; radius may be a list."""
    pts = np.asarray(points, float)
    n = len(pts)
    radius = np.broadcast_to(radius, n)
    out = []
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        u, v = unit(a - b), unit(c - b)
        half = math.acos(np.clip(u @ v, -1, 1)) / 2
        if radius[i] <= 0 or half > 1.55:
            out.append(b[None])
            continue
        cut = min(radius[i] / math.tan(half), .49 * min(np.linalg.norm(a - b), np.linalg.norm(c - b)))
        r = cut * math.tan(half)
        mid = b + unit(u + v) * (r / math.sin(half))
        s, e = b + u * cut - mid, b + v * cut - mid
        ang = math.acos(np.clip(unit(s) @ unit(e), -1, 1))
        t = np.linspace(0, 1, steps + 1)[:, None]
        out.append(mid + (np.sin((1 - t) * ang) * s + np.sin(t * ang) * e) / math.sin(ang))
    return np.vstack(out)


def _inside(points, loops):
    """Even-odd test against a set of closed loops."""
    c = np.zeros(len(points), bool)
    x, y = points[:, 0:1], points[:, 1:2]
    for loop in loops:
        a, b = loop, np.roll(loop, -1, 0)
        cross = (a[:, 1] > y) != (b[:, 1] > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            at = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
        c ^= (np.sum(cross & (x < at), 1) % 2).astype(bool)
    return c


def _crosses(a, b, c, d):
    """Which segments a[i]-b[i] cross any segment c-d (2D)."""
    out = np.zeros(len(a), bool)
    s = d - c
    for i in range(len(a)):
        r, q = b[i] - a[i], c - a[i]
        k = r[0] * s[:, 1] - r[1] * s[:, 0]
        k = np.where(np.abs(k) < 1e-15, 1e-15, k)
        t, u = (q[:, 0] * s[:, 1] - q[:, 1] * s[:, 0]) / k, (q[:, 0] * r[1] - q[:, 1] * r[0]) / k
        out[i] = np.any((t > -.02) & (t < 1.02) & (u > -.02) & (u < 1.02))
    return out


def _triangulate(points, loops, lines=()):
    """loops: point numbers along the closed outlines. lines: point numbers along features the edges must follow."""
    edges = [(int(a), int(b)) for loop in loops for a, b in zip(loop, np.roll(loop, -1))]
    edges += [(int(a), int(b)) for line in lines for a, b in zip(line, line[1:])]
    v, _, f, src, _, _ = delaunay_2d_cdt([Vector(p) for p in points], edges, [], 0, 1e-7, True)
    if len(v) != len(points):
        raise ValueError(f"outline crosses itself ({len(points)} points became {len(v)})")
    back = np.array([s[0] for s in src])
    tri = back[np.array([t[:] for t in f], int)]
    mid = points[tri].mean(1)
    tri = tri[_inside(mid, [points[loop] for loop in loops])]
    a, b, c = points[tri[:, 0]], points[tri[:, 1]], points[tri[:, 2]]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    return tri[np.abs(area) > 1e-10]


def outline(chart, segments, step=.022, bend=9):
    """Join segments [(points on the surface, Edge)] into one closed outline. Returns points, tangents' edges."""
    pts, edges = [], []
    for points, edge in segments:
        q = resample(points, step, bend, least=max(.0015, 1.3 * (edge.gap + edge.round)))
        pts.append(q[:-1])
        edges += [edge] * (len(q) - 1)
    return np.vstack(pts), edges


def _inset(chart, pts, edges, sign):
    """Move an outline inwards by each edge's gap and radius, along the surface. Returns points, normals, outward."""
    n = chart.normal(pts)
    nxt = unit(np.roll(pts, -1, 0) - pts)
    out_next = unit(np.cross(nxt, n)) * sign
    out_prev = np.roll(out_next, 1, 0)
    d = np.array([e.gap + e.round for e in edges])
    d_prev = np.roll(d, 1)
    move = np.zeros_like(pts)
    outward = np.zeros_like(pts)
    for i in range(len(pts)):
        a, b = out_prev[i], out_next[i]
        dot = a @ b
        if dot > .985:
            move[i] = -unit(a + b) * (d[i] + d_prev[i]) / 2
            outward[i] = unit(a + b)
        else:
            det = 1 - dot * dot
            det = max(det, .05)
            x, y = (d_prev[i] - dot * d[i]) / det, (d[i] - dot * d_prev[i]) / det
            move[i] = -(x * a + y * b)
            outward[i] = (a + b) / max(.5, 1 + dot)       # keeps the folded edge parallel around corners
    q = pts + move
    for _ in range(2):                                    # back onto the surface
        m = chart.normal(q)
        if chart.field is not None:
            f, g = chart.field(q), chart.field(q + m * 1e-4)
            q = q - m * (f / ((g - f) / 1e-4 - 1e-9))[:, None]
        else:
            q = chart.at(chart.locate(q))
    return q, chart.normal(q), outward


def _facing(chart, pts):
    """+1 when the outline runs anticlockwise seen from outside, else -1."""
    flat, n = chart.locate(pts), chart.normal(pts[:1])
    area = np.sum(flat[:, 0] * np.roll(flat[:, 1], -1) - np.roll(flat[:, 0], -1) * flat[:, 1])
    e = 1e-4
    p0 = chart.at(flat[:1])
    turn = np.cross(chart.at(flat[:1] + [e, 0]) - p0, chart.at(flat[:1] + [0, e]) - p0)[0] @ n[0]
    return math.copysign(1, area) * math.copysign(1, turn)


def seat(part, material, chart, segments, rows, step=.03):
    """The frame a door or lid closes on: strips that follow its outline. rows: [(inwards from the outline, depth below
    the skin), ...], from the outside in. Returns the last row."""
    pts, edges = outline(chart, [(p, WELD) for p, _ in segments], step)
    sign = _facing(chart, pts)
    rings = []
    for inwards, depth in rows:
        q, n, _ = _inset(chart, pts, [Edge(inwards, 0, 0, 0)] * len(pts), sign)
        rings.append(q - n * depth)
    part.loft(material, rings[::-1] if sign > 0 else rings, True, False, 40)
    return rings[-1]


def panel(part, material, chart, loops, step=.030, bend=7, back=None, back_material=None, back_step=.09, finest=.004, lines=(), along=.030, cuts=(), corner=9, debug=None, back_points=None):
    """Cut a panel out of the surface.

    loops: [outer, hole, ...], each a list of (points, Edge) segments. back: depth of an inner skin that closes the
    panel (a door is `back` thick), or None for a single sheet with folded edges. lines: curves on the surface that
    the triangles follow, such as both edges of a crease. cuts: more holes, in the outer skin only. corner: degrees of
    turn between two points of an outline. back_points: additional positions on the skin to follow on the inside.
    """
    rims, uv, index, start = [], [], [], 0
    for k, segments in enumerate([*loops, *cuts]):
        pts, edges = outline(chart, segments, bend=corner)
        sign = _facing(chart, pts) * (1 if k == 0 else -1)
        q, qn, outward = _inset(chart, pts, edges, sign)
        quv = chart.locate(q)
        rims.append((q, qn, outward, edges, sign * (1 if k == 0 else -1)))
        uv.append(quv)
        index.append(np.arange(start, start + len(quv)))
        start += len(quv)
    rim = np.vstack(uv)
    if debug is not None:
        debug.append((uv, rims))
    outer = uv[0]
    lo, hi = outer.min(0), outer.max(0)

    kept_lines, feature = [], []
    taken = np.zeros((0, 2))                               # inner points keep away from the outline and from features
    walls_a, walls_b = rim, np.vstack([np.roll(u, -1, 0) for u in uv])
    count = start
    for line in lines:
        round_ = np.linalg.norm(line[0] - line[-1]) < .003
        q = chart.locate(resample(line, along, 12 if round_ else 25))
        if np.linalg.norm(q[0] - q[-1]) < .003:            # a ring: leave its last stretch open
            q = q[:-1]
        ok = _inside(q, uv)
        for other, gap in ((rim, .0035), (taken, .0025)):
            if len(other) and ok.any():
                ok[ok] = np.array([((other - w) ** 2).sum(1).min() for w in q[ok]]) > gap ** 2
        joined = ok[:-1] & ok[1:]
        if joined.any():
            joined[joined] = ~_crosses(q[:-1][joined], q[1:][joined], walls_a, walls_b)
        for run in np.split(np.arange(len(q)), np.where(~joined)[0] + 1):
            if len(run) > 1:
                kept_lines.append(np.arange(count, count + len(run)))
                count += len(run)
                feature.append(q[run])
                taken = np.vstack([taken, np.linspace(q[run][:-1], q[run][1:], 5).reshape(-1, 2)])
                walls_a, walls_b = np.vstack([walls_a, q[run][:-1]]), np.vstack([walls_b, q[run][1:]])
    feature = np.vstack(feature) if feature else np.zeros((0, 2))
    clear = np.vstack([rim, taken])

    def fill(spacing, clear=clear):
        nx, ny = max(1, int((hi[0] - lo[0]) / spacing)), max(1, int((hi[1] - lo[1]) / (spacing * .87)))
        gx, gy = np.meshgrid(np.arange(nx + 1), np.arange(ny + 1), indexing="ij")
        g = np.stack([lo[0] + (gx + .5 * (gy % 2)) * (hi[0] - lo[0]) / nx, lo[1] + gy * (hi[1] - lo[1]) / ny], -1).reshape(-1, 2)
        g = g[_inside(g, uv)]
        if len(g):
            near = np.array([((clear - p) ** 2).sum(1).min() for p in g])
            g = g[near > (spacing * .5) ** 2]
        return g

    pts2 = np.vstack([rim, feature, fill(step)])
    p = chart.at(pts2)
    n = chart.normal(p)
    for _ in range(5):
        tri = _triangulate(pts2, index, kept_lines)
        e = np.unique(np.sort(np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1), axis=0)
        length = np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1)
        angle = np.degrees(np.arccos(np.clip((n[e[:, 0]] * n[e[:, 1]]).sum(1), -1, 1)))
        on_rim = (e < len(rim) + len(feature)).all(1)
        split = (angle > bend) & (length > finest) & ~on_rim
        if not split.any():
            break
        new = pts2[e[split]].mean(1)
        # thin out points that crowd each other
        order, kept = np.argsort(-angle[split]), []
        size = length[split] * .33
        cells = {}
        for i in order:
            key = tuple((new[i] // .02).astype(int))
            near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in cells.get((key[0] + dx, key[1] + dy), ())]
            if all(np.hypot(*(new[i] - new[j])) > size[i] for j in near):
                kept.append(i)
                cells.setdefault(key, []).append(i)
        more = chart.at(new[kept])
        pts2, p, n = np.vstack([pts2, new[kept]]), np.vstack([p, more]), np.vstack([n, chart.normal(more)])
    tri = _triangulate(pts2, index, kept_lines)
    p[:len(rim)] = np.vstack([r[0] for r in rims])
    n[:len(rim)] = np.vstack([r[1] for r in rims])
    g = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
    flip = (g * n[tri].sum(1)).sum(1) < 0
    tri[flip] = tri[flip][:, ::-1]
    part.add(material, p, n, tri)

    ends = [_fold(part, material, q, qn, outward, edges, back if k < len(loops) else None) for k, (q, qn, outward, edges, _) in enumerate(rims)]
    if back is not None:
        uv, index = uv[:len(loops)], index[:len(loops)]
        rim = np.vstack(uv)
        pts3 = np.vstack([rim, fill(back_step, rim)])
        if back_points is not None:
            pts3 = np.vstack([pts3, chart.locate(back_points)])
        tri = _triangulate(pts3, index)
        p = chart.at(pts3)
        n = chart.normal(p)
        depth = back(p) if callable(back) else np.full(len(p), back)
        inside = p - n * depth[:, None]
        if callable(back):
            # The pressed ribs change the slope of the inner skin. Only the tangential gradient contributes.
            grad = np.stack([(back(p + d) - back(p - d)) / .002 for d in np.eye(3) * .001], 1)
            n = unit(n + grad - n * (n * grad).sum(1, keepdims=True))
        p = inside
        p[:len(rim)] = np.vstack(ends[:len(loops)])
        g = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
        flip = (g * n[tri].sum(1)).sum(1) > 0
        tri[flip] = tri[flip][:, ::-1]
        part.add(back_material or material, p, -n, tri)
    return part


def _fold(part, material, q, n, out, edges, back):
    """The folded edge around an outline: a quarter round, a wall and a flange. Returns the innermost ring."""
    r = np.array([max(a.round, b.round) for a, b in zip(edges, np.roll(edges, 1))])[:, None]
    deep = np.array([max(a.deep, b.deep) for a, b in zip(edges, np.roll(edges, 1))])[:, None]
    lip = np.array([max(a.lip, b.lip) for a, b in zip(edges, np.roll(edges, 1))])[:, None]
    if back is not None:
        deep = np.maximum((back(q) if callable(back) else np.full(len(q), back))[:, None] - r, .002)
    side = unit(out)
    rings, normals = [q], [n]
    for a in (45, 90):
        a = math.radians(a)
        rings.append(q + out * r * math.sin(a) - n * r * (1 - math.cos(a)))
        normals.append(n * math.cos(a) + side * math.sin(a))
    wall = rings[-1] - n * deep
    # The rolled part is painted. Deeper into a shut line the return is in shadow.
    blocks = [(rings, normals, False), ([rings[-1], wall], [side, side], True)]
    flange = wall - out * lip
    blocks.append(([wall, flange], [-n, -n], True))
    m = len(q)
    live = np.array([e.round > 0 or e.deep > 0 for e in edges])
    shut = np.array([material == "paint" and e.gap > 0 for e in edges])
    for rs, ns, inside in blocks:
        tri = []
        for i in range(len(rs) - 1):
            for j in range(m):
                if live[j]:
                    k = (j + 1) % m
                    a, b, c, d = i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j
                    tri += [(a, b, c), (a, c, d)]
        p, nn = np.vstack(rs), np.vstack(ns)
        tri = np.array(tri, int).reshape(-1, 3)
        g = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
        keep = np.linalg.norm(g, axis=1) > 1e-11
        tri, g = tri[keep], g[keep]
        flip = (g * nn[tri].sum(1)).sum(1) < 0
        tri[flip] = tri[flip][:, ::-1]
        if inside and shut.any():
            dark = np.repeat(shut[live], 2)[keep]
            part.add("inner", p, nn, tri[dark])
            part.add(material, p, nn, tri[~dark])
        else:
            part.add(material, p, nn, tri)
    return flange
