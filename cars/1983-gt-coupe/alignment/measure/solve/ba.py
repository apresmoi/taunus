"""Bundle adjustment with a focal length and an image centre of its own for every photo.

A phone's lens moves: it focuses (which changes the focal length by up to 2 %) and it steadies the picture (which shifts
the image centre). One lens for all photos, as in the first solution, turns both into wrong places of the cameras.

State: per photo R (world to camera), C (centre), f, cx, cy; for the main lens k1 k2 p1 p2 and the pixel's aspect; points X.
"""
import numpy as np
import scipy.sparse as sp
from scipy.linalg import cho_factor, cho_solve

from lensmodel import NG, SLENS, radial, upgrade

NC = 15  # parameters per photo: turn 3, centre 3, f, cx, cy, turn and shift while the picture is read out, 3 + 3; shared: see lensmodel.py
ROWS = 1868.  # a phone reads its sensor row by row: `when` runs from -.5 at the first row to .5 at the last


def skew(v):
    o = np.zeros(len(v))
    return np.stack([np.stack([o, -v[:, 2], v[:, 1]], 1), np.stack([v[:, 2], o, -v[:, 0]], 1), np.stack([-v[:, 1], v[:, 0], o], 1)], 1)


def expm(w):
    a = np.linalg.norm(w, axis=1)[:, None, None]
    k = skew(w)
    s = np.where(a > 1e-9, np.sin(a) / np.maximum(a, 1e-12), 1.0)
    c = np.where(a > 1e-9, (1 - np.cos(a)) / np.maximum(a, 1e-12) ** 2, 0.5)
    return np.eye(3) + s * k + c * (k @ k)


class Scene:
    """cams: dict of arrays R (n,3,3), C (n,3), f (n), c (n,2), main (n) bool; lens: 6; X (m,3)
    obs: cam index, point index, uv (raw pixels), sigma (pixels)"""

    def __init__(self, R, C, f, c, main, lens, X, ci, pi, uv, sigma, focus=None, spin=None, slide=None):
        self.R, self.C, self.f, self.c = R.copy(), C.copy(), f.copy(), c.copy()
        self.spin = np.zeros((len(f), 3)) if spin is None else spin.copy()
        self.slide = np.zeros((len(f), 3)) if slide is None else slide.copy()
        self.sspin, self.sslide = 5e-4, 2.5e-3    # how much a photo may turn (radians) and move (metres) while it is read
        self.main, self.lens, self.X = main.astype(float), upgrade(lens).copy(), X.copy()
        self.focus = focus if focus is not None else np.zeros(len(f))
        self.ci, self.pi, self.uv, self.sigma = ci, pi, uv, sigma
        self.f0, self.c0, self.lens0 = f.copy(), c.copy(), lens.copy()
        self.sf, self.sc = 0.012, 12.0          # how far f (relative) and the centre (pixels) may wander
        self.slens = SLENS
        self.when = uv[:, 1] / ROWS - .5
        self.extra = []                          # functions of the scene that add constraints: return (residuals, rows of J on cameras)

    def project(self, ci, X, jac=False, when=None):
        when = self.when if when is None else when
        Xc = np.einsum('nij,nj->ni', self.R[ci], X - self.C[ci] - self.slide[ci] * when[:, None])
        Xc = np.einsum('nij,nj->ni', expm(self.spin[ci] * when[:, None]), Xc)
        z = Xc[:, 2]
        x, y = Xc[:, 0] / z, Xc[:, 1] / z
        a = self.lens[7]
        r2 = x * x + y * y
        m, fo = self.main[ci], self.focus[ci]
        d, dd = radial(self.lens, fo, m, r2)
        xd, yd = x * d, y * d
        f = self.f[ci]
        uv = np.stack([f * xd + self.c[ci, 0], f * a * yd + self.c[ci, 1]], 1)
        if not jac:
            return uv, z
        xy = 2 * x * y * dd
        D = np.stack([np.stack([d + 2 * x * x * dd, xy], 1), np.stack([xy, d + 2 * y * y * dd], 1)], 1)
        P = np.zeros((len(x), 2, 3))
        P[:, 0, 0] = P[:, 1, 1] = 1 / z
        P[:, 0, 2], P[:, 1, 2] = -x / z, -y / z
        F = D @ P
        F[:, 0] *= f[:, None]
        F[:, 1] *= (f * a)[:, None]
        JX = F @ expm(self.spin[ci] * when[:, None]) @ self.R[ci]
        Jc = np.zeros((len(x), 2, NC))
        Jc[:, :, :3] = -F @ skew(Xc)
        Jc[:, :, 3:6] = -JX
        Jc[:, 0, 6], Jc[:, 1, 6] = xd, a * yd
        Jc[:, 0, 7] = Jc[:, 1, 8] = 1
        Jc[:, :, 9:15] = Jc[:, :, :6] * when[:, None, None]
        Jg = np.zeros((len(x), 2, NG))
        q = f * m
        for i in range(6):
            q = q * r2
            Jg[:, 0, i], Jg[:, 1, i] = q * x, q * a * y
        Jg[:, 0, 6], Jg[:, 1, 6] = Jg[:, 0, 0] * fo, Jg[:, 1, 0] * fo
        Jg[:, 1, 7] = f * yd
        return uv, z, Jc, JX, Jg

    def residuals(self):
        uv, z = self.project(self.ci, self.X[self.pi])
        r = (uv - self.uv) / self.sigma[:, None]
        r[z <= 1e-3] = 1e3
        return r

    def weights(self, r, scale):
        """Cauchy weights: a wrong match counts for little."""
        e2 = (r ** 2).sum(1) / scale ** 2
        return 1 / (1 + e2)

    def cost(self, r, scale):
        c = scale ** 2 * np.log1p((r ** 2).sum(1) / scale ** 2).sum()
        c += (((self.f / self.f0 - 1) / self.sf) ** 2).sum() + (((self.c - self.c0) / self.sc) ** 2).sum()
        c += (((self.lens - self.lens0) / self.slens) ** 2).sum()
        c += ((self.spin / self.sspin) ** 2).sum() + ((self.slide / self.sslide) ** 2).sum()
        for e in self.extra:
            c += (e(self)[0] ** 2).sum()
        return c

    def normal(self, scale):
        n, m = len(self.f), len(self.X)
        uv, z, Jc, JX, Jg = self.project(self.ci, self.X[self.pi], jac=True)
        r = (uv - self.uv) / self.sigma[:, None]
        bad = z <= 1e-3
        w = np.sqrt(self.weights(r, scale))
        w[bad] = 0
        s = (w / self.sigma)[:, None, None]
        r = r * w[:, None]
        Jc, JX, Jg = Jc * s, JX * s, Jg * s
        N = n * NC + NG
        U = np.zeros((N, N))
        blocks = np.zeros((n, NC, NC))
        np.add.at(blocks, self.ci, np.einsum('nki,nkj->nij', Jc, Jc))
        for i in range(n):
            U[i * NC:(i + 1) * NC, i * NC:(i + 1) * NC] = blocks[i]
        cg = np.zeros((n, NC, NG))
        np.add.at(cg, self.ci, np.einsum('nki,nkj->nij', Jc, Jg))
        U[:n * NC, n * NC:] = cg.reshape(n * NC, NG)
        U[n * NC:, :n * NC] = U[:n * NC, n * NC:].T
        U[n * NC:, n * NC:] = np.einsum('nki,nkj->ij', Jg, Jg)
        b = np.zeros(N)
        bc = np.zeros((n, NC))
        np.add.at(bc, self.ci, np.einsum('nki,nk->ni', Jc, r))
        b[:n * NC] = bc.ravel()
        b[n * NC:] = np.einsum('nki,nk->i', Jg, r)
        # priors
        sf = np.broadcast_to(self.sf, n)
        for i in range(n):
            j = i * NC
            U[j + 6, j + 6] += 1 / (self.f0[i] * sf[i]) ** 2
            b[j + 6] += (self.f[i] - self.f0[i]) / (self.f0[i] * sf[i]) ** 2
            for k in (0, 1):
                U[j + 7 + k, j + 7 + k] += 1 / self.sc ** 2
                b[j + 7 + k] += (self.c[i, k] - self.c0[i, k]) / self.sc ** 2
        for i in range(n):
            for k in range(3):
                for j, v, w in ((i * NC + 9 + k, self.spin[i, k], self.sspin), (i * NC + 12 + k, self.slide[i, k], self.sslide)):
                    U[j, j] += 1 / w ** 2
                    b[j] += v / w ** 2
        j = n * NC
        U[range(j, j + NG), range(j, j + NG)] += 1 / self.slens ** 2
        b[j:] += (self.lens - self.lens0) / self.slens ** 2
        for e in self.extra:
            re, Je = e(self)
            U += Je.T @ Je
            b += Je.T @ re
        V = np.zeros((m, 3, 3))
        np.add.at(V, self.pi, np.einsum('nki,nkj->nij', JX, JX))
        bp = np.zeros((m, 3))
        np.add.at(bp, self.pi, np.einsum('nki,nk->ni', JX, r))
        Wc = np.einsum('nki,nkj->nij', Jc, JX)          # per observation 9 x 3
        Wg = np.zeros((m, NG, 3))
        np.add.at(Wg, self.pi, np.einsum('nki,nkj->nij', Jg, JX))
        return U, b, V, bp, Wc, Wg

    def reduce(self, U, b, V, bp, Wc, Wg, damp):
        n, m = len(self.f), len(self.X)
        N = n * NC + NG
        d = np.einsum('nii->ni', V)
        Vd = V + damp * np.einsum('ni,ij->nij', np.maximum(d, 1e-9 * d.max()), np.eye(3))
        Vi = np.linalg.inv(Vd)
        no = len(self.ci)
        rows = (self.ci[:, None, None] * NC + np.arange(NC)[None, :, None]).repeat(3, 2)
        cols = (self.pi[:, None, None] * 3 + np.arange(3)[None, None, :]).repeat(NC, 1)
        rg = np.broadcast_to(n * NC + np.arange(NG)[None, :, None], (m, NG, 3))
        cgp = np.broadcast_to(np.arange(m)[:, None, None] * 3 + np.arange(3)[None, None, :], (m, NG, 3))
        W = sp.csr_matrix((np.concatenate([Wc.ravel(), Wg.ravel()]), (np.concatenate([rows.ravel(), rg.ravel()]), np.concatenate([cols.ravel(), cgp.ravel()]))), shape=(N, 3 * m))
        Vs = sp.bsr_matrix((Vi, np.arange(m), np.arange(m + 1)), shape=(3 * m, 3 * m)).tocsr()
        WV = W @ Vs
        S = U - (WV @ W.T).toarray()
        S[range(N), range(N)] += damp * np.maximum(np.diag(U), 1e-12)
        g = b - WV @ bp.ravel()
        return S, g, W, Vi

    def step(self, dc, dp):
        n = len(self.f)
        d = dc[:n * NC].reshape(n, NC)
        new = object.__new__(Scene)
        new.__dict__.update(self.__dict__)
        new.R = expm(d[:, :3]) @ self.R
        u, _, vt = np.linalg.svd(new.R)
        new.R = u @ vt
        new.C, new.f, new.c = self.C + d[:, 3:6], self.f + d[:, 6], self.c + d[:, 7:9]
        new.spin, new.slide = self.spin + d[:, 9:12], self.slide + d[:, 12:15]
        new.lens, new.X = self.lens + dc[n * NC:], self.X + dp
        return new

    def solve(self, rounds=12, scale=2.0, damp=1e-4, fixed=(), quiet=False):
        """Levenberg-Marquardt. `fixed`: indices of camera parameters that stay (the gauge)."""
        me = self
        cost = me.cost(me.residuals(), scale)
        for k in range(rounds):
            parts = me.normal(scale)
            done = False
            for _ in range(8):
                S, g, W, Vi = me.reduce(*parts, damp)
                for j in fixed:
                    S[j, :] = 0; S[:, j] = 0; S[j, j] = 1; g[j] = 0
                dc = -cho_solve(cho_factor(S), g)
                dp = -np.einsum('nij,nj->ni', Vi, parts[3] + (W.T @ dc).reshape(-1, 3))
                new = me.step(dc, dp)
                c = new.cost(new.residuals(), scale)
                if c < cost:
                    done = True
                    break
                damp *= 6
            if not done:
                break
            gain = (cost - c) / cost
            me, cost, damp = new, c, max(damp / 6, 1e-9)
            if not quiet:
                r = np.sqrt((me.residuals() ** 2).sum(1))
                print(f'  round {k}: cost {cost:.0f}, median {np.median(r):.3f} sigma, damp {damp:.1e}', flush=True)
            if gain < 1e-5:
                break
        return me

    def covariance(self, scale=2.0, fixed=()):
        """Covariance of the camera parameters, for unit weight; points follow with point_cov."""
        parts = self.normal(scale)
        S, g, W, Vi = self.reduce(*parts, 1e-9)
        for j in fixed:
            S[j, :] = 0; S[:, j] = 0; S[j, j] = 1
        return np.linalg.inv(S), W, Vi
