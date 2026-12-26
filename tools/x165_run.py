"""Reuse the frozen X160 training architecture on the new corpus and seeds."""
from . import x160_run as runner
from .x165_prepare import PIN,SEEDS
if __name__=='__main__':
    runner.FILES=PIN
    runner.SEEDS=SEEDS
    runner.main()
