"""The list of every zip: one page a month, each zip with an offense on file under the reading the rule gave it.

It is the receipt for the front page's count of zips, and in a month with no flagged zip the only one. Its opening
sentence is the front page's, its groups carry the front page's and a brief's labels, and a zip's row is the front
page's row. What is its own is small and is held here: a title, a kicker, one sentence for a zip inside its range, the
label of the link to the city's records and its source line.
"""

import html
import re
import tempfile
import unittest
from pathlib import Path

from sazips import areas, counts, edition, rules, sentences
from sazips.site import build

FIXTURES = Path(__file__).parent / "fixtures"
OFFENSES_PATH = FIXTURES / "counts-2026-11-25" / "offenses.csv"
AREAS_PATH = FIXTURES / "areas-2026-11-25" / "areas.csv"
OFFENSES, AREAS = counts.load(OFFENSES_PATH), areas.load(AREAS_PATH)
WORDS = sentences.Words.load("en")
MONTH, QUIET, PULLED = "2026-10", "2026-07", "2026-11-24"


def listed(month: str, **given) -> dict:
    return build.zips_context(OFFENSES, AREAS, month, PULLED, WORDS, **given)


def read(page: str) -> list:
    """Every run of words a reader sees on a page, in order."""
    body = re.sub(r"<svg.*?</svg>", "", page[page.index("<header"):page.index("</footer>")], flags=re.S)
    return [html.unescape(words).strip() for words in re.findall(r">([^<]+)<", body) if words.strip()]


class October2026(unittest.TestCase):
    """A month with three flagged zips."""

    @classmethod
    def setUpClass(cls):
        cls.context = listed(MONTH)
        cls.page = build.render_zips(cls.context)
        cls.rows = {row["zip"]: row for group in cls.context["groups"] for row in group["rows"]}
        cls.ed = edition.build(OFFENSES, MONTH)

    def test_every_zip_on_file_is_listed_once_under_its_reading(self):
        groups = self.context["groups"]
        self.assertEqual([(group["label"], len(group["rows"])) for group in groups], [
            ("Unusually high", 1), ("Unusually low", 2), ("Outside its range in October", 9), ("Inside its usual range", 39), ("Too few to judge", 16)])
        every = [row["zip"] for group in groups for row in group["rows"]]
        self.assertEqual(sorted(every), OFFENSES.zips)                       # all 67, and each once
        self.assertEqual(len(every), 67)
        # The groups hold what the rule found, and the first four add up to the front page's own count of zips.
        held = dict(zip(((rules.HIGH,), (rules.LOW,), (rules.ABOVE, rules.BELOW), (rules.INSIDE,), (rules.FEW,)), groups))
        for statuses, group in held.items():
            self.assertEqual({self.ed.zips[row["zip"]].status for row in group["rows"]} - set(statuses), set())
        self.assertEqual(sum(len(group["rows"]) for group in groups[:4]), len(self.ed.judged))
        self.assertEqual(len(self.ed.judged), 51)

    def test_a_group_is_in_the_order_of_its_zips_numbers_never_of_their_counts(self):
        for group in self.context["groups"]:
            zips = [row["zip"] for row in group["rows"]]
            if group["label"] == "Outside its range in October":      # above its range first, then below, as on the front page
                above = [z for z in zips if self.ed.zips[z].status == rules.ABOVE]
                self.assertEqual(zips, sorted(above) + sorted(set(zips) - set(above)))
            else:
                self.assertEqual(zips, sorted(zips))
        inside = [int(row["count"].replace(",", "")) for row in self.context["groups"][3]["rows"]]
        self.assertNotIn(inside, (sorted(inside), sorted(inside, reverse=True)))

    def test_the_zips_outside_their_range_are_said_as_the_front_page_says_them(self):
        # The front page lists them by row only in a month with no flag. This list has them every month, in its words.
        self.assertIsNone(build.front_context(OFFENSES, AREAS, MONTH, PULLED, WORDS)["outside"])
        group = self.context["groups"][2]
        self.assertEqual(group["note"], "None of these is flagged. About eight zips land outside their usual range in any month by chance. "
                                        "A zip is flagged only when it is well outside two months running.")
        self.assertEqual([(row["zip"], row["count"], row["note"]) for row in group["rows"]][:3], [
            ("78205", "354", "Above its usual range of 214 to 311. Above it in September too."),
            ("78213", "171", "Below its usual range of 197 to 265."), ("78221", "228", "Below its usual range of 248 to 331.")])
        for row in group["rows"]:
            self.assertEqual(row["note"], sentences.outside_row(WORDS, self.ed.zips[row["zip"]]).text)
        # In a month with no flag the group is the front page's own, row for row and in its order: above first, then below.
        front = build.front_context(OFFENSES, AREAS, QUIET, PULLED, WORDS)["outside"]
        quiet = listed(QUIET)["groups"][0]
        self.assertEqual((quiet["label"], quiet["note"]), (front["label"], front["note"]))
        for part in ("zip", "area", "count", "note"):
            self.assertEqual([row[part] for row in quiet["rows"]], [row[part] for row in front["rows"]])
        self.assertEqual([row["zip"] for row in quiet["rows"]], ["78249", "78209", "78231", "78240", "78259"])

    def test_a_count_is_the_tables_and_a_flagged_zips_row_is_the_front_pages(self):
        for zip_code, row in self.rows.items():
            self.assertEqual(row["count"], WORDS.number(OFFENSES.by_zip[zip_code].get(MONTH, 0)))
        front = {row["zip"]: row for group in build.front_context(OFFENSES, AREAS, MONTH, PULLED, WORDS)["groups"] for row in group["rows"] if row["how"]}
        self.assertEqual(sorted(front), ["78216", "78235", "78240"])
        for zip_code, there in front.items():
            here = self.rows[zip_code]
            for part in ("area", "count", "note", "band_left", "band_width", "mark_left", "mark"):
                self.assertEqual(here[part], there[part])
        row = self.rows["78235"]
        self.assertEqual((row["area"], row["count"], row["note"]), ("South patrol area", "82", "Usual range 22 to 62. September was above its range too."))

    def test_what_each_row_opens(self):
        # A row opens its zip's brief. Under it, a flagged zip's receipt and the city's own records for the zip and the month.
        row = self.rows["78235"]
        self.assertEqual((row["href"], row["how"]), ("../../78235/2026-10", "../../78235/2026-10/offenses"))
        self.assertEqual(row["records"], build.records_address("78235", MONTH, MONTH))
        self.assertTrue(row["records"].startswith(build.QUERY))
        for wanted in ("Zip_Code%22%3D%2778235%27", "%3E%3D%272026-10-01%27", "%3C%272026-11-01%27"):
            self.assertIn(wanted, row["records"])
        self.assertEqual(sorted(z for z, row in self.rows.items() if row["how"]), self.ed.flagged)
        # A month with no offense on file has nothing to open at the city.
        none = [z for z, row in self.rows.items() if row["count"] == "0"]
        self.assertEqual(none, ["78206", "78243", "78246", "78279", "78284"])
        self.assertEqual([z for z, row in self.rows.items() if not row["records"]], none)

    def test_a_zip_inside_its_range_gets_its_range_and_one_too_few_gets_no_bar(self):
        row = self.rows["78259"]
        self.assertEqual((row["count"], row["note"], row["bar"], row["mark"]), ("84", "Usual range 80 to 122.", True, ""))
        # The zip flagged last month and not this one is listed under this month's reading, as every zip is.
        row = self.rows["78217"]
        self.assertEqual((self.ed.no_longer_unusual, row["count"], row["note"], row["how"]), (("78217",), "240", "Usual range 233 to 303.", None))
        # Too few to judge: the count and the usual range in the words a brief's lists use, and no bar.
        for zip_code in self.ed.too_few:
            self.assertEqual((self.rows[zip_code]["note"], self.rows[zip_code]["bar"]), (sentences.usual_said(WORDS, self.ed.zips[zip_code].this), False))
        said = {z: (self.rows[z]["count"], self.rows[z]["note"]) for z in ("78239", "78279", "78288")}
        self.assertEqual(said, {"78239": ("28", "usual 17 to 37"), "78279": ("0", "usually none"), "78288": ("3", "usual 1 to 9")})
        self.assertNotIn("usual 0 to 0", self.page)
        for zip_code in self.ed.judged:
            self.assertTrue(self.rows[zip_code]["bar"] and self.rows[zip_code]["note"])
        few = self.context["groups"][-1]
        self.assertEqual(few["note"], WORDS.raw("ui.brief.read.few"))
        too_few = self.page[self.page.index("Too few to judge</span>"):]
        self.assertNotIn('class="range"', too_few)
        self.assertEqual(self.page.count('class="range"'), 51)

    def test_a_row_opens_a_brief_only_where_the_site_has_one(self):
        some = listed(MONTH, briefed=["78213", "78235"])
        rows = {row["zip"]: row for group in some["groups"] for row in group["rows"]}
        self.assertEqual([z for z, row in rows.items() if row["href"]], ["78235", "78213"])
        page = build.render_zips(some)
        self.assertEqual(page.count('<a class="zip-row'), 2)
        self.assertEqual(page.count('<div class="zip-row'), 65)
        self.assertEqual(rows["78216"]["how"], "../../78216/2026-10/offenses")       # its receipt needs no brief

    def test_the_page_opens_with_the_front_pages_sentence_and_is_dated(self):
        front = build.front_context(OFFENSES, AREAS, MONTH, PULLED, WORDS)
        said = read(self.page)
        self.assertEqual(said[:8], ["SA Zips", "October 2026", "Español", "Every zip, October 2026", front["headline"],
                                    "Every zip's October count, its usual range and its reading are in one list, each with a link to the city's records.",
                                    # Those links open the city's records as they are that day: said once, for every row.
                                    "The city shows its records as they are today. This page counts them as they were on November 24, 2026, so the two counts can differ.",
                                    "The dark band on each bar is the zip's usual range. The mark is October."])
        self.assertEqual(front["headline"], "48 of 51 zip codes had a normal October. Three didn't.")
        self.assertIn("<title>Every zip, October 2026 | SA Zips</title>", self.page)
        for words in ("Records through October 31, 2026, as pulled from the city's files on November 24, 2026.",
                      "This is not a ranking. Source: SAPD Offenses, Open Data SA, CC BY. Independent, not affiliated with the City of San Antonio."):
            self.assertIn(words, html.unescape(self.page))
        self.assertNotIn("Map shapes", self.page)                            # the page draws no map
        self.assertIn('<a class="home" href="../../2026-10/">', self.page)
        self.assertIn('href="../../es/2026-10/zips"', self.page)

    def test_the_words_of_its_own_are_these_and_no_others(self):
        self.assertEqual(WORDS.raw("ui.zips"), {
            "title": "Every zip, {month} {year} | SA Zips", "kicker": "Every zip, {month} {year}", "records": "The city's records",
            "source": "This is not a ranking. Source: SAPD Offenses, Open Data SA, CC BY. Independent, not affiliated with the City of San Antonio."})
        self.assertEqual(WORDS.raw("front.row.inside"), {"range": "Usual range {low} to {high}."})
        # Its source line is the front page's without the credit for the map's shapes.
        self.assertEqual(WORDS.raw("ui.zips.source"), WORDS.raw("ui.front.source").replace(" Map shapes: U.S. Census Bureau.", ""))
        # Everything else a reader sees is a zip, a patrol area, a count, a row's sentence or words another page already carries.
        ui, rows = WORDS.raw("ui"), self.rows.values()
        known = {ui["site"]["name"], "October 2026", ui["site"]["other_language"], self.context["kicker"], self.context["headline"], self.context["lead"],
                 self.context["today"], self.context["bar_caption"], ui["front"]["how_we_know"], ui["zips"]["records"], ui["front"]["read"], *ui["front"]["read_lines"],
                 ui["front"]["current"], *self.context["dates"], ui["zips"]["source"], *(link["label"] for link in self.context["nav"]),
                 "A project by", "Chris Zoller", ".", *(group["label"] for group in self.context["groups"]),
                 *(group["note"] for group in self.context["groups"] if group["note"]), *(str(len(group["rows"])) for group in self.context["groups"]),
                 *(row[part] for row in rows for part in ("zip", "area", "count", "note") if row[part])}
        page = self.page[:self.page.index("</footer>")] + "</footer>"
        body = re.sub(r"<svg.*?</svg>", "", page[page.index("<header"):], flags=re.S)
        self.assertEqual([words for words in (html.unescape(w).strip() for w in re.findall(r">([^<]+)<", body)) if words and words not in known], [])

    def test_no_link_sits_inside_another_and_each_zip_has_one_entry(self):
        self.assertEqual(self.page.count('<div class="zip-entry'), 67)
        for entry in re.findall(r'<div class="zip-entry.*?\n</div>\n', self.page, flags=re.S):
            row = re.search(r'<(a|div) class="zip-row.*?</\1>', entry, flags=re.S).group(0)
            self.assertEqual(row.count("<a "), 1 if row.startswith("<a ") else 0)
            self.assertNotIn("entry-links", row)                               # the links under a row are outside it


class AMonthWithNoFlaggedZip(unittest.TestCase):
    def test_the_list_starts_with_the_zips_outside_their_range(self):
        context = listed(QUIET)
        self.assertEqual([(group["label"], len(group["rows"])) for group in context["groups"]], [
            ("Outside its range in July", 5), ("Inside its usual range", 46), ("Too few to judge", 16)])
        self.assertEqual(context["headline"], build.front_context(OFFENSES, AREAS, QUIET, PULLED, WORDS)["headline"])
        page = build.render_zips(context)
        self.assertNotIn("How we know", page)
        self.assertNotIn("Unusually", page)


class TheSite(unittest.TestCase):
    def test_every_edition_writes_its_list_and_the_front_pages_link_opens_it(self):
        with tempfile.TemporaryDirectory() as out:
            for month in (QUIET, MONTH):
                written = build.build_front(OFFENSES_PATH, AREAS_PATH, month, PULLED, out, latest=month == MONTH)
                self.assertIn(Path(out) / month / "zips" / "index.html", written)
            front = (Path(out) / QUIET / "index.html").read_text()
            link = re.search(r'<a class="text-link" href="([^"]+)">See all 51 zips</a>', front).group(1)
            self.assertEqual(link, "../2026-07/zips")
            there = (Path(out) / QUIET / link / "index.html").resolve()
            self.assertEqual(there, (Path(out) / QUIET / "zips" / "index.html").resolve())
            page = there.read_text()
            self.assertIn("<title>Every zip, July 2026 | SA Zips</title>", page)
            # A month with a flag links its list too, under "Everything else", and every month's front page links it once.
            flagged = (Path(out) / MONTH / "index.html").read_text()
            self.assertEqual(re.findall(r'<a class="text-link[^"]*" href="([^"]+)">See all 51 zips</a>', flagged), ["../2026-10/zips"])
            self.assertTrue((Path(out) / MONTH / "../2026-10/zips" / "index.html").is_file())
            # Its links to the front page and the site's own files open. The briefs and the two pages built from the call
            # tables are not written here; tests/test_job.py follows the list's links on a whole site.
            at = lambda address: (there.parent / address).resolve()
            opens = lambda address: at(address).is_file() or (at(address) / "index.html").is_file()
            ours = [address for address in re.findall(r'(?:href|src)="([^"]*)"', page) if not address.startswith("http")]
            briefs = [address for address in ours if re.fullmatch(r"\.\./\.\./\d{5}/2026-07", address)]
            self.assertEqual(len(briefs), 67)                                    # not told otherwise, every zip is taken to have a brief
            self.assertEqual([address for address in ours if address not in briefs and not opens(address)],
                             ["../../es/2026-07/zips", "../../questions", "../../methods"])
            for address in ("../../2026-07/", "../../assets/site.css", "../../favicon.ico", "../../about"):
                self.assertIn(address, ours)


if __name__ == "__main__":
    unittest.main()
