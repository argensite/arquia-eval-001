import unittest
import robust
from trial import b, generate, schedule, ARMS


class Stress(unittest.TestCase):
    def test_alternatives_and_harm(self):
        for family in b.FAMILIES:
            ticks=generate(family,177)
            schedules=[schedule(a,ticks,robust)[0] for a in ARMS]
            self.assertTrue(all(s['rounds'][0]==schedules[0]['rounds'][0] for s in schedules))
            for s in schedules:
                for step in s['rounds']:
                    for row in step['options']:
                        self.assertEqual(len(row['worlds']),3)
                        if row['now']==step['choices']['candidate']:
                            self.assertFalse(row['objections'])

    def test_unseen_suffix(self):
        seq=generate('withdrawals',917)
        alt=seq[:9]+generate('burst',777)[9:]
        for arm in ('reinforced','candidate'):
            self.assertEqual(*[schedule(arm,x,robust)[0]['rounds'][:9] for x in (seq,alt)])
