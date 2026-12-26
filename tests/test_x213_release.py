import tempfile,pathlib,unittest
from tools.x213_run import schema,populate,release,counts
class ReleaseTests(unittest.TestCase):
    def test_scope_and_idempotence(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'test.sqlite';schema(p);populate(p,[('x',3,'c',2,'a'*64)])
            for scen,expected in [('unrelated',1),('same_case',0),('next_day',0),('corrupt_proposal',0),('revoked',0)]:
                id=f'x/3/c/{scen}/scoped/none';self.assertEqual(release(p,id),expected);self.assertEqual(release(p,id),expected);self.assertEqual(counts(p,id),(1,expected))
