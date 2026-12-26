import tempfile,unittest
from pathlib import Path
from tools.text_query_board import QueryBoard,ReferenceIndex
from test_research_query import point
class QueryBoardTest(unittest.TestCase):
    def test_new_alias_invalidates(self):
        p=point('FP-A','one','label')
        q='Show quality of X1/"label".'
        x=ReferenceIndex({p['id']:p});first=x.dependency(q)
        b=point('FP-B','two','label')
        self.assertNotEqual(first,ReferenceIndex({p['id']:p,b['id']:b}).dependency(q))
        self.assertEqual(x.dependency(q+' in family "one"'),ReferenceIndex({p['id']:p,b['id']:b}).dependency(q+' in family "one"'))
    def test_missing_arrival(self):
        self.assertNotEqual(ReferenceIndex({}).dependency('Show cost of FP-A.'),ReferenceIndex({'FP-A':point('FP-A','one','label')}).dependency('Show cost of FP-A.'))
    def test_restart(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'board.sqlite';index=ReferenceIndex({'FP-A':point('FP-A','one','label')})
            q='Show cost of FP-A.';board=QueryBoard(path);first=board.get(q,index,0);board.close()
            board=QueryBoard(path);second=board.get(q,index,1);board.close()
            self.assertFalse(first['hit']);self.assertTrue(second['hit']);self.assertEqual(first['output'],second['output'])
