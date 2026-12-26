import tempfile,unittest
from pathlib import Path
from tools.research_task_board import ResearchTaskBoard
from tools.research_worker_queue import WorkerQueue
from test_research_query import point
class ResearchWorkerQueueTests(unittest.TestCase):
    def test_recover_claim(self):
        with tempfile.TemporaryDirectory() as d:
            b=ResearchTaskBoard(Path(d)/'db.sqlite');p=point('FP-A','one','label')
            b.db.execute('INSERT INTO source VALUES (?,?)',('FP-A',__import__('json').dumps(p)))
            q=WorkerQueue(b);q.setup([dict(id='Q1',question='Show quality of FP-A.')],{'proposer':'Q1','reviewer':'Q1'})
            self.assertEqual(q.claim('proposer','proposer-1'),('Q1',None))
            self.assertIsNone(q.claim('proposer','proposer-2'))
            self.assertEqual(q.recover_exited('proposer-1'),1)
            self.assertEqual(q.claim('proposer','proposer-2'),('Q1',None))
            prepared=b.prepare('Q1');q.complete('proposer','proposer-2','Q1',prepared)
            self.assertEqual(q.claim('reviewer','reviewer-1'),('Q1',prepared['id']))
            result=b.publish(prepared['id']);q.complete('reviewer','reviewer-1','Q1',result)
            self.assertTrue(q.done());b.close()
