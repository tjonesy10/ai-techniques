import unittest
from tools.x511_journal import fixture,setup,apply,full,issue,accept
from tools.x511_audit import reference

class JournalTests(unittest.TestCase):
    def test_exact_trigger_invalidation(self):
        initial,reports,stages=fixture(511001)
        db=setup(initial,reports,True)
        cursor=0
        for stage,(ops,(_,events,aggregates)) in enumerate(zip(stages,reference(511001))):
            apply(db,ops)
            package,tag=issue(db,cursor,511001,stage)
            dirty,new_cursor=accept(package,tag,cursor,511001,stage)
            self.assertEqual([list(e) for e in package[-1]],events)
            self.assertEqual(dirty,{g for event in events for g in event[2:] if g is not None})
            self.assertEqual(list(full(db)[0].values()),aggregates)
            cursor=new_cursor
        db.close()
    def test_rehashed_bad_sequence(self):
        from tools.x511_journal import digest
        packet=[511001,1,0,1,[[2,0,0,0]]]
        with self.assertRaises(ValueError):
            accept(packet,digest(packet),0,511001,1)
    def test_transaction_rollback_covers_source_and_journal(self):
        initial,reports,_=fixture(511001)
        db=setup(initial,reports,True)
        db.execute('UPDATE entries SET rev=rev+1 WHERE ident=0')
        self.assertEqual(issue(db,0,511001,1)[0][3],1)
        db.rollback()
        self.assertEqual(issue(db,0,511001,1)[0][3],0)
        self.assertEqual(db.execute('SELECT rev FROM entries WHERE ident=0').fetchone()[0],1)
        db.close()
