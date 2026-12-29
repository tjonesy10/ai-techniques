import unittest
from tools.x475_cogs_binding import fit, predict, parse
from tools.audit_x475_cogs_binding import decode

class CogsBinding(unittest.TestCase):
    def test_active_passive_identity(self):
        a="A cat helped Bob ."
        b="Bob was helped by a cat ."
        x="cat ( x _ 1 ) AND help . agent ( x _ 2 , x _ 1 ) AND help . theme ( x _ 2 , Bob )"
        y="help . theme ( x _ 2 , Bob )"
        # In COGS the event head and named argument must be source-bound;
        # validate the exact argument identities on an actual active template.
        fitted=fit([(a,x,"train")])
        self.assertEqual(predict(a,fitted)["cascade"],sorted(x.split(" AND ")))
        self.assertIsNone(predict(b,fitted)["cascade"])
        self.assertEqual(parse(a,x)[1],decode(a,x)[1])
        self.assertNotEqual(parse(a,x)[0],parse(a,y)[0])

    def test_unknown_binding_holds(self):
        a="A cat helped Bob ."
        x="cat ( x _ 1 ) AND help . agent ( x _ 2 , x _ 1 ) AND help . theme ( x _ 2 , Bob )"
        fitted=fit([(a,x,"train")])
        self.assertIsNone(predict("A dog helped Bob .",fitted)["cascade"])
        with self.assertRaises(ValueError):
            parse(a,"help . theme ( x _ 2 , Alice )")

    def test_ambiguous_template_holds(self):
        a="A cat rolled ."
        x="cat ( x _ 1 ) AND roll . agent ( x _ 2 , x _ 1 )"
        y="cat ( x _ 1 ) AND roll . theme ( x _ 2 , x _ 1 )"
        self.assertIsNone(predict(a,fit([(a,x,"train"),(a,y,"train")]))["cascade"])
