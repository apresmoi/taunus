"""Points all over the outside of the bodywork model, metres in the car, to tell what lies on the paint from what is mirrored in it."""
from pathlib import Path
import numpy as np, trimesh
from scipy.spatial import cKDTree
def tree(n=400000):
    s = trimesh.load(Path(__file__).resolve().parents[3] / "models/body/taunus-coupe.glb"); P = []
    m = [(trimesh.transform_points(s.geometry[g].vertices, M), s.geometry[g].faces) for M, g in (s.graph[k] for k in s.graph.nodes_geometry)]
    area = [trimesh.Trimesh(v, f, process=False).area for v, f in m]; tot = sum(area)
    for (v, f), a in zip(m, area):
        k = int(n * a / tot) + 3; t = trimesh.Trimesh(v, f, process=False)
        P.append(trimesh.sample.sample_surface(t, k, seed=0)[0])
    return cKDTree(np.vstack(P))
