import copy
import unittest
from tools import x670_sciq_train_diagnostic as x

def row(q,s,a="copper"):
    return dict(question=q,support=s,correct_answer=a,distractor1="silver",distractor2="gold",distractor3="tin")

class Diagnostic(unittest.TestCase):
    def test_disjoint_and_duplicates(self):
        prior=[row("Old question","Prior support, copper.")]
        rows=[row("Old question","New support, copper."),
              row("Another question","Prior support, copper."),
              row("Fresh question","This is copper."),
              row("Fresh question","More copper.")]
        v=x.roster(prior,rows)
        self.assertEqual(v["exclusions"],dict(invalid=0,prior_overlap=2,duplicate=1))
        self.assertEqual(len(v["records"]),1)

    def test_wrong_choice_and_veto(self):
        rows=[row("What is the material?","Silver is used.",a="copper"),
              row("Is silver the material?","Silver is discussed.",a="copper")]
        v=x.score([],rows,x.roster([],rows))
        self.assertEqual(v["counts"]["literal"]["wrong"],2)
        self.assertEqual(v["counts"]["combined"]["wrong"],1)
        self.assertEqual(v["veto"]["echo_only"]["wrong"],1)
        self.assertFalse(v["qualification"])

    def test_mutated_choice_refused(self):
        rows=[row("Which metal?","Copper is used.")]
        v=copy.deepcopy(x.roster([],rows))
        v["records"][0][5]=None
        with self.assertRaises(ValueError):x.score([],rows,v)

    def test_mutated_hash_refused(self):
        rows=[row("Which metal?","Copper is used.")]
        v=x.roster([],rows);v["roster_sha256"]="0"*64
        with self.assertRaises(ValueError):x.score([],rows,v)
