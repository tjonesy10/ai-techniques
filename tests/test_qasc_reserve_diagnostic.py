import shutil
import tempfile
import unittest
from pathlib import Path
from tools import qasc_reserve_diagnostic as m


class DiagnosticTests(unittest.TestCase):
    def test_pair_class(self):
        self.assertEqual(m.pair_class(3,3,3),"agree_correct")
        self.assertEqual(m.pair_class(1,1,3),"agree_wrong")
        self.assertEqual(m.pair_class(1,3,3),"split_one_correct")
        self.assertEqual(m.pair_class(3,1,3),"split_one_correct")
        self.assertEqual(m.pair_class(1,2,3),"split_both_wrong")

    def test_transition_counts(self):
        rows=[dict(target=0,a=0,b=None),dict(target=1,a=None,b=1),
              dict(target=2,a=0,b=1),dict(target=3,a=None,b=None)]
        self.assertEqual(m.paired(rows,"a","b"),{
            "correct->hold":1,"hold->correct":1,"hold->hold":1,"wrong->wrong":1})

    def test_pins(self):
        m.verify_pins(m.SOURCE)

    def test_independent_pins_reject_replaced_file(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            for name in m.PINS:shutil.copy2(m.SOURCE/name,p/name)
            for name in m.PINS:
                original=(p/name).read_bytes()
                (p/name).write_bytes(original+b" ")
                with self.assertRaisesRegex(ValueError,"identity"):
                    m.verify_pins(p)
                (p/name).write_bytes(original)
            m.verify_pins(p)

if __name__=="__main__":
    unittest.main()
