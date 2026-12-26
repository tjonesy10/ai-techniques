import unittest
from tools.x266_tandem_recipe_goal import normalize_goal
from tools.x260_tandem_short import Unsupported
class TestRecipeGoal(unittest.TestCase):
    def test_alias(self):
        loc=(4,3);goal=("process",loc,"potato slices")
        recipe=[(("potato",),(0,2),"potato slices"),(("potato slices",),loc,"baked potato slices")]
        def q(verb,item="potato slices"):return f'"the oven has started {verb} the {item}"'
        self.assertEqual(normalize_goal(goal,recipe,q("baking")),("process",loc,"baked potato slices"))
        unchanged=("process",loc,"baked potato slices")
        self.assertEqual(normalize_goal(unchanged,recipe,q("producing","baked potato slices")),unchanged)
        for verb in ("producing","boiling"):
            with self.assertRaises(Unsupported):normalize_goal(goal,recipe,q(verb))
        with self.assertRaises(Unsupported):normalize_goal(goal,recipe+[(("potato slices",),loc,"other")],q("baking"))
        with self.assertRaises(Unsupported):normalize_goal(goal,[],q("baking"))
        self.assertEqual(normalize_goal(("hold",0,"potato slices"),recipe,q("baking")),("hold",0,"potato slices"))
