import unittest
import study as b
import replan as r


def job(i, deadline=1, cost=1, units=1):
    return dict(id=i,person=i,arrival=0,deadline=deadline,cost=cost,units=units,eligible=[0])


class Planning(unittest.TestCase):
    def setUp(self):
        self.tick = dict(available=[0],slots=2,arrivals=[])
        self.loss = [0]*6
        self.loads = [0]*3

    def pick(self, arm, jobs, past=None):
        return r.choose(arm,0,self.tick,{j['id']:j for j in jobs},past or [],self.loss,self.loads)

    def test_urgent_first(self):
        self.loss[1]=7
        for arm in (r.CONTROL,r.CANDIDATE):
            self.assertEqual(self.pick(arm,[job(0,0,2),job(1,0)]),((0,0),))

    def test_rolling_quota(self):
        jobs = {0:job(0),1:job(1)}
        rows = list(r.forecasts(0,self.tick,jobs,[[0]],self.loss,self.loads))
        self.assertTrue(rows)
        self.assertTrue(all(x[3][0] >= -1 for x in rows))
        self.assertEqual(self.pick(r.CANDIDATE,list(jobs.values()),[[0],[0]]),())

    def test_revoke(self):
        self.tick['available']=[]
        self.assertEqual(self.pick(r.CONTROL,[job(0)]),())

    def test_capacity(self):
        self.tick['slots']=1
        self.assertEqual(self.pick(r.CANDIDATE,[job(0,0,2,2)]),())

    def test_no_repeat_or_phantom_jobs(self):
        rows = list(r.forecasts(0,self.tick,{0:job(0)},[],self.loss,self.loads))
        self.assertEqual(len(rows),3)
        self.assertTrue(all(x[3][0]>=-1 for x in rows))

    def test_last_tick(self):
        jobs = {i:job(i,15) for i in range(3)}
        for arm, old in [(r.CANDIDATE,'candidate'),(r.CONTROL,'reinforced')]:
            chosen = r.choose(arm,15,self.tick,jobs,[],self.loss,self.loads)
            expected = min(b.plans(self.tick,jobs,[]),
                key=lambda p:b.rank(old,p,15,jobs,self.loss,[0]*6,self.loads))
            self.assertEqual(chosen,expected)

    def test_protection(self):
        x = dict(loss=[4,0],worst=4,total=4,critical=0,peak_staff=1,served=3)
        y = dict(x,loss=[3,1],worst=3)
        self.assertTrue(b.advantage(y,x))
        self.assertFalse(r.protects_all(y,x))
        self.assertTrue(r.protects_all(dict(y,loss=[3,0],total=3),x))
        self.assertFalse(b.advantage(dict(y,served=2),x))
        self.assertFalse(b.advantage(x,x))

    def test_diagnostic(self):
        ticks = [dict(self.tick,arrivals=[]) for _ in range(16)]
        ticks[-1]['arrivals'] = [dict(job(0,15),arrival=15)]
        empty = [()]*16
        result = r.retrospective(ticks,dict(metrics=b.audit(ticks,empty),actions=empty),1)
        self.assertEqual(result['counts']['feasible'],2)
        self.assertEqual(result['counts']['everyone'],0)  # peak guard count must not rise

    def test_future_never_leaks(self):
        ticks = b.generate('withdrawals',12345,True)
        changed = ticks[:8]+[dict(self.tick,available=[]) for _ in range(8)]
        for arm in (r.CANDIDATE,r.CONTROL):
            actual, alternate = [r.schedule(arm,x)[0] for x in (ticks,changed)]
            self.assertEqual(actual['actions'][:8],alternate['actions'][:8])
