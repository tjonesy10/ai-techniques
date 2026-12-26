import unittest
import numpy as np
from tools.x194_run import features,aitqa
from tools.x194_audit import view_a,features as audit_features

class TransferFeaturesTest(unittest.TestCase):
    def test_identical_structured_features(self):
        t={'row_header':[['Mainline','RPM'],['Regional','RPM']],'column_header':[['Year','2018'],['Year','2019']],'data':[['10','11'],['20','21']]}
        q='Mainline RPM in 2019?'
        b,it,_=aitqa(t);F,s=features(q,b,it)
        b,items=view_a(t);keys,f,fs=audit_features(q,b,items)
        np.testing.assert_allclose(F,np.array(f),atol=1e-12)
        np.testing.assert_allclose(s,fs,atol=1e-12)
