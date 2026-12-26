import unittest
from tools.x211_run import encode,fingerprint,mutate,project
from tools.x211_audit import commitment,projection

class SourceBoundTests(unittest.TestCase):
    def test_content_not_just_id_is_bound(self):
        def e(i):
            return dict(event_id=f'e{i}',obligation_id='case',day=1,sequence_no=i,payload=dict(event=dict(kind='fact_received',source='email',subject='x',revision=i,epoch=1)))
        source=[e(1),e(2)];rows=[encode(x) for x in source]
        self.assertEqual(fingerprint(rows),commitment(source))
        self.assertEqual(project('case',rows),projection('case',source))
        self.assertEqual(project('case',list(reversed(rows))),projection('case',source))
        self.assertEqual(projection('case',list(reversed(source))),projection('case',source))
        altered=e(2);altered['payload']['event']['revision']=9
        self.assertNotEqual(fingerprint(rows),fingerprint([rows[0],encode(altered)]))
        for v in ('stale','mutated','alien','duplicate'):
            self.assertNotEqual(fingerprint(rows),fingerprint(mutate(rows,v,None)))
