"""Separate read of raw logit records and canonical option arithmetic."""
import copy
import hashlib
import json
import math
from pathlib import Path
import sys

def audit(folder,report):
    root=Path(__file__).resolve().parents[1]/'runs/X576-dev-001'
    cohort=json.loads((root/'cohort.json').read_text())['rows']
    gold=json.loads((root/'gold-audit.json').read_text())['rows']
    menu={r['id']:r for r in cohort}
    answer={r['id']:r['allowed_choices'][0] for r in gold}
    assert len(menu)==len(answer)==16 and set(menu)==set(answer)
    assert report['baseline_both']=={'first':sum(a==0 for a in answer.values()),'lexical':sum(r['lexical_choice']==answer[i] for i,r in menu.items())}
    expected={}
    for d in (1,2):
        for v in (0,1):
            lines=(folder/f'raw-{d}-{v}.tsv').read_text().splitlines()
            assert len(lines)==17 and lines[0].startswith('LOAD\t')
            for line in lines[1:]:
                ident,n,token,letter,cpu,wall,a,b,z=line.split('\t')
                i,suffix=ident.rsplit('-',1)
                assert suffix==str(v) and i in answer and (i,d,v) not in expected
                nums=list(map(float,[cpu,wall,a,b,z]))
                assert all(map(math.isfinite,nums)) and min(nums[:2])>=0 and 1<=int(n)<=1024
                assert letter==('B' if nums[3]>nums[2] else 'A')
                # B is canonical sense 1 on view 0, sense 0 on view 1.
                selected={'A':v,'B':1-v}[letter]
                expected[i,d,v]=(selected,letter,int(n),hashlib.sha256(bytes.fromhex(token)).hexdigest(),*nums)
    seen=set()
    for q in report['receipts']:
        i,d,v=q['id'],q['depth'],q['view'];k=i,d,v
        assert k not in seen and k in expected
        seen.add(k)
        assert q['prompt_sha256']==menu[i]['prompt_sha256'][v]
        assert (q['canonical'],q['choice'],q['tokens'],q['unrestricted_token_sha256'],q['cpu_s'],q['wall_s'],q['a'],q['b'],q['log_normalizer'])==expected[k]
        assert q['correct']==(expected[k][0]==answer[i])
    assert seen==set(expected) and len(seen)==64
    for d in (1,2):
        first=[expected[i,d,0][0] for i in menu]
        second=[expected[i,d,1][0] for i in menu]
        g=[answer[i] for i in menu]
        m=report['metrics'][str(d)]
        both=sum(a==b==c for a,b,c in zip(first,second,g))
        assert m['both_correct']==both and m['competent']==(both==16)
        assert m['per_view_correct']==[sum(a==b for a,b in zip(view,g)) for view in (first,second)]
        assert m['literal_a']==[first.count(0),second.count(1)]
        assert m['unstable']==sum(a!=b for a,b in zip(first,second))
        assert m['stable_wrong']==sum(a==b!=c for a,b,c in zip(first,second,g))
    return {'independent_counts_match':True,'receipts':len(seen)}

def challenges(folder,report):
    result=audit(folder,report)
    rejected=[]
    for name in ('missing','duplicate','nonfinite','changed_prompt','swapped_canonical'):
        r=copy.deepcopy(report);rows=r['receipts']
        if name=='missing':rows.pop()
        elif name=='duplicate':rows.append(rows[0])
        elif name=='nonfinite':rows[0]['a']=float('nan')
        elif name=='changed_prompt':rows[0]['prompt_sha256']='0'*64
        else:rows[0]['canonical']=1-rows[0]['canonical']
        try:audit(folder,r)
        except (AssertionError,ValueError,KeyError):rejected.append(name)
    assert len(rejected)==5
    result['mutants_rejected']=rejected
    return result

if __name__=='__main__':
    report=json.loads(Path(sys.argv[2]).read_text())
    Path(sys.argv[3]).write_text(json.dumps(challenges(Path(sys.argv[1]),report),indent=2)+'\n')
