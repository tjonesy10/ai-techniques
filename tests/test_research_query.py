import unittest
from tools.research_query import query
def point(id,family,label,value=10):
    return dict(id=id,experiment_id='X1',label=label,family=family,run_id='RUN',quality_metric='correct',quality_direction='higher',quality_value=value,cost_metric='time',cost_value=5,cost_unit='seconds',cost_kind='measured',boundary='same')
class ResearchQueryTest(unittest.TestCase):
    def setUp(self):
        self.points={p['id']:p for p in [point('FP-A','one','cost quality'),point('FP-B','two','cost quality'),point('FP-C','one','another',12)]}
    def test_exact(self):
        self.assertEqual(query('What is the quality value for fp-a?',self.points)['receipt']['computed'],10)
    def test_alias(self):
        self.assertEqual(query('Show cost of X1/"cost quality".',self.points)['options'],['FP-A','FP-B'])
    def test_scope(self):
        self.assertEqual(query('Show quality of "cost quality" (X1) in family "two"?',self.points)['point_ids'],['FP-B'])
    def test_explicit_scope_mismatch(self):
        self.assertEqual(query('Show quality of FP-A in family "two"?',self.points)['status'],'SCOPE_MISMATCH')
    def test_order(self):
        self.assertEqual(query('Report the signed quality difference: FP-A minus FP-C.',self.points)['receipt']['computed'],-2)
    def test_incomparable(self):
        self.assertEqual(query('Does FP-A dominate FP-B?',self.points)['status'],'INCOMPARABLE')
    def test_unknown(self):
        self.assertEqual(query('Show quality of FP-MISSING.',self.points)['status'],'UNKNOWN_REFERENCE')
    def test_extra_words(self):
        self.assertEqual(query('Do not report the cost value for FP-A.',self.points)['status'],'CLARIFY_OPERATION')
    def test_conflicting_axis(self):
        self.assertEqual(query('Show quality and cost of FP-A.',self.points)['status'],'CLARIFY_OPERATION')
    def test_percent(self):
        self.assertEqual(query('What is the percent cost change of FP-C relative to FP-A?',self.points)['receipt']['computed'],0)
