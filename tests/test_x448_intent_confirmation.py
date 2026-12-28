import sqlite3, unittest
from tools.x448_intent_confirmation import OPS, init, gate, signed, candidate, threshold

class IntentConfirmationTests(unittest.TestCase):
    def test_scoped_idempotent_receipts(self):
        with sqlite3.connect(':memory:') as c:
            init(c)
            ops=('select','add')
            reply=signed('task',1,ops,'add')
            r=gate(c,'task',1,ops,reply)
            self.assertIsNotNone(r)
            self.assertEqual(gate(c,'task',1,ops,reply),r)
            self.assertIsNone(gate(c,'task',2,ops,reply))
            self.assertIsNone(gate(c,'other',1,ops,reply))
            self.assertIsNone(gate(c,'task',1,ops,signed('task',1,ops,'select')))
            self.assertEqual(c.execute('select count(*) from release').fetchone()[0],1)
    def test_unsupported_and_outside_choice_hold(self):
        with sqlite3.connect(':memory:') as c:
            init(c)
            self.assertIsNone(gate(c,'t',1,('OTHER',),signed('t',1,('OTHER',),'OTHER')))
            self.assertIsNone(gate(c,'t',1,('select',),signed('t',1,('select',),'divide')))
            self.assertIsNone(gate(c,'t',1,('select',),signed('t',1,('select',),'none')))
    def test_candidate_threshold(self):
        p=dict(zip(OPS,[.6,.2,.1,.05,.03,.02]))
        self.assertEqual(candidate(p,.8)['top2'],('select','add'))
        self.assertEqual(candidate(p,.7)['calibrated'],('select',))
        self.assertAlmostEqual(threshold([p],[{'y':'add'}]),.8)
