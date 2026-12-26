"""Tests for manual.py, with values as they stand in the book. Run in this folder: python3 -m unittest"""
import unittest

from manual import amounts, conversion_of, converted, dashes, phrase, scope, tasks_of, values_of, with_newtons, without_remarks


def spec(what, value, unit, engine="2.0, 2.3"):
    return {"what_en": what, "value": value, "unit": unit, "applies_to": engine}


def shown(page, *specs):
    """The values of a page as the website shows them: the name, what is printed, and what is converted."""
    return [(value["name"], [phrase(*amount) for amount in value["amounts"]], conversion_of(value)) for value in values_of({"page": page, "specs": list(specs)})]


class Wording(unittest.TestCase):
    def test_a_value_as_it_is_read_out(self):
        self.assertEqual(phrase("11.5-12.43", "kgm"), "11.5–12.43 kgm")
        self.assertEqual(phrase("8.705 max", "mm"), "at most 8.705 mm")
        self.assertEqual(phrase("15.1 at 3000 rpm", "kgm"), "15.1 kgm at 3000 rpm")
        self.assertEqual(phrase("0.038 per 25.4 mm (1 in)", "mm"), "0.038 mm per 25.4 mm (1 in)")
        self.assertEqual(phrase("10 ± 2", "° before TDC"), "10 ± 2° before TDC")
        self.assertEqual(phrase("0.51 (0.020 in), 0.76 (0.030 in)", "mm"), "0.51 mm (0.020 in), 0.76 mm (0.030 in)")

    def test_only_ranges_get_a_dash(self):
        self.assertEqual(dashes("74BR-6051-G, 1-3-4-2, 3-4"), "74BR-6051-G, 1-3-4-2, 3–4")

    def test_remarks_about_the_print_are_not_part_of_a_name(self):
        self.assertEqual(without_remarks("Drive pinion nut torque (continued from p. 232)"), "Drive pinion nut torque")
        self.assertEqual(without_remarks("Oil pressure sender torque (with thread sealant)"), "Oil pressure sender torque (with thread sealant)")

    def test_what_this_car_does_not_have(self):
        self.assertEqual(scope("2.0"), ("2.0 only", False))
        self.assertEqual(scope("2.3"), ("2.3 only", True))
        self.assertEqual(scope("2.0, 2.3"), ("2.0 and 2.3", True))
        self.assertEqual(scope("Galileo carburetor"), ("Galileo carburettor", False))


class Conversion(unittest.TestCase):
    def test_to_the_units_of_todays_tools(self):
        for value, unit, expected in (
            ("6.9-8.3", "kgm", "68–81 Nm"), ("5-7", "kgm", "49–69 Nm"), ("71-106", "lb-in", "8.0–12.0 Nm"), ("0.25", "kgm", "2.5 Nm"),
            ("0.25-0.38", "kg/cm²", "0.25–0.37 bar"), ("145 ± 15", "psi", "10.0 ± 1.0 bar"), ("1.125", "in", "28.58 mm"), ("3/4", "in", "19.1 mm"),
            ("15.1 at 3000 rpm", "kgm", "148 Nm at 3000 rpm"),
        ):
            self.assertEqual(converted(value, unit), expected)

    def test_nothing_is_converted_that_was_not_read(self):
        self.assertEqual(converted("1.8-2.?", "kgm"), "")
        self.assertEqual(converted("2-6.5", "kg"), "")

    def test_torques_in_the_steps(self):
        self.assertEqual(with_newtons("first to 6.9-8.3 kgm (50-60 lb-ft)."), "first to 6.9-8.3 kgm (50-60 lb-ft) {68–81 Nm}.")
        self.assertEqual(with_newtons("(printed torque '30 kgm minimum')"), "(printed torque '30 kgm minimum')")
        self.assertEqual(with_newtons("reads 2-3.5 kgm as printed"), "reads 2-3.5 kgm as printed")


class Values(unittest.TestCase):
    def test_two_lines_for_two_units_are_one_value(self):  # page 114
        name = "Cylinder head bolt torque, stage 1 (oiled bolts, sequence 1-10)"
        self.assertEqual(
            shown(114, spec(name, "6.9-8.3", "kgm"), spec(name, "50-60", "lb-ft")),
            [("Cylinder head bolt torque, stage 1 (oiled bolts, sequence 1–10)", ["6.9–8.3 kgm", "50–60 lb-ft"], "68–81 Nm")])

    def test_two_things_stay_two(self):
        self.assertEqual(len(shown(115, spec("Oil filter insert torque", "2.8-3.5", "kgm"), spec("Fuel pump bolt torque", "14-21", "lb-ft"))), 2)
        self.assertEqual(len(shown(8, spec("Bore", "89.32", "mm", "2.0"), spec("Bore", "96", "mm", "2.3"))), 2)

    def test_the_other_unit_in_brackets(self):  # page 230
        self.assertEqual(amounts("9.68-12.4 (70-90 lb-ft)", "mkg"), [("9.68-12.4", "kgm"), ("70-90", "lb-ft")])
        self.assertEqual(amounts("0.038 per 25.4 mm (1 in)", "mm"), [("0.038 per 25.4 mm (1 in)", "mm")])

    def test_no_conversion_where_the_book_has_it(self):  # page 110
        name = "Auxiliary shaft retaining plate bolt torque"
        self.assertEqual(shown(110, spec(name, "8.0-12.0", "Nm"), spec(name, "71-106", "lb-in")), [(name, ["8.0–12.0 Nm", "71–106 lb-in"], "")])

    def test_a_dangerous_misprint_is_not_shown_as_a_value(self):  # page 119: the metric figure would shear the bolt
        name = "Timing belt cover M6 bolt torque"
        page = {"page": 119, "specs": [spec(f"{name} (printed kgm — see unclear)", "43.4-63.6", "kgm"), spec(name, "71-106", "lb-in")]}
        (value,) = values_of(page)
        self.assertEqual((value["amounts"], conversion_of(value)), ([("71-106", "lb-in")], "8.0–12.0 Nm"))
        self.assertIn("would shear the bolt", value["doubt"])

    def test_unread_digits_are_told(self):
        (value,) = values_of({"page": 1, "specs": [spec("Some torque", "1.7-2.?", "kgm")]})
        self.assertEqual(value["doubt"], "Some characters can't be read")


class Procedures(unittest.TestCase):
    def test_parts_of_one_procedure_know_each_other(self):  # pages 337 and 339, with a page of pictures between them
        pages = {
            337: {"steps": [{"task_en": "Replace front brake pads (start)", "do_en": ["Pull out the pads (continued on next page)."]}]},
            338: {"steps": []},
            339: {"steps": [{"task_en": "Replace front brake pads (continued)", "do_en": ["Fit the new ones."]}]},
        }
        tasks = tasks_of(pages)
        self.assertEqual(tasks[337], [{"name": "Replace front brake pads", "steps": ["Pull out the pads."], "after": 339}])
        self.assertEqual(tasks[339], [{"name": "Replace front brake pads", "steps": ["Fit the new ones."], "before": 337}])


if __name__ == "__main__":
    unittest.main()
