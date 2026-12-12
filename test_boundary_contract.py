import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import process_boundary as boundary

class BoundaryContractTests(unittest.TestCase):
    def test_unlimited_or_missing_kernel_limits_are_rejected(self):
        valid={'memory.max':'268435456','memory.swap.max':'0','pids.max':'16','cpu.max':'100000 100000'}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name,value in valid.items():(root/name).write_text(value)
            self.assertEqual(boundary.controls(root),valid)
            for name,bad in [('memory.max','max'),('memory.swap.max','max'),('pids.max','max'),('cpu.max','max 100000')]:
                (root/name).write_text(bad)
                with self.assertRaises(ValueError):boundary.controls(root)
                (root/name).write_text(valid[name])
            (root/'memory.max').unlink()
            with self.assertRaises(OSError):boundary.controls(root)

    def test_unavailable_aggregate_boundary_fails_before_foreign_source_loading(self):
        from jsonl_adapter import JsonlCandidate
        with (patch('jsonl_adapter.sys.platform','linux'),patch('jsonl_adapter.shutil.which',return_value='/usr/bin/bwrap'),
              patch.object(boundary,'environment',side_effect=ValueError('aggregate unavailable')),
              patch('jsonl_adapter.load_candidate') as read):
            with self.assertRaisesRegex(ValueError,'aggregate unavailable'):JsonlCandidate('.',accept_external_code=True)
            read.assert_not_called()

    def test_failed_transport_evidence_remains_in_result(self):
        from community_runner import evaluate
        class Broken:
            def __init__(self):self.transcript=[]
            def respond(self,event,view):
                self.transcript.append({'exit_code':9,'stderr':'bounded error','resource_boundary':{'cleanup_verified':True}})
                raise ValueError('candidate process failure')
        case={'id':'transport','events':[{'op':'timeout'}],'expect':{'dispatches':0}}
        result=evaluate(Broken,[case])[0]
        self.assertFalse(result['passed']);self.assertEqual(result['evidence_sufficient'],'inconclusive')
        self.assertEqual(result['last_transport']['exit_code'],9)
        self.assertTrue(result['last_transport']['resource_boundary']['cleanup_verified'])

    def test_memory_notification_retained_when_service_disappears(self):
        import io
        import threading
        from unittest.mock import Mock

        with tempfile.TemporaryDirectory() as d:
            group = Path(d)
            evidence = {}
            stop = threading.Event()
            # Simulate the kernel notifying the open descriptor and systemd
            # collecting the service before the final path-based sample.
            events = io.StringIO('oom 0\noom_kill 0\n')
            boundary.record_events(evidence, 'memory.events', events.read())

            def notify(timeout):
                self.assertEqual(timeout, 10)
                events.seek(0)
                events.write('oom 1\noom_kill 1\n')
                stop.set()
                return [(3, 2)]

            poller = Mock()
            poller.poll.side_effect = notify
            boundary.observe(group, evidence, stop, events, poller)
            boundary.sample(group, evidence)
            boundary.record_events(evidence, 'memory.events', 'oom 0\noom_kill 0')
            self.assertEqual(evidence['observed_counters']['memory.events']['oom_kill'], 1)
            poller.poll.assert_called_once()

    def test_unreadable_event_is_not_an_oom(self):
        import io
        import threading
        from unittest.mock import Mock

        with tempfile.TemporaryDirectory() as d:
            evidence = {}
            boundary.record_events(evidence, 'memory.events', 'oom 0\noom_kill 0')
            poller = Mock()
            poller.poll.side_effect = OSError('group disappeared')
            boundary.observe(Path(d), evidence, threading.Event(), io.StringIO(), poller)
            self.assertEqual(evidence['observed_counters']['memory.events']['oom_kill'], 0)
            self.assertEqual(evidence['counter_error'], 'OSError')
            poller.poll.assert_called_once()
