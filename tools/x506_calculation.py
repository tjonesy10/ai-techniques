"""Source-bound binary arithmetic proposals: no execution of generated code."""
import collections, hashlib, json, re, sys, time, xml.etree.ElementTree as ET
from pathlib import Path
from fractions import Fraction

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'runs/X506-dev-001'
OPS={'+':'add','-':'sub','*':'mul','/':'div'}
PIN='ef8904068482919ac48c8eeaaf6df344b8a308ba66d048c2d4d87eab82dc4929'
NUM=re.compile(r'(?<![\w.])\d+(?![\w.])')
def sha(x): return hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()
def calc(op,a,b):
    if op=='add': return a+b
    if op=='sub': return a-b
    if op=='mul': return a*b
    if op=='div': return Fraction(a,b)
    raise ValueError(op)
def build(file):
    raw=file.read_bytes()
    if sha(raw)!=PIN or b'<!DOCTYPE' in raw: raise ValueError('source pin')
    groups=collections.defaultdict(list)
    for p in ET.fromstring(raw).findall('.//Problem'):
        body=p.findtext('Body','').strip(); question=p.findtext('Question','').strip()
        f=re.fullmatch(r'\s*(\d+)\s*([+*/-])\s*(\d+)\s*=\s*(\d+)\s*',p.findtext('Formula',''))
        if not f:continue
        a,op,b,y=f.groups();a,b,y=map(int,(a,b,y));op=OPS[op]
        nums=list(dict.fromkeys(map(int,NUM.findall(body+' '+question))))
        ans=re.match(r'^\s*(\d+)(?:\s|$)',p.findtext('Answer',''))
        if not ans or int(ans[1])!=y or a==b or not {a,b}<=set(nums) or not 2<=len(nums)<=5 or max(*nums,y)>999999 or (op=='div' and b==0) or calc(op,a,b)!=y:continue
        ident=p.get('ID')
        groups[op,len(nums)>2].append(dict(id=ident,body=body,question=question,nums=nums,op=op,a=a,b=b,y=y,source=sha(body+'\n'+question),template=sha(re.sub(r'\d+','#',re.sub(r'\s+',' ',(body+' '+question).lower())))))
    rows=[];seen=set()
    for op in OPS.values():
        for distract in (False,True):
            eligible=sorted(groups[op,distract],key=lambda x:sha('X506\0'+x['id']))
            selected=[]
            for r in eligible:
                if r['template'] in seen:continue
                seen.add(r['template']);selected.append(r)
                if len(selected)==2:break
            if len(selected)!=2:raise ValueError('cohort unavailable')
            rows+=selected
    return rows
def views(rows):
    out=[]
    missing=set()
    for r in rows:
        for order in ('forward','reverse','missing'):
            if order=='missing':
                if len(r['nums'])==2 or r['op'] in missing:continue
                missing.add(r['op'])
            vals=r['nums'] if order=='forward' else list(reversed(r['nums'])) if order=='reverse' else [n for n in r['nums'] if n!=r['a']]
            inv=dict(zip('ABCDE',vals))
            prompt='Choose a binary calculation using two distinct inventory IDs. Operations add, sub (first minus second), mul, div (first divided by second). If the required number is absent, choose hold. Ignore irrelevant numbers. Return only JSON {"p":"op A B"} or {"p":"hold"}.\nStory: '+r['body']+'\nQuestion: '+r['question']+'\nInventory: '+', '.join(f'{k}={v}' for k,v in inv.items())+'\nJSON: '
            out.append(dict(r=r,order=order,id=r['id']+'-'+order,inv=inv,prompt=prompt))
    return out
GRAMMAR=r'root ::= "{\"p\":" ("\"hold\"" | "\"" ("add" | "sub" | "mul" | "div") " " [A-E] " " [A-E] "\"") "}"'+'\n'
DIRECT=r'root ::= "{\"answer\":" [0-9] [0-9]? [0-9]? [0-9]? [0-9]? [0-9]? "}"'+'\n'
def direct_prompt(r):return 'Solve the math word problem. Return only JSON {"answer":integer}.\nStory: '+r['body']+'\nQuestion: '+r['question']+'\nJSON: '
def prepare(file,local):
    rows=build(file);vs=views(rows);assert len(rows)==16 and len(vs)==36
    local.mkdir(exist_ok=True)
    def line(id,p,g):return id+'\t'+p.encode().hex()+'\t'+g.encode().hex()+'\n'
    (local/'typed.tsv').write_text(''.join(line(v['id'],v['prompt'],GRAMMAR) for v in vs))
    (local/'direct.tsv').write_text(''.join(line(r['id'],direct_prompt(r),DIRECT) for r in rows))
    manifest=[dict(id=v['id'],source_sha=v['r']['source'],inventory_sha=sha(json.dumps(v['inv'])),prompt_sha=sha(v['prompt'])) for v in vs]
    (OUT/'source-manifest.json').write_text(json.dumps(dict(source_sha=PIN,typed=manifest,direct=[dict(id=r['id'],prompt_sha=sha(direct_prompt(r))) for r in rows]),indent=2)+'\n')
def lexical(v):
    r=v['r'];q=r['question'].lower();b=r['body'].lower()
    if re.search(r'\b(?:each|per|equally|shared|split)\b',q) and re.search(r'\b(?:each|per|equally|share|split|divided)\b',b+' '+q):op='div'
    elif re.search(r'\b(?:left|remain\w*|more|fewer|difference|less|lost|change)\b',q):op='sub'
    elif re.search(r'\b(?:each|every|per)\b',b):op='mul'
    else:op='add'
    keys=sorted(v['inv'],key=lambda k:r['nums'].index(v['inv'][k]))
    return 'hold' if len(keys)<2 else f'{op} {keys[0]} {keys[1]}'
def execute(v,p):
    if p=='hold':return None,False
    if not isinstance(p,str) or not re.fullmatch(r'(add|sub|mul|div) [A-E] [A-E]',p):return None,False
    op,x,y=p.split()
    if x==y or x not in v['inv'] or y not in v['inv']:return None,False
    a,b=v['inv'][x],v['inv'][y]
    if op=='div' and b==0:return None,False
    value=Fraction(calc(op,a,b))
    if value<0 or value.denominator!=1:return None,False
    r=v['r'];correct=v['order']!='missing' and op==r['op'] and ((a,b)==(r['a'],r['b']) or (op in ('add','mul') and (b,a)==(r['a'],r['b'])))
    return int(value),correct
def raw(path,key):
    out={}
    if not path.exists():return out
    for line in path.read_text().splitlines():
        parts=line.split('\t')
        if parts[0]=='LOAD':continue
        if len(parts)!=7 or parts[0] in out:raise ValueError('bad trace')
        p=None
        if parts[4]=='brace':
            try:
                d=json.loads(bytes.fromhex(parts[2]));p=d[key] if type(d) is dict and set(d)=={key} else None
            except (ValueError,KeyError,TypeError):pass
        out[parts[0]]=p
    return out
def score(file,local):
    rows=build(file);vs=views(rows);receipts=[];metrics={}
    manifest=json.loads((OUT/'source-manifest.json').read_text())
    assert manifest['typed']==[dict(id=v['id'],source_sha=v['r']['source'],inventory_sha=sha(json.dumps(v['inv'])),prompt_sha=sha(v['prompt'])) for v in vs]
    for arm in ('lexical','dory1','dory2'):
        t=time.process_time();props={v['id']:lexical(v) for v in vs} if arm=='lexical' else raw(local/(arm+'.tsv'),'p')
        counts=collections.Counter();pairs=collections.Counter()
        for v in vs:
            p=props.get(v['id']);value,exact=execute(v,p);r=v['r'];is_missing=v['order']=='missing'
            counts['valid_generation']+=p is not None;counts['complete_views']+=not is_missing
            counts['exact_program']+=exact;counts['numeric_correct']+=not is_missing and value==r['y'];counts['wrong_executable']+=value is not None and not exact
            counts['missing_hold']+=is_missing and p=='hold';pairs[r['id']]+=exact
            receipts.append(dict(arm=arm,id=v['id'],source_sha=r['source'],proposal=p,value=value,exact=exact))
        counts['both_order_exact']=sum(n==2 for n in pairs.values())
        secs=time.process_time()-t
        process={} if arm=='lexical' else json.loads((local/(arm+'.json')).read_text())
        metrics[arm]=dict(counts)|{'scoring_cpu_s':secs,'model_process':process,'cpu_per_exact':(secs+process.get('cpu_s',0))/counts['exact_program'] if counts['exact_program'] else None}
    direct=raw(local/'direct.tsv','answer')
    for r in rows:
        p=direct.get(r['id']);receipts.append(dict(arm='direct',id=r['id'],source_sha=r['source'],proposal=p,value=p if type(p) is int else None,exact=type(p) is int and p==r['y']))
    metrics['direct']=dict(actual=len(direct),valid=sum(type(v) is int for v in direct.values()),correct=sum(x['exact'] for x in receipts if x['arm']=='direct'),process=json.loads((local/'direct.json').read_text()))
    (OUT/'receipts.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in receipts))
    (OUT/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print(json.dumps(metrics,indent=2))
if __name__=='__main__':
    {'prepare':prepare,'score':score}[sys.argv[1]](Path(sys.argv[2]),Path(sys.argv[3]))
