"""The lining of the roof: white perforated vinyl stretched over bows. On the coupé it comes down over the rear pillars too."""
from scipy.interpolate import RBFInterpolator
from scipy.spatial import Delaunay, cKDTree

from kit import *

GAP = 8, 20             # [e] from the sheet of the roof to the lining: at its edge, and where the bows hold it
PILLARS = 200, 550      # [m] ahead of this and outside of that the windscreen pillars begin, which have covers of their own
SHELF = 962             # [m] just below the parcel shelf of the coupé
TAIL = -1815            # [m] behind the lower edge of its rear window
BOWS = 50, 300          # [c 103] four of them. [e] Where the first is, and how far they are apart. The website draws a seam at each (trimwork.ts)
SAG = 5                 # [e] between two bows
FINE = 46               # from point to point


def sheet(car, node, wanted, material="inner"):
    """The inside of a piece of bodywork, without doubled points. wanted(x, y, z) says which triangles, by their middles."""
    mesh = body_mesh(car, node, materials=(material,))
    points, index = np.unique(np.round(mesh.points, 1), axis=0, return_inverse=True)
    faces = index.reshape(-1)[mesh.faces]
    faces = faces[wanted(*points[faces].mean(1).T)]
    used, faces = np.unique(faces, return_inverse=True)
    return points[used], faces.reshape(-1, 3)


def edges_of(faces):
    """The edges that only one triangle has, in its order."""
    edges = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    _, first, count = np.unique(np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True)
    return edges[first[count == 1]]


def normals_of(points, faces):
    corners = points[faces]
    cross, out = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), np.zeros_like(points)
    for k in range(3):
        np.add.at(out, faces[:, k], cross)
    return unit(out)


def sewn(sheets):
    """Sheets as one: where the edges of two of them meet they share their points."""
    points, faces = np.empty((0, 3)), np.empty((0, 3), int)
    for p, f in sheets:
        index = np.arange(len(p)) + len(points)
        if len(points):
            seam, own = np.unique(edges_of(faces)), np.unique(edges_of(f))
            away, near = cKDTree(points[seam]).query(p[own])
            index[own[away < 6]] = seam[near[away < 6]]
        points, faces = np.vstack([points, p]), np.vstack([faces, index[f]])
    return points, faces[(np.diff(np.sort(faces, axis=1), axis=1) > 0).all(1)]


def height_of(places, points, faces):
    """How high the sheet is at these places, given as x and z. Nothing where there is none."""
    a, b, c = (points[faces[:, k]][:, None] for k in range(3))
    at = places + (.013, .017)      # off the car's middle, where edges are
    def twice(p, q, r):
        return (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])
    flat = [p[..., [0, 2]] for p in (a, b, c)]
    whole = twice(*flat)
    with np.errstate(divide="ignore", invalid="ignore"):
        u, v = twice(flat[1], flat[2], at) / whole, twice(flat[2], flat[0], at) / whole
    high = np.where((u >= 0) & (v >= 0) & (u + v <= 1), u * a[..., 1] + v * b[..., 1] + (1 - u - v) * c[..., 1], np.inf).min(0)
    return np.where(np.isfinite(high), high, np.nan)


def stretched(points, faces):
    """The same sheet with evenly spread points, hung over the bows. The points of its edge stay where they are, and come first."""
    rim = points[np.unique(edges_of(faces))]
    round_ = RBFInterpolator(points[:, [0, 2]], points[:, 1], smoothing=2)
    half = FINE * (np.abs(points[:, 0]).max() // FINE)
    x, z = np.meshgrid(np.arange(-half, half + 1, FINE), np.arange(points[:, 2].min(), points[:, 2].max(), FINE))
    grid = np.stack([x.ravel(), z.ravel()], 1)
    away = cKDTree(rim[:, [0, 2]]).query(grid)[0]
    high = height_of(grid, points, faces)
    kept = np.isfinite(high) & (away > FINE * .55)
    grid, away, high = grid[kept], away[kept], high[kept]
    first, apart = BOWS
    sag = SAG * np.sin(np.pi * ((grid[:, 1] - first) % apart) / apart) * ease((away - 40) / 160)
    p = np.vstack([rim, np.stack([grid[:, 0], np.minimum(round_(grid), high) - sag, grid[:, 1]], 1)])
    f = Delaunay(p[:, [0, 2]]).simplices
    f = f[np.isfinite(height_of(p[f].mean(1)[:, [0, 2]], points, faces))]
    corners = p[f]
    up = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])[:, 1] > 0
    f[up] = f[up][:, ::-1]      # all of them face down into the cabin
    return p, f


def lining(car):
    coupe = "coupe" in car
    ahead, outside = PILLARS
    sheets = [sheet(car, "roof", lambda x, y, z: ~((np.abs(x) > outside) & (z > ahead - (0 if coupe else 45))))]
    if coupe:
        sheets += [sheet(car, f"rear-fender-{side}", lambda x, y, z: (y > 880) & (z < -1000) & (z > TAIL - 60)) for side in ("left", "right")]
    points, faces = stretched(*sewn(sheets))
    inwards = normals_of(points, faces)
    rim = points[np.unique(edges_of(faces))]
    edge, middle = GAP
    away = edge + (middle - edge) * ease(cKDTree(rim).query(points)[0] / 120)
    cloth = Mesh(points + inwards * away[:, None], faces, inwards)
    return {"perforated vinyl": above_shelf(cloth) if coupe else cloth, "black rubber": merge(*(seal(car, window) for window in ("windscreen", "rear-window")))}


def seal(car, window):
    """The rubber round a window as one sees it from inside. It hides the edge of the painted sheet."""
    points, faces = sheet(car, window, lambda x, y, z: np.full(len(x), True), "glass")
    inwards = normals_of(points, faces)
    if (inwards * (np.array([0, 700, -400]) - points)).sum() < 0:       # towards the seats
        faces, inwards = faces[:, ::-1], -inwards
    edges = edges_of(faces)
    rim, edges = np.unique(edges, return_inverse=True)
    edges, points, inwards = edges.reshape(-1, 2), points[rim], inwards[rim]
    middle = np.zeros_like(points)      # which way the glass is
    for k in range(2):
        np.add.at(middle, edges[:, k], unit(np.cross(inwards[edges[:, k]], points[edges[:, 1]] - points[edges[:, 0]])))
    middle = unit(middle)
    rows = [points + middle * along + inwards * high for along, high in ((20, .5), (17, 5), (3, 15), (-5, 25))]
    n, (i, j) = len(points), edges.T
    strips = [face for k in range(len(rows) - 1) for face in (np.stack([i + k * n, i + (k + 1) * n, j + (k + 1) * n], 1), np.stack([i + k * n, j + (k + 1) * n, j + k * n], 1))]
    return Mesh(np.vstack(rows), np.vstack(strips))


def above_shelf(mesh):
    """What is above the parcel shelf and ahead of the end of the rear window."""
    import trimesh
    whole = trimesh.Trimesh(mesh.points, mesh.faces, process=False)
    whole = trimesh.intersections.slice_mesh_plane(whole, (0, 1, 0), (0, SHELF, 0))
    whole = trimesh.intersections.slice_mesh_plane(whole, (0, 0, 1), (0, 0, TAIL))
    return Mesh(whole.vertices, whole.faces)


def parts():
    for car, versions in (("1974-gxl-saloon", (L74, GXL)), ("1975-gt-coupe", (GT75, SP79)), ("1981-ghia-saloon", (L81, GHIA, GHIAS)), ("1983-gt-coupe", (GT81, SP81, SP5))):
        yield Part("headliner-" + car.split("-")[0], versions, "Headliner", "Tapizado de techo", lambda car=car: lining(car), id="headliner", crease=60, catalogue=[(103, 7)],
                   source="The inside of the measured roof. White, since the catalogue has one number for each body and no colours; perforated as in test-SP5-07.")
