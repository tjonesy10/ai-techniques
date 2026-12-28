import unittest

from tools.x449_clariq import features, fit_vectors, select


def row(facet, question_id, answer, topic="1", request="Where to go?"):
    return dict(topic_id=topic, initial_request=request, facet_id=facet,
                facet_desc={"a": "park trees", "b": "library books"}[facet],
                question_id=question_id, question="Would you like nature?", answer=answer)


class ClariQTests(unittest.TestCase):
    def fixture(self):
        return [row("a","q","yes"),row("b","q","no, books"),
                row("a","incomplete","yes"),row("a","conflict","yes"),
                row("a","conflict","no"),row("b","conflict","books")]

    def test_incomplete_conflicting_question_excluded(self):
        cases, audit = select(self.fixture(), one=True)
        self.assertEqual(len(cases), 2)
        self.assertEqual({c["question_id"] for c in cases}, {"q"})
        self.assertEqual(audit["incomplete_or_conflicting_questions"], 2)

    def test_overlap_disallowed(self):
        self.assertFalse(select(self.fixture(), blocked_ids={"1"}, one=True)[0])
        self.assertFalse(select(self.fixture(), blocked_text={"where to go"}, one=True)[0])

    def test_candidate_features_do_not_depend_on_gold(self):
        cases, _ = select(self.fixture(), one=True)
        models = fit_vectors(cases)
        x, y, offsets = features(cases, models)
        self.assertEqual(offsets, [0, 2, 4])
        self.assertEqual(list(y), [1, 0, 0, 1])
        updated = [dict(c, gold="a" if c["gold"]=="b" else "b") for c in cases]
        z, altered, _ = features(updated, models)
        self.assertTrue((x == z).all())
        self.assertTrue((altered == 1-y).all())
