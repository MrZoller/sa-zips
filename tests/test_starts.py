"""Which kinds of call officers mostly start themselves, on made-up counts."""

import tempfile
import unittest
from pathlib import Path

from sazips import starts


class TheRule(unittest.TestCase):
    def setUp(self):
        self.table = starts.Starts()
        self.table.add("2026-09", "Patrol By", 90, 100)
        self.table.add("2026-10", "Patrol By", 80, 100)
        self.table.add("2026-09", "Traffic Related", 40, 100)
        self.table.add("2026-10", "Traffic Related", 61, 100)
        self.table.add("2026-10", "Disturbance", 0, 500)
        self.table.add("2026-10", "Wanted Person", 5, 10)

    def test_more_than_half_over_the_months_asked_about(self):
        self.assertEqual(self.table.by_officers(["2026-09", "2026-10"]), {"Patrol By", "Traffic Related"})   # 170 and 101 of 200

    def test_the_months_are_added_together_not_judged_one_by_one(self):
        self.assertEqual(self.table.by_officers(["2026-09"]), {"Patrol By"})

    def test_exactly_half_is_not_mostly(self):
        self.assertNotIn("Wanted Person", self.table.by_officers(["2026-10"]))

    def test_more_started_by_officers_than_calls_is_refused(self):
        with self.assertRaises(ValueError):
            self.table.add("2026-10", "Fight", 3, 2)

    def test_saved_and_loaded_it_is_the_same_table(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "starts.csv"
            starts.save(self.table, path)
            lines = path.read_text().splitlines()
            self.assertEqual(starts.load(path).rows(), self.table.rows())
        self.assertEqual(lines[0], "month,type,by_officer,calls")
        self.assertIn("2026-10,Patrol By,80,100", lines)


if __name__ == "__main__":
    unittest.main()
