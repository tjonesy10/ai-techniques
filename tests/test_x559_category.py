import unittest
from runtime import schema_category_worker as w
class CategoryTest(unittest.TestCase):
    def test_exact_json(self):
        self.assertFalse(w.equal(True,1))
        self.assertTrue(w.equal({'a':[1.0]},{'a':[1]}))
        self.assertFalse(w.valid({'uniqueItems':True},[1,1.0]))
        self.assertTrue(w.valid({'uniqueItems':True},[True,1]))
        self.assertTrue(w.valid({'required':['x']},'x'))
        self.assertFalse(w.valid({'type':'integer'},True))
        self.assertTrue(w.valid({'type':'integer'},1.0))
        self.assertFalse(w.valid({'enum':[1]},True))
        self.assertFalse(w.valid({'const':[False]},[0]))
    def test_category_is_not_selection(self):
        groups={'type:0':None,'const:0':None,'type:1':None}
        self.assertEqual(w.menu(groups,'type'),['type:0','type:1'])
        self.assertEqual(w.menu(groups,None),[])
        self.assertEqual(w.menu(groups,'object'),[])
    def test_invalid_schema(self):
        self.assertFalse(w.eligible_schema({'type':['integer','integer']}))
        self.assertFalse(w.eligible_schema({'required':[True]}))
        self.assertFalse(w.eligible_schema({'uniqueItems':1}))
