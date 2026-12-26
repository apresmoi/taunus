"""Small helpers to build solids. Sizes are in millimetres, in the engine's frame (see kinematics.py).

Every size of a part comes from dimensions.json. The plain numbers left in the scripts only say how far a cutting tool
sticks out of what it cuts, how deep a shape reaches into its neighbour, or into how many steps a curve is divided.
"""
import cadquery as cq
import numpy as np

V = cq.Vector
SKIN = 1.0  # how far a cutting tool sticks out of the solid it cuts


def cylinder(radius, z0, z1, x=0.0, y=0.0):
    """Along the engine."""
    return cq.Solid.makeCylinder(radius, z1 - z0, V(x, y, z0), V(0, 0, 1))


def rod(radius, start, end):
    """A round bar between two points."""
    start, end = np.asarray(start, float), np.asarray(end, float)
    return cq.Solid.makeCylinder(radius, float(np.linalg.norm(end - start)), V(*start), V(*(end - start)))


def cone(r0, r1, start, end):
    start, end = np.asarray(start, float), np.asarray(end, float)
    return cq.Solid.makeCone(r0, r1, float(np.linalg.norm(end - start)), V(*start), V(*(end - start)))


def ball(radius, centre):
    return cq.Solid.makeSphere(radius, V(*centre), V(0, 0, 1), -90, 90, 360)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def polygon(points):
    return cq.Wire.makePolygon([V(*map(float, p), *([0] * (3 - len(p)))) for p in points], close=True)


def prism(points, z0, z1):
    """An outline in the x-y plane, given depth along the engine."""
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(polygon([(x, y, z0) for x, y in points])), V(0, 0, z1 - z0))


def turned(profile, angle=360):
    """A profile of (radius, height) points, turned about the y axis."""
    face = cq.Face.makeFromWires(polygon([(r, y, 0) for r, y in profile]))
    return cq.Solid.revolve(face, angle, V(0, 0, 0), V(0, 1, 0))


def mirrored(half):
    """Points of the right half of an outline, from bottom to top, completed with their mirror image."""
    return [*half, *[(-x, y) for x, y in reversed(half) if abs(x) > 1e-9]]


def arc(centre, radius, start, end, steps):
    """Points along an arc, angles in degrees."""
    a = np.radians(np.linspace(start, end, steps))
    return [(centre[0] + radius * np.cos(t), centre[1] + radius * np.sin(t)) for t in a]


def hull(c0, r0, c1, r1, steps=24):
    """Outline round two circles."""
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float)
    way = np.degrees(np.arctan2(*(c1 - c0)[::-1]))
    side = np.degrees(np.arccos((r0 - r1) / np.hypot(*(c1 - c0))))
    return arc(c0, r0, way + side, way + 360 - side, steps) + arc(c1, r1, way - side, way + side, steps)


def hexagon(across_flats, y0, y1, x=0.0, z=0.0):
    """A hexagon head or nut standing along y."""
    r = across_flats / np.sqrt(3)
    face = cq.Face.makeFromWires(polygon([(x + r * np.cos(a), y0, z + r * np.sin(a)) for a in np.radians(range(0, 360, 60))]))
    return cq.Solid.extrudeLinear(face, V(0, y1 - y0, 0))


def nut(across_flats, z0, z1, x=0.0, y=0.0):
    """A hexagon head or nut standing along the engine."""
    return prism(arc((x, y), across_flats / np.sqrt(3), 0, 300, 6), z0, z1)


def join(*solids):
    solids = [s for group in solids for s in (group if isinstance(group, (list, tuple)) else [group])]
    return solids[0].fuse(*solids[1:]) if len(solids) > 1 else solids[0]


def cut(solid, *tools):
    tools = [t for group in tools for t in (group if isinstance(group, (list, tuple)) else [group])]
    return solid.cut(*tools)


def bevel(solid, size, faces="<Z or >Z"):
    """Breaks the edges of the end faces, where the shape allows it."""
    try:
        return cq.Workplane(obj=solid).faces(faces).edges().chamfer(size).val()
    except Exception:
        return solid


def group(*solids):
    """Several solids that count as one part."""
    return cq.Compound.makeCompound([s for s in solids])
