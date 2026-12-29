"""Retrospective exact-source joins with independently curated references."""
import collections as C
import gzip, hashlib, json, re, sys, time, resource
from pathlib import Path
from tools.x468_folio_shapes import parse_formula,HOLD
from tools.audit_x468_folio_shapes import independent
ROOT=Path(__file__).resolve().parents[1]
PIN={
'malls-original':'709de7d04f3af8d9404e4622d901a9b9d6ae66755fa2e3bf46c438751b9c6c8c',
'folio-original':'6922c988ef10987bd6545568ee8e63e897af80994591fa20539767da58f8e3d1',
'malls-curated':'52888fbedbb005b393f880a17e73f2f664cbe0b6b20ef12c09f9e7a7ba54df95',
'folio-curated':'9265b6d30f78e73d24b3676ce78de5e89939e89219de95956e863c8cd0262c30'}
def sha(x):return hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()
def norm(s):return re.sub(r'\s+','',s)
def read(p,k,lines=False):
 b=Path(p).read_bytes()
 if sha(b)!=PIN[k]:raise ValueError('source digest '+k)
 return [json.loads(l) for l in b.splitlines()] if lines else json.loads(b)
def read_receipts(x):
 return json.loads(gzip.decompress((ROOT/'runs'/f'{x}-heldout-001'/'receipts.json.gz').read_bytes()))
def shape(f):
 return parse_formula(f) or HOLD
def unique_index(rows,key):
 d=C.defaultdict(list)
 for i,r in enumerate(rows):d[key(r)].append(i)
 return d
def curkey(r):return r['NL_sentence'],norm(r['FOL_sentence_old'])
def rawkey(r):return r['NL'],norm(r['FOL'])
def ambiguity(r):
 # Missing field means not annotated ambiguous; reject undocumented values.
 v=r.get('ambiguity',False)
 if not isinstance(v,bool):raise ValueError('unknown ambiguity representation')
 return v
def original_bad(r):
 v=r.get('is_original_correct')
 if v not in ('yes','no'):raise ValueError('unknown correctness annotation')
 return v=='no'
def flags(rows):
 return dict(total=len(rows),incorrect=sum(original_bad(r) for r in rows),ambiguous=sum(ambiguity(r) for r in rows),changed=sum(r['FOL_sentence_old']!=r['FOL_sentence_new'] for r in rows))
def paired(cur,raw,key1,key2):
 a,b=unique_index(cur,key1),unique_index(raw,key2)
 return {b[k][0]:cur[v[0]] for k,v in a.items() if len(v)==1 and len(b.get(k,[]))==1}
def validated(row,raw):
 i=row['index']
 if type(i)!=int or not 0<=i<len(raw):raise ValueError('index')
 v=raw[i]
 if row['source_sha']!=sha(v['NL']):raise ValueError('NL hash')
 if row['gold']!=shape(v['FOL']) or row['gold']!=independent(v['FOL']):raise ValueError('prior reference')
 return v
def metric(c,g):
 return dict(total=1,supported=int(g!=HOLD),supported_exact=int(g!=HOLD and g==c),unsupported_held=int(g==HOLD and c==HOLD),wrong=int(c!=HOLD and c!=g),exact=int(c==g))
def mallscore(rows,raw,matches,overrides=None):
 counts=C.Counter();scores=C.defaultdict(lambda:C.defaultdict(C.Counter));seen=set()
 for r in rows:
  v=validated(r,raw);i=r['index']
  if i in seen:raise ValueError('duplicate')
  seen.add(i);counts['total']+=1
  if i not in matches:counts['uncovered']+=1;continue
  p=matches[i];counts['matched']+=1
  counts['original_incorrect']+=original_bad(p)
  counts['ambiguous']+=ambiguity(p)
  old,new=shape(p['FOL_sentence_old']),shape(p['FOL_sentence_new'])
  if old!=r['gold'] or old!=independent(p['FOL_sentence_old']) or new!=independent(p['FOL_sentence_new']):
   counts['parser_disagreement']+=1;continue
  counts['shape_changed']+=old!=new
  counts['incorrect_same_shape']+=original_bad(p) and old==new
  counts['supported_to_hold']+=old!=HOLD and new==HOLD
  counts['hold_to_supported']+=old==HOLD and new!=HOLD
  if ambiguity(p):continue
  counts['scored']+=1
  for n,c in r['choices'].items():
   c=c['candidate']
   scores[n]['old'].update(metric(c,old));scores[n]['new'].update(metric(c,new))
 return dict(counts=counts,by_arm=scores)
def folioscore(cur,raw,rows):
 stories={}
 for r in raw:
  k=r.get('story_id','premises-'+sha(json.dumps(r['premises'],ensure_ascii=False)))
  val=(r['premises'],r['premises-FOL'])
  if k in stories and stories[k]!=val:raise ValueError('story conflict')
  stories[k]=val
 allstories=[dict(key=k,NL=' '.join(v[0]),FOL='\n'.join(v[1])) for k,v in sorted(stories.items())]
 cs=[v for v in cur if v['id'].startswith('story_')]
 p=paired(cs,allstories,curkey,rawkey)
 bykey={allstories[i]['key']:r for i,r in p.items()}
 counts=C.Counter(total_stories=len(stories),curated_stories=len(cs),matched_stories=len(p),matched_original_incorrect_stories=sum(original_bad(r) for r in p.values()),matched_ambiguous_stories=sum(ambiguity(r) for r in p.values()))
 seen=set()
 for r in rows:
  k,i=r['story'],r['index'];t,fs=stories[k]
  if type(i)!=int or not 0<=i<min(len(t),len(fs)) or (k,i) in seen:raise ValueError('folio index')
  seen.add((k,i))
  if r['source_sha']!=sha(t[i]) or r['gold']!=shape(fs[i]) or r['gold']!=independent(fs[i]):raise ValueError('folio old reference')
  counts['total_receipts']+=1
  if k in bykey:
   counts['matched_receipts']+=1;counts['matched_receipts_incorrect_story']+=original_bad(bykey[k]);counts['matched_receipts_ambiguous_story']+=ambiguity(bykey[k])
 return counts
def main(paths):
 raw=read(paths[0],'malls-original');folio=read(paths[1],'folio-original',True);cur=read(paths[2],'malls-curated',True);fc=read(paths[3],'folio-curated',True)
 assert len(cur)==100 and len(fc)==275 and len(set(r['id'] for r in cur))==100 and len(set(r['id'] for r in fc))==275
 matches=paired(cur,raw,curkey,rawkey)
 r469=read_receipts('X469');r472=read_receipts('X472')
 assert set(r['index'] for r in r469).isdisjoint(r['index'] for r in r472)
 return dict(source_hashes=PIN,curated_full={'malls':flags(cur),'folio':flags(fc)},malls_source_matches=len(matches),malls={'X469':mallscore(r469,raw,matches),'X472':mallscore(r472,raw,matches)},folio=folioscore(fc,folio,read_receipts('X468')))
if __name__=='__main__':
 st=time.process_time();r=main(sys.argv[1:5]);out=Path(sys.argv[5]);out.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 print(json.dumps(dict(cpu_s=time.process_time()-st,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,sha256=sha(out.read_bytes()))))
