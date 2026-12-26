"""Tests for fits.py, with lines as they stand in the catalogue. Run them in this folder: python3 -m unittest"""
import json
import unittest
from pathlib import Path

from fits import DEPENDS, FOREVER, NO, YES, judge, months_covered, read_years, years_in_words

CAR = json.loads((Path(__file__).parent.parent / "docs/car.json").read_text()) | {"month": None}
JANUARY, DECEMBER = 0, 11


def month(year, month):
    return year * 12 + month


def row(number, years, variant="", model="", part=""):
    return {"number": number, "years": years, "variant": variant, "model": model, "part": part}


class Years(unittest.TestCase):
    def test_periods(self):
        self.assertEqual(read_years("74/80"), [(month(74, JANUARY), month(80, DECEMBER))])
        self.assertEqual(read_years("82/"), [(month(82, JANUARY), FOREVER)])
        self.assertEqual(read_years("81"), [(month(81, JANUARY), month(81, DECEMBER))])

    def test_months_stand_before_their_year(self):
        self.assertEqual(read_years("79/3-83"), [(month(79, JANUARY), month(83, 2))])
        self.assertEqual(read_years("11-74/76"), [(month(74, 10), month(76, DECEMBER))])

    def test_two_periods(self):  # page 48, figure 19
        self.assertEqual(read_years("74/8-76, 79/"), [(month(74, JANUARY), month(76, 7)), (month(79, JANUARY), FOREVER)])

    def test_misprints(self):  # page 48, figure 18, and page 130, figure 24
        self.assertEqual(read_years("81-9-81"), read_years("81/9-81"))
        self.assertEqual(read_years("74/10-75/"), read_years("74/10-75"))

    def test_nonsense(self):
        for years in ("", "/", "74/11", "80/13-81", "83/82", "●"):
            with self.subTest(years), self.assertRaises(ValueError):
                read_years(years)

    def test_months_of_the_car(self):
        self.assertEqual(len(months_covered("82/", CAR)), 12)
        self.assertEqual(len(months_covered("83", CAR)), 12)
        self.assertEqual(len(months_covered("79/3-83", CAR)), 3)
        self.assertEqual(months_covered("74/82", CAR), set())
        self.assertEqual(len(months_covered("82/3-83", CAR | {"month": 2})), 1)
        self.assertEqual(months_covered("82/3-83", CAR | {"month": 4}), set())

    def test_digits_nobody_could_read(self):
        self.assertEqual(months_covered("75/8-7?", CAR), set())  # 1975 or 1979, it ends too early: page 72, figure 1
        self.assertEqual(len(months_covered("?2/", CAR)), 12)  # the car is from 1974 on, so 1982: page 241, figure 5
        self.assertIsNone(months_covered("8?/", CAR))
        self.assertIsNone(months_covered("80/8-?", CAR))

    def test_in_words(self):
        words = {"74/80": "1974 – 1980", "82/": "1982 on", "81": "1981", "81/3-83": "1981 – Mar 1983", "83/3-83": "Jan – Mar 1983",
                 "11-74/76": "Nov 1974 – 1976", "74/8-76, 79/": "1974 – Aug 1976, 1979 on", "81/81": "1981", "74/11": "74/11"}
        for years, expected in words.items():
            self.assertEqual(years_in_words(years), expected)


class Lines(unittest.TestCase):
    def check(self, expected, rows, car=CAR, **more):
        """`expected` has the verdict on each row, with the reason where that matters."""
        for row, want, got in zip(rows, expected, judge(rows, car, **more), strict=True):
            with self.subTest(row["number"], got=got):
                self.assertEqual(got if isinstance(want, tuple) else got[0], want)

    def test_years(self):  # page 157, figure 9: the front brake pads
        self.check([(NO, "Until 1980"), (NO, "Only in 1981"), (YES, "")], [
            row("R-PF-4", "74/80"), row("R-PF-5", "81"), row("R-PF-6", "82/")])

    def test_model(self):  # page 73, figure 25
        self.check([(NO, "For the four-door saloon"), YES], [
            row("76BB-F22152-AC", "81/", "Der.", "2"), row("76BB-T22152-AB", "81/", "Der.", "4")])
        self.check([YES, YES], [row("76BB-8K141-AC", "81/", "", "2-4"), row("E-620012-S", "74/")])

    def test_years_in_the_title(self):  # page 35, figure 16: page 37 has another one for 1981 and later
        self.check([(NO, "This page is for cars until 1980")], [row("P71BG-16K761-AA", "74/", "Der.")], title="PISO 74/80")
        self.check([YES], [row("83BR-C42602-A06", "83/")], title='BANDAS DECORATIVAS TAUNUS GT "SP" - 83/')

    def test_rear_doors(self):  # page 77, figure 22, and page 199, figure 27: no model is printed there
        ashtray, cable = [row("78BR-F30702-A", "74/")], [row("80BR-13B721-A", "81/", part="Cable iluminador cortesía puertas tras.")]
        self.check([(NO, "For the four-door saloon")], ashtray, title="PUERTAS TRASERAS Y PIEZAS RELACIONADAS")
        self.check([(NO, "For the four-door saloon")], cable)
        self.check([YES], cable, CAR | {"model": 2})

    def test_change_in_the_middle_of_the_year(self):  # page 44, figure 1: the windscreen
        rows = [row("82BR-C03100-A", "83/3-83", "tonalizado", "4"), row("83BR-C03100-A", "83/", "tonalizado", "4")]
        self.check([(DEPENDS, "Until March 1983"), (DEPENDS, "From April 1983")], rows)
        self.check([YES, NO], rows, CAR | {"month": 3})
        self.check([NO, YES], rows, CAR | {"month": 4})

    def test_a_new_part_without_a_mid_year_change(self):  # page 262, figure 1: the fuel pump
        self.check([NO, YES], [row("80BR-9350-A", "81"), row("82BR-9350-A", "82/")])

    def test_the_change_is_per_side(self):  # page 26, figure 3
        self.check([DEPENDS, DEPENDS, YES], [
            row("P80BR-8K150-A", "81/3-83", "Der."), row("P82BR-8K150-A", "83/", "Der."), row("X", "83/", "Izq.")])

    def test_engine(self):  # page 249, figures 21 and 25, and page 243, figure 10
        self.check([YES, (NO, "The GT SP has its own: 81BR-6582-B"), (NO, "For the 2.0 engine")], [
            row("81BR-6582-B", "82/", '2.3 "SP"'), row("82BR-6582-A", "82/", "2.3"), row("82BR-6582-B", "82/", "2.0")])
        self.check([YES], [row("D7FZ-6200-A", "74/", "2.3")])
        self.check([NO], [row("75BR-9510-A", "82/")], title="CARBURADOR Y COMPONENTES - MOTOR 2.0")

    def test_numbers_that_are_not_engines(self):
        self.check([YES, YES], [row("E-820011-S", "74/", part="Tuerca M14 x 2.0"), row("T-870029", "79/", "Estándar 2.35")])

    def test_the_general_line_is_for_the_other_cars(self):  # page 248, figure 1: the camshaft
        self.check([NO, YES], [row("D4FZ-6250-A", "74/"), row("78BR-6250-A", "79/", '2.3 "SP"')])

    def test_an_extra_part_does_not_replace_the_general_one(self):  # page 199, figure 33
        self.check([YES, YES], [
            row("74BR-14526-A", "74/", "16 AMP."), row("74BR-14526-A", "83/", '16 AMP., GT "SP"; uso en relevador proyectores')])

    def test_trim(self):  # page 69, figure 43: the door trim, for which the SP stops having its own in 1983
        self.check([NO, DEPENDS, (NO, "For the Ghia"), DEPENDS], [
            row("81BR-C23942-C06", "82/3-83", "negro, GT, Der."), row("81BR-C23942-D06", "82/3-83", 'negro, GT "SP", Der.'),
            row("83BR-F23943-B06G", "83/", "negro, GHIA, Der."), row("83BR-C23943-C06G", "83/", "negro, GT, Der.")])

    def test_gt_without_the_sp(self):  # page 38, figure 38, and page 66, figure 30
        self.check([(NO, "For the Ghia and plain GT")], [row("79BB-16A038-AAFA", "81/", "Der.", part="Moldura guardabarro del. - GHIA-GT (std)")])
        self.check([(YES, "Listed for the GT; the SP is not named")], [row("80BB-17682-EA", "82/", "GHIA-GT, Der.")])

    def test_gearbox(self):  # page 61, figure 30: the speedometer cable
        self.check([(NO, "The five-speed gearbox has its own: 83BR-17260-A"), (NO, "For the automatic gearbox"), YES], [
            row("74BR-17260-A", "74/", "Uso con C/M"), row("78BR-17260-A", "78/", "Uso con C/A"), row("83BR-17260-A", "83/", "Uso con C/M (5 veloc.)")])
        self.check([YES], [row("X", "74/", "Uso con C/A y C/M")])
        self.check([NO], [row("X", "81/")], title="CAJA MANUAL DE 4 VELOCIDADES")
        self.check([YES], [row("X", "83/")], title="CAJA MANUAL DE 5 VELOCIDADES")
        self.check([NO], [row("X", "78/")], title="PALANCA DE CAMBIOS - CAJA AUTOMATICA")

    def test_equipment(self):  # page 168, figure 1: the radiator, and page 230, figure 29
        self.check([NO, DEPENDS, (NO, "For cars without air conditioning")], [
            row("80BR-8005-A", "81/3-83", "Con y sin A/A - Uso con C/A"), row("80BR-8005-B", "81/3-83", "Con A/A - Uso con C/M"),
            row("80BR-8005-C", "81/3-83", "Sin A/A - Uso con C/M")])
        self.check([NO, YES], [row("R-JC-550-L", "81/", "Uso sin D/P"), row("R-JC-555-L", "82/", "Uso con D/P")])

    def test_marks_on_a_larger_part(self):  # page 187, figure 3, page 184, figure 19, and page 157, figure 8
        known = {"81BR-3N503-A": YES, "82BR-3N503-A": YES, "77BR-2010-A": NO, "77BR-2011-A": NO}
        self.check([(DEPENDS, "Only if the steering gear is marked 81BR-3N503-A"), DEPENDS], [
            row("80BB-3A717-AA", "82/", "Para caja 81BR-3N503-A"), row("82BR-3A717-A", "83/", "Para caja 82BR-3N503-A")], known=known)
        self.check([(NO, "For the manual steering gear")], [row("71AB-3K658-A1A", "79/", "Para caja 79BR-3503-A")], known=known)
        self.check([NO], [row("74BR-2B107-A", "74/", 'Usar con calibre 77BR-2010/11-A Grabado "BENDIX"')], known=known)

    def test_sizes(self):  # page 243, figure 2, and page 124, figure 9
        self.check([YES, (DEPENDS, "Only if the engine was machined to this size")], [
            row("74BR-6333-A", "74/", "STD"), row("74BR-6333-D", "74/", "0,25")])
        self.check([NO, YES], [row("74BR-5482-E", "74/", "D.E. 16 mm"), row("78BR-5482-A", "79/", 'D.E. 18 mm - 2.3 "SP"')])

    def test_colour(self):  # page 66, figure 36, and page 70: this car is black inside
        self.check([(NO, "In blue; this car is black inside"), YES], [
            row("81BR-F24180-A02A", "82/", "azul, GHIA-GT, Der."), row("81BR-F24180-A06G", "82/", "negro, GHIA-GT, Der.")])


if __name__ == "__main__":
    unittest.main()
