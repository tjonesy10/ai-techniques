"""Exact X383 retrieval policy, two pre-registered arms only."""
from tools import x383_beam_retrieval

if __name__=="__main__":
    x383_beam_retrieval.ARMS=("flat32","density32")
    x383_beam_retrieval.main()
