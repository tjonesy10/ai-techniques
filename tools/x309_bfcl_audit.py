"""Independent reference and archive audit; raw proposals remain local."""
import argparse,collections,hashlib,json
from pathlib import Path
from tools.x309_bfcl_candidates import load_questions,propose,digest
from tools.x309_bfcl_score import PIN
def test(v,allowed,t):
    for a in allowed:
        if t=='string':
            if isinstance(v,str) and isinstance(a,str) and v.casefold().split()==a.casefold().split():return True
        elif t in ('boolean','integer'):
            if type(v).__name__==type(a).__name__==('bool' if t=='boolean' else 'int') and v==a:return True
        elif type(v) in (int,float) and type(a) in (int,float):
            if abs(v-a)<=max(1e-9,1e-9*max(abs(v),abs(a))):return True
    return False
def audit(src,out):
    rr=list(map(json.loads,(out/'rows.jsonl').read_text().splitlines()))
    archive={(r['split'],r['id'],r['mode']):r for r in rr};assert len(rr)==len(archive)
    verified=collections.Counter();summary=json.loads((out/'report.json').read_text())
    for split,sha in PIN.items():
        p=src/'possible_answer'/f'BFCL_v3_{split}.json';assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
        answers={r['id']:r['ground_truth'] for r in map(json.loads,p.read_text().splitlines())}
        cases={k:(q,f) for k,q,f in load_questions(src,split)[0]};private={(r['id'],r['mode']):r for r in map(json.loads,(out/f'{split}-private.jsonl').read_text().splitlines())}
        assert len(private)==2*len(cases)
        for key,(q,f) in cases.items():
            tool=f['name'];props=f['parameters']['properties'];g=answers[key]
            eligible=len(g)==1 and set(g[0])=={tool} and set(g[0][tool])==set(props) and all(isinstance(v,list) and v for v in g[0][tool].values())
            for mode in ('global','field'):
                r=private[key,mode];calls,fields=propose(q,f,mode=='field')
                assert calls==r['calls'] and fields==r['fields'] and len(calls)<=8
                assert all(len(v)<=8 for v in fields.values()) and all(set(c)==set(props) for c in calls)
                verified['source_only_proposal_sets']+=1
                if not eligible:
                    assert (split,key,mode) not in archive;continue
                a=archive[split,key,mode];expected=g[0][tool]
                assert a['candidate_digests']==[digest(c) for c in calls]
                assert a['schema_digest']==digest(f) and a['query_digest']==digest(q)
                flags=[all(test(c[k],expected[k],props[k]['type']) for k in props) for c in calls]
                covered={k:any(test(v,expected[k],props[k]['type']) for v in fields[k]) for k in props}
                assert a['accepted']==flags and a['fields_covered']==covered
                rank=flags.index(True)+1 if True in flags else None;assert a['rank']==rank
                verified['scored_rows']+=1;verified['candidate_checks']+=len(calls)
                verified['field_checks']+=len(covered)
        for mode in ('global','field'):
            cohort=[r for r in rr if r['split']==split and r['mode']==mode]
            r=summary[split]['summaries'][mode]
            assert r['evaluated']==len(cohort) and r['top1']==sum(x['rank']==1 for x in cohort) and r['top8']==sum(x['rank'] is not None for x in cohort)
    assert verified['scored_rows']==len(rr)
    (out/'audit.json').write_text(json.dumps(dict(verified),indent=2)+'\n');print(dict(verified))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.source,a.output)
