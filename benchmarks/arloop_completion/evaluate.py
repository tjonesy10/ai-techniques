"""Reuse the exact X42 pinned scorer, changing only fresh cases and prompts."""
from pathlib import Path
import importlib.util,sys
import cases
sys.modules["cases"]=cases
spec=importlib.util.spec_from_file_location("x42_evaluator",Path(__file__).resolve().parents[1]/"arloop_arithmetic"/"evaluate.py")
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
if __name__=="__main__":module.main()
