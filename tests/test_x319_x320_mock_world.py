import unittest
from tools.x319_bfcl_filesystem_replay import FlatFS, Unsupported
from tools.x320_bfcl_state_conditioned_score import parsed

class MockReadSignature:
    def wc(self, file_name, mode="l"):
        pass
    def find(self, path=".", name=None):
        pass
    def ls(self, a=False):
        pass

class MockWorldTest(unittest.TestCase):
    def setUp(self):
        self.fs=FlatFS({"root":{"r":{"type":"directory","contents":{
            "a":{"type":"file","content":"a\nb\nc"},
            "child":{"type":"directory","contents":{}}
        }}}})
    def test_state_and_cwd_distinct(self):
        before=self.fs.snapshot()
        self.fs.operation("cp",{"source":"a","destination":"child"})
        self.fs.operation("cd",{"folder":"child"})
        self.fs.operation("echo",{"file_name":"a","content":"updated"})
        self.assertEqual(self.fs.operation("cat",{"file_name":"a"}),{"file_content":"updated"})
        self.fs.operation("cd",{"folder":".."})
        self.assertEqual(self.fs.operation("cat",{"file_name":"a"}),{"file_content":"a\nb\nc"})
        self.assertNotEqual(self.fs.snapshot(),before)
    def test_dir_copy_unsupported(self):
        with self.assertRaises(Unsupported):
            self.fs.operation("cp",{"source":"child","destination":"copy"})
    def test_read_does_not_mutate(self):
        before=self.fs.snapshot()
        self.fs.operation("sort",{"file_name":"a"})
        self.fs.operation("wc",{"file_name":"a","mode":"l"})
        self.assertEqual(self.fs.snapshot(),before)
    def test_both_parsers_fail_closed(self):
        valid=b'{"name":"wc","arguments":{"file_name":"a"}}'
        for alternate in (False,True):
            self.assertEqual(parsed(valid,MockReadSignature,alternate),("wc",{"file_name":"a","mode":"l"}))
            for invalid in (b'{"name":"rm","arguments":{"file_name":"a"}}',
                            b'{"name":"ls","arguments":{"a":1}}',
                            b'{"name":"wc","arguments":{"file_name":"a","file_name":"b"}}',
                            valid+b'extra', b'{"name":"wc","arguments":{}}'):
                self.assertIsNone(parsed(invalid,MockReadSignature,alternate))
