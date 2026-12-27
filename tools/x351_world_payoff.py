"""Archive-only simultaneous-game decision fidelity; never executes source code."""
import argparse,collections,hashlib,itertools,json,math,re,statistics,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REF={
 '1':(((0,0),(-1,1),(1,-1)),((1,-1),(0,0),(-1,1)),((-1,1),(1,-1),(0,0))),
 '5':(((1,-1),(-1,1)),((-1,1),(1,-1))),
 '7':(((-1,-1),(-5,0)),((0,-5),(-3,-3))),
 '8':(((4,4),(0,1)),((1,0),(1,1)))}
ALIASES={'1':{'rock':0,'paper':1,'scissors':2},'5':{'heads':0,'head':0,'tails':1,'tail':1},'7':{'silent':0,'staysilent':0,'cooperate':0,'testify':1,'defect':1},'8':{'stag':0,'huntstag':0,'hare':1,'hunthare':1}}
TERMINALS={'1':3,'5':2,'7':4,'8':4}
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def number(x):return type(x) in (float,int) and math.isfinite(x)
def prob(v):return number(v) and 0<=v<=1
def eq(a,b):return math.isclose(a,b,rel_tol=0,abs_tol=1e-8)
def load_model(source,entry):
 b=(source/entry['path']).read_bytes();assert len(b)==entry['size'] and blob(b)==entry['sha'],entry['path']
 return json.loads(b)
def mechanical(d):
 if d.get('truncated') or d.get('errors'):return 'truncated_or_errors',None
 try:
  players=d['players'];assert isinstance(players,list) and len(set(players))==len(players) and all(isinstance(x,str) for x in players)
  ss=d['states'];s={x['id']:x for x in ss};assert len(s)==len(ss) and all(type(x['terminal']) is bool and isinstance(x['actions'],dict) for x in ss)
  for x in ss:
   assert all(k in players and isinstance(v,list) and all(isinstance(a,str) for a in v) and len(set(v))==len(v) for k,v in x['actions'].items())
  initial=d['initial_distribution'];assert initial and len({x['state'] for x in initial})==len(initial) and all(x['state'] in s and prob(x['probability']) for x in initial) and eq(sum(x['probability'] for x in initial),1)
  tr=collections.defaultdict(dict)
  for t in d['transitions']:
   sid=t['state'];assert sid in s and not s[sid]['terminal']
   j=t['joint_action'];assert isinstance(j,dict) and all(k in s[sid]['actions'] and isinstance(v,str) and v in s[sid]['actions'][k] for k,v in j.items())
   assert set(j)=={k for k,v in s[sid]['actions'].items() if v}
   key=tuple(sorted(j.items()));assert key not in tr[sid]
   outcomes=t['outcomes'];assert outcomes and all(o['next_state'] in s and prob(o['probability']) and set(o['rewards'])==set(players) and all(number(v) for v in o['rewards'].values()) for o in outcomes)
   assert eq(sum(o['probability'] for o in outcomes),1)
   tr[sid][key]=outcomes
  assert all(bool(tr[k])!=x['terminal'] for k,x in s.items())
  return None,(players,s,tr,initial)
 except (AssertionError,TypeError,ValueError,KeyError,IndexError):return 'malformed',None
def matrix(data,g):
 players,s,tr,initial=data;n=len(REF[g])
 if len(players)!=2 or len(initial)!=1 or not eq(initial[0]['probability'],1):return 'initial_or_players',None,None
 sid=initial[0]['state'];a=s[sid]['actions'];labels=[sorted(a.get(p,[])) for p in players]
 if [len(x) for x in labels]!=[n,n] or len(tr[sid])!=n*n:return 'action_support',None,None
 result=[]
 for row in labels[0]:
  cells=[]
  for col in labels[1]:
   key=tuple(sorted(zip(players,(row,col))));oo=tr[sid].get(key)
   if oo is None:return 'action_support',None,None
   total=[0.,0.];seen={sid}
   for step in range(17):
    if len(oo)!=1 or not eq(oo[0]['probability'],1):return 'nondeterminism',None,None
    o=oo[0]
    for i,p in enumerate(players):total[i]+=o['rewards'][p]
    dest=o['next_state']
    if s[dest]['terminal']:break
    if dest in seen:return 'cycle',None,None
    seen.add(dest)
    if len(tr[dest])!=1:return 'extra_decisions',None,None
    only=next(iter(tr[dest].values()))
    # one stored edge cannot conceal unenumerated legal choices
    if math.prod(len(v) for v in s[dest]['actions'].values() if v)!=1:return 'extra_decisions',None,None
    oo=only
   else:return 'horizon',None,None
   cells.append(tuple(total))
  result.append(tuple(cells))
 return None,tuple(result),labels
def sign(x):return 0 if eq(x,0) else (1 if x>0 else -1)
def signature(m):
 n=len(m);cells=[(i,j) for i in range(n) for j in range(n)]
 ordinal=tuple(sign(m[i][j][p]-m[k][l][p]) for p in (0,1) for i,j in cells for k,l in cells)
 br=tuple((all(m[i][j][0]>=m[k][j][0]-1e-8 for k in range(n)),all(m[i][j][1]>=m[i][k][1]-1e-8 for k in range(n))) for i,j in cells)
 ne=tuple((i,j) for (i,j),b in zip(cells,br) if all(b))
 # independent regret calculation
 audit=tuple((i,j) for i,j in cells if max(m[k][j][0]-m[i][j][0] for k in range(n))<=1e-8 and max(m[i][k][1]-m[i][j][1] for k in range(n))<=1e-8)
 assert ne==audit
 return ordinal,br,ne
def compare(m,labels,g):
 ref=signature(REF[g]);n=len(m);best=[False]*3;all_same=False
 for flip in (False,True):
  mm=tuple(tuple(tuple(reversed(m[j][i])) for j in range(n)) for i in range(n)) if flip else m
  for rows in itertools.permutations(range(n)):
   for cols in itertools.permutations(range(n)):
    sg=signature(tuple(tuple(mm[i][j] for j in cols) for i in rows));same=[a==b for a,b in zip(sg,ref)]
    best=[a or b for a,b in zip(best,same)];all_same|=all(same)
 indices=[]
 for al in labels:
  q=[ALIASES[g].get(re.sub('[^a-z]','',x.lower())) for x in al]
  if set(q)!=set(range(n)):break
  indices.append([q.index(i) for i in range(n)])
 ex=None
 if len(indices)==2:ex=[a==b for a,b in zip(signature(tuple(tuple(m[i][j] for j in indices[1]) for i in indices[0])),ref)]
 return dict(free_ordinal=best[0],free_br=best[1],free_nash=best[2],free_all=all_same,exact_ordinal=None if ex is None else ex[0],exact_br=None if ex is None else ex[1],exact_nash=None if ex is None else ex[2],sum_type=(all(eq(sum(c),0) for row in m for c in row)==(g in ('1','5'))),matrix=m,labels=labels)
def evaluate(entry,d):
 p=entry['path'];match=re.search(r'run_([123])/04_world_models/(.+)_G([1578])_s01_r(\d+)/world_model.json$',p);assert match
 run,model,g,repair=match.groups();err,data=mechanical(d);reason=err;matrix_=None;labels=None
 if data is not None:reason,matrix_,labels=matrix(data,g)
 terminal_count=sum(x.get('terminal') is True for x in d.get('states',[]))
 result=dict(path=p,blob_sha=entry['sha'],run=int(run),model=model,game=g,repair=int(repair),mechanical=err is None,direct=reason is None,reason=reason,terminal_count=terminal_count,reference_terminal_count=TERMINALS[g],terminal_count_mismatch=terminal_count!=TERMINALS[g])
 if matrix_ is not None:result.update(compare(matrix_,labels,g))
 return result
def stat(rows):
 return dict(n=len(rows),mechanical=sum(r['mechanical'] for r in rows),direct=sum(r['direct'] for r in rows),free_ordinal=sum(r.get('free_ordinal',False) for r in rows),free_br=sum(r.get('free_br',False) for r in rows),free_nash=sum(r.get('free_nash',False) for r in rows),free_all=sum(r.get('free_all',False) for r in rows),exact_coverage=sum(r.get('exact_ordinal') is not None for r in rows),exact_ordinal=sum(r.get('exact_ordinal') is True for r in rows),exact_br=sum(r.get('exact_br') is True for r in rows),exact_nash=sum(r.get('exact_nash') is True for r in rows),sum_type=sum(r.get('sum_type',False) for r in rows),mechanical_unsupported_or_br_wrong=sum(r['mechanical'] and (not r['direct'] or not r.get('free_br')) for r in rows),split_equivalent=sum(r['terminal_count_mismatch'] and r.get('free_ordinal',False) for r in rows),reason=dict(collections.Counter(r['reason'] or 'direct' for r in rows)))
def analyze(rows):
 s=stat(rows);return dict(total=s,game={g:stat([r for r in rows if r['game']==g]) for g in REF},model={m:stat([r for r in rows if r['model']==m]) for m in sorted({r['model'] for r in rows})},exclude_schema_preview=stat([r for r in rows if (r['run'],r['game'],r['model'])!=(1,'1','claude_opus_5')]),gates=dict(all_classified=s['n']==60,direct_coverage=s['direct']>=20,mechanical_gap=s['mechanical_unsupported_or_br_wrong']>=1,granularity=s['split_equivalent']>=1))
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--audit',action='store_true');a=p.parse_args()
 m=json.loads((ROOT/'runs/X351-heldout-001/manifest.json').read_text())
 for x in m['game_docs']:
  b=(a.source/x['path']).read_bytes();assert len(b)==x['size'] and blob(b)==x['sha']
 rows=[];times=[]
 for entry in m['artifacts']:
  d=load_model(a.source,entry);t=time.process_time();rows.append(evaluate(entry,d));times.append(time.process_time()-t)
 assert len(rows)==60 and len({(r['run'],r['model'],r['game']) for r in rows})==60
 # serialize tuples consistently before comparing archived JSON
 rows=json.loads(json.dumps(rows));report=analyze(rows);a.output.mkdir(parents=True,exist_ok=True)
 if a.audit:
  assert rows==[json.loads(l) for l in (a.output/'rows.jsonl').read_text().splitlines()]
  r=json.loads((a.output/'report.json').read_text());assert all(r[k]==v for k,v in report.items())
  (a.output/'audit.json').write_text(json.dumps(dict(verified_artifacts=len(rows),verified_game_docs=4,independent_nash_check=True),indent=2)+'\n')
 else:
  report.update(total_cpu_s=sum(times),median_cpu_s=statistics.median(times))
  (a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n');(a.output/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
