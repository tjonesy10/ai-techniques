"""Matched Inkling rerun of X301 and fixed cross-model agreement policies."""
import argparse,hashlib,json
from pathlib import Path
from tools.x301_wsp_route import prepare
from tools.x272_openbook_probe import run

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/'runs/X301-dev-001'
PINS={'manifest.json':'60cfb191c1d505277f907ba99a1e9bc6458b64f5c4c42a0f73539ff3d50e2b98',
      'dory1.tsv':'9895abbeeaa23484459eb89decfeecfabd38726ecfd5d7e61a1933bab091f6f3',
      'rows.jsonl':'c3e8dafe25b4ddcf5722671e6824e2d877495b299f907c3ceebb5bd22b9f5ece'}
def rows(path):
    data=path.read_text().splitlines()
    assert data[0].startswith('LOAD\t')
    result={}
    for line in data[1:]:
        k,n,raw,label,cpu,wall=line.split('\t')
        assert k not in result and int(n)>0
        result[k]=dict(tokens=int(n),raw=raw,letter=label,cpu_s=float(cpu),wall_s=float(wall))
    assert len(result)==64
    return result
def consensus(*x):
    return x[0] if x[0] in ('parity','chains','graph') and len(set(x))==1 else 'hold'
def score(out):
    m=json.loads((out/'manifest.json').read_text());d=rows(REF/'dory1.tsv');i=rows(out/'inkling3.tsv')
    combined=[]
    for c in m:
        rr=dict(c)
        for name,source in [('dory',d),('inkling',i)]:
            x=source[c['key']];rr[name]=dict(**x,route=dict(zip('ABCD',c['options'])).get(x['letter']))
        combined.append(rr)
    inkling={}
    policies={}
    for arm in ('full','current'):
        subset=[r for r in combined if r['arm']==arm]
        p=[subset[j:j+2] for j in range(0,len(subset),2)]
        assert all(a['case']==b['case'] and a['options']==b['options'][::-1] for a,b in p)
        inkling[arm]=dict(exact_both=sum(all(x['inkling']['route']==x['expected'] for x in t) for t in p),
          wrong_agreed=sum(t[0]['inkling']['route']==t[1]['inkling']['route']!=t[0]['expected'] for t in p),
          held_cases_both=sum(t[0]['expected']=='hold' and all(x['inkling']['route']=='hold' for x in t) for t in p),
          false_dispatch=sum(r['expected']=='hold' and r['inkling']['route']!='hold' for r in subset),
          tokens=sum(r['inkling']['tokens'] for r in subset),cpu_s=sum(r['inkling']['cpu_s'] for r in subset),
          wall_s=sum(r['inkling']['wall_s'] for r in subset))
        decisions=[]
        for a,b in p:
            da,db=a['dory']['route'],b['dory']['route']
            ia,ib=a['inkling']['route'],b['inkling']['route'];lex=a['lexical'];assert lex==b['lexical']
            dc=consensus(da,db);ic=consensus(ia,ib)
            decisions.append(dict(case=a['case'],expected=a['expected'],routes={'lexical':lex,'dory_agree':dc,'inkling_agree':ic,
              'both_agree':consensus(dc,ic),'lexical_dory':consensus(lex,dc),'lexical_inkling':consensus(lex,ic)},
              dory_cpu=a['dory']['cpu_s']+b['dory']['cpu_s'],inkling_cpu=a['inkling']['cpu_s']+b['inkling']['cpu_s']))
        metrics={}
        for policy in decisions[0]['routes']:
            correct=sum(r['routes'][policy]==r['expected']!='hold' for r in decisions)
            wrong=sum(r['routes'][policy]!=r['expected'] and r['routes'][policy]!='hold' for r in decisions)
            sz=sum(r['routes'][policy]!='hold' for r in decisions)
            cpu=None if policy=='lexical' else sum((r['dory_cpu'] if policy in ('dory_agree','both_agree','lexical_dory') else 0)+(r['inkling_cpu'] if policy in ('inkling_agree','both_agree','lexical_inkling') else 0) for r in decisions)
            metrics[policy]=dict(correct_dispatch=correct,wrong_dispatch=wrong,held=16-sz,false_dispatch=sum(r['expected']=='hold' and r['routes'][policy]!='hold' for r in decisions),supported_held=sum(r['expected']!='hold' and r['routes'][policy]=='hold' for r in decisions),model_cpu_s=cpu,model_cpu_per_correct=cpu/correct if cpu is not None and correct else None)
        policies[arm]=dict(metrics=metrics,decisions=decisions)
    f,c=inkling['full'],inkling['current']
    lost=sum(all(r['inkling']['route']==r['expected'] for r in combined[j:j+2]) and not all(r['inkling']['route']==r['expected'] for r in combined[j+2:j+4]) for j in range(0,64,4))
    gate=dict(two_more=c['exact_both']>=f['exact_both']+2,no_loss=lost==0,no_wrong_agreed=c['wrong_agreed']==0,all_hold=c['held_cases_both']==4,beats_lexical=c['exact_both']>14,cpu_per_correct_nonincrease=f['exact_both']>0 and c['exact_both']>0 and c['cpu_s']/c['exact_both']<=f['cpu_s']/f['exact_both'])
    cur=policies['current']['metrics'];both=cur['both_agree']
    eligible=[cur[k] for k in ('dory_agree','inkling_agree') if cur[k]['wrong_dispatch']==0 and cur[k]['correct_dispatch']>0]
    cons_gate=dict(zero_wrong=both['wrong_dispatch']==0,half_supported=both['correct_dispatch']>=6,
                  better_than_lexical=both['correct_dispatch']>=cur['lexical']['correct_dispatch'] and both['wrong_dispatch']<cur['lexical']['wrong_dispatch'],
                  nonincreasing_model_cpu_per_correct=bool(eligible) and both['model_cpu_per_correct'] is not None and both['model_cpu_per_correct']<=min(x['model_cpu_per_correct'] for x in eligible))
    (out/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in combined))
    report=dict(inkling=inkling,context_gate=gate,consensus_gate=cons_gate,policies=policies)
    (out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(dict(inkling=inkling,context_gate=gate,consensus_gate=cons_gate,metrics={k:v['metrics'] for k,v in policies.items()}),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    for key,sha in PINS.items():assert hashlib.sha256((REF/key).read_bytes()).hexdigest()==sha,key
    prepare(a.output)
    assert (a.output/'manifest.json').read_bytes()==(REF/'manifest.json').read_bytes()
    assert run(a.workspace,a.output,'inkling3')==0
    score(a.output)
