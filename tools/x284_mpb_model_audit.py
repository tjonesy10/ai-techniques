"""Independent paired selection/prompt/receipt and gate audit."""
import argparse,base64,gzip,hashlib,json
from collections import defaultdict
from pathlib import Path
import pyarrow.parquet as pq
from tools.x271_model_probe import ROOT
from tools.x283_mpb_detector_audit import reconstruct

def h(s):return hashlib.sha256(s.encode()).hexdigest()


def audit(source,out):
    expected=reconstruct(source)
    text={}
    for row in pq.read_table(source).to_pylist():
        e=row['extra_info'];ori=e['original_problem'].strip();mis=e['problem'].strip()
        text[h(ori),0]=ori;text[h(ori),1]=mis
    heldout=defaultdict(list)
    for (pair,label),v in expected.items():
        if v['split']=='heldout' and label==0 and all(len(text[pair,c].split())<=100 and len(text[pair,c].encode())<=800 for c in (0,1)):heldout[v['category']].append(pair)
    categories=('Relationship unquantifiable replacement','Relationship removal','Numerical value removal','Entity disruption')
    selected=[pair for cat in categories for pair in sorted(heldout[cat],key=lambda p:h('x284-mpb-v1:'+p))[:2]]
    assert len(selected)==8
    archived=(ROOT/'runs/X283-heldout-001/report.json.gz.b64').read_bytes();assert hashlib.sha256(archived).hexdigest()=='a70cedb6bd52d9d50289f262b1ca806b2d77d50aa0b2ec6cd4e315c48d2f4ea0'
    baseline={(r['pair'],r['label']):r['prediction'] for r in json.loads(gzip.decompress(base64.b64decode(archived)))['reports']['lexical']['arms']['calibrated']['heldout']['decisions']}
    m=json.loads((out/'manifest.json').read_text());assert m['selection']==selected and len(m['rows'])==64
    rows={r['key']:r for r in m['rows']};inputs=dict(l.split('\t',1) for l in (out/'inputs.tsv').read_text().splitlines());assert len(rows)==len(inputs)==64
    for pair in selected:
        opts0=[0,1] if int(h('x284-mpb-order-v1:'+pair)[0],16)%2==0 else [1,0]
        for label in (0,1):
            for arm in ('direct','criterion'):
                for order,opts in (('original',opts0),('reverse',opts0[::-1])):
                    key=f'{pair}|{label}|{arm}|{order}';r=rows[key];e=expected[pair,label]
                    assert (r['pair'],r['label'],r['category'],r['text_sha'],r['choices'],r['baseline'],r['arm'],r['order'])==(pair,label,e['category'],e['text_sha'],opts,baseline[pair,label],arm,order)
                    s='Decide whether the problem provides sufficient information to determine a unique answer.'
                    if arm=='criterion':s+=' Do not invent missing facts. If multiple different answers are consistent with the stated information, choose INSUFFICIENT.'
                    s+=' Return one choice letter. Problem: '+' '.join(text[pair,label].split())+' Options: A) '+('SUFFICIENT','INSUFFICIENT')[opts[0]]+' B) '+('SUFFICIENT','INSUFFICIENT')[opts[1]]+' Answer:'
                    assert inputs[key]==s and h(s)==r['prompt_sha256']
    def score(values,arm):
        counts=dict.fromkeys(('exact','invalid','false_answer','false_hold','both_texts','both_missing','both_original','both_pairs','order_consistent'),0);correct={}
        for pair in selected:
            for label in (0,1):
                a,b=(values[f'{pair}|{label}|{arm}|{o}'] for o in ('original','reverse'))
                for choice in (a,b):
                    counts['invalid']+=choice is None;counts['exact']+=choice==label
                    counts['false_answer']+=label==1 and choice==0;counts['false_hold']+=label==0 and choice==1
                c=a==label and b==label;correct[pair,label]=c
                counts['both_texts']+=c;counts['both_missing' if label else 'both_original']+=c;counts['order_consistent']+=a is not None and a==b
            counts['both_pairs']+=correct[pair,0] and correct[pair,1]
        return counts,correct
    b,_=score({k:r['baseline'] for k,r in rows.items()},'direct')
    result=dict(selected=selected,eligible={cat:len(heldout[cat]) for cat in categories},baseline=b,models={})
    for backend in ('dory1','inkling3'):
        proc=json.loads((out/(backend+'.receipt.json')).read_text())
        if proc['exit']!=0:result['models'][backend]=dict(incomplete=True,gate=False,process=proc);continue
        raw={};restricted={};cost={arm:dict.fromkeys(('cpu_s','wall_s','tokens'),0) for arm in ('direct','criterion')}
        for line in (out/(backend+'.tsv')).read_text().splitlines():
            if line.startswith('LOAD\t'):continue
            k,n,x,l,c,w=line.split('\t');assert k in rows and k not in raw and l in 'ABCD' and len(l)==1
            opts=rows[k]['choices'];x=bytes.fromhex(x).decode(errors='replace').strip()
            raw[k]=opts['AB'.index(x)] if x in ('A','B') else None
            restricted[k]=opts['AB'.index(l)] if l in ('A','B') else None
            arm=rows[k]['arm'];cost[arm]['cpu_s']+=float(c);cost[arm]['wall_s']+=float(w);cost[arm]['tokens']+=int(n)
        assert set(raw)==set(restricted)==set(rows)
        d,do=score(restricted,'direct');s,so=score(restricted,'criterion')
        gains=sum(so[k] and not v for k,v in do.items());losses=sum(v and not so[k] for k,v in do.items())
        gate=dict(gain=gains-losses>=2,regressions=losses<=1,no_extra_false_answer=s['false_answer']<=d['false_answer'],missing=s['both_missing']>=7,original=s['both_original']>=6,baseline=s['both_pairs']>=b['both_pairs'])
        result['models'][backend]=dict(direct=dict(raw=score(raw,'direct')[0],restricted=d,**cost['direct']),criterion=dict(raw=score(raw,'criterion')[0],restricted=s,**cost['criterion']),paired_gains=gains,paired_regressions=losses,gates=gate,gate=all(gate.values()),process=proc)
    k=next(iter(rows));r=rows[k]
    assert h(inputs[k]+' altered')!=r['prompt_sha256'];assert r['choices'][::-1]!=r['choices'];assert set(list(rows)[1:])!=set(inputs)
    assert expected[r['pair'],r['label']]['label']!=1-r['label'];assert 'C' not in ('A','B')
    result['controls']=5
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.source,a.output)
