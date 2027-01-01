import unittest
from tools.x657_timeqa_jsonl import parse_lines
from tools.x656_timeqa_admission import project

class JsonlTests(unittest.TestCase):
    def test_lines(self):
        self.assertEqual(parse_lines(b'{"x":1}\n{"x":2}\n'),[{"x":1},{"x":2}])
    def test_malformed_and_duplicate(self):
        for raw in (b'{"x":1}\n\n{"x":2}',b'{"x":1,"x":2}',b'{"x":1}\n{'):
            with self.assertRaises(ValueError):
                parse_lines(raw)
    def test_wrong_shape(self):
        with self.assertRaises(ValueError):
            project(parse_lines(b'[{"idx":1,"context":"doc","question":"q"}]\n'))
    def test_labels_ignored(self):
        a=b'{"idx":1,"context":"doc","question":"q","answer":"a"}\n'
        b=a.replace(b'"answer":"a"',b'"answer":"b"')
        self.assertEqual(project(parse_lines(a)),project(parse_lines(b)))
if __name__ == "__main__":
    unittest.main()
