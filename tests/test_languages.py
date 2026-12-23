"""The site in each of its languages (`--language`, `sentences.Words.load`, `spanish.site`).

English is the original. Each language is a site of its own, with the other's addresses: es.sazips.com/78213/2026-10
is the Spanish of sazips.com/78213/2026-10 (the spec, "A site of its own"). The builder is told a language and builds
that site whole: its words, the language its pages say they are in, its own addresses, and the link to the same page on
the other site.

These build the whole site once in each language, from the pinned tables, and hold what a Spanish page must be. What
an English page is, is held by each page's own tests: telling the builder a language changes none of them.
"""

import argparse
import contextlib
import dataclasses
import html
import io
import json
import re
import shutil
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

from sazips import sentences, spanish
from sazips.site import build, sitemap
from tests import test_methods, test_sitemap

MONTH, PULLED = test_methods.MONTH, test_methods.PULLED
FIXTURES = test_methods.FIXTURES
TOLD = [str(test_methods.COUNTS / "offenses.csv"), str(FIXTURES / "areas-2026-11-25" / "areas.csv"), MONTH, "--pulled", PULLED,
        "--types", str(test_methods.TYPES), "--reports", str(FIXTURES / "reports-2026-11-25" / "reports.csv"),
        "--groups", str(FIXTURES / "groups-2026-11-26" / "offense-groups.csv"), "--city-types", str(FIXTURES / "types-2026-11-25" / "city-offenses.csv"),
        "--calls", str(test_methods.COUNTS / "calls.csv"), "--kinds", str(test_methods.TYPES), "--waits", str(test_methods.CALL_TABLES / "waits.csv"),
        "--outcomes", str(test_methods.CALL_TABLES / "outcomes.csv"), "--starts", str(test_methods.CALL_TABLES / "starts.csv"),
        "--city-waits", str(test_methods.CALL_TABLES / "city-waits.csv"), "--editions", "2026-08", "2026-09", "2026-10", "--latest"]
ENGLISH, SPANISH = "https://sazips.com", "https://es.sazips.com"
LINK = re.compile(r'<a href="([^"]*)" lang="([a-z]+)" hreflang="([a-z]+)">([^<]*)</a>')
SITES = {}          # each language's site, as built: {address under the site: the file's text}
FOLDERS = []


def setUpModule():
    for language in ("en", "es"):
        folder = tempfile.mkdtemp(prefix=f"sazips-{language}-")
        FOLDERS.append(folder)
        with contextlib.redirect_stdout(io.StringIO()):
            assert build.main(TOLD + ["--out", folder, "--language", language]) == 0
        SITES[language] = {str(path.relative_to(folder)): path.read_text(encoding="utf-8")
                           for path in sorted(Path(folder).rglob("*")) if path.suffix in (".html", ".txt", ".json")}


def tearDownModule():
    for folder in FOLDERS:
        shutil.rmtree(folder, ignore_errors=True)


def pages(language: str) -> dict:
    return {at: text for at, text in SITES[language].items() if at.endswith(".html")}


def strings(table: dict, at: str = ""):
    for key, value in table.items():
        if isinstance(value, dict):
            yield from strings(value, f"{at}{key}.")
        elif isinstance(value, str):
            yield at + key, value


class TheBuilderIsToldALanguage(unittest.TestCase):
    def test_each_language_builds_the_same_pages_at_the_same_addresses(self):
        self.assertEqual(sorted(SITES["es"]), sorted(SITES["en"]))
        self.assertGreater(len(pages("es")), 10)                # the front page, the list, briefs, receipts and the site's own pages
        for kind in (f"{MONTH}/index.html", "78213/2026-10/index.html", "methods/index.html", "questions/index.html", "about/index.html",
                     "corrections/index.html", "404.html", f"{MONTH}/zips/index.html", "llms.txt", "78213/2026-10.json", "78213/2026-10.txt"):
            self.assertIn(kind, SITES["es"])
        self.assertTrue(any(at.endswith("/offenses/index.html") for at in SITES["es"]))         # a receipt

    def test_every_page_says_the_language_it_is_in(self):
        for language in ("en", "es"):
            for at, page in pages(language).items():
                self.assertIn(f'<html lang="{language}">', page, at)

    def test_a_language_the_site_is_not_written_in_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            build.main(TOLD + ["--out", "nowhere", "--language", "fr"])
        with self.assertRaisesRegex(ValueError, "written in English and Spanish, and has no words for 'fr'"):
            sentences.Words.load("fr")

    def test_english_is_the_language_when_none_is_told(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build.main(TOLD + ["--out", folder]), 0)
            for at, text in SITES["en"].items():
                self.assertEqual((Path(folder) / at).read_text(encoding="utf-8"), text, at)


class TheWordsOfASpanishPage(unittest.TestCase):
    def test_they_are_the_spanish_file_laid_over_the_english_one(self):
        words = sentences.Words.load("es")
        self.assertEqual((words.language, sentences.Words.load("en").language), ("es", "en"))
        self.assertEqual(words.raw("ui.site.tagline"), "Datos policiales por código postal")
        self.assertEqual(words.offense("Larceny/Theft Offenses")["label"], "Hurto")
        self.assertEqual(sorted(dict(strings(words.raw("ui")))), sorted(dict(strings(sentences.Words.load("en").raw("ui")))))

    def test_a_part_that_waits_on_the_owner_stops_the_build(self):
        with mock.patch.object(spanish, "still_open", return_value=["The brief"]):
            with self.assertRaisesRegex(ValueError, "only from parts the owner has approved, and these wait on him: The brief"):
                sentences.Words.load("es")
            with contextlib.redirect_stderr(io.StringIO()) as said, tempfile.TemporaryDirectory() as folder:
                self.assertEqual(build.main(TOLD + ["--out", folder, "--language", "es"]), 2)
                self.assertEqual(list(Path(folder).rglob("*.html")), [])            # and nothing is written
            self.assertIn("these wait on him: The brief", said.getvalue())

    def test_a_string_still_in_english_stops_the_build(self):
        whole = spanish.load()
        without = {**whole, "ui": {**whole["ui"], "site": {name: text for name, text in whole["ui"]["site"].items() if name != "tagline"}}}
        with mock.patch.object(spanish, "load", return_value=without):
            with self.assertRaisesRegex(ValueError, "the Spanish file does not hold ui.site.tagline"):
                sentences.Words.load("es")

    def test_no_english_sentence_is_left_on_a_spanish_page(self):
        """Every fixed English sentence of three words or more that the Spanish says another way: none is in any page,
        copy as text or data file of the Spanish site. The city's own names stay in English, and are not sentences of the site's."""
        english, ours = dict(strings(sentences.Words.load("en").table)), dict(strings(sentences.Words.load("es").table))
        fixed = {key: text for key, text in english.items()
                 if "{" not in text and len(text.split()) >= 3 and not key.startswith(("names.", "ui.translation.")) and ours.get(key) != text}
        self.assertGreater(len(fixed), 300)
        files = {at: html.unescape(text) for at, text in SITES["es"].items()}
        left = sorted({key for key, text in fixed.items() for page in files.values() if text in page})
        self.assertEqual(left, [])
        shown = sum(1 for text in fixed.values() if any(html.unescape(text) in html.unescape(page) for page in SITES["en"].values()))
        self.assertGreater(shown, 200)          # and the English site does show them: the search is not an empty one

    def test_a_month_that_opens_a_label_has_its_capital(self):
        """Spanish writes a month small. A label that opens with one, in the top strip and in the month picker, is given its capital."""
        spanish_words, english = sentences.Words.load("es"), sentences.Words.load("en")
        self.assertEqual(spanish_words.raw("ui.site.edition"), "{month} de {year}")
        self.assertEqual([build.edition_label(words, "2026-09") for words in (spanish_words, english)], ["Septiembre de 2026", "September 2026"])
        front = pages("es")[f"{MONTH}/index.html"]
        self.assertIn('<div class="strip"><span>Octubre de 2026</span>', front)
        picked = re.findall(r"<option[^>]*>([^<]+)</option>", front)
        self.assertEqual(picked[:3], ["Octubre de 2026", "Septiembre de 2026", "Agosto de 2026"])
        self.assertIn("<span>Octubre de 2026</span>", pages("es")["78213/2026-10/index.html"])
        self.assertIn("tuvieron un octubre normal", html.unescape(front))       # inside a sentence a month stays small
        self.assertIn("octubre de 2026", SITES["es"]["llms.txt"])                # and after other words: "SA Zips · portada · octubre de 2026"


class TheAddressesOfASpanishPage(unittest.TestCase):
    def test_its_link_to_english_names_the_same_page_on_the_english_site_in_full(self):
        """The two are sites of their own, so the link gives host and path. The site's first page and its not-found page
        send a reader to the month's front page, as they do in English."""
        for at, page in pages("es").items():
            (found,) = LINK.findall(page)
            where = at.removesuffix("index.html").rstrip("/")
            expected = f"{ENGLISH}/{MONTH}/" if at in ("index.html", "404.html", f"{MONTH}/index.html") else f"{ENGLISH}/{where}"
            self.assertEqual(found, (expected, "en", "en", "English"), at)

    def test_the_english_link_still_points_under_its_own_site(self):
        """Until the Spanish site is built and answers, the Español link opens the English site's not-found page. It names no other host."""
        for at, page in pages("en").items():
            (found,) = LINK.findall(page)
            self.assertEqual(found[1:], ("es", "es", "Español"), at)
            self.assertRegex(found[0], r"^(\.\./)*es/|^/es/", at)
            self.assertNotIn("es.sazips.com", page, at)
        self.assertEqual(LINK.findall(pages("en")["78213/2026-10/index.html"])[0][0], "../../es/78213/2026-10")

    def test_every_other_address_it_gives_is_the_spanish_sites_own(self):
        for at, text in SITES["es"].items():
            there = text.count(ENGLISH)                 # a page's one link to English, which its copy as text gives too
            held = 1 if 'id="page-text"' in text else 0     # and a brief or a receipt holds its copy, for the button that copies it
            self.assertEqual(there, 0 if at.endswith(".json") else 1 + held, at)
        brief = pages("es")["78213/2026-10/index.html"]
        self.assertIn(f'<meta property="og:url" content="{SPANISH}/78213/2026-10">', brief)
        self.assertIn(f'<meta property="og:image" content="{SPANISH}/share.png">', brief)
        self.assertIn(f"Cómo citar: SA Zips, código postal 78213, octubre de 2026, {SPANISH}/78213/2026-10.", SITES["es"]["78213/2026-10.txt"])
        self.assertIn(f"]({SPANISH}/2026-10.txt)", SITES["es"]["llms.txt"])
        for at, text in SITES["en"].items():
            self.assertNotIn(SPANISH, text, at)

    def test_a_data_file_says_its_language_and_gives_its_own_sites_addresses(self):
        for language, site in (("en", ENGLISH), ("es", SPANISH)):
            files = {at: json.loads(text) for at, text in SITES[language].items() if at.endswith(".json")}
            self.assertGreater(len(files), 4)
            for at, data in files.items():
                self.assertEqual(data["language"], language, at)
                self.assertEqual(data["page"], f"{site}/{at.removesuffix('.json')}", at)
        ours, theirs = (json.loads(SITES[language]["78213/2026-10.json"]) for language in ("es", "en"))
        self.assertEqual(sorted(ours), sorted(theirs))                           # the names are the same in every language


class TheLineThatSaysAPageIsATranslation(unittest.TestCase):
    """The owner's choices of December 5 and 6, 2026: the line sits at the foot of every Spanish page, above the credit; its link starts a
    letter to the project's address with the page's own address in it; the About page says how the Spanish was made; the index for
    agents says the site is a translation, in the line's own words; and a data file is left as it is."""

    LINE = "Esta página es una traducción del inglés y puede tener errores. Si las dos no dicen lo mismo, guíese por la página en inglés."
    FOOT = re.compile(r'<div class="translated">([^<]*) <a href="([^"]*)">([^<]*)</a></div>\n<div class="credit">')

    def own(self, at: str) -> str:
        """Where a page sits under its site, as its letter names it."""
        if at in ("index.html", f"{MONTH}/index.html"):
            return f"{MONTH}/"
        return at if at == "404.html" else at.removesuffix("index.html").rstrip("/")

    def foot(self, page: str, at: str) -> None:
        """The line is on a Spanish page once, right above the credit and in the same foot."""
        (found,) = self.FOOT.findall(page)
        self.assertEqual((found[0], found[2]), (self.LINE, "Reportar un problema con la traducción"), at)
        self.assertEqual(page.count('class="translated"'), 1, at)
        credit = page.index("Un proyecto de")
        self.assertLess(page.index('class="translated"'), credit, at)
        self.assertNotIn("</footer>", page[page.index('class="translated"'):credit], at)

    def letter(self, page: str, own: str, at: str) -> None:
        """Its link starts a letter to the project's address that names the page, with one line for the reader to finish."""
        href = html.unescape(self.FOOT.findall(page)[0][1])
        to, _, rest = href.partition("?")
        told = urllib.parse.parse_qs(rest, keep_blank_values=True)
        self.assertEqual(to, "mailto:contact@sazips.com", at)
        self.assertEqual(told["subject"], ["Un problema con la traducción"], at)
        self.assertEqual(told["body"], [f"Página: {SPANISH}/{own}\n\nQué se ve mal: "], at)

    def copied(self, text: str, english: str, at: str) -> None:
        """A copy carries the line with the lines every page ends on, then the same page on the English site, then how to cite the page."""
        lines = text.split("\n")
        self.assertEqual(lines.count(self.LINE), 1, at)
        here = lines.index(self.LINE)
        self.assertEqual(lines[here + 1:here + 3], [f"English: {english}", ""], at)
        self.assertTrue(lines[here + 3].startswith("Cómo citar: "), at)
        self.assertNotEqual(lines[here - 1], "", at)
        self.assertNotIn("Reportar un problema con la traducción", text, at)

    def test_every_spanish_page_carries_it_once_right_above_the_credit(self):
        for at, page in pages("es").items():
            self.foot(page, at)

    def test_its_link_starts_a_letter_to_the_projects_address_that_names_the_page(self):
        for at, page in pages("es").items():
            self.letter(page, self.own(at), at)
        words = sentences.Words.load("es")
        self.assertEqual(sentences.translation_mail(words, "https://es.sazips.com/about"),
                         ["Un problema con la traducción", "Página: https://es.sazips.com/about", "Qué se ve mal: "])

    def test_no_english_page_copy_or_data_file_carries_any_of_it(self):
        english = sentences.Words.load("en")
        self.assertIsNone(sentences.translated(english))
        self.assertIsNone(build.translated(english, "about"))
        self.assertEqual(sentences.copy_translated(english, "anywhere"), [])
        own = english.raw("ui.translation")
        for at, text in SITES["en"].items():
            self.assertNotIn("translated", text, at)
            for words in (own["line"], own["report"], own["about"]["term"] + "<", own["about"]["text"], own["mail"]["subject"]):
                self.assertNotIn(words, html.unescape(text), at)

    def test_a_spanish_copy_as_text_carries_the_line_and_then_the_english_page(self):
        """A copy has no top strip, so it gives the page the line says to go by, as a copy gives each link: its words and its address in full.
        The link that starts a letter steers the page, and is not in a copy, as a receipt's "Report a problem" is not."""
        copies = {at: text for at, text in SITES["es"].items() if at.endswith(".txt") and at != "llms.txt"}
        self.assertGreater(len(copies), 10)
        for at, text in copies.items():
            where = at.removesuffix(".txt")
            self.copied(text, f"{ENGLISH}/{where}/" if where == MONTH else f"{ENGLISH}/{where}", at)

    def test_the_citys_receipt_a_zips_calls_and_a_kind_of_calls_carry_it_too(self):
        """The month the site is built for above flags no city, no zip's calls and no kind of call. Each of those receipts is built here in
        Spanish, from the month and the brief its own tests use."""
        from tests import test_brief, test_calls_receipt, test_city_receipt, test_kind_receipt, test_site
        calls = {"78213": test_calls_receipt.LOW, "78239": dataclasses.replace(test_brief.BRIEFS["78239"], month="2026-08")}
        with tempfile.TemporaryDirectory() as folder:
            build.build_front(test_site.OFFENSES_PATH, test_site.AREAS_PATH, "2024-11", test_city_receipt.PULLED, folder, language="es",
                              types_path=test_site.TYPES_PATH, reports_path=test_site.REPORTS_PATH, city_types_path=test_city_receipt.CITY_TYPES_PATH)
            with mock.patch.object(build.brief_module, "build", lambda tables, zip_code, month: calls[zip_code]):
                build.build_briefs(test_brief.TABLES, test_brief.AREAS_PATH, "2026-08", test_brief.PULLED, folder, language="es")
            with mock.patch.object(build.brief_module, "build", lambda tables, zip_code, month: test_kind_receipt.SHOTS_BRIEF):
                build.build_briefs(test_brief.TABLES, test_brief.AREAS_PATH, "2026-09", test_brief.PULLED, folder, zips=["78213"], language="es")
            for where in ("2024-11/offenses", "78213/2026-08/calls", "78213/2026-09/calls/shot-fired-heard"):
                page = (Path(folder) / where / "index.html").read_text(encoding="utf-8")
                self.assertIn('<html lang="es"', page, where)
                self.foot(page, where)
                self.letter(page, where, where)
                self.copied((Path(folder) / f"{where}.txt").read_text(encoding="utf-8"), f"{ENGLISH}/{where}", where)

    def test_the_spanish_index_for_agents_says_the_site_is_a_translation(self):
        lines = SITES["es"]["llms.txt"].split("\n")
        here = lines.index(self.LINE)
        self.assertEqual(lines[here + 1:here + 3], [f"English: {ENGLISH}/llms.txt", ""])
        self.assertLess(here, lines.index("### Cómo leer esto"))                           # before anything is read by it
        self.assertNotIn("translation", SITES["en"]["llms.txt"])

    def test_the_spanish_about_page_says_how_the_spanish_was_made(self):
        entry = sentences.Words.load("es").raw("ui.translation.about")
        self.assertEqual(entry["term"], "Esta traducción")
        about = html.unescape(pages("es")["about/index.html"])
        row = f'<div class="entry"><span class="term">{entry["term"]}</span><span class="body">{entry["text"]}</span></div>'
        self.assertEqual(about.count(row), 1)
        terms = re.findall(r'<div class="entry"><span class="term">([^<]*)</span>', about)
        self.assertEqual(terms[:5], ["Independiente", "No comercial", "No es un ranking", "Abierto", "Esta traducción"])
        self.assertIn(f'{entry["term"]}: {entry["text"]}', SITES["es"]["about.txt"])
        english = re.findall(r'<div class="entry"><span class="term">([^<]*)</span>', pages("en")["about/index.html"])
        self.assertEqual(english, ["Independent", "Non-commercial", "Not a ranking", "Open"])
        self.assertEqual(terms, ["Independiente", "No comercial", "No es un ranking", "Abierto", "Esta traducción"])

    def test_a_data_file_is_left_as_it_is(self):
        """It says its language, and its names are the same in both: nothing in it says it is a translation."""
        for at, text in SITES["es"].items():
            if at.endswith(".json"):
                self.assertNotIn("traducción", text, at)
                self.assertNotIn("translat", text, at)

    def test_the_link_is_left_off_a_printed_page_and_the_line_is_not(self):
        css = (build.HERE / "static" / "site.css").read_text(encoding="utf-8")
        printed = css[css.index("@media print"):]
        hidden = printed[:printed.index("{ display: none; }")]
        self.assertIn(".translated a,", hidden)
        self.assertNotRegex(hidden, r"\.translated[ ,]*(?!a)[,{]")

    def test_the_links_room_stops_short_of_the_credit(self):
        """The credit under the line holds a link of its own. The room over the link lies on the line's own words, and the room under it is
        real space, so the two links never meet. 13 px each way makes 45 px in a receipt's small print and 49 px in every other foot: the
        brand book asks for 44. At 12 px each way a receipt's was 43, and with the room under it taken back it lay over the credit's link."""
        css = (build.HERE / "static" / "site.css").read_text(encoding="utf-8")
        self.assertIn(".translated a { text-decoration: underline; display: inline-block; padding: 13px 0; margin: -13px 0 0; }", css)
        self.assertEqual(css.count(".translated a {"), 1)


class ASiteToldWhereTheOtherIs(unittest.TestCase):
    """Each language is a site of its own, and a page's language link names the other site in full. A build told where the
    other site is served links there, so that a preview of one opens the preview of the other (`--other-site`). Nothing
    else on a page goes by it: a copy as text and a data file name every page by its own address."""

    OTHER = {"en": "https://preview.sazips-es.pages.dev", "es": "https://preview.sazips.pages.dev"}
    TOLD, FOLDERS = {}, []

    @classmethod
    def setUpClass(cls):
        for language, other in cls.OTHER.items():
            folder = tempfile.mkdtemp(prefix=f"sazips-told-{language}-")
            cls.FOLDERS.append(folder)
            with contextlib.redirect_stdout(io.StringIO()):
                assert build.main(TOLD + ["--out", folder, "--language", language, "--other-site", other]) == 0
            cls.TOLD[language] = {str(path.relative_to(folder)): path.read_text(encoding="utf-8")
                                  for path in sorted(Path(folder).rglob("*")) if path.suffix in (".html", ".txt", ".json")}

    @classmethod
    def tearDownClass(cls):
        for folder in cls.FOLDERS:
            shutil.rmtree(folder, ignore_errors=True)

    def same_page(self, at: str) -> str:
        """Where a page's language link leads, under the other site: the same page, or the month's front page from the first
        page and from the not-found page, which is served at any address."""
        if at in ("index.html", "404.html", f"{MONTH}/index.html"):
            return f"{MONTH}/"
        return at.removesuffix("index.html").rstrip("/")

    def test_every_page_links_the_same_page_on_the_site_it_was_told(self):
        for language, other in self.OTHER.items():
            pages_told = {at: text for at, text in self.TOLD[language].items() if at.endswith(".html")}
            self.assertGreater(len(pages_told), 10)
            for at, page in pages_told.items():
                (found,) = LINK.findall(page)
                code, label = ("es", "Español") if language == "en" else ("en", "English")
                self.assertEqual(found, (f"{other}/{self.same_page(at)}", code, code, label), f"{language} {at}")

    def test_nothing_else_on_either_site_changes(self):
        for language in self.OTHER:
            told, plain = self.TOLD[language], SITES[language]
            self.assertEqual(sorted(told), sorted(plain), language)
            for at, text in told.items():
                if at.endswith(".html"):
                    link = lambda page: LINK.sub(lambda found: found.group(0).replace(found.group(1), "", 1), page)
                    self.assertEqual(link(text), link(plain[at]), f"{language} {at}")
                    self.assertNotEqual(text, plain[at], f"{language} {at}")
                else:
                    self.assertEqual(text, plain[at], f"{language} {at}")           # a copy as text and a data file say nothing of a preview

    def test_a_spanish_copy_still_names_the_english_page_by_its_own_address(self):
        """The link a reader taps opens the preview. What a copy says is where the page is, as it says of itself."""
        told = self.TOLD["es"]
        self.assertIn(f"English: {ENGLISH}/78213/2026-10\n", told["78213/2026-10.txt"])
        self.assertIn(f"English: {ENGLISH}/about\n", told["about.txt"])
        self.assertIn(f"English: {ENGLISH}/llms.txt\n", told["llms.txt"])
        for at, text in told.items():
            if not at.endswith(".html"):
                self.assertNotIn("pages.dev", text, at)

    def test_not_told_a_spanish_page_names_sazips_com_and_an_english_page_stays_under_es(self):
        english, spanish = build.site_words("en"), build.site_words("es")
        self.assertEqual((english.other_site, spanish.other_site, sentences.Words.load("en").other_site), (None, None, None))
        self.assertEqual(build.other_language(english, "../../", "78213/2026-10"), {"label": "Español", "code": "es", "href": "../../es/78213/2026-10"})
        self.assertEqual(build.other_language(spanish, "../../", "78213/2026-10"), {"label": "English", "code": "en", "href": f"{ENGLISH}/78213/2026-10"})
        told = build.site_words("en", SPANISH)                # at launch: the English site is told the Spanish site's own address
        self.assertEqual(build.other_language(told, "../../", "78213/2026-10")["href"], f"{SPANISH}/78213/2026-10")

    def test_only_https_and_a_host_can_be_where_a_site_is(self):
        """The address starts a link on every page, so nothing else is written there."""
        for good in ("https://es.sazips.com", "https://sazips.com", "https://preview.sazips-es.pages.dev", "https://edition-2026-11.sazips.pages.dev"):
            self.assertEqual(build.site_address(good), good)
        for bad in ("http://es.sazips.com", "https://es.sazips.com/", "https://es.sazips.com/es", "es.sazips.com", "https://ES.sazips.com",
                    "https://es.sazips.com?x=1", "https://es.sazips.com#top", "javascript:alert(1)", "https://", "https://a b", "//es.sazips.com",
                    "https://es.sazips.com\n", "https://-es.sazips.com", "https://es.sazips.com.", ""):
            with self.assertRaises(argparse.ArgumentTypeError, msg=bad):
                build.site_address(bad)
        with self.assertRaises(argparse.ArgumentTypeError):
            build.site_words("en", "http://es.sazips.com")
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(io.StringIO()) as said:
            with self.assertRaises(SystemExit):
                build.main(TOLD + ["--out", folder, "--other-site", "http://es.sazips.com"])
            self.assertEqual(list(Path(folder).iterdir()), [])              # refused before anything is written
        self.assertIn("is not where a site is served", said.getvalue())


class ThePicturesWithWordsInThem(unittest.TestCase):
    """Two pictures have words in them: the dated postmark, which names its month, and the picture a shared link's card shows, which says
    the site's line. Each is drawn once for each language (scripts/mkmark.py, scripts/mkshare.py), English in the folder of the mark and
    Spanish in a folder of its own there, and each site is built with its own (`build.drawn`)."""

    ENGLISH = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
    SPANISH = "ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC".split()

    def test_the_postmark_says_the_months_short_name_in_capitals(self):
        """No word of its own: the name an axis of the site's charts gives the month, which the owner approved with the words every page
        shares. So four months of the twelve are drawn differently in Spanish, and eight are the same letters."""
        for language, letters in (("en", self.ENGLISH), ("es", self.SPANISH)):
            words = sentences.Words.load(language)
            self.assertEqual([sentences.postmark_letters(words, f"2026-{number:02d}") for number in range(1, 13)], letters, language)
            self.assertEqual([name.upper() for name in words.raw("months.short.names")], letters, language)
        self.assertEqual([number for number in range(1, 13) if self.ENGLISH[number - 1] != self.SPANISH[number - 1]], [1, 4, 8, 12])
        self.assertEqual(sentences.postmark_label(sentences.Words.load("en"), "2026-08"), "Postmark: San Antonio, Texas, August 2026")
        self.assertEqual(sentences.postmark_label(sentences.Words.load("es"), "2026-08"), "Matasellos: San Antonio, Texas, agosto de 2026")

    def test_the_sites_languages_are_the_ones_it_has_a_site_for(self):
        self.assertEqual(tuple(build.SITES), sentences.LANGUAGES)
        self.assertEqual(sentences.LANGUAGES[0], "en")                           # the original first
        self.assertEqual(build.drawn(build.LOGO, "en", "share.png"), build.LOGO / "share.png")
        self.assertEqual(build.drawn(build.LOGO, "es", "share.png"), build.LOGO / "es" / "share.png")

    def test_every_mark_is_drawn_in_each_language_and_says_which_month_it_is(self):
        """A mark's letters are outlines, which no test can read. What the file says in place of the picture is written by the same run from
        the same strings, so a file that says "agosto de 2026" was drawn for Spanish and for August."""
        english = sorted(path.name for path in build.LOGO.glob("postmark-20*.svg"))
        self.assertGreater(len(english), 40)
        for language in sentences.LANGUAGES:
            words = sentences.Words.load(language)
            folder = build.drawn(build.LOGO, language, "")
            self.assertEqual(sorted(path.name for path in folder.glob("postmark-20*.svg")), english, language)      # no month in one language only
            for name in english:
                month = name.removeprefix("postmark-").removesuffix(".svg")
                text = (folder / name).read_text(encoding="utf-8")
                said = sentences.postmark_label(words, month)
                self.assertIn(f'aria-label="{said}"><title>{said}</title>', text, f"{language} {month}")

    def test_a_spanish_mark_is_another_drawing_only_where_the_months_letters_differ(self):
        english, spanish = sentences.Words.load("en"), sentences.Words.load("es")
        other = set()
        for path in sorted(build.LOGO.glob("postmark-20*.svg")):
            month = path.name.removeprefix("postmark-").removesuffix(".svg")
            same_letters = sentences.postmark_letters(english, month) == sentences.postmark_letters(spanish, month)
            self.assertEqual(build.postmark(month, build.LOGO, "en") == build.postmark(month, build.LOGO, "es"), same_letters, month)
            if not same_letters:
                other.add(month[5:])
        self.assertEqual(sorted(other), ["01", "04", "08", "12"])

    def test_a_front_page_is_set_with_the_mark_of_its_language(self):
        from tests import test_site
        for language in sentences.LANGUAGES:       # August: AUG in one, AGO in the other
            words = sentences.Words.load(language)
            context = build.front_context(test_site.OFFENSES, test_site.AREAS, "2026-08", test_site.PULLED, words)
            self.assertEqual(context["postmark"]["inner"], build.postmark("2026-08", build.LOGO, language), language)
            self.assertEqual(context["postmark"]["label"], sentences.postmark_label(words, "2026-08"), language)
            page = build.render_front(context)
            self.assertIn(f'aria-label="{context["postmark"]["label"]}">{context["postmark"]["inner"]}</svg>', page, language)
            self.assertNotIn("<title>", context["postmark"]["inner"], language)        # the page says it once, in the label
        self.assertNotEqual(build.postmark("2026-08", build.LOGO, "en"), build.postmark("2026-08", build.LOGO, "es"))
        for language in sentences.LANGUAGES:       # and the site as built above, for its month
            self.assertIn(build.postmark(MONTH, build.LOGO, language), SITES[language][f"{MONTH}/index.html"], language)

    def test_a_month_whose_mark_is_not_drawn_in_the_language_is_refused(self):
        """Never the English mark on a Spanish page: the builder stops and says how to draw the one it lacks."""
        with tempfile.TemporaryDirectory() as folder:
            shutil.copy(build.LOGO / "postmark-2026-08.svg", folder)
            self.assertIn("<circle", build.postmark("2026-08", Path(folder), "en"))
            with self.assertRaisesRegex(FileNotFoundError, r"es/postmark-2026-08\.svg is missing: draw it with scripts/mkmark\.py"):
                build.postmark("2026-08", Path(folder), "es")

    def test_each_site_gets_the_picture_drawn_for_its_language(self):
        pictures = {}
        for language, folder in zip(sentences.LANGUAGES, FOLDERS):
            data = pictures[language] = (Path(folder) / build.SHARE).read_bytes()
            self.assertEqual(data, build.drawn(build.LOGO, language, build.SHARE).read_bytes(), language)
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n", language)
            self.assertEqual((int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")), (1200, 630), language)
            self.assertLess(len(data), 60_000, language)            # ink on paper: a small file, for a phone on a slow line
            self.assertIn(f'<meta property="og:image" content="{build.SITES[language]}/share.png">', SITES[language]["78213/2026-10/index.html"])
        self.assertNotEqual(pictures["en"], pictures["es"])
        # The Spanish picture is drawn with the name and the site's line as they stand here. When either changes, this fails:
        # draw the picture again (scripts/mkshare.py), look at it, and then change these two lines.
        spanish = sentences.Words.load("es")
        self.assertEqual((spanish.raw("ui.site.name"), spanish.raw("ui.site.tagline")), ("SA Zips", "Datos policiales por código postal"))
        self.assertEqual(sentences.card_picture(spanish), "SA Zips. Datos policiales por código postal.")

    def test_the_icons_have_no_words_and_are_the_same_for_both(self):
        for name in build.ICONS:
            english, spanish = (Path(folder) / name for folder in FOLDERS)
            self.assertEqual(english.read_bytes(), spanish.read_bytes(), name)
            self.assertFalse(build.drawn(build.LOGO, "es", name).exists(), name)      # no cut of its own


def declared(css: str, selector: str, inside: bool = False) -> dict:
    """What the stylesheet's one rule for a selector declares, {property: value}: its own rule, or the one inside a block for a medium."""
    (found,) = re.findall(rf"^{'  ' if inside else ''}{re.escape(selector)} {{ ([^}}]*) }}$", css, re.M)
    return {name.strip(): value.strip() for name, _, value in (line.partition(":") for line in found.split(";") if line.strip())}


def px(value: str) -> float:
    assert value.endswith("px"), value
    return float(value.removesuffix("px"))


class TheCreditsLinkHasAFingersRoom(unittest.TestCase):
    """The maker's name in a page's credit opens the About page. As a line of small print it was 15 px tall, against the brand book's
    44 px for anything tapped. It has 45 px, with the name in the middle: the room over the name is real space, so it stops short of the
    links above it, and the room under it lies on the page's own margin. Measured in a browser on every kind of page at 320, 360, 390
    and 800 px wide, in both languages (the spec, "The About page"). These hold the stylesheet and the pages to what was measured."""

    CSS = (build.HERE / "static" / "site.css").read_text(encoding="utf-8")
    SCREEN, _, PAPER = CSS.partition("@media print {")

    def test_every_page_ends_its_foot_with_the_credit_the_rule_reaches(self):
        """One rule gives the link its room, by the credit's class. A receipt's credit had no class, and the rule would have missed it."""
        for language, credit in (("en", "A project by {}."), ("es", "Un proyecto de {}.")):
            for at, page in pages(language).items():
                (found,) = re.findall(r'<div class="credit">(.*?)</div>\n</footer>', page)
                if at == "about/index.html":                                     # the page the name would open: plain words, no room
                    self.assertEqual(found, credit.format("Chris Zoller"), at)
                else:
                    self.assertRegex(found, "^" + re.escape(credit).replace(r"\{\}", '<a href="[^"]*about">Chris Zoller</a>') + "$", at)
                self.assertEqual(page.count("Chris Zoller</a>"), 0 if at == "about/index.html" else 1, at)

    def test_every_page_template_ends_its_foot_the_same_way(self):
        """A new page template takes it too."""
        templates = [path for path in sorted((build.HERE / "templates").glob("*.html")) if "<footer" in path.read_text(encoding="utf-8")]
        self.assertEqual(len(templates), 9)
        for path in templates:
            self.assertIn('{% include "translated.html" %}<div class="credit">{{ credit | safe }}</div>\n</footer>', path.read_text(encoding="utf-8"), path.name)

    def test_the_room_is_44_px_and_more_with_the_name_in_the_middle(self):
        """The credit's line is 12 px at 1.6, 19.2 px, and the link has 13 px over it and under it: 45.2 px. At 12 px each way it is 43.2."""
        credit, link = declared(self.SCREEN, ".credit"), declared(self.SCREEN, ".credit a")
        line = px(credit["font-size"]) * float(credit["line-height"])
        self.assertEqual(link["display"], "inline-block")                        # an inline link takes no room from its padding
        over, across = link["padding"].split()
        self.assertEqual(across, "0")
        self.assertGreaterEqual(line + 2 * px(over), 44)
        self.assertLess(line + 2 * px(over), 48)                                 # and no more than it needs: the room is real space

    def test_the_room_under_the_name_lies_on_the_pages_own_margin(self):
        """Nothing is under the credit but the page's margin, 36 px, so the room under the name moves nothing and meets nothing."""
        link = declared(self.SCREEN, ".credit a")
        top, sides, bottom = link["margin"].split()
        self.assertEqual((top, sides), ("0", "0"))
        self.assertEqual(px(bottom), -px(link["padding"].split()[0]))
        self.assertLessEqual(-px(bottom) + 20, px(declared(self.SCREEN, ".page")["padding"].split()[2]))

    def test_the_room_over_the_name_stops_short_of_the_links_above(self):
        """Over the name the room is real space. A foot that sets its lines 8 px apart counts that gap as part of the room, and no more
        than the gap: taken back by more, the room would lie over the links above it. A receipt's foot sets no gap, and takes none back."""
        self.assertEqual(declared(self.SCREEN, ".footer .credit a"), {"margin-top": "-" + declared(self.SCREEN, ".footer")["gap"]})
        self.assertNotIn("gap", declared(self.SCREEN, ".foot"))
        self.assertEqual(len(re.findall(r"\.credit a\b[^{]*{", self.SCREEN)), 2)  # the two rules, and no third for another foot

    def test_a_printed_page_is_as_it_was(self):
        """On paper the name is plain words and nothing is tapped, so the line takes no room."""
        self.assertEqual(declared(self.PAPER, ".credit a, .footer .credit a", inside=True), {"padding": "0", "margin": "0"})


class TheStylesheet(unittest.TestCase):
    def test_the_two_controls_stack_wider_on_a_spanish_page(self):
        """Side by side the picker cut "Septiembre de 2026" short at 390 px, by 19 px. Half a row holds it from 440 px."""
        css = (build.HERE / "static" / "site.css").read_text(encoding="utf-8")
        rule = '@media (max-width: 439px) { html[lang="es"] .controls { grid-template-columns: minmax(0, 1fr); } }'
        self.assertIn(rule, css)
        self.assertLess(css.index("@media (max-width: 389px) { .controls"), css.index(rule))

    def test_three_rules_go_by_the_language_and_no_more(self):
        """Each is for a Spanish word that is longer than the English one and cannot go to the next line: a month's name in the picker,
        "Demasiado" where a wait is said in words, and "demasiado" in the table beside the city. An English page meets none of them."""
        css = (build.HERE / "static" / "site.css").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'^@media \(max-width: (\d+)px\) \{ html\[lang="es"\] ([^{]+) \{', css, re.M),
                         [("439", ".controls"), ("379", ".pair .figure.words"), ("379", ".beside > div")])
        self.assertEqual(css.count('html[lang="es"]'), 3)
        self.assertNotIn('lang="en"', css)


class TheLifelinesLine(unittest.TestCase):
    """Where to call, on a page that gives a count of suicide calls (tests/test_lifeline.py). The site built whole from the pinned
    tables has two briefs, each of which lists such a kind, and every other kind of page."""

    def test_only_the_briefs_and_their_copies_carry_it(self):
        for language, words in (("en", "call or text 988"), ("es", "llame al 988")):
            self.assertEqual(sorted(at for at, page in SITES[language].items() if words in page),
                             ["78213/2026-10.txt", "78213/2026-10/index.html", "78239/2026-10.txt", "78239/2026-10/index.html"], language)

    def test_each_language_says_it_in_its_own_words(self):
        for language in ("en", "es"):
            line = sentences.Words.load(language).raw("ui.brief.kinds.lifeline")
            for zip_code in ("78213", "78239"):
                self.assertEqual(SITES[language][f"{zip_code}/2026-10/index.html"].count(html.escape(line, quote=False)), 2, language)   # on the page, and in the copy its button copies
                self.assertEqual(SITES[language][f"{zip_code}/2026-10.txt"].count(line), 1, language)
                self.assertNotIn(json.dumps(line, ensure_ascii=False)[1:-1], SITES[language][f"{zip_code}/2026-10.json"], language)   # no figure: not in the data file
        self.assertNotIn("Lifeline", SITES["es"]["78213/2026-10/index.html"])
        self.assertNotIn("Línea 988", SITES["en"]["78213/2026-10/index.html"])

    def test_no_receipt_for_reported_crime_and_no_page_of_the_sites_own_has_it(self):
        for language in ("en", "es"):
            for at, page in pages(language).items():
                if not re.fullmatch(r"782\d\d/2026-10/index\.html", at):
                    self.assertNotIn("988,", page, at)
                    self.assertNotIn("Línea 988", page, at)


def narrower(css: str, than: int, selector: str) -> dict:
    """What the stylesheet declares for a selector on a screen narrower than `than` px: its one rule, of one line, for that width."""
    (found,) = re.findall(rf"^@media \(max-width: {than - 1}px\) {{ {re.escape(selector)} {{ ([^}}]*) }} }}$", css, re.M)
    return {name.strip(): value.strip() for name, _, value in (line.partition(":") for line in found.split(";") if line.strip())}


def shares(columns: str) -> list:
    """The share of its row each column of a grid takes: [1.5, 1, 1] from `minmax(0, 1.5fr) minmax(0, 1fr) minmax(0, 1fr)`."""
    found = re.findall(r"minmax\(0, ([0-9.]+)fr\)", columns)
    assert " ".join(f"minmax(0, {share}fr)" for share in found) == columns, columns
    return [float(share) for share in found]


class TheNamesTheCityConfirmed(unittest.TestCase):
    """Seven plain names read a short form in the city's label. They went by the city's own name from launch, and came
    back when the city confirmed each one, on December 21, 2026 (the spec, "The city's answer"). A name whose reading
    is not confirmed still goes by the city's own, in both languages (`sentences.UNCONFIRMED`), and none is so now."""

    SEVEN = ("AOA INSPECTION", "Accident Major Officer", "Accident Minor Officer", "Disturbance Child Protect Serv",
             "Holdup Alarm Res In Progress", "INSPECTION PRIM GATE", "Officer EMS In Trouble in Pro")

    def on_file(self, language: str, cities) -> set:
        names = sentences.Words.load(language).raw("names.calls")
        return {form.replace("{count} ", "").lower() for city in cities
                for form in (names[city]["label"], names[city].get("said", ""), *names[city].get("counted", {}).values()) if form}

    def test_the_methods_page_lists_every_name_and_sets_each_of_the_seven_beside_the_citys_label(self):
        for language, show in (("en", "Show all {} kinds"), ("es", "Mostrar los {} tipos")):
            page = html.unescape(SITES[language]["methods/index.html"])
            names = sentences.Words.load(language).raw("names.calls")
            self.assertIn(show.format(150), page)
            self.assertNotIn(show.format(149), page)
            for city in self.SEVEN:
                self.assertRegex(page, re.escape(f">{names[city]['label']}</span>") + r"\s*<span[^>]*>" + re.escape(f"{city}<"), (language, city))

    def test_a_brief_says_one_of_them_in_plain_words_in_each_language(self):
        """78213's list of kinds holds a holdup alarm at a home, which the city writes "Holdup Alarm Res In Progress"."""
        for language, plain in (("en", "Home holdup alarm in progress"), ("es", "Alarma de atraco en casa en curso")):
            for at in ("78213/2026-10/index.html", "78213/2026-10.txt"):
                self.assertIn(plain, html.unescape(SITES[language][at]), (language, at))
                self.assertNotIn("Holdup Alarm Res In Progress", SITES[language][at], (language, at))
        self.assertNotIn("Home holdup alarm in progress", html.unescape(SITES["es"]["78213/2026-10/index.html"]))

    def test_no_page_copy_or_data_file_says_a_name_that_is_out_of_use(self):
        """Nothing is out of use now, so this looks for nothing: it is here for the next name that waits on the city."""
        self.assertEqual(sentences.UNCONFIRMED, frozenset())
        self.assertEqual(len(self.on_file("en", self.SEVEN)), 7 + 1 + 2 * 2)     # seven labels, one said another way, two with a count of one and of many
        for language in ("en", "es"):
            forms = self.on_file(language, sentences.UNCONFIRMED) | self.on_file("en", sentences.UNCONFIRMED)
            files = {at: html.unescape(text).lower() for at, text in SITES[language].items() if at.endswith((".html", ".txt", ".json"))}
            self.assertGreater(len(files), 30)
            for at, text in files.items():
                for form in forms:
                    self.assertNotIn(form, text, (language, at, form))


class TheListOfEveryPage(unittest.TestCase):
    """Each site's sitemap, made from the folders the two sites are built in (sazips/site/sitemap.py; the spec, "The sitemap")."""

    def setUp(self):
        self.held = {language: sitemap.pages(folder) for language, folder in zip(("en", "es"), FOLDERS, strict=True)}

    def test_each_sites_list_names_every_page_it_builds_at_the_address_the_page_gives(self):
        for language, own in (("en", ENGLISH), ("es", SPANISH)):
            built = {at for at in pages(language) if at != "404.html"}       # the page for a wrong address has no address of its own
            self.assertEqual({at + "index.html" for at in self.held[language]}, built)
            listed = test_sitemap.entries(sitemap.sitemap(language, self.held, PULLED))
            self.assertGreater(len(listed), 10)
            for (address, _, _), at in zip(listed, self.held[language], strict=True):
                (given,) = re.findall(r'<meta property="og:url" content="([^"]*)">', SITES[language][at + "index.html"])
                self.assertTrue(given.startswith(own), (language, at, given))
                # The page's own address, as its card gives it, with the closing slash the host serves it at.
                self.assertEqual(address, given if given.endswith("/") else given + "/", (language, at))

    def test_each_entry_names_the_same_page_on_both_sites_and_the_two_lists_agree(self):
        self.assertEqual(self.held["en"], self.held["es"])
        lists = {language: test_sitemap.entries(sitemap.sitemap(language, self.held, PULLED)) for language in ("en", "es")}
        for at, (_, _, english), (_, _, spanish_twins) in zip(self.held["en"], lists["en"], lists["es"], strict=True):
            self.assertEqual(english, {"en": f"{ENGLISH}/{at}", "es": f"{SPANISH}/{at}"}, at)
            self.assertEqual(spanish_twins, english, at)

    def test_the_day_an_entry_gives_is_the_day_its_page_states(self):
        """Every page says the day its records were pulled, so that day is when each was last what it is."""
        for language in ("en", "es"):
            day = sentences.Words.load(language).day(PULLED)
            for _, given, _ in test_sitemap.entries(sitemap.sitemap(language, self.held, PULLED)):
                self.assertEqual(given, PULLED)
            for at in self.held[language]:
                self.assertIn(day, SITES[language][at + "index.html"], (language, at))


class NothingRunsPastItsBoxOnANarrowPhone(unittest.TestCase):
    """Every page of the November 2026 edition was opened in a browser in both languages, from 320 to 390 px wide, with its long
    lists folded and opened, and each run of words was measured against the box it sits in and against the page's column (the spec,
    "Words past their box on a narrow phone"). Six places ran over, and each has a rule now. No test opens a browser: these hold each
    rule to the widths that were measured there, in px, in the faces the site serves and at the size the page sets. A new word, a new
    size or a new share of a row is measured in a browser first."""

    CSS = (build.HERE / "static" / "site.css").read_text(encoding="utf-8")
    SCREEN = CSS.partition("@media print {")[0]
    # Each the widest thing its place must hold on one line, measured December 8, 2026.
    DEMASIADO = {28: 150.1, 22: 118.6, 18: 94.3}      # "Demasiado" as a wait's figure, at the pair's size and at the narrow one; "demasiado" beside the city
    SEPTIEMBRE = 80.7                                 # the longest word of a label in the table beside the city
    NAME = {"en": 107.8, "es": 118.5}                 # the longest word of a plain name: "Embezzlement", "estacionamiento"
    LABEL, LABEL_PART = 195.6, 141.1                  # the city's "Destruction/Damage/Vandalism", and "Counterfeiting/Forgery", which no part of a label is wider than
    MAY = 22.4                                        # the widest month's name in a table of 12 months
    FIGURE = {"0.00": 43.5, "156.9": 48.6, "0.000": 56.3}

    @classmethod
    def column(cls, screen: int) -> float:
        """The width of the page's column on a phone: the screen less the page's margin at each side."""
        _, sides, _ = declared(cls.SCREEN, ".page")["padding"].split()
        return screen - 2 * px(sides)

    def test_the_column_is_the_screen_less_20_px_at_each_side(self):
        self.assertEqual([self.column(screen) for screen in (320, 360, 390)], [280, 320, 350])

    # ----- a wait said in words, on a brief

    def test_a_wait_said_in_words_is_marked_and_a_figure_is_not(self):
        """78239's emergency wait is from 13 timed calls, so it is said in words. The page is told, and marks it for the stylesheet."""
        for language, few in (("en", "Too few"), ("es", "Demasiado pocas")):
            briefs = [page for at, page in pages(language).items() if re.fullmatch(r"\d{5}/\d{4}-\d{2}/index\.html", at)]
            self.assertEqual(len(briefs), 2)
            figures = [found for page in briefs for found in re.findall(r'<span class="figure( words)?">([^<]*)</span>', page)]
            self.assertEqual([text for marked, text in figures if marked], [few], language)
            self.assertEqual([text for _, text in figures if text == few], [few], language)        # and it is marked wherever it is said
            self.assertEqual(len(figures), 26, language)

    def test_the_spanish_words_fit_half_a_row_from_320_px(self):
        figure, words = declared(self.SCREEN, ".pair .figure"), narrower(self.SCREEN, 380, 'html[lang="es"] .pair .figure.words')
        self.assertEqual((figure["font-size"], words), ("28px", {"font-size": "22px"}))
        second = declared(self.SCREEN, ".pair > div + div")                      # the narrower half: its padding, and the rule between the two
        half = lambda screen: self.column(screen) / 2 - px(second["padding"].split()[3]) - px(second["border-left"].split()[0])
        self.assertEqual(half(320), 125)
        self.assertGreater(self.DEMASIADO[28], half(370))                        # at the pair's own size the word ran over below 371 px,
        self.assertAlmostEqual(self.DEMASIADO[28] - half(320), 25.1)             # by 25 px at 320, where the page was 5 px wider than the screen
        self.assertLessEqual(self.DEMASIADO[22], half(320))                      # at the narrow size half a row holds it from 320 px,
        self.assertLessEqual(self.DEMASIADO[28], half(380))                      # and from 380 px, where the rule stops, it holds the full size

    # ----- the list of kinds of call, on a brief

    def test_a_kinds_figures_take_a_line_of_their_own_only_when_they_cannot_share_one(self):
        """A row may wrap. The name is offered no width of its own, so its words go to the next line before the figures leave the row:
        where both fit, the row is drawn as it was. Where the name's longest word and the figures cannot share a line, the figures
        take the next one, at the right. Their range stays on one line, as before."""
        kind = declared(self.SCREEN, ".kind")
        self.assertEqual((kind["display"], kind["flex-wrap"], kind["gap"]), ("flex", "wrap", "6px 12px"))
        self.assertEqual(declared(self.SCREEN, ".kind > .name, .kind > .named"), {"flex": "1 1 0"})
        self.assertEqual(declared(self.SCREEN, ".kind .figures")["margin-left"], "auto")
        self.assertEqual(declared(self.SCREEN, ".kind .figures .label"), {"white-space": "nowrap"})

    # ----- the table that sets a zip beside the city, on a brief

    def test_the_spanish_table_beside_the_city_holds_demasiado_from_320_px(self):
        usual = shares(declared(self.SCREEN, ".beside > div")["grid-template-columns"])
        spanish = shares(narrower(self.SCREEN, 380, 'html[lang="es"] .beside > div')["grid-template-columns"])
        self.assertEqual((usual, spanish), ([1.5, 1, 1], [1.25, 1.25, 1]))
        self.assertNotIn("gap", " ".join(declared(self.SCREEN, ".beside > div")))            # nothing between the columns: a share is a width
        share = lambda screen, split, column: self.column(screen) * split[column] / sum(split)
        self.assertAlmostEqual(self.DEMASIADO[18] - share(320, usual, 1), 14.3)              # it ran 14 px into the city's figure at 320 px,
        self.assertGreater(self.DEMASIADO[18], share(370, usual, 1))                         # and over its column below 371
        self.assertLessEqual(self.DEMASIADO[18], share(380, usual, 1))                       # from 380 px, where the rule stops, the usual share holds it
        self.assertLessEqual(self.DEMASIADO[18], share(320, spanish, 1))                     # on a narrow Spanish page the zip's column holds it
        self.assertLessEqual(self.SEPTIEMBRE, share(320, spanish, 0))                        # and the label's column still holds its longest word

    # ----- the table of 12 months, on a receipt

    def test_the_table_of_12_months_is_three_to_a_row_below_390_px(self):
        table = declared(self.SCREEN, ".year")
        self.assertEqual(table["grid-template-columns"], "repeat(4, minmax(0, 1fr))")
        self.assertEqual(narrower(self.SCREEN, 390, ".year"), {"grid-template-columns": "repeat(3, minmax(0, 1fr))"})
        between, inside = px(table["gap"].split()[1]), px(declared(self.SCREEN, ".year div")["gap"])
        cell = lambda screen, to_a_row: (self.column(screen) - (to_a_row - 1) * between) / to_a_row
        need = lambda figure: self.MAY + inside + self.FIGURE[figure]           # the month's name, the room between, the figure
        self.assertLessEqual(need("156.9"), cell(390, 4))                        # four to a row, as the mockup draws it at 390 px
        self.assertGreater(need("156.9"), cell(381, 4))                          # a narrower phone's quarter stops holding a figure of five
        self.assertGreater(need("0.00"), cell(361, 4))                           # and then one of four,
        self.assertAlmostEqual(need("0.00") - cell(320, 4), 10.4)                # which ran 10 px past its cell at 320 px
        for figure in self.FIGURE:
            self.assertLessEqual(need(figure), cell(320, 3), figure)             # a third holds each of them from 320 px
        self.assertGreater(need("0.000"), cell(390, 4))                          # the widest still needs three at 390 px: `build.WIDE_FIGURE`

    # ----- the table of plain names, on the methods page

    def test_the_table_of_names_holds_a_names_longest_word_from_320_px(self):
        rows = ".pairs.names .head, .pairs.names .row"
        usual, narrow = shares(declared(self.SCREEN, rows)["grid-template-columns"]), shares(narrower(self.SCREEN, 380, rows)["grid-template-columns"])
        self.assertEqual((usual, narrow), ([0.8, 1.4], [1, 1.2]))
        between = px(declared(self.SCREEN, ".pairs .head, .pairs .row")["column-gap"])
        column = lambda screen, split, which: (self.column(screen) - between) * split[which] / sum(split)
        self.assertGreater(self.NAME["en"], column(348, usual, 0))               # "Embezzlement" ran over below 349 px,
        self.assertGreater(self.NAME["es"], column(377, usual, 0))               # and "estacionamiento" below 378
        for language, word in self.NAME.items():
            self.assertLessEqual(word, column(320, narrow, 0), language)         # the narrow share holds each from 320 px,
            self.assertLessEqual(word, column(380, usual, 0), language)          # and from 380 px, where the rule stops, the usual one does
        # The city's label is in the other column. Whole, its longest run of letters fits neither share at 320 px: it must be let to break.
        self.assertGreater(self.LABEL, column(320, usual, 1))
        self.assertGreater(self.LABEL, column(320, narrow, 1))
        self.assertLessEqual(self.LABEL_PART, column(320, narrow, 1))

    def test_a_citys_label_may_go_to_the_next_line_after_a_slash(self):
        """The city writes "Destruction/Damage/Vandalism of Property", and a browser takes the first three words for one. The page marks
        where the line may break. The mark is no character: the label reads the same, and is the same when copied."""
        for language in ("en", "es"):
            labels = re.findall(r'<span class="city">(.*?)</span>', pages(language)["methods/index.html"])
            slashed = [label for label in labels if "/" in label]
            self.assertGreaterEqual(len(slashed), 10, language)
            for label in slashed:
                self.assertEqual(label.count("/<wbr>"), label.count("/"), label)
                self.assertEqual(label.count("<"), label.count("/"), label)                  # and no other markup comes of it
            self.assertIn("Destruction/<wbr>Damage/<wbr>Vandalism of Property", labels, language)
            self.assertIn("Breaking &amp; Entering", labels, language)                      # a label is still written as text
        self.assertEqual(declared(self.SCREEN, ".pairs .city")["overflow-wrap"], "anywhere") # a word with no slash that does not fit breaks at the line's end


if __name__ == "__main__":
    unittest.main()
