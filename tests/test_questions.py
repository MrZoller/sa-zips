"""The questions page: its words are the mockup's, and the figure and the two example links come from the pinned tables.

scripts/compare_page.py goes further and compares the built page with design/mockups/AlmanacFaq.dc.html pixel by
pixel; that needs a browser, so it is not part of these tests.
"""

import contextlib
import dataclasses
import html
import io
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sazips import edition, questions, sentences
from sazips.site import build, maps

FIXTURES = Path(__file__).parent / "fixtures"
COUNTS = FIXTURES / "counts-2026-11-25"
CALL_TABLES = FIXTURES / "calls-2026-11-25"
TYPES = FIXTURES / "types-2026-11-25" / "worked-examples.csv"
TABLES = build.load_tables(COUNTS / "offenses.csv", COUNTS / "calls.csv", TYPES, FIXTURES / "groups-2026-11-26" / "offense-groups.csv", TYPES,
                           CALL_TABLES / "waits.csv", CALL_TABLES / "outcomes.csv", CALL_TABLES / "starts.csv",
                           FIXTURES / "types-2026-11-25" / "city-offenses.csv", CALL_TABLES / "city-waits.csv")
WORDS = sentences.Words.load("en")
MONTH, PULLED = "2026-10", "2026-11-24"
BRIEFED = ("78213", "78239")        # the two zips with pinned call tables stand for the zips with a brief
MAPPED = maps.load_shapes()["zips"] # every zip the site has a map of
FACTS = questions.facts(TABLES, MONTH, BRIEFED, MAPPED)
PAGE = build.questions_context(TABLES, MONTH, PULLED, WORDS, BRIEFED)
MOCKUP = (Path(__file__).parent.parent / "design" / "mockups" / "AlmanacFaq.dc.html").read_text()


def on_the_mockup() -> list:
    """Each question on the mockup, with its answer and the words of its link."""
    text = lambda fragment: html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()
    found = re.findall(r"<li.*?<h2.*?<span[^>]*>\d+</span><span>(.*?)</span></h2>\s*<p[^>]*>(.*?)</p>\s*<a href=\"[^\"]*\"[^>]*>(.*?)</a>", MOCKUP, flags=re.S)
    return [tuple(text(part) for part in row) for row in found]


class TheFigures(unittest.TestCase):
    """sazips/questions.py gathers them. Nothing here is worded yet."""

    def test_what_the_answers_state(self):
        self.assertEqual((FACTS.judged, FACTS.by_chance, FACTS.minimum, FACTS.named), (51, 8, 30, ("Castle Hills", "Alamo Heights")))

    def test_the_example_of_too_few_to_judge_is_the_largest_such_zip_with_a_brief(self):
        too_few = edition.build(TABLES.offenses, MONTH).too_few
        self.assertEqual((FACTS.few, len(too_few)), ("78239", 16))
        # Were every zip to get a brief, the same zip would be picked: it has the most offenses of the 16.
        self.assertEqual(questions.facts(TABLES, MONTH, too_few, MAPPED).few, "78239")
        self.assertIsNone(questions.facts(TABLES, MONTH, ("78213",), MAPPED).few)

    def test_the_example_of_a_receipt_is_the_flagged_zip_with_the_most_offenses(self):
        ed = edition.build(TABLES.offenses, MONTH)
        self.assertEqual((FACTS.receipt, sorted(ed.flagged)), ("78216", ["78216", "78235", "78240"]))
        self.assertEqual(max(ed.zips[zip_code].this.count for zip_code in ed.flagged), ed.zips["78216"].this.count)

    def test_a_city_the_answer_names_must_hold_part_of_a_zip_the_site_judges(self):
        with mock.patch.object(questions, "NAMED", ("Castle Hills", "Austin")):
            with self.assertRaisesRegex(ValueError, "names Austin"):
                questions.facts(TABLES, MONTH, BRIEFED, MAPPED)

    def test_the_zips_with_no_brief_are_the_ones_the_site_has_no_map_of(self):
        """Answer 5 said every zip with offenses on file has a brief, and 61 of the 67 do. The owner chose on December 8, 2026
        to say how many do not. They are counted from the site's own maps, never from the zips a build was handed: these
        tables were handed two."""
        on_file = set(edition.build(TABLES.offenses, MONTH).zips)
        without = sorted(on_file - set(MAPPED))
        self.assertEqual((len(on_file), len(on_file & set(MAPPED)), FACTS.without), (67, 61, 6))
        self.assertEqual(without, ["78206", "78241", "78246", "78279", "78284", "78288"])
        # A zip the build is told has a brief has one, mapped or not, as the zip box takes it.
        self.assertEqual(questions.facts(TABLES, MONTH, BRIEFED + ("78288",), MAPPED).without, 5)
        self.assertEqual(questions.facts(TABLES, MONTH, BRIEFED, [z for z in MAPPED if z != "78213"]).without, 6)    # told it has a brief
        self.assertEqual(questions.facts(TABLES, MONTH, BRIEFED, [z for z in MAPPED if z != "78201"]).without, 7)    # no map and not told

    def test_they_are_the_zips_the_front_pages_zip_box_answers_in_place(self):
        """The answer says they are in the list of every zip. The front page's zip box says the same of each of them when a
        reader types one, and tests/test_zip_box.py holds each of those to its row in the list: one count in all three places."""
        box = build.no_brief(WORDS, edition.build(TABLES.offenses, MONTH), MONTH, "../", MAPPED, BRIEFED, None)
        self.assertEqual(box["offenses"].split(), ["78206", "78241", "78246", "78279", "78284", "78288"])
        self.assertEqual(len(box["offenses"].split()), FACTS.without)

class TheAnswers(unittest.TestCase):
    def test_every_word_is_the_mockups(self):
        asked = [(row["question"], row["answer"], row["link"]["label"]) for row in PAGE["asked"]]
        self.assertEqual(asked, on_the_mockup())
        self.assertEqual(len(asked), 8)

    def test_the_lines_with_a_figure(self):
        said = {key: line.text for key, line in sentences.questions(WORDS, FACTS).items()}
        self.assertIn("because about eight zips land there every month by chance", said["range"])
        self.assertTrue(said["few"].startswith("Every zip where San Antonio police have recorded offenses has a brief, except 6 that have no area "
                                               "on the Census's maps. Those are in the list of every zip. Where a zip averages fewer than 30 offenses a month"))
        self.assertIn("such as Castle Hills or Alamo Heights, which have their own police", said["few"])
        self.assertEqual((said["few_link"], said["check_link"]), ("See an example: 78239", "See a receipt: 78216"))

    def test_the_answer_is_worded_for_several_zips_with_no_brief(self):
        """ "Except 6 that have": with one the words would be wrong, and with none the answer would say another thing. Neither has
        words the owner approved, so the page is not written. Six zips have no area on the Census's maps, and that does not change
        from month to month."""
        for count in (0, 1):
            with self.assertRaisesRegex(ValueError, f"no wording for {count} zips with offenses on file and no brief"):
                sentences.questions(WORDS, dataclasses.replace(FACTS, without=count))
        self.assertIn("except 2 that have no area", sentences.questions(WORDS, dataclasses.replace(FACTS, without=2))["few"].text)

    def test_every_question_has_its_words(self):
        fixed, filled = WORDS.raw("ui.questions"), WORDS.raw("questions")
        for key in sentences.QUESTIONS:
            self.assertTrue(fixed[key]["question"].endswith("?"), key)
            self.assertNotEqual("answer" in fixed[key], key in filled, f"{key} has its answer in one place")
            self.assertNotEqual("link" in fixed[key], f"{key}_link" in filled, f"{key} has its link in one place")

    def test_where_each_link_opens(self):
        self.assertEqual([row["link"]["href"] for row in PAGE["asked"]],
                         ["../about", "https://data.sanantonio.gov/", "../corrections", "../methods", "../78239/2026-10", "../methods",
                          "../78216/2026-10/offenses", build.DASHBOARD])

    def test_a_month_with_no_flagged_zip_opens_the_list_of_every_zip(self):
        # Its receipt is that list, as on its front page, and the link is in the front page's words.
        quiet = dataclasses.replace(FACTS, receipt=None)
        self.assertNotIn("check_link", sentences.questions(WORDS, quiet))
        with mock.patch.object(build.questions_module, "facts", return_value=quiet):
            page = build.questions_context(TABLES, MONTH, PULLED, WORDS, BRIEFED)
        self.assertEqual(page["asked"][6]["link"], {"href": "../2026-10/zips", "label": "See all 51 zips"})
        self.assertEqual(page["asked"][6]["link"]["label"], WORDS.raw("ui.front.box_all_link").format(judged=51))
        self.assertEqual(build.render_questions(page).count('class="text-link start"'), 8)

    def test_a_month_with_no_zip_too_few_to_judge_leaves_that_example_out(self):
        none = dataclasses.replace(FACTS, few=None)
        self.assertEqual(sorted(sentences.questions(WORDS, none)), ["check_link", "few", "range"])
        with mock.patch.object(build.questions_module, "facts", return_value=none):
            page = build.questions_context(TABLES, MONTH, PULLED, WORDS, BRIEFED)
        self.assertEqual([row["link"] is None for row in page["asked"]], [False, False, False, False, True, False, False, False])
        self.assertEqual(build.render_questions(page).count('class="text-link start"'), 7)


class ThePage(unittest.TestCase):
    def test_as_html(self):
        page = build.render_questions(PAGE)
        self.assertNotRegex(page, r"\{\{|\}\}|\{%|None|Undefined")
        self.assertEqual((page.count("<h1"), page.count("<li>"), page.count('class="text-link start"')), (1, 8, 8))
        self.assertEqual(re.findall(r'<h2><span aria-hidden="true">(\d+)</span>', page), [str(place) for place in range(1, 9)])
        # Nothing is loaded from a third party: the page has no script, and the only addresses off the site are links
        # to the city.
        self.assertNotIn("<script", page)
        self.assertNotRegex(page, r'src="(https?:)?//')
        self.assertNotRegex(page, r'href="(https?:)?//(?!data\.sanantonio\.gov|www\.sa\.gov)')

    def test_the_page_is_dated_as_its_third_answer_says_every_page_is(self):
        self.assertIn("Every page gives the day its records were pulled.", PAGE["asked"][2]["answer"])
        self.assertEqual(PAGE["dates"], ["Records through October 31, 2026, as pulled from the city's files on November 24, 2026.",
                                         "If the city later changes a number shown here, the corrections log says so."])
        page = build.render_questions(PAGE)
        self.assertLess(page.index("How current this is"), page.index("Records through October 31, 2026"))
        self.assertLess(page.index("Records through October 31, 2026"), page.index(PAGE["page"]["foot"]["source"]))

    def test_it_is_not_a_ranking_and_not_the_citys(self):
        page = build.render_questions(PAGE)
        self.assertIn("Independent, and not a ranking. Not affiliated with the City of San Antonio.", page)
        self.assertIn("Open Data SA, CC BY", page)

    def test_only_the_newest_edition_writes_the_page(self):
        # Like the methods page it is the site's, not a month's: rebuilding an older month leaves it alone.
        given = [str(COUNTS / "offenses.csv"), str(FIXTURES / "areas-2026-11-25" / "areas.csv"), MONTH, "--pulled", PULLED,
                 "--types", str(TYPES), "--reports", str(FIXTURES / "reports-2026-11-25" / "reports.csv"),
                 "--groups", str(FIXTURES / "groups-2026-11-26" / "offense-groups.csv"), "--city-types", str(FIXTURES / "types-2026-11-25" / "city-offenses.csv"),
                 "--calls", str(COUNTS / "calls.csv"), "--kinds", str(TYPES), "--waits", str(CALL_TABLES / "waits.csv"),
                 "--outcomes", str(CALL_TABLES / "outcomes.csv"), "--starts", str(CALL_TABLES / "starts.csv"), "--city-waits", str(CALL_TABLES / "city-waits.csv")]
        with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build.main(given + ["--out", out]), 0)
            self.assertFalse((Path(out) / "questions").exists())
            self.assertEqual(build.main(given + ["--out", out, "--latest"]), 0)
            # With these tables the site has two briefs, 78213 and 78239, and the page is the one built from them.
            self.assertEqual((Path(out) / "questions" / "index.html").read_text(), build.render_questions(PAGE))

    def test_the_build_writes_it_beside_the_briefs(self):
        with tempfile.TemporaryDirectory() as out:
            written = build.build_questions(TABLES, MONTH, PULLED, out, BRIEFED)
            # The page, and its copy as plain text beside it (tests/test_copies.py).
            self.assertEqual([path.relative_to(out).as_posix() for path in written], ["questions/index.html", "questions.txt"])
            self.assertEqual(written[0].read_text(), build.render_questions(PAGE))


if __name__ == "__main__":
    unittest.main()
