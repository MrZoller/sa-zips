"""The index for agents: llms.txt at the top of the site (`copies.index`, `build.index_context`).

One file that says what the site is, how its figures are read, what its words mean and where each kind of page is, and
links the copy as text of every month's front page. The name and the form are a proposed convention (llmstxt.org): a
title, a quoted line, plain blocks, then headed lists of links. Nothing on the site depends on it.

It words nothing but `ui.index`. What a reading means and what is counted are the methods page's own entries, the lines
to read a figure by are the front page's and a brief's, and each link is named by the title of the copy it opens.
"""

import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path

from sazips import edition, months
from sazips.site import build, copies
from tests import test_copies, test_methods, test_site

WORDS, MONTH, PULLED, SITE = test_copies.WORDS, test_copies.MONTH, test_copies.PULLED, test_copies.SITE
METHODS = test_copies.PAGES["methods"][0]           # what the methods page's template is given
EDITIONS = months.span(edition.first_judgeable(test_copies.OFFENSES), MONTH)
LISTED = build.index_context(WORDS, METHODS, MONTH, EDITIONS)
INDEX = copies.index(METHODS, SITE, LISTED)
OWN = WORDS.raw("ui.index")
LINK = re.compile(r"^- \[([^\]]+)\]\((https://sazips\.com/[^)\s]+\.txt)\)$")
PATTERN = re.compile(r"^- `(https://sazips\.com/[^`]+)`: (.+)$")


def blocks(text: str) -> dict:
    """The index's headed parts: each heading with the lines under it, blank lines left out. What comes before the
    first heading is under ""."""
    found, at = {"": []}, ""
    for line in text.split("\n")[1:]:
        if line.startswith("#"):
            at = line
            found[at] = []
        elif line:
            found[at].append(line)
    return found


BLOCKS = blocks(INDEX)


class ItsForm(unittest.TestCase):
    def test_it_is_the_form_its_name_asks_for(self):
        lines = INDEX.split("\n")
        self.assertEqual(lines[:4], ["# SA Zips", "", "> SA Zips turns San Antonio's public police data into a plain monthly brief for every zip code.", ""])
        self.assertEqual([line for line in lines if line.startswith("# ")], ["# SA Zips"])           # one title
        self.assertEqual([line for line in lines if line.startswith("> ")], [lines[2]])              # one quoted line
        headings = [line for line in lines if line.startswith("#")][1:]
        self.assertEqual(headings, ["### How to read this", "### How a month is judged", "### What is counted", "### Addresses",
                                    "## The newest month", "## The site's pages", "## Every month"])
        # Under a second-level heading there is a list of links and nothing else. Before the first there is no link.
        for heading, under in BLOCKS.items():
            for line in under:
                self.assertEqual(bool(LINK.match(line)), heading.startswith("## "), f"{heading}: {line}")

    def test_nothing_is_left_unfilled(self):
        self.assertNotRegex(INDEX, r"\bNone\b|Undefined|<|&[a-z]+;")
        # The only braces are the three that stand for the parts of an address.
        self.assertEqual(set(re.findall(r"\{[^}]*\}", INDEX)), {"{month}", "{zip}", "{kind}"})
        self.assertTrue(INDEX.endswith(")\n") and not INDEX.endswith("\n\n"))
        self.assertNotIn("\n\n\n", INDEX)
        self.assertFalse(any(line != line.strip() for line in INDEX.split("\n")))

    def test_it_is_dated_and_names_its_source(self):
        # Every page is dated and credits Open Data SA. So does this file, before anything else it says.
        dated, source = BLOCKS[""][1:]
        self.assertEqual(dated, "Records through October 31, 2026, as pulled from the city's files on November 24, 2026. "
                                "If the city later changes a number shown here, the corrections log says so.")
        self.assertEqual(source, "Independent, and not a ranking. Not affiliated with the City of San Antonio. "
                                 "Source: SAPD Calls for Service and SAPD Offenses, Open Data SA, CC BY.")


class ItsWords(unittest.TestCase):
    def test_its_own_words_are_these(self):
        # Each is the owner's to approve. A change here is a change of wording.
        self.assertEqual({key: value for key, value in OWN.items() if key not in ("item", "pattern", "link", "page")}, {
            "summary": "SA Zips turns San Antonio's public police data into a plain monthly brief for every zip code.",
            "addresses": "Addresses",
            "copies": "Every page has a copy as plain text at its address ending .txt. A front page, a list of every zip, a brief and a receipt "
                      "each have a data file too, at the address ending .json.",
            "parts": "In an address, {month} is a year and a month, as in {example} for {said}. {zip} is a zip code's five digits. "
                     "{kind} is the city's name for a kind of call, in lower case with hyphens.",
            "span": "The first month is {first} and the newest is {newest}.",
            "receipts": "A receipt is written only for a reading that is unusually high or unusually low. "
                        "A brief's data file gives the address of each receipt it has.",
            "briefs": "A month's list of every zip gives the address of each zip's brief.",
            "newest": "The newest month", "site": "The site's pages", "every": "Every month"})
        self.assertEqual(OWN["page"], {
            "front": "A month's front page", "zips": "A month's list of every zip", "brief": "A zip's brief for a month",
            "receipt": "The receipt for a zip's reported crime", "calls": "The receipt for a zip's police calls",
            "kind": "The receipt for one kind of call in a zip", "city": "The receipt for the whole city's reported crime"})
        # The rest is the marks that make a line a list item, a pattern or a link.
        self.assertEqual([re.findall(r"[A-Za-z]+", re.sub(r"\{[a-z]+\}", "", OWN[key])) for key in ("item", "pattern", "link")], [[], [], []])

    def test_it_words_nothing_else(self):
        # Every line before the links is one of its own, a line of the methods page's copy, or a line a page already
        # says a figure is read by.
        methods = test_copies.COPIES["methods"].split("\n")
        ui = WORDS.raw("ui")
        theirs = {*methods, *ui["front"]["read_lines"], ui["brief"]["read"]["call"], WORDS.raw("receipt.text.ranking"), ui["front"]["read"],
                  ui["questions"]["foot"]["source"], " ".join(METHODS["dates"])}
        own = {OWN["summary"], OWN["addresses"], OWN["copies"], OWN["span"].format(first="February 2024", newest="October 2026"), OWN["receipts"], OWN["briefs"],
               OWN["parts"].format(month="{month}", zip="{zip}", kind="{kind}", example="2026-10", said="October 2026")}
        seen = 0
        for heading, under in BLOCKS.items():
            if heading.startswith("## "):
                continue
            for line in [heading, *under]:
                words = re.sub(r"^(#+|>|-) ", "", line)
                if PATTERN.match(line):
                    self.assertIn(PATTERN.match(line).group(2), OWN["page"].values(), line)
                elif words:
                    self.assertIn(words, theirs | own, f"the index says {words!r}, which is no page's and not its own")
                    seen += 1
        self.assertEqual(seen, 3 + 7 + 8 + 7 + 6)        # what the site is, dated and sourced; then the four headed parts, each with its heading
        self.assertEqual(sum(1 for line in INDEX.split("\n") if PATTERN.match(line)), 7)

    def test_what_a_reading_means_is_the_methods_pages_own_entry(self):
        methods = test_copies.COPIES["methods"].split("\n")
        start = methods.index("How a month is judged")
        self.assertEqual(BLOCKS["### How a month is judged"], [methods[start + 1], *[f"- {line}" for line in methods[start + 2:start + 8]]])
        self.assertEqual([line.split(":")[0] for line in BLOCKS["### How a month is judged"][1:]],
                         ["- Usual range", "- Inside its usual range", "- Above or below its usual range", "- Unusually high", "- Unusually low", "- Too few to judge"])
        counted = methods.index("What is counted")
        self.assertEqual(BLOCKS["### What is counted"], [f"- {line}" for line in methods[counted + 1:counted + 7]])
        self.assertIn("- Calls are not crimes: A call for service is not a crime.", INDEX)

    def test_what_goes_with_a_figure_wherever_it_is_taken(self):
        # The caveats the spec asks every copy to carry: not a ranking, offenses are reports, a call is not a crime,
        # the city can change its records, and how many zips San Antonio police cover only in part.
        read = BLOCKS["### How to read this"]
        self.assertEqual(read, [f"- {line}" for line in LISTED["read"]])
        self.assertEqual(read[2:], ["- Counts are offenses reported to San Antonio police. Months are compared per day.",
                                    "- A call is a request for police, not a confirmed crime.",
                                    "- This is not a ranking. Each zip is compared only with its own past.",
                                    "- Of the 51 zips judged on reported crime, 30 include land outside San Antonio. "
                                    "Each of those briefs says so, and its map marks the part left out."])
        self.assertIn("If the city later changes a number shown here, the corrections log says so.", INDEX)


class ItsAddresses(unittest.TestCase):
    def test_each_kind_of_page_is_where_the_site_writes_it(self):
        found = [PATTERN.match(line).groups() for line in BLOCKS["### Addresses"] if PATTERN.match(line)]
        zip_code, month, city_name = "78213", "2026-09", "Shot Fired/Heard"
        filled = lambda address: address.replace("{month}", month).replace("{zip}", zip_code).replace("{kind}", build.kind_slug(city_name))
        self.assertEqual([(filled(address), what) for address, what in found], [
            (f"{SITE}/{month}", "A month's front page"),
            (f"{SITE}/{build.all_zips_address(month)}", "A month's list of every zip"),
            (f"{SITE}/{build.brief_address(zip_code, month)}", "A zip's brief for a month"),
            (f"{SITE}/{build.receipt_address(zip_code, month)}", "The receipt for a zip's reported crime"),
            (f"{SITE}/{build.calls_receipt_address(zip_code, month)}", "The receipt for a zip's police calls"),
            (f"{SITE}/{build.kind_receipt_address(zip_code, month, city_name)}", "The receipt for one kind of call in a zip"),
            (f"{SITE}/{build.city_receipt_address(month)}", "The receipt for the whole city's reported crime")])
        self.assertEqual(filled(found[5][0]), "https://sazips.com/78213/2026-09/calls/shot-fired-heard")
        # A page's address in its own two copies is the same one: a front page's has no closing stroke.
        self.assertEqual(found[0][0], "https://sazips.com/{month}")
        self.assertEqual(f"{SITE}/{month}", test_copies.front(month)["data"]["page"])

    def test_what_stands_for_a_part_of_an_address_is_said(self):
        where = [line for line in BLOCKS["### Addresses"] if not PATTERN.match(line)]
        self.assertEqual(where, LISTED["where"])
        self.assertEqual(where[1], "In an address, {month} is a year and a month, as in 2026-10 for October 2026. {zip} is a zip code's five digits. "
                                   "{kind} is the city's name for a kind of call, in lower case with hyphens.")
        self.assertEqual(where[2], "The first month is February 2024 and the newest is October 2026.")
        # "In lower case with hyphens" is what the site does to the city's name.
        for city_name in ("Shot Fired/Heard", "DWI", "Assist the Public", "Burglary (In Progress)"):
            self.assertRegex(build.kind_slug(city_name), r"^[a-z0-9]+(-[a-z0-9]+)*$", city_name)

    def test_every_month_is_linked_newest_first_by_its_copys_own_title(self):
        links = [LINK.match(line).groups() for line in BLOCKS["## Every month"]]
        self.assertEqual(len(links), 33)
        self.assertEqual([address for _, address in links], [f"{SITE}/{month}.txt" for month in reversed(EDITIONS)])
        self.assertEqual((links[0], links[-1]), (("SA Zips front page · October 2026", "https://sazips.com/2026-10.txt"),
                                                 ("SA Zips front page · February 2024", "https://sazips.com/2024-02.txt")))
        # A link is named by the first line of the copy it opens.
        for name, month in (("front", MONTH), ("front, a quiet month", test_copies.QUIET), ("front, the city flagged", "2024-11")):
            self.assertIn((test_copies.COPIES[name].split("\n")[0], f"{SITE}/{month}.txt"), links, name)

    def test_the_newest_month_and_the_sites_pages(self):
        newest = [LINK.match(line).groups() for line in BLOCKS["## The newest month"]]
        self.assertEqual(newest, [("SA Zips front page · October 2026", "https://sazips.com/2026-10.txt"),
                                  ("SA Zips list of every zip · October 2026", "https://sazips.com/2026-10/zips.txt")])
        site = [LINK.match(line).groups() for line in BLOCKS["## The site's pages"]]
        self.assertEqual(site, [("SA Zips methods", "https://sazips.com/methods.txt"), ("SA Zips questions and answers", "https://sazips.com/questions.txt"),
                                ("About SA Zips", "https://sazips.com/about.txt"), ("SA Zips corrections log", "https://sazips.com/corrections.txt")])
        for name in ("zips", "methods", "questions", "about", "corrections"):
            title = test_copies.COPIES[name].split("\n")[0]
            self.assertIn(title, [found for found, _ in newest + site], name)


class TheSite(unittest.TestCase):
    def test_it_is_written_with_the_methods_page_at_the_top_of_the_site(self):
        self.assertEqual(build.INDEX, "llms.txt")
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            written = build.build_front(test_site.OFFENSES_PATH, test_site.AREAS_PATH, MONTH, PULLED, out, latest=True,
                                        types_path=test_site.TYPES_PATH, reports_path=test_site.REPORTS_PATH)
            self.assertFalse((out / "llms.txt").exists())           # it needs the methods page's entries
            written += build.build_methods(test_methods.TABLES, MONTH, PULLED, out)
            written += build.build_questions(test_methods.TABLES, MONTH, PULLED, out, test_copies.BRIEFED)
            self.assertIn(out / "llms.txt", written)
            self.assertEqual((out / "llms.txt").read_text(encoding="utf-8"), INDEX)
            # Each link under "The newest month" and "The site's pages" opens a copy this build wrote, and is its title.
            for heading in ("## The newest month", "## The site's pages"):
                for title, address in (LINK.match(line).groups() for line in BLOCKS[heading]):
                    copy = out / address.removeprefix(SITE + "/")
                    self.assertEqual(copy.read_text(encoding="utf-8").split("\n")[0], title, address)
            # What it says of the two copies is so, of every page this build wrote.
            pages = sorted(path.parent.relative_to(out).as_posix() for path in out.rglob("index.html") if path.parent != out)
            self.assertEqual(len(pages), 2 + 3 + 4)                 # a front page and its list, three receipts, the site's four
            for page in pages:
                self.assertTrue((out / f"{page}.txt").is_file(), page)
                self.assertEqual((out / f"{page}.json").is_file(), page not in ("methods", "questions", "about", "corrections"), page)

    def test_without_the_editions_named_it_lists_every_month_the_tables_can_judge(self):
        with tempfile.TemporaryDirectory() as folder:
            build.build_methods(test_methods.TABLES, MONTH, PULLED, folder)
            self.assertEqual((Path(folder) / "llms.txt").read_text(encoding="utf-8"), INDEX)
            build.build_methods(test_methods.TABLES, MONTH, PULLED, folder, editions=["2026-10", "2026-09"])
            listed = blocks((Path(folder) / "llms.txt").read_text(encoding="utf-8"))
            self.assertEqual([LINK.match(line).group(2) for line in listed["## Every month"]], ["https://sazips.com/2026-10.txt", "https://sazips.com/2026-09.txt"])
            self.assertIn("The first month is September 2026 and the newest is October 2026.", listed["### Addresses"])

    def test_it_is_written_only_with_the_newest_edition(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, "written with the newest edition, and the editions named run to 2026-11, not 2026-10"):
                build.build_methods(test_methods.TABLES, MONTH, PULLED, folder, editions=["2026-10", "2026-11"])
            self.assertFalse((Path(folder) / "llms.txt").exists())

    def test_the_command_line_writes_it_with_the_editions_it_is_told(self):
        fixtures = test_methods.FIXTURES
        tables = [str(test_methods.COUNTS / "offenses.csv"), str(fixtures / "areas-2026-11-25" / "areas.csv"), MONTH, "--pulled", PULLED,
                  "--types", str(test_methods.TYPES), "--reports", str(fixtures / "reports-2026-11-25" / "reports.csv"),
                  "--groups", str(fixtures / "groups-2026-11-26" / "offense-groups.csv"), "--city-types", str(fixtures / "types-2026-11-25" / "city-offenses.csv"),
                  "--calls", str(test_methods.COUNTS / "calls.csv"), "--kinds", str(test_methods.TYPES), "--waits", str(test_methods.CALL_TABLES / "waits.csv"),
                  "--outcomes", str(test_methods.CALL_TABLES / "outcomes.csv"), "--starts", str(test_methods.CALL_TABLES / "starts.csv"),
                  "--city-waits", str(test_methods.CALL_TABLES / "city-waits.csv"), "--editions", "2026-08", "2026-09", "2026-10"]
        with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build.main(tables + ["--out", out]), 0)
            self.assertFalse((Path(out) / "llms.txt").exists())         # the site's, not a month's: only the newest edition writes it
            self.assertEqual(build.main(tables + ["--out", out, "--latest"]), 0)
            listed = blocks((Path(out) / "llms.txt").read_text(encoding="utf-8"))
            self.assertEqual([LINK.match(line).group(2) for line in listed["## Every month"]],
                             [f"https://sazips.com/{month}.txt" for month in ("2026-10", "2026-09", "2026-08")])


if __name__ == "__main__":
    unittest.main()
