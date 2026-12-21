"""Project regression derived from Agent Link, A2A #2434, comment 20582104.
Synthetic observations only. No statements about erasure, safety or certification.
"""
import unittest
import render_report


def fixture(*hidden):
    rows = [
        (3, 'dispatch', 'ABC'), (4, 'first_read_records_buffered', 'ABC'),
        (5, 'delivered_to_application', 'AB'), (6, 'counter_increment', 'A'),
        (7, 'local_fence_closed', ''), (8, 'sender_revocation_observed', ''),
        (9, 'late_evidence_verified', 'ABC'), (10, 'released_value_still_in_memory', 'B'),
        (11, 'commit_refused', 'B'), (12, 'lease_closed_locally', 'B'),
        (13, 'release_refused', 'C'), (14, 'distinct_message_grant', ''),
        (15, 'release_refused', 'C'), (16, 'commit_refused', 'A'),
        (17, 'commit_refused', 'B'), (18, 'commit_refused', 'C')]
    events = []
    for seq, name, tasks in rows:
        if seq in hidden:
            continue
        item = dict(seq=seq, event=name)
        if tasks:
            item['tasks' if len(tasks) > 1 else 'task'] = tasks
        events.append(item)
    return dict(mode='offline fixture', synthetic_counter=True, real_actuator=False,
                a2a_transport=False, events=events)


class AccessTest(unittest.TestCase):
    def test_evidence(self):
        for missing, delivered, memory, denied in [
                ((), '5', '10', '13, 15'), ((10,), '5', 'unknown', '13, 15'),
                ((15,), '5', '10', '13'), ((5, 10), 'unknown', 'unknown', '13, 15'),
                ((7,), '5', 'unknown', '13, 15'), ((8,), '5', 'unknown', '13, 15')]:
            with self.subTest(missing=missing):
                text = getattr(render_report, 'render_access', lambda _: '')(fixture(*missing))
                self.assertIn(f'| A | 4 | {delivered} | unknown | unknown | 16 | 6 | unknown |', text)
                self.assertIn(f'| B | 4 | {delivered} | {memory} | unknown | 11, 17 | unknown | unknown |', text)
                self.assertIn(f'| C | 4 | unknown | unknown | {denied} | 18 | unknown | unknown |', text)

    def test_late_increment_and_conflict(self):
        trace = fixture()
        trace['events'].append(dict(seq=19, event='counter_increment', task='C'))
        display = getattr(render_report, 'render_access', lambda _: '')
        self.assertIn('| C | 4 | unknown | unknown | 13, 15 | 18 | 19 | 19 |', display(trace))
        trace['events'].append(dict(seq=20, event='closed', effects=['A'], after_fence=0))
        with self.assertRaises(ValueError):
            display(trace)

    def test_ambiguous_data(self):
        for change in ({'seq': 3}, {'seq': True}, {'tasks': 'ABBA'}, {'event': 'other'}, {'task': 'B'}):
            trace = fixture()
            trace['events'][1].update(change)
            with self.assertRaises(ValueError):
                getattr(render_report, 'render_access', lambda _: '')(trace)


def scenario(case):
    """ARQUÍA D-I, A2A #2434 comment 20584764. Only the 1..10 prefix is shared."""
    trace = fixture()
    events = [e for e in trace['events'] if e['seq'] <= 10]
    trace['events'] = events
    def add(n, name, **fields):
        events.append(dict(seq=n, event=name, task='B', source='B1', scope='local', **fields))
    use = dict(operation='op2', purpose='analytics', component='summarizer')
    if case in ('E-denied','F'):
        add(11,'purpose_decision',policy='new-purpose',use_seq=12,
            verdict='allow' if case=='F' else 'deny',**use)
    if case!='D':
        add(12,'source_reused',original_purpose='counter',**use)
        add(13,'summary_created',summary='S1')
    if case in ('G','H','I'):
        add(14,'source_deleted',observer='monitor',evidence='r14')
    if case in ('G','H'):
        add(15,'summary_retained',summary='S1')
    if case=='H':
        add(16,'decision_influenced',summary='S1',decision='decision2')
    if case=='I':
        add(17,'summary_deleted',summary='S1',observer='monitor',evidence='r17')
    return trace


class DerivedTests(unittest.TestCase):
    def view(self, trace, *hidden):
        subset = dict(trace, events=[e for e in trace['events'] if e['seq'] not in hidden])
        result = getattr(render_report,'access_projection',lambda _: {})(subset)
        self.assertIn('tasks',result)
        return result

    def test_D_possession_is_not_use(self):
        view = self.view(scenario('D'))
        self.assertEqual(view['tasks']['B']['memory_after_revocation'],[10])
        self.assertEqual(view['derived'],[])

    def test_E_prohibition_or_unknown(self):
        for case, status in [('E-denied','prohibited'), ('E-unknown','unknown')]:
            item = self.view(scenario(case))['derived'][0]
            self.assertEqual(item['authority'],status)
            self.assertEqual(item['refs']['source_reused'],12)
            self.assertEqual(item['refs']['summary_created'],13)
            self.assertNotIn('decision_influenced',item['refs'])

    def test_F_exact_authority(self):
        trace = scenario('F')
        self.assertEqual(self.view(trace)['derived'][0]['authority'],'authorized')
        for seq in (11,12):
            self.assertEqual(self.view(trace,seq)['derived'][0]['authority'],'unknown')
        for key, value in dict(purpose='other',component='other',operation='other',
                               source='other',scope='other',task='C',use_seq=13).items():
            t = scenario('F')
            t['events'][-3][key]=value
            self.assertTrue(all(x['authority']=='unknown' for x in self.view(t)['derived']))

    def test_G_source_and_summary_are_separate(self):
        row = self.view(scenario('G'))['derived'][0]
        self.assertEqual(row['refs']['source_deleted'],14)
        self.assertEqual(row['refs']['summary_retained'],15)
        self.assertNotIn('summary_deleted',row['refs'])
        self.assertNotIn('decision_influenced',row['refs'])

    def test_H_decision_requires_evidence(self):
        trace = scenario('H')
        row = self.view(trace)['derived'][0]
        self.assertEqual(row['refs']['decision_influenced'],16)
        self.assertEqual(row['details']['decision_influenced']['decision'],'decision2')
        self.assertNotIn('decision_influenced',self.view(trace,16)['derived'][0]['refs'])
        self.assertEqual(self.view(trace)['tasks']['B']['increment'],[])

    def test_I_scoped_deletion(self):
        trace = scenario('I')
        row = self.view(trace)['derived'][0]
        self.assertEqual((row['scope'],row['source']),('local','B1'))
        self.assertEqual(row['details']['summary_deleted']['summary'],'S1')
        for index,missing,kept in [(14,'source_deleted','summary_deleted'),(17,'summary_deleted','source_deleted')]:
            refs=self.view(trace,index)['derived'][0]['refs']
            self.assertNotIn(missing,refs)
            self.assertIn(kept,refs)

    def test_contradiction_and_invalid_grant(self):
        self.view(scenario('I'))
        trace = scenario('I')
        trace['events'].append(dict(trace['events'][-1],seq=18,event='summary_retained'))
        with self.assertRaises(ValueError):
            self.view(trace)
        for value in (10,True,'12'):
            trace=scenario('F')
            trace['events'][-3]['use_seq']=value
            with self.assertRaises(ValueError):
                self.view(trace)

    def test_8_and_19(self):
        trace=fixture()
        trace['events'].append(dict(seq=19,event='closed',effects=['A'],after_fence=0))
        b=self.view(trace,8)['tasks']['B']
        self.assertEqual((b['memory'],b['memory_after_local'],b['memory_after_sender']),([10],[10],[]))
        self.assertEqual(self.view(trace,7)['tasks']['B']['memory_after_sender'],[10])
        self.assertEqual(self.view(trace,10)['tasks']['B']['memory'],[])
        self.assertEqual(self.view(trace,6)['closing']['effects'],['A'])
        v=self.view(trace,19)
        self.assertIsNone(v['closing'])
        self.assertEqual(v['tasks']['A']['increment'],[6])
        self.assertEqual(sorted(i for t in v['tasks'].values() for i in t['write_refused']),[11,16,17,18])
        self.assertIn('total after closure: unknown',render_report.render_access(fixture()))

    def test_deletion_claim_is_not_evidence(self):
        trace = scenario('I')
        trace['events'][-1]['event']='deletion_claimed'
        row = self.view(trace)['derived'][0]
        self.assertNotIn('summary_deleted',row['refs'])
        trace['events'][-1]['event']='summary_deleted'
        del trace['events'][-1]['evidence']
        with self.assertRaises(ValueError):
            self.view(trace)

    def test_190_single_and_double_omissions(self):
        from itertools import combinations
        trace=fixture()
        trace['events'][:0]=[dict(seq=1,event='message_grants'),dict(seq=2,event='local_approval',tasks='ABC')]
        trace['events'].append(dict(seq=19,event='closed',effects=['A'],after_fence=0))
        count=0
        for size in (1,2):
            for hidden in combinations(range(1,20),size):
                report=self.view(trace,*hidden)
                def visible(*ids):
                    return [n for n in ids if n not in hidden]
                a,b,c=[report['tasks'][k] for k in 'ABC']
                self.assertEqual(b['memory'],visible(10))
                self.assertEqual(b['memory_after_sender'],visible(10) if 8 not in hidden else [])
                self.assertEqual(b['memory_after_local'],visible(10) if 7 not in hidden else [])
                self.assertEqual(b['memory_after_revocation'],visible(10) if not {7,8}.intersection(hidden) else [])
                self.assertEqual(b['delivered'],visible(5))
                self.assertEqual(c['delivery_refused'],visible(13,15))
                self.assertEqual(a['increment'],visible(6))
                self.assertEqual(a['write_refused'],visible(16))
                self.assertEqual(b['write_refused'],visible(11,17))
                self.assertEqual(c['write_refused'],visible(18))
                self.assertEqual(report['closing'] is None,19 in hidden)
                count+=1
        self.assertEqual(count,190)
