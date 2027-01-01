"""Fit-only source-replayed state sufficiency diagnostic."""
from collections import Counter, defaultdict
import hashlib
import json
import time
import resource
import x617_prefix_admission as source
from x618_fit_repair import mode

OUT=source.ROOT/'runs/X619-dev-001/receipt.json'
NAMES=('suffix3','suffix6','full_prefix','count_state')

def state_keys(prefix, counts):
    return (prefix[-3:], prefix[-6:], prefix,
            (prefix[-3:],tuple(sorted(counts.items()))))

class FitCollector(source.PrefixCensus):
    def __init__(self, selected):
        super().__init__(selected)
        self.rows={n:[] for n in ('base','proposal','calibration')}
        self.docs={n:set() for n in self.rows}
        self.state_matches=0
        self.nonfit_captures=0
    def end(self,name):
        if source.tag(name)=='trace':
            doc,cohort=self.membership()
            if cohort is not None:
                if cohort!='fit':self.nonfit_captures+=1;raise source.Rejected('nonfit_capture')
                bucket=int.from_bytes(doc[:8],'big')%100
                stage='base' if bucket<70 else 'proposal' if bucket<90 else 'calibration'
                self.docs[stage].add(doc)
                seq=tuple(self.sequence)
                counts=Counter()
                for i in range(1,len(seq)):
                    counts[seq[i-1]]+=1
                    p=seq[:i]
                    keys=state_keys(p,counts)
                    if stage=='calibration':
                        expected=(p[-3:],tuple(sorted(Counter(p).items())))
                        if keys[3]!=expected:raise source.Rejected('state_transition_mismatch')
                        self.state_matches+=1
                    self.rows[stage].append((p[-1:],p[-2:],keys,seq[i]))
            elif self.sequence:
                self.nonfit_captures+=1;raise source.Rejected('nonfit_sequence')
        super().end(name)

def fit(rows):
    global_counts=Counter();prior=[defaultdict(Counter) for _ in range(2)]
    tables=[defaultdict(Counter) for _ in NAMES]
    for k1,k2,keys,y in rows:
        global_counts[y]+=1
        prior[0][k1][y]+=1;prior[1][k2][y]+=1
        for j,k in enumerate(keys):tables[j][k][y]+=1
    return mode(global_counts),prior,tables

def options(table,key):
    c=table.get(key)
    return (mode(c),sum(c.values())) if c else (None,0)

def prediction(fitted,row,arm):
    g,prior,tables=fitted;k1,k2,keys,y=row
    choice=g
    for table,key in ((prior[0],k1),(prior[1],k2),(tables[0],keys[0])):
        p,n=options(table,key)
        if n>=5:choice=p
    p,n=options(tables[arm],keys[arm])
    return (p,True) if n>=5 else (choice,False)

def ceiling(rows,arm):
    groups=defaultdict(Counter)
    for _,_,k,y in rows:groups[k[arm]][y]+=1
    n=sum(sum(c.values()) for c in groups.values())
    modal=sum(max(c.values()) for c in groups.values())
    return {'classes':len(groups),'positions':n,'modal_ceiling_correct':modal,
            'minimum_conflicts':n-modal,
            'mixed_positions':sum(sum(c.values()) for c in groups.values() if len(c)>1),
            'singleton_positions':sum(1 for c in groups.values() if sum(c.values())==1)}

def diagnostic(c,prior):
    fit_counts={n:len(v) for n,v in c.rows.items()}
    docs={n:len(v) for n,v in c.docs.items()}
    assert fit_counts=={n:prior['rows'][n] for n in fit_counts}
    assert docs=={n:prior['documents'][n] for n in docs}
    assert sum(docs.values())==len(set().union(*c.docs.values()))
    assert c.nonfit_captures==0
    test=c.rows['calibration'];assert c.state_matches==len(test)
    f=fit(c.rows['base'])
    r={}
    for j,n in enumerate(NAMES):
        out=[prediction(f,row,j) for row in test]
        correct=sum(p==row[-1] for (p,s),row in zip(out,test))
        supported=sum(s for p,s in out)
        wrong_supported=sum(s and p!=row[-1] for (p,s),row in zip(out,test))
        wrong_fallback=sum(not s and p!=row[-1] for (p,s),row in zip(out,test))
        assert correct+wrong_supported+wrong_fallback==len(test)
        assert correct==len(test)-sum(p!=row[-1] for (p,s),row in zip(out,test))
        cls=ceiling(test,j);assert cls['positions']==len(test)
        assert cls['minimum_conflicts']==len(test)-cls['modal_ceiling_correct']
        r[n]={'correct':correct,'supported':supported,'fallback':len(test)-supported,'wrong_supported':wrong_supported,'wrong_fallback':wrong_fallback,
              'base_keys':len(f[2][j]),'base_keys_min5':sum(sum(v.values())>=5 for v in f[2][j].values()),'sample_ceiling':cls}
    assert r['suffix3']['correct']==prior['base_calibration']['suffix']
    return {'rows':fit_counts,'documents':docs,'recomputed_states':c.state_matches,'nonfit_captures':c.nonfit_captures,'arms':r,
            'max_prefix_length':max(len(row[2][2]) for row in test),
            'max_count_categories':max(len(row[2][3][1]) for row in test),
            'new_validation_candidates':[n for n in NAMES[1:] if r[n]['correct']-r['suffix3']['correct']>=.02*len(test) and r[n]['supported']>=.8*len(test)],
            'gates':[True]*5}

def main():
    prior=json.loads(source.OUT.read_text())
    prev=json.loads((source.ROOT/'runs/X618-dev-001/receipt.json').read_text())
    result=OUT.with_name('source_replay.json')
    global collector
    collector=None
    def capture(selected):
        global collector
        collector=FitCollector(selected);return collector
    source.SELECTED=('fit',)
    source.PrefixCensus=capture
    source.OUT=result
    start=time.monotonic()
    source.run()
    replay=json.loads(result.read_text())
    r={'started_at':replay['started_at'],'source_replay':replay,'gates':[False]*6}
    if replay['verdict']=='ADMIT_PREFIX_COUNTS' and replay['counts']=={'fit':prior['counts']['fit']}:
        r['gates'][0]=True
        payload=diagnostic(collector,prev)
        r['gates'][1:]=payload.pop('gates')
        r.update(payload)
        r['gates'][5] &= payload['rows']['calibration']>=1000
    u=resource.getrusage(resource.RUSAGE_SELF)
    r.update(cpu_s=u.ru_utime+u.ru_stime,wall_s=time.monotonic()-start,peak_rss_kib=u.ru_maxrss,completed_at=source.now())
    r['verdict']='COMPLETE_DIAGNOSTIC' if all(r['gates']) and r['cpu_s']<=300 else 'HOLD'
    OUT.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':
    source.resource.setrlimit(source.resource.RLIMIT_CPU,(300,305))
    main()
