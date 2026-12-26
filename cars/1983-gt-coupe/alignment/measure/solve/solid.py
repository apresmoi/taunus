"""For the photos of the glossy outside: which features lie on parts that don't mirror (lamps, plates, badges, plastic, tyres, wheels, wrinkled
skirt). Looks up the bodywork model along each photo's lines of sight. Writes sfm/solid.npz: per photo a map, 8 pixels to a cell."""
from pathlib import Path
import numpy as np, trimesh, sys
from trimesh.ray.ray_pyembree import RayMeshIntersector
from cam import load
GOOD = {'trim', 'tyre', 'alloy', 'alloy-dark', 'orange', 'red', 'plate', 'plate-white', 'blue', 'yellow', 'dark'}
def model():
    s = trimesh.load(Path(__file__).resolve().parents[3] / "models/body/taunus-coupe.glb"); V, F, L, names, n = [], [], [], [], 0
    for node in s.graph.nodes_geometry:
        M, g = s.graph[node]; m = s.geometry[g]; mat = m.visual.material.name; V.append(trimesh.transform_points(m.vertices, M)); F.append(m.faces + n); n += len(m.vertices)
        good = (mat in GOOD and not node.startswith(('hood', 'passenger-door-window', 'driver-door-window'))) or node.startswith(('front-panel_1', 'boot-badges', 'exhaust-tip', 'passenger-door-handle', 'driver-door-handle', 'headlamp-right_1', 'headlamp-left_1'))
        bay = node.startswith(('hood', 'engine-bay-edges'))
        L.append(np.full(len(m.faces), 1 if good else 3 if bay else 2)); names.append(node)
    return trimesh.Trimesh(np.vstack(V), np.vstack(F), process=False), np.concatenate(L)
def maps(cams, times, scale=.001):
    mesh, lab = model(); ray = RayMeshIntersector(mesh); out = {}
    x, y = np.meshgrid(np.arange(500) * 8 + 4., np.arange(234) * 8 + 4.); uv = np.stack([x.ravel(), y.ravel()], 1)
    for t in times:
        c = cams[t]; w = c.ray(uv); h = ray.intersects_first(np.tile(c.C * scale, (len(w), 1)), w); m = np.where(h >= 0, lab[np.maximum(h, 0)], 0); m = np.where(m == 3, 1 if t in ('161442', '161443', '161823') else 2, m); out[t] = m.reshape(234, 500).astype(np.uint8)
    return out
if __name__ == '__main__':
    cams = load(sys.argv[1]); T = [t for t in cams if '161442' <= t <= '161522' or t in ('161819', '161823', '162156') or '162510' <= t <= '162531']
    m = maps(cams, T, float(sys.argv[2]) if len(sys.argv) > 2 else 1.); np.savez('sfm/solid.npz', **m); print({t: ((v == 1).mean().round(2), (v == 2).mean().round(2)) for t, v in m.items()})
