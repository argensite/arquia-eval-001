import unittest
import continuity
import robust
from trial import b, generate, schedule


class Continuity(unittest.TestCase):
    def test_equal_access_to_plans(self):
        for family in b.FAMILIES:
            ticks=generate(family,917)
            a=schedule('reinforced',ticks,continuity)[0]
            c=schedule('reinforced',ticks,robust)[0]
            self.assertEqual(a['actions'],c['actions'])
            records={}
            for tick,step in zip(ticks,a['rounds']):
                records.update(tick['register'])
                ref=step['choices']['reinforced']
                new=step['choices']['candidate']
                self.assertGreaterEqual(len(new),len(ref))
                self.assertTrue({k for k,s in ref if records[k][2]}<=dict(new).keys())
                self.assertFalse(next(x['objections'] for x in step['options'] if x['now']==new))
