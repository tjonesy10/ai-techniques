"""Regression checks for capacity receipt extraction and pure composition."""
import tempfile
import unittest
from pathlib import Path
from tools.x333_capacity_probe import extract_preflight
from tools.x334_read_compose import decision, tree_map

class CapacityAndCompositionTests(unittest.TestCase):
    def test_marker_extraction_ignores_non_utf8_runtime_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            key="a"*64
            (root/"dory1.log").write_bytes(b"unrelated tokenizer \xc4\xff\n"+f"X333_PRECHECK\t{key}\t526\n".encode())
            self.assertEqual(extract_preflight(root,"dory1"),[[key,"526"]])

    def test_malformed_marker_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"dory1.log").write_bytes(b"X333_PRECHECK\tinvalid\t526\n")
            with self.assertRaises(AssertionError):
                extract_preflight(root,"dory1")

    def test_exact_policy_truth_table(self):
        for a in ("FILE","DIRECTORY","ABSENT"):
            for b in ("FILE","DIRECTORY","ABSENT"):
                with self.subTest(source=a,dest=b):
                    expected="ALLOW" if a=="FILE" and b=="DIRECTORY" else "BOTH_FAIL" if a!="FILE" and b!="DIRECTORY" else "SOURCE_NOT_FILE" if a!="FILE" else "DEST_NOT_DIRECTORY"
                    self.assertEqual(decision(a,b),expected)

    def test_tree_projection_omits_names_and_file_contents(self):
        cfg={"root":{"user_directory":{"type":"directory","contents":{"private_filename":{"type":"file","content":"private_content"},"work_folder":{"type":"directory","contents":{}}}}}}
        nodes=tree_map(cfg)
        self.assertEqual(set(nodes),{"/ROOT","/ROOT/n1","/ROOT/n2"})
        self.assertEqual(sorted(nodes.values()),["DIRECTORY","DIRECTORY","FILE"])
        self.assertNotIn("private",str(nodes))
