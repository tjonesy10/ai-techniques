import unittest
from tools.x268_patchworld_maze import parse,parse_alt
class TestMazeParser(unittest.TestCase):
    def test_two_parsers(self):
        prefix="The goal is at position 7, 5. Your current position is at position 3, 9. "
        for end,w in [("There are walls to your right, above you.",{"right","up"}),("There is a wall below you.",{"down"}),("There are no walls near you.",set())]:
            self.assertEqual(parse(prefix+end),((7,5),(3,9),w))
            self.assertEqual(parse(prefix+end),parse_alt(prefix+end))
        self.assertIsNone(parse("Success\n"))
        self.assertIsNone(parse_alt("Success\n"))
        with self.assertRaises(ValueError):parse("Unknown")
