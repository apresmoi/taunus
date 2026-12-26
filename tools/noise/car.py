"""Read the named surfaces in the published car models. Run python car.py to see their bounds."""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from places import PUBLISHED
MODELS = PUBLISHED / 'models'


def surfaces():
    """Yield one metadata row and its world-space triangles at a time. Node names may repeat across groups."""
    info = json.loads((MODELS / 'models.json').read_text())
    parts = {(p['group'], p['node']): p for p in info['parts']}
    for group in info['groups']:
        name = group['id']
        data = (MODELS / (name + '.glb')).read_bytes()
        size = struct.unpack_from('<I', data, 12)[0]
        doc = json.loads(data[20:20 + size])

        def read(index, width):
            a = doc['accessors'][index]
            view = doc['bufferViews'][a['bufferView']]
            dtype = np.dtype({5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']])
            offset = 28 + size + view.get('byteOffset', 0) + a.get('byteOffset', 0)
            return np.ndarray((a['count'], width), dtype, data, offset,
                              (view.get('byteStride', width * dtype.itemsize), dtype.itemsize))

        def visit(i, parent):
            node = doc['nodes'][i]
            if 'matrix' in node:
                transform = np.reshape(node['matrix'], (4, 4)).T
            else:
                transform = np.eye(4)
                transform[:3, :3] = Rotation.from_quat(node.get('rotation', [0, 0, 0, 1])).as_matrix() * node.get('scale', 1)
                transform[:3, 3] = node.get('translation', 0)
            world = parent @ transform
            for child in node.get('children', []):
                yield from visit(child, world)
            if 'mesh' in node:
                triangles = []
                for prim in doc['meshes'][node['mesh']]['primitives']:
                    v = read(prim['attributes']['POSITION'], 3) @ world[:3, :3].T + world[:3, 3]
                    triangles.append(v[read(prim['indices'], 1).reshape(-1, 3)])
                yield parts[name, node['name']], np.concatenate(triangles)

        for root in doc['scenes'][doc.get('scene', 0)]['nodes']:
            yield from visit(root, np.eye(4))


if __name__ == '__main__':
    for part, triangles in surfaces():
        print(part['group'], part['node'], triangles.min((0, 1)).round(3), triangles.max((0, 1)).round(3))


class Car:
    """Area samples from every part, including hidden faces. Keep the search near the engine and gearbox."""

    def __init__(self):
        rng = np.random.default_rng(1983)
        self.names, points, weights, labels = [], [], [], []
        for part, mesh in surfaces():
            name = part['group'] + '/' + part['node']
            index = len(self.names)
            self.names.append((name, part['name']))
            if part['node'] == 'hood':  # shown shut in the model
                continue
            a, b, c = mesh.transpose(1, 0, 2)
            area = np.linalg.norm(np.cross(b-a, c-a), axis=1) / 2
            if area.sum() <= 0:
                continue
            n = max(32, int(area.sum() * 2400))
            sample = rng.choice(len(area), size=n, p=area / area.sum())
            uv = rng.dirichlet([1, 1, 1], size=n)
            p = np.einsum('ij,ijk->ik', uv, mesh[sample])
            p = p[((p >= [-.72, .11, .56]) & (p <= [.72, 1, 1.96])).all(1)]
            if len(p):
                points.append(p)
                weights.extend([area.sum()/n] * len(p))
                labels.extend([index] * len(p))
        self.points = np.concatenate(points)
        self.area = np.array(weights)
        self.part = np.array(labels)

    def locate(self, observations, runs):
        """Marginalise a shared fixed-mic delay. A broad component allows a blocked or mistaken peak."""
        logs = np.zeros((5, len(self.points)))
        bias = np.array([-6, -3, 0, 3, 20])[:, None]
        prior = np.array([.08, .22, .42, .18, .10])
        used = {}
        disagreements = []
        for e in sorted(observations, key=lambda o: (o['delay'] is None, o['error'])):
            r = runs[e['run']]
            pair = (tuple(r['fixed']), tuple(r['moving']))
            if e['delay'] is None:
                continue
            if pair in used:
                if abs(used[pair]-e['delay']) > 14:
                    disagreements.append(e['run'])
                continue
            used[pair] = e['delay']
            a, b = [np.linalg.norm(self.points - p, axis=1) for p in pair]
            scale = 48000 / r['speed']
            delta = (b-a) * scale
            # 2.5 cm mic error, clock uncertainty, sound speed and peak width.
            sigma = np.sqrt(e['error']**2 + r['clock']['error']**2 + (.025*scale)**2 + (.025*delta)**2)
            gap = e['delay'] - delta + bias
            direct = np.exp(-.5 * (gap/sigma)**2)
            echo = .12 * sigma/42 * np.exp(-.5 * ((gap-18)/42)**2)
            logs += np.log(.78 * direct + echo + .10 * sigma/130)
            ratio = e['db'][1] - e['db'][0]
            predicted = 20 * np.log10((a+.04)/(b+.04))
            logs -= .65 * np.log1p(((ratio-predicted)/9)**2)
        if not used:
            return dict(baselines=0, warning='No reliable paired arrival', position=None, parts=[])
        score = np.logaddexp.reduce(logs + np.log(prior[:, None]), axis=0)
        mass = self.area * np.exp(score-score.max())
        mass /= mass.sum()
        point = self.points[score.argmax()]
        centre = mass @ self.points
        spread = np.sqrt(mass @ (self.points-centre)**2)
        dist = np.linalg.norm(self.points-point, axis=1)
        order = dist.argsort()
        radii = np.interp([.68, .95], np.cumsum(mass[order]), dist[order])
        shares = np.bincount(self.part, weights=mass, minlength=len(self.names))
        warnings = []
        if len(used) < 4:
            warnings.append('Too few independent positions for 3D')
        if disagreements:
            warnings.append('Repeated timings differ by more than 10 cm of path at ' + ', '.join(map(str, disagreements)))
        return dict(baselines=len(used), warning='. '.join(warnings) or None,
                    position=dict(bestPoint=point.round(3).tolist(), bestNode=self.names[self.part[score.argmax()]][0],
                                  centre=centre.round(3).tolist(),
                                  spreadCm=(spread*100).round(1).tolist(), radius68Cm=round(100*radii[0], 1),
                                  radius95Cm=round(100*radii[1], 1)),
                    parts=[dict(node=self.names[i][0], name=self.names[i][1], share=round(float(shares[i]), 8))
                           for i in np.argsort(-shares) if shares[i] >= 5e-9])
