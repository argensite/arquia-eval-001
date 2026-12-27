from unittest import TestCase
from study import audit, HORIZON, advantage, generate, run, ARMS


class Observer(TestCase):
    def setUp(self):
        self.stream=[dict(slots=2,available=[0,1],arrivals=[
            dict(id=t*2+i,arrival=t,deadline=t,cost=1,person=i,eligible=[0,1],units=1)
            for i in range(2)]) for t in range(HORIZON)]
        self.plans=[[] for _ in self.stream]

    def reject(self):
        with self.assertRaises(ValueError):
            audit(self.stream,self.plans)

    def test_rolling_window(self):
        for t in (0,1,3):
            self.plans[t]=[(2*t,0)]
        self.reject()
        self.plans[3]=[]
        self.plans[4]=[(8,0)]
        self.assertEqual(audit(self.stream,self.plans)["served"],3)

    def test_parallel(self):
        self.plans[0]=[(0,0),(1,0)]
        self.reject()
        self.plans[0]=[(0,0),(1,1)]
        self.stream[0]["arrivals"][1]["person"]=0
        self.reject()

    def test_capacity(self):
        self.plans[0]=[(0,0),(1,1)]
        self.stream[0]["arrivals"][0]["units"]=2
        self.reject()

    def test_permission(self):
        self.plans[0]=[(0,0)]
        self.stream[0]["available"]=[1]
        self.reject()
        self.stream[0]["available"]=[0,1]
        self.stream[0]["arrivals"][0]["eligible"]=[1]
        self.reject()

    def test_replay(self):
        self.plans[0]=[(0,0)]
        self.plans[1]=[(0,1)]
        self.reject()
        self.plans[0]=[]
        self.reject()
        self.plans.pop()
        self.reject()

    def test_no_lookahead(self):
        ticks=generate("burst",280100,True)
        for arm in ARMS:
            stream=ticks[:8]+self.stream[8:]
            self.assertEqual(run(arm,ticks)[0]["actions"][:8],run(arm,stream)[0]["actions"][:8])

    def test_tradeoff_is_not_a_win(self):
        b=dict(worst=4,served=20,total=11,critical=1,peak_staff=7)
        self.assertFalse(advantage(b,b))
        a=dict(b,worst=3)
        self.assertTrue(advantage(a,b))
        for key in ("served","total","critical","peak_staff"):
            self.assertFalse(advantage(dict(a,**{key:a[key]+(-1 if key=="served" else 1)}),b))
