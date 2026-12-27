"""Tests for calibration isolation, feature caching and semantic agreement."""
import math
import unittest
from tools.x340_logit_calibration import probabilities,calibrate
from tools.x341_shared_features import Phase
from tools.x342_choice_stability import stable,policy_scores

class FrozenDecisionTests(unittest.TestCase):
    def test_stable_probabilities_and_submass(self):
        p,m=probabilities([1000.,999.,998.,997.],1003.,0)
        self.assertAlmostEqual(p,1/sum(math.exp(-i) for i in range(4)),places=12)
        self.assertAlmostEqual(m,sum(math.exp(-3-i) for i in range(4)),places=12)
        with self.assertRaises(AssertionError):probabilities([1000.,999.,998.,997.],1003.,1)

    def test_held_labels_cannot_change_threshold_or_predictions(self):
        rows=[dict(split=s,raw_p=.55+i/100,label_max_mass=.05+i/100,restricted="YES",correct=(i>=8))
            for s in ("cal","held") for i in range(24)]
        first,_=calibrate(rows)
        changed=[{**r,"correct":not r["correct"]} if r["split"]=="held" else r for r in rows]
        second,_=calibrate(changed)
        for a in first["arms"]:
            for k in ("threshold","held_predictions","cal_brier","accepted"):
                self.assertEqual(first["arms"][a][k],second["arms"][a][k])

    def test_share_only_identical_feature_family_and_split(self):
        train=[{"text":t,"label":k} for t,k in [("apple tree red","fruit"),("pear fruit red","fruit"),("yellow truck vehicle","car"),("car truck wheel","car")]]
        dev=[{"text":"red pear fruit","label":"fruit"},{"text":"truck wheel","label":"car"}]
        separate=Phase(train,dev,False);shared=Phase(train,dev,True)
        candidates=[("word1","lr"),("word1","nb"),("char35","lr")]
        self.assertEqual([separate.fit(c)[:2] for c in candidates],[shared.fit(c)[:2] for c in candidates])
        self.assertEqual(separate.vector_fits,3);self.assertEqual(shared.vector_fits,2)
        self.assertEqual(shared.classifier_fits,3)
        independent=Phase(train,dev,True);independent.fit(candidates[0])
        self.assertEqual(independent.vector_fits,1)
        self.assertIsNot(independent.cache["word1"][0],shared.cache["word1"][0])

    def test_stable_semantic_mapping_and_cost(self):
        self.assertEqual(stable("A","A"),"A")
        for pair in [("A","B"),("HOLD","HOLD"),(None,None),("A",None)]:
            self.assertEqual(stable(*pair),"HOLD")
        rows=[]
        for i,(a,b,c) in enumerate([("A","A","B"),("D","B","D"),("A","A","A")]):
            for arm,val in zip(("base","perm","aug"),(a,b,c)):
                rows.append(dict(source_id=str(i),arm=arm,restricted=val,gold="A",tokens=4,cpu_s=1.0))
        m=policy_scores(rows,"restricted")
        self.assertEqual((m["stable_aug"]["correct"],m["stable_aug"]["wrong"],m["stable_aug"]["hold"]),(1,1,1))
        self.assertEqual(m["stable_aug"]["composite"],2)
        self.assertEqual(m["stable_aug"]["cpu_s"],6.0)
        self.assertEqual(m["stable_perm"]["composite"],0)

class ScopedRiskTests(unittest.TestCase):
    def test_exact_bound_extremes_and_mixture(self):
        from tools.x343_scoped_risk_bounds import bound,mixture
        self.assertAlmostEqual(bound(0,24,.05)[1],1-.05**(1/24),places=12)
        self.assertEqual(bound(24,24,.05)[1],1.)
        x={"known":{"accept_rate":.8,"error_rate":.04,"lower_accept":.7,"upper_error":.06},
           "oos":{"accept_rate":.2,"error_rate":.2,"lower_accept":.1,"upper_error":.25}}
        self.assertAlmostEqual(mixture(x,.5,True)["risk"],.24)
        self.assertAlmostEqual(mixture(x,.5,True)["upper_risk"],.3875)
        self.assertGreater(mixture(x,.5,True)["upper_risk"],mixture(x,.1,True)["upper_risk"])

    def test_certification_selection_cannot_read_held_outcomes(self):
        from tools.x343_scoped_risk_bounds import report
        known=[{"raw":.99,"calibrated":.99,"correct":True} for _ in range(1000)]
        oos=[{"raw":.01,"calibrated":.01,"correct":False} for _ in range(400)]
        g={"cert_known":known,"cert_oos":oos,"held_known":known,"held_oos":oos}
        a,_=report(g)
        b,_=report({**g,"held_known":[{**r,"correct":False} for r in known]})
        for s in a["results"]:
            for policy in a["results"][s]["policies"]:
                self.assertEqual(a["results"][s]["policies"][policy]["threshold"],b["results"][s]["policies"][policy]["threshold"])
