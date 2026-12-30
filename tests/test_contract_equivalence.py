import unittest

from runtime.contract_equivalence import (
    ALL, compare, digest, literal_masks, receipt, truth_mask, verify,
)


class ContractEquivalenceTests(unittest.TestCase):
    def test_two_directions(self):
        masks = literal_masks()
        x = ('lit', 0, True)
        y = ('lit', 1, True)
        ref = truth_mask(('and', x, y), masks)
        self.assertEqual(compare(ref, truth_mask(x, masks)), (None, 1))
        self.assertEqual(compare(ref, 0), (3, None))
        self.assertEqual(compare(ref, ref), (None, None))
        self.assertEqual(truth_mask(('or', x, ('lit', 0, False)), masks), ALL)

    def test_revision_and_candidate_binding(self):
        masks = literal_masks()
        expr = ('lit', 4, True)
        rec = receipt(7, 1, 'source', expr, truth_mask(expr, masks))
        self.assertTrue(verify(rec, 7, 1, 'source', expr, masks))
        self.assertFalse(verify(rec, 7, 2, 'source', expr, masks))
        self.assertFalse(verify(rec, 7, 1, 'source', ('lit', 4, False), masks))
        body = {k:v for k,v in rec.items() if k != 'digest'}
        body['mask'] ^= 1
        self.assertFalse(verify(dict(body, digest=digest(body)),7,1,'source',expr,masks))

    def test_bad_expression(self):
        masks = literal_masks()
        for expr in [('lit', 8, True), ('lit', False, True), ('lit', 0, 1), ('and',), ('xor',)]:
            with self.assertRaises(ValueError):
                truth_mask(expr, masks)
