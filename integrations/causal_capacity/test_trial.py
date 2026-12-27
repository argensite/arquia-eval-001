import unittest
from trial import policy as p, generate, schedule, observe, b


class Trial(unittest.TestCase):
    def setUp(self):
        self.tick=dict(available=[0,1],slots=2)
        self.queue={i:dict(id=i,person=i,units=1,eligible=[i],arrival=0,deadline=0,cost=1)
                    for i in (0,1)}
        self.reg={0:(0,6,True),1:(1,None,False)}
        self.plan=((0,0),(1,1))

    def test_omitted(self):
        self.assertEqual(p.roster(self.queue,self.reg),[0,1,6])
        with self.assertRaises(KeyError):
            p.roster(self.queue,{})

    def test_revoke_or_shrink(self):
        for z in (dict(self.tick,slots=1),dict(self.tick,available=[1])):
            with self.assertRaises(ValueError):
                p.boundary(self.plan,z,self.queue,[],0,self.reg)

    def test_simultaneous_commitment(self):
        self.assertEqual(p.eligible(dict(self.tick,slots=1),self.queue,[],0,self.reg),[((0,0),)])
        self.assertEqual(p.eligible(self.tick,self.queue,[],0,self.reg),[((0,0),),self.plan])
        choices,_=p.decide(self.tick,self.queue,[],0,self.reg,[0]*8,[0]*3,[0]*3,[0]*6)
        self.assertTrue(all(x==self.plan for x in choices.values()))

    def test_quota(self):
        with self.assertRaises(ValueError):
            p.boundary(self.plan,self.tick,self.queue,[[0],[0]],0,self.reg)

    def test_zero(self):
        self.assertEqual(p.eligible(dict(self.tick,available=[]),self.queue,[],0,self.reg),[()])

    def test_transfer(self):
        x=dict(now=((0,0),),served=1,staff=[1,0,0],effort=[1,0,0],critical=0,promised=0,wait=0,
               loss=[4,0,0,0,0,0,0,0])
        y=dict(x,now=((1,1),),loss=[3,2,0,0,0,0,1,0])
        ref,dist,new=p.select([x,y])
        self.assertEqual((ref,dist,new),(x,y,x))
        self.assertIn(10,y['objections'])

    def test_no_leakage(self):
        for family in b.FAMILIES:
            ticks=generate(family,961)
            changed=ticks[:7]+generate('burst',888)[7:]
            for arm in ('candidate','reinforced'):
                self.assertEqual(*[schedule(arm,data)[0]['rounds'][:7] for data in (ticks,changed)])

    def test_observer_rejects(self):
        ticks=generate('unequal_access',12)
        with self.assertRaises(ValueError):
            observe(ticks,[((123,-1),)]+[()]*15)
