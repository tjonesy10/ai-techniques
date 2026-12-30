import tempfile
import unittest
from pathlib import Path

from runtime import cross_service_dependency as d
from runtime.persistent_worker import hash_of


class DependencyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"state.sqlite"
        self.key=b"test-key"
        self.value=hash_of("source")
        d.install(self.db,"hotel-name",1,self.value)

    def confirm(self,mode="refresh"):
        o=d.offer(self.db,"task",1,"taxi-destination",mode,[["hotel-name",1,self.value]])
        b=dict(task="task",rev=1,target="taxi-destination",mode=mode,source="hotel-name",
               source_rev=1,value=self.value,source_epoch=1,target_epoch=1,offer=o)
        self.assertEqual(d.approve(self.db,b,d.sign(b,self.key),self.key),"accepted")
        return b

    def test_snapshot_historical_and_scope(self):
        self.confirm("snapshot")
        _,r,_=d.publish(self.db,"task",self.key)
        d.install(self.db,"hotel-name",2,self.value)
        self.assertTrue(d.read(self.db,"task",r,self.key)["historical"])
        d.grant(self.db,"target:task",False)
        self.assertIsNone(d.read(self.db,"task",r,self.key))
        d.grant(self.db,"target:task",True)
        self.assertIsNone(d.read(self.db,"task",r,self.key))

    def test_refresh_same_value_revision(self):
        self.confirm()
        _,r,_=d.publish(self.db,"task",self.key)
        d.install(self.db,"hotel-name",2,self.value)
        self.assertIsNone(d.read(self.db,"task",r,self.key))
        self.assertEqual(d.publish(self.db,"task",self.key)[0],"held")

    def test_signed_nonmenu_source_and_receipt_mutants(self):
        b=self.confirm()
        _,r,_=d.publish(self.db,"task",self.key)
        d.install(self.db,"restaurant-name",1,self.value)
        wrong=dict(b,source="restaurant-name")
        self.assertEqual(d.approve(self.db,wrong,d.sign(wrong,self.key),self.key),"held")
        for k in r:
            altered=dict(r)
            altered[k]="modified"
            self.assertIsNone(d.read(self.db,"task",altered,self.key),k)

    def test_stale_offer_before_approval(self):
        o=d.offer(self.db,"task",1,"taxi-destination","snapshot",[["hotel-name",1,self.value]])
        b=dict(task="task",rev=1,target="taxi-destination",mode="snapshot",source="hotel-name",
               source_rev=1,value=self.value,source_epoch=1,target_epoch=1,offer=o)
        d.install(self.db,"hotel-name",2,self.value)
        self.assertEqual(d.approve(self.db,b,d.sign(b,self.key),self.key),"held")

    def test_old_task_rev_invalid(self):
        self.confirm()
        _,r,_=d.publish(self.db,"task",self.key)
        d.offer(self.db,"task",2,"taxi-destination","refresh",[["hotel-name",1,self.value]])
        self.assertIsNone(d.read(self.db,"task",r,self.key))
        self.assertEqual(d.publish(self.db,"task",self.key)[0],"held")

    def test_shared_source_grant_revocation_and_sibling_target(self):
        self.confirm()
        o=d.offer(self.db,"sibling",1,"taxi-departure","refresh",[["hotel-name",1,self.value]])
        b=dict(task="sibling",rev=1,target="taxi-departure",mode="refresh",source="hotel-name",
               source_rev=1,value=self.value,source_epoch=1,target_epoch=1,offer=o)
        self.assertEqual(d.approve(self.db,b,d.sign(b,self.key),self.key),"accepted")
        _,r,_=d.publish(self.db,"sibling",self.key)
        d.grant(self.db,"target:task",False)
        self.assertIsNotNone(d.read(self.db,"sibling",r,self.key))
        d.grant(self.db,"source:hotel-name",False)
        self.assertIsNone(d.read(self.db,"sibling",r,self.key))
