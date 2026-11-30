import math
import unittest
from backend.evaluate import METHODS, evaluate, run_method, workload


class EvaluationTests(unittest.TestCase):
    def test_workload_is_deterministic_and_methods_agree(self):
        data,batches=workload(4,7,8,.3)
        self.assertEqual((data,batches),workload(4,7,8,.3))
        self.assertEqual([s for s,_ in batches[:4]],['local-closure','local-congestion','reopening','distributed-cost-change'])
        records=[run_method(data,batches,m) for m in METHODS]
        self.assertTrue(all([r['cost'] for r in result]==[r['cost'] for r in records[0]] for result in records))
        self.assertTrue(math.isinf(batches[0][1][0]['cost']))
        self.assertEqual(batches[0][1][0]['id'],batches[2][1][0]['id'])

    def test_separate_memory_replay_has_explicit_scope(self):
        report=evaluate([3],[7],[.3],1,4,0)
        self.assertEqual(len(report['runs']),4)
        self.assertTrue(report['correctnessPassed'])
        self.assertTrue(all(r['peakTracedPythonBytes']>0 for r in report['runs']))
