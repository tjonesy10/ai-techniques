import hashlib,json,tempfile,unittest
from pathlib import Path
from runtime.dependency_repair import Catalog,Planner

class RepairTests(unittest.TestCase):
    def test_declared_edges_and_infeasible_goal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);rows=[]
            for n,v,req in [('x','1',['y<2']),('x','2',['y>=2']),('y','1',[]),('y','2',[])]:
                stem=n+'-'+v
                raw=json.dumps({'info':{'name':n,'version':v,'requires_dist':req,'requires_python':'>=3.10'}}).encode()
                meta=stem.encode()
                (root/(stem+'.json')).write_bytes(raw)
                (root/(stem+'.metadata')).write_bytes(meta)
                rows.append(dict(name=n,version=v,api_sha256=hashlib.sha256(raw).hexdigest(),metadata_sha256=hashlib.sha256(meta).hexdigest()))
            catalog=Catalog(root,rows);p=Planner(catalog,'3.12.0');before={'x':'1','y':'1'}
            outcome=p.solve(before,{'x':'2'})
            self.assertEqual(outcome['plan'],{'x':'2','y':'2'})
            self.assertTrue(p.verify(outcome,before,{'x':'2'}))
            self.assertFalse(p.verify(outcome,before,{'x':'1'}))
            self.assertEqual(p.solve(before,{'x':'2','y':'1'})['status'],'catalog-unsatisfiable')
            self.assertEqual(Planner(catalog,'3.9.0').solve(before,{'x':'2'})['status'],'catalog-unsatisfiable')
            (root/'x-1.metadata').unlink()
            with self.assertRaises(OSError): Catalog(root,rows)
