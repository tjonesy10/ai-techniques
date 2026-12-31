import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from tools.audit_x577 import challenges
from tools.x577_wsd_dory import PRE

class WSDScoreAudit(unittest.TestCase):
    def test_synthetic_perfect_swapped_receipts_and_corruptions(self):
        # Synthetic records test the audit only; they are not model observations.
        rows=json.loads((PRE/'cohort.json').read_text())['rows']
        g=json.loads((PRE/'gold-audit.json').read_text())
        gold={r['id']:r['allowed_choices'][0] for r in g['rows']}
        receipts=[];metrics={}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for d in (1,2):
                for v in (0,1):
                    lines=['LOAD\t0\t0']
                    for row in rows:
                        i=row['id'];c=gold[i];choice='B' if c^v else 'A'
                        a,b=(1.,0.) if choice=='A' else (0.,1.)
                        lines.append(f'{i}-{v}\t10\t41\t{choice}\t1\t1\t{a}\t{b}\t2')
                        receipts.append(dict(id=i,depth=d,view=v,canonical=c,choice=choice,tokens=10,
                            unrestricted_token_sha256=hashlib.sha256(b'A').hexdigest(),cpu_s=1.,wall_s=1.,a=a,b=b,
                            log_normalizer=2.,correct=True,prompt_sha256=row['prompt_sha256'][v]))
                    (p/f'raw-{d}-{v}.tsv').write_text('\n'.join(lines)+'\n')
                metrics[str(d)]=dict(both_correct=16,competent=True,per_view_correct=[16,16],literal_a=[14,2],unstable=0,stable_wrong=0)
            result=challenges(p,dict(receipts=receipts,metrics=metrics,baseline_both={'first':14,'lexical':9}))
            self.assertEqual(result['receipts'],64)
            self.assertEqual(len(result['mutants_rejected']),5)
