import unittest
from tools import x676_qasc_fresh as fresh
from tools import x673_qasc_receipt as old

class WireTests(unittest.TestCase):
    def setUp(self):
        def row(i):
            return dict(component_sha256=str(i),content_sha256=str(i),cohort="qualification" if i<12 else "reserve",
                        views=[dict(prompt_sha256=str(i),order=list(range(8)))])
        self.raw=old.render(dict(reserve=13,labels_read=0,selected=[row(i) for i in range(25)]))
    def test_wire(self):
        self.assertEqual(len(fresh.verify(self.raw,self.raw)),7)
    def test_mutations(self):
        for name,mutated in fresh.controls(self.raw):
            with self.subTest(name=name),self.assertRaises(ValueError):
                fresh.verify(mutated,self.raw)
    def test_type(self):
        self.assertFalse(old.wire_equal(b'{"labels_read":false}',b'{"labels_read":0}'))
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            old.strict_json(b'{"reserve":13,"reserve":13}')
