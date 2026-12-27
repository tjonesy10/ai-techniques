import unittest
from tools.x348_timeout_resume import merge_keys
class TestTimeoutResume(unittest.TestCase):
    def test_valid_prefix(self):merge_keys(["a","b","c"],["a"],["b","c"])
    def test_reorder_or_duplicate_rejected(self):
        for prefix,suffix in ((["b"],["a","c"]),(["a"],["a","c"]),([],["a","b","c"])):
            with self.assertRaises(AssertionError):merge_keys(["a","b","c"],prefix,suffix)
if __name__=="__main__":unittest.main()
