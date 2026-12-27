import unittest
import study as b
import replan as r
from offline import search


class Hindsight(unittest.TestCase):
    def test_compare_enumeration(self):
        for i in range(50):
            ticks = b.generate(b.FAMILIES[i%4], 4400+i, True)
            ref,_ = b.run('reinforced', ticks)
            exhaustive = r.retrospective(ticks,ref,3)
            self.assertEqual(search(ticks,ref,13)['found'],
                             bool(exhaustive['counts']['everyone']))

    def test_improving_witness_and_fixed_prefix(self):
        ticks = [dict(slots=1, available=[0], arrivals=[]) for _ in range(16)]
        for t,s in [(0,0),(1,1)]:
            ticks[t].update(available=[s],arrivals=[
                dict(id=t, person=0, arrival=t, deadline=t, cost=1, units=1, eligible=[s])])
        actions = [((0,0),)]+[()]*15
        ref = dict(metrics=b.audit(ticks,actions),actions=actions)
        self.assertTrue(search(ticks,ref,1)['found'])
        self.assertFalse(search(ticks,ref,2)['found'])
