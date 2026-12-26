import unittest
from tools.x316_bfcl_abstention_score import expected,summarize

class TransferAbstentionTests(unittest.TestCase):
    def test_reference_split_and_structural_exclusion(self):
        fs=[{'name':'lookup','parameters':{'properties':{'code':{'type':'string'}}}}]
        refs={'a':[{'lookup':{'code':['ABC','abc']}}],'b':[{'lookup':{'missing':['ABC']}}]}
        self.assertEqual(expected('relevant','a',fs,refs),('call',{'code':['ABC','abc']}))
        self.assertEqual(expected('relevant','b',fs,refs),('unscorable',None))
        self.assertEqual(expected('irrelevant','a',fs,refs),('no_call',None))

    def test_four_policies_preserve_explicit_hold_and_charge_all_cases(self):
        rows=[]
        for arm in ('direct','evidence'):
            for kind,valid,supported,correct,hold in [('call',True,True,True,False),('call',True,False,False,False),('no_call',True,False,False,False),('unscorable',False,False,False,True)]:
                rows.append(dict(arm=arm,valid=valid,literal_supported=supported,correct_call=correct,explicit_hold=hold,reference_kind=kind,cpu_s=2.0,gate_cpu_s=.125))
        policies,gates=summarize(rows)
        self.assertEqual(policies['direct']['counts']['wrong_call'],1)
        self.assertEqual(policies['direct_literal']['counts']['wrong_call'],0)
        self.assertEqual(policies['evidence_literal']['counts']['no_call_proposed'],0)
        self.assertEqual(policies['direct_literal']['counts']['explicit_hold'],1)
        self.assertEqual(policies['direct_literal']['cpu_per_correct'],8.5)
        self.assertFalse(gates['evidence_literal']['sufficient_call'])
