"""How the real oil pan lies against the pan of the engine model, both in the engine's own frame: my points on it, along the line of sight."""
import json, numpy as np, trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
import engfit
from cam import HERE, ROOT, load
G = ROOT / 'models/engine/engine.glb'; E = json.load(open(ROOT / 'models/engine/engine.json')); fr = E['motion']['frame']; Ao = np.array([fr['x'], fr['y'], fr['z']]).T; Oo = np.array(fr['origin']) * 1000
s = trimesh.load(G); names = [n for n in s.graph.nodes_geometry if 'pan' in n or 'sump' in n]; print('nodes', names)
V, F, k = [], [], 0
for n in names:
    if 'gasket' in n or 'bolt' in n: continue
    M, g = s.graph[n]; m = s.geometry[g]; V.append((trimesh.transform_points(m.vertices, M) * 1000 - Oo) @ Ao); F.append(m.faces + k); k += len(m.vertices)
mesh = trimesh.Trimesh(np.vstack(V), np.vstack(F), process=False); print('model pan: lowest', mesh.bounds.round(0).tolist())
cams = load(); P, _ = engfit.places(cams, skip=('pulley',)); o, A, _, _ = engfit.fit(P); z = np.load(HERE / 'cameras/pan-points.npz'); X = (z['X'] - o) @ A; C = np.array([(cams[t].C - o) @ A for t in z['seen_by']])
near = (np.abs(X[:, 0]) < 105) & (X[:, 1] < -70) & (X[:, 1] > -230) & (np.abs(X[:, 2]) < 235); X, C = X[near], C[near]; w = X - C; d = np.linalg.norm(w, axis=1); w /= d[:, None]; loc, ray, tri = RayMeshIntersector(mesh).intersects_location(C, w, multiple_hits=False); dm = np.linalg.norm(loc - C[ray], axis=1); gap = d[ray] - dm; n = mesh.face_normals[tri]; perp = gap * np.abs((n * w[ray]).sum(1)); down = np.abs(n[:, 1]) > .8
print('points', len(X), 'hit', len(ray)); 
for nm, k in (('bottom', down), ('sides', ~down)):
    if k.sum() > 8: print('  ', nm, k.sum(), 'real surface lies inside the model by (mm, square to it): median %.1f, middle half %.1f to %.1f' % (np.median(perp[k]), *np.percentile(perp[k], [25, 75])))
b = X[ray][down]; print('   real bottom, height under the crankshaft by z:', [(int(a), round(float(np.median(b[(b[:, 2] >= a) & (b[:, 2] < a + 60), 1])), 0), round(float(np.median(loc[down][(b[:, 2] >= a) & (b[:, 2] < a + 60), 1])), 0), int(((b[:, 2] >= a) & (b[:, 2] < a + 60)).sum())) for a in range(-230, 230, 60) if ((b[:, 2] >= a) & (b[:, 2] < a + 60)).sum() > 5])
