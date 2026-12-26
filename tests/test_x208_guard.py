import unittest
from tools.x208_guard import peak_sample

class GuardTest(unittest.TestCase):
    def test_process_exit_has_no_vm_fields(self):
        self.assertEqual(peak_sample(123, ['State: Z (zombie)']),123)
        self.assertEqual(peak_sample(123, ['VmRSS: 250 kB','VmHWM: 500 kB']),500)
        self.assertEqual(peak_sample(123, ['VmRSS: 1 kB']),123)
