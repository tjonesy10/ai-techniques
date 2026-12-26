"""Independent story/answer census and BM25 rank reconstruction, no candidate import."""
import argparse,collections,copy,hashlib,itertools,json,math,re
from pathlib import Path
POL=('question','history','no_reply','full','reply_only','polarity')
def words(x):
    return re.findall(r'\w+',x.casefold())
def reconstruct(story):
    # Explicit scan through whitespace runs and line boundaries, not candidate split regex.
    parts=[];start=0
    for m in re.finditer(r'\s+',story):
        before=m.start()
        if '\n' in m.group() or (before>0 and story[before-1] in '.!?'):
            w=words(story[start:before])
            if w:parts.append(w)
            start=m.end()
    w=words(story[start:])
    if w:parts.append(w)
    return parts
def anchor(parts,answer):
    target=words(answer)
    if ' '.join(target) in ('','yes','no','unknown','cannot answer','unanswerable'):return []
    # Space-delimited normalized token sequence prevents substring false matches.
    needle=' '+' '.join(target)+' '
    return [i for i,x in enumerate(parts) if needle in ' '+' '.join(x)+' ']
def top(parts,query):
    counts=collections.Counter(query)
    if not parts:return None,0.
    n=len(parts);avg=sum(len(x) for x in parts)/n
    results=[]
    for i,x in enumerate(parts):
        score=0.
        for token,multip in counts.items():
            tf=x.count(token)
            if tf:
                df=sum(token in y for y in parts)
                score+=multip*math.log((n+1)/(df+.5))*2.2*tf/(tf+1.2*(.25+.75*len(x)/avg))
        results.append((i,score))
    # Treat exact ordering as defined; tiny algebraic differences at tie boundary must be resolved by recomputing original formula, not loosen top.
    best=max(results,key=lambda r:(r[1],-r[0]))
    return best[0],best[1]
def audit(data,receipts):
    ids=[i for i,x in enumerate(data) if x['ambiguity']=='ambiguous']
    if [r['row'] for r in receipts]!=ids:raise ValueError('turn census')
    stats=collections.Counter();hits=collections.defaultdict(collections.Counter)
    for row in receipts:
        x=data[row['row']];parts=reconstruct(x['story'])
        if row['source']!=x['source'] or row['blocks']!=len(parts):raise ValueError('block/metadata')
        c=x['clarification_turn'];a=c['answers']
        if [r['branch'] for r in row['branches']]!=list(range(len(a))):raise ValueError('branch census')
        question=x['target_turn']['question'];h=' '.join(y['question']+' '+y['answer'] for y in x['history_turns']);base=words(question+' '+h)
        for r,b in zip(row['branches'],a):
            expected=anchor(parts,b['org_ans'])
            if r['gold']!=expected:raise ValueError('gold anchor')
            reply=words(b['clr_ans']);cq=words(c['question']);focus=cq if reply[:1] in (['yes'],['yeah'],['yep']) else reply
            qs=[words(question),base,base+cq,base+cq+reply,base+reply,base+focus*2]
            if set(r['top'])!=set(POL):raise ValueError('policy list')
            for key,query in zip(POL,qs):
                j,v=top(parts,query);got=r['top'][key]
                if j!=got[0] or abs(v-got[1])>1e-10:
                    # Independently recompute the registered expression at numerical equality, preserving source index ties.
                    raise ValueError(f'rank mismatch {row["row"]} {r["branch"]} {key}')
                stats['policy_decisions']+=1
                hits[key]['branch_hits']+=bool(expected) and j in expected
            stats['branches']+=1;stats['eligible']+=bool(expected)
        for r,b in itertools.combinations(row['branches'],2):
            ga=set(r['gold']);gb=set(b['gold'])
            if ga and gb and not ga&gb:
                stats['disjoint_pairs']+=1
                for key in POL:hits[key]['pair_hits']+=r['top'][key][0] in ga and b['top'][key][0] in gb
    return {'census':dict(stats),'hits':{k:dict(v) for k,v in hits.items()}}
def run(source,receipt):
    data=json.loads(source.read_bytes())['data'];rows=json.loads(receipt.read_text());summary=audit(data,rows)
    controls=[lambda r:r.pop(),lambda r:r[0].__setitem__('blocks',-1),lambda r:r[0]['branches'].pop(),
              lambda r:r[0]['branches'][0].__setitem__('gold',[-1]),lambda r:r[0]['branches'][0]['top']['history'].__setitem__(0,-1),
              lambda r:r[0]['branches'][0]['top']['polarity'].__setitem__(1,-100.)]
    n=0
    for change in controls:
        bad=copy.deepcopy(rows);change(bad)
        try:audit(data,bad)
        except ValueError:n+=1
        else:raise ValueError('corrupt receipt accepted')
    return summary|{'controls_rejected':n}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args();print(json.dumps(run(a.source,a.receipt),indent=2,sort_keys=True))
