"""Small artificial checks for the four-channel analysis."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import numpy as np

from day import RATE, attack
import beat
import paths
from snaps import PRIOR, START, SLOPE, CAMS, fit, model, phone, unpack
from maps import region
import publish
from sound import Mic
import spark
import starts
import ticks


class TestDay(unittest.TestCase):
    def test_heat(self):
        log = np.array([-10., 0., -1., -6.])
        area = np.ones(4)
        near, share = publish.heat(log, area, 20)
        far, _ = publish.heat(log, area, 50)
        self.assertEqual(share, 0)
        self.assertEqual(near.tobytes(), bytes([0, 255, 94, 1]))
        self.assertEqual(far.max(), 128)
        wide, _ = publish.heat(np.zeros(4), area, 20)
        self.assertLess(wide.max(), far.max())

    def test_backup(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            site, backup = root/'site', root/'backup'
            site.mkdir()
            old = dict(noises=[dict(heat='one.heat', audio='one.m4a')])
            (site/'noise.json').write_text(json.dumps(old))
            for name in ('one.heat', 'one.m4a', 'placed.json'):
                (site/name).write_bytes(b'old')
            with patch.multiple(publish, SITE=site, BACKUP=backup, OUT=root/'run'):
                self.assertEqual(publish.original(), old)
                (site/'one.heat').write_bytes(b'new')
                self.assertEqual(publish.original(), old)
            self.assertEqual((backup/'one.heat').read_bytes(), b'old')
            self.assertFalse((backup/'placed.json').exists())
            self.assertEqual((site/'placed.json').read_bytes(), b'old')

    def test_first_step(self):
        z = np.random.default_rng(8).normal(0, .0001, 6000)
        z[4690:4695] += .01
        z[4781:4790] += .5
        z[4810:4821] += .9
        self.assertAlmostEqual(attack(z)[0], 4781, delta=2)

    def test_rise(self):
        angle = np.arange(720*spark.STEP)/spark.STEP
        pulse = np.where(angle > 700, angle-700, angle+20)          # climbs from 700, over the end of the cycle, to 10
        curve = 1+np.interp(pulse, [0, 30, 130], [0, 6, 0])
        start, top = spark.rise(curve, -40, 60, .3)
        self.assertAlmostEqual(start, -11, delta=1)
        self.assertAlmostEqual(top, 10, delta=3)

    def test_onset(self):
        x = np.random.default_rng(4).normal(0, .01, 600)
        x[400:] += np.random.default_rng(5).normal(0, .3, 200)
        self.assertAlmostEqual(ticks.onset(x), 400, delta=3)

    def test_place(self):
        source = np.array([.21, .69, 1.21])
        rng = np.random.default_rng(6)
        heard = []
        for place in (1, 6)*3:                                  # battery ledge and bumper, in turn
            m = np.vstack([PRIOR[0], PRIOR[place], [-.15, 1.32, 1.65], [.02, 1.31, 1.65]])
            at = np.linalg.norm(m-source, axis=1)*RATE/345+rng.normal(0, 2, 4)
            heard.append(dict(rest=place, at=(at-at[0]).tolist(), spread=[2, 3, 3, 3], position=m.tolist()))
        points = source+np.array([[0, 0, 0], [.2, 0, 0], [0, -.3, 0], [0, 0, .3], [-.4, -.3, 0]])
        self.assertEqual(ticks.score(points, heard, 345).argmax(), 0)
        fits = ticks.rivals(points, heard, 345, {'far': [4, 2], 'it': [0], 'beside': [1]})
        self.assertGreater(fits['it'], 90)
        self.assertEqual(sum(fits.values()), 100)
        for tick in heard:
            tick['spread'] = [2, 40, 40, 40]
        with self.assertRaises(ValueError):                     # nothing to go by must not look like a perfect fit
            ticks.score(points, heard, 345)

    def test_way_round(self):
        mic, behind, beside = np.array([-.3, .6, 1.2]), [.3, .6, 1.2], [-.3, 1.2, 1.6]
        with patch.object(paths, 'SIZE', (90, 90, 100)):
            solid = np.zeros(paths.SIZE, bool)
            np.testing.assert_allclose(paths.look(paths.ways(solid, mic), [behind, beside]), [.6, np.hypot(.6, .4)], atol=.02)
            top = 60                                            # a wall in the middle that ends 90 cm above the floor
            solid[paths.cell([[0, 0, 0]])[0, 0], :top] = True
            over = 2*np.hypot(.3, top*paths.CELL-.6)
            way = paths.look(paths.ways(solid, mic), [behind, beside, [0, 9, 0]])
            np.testing.assert_allclose(way[:2], [over, np.hypot(.6, .4)], atol=.03)
            self.assertEqual(way[2], np.inf)

    def test_beats(self):
        turns = np.linspace(0, 100, 7000)                       # 100 turns in 7 s
        at = np.arange(7000)/1000
        for rate in (1, beat.TURNS['compressor']):
            sound = np.random.default_rng(9).normal(0, .001, 7*RATE)
            for turn in np.arange(1, 99, 1/rate):
                k = round(turn*.07*RATE)
                sound[k:k+400] += np.random.default_rng(k).normal(0, .1, 400)
            mic = Mic('fixed', 'fixed', np.zeros(3), sound, RATE, 0.)
            strength = np.mean(beat.beats(mic, at, turns, (.1, 6.9)), 0)
            self.assertAlmostEqual(beat.BEATS[strength.argmax()], rate, delta=.011)

    def test_steer(self):
        points = np.random.default_rng(10).uniform([-.5, .2, .8], [.5, .9, 1.7], (400, 3))
        m = np.vstack([PRIOR[0], PRIOR[1], [-.15, 1.32, 1.65], [.02, 1.31, 1.65]])
        way = [np.linalg.norm(points-p, axis=1)*RATE/345 for p in m]
        curves = np.random.default_rng(11).normal(0, .1, (6, 2*starts.REACH+1))
        for curve, (p, q) in zip(curves, starts.PAIRS):
            curve[round(way[q][7]-way[p][7])+starts.REACH] += 3
        way[0][3] = np.inf                                      # boxed in
        score = starts.steer({'a': curves}, {'a': 9}, {'a': way})
        self.assertEqual(score.argmax(), 7)
        self.assertTrue(np.isfinite(score).all())
        rows = curves+np.random.default_rng(12).normal(0, .1, (20, *curves.shape))
        key = 'battery', 'v3'
        far = np.linalg.norm(points-points[7], axis=1).argmax()
        with patch.multiple(starts, likeness=lambda *_: {key: rows}, travel=lambda *_: {key: way}):
            found = starts.settle(None, points, {'far': [far], 'it': [7]}, None)
        self.assertGreater(found['fitsBest']['it'], 90)
        self.assertLess(np.linalg.norm(points[starts.density(points, found['draws']).argmax()]-points[7]), .15)

    def test_usual(self):
        rng = np.random.default_rng(7)
        lag, error = starts.usual(np.r_[rng.normal(-40, 6, 200), rng.uniform(-170, 170, 150)])
        self.assertAlmostEqual(lag, -40, delta=6)
        self.assertLess(error, 8)

    def test_rhythm(self):
        found = ticks.rhythm()
        self.assertTrue(all(a > b for a, b in zip(found['bouncesMs'], found['bouncesMs'][1:])))

    def test_cycles(self):
        starts = np.r_[np.arange(5)*.14, 2+np.arange(4)*.14]
        a, b = spark.cycles(starts[:, None])
        self.assertEqual(len(a), 7)
        np.testing.assert_allclose(b-a, .14)
        x = np.zeros(RATE)
        x[round(.14*RATE):round(.28*RATE)] = 1
        means = spark.fold(x, 0, a[:2], b[:2]).mean(1)
        np.testing.assert_allclose(means, [0, 1], atol=.01)

    def test_clocks(self):
        rng = np.random.default_rng(1)
        i = np.repeat(np.arange(4), 12)
        t = np.tile(np.linspace(30, 152, 12), 4)
        j = np.ones_like(i)
        j[-12:] = np.tile([1, 2, 3, 4], 3)
        c = CAMS['v3']
        C = np.tile(c['C'], (len(i), 1))
        R = np.tile(c['R'], (len(i), 1, 1))
        q = rng.uniform([-.55, .90, 1.1], [.55, 1.23, 1.65], (len(i), 3))
        z = np.linalg.norm(q-C, axis=1)
        sens = np.concatenate([C[:, None, :] + phone(0)@R,
                               PRIOR[np.zeros_like(i), None, :], PRIOR[j, None, :]], axis=1)
        travel = np.linalg.norm(sens-q[:, None, :], axis=2)*RATE/349
        dt = travel[:, 1:]-travel[:, :1]
        bias = np.array([[14, -4], [8, -7], [50, 45], [88, 97]])
        dt[:, 1:] += bias[i] + SLOPE[i]*(t[:, None]-START[i])
        data = (i, t, j, dt, C, R, (q-C)/z[:, None], z, np.full(len(i), .02), None)
        x = fit(data, {}).x
        np.testing.assert_allclose(unpack(x)[1], bias, atol=1)
        self.assertLess(np.max(np.abs(model(data, x))), 1)

    def test_surface_and_screen(self):
        class Mesh:
            points = np.array([[0, .7, 1.4], [.5, .3, 1.9], [-.5, .3, 1.9]])
            area = np.ones(3)
            names = [('test', 'test')]
            part = np.zeros(3, int)
        rows, group = {}, []
        for i in range(1, 7):
            m = np.vstack([PRIOR[0], PRIOR[i], [-.15, 1.34, 1.6], [.01, 1.34, 1.6]])
            d = np.linalg.norm(m-Mesh.points[0], axis=1)*RATE/349
            rows[i] = dict(fixed=m[0], moving=m[1], phone=list(m[2:]), video=1,
                           engine=dict(start=0), place='bumper' if i==6 else str(i), speed=349)
            group.append(dict(kind='idle', run=i, direct=(d[1:]-d[0]).tolist()))
        hit = region(Mesh(), group, rows)
        self.assertNotIn('bumper', hit['delays'])
        np.testing.assert_allclose(hit['position']['bestPoint'], Mesh.points[0])


if __name__ == '__main__':
    unittest.main()
