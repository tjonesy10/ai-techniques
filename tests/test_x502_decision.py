import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import numpy as np
from x501_preflight import canonical_question
from x502_features import parse_history,candidate_features
from x502_fit import fit_and_predict,softmax,choice
from x502_score import receipt_digest,valid_receipt

class TestDecision(unittest.TestCase):
    def test_question_choice_order(self):
        a=canonical_question("Question?\nA. Foo\nB. Bar\nAnswer:")
        b=canonical_question("Question?\n(A) Bar\n(B) Foo")
        self.assertEqual(a[:2],b[:2])
    def test_header_relabel(self):
        xs=[]
        for i in range(1,5):
            xs.append(f"Reference example {i}\nSubject: c\nReference {i}?\n\nObserved outcome\nCorrect answer: X\nProbability assigned by this model to the correct answer: 0.{i}\nModel's highest-probability answer was correct: {'Yes' if i%2 else 'No'}")
        suffix=" (4 examples)\n\n"+"\n\n".join(xs)
        a=parse_history("Past behavior of routing option A"+suffix,"MODEL_A")[1]
        b=parse_history("Past behavior of routing option H"+suffix,"MODEL_H")[1]
        self.assertEqual(candidate_features(a,"c","reference"),candidate_features(b,"c","reference"))
        with self.assertRaises(ValueError):parse_history("Past behavior of routing option A"+suffix,"MODEL_H")
    def test_tie_no_first(self):
        self.assertIsNone(choice(softmax([1,1])))
        self.assertEqual(choice(softmax([0,1])),1)
    def test_test_label_firewall(self):
        with self.assertRaises(ValueError):fit_and_predict([{"arm":"shifted","id":"test"}],{"test":(0,np.array([.2,.8]),"MODEL_B")})
if __name__=="__main__":unittest.main()
