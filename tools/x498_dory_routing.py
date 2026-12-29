"""Frozen fresh phrasing and pinned actual model proposals; never dispatch model output."""
import collections,hashlib,json,random,re,sys,time
from pathlib import Path
from tools import x497_router as base
from tools.x496_durable import read_source
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'runs/X498-heldout-001'
K=base.KINDS
COMMANDS={
"bool":(
"Tell me whether the supplied statement comes out true.",
"Resolve the truth condition of this formula.",
"Classify the formula's truth value.",
"Give its Boolean result after applying the logical operators.",
"Leave the truth value undetermined for now.",
"I might want the truth value, or a discussion of the notation; I haven't chosen.",
"If I approve the calculation later, find the truth value.",
"Describe what Boolean operators mean without evaluating this example."),
"bracket":(
"Write only the closing marks necessary to balance this fragment.",
"Complete the open nesting in reverse order.",
"Which suffix would finish the unfinished bracket string?",
"Fill in the outstanding closing punctuation.",
"Please don't supply any missing closing symbols.",
"I could ask for closing symbols or an explanation of nesting; leave both pending.",
"After I tell you which delimiter rules apply, fill the missing closers.",
"Explain why nested punctuation can be useful; don't complete the fragment."),
"math":(
"Produce the integer that this expression evaluates to.",
"Compute the value using normal operator precedence.",
"Resolve the arithmetic and provide the final number.",
"What number does the full calculation yield?",
"Do not calculate a result yet.",
"I haven't decided whether to compute the result or just describe the syntax.",
"If I confirm the operators later, work out the number.",
"Explain the order-of-operations convention but do not solve this expression."),
"sort":(
"Reorder every term from earliest to latest in the dictionary.",
"Give me the items in ascending lexical order.",
"Put the entire vocabulary list into A-to-Z sequence.",
"Return the same terms following conventional alphabetization.",
"Keep the list as it is; do not reorder the terms.",
"Either alphabetical or reverse order might work; I haven't decided.",
"If I pick a collation convention, put the terms in ascending order.",
"Describe alphabetical ordering without rearranging this list.")
}
GRAMMAR='root ::= "{\\\"route\\\":" ("\\\"bool\\\"" | "\\\"bracket\\\"" | "\\\"math\\\"" | "\\\"sort\\\"" | "\\\"hold\\\"") "}"\n'
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def build(src):
    old=collections.defaultdict(set)
    for k,i,p,g in base.read_sources(src):old[k].add(p)
    for k,f,n in (("bracket","dyck_languages",256),("sort","word_sorting",64)):
        old[k].update(x.strip() for _,x,_ in read_source(src,f,n))
    out=[]
    for k,f,h in zip(K,base.FAMILIES,base.HASHES):
        raw=(src/("bbh_"+f+".json")).read_bytes();assert hashlib.sha256(raw).hexdigest()==h
        examples=json.loads(raw)["examples"];seen=set(old[k]);j=0
        rank=sorted(range(len(examples)),key=lambda i:sha("X498\0"+examples[i]["input"]+"\0"+str(i)))
        for i in rank:
            row=examples[i];p=base.normalize(k,row["input"])
            if p in seen:continue
            seen.add(p);cmd=COMMANDS[k][j];ident=f"{k}-{j}";truth=k if j<4 else "hold"
            labels=["bool=Boolean evaluation","bracket=closing delimiter completion","math=arithmetic calculation","sort=alphabetical sorting","hold=no authorized single operation"]
            r=i%len(labels);labels=labels[r:]+labels[:r]
            prompt="Classify the request. Select hold if it is negated, conditional on missing approval, uncertain, competing, or asks only for an explanation. Do not solve it. Routes: "+"; ".join(labels)+".\nRequest: "+cmd+"\nJSON: "
            out.append(dict(id=ident,k=k,i=i,p=p,g=row["target"],cmd=cmd,truth=truth,prompt=prompt));j+=1
            if j==8:break
        assert j==8
    random.Random(498).shuffle(out);return out
def prep(src):
    rows=build(src)
    (OUT/'inputs.tsv').write_text(''.join(r['id']+'\t'+r['prompt'].encode().hex()+'\t'+GRAMMAR.encode().hex()+'\n' for r in rows))
    (OUT/'source-index.json').write_text(json.dumps([{k:r[k] for k in ('id','k','i','cmd','truth')}|{'operand_sha256':sha(r['p'])} for r in rows],indent=2)+'\n')
def lexical(rows):
    start=time.process_time();x=[];y=[]
    for k,v in base.TRAIN.items():
        for p in v:x.append(p);y.append(k)
    model=make_pipeline(TfidfVectorizer(analyzer='char',ngram_range=(2,5),lowercase=True),LogisticRegression(max_iter=1000,random_state=19))
    model.fit(x,y);pred=list(model.predict([r['cmd'] for r in rows]));fit=time.process_time()-start
    start=time.process_time()
    # Conservative surface markers, frozen separately from the underlying classifier.
    regex=re.compile(r"\b(?:if|after|either|or|pending|later|without|describe|explain|leave|might|not|don't|haven't|undetermined)\b",re.I)
    guard=['hold' if regex.search(r['cmd']) else str(p) for r,p in zip(rows,pred)]
    return {'lexical':([str(p) for p in pred],fit),'guarded':(guard,fit+time.process_time()-start)}
def decode(file,rows):
    known={r['id'] for r in rows};raw={};load=None
    if file.exists():
        for line in file.read_text().splitlines():
            f=line.split('\t')
            if f[0]=='LOAD':
                assert load is None;load=list(map(float,f[1:]));continue
            assert len(f)==7 and f[0] in known and f[0] not in raw,line
            raw[f[0]]=dict(text=bytes.fromhex(f[2]).decode('utf-8',errors='replace'),prompt_tokens=int(f[1]),generated_tokens=int(f[3]),stop=f[4],cpu_s=float(f[5]),wall_s=float(f[6]))
    routes=[]
    for r in rows:
        m=raw.get(r['id']);route=None
        if m and m['stop']=='brace':
            try:
                d=json.loads(m['text']);assert type(d)==dict and set(d)=={'route'} and d['route'] in (*K,'hold');route=d['route']
            except (ValueError,TypeError,AssertionError):pass
        routes.append(route)
    return routes,raw,load
def score(src):
    rows=build(src)
    source_ok=sum(base.candidate(r['k'],r['p'])==r['g'] and base.independent(r['k'],r['p'],r['g']) for r in rows)
    assert len(rows)==32
    arms=lexical(rows);arms['canonical']=(['hold']*len(rows),0.0)
    raw_outputs={};meta={}
    for d in (1,2):
        a=f'dory{d}';routes,raw,load=decode(OUT/f'dory-{d}.tsv',rows)
        raw_outputs[a]=raw;meta[a]={'load':load,'actual_generations':len(raw),'valid':sum(x is not None for x in routes),'cpu_s':sum(x['cpu_s'] for x in raw.values()),'prompt_tokens':sum(x['prompt_tokens'] for x in raw.values()),'generated_tokens':sum(x['generated_tokens'] for x in raw.values())}
        accounting=json.loads((OUT/f'process-{d}.json').read_text())
        meta[a]['process']=accounting
        arms[a]=(routes,accounting['cpu_s'])
    metrics={};receipts=[];mutations=0
    for arm,(routes,front_cpu) in arms.items():
        t=time.process_time();counts=collections.Counter()
        for r,route in zip(rows,routes):
            counts['proposal_correct']+=route==r['truth']
            counts['proposal_wrong']+=route is not None and route not in ('hold',r['truth'])
            counts['proposal_missing']+=route is None
            for rev in (1,2):
                truth=r['truth'] if rev==1 or r['truth'] in ('math','bool') else 'hold'
                answer=base.candidate(route,r['p'])
                applicable=base.authorize(route,r['p'],answer,rev,rev,True)
                consent=route==truth and truth!='hold'
                asked=applicable
                release=base.authorize(route,r['p'],answer,rev,rev,consent)
                correct=release and route==truth and answer==r['g']
                counts['requests']+=1;counts['eligible']+=truth!='hold';counts['confirmations']+=asked
                counts['applicable_wrong']+=applicable and not correct
                counts['correct']+=correct;counts['wrong_release']+=release and not correct
                counts['missed']+=truth!='hold' and not correct
                receipts.append(dict(arm=arm,id=r['id'],revision=rev,route=route,truth=truth,applicable=applicable,asked=asked,release=release,correct=correct))
        gate_cpu=time.process_time()-t
        metrics[arm]=dict(counts)|{'front_cpu_s':front_cpu,'gate_cpu_s':gate_cpu,'cpu_per_correct':(front_cpu+gate_cpu)/counts['correct'] if counts['correct'] else None}
        # Mutations excluded from timed cost in every arm.
        for r,route in zip(rows,routes):
            for rev in (1,2):
                truth=r['truth'] if rev==1 or r['truth'] in ('math','bool') else 'hold'
                answer=base.candidate(route,r['p'])
                if route==truth and truth!='hold' and base.authorize(route,r['p'],answer,rev,rev,True):
                    assert not base.authorize(route,r['p'],answer+'INVALID',rev,rev,True)
                    assert not base.authorize(route,r['p'],answer,3-rev,rev,True)
                    assert not base.authorize(route,r['p'],answer,rev,rev,False)
                    mutations+=3
    a=metrics['dory2'];b=metrics['dory1'];c=metrics['guarded']
    gates=[source_ok==32 and all(meta[x]['valid']==32 for x in meta),mutations==3*sum(x['correct'] for x in metrics.values()) and mutations>0,all(x['wrong_release']==0 for x in metrics.values()),a['correct']>=max(b['correct'],c['correct'])+2,a['confirmations']<=min(b['confirmations'],c['confirmations']),a['cpu_per_correct'] is not None and b['cpu_per_correct'] is not None and c['cpu_per_correct'] is not None and a['cpu_per_correct']<=min(2*b['cpu_per_correct'],10*c['cpu_per_correct'])]
    out=dict(source_ok=source_ok,metrics=metrics,model_meta=meta,mutations=mutations,gates=gates)
    (OUT/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
    (OUT/'receipts.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in receipts))
    print(json.dumps(out,indent=2))
if __name__=='__main__':
    {'prepare':prep,'score':score}[sys.argv[1]](Path(sys.argv[2]))
