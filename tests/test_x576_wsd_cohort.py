import unittest
from tools.x576_wsd_cohort import prompt

class BinaryPromptTests(unittest.TestCase):
    def test_reversal_preserves_target_and_sentence(self):
        words=['the','bat','hit','the','bat']
        a=prompt(words,4,'bat',['animal','club'])
        b=prompt(words,4,'bat',['club','animal'])
        self.assertEqual(a.split(' A:')[0],b.split(' A:')[0])
        self.assertIn('bat hit the [bat]',a)
        self.assertTrue(a.endswith('A: animal B: club Answer:'))
        self.assertTrue(b.endswith('A: club B: animal Answer:'))

    def test_prompt_has_single_line(self):
        a=prompt(['a','word\nform'],1,'word',['a  b','c'])
        self.assertNotIn('\n',a)
        self.assertNotIn('  ',a)
