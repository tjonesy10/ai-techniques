import unittest
from tests.optional_deps import require

require("numpy", "scipy", "sklearn")
import numpy as np
from sklearn.naive_bayes import MultinomialNB
from src.sparse_nb import SparseNB,vectorizer

class SparseNBTest(unittest.TestCase):
    def test_revisit_add_and_restart_matches_batch(self):
        batches=[(["hello world","bye world"],["a","b"]),(["hello again","new thing"],["a","c"])]
        m=SparseNB()
        for x,y in batches:
            m.update(x,y);m=SparseNB.from_checkpoint(m.checkpoint())
        x=vectorizer().transform(sum([x for x,_ in batches],[]))
        y=sum([y for _,y in batches],[])
        ref=MultinomialNB(alpha=1,fit_prior=False).fit(x,y)
        self.assertEqual(m.labels,ref.classes_.tolist())
        np.testing.assert_allclose(m.score(x),ref.predict_joint_log_proba(x),rtol=0,atol=1e-8)
        np.testing.assert_array_equal(m.docs,ref.class_count_)
        np.testing.assert_array_equal(m.counts.toarray(),ref.feature_count_)
    def test_empty_update_fails(self):
        with self.assertRaises(ValueError):SparseNB().update([],[])
