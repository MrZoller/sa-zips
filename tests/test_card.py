"""A shared link's preview card: what an app draws when a link to a page is pasted into a message.

An app reads a title, a line under it, the page's address and a picture from the page's head, and draws the card
itself. The title is the page's finding in one line, with its count and its usual range, as the spec and the two
mockups word it, with the year added: a card stands alone, and the site holds the same month of three years. The
line under it is made of sentences the page already says. The picture is one plain image for every page: the site's
masthead on paper. A picture for each page is a later version.
"""

import html
import re
import struct
import tempfile
import types
import unittest
from pathlib import Path

from sazips import rules, sentences
from sazips.site import build
from tests import test_brief, test_calls_receipt, test_city_receipt, test_copies, test_kind_receipt, test_not_found, test_site

WORDS = sentences.Words.load("en")
OFFENSES = test_brief.TABLES.offenses
MOCKUPS = Path(__file__).parent.parent / "design" / "mockups"
TAGS = ("og:type", "og:site_name", "og:title", "og:description", "og:url", "og:image", "og:image:width", "og:image:height", "og:image:alt")
RANKING = "This is not a ranking. Each zip is compared only with its own past."


def card(page: str) -> dict:
    """The card a page's head gives, tag by tag, as an app would read it."""
    head = page[:page.index("</head>")]
    found = re.findall(r'<meta (?:property|name)="((?:og|twitter):[a-z:_]+)" content="([^"]*)">', head)
    return {name: html.unescape(value) for name, value in found}


def crime(zip_code: str, month: str) -> rules.Verdict:
    return rules.judge(OFFENSES.by_zip[zip_code], month, OFFENSES.first)


def reading(status: str, count: int, low: int, high: int, month: str = "2026-02"):
    """A reading made by hand, for the shapes of usual range the pinned tables do not hold."""
    return types.SimpleNamespace(status=status, this=types.SimpleNamespace(count=count, usual_low=low, usual_high=high, month=month))


class TheWords(unittest.TestCase):
    def test_they_are_these(self):
        # Each title is the owner's to approve. The mockups' two, with the year added, and the rest in their voice.
        self.assertEqual(WORDS.raw("card"), {
            "picture": "{name}. {tagline}.",
            "title": {"brief": "{zip} in {month}: {counted}, {reading}", "receipt": "{who}: {counted} in {month}, {reading}",
                      "city": "San Antonio", "front": "{month}: {headline}"},
            "counted": {"none": "no offenses reported", "one": "1 offense reported", "other": "{count} offenses reported",
                        "call": "1 police call", "calls": "{count} police calls"},
            "reading": {"inside": "inside its usual {low} to {high}", "above": "above its usual {low} to {high}", "below": "below its usual {low} to {high}",
                        "high": "above its usual {low} to {high} for a second month", "low": "below its usual {low} to {high} for a second month",
                        "few": "too few to judge",
                        "flat": {"above": "above its usual {low}", "below": "below its usual {low}",
                                 "high": "above its usual {low} for a second month", "low": "below its usual {low} for a second month"},
                        "none": {"above": "where there are usually none", "high": "a second month where there are usually none"}}})

    def test_the_line_on_rankings_and_the_pictures_words_are_the_sites_own(self):
        self.assertEqual(sentences.ranking(WORDS), RANKING)
        self.assertEqual(sentences.ranking(WORDS, city=True), "This is not a ranking. The city is compared only with its own past.")
        self.assertEqual((sentences.ranking(WORDS), sentences.ranking(WORDS, city=True)), (WORDS.raw("receipt.text.ranking"), WORDS.raw("receipt.city.text.ranking")))
        # The picture is drawn with the name and the site's line as they stand here. When either changes, this fails:
        # draw the picture again (scripts/mkshare.py), look at it, and then change these two lines.
        self.assertEqual(sentences.card_picture(WORDS), "SA Zips. Police data, zip by zip.")
        self.assertEqual((WORDS.raw("ui.site.name"), WORDS.raw("ui.site.tagline")), ("SA Zips", "Police data, zip by zip"))


class ABriefsTitle(unittest.TestCase):
    """The zip's reported crime that month, in one line, for each of the six readings."""

    def test_each_reading_is_said_with_its_count_and_its_usual_range(self):
        said = {
            ("78201", "2026-10"): "78201 in October 2026: 336 offenses reported, inside its usual 295 to 381",
            ("78205", "2026-10"): "78205 in October 2026: 354 offenses reported, above its usual 214 to 311",
            ("78213", "2026-10"): "78213 in October 2026: 171 offenses reported, below its usual 197 to 265",
            ("78235", "2026-10"): "78235 in October 2026: 82 offenses reported, above its usual 22 to 62 for a second month",
            ("78216", "2026-10"): "78216 in October 2026: 411 offenses reported, below its usual 443 to 583 for a second month",
            ("78239", "2026-10"): "78239 in October 2026: 28 offenses reported, too few to judge",
        }
        statuses = []
        for (zip_code, month), title in said.items():
            v = crime(zip_code, month)
            statuses.append(v.status)
            self.assertEqual(sentences.card_brief(WORDS, zip_code, v).text, title)
        self.assertEqual(statuses, [rules.INSIDE, rules.ABOVE, rules.BELOW, rules.HIGH, rules.LOW, rules.FEW])       # all six

    def test_a_flag_says_a_second_month_and_one_month_outside_does_not(self):
        for zip_code, flagged in (("78216", True), ("78235", True), ("78213", False), ("78205", False)):
            self.assertEqual(sentences.card_brief(WORDS, zip_code, crime(zip_code, "2026-10")).text.endswith(" for a second month"), flagged, zip_code)

    def test_it_gives_the_year_because_a_card_stands_alone(self):
        # The same zip in the same month of two years: the mockup's title said "in October" for both.
        self.assertEqual(sentences.card_brief(WORDS, "78213", crime("78213", "2025-10")).text[:22], "78213 in October 2025:")
        self.assertEqual(sentences.card_brief(WORDS, "78213", crime("78213", "2026-10")).text[:22], "78213 in October 2026:")

    def test_none_and_one_are_said_as_words_do(self):
        self.assertEqual(sentences.card_brief(WORDS, "78263", crime("78263", "2024-12")).text, "78263 in December 2024: no offenses reported, too few to judge")
        self.assertEqual(sentences.card_brief(WORDS, "78263", crime("78263", "2026-10")).text, "78263 in October 2026: 1 offense reported, too few to judge")
        self.assertEqual(sentences.card_counted(WORDS, 2), "2 offenses reported")
        self.assertEqual(sentences.card_counted(WORDS, 1234), "1,234 offenses reported")

    def test_too_few_to_judge_gives_no_range(self):
        # The rule does not judge it, so the title sets it against nothing: not a range of 17 to 37, and not a usual none.
        for v in (crime("78239", "2026-10"), reading(rules.FEW, 0, 0, 0), reading(rules.FEW, 3, 2, 2)):
            self.assertEqual(sentences.card_reading(WORDS, v), "too few to judge")


class AReceiptsTitle(unittest.TestCase):
    """What was flagged, in one line: a zip's reported crime, its calls, one kind of call, or the whole city's crime."""

    def test_reported_crime_is_the_specs_own_example_with_the_year(self):
        self.assertEqual(sentences.card_receipt(WORDS, "78216", crime("78216", "2026-10")).text,
                         "78216: 411 offenses reported in October 2026, below its usual 443 to 583 for a second month")

    def test_the_whole_city_names_the_city_where_a_zip_names_the_zip(self):
        v = rules.judge(OFFENSES.city, "2024-11", OFFENSES.first)
        self.assertEqual(sentences.card_receipt(WORDS, None, v).text,
                         "San Antonio: 11,197 offenses reported in November 2024, below its usual 12,126 to 13,703 for a second month")

    def test_calls_and_one_kind_of_call(self):
        self.assertEqual(card(build.render_receipt(test_calls_receipt.PAGE["78213"]))["og:title"],
                         "78213: 1,993 police calls in August 2026, below its usual 2,078 to 2,453 for a second month")
        self.assertEqual(card(build.render_receipt(test_kind_receipt.SHOTS))["og:title"],
                         "78213: 32 shots fired or heard calls in September 2026, below its usual 48 to 101 for a second month")
        self.assertEqual(card(build.render_receipt(test_kind_receipt.PLAN))["og:title"],
                         "78213: 146 high-visibility crime plan calls in October 2025, above its usual 0 to 90 for a second month")
        # A kind is counted in the site's own words for it, and one call is one call.
        self.assertEqual(sentences.card_counted(WORDS, 1, kind="Shot Fired/Heard"), sentences.counted(WORDS, "Shot Fired/Heard", 1))
        self.assertEqual((sentences.card_counted(WORDS, 1, calls=True), sentences.card_counted(WORDS, 2041, calls=True)), ("1 police call", "2,041 police calls"))

    def test_a_usual_range_of_one_number_or_of_none(self):
        # A kind of call the city has only begun to use has no call in the 12 months before: "usually none", never "0 to 0".
        new = reading(rules.HIGH, 9, 0, 0)
        self.assertEqual(sentences.card_receipt(WORDS, "78218", new, kind="Automatic Crash Alert").text,
                         f'78218: {sentences.counted(WORDS, "Automatic Crash Alert", 9)} in February 2026, a second month where there are usually none')
        self.assertEqual(sentences.card_reading(WORDS, reading(rules.ABOVE, 9, 0, 0)), "where there are usually none")
        # And when all 12 months had the same count, the range is the one number.
        self.assertEqual(sentences.card_reading(WORDS, reading(rules.HIGH, 9, 2, 2)), "above its usual 2 for a second month")
        self.assertEqual(sentences.card_reading(WORDS, reading(rules.LOW, 0, 2, 2)), "below its usual 2 for a second month")
        self.assertEqual(sentences.card_reading(WORDS, reading(rules.ABOVE, 9, 2, 2)), "above its usual 2")
        self.assertEqual(sentences.card_reading(WORDS, reading(rules.BELOW, 0, 2, 2)), "below its usual 2")
        # A count cannot be below none, and no words say it is: the build stops.
        with self.assertRaises(KeyError):
            sentences.card_reading(WORDS, reading(rules.LOW, 0, 0, 0))


class OnEachKindOfPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {
            "brief": (build.render_brief(test_brief.PAGES["78213"]), "https://sazips.com/78213/2026-10"),
            "brief, too few to judge": (build.render_brief(test_brief.PAGES["78239"]), "https://sazips.com/78239/2026-10"),
            "receipt": (build.render_receipt(test_site.receipt("78216")), "https://sazips.com/78216/2026-10/offenses"),
            "receipt, calls": (build.render_receipt(test_calls_receipt.PAGE["78213"]), "https://sazips.com/78213/2026-08/calls"),
            "receipt, kind": (build.render_receipt(test_kind_receipt.SHOTS), "https://sazips.com/78213/2026-09/calls/shot-fired-heard"),
            "receipt, city": (build.render_receipt(test_city_receipt.PAGE["2024-11"]), "https://sazips.com/2024-11/offenses"),
        }
        for name, (context, render, _, at) in test_copies.PAGES.items():
            cls.pages[name] = (render(context), f"https://sazips.com/{at}")

    def test_the_head_gives_the_card_once_tag_by_tag(self):
        for name, (page, address) in self.pages.items():
            head = page[:page.index("</head>")]
            for tag in TAGS:
                self.assertEqual(head.count(f'<meta property="{tag}" content="'), 1, f"{name}: {tag}")
            self.assertEqual(head.count('<meta name="twitter:card" content="summary_large_image">'), 1, name)
            self.assertNotIn("og:", page[page.index("</head>"):], name)
            # After the page's own description, which a search engine reads.
            self.assertRegex(head, r'<meta name="description" content="[^"]*">\n<meta property="og:type" content="website">\n', name)
            tags = card(page)
            self.assertEqual((tags["og:type"], tags["og:site_name"]), ("website", "SA Zips"), name)
            self.assertTrue(tags["og:title"] and tags["og:description"], name)

    def test_the_address_is_the_pages_own_in_full(self):
        # An app does not read an address from where the page sits. It is the address the copy as text ends on.
        for name, (page, address) in self.pages.items():
            self.assertEqual(card(page)["og:url"], address, name)
        for name, (context, _, make, at) in test_copies.PAGES.items():
            self.assertTrue(make(context, "https://sazips.com", at).endswith(f"\nThis page: {self.pages[name][1]}\n"), name)

    def test_the_picture_is_the_one_plain_image_with_its_size_and_its_words(self):
        for name, (page, _) in self.pages.items():
            tags = card(page)
            self.assertEqual((tags["og:image"], tags["og:image:width"], tags["og:image:height"], tags["og:image:alt"]),
                             ("https://sazips.com/share.png", "1200", "630", "SA Zips. Police data, zip by zip."), name)

    def test_a_brief_gives_its_reported_crime_then_its_calls(self):
        tags = card(self.pages["brief"][0])
        self.assertEqual(tags["og:title"], "78213 in October 2026: 171 offenses reported, below its usual 197 to 265")
        self.assertEqual(tags["og:description"], f"Police calls in October: 2,041. Usual range 1,993 to 2,453. Inside its usual range. {RANKING}")
        # The line on calls is the one the brief's copy as text gives: said in one place.
        self.assertIn("\nPolice calls in October: 2,041. Usual range 1,993 to 2,453. Inside its usual range.", test_brief.PAGES["78213"]["text"])
        self.assertEqual(sentences.calls_line(WORDS, test_brief.TABLES and rules.judge(test_brief.TABLES.calls.by_zip["78213"], "2026-10", test_brief.TABLES.calls.first)),
                         "Police calls in October: 2,041. Usual range 1,993 to 2,453. Inside its usual range.")
        few = card(self.pages["brief, too few to judge"][0])
        self.assertEqual(few["og:title"], "78239 in October 2026: 28 offenses reported, too few to judge")
        self.assertEqual(few["og:description"], f"Police calls in October: 284. Usual range 260 to 336. Inside its usual range. {RANKING}")

    def test_a_receipt_gives_what_was_flagged_then_last_month(self):
        for name, context in (("receipt", test_site.receipt("78216")), ("receipt, calls", test_calls_receipt.PAGE["78213"]), ("receipt, kind", test_kind_receipt.SHOTS)):
            tags = card(self.pages[name][0])
            self.assertEqual(tags["og:description"], f'{context["last"]} {RANKING}', name)
            self.assertTrue(tags["og:title"].endswith(" for a second month"), name)
        self.assertEqual(card(self.pages["receipt"][0])["og:description"],
                         f"September was below its range too, with 387 against a usual 429 to 565. {RANKING}")
        # The whole city's says the city is compared only with its own past: it names no zip.
        city = card(self.pages["receipt, city"][0])
        self.assertEqual(city["og:description"], "October was below its range too, with 12,367 against a usual 12,530 to 14,159. "
                                                 "This is not a ranking. The city is compared only with its own past.")
        self.assertNotRegex(city["og:title"] + city["og:description"], r"\b78\d{3}\b")

    def test_a_front_page_gives_the_month_and_its_headline_then_the_city(self):
        tags = card(self.pages["front"][0])
        self.assertEqual(tags["og:title"], "October 2026: 48 of 51 zip codes had a normal October. Three didn't.")
        self.assertEqual(tags["og:description"], f"Citywide there were 10,593 offenses reported, inside the usual range and down 9% from last October. {RANKING}")
        self.assertEqual(card(self.pages["front, a quiet month"][0])["og:title"], "August 2026: All 51 zip codes had a normal August.")
        self.assertIn("unusually low against a usual 12,126 to 13,703", card(self.pages["front, the city flagged"][0])["og:description"])
        # An apostrophe is written so that the tag holds it, and an app reads it back.
        self.assertIn('content="October 2026: 48 of 51 zip codes had a normal October. Three didn&#39;t.">', self.pages["front"][0])

    def test_a_page_with_no_one_finding_gives_its_title_and_its_opening(self):
        for name in ("methods", "questions", "about", "corrections", "zips"):
            page = self.pages[name][0]
            tags = card(page)
            self.assertEqual(tags["og:title"], html.unescape(re.search(r"<title>(.*?)</title>", page).group(1)), name)
        for name in ("methods", "questions", "about", "corrections"):
            page = self.pages[name][0]
            self.assertEqual(card(page)["og:description"], html.unescape(re.search(r'<meta name="description" content="([^"]*)">', page).group(1)), name)
        # The list of every zip gives every zip, so it says what it is not.
        self.assertTrue(card(self.pages["zips"][0])["og:description"].endswith(f"each with a link to the city's records. {RANKING}"))

    def test_a_page_with_a_finding_says_it_in_the_cards_title_and_keeps_its_own_for_the_tab(self):
        for name in ("brief", "receipt", "receipt, calls", "receipt, kind", "receipt, city", "front"):
            page = self.pages[name][0]
            title = html.unescape(re.search(r"<title>(.*?)</title>", page).group(1))
            self.assertNotEqual(card(page)["og:title"], title, name)
            self.assertIn("SA Zips", title, name)                       # the tab names the site; the card has og:site_name for that
            self.assertNotIn("SA Zips", card(page)["og:title"], name)

    def test_the_page_that_answers_a_wrong_address_has_no_card(self):
        # It is served at whatever address was asked for, so it has none of its own to give.
        self.assertNotIn("og:", test_not_found.PAGE)
        self.assertNotIn("twitter:", test_not_found.PAGE)

    def test_no_card_names_the_site_as_anything_but_itself(self):
        # The mark and the cards must never suggest the city or the police.
        for name, (page, _) in self.pages.items():
            tags = card(page)
            self.assertNotRegex(tags["og:site_name"] + tags["og:image:alt"], r"(?i)official|city of|SAPD|police department", name)


class TheSite(unittest.TestCase):
    def test_the_first_page_gives_the_sites_own_address_and_the_picture_is_written_beside_it(self):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as none:
            written = build.build_front(test_copies.OFFENSES_PATH, test_copies.AREAS_PATH, test_copies.MONTH, test_copies.PULLED, out,
                                        latest=True, revisions=none, by_hand=none)
            out = Path(out)
            first, month = card((out / "index.html").read_text()), card((out / "2026-10" / "index.html").read_text())
            self.assertEqual((first["og:url"], month["og:url"]), ("https://sazips.com/", "https://sazips.com/2026-10"))
            self.assertEqual({key: value for key, value in first.items() if key != "og:url"}, {key: value for key, value in month.items() if key != "og:url"})
            # The picture every card names is at the top of the site, and it is the one drawn for the site.
            self.assertIn(out / build.SHARE, written)
            self.assertEqual((out / "share.png").read_bytes(), (build.LOGO / "share.png").read_bytes())
            self.assertEqual(first["og:image"], f"{build.SITE}/{build.SHARE}")
            self.assertNotIn("og:", (out / build.NOT_FOUND).read_text())


class ThePicture(unittest.TestCase):
    def test_it_is_a_png_of_the_size_the_cards_say(self):
        data = (build.LOGO / "share.png").read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual((width, height), (1200, 630))
        self.assertLess(len(data), 60_000)          # ink on paper: a small file, for a phone on a slow line


class TheMockups(unittest.TestCase):
    """The two mockups of a card: their words are the built card's. Their picture is the later version's, one for each page."""

    def words(self, name: str) -> list:
        text = (MOCKUPS / f"{name}.dc.html").read_text(encoding="utf-8")
        body = re.sub(r"<svg.*?</svg>", "", re.sub(r"<(script|style)[^>]*>.*?</\1>", "", text, flags=re.S), flags=re.S)
        return [html.unescape(w).strip() for w in re.findall(r">([^<]+)<", body) if w.strip()]

    def test_the_brief(self):
        tags = card(build.render_brief(test_brief.PAGES["78213"]))
        shown = self.words("AlmanacShareBrief")
        self.assertIn(tags["og:title"], shown)
        self.assertIn(tags["og:description"], shown)
        self.assertEqual(shown[-1], "sazips.com")

    def test_the_receipt(self):
        tags = card(build.render_receipt(test_site.receipt("78216")))
        shown = self.words("AlmanacShareReceipt")
        self.assertIn(tags["og:title"], shown)
        self.assertIn(tags["og:description"], shown)


if __name__ == "__main__":
    unittest.main()
