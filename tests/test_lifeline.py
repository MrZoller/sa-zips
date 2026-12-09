"""The lifeline's line: where to call, on a page that gives a count of suicide calls.

Almost every brief lists "Suicide in progress" among its kinds of call, with a count, and a reader who stops on that row
may be someone in trouble. The owner chose on December 8, 2026 that every such page carries one fixed line, the same
words everywhere, under the kinds of call. It says nothing of the count and nothing of why (the spec, "The lifeline's
line").
"""

import dataclasses
import json
import re
import unittest

from sazips import sentences
from sazips.site import build
from tests import test_brief, test_calls_receipt, test_kind_receipt

TABLES, AREAS, WORDS, PULLED = test_brief.TABLES, test_brief.AREAS, test_brief.WORDS, test_brief.PULLED
ENGLISH = "If you or someone you know is in crisis, call or text 988, the Suicide & Crisis Lifeline, at any hour. It is free."
ON_THE_PAGE = '<p class="body small">' + ENGLISH.replace("&", "&amp;") + "</p>"
PARTS = ("outside", "inside", "officers", "few")


def listed(b) -> list:
    """The city's name for every kind of call a brief lists."""
    return [kind.name for part in PARTS for kind in getattr(b.kinds, part)]


def without(b):
    """The brief with every kind of suicide call taken off its lists: a zip where police have none on file."""
    kept = {part: [kind for kind in getattr(b.kinds, part) if "suicide" not in kind.name.lower()] for part in PARTS}
    return dataclasses.replace(b, kinds=dataclasses.replace(b.kinds, **kept))


class WhichKinds(unittest.TestCase):
    def test_a_kind_is_one_when_the_citys_name_for_it_says_suicide(self):
        self.assertEqual(sentences.lifeline(WORDS, ["Fight", "Suicide In Progress"]), ENGLISH)
        self.assertEqual(sentences.lifeline(WORDS, ["Suicide"]), ENGLISH)
        self.assertEqual(sentences.lifeline(WORDS, ["SUICIDE THREAT"]), ENGLISH)         # a kind the city adds with the word, however it writes it
        for names in ([], ["Fight"], ["Mental Health In Progress", "Overdose", "DOA"]):  # no other kind brings it: the choice was about these counts
            self.assertIsNone(sentences.lifeline(WORDS, names), names)

    def test_it_goes_by_the_citys_name_and_never_the_sites(self):
        # The site's names can change, and in Spanish they are other words. The city's do not move.
        self.assertEqual(WORDS.call("Suicide In Progress")["label"], "Suicide in progress")
        self.assertIsNone(sentences.lifeline(WORDS, ["Suicidio en curso"]))


class OnABrief(unittest.TestCase):
    def test_both_pinned_briefs_list_a_kind_and_carry_the_line_once(self):
        for zip_code, b in test_brief.BRIEFS.items():
            self.assertEqual([name for name in listed(b) if "uicide" in name], ["Suicide In Progress", "Suicide"], zip_code)
            page = test_brief.PAGES[zip_code]
            self.assertEqual(page["calls"]["lifeline"], ENGLISH)
            drawn = build.render_brief(page)
            shown = drawn[:drawn.index('<pre id="page-text"')]          # the page, without the copy as text it carries for its button
            self.assertEqual(shown.count(ON_THE_PAGE), 1, zip_code)
            self.assertEqual(shown.count("988"), 1, zip_code)

    def test_it_sits_under_the_kinds_of_call_and_above_the_button_that_opens_them(self):
        drawn = build.render_brief(test_brief.PAGES["78213"])
        at = drawn.index(ON_THE_PAGE)
        self.assertLess(max(found.start() for found in re.finditer(r'<div class="kinds fold"', drawn)), at)
        self.assertLess(drawn.index(WORDS.raw("ui.brief.kinds.few_note")), at)
        self.assertLess(at, drawn.index('<a class="button outline"'))
        self.assertLess(at, drawn.index(f'<h2>{WORDS.raw("ui.brief.waits.heading")}</h2>'))

    def test_its_copy_as_text_has_it_once_after_the_kinds(self):
        for zip_code, page in test_brief.PAGES.items():
            text = page["text"]
            self.assertEqual(text.count(ENGLISH), 1, zip_code)
            lines = text.splitlines()
            self.assertTrue(lines[lines.index(ENGLISH) - 1].startswith(WORDS.raw("brief.text.kinds").format(month="October")[:20]), zip_code)

    def test_its_data_file_says_nothing_of_it(self):
        # Like the line under the buttons that open the city's records: a data file gives the page's figures, and this is no figure.
        for zip_code, page in test_brief.PAGES.items():
            written = json.dumps(page["data"], ensure_ascii=False)
            for words in ("Lifeline", "call or text", "in crisis"):
                self.assertNotIn(words, written, zip_code)

    def test_a_brief_that_lists_no_such_kind_has_no_line(self):
        b = without(test_brief.BRIEFS["78239"])
        self.assertEqual(len(listed(b)), len(listed(test_brief.BRIEFS["78239"])) - 2)
        page = build.brief_context(b, TABLES, AREAS, PULLED, WORDS)
        self.assertIsNone(page["calls"]["lifeline"])
        self.assertNotIn("988", build.render_brief(page))
        self.assertNotIn("988", page["text"])


class OnAReceipt(unittest.TestCase):
    def test_a_zips_calls_receipt_carries_it_only_when_it_lists_such_a_kind(self):
        # Neither pinned receipt lists one: in these two zips suicide calls are too few to judge, and a receipt lists the kinds that got a verdict.
        for zip_code, page in test_calls_receipt.PAGE.items():
            self.assertIsNone(page["lifeline"], zip_code)
            self.assertNotIn("988,", build.render_receipt(page))
        # Judged, it is listed, and the line comes with it: under the list, once, and in the copy as text.
        b = test_calls_receipt.LOW
        few = [kind for kind in b.kinds.few if kind.name == "Suicide In Progress"]
        self.assertEqual(len(few), 1)
        judged = dataclasses.replace(b, kinds=dataclasses.replace(b.kinds, inside=list(b.kinds.inside) + few, few=[kind for kind in b.kinds.few if kind not in few]))
        page = build.calls_receipt_context(judged, TABLES, AREAS, PULLED, WORDS)
        self.assertEqual(page["lifeline"], ENGLISH)
        drawn = build.render_receipt(page)
        shown = drawn[:drawn.index('<pre id="page-text"')]
        self.assertEqual(shown.count(ON_THE_PAGE), 1)
        self.assertLess(shown.index('id="drove"'), shown.index(ON_THE_PAGE))
        self.assertLess(shown.index(ON_THE_PAGE), shown.index(WORDS.raw("ui.receipt.counted")))
        self.assertEqual(page["text"].count(ENGLISH), 1)

    def test_the_receipt_for_a_kind_of_suicide_call_carries_it(self):
        # No such kind is flagged in the pinned zips, so a flagged kind's judging is given the city's name for one.
        b, kind = test_kind_receipt.SHOTS_BRIEF, dataclasses.replace(test_kind_receipt.SHOTS_KIND, name="Suicide In Progress")
        page = build.kind_receipt_context(b, kind, False, TABLES, AREAS, PULLED, WORDS)
        self.assertEqual(page["lifeline"], ENGLISH)
        drawn = build.render_receipt(page)
        shown = drawn[:drawn.index('<pre id="page-text"')]
        self.assertEqual(shown.count(ON_THE_PAGE), 1)
        self.assertLess(shown.index('class="month-row"'), shown.index(ON_THE_PAGE))          # under the months it counts
        self.assertLess(shown.index(ON_THE_PAGE), shown.index(WORDS.raw("ui.receipt.why")))
        self.assertEqual(page["text"].count(ENGLISH), 1)
        # Any other kind's receipt has none.
        for other in (test_kind_receipt.SHOTS, test_kind_receipt.PLAN, test_kind_receipt.CRASH):
            self.assertIsNone(other["lifeline"])
            self.assertNotIn("988,", build.render_receipt(other))


class TheWords(unittest.TestCase):
    def test_the_spanish_line_gives_the_lifelines_directions_for_spanish(self):
        spanish = sentences.Words.load("es").raw("ui.brief.kinds.lifeline")
        self.assertEqual(spanish, "Si usted o alguien que conoce está en crisis, la Línea 988 de Prevención del Suicidio y Crisis atiende a cualquier hora: "
                                  "llame al 988 y presione 2, o envíe la palabra AYUDA por mensaje de texto al 988. Es gratis.")

    def test_it_promises_what_the_site_can_stand_behind(self):
        # Free, at any hour, by call or by text: the lifeline's own account of itself. Whether a call stays private is the lifeline's
        # to say, not the site's, so the line does not.
        for language in ("en", "es"):
            line = sentences.Words.load(language).raw("ui.brief.kinds.lifeline").lower()
            self.assertIn("988", line)
            for word in ("confiden", "anonym", "anónim", "private", "privad"):
                self.assertNotIn(word, line, language)


if __name__ == "__main__":
    unittest.main()
