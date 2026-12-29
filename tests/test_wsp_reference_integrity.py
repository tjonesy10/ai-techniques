import unittest
from tools.x474_reference_integrity import paired,curkey,rawkey,metric,ambiguity,original_bad
class ReferenceIntegrity(unittest.TestCase):
 def test_unique_join(self):
  c={'NL_sentence':'A text','FOL_sentence_old':'P( A )'}
  r={'NL':'A text','FOL':'P(A)'}
  self.assertEqual(paired([c],[r],curkey,rawkey),{0:c})
  self.assertEqual(paired([c,c],[r],curkey,rawkey),{})
  self.assertEqual(paired([c],[r,r],curkey,rawkey),{})
  self.assertEqual(paired([c],[{'NL':'A text','FOL':'Q(A)'}],curkey,rawkey),{})
 def test_abstention_and_flags(self):
  self.assertEqual(metric('HOLD','HOLD')['unsupported_held'],1)
  self.assertEqual(metric('HOLD','fake')['wrong'],0)
  self.assertEqual(metric('fake','HOLD')['wrong'],1)
  self.assertFalse(ambiguity({}))
  with self.assertRaises(ValueError):ambiguity({'ambiguity':'yes'})
  with self.assertRaises(ValueError):original_bad({})
