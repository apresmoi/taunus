"""From arrival times to positions, with honest errors.

A sound made at point p at time t is found in recorder r at sample  t + distance(p, mic) * K + offset(r).
Known spots reveal the offsets. Known offsets then reveal the spot of any other sound.
"""
from itertools import product

import numpy as np
from scipy.optimize import least_squares

# How often one mic's arrival time is wrong, and by how many samples. Late: something blocks the direct path, so only a
# detour is heard. Early: a leftover of an echo in the reference mic is taken for the direct sound.
WRONG = ((0.12, 45.0), (0.06, -40.0))


class Clock:
    """Offsets of all recorders (samples) with their joint uncertainty, and samples per model unit."""

    def __init__(self, recorders, offsets, covariance, per_unit, per_unit_error, weight=1.0):
        self.recorders = list(recorders)
        self.offsets = np.asarray(offsets, float)
        self.covariance = np.asarray(covariance, float)
        self.per_unit, self.per_unit_error, self.weight = per_unit, per_unit_error, weight
        self.drifts, self.middle = {}, 0.0

    def shifts(self):
        return dict(zip(self.recorders, self.offsets))

    def at(self, t):
        """The same clock with its offsets as they are at shared time t."""
        moved = [o + self.drifts.get(r, 0.0) * (t - self.middle) for r, o in zip(self.recorders, self.offsets)]
        return Clock(self.recorders, moved, self.covariance, self.per_unit, self.per_unit_error, self.weight)

    def error(self, a, b):
        i, j = self.recorders.index(a), self.recorders.index(b)
        c = self.covariance
        return float(np.sqrt(max(c[i, i] + c[j, j] - 2 * c[i, j], 0)))


def clock_from_pairs(recorders, master, pairs, per_unit, per_unit_error, weight=1.0):
    """Clock offsets known only as differences: [{"later": a, "than": b, "samples": s, "error": e}, ...]."""
    free = [r for r in recorders if r != master]
    rows, values, errors = [], [], []
    for p in pairs:
        rows.append([(r == p["later"]) - (r == p["than"]) for r in free])
        values.append(p["samples"])
        errors.append(p["error"])
    a, w = np.array(rows, float), 1 / np.array(errors, float) ** 2
    information = (a * w[:, None]).T @ a + 1e-9 * np.eye(len(free))
    covariance = np.linalg.inv(information)
    solution = covariance @ (a * w[:, None]).T @ np.array(values, float)
    n = len(recorders)
    offsets, full = np.zeros(n), np.zeros((n, n))
    index = [recorders.index(r) for r in free]
    offsets[index] = solution
    full[np.ix_(index, index)] = covariance
    return Clock(recorders, offsets, full, per_unit, per_unit_error, weight)


def soften(z, early=3.0, late=1.0):
    """Limit the pull of outliers. Late arrivals (z > 0) are common, early ones are nearly impossible."""
    limit = np.where(z > 0, late, early)
    size = np.abs(z)
    return np.sign(z) * np.where(size <= limit, size, np.sqrt(np.maximum(2 * limit * size - limit ** 2, 0)))


def solve_clocks(mics, master, spots, per_unit, per_unit_error, position_error=0.03, drift_errors=None):
    """Offsets of all recorders from sounds made at known spots.

    spots: [{"name", "position", "time", "delays": {mic: (samples, error)}}]. Within the given errors it also corrects
    the model's scale, the drift of each clock (samples per second) and the position of every spot.
    The Clock also carries the leftover per spot and mic, and the overall misfit (about 1 if all is well)."""
    recorders = list(dict.fromkeys(m.recorder for m in mics))
    free = [r for r in recorders if r != master]
    place = {m.name: m for m in mics}
    n, k = len(free), len(spots)
    slack = np.array([(drift_errors or {}).get(r, 0.0) for r in free]) + 1e-6
    middle = float(np.mean([s.get("time", 0.0) for s in spots]))

    def unpack(x):
        drifts = dict(zip(free, x[n:2 * n] * slack))
        return ({master: 0.0, **dict(zip(free, x[:n]))}, {master: 0.0, **drifts}, per_unit * (1 + x[2 * n] * per_unit_error),
                x[2 * n + 1:2 * n + 1 + k], x[2 * n + 1 + k:].reshape(k, 3) * position_error)

    def misfits(x):
        offsets, drifts, per, times, moves = unpack(x)
        rows = []
        for s, t, move in zip(spots, times, moves):
            for name, (heard, error) in s["delays"].items():
                m = place[name]
                clock = offsets[m.recorder] + drifts[m.recorder] * (s.get("time", 0.0) - middle)
                rows.append((heard - t - clock - per * np.linalg.norm(np.asarray(s["position"]) + move - m.position), error, s["name"], name))
        return rows

    def cost(x):
        z = np.array([gap / error for gap, error, *_ in misfits(x)])
        return np.r_[soften(z), x[n:2 * n + 1], x[2 * n + 1 + k:]]

    # Start from simple differences, then refine.
    x0 = np.zeros(2 * n + 1 + 4 * k)
    ready = [{name: v[0] - per_unit * np.linalg.norm(np.asarray(s["position"]) - place[name].position)
              for name, v in s["delays"].items()} for s in spots]
    of = lambda row, r: [v for name, v in row.items() if place[name].recorder == r]
    for i, r in enumerate(free):
        guesses = [min(of(row, r)) - min(of(row, master)) for row in ready if of(row, r) and of(row, master)]
        x0[i] = np.median(guesses) if guesses else 0.0
    known = {master: 0.0, **dict(zip(free, x0[:n]))}
    for j, row in enumerate(ready):
        x0[2 * n + 1 + j] = np.median([v - known[place[name].recorder] for name, v in row.items()])
    fit = least_squares(cost, x0, x_scale=np.r_[np.full(n, 10.0), np.ones(n + 1), np.full(k, 10.0), np.ones(3 * k)])
    covariance = np.linalg.inv(fit.jac.T @ fit.jac + 1e-9 * np.eye(len(x0)))
    spare = max(sum(len(s["delays"]) for s in spots) - n - k, 1)
    covariance *= max(1.0, 2 * fit.cost / spare)
    offsets, drifts, per, _, _ = unpack(fit.x)
    index = [recorders.index(r) for r in free]
    full = np.zeros((len(recorders), len(recorders)))
    full[np.ix_(index, index)] = covariance[:n, :n]
    clock = Clock(recorders, [offsets[r] for r in recorders], full, per, per_unit * per_unit_error * np.sqrt(covariance[2 * n, 2 * n]))
    clock.drifts, clock.middle, clock.misfit, clock.leftovers = drifts, middle, float(2 * fit.cost / spare), {}
    for gap, error, spot, name in misfits(fit.x):
        clock.leftovers.setdefault(spot, {})[name] = round(float(gap), 1)
    return clock


def log_likelihood(points, delays, mics, clocks):
    """How well each point explains the arrival times (0 = best point). Averages over everything uncertain:
    the clocks, the model's scale, and the chance that one mic's arrival time is wrong."""
    place = {m.name: m for m in mics}
    names = [n for n in delays if n in place]
    heard = np.array([delays[n][0] for n in names])
    errors = np.array([delays[n][1] for n in names])
    distance = np.stack([np.linalg.norm(points - place[n].position, axis=1) for n in names], 1)
    ones = np.ones(len(names))
    total = np.full(len(points), -np.inf)
    for clock, (stretch, share) in product(clocks, ((-1.22, 0.3), (0.0, 0.4), (1.22, 0.3))):
        belongs = np.array([[place[n].recorder == r for r in clock.recorders] for n in names], float)
        gaps = heard - belongs @ clock.offsets - distance * (clock.per_unit + stretch * clock.per_unit_error)
        shared = belongs @ clock.covariance @ belongs.T
        cases = [(1 - sum(odds for odds, _ in WRONG), 0.0, 0)]
        if len(names) > 2:
            cases += [(odds / len(names), error, i) for odds, error in WRONG for i in range(len(names))]
        for odds, error, wrong in cases:
            covariance, g = np.diag(errors ** 2) + shared, gaps - error * (np.arange(len(names)) == wrong)
            covariance[wrong, wrong] += error ** 2
            inverse = np.linalg.inv(covariance)
            weight = ones @ inverse @ ones
            inner = inverse - np.outer(inverse @ ones, ones @ inverse) / weight     # the moment of the sound is unknown
            fit = -0.5 * np.einsum("ij,jk,ik->i", g, inner, g)
            fit += np.log(clock.weight * share * odds) - 0.5 * (np.linalg.slogdet(covariance)[1] + np.log(weight))
            total = np.logaddexp(total, fit)
    return total - total.max()


def summarise(points, logs, weights=None):
    """Centre and spread (one standard deviation per axis) of a position probability."""
    p = np.exp(logs) * (1 if weights is None else weights)
    p = p / p.sum()
    centre = p @ points
    return centre, np.sqrt(p @ (points - centre) ** 2)


def grid(low, high, step):
    axes = [np.arange(a, b + step, step) for a, b in zip(low, high)]
    return np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)


def best_misfit(points, delays, mics, clock):
    """Smallest chi-square any point reaches with the most likely clock. Near the number of spare timings if all is well."""
    place = {m.name: m for m in mics}
    names = [n for n in delays if n in place]
    belongs = np.array([[place[n].recorder == r for r in clock.recorders] for n in names], float)
    distance = np.stack([np.linalg.norm(points - place[n].position, axis=1) for n in names], 1)
    gaps = np.array([delays[n][0] for n in names]) - belongs @ clock.offsets - distance * clock.per_unit
    inverse = np.linalg.inv(np.diag([delays[n][1] ** 2 for n in names]) + belongs @ clock.covariance @ belongs.T)
    ones = np.ones(len(names))
    inner = inverse - np.outer(inverse @ ones, ones @ inverse) / (ones @ inverse @ ones)
    return float(np.einsum("ij,jk,ik->i", gaps, inner, gaps).min())
