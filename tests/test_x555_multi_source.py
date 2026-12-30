import tempfile
import unittest
from pathlib import Path

from runtime import multi_source_comparison as rt
from runtime import cross_service_dependency as dep
from tools.x555_multi_source import approvals, KEY


class MultiSourceTests(unittest.TestCase):
    def test_scope_and_history(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db"
            ids=[["name","1","registry"]]
            values=[rt.install(path,s,1,"a"*64,ids) for s in rt.SOURCES]
            for mode in ("snapshot","refresh"):
                approvals(path,mode,mode,1,values,partial=True)
            a=rt.publish(path,"snapshot",1,"snapshot",KEY)[1]
            b=rt.publish(path,"refresh",1,"refresh",KEY)[1]
            self.assertNotEqual(a["left"],a["right"])
            self.assertEqual(a["results"]["shared"]["count"],1)
            rt.install(path,rt.SOURCES[0],2,"b"*64,ids)
            self.assertEqual(rt.read(path,"snapshot",1,"snapshot",a,KEY),[True,False])
            self.assertIsNone(rt.read(path,"refresh",1,"refresh",b,KEY))
            dep.grant(path,"source:"+rt.SOURCES[1],False)
            dep.grant(path,"source:"+rt.SOURCES[1],True)
            self.assertIsNone(rt.read(path,"snapshot",1,"snapshot",a,KEY))

    def test_same_name_different_source(self):
        a=[["a","1","local"],["b","2","registry"]]
        b=[["a","1","registry"],["b","2","registry"]]
        result=rt.compare(a,b)
        self.assertEqual([result[k]["count"] for k in ("shared","left_only","right_only","mismatched_names")],[1,1,1,1])
