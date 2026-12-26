"""Tests of how book.py reads labels and notes. Run in this folder: python3 -m unittest"""
import unittest

from book import correct, doubts_of, numbers_of, sentence, short


def row(fig, number, years, qty="1"):
    return {"fig": fig, "number": number, "years": years, "qty": qty}


class Labels(unittest.TestCase):
    def test_one_label_can_stand_for_several_numbers(self):
        self.assertEqual(numbers_of("12"), ["12"])
        self.assertEqual(numbers_of("(4b)"), ["4b"])
        self.assertEqual(numbers_of("27/29"), ["27", "28", "29"])
        self.assertEqual(numbers_of("4, 5, 6 y 7"), ["4", "5", "6", "7"])

    def test_a_run_of_numbers_gets_a_short_label(self):
        self.assertEqual(short("4, 5, 6 y 7", ["4", "5", "6", "7"]), "4-7")
        self.assertEqual(short("4b", ["4b"]), "4b")

    def test_titles_get_their_accents_back(self):
        self.assertEqual(sentence("TAPA DE CILINDROS, VALVULAS"), "Tapa de cilindros, válvulas")
        self.assertEqual(sentence("MOTOR (IDENTIFICADO D42F-11001-AA/AB)"), "Motor (identificado D42F-11001-AA/AB)")


class Doubts(unittest.TestCase):
    def doubts(self, note, *rows):
        return doubts_of({"rows": list(rows), "unclear": [note] if note else []})

    def test_a_note_goes_to_the_line_it_quotes(self):
        note = "fig 20: Month digit in years '74/2-81' is slightly smudged (could be 2 or 3)"
        rows = row("20", "74BR-17698-B", "74/2-81"), row("20", "81BR-17684-A", "81/")
        self.assertEqual(self.doubts(note, *rows), {0: "Month digit in years '74/2-81' is slightly smudged (could be 2 or 3)"})

    def test_a_note_can_count_the_rows(self):
        rows = row("9", "BAD1DZ-10323-A", "74/"), row("9", "83BR-10323-A", "83/")
        self.assertEqual(self.doubts("Fig 9 second row CANT. ('1') is smudged.", *rows), {1: "Quantity ('1') is smudged"})

    def test_what_was_only_written_down_is_no_doubt(self):
        self.assertEqual(self.doubts("Fig 5 number in Fig. N° column is faded; confirmed as '5' from sequence.", row("5", "74BR-6A886-A", "74/")), {})

    def test_every_unread_character_is_one(self):
        self.assertEqual(self.doubts("", row("1", "71B?-T111A20-AA", "74/"), row("2", "74BR-1-A", "74/")), {0: "Some characters could not be read"})

    def test_what_was_corrected_is_told(self):
        faded, clear = row("13", "71B?-T111A20-AA", "74/"), row("13", "71BG-T111A21-AA", "74/")
        correct(22, faded)
        self.assertEqual(faded["number"], "71BG-T111A20-AA")
        note = "fig 13, first row: last prefix letter is faded"
        self.assertEqual(self.doubts(note, faded, clear), {0: "Faded on the scan; completed from the number for the left side"})


if __name__ == "__main__":
    unittest.main()
