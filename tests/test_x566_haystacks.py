import unittest
from tools.x566_haystacks import scope_stats,validate_maps,parse,mutations
from tools.audit_x566 import inspect

class HaystackTests(unittest.TestCase):
    def test_transitive_overlap(self):
        m={'a':['1','2'],'b':['2','3'],'c':['3','4'],'d':['5']}
        candidate=scope_stats(m)
        self.assertEqual(candidate['component_sizes'],[3,1])
        self.assertEqual(candidate['overlap_edges'],2)
        self.assertEqual(candidate,inspect(m))
        self.assertEqual(candidate,scope_stats(dict(reversed(list(m.items())))))
    def test_bad_metadata(self):
        for wrong in ({'a':[]},{'a':['x','x']},{'a':['x'],'b':['y']},{}, {'a':'x'}):
            with self.assertRaises(ValueError):
                validate_maps(wrong,{'a'})
        with self.assertRaises(ValueError):
            parse(b'{"a":1,"a":2}')
    def test_exact_lists_vs_sets(self):
        m={'a':['1','2'],'b':['2','1']}
        s=scope_stats(m)
        self.assertEqual((s['ordered_lists'],s['trajectory_sets'],s['component_sizes']),(2,1,[2]))
        self.assertEqual(s,inspect(m))
