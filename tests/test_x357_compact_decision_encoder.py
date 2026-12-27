import unittest
from tools.x357_compact_decision_encoder import pack,unpack,cosine,predict,fit_grid
class TestEncoder(unittest.TestCase):
    def test_roundtrip(self):
        a=[1.]+[0.]*383
        self.assertEqual(tuple(a),unpack(pack(a)))
    def test_cosine(self):
        self.assertAlmostEqual(cosine([1.,0.],[1.,1.]),2**-.5)
    def test_calibration(self):
        self.assertEqual(predict(0,1,0),.5)
        self.assertGreater(predict(0,1,1),.5)
        self.assertEqual(fit_grid([{"delta":0,"p":.5}])["bias"],0)
