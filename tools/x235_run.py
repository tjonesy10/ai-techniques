"""Data-only retrospective proxy discrimination; no model or source action."""
import collections, fractions, gzip, hashlib, json, math, pathlib, resource, sys, time
import tools.x232_run as strict
import tools.x233_run as recovery
F=fractions.Fraction
POLICIES=('strict','recovered','text','sends')

def sign(v):return (v>0)-(v<0)
def rank(a,b,policy):
    if policy=='sends':return sign(a['sends']-b['sends'])
    return sign(a[policy]*b['eligible']-b[policy]*a['eligible'])

def audit(a,b):
    gold=sign(a['score']-b['score'])
    if not gold:return 'score_tie',None
    if not a['eligible'] or not b['eligible']:return 'undefined',None
    result={}
    for p in POLICIES:
        direction=rank(a,b,p)
        # Separate exact fraction comparison of the paired predictors.
        if p=='sends': x,y=a[p],b[p]
        else:x,y=F(a[p],a['eligible']),F(b[p],b['eligible'])
        oracle=1 if x>y else -1 if x<y else 0
        assert direction==oracle
        result[p]=1 if direction==gold else 0 if direction==-gold else .5
    return 'comparable',result

def main():
    t=time.perf_counter();p=pathlib.Path('runs/X235-retrospective-001');m=json.loads((p/'source-manifest.json').read_text()); groups=collections.defaultdict(list);original=strict.parse
    for item in m['sources']:
        mf=pathlib.Path(item['manifest']);assert hashlib.sha256(mf.read_bytes()).hexdigest()==item['sha256']; manifest=json.loads(mf.read_text())
        for f in manifest['files']:
            path=pathlib.Path(item['local_dir'])/f['name'];raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==f['sha256']
            with gzip.open(path,'rb') as z:b=z.read(16*1024*1024+1)
            assert len(b)<=16*1024*1024;d=json.loads(b);assert d['task']==f['task']
            old,_,_,_,_=strict.analyze(d)
            def patched(e):
                strict.parse=original
                try:return recovery.recover(e)
                finally:strict.parse=patched
            strict.parse=patched
            try:new,_,_,_,_=strict.analyze(d)
            finally:strict.parse=original
            assert old['eligible']==new['eligible']
            grades=[e for e in d['events'] if e['k']=='grade']
            assert len(grades)==1,(d['run'],'grade cardinality',len(grades))
            g=grades[0];assert type(g['score']) in (int,float) and math.isfinite(g['score']) and type(g['pass']) is bool
            groups[f['task']].append({'cohort':item['cohort'],'run':d['run'],'eligible':old['eligible'],'strict':old['strict_exposed'],'recovered':new['strict_exposed'],'text':new['text_exposed'],'sends':sum(e['k']=='send' for e in d['events']),'score':g['score'],'pass':g['pass']})
    assert len(groups)==24 and all(len(v)==2 for v in groups.values())
    stats=collections.defaultdict(collections.Counter);pairs=[]
    for task,(a,b) in sorted(groups.items()):
        assert a['cohort']==b['cohort'] and a['run']!=b['run']
        status,ratings=audit(a,b)
        for cohort in ('all',a['cohort']):
            s=stats[cohort];s[status]+=1;s['pass_discordant']+=a['pass']!=b['pass']
            if ratings:
                for k,v in ratings.items():s[k]+=v
        pairs.append({'task':task,'a':a,'b':b,'status':status,'ratings':ratings})
    # independently constructed pair edge cases with known expected results.
    a={'eligible':2,'strict':1,'recovered':2,'text':2,'sends':3,'score':.8};b={'eligible':4,'strict':2,'recovered':3,'text':4,'sends':4,'score':.2}
    controls=[audit(a,b)==('comparable',{'strict':.5,'recovered':1,'text':.5,'sends':0}),audit(b,a)==audit(a,b),audit(a,dict(b,score=.8))==('score_tie',None),audit(a,dict(b,eligible=0))==('undefined',None),audit(dict(a,score=.1),b)[1]['recovered']==0,audit(a,dict(b,recovered=4))[1]['recovered']==.5]
    s=stats['all'];n=s['comparable']; gates={'minimum_pairs':n>=10,'recovered_accuracy':n>0 and 10*s['recovered']>7*n,'increment_over_strict':n>0 and 10*(s['recovered']-s['strict'])>=n,'controls':all(controls)}
    o={'gates':gates,'gate_pass':all(gates.values()),'stats':{k:dict(v) for k,v in stats.items()},'pairs':pairs,'controls_passed':sum(controls),'wall_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (p/'audit.json').write_text(json.dumps(o,indent=2)+'\n');print(json.dumps({'gates':gates,'stats':o['stats'],'wall_s':o['wall_s']},indent=2))
if __name__=='__main__':main()
