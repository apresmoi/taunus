"""Learned features (ALIKED) and matcher (LightGlue) for photos that look at the same thing from very different places."""
import os; os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'
import sys, time, numpy as np, torch, cv2
sys.modules.setdefault('pycolmap', None)
from lightglue import LightGlue, ALIKED
from cam import gray, to_upright, to_raw, orientation, W, H
from PIL import Image
dev = 'mps' if torch.backends.mps.is_available() else 'cpu'
torch.set_grad_enabled(False)
SIDE = 2000
ext = ALIKED(max_num_keypoints=1700, detection_threshold=0.0005).eval().to(dev)
mat = LightGlue(features='aliked', depth_confidence=-1, width_confidence=-1, filter_threshold=0.1).eval().to(dev)
cache = {}
def feats(t, equal=True):
    if t in cache: return cache[t]
    im = cv2.imread(f'photos/{t}.jpg', cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    o = orientation(t)
    im = {1: im, 3: cv2.rotate(im, cv2.ROTATE_180), 6: cv2.rotate(im, cv2.ROTATE_90_CLOCKWISE), 8: cv2.rotate(im, cv2.ROTATE_90_COUNTERCLOCKWISE)}[o]
    s = SIDE / max(im.shape[:2])
    im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    if equal:
        lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB); lab[..., 0] = cv2.createCLAHE(3.0, (8, 8)).apply(lab[..., 0]); im = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    # in overlapping tiles: the network needs 512 bytes a pixel
    h, w = im.shape[:2]; tall = h > w; n = 3; long = max(h, w); step = long / n; parts = []
    for k in range(n):
        lo, hi = max(int(k * step) - 48, 0), min(int((k + 1) * step) + 48, long)
        tile = im[lo:hi] if tall else im[:, lo:hi]
        x = torch.from_numpy(tile[:, :, ::-1].copy()).permute(2, 0, 1).float()[None] / 255
        f = ext.extract(x.to(dev), resize=None)
        q = f['keypoints'][0].cpu(); d = f['descriptors'][0].cpu(); c = f['keypoint_scores'][0].cpu()
        del x, f; torch.mps.empty_cache()
        along = q[:, 1 if tall else 0]
        ok = (along + lo >= k * step - (0 if k else 1e3)) & (along + lo < (k + 1) * step + (0 if k < n - 1 else 1e3))
        q = q + torch.tensor([0., lo] if tall else [lo, 0.]); parts.append((q[ok], d[ok], c[ok]))
    f = {'keypoints': torch.cat([p[0] for p in parts])[None], 'descriptors': torch.cat([p[1] for p in parts])[None], 'keypoint_scores': torch.cat([p[2] for p in parts])[None], 'image_size': torch.tensor([[float(w), float(h)]])}
    cache[t] = {k: v.cpu() for k, v in f.items()}, s      # kept in ordinary memory, 2 MB a photo
    return cache[t]
def match(a, b):
    fa, sa = feats(a); fb, sb = feats(b)
    r = mat({'image0': {k: v.to(dev) for k, v in fa.items()}, 'image1': {k: v.to(dev) for k, v in fb.items()}})
    m = r['matches'][0].cpu().numpy(); sc = r['scores'][0].cpu().numpy()
    ka = fa['keypoints'][0].cpu().numpy()[m[:, 0]] / sa; kb = fb['keypoints'][0].cpu().numpy()[m[:, 1]] / sb
    del r
    torch.mps.empty_cache()
    return to_raw(a, ka), to_raw(b, kb), sc
def inliers(pa, pb, f=2720.):
    if len(pa) < 8: return np.zeros(len(pa), bool)
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]])
    D = np.array([.0535, -.0583, .0009, .0045])
    a = cv2.undistortPoints(pa[:, None].astype(np.float64), K, D)[:, 0]; b = cv2.undistortPoints(pb[:, None].astype(np.float64), K, D)[:, 0]
    E, m = cv2.findEssentialMat(a, b, np.eye(3), method=cv2.USAC_MAGSAC, prob=.9999, threshold=4 / f, maxIters=20000)
    return m.ravel().astype(bool) if m is not None else np.zeros(len(pa), bool)
if __name__ == '__main__':
    pairs = [p.split('-') for p in sys.argv[1:]]
    for a, b in pairs:
        t = time.time(); pa, pb, sc = match(a, b); ok = inliers(pa, pb)
        print(a, b, 'matches', len(pa), 'fit', ok.sum(), f'{time.time() - t:.1f}s', flush=True)
