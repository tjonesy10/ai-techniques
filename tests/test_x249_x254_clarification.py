"""Small local regression fixtures; no publisher dataset or remote dependency."""
import unittest
from copy import deepcopy

import numpy as np

from tools import x249_branch_evidence as x249
from tools import x250_branch_learned as x250
from tools import x251_finclarify as x251
from tools import x251_finclarify_audit as x251a
from tools import x252_year_bind as x252
from tools import x252_year_bind_audit as x252a
from tools import x253_cell as x253
from tools import x253_cell_audit as x253a
from tools import x254_applicability as x254
from tools import x254_applicability_audit as x254a


def dialog():
    def turn(i, question, answer, original, clarification=False, kind='span'):
        return dict(uid=f't{i}', order=i, question=question, answer=answer,
                    original_question=original, req_clari=clarification,
                    answer_type=kind, answer_from='table')
    return {
        'table': {'uid': 'source', 'table': [
            ['', '2018', '2019'],
            ['net earnings', '20', '40'],
            ['interest income', '12', '18'],
        ]},
        'paragraphs': [{'text': 'The 2018 comparison.', 'order': 1}],
        'questions': [
            turn(1, 'What were net earnings in 2018?', ['20'], 'What were net earnings in 2018?'),
            turn(2, 'What is interest income?', ['Which year are you asking about?'], 'What is interest income?', True, 'question'),
            turn(3, '2019', ['18'], 'What is interest income in 2019?'),
        ],
    }


class TestClarificationContracts(unittest.TestCase):
    def test_branch_polarity(self):
        q = x249.queries('Which person?', 'The team', 'Alice?', 'Yes')
        self.assertEqual(q[-1][-2:], ['alice', 'alice'])
        q = x249.queries('Which person?', 'The team', 'Alice?', 'Bob')
        self.assertEqual(q[-1][-2:], ['bob', 'bob'])
        blocks = x249.blocks('Alice won. Bob lost.')
        self.assertEqual(x249.gold(blocks, 'Alice'), [0])
        self.assertEqual(x249.gold(blocks, 'yes'), [])

    def test_ranker_label_free(self):
        x = {'target_turn': {'question': 'Which person?', 'answer': 'Alice'},
             'history_turns': [{'question': 'Who?', 'answer': 'The team'}],
             'clarification_turn': {'question': 'Alice?'}}
        bl = x249.blocks('Alice won. Bob lost.')
        idx = x249.index(bl)
        a, _, _ = x250.features(x, bl, idx, 'Bob')
        x['target_turn']['answer'] = 'SECRET'
        b, _, _ = x250.features(x, bl, idx, 'Bob')
        self.assertEqual(a.shape, (2, 21))
        self.assertTrue(np.array_equal(a, b))

    def test_detection_excludes_current_answer_and_rewrite(self):
        a = dialog()
        before = x251.pacific_rows([a])
        b = deepcopy(a)
        b['questions'][-1].update(answer=['SECRET'], original_question='SECRET', answer_type='arithmetic')
        after = x251.pacific_rows([b])
        self.assertEqual(before, after)
        self.assertEqual(before, list(x251a.rows([a])))
        self.assertEqual(before[-1]['rule'], 1)

    def test_calibration_empty_and_threshold(self):
        self.assertIsNone(x251.choose(np.array([.95]*49), np.ones(49)))
        self.assertEqual(x251.choose(np.array([.99]*60), np.ones(60)), .99)
        self.assertIsNone(x254.choose_threshold(np.array([.99]*9), np.ones(9)))
        self.assertEqual(x254.choose_threshold(np.array([.99]*10), np.ones(10)), .99)

    def test_reply_binding_versus_history(self):
        a = dialog()
        m,r = x252.run([a])
        self.assertEqual(r[0]['pred']['latest_prior'], ['2018'])
        self.assertEqual(r[0]['pred']['question_reply_union'], ['2019'])
        self.assertEqual(r[0]['pred']['all_union'], ['2018', '2019'])
        self.assertEqual(r, x252a.expect([a])[0])
        self.assertEqual(m['known_gold'], 1)

    def test_distinct_source_guard(self):
        a = dialog()
        a['questions'][-1].update(question='2020', original_question='interest income for 2020')
        _,r=x252.run([a])
        self.assertEqual(r[0]['pred']['reply'], ['2020'])
        self.assertEqual(r[0]['pred']['source_guard'], [])

    def test_cell_binding_and_no_current_gold_input(self):
        a = dialog()
        _,r = x253.run([a])
        self.assertEqual(r[-1]['pred']['pending']['value'], '18')
        self.assertEqual(r[-1]['pred']['strict']['year'], '2019')
        self.assertEqual(r,list(x253a.reconstruct([a])))
        b=deepcopy(a)
        b['questions'][-1].update(answer=['0000'],original_question='different years',answer_type='arithmetic')
        _,r2=x253.run([b])
        self.assertEqual(r[-1]['pred'],r2[-1]['pred'])
        self.assertFalse(r2[-1]['eligible'])

    def test_repeated_year_strict_holds(self):
        a=dialog()
        a['table']['table']=[['','2018','2019','2019'],['net earnings','20','40','50'],['interest income','12','18','25']]
        _,r=x253.run([a])
        self.assertIsNotNone(r[-1]['pred']['pending'])
        self.assertIsNone(r[-1]['pred']['strict'])

    def test_applicability_label_is_not_input(self):
        a=dialog()
        before,_,_=x254.visible([a])
        self.assertEqual(before,list(x254a.feature_rows([a])))
        b=deepcopy(a)
        b['questions'][-1].update(answer=['999'],original_question='new rewrite',answer_type='arithmetic')
        after,_,_=x254.visible([b])
        self.assertEqual(before[-1]['status'],'correct')
        self.assertEqual(after[-1]['status'],'unknown')
        for k in ('id','g','q','h','n','head'):
            self.assertEqual(before[-1][k],after[-1][k])
        self.assertEqual(x254.counts(after,[1]*len(after))['released_unknown'],x254.counts(before,[1]*len(before))['released_unknown']+1)


if __name__ == '__main__':
    unittest.main()
