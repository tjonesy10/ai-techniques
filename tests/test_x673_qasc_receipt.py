import tempfile
import unittest
from pathlib import Path
from tools.x673_qasc_receipt import strict_json,wire_equal,render
class TestReceipt(unittest.TestCase):
    def test_disk_roundtrip(self):
        value={"group_sizes":{2:3},"labels_read":0}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"receipt.json";p.write_bytes(render(value))
            self.assertTrue(wire_equal(p.read_bytes(),render(value)))
    def test_duplicate_and_nonfinite(self):
        for b in (b'{"x":1,"x":1}',b'{"x":NaN}',b'{"x":Infinity}'):
            with self.assertRaises(ValueError):strict_json(b)
    def test_boolean_not_numeric(self):
        self.assertFalse(wire_equal(b'{"x":false}',b'{"x":0}'))
    def test_extra_or_missing(self):
        for b in (b'{"x":0,"y":0}',b'{}'):
            self.assertFalse(wire_equal(b,b'{"x":0}'))
    def test_invalid_json(self):
        self.assertFalse(wire_equal(b'{',b'{}'))
