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

from sazips import areas, counts, coverage, edition, rules, sentences
from sazips.site import build, maps

FIXTURES = Path(__file__).parent / "fixtures"
OFFENSES_PATH = FIXTURES / "counts-2026-11-25" / "offenses.csv"
AREAS_PATH = FIXTURES / "areas-2026-11-25" / "areas.csv"
TYPES_PATH = FIXTURES / "types-2026-11-25" / "worked-examples.csv"
REPORTS_PATH = FIXTURES / "reports-2026-11-25" / "reports.csv"
OFFENSES = counts.load(OFFENSES_PATH)
AREAS = areas.load(AREAS_PATH)
WORDS = sentences.Words.load("en")
TYPES = counts.load_types(TYPES_PATH, "offenses")
REPORTS = counts.load_reports(REPORTS_PATH)
PULLED = "2026-11-24"


def shown(text: str) -> str:
    """A front page as a reader meets it: without the zip box's answers, which the page holds unshown until a reader
    types a zip that has no brief (tests/test_zip_box.py). One of them links the list of every zip."""
    return re.sub(r"<template\b.*?</template>\n?", "", text, flags=re.S)


def receipt(zip_code, month="2026-10"):
    return build.receipt_context(OFFENSES, AREAS, TYPES, REPORTS, zip_code, month, PULLED, WORDS)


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
        self.assertEqual([item["label"] for item in self.page["legend"]], ["Unusually high", "Unusually low", "Normal", "Too few to judge"])
        svg = self.page["map"]["svg"]
        # Two zips filled navy; 78235 filled red, and small enough to get a red marker beside its name as well.
        self.assertEqual((svg.count("<path"), svg.count('fill="#1E3A5F"'), svg.count('fill="#C8321A"')), (61, 2, 2))
        self.assertEqual(re.findall(r">(\d{5})</text>", svg), ["78216", "78235", "78240"])

    def test_a_zip_too_few_to_judge_is_outlined_on_the_map_and_the_legend_says_so(self):
        # The map had holes where a zip with a brief was left off: 78234, for one, in the middle of the city. The
        # owner asked what they were on December 1, 2026. Every zip with a brief is drawn now, and one the month does
        # not judge is the color of the page inside its outline.
        shapes, svg = maps.load_shapes(), self.page["map"]["svg"]
        self.assertEqual(sorted(shapes["zips"]), sorted(coverage.load()))                    # every zip with a brief, and no other
        ed = edition.build(OFFENSES, "2026-10")
        few = sorted(set(shapes["zips"]) - set(ed.judged))
        self.assertEqual(few, ["78234", "78236", "78239", "78243", "78255", "78260", "78261", "78263", "78264", "78266"])
        fills = re.findall(r'<path d="([^"]+)" fill="(#[0-9A-F]{6})"', svg)
        self.assertEqual([fill for _, fill in fills].count(maps.PAPER), 10)
        self.assertEqual({path for path, fill in fills if fill == maps.PAPER}, {shapes["zips"][z]["path"] for z in few})
        self.assertEqual([fill for _, fill in fills[:10]], [maps.PAPER] * 10)                # drawn first, under their neighbors' outlines
        self.assertIn(fills[-1][1], maps.COLORS.values())                                    # and a flagged zip is still drawn last
        self.assertEqual(self.page["legend"][-1], {"swatch": "few", "label": "Too few to judge"})
        self.assertIn(".swatch.few { background: var(--paper); border: 1px solid var(--ink); }", (build.HERE / "static" / "site.css").read_text())

    def test_the_map_keeps_the_frame_of_the_zips_usually_judged(self):
        # The ten others are large and mostly outside San Antonio. Framing the map to hold them whole would shrink the
        # city by a quarter, so the frame stays the 51's and a zip past its edge is cut there. The owner chose that.
        shapes = maps.load_shapes()
        self.assertEqual((shapes["width"], shapes["height"]), (318, 282))
        self.assertEqual(shapes["frame"], sorted(edition.build(OFFENSES, "2026-10").judged))     # the 51 judged in October 2026
        spans = {}
        for zip_code, shape in shapes["zips"].items():
            numbers = [float(n) for n in re.findall(r"-?\d+\.?\d*", shape["path"])]
            spans[zip_code] = (min(numbers[0::2]), max(numbers[0::2]), min(numbers[1::2]), max(numbers[1::2]))
        inside = lambda box: box[0] >= 0 and box[1] <= shapes["width"] and box[2] >= 0 and box[3] <= shapes["height"]
        judged = edition.build(OFFENSES, "2026-10").judged
        self.assertTrue(all(inside(spans[z]) for z in judged))
        self.assertEqual(sorted(z for z in spans if not inside(spans[z])), ["78260", "78261", "78264", "78266"])

    def test_a_small_flagged_zip_gets_a_circle_when_high_and_a_square_when_low(self):
        # High is a circle and low is a square everywhere, so a flag never rests on its color alone. The marker beside a
        # small zip's name had been a circle either way, and four editions had drawn a navy one: January 2026 for 78215.
        then = build.front_context(OFFENSES, AREAS, "2026-01", PULLED, WORDS)["map"]["svg"]
        self.assertEqual(edition.build(OFFENSES, "2026-01").zips["78215"].status, rules.LOW)
        self.assertIn(f'<rect x="{round(maps.load_shapes()["zips"]["78215"]["x"] - 6.75, 2)}"', then)
        self.assertNotIn(f'<circle cx="{maps.load_shapes()["zips"]["78215"]["x"]}"', then)
        shapes = maps.load_shapes()
        self.assertLess(shapes["zips"]["78205"]["area"], maps.SMALL)
        high, low = maps.front_map({"78205": rules.HIGH}), maps.front_map({"78205": rules.LOW})
        self.assertEqual((high.count("<circle"), high.count("<rect")), (1, 0))
        self.assertEqual((low.count("<circle"), low.count("<rect")), (0, 1))
        self.assertIn(f'width="13.5" height="13.5" fill="{maps.COLORS[rules.LOW]}"', low)
        self.assertIn(f'r="7.5" fill="{maps.COLORS[rules.HIGH]}"', high)
        big = maps.front_map({"78216": rules.LOW})                 # a zip with room for its name gets no marker
        self.assertEqual((big.count("<circle"), big.count("<rect")), (0, 0))

    def test_a_small_zip_judged_in_one_month_is_filled_that_month(self):
        # 78255 is too few to judge in most months and was judged in July 2024: that month it is drawn as the judged zips are.
        then = build.front_context(OFFENSES, AREAS, "2024-07", PULLED, WORDS)
        shape = maps.load_shapes()["zips"]["78255"]["path"]
        self.assertIn("78255", edition.build(OFFENSES, "2024-07").judged)
        self.assertIn(f'<path d="{shape}" fill="{maps.FILL}"', then["map"]["svg"])
        self.assertIn(f'<path d="{shape}" fill="{maps.PAPER}"', self.page["map"]["svg"])
        self.assertEqual(then["map"]["svg"].count(f'fill="{maps.PAPER}"'), 9)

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

    def test_a_month_with_a_flag_links_the_list_of_every_zip_under_everything_else(self):
        # Its box opens a receipt, so without this no page of a month with a flag would link that month's list.
        # Decided December 2, 2026, by the owner. The words are the ones the box uses in a month with no flag.
        self.assertEqual(self.page["all_zips"], {"href": "../2026-10/zips", "label": "See all 51 zips"})
        text = build.render_front(self.page)
        closing = text[text.index(">Everything else<"):text.index("<footer")]
        self.assertEqual(re.findall(r'<a class="text-link start" href="([^"]+)">([^<]+)</a>', closing), [("../2026-10/zips", "See all 51 zips")])
        self.assertLess(closing.index("Pick a zip to see its full brief."), closing.index("See all 51 zips"))    # the section's last line
        self.assertEqual(shown(text).count("/zips\""), 1)                         # and the page links the list once

    def test_the_foot(self):
        self.assertEqual(self.page["dates"][0], "Records through October 31, 2026, as pulled from the city's files on November 24, 2026.")
        self.assertEqual(str(self.page["credit"]), 'A project by <a href="../about">Chris Zoller</a>.')      # the About page says who he is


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
        self.assertEqual([item["label"] for item in self.page["legend"]], ["Outside its usual range in July", "Inside", "Too few to judge"])
        self.assertEqual(self.page["map"]["svg"].count('r="4.5"'), 5)             # a dot on each zip outside its range
        box = self.page["box"]
        self.assertEqual((box["label"], box["link"], box["bars"], box["href"]), ("How we know · all 51 zips", "See all 51 zips", None, "../2026-07/zips"))
        # The box is this month's link to the list, so "Everything else" does not carry a second one.
        self.assertIsNone(self.page["all_zips"])
        text = build.render_front(self.page)
        self.assertEqual((text.count("See all 51 zips"), shown(text).count("/zips\"")), (1, 1))


class January2026(unittest.TestCase):
    """A month when the city itself is unusually low."""

    def test_the_city_is_said_once(self):
        with mock.patch.object(build, "postmark", return_value=""):     # January's dated postmark has not been drawn
            january = page("2026-01")
        self.assertEqual(january["with_city"], "All five flagged zips were low along with the city.")
        self.assertEqual(january["box"]["label"], "How we know · 78237")           # 297 offenses, the most of the five


class Receipt78216(unittest.TestCase):
    """The receipt of a zip that is unusually low: design/mockups/AlmanacReceipt.dc.html."""

    @classmethod
    def setUpClass(cls):
        cls.page = receipt("78216")

    def test_the_claim(self):
        self.assertEqual(self.page["side"], rules.LOW)
        self.assertEqual(self.page["headline"], "78216 had 411 offenses reported in October. Its usual range is 443 to 583.")
        self.assertEqual(self.page["last"], "September was below its range too, with 387 against a usual 429 to 565.")
        self.assertEqual(self.page["close"], "../../../2026-10/")

    def test_the_chart(self):
        chart = self.page["chart"]
        self.assertEqual([b["height"] for b in chart["bars"]], [110, 93, 105, 96, 83, 103, 99, 96, 97, 90, 93, 91, 75, 77])
        self.assertEqual((chart["band_bottom"], chart["band_height"]), (83, 27))       # the dashed lines: 14.3 to 18.8 a day
        self.assertEqual((chart["first"], chart["last"]), ("Sep 2025", "Oct 2026"))
        self.assertEqual(chart["alt"], "Offenses reported a day in 78216, each month from September 2025 to October 2026. The first twelve "
                                       "months ranged from 14.3 to 18.8 a day. September 2026 was 12.9 and October 2026 was 13.3.")

    def test_the_numbers(self):
        self.assertEqual(self.page["table"]["label"], "The 12 months before, September 2025 to August 2026, in offenses a day")
        self.assertEqual([(c["month"], c["rate"]) for c in self.page["table"]["cells"]], [
            ("Sep", "18.8"), ("Oct", "16.0"), ("Nov", "18.0"), ("Dec", "16.4"), ("Jan", "14.3"), ("Feb", "17.7"),
            ("Mar", "16.9"), ("Apr", "16.4"), ("May", "16.6"), ("Jun", "15.4"), ("Jul", "15.9"), ("Aug", "15.5")])
        self.assertEqual(self.page["months"], [{"month": "September 2026", "rate": "12.9", "count": "387 offenses"},
                                               {"month": "October 2026", "rate": "13.3", "count": "411 offenses"}])
        self.assertEqual(self.page["why"], [
            "September and October were each lower than every one of the 12 months before them, and each was well below those months' "
            "average of 16.5 a day. A flag needs all of that, two months running.",
            "They are also this zip's two lowest months since the city's records begin, in January 2023."])

    def test_what_drove_it(self):
        types = self.page["types"]
        # Every type that averages 30 or more a month here, the largest part of the drop first.
        self.assertEqual([(r["name"], r["usual"], r["count"]) for r in types["rows"]], [
            ("Theft", "usual 179 to 240", "147"), ("Vandalism", "usual 49 to 71", "42"), ("Drugs", "usual 21 to 54", "23"),
            ("Vehicle theft", "usual 23 to 55", "29"), ("Assault", "usual 70 to 88", "90")])
        self.assertEqual(types["said"], "Most of the drop is theft. Theft and vandalism were below their usual range in October. "
                                        "Both were below their usual range in September as well. Assault went the other way in October, above its usual range.")
        self.assertEqual(types["listed"], "Types that average 30 or more a month here are listed. "
                                          "A smaller type is listed only when its change is more than luck could explain.")

    def test_counted_source_and_what_to_keep_in_mind(self):
        self.assertEqual(self.page["counted"], [
            "Offenses reported to San Antonio police, located in zip 78216, dated September 1 to October 31, 2026. Every offense type the city publishes.",
            "Months are compared per day, because some are longer than others. October's 411 offenses came from 379 reports, since one report can list several."])
        source = self.page["source"]
        self.assertEqual(source["open"], "Open these 798 records at the city")
        self.assertTrue(source["records"].endswith("WHERE%20%22Zip_Code%22%3D%2778216%27%20AND%20%22Report_Date%22%3E%3D%272026-09-01%27%20AND%20%22Report_Date%22%3C%272026-11-01%27"))
        self.assertEqual(self.page["mind"][:2], ["Fewer reports can mean less crime or less reporting. These figures cannot tell which.",
                                                 "78216 holds the airport and a large mall, so its counts reflect visitors as much as residents."])
        self.assertEqual(self.page["computed"], "Computed November 24, 2026. Independent, not affiliated with the City of San Antonio.")

    def test_look_further(self):
        look = self.page["look"]
        self.assertTrue(look["who"].startswith("78216's records fall mostly in the North patrol area."))
        self.assertEqual(look["saffe"], [{"href": "https://www.sa.gov/Directory/Departments/SAPD/About/Substations/North", "label": "SAFFE officers, North substation"}])

    def test_the_copy_as_text(self):
        text = self.page["text"]
        self.assertTrue(text.startswith("SA Zips receipt · zip 78216 · October 2026\n\nFinding: Unusually low. 78216 had 411 offenses reported in October."))
        self.assertIn("By type in October: Theft 147 (usual 179 to 240); Vandalism 42 (usual 49 to 71);", text)
        self.assertIn("The 12 months before, in offenses a day: Sep 2025 18.8, Oct 2025 16.0,", text)
        self.assertIn("This is not a ranking. Each zip is compared only with its own past.", text)
        self.assertTrue(text.endswith("This receipt: https://sazips.com/78216/2026-10/offenses\n"))

    def test_as_html(self):
        text = build.render_receipt(self.page)
        self.assertNotIn("{{", text)
        self.assertNotIn("built-in method", text)        # a template that asks a table for .copy gets a method, not a string
        self.assertEqual(text.count('class="type-row"'), 5)
        self.assertEqual(text.count('class="bar'), 14)
        self.assertIn('<pre id="page-text" hidden>SA Zips receipt', text)


class OtherReceipts(unittest.TestCase):
    def test_a_zip_that_is_unusually_high(self):
        page = receipt("78235")
        self.assertEqual(page["side"], rules.HIGH)
        self.assertEqual(page["last"], "September was above its range too, with 62 against a usual 22 to 60.")
        self.assertEqual(page["mind"][0], "More reports can mean more crime or more reporting. These figures cannot tell which.")
        # No type of offense averages 30 a month in 78235. Until November 26, 2026 that left the receipt with nothing to say.
        # Theft averages 18 and came in at 44, which luck would do 1 time in 713,685, so it is listed and named.
        self.assertEqual(page["types"]["rows"], [{"name": "Theft", "usual": "usual 9 to 36", "count": "44"}])
        self.assertEqual(page["types"]["said"], "Most of the rise is theft. Theft was above its usual range in October.")
        self.assertFalse(any("luck" in line for line in page["why"]))   # the zip itself averages over 30, so no chance check is cited
        self.assertIn("</html>", build.render_receipt(page))

    def test_no_type_makes_up_most_of_the_drop(self):
        self.assertEqual(receipt("78240")["types"]["said"], "No one type accounts for most of the drop. Vehicle theft, assault and vandalism were "
                                                            "below their usual range in October. Vandalism was below its usual range in September as well.")

    def test_only_a_flagged_zip_has_a_receipt(self):
        with self.assertRaises(ValueError):
            receipt("78213")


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

    def test_the_script_sets_the_picker_to_the_pages_own_month_when_the_page_is_shown(self):
        # A browser restores the month last picked when it goes back to a page. Checked in a browser; this holds the lines in place.
        script = (Path(build.__file__).parent / "static" / "site.js").read_text()
        self.assertIn('window.addEventListener("pageshow"', script)
        self.assertIn("defaultSelected", script)

    def test_the_month_picker_lists_the_editions_it_is_told_newest_first(self):
        told = ["2026-08", "2026-10", "2026-09"]
        listed = build.front_context(OFFENSES, AREAS, "2026-09", PULLED, WORDS, editions=told)["months"]
        self.assertEqual(listed, [{"href": "../2026-10/", "selected": False, "label": "October 2026"},
                                  {"href": "../2026-09/", "selected": True, "label": "September 2026"},
                                  {"href": "../2026-08/", "selected": False, "label": "August 2026"}])

    def test_a_page_whose_month_is_not_among_the_editions_it_is_told_is_refused(self):
        with self.assertRaisesRegex(ValueError, "run from 2026-09 to 2026-10 and do not include 2026-08"):
            build.front_context(OFFENSES, AREAS, "2026-08", PULLED, WORDS, editions=["2026-09", "2026-10"])

    def test_every_month_on_record_can_be_built(self):
        from sazips import edition, months
        # With its masthead's mark: scripts/mkmark.py has drawn the dated postmark for every edition, February 2024 on.
        for month in months.span(edition.first_judgeable(OFFENSES), OFFENSES.last):
            context = build.front_context(OFFENSES, AREAS, month, PULLED, WORDS)
            self.assertNotIn("{", context["headline"] + context["city"] + context["rest"], month)
            text = build.render_front(context)
            self.assertIn("</html>", text)
            # Every month's front page links that month's list of every zip, once: from the box in a month with no
            # flagged zip, and under "Everything else" in a month with one.
            self.assertEqual(re.findall(r'href="\.\./([^"]+/zips)"', shown(text)), [f"{month}/zips"], month)
            self.assertEqual(context["all_zips"] is None, context["box"]["href"].endswith("/zips"), month)

    def test_a_row_opens_a_brief_only_when_the_site_has_it(self):
        # July 2024 flags nothing and lists ten zips outside their usual range. One of them, 78255, is too small to be
        # judged in most months and may have no brief: its row is then set as the others are, and is not a link.
        rows = lambda text: re.findall(r'<(a|div) class="zip-row compact[^"]*"(?: href="([^"]*)")?>\s*<div class="zip-head"><div class="zip-where"><span class="zip">(\d{5})', text)
        every = rows(build.render_front(page("2024-07")))
        self.assertEqual(len(every), 10)
        self.assertEqual({tag for tag, _, _ in every}, {"a"})                       # not told otherwise, every zip has a brief
        self.assertIn(("a", "../78255/2024-07", "78255"), every)
        others = [zip_code for _, _, zip_code in every if zip_code != "78255"]
        text = build.render_front(build.front_context(OFFENSES, AREAS, "2024-07", PULLED, WORDS, briefed=others))
        told = rows(text)
        self.assertIn(("div", "", "78255"), told)
        self.assertEqual([(tag, zip_code) for tag, _, zip_code in told if zip_code != "78255"], [("a", zip_code) for zip_code in others])
        self.assertEqual(text.count("</a>") + 1, build.render_front(page("2024-07")).count("</a>"))    # and its closing tag goes with it
        # A flagged zip's row opens its receipt, which it has whether or not the site has its brief.
        flagged = build.render_front(build.front_context(OFFENSES, AREAS, "2026-10", PULLED, WORDS, briefed=[]))
        self.assertEqual(flagged.count('<a class="zip-row'), 3)
        self.assertIn('href="../78216/2026-10/offenses"', flagged)

    def test_the_zip_box_has_a_button_because_a_phones_keypad_for_digits_has_no_key_that_sends_it(self):
        # Found on a phone on December 1, 2026: the keypad the box brings up has only a key that closes it, so with no
        # button a reader there had no way to go. The button sends the form, which the page's one script already heeds.
        text = build.render_front(page("2026-10"))
        form = text[text.index('<form class="controls"'):text.index("</form>")]
        self.assertEqual(WORDS.raw("ui")["front"]["go"], "Go")
        self.assertEqual(re.findall(r"<button[^>]*>([^<]*)</button>", form), ["Go"])
        self.assertIn('<div class="go"><input id="zip" name="zip" type="text" inputmode="numeric" pattern="[0-9]{5}" maxlength="5" '
                      'autocomplete="postal-code" enterkeyhint="go" placeholder="78213"><button type="submit">Go</button></div>', form)
        self.assertEqual(text.count("<form"), 1)
        script = (build.HERE / "static" / "site.js").read_text()
        self.assertIn('form.addEventListener("submit"', script)                 # Enter still sends it, where a keyboard has one
        for name in ("AlmanacFront", "AlmanacFrontQuiet"):                      # and both mockups show the button
            mockup = (Path(__file__).parent.parent / "design" / "mockups" / f"{name}.dc.html").read_text()
            self.assertEqual(len(re.findall(r'id="zipfind-almanac"[^>]*><button type="button"[^>]*>Go</button>', mockup)), 1)

    def test_the_month_picker_and_the_zip_box_stack_on_a_phone_too_narrow_for_the_longest_month(self):
        # Side by side the picker cut "September 2026" short on every phone narrower than 390 px, and most months at 320.
        css = (build.HERE / "static" / "site.css").read_text()
        self.assertIn(".controls { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));", css)
        self.assertIn("@media (max-width: 389px) { .controls { grid-template-columns: minmax(0, 1fr); } }", css)
        at = css.index("@media (max-width: 389px) { .controls")
        self.assertLess(css.index(".controls { display: grid;"), at)                    # the later rule wins
        bare = re.sub(r"/\*.*?\*/", "", css[:at], flags=re.S)
        self.assertEqual(bare.count("{"), bare.count("}"))                               # and it stands on its own, inside no other rule
        self.assertEqual(max(len(WORDS.month(f"2026-{n:02d}")) for n in range(1, 13)), len("September"))

    def test_what_is_written(self):
        with tempfile.TemporaryDirectory() as out:
            written = build.build_front(OFFENSES_PATH, AREAS_PATH, "2026-10", PULLED, out, latest=True)
            names = sorted(str(path.relative_to(out)) for path in written)
            for name in ("2026-10/index.html", "2026-10/map.svg", "assets/site.css", "assets/site.js", "favicon.ico", "index.html"):
                self.assertIn(name, names)
            first = (Path(out) / "index.html").read_text()
            self.assertIn('href="assets/site.css"', first)                          # the first page sits at the top of the site
            self.assertIn('src="2026-10/map.svg"', first)
            self.assertNotIn("78216/2026-10/offenses/index.html", names)            # no receipts without the counts by type

    def test_receipts_are_written_for_the_flagged_zips(self):
        with tempfile.TemporaryDirectory() as out:
            written = build.build_front(OFFENSES_PATH, AREAS_PATH, "2026-10", PULLED, out, types_path=TYPES_PATH, reports_path=REPORTS_PATH)
            names = {str(path.relative_to(out)) for path in written}
            for zip_code in ("78216", "78235", "78240"):
                self.assertIn(f"{zip_code}/2026-10/offenses/index.html", names)
                self.assertIn(f"{zip_code}/2026-10/offenses.txt", names)
            page = (Path(out) / "78216" / "2026-10" / "offenses" / "index.html").read_text()
            self.assertIn('href="../../../assets/site.css"', page)
            self.assertIn('href="../offenses.txt"', page)


if __name__ == "__main__":
    unittest.main()
