import copy,hashlib,json,unittest
from tools.x589_identity import fields,norm,proj,groups
from tools.audit_x589 import audit

class IdentityTests(unittest.TestCase):
    def test_parser_and_identity(self):
        b=b'@article{x,\n title={The {Example} Study},\n author={Smith, John and Doe, Jane},\n year={2020},\n doi={10.1/demo}\n}'
        p={'bib_digest':hashlib.sha256(b).hexdigest(),'doi':'10.1/demo'}
        w={'message':{'DOI':'10.1/demo','title':['The Example Study'],'author':[{'family':'Smith'}],'issued':{'date-parts':[[2021]]}}}
        self.assertEqual(fields(b.decode())['title'],'The {Example} Study')
        self.assertEqual(norm('Á  bé C!'),'a be c')
        self.assertEqual(proj('s',p,b,json.dumps(w).encode())['disposition'],'verified')
        w['message']['title']=['Other']
        self.assertEqual(proj('s',p,b,json.dumps(w).encode())['disposition'],'identity_mismatch')
        self.assertEqual(proj('s',p,b,None)['disposition'],'unavailable')
    def test_group_quarantine_and_audit_mutations(self):
        old={'rows':[],'components':[]};prev={'receipts':[]};r=[]
        def h(x):return hashlib.sha256(str(x).encode()).hexdigest()
        for i in range(85):
            s=h(i);d='10.1/'+str(i); t=h('title'+str(i));a=h('family'+str(i))
            old['rows'].append({'index':i,'study':s,'group':'research_papers'})
            old['components'].append({'ids':[i],'cohort':'unassigned'})
            prev['receipts'].append({'study':s,'doi':d,'bib_digest':h('bib'+str(i))})
            r.append(dict(study=s,declared_doi=d,canonical_doi=d,title=t,registry_title=t,family=a,registry_family=a,year=2020,registry_years=[2020],bib_digest=h('bib'+str(i)),registry_digest=h('registry'+str(i)),license_count=0,disposition='verified'))
        r[1]['registry_title']=r[0]['title'];r[1]['disposition']='identity_mismatch'
        new={'receipts':r,'components':groups(old,r)}
        self.assertEqual(next(c for c in new['components'] if 0 in c['ids']),{'ids':[0,1],'cohort':'quarantine'})
        audit(old,prev,new)
        m=copy.deepcopy(new);m['receipts'][1]['disposition']='verified'
        with self.assertRaises(AssertionError):audit(old,prev,m)
        m=copy.deepcopy(new);next(c for c in m['components'] if 0 in c['ids'])['cohort']='qualification'
        with self.assertRaises(AssertionError):audit(old,prev,m)
        m=copy.deepcopy(new);c=next(c for c in m['components'] if 0 in c['ids']);c['ids'].remove(1);m['components'].append({'ids':[1],'cohort':'quarantine'})
        with self.assertRaises(AssertionError):audit(old,prev,m)
