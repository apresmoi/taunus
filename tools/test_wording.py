"""Run in this folder: python3 -m unittest"""
import unittest

from wording import british


class British(unittest.TestCase):
    def test_words_plurals_and_capitals(self):
        self.assertEqual(british("Carburetor to intake manifold gasket"), "Carburettor to inlet manifold gasket")
        self.assertEqual(british("tie rods, bushings and wrenches"), "track rods, bushes and spanners")

    def test_only_whole_words(self):
        self.assertEqual(british("centerless grinding, ground face"), "centerless grinding, ground face")


if __name__ == "__main__":
    unittest.main()
