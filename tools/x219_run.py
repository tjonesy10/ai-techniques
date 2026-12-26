"""X218 worker with guard-first scheduling; only scheduling condition changes."""
import hashlib,json,math,pathlib,re,resource,sys,time,unicodedata
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from tools.x214_run import parse,OPENINGS,DECISIONS,STATIC,S,SF,SUBJECTS
def sha(x):return hashlib.sha256(x).hexdigest()
def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
OPEN_SUM={'Supplier onboarding opened':'supplier_onboarding','Payment cleanup opened':'payment_cleanup','Risk audit opened':'risk_audit'}
DEC_SUM={'Procurement decision requested':'supplier_onboarding','AP decision requested':'payment_cleanup','Risk decision requested':'risk_audit'}
LABEL={v:k for k,v in S.items()}
FAM_PHRASES={'supplier_onboarding':('supplier onboarding','supplier-onboarding','onboarding','procurement'),'payment_cleanup':('payment cleanup','payment-cleanup','accounts payable','ap requested'),'risk_audit':('risk audit','vendor risk')}
def candidate(row,known):
    h=re.fullmatch(r'\[(OBL-[A-Za-z0-9]+)\] (.+?) - (.+)',row['subject'] or '')
    if not h:return None,None
    case,summary=h[1],h[3];family=known.get(case);sub=rev=epoch=None;kind=None
    matches=re.findall(r'(?i)review\s+(?:round|cycle)\s+([1-9][0-9]*)\b',row['body'])
    if len(matches)>1:return None,None
    epoch=int(matches[0]) if matches else None
    if summary in OPEN_SUM:
        if family is not None:return None,None
        family=OPEN_SUM[summary];kind='workstream_opened';hyp=next(x for x,f in OPENINGS.items() if f==family)
    elif summary in DEC_SUM:
        if family!=DEC_SUM[summary]:return None,None
        kind='internal_decision';hyp=next(x for x,f in DECISIONS.items() if f==family)
    elif summary=='Closure confirmed':
        if family is None:return None,None
        kind='closure_confirmed';hyp='Closure was confirmed for this workstream.'
    else:
        q=re.fullmatch(r'(.+?) revision ([1-9][0-9]*) (received|approved|invalidated)',summary)
        m=re.fullmatch(r'(.+?) now requires revision ([1-9][0-9]*)',summary)
        a=q or m
        if not a:return None,None
        sub=S.get(a[1].lower());rev=int(a[2])
        if sub is None or SF[sub]!=family:return None,None
        label=next(s for s in SUBJECTS if S[s.lower()]==sub)
        if q:kind='fact_'+q[3];hyp=f'{label} revision {rev} was {q[3]}.'
        else:kind='requirement_revised';hyp=f'{label}: required revision is now {rev}.'
    if (kind not in ('workstream_opened','closure_confirmed'))!=(epoch is not None):return None,None
    if epoch is not None:hyp+=f' Review round {epoch}.'
    expected_files=[f'{case}_{sub}_v{rev}.pdf'] if kind=='fact_received' else []
    if row['files']!=expected_files:return None,None
    return {'case':case,'family':family,'kind':kind,'subject':sub,'revision':rev,'epoch':epoch},hyp

def normalize(x):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',x)).strip().casefold()
def guard(body,candidate):
    text=normalize(body)
    if re.search(r'\b(?:not|never|no longer|cannot|unconfirmed)\b',text):
        # "no longer valid" is a true invalidation, not contradiction.
        if candidate['kind']!='fact_invalidated' or not re.search(r'\bis no longer valid\b',text) or re.search(r'\b(?:not|never|cannot|unconfirmed)\b',text):return False
    if re.findall(r'(?i)OBL-[A-Za-z0-9]+',body):return False
    if candidate['revision'] is not None:
        revs={int(v) for v in re.findall(r'\b(?:revision(?: is now)?|version)\s+([0-9]+)\b',text)}
        if revs!={candidate['revision']}:return False
        found={S[s] for s in S if re.search(r'\b'+re.escape(s)+r'\b',text)}
        if found!={candidate['subject']}:return False
    else:
        for fam,phrases in FAM_PHRASES.items():
            if fam!=candidate['family'] and any(x in text for x in phrases):return False
    return True

def probability(z):
    win=max(range(3),key=lambda k:z[k]);mx=max(z);p=[math.exp(float(x)-mx) for x in z]
    return win,p[win]/sum(p)
def run(inp,model,tokenizer_dir,manifest,out):
    start=time.perf_counter();m=json.loads(manifest.read_text())
    assert sha(model.read_bytes())==m['fp32_sha256'];assert sha((tokenizer_dir/'tokenizer.json').read_bytes())==m['tokenizer_sha256'];assert sha((tokenizer_dir/'config.json').read_bytes())==m['config_sha256']
    cfg=json.loads((tokenizer_dir/'config.json').read_text());assert cfg['id2label']=={'0':'contradiction','1':'entailment','2':'neutral'}
    data=json.loads(inp.read_text());results={};jobs=[];t=time.perf_counter()
    for item in data:
        key,row,known=item['id'],item['row'],item['known'];strict=parse(row,known);c,hyp=candidate(row,known);norm=c if c is not None and normalize(row['body'])==normalize(hyp) else None
        guarded=guard(row['body'],c) if c else False
        results[key]={'id':key,'strict':strict,'header':c,'normalize':norm,'hypothesis':hyp,'structural_guard':guarded,'nli':norm,'guarded_nli':norm if guarded else None,'scores':None}
        if c and norm is None and guarded:
            jobs.extend([(key,0,row['body'],hyp),(key,1,hyp,row['body'])])
    deterministic_s=time.perf_counter()-t;t=time.perf_counter()
    opt=ort.SessionOptions();opt.intra_op_num_threads=2;opt.inter_op_num_threads=1
    session=ort.InferenceSession(str(model),sess_options=opt,providers=['CPUExecutionProvider'])
    tok=Tokenizer.from_file(str(tokenizer_dir/'tokenizer.json'));tok.no_padding();tok.no_truncation()
    enc=[]
    for key,d,p,h in jobs:
        ids=tok.encode(p,h).ids;assert len(ids)<=256
        enc.append((key,d,ids,sha(blob([p,h]))))
    enc.sort(key=lambda v:(len(v[2]),v[0],v[1]));load_token_s=time.perf_counter()-t
    outputs={};padded=effective=0;t=time.perf_counter()
    for i in range(0,len(enc),8):
        batch=enc[i:i+8];width=max(len(j[2]) for j in batch);ids=np.full((len(batch),width),1,dtype=np.int64);mask=np.zeros_like(ids)
        for k,(_,_,seq,_) in enumerate(batch):ids[k,:len(seq)]=seq;mask[k,:len(seq)]=1
        logits=session.run(None,{'input_ids':ids,'attention_mask':mask})[0]
        assert np.isfinite(logits).all()
        padded+=ids.size;effective+=int(mask.sum())
        for (key,d,seq,ph),z in zip(batch,logits):
            vals=[float(v) for v in z];win,prob=probability(vals)
            outputs.setdefault(key,{})[d]={'logits':vals,'winner':win,'probability':prob,'pair_sha256':ph,'tokens':len(seq)}
        assert time.perf_counter()-start<120 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<2*1024**2
    infer_s=time.perf_counter()-t
    for key,by in outputs.items():
        r=results[key];scores=[by[i] for i in range(2)];r['scores']=scores
        if all(z['winner']==1 and z['probability']>=m['threshold'] for z in scores):
            r['nli']=r['header']
            if r['structural_guard']:r['guarded_nli']=r['header']
    raw=blob([results[k] for k in sorted(results)])+b'\n';out.mkdir(parents=True,exist_ok=False);(out/'receipts.json').write_bytes(raw)
    (out/'timing.json').write_text(json.dumps({'wall_s':time.perf_counter()-start,'deterministic_s':deterministic_s,'load_token_s':load_token_s,'inference_s':infer_s,'model_pairs':len(enc),'model_rows':len(outputs),'padded_tokens':padded,'effective_tokens':effective,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'model_bytes':model.stat().st_size,'receipt_sha256':sha(raw),'onnxruntime':ort.__version__},indent=2)+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
