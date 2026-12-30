import unittest

from tools.x527_regex_split import (audit, grouped, independently_grouped, eligible,
                                    key, rows, verified)


class RegexSplitTest(unittest.TestCase):
    def test_transitive_keys(self):
        data = [('A', 'x', 'p'), ('a', 'y', 'q'), ('Z', 'w', 'q'),
                ('W', 'u', 'r'), ('other', 'last', 's')]
        expected = [0, 0, 0, 0, 4]
        self.assertEqual(grouped(data, range(5)), expected)
        self.assertEqual(independently_grouped(data, reversed(range(5))), expected)

    def test_strict_inputs(self):
        self.assertEqual(key(" Ａ\t B "), 'a b')
        self.assertTrue(eligible('.*(dog){2,20}.*'))
        for s in ('a&b', '~(a)', r'\ba\b', 'a{21}', '^a$', 'a('):
            self.assertFalse(eligible(s))
        with self.assertRaises(ValueError):
            rows(['a'], ['b'], ['x'], ['y'])
        with self.assertRaises(ValueError):
            verified(b'x', 'bad')

    def test_cross_variant_grouping(self):
        result = audit([('one', 'two', 'p'), ('two', 'three', 'q')])
        self.assertEqual(result['components'], 1)
        self.assertEqual(result['collisions']['both']['multi_target_keys'], 1)
        self.assertTrue(all(result['integrity_controls']))
        self.assertEqual(result['metrics']['connected']['all']['pair_overlap'], 0)


if __name__ == '__main__':
    unittest.main()
