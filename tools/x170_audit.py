"""Separate source parsing and exact verifier; no import from runner."""
import json, re, gzip, sys, hashlib, copy
from pathlib import Path
from fractions import Fraction
from collections import Counter
OUT=Path(__file__).resolve().parents[1]/'runs/X170-heldout-001'
N=Fraction
def numeric(s):
    s=s.strip().replace(' ','').replace(',','')
    percent=s.endswith('%')
    return N(s.rstrip('%'))/(100 if percent else 1)
def valid_number(s):
    return re.fullmatch(r'[+-]?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?(?:\s*%)?',s) is not None
def tokens(snippet):
    # Separate lexer: candidate numeric substrings, then word/dot boundaries.
    ans=set()
    pat=r'[+-]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?(?:\s*%)?'
    matcher=re.compile(pat+r'(?![\w.])')
    i=0
    while i<len(snippet):
        prior=snippet[i-1] if i else ''
        if i and (prior=='.' or prior=='_' or prior.isalnum()):
            i+=1;continue
        m=matcher.match(snippet,i)
        if m:
            ans.add(numeric(m.group()));i=m.end()
        else:i+=1
    return ans
def program(s):
    result=[]
    for raw in s.split('),'):
        raw=raw.strip()
        op,sep,tail=raw.partition('(')
        if not tail.endswith(')'):tail+=')'
        args=tail[:-1].split(',')
        if not sep or op not in ('add','subtract','multiply','divide') or len(args)!=2:raise ValueError('unsupported_step')
        step=[op]
        for val in map(str.strip,args):
            if val[:1]=='#' and val[1:].isdigit() and int(val[1:])<len(result):step.append(('ref',int(val[1:])))
            elif val.startswith('const_') and valid_number(val[6:]):step.append(('const',numeric(val[6:])))
            elif valid_number(val):step.append(('literal',numeric(val)))
            else:raise ValueError('unsupported_operand')
        result.append(step)
    if not 1<=len(result)<=8:raise ValueError('step_count')
    return result
def execute(seq):
    cache={}
    for i,(op,a,b) in enumerate(seq):
        x=cache[a[1]] if a[0]=='ref' else a[1]
        y=cache[b[1]] if b[0]=='ref' else b[1]
        if op=='add':v=x+y
        elif op=='subtract':v=x-y
        elif op=='multiply':v=x*y
        else:v=x/y
        cache[i]=v
    return cache[len(seq)-1]
def witness(seq,target,evidence):
    correct=abs(execute(seq)-target)<=N('0.00001')
    operands={value for step in seq for kind,value in step[1:] if kind=='literal'}
    return [correct,*[correct and not (operands-e) for e in evidence]]
def build(x):
    qa=x['qa'];r={'id':x['id']}
    try:seq=program(qa['program'])
    except ValueError as exc:return dict(r,excluded=str(exc))
    try:claim=numeric(str(qa['exe_ans']))
    except (ValueError,ZeroDivisionError):return dict(r,excluded='nonnumeric_answer')
    try:exact=execute(seq)
    except ZeroDivisionError:return dict(r,excluded='undefined_arithmetic')
    if abs(exact-claim)>N('0.00001'):return dict(r,excluded='reference_mismatch')
    # Preserve separator boundaries explicitly.
    q=qa['question']; snippets=list(qa['gold_inds'].values())
    full=x['pre_text']+x['post_text']+[str(c) for row in x['table'] for c in row]
    evidence=[tokens(q),tokens('\n'.join([q,*snippets])),tokens('\n'.join([q,*snippets,*full]))]
    outcomes={'reference':witness(seq,claim,evidence),'wrong_answer':witness(seq,exact+1,evidence)}
    first=next(((i,j,val) for i,step in enumerate(seq) for j,(kind,val) in enumerate(step[1:],1) if kind=='literal'),None)
    for key,values in [('absent_literal',[N(i) for i in range(1000000007,1000000015) if N(i) not in evidence[2]]),('present_distractor',sorted(evidence[1])[:32])]:
        outcomes[key]=None
        if first:
            i,j,old=first
            for v in values:
                if v==old:continue
                candidate=copy.deepcopy(seq);candidate[i][j]=('literal',v)
                try:answer=execute(candidate)
                except ZeroDivisionError:continue
                if answer!=exact:
                    outcomes[key]=witness(candidate,answer,evidence);break
    return dict(r,steps=len(seq),literal_count=len({v for step in seq for k,v in step[1:] if k=='literal'}),candidate_counts=list(map(len,evidence)),outcomes=outcomes)
def main():
    source=Path(sys.argv[1])/'test.json';assert hashlib.sha256(source.read_bytes()).hexdigest()==json.loads((OUT/'source-manifest.json').read_text())['hashes']['test.json']
    data=json.loads(source.read_text())
    raw=gzip.decompress((OUT/'receipts.json.gz').read_bytes());repeat=gzip.decompress((OUT/'repeat.json.gz').read_bytes());assert raw==repeat
    actual=json.loads(raw);expected=[build(x) for x in data];assert len(actual)==len(expected)==1147
    for a,e in zip(actual,expected):
        assert a==e,(a['id'],a,e)
    exclusions=Counter(a['excluded'] for a in expected if 'excluded' in a)
    counts={}
    for arm in ['reference','wrong_answer','absent_literal','present_distractor']:
        eligible=[r['outcomes'][arm] for r in expected if 'outcomes' in r and r['outcomes'][arm] is not None]
        counts[arm]={'n':len(eligible),'accepted':dict(zip(['arithmetic','question','gold','full'],map(sum,zip(*eligible))))}
    controls=[];idx=next(i for i,x in enumerate(expected) if x.get('outcomes',{}).get('present_distractor') is not None)
    for label in ['id','steps','literal_count','candidate_counts','reference','present_distractor']:
        bad=copy.deepcopy(actual[idx])
        if label=='id':bad['id']+='-fake'
        elif label in ('steps','literal_count'):bad[label]+=1
        elif label=='candidate_counts':bad[label][0]+=1
        else:bad['outcomes'][label][2]=not bad['outcomes'][label][2]
        assert bad!=expected[idx];controls.append(label)
    gates={'reference_retention':counts['reference']['accepted']['gold']/counts['reference']['n']>=.8,
           'wrong_answer_rejection':counts['wrong_answer']['accepted']['gold']==0,
           'absent_literal_rejection':counts['absent_literal']['n']>0 and counts['absent_literal']['accepted']['gold']==0,
           'repeat':raw==repeat,'corruptions':len(controls)==6}
    result={'census':len(data),'exclusions':dict(exclusions),'counts':counts,'gates':gates,'passed':all(gates.values()),'corruptions_rejected':len(controls)}
    (OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
