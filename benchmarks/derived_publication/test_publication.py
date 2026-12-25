import tempfile, unittest
from pathlib import Path
from derived_memory import View
from derived_publication import Publisher

class PublicationTest(unittest.TestCase):
    def test_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            s=Publisher(Path(d)/"db",[View(0,"sum")],{0:(0,2,0)})
            s.read("q",0,0);s.apply("e",0,[(0,(0,2,0),(0,2,1))])
            self.assertFalse(s.publish("r","q","revision")["accepted"])
            self.assertTrue(s.publish("s","q","semantic")["accepted"])
            s.close()
    def test_changed_and_retry(self):
        with tempfile.TemporaryDirectory() as d:
            s=Publisher(Path(d)/"db",[View(0,"count")],{0:(0,2,0)})
            s.read("q",0,0); p=s.publish("p","q","semantic")
            s.apply("e",0,[(1,None,(0,4,0))])
            self.assertEqual(s.publish("p","q","semantic"),p)
            self.assertFalse(s.publish("new","q","semantic")["accepted"])
            with self.assertRaises(ValueError):s.publish("p","q","prior")
            with self.assertRaises(ValueError):s.publish("absent","missing","semantic")
            s.close()
if __name__=="__main__":unittest.main()
