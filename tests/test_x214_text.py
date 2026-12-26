import unittest
from tools.x214_run import parse
class TextParserTest(unittest.TestCase):
    def test_opening_and_conflict(self):
        row={'class':'email','subject':'[OBL-1] Test Co - Payment cleanup opened','body':'The payment cleanup workstream opened with bank and tax checks pending. Materials are due from the supplier within 10 business days.','files':[]}
        self.assertEqual(parse(row,{})['family'],'payment_cleanup')
        self.assertIsNone(parse({**row,'subject':row['subject']+' [OBL-2]'},{}))
    def test_user_received(self):
        row={'class':'user','subject':None,'body':'Revision 2 of the bank check came in from Test Co for the payment cleanup (OBL-1, review round 2).','files':['OBL-1_bank_check_v2.pdf']}
        self.assertEqual(parse(row,{'OBL-1':'payment_cleanup'})['revision'],2)
        self.assertIsNone(parse(row,{'OBL-1':'risk_audit'}))
