"""Small turned parts and bent tubes. Work in millimetres until export."""
import numpy as np
import trimesh as tm
from scipy.interpolate import CubicSpline

from measurements import X, Y, Z, unit


def basis(axis, across=X):
    z = unit(axis)
    if abs(z @ across) > .99:
        across = Y if abs(z @ Y) < .99 else Z
    y = unit(np.cross(z, across))
    return np.stack([np.cross(y, z), y, z])


def skin(rings, closed=False):
    m, n = rings.shape[:2]
    i = np.arange(m*n).reshape(m, n)
    j = np.roll(i, -1, axis=1)
    a, b = (v.ravel() if closed else v[:-1].ravel() for v in (i, j))
    c, d = (v + n for v in (a, b))
    faces = np.vstack([np.c_[a, b, c], np.c_[c, b, d]]) % (m*n)
    if not closed:
        k = np.arange(1, n-1)
        cap = np.c_[k*0, k, k+1]
        faces = np.vstack([faces, cap[:, ::-1], cap + (m-1)*n])
    return tm.Trimesh(rings.reshape(-1, 3), faces, process=False)


def circle(n):
    t = np.arange(n) * (2*np.pi/n)
    return np.c_[np.cos(t), np.sin(t)]


def turned(at, axis, profile, n=24, oval=1, across=X, closed=False):
    x, y, z = basis(axis, across)
    rim = circle(n) @ [x, y * oval]
    return skin(np.array([at + z*h + r*rim for h, r in profile]), closed)


def rod(a, b, r, n=16):
    v = np.subtract(b, a)
    return turned(a, v, [(0, r), (np.linalg.norm(v), r)], n)


def box(at, size, axes=np.eye(3)):
    m = tm.creation.box(size)
    m.vertices = m.vertices @ axes + at
    return m


def curve(points, steps=5):
    p = np.array(points)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return CubicSpline(s, p, bc_type="natural")(np.r_[np.linspace(s[:-1], s[1:], steps, endpoint=False).T.ravel(), s[-1]])


def length(path):
    return np.linalg.norm(np.diff(path, axis=0), axis=1).sum()


def tube(path, r, n=14):
    p = np.array(path)
    tangents = np.diff(p, axis=0)
    tangents /= np.linalg.norm(tangents, axis=1)[:, None]
    x = basis(tangents[0])[0]
    rings = []
    for v in np.vstack([tangents[0], tangents[:-1]+tangents[1:], tangents[-1]]):
        y = unit(np.cross(v, x))
        x = np.cross(y, unit(v))
        rings.append([x, y])
    return skin(p[:, None, :] + r * (circle(n) @ np.array(rings)))


def bends(points, radii):
    """Same circular pipe bends as systems/shapes.py, without loading CadQuery."""
    p = np.array(points)
    path = [p[0]]
    for a, b, c, r in zip(p, p[1:], p[2:], radii):
        u, v = unit(a-b), unit(c-b)
        angle = np.arccos(np.clip(-u@v, -1, 1))
        reach = min(r*np.tan(angle/2), .49*np.linalg.norm(a-b), .49*np.linalg.norm(c-b))
        centre = b + (u+v)*reach/(1+u@v)
        for t in np.linspace(0, 1, max(3, int(np.ceil(np.degrees(angle)/7))+1)):
            path.append(centre + ((b+reach*u-centre)*np.sin(angle*(1-t)) +
                                  (b+reach*v-centre)*np.sin(angle*t))/np.sin(angle))
    return np.array([*path, p[-1]])
