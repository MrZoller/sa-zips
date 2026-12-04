"""The not-found page: what a reader gets at an address the site has no page for.

Cloudflare Pages serves the file named 404.html at the top of a site, with "not found", for every such address.
A site uploaded without one has each of them answered with its first page instead, as if the address were right:
the first rebuild after a merge showed that, on December 1, 2026. The page has no mockup. Its words are fixed and
in the strings file, and because the host serves it at any address its links all start at the top of the site.
"""

import html
import re
import tempfile
import unittest
from pathlib import Path

from sazips import sentences
from sazips.site import build

FIXTURES = Path(__file__).parent / "fixtures"
OFFENSES_PATH = FIXTURES / "counts-2026-11-25" / "offenses.csv"
AREAS_PATH = FIXTURES / "areas-2026-11-25" / "areas.csv"
WORDS = sentences.Words.load("en")
UI = WORDS.raw("ui")
FIXED = UI["notfound"]
MONTH, PULLED = "2026-10", "2026-11-24"
PAGE = build.render_not_found(build.not_found_context(MONTH, PULLED, WORDS))


def read(page: str) -> list:
    """Every run of words a reader sees on the page, in order."""
    body = re.sub(r"<svg.*?</svg>", "", page[page.index("<body>"):], flags=re.S)
    return [html.unescape(words).strip() for words in re.findall(r">([^<]+)<", body) if words.strip()]


def links(page: str) -> list:
    return re.findall(r'(?:href|src)="([^"]*)"', page)


class TheNotFoundPage(unittest.TestCase):
    def test_every_word_is_from_the_strings_file(self):
        dated = [line.text for line in sentences.dates(WORDS, "2026-10-31", PULLED)]
        self.assertEqual(dated[0], "Records through October 31, 2026, as pulled from the city's files on November 24, 2026.")
        site = UI["site"]
        credit = site["credit"].format(maker="|").split("|")
        self.assertEqual(read(PAGE), [site["name"], site["other_language"], FIXED["kicker"], FIXED["headline"], FIXED["lead"], FIXED["home"],
                                      FIXED["foot"]["current"], *dated, FIXED["foot"]["source"],
                                      site["questions"], site["about"], site["methods"], site["corrections"],
                                      credit[0].strip(), site["maker"], credit[1].strip()])
        self.assertIn(f"<title>{FIXED['title']}</title>", PAGE)

    def test_it_says_there_is_no_page_and_no_more(self):
        # The page cannot know why the address has no page, so it gives no reason as the reason, and it states no figure.
        self.assertEqual(FIXED["headline"], "There is no page at this address.")
        self.assertEqual(FIXED["lead"], "The address may be mistyped, or it may be for a zip code or a month that SA Zips has no page for.")
        for words in (FIXED["kicker"], FIXED["headline"], FIXED["lead"], FIXED["home"]):
            self.assertIsNone(re.search(r"\d", words), words)

    def test_every_link_starts_at_the_top_of_the_site(self):
        # The host serves this one file at whatever address was asked for, /78000/2026-10 as much as /abuot. A link
        # written from where a page sits, as every other page's are, would open a different place from each.
        found = links(PAGE)
        self.assertGreater(len(found), 8)
        for address in found:
            self.assertTrue(address.startswith("/") and not address.startswith("//"), address)
        self.assertIn('<link rel="stylesheet" href="/assets/site.css">', PAGE)
        self.assertIn('<link rel="icon" href="/favicon.ico" sizes="32x32">', PAGE)

    def test_the_way_back_is_the_front_page(self):
        self.assertIn(f'<a class="button" href="/">{FIXED["home"]}</a>', PAGE)
        self.assertEqual(PAGE.count('class="button"'), 1)                       # one solid button a screen
        self.assertIn('<a class="home" href="/">', PAGE)                        # and the name in the top strip goes there too
        self.assertEqual(re.findall(r'<a href="([^"]+)">[^<]+</a>', PAGE[PAGE.index("<nav"):PAGE.index("</nav>")]),
                         ["/questions", "/about", "/methods", "/corrections"])
        self.assertIn('<a href="/es/2026-10/" lang="es" hreflang="es">', PAGE)

    def test_it_is_dated_credits_the_source_and_is_not_the_citys(self):
        # Every page is dated, with no exceptions, and every page credits Open Data SA and says whose site it is not.
        self.assertIn("Records through October 31, 2026, as pulled from the city&#39;s files on November 24, 2026.", PAGE)
        self.assertIn("If the city later changes a number shown here, the corrections log says so.", PAGE)
        self.assertIn("Not affiliated with the City of San Antonio.", PAGE)
        self.assertIn("Open Data SA, CC BY.", PAGE)
        self.assertEqual(FIXED["foot"], UI["questions"]["foot"])                # the questions page's footer, word for word

    def test_it_asks_no_third_party_for_anything(self):
        self.assertNotIn("<script", PAGE)
        self.assertEqual([address for address in links(PAGE) if "//" in address], [])
        self.assertIn('<div class="credit">A project by <a href="/about">Chris Zoller</a>.</div>', PAGE)

    def test_the_newest_edition_writes_it_at_the_top_of_the_site_and_no_other_does(self):
        with tempfile.TemporaryDirectory() as out:
            written = build.build_front(OFFENSES_PATH, AREAS_PATH, MONTH, PULLED, out, latest=True)
            self.assertIn(Path(out) / "404.html", written)
            self.assertEqual((Path(out) / "404.html").read_text(), PAGE)
            # An older month built afterwards leaves it alone: it is the site's page, dated by the newest edition.
            written = build.build_front(OFFENSES_PATH, AREAS_PATH, "2026-09", PULLED, out)
            self.assertNotIn(Path(out) / "404.html", written)
            self.assertEqual((Path(out) / "404.html").read_text(), PAGE)
        with tempfile.TemporaryDirectory() as out:
            build.build_front(OFFENSES_PATH, AREAS_PATH, "2026-09", PULLED, out)
            self.assertFalse((Path(out) / "404.html").exists())

    def test_the_first_page_is_never_written_without_it(self):
        # The two go together: a site with a first page and no not-found page answers a wrong address with the first page.
        with tempfile.TemporaryDirectory() as out:
            names = {str(path.relative_to(out)) for path in build.build_front(OFFENSES_PATH, AREAS_PATH, MONTH, PULLED, out, latest=True)}
            self.assertLessEqual({"index.html", build.NOT_FOUND}, names)
            self.assertEqual(build.NOT_FOUND, "404.html")                       # the name Cloudflare Pages looks for


if __name__ == "__main__":
    unittest.main()
