from fractions import Fraction
import unittest
from runtime import durable_dag as d
from runtime.calculation_dag import Hold

class TestObservation(unittest.TestCase):
    def test_observe_exact_dimension(self):
        cells={"a":d.quantity(Fraction(3,2),[1,0,0,0])}
        self.assertEqual(d.evaluate([["observe",["cell","a"]]],cells),[cells["a"]])
    def test_no_synthetic_or_dead_observation(self):
        cells={"a":d.quantity(Fraction(3,2),d.ZERO)}
        for p in ([["observe",["const",1]]],[["observe",["cell","missing"]]],
                  [["observe",["cell","a"],["const",1]]],
                  [["observe",["ref",0]]],[["observe",["cell","a"]],["add",["ref",0],["const",1]]]):
            with self.assertRaises(Hold):d.evaluate(p,cells)
