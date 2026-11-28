"""Every kind of call in a zip, judged and sorted into the four parts a brief lists. Made-up counts."""

import unittest

from sazips import kinds, months, rules

FIRST, MONTH = "2023-01", "2026-10"


def flat(count, last=None, this=None):
    series = {m: count for m in months.span(FIRST, MONTH)}
    series["2026-09"] = count if last is None else last
    series[MONTH] = count if this is None else this
    return series


TYPES = {
    ("78201", "Disturbance"): flat(200),                    # large and inside its range
    ("78201", "Welfare Check"): flat(100, this=160),        # large and above its range this month
    ("78201", "Burglary Alarm"): flat(60, last=20, this=20),  # large and unusually low
    ("78201", "Fight"): flat(0, this=20),                   # small, and no luck could do this
    ("78201", "Prowler"): flat(2, this=3),                  # small, and luck could
    ("78201", "Shoplifting"): flat(10),                     # small and inside its range
    ("78201", "Patrol By"): flat(80),                       # officers start it
    ("78201", "Traffic Stop"): flat(3, this=40),            # officers start it, and it jumped
    ("78201", "Crime Plan"): flat(4),                       # officers start it, and it is too small to judge
    ("78201", "Forgery"): flat(0),                          # no call in the 14 months shown
    ("78202", "Disturbance"): flat(500, this=900),          # another zip
}


class TheFourParts(unittest.TestCase):
    def setUp(self):
        self.listed = kinds.judge(TYPES, "78201", MONTH, FIRST, by_officers={"Patrol By", "Traffic Stop"})

    def names(self, part):
        return [(kind.name, kind.verdict.status) for kind in part]

    def test_called_out_kinds_come_first_the_unusual_ahead_of_the_furthest_out(self):
        # Fight is the furthest from its average, on one month. Burglary Alarm is unusually low, on two, and comes first:
        # the rule calls two months unusual and one month not (decided November 27, 2026).
        fight, alarm, welfare = (next(kind.verdict for kind in self.listed.outside if kind.name == name) for name in ("Fight", "Burglary Alarm", "Welfare Check"))
        self.assertGreater(fight.departure, alarm.departure)
        self.assertGreater(fight.departure, welfare.departure)
        self.assertEqual(self.names(self.listed.outside),
                         [("Burglary Alarm", rules.LOW), ("Fight", rules.ABOVE), ("Welfare Check", rules.ABOVE)])
        self.assertEqual(sorted([fight, alarm, welfare], key=kinds.called_out), [alarm, fight, welfare])

    def test_a_small_kind_is_called_out_only_past_what_luck_could_do(self):
        self.assertIn(("Fight", rules.ABOVE), self.names(self.listed.outside))
        self.assertEqual(self.names(self.listed.few)[:1] + self.names(self.listed.few)[2:], [("Shoplifting", rules.FEW), ("Prowler", rules.FEW)])

    def test_kinds_inside_their_range(self):
        self.assertEqual(self.names(self.listed.inside), [("Disturbance", rules.INSIDE)])

    def test_kinds_officers_start_are_listed_apart_when_they_can_be_judged(self):
        self.assertEqual(self.names(self.listed.officers), [("Patrol By", rules.INSIDE), ("Traffic Stop", rules.ABOVE)])

    def test_a_kind_too_few_to_judge_is_listed_as_that_whoever_starts_it(self):
        # Under "Started by officers" a row with no label reads as inside its range, and nothing is said of this one.
        self.assertEqual(self.names(self.listed.few), [("Shoplifting", rules.FEW), ("Crime Plan", rules.FEW), ("Prowler", rules.FEW)])   # most calls first

    def test_the_sentence_is_drawn_from_the_kinds_people_start(self):
        self.assertEqual([kind.name for kind in self.listed.judged], ["Burglary Alarm", "Fight", "Welfare Check", "Disturbance"])

    def test_a_kind_with_no_call_to_show_is_left_out(self):
        everything = self.listed.outside + self.listed.inside + self.listed.officers + self.listed.few
        self.assertNotIn("Forgery", [kind.name for kind in everything])
        self.assertEqual(len(everything), 9)

    def test_another_zips_kinds_are_not_mixed_in(self):
        self.assertEqual(self.names(kinds.judge(TYPES, "78202", MONTH, FIRST).outside), [("Disturbance", rules.ABOVE)])


if __name__ == "__main__":
    unittest.main()
