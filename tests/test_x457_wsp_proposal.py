import unittest
from tools.x457_wsp_proposal import manifest, parse, literal, assess

class WSPProposalTests(unittest.TestCase):
    def test_known_typed_cases(self):
        for c in manifest():
            x=assess(c,[list(e) for e in c['expected'] or []])
            self.assertTrue(x['exact'])
            self.assertEqual(x['traces'],13 if c['expected'] else 0)
    def test_parser(self):
        self.assertEqual(parse('{"edits":[[0,1,2]]}'),[[0,1,2]])
        for x in ('{"edits":[[true,1,2]]}','{"edits":[[0,1,2],[0,1,1]]}','{"edits":[],"edits":[]}', '{"edits":[[1,2,3]]}'):
            self.assertIsNone(parse(x))
    def test_literal_only_under_declared_grammar(self):
        c=manifest()
        self.assertEqual(sum(assess(x,literal(x))['exact'] for x in c),8)
