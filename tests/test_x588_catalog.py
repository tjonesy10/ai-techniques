import copy
import unittest
from tools.x588_catalog import project, build
from tools.audit_x588 import audit

def row(i):
    stem=f'solutions/research_papers/demo/study{i}/question_1/'
    return dict(index=i,dataset_group='research_papers',causal_question=f'formal {i}',vague_question=f'vague {i}',data_path=f'data/ds_{i}/data/data.csv',metadata_path=f'data/ds_{i}/metadata.txt',identification_spec=stem+'identification.json',estimation_code=stem+'estimation.py')

def files(r):
    return {r[k] for k in ('data_path','metadata_path','identification_spec','estimation_code')}

class CatalogTests(unittest.TestCase):
    def test_malformed_and_mismatched(self):
        r=row(1)
        with self.assertRaises(ValueError): project({k:v for k,v in r.items() if k!='vague_question'},files(r))
        r['estimation_code']='solutions/research_papers/demo/other/question_1/estimation.py'
        with self.assertRaises(ValueError): project(r,files(r))
    def test_duplicate(self):
        r=row(1); p=project(r,files(r))
        with self.assertRaises(ValueError): build([p,p])
    def test_audit_controls(self):
        rs=[row(i) for i in range(23)]
        rs[22]['vague_question']=rs[21]['causal_question']
        proj=[project(r,files(r)) for r in rs]
        base=build(proj)
        audit(base,proj)
        m=copy.deepcopy(base);m['rows'][0]['effect']=0
        with self.assertRaises(AssertionError): audit(m,proj)
        m=copy.deepcopy(base)
        c=next(c for c in m['components'] if len(c['ids'])==2)
        i=c['ids'].pop();m['components'].append({'ids':[i],'cohort':'reserve'})
        with self.assertRaises(AssertionError): audit(m,proj)
