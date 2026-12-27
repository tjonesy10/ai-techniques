import unittest
from tools.x350_joint_context_routing import route,statistics,fit
class TestJointRouting(unittest.TestCase):
    def sample(self):
        return [(("travel","fit","q"),{"current":dict(score=2,exact=False,stage_cpu_s=1.,source="s",answerable=True,arm="current"),"history":dict(score=4,exact=True,stage_cpu_s=3.,source="s",answerable=True,arm="history")})]
    def test_fallback_charged(self):
        r=route(self.sample(),[3,3]);self.assertEqual(r[0]["choice"],"history");self.assertEqual(statistics(r)["cpu_s"],4)
    def test_no_fallback_when_current_released(self):
        r=route(self.sample(),[2,3]);self.assertEqual(statistics(r)["wrong"],1);self.assertEqual(statistics(r)["cpu_s"],1)
    def test_no_fit_policy(self):
        self.assertEqual(fit(self.sample()),[None,None]);self.assertEqual(statistics(route(self.sample(),[None,None]))["hold"],1)
if __name__=="__main__":unittest.main()
