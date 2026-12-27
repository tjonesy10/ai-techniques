"""Independent relation replay, cue enumeration and source-reference score audit."""
from __future__ import annotations
import argparse,collections,itertools,json
from pathlib import Path
from tools.x370_fact_audit import extract,anchor,h,n
from tools.x370_fact_closure import load,js
from tools.x373_symbolic_path import CUES,ARMS

def occurrences(text,phrase):
    # Find all literal occurrences with unicode word boundaries; no regex engine.
    def word(c):return c.isalnum() or c=='_'
    i=0
    while True:
        i=text.find(phrase,i)
        if i<0:return
        j=i+len(phrase)
        if (i==0 or not word(text[i-1])) and (j==len(text) or not word(text[j])):yield i,j
        i+=1

def cue_orders(q,subject):
    q=n(q);places=list(occurrences(q,subject))
    if len(places)!=1:return None
    lo,hi=places[0];candidates=collections.defaultdict(set)
    for relation,phrases in CUES.items():
        for phrase in phrases:
            for a,b in occurrences(q,phrase):
                if b<=lo or a>=hi:candidates[a,b].add(relation)
    selected=[]
    for a,b in sorted(candidates,key=lambda x:(x[0]-x[1],x[0])):
        if any(a<y and x<b for x,y,_ in selected):continue
        choices=candidates[a,b]
        if len(choices)!=1:return None
        selected.append((a,b,next(iter(choices))))
    if not 1<=len(selected)<=5:return None
    selected.sort();left=[r for a,b,r in reversed(selected) if b<=lo];right=[r for a,b,r in selected if a>=hi]
    # Enumerate placements of the left subsequence, rather than recursive merges.
    ordered=set()
    for left_slots in itertools.combinations(range(len(selected)),len(left)):
        l=iter(left);r=iter(right);slots=set(left_slots)
        ordered.add(tuple(next(l) if k in slots else next(r) for k in range(len(selected))))
    unordered=set(itertools.permutations([r for _,_,r in selected]))
    return [list(x) for x in selected],ordered,unordered

def evaluate(subject,sequences,arm,raw,edges,first,last):
    found=[];checks=0
    for seq in sorted(sequences):
        value=subject;positions=[]
        for rel in seq:
            checks+=1
            k=(value,rel);bank=first if arm in ('refresh','stale') else last
            if k not in bank:break
            p=bank[k];positions.append(p);value=edges[p][2]
        if len(positions)!=len(seq):continue
        if arm=='refresh':
            positions=[last[edges[p][:2]] for p in positions];value=subject
            for p in positions:
                a,_,b=edges[p]
                if a!=value:break
                value=b
            else:
                found.append((seq,positions,value))
            continue
        found.append((seq,positions,value))
    values={v for _,_,v in found};result=h(next(iter(values))) if len(values)==1 else None
    return dict(sequences=len(sequences),checks=checks,paths=[dict(relations=list(seq),positions=ps,edges=[dict(subject=h(edges[p][0]),object=h(edges[p][2]),source=h(raw[p])) for p in ps],answer=h(v)) for seq,ps,v in found],answer=result,distinct=len(values),stale=sum(edges[last[edges[p][:2]]][2]!=edges[p][2] for _,ps,_ in found for p in ps))

def run(src,out):
    m=json.loads((out/'manifest.json').read_text());p=(out/'predictions.jsonl').read_bytes();assert h(p)==m['predictions_sha256'] and m['cue_sha256']==h(js(CUES))
    predictions=[json.loads(x) for x in p.splitlines()];scores=[json.loads(x) for x in (out/'scored.jsonl').read_text().splitlines()];data={r['metadata']['source']:r for r in load(src,labels=True)}
    contexts={};seen=set();corrupted=0;lengths=collections.Counter()
    for row,score in zip(predictions,scores):
        key=row['source'];idx=row['index'];r=data[key];q=r['questions'][idx];digest=h(r['context']);assert (key,idx) not in seen;seen.add((key,idx))
        assert row['id']==h(key+':'+str(idx))==score['id'] and row['question_sha256']==h(q) and row['context_sha256']==digest
        if digest not in contexts:contexts[digest]=extract(r['context'])
        raw,edges,first,last,by=contexts[digest];anchors=anchor(q,by);assert sorted(h(a) for a in anchors)==row['anchors']
        subject=next(iter(anchors)) if len(anchors)==1 else '';orders=cue_orders(q,subject) if subject else None
        assert bool(orders)==row['compiled']==score['compiled']
        cues,ordered,unordered=orders or ([],set(),set());assert cues==row['cues']
        expected={'current':ordered,'unordered':unordered,'refresh':ordered,'stale':ordered,'direct':ordered if len(cues)==1 else set()}
        aliases={h(n(x)) for x in r['answers'][idx] if isinstance(x,str) and n(x)};assert sorted(aliases)==score['aliases']
        assert score['ceiling']==bool(aliases&{h(edges[p][2]) for p in last.values()})
        for a,seqs in expected.items():
            z=evaluate(subject,seqs,a,raw,edges,first,last);actual=row['arms'][a];assert z==actual
            accept=z['answer'] is not None;assert score['arms'][a]==dict(correct=accept and z['answer'] in aliases,accepted=accept,sequences=z['sequences'],checks=z['checks'],distinct=z['distinct'],path_count=len(z['paths']),stale=z['stale'] if accept else 0)
            if accept and a=='current':
                for path in z['paths']:lengths[len(path['positions'])]+=1
            if z['paths'] and corrupted<8:
                bad=json.loads(json.dumps(actual));bad['paths'][0]['edges'][0]['object']='0'*64
                try:assert bad==z
                except AssertionError:corrupted+=1
                else:raise AssertionError('corrupted evidence accepted')
    assert len(predictions)==len(scores)==len(seen)==600 and corrupted==8 and sorted(contexts)==m['contexts']
    report=json.loads((out/'report.json').read_text());assert report['compiled']==sum(x['compiled'] for x in scores) and report['ceiling']==sum(x['ceiling'] for x in scores)
    for group,subset in [(report['pooled'],scores),(report['sh'],[s for s in scores if '_sh_' in s['source']]),(report['mh'],[s for s in scores if '_mh_' in s['source']])]+[(v,[s for s in scores if s['source']==k]) for k,v in report['groups'].items()]:
        for a in ARMS:
            x=[s['arms'][a] for s in subset];g=group[a];correct=sum(y['correct'] for y in x);accepted=sum(y['accepted'] for y in x)
            assert g==dict(n=len(x),correct=correct,accepted=accepted,wrong=accepted-correct,abstained=len(x)-accepted,precision=correct/accepted if accepted else None,sequences=sum(y['sequences'] for y in x),checks=sum(y['checks'] for y in x),stale=sum(y['stale'] for y in x),ambiguity=sum(y['distinct']>1 for y in x),multiple_paths=sum(y['accepted'] and y['path_count']>1 for y in x))
    result=dict(queries=len(seen),arms=len(seen)*len(ARMS),histories=len(contexts),corruptions_rejected=corrupted,accepted_current_path_lengths=dict(lengths));(out/'audit.json').write_text(js(result));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(js(run(a.source,a.output)))
