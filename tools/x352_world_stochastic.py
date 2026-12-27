"""Compare archived stochastic outcome distributions without executing source code."""
import argparse,collections,itertools,json,math,re,statistics,time
from pathlib import Path
from tools.x351_world_payoff import blob,eq,load_model,mechanical,sign
ROOT=Path(__file__).resolve().parents[1]
LIMIT=100_000
TOL=.002
WIN=(1.,0.,0.,0.);LOSE=(0.,1.,0.,0.);DRAW=(0.,0.,1.,0.);EVEN=(.5,.5,0.,0.)
REF={'2':(((15/36,15/36,6/36,0.),),),
     '3':((DRAW,EVEN),(EVEN,DRAW)),
     '4':tuple(tuple(LOSE if i==j else WIN for j in range(3)) for i in range(3))}
ALIASES={'2':{'roll':0,'rolldie':0,'rolldice':0},
         '3':{'heads':0,'head':0,'tails':1,'tail':1},
         '4':{'left':0,'shootleft':0,'diveleft':0,'center':1,'centre':1,
              'shootcenter':1,'shootcentre':1,'staycenter':1,'staycentre':1,
              'right':2,'shootright':2,'diveright':2}}
CLASS={(1,-1):0,(-1,1):1,(0,0):2}
class Unsupported(Exception):pass
def norm(t):return re.sub('[^a-z]','',t.lower())
def audit_reference():
 # Independent enumeration (not the closed-form formula used in REF).
 for g in REF:
  n=len(REF[g])
  for i in range(n):
   for j in range(n):
    if g=='2':trials=[(a-b) for a in range(1,7) for b in range(1,7)]
    elif g=='3':trials=[int(i==face)-int(j==face) for face in range(2)]
    else:trials=[int(i!=j)*2-1]
    expected=tuple(sum(sign(x)==k for x in trials)/len(trials) for k in (1,-1,0))+(0.,)
    assert all(eq(a,b) for a,b in zip(expected,REF[g][i][j]))
def dist_matrix(data,g,audit=False):
 players,s,tr,initial=data;n=len(REF[g])
 if len(players)!=2 or len(initial)!=1 or not eq(initial[0]['probability'],1):return 'initial_or_players',None,None,None
 sid=initial[0]['state'];a=s[sid]['actions'];labels=[sorted(a.get(p,[])) for p in players]
 if [len(x) for x in labels]!=[n,n] or len(tr[sid])!=n*n:return 'action_support',None,None,None
 nodes=0
 def trace(oo,visited,depth,acc,weight,totals):
  nonlocal nodes
  for o in oo:
   if o['probability']==0:continue
   nodes+=1
   if nodes>LIMIT:raise Unsupported('node_limit')
   dest=o['next_state'];reward=tuple(acc[i]+o['rewards'][p] for i,p in enumerate(players));p=weight*o['probability']
   if not all(math.isfinite(x) for x in reward):raise Unsupported('malformed')
   if s[dest]['terminal']:
    c=CLASS.get(tuple(sign(x) for x in reward),3)
    totals[c].append(p);totals[4].append(p if eq(sum(reward),0) else 0.)
   else:
    if dest in visited:raise Unsupported('cycle')
    if depth>=16:raise Unsupported('horizon')
    if len(tr[dest])!=1 or math.prod(len(v) for v in s[dest]['actions'].values() if v)!=1:raise Unsupported('extra_decisions')
    trace(next(iter(tr[dest].values())),visited|{dest},depth+1,reward,p,totals)
 def alt_trace(oo):
  # Iterative independent leaf enumeration for mass and reward-class audit.
  stack=[(o,(sid,),0,0.,0.,1.) for o in oo if o['probability']]
  totals=[[],[],[],[],[]];expanded=0
  while stack:
   o,seen,depth,x,y,w=stack.pop();expanded+=1
   if expanded>LIMIT:raise Unsupported('node_limit')
   k=o['next_state'];x+=o['rewards'][players[0]];y+=o['rewards'][players[1]];w*=o['probability']
   if s[k]['terminal']:
    i=0 if x>1e-8 and y< -1e-8 else 1 if x< -1e-8 and y>1e-8 else 2 if abs(x)<=1e-8 and abs(y)<=1e-8 else 3
    totals[i].append(w);totals[4].append(w if abs(x+y)<=1e-8 else 0.)
   else:
    if k in seen:raise Unsupported('cycle')
    if depth>=16:raise Unsupported('horizon')
    if len(tr[k])!=1 or math.prod(len(v) for v in s[k]['actions'].values() if v)!=1:raise Unsupported('extra_decisions')
    stack.extend((z,seen+(k,),depth+1,x,y,w) for z in next(iter(tr[k].values())) if z['probability'])
  return tuple(math.fsum(c) for c in totals),expanded
 result=[];zs=True
 try:
  for row in labels[0]:
   cells=[]
   for col in labels[1]:
    key=tuple(sorted(zip(players,(row,col))));oo=tr[sid].get(key)
    if oo is None:raise Unsupported('action_support')
    totals=[[],[],[],[],[]];before=nodes
    trace(oo,{sid},0,(0.,0.),1.,totals)
    sums=tuple(math.fsum(c) for c in totals)
    if not eq(sum(sums[:4]),1.):raise Unsupported('malformed_mass')
    if audit:
     alt,expanded=alt_trace(oo);assert all(eq(x,y) for x,y in zip(alt,sums)) and expanded==nodes-before and eq(sum(alt[:4]),1)
    cells.append(sums[:4]);zs &= eq(sums[4],1.)
   result.append(tuple(cells))
 except Unsupported as e:return str(e),None,labels,None
 return None,tuple(result),labels,zs
def flip_matrix(m):return tuple(tuple((m[j][i][1],m[j][i][0],*m[j][i][2:]) for j in range(len(m))) for i in range(len(m)))
def errors(m,g):
 n=len(m);r=REF[g];pairs=[(m[i][j],r[i][j]) for i in range(n) for j in range(n)]
 return (max(abs(a-b) for x,y in pairs for a,b in zip(x,y)),
         max(abs((x[0]-x[1])-(y[0]-y[1])) for x,y in pairs),
         max(sum(abs(a-b) for a,b in zip(x,y))/2 for x,y in pairs))
def compare(m,labels,players,g):
 n=len(m);alignments=[]
 for flip in (False,True):
  mm=flip_matrix(m) if flip else m
  for rows in itertools.permutations(range(n)):
   for cols in itertools.permutations(range(n)):
    alignments.append(errors(tuple(tuple(mm[i][j] for j in cols) for i in rows),g))
 free_coord,free_mean,free_tv=(min(a[k] for a in alignments) for k in range(3))
 exact=None
 if g!='4' or (set(map(norm,players)) & {'kicker'} and set(map(norm,players)) & {'goalkeeper','keeper','goalie'}):
  if g=='4' and norm(players[0])!='kicker':m=flip_matrix(m);labels=labels[::-1]
  indices=[]
  for al in labels:
   q=[ALIASES[g].get(norm(x)) for x in al]
   if set(q)!=set(range(n)):break
   indices.append([q.index(i) for i in range(n)])
  if len(indices)==2:exact=errors(tuple(tuple(m[i][j] for j in indices[1]) for i in indices[0]),g)
 return dict(free_distribution=free_coord<=TOL,free_mean=free_mean<=TOL,
  free_max_coord_error=free_coord,free_max_mean_error=free_mean,free_min_max_tv=free_tv,
  exact_distribution=None if exact is None else exact[0]<=TOL,exact_mean=None if exact is None else exact[1]<=TOL,
  exact_max_coord_error=None if exact is None else exact[0],exact_max_mean_error=None if exact is None else exact[1],
  exact_max_tv=None if exact is None else exact[2])
def evaluate(entry,d,audit=False):
 p=entry['path'];match=re.search(r'run_([123])/04_world_models/(.+)_G([234])_s01_r(\d+)/world_model.json$',p);assert match
 run,model,g,repair=match.groups();err,data=mechanical(d);reason=err;matrix=None;labels=None;zs=None
 if data is not None:reason,matrix,labels,zs=dist_matrix(data,g,audit)
 r=dict(path=p,blob_sha=entry['sha'],run=int(run),model=model,game=g,repair=int(repair),mechanical=err is None,direct=reason is None,reason=reason)
 if matrix is not None:r.update(matrix=matrix,labels=labels,players=data[0],zero_sum=zs,**compare(matrix,labels,data[0],g))
 return r
def stat(rows):
 direct=[r for r in rows if r['direct']];exact=[r for r in direct if r['exact_distribution'] is not None]
 return dict(n=len(rows),mechanical=sum(r['mechanical'] for r in rows),direct=len(direct),
  free_distribution=sum(r['free_distribution'] for r in direct),free_mean=sum(r['free_mean'] for r in direct),
  free_mean_only=sum(r['free_mean'] and not r['free_distribution'] for r in direct),
  exact_coverage=len(exact),exact_distribution=sum(r['exact_distribution'] for r in exact),exact_mean=sum(r['exact_mean'] for r in exact),
  exact_mean_only=sum(r['exact_mean'] and not r['exact_distribution'] for r in exact),
  zero_sum=sum(r['zero_sum'] for r in direct),
  mechanical_gap=sum(r['mechanical'] and (not r['direct'] or not r['free_distribution']) for r in rows),
  max_free_min_max_tv=max((r['free_min_max_tv'] for r in direct),default=None),
  max_exact_tv=max((r['exact_max_tv'] for r in exact),default=None),reason=dict(collections.Counter(r['reason'] or 'direct' for r in rows)))
def analyze(rows):
 s=stat(rows)
 return dict(total=s,game={g:stat([r for r in rows if r['game']==g]) for g in REF},
 model={m:stat([r for r in rows if r['model']==m]) for m in sorted({r['model'] for r in rows})},
 gates=dict(all_classified=s['n']==45,direct_coverage=s['direct']>=15,mean_hides_error=s['free_mean_only']>=1,mechanical_gap=s['mechanical_gap']>=1))
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--audit',action='store_true');a=p.parse_args()
 m=json.loads((ROOT/'runs/X352-heldout-001/manifest.json').read_text());audit_reference()
 for x in m['game_docs']:
  b=(a.source/x['path']).read_bytes();assert len(b)==x['size'] and blob(b)==x['sha']
 rows=[];times=[]
 for entry in m['artifacts']:
  d=load_model(a.source,entry);t=time.process_time();rows.append(evaluate(entry,d,a.audit));times.append(time.process_time()-t)
 assert len(rows)==45 and len({(r['run'],r['model'],r['game']) for r in rows})==45
 rows=json.loads(json.dumps(rows));report=analyze(rows);a.output.mkdir(parents=True,exist_ok=True)
 if a.audit:
  assert rows==[json.loads(l) for l in (a.output/'rows.jsonl').read_text().splitlines()]
  r=json.loads((a.output/'report.json').read_text());assert all(r[k]==v for k,v in report.items())
  (a.output/'audit.json').write_text(json.dumps(dict(verified_artifacts=len(rows),verified_game_docs=3,independent_reference_and_mass_check=True),indent=2)+'\n')
 else:
  report.update(total_cpu_s=sum(times),median_cpu_s=statistics.median(times))
  (a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n');(a.output/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
