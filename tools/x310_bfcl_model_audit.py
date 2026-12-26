"""Independent first-object scan, strict typed comparison, and archive receipt audit."""
import argparse,hashlib,json,math,collections
from pathlib import Path
from tools.x309_bfcl_candidates import load_questions,digest,propose,PIN as QUESTIONS
from tools.x309_bfcl_score import PIN

def scan(raw,props):
    try:
        s=raw.decode().lstrip()
        if not s.startswith('{'):return None
        level=0;quoted=False;escape=False;end=None
        for i,c in enumerate(s):
            if quoted:
                if escape:escape=False
                elif c=='\\':escape=True
                elif c=='"':quoted=False
            elif c=='"':quoted=True
            elif c=='{':level+=1
            elif c=='}':
                level-=1
                if level==0:end=i+1;break
        if end is None:return None
        def pairs(items):
            if len(dict(items))!=len(items):raise ValueError('duplicate')
            return dict(items)
        d=json.loads(s[:end],object_pairs_hook=pairs)
        if set(d)!=set(props):return None
        for k,v in d.items():
            typ=props[k]['type']
            if typ=='integer' and type(v) is not int:return None
            if typ=='boolean' and type(v) is not bool:return None
            if typ=='string' and type(v) is not str:return None
            if typ in ('number','float') and (type(v) not in (int,float) or not math.isfinite(v)):return None
        return d
    except (ValueError,UnicodeError,OverflowError):return None

def compatible(x,y,typ):
    if typ=='string':return type(x)==type(y)==str and x.casefold().split()==y.casefold().split()
    if typ=='integer':return type(x)==type(y)==int and x==y
    if typ=='boolean':return type(x)==type(y)==bool and x==y
    if type(x) not in (int,float) or type(y) not in (int,float):return False
    return abs(x-y)<=max(1e-9,1e-9*abs(x),1e-9*abs(y))

def audit(src,out,backend):
    records=list(map(json.loads,(out/(backend+'-rows.jsonl')).read_text().splitlines()))
    manifest=json.loads((out/'manifest.json').read_text())
    reads={r.split('\t')[0]:r.split('\t')[1:] for r in (out/(backend+'-private.tsv')).read_text().splitlines()[1:]}
    prompts=dict(l.split('\t',1) for l in (out/'inputs.tsv').read_text().splitlines())
    bases={r['uid']:r for r in map(json.loads,(out/'baseline-private.jsonl').read_text().splitlines())}
    summary=json.loads((out/(backend+'-report.json')).read_text());assert len(reads)==len(records)==len(prompts)==len(bases)==len(manifest)==24
    assert [r['uid'] for r in records]==[r['uid'] for r in manifest]
    checks=0;fields=0
    for cohort in QUESTIONS:
        path=src/'possible_answer'/f'BFCL_v3_{cohort}.json';assert hashlib.sha256(path.read_bytes()).hexdigest()==PIN[cohort]
        expectations={r['id']:r['ground_truth'] for r in map(json.loads,path.read_text().splitlines())}
        eligible=load_questions(src,cohort)[0];want=sorted(eligible,key=lambda r:digest('x310-source-only-proposal-v1:'+r[0]))[:12]
        observed=[r for r in records if r['split']==cohort];assert [r['id'] for r in observed]==[x[0] for x in want]
        counts=collections.Counter()
        for row,(key,q,f) in zip(observed,want):
            uid=row['uid'];assert uid==digest([cohort,key]);assert row['schema_digest']==digest(f) and row['query_digest']==digest(q)
            assert hashlib.sha256(bytes.fromhex(prompts[uid])).hexdigest()==row['prompt_sha256']
            n,hexraw,gen,stop,c,w=reads[uid];raw=bytes.fromhex(hexraw);assert row['raw_sha256']==hashlib.sha256(raw).hexdigest()
            assert (row['input_tokens'],row['generated_tokens'],row['stop'],row['cpu_s'],row['wall_s'])==(int(n),int(gen),stop,float(c),float(w))
            props=f['parameters']['properties'];p=scan(raw,props);assert row['valid']==(p is not None)
            assert row['model_digest']==(digest(p) if p is not None else None)
            b,_=propose(q,f,True);assert b==bases[uid]['baseline'] and row['baseline_digests']==[digest(x) for x in b]
            # Digest dedupe is defined over exact JSON types.
            m=b if p is None else ([p]+[v for v in b if digest(v)!=digest(p)])[:8]
            assert row['mixed_digests']==[digest(x) for x in m]
            refs=expectations[key][0][f['name']]
            def decisions(calls):
                nonlocal checks,fields
                ret=[]
                for call in calls:
                    checks+=1;fs=[]
                    for k in props:
                        fields+=1;fs.append(k in call and any(compatible(call[k],v,props[k]['type']) for v in refs[k]))
                    ret.append(set(call)==set(props) and all(fs))
                return ret
            bf,mf,pf=decisions(b),decisions(m),decisions([] if p is None else [p])
            assert row['baseline_flags']==bf and row['mixed_flags']==mf and row['model_correct']==any(pf)
            counts.update(dict(n=1,valid=int(p is not None),model_correct=int(any(pf)),base_top1=int(bool(bf) and bf[0]),base_top8=int(any(bf)),mixed_top1=int(bool(mf) and mf[0]),mixed_top8=int(any(mf)),lost_baseline=int(any(bf) and not any(mf)),new_correct=int(any(mf) and not any(bf))))
        assert counts==summary[cohort]['totals']
    result=dict(rows=len(records),call_checks=checks,field_checks=fields,source_only_manifest=True,independent_object_parser=True)
    (out/(backend+'-audit.json')).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--backend',choices=('dory1','inkling3'),default='dory1');a=p.parse_args();audit(a.source,a.output,a.backend)
