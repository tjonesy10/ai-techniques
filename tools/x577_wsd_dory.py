"""Read frozen binary sense predictions; never read assessment labels."""
import json
import math
from pathlib import Path
import sys
from tools.x573_dory_wic import digest, read_raw, WEIGHT, REV
from tools.x575_wsd_admission import digest as sha

ROOT=Path(__file__).resolve().parents[1]
PRE=ROOT/'runs/X576-dev-001'

def score(folder):
    cohort=json.loads((PRE/'cohort.json').read_text())
    if cohort!=json.loads((folder/'cohort.json').read_text()):
        raise ValueError('cohort')
    rows={r['id']:r for r in cohort['rows']}
    gold=json.loads((PRE/'gold-audit.json').read_text())
    allowed={r['id']:set(r['allowed_choices']) for r in gold['rows']}
    if len(rows)!=16 or set(rows)!=set(allowed) or any(len(a)!=1 for a in allowed.values()):
        raise ValueError('labels')
    for v in (0,1):
        actual={}
        for l in (folder/f'input-{v}.tsv').read_text().splitlines():
            i,n,p=l.split('\t',2)
            if i in actual or n!='2':raise ValueError('input identity')
            actual[i]=sha(p.encode())
        if actual!={f'{i}-{v}':r['prompt_sha256'][v] for i,r in rows.items()}:
            raise ValueError('prompt identity')
    receipts=[]; metrics={}
    for d in (1,2):
        predictions={};processes=[]
        for v in (0,1):
            raw=folder/f'raw-{d}-{v}.tsv'
            info=json.loads((folder/f'process-{d}-{v}.json').read_text())
            if (info['depth'],info['view'],info['exit_code'],info['weight_sha256'],info['runtime_rev'])!=(d,v,0,WEIGHT,REV) or info['raw_sha256']!=digest(raw) or info['input_sha256']!=digest(folder/f'input-{v}.tsv'):
                raise ValueError('process identity')
            if not all(math.isfinite(info[k]) and info[k]>=0 for k in ('cpu_s','wall_s','peak_child_rss_kib')):raise ValueError('process resource')
            pred,load=read_raw(raw,{f'{i}-{v}' for i in rows})
            if not all(math.isfinite(x) and x>=0 for x in load):raise ValueError('load')
            processes.append(dict(info,load=load))
            for i,r in rows.items():
                p=pred[f'{i}-{v}']; c=(int(p['choice']=='B')^v)
                predictions[i,v]=c
                p['unrestricted_token_sha256']=sha(bytes.fromhex(p.pop('raw_token_hex')))
                receipts.append(dict(id=i,depth=d,view=v,prompt_sha256=r['prompt_sha256'][v],canonical=c,correct=c in allowed[i],**p))
        both=sum(predictions[i,0] in allowed[i] and predictions[i,1] in allowed[i] for i in rows)
        cpu=sum(p['cpu_s'] for p in processes)
        metrics[str(d)]=dict(both_correct=both,per_view_correct=[sum(predictions[i,v] in allowed[i] for i in rows) for v in (0,1)],
            literal_a=[sum(predictions[i,v]==v for i in rows) for v in (0,1)],
            unstable=sum(predictions[i,0]!=predictions[i,1] for i in rows),
            stable_wrong=sum(predictions[i,0]==predictions[i,1] and predictions[i,0] not in allowed[i] for i in rows),
            competent=both>=12 and both>=max(gold['first_correct'],gold['lexical_correct'])+2,
            cpu_s=cpu,wall_s=sum(p['wall_s'] for p in processes),peak_child_rss_kib=max(p['peak_child_rss_kib'] for p in processes),
            cpu_per_both_correct=cpu/both if both else None,processes=processes)
    return dict(baseline_both={'first':gold['first_correct'],'lexical':gold['lexical_correct']},metrics=metrics,receipts=receipts)

if __name__=='__main__':
    Path(sys.argv[2]).write_text(json.dumps(score(Path(sys.argv[1])),indent=2)+'\n')
