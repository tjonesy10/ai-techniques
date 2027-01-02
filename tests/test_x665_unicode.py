import tempfile
import unittest
from pathlib import Path
from tools.x665_unicode import OLD, NEW, evaluate, read_tables


class TestUnicodeScope(unittest.TestCase):
    def setUp(self):
        self.tables = {OLD:[(0,127,"Basic Latin")],NEW:[(0,127,"Basic Latin"),(128,255,"New")]}
        self.row = dict(stratum="stable",point=65,contract="exact",recipe="new",citation=NEW,answer="Basic Latin")

    def test_genuine_wrong_edition(self):
        self.assertTrue(evaluate(self.row,self.tables,"answer"))
        self.assertTrue(evaluate(self.row,self.tables,"support"))
        self.assertFalse(evaluate(self.row,self.tables,"contract"))
        self.row["contract"]="flexible"
        self.assertTrue(evaluate(self.row,self.tables,"contract"))

    def test_changed_value(self):
        self.row.update(point=128,answer="New")
        self.assertFalse(evaluate(self.row,self.tables,"support"))
        self.row["contract"]="flexible"
        self.assertTrue(evaluate(self.row,self.tables,"contract"))

    def test_missing_unknown(self):
        for edition in (None,"17.0.0"):
            self.row["citation"]=edition
            self.assertTrue(evaluate(self.row,self.tables,"answer"))
            self.assertFalse(evaluate(self.row,self.tables,"contract"))

    def test_bad_shape(self):
        for point in (-1,True,"65",0x110000):
            row=dict(self.row,point=point)
            self.assertFalse(evaluate(row,self.tables,"contract"))
        self.assertFalse(evaluate(dict(self.row,extra=True),self.tables,"contract"))

    def test_source_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory)/(OLD+".txt")).write_text("fake")
            with self.assertRaisesRegex(ValueError,"source mismatch"):
                read_tables(directory)

    def test_mutated_value(self):
        self.row.update(contract="flexible",answer="Wrong")
        self.assertFalse(evaluate(self.row,self.tables,"contract"))
