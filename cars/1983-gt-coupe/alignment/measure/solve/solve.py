"""My own solution of all photos: tracks from the matches, places of the photos that are still missing, adjustment with a
focal length and an image centre for every photo.

solve.py <start.npz> <out.npz> <matches> [<matches> ...]     matches: a pycolmap database (features' numbers) or an .npz of pixel pairs
"""
import sys, time
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[5] / "tools"))
from places import RESULTS
import numpy as np
import cv2
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from ba import Scene, NC, NG, ROWS, expm
from links import grp

ZOOM = {'162552': 2, '162556': 3, '162559': 3, '162602': 3}
F_FAR, F_NEAR = 2669.0, .0085                 # focal length for far things, and how it grows for near ones: f (1 + F_NEAR / distance)
from lensmodel import LENS0, SLENS, radial, flat, upgrade
UNIT = 1.0


def load_matches(sources):
    """Observations (photo, u, v, scale) and links between them."""
    T = sorted(p.stem for p in Path('photos').glob('*.jpg')); at = {t: k for k, t in enumerate(T)}
    photo, uv, scale, a, b = [], [], [], [], []
    base = 0
    kp = {}
    load_matches.sure = None
    if any(s.endswith('.db') for s in sources):
        import pycolmap
        first = {}
        for t in T:
            k = np.load(f'feat/{t}.npz')['k']
            first[t] = base
            photo.append(np.full(len(k), at[t])); uv.append(k[:, :2]); scale.append(np.sqrt(np.abs(k[:, 2] * k[:, 5] - k[:, 3] * k[:, 4])))
            base += len(k)
    for s in sources:
        if s.endswith('.db'):
            db = pycolmap.Database.open(s); ids = {im.name[:6]: im.image_id for im in db.read_all_images()}; back = {v: k for k, v in ids.items()}
            n = np.load(s + '.npy')
            for x, y, c, g in n:
                m = np.asarray(db.read_two_view_geometry(ids[x], ids[y]).inlier_matches)
                if skip(x, y, len(m)): continue
                a.append(first[x] + m[:, 0].astype(np.int64)); b.append(first[y] + m[:, 1].astype(np.int64))
        elif 'idx' in s:                           # pairs of feature numbers, found along known lines of sight: come last
            if load_matches.sure is None: load_matches.sure = sum(map(len, a))
            z = np.load(s)
            for key in z.files:
                m = z[key]; x, y = key[:6], key[6:12]
                a.append(first[x] + m[:, 0].astype(np.int64)); b.append(first[y] + m[:, 1].astype(np.int64))
        else:                                       # pixels; equal pixels in a photo are the same feature
            z = np.load(s); P = {}
            for key in z.files:
                x, y = key[:6], key[6:12]; m = z[key]
                if skip(x, y, len(m)): continue
                P.setdefault(x, []).append(m[:, :2]); P.setdefault(y, []).append(m[:, 2:])
            seen = {}
            for t, l in P.items():
                q = np.unique(np.round(np.vstack(l) * 4).astype(np.int64), axis=0)
                seen[t] = {tuple(v): base + k for k, v in enumerate(q.tolist())}
                photo.append(np.full(len(q), at[t])); uv.append(q / 4); scale.append(np.full(len(q), 14.0)); base += len(q)
            for key in z.files:
                x, y = key[:6], key[6:12]; m = z[key]
                if skip(x, y, len(m)): continue
                i = np.round(m * 4).astype(np.int64)
                a.append(np.array([seen[x][tuple(v)] for v in i[:, :2].tolist()])); b.append(np.array([seen[y][tuple(v)] for v in i[:, 2:].tolist()]))
    return T, np.concatenate(photo), np.concatenate(uv).astype(float), np.concatenate(scale).astype(float), np.concatenate(a), np.concatenate(b)


def skip(a, b, n):
    """Front and rear carry the same number plate: such matches are false."""
    front = lambda t: '161418' <= t <= '161439' or '161833' <= t <= '161857' or '162050' <= t <= '162111' or t < '1512'
    rear = lambda t: '161456' <= t <= '161510' or '162510' <= t <= '162531'
    sec = lambda t: int(t[:2]) * 3600 + int(t[2:4]) * 60 + int(t[4:])
    under = lambda t: '161857' <= t <= '161948' or '162540' <= t <= '162614'
    if (front(a) and rear(b)) or (front(b) and rear(a)): return True
    if under(a) != under(b) and n < 25: return True
    return n < 20 and abs(sec(a) - sec(b)) > 30


def on_paint(T, photo, uv):
    """Features that lie on the car in photos of its glossy outside: many are mirrored trees. From the outlines of the bodywork group."""
    from PIL import Image
    from oldpix import to_raw_old
    out = np.zeros(len(photo), bool)
    for k, t in enumerate(T):
        if not ('161442' <= t <= '161522' or '161819' <= t <= '161823' or t == '162156' or '162510' <= t <= '162531'): continue
        f = Path(__file__).resolve().parents[3] / f"models/body/masks/20261224_{t}.png"
        q = photo == k
        if not f.exists(): out[q] = t in ('161821',); continue
        m = np.asarray(Image.open(f)) > 127; m = cv2.dilate(m.astype(np.uint8), np.ones((9, 9))) > 0
        # the outline was drawn on the flat upright copy at half of 3131; find each feature there
        gy, gx = np.mgrid[0:m.shape[0]:1, 0:m.shape[1]:1]; raw = to_raw_old(t, np.stack([gx.ravel(), gy.ravel()], 1), max(m.shape))
        small = np.zeros((234, 500), np.uint8); i = np.clip((raw / 8).astype(int), 0, [499, 233]); hit = np.zeros((234, 500), np.int32); cnt = np.zeros((234, 500), np.int32)
        np.add.at(hit, (i[:, 1], i[:, 0]), m.ravel().astype(int)); np.add.at(cnt, (i[:, 1], i[:, 0]), 1)
        small = (hit > cnt / 2) | (cnt == 0) & False
        j = np.clip((uv[q] / 8).astype(int), 0, [499, 233]); out[q] = small[j[:, 1], j[:, 0]]
    return out


def mirrors(T, photo, uv, maps='sfm/solid.npz'):
    """Features on glossy parts of the car: on the outline of the car, but not on lamps, plates, plastic, wheels or in the engine bay (solid.py)."""
    car = on_paint(T, photo, uv); z = np.load(maps)
    for t in z.files:
        q = np.nonzero(photo == T.index(t))[0]; j = np.clip((uv[q] / 8).astype(int), 0, [499, 233]); good = cv2.erode((z[t] == 1).astype(np.uint8), np.ones((3, 3)))[j[:, 1], j[:, 0]] > 0
        car[q] = (car[q] | (z[t][j[:, 1], j[:, 0]] == 2)) & ~good
    return car


def undistort(f, c, lens, main, uv, focus=0.):
    a, b = flat(lens, focus, main, (uv[:, 0] - c[:, 0]) / f, (uv[:, 1] - c[:, 1]) / (f * lens[7]))
    return np.stack([a, b, np.ones_like(a)], 1)


def grow(a, b, photo):
    """Groups of linked features, the surest links first; a link that would put two features of one photo into a group is left out."""
    n = len(photo); up = list(range(n)); has = [{p} for p in photo]
    def root(k):
        while up[k] != k:
            up[k] = up[up[k]]; k = up[k]
        return k
    for x, y in zip(a, b):
        x, y = root(x), root(y)
        if x == y: continue
        if has[x].isdisjoint(has[y]):
            if len(has[x]) < len(has[y]): x, y = y, x
            up[y] = x; has[x] |= has[y]; has[y] = None
    return np.array([root(k) for k in range(n)])


def session(t):
    """The car stood on its springs differently when somebody sat in it, and an hour earlier: what lies outside the car
    may only join photos of one session. 0: 15:10, 1: outside, bay and front underside, 2: door open, 3: from the seats, 4: rear."""
    return 0 if t < '1512' else 1 if t < '162150' else 2 if t < '162253' else 3 if t < '162500' else 4


class Solution:
    def __init__(self, T, photo, uv, scale, a, b):
        self.T, self.photo, self.uv, self.scale, self.a, self.b = T, photo, uv, scale, a, b
        self.sigma = np.sqrt(.40 ** 2 + (.11 * scale) ** 2)
        n = len(T)
        self.leave = np.zeros(len(photo), bool)       # features not to be used
        self.known = np.zeros(n, bool); self.R = np.zeros((n, 3, 3)); self.C = np.zeros((n, 3))
        self.z = np.array([ZOOM.get(t, 1) for t in T], float)
        self.main = self.z < 3
        self.f = np.where(self.z == 1, 2680., np.where(self.z == 2, 5340., 7700.)); self.c = np.tile([2000., 934.], (n, 1))
        self.lens = LENS0.copy(); self.f0 = self.f.copy(); self.focus = np.zeros(n)
        self.spin, self.slide = np.zeros((n, 3)), np.zeros((n, 3)); self.when = uv[:, 1] / ROWS - .5

    sure = None

    def start(self, file):
        z = np.load(file); at = {t: k for k, t in enumerate(self.T)}
        for i, t in enumerate(z['names']):
            k = at[str(t)]; self.R[k], self.C[k], self.f[k], self.c[k], self.known[k] = z['R'][i], z['C'][i], z['f'][i], z['c'][i], True
            if 'spin' in z.files: self.spin[k], self.slide[k] = z['spin'][i], z['slide'][i]
        self.lens = upgrade(z['lens']).copy(); self.refocus()

    def refocus(self):
        self.focus = np.where(self.main, self.f / (F_FAR * self.z) - 1, 0.)

    def seed(self, first='161857', group='161857 161900 161903 161906 161910 161923 161932 161934 161940 161941 161943'.split()):
        """The photos from under the front, as the first solution had them to each other, set down on the one that is already placed."""
        z = np.load(RESULTS / "photos-scene.npz"); at = {t: k for k, t in enumerate(self.T)}
        old = {n[9:15]: (m[:3, :3], -m[:3, :3].T @ m[:3, 3]) for n, m in zip(z['names'], z['w2c'])}
        k0 = at[first]; Ro, Co = old[first]; turn = self.R[k0].T @ Ro; s = .633 / self.metres()
        for t in group:
            k = at[t]
            if t != first and t in old:
                self.R[k] = old[t][0] @ turn.T; self.C[k] = self.C[k0] + s * turn @ (old[t][1] - Co); self.known[k] = True; self.f[k] = self.f0[k]; self.c[k] = (2000, 934)
        print('   seeded', [t for t in group if t in old], flush=True)

    def between(self, A, B):
        """How many tracks join two groups of photos."""
        from collections import defaultdict
        a = np.isin(self.photo[self.o], [self.T.index(t) for t in A]); b = np.isin(self.photo[self.o], [self.T.index(t) for t in B])
        ga = np.zeros(len(self.X), bool); ga[self.g[a]] = True; gb = np.zeros(len(self.X), bool); gb[self.g[b]] = True
        return int((ga & gb).sum())

    def rays(self, o):
        p = self.photo[o]
        w = undistort(self.f[p], self.c[p], self.lens, self.main[p].astype(float), self.uv[o], self.focus[p])
        w = np.einsum('nji,nj->ni', expm(self.spin[p] * self.when[o][:, None]) @ self.R[p], w)
        return w / np.linalg.norm(w, axis=1, keepdims=True)

    def origin(self, o):
        """Where the camera was when it read this feature's row."""
        return self.C[self.photo[o]] + self.slide[self.photo[o]] * self.when[o][:, None]

    def project(self, o, X):
        p = self.photo[o]; c = np.einsum('nij,nj->ni', expm(self.spin[p] * self.when[o][:, None]) @ self.R[p], X - self.origin(o)); z = c[:, 2]; s = np.where(np.abs(z) < 1e-9, 1e-9, z)
        x, y = c[:, 0] / s, c[:, 1] / s; d = radial(self.lens, self.focus[p], self.main[p].astype(float), x * x + y * y)[0]
        return np.stack([self.f[p] * x * d + self.c[p, 0], self.f[p] * self.lens[7] * y * d + self.c[p, 1]], 1), z

    def epipolar(self, a, b):
        """By how many pixels the two ends of each link miss each other's line of sight (0 where the lines are nearly one)."""
        wa, wb = self.rays(a), self.rays(b); pa, pb = self.origin(a), self.origin(b)
        d = pb - pa
        # nearest places on the two rays, then the angle under which each camera sees the gap
        c = (wa * wb).sum(1); da, db = (d * wa).sum(1), (d * wb).sum(1); den = np.maximum(1 - c * c, 1e-12)
        s, t = (da - c * db) / den, (c * da - db) / den
        apart = np.linalg.norm(pa + s[:, None] * wa - pb - t[:, None] * wb, axis=1)
        f = np.minimum(self.f[self.photo[a]], self.f[self.photo[b]])
        e = apart / np.maximum(np.minimum(np.abs(s), np.abs(t)), 1e-9) * f / 1.41
        same = np.degrees(np.arccos(np.clip(c, -1, 1))) < .2            # rays side by side: nothing to say
        behind = ((s < 0) | (t < 0)) & ~same
        e[behind] = 1e4
        e[same] = 0
        return e

    def middle(self, a, b):
        """Where the two lines of sight of each link come closest."""
        wa, wb = self.rays(a), self.rays(b); pa, pb = self.origin(a), self.origin(b); d = pb - pa
        c = (wa * wb).sum(1); da, db = (d * wa).sum(1), (d * wb).sum(1); den = np.maximum(1 - c * c, 1e-12)
        s, t = (da - c * db) / den, (c * da - db) / den
        return (pa + s[:, None] * wa + pb + t[:, None] * wb) / 2

    def sort_links(self, body=None):
        """True for links that may be used: on the car between any photos, elsewhere only within a session. The frame has to be the car's, in metres."""
        ok = self.known[self.photo[self.a]] & self.known[self.photo[self.b]]
        a, b = self.a[ok], self.b[ok]; X = self.middle(a, b); S = np.array([session(t) for t in self.T])
        if getattr(self, 'same_stand', False): S[S == 4] = 1                                        # the car stood on the road as before
        sa, sb = S[self.photo[a]], S[self.photo[b]]
        x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]
        car = (x < .90) & (y > .16) & (y < 1.40) & (z > -2.36) & (z < 2.12)
        hood = (y > 1.02) & (z > .72) & (x < .8)                                                   # it stood open at not quite the same angle
        wheel = (x > .58) & (y < .62) & (np.abs(np.abs(z) - 1.289) < .33)                            # wheels steer, turn and spring
        under = (y < .42) & (z < -.9)                                                              # the rear axle springs too
        same = (sa == sb) & (sa != 3)
        if getattr(self, 'shadows', True):                                                         # the shadows of the leaves wander over the road: half a minute is all they can be trusted
            sec = np.array([int(t[:2]) * 3600 + int(t[2:4]) * 60 + int(t[4:]) for t in self.T]); gap = np.abs(sec[self.photo[a]] - sec[self.photo[b]])
            road = (y < .12) | ~car & (y < .5) & (np.abs(X[:, 0]) < 6) & (np.abs(X[:, 2]) < 7)
            same &= ~(road & (gap > 35))
        use = same | (car & ~hood & ~wheel & ~under)
        paint = self.paint[a] | self.paint[b] if hasattr(self, 'paint') else np.zeros(len(a), bool)
        if body is not None:
            near = body.query(np.where(np.isfinite(X), X, 1e3), distance_upper_bound=.06)[0] < .06
            use &= ~paint | (car & near)                                                           # mirrored things lie behind the paint, not on it; tracks() looks closer
            self.surface = body
        else: use &= ~paint
        self.allowed = np.zeros(len(self.a), bool); self.allowed[np.nonzero(ok)[0][use]] = True
        self.oncar = np.zeros(len(self.a), bool); self.oncar[np.nonzero(ok)[0][car]] = True
        return use.mean()

    def meet(self, o, gg, m, w, p0):
        """Where each group of rays meets, and by how many pixels each observation misses it."""
        wt = np.ones(len(o))
        for _ in range(3):
            M = (np.eye(3) - w[:, :, None] * w[:, None]) * wt[:, None, None]
            A = np.zeros((m, 3, 3)); B = np.zeros((m, 3))
            np.add.at(A, gg, M); np.add.at(B, gg, np.einsum('nij,nj->ni', M, p0))
            A += 1e-11 * np.eye(3) * (1e-30 + np.trace(A, axis1=1, axis2=2))[:, None, None]
            X = np.linalg.solve(A, B[:, :, None])[:, :, 0]
            wt = 1 / np.maximum(np.linalg.norm(X[gg] - p0, axis=1), 1e-6) ** 2 * (self.f[self.photo[o]] / self.sigma[o]) ** 2
            top = np.zeros(m); np.maximum.at(top, gg, wt); wt /= top[gg]      # within each group: one stray group must not weaken the others
        uv, z = self.project(o, X[gg]); e = np.linalg.norm(uv - self.uv[o], axis=1); e[z <= 0] = 1e4
        return X, e

    def tracks(self, limit=4.0, floor=3.0, rounds=40, min_angle=1.0):
        """Groups of linked observations, with those that don't meet taken out one by one. limit: in sigmas; floor: pixels always allowed."""
        ok = self.known[self.photo[self.a]] & self.known[self.photo[self.b]] & (self.allowed if hasattr(self, 'allowed') else True) & ~self.leave[self.a] & ~self.leave[self.b]
        a, b = self.a[ok], self.b[ok]
        e = self.epipolar(a, b); near = e < max(floor, limit * .8)
        a, b, e = a[near], b[near], e[near]
        order = np.argsort(e + .05 * (self.sigma[a] + self.sigma[b])); a, b = a[order], b[order]
        used = np.unique(np.concatenate([a, b])); inv = np.full(len(self.photo), -1); inv[used] = np.arange(len(used))
        g = grow(inv[a].tolist(), inv[b].tolist(), self.photo[used].tolist())
        obs = used; done_o, done_g, X_all = [], [], []
        gid = 0
        for again in range(2):                      # what is thrown out of a group may make a group of its own
            order = np.lexsort((obs, g)); obs, g = obs[order], g[order]
            alive = np.ones(len(obs), bool)
            W = self.rays(obs); P0 = self.origin(obs)
            for k in range(rounds):
                if not alive.any(): break
                _, gg, cnt = np.unique(g[alive], return_inverse=True, return_counts=True)
                o = obs[alive]; m = len(cnt)
                X, e = self.meet(o, gg, m, W[alive], P0[alive])
                rel = e / np.maximum(limit * self.sigma[o], floor)
                worst = np.zeros(m); np.maximum.at(worst, gg, rel)
                idx = np.nonzero(alive)[0]
                drop = (rel >= .75 * worst[gg]) & (rel > 1)
                key = gg.astype(np.int64) * len(self.T) + self.photo[o]; od = np.lexsort((rel, key)); dup = np.zeros(len(o), bool); dup[od[1:]] = key[od[1:]] == key[od[:-1]]
                drop |= dup & (worst[gg] <= 1)      # two spots of one photo in a group that fits: the worse one goes
                if not drop.any(): break
                alive[idx[drop]] = False
                small = np.bincount(gg[~drop], minlength=m) < 2
                alive[idx[small[gg]]] = False
            if alive.any():
                _, gg, cnt = np.unique(g[alive], return_inverse=True, return_counts=True); o = obs[alive]
                X, e = self.meet(o, gg, len(cnt), W[alive], P0[alive])
                bad = np.zeros(len(cnt), bool); np.logical_or.at(bad, gg, e > np.maximum(limit * self.sigma[o], floor) * 1.01)
                key = gg.astype(np.int64) * len(self.T) + self.photo[o]; od = np.argsort(key); two = np.zeros(len(o), bool); two[od[1:]] = key[od[1:]] == key[od[:-1]]
                np.logical_or.at(bad, gg, two)
                good = ~bad[gg]; re = np.cumsum(~bad) - 1
                done_o.append(o[good]); done_g.append(re[gg[good]] + gid); X_all.append(X[~bad]); gid += int((~bad).sum())
            rest = ~alive
            obs, g = obs[rest], g[rest]
            _, gi, cn = np.unique(g, return_inverse=True, return_counts=True)
            q = cn[gi] >= 2; obs, g = obs[q], g[q]
            if len(obs) < 100: break
        o, g, X = np.concatenate(done_o), np.concatenate(done_g), np.vstack(X_all)
        # widest angle between the rays of a group
        w = self.rays(o); mean = np.zeros((len(X), 3)); np.add.at(mean, g, w); mean /= np.linalg.norm(mean, axis=1, keepdims=True)
        far = np.zeros(len(X)); np.maximum.at(far, g, np.degrees(np.arccos(np.clip((w * mean[g]).sum(1), -1, 1))))
        wide = far * 2 > min_angle
        if getattr(self, 'surface', None) is not None:                                             # what lies on the paint: seen from clearly different sides, and on the surface
            glossy = np.zeros(len(X), bool); glossy[g[self.paint[o]]] = True; n = np.bincount(g, minlength=len(X))
            d = np.full(len(X), 9.); q = glossy & (far * 2 > 7) & (n >= 3); d[q] = self.surface.query(X[q], distance_upper_bound=.03)[0]
            wide &= ~glossy | (d < .022); print('   on the paint', int((glossy & wide).sum()), 'of', int(glossy.sum()), end='')
        re = np.cumsum(wide) - 1; k = wide[g]
        self.o, self.g, self.X = o[k], re[g[k]], X[wide]

    def drop_pairs(self):
        """Points that only two photos see count only if those two were matched without knowing the cameras (the first sources)."""
        n = np.bincount(self.g, minlength=len(self.X)); keep = n >= 3
        if getattr(self, 'sure', None) is not None:
            code = lambda x, y: np.minimum(x, y).astype(np.int64) * len(self.photo) + np.maximum(x, y); known = np.unique(code(self.a[:self.sure], self.b[:self.sure]))
            od = np.argsort(self.g, kind='stable'); o, g = self.o[od], self.g[od]; first = np.r_[0, np.nonzero(np.diff(g))[0] + 1]; two = first[n[g[first]] == 2]
            keep[g[two]] = np.isin(code(o[two], o[two + 1]), known)
        re = np.cumsum(keep) - 1; k = keep[self.g]; self.o, self.g, self.X = self.o[k], re[self.g[k]], self.X[keep]

    def thin(self, cells=(24, 12), each=6):
        """Keeps, in every field of every photo, the points that most photos see, and among those the ones seen under the widest angle."""
        n = np.bincount(self.g, minlength=len(self.X)); w = self.rays(self.o); mean = np.zeros((len(self.X), 3)); np.add.at(mean, self.g, w); mean /= np.linalg.norm(mean, axis=1, keepdims=True)
        far = np.zeros(len(self.X)); np.maximum.at(far, self.g, np.degrees(np.arccos(np.clip((w * mean[self.g]).sum(1), -1, 1))))
        fine = np.zeros(len(self.X)); np.add.at(fine, self.g, 1 / self.sigma[self.o]); fine /= n
        worth = np.minimum(n, 12) + 6 * np.minimum(far / 20, 1) + 3 * fine
        cell = (np.clip(self.uv[self.o, 0] / 4000 * cells[0], 0, cells[0] - 1).astype(int) * cells[1] + np.clip(self.uv[self.o, 1] / 1868 * cells[1], 0, cells[1] - 1).astype(int)) + self.photo[self.o].astype(int) * cells[0] * cells[1]
        od = np.lexsort((-worth[self.g], cell)); c = cell[od]; start = np.r_[0, np.nonzero(np.diff(c))[0] + 1]; rank = np.arange(len(c)) - np.repeat(start, np.diff(np.r_[start, len(c)]))
        keep = np.zeros(len(self.X), bool); keep[self.g[od[rank < each]]] = True
        re = np.cumsum(keep) - 1; k = keep[self.g]; self.o, self.g, self.X = self.o[k], re[self.g[k]], self.X[keep]

    def place(self, least=14, only=None, batch=4):
        """Photos without a place that see enough points with one."""
        point = np.full(len(self.photo), -1); point[self.o] = self.g
        S = np.array([session(t) for t in self.T]); home = np.full((len(self.X), 5), False); home[self.g, S[self.photo[self.o]]] = True
        X = self.X; car = (np.abs(X[:, 0]) < .90) & (X[:, 1] > .16) & (X[:, 1] < 1.40) & (X[:, 2] > -2.36) & (X[:, 2] < 2.12)
        still = car & ~((X[:, 1] > 1.02) & (X[:, 2] > .72) & (np.abs(X[:, 0]) < .8)) & ~((np.abs(X[:, 0]) > .58) & (X[:, 1] < .62) & (np.abs(np.abs(X[:, 2]) - 1.289) < .33)) & ~((X[:, 1] < .42) & (X[:, 2] < -.9))
        cand = []
        for x, y in ((self.a, self.b), (self.b, self.a)):
            q = ~self.known[self.photo[x]] & (point[y] >= 0); q[q] = still[point[y[q]]] | home[point[y[q]], S[self.photo[x[q]]]] & (S[self.photo[x[q]]] != 3); cand.append(np.stack([x[q], point[y[q]]], 1))
        cand = np.unique(np.vstack(cand), axis=0); new = []
        counts = np.bincount(self.photo[cand[:, 0]], minlength=len(self.T)) if len(cand) else np.zeros(len(self.T), int)
        print('   waiting:', {self.T[k]: int(counts[k]) for k in np.nonzero(~self.known)[0]})
        for k in np.argsort(-counts):
            if counts[k] < least: break
            if only is not None and self.T[k] not in only: continue
            q = cand[self.photo[cand[:, 0]] == k]
            f = self.f0[k]
            n = undistort(np.full(len(q), f), np.tile(self.c[k], (len(q), 1)), self.lens, np.full(len(q), float(self.main[k])), self.uv[q[:, 0]], .01)[:, :2]
            XX = self.X[q[:, 1]]; mid = XX.mean(0); sc = np.std(XX)
            done, rv, tv, inl = cv2.solvePnPRansac(((XX - mid) / sc)[:, None], n[:, None], np.eye(3), None, iterationsCount=20000, reprojectionError=16 / f, confidence=.9999, flags=cv2.SOLVEPNP_SQPNP)
            if not done or inl is None or len(inl) < least: print('   ', self.T[k], 'no place', counts[k], 0 if inl is None else len(inl)); continue
            rv, tv = cv2.solvePnPRefineLM(((XX - mid) / sc)[inl[:, 0]][:, None], n[inl[:, 0]][:, None], np.eye(3), None, rv, tv)
            R = cv2.Rodrigues(rv)[0]; self.R[k] = R; self.C[k] = mid - sc * R.T @ tv[:, 0]; self.known[k] = True; self.f[k] = f; self.c[k] = (2000, 934)
            print('   placed', self.T[k], len(inl), 'of', counts[k]); new.append(self.T[k])
            if len(new) >= batch: break
        return new

    def controls(self, files=('flat_picks.json', 'control.json', 'virtual.json')):
        """Spots on the car picked by hand, seen by photos that no matching joins: the same bolt from the bay and from the side."""
        import json, os
        from cam import to_raw
        P = {}
        for f in files:
            if not os.path.exists(f): continue
            for n, v in json.load(open(f)).items():
                for t, uv in (v['uv'] if 'uv' in v else v).items(): P.setdefault(n, {})[t] = to_raw(t, uv)
        self.pinned = [(n, [(self.T.index(t), uv) for t, uv in d.items()]) for n, d in P.items()]

    def adjust(self, rounds=12, scale=3.0, sf=.006, sc=35., quiet=True, extra=()):
        ks = np.nonzero(self.known)[0]; re = np.full(len(self.T), -1); re[ks] = np.arange(len(ks))
        # what the focal length should be for the distance of what the photo shows
        p = self.photo[self.o]; dep = np.linalg.norm(self.X[self.g] - self.C[p], axis=1) * self.metres()
        med = np.array([np.median(dep[p == k]) if (p == k).any() else 1. for k in ks])
        f0 = np.where(self.z[ks] == 3, 7700., F_FAR * self.z[ks] * (1 + F_NEAR / np.maximum(med, .2)))
        X, ci, pi, uv, sg = self.X, re[p], self.g, self.uv[self.o], self.sigma[self.o]; n0 = len(X); pins = []
        for n, d in getattr(self, 'pinned', []):
            d = [(k, q) for k, q in d if self.known[k]]
            if len(d) < 2: continue
            when = np.array([q[1] / ROWS - .5 for _, q in d]); kk = np.array([k for k, _ in d]); q = np.array([v for _, v in d], float)
            w = undistort(self.f[kk], self.c[kk], self.lens, self.main[kk].astype(float), q, self.focus[kk]); w = np.einsum('nji,nj->ni', expm(self.spin[kk] * when[:, None]) @ self.R[kk], w); w /= np.linalg.norm(w, axis=1, keepdims=True); o = self.C[kk] + self.slide[kk] * when[:, None]
            M = np.eye(3) - w[:, :, None] * w[:, None]; pins.append((n, np.linalg.solve(M.sum(0), np.einsum('nij,nj->i', M, o)), kk, q))
        if pins:
            X = np.vstack([X] + [b[1][None] for b in pins]); ci = np.concatenate([ci] + [re[b[2]] for b in pins]); pi = np.concatenate([pi] + [np.full(len(b[2]), n0 + i) for i, b in enumerate(pins)])
            uv = np.vstack([uv] + [b[3] for b in pins]); sg = np.concatenate([sg] + [np.full(len(b[2]), getattr(self, 'pin_sigma', 1.2)) for b in pins])
        s = Scene(self.R[ks], self.C[ks], self.f[ks], self.c[ks], self.main[ks], self.lens, X, ci, pi, uv, sg, self.focus[ks], self.spin[ks], self.slide[ks])
        s.f0 = f0; s.c0 = np.tile([2000., 934.], (len(ks), 1)); s.lens0 = LENS0.copy(); s.slens = SLENS
        s.sf = np.where(self.z[ks] == 3, .02, sf); s.sc = sc; s.extra = list(extra)
        far = np.argmax(np.linalg.norm(s.C - s.C[0], axis=1)); ax = np.argmax(np.abs(s.C[far] - s.C[0]))
        fixed = list(range(6)) + [far * NC + 3 + ax]
        out = s.solve(rounds=rounds, scale=scale, fixed=fixed, quiet=quiet)
        self.R[ks], self.C[ks], self.f[ks], self.c[ks], self.lens, self.X = out.R, out.C, out.f, out.c, out.lens, out.X[:n0]
        self.spin[ks], self.slide[ks] = out.spin, out.slide
        self.scene, self.ks, self.fixed = out, ks, fixed
        e = np.linalg.norm(out.residuals(), axis=1)
        if pins:
            self.pins = {b[0]: (out.X[n0 + i], {self.T[k]: float(v) for k, v in zip(b[2], (e * out.sigma)[out.pi == n0 + i])}) for i, b in enumerate(pins)}
            print('   by hand: median miss', np.median((e * out.sigma)[out.pi >= n0]).round(2), 'px; worst', sorted(((round(v, 1), n, t) for n, (_, m) in self.pins.items() for t, v in m.items()), reverse=True)[:8])
        print(f'   adjusted {len(ks)} photos, {len(self.X)} points, {len(self.o)} observations: median {np.median(e * out.sigma):.3f} px, {np.median(e):.3f} sigma', flush=True)

    def metres(self):
        if getattr(self, 'unit', None): return self.unit
        """Metres in one unit, from the engine bay photos of the first solution."""
        old = np.load(RESULTS / "photos-scene.npz"); oc = {n[9:15]: -m[:3, :3].T @ m[:3, 3] for n, m in zip(old['names'], old['w2c'])}
        ks = [k for k, t in enumerate(self.T) if t < '1512' and self.known[k]]
        A, B = self.C[ks], np.array([oc[self.T[k]] for k in ks])
        return .633 * np.linalg.norm(B - B.mean(0)) / np.linalg.norm(A - A.mean(0))

    def save(self, file):
        ks = np.nonzero(self.known)[0]
        np.savez(file, names=np.array(self.T)[ks], R=self.R[ks], C=self.C[ks], f=self.f[ks], c=self.c[ks], lens=self.lens, main=self.main[ks], focus=self.focus[ks], spin=self.spin[ks], slide=self.slide[ks], X=self.X, o_photo=np.searchsorted(ks, self.photo[self.o]), o_point=self.g, o_uv=self.uv[self.o], o_sigma=self.sigma[self.o])


if __name__ == '__main__':
    t0 = time.time()
    FLAGS = [a for a in sys.argv if a.startswith('--')]; sys.argv = [a for a in sys.argv if not a.startswith('--')]
    s = Solution(*load_matches(sys.argv[3:])); print(len(s.photo), 'features,', len(s.a), 'links', round(time.time() - t0), 's', flush=True)
    s.start(sys.argv[1])
    if '--seed' in FLAGS:
        for t in s.T:
            if grp(t) == 'undF' and t != '161857': s.known[s.T.index(t)] = False
    for k in range(3):
        s.tracks(limit=6 - k, floor=(12, 6, 4)[k]); s.adjust(8)
    if '161903' not in [t for t, k in zip(s.T, s.known) if k] or '--seed' in FLAGS:
        s.seed(); U = [t for t in s.T if grp(t) == 'undF']; rest = [t for t in s.T if grp(t) != 'undF']
        for fl in (14, 14, 10, 8, 6, 6, 5):
            s.tracks(limit=8, floor=fl); print('   tracks from the front underside to the rest', s.between(U, rest), 'without 161857', s.between([t for t in U if t != '161857'], rest)); s.adjust(8)
    while True:
        new = s.place()
        if not new: break
        s.adjust(6); s.tracks(limit=5, floor=6); s.adjust(6)
    for k in range(3):
        s.tracks(limit=4, floor=3); s.adjust(8)
    s.save(sys.argv[2]); print('DONE', round(time.time() - t0), 's')
