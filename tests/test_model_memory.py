import unittest
from benchmarks.model_memory.evaluate import canonical, options, prompt, select_cases, visible

class ModelMemoryTest(unittest.TestCase):
    def test_gold_options_and_no_blocked_data(self):
        for i,case in enumerate(select_cases()):
            access,rows=visible(case)
            opts=options(rows,i+101)
            self.assertIn(canonical(case["expected"]),[canonical(v) for v in opts.values()])
            if access!="allowed":
                self.assertEqual(rows,[])
                self.assertTrue(all(v["value"] is None and not v["evidence"] for v in opts.values()))
                for mode in ("raw","structured","coarse"):
                    rendered=prompt(case,mode,access,rows,opts)
                    self.assertFalse(any(e["id"] in rendered for e in case["events"]))
    def test_wrong_source_and_type_not_exact(self):
        from benchmarks.model_memory.evaluate import answer
        self.assertNotEqual(canonical(answer("known",True,["a"])),canonical(answer("known",1,["a"])))
        self.assertNotEqual(canonical(answer("known",True,["a"])),canonical(answer("known",True,["b"])))
