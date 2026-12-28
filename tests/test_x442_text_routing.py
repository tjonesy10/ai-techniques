import unittest
from tools.x442_text_routing import confusion, normal, audit

class TextRoutingTest(unittest.TestCase):
    def test_confusion_orientation(self):
        rows=[dict(label=y,hybrid=p,near=False) for y,p in [(0,0),(0,1),(1,0),(1,1),(1,1)]]
        s=confusion(rows,'hybrid')
        self.assertEqual([s[k] for k in ('tn','fp','fn','tp')],[1,1,1,2])
        self.assertAlmostEqual(s['recall'],2/3)
    def test_overlap_filter(self):
        rows=[dict(label=1,hybrid=1,near=True),dict(label=1,hybrid=0,near=False)]
        self.assertEqual(confusion(rows,'hybrid',True)['recall'],0)
    def test_normalization(self):
        self.assertEqual(normal('Some, WORDS!'), 'some words')
    def test_missing_trace_rejected(self):
        self.assertFalse(audit([],{}))
