"""The front page, built from the pinned counts and checked against its mockups.

The figures below are the ones on design/mockups/AlmanacFront.dc.html and
AlmanacFrontQuiet.dc.html: the words, where each range bar's band and mark
sit, and the heights of the small chart. scripts/compare_page.py goes further
and compares the built page with the mockup pixel by pixel; that needs a
browser, so it is not part of these tests.
"""

import html
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sazips import areas, counts, rules, sentences
from sazips.site import build, maps

FIXTURES = Path(__file__).parent / "fixtures"
OFFENSES_PATH = FIXTURES / "counts-2026-11-25" / "offenses.csv"
AREAS_PATH = FIXTURES / "areas-2026-11-25" / "areas.csv"
OFFENSES = counts.load(OFFENSES_PATH)
AREAS = areas.load(AREAS_PATH)
WORDS = sentences.Words.load("en")
PULLED = "2026-11-24"


def page(month):
    return build.front_context(OFFENSES, AREAS, month, PULLED, WORDS)


def bar(row):
    return (row["band_left"], row["band_width"], row["mark_left"], row["mark"])


class PatrolAreas(unittest.TestCase):
    def test_a_second_area_is_named_at_a_fifth(self):
        self.assertEqual(areas.named({"NORTH": 80, "PRUE": 20}), ["NORTH", "PRUE"])
        self.assertEqual(areas.named({"NORTH": 81, "PRUE": 19}), ["NORTH"])
        self.assertEqual(areas.named({"EAST": 40, "SOUTH": 30, "CENTRAL": 30}), ["EAST", "CENTRAL"])   # never three

    def test_the_words(self):
        self.assertEqual(WORDS.area(["PRUE"]), "Northwest patrol area")
        self.assertEqual(WORDS.area(areas.named(AREAS["78213"])), "Central and North patrol areas")
        self.assertEqual(WORDS.area(areas.named(AREAS["78209"])), "North and Downtown patrol areas")


class October2026(unittest.TestCase):
    """A month with three flags: design/mockups/AlmanacFront.dc.html."""

    @classmethod
    def setUpClass(cls):
        cls.page = page("2026-10")

    def test_the_top(self):
        self.assertEqual(self.page["edition"], "October 2026")
        self.assertEqual(self.page["headline"], "48 of 51 zip codes had a normal October. Three didn't.")
        self.assertIsNone(self.page["with_city"])
        self.assertEqual(self.page["months"][0], {"href": "../2026-10/", "selected": True, "label": "October 2026"})
        self.assertEqual(self.page["months"][-1]["label"], "February 2024")     # the first month that can be judged

    def test_the_map(self):
        self.assertEqual(self.page["map"]["alt"], "Map of San Antonio zip codes. Unusually high: 78235. Unusually low: 78216 and 78240. The other 48 are normal.")
        self.assertEqual([item["label"] for item in self.page["legend"]], ["Unusually high", "Unusually low", "Normal"])
        svg = self.page["map"]["svg"]
        # Two zips filled navy; 78235 filled red, and small enough to get a red marker beside its name as well.
        self.assertEqual((svg.count("<path"), svg.count('fill="#1E3A5F"'), svg.count('fill="#C8321A"')), (51, 2, 2))
        self.assertEqual(re.findall(r">(\d{5})</text>", svg), ["78216", "78235", "78240"])

    def test_the_rows(self):
        groups = {group["label"]: group["rows"] for group in self.page["groups"]}
        self.assertEqual(list(groups), ["Unusually high", "Unusually low", "No longer unusual"])
        rows = {row["zip"]: row for rows in groups.values() for row in rows}
        self.assertEqual({z: (row["area"], row["count"]) for z, row in rows.items()}, {
            "78235": ("South patrol area", "82"), "78216": ("North patrol area", "411"),
            "78240": ("Northwest patrol area", "247"), "78217": ("North patrol area", "240")})
        # Where the band and the mark sit, in percent, as on the mockup.
        self.assertEqual(bar(rows["78235"]), ("21.5", "39.0", "80.0", "high"))
        self.assertEqual(bar(rows["78216"]), ("60.8", "19.2", "56.4", "low"))
        self.assertEqual(bar(rows["78240"]), ("64.4", "15.6", "59.2", "low"))
        self.assertEqual(bar(rows["78217"]), ("61.5", "18.5", "63.4", ""))
        self.assertEqual(rows["78216"]["href"], "../78216/2026-10/offenses")     # a flagged zip leads to its receipt
        self.assertEqual(rows["78217"]["href"], "../78217/2026-10")              # the rest lead to the brief
        self.assertIsNone(self.page["outside"])                                  # counted, not listed, in a month with flags

    def test_the_box_leads_into_the_receipt_of_the_largest_flagged_zip(self):
        box = self.page["box"]
        self.assertEqual((box["label"], box["side"], box["href"]), ("How we know · 78216", rules.LOW, "../78216/2026-10/offenses"))
        self.assertEqual([b["height"] for b in box["bars"]], [56, 48, 54, 49, 42, 53, 50, 49, 49, 46, 47, 46, 38, 39])
        self.assertEqual([b["now"] for b in box["bars"]], [False] * 12 + [True] * 2)
        self.assertEqual(box["bars_label"], "Offenses a day in 78216 over fourteen months. The last two, September and October, are the lowest.")

    def test_the_foot(self):
        self.assertEqual(self.page["dates"][0], "Records through October 31, 2026, as pulled from the city's files on November 24, 2026.")
        self.assertEqual(str(self.page["credit"]), 'A project by <a href="https://zoller.ai">Chris Zoller</a>.')


class July2026(unittest.TestCase):
    """A month with nothing unusual: design/mockups/AlmanacFrontQuiet.dc.html."""

    @classmethod
    def setUpClass(cls):
        cls.page = page("2026-07")

    def test_the_rows(self):
        self.assertEqual([(g["label"], [r["zip"] for r in g["rows"]]) for g in self.page["groups"]], [("No longer unusual", ["78225"])])
        self.assertEqual(bar(self.page["groups"][0]["rows"][0]), ("45.2", "34.8", "56.3", ""))
        outside = self.page["outside"]
        self.assertEqual(outside["label"], "Outside its range in July")
        # Above its range first, then below, each by zip, as on the mockup.
        self.assertEqual([(r["zip"], r["area"], r["count"]) for r in outside["rows"]], [
            ("78249", "Northwest patrol area", "369"), ("78209", "North and Downtown patrol areas", "210"),
            ("78231", "Northwest patrol area", "12"), ("78240", "Northwest patrol area", "284"), ("78259", "North patrol area", "84")])

    def test_the_map_and_the_box(self):
        self.assertEqual([item["label"] for item in self.page["legend"]], ["Outside its usual range in July", "Inside"])
        self.assertEqual(self.page["map"]["svg"].count('r="4.5"'), 5)             # a dot on each zip outside its range
        box = self.page["box"]
        self.assertEqual((box["label"], box["link"], box["bars"], box["href"]), ("How we know · all 51 zips", "See all 51 zips", None, "../2026-07/zips"))


class January2026(unittest.TestCase):
    """A month when the city itself is unusually low."""

    def test_the_city_is_said_once(self):
        with mock.patch.object(build, "postmark", return_value=""):     # January's dated postmark has not been drawn
            january = page("2026-01")
        self.assertEqual(january["with_city"], "All five flagged zips were low along with the city.")
        self.assertEqual(january["box"]["label"], "How we know · 78237")           # 297 offenses, the most of the five


class TheFiles(unittest.TestCase):
    def test_october_as_html(self):
        text = build.render_front(page("2026-10"))
        said = html.unescape(re.sub(r"<[^>]+>", " ", text))
        self.assertNotIn("{{", text)
        self.assertIn('<html lang="en">', text)
        self.assertIn("48 of 51 zip codes had a normal October. Three didn't.", said)
        self.assertIn("Unusually low in September, back inside in October.", said)
        self.assertEqual(text.count('class="zip-row'), 4)
        self.assertEqual(text.count("<option"), 33)                                # February 2024 to October 2026
        self.assertNotIn("googleapis", text)                                       # nothing is fetched from a third party
        self.assertEqual(re.findall(r'<script[^>]*src="([^"]+)"', text), ["../assets/site.js"])

    def test_every_month_on_record_can_be_built(self):
        from sazips import edition, months
        # The dated postmark is drawn for each month by scripts/mkmark.py. Only two are in the repository, so it is left out here.
        with mock.patch.object(build, "postmark", return_value=""):
            for month in months.span(edition.first_judgeable(OFFENSES), OFFENSES.last):
                context = build.front_context(OFFENSES, AREAS, month, PULLED, WORDS)
                self.assertNotIn("{", context["headline"] + context["city"] + context["rest"], month)
                self.assertIn("</html>", build.render_front(context))

    def test_what_is_written(self):
        with tempfile.TemporaryDirectory() as out:
            written = build.build_front(OFFENSES_PATH, AREAS_PATH, "2026-10", PULLED, out, latest=True)
            names = sorted(str(path.relative_to(out)) for path in written)
            for name in ("2026-10/index.html", "2026-10/map.svg", "assets/site.css", "assets/site.js", "favicon.ico", "index.html"):
                self.assertIn(name, names)
            first = (Path(out) / "index.html").read_text()
            self.assertIn('href="assets/site.css"', first)                          # the first page sits at the top of the site
            self.assertIn('src="2026-10/map.svg"', first)


if __name__ == "__main__":
    unittest.main()
