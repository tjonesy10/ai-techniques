import unittest
from tools.x373_symbolic_path import query,spans,merges
from tools.x370_fact_closure import Graph
from tools.x373_symbolic_path_audit import cue_orders,evaluate
from tools.x370_fact_audit import extract

class Paths(unittest.TestCase):
    def test_changed_intermediate_requires_reroute(self):
        text='Here is a list of facts:\n0. The author of Book is Old.\n1. Old was born in the city of York.\n2. The author of Book is New.\n3. New was born in the city of Paris.'
        q='What was the birthplace of the author of Book?';g=Graph(text);r=query(g,q);raw,edges,first,last,_=extract(text)
        self.assertTrue(r['compiled']);self.assertEqual(r['arms']['current']['paths'][0]['positions'],[2,3]);self.assertIsNone(r['arms']['refresh']['answer']);self.assertEqual(r['arms']['stale']['paths'][0]['positions'],[0,1]);self.assertIsNone(r['arms']['direct']['answer'])
        cues,o,u=cue_orders(q,'book');self.assertEqual(cues,r['cues']);self.assertEqual(r['arms']['current'],evaluate('book',o,'current',raw,edges,first,last))
    def test_ambiguous_anchor_and_spans(self):
        self.assertIsNone(spans('author of Book and Book','book'))
        self.assertEqual(merges(('author','birth'),('capital',)),{('author','birth','capital'),('author','capital','birth'),('capital','author','birth')})
