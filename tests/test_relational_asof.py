import datetime as dt
import sqlite3
import unittest
from tools.relational_asof import db,extract
from tools.relational_asof_audit import enumerate_rows,verify_rows

class RelationalTests(unittest.TestCase):
    def test_history_and_future(self):
        t=dt.date(2005,1,1)
        n=t.toordinal()
        q=[(1,1,1,1,5,n-2),(2,1,2,1,2,n-2),(3,2,1,1,1,n),(4,2,3,1,1,n)]
        r=[(1,n-1),(2,n+1)]
        d=[(1,None),(2,None),(3,None)]
        k=[(1,)]
        a=extract(db(q,r,d,k),[n])
        self.assertEqual([x['y'] for x in a],[1,0])
        self.assertEqual(len(a),2)
        self.assertEqual(a[0]['x'][4],1)
        self.assertEqual(a[0]['x'][7],0)
        self.assertEqual(a[0]['x'][13],1)
        raw=[dict(qualifyId=i,raceId=race,driverId=driver,constructorId=ctor,position=pos,date=dt.datetime.combine(dt.date.fromordinal(day),dt.time())) for i,race,driver,ctor,pos,day in q]
        verify_rows(a,enumerate_rows(raw,{1:None,2:None,3:None},[t]))
    def test_keys(self):
        q=[(1,1,1,1,5,1)]
        with self.assertRaises(sqlite3.IntegrityError):db(q,[(1,1),(1,1)],[(1,None)],[(1,)])
        with self.assertRaises(sqlite3.IntegrityError):db(q,[(1,1)],[(1,None)],[(2,)])
        with self.assertRaises(ValueError):db(q,[(1,3)],[(1,None)],[(1,)])
