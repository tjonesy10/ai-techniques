"""Separate raw-log and publisher-row recount; not an inference rerun."""
import json, sys
from pathlib import Path

def audit(d,root):
    data=json.loads((d/'score.json').read_text())
    manifest={x['id']:x for x in json.loads((d/'manifest.json').read_text())}
    contracts=json.loads((d/'contracts.json').read_text())
    source={v:json.loads((root/(v+'.json')).read_text()) for v in ('3.27.0','3.28.0','3.29.0')}
    def independent_value(v,q):
        result=[(r['name'],r['isDeprecatedLicenseId']) for r in source[v]['licenses'] if r['licenseId']==q]
        assert len(result)==1
        return result[0]
    assert all(len({independent_value(v,t['query']) for v in source})==1 for t in contracts)
    report=[]
    for depth in (1,2):
        values={}
        for line in (d/f'raw-{depth}.tsv').read_text().splitlines()[1:]:
            parts=line.split('\t'); key=parts[0]
            scores=tuple(map(float,parts[6:10]))
            m=manifest[key]; target=contracts[m['task']]['target']; q=contracts[m['task']]['query']
            best=max(range(4),key=lambda i:scores[i])
            v=m['options'][best]; correct=v==target
            assert parts[3]=='ABCD'[best] and key not in values
            if v!='HOLD' and target!='HOLD':
                assert independent_value(v,q)==independent_value(target,q)
            values[key]=(v,correct,v!='HOLD' and correct,v!='HOLD' and target!='HOLD' and not correct)
        assert set(values)==set(manifest)
        for row in [r for r in data['rows'] if r['depth']==depth]:
            assert values[row['id']]==(row['selected'],row['correct'],row['guarded_release'],row['equal_value_wrong_scope'])
        both=sum(all(values[f'{i}-{w}'][1] for w in (0,1)) for i in range(12))
        assert both==data['metrics'][str(depth)]['both_correct']
        report.append(dict(depth=depth,rows=len(values),both_correct=both,wrong_nonhold=sum(v[0]!='HOLD' and not v[1] for v in values.values()),equal_value_wrong_scope=sum(v[3] for v in values.values())))
    return dict(rows=48,source_values=36,raw_predictions=report)
if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
