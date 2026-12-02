"""The About page: its words are the mockup's, and the two things the mockup left open are filled in.

The mockup had a placeholder for the project's address, which the owner chose on November 28, 2026, and one for the
link to the code, which the page leaves out until the code can be read. scripts/compare_page.py goes further and
compares the built page with design/mockups/AlmanacAbout.dc.html pixel by pixel; that needs a browser.
"""

import html
import re
import tempfile
import unittest
import urllib.parse
from pathlib import Path

from sazips import areas, counts, sentences
from sazips.site import build

FIXTURES = Path(__file__).parent / "fixtures"
OFFENSES_PATH = FIXTURES / "counts-2026-11-25" / "offenses.csv"
AREAS_PATH = FIXTURES / "areas-2026-11-25" / "areas.csv"
TYPES_PATH = FIXTURES / "types-2026-11-25" / "worked-examples.csv"
REPORTS_PATH = FIXTURES / "reports-2026-11-25" / "reports.csv"
WORDS = sentences.Words.load("en")
MONTH, PULLED = "2026-10", "2026-11-24"
PAGE = build.render_about(build.about_context(MONTH, PULLED, WORDS))
MOCKUP = (Path(__file__).parent.parent / "design" / "mockups" / "AlmanacAbout.dc.html").read_text()


def read(page: str) -> list:
    """Every run of words a reader sees on a page, in order."""
    body = re.sub(r"<svg.*?</svg>", "", page[page.index("<header"):page.index("</footer>")], flags=re.S)
    return [html.unescape(words).strip() for words in re.findall(r">([^<]+)<", body) if words.strip()]


class TheAboutPage(unittest.TestCase):
    def test_every_word_is_the_mockups(self):
        # But for the link to the code, which the mockup marks as still to come: the page has none until the code can be read.
        there = read(MOCKUP)
        self.assertIn("The code [link to come]", there)
        self.assertEqual(read(PAGE), [words for words in there if words != "The code [link to come]"])
        self.assertIn("<title>About | SA Zips</title>", PAGE)

    def test_the_address_is_the_projects_and_no_other_is_on_the_page(self):
        self.assertEqual(build.CONTACT, "contact@sazips.com")
        self.assertIn('Write to <a href="mailto:contact@sazips.com">contact@sazips.com</a>.', PAGE)
        self.assertEqual(set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", PAGE)), {"contact@sazips.com"})
        self.assertEqual(re.findall(r'href="(mailto:[^"]+)"', PAGE), ["mailto:contact@sazips.com"])
        self.assertIsNone(re.search(r"\(?\d{3}\)?[ -]\d{3}-\d{4}", PAGE))             # no phone number

    def test_the_maker_is_named_and_no_employer_is(self):
        self.assertIn('SA Zips is made by <a href="https://zoller.ai">Chris Zoller</a>, a software developer in San Antonio.', PAGE)
        self.assertEqual(sorted(set(re.findall(r'href="(https?://[^"]+)"', PAGE))), ["https://zoller.ai"])

    def test_it_says_what_the_site_is_and_whose_it_is_not(self):
        for words in ("Not affiliated with the City of San Antonio or the San Antonio Police Department.", "No ads, and nothing for sale.",
                      "Each zip is compared only with its own past, never with other zips.",
                      "Three things will not be added: rankings of zip codes, street addresses, and maps of single incidents.",
                      "Open Data SA, CC BY."):
            self.assertIn(words, html.unescape(PAGE))

    def test_the_code_is_linked_only_once_it_can_be_read(self):
        self.assertIsNone(build.CODE)
        self.assertIn('<div class="link-row"><a href="../methods">Methods</a></div>', PAGE)
        from unittest import mock
        with mock.patch.object(build, "CODE", "https://example.org/sa-zips"):
            page = build.render_about(build.about_context(MONTH, PULLED, WORDS))
        self.assertIn('<a href="../methods">Methods</a><a href="https://example.org/sa-zips">The code</a>', page)

    def test_where_its_links_open(self):
        self.assertIn('<a class="home" href="../">', PAGE)
        self.assertIn('<a class="text-link start" href="../corrections">Corrections log</a>', PAGE)
        self.assertEqual(re.findall(r'<a href="([^"]+)">[^<]+</a>', PAGE[PAGE.index("<nav"):PAGE.index("</nav>")]),
                         ["../questions", "../about", "../methods", "../corrections"])
        self.assertIn('<a href="../es/about" lang="es" hreflang="es">', PAGE)

    def test_it_is_dated_like_every_page(self):
        foot = PAGE[PAGE.index('<footer class="footer">'):]
        self.assertIn("How current this is", foot)
        self.assertIn("Records through October 31, 2026, as pulled from the city&#39;s files on November 24, 2026.", foot)
        self.assertIn("If the city later changes a number shown here, the corrections log says so.", foot)

    def test_the_newest_edition_writes_it_and_no_other_does(self):
        with tempfile.TemporaryDirectory() as out:
            written = build.build_front(OFFENSES_PATH, AREAS_PATH, MONTH, PULLED, out, latest=True)
            self.assertIn(Path(out) / "about" / "index.html", written)
            self.assertEqual((Path(out) / "about" / "index.html").read_text(), PAGE)
            self.assertNotIn(Path(out) / "about" / "index.html", build.build_front(OFFENSES_PATH, AREAS_PATH, "2026-09", PULLED, out))
            self.assertEqual((Path(out) / "about" / "index.html").read_text(), PAGE)
        self.assertNotIn("<script", PAGE)


class ReportAProblem(unittest.TestCase):
    """The About page says the link on a receipt fills in the zip, the month and the claim. It starts a letter that does."""

    def test_a_receipts_link_starts_a_letter_to_the_project_with_the_zip_the_month_and_the_claim(self):
        offenses, patrol = counts.load(OFFENSES_PATH), areas.load(AREAS_PATH)
        receipt = build.receipt_context(offenses, patrol, counts.load_types(TYPES_PATH, "offenses"), counts.load_reports(REPORTS_PATH),
                                        "78216", MONTH, PULLED, WORDS)
        address, _, rest = receipt["report"].partition("?")
        self.assertEqual(address, "mailto:contact@sazips.com")
        told = urllib.parse.parse_qs(rest, keep_blank_values=True, strict_parsing=True)
        self.assertEqual(told["subject"], ["A problem with a receipt: 78216, October 2026"])
        self.assertEqual(told["body"][0].split("\n"), ["Zip: 78216", "Month: October 2026",
                                                        "The receipt says: 78216 had 411 offenses reported in October. Its usual range is 443 to 583.",
                                                        "Page: https://sazips.com/78216/2026-10/offenses", "", "What looks wrong: "])
        self.assertNotIn(" ", receipt["report"])                                   # nothing in the link is left unescaped
        page = build.render_receipt(receipt)
        self.assertIn('<a class="text-link start report" href="mailto:contact@sazips.com?subject=A%20problem%20with%20a%20receipt', page)
        self.assertIn(">Report a problem with this receipt</a>", page)


if __name__ == "__main__":
    unittest.main()
