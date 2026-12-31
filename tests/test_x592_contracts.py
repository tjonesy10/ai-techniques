import copy
import unittest
from tools.x592_contracts import project,FIELDS

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.row=dict.fromkeys(FIELDS,'x')
        self.row.update(task_id='t',scene_id='s',observation_variant='clean',
                        task_type='causal_sketch',input_mode='symbolic')
        self.exam={'items':[self.row]}
        self.maps={'s':{'scene_id':'s','observation_variant':'clean','tasks':[copy.deepcopy(self.row)]}}
    def test_scope_and_equality(self):
        self.exam['items'].append({'scene_id':'not-selected','prompt':'not projected'})
        rows=project(self.exam,self.maps,{'s':'clean'})
        self.assertEqual(len(rows),1)
        self.assertTrue(rows[0]['graph_candidate'])
        self.assertNotIn('prompt',rows[0])
    def test_mismatch_hold(self):
        self.maps['s']['tasks'][0]['prompt']='different'
        r=project(self.exam,self.maps,{'s':'clean'})[0]
        self.assertEqual(r['mismatch'],['prompt'])
        self.assertFalse(r['graph_candidate'])
    def test_duplicate_hold(self):
        self.maps['s']['tasks'].append(copy.deepcopy(self.row))
        with self.assertRaises(ValueError):project(self.exam,self.maps,{'s':'clean'})
