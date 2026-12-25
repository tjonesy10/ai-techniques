import unittest
from src.strips import parse,search,replay,sexpr,hmax

DOMAIN="""(define (domain tiny)
(:requirements :strips)
(:predicates (closed ?x) (open ?x))
(:action open :parameters (?x) :precondition (closed ?x)
 :effect (and (open ?x) (not (closed ?x)))))"""
PROBLEM="""(define (problem p) (:domain tiny) (:objects a)
(:init (closed a)) (:goal (and (open a))))"""

class StripsTest(unittest.TestCase):
    def test_exact_and_replay(self):
        _,s,g,a=parse(DOMAIN,PROBLEM)
        for mode in (False,True):
            r=search(s,g,a,mode)
            self.assertEqual(r["plan"],(("open","a"),))
            self.assertTrue(replay(s,g,a,r["plan"])["goal"])
        self.assertEqual(hmax(s,g,a),1)
        self.assertFalse(replay(s,g,a,[("open","a"),("open","a")])["valid"])

    def test_reject_unsupported(self):
        with self.assertRaises(ValueError):parse(DOMAIN.replace(":strips",":typing"),PROBLEM)
        with self.assertRaises(ValueError):parse(DOMAIN,PROBLEM.replace("(open a)","(open unknown)"))
        with self.assertRaises(ValueError):sexpr("(a) (b)")

    def test_unreachable(self):
        _,s,g,a=parse(DOMAIN,PROBLEM.replace("(closed a)","(open a)").replace("(:goal (and (open a)))","(:goal (and (closed a)))"))
        self.assertIsNone(search(s,g,a)["plan"])
        self.assertIsNone(search(s,g,a,True)["plan"])
