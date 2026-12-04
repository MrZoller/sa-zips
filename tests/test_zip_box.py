"""The front page's zip box, for a zip with no brief.

A reader types a zip. With a brief, the box goes to it. With none, the page stays where it is and says why under
the box, in one of three ways, by what the city's files hold: offenses on file and no map; calls on file and no
offense; or nothing. The owner chose three answers on December 4, 2026, over one answer for every such zip and over
saying more on the not-found page. Until then the box sent every zip on, and one with no brief met "There is no page
at this address."

The page holds what the box needs: which zips to send on, which to answer, and the answers, each with a gap for what
was typed. The site's one script fills the gap. It is tried in a browser by hand, on every front page of a full build.
"""

import contextlib
import html
import io
import re
import tempfile
import unittest
from pathlib import Path

from sazips import counts, edition, months, sentences
from sazips.site import build, maps
from tests import test_copies, test_methods, test_site

WORDS = test_copies.WORDS
OFFENSES, AREAS, MONTH, PULLED = test_copies.OFFENSES, test_copies.AREAS, test_copies.MONTH, test_copies.PULLED
MAPPED = set(maps.load_shapes()["zips"])
NO_MAP = ["78206", "78241", "78246", "78279", "78284", "78288"]         # offenses on file, and no shape the Census draws
CALLED = {"78109", "78023", "78213", "78206"}        # two with only calls, one with a brief, one with offenses and no map
# The calls by zip and month, as pinned with the offenses: every zip with a call on file on November 25, 2026.
CALLS_PATH = test_methods.COUNTS / "calls.csv"
ONLY_CALLS = ["78006", "78015", "78023", "78073", "78109", "78112", "78130", "78154", "78155", "78404", "78681", "78758"]
SCRIPT = (build.HERE / "static" / "site.js").read_text(encoding="utf-8")


def front(month=MONTH, **given) -> dict:
    return build.front_context(OFFENSES, AREAS, month, PULLED, WORDS, **given)


class TheWords(unittest.TestCase):
    def test_they_are_these(self):
        # Each sentence is the owner's to approve.
        self.assertEqual(WORDS.raw("front.zip"), {
            "no_map": "{zip} has no brief. It is a zip with no area on the Census's maps, so there is no map of it to draw. Its count of offenses is in {list}.",
            "calls_only": "{zip} has no brief. San Antonio police have calls on file there and no offenses reported. A brief needs both.",
            "nothing": "{zip} has no brief. San Antonio police have no records on file there. They do not cover the other cities or the county land around San Antonio.",
            "list": "the list of every zip"})

    def test_each_names_the_zip_that_was_typed(self):
        self.assertEqual(sentences.zip_answer(WORDS, sentences.NO_MAP, "78206").text,
                         "78206 has no brief. It is a zip with no area on the Census's maps, so there is no map of it to draw. Its count of offenses is in the list of every zip.")
        self.assertEqual(sentences.zip_answer(WORDS, sentences.CALLS_ONLY, "78109").text,
                         "78109 has no brief. San Antonio police have calls on file there and no offenses reported. A brief needs both.")
        self.assertEqual(sentences.zip_answer(WORDS, sentences.NOTHING, "78148").text,
                         "78148 has no brief. San Antonio police have no records on file there. They do not cover the other cities or the county land around San Antonio.")
        for why in (sentences.NO_MAP, sentences.CALLS_ONLY, sentences.NOTHING):
            self.assertTrue(sentences.zip_answer(WORDS, why, "78206").text.startswith("78206 has no brief. "), why)

    def test_none_ranks_a_zip_or_says_why_a_count_is_what_it_is(self):
        for why in ("no_map", "calls_only", "nothing"):
            self.assertNotRegex(WORDS.raw(f"front.zip.{why}"), r"(?i)safe|dangerous|worse|better|because crime")


class WhichZipsTheBoxAnswers(unittest.TestCase):
    def test_a_zip_with_a_map_is_sent_on_and_the_six_without_one_are_answered(self):
        known = front(called=CALLED)["no_brief"]
        self.assertEqual(known["briefs"].split(), sorted(MAPPED))
        self.assertEqual(len(MAPPED), 61)
        self.assertEqual(known["offenses"].split(), NO_MAP)
        # Each of the six has an offense on file, which is what puts it in the list of every zip.
        self.assertTrue(set(NO_MAP) <= set(OFFENSES.by_zip))
        self.assertFalse(set(NO_MAP) & MAPPED)

    def test_only_calls_means_a_call_on_file_and_no_offense_and_no_map(self):
        known = front(called=CALLED)["no_brief"]
        self.assertEqual(known["calls"].split(), ["78023", "78109"])        # not 78213, which has a brief, nor 78206, which has offenses
        self.assertEqual([a["why"] for a in known["answers"]], ["no-map", "calls-only", "nothing"])

    def test_the_pinned_files_have_twelve_zips_with_only_calls(self):
        pinned = counts.load(CALLS_PATH)
        called = {zip_code for zip_code, series in pinned.by_zip.items() if any(series.values())}
        known = front(called=called)["no_brief"]
        self.assertEqual(known["calls"].split(), ONLY_CALLS)
        self.assertEqual((len(known["briefs"].split()), len(known["offenses"].split()), len(known["calls"].split())), (61, 6, 12))
        # The four next door that a reader is most likely to type: each has calls every month and no offense on file.
        for zip_code in ("78023", "78073", "78109", "78112"):
            self.assertGreater(sum(pinned.by_zip[zip_code].values()), 1000, zip_code)
            self.assertNotIn(zip_code, OFFENSES.by_zip, zip_code)

    def test_the_three_kinds_share_no_zip(self):
        known = front(called=CALLED | set(OFFENSES.by_zip))["no_brief"]
        on, listed, only = (set(known[key].split()) for key in ("briefs", "offenses", "calls"))
        self.assertFalse(on & listed or on & only or listed & only)
        self.assertEqual(on | listed, set(OFFENSES.by_zip) | MAPPED)

    def test_not_told_which_zips_have_calls_it_answers_only_what_it_is_sure_of(self):
        # It cannot say the files hold nothing for a zip when it has not seen the calls. Such a zip is sent on, as before.
        known = front()["no_brief"]
        self.assertIsNone(known["calls"])
        self.assertEqual([a["why"] for a in known["answers"]], ["no-map"])
        page = build.render_front(front())
        self.assertNotIn("data-calls", page)
        self.assertEqual(re.findall(r'<template id="([^"]+)">', page), ["zip-no-map"])
        # With no zip that has only calls, it is told so, and can say the files hold nothing.
        self.assertEqual(front(called=set())["no_brief"]["calls"], "")
        self.assertIn('data-calls=""', build.render_front(front(called=set())))

    def test_a_zip_the_site_is_told_has_a_brief_is_sent_on_too(self):
        self.assertIn("78206", front(briefed=[*MAPPED, "78206"], called=CALLED)["no_brief"]["briefs"].split())
        self.assertNotIn("78206", front(briefed=[*MAPPED, "78206"], called=CALLED)["no_brief"]["offenses"].split())
        # Told of fewer, as when only two zips' tables are pinned, it still sends every zip with a map on: it does not
        # tell a reader a zip has no map when the site has one.
        self.assertEqual(front(briefed=["78213", "78239"], called=CALLED)["no_brief"]["offenses"].split(), NO_MAP)
        # A zip is in one list only: one sent on is not also said to have calls and no offense.
        told = front(briefed=[*MAPPED, "78109"], called=CALLED)["no_brief"]
        self.assertIn("78109", told["briefs"].split())
        self.assertEqual(told["calls"].split(), ["78023"])

    def test_every_month_on_record(self):
        # In every edition the zips answered "its count is in the list of every zip" each have a row in that month's list.
        for month in months.span(edition.first_judgeable(OFFENSES), OFFENSES.last):
            known = front(month, called=CALLED)["no_brief"]
            listed = {row["zip"] for group in build.zips_context(OFFENSES, AREAS, month, PULLED, WORDS)["groups"] for row in group["rows"]}
            self.assertTrue(set(known["offenses"].split()) <= listed, month)
            self.assertEqual(len(known["briefs"].split()), 61, month)


class OnThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context = front(called=CALLED)
        cls.page = build.render_front(cls.context)

    def test_the_form_says_what_the_box_knows(self):
        form = re.search(r'<form class="controls"([^>]*)>', self.page).group(1)
        given = dict(re.findall(r'data-([a-z]+)="([^"]*)"', form))
        self.assertEqual(list(given), ["root", "month", "briefs", "offenses", "calls"])
        self.assertEqual((given["root"], given["month"], given["offenses"], given["calls"]), ("../", MONTH, " ".join(NO_MAP), "78023 78109"))
        self.assertEqual(given["briefs"].split(), sorted(MAPPED))
        self.assertRegex(given["briefs"], r"^\d{5}( \d{5})*$")

    def test_the_answer_has_a_place_under_the_box_and_shows_nothing_until_asked(self):
        self.assertEqual(self.page.count('<p class="caption zip-answer" role="status" hidden></p>'), 1)
        self.assertLess(self.page.index("</form>"), self.page.index('class="caption zip-answer"'))
        self.assertLess(self.page.index('class="caption zip-answer"'), self.page.index('<h1 class="headline">'))
        # The answers wait in templates, which a browser does not draw.
        self.assertEqual(re.findall(r'<template id="([^"]+)">', self.page), ["zip-no-map", "zip-calls-only", "zip-nothing"])

    def test_each_answer_is_its_sentence_with_a_gap_for_what_was_typed(self):
        answers = dict(re.findall(r'<template id="zip-([a-z-]+)">(.*?)</template>', self.page))
        for why, key in (("no-map", sentences.NO_MAP), ("calls-only", sentences.CALLS_ONLY), ("nothing", sentences.NOTHING)):
            text = html.unescape(re.sub(r"<[^>]+>", "", answers[why].replace('<span class="typed"></span>', "78999")))
            self.assertEqual(text, sentences.zip_answer(WORDS, key, "78999").text, why)
            self.assertEqual(answers[why].count('<span class="typed"></span>'), 1, why)
            self.assertTrue(answers[why].startswith('<span class="typed"></span> has no brief. '), why)
        # An apostrophe is written so the page holds it.
        self.assertIn("the Census&#x27;s maps", answers["no-map"])
        self.assertNotIn("{", "".join(answers.values()))

    def test_the_first_answer_links_that_months_list_from_where_the_page_sits(self):
        link = '<a href="{}">the list of every zip</a>.</template>'
        self.assertIn(link.format("../2026-10/zips"), self.page)
        self.assertIn(link.format("../2026-07/zips"), build.render_front(front("2026-07", called=CALLED)))
        # The site's first page is the newest month's, drawn from the top of the site.
        self.assertIn(link.format("2026-10/zips"), build.render_front(front(root="", called=CALLED)))
        # The other two link nothing.
        answers = dict(re.findall(r'<template id="zip-([a-z-]+)">(.*?)</template>', self.page))
        self.assertEqual((answers["calls-only"].count("<a "), answers["nothing"].count("<a ")), (0, 0))

    def test_a_reader_who_types_nothing_meets_the_page_as_it_was(self):
        # Nothing of the answers is drawn, and the page still links its list of every zip once.
        shown = test_site.shown(self.page)
        self.assertNotIn("has no brief", shown)
        self.assertEqual(shown.count('/zips"'), 1)
        self.assertEqual(self.page.count("has no brief"), 3)

    def test_the_answers_are_the_boxes_own_and_not_the_pages_copies(self):
        # The copy as text and the data file say what the month's page says. The box answers one reader's zip.
        from sazips.site import copies
        self.assertNotIn("has no brief", copies.front(self.context, "https://sazips.com", MONTH))
        self.assertNotIn("has no brief", str(self.context["data"]))


class TheScript(unittest.TestCase):
    """The site's one script fills the gap and decides. Its lines are held here, and it is tried in a browser by hand."""

    def test_a_zip_is_five_digits_before_anything_is_done_with_it(self):
        self.assertIn('if (!/^[0-9]{5}$/.test(value)) return;', SCRIPT)
        # What was typed is written as text, never as markup.
        self.assertIn("typed[i].textContent = value;", SCRIPT)
        self.assertNotIn("innerHTML", SCRIPT)

    def test_it_sends_a_zip_with_a_brief_on_and_answers_the_rest_by_the_pages_lists(self):
        for line in ('if (!answer || known.briefs === undefined || among(known.briefs, value)) return null;',
                     'if (among(known.offenses, value)) return "no-map";',
                     'if (known.calls === undefined) return null;',
                     'return among(known.calls, value) ? "calls-only" : "nothing";',
                     'if (!said) { window.location.href = form.dataset.root + value + "/" + form.dataset.month; return; }',
                     'var said = reason && document.getElementById("zip-" + reason);'):
            self.assertEqual(SCRIPT.count(line), 1, line)
        # A zip is matched whole: 7820 is not among "78201 78202".
        self.assertIn('return (" " + list + " ").indexOf(" " + value + " ") >= 0;', SCRIPT)

    def test_an_answer_goes_when_the_reader_types_again(self):
        self.assertIn('zip.addEventListener("input", function () { if (answer) answer.hidden = true; });', SCRIPT)
        self.assertIn("answer.hidden = false;", SCRIPT)

    def test_the_ids_it_asks_for_are_the_ids_the_page_gives(self):
        page = build.render_front(front(called=CALLED))
        for why in ("no-map", "calls-only", "nothing"):
            self.assertIn(f'"{why}"', SCRIPT)
            self.assertIn(f'<template id="zip-{why}">', page)
        self.assertIn('document.querySelector(".zip-answer")', SCRIPT)
        self.assertIn('querySelectorAll(".typed")', SCRIPT)


class TheSite(unittest.TestCase):
    def calls(self, folder: str, rows: list) -> Path:
        path = Path(folder) / "calls.csv"
        path.write_text("zip,month,count\n" + "".join(f"{z},{m},{n}\n" for z, m, n in rows), encoding="utf-8")
        return path

    def test_a_call_on_file_is_one_up_to_the_editions_month(self):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as none:
            calls = self.calls(folder, [("78109", "2026-10", 5), ("78023", "2026-11", 9), ("78154", "2026-09", 0), ("78213", "2026-10", 2041)])
            build.build_front(test_copies.OFFENSES_PATH, test_copies.AREAS_PATH, MONTH, PULLED, out, latest=True, revisions=none, by_hand=none, calls_path=calls)
            for name in ("index.html", "2026-10/index.html"):
                page = (Path(out) / name).read_text()
                # 78023's first call is after the edition, and 78154 has a row and no call: the files hold nothing for either yet.
                self.assertIn('data-calls="78109"', page, name)
                self.assertEqual(re.findall(r'<template id="([^"]+)">', page), ["zip-no-map", "zip-calls-only", "zip-nothing"], name)

    def test_the_command_line_hands_the_calls_on_with_the_tables_a_brief_needs(self):
        fixtures = test_methods.FIXTURES
        tables = [str(test_methods.COUNTS / "offenses.csv"), str(fixtures / "areas-2026-11-25" / "areas.csv"), MONTH, "--pulled", PULLED,
                  "--types", str(test_methods.TYPES), "--reports", str(fixtures / "reports-2026-11-25" / "reports.csv"),
                  "--groups", str(fixtures / "groups-2026-11-26" / "offense-groups.csv"), "--city-types", str(fixtures / "types-2026-11-25" / "city-offenses.csv"),
                  "--calls", str(CALLS_PATH), "--kinds", str(test_methods.TYPES), "--waits", str(test_methods.CALL_TABLES / "waits.csv"),
                  "--outcomes", str(test_methods.CALL_TABLES / "outcomes.csv"), "--starts", str(test_methods.CALL_TABLES / "starts.csv"),
                  "--city-waits", str(test_methods.CALL_TABLES / "city-waits.csv")]
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as none, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build.main(tables + ["--out", out, "--latest", "--revisions", none, "--entries", none]), 0)
            for name in ("index.html", "2026-10/index.html"):
                page = (Path(out) / name).read_text()
                self.assertIn(f'data-calls="{" ".join(ONLY_CALLS)}"', page, name)
                self.assertIn(f'data-offenses="{" ".join(NO_MAP)}"', page, name)
            # The front page alone, with no table of calls: it answers only the six.
            front_only = [str(test_copies.OFFENSES_PATH), str(test_copies.AREAS_PATH), MONTH, "--pulled", PULLED, "--out", out]
            self.assertEqual(build.main(front_only), 0)
            self.assertNotIn("data-calls", (Path(out) / "2026-10" / "index.html").read_text())


if __name__ == "__main__":
    unittest.main()
