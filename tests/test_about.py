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
        # The link to the code too, since launch: until then the mockup marked it "[link to come]" and the page had none.
        there = read(MOCKUP)
        self.assertIn("The code", there)
        self.assertNotIn("link to come", MOCKUP)
        self.assertEqual(read(PAGE), there)
        self.assertIn("<title>About | SA Zips</title>", PAGE)

    def test_the_address_is_the_projects_and_no_other_is_on_the_page(self):
        self.assertEqual(build.CONTACT, "contact@sazips.com")
        self.assertIn('Write to <a href="mailto:contact@sazips.com">contact@sazips.com</a>.', PAGE)
        self.assertEqual(set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", PAGE)), {"contact@sazips.com"})
        self.assertEqual(re.findall(r'href="(mailto:[^"]+)"', PAGE), ["mailto:contact@sazips.com"])
        self.assertIsNone(re.search(r"\(?\d{3}\)?[ -]\d{3}-\d{4}", PAGE))             # no phone number

    def test_the_maker_is_named_and_no_employer_is(self):
        self.assertIn('<p class="body">SA Zips is made by Chris Zoller, a software developer in San Antonio.</p>', PAGE)

    def test_his_name_is_plain_words_here_and_the_one_link_that_leaves_the_site_is_to_the_code(self):
        # Every other page's credit opens this page for his name. Here it has nowhere to go: the project's address is
        # the one way to reach him. The page links one other site, since launch: where the code can be read.
        self.assertIn('<div class="credit">A project by Chris Zoller.</div>', PAGE)
        self.assertEqual(PAGE.count("Chris Zoller"), 2)
        self.assertEqual(re.findall(r'href="((?:https?:)?//[^"]*)"', PAGE), [build.CODE])

    def test_it_says_what_the_site_is_and_whose_it_is_not(self):
        for words in ("Not affiliated with the City of San Antonio or the San Antonio Police Department.", "No ads, and nothing for sale.",
                      "Each zip is compared only with its own past, never with other zips.",
                      "Three things will not be added: rankings of zip codes, street addresses, and maps of single incidents.",
                      "Open Data SA, CC BY."):
            self.assertIn(words, html.unescape(PAGE))

    def test_the_code_is_linked_since_launch_and_only_where_it_can_be_read(self):
        # The repository is public from launch, by the owner's choice of December 8, 2026, and the launch set the address.
        self.assertEqual(build.CODE, "https://github.com/MrZoller/sa-zips")
        self.assertIn('<div class="link-row"><a href="../methods">Methods</a><a href="https://github.com/MrZoller/sa-zips">The code</a></div>', PAGE)
        from unittest import mock
        with mock.patch.object(build, "CODE", None):        # with no address there is no link, as before launch
            page = build.render_about(build.about_context(MONTH, PULLED, WORDS))
        self.assertIn('<div class="link-row"><a href="../methods">Methods</a></div>', page)
        self.assertNotIn("github.com", page)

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


class TheCreditOnEveryOtherPage(unittest.TestCase):
    """The owner's choice of December 3, 2026: his name in a page's credit opens the About page, and no page links a
    site of his own."""

    CREDIT = re.compile(r'A project by <a href="([^"]+)">Chris Zoller</a>\.')
    ABOUT = re.compile(r'<nav class="site-nav"[^>]*>.*?<a href="([^"]+)">About</a>', re.S)

    @classmethod
    def setUpClass(cls):
        from tests import test_brief, test_calls_receipt, test_copies, test_kind_receipt, test_not_found, test_site
        cls.pages = {name: render(context) for name, (context, render, _, _) in test_copies.PAGES.items() if name != "about"}
        cls.pages["brief"] = build.render_brief(test_brief.PAGES["78213"])
        cls.pages["receipt"] = build.render_receipt(test_site.receipt("78216"))
        cls.pages["receipt, calls"] = build.render_receipt(test_calls_receipt.PAGE["78213"])
        cls.pages["receipt, kind"] = build.render_receipt(test_kind_receipt.SHOTS)
        cls.pages["not found"] = test_not_found.PAGE

    def test_his_name_opens_the_about_page_from_wherever_the_page_sits(self):
        self.assertGreaterEqual(len(self.pages), 12)
        for name, page in self.pages.items():
            # The footer's own link to the About page is written from where the page sits. The credit's is the same one.
            self.assertEqual(self.CREDIT.findall(page), self.ABOUT.findall(page), name)
            self.assertEqual(len(self.CREDIT.findall(page)), 1, name)

    def test_no_page_links_a_site_of_his_own(self):
        for name, page in {**self.pages, "about": PAGE}.items():
            self.assertNotIn("zoller.ai", page, name)
            for whole, address in re.findall(r'href="((?:https?:)?//([^"/]+)[^"]*)"', page):
                if whole == build.CODE:     # the project's code, since launch, on the two pages that say it is public
                    self.assertIn(name, ("about", "methods"))
                    continue
                self.assertIn(address, ("data.sanantonio.gov", "www.sa.gov", "gis.sanantonio.gov", "www.sanantonio.gov", "webapp3.sanantonio.gov"), name)
        self.assertFalse(hasattr(build, "MAKER"))

    def test_no_link_opens_a_new_tab(self):
        # The owner's choice of December 3, 2026: every link opens in the tab it is in, the city's records included,
        # so the Back button brings a reader back to the page.
        for name, page in {**self.pages, "about": PAGE}.items():
            self.assertNotRegex(page, r"<a\b[^>]*\btarget=", name)
            self.assertNotRegex(page, r"<base\b", name)
        self.assertNotIn("window.open", (build.HERE / "static" / "site.js").read_text())


class OnAWideScreen(unittest.TestCase):
    """The owner's choice of December 3, 2026: from 720 px wide the page is a sheet on a ground of `fill`, and the
    column inside it is as wide as it ever was."""

    CSS = (build.HERE / "static" / "site.css").read_text()

    def test_the_page_is_a_sheet_and_the_column_stays_a_phones(self):
        rules = re.findall(r"@media ([^{]*\(min-width: (\d+)px\)[^{]*)\{(.*?\})\s*\}", self.CSS, flags=re.S)
        self.assertEqual([(query.strip(), int(width)) for query, width, _ in rules], [("screen and (min-width: 720px)", 720)])    # never on paper
        inside = rules[0][2]
        self.assertRegex(inside, r"body \{ background: var\(--fill\); \}")
        sheet = re.search(r"\.page \{([^}]*)\}", inside).group(1)
        size = lambda name: int(re.search(rf"{name}: (\d+)px", sheet).group(1))
        column = int(re.search(r"\.column \{ max-width: (\d+)px", self.CSS).group(1))
        self.assertEqual(column, 480)
        # The sheet holds the column, the space at each side of it and its two edges, and no more: the column is not
        # squeezed by the edges and does not grow.
        self.assertRegex(self.CSS, r"\.page \{[^}]*box-sizing: border-box")
        self.assertEqual(size("max-width"), column + size("padding-left") + size("padding-right") + 2 * size("border-left"))
        self.assertEqual(re.findall(r"border-(?:left|right): 1px solid var\(--(\w+)\)", sheet), ["hairline", "hairline"])
        self.assertIn("margin: 0 auto", sheet)
        self.assertIn("min-height: 100vh", sheet)           # a short page's sheet still reaches the foot of the screen
        # Nothing else in the stylesheet changes with a wide screen: every other rule by width is for a narrow phone.
        self.assertEqual(len(re.findall(r"min-width: \d+px\)", self.CSS)), 1)


if __name__ == "__main__":
    unittest.main()
