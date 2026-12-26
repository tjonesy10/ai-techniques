"""Source-only primitive argument proposal generation; references loaded by separate evaluator."""
import argparse,collections,hashlib,itertools,json,re,time
from pathlib import Path
PIN={'simple':'fbc37b2ad252bf9af985582e0e07b456173fe627d957491472ea9cef5fb83158','live_simple':'b398743e6c0dfd2a87cee97a3bc1b9b90b81edc228c3153a820a93b51186fc00'}
TYPES={'string','integer','number','float','boolean'}
STOP=set('a an the this that these those to of for is are in on with and or value values type parameter parameters field fields input output given using by from at as can should be'.split())
TOKEN=re.compile(r"[A-Za-z0-9][\w@./:+-]*",re.UNICODE)
NUMBER=re.compile(r'(?<![\w.])[-+]?\d+(?:,\d{3})*(?:\.\d+)?(?![\w.])')
QUOTE=re.compile(r'"([^"\n]{1,120})"|(?<!\w)\x27([^\x27\n]{1,120})\x27(?!\w)')
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def load_questions(src,split):
    path=src/f'BFCL_v3_{split}.json';assert hashlib.sha256(path.read_bytes()).hexdigest()==PIN[split]
    rows=[json.loads(l) for l in path.read_text().splitlines()];assert len({r['id'] for r in rows})==len(rows)
    chosen=[];counts=collections.Counter()
    for r in rows:
        try:
            assert len(r['question'])==len(r['question'][0])==len(r['function'])==1
            msg=r['question'][0][0];assert msg['role']=='user' and isinstance(msg['content'],str)
            q=msg['content'];f=r['function'][0];props=f['parameters']['properties'];req=f['parameters']['required']
        except (ValueError,KeyError,TypeError,AssertionError):counts['structure']+=1;continue
        if not (1<=len(props)<=4 and set(req)==set(props) and all(v.get('type') in TYPES for v in props.values()) and len(q.encode())<=1600):
            counts['schema_or_length']+=1;continue
        chosen.append((r['id'],q,f))
    return chosen,dict(counts,eligible=len(chosen),total=len(rows))
def words(x):
    return re.findall('[a-z0-9]+',re.sub(r'([a-z0-9])([A-Z])',r'\1 \2',str(x)).casefold())
def pool(q,typ,enum):
    """Values originate in visible query text or schema enum literally mentioned."""
    vals={}
    def add(v,s,e,priority):
        if isinstance(v,str) and not v.strip():return
        k=digest(v);row=(v,s,e,priority)
        previous=vals.get(k)
        if previous is None or (-priority,s,e)<(-previous[3],previous[1],previous[2]):vals[k]=row
    if typ in ('integer','number','float'):
        for m in NUMBER.finditer(q):
            text=m.group().replace(',','')
            if typ=='integer':
                if '.' in text:continue
                v=int(text)
            else:v=float(text)
            add(v,m.start(),m.end(),2)
    elif typ=='boolean':
        for m in re.finditer(r'\b(true|false|yes|no)\b',q,re.I):
            add(m.group().casefold() in ('true','yes'),m.start(),m.end(),2)
    else:
        for m in QUOTE.finditer(q):
            s=m.start(1) if m.group(1) is not None else m.start(2)
            value=m.group(1) if m.group(1) is not None else m.group(2);add(value,s,s+len(value),8)
        toks=list(TOKEN.finditer(q))
        for i,m in enumerate(toks):
            for j in range(i,min(i+4,len(toks))):
                s,e=m.start(),toks[j].end()
                if e-s>120 or re.search(r'[\n!?;]',q[s:e]):continue
                v=q[s:e].strip();ws=words(v)
                if not ws or all(w in STOP for w in ws):continue
                # Prefer quoted, capitalized, and digit-bearing spans; no answer values.
                priority=3 if all(x.group()[0].isupper() for x in toks[i:j+1]) else 2 if any(ch.isdigit() for ch in v) else 0
                add(v,s,e,priority)
    for v in enum if isinstance(enum,list) else []:
        # Use only literal enum values mentioned, not unobserved options.
        if (typ=='string' and isinstance(v,str)) or (typ=='integer' and type(v)is int) or (typ in ('number','float') and type(v) in (int,float)) or (typ=='boolean' and type(v)is bool):
            m=re.search(r'(?<!\w)'+re.escape(str(v))+r'(?!\w)',q,re.I)
            if m:add(v,m.start(),m.end(),10)
    return list(vals.values())
def ranked(q,field,desc,values,aware):
    names=set(words(field))-STOP
    descriptions=set(words(desc)[:12])-STOP-names
    ts=[(m.group().casefold(),m.start(),m.end()) for m in re.finditer(r'[A-Za-z0-9]+',q)]
    def rank(row):
        v,s,e,priority=row;base=2.*priority
        if aware:
            def proximity(cues,w):
                ds=[min(abs(s-b),abs(e-a)) for word,a,b in ts if word in cues and (b<=s or a>=e)]
                return w/(1+min(ds)/8) if ds else 0.
            base+=proximity(names,8)+proximity(descriptions,3)
            if isinstance(v,str) and names.intersection(words(v)):base-=2.
        return (base,-s,-(e-s))
    return sorted(values,key=lambda x:(rank(x),digest(x[0])),reverse=True)[:8]
def propose(q,f,aware):
    fields=sorted(f['parameters']['properties']);per_field={};beams=[({},0.)]
    for k in fields:
        meta=f['parameters']['properties'][k]
        vals=pool(q,meta['type'],meta.get('enum',[]))
        ranks=ranked(q,k,meta.get('description',''),vals,aware)
        per_field[k]=[r[0] for r in ranks]
        # Rank-sum beam, identical width and field pool caps in both methods.
        expanded=[({**a,k:r[0]},s-i) for a,s in beams for i,r in enumerate(ranks)]
        beams=sorted(expanded,key=lambda x:(-x[1],digest(x[0])))[:8]
    return [a for a,_ in beams],per_field
def generate(src,out):
    out.mkdir(parents=True,exist_ok=True);stats={}
    for split in PIN:
        t=time.process_time();qs,counts=load_questions(src,split);setup=time.process_time()-t;rows=[];cpu=collections.Counter()
        for key,q,f in qs:
            for mode in ('global','field'):
                t=time.process_time();calls,fields=propose(q,f,mode=='field');cpu[mode]+=time.process_time()-t
                rows.append(dict(id=key,tool=f['name'],mode=mode,query_digest=digest(q),schema_digest=digest(f),calls=calls,fields=fields))
        (out/f'{split}-private.jsonl').write_text(''.join(json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n' for r in rows))
        stats[split]=dict(counts=counts,setup_cpu_s=setup,proposal_cpu_s=dict(cpu),schema_names_digest=digest(sorted({f['name'] for _,_,f in qs})))
    (out/'generation.json').write_text(json.dumps(stats,indent=2,sort_keys=True)+'\n');print(stats)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();generate(a.source,a.output)
