import json,tempfile,unittest
from pathlib import Path
from tools.resumable_model_probe import advance

class ResumableProbeTests(unittest.TestCase):
    def test_incomplete_retry_merge_and_corruption(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);inp=root/'inputs.tsv';inp.write_text('a\tx\nb\ty\nc\tz\n');state=root/'state';merged=root/'merged'
            calls=[]
            def run(workspace,out,backend):
                calls.append(out.name);keys=[l.split('\t')[0] for l in (out/'inputs.tsv').read_text().splitlines()]
                (out/'dory1.tsv').write_text('LOAD\t0.2\t0.1\n'+''.join(k+'\t1\t41\tA\t0.5\t0.1\n' for k in keys))
                (out/'dory1.receipt.json').write_text(json.dumps(dict(exit=0,cpu_s=2,wall_s=1,peak_rss_kib=40)))
                return 0
            def broken(workspace,out,backend):
                (out/'dory1.tsv').write_text('LOAD\t0.2\t0.1\n')
                return 124
            kw=dict(input_path=inp,state=state,workspace=root,kind='choice',backend='dory1',size=2,merge_to=merged)
            self.assertEqual(advance(**kw,runner=broken)['status'],'failed_shard')
            self.assertFalse((merged/'dory1.tsv').exists())
            self.assertEqual(advance(**kw,runner=run)['rows'],2)
            self.assertEqual(advance(**kw,runner=run)['rows'],1)
            self.assertEqual(advance(**kw,runner=run)['status'],'merged')
            self.assertEqual(calls,['attempt-0002','attempt-0001'])
            result=json.loads((merged/'dory1.receipt.json').read_text())
            self.assertEqual(result['failed_unknown_cost_attempts'],1)
            self.assertEqual(result['cpu_s'],4)
            self.assertEqual([l.split('\t')[0] for l in (merged/'dory1.tsv').read_text().splitlines()[1:]],['a','b','c'])
            inp.write_text('a\tx\nb\ty\nc\tchanged\n')
            with self.assertRaisesRegex(AssertionError,'immutable plan mismatch'):advance(**kw,runner=run)
            inp.write_text('a\tx\nb\ty\nc\tz\n')
            p=state/'shard-0000/attempt-0002/dory1.tsv';p.write_text(p.read_text().replace('41','42'))
            with self.assertRaises(AssertionError):advance(**kw,runner=run)
