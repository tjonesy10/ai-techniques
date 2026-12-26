"""Reconstruct evidence, tokenization and label/receipt gates; no neural recomputation."""
import argparse,collections,copy,gzip,hashlib,json,math,pathlib,resource,time
from tokenizers import Tokenizer
from .x196_audit import independent_sent
ROOT=pathlib.Path(__file__).resolve().parents[1]
LABELS=['CONTRADICT','SUPPORT','NEI']
def read(p):return [json.loads(l) for l in p.read_text().splitlines()]
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def reconstruct(claims,corpus,rr):
    jobs={};known=set();retrieved=set();truth={};oracle=set()
    def put(q,d,mode,ids):
        key=(q['id'],d,mode);doc=corpus[d] if d>=0 else None
        premise='' if doc is None else doc['title']+' '+ ' '.join(doc['abstract'][i] for i in ids)
        # Runner joins title plus selected sentences; no extra trailing space with empty list.
        if doc is not None and not ids:premise=doc['title']
        jobs[key]=(premise,q['claim'],ids)
    for q,r in zip(claims,rr,strict=True):
        assert q['id']==r['id'];cited=set(q['cited_doc_ids']);annotated={int(i) for i in q['evidence']};assert annotated<=cited
        put(q,-1,'empty',[]);rd={v[0] for v in r['docs']['full'][:3]}
        for d in cited|rd:
            known_pair=(q['id'],d)
            if d in cited:
                known.add(known_pair);truth[known_pair]=q['evidence'].get(str(d),[]);put(q,d,'full',list(range(len(corpus[d]['abstract']))))
            if d in rd:retrieved.add(known_pair)
            ranks=independent_sent(q['claim'],corpus[d])['top'];idx=sorted(v[0] for v in ranks[:3]);put(q,d,'top3',idx)
            if d in annotated:
                oracle.add(known_pair);options=sorted((sorted(v['sentences']) for v in q['evidence'][str(d)]),key=lambda x:(len(x),x));put(q,d,'oracle',options[0])
    return jobs,known,retrieved,truth,oracle
def check(r,key,job,full,tok):
    q,d,mode=key;p,h,ids=job
    assert r['id']==f'{q}/{d}/{mode}' and (r['claim_id'],r['doc_id'],r['mode'])==key and r['indices']==ids
    assert r['input_sha256']==sha(blob([p,h])) and r['text_bytes']==len(p.encode())
    a=full.encode(p,h);b=tok.encode(p,h)
    assert r['raw_tokens']==len(a.ids) and r['effective_tokens']==len(b.ids) and r['truncated']==(len(b.ids)<len(a.ids)) and r['token_sha256']==sha(blob(b.ids))
    z=r['logits'];assert len(z)==3 and all(math.isfinite(v) for v in z);j=max(range(3),key=lambda i:z[i]);v=math.exp(z[j]-max(z))/sum(math.exp(x-max(z)) for x in z)
    assert r['stance']==LABELS[j] and abs(r['probability']-v)<1e-12 and r['gate']==(LABELS[j] if LABELS[j]!='NEI' and v>=.9 else None)
def label(e):
    if not e:return 'NEI'
    ls={v['label'] for v in e};assert len(ls)==1;return next(iter(ls))
def complete(r,e):return bool(e) and not r['truncated'] and any(set(v['sentences'])<=set(r['indices']) for v in e)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('model',type=pathlib.Path);p.add_argument('retrieval',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X197-heldout-001/source-manifest.json').read_text())
    for base,hs in ((a.source,pin['data_hashes']),(a.model,pin['model_hashes'])):
        for f,h in hs.items():assert sha((base/f).read_bytes())==h
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes());rows=json.loads(raw);assert all(json.loads((d/'timing.json').read_text())['receipt_sha256']==sha(raw) for d in (a.first,a.repeat))
    source=gzip.decompress((a.retrieval/'receipts.json.gz').read_bytes());assert sha(source)==pin['x196_receipt_sha256']
    claims=read(a.source/'data/claims_dev.jsonl');corpus={r['doc_id']:r for r in read(a.source/'data/corpus.jsonl')};rr=json.loads(source)
    jobs,known,retrieved,truth,oracle=reconstruct(claims,corpus,rr);keys=sorted(jobs,key=lambda k:f'{k[0]}/{k[1]}/{k[2]}');assert len(keys)==len(rows)
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));tok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first');full=Tokenizer.from_file(str(a.model/'tokenizer.json'));full.no_padding();full.no_truncation()
    lookup={};controls=0
    for key,r in zip(keys,rows,strict=True):
        check(r,key,jobs[key],full,tok);lookup[key]=r
        if not controls and r['mode']=='top3' and r['indices']:
            for typ in ('id','idx','hash','tokens','logits','stance'):
                bad=copy.deepcopy(r)
                if typ=='id':bad['doc_id']=-1
                elif typ=='idx':bad['indices'][0]=-1
                elif typ=='hash':bad['input_sha256']='0'*64
                elif typ=='tokens':bad['effective_tokens']+=1
                elif typ=='logits':bad['logits'][0]=float('nan')
                else:bad['stance']='INVALID'
                try:check(bad,key,jobs[key],full,tok)
                except AssertionError:controls+=1
                else:raise AssertionError('corruption accepted')
    mets=collections.defaultdict(collections.Counter);conf=collections.defaultdict(collections.Counter);counts=collections.Counter(label(truth[k]) for k in known)
    for q,d in sorted(known):
        ev=truth[q,d];y=label(ev)
        for arm in ('empty','top3','full','oracle'):
            if arm=='oracle' and not ev:continue
            r=lookup[q,-1 if arm=='empty' else d,arm];pred=r['stance'];valid=complete(r,ev) and arm!='empty';correct=pred==y;accepted=r['gate'] is not None
            m=mets[arm];m.update(pairs=1,positive=int(bool(ev)),correct=int(correct),complete=int(valid),signed_correct=int(correct and y!='NEI'),strict=int(valid and correct),accepted=int(accepted),accepted_signed=int(accepted and correct and y!='NEI'),accepted_strict=int(accepted and correct and valid),tokens=r['effective_tokens'],raw_tokens=r['raw_tokens'],text_bytes=r['text_bytes'],truncated=int(r['truncated']))
            conf[arm][y+'->'+pred]+=1
    out={}; 
    for arm,m in mets.items():
        macro=sum(conf[arm][y+'->'+y]/sum(v for k,v in conf[arm].items() if k.startswith(y+'->')) for y in LABELS if any(k.startswith(y+'->') for k in conf[arm]))/sum(any(k.startswith(y+'->') for k in conf[arm]) for y in LABELS)
        out[arm]={**m,'accuracy':m['correct']/m['pairs'],'macro_recall':macro,'strict_precision':m['accepted_strict']/m['accepted'] if m['accepted'] else None,'signed_precision':m['accepted_signed']/m['accepted'] if m['accepted'] else None,'strict_coverage':m['accepted_strict']/m['positive'] if m['positive'] else None,'confusion':dict(conf[arm])}
    signed=set();gated=set();evidence_only=set();uncited=collections.Counter();retr=collections.Counter()
    for q,d in sorted(retrieved):
        r=lookup[q,d,'top3'];retr.update(pairs=1,gated=int(r['gate'] is not None))
        if (q,d) not in known:
            uncited.update(pairs=1,nonneutral=int(r['stance']!='NEI'),gated=int(r['gate'] is not None));continue
        ev=truth[q,d];y=label(ev);v=complete(r,ev)
        if v:evidence_only.add(q)
        if v and r['stance']==y:
            signed.add(q)
            if r['gate'] is not None:gated.add(q)
    b=out['top3'];f=out['full'];e=out['empty'];gates=dict(empty_gain=b['accuracy']-e['accuracy']>=.10,full_noninferior=b['accuracy']>=f['accuracy']-.05,tokens=b['tokens']<=.60*f['tokens'],precision=(b['strict_precision'] or 0)>=.8,coverage=b['strict_coverage']>=.2,audit=True)
    assert controls==6 and len(claims)==300 and len(oracle)==209
    result=dict(metrics=out,known_pairs=len(known),known_labels=dict(counts),oracle_pairs=len(oracle),retrieval={**retr,'positive_claims':sum(bool(q['evidence']) for q in claims),'evidence_complete_untruncated':len(evidence_only),'correct_stance_complete_claims':len(signed),'gated_complete_claims':len(gated),'uncited':dict(uncited)},checks=len(rows),corruptions_rejected=controls,repeat_exact=True,receipt_sha256=sha(raw),audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,gates=gates,gate_pass=all(gates.values()))
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(result)
if __name__=='__main__':main()
