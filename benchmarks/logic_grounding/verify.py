"""External labels and independent solver check; do not reuse repair parser."""
import argparse
from collections import Counter
import hashlib,json,sys
from pathlib import Path
from sympy import symbols,Or,And,Not
from sympy.logic.inference import satisfiable
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.logic_grounding import compile_rule_context,repair_final_query_header
from benchmarks.logic_grounding.evaluate import STARTS,COUNT,KINDS,PREVIOUS


def oracle(n,clauses):
    vars=symbols(f"x1:{n+1}")
    f=And(*(Or(*(vars[abs(x)-1] if x>0 else Not(vars[abs(x)-1]) for x in c)) for c in clauses))
    return satisfiable(f,algorithm="dpll2") is not False


def test_pair(n,c,q,data):
    assert len(data)==2
    result=[]
    for lit,b in zip((q,-q),data):
        cs=c+((lit,),)
        gold=oracle(n,cs)
        assert type(b['sat']) is bool and b['sat']==gold and b['nodes']>=1
        w=b['witness']
        if gold:
            assert len(w)==n and set(w)<={'0','1'}
            assert all(any((w[abs(x)-1]=='1')==(x>0) for x in clause) for clause in cs)
        else:
            assert w is None
        result.append(gold)
    return tuple(result)


def label(p):
    return {(False,True):'true',(True,False):'false',(True,True):'unknown',(False,False):'inconsistent'}[p]


def verify(run,data,previous):
    m=json.loads((run/'report.json').read_text());assert m['rows']==1024
    metrics={}
    for kind in KINDS:
        counts=Counter(); prior_ids=set();prior_theories=set(); ids=set()
        for start in PREVIOUS:
            name=f'{kind}-{start}.jsonl';raw=(previous/name).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==m['prior_hashes'][name]
            for l in raw.decode().splitlines():
                x=json.loads(l);prior_ids.add(x['id']);prior_theories.add(x['context'].split(' $query$ ')[0])
        for start in STARTS:
            name=f'{kind}-{start}.jsonl';raw=(data/name).read_bytes();result=(run/name).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==m['input_hashes'][name]
            assert hashlib.sha256(result).hexdigest()==m['output_hashes'][name]
            lines=raw.decode().splitlines();rows=result.decode().splitlines()
            assert len(lines)==len(rows)==COUNT
            for i,(l,v) in enumerate(zip(lines,rows),start):
                x=json.loads(l);r=json.loads(v);counts['rows']+=1; ids.add(x['id'])
                assert r['line']==i and r['kind']==kind and r['id']==x['id'] and r['label']==x['answer'] and r['source_sha']==hashlib.sha256(l.encode()).hexdigest()
                assert r['prior_id']==(x['id'] in prior_ids) and r['prior_theory']==(x['context'].split(' $query$ ')[0] in prior_theories)
                counts['prior_id']+=r['prior_id'];counts['prior_theory']+=r['prior_theory']
                counts['label_'+r['label']]+=1
                ls=x['meta']['dimacs'].splitlines();declared,k=map(int,ls[0].split()[2:])
                cs=tuple(tuple(map(int,line.split()[:-1])) for line in ls[1:-1]);q=int(ls[-1].split()[0])
                assert len(cs)==k-1 and len(ls[-1].split())==2
                bound=max([abs(v) for c in cs for v in c] or [0])
                if bound<=declared and 0<abs(q)<=512:
                    n=max(declared,abs(q))
                    assert r['strict_ok']==(abs(q)<=declared)
                    assert r['n']==n and r['original_n']==declared and r['query']==q
                    sp=test_pair(n,cs,q,r['source_pair']);counts['source_sides']+=2
                    counts['strict_supported']+=r['strict_ok'];counts['repaired']+=not r['strict_ok']
                    counts['repair_label_unknown']+=not r['strict_ok'] and x['answer']=='unknown'
                    counts['repair_both_sat']+=not r['strict_ok'] and sp==(True,True)
                    counts['source_negated_label_match']+=label(sp)==x['answer']
                    counts['source_positive_label_match']+=label(sp[::-1])==x['answer']
                else:
                    assert 'source_error' in r
                    sp=None;counts['source_error']+=1
                try:
                    tn,tcs,tq=compile_rule_context(x['context'])
                except ValueError:
                    assert 'text_error' in r
                    counts['text_error']+=1
                    continue
                assert tn==r['text_n']
                tp=test_pair(tn,tcs,-tq,r['text_pair']);counts['text_sides']+=2
                counts['text_label_match']+=label(tp)==x['answer']
                if sp is not None:
                    counts['text_source_ordered_match']+=tp==sp
                    counts['text_source_unordered_match']+=sorted(tp)==sorted(sp)
        counts['unique_ids']=len(ids);metrics[kind]=dict(counts)
    # Deliberate bad base/header/query, unsupported language and false SAT certificate.
    bad=[
        "p cnf 2 2\n3 0\n4 0", # invalid base literal despite final repair
        "p cnf 2 3\n1 0\n3 0", # count mismatch
        "p cnf 2 2\n1 0\n3 4 0", # final not unit
        "p cnf 2 2\n1 0\n513 0", # over bound
    ]
    for text in bad:
        try:repair_final_query_header(text)
        except ValueError:continue
        raise AssertionError("accepted bad repair")
    for text in ["If it is blue then the dog is nice $query$ The dog is nice.","Some dog is red $query$ The dog is red.","If someone likes it then it is nice $query$ The dog is nice."]:
        try:compile_rule_context(text)
        except ValueError:continue
        raise AssertionError("accepted unsupported syntax")
    try:test_pair(1,((1,),),1,[dict(sat=True,witness="0",nodes=1),dict(sat=False,witness=None,nodes=1)])
    except AssertionError:pass
    else:raise AssertionError("accepted false witness")
    metrics['negative_controls']=8
    return metrics


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--previous",type=Path,required=True);p.add_argument("--run",type=Path,required=True);a=p.parse_args()
    result=verify(a.run,a.data,a.previous);print(json.dumps(result,indent=2));(a.run/'summary.json').write_text(json.dumps(result,indent=2)+"\n")
