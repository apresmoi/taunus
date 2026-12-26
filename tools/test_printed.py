"""Tests for printed.py, with words as they were read on the pages. Run in this folder: python3 -m unittest"""
import unittest

from printed import places_of


def word(text, after, left, top):
    return [text, after, left, top, round(left + 0.1, 3), round(top + 0.02, 3)]


class Places(unittest.TestCase):
    def test_a_range_is_two_numbers_in_a_row(self):  # page 339: "ajustando las tuercas entre 5 a 7 kgm"
        words = [word("(fig.", "346).", 0.5, 0.1), word("5", "a", 0.1, 0.5), word("7", "kgm.", 0.16, 0.5)]
        self.assertEqual(places_of([([("5-7", "kgm")], "2.0, 2.3")], words), [[[0.1, 0.5, 0.26, 0.52]]])

    def test_each_engine_has_its_column(self):  # page 8
        words = [word("89,32", "mm", 0.4, 0.3), word("96", "mm", 0.6, 0.301)]
        values = [([("89.32", "mm")], "2.0"), ([("96", "mm")], "2.3")]
        self.assertEqual(places_of(values, words), [[[0.4, 0.3, 0.5, 0.32]], [[0.6, 0.301, 0.7, 0.321]]])
        same = [word("79,4", "mm", 0.4, 0.3), word("79,4", "mm", 0.6, 0.301)]
        self.assertEqual(places_of([([("79.4", "mm")], "2.0, 2.3")], same), [[[0.6, 0.301, 0.7, 0.321]]])

    def test_equal_values_are_in_the_order_of_their_rows(self):  # page 13: the lift of the valves
        words = [word("10,16", "mm", 0.6, 0.35), word("10,16", "mm", 0.6, 0.31)]
        intake, exhaust = places_of([([("10.16", "mm")], ""), ([("10.16", "mm")], "")], words)
        self.assertLess(intake[0][1], exhaust[0][1])

    def test_a_small_number_needs_its_unit(self):  # page 243: the thread of the spark plugs, and a figure number
        words = [word("14", "y", 0.2, 0.2), word("14", "milímetros.", 0.3, 0.4)]
        self.assertEqual(places_of([([("14", "mm")], "")], words), [[[0.3, 0.4, 0.4, 0.42]]])
        self.assertEqual(places_of([([("4", "")], "")], [word("4", "tornillos", 0.2, 0.2)]), [[]])

    def test_all_places_if_nothing_tells_them_apart(self):  # page 148: the idle speed is there twice
        words = [word("750", "rpm.", 0.1, 0.65), word("750", "rpm,", 0.6, 0.83)]
        self.assertEqual(len(places_of([([("750", "rpm")], "")], words)[0]), 2)

    def test_part_numbers_and_the_firing_order(self):
        words = [word("74BR-6051-H", "", 0.8, 0.38), word("74BR-6051-G", "", 0.8, 0.53), word("1-3-4-2-", "", 0.6, 0.33)]
        values = [([("74BR-6051-G", "")], "2.3"), ([("1-3-4-2", "")], "")]
        self.assertEqual([len(places) for places in places_of(values, words)], [1, 1])


if __name__ == "__main__":
    unittest.main()
