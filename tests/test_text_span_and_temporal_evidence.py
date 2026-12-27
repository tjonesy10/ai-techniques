import unittest
from tools.x345_span_evidence import labels, norm, proposals, rank, cut, metrics
from tools.x346_temporal_evidence_boundary import proposal,parse

class ExactSourceProposals(unittest.TestCase):
    def test_spans_preserve_source_offsets(self):
        c="Alice visited New York in 2001. Bob visited Boston in 2002."
        r=proposals(c,"Where did Alice visit?")
        self.assertTrue(any(k=="new york" for _,_,k,_,_ in r))
        self.assertTrue(all(norm(c[a:b])==k for a,b,k,_,_ in r))
        top=rank(r,[v[4] for v in r])
        self.assertEqual(len({v[3] for v in top}),len(top))
    def test_gold_only_used_for_scoring(self):
        c="Alice visited New York."
        yes={"answers":[{"text":"New York","answer_start":14}],"is_impossible":False}
        no={"answers":[],"is_impossible":True}
        self.assertEqual(labels(c,yes),{"new york"})
        self.assertEqual(labels(c,no),set())
        self.assertTrue(any(k in labels(c,yes) for _,_,k,_,_ in proposals(c,"Where did Alice visit?")))
    def test_calibration_requires_minimum_coverage_and_precision(self):
        r=[{"score":.9,"exact":True,"answerable":True} for _ in range(12)]
        r += [{"score":.1,"exact":False,"answerable":False} for _ in range(12)]
        t=cut(r);self.assertEqual(t,.9)
        self.assertEqual(metrics(r,t)["correct"],12)
        self.assertEqual(metrics(r,t)["wrong"],0)
        self.assertIsNone(cut(r[:11]))

class TemporalWitnesses(unittest.TestCase):
    q="Which film came out earlier, Fox River or Green Trail?"
    def test_explicit_relation_beats_unrelated_year(self):
        c={"Fox River":[(0,"Fox River is a 2001 drama film."),(1,"In 2018 the cast reunited.")],
           "Green Trail":[(0,"Green Trail is a 2006 film."),(1,"It won an award in 1999.")]}
        answer,w=proposal(self.q,c,"typed")
        self.assertEqual(answer,"Fox River")
        self.assertEqual([x["year"] for x in w],[2001,2006])
        for x in w:
            s=dict(c[x["title"]])[x["index"]]
            self.assertEqual(s[x["start"]:x["end"]],str(x["year"]))
    def test_partial_evidence_holds(self):
        c={"Fox River":[(0,"Fox River is a 2001 drama film.")],"Green Trail":[(1,"It won an award in 1999.")]}
        self.assertIsNone(proposal(self.q,c,"typed")[0])
        self.assertIsNotNone(proposal(self.q,c,"first_year")[0])
    def test_conflicting_or_wrong_subject_holds(self):
        c={"Fox River":[(0,"Fox River is a 2001 drama film."),(1,"Fox River was released in 2004.")],
           "Green Trail":[(0,"Green Trail is a 2006 film.")]}
        self.assertIsNone(proposal(self.q,c,"typed")[0])
        c["Fox River"]=[(0,"Another film is a 2001 drama film.")]
        self.assertIsNone(proposal(self.q,c,"typed")[0])
    def test_question_parser_does_not_use_annotation(self):
        self.assertIsNone(parse(self.q,{"Fox River":[],"Unrelated":[]}))
        r=parse(self.q,{"Fox River":[],"Green Trail":[]})
        self.assertEqual(r[:2],("Fox River","Green Trail"))
    
if __name__=="__main__":unittest.main()
