"""Independent join and aggregate checks; alternative traversal of curated rows."""
import collections as C, copy, gzip, hashlib, json, re, sys, time, resource
from pathlib import Path
from tools.audit_x468_folio_shapes import independent
from tools.x468_folio_shapes import parse_formula, HOLD
from tools.x474_reference_integrity import PIN, ROOT, mallscore
def hashbytes(b):return hashlib.sha256(b).hexdigest()
def compact(s):return ''.join(s.split())
def read(p,lines):
 s=Path(p).read_bytes()
 return ([json.loads(x) for x in s.splitlines()] if lines else json.loads(s)),hashbytes(s)
def oldrows(x):
 return json.loads(gzip.decompress((ROOT/'runs'/f'{x}-heldout-001'/'receipts.json.gz').read_bytes()))
def flag(c):return c['is_original_correct']=='no'
def amb(c):return c.get('ambiguity',False)
def check(paths,target):
 raw,folio,c,fc=[read(p,i!=0)[0] for i,p in enumerate(paths)]
 for p,k in zip(paths,PIN):
  assert hashbytes(Path(p).read_bytes())==PIN[k]
 for name,cur in [('malls',c),('folio',fc)]:
  assert target['curated_full'][name]=={'total':len(cur),'incorrect':sum(map(flag,cur)),'ambiguous':sum(map(amb,cur)),'changed':sum(x['FOL_sentence_old']!=x['FOL_sentence_new'] for x in cur)}
 # Curated-first brute-force exact matching, not production indexed join.
 pairs={}
 for p in c:
  peers=[a for a in c if a['NL_sentence']==p['NL_sentence'] and compact(a['FOL_sentence_old'])==compact(p['FOL_sentence_old'])]
  ix=[i for i,a in enumerate(raw) if a['NL']==p['NL_sentence'] and compact(a['FOL'])==compact(p['FOL_sentence_old'])]
  if len(peers)==len(ix)==1:pairs[ix[0]]=p
 assert len(pairs)==target['malls_source_matches']
 for name in ('X469','X472'):
  rows=oldrows(name);ct=target['malls'][name]['counts'];scores=target['malls'][name]['by_arm']
  for r in rows:
   a=raw[r['index']]
   assert hashbytes(a['NL'].encode())==r['source_sha'] and independent(a['FOL'])==r['gold']
  matched=[(r,pairs[r['index']]) for r in rows if r['index'] in pairs]
  agree=[(r,p,independent(p['FOL_sentence_old']),independent(p['FOL_sentence_new'])) for r,p in matched if independent(p['FOL_sentence_old'])==r['gold'] and independent(p['FOL_sentence_new'])==(parse_formula(p['FOL_sentence_new']) or HOLD)]
  selected=[(r,o,n) for r,p,o,n in agree if not amb(p)]
  counts=dict(total=len(rows),matched=len(matched),uncovered=len(rows)-len(matched),original_incorrect=sum(flag(p) for r,p in matched),ambiguous=sum(amb(p) for r,p in matched),parser_disagreement=len(matched)-len(agree),shape_changed=sum(o!=n for r,p,o,n in agree),incorrect_same_shape=sum(flag(p) and o==n for r,p,o,n in agree),supported_to_hold=sum(o!=HOLD and n==HOLD for r,p,o,n in agree),hold_to_supported=sum(o==HOLD and n!=HOLD for r,p,o,n in agree),scored=len(selected))
  assert all(ct.get(k,0)==v for k,v in counts.items()),(name,ct,counts)
  for arm,variants in scores.items():
   for label,i in [('old',1),('new',2)]:
    gg=[r[i] for r in selected];cc=[r[0]['choices'][arm]['candidate'] for r in selected]
    z=dict(total=len(gg),supported=sum(g!=HOLD for g in gg),exact=sum(a==b for a,b in zip(cc,gg)),supported_exact=sum(a==b!=HOLD for a,b in zip(cc,gg)),unsupported_held=sum(a==b==HOLD for a,b in zip(cc,gg)),wrong=sum(a!=HOLD and a!=b for a,b in zip(cc,gg)))
    assert variants[label]==z
 # FOLIO independent NL/formula pair list; all old receipts checked by source.
 st={}
 for a in folio:
  k=a.get('story_id','premises-'+hashbytes(json.dumps(a['premises'],ensure_ascii=False).encode()));st[k]=(a['premises'],a['premises-FOL'])
 sp=[x for x in fc if x['id'].startswith('story_')];sm={}
 for p in sp:
  key=p['NL_sentence'],compact(p['FOL_sentence_old'])
  cs=[q for q in sp if (q['NL_sentence'],compact(q['FOL_sentence_old']))==key]
  cand=[k for k,(texts,forms) in st.items() if (' '.join(texts),compact('\n'.join(forms)))==key]
  if len(cs)==len(cand)==1:sm[cand[0]]=p
 rows=oldrows('X468')
 for r in rows:
  t,f=st[r['story']];i=r['index'];assert hashbytes(t[i].encode())==r['source_sha'] and independent(f[i])==r['gold']
 rr=[sm[r['story']] for r in rows if r['story'] in sm]
 fcounts=dict(total_stories=len(st),curated_stories=len(sp),matched_stories=len(sm),matched_original_incorrect_stories=sum(map(flag,sm.values())),matched_ambiguous_stories=sum(map(amb,sm.values())),total_receipts=len(rows),matched_receipts=len(rr),matched_receipts_incorrect_story=sum(map(flag,rr)),matched_receipts_ambiguous_story=sum(map(amb,rr)))
 assert all(target['folio'].get(k,0)==v for k,v in fcounts.items())
 rejected=0;rows=oldrows('X469')
 for k,v in [('source_sha','0'*64),('gold','garbled'),('index',-1)]:
  r=copy.deepcopy(rows);r[0][k]=v
  try:mallscore(r,raw,pairs)
  except ValueError:rejected+=1
 assert rejected==3
 return dict(verified_old_receipts=len(rows)+len(oldrows('X472'))+len(oldrows('X468')),corruptions_rejected=rejected,aggregates_agree=True)
if __name__=='__main__':
 st=time.process_time();x=check(sys.argv[1:5],json.loads(Path(sys.argv[5]).read_text()));x.update(cpu_s=time.process_time()-st,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);print(json.dumps(x,sort_keys=True))
