"""Source-only regular-language proposals on frozen semantic-disjoint classes."""
import argparse
from collections import defaultdict, Counter
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import time
import unicodedata

from tools import x527_regex_split as source
from tools.x528_regex_semantic import compile_regex, signature, witness, accepts, Unsupported

EXPECTED = '9c7712fb35db11b579d6389146529be4954e03890e8205bbb20b18de7641dfb0'
CLASSES = {'digit':'[0-9]', 'upper':'[A-Z]', 'lower':'[a-z]',
           'vowel':'[AEIOUaeiou]', 'letter':'[A-Za-z]'}
CLASS_PATTERNS = {
    'upper': r'(?:capital|upper[- ]?case)\s+letters?',
    'lower': r'(?:small|lower[- ]?case)\s+letters?',
    'vowel': r'vowels?', 'digit': r'(?:numbers?|digits?)', 'letter': r'letters?'}
CLASS_RX = '|'.join('(?P<'+k+'>'+v+')' for k,v in CLASS_PATTERNS.items())
NUMBERS = {w:i for i,w in enumerate(
    'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split()) if i}
NUMBERS.update({str(i):i for i in range(1,21)})
QUOTED = r"(?P<quote>['\"])(?P<literal>[A-Za-z0-9]+)(?P=quote)"
WORDS = r'(?P<word>[A-Za-z0-9]+)'
ARM_NAMES = ('raw','literal_count','typed')


def digest(value):
    return sha256(json.dumps(value,separators=(',',':'),sort_keys=True).encode()).hexdigest()


def partition(path):
    data=source.read_source(path/'datasets')
    sigs, rejected = {}, {}
    for t in sorted({r[2] for r in data if source.eligible(r[2])}):
        try:
            sigs[t]=signature(compile_regex(t))
        except Unsupported as e:
            rejected[t]=str(e)
    parent=source.grouped(data,range(len(data)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    seen={}
    for i,r in enumerate(data):
        if r[2] in sigs:
            j=seen.setdefault(sigs[r[2]],i)
            a,b=root(i),root(j)
            parent[max(a,b)]=min(a,b)
    semantic=[root(i) for i in range(len(data))]
    actual=sha256(json.dumps([semantic,sorted(sigs.items()),sorted(rejected.items())],
                             separators=(',',':')).encode()).hexdigest()
    if actual != EXPECTED:
        raise ValueError('partition digest mismatch')
    dev, held = [], []
    for i,r in enumerate(data):
        if r[2] in sigs:
            (held if source.held(semantic[i]) else dev).append((i,*r,sigs[r[2]]))
    byclass={}
    for r in held:
        byclass.setdefault(r[4],r)
    keys=sorted(byclass,key=lambda s:sha256(('X529:'+s).encode()).hexdigest())[:120]
    chosen=[byclass[k] for k in keys]
    assert len(dev)==3985 and len(held)==855 and len(byclass)==394 and len(chosen)==120
    assert not {r[4] for r in dev}&{r[4] for r in held}
    return dev, chosen, actual


def analyze(text, mode):
    text=unicodedata.normalize('NFKC',text)
    if mode=='raw':
        return tuple(re.findall(r'[a-z0-9]+',text.lower())), (), {}
    pattern=QUOTED+'|'+(r'\b(?:'+CLASS_RX+r')\b|' if mode=='typed' else '')+WORDS
    tokens, shape, slots, index = [], [], {}, {}
    counts=Counter()
    for m in re.finditer(pattern,text,flags=re.I):
        typ=val=None
        if m.group('literal') is not None:
            typ,val='L',m.group('literal')
        elif mode=='typed' and m.lastgroup in CLASSES:
            typ,val='T',CLASSES[m.lastgroup]
        elif m.group('word').lower() in NUMBERS:
            typ,val='N',str(NUMBERS[m.group('word').lower()])
        if typ is None:
            tokens.append(m.group('word').lower())
            continue
        key=(typ,val)
        if key not in index:
            slot=typ+str(counts[typ])
            counts[typ]+=1
            index[key]=slot
            slots[slot]=val
        slot=index[key]
        shape.append(slot)
        tokens.append('@'+slot)
    return tuple(tokens),tuple(shape),slots


def features(tokens):
    return frozenset([*(('w',x) for x in tokens),
                       *(('b',a,b) for a,b in zip(tokens,tokens[1:]))])


def template(target,slots):
    if not slots:
        return None
    lookup={(k[0],v):k for k,v in slots.items()}
    used=set()
    result=[]
    def segment(typ,val):
        tag=lookup.get((typ,val))
        if tag is None:
            result.append((False,val))
        else:
            result.append((True,tag))
            used.add(tag)
    for part in re.findall(r'\[[^]]*\]|\{[^}]*\}|[A-Za-z0-9]+|.',target):
        if part.startswith('['):
            segment('T',part)
        elif part.startswith('{'):
            for x in re.findall(r'[0-9]+|.',part):
                segment('N',x)
        elif part.isalnum():
            segment('L',part)
        else:
            result.append((False,part))
    if used != set(slots):
        return None
    return tuple(result)


def render(parts,slots):
    return ''.join(slots[v] if is_slot else v for is_slot,v in parts)


def propose(dev, queries, reverse=False):
    """Only dev has target; queries are exactly (row_id,variant,text)."""
    indexed={m:defaultdict(list) for m in ARM_NAMES}
    ordered=list(reversed(dev)) if reverse else dev
    for i,human,synth,target in ordered:
        for v,text in enumerate((human,synth)):
            for mode in ARM_NAMES:
                tokens,shape,slots=analyze(text,mode)
                parts=target if mode=='raw' else template(target,slots)
                if parts is not None:
                    indexed[mode][shape].append((i,v,features(tokens),parts))
    prep_counts={m:sum(map(len,groups.values())) for m,groups in indexed.items()}
    result=[]
    times=Counter()
    for i,v,text in (list(reversed(queries)) if reverse else queries):
        for mode in ARM_NAMES:
            start=time.process_time()
            tokens,shape,slots=analyze(text,mode)
            f=features(tokens)
            ranked=[]
            for j,w,g,parts in indexed[mode][shape]:
                n=len(f&g)
                if n:
                    ranked.append((-n/len(f|g),j,w,parts))
            ranked.sort(key=lambda x:x[:3])
            selected=[]
            seen=set()
            for _,j,w,parts in ranked:
                target=parts if mode=='raw' else render(parts,slots)
                if target not in seen:
                    selected.append((j,w,target))
                    seen.add(target)
                if len(selected)==5:
                    break
            result.append((i,v,mode,selected))
            times[mode]+=time.process_time()-start
    return sorted(result,key=lambda r:r[:3]),prep_counts,dict(times)


@lru_cache(maxsize=6000)
def compiled(text):
    try:
        d=compile_regex(text)
        return d,signature(d)
    except Unsupported:
        return None


def score(proposals, gold):
    metrics=defaultdict(Counter)
    checks=disagreements=witness_checks=witness_failures=0
    for i,v,mode,items in proposals:
        counts=metrics[f'{mode}:{v}']
        counts['queries']+=1
        counts['empty']+=not items
        d,s=compiled(gold[i][0])
        found=[]
        for _,_,t in items:
            counts['proposals']+=1
            candidate=compiled(t)
            if candidate is None:
                counts['invalid']+=1
                found.append(False)
                continue
            a,b=candidate
            w=witness(a,d)
            same=w is None
            checks+=1
            disagreements+=same!=(b==s)
            if w is not None:
                if accepts(a,w)==accepts(d,w):
                    disagreements+=1
                if len(w)<=12:
                    witness_checks+=1
                    witness_failures+=(bool(re.fullmatch(t,w))!=accepts(a,w)
                                       or bool(re.fullmatch(gold[i][0],w))!=accepts(d,w))
            found.append(same)
        counts['top1']+=bool(found and found[0])
        counts['top5']+=any(found)
    return {k:dict(v) for k,v in sorted(metrics.items())},checks,disagreements,witness_checks,witness_failures


def controls():
    t,s=compiled('a|b'),compiled('[ab]')
    w=compiled('a+')
    shape1=analyze("lines with string 'dog' 2 times", 'typed')
    shape2=analyze("lines with string 'cat' 3 times", 'typed')
    parts=template('.*(dog){2,}.*',shape1[2])
    return [witness(t[0],s[0]) is None,
            witness(t[0],w[0]) is not None,
            parts is not None and render(parts,shape2[2])=='.*(cat){3,}.*',
            shape1[1]!=analyze("lines with string 'cat'",'typed')[1],
            # An asserted equivalence of different languages fails an independent product check.
            (t[1]==w[1])!=(witness(t[0],w[0]) is not None),
            template('.*dog.*',shape1[2]) is None]


def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('source',type=Path)
    arg.add_argument('out',type=Path)
    arg.add_argument('--private-receipt',type=Path,required=True)
    args=arg.parse_args()
    started=datetime.now(timezone.utc).isoformat()
    wall,cpu=time.perf_counter(),time.process_time()
    dev,selected,ds=partition(args.source)
    partition_cpu=time.process_time()-cpu
    # Strip all held-out targets and signatures before either generator call.
    queries=[(i,v,x) for i,h,s,_,_ in selected for v,x in enumerate((h,s))]
    training=[r[:4] for r in dev]
    a,n,at=propose(training,queries)
    b,m,bt=propose(training,queries,True)
    # Candidate receipt is written before constructing the offline acceptance map.
    args.private_receipt.write_text(json.dumps(a,separators=(',',':')))
    receipt=digest(a)
    gold={i:(t,sig) for i,_,_,t,sig in selected}
    before=time.process_time()
    metrics,checks,disagreements,wchecks,wfail=score(a,gold)
    eval_cpu=time.process_time()-before
    ctr=controls()
    spent=time.perf_counter()-wall
    actual_cpu=time.process_time()-cpu
    typed=metrics['typed:0']['top5']
    raw=metrics['raw:0']['top5']
    lit=metrics['literal_count:0']['top5']
    result={'started_at':started,'completed_at':datetime.now(timezone.utc).isoformat(),
            'partition_digest':ds,'selected_classes':len(selected),'selected_digest':digest(sorted(r[4] for r in selected)),
            'query_count':len(queries),'training_pairs':len(training),'receipt_digest':receipt,
            'candidate_count':sum(len(r[-1]) for r in a),'prep_counts':n,'metrics':metrics,
            'independent_products':checks,'product_disagreements':disagreements,
            'bounded_witness_checks':wchecks,'witness_reference_failures':wfail,
            'controls':ctr,'partition_cpu_s':partition_cpu,
            'proposal_cpu_first_s':at,'proposal_cpu_reverse_s':bt,'evaluation_cpu_s':eval_cpu,
            'total_cpu_s':actual_cpu,'total_wall_s':spent,
            'gates':[ds==EXPECTED and len(selected)==120,a==b and n==m,
                     not disagreements and not wfail,typed>=24 and typed-raw>=12 and typed>=lit,
                     all(ctr),spent<=360]}
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
