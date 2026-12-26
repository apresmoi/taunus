"""Quick checks for the moving-mic method. Run python -B test_runs.py from this folder."""
import json
import unittest

import numpy as np

import plan
import runs
from car import Car
from places import NOISE
from events import measure
from pair import RATE, Mic


class TestRuns(unittest.TestCase):
    def test_plan(self):
        self.assertEqual(len(plan.choose()), 13)
        rows = json.loads((NOISE / 'runs-next.json').read_text())['runs']
        self.assertEqual(len(rows), 13)
        for row in rows:
            place = plan.PLACES[row['notes']]
            np.testing.assert_allclose(np.array(row['moving']['position'])*100, place)
            np.testing.assert_allclose(np.array(row['fixed']['position'])*100, plan.PLACES['driver ledge middle'])
            self.assertEqual(row.get('click_distance'), .4 if place[1] < 20 else None)

    def test_sign_and_repeat(self):
        x = np.zeros(RATE)
        x[24000:24100] = np.random.default_rng(0).normal(size=100)
        mics = [Mic(name, name, np.array([i, 0, 0]), np.roll(x, i*60), RATE, 0)
                for i, name in enumerate(('fixed', 'moving'))]
        e = measure(mics, [.5], (1200, 18000), 'start', 346)
        self.assertAlmostEqual(e['delay'], 60, delta=1)
        pair = dict(fixed=[0, 1, 1], moving=[1, 1, 1], speed=346, clock={'error': 4})
        car = Car()
        self.assertGreater(len(car.names), 900)
        result = car.locate([dict(e, run=1), dict(e, run=2)], {1: pair, 2: pair})
        self.assertEqual(result['baselines'], 1)
        self.assertAlmostEqual(sum(p['share'] for p in result['parts']), 1, places=5)
        self.assertIsNone(car.locate([dict(e, run=1, delay=None)], {1: pair})['position'])

    def test_wrap(self):
        a = dict(kind='idle', angle=715, signature=[0, 1, 2, 3])
        self.assertLess(runs.difference(a, dict(a, angle=10)), 1)
        self.assertGreater(runs.difference(a, dict(a, angle=180)), 1)
        self.assertGreater(runs.difference(a, dict(a, signature=[20, 0, 0, 0])), 1)
        f = dict(clear=True, nextDegrees=[180]*4, firstAngle=175, relativeDb=[-7, 0, 0, 0], quieterSlot=1)
        g = dict(f, firstAngle=5, relativeDb=[0, -7, 0, 0], quieterSlot=2)
        group = [dict(belt_off=None, engine=dict(firings=p, patternMatch=.9)) for p in (f, g)]
        result = runs.balance(group, 3)
        self.assertEqual(result['quieterSlot'], 1)
        self.assertEqual(result['cylinders'], [3, 4, 2, 1])

    def test_belt_position(self):
        r = dict(id=1, fixed=[0, 1, 1], moving=[1, 1, 1], engine={'idleRpm': 830}, belt_off=None)
        group = [r, dict(r, id=2, belt_off='ac'), dict(r, id=3, moving=[0, 1, 2], belt_off='ac')]
        same, different = runs.belts(group, [dict(id='whistle', events=[dict(kind='tone', run=1, db=[-40, -43])])])
        self.assertEqual(same['disappeared'], ['whistle'])
        self.assertFalse(different['disappeared'])
        self.assertIn('warning', different)


if __name__ == '__main__':
    unittest.main()
