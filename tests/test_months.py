import unittest

from sazips import months


class Months(unittest.TestCase):
    def test_shift_crosses_years_both_ways(self):
        self.assertEqual(months.shift("2026-10", -13), "2025-09")
        self.assertEqual(months.shift("2026-12", 1), "2027-01")
        self.assertEqual(months.shift("2026-01", -1), "2025-12")
        self.assertEqual(months.shift("2026-10", 0), "2026-10")

    def test_days_follow_the_calendar(self):
        self.assertEqual(months.days_in("2026-10"), 31)
        self.assertEqual(months.days_in("2026-09"), 30)
        self.assertEqual(months.days_in("2026-02"), 28)
        self.assertEqual(months.days_in("2024-02"), 29)

    def test_span_includes_both_ends(self):
        self.assertEqual(months.span("2025-11", "2026-02"), ["2025-11", "2025-12", "2026-01", "2026-02"])
        self.assertEqual(months.span("2026-03", "2026-02"), [])

    def test_name(self):
        self.assertEqual(months.name("2026-10"), "October 2026")


if __name__ == "__main__":
    unittest.main()
