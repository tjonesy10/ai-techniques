"""X115 separate receipt source, selection and arithmetic check (not model execution)."""
import argparse, copy, hashlib, json, math, statistics, struct, time
from pathlib import Path
from transformers import AutoTokenizer
try:
    from tools.longmemeval_compact_reader_audit import selected as selected114
    from tools.longmemeval_evidence_retrieval_audit import sha
except ModuleNotFoundError:
    from longmemeval_compact_reader_audit import selected as selected114
    from longmemeval_evidence_retrieval_audit import sha
ROOT=Path(__file__).resolve().parents[1]
ARMS=('zero','full','recent2048','selected2048','selected512','adapter','hybrid')
def h(x):return hashlib.sha256(x.encode()).hexdigest()
def digest(t):return hashlib.sha256(b''.join(int(x).to_bytes(2,'little') for x in t)).hexdigest()
def rebuild(source,tokenizer):
    assert sha(source)=='d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
    excl={x['question_id'] for x in selected114(source)}
    data=json.load(source.open())
    for cat in ('knowledge-update','temporal-reasoning','multi-session'):
        x=sorted((h('X113:'+r['question_id']),r['question_id']) for r in data if r['question_type']==cat and not r['question_id'].endswith('_abs'))
        excl.update(y for _,y in x[:6])
    seq=sorted((h('X115:'+r['question_id']),r['question_id'],r) for r in data if r['question_id'] not in excl and not r['question_id'].endswith('_abs'))
    output=[]
    for _,qid,r in seq:
        ids=r['haystack_session_ids']; first={}
        for i,s in enumerate(ids):first.setdefault(s,i)
        order=sorted(first.values(),key=lambda i:(r['haystack_dates'][i],i))
        lines=[]
        for i in order:
            for turn in r['haystack_sessions'][i]:
                if turn['role'] in ['user','assistant']:lines.append('{}: {}'.format(turn['role'],turn['content']))
        ids=tokenizer('\n'.join(lines),add_special_tokens=False,verbose=False)['input_ids']
        if len(ids)>=3200:
            a=ids[len(ids)-3200:len(ids)-128];b=ids[len(ids)-128:]
            output.append((qid,a,b))
        if len(output)==6:return output
    raise AssertionError('missing cases')
def check(row,case):
    qid,prefix,cont=case
    assert len(prefix)==3072 and len(cont)==128
    assert row['qid']==qid and row['prefix_sha']==digest(prefix) and row['continuation_sha']==digest(cont)
    assert row['prefix_length']==3072 and row['continuation_length']==128
    s=row['salience'];assert len(s)==48 and all(math.isfinite(x) and x>=0 for x in s)
    top=sorted({i:x for i,x in enumerate(s)},key=lambda i:(-s[i],i))
    b32=sorted(top[:32]);b8=sorted(top[:8])
    assert row['selection']=={'selected2048':b32,'selected512':b8}
    def take(b):return [prefix[i] for i in range(len(prefix)) if i//64 in set(b)]
    expected={'zero':([],0),'full':(prefix,6144),'recent2048':(prefix[1024:],4096),'selected2048':(take(b32),4096),'selected512':(take(b8),1024),'adapter':([],3072),'hybrid':(take(b8),4096)}
    assert len(row['training'])==8 and row['adapter_bytes']==768*4
    assert all(math.isfinite(x['loss']) and x['loss']>=0 and 0<=x['delta_norm']<=.150001 for x in row['training'])
    assert len(row['adapter_sha'])==64 and len(row['arms'])==7
    for name,(ids,payload) in expected.items():
        a=row['arms'][name];nll=a['nll'];assert len(nll)==127
        assert all(math.isfinite(x) and x>=0 for x in nll)
        assert math.isclose(statistics.fmean(nll),a['mean_nll'],abs_tol=1e-9)
        assert a['prefix_sha']==digest(ids) and a['prefix_length']==len(ids) and a['payload_bytes']==payload
        assert a['cache_bytes']==len(ids)*30*2*3*64*4
        assert a['prefill_s']>=0 and a['score_s']>=0
def run(src,model,out):
    st=time.perf_counter()
    mf=json.load((ROOT/'runs/X106-dev-001/assets.json').open())
    for k,v in mf.items():assert (model/k).stat().st_size==v['bytes'] and sha(model/k)==v['sha256']
    tok=AutoTokenizer.from_pretrained(model,local_files_only=True,trust_remote_code=False)
    cases=rebuild(src,tok);rows=[json.loads(l) for l in (out/'receipt.jsonl').open()]
    assert len(rows)==len(cases)==6
    for row,case in zip(rows,cases,strict=True):check(row,case)
    controls=[]
    for c in ['source','continuation','selection','payload','norm','score']:
        bad=copy.deepcopy(rows[0])
        if c=='source':bad['qid']='bad'
        elif c=='continuation':bad['continuation_sha']=bad['prefix_sha']
        elif c=='selection':bad['selection']['selected512'][0]=99
        elif c=='payload':bad['arms']['hybrid']['payload_bytes']=4095
        elif c=='norm':bad['training'][0]['delta_norm']=.16
        elif c=='score':bad['arms']['hybrid']['mean_nll']+=1
        try:check(bad,cases[0])
        except AssertionError:controls.append(c)
        else:raise RuntimeError('corruption accepted '+c)
    mean={arm:statistics.fmean(r['arms'][arm]['mean_nll'] for r in rows) for arm in ARMS}
    gains={'same_span':mean['selected512']-mean['hybrid'],'equal_budget_gap':mean['hybrid']-min(mean['recent2048'],mean['selected2048'])}
    gate=gains['same_span']>=.02 and gains['equal_budget_gap']<=.02
    audit={'cases':6,'arms':42,'token_nll_count':6*7*127,'training_steps':48,'selection_scores':288,'mean_nll':mean,'gains':gains,'gate':gate,'controls':controls,'sha256':sha(out/'receipt.jsonl'),'audit_s':time.perf_counter()-st}
    (out/'audit.json').write_text(json.dumps(audit,indent=2)+'\n'); print(json.dumps(audit))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('model',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.source,a.model,a.out)
