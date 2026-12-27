"""Invariance checks on prompt manipulation and screening sample boundaries."""
import unittest
from unittest.mock import patch
from tools.x338_prior_commitment import prompt,ARMS
from tools.x339_real_pipeline_transfer import screen,CANDIDATES

class PriorAndPipelineControls(unittest.TestCase):
    def test_prior_intervention_only_changes_prior_answer(self):
        case={"a":{"question":"Earlier question","answer":True},"b":{"passage":"Source passage","question":"Target question","answer":False}}
        opts=("YES","NO","UNKNOWN","CONTRADICTORY")
        prompts=[prompt(case,arm,opts) for arm in ARMS]
        self.assertEqual(prompts[0].replace("NOT RECORDED","YES"),prompts[1])
        self.assertEqual(prompts[0].replace("NOT RECORDED","NO"),prompts[2])
        self.assertEqual(prompts,[prompt({**case,"b":{**case["b"],"answer":True}},arm,opts) for arm in ARMS])
    def test_screen_uses_only_train_subset(self):
        t={"train":[{"text":str(i),"label":str(i//16)} for i in range(128)],"dev":[{"text":"DEV","label":"DEV"}],"hidden":[{"text":"HIDDEN","label":"HIDDEN"}],"witness":[{"text":"WITNESS","label":"WITNESS"}]}
        with patch("tools.x339_real_pipeline_transfer.fit",side_effect=lambda c,rows: tuple(r["text"] for r in rows)) as f,patch("tools.x339_real_pipeline_transfer.correct",side_effect=lambda model,rows: len(rows)) as s:
            picked,ranks=screen(t)
            self.assertEqual(len(picked),2);self.assertEqual(len(ranks),len(CANDIDATES))
            self.assertEqual(f.call_count,8);self.assertEqual(s.call_count,8)
            expected=[str(16*i+j) for i in range(8) for j in range(3)]
            for call in f.call_args_list:self.assertEqual([r["text"] for r in call.args[1]],expected)
            for call in s.call_args_list:self.assertEqual([r["text"] for r in call.args[1]],[str(16*i+3) for i in range(8)])
