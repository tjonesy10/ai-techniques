import tempfile,unittest
from pathlib import Path
from tools.research_task_board import ResearchTaskBoard
from test_research_query import point
class ResearchTaskBoardTests(unittest.TestCase):
    def test_source_and_current(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'board.sqlite';p=point('FP-A','one','label');b=ResearchTaskBoard(path)
            b.initialize({'FP-A':p},'g','Show quality of X1/"label".')
            a=b.prepare('g');self.assertEqual(b.publish(a['id'])['status'],'PUBLISHED');self.assertEqual(len(b.current('g')),1)
            b.change([point('FP-B','two','label')],[])
            self.assertEqual(b.publish(a['id'])['status'],'STALE_SOURCE');self.assertEqual(b.current('g'),[])
            self.assertEqual(b.publish(b.prepare('g')['id'])['status'],'HOLD_CLARIFY_REFERENCE');b.close()
    def test_goal_version(self):
        with tempfile.TemporaryDirectory() as d:
            b=ResearchTaskBoard(Path(d)/'board.sqlite');p=point('FP-A','one','label')
            b.initialize({'FP-A':p},'g','Show quality of FP-A.')
            old=b.prepare('g');b.revise('g','Show cost of FP-A.')
            self.assertEqual(b.publish(old['id'])['status'],'STALE_GOAL')
            q=b.prepare('g');self.assertEqual(b.publish(q['id'])['status'],'PUBLISHED');self.assertEqual(b.publish(q['id'])['status'],'ALREADY_PUBLISHED');b.close()
