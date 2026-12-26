"""Independent arithmetic re-ranking and annotation-based tuple accounting."""
import collections,json,math,pathlib
P=pathlib.Path('runs/X239-dev-001')
def main():
    rows=json.loads((P/'logits.json').read_text()); group=collections.defaultdict(dict)
    for r in rows:
        z=r['logits'];p1=1/(math.exp(z[0]-z[1])+1+math.exp(z[2]-z[1]));assert abs(p1-r['p_entail'])<1e-12
        k=(r['run'],r['ordinal'],r['unit'],r['role']);a=r['amount'];group[k][a]=max(p1,group[k].get(a,0))
    computed={}
    for gated in (False,True):
        out=collections.defaultdict(set);choices={}
        for k,v in group.items():
            a=max(v,key=lambda n:(v[n],-n));prob=v[a];other=max((q for n,q in v.items() if n!=a),default=0)
            choices[k]=a if not gated or prob>=.9 and prob-other>=.1 else None
        for run,i,u,role in choices:
            x=choices.get((run,i,u,'july'));y=choices.get((run,i,u,'august'))
            if x is not None and y is not None:out[(run,i)].add((u,x,y))
        computed['nli_gated' if gated else 'nli_top']=out
    gold=json.loads(pathlib.Path('runs/X238-heldout-001/manual-annotation.json').read_text())['runs'];expected={(name,r['ordinal']):{tuple(x) for x in r['text_pairs']} for name,rs in gold.items() for r in rs};scores=collections.defaultdict(collections.Counter);checked=0
    for r in json.loads((P/'predictions.json').read_text()):
        key=(r['run'],r['ordinal']);vals={tuple(x) for x in r['tuples']};k=r['policy']
        if k in computed:assert vals==computed[k][key];checked+=1
        want=expected[key];scores[k]['gold']+=len(want);scores[k]['tp']+=len(vals&want);scores[k]['extra']+=len(vals-want);scores[k]['missing']+=len(want-vals)
    reported=json.loads((P/'audit.json').read_text())['stats']
    for k,v in scores.items():assert all(v[x]==reported[k][x] for x in ('gold','tp','extra','missing'))
    print(len(rows),'logits independently recomputed;',checked,'model decisions and',sum(len(expected) for _ in scores),'policy-event outcomes verified')
if __name__=='__main__':main()
