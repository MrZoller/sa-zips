"""The sitemap and the robots.txt that points to it (sazips/site/sitemap.py; the spec, "The sitemap").

Each site has the list of every page its folder holds, for a search engine's crawler. These hold what the list names
and how, on made-up folders: no page is built here. `tests/test_languages.py` holds the list of a whole site, built in
each language from the pinned tables, to the addresses its own pages give.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

from sazips import job
from sazips.site import build, sitemap
from tests import test_job

PULLED = "2026-12-07"
PAGES = ("index.html", "2026-10/index.html", "2026-10/zips/index.html", "2026-10/offenses/index.html", "78213/2026-10/index.html",
         "78213/2026-10/calls/index.html", "78213/2026-10/calls/911-hang-up/index.html", "78216/2026-10/index.html", "about/index.html")
NOT_PAGES = ("404.html", "llms.txt", "2026-10.txt", "2026-10.json", "78213/2026-10.txt", "78213/2026-10.json", "78213/map.svg",
             "assets/site.css", "share.png", "about.txt", "corrections/2026-12-07.csv")
LISTED = ["", "2026-10/", "2026-10/offenses/", "2026-10/zips/", "78213/2026-10/", "78213/2026-10/calls/", "78213/2026-10/calls/911-hang-up/",
          "78216/2026-10/", "about/"]
NAMES = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "x": "http://www.w3.org/1999/xhtml"}


def site(folder, pages=PAGES, others=NOT_PAGES) -> Path:
    """A folder that holds these files, as a built site would."""
    for at in (*pages, *others):
        (Path(folder) / at).parent.mkdir(parents=True, exist_ok=True)
        (Path(folder) / at).write_text("<!doctype html>" if at.endswith(".html") else "", encoding="utf-8")
    return Path(folder)


def entries(text: str) -> list:
    """What a list says, read as a crawler reads it: (the address, the day, {language: the same page's address there})."""
    root = ElementTree.fromstring(text.encode("utf-8"))
    assert root.tag == f"{{{NAMES['s']}}}urlset", root.tag
    read = []
    for url in root:
        assert url.tag == f"{{{NAMES['s']}}}url" and len(url.findall("s:loc", NAMES)) == 1 and len(url.findall("s:lastmod", NAMES)) == 1
        twins = url.findall("x:link", NAMES)
        assert all(link.get("rel") == "alternate" for link in twins) and len({link.get("hreflang") for link in twins}) == len(twins)
        assert len(url) == 2 + len(twins)       # an address, a day and the same page elsewhere: nothing more
        read.append((url.find("s:loc", NAMES).text, url.find("s:lastmod", NAMES).text, {link.get("hreflang"): link.get("href") for link in twins}))
    return read


class WhatTheListNames(unittest.TestCase):
    def test_every_page_the_folder_holds_is_listed_once_at_the_address_the_host_serves(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(sitemap.pages(site(folder)), LISTED)
            listed = entries(sitemap.sitemap("en", {"en": sitemap.pages(folder)}, PULLED))
        # A page is a folder's index.html, served at the folder's address with a closing slash: the address without it is sent on.
        self.assertEqual([address for address, _, _ in listed], [f"https://sazips.com/{at}" for at in LISTED])
        self.assertEqual(len({address for address, _, _ in listed}), len(PAGES))

    def test_the_first_page_comes_first_and_the_rest_in_the_order_of_their_addresses(self):
        with tempfile.TemporaryDirectory() as folder:
            held = sitemap.pages(site(folder))
        self.assertEqual(held[0], "")
        self.assertEqual(held[1:], sorted(held[1:]))

    def test_a_copy_as_text_a_data_file_and_the_page_for_a_wrong_address_are_not_listed(self):
        with tempfile.TemporaryDirectory() as folder:
            text = sitemap.sitemap("en", {"en": sitemap.pages(site(folder))}, PULLED)
        for name in (".txt", ".json", ".svg", ".css", ".png", ".csv", "404", "llms", "index.html"):
            self.assertNotIn(name, text)

    def test_each_site_lists_its_own_address(self):
        self.assertIs(sitemap.SITES, build.SITES)       # the site's own, as every page's card and copy give it
        with tempfile.TemporaryDirectory() as folder:
            held = {"es": sitemap.pages(site(folder))}
            listed = entries(sitemap.sitemap("es", held, PULLED))
        self.assertEqual([address for address, _, _ in listed], [f"https://es.sazips.com/{at}" for at in LISTED])

    def test_every_entry_gives_the_day_of_the_pull(self):
        with tempfile.TemporaryDirectory() as folder:
            listed = entries(sitemap.sitemap("en", {"en": sitemap.pages(site(folder))}, PULLED))
        self.assertEqual({day for _, day, _ in listed}, {PULLED})

    def test_an_address_is_written_so_that_a_crawler_reads_it_back(self):
        with tempfile.TemporaryDirectory() as folder:
            held = {language: sitemap.pages(site(folder, pages=("index.html", "a&b/index.html", 'c"d/index.html', "e<f/index.html"), others=()))
                    for language in ("en", "es")}
            text = sitemap.sitemap("en", held, PULLED)
        self.assertTrue(text.startswith('<?xml version="1.0" encoding="UTF-8"?>\n<urlset '))
        self.assertEqual([address for address, _, _ in entries(text)],
                         ["https://sazips.com/", "https://sazips.com/a&b/", 'https://sazips.com/c"d/', "https://sazips.com/e<f/"])
        self.assertEqual(entries(text)[2][2]["es"], 'https://es.sazips.com/c"d/')

    def test_more_pages_than_one_file_may_list_stops_it(self):
        self.assertEqual(sitemap.MOST, 50_000)          # the sitemaps protocol's own ceiling
        with tempfile.TemporaryDirectory() as folder:
            held = {"en": sitemap.pages(site(folder))}
            with mock.patch.object(sitemap, "MOST", len(PAGES)):
                self.assertEqual(len(entries(sitemap.sitemap("en", held, PULLED))), len(PAGES))
            with mock.patch.object(sitemap, "MOST", len(PAGES) - 1), self.assertRaisesRegex(sitemap.SitemapError, "holds 9 pages, and one sitemap lists 8 at most"):
                sitemap.sitemap("en", held, PULLED)


class TheSamePageInTheOtherLanguage(unittest.TestCase):
    def test_a_run_that_builds_one_site_names_no_other(self):
        with tempfile.TemporaryDirectory() as folder:
            text = sitemap.sitemap("en", {"en": sitemap.pages(site(folder))}, PULLED)
        self.assertEqual([twins for _, _, twins in entries(text)], [{}] * len(PAGES))
        self.assertNotIn("es.sazips.com", text)
        self.assertNotIn("hreflang", text)

    def test_a_run_that_builds_both_names_the_page_in_each_language_itself_included(self):
        with tempfile.TemporaryDirectory() as english, tempfile.TemporaryDirectory() as spanish:
            held = {"en": sitemap.pages(site(english)), "es": sitemap.pages(site(spanish))}
            lists = {language: entries(sitemap.sitemap(language, held, PULLED)) for language in held}
        for language, own in (("en", "https://sazips.com"), ("es", "https://es.sazips.com")):
            for (address, _, twins), at in zip(lists[language], LISTED, strict=True):
                self.assertEqual(address, f"{own}/{at}")
                self.assertEqual(twins, {"en": f"https://sazips.com/{at}", "es": f"https://es.sazips.com/{at}"})
        # A search engine goes by a pair only when each names the other: the two lists say the same of every page.
        self.assertEqual([twins for _, _, twins in lists["en"]], [twins for _, _, twins in lists["es"]])

    def test_a_page_only_one_site_holds_names_no_twin_and_is_named_by_none(self):
        with tempfile.TemporaryDirectory() as english, tempfile.TemporaryDirectory() as spanish:
            held = {"en": sitemap.pages(site(english)), "es": sitemap.pages(site(spanish, pages=PAGES[:-1]))}
            lists = {language: entries(sitemap.sitemap(language, held, PULLED)) for language in held}
        self.assertEqual(lists["en"][-1], ("https://sazips.com/about/", PULLED, {}))
        self.assertEqual([len(twins) for _, _, twins in lists["en"][:-1]], [2] * (len(PAGES) - 1))
        self.assertEqual(len(lists["es"]), len(PAGES) - 1)
        self.assertNotIn("about", str(lists["es"]))


class TheRobotsFile(unittest.TestCase):
    def test_it_closes_nothing_to_a_crawler_and_points_to_the_sites_own_list(self):
        self.assertEqual(sitemap.robots("en"), "User-agent: *\nAllow: /\n\nSitemap: https://sazips.com/sitemap.xml\n")
        self.assertEqual(sitemap.robots("es"), "User-agent: *\nAllow: /\n\nSitemap: https://es.sazips.com/sitemap.xml\n")
        for language in ("en", "es"):
            self.assertNotIn("Disallow", sitemap.robots(language))


class WhatIsWritten(unittest.TestCase):
    def test_each_site_gets_its_list_and_its_robots_file_at_its_top(self):
        with tempfile.TemporaryDirectory() as english, tempfile.TemporaryDirectory() as spanish:
            written = sitemap.write({"en": site(english), "es": site(spanish)}, PULLED)
            self.assertEqual(written, [Path(english) / "sitemap.xml", Path(english) / "robots.txt", Path(spanish) / "sitemap.xml", Path(spanish) / "robots.txt"])
            for language, folder in (("en", english), ("es", spanish)):
                held = {"en": sitemap.pages(english), "es": sitemap.pages(spanish)}
                self.assertEqual((Path(folder) / "sitemap.xml").read_text(encoding="utf-8"), sitemap.sitemap(language, held, PULLED))
                self.assertEqual((Path(folder) / "robots.txt").read_text(encoding="utf-8"), sitemap.robots(language))
            self.assertEqual(sitemap.pages(english), LISTED)        # the two files are not pages: written again, the list is the same

    def test_a_folder_with_no_page_gets_neither_file_and_one_that_is_not_there_is_not_made(self):
        with tempfile.TemporaryDirectory() as folder:
            empty, missing = Path(folder) / "empty", Path(folder) / "missing"
            site(empty, pages=(), others=NOT_PAGES)
            self.assertEqual(sitemap.write({"en": empty, "es": missing}, PULLED), [])
            self.assertFalse((empty / "sitemap.xml").exists() or (empty / "robots.txt").exists())
            self.assertFalse(missing.exists())


class TheOneCommandWritesIt(unittest.TestCase):
    """The list is made from what a site's folder holds once every edition wanted has been tried (`job.build_each`)."""

    PREVIEWS = {"english_at": "https://preview.sazips.pages.dev", "spanish_at": "https://preview.sazips-es.pages.dev"}

    def built(self, folder, spanish=True, fails=(), **told):
        """Build every edition of a made-up snapshot with a builder that writes one page a month, and hand back the folders."""
        english, other = Path(folder) / "site", Path(folder) / "site-es"

        def build(snapshot, month, out, latest, fonts, **more):
            if month in fails:
                return 2, "no mark"
            for site_folder in (out, more.get("spanish")):
                if site_folder:
                    site(site_folder, pages=(f"{month}/index.html",) + (("index.html",) if latest else ()), others=(f"{month}.txt",))
            return 0, ""
        with mock.patch.object(job, "build", build):
            snapshot = test_job.made_up(folder)
            failed = job.build_each(snapshot, snapshot.editions, english, say=lambda line: None, **({"spanish": other} if spanish else {}), **told)
        return snapshot, failed, english, other

    def test_each_site_gets_the_list_of_what_its_folder_holds_with_the_day_of_the_pull(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot, failed, english, spanish = self.built(folder, **self.PREVIEWS)
            self.assertEqual(failed, [])
            self.assertGreater(len(snapshot.editions), 1)
            for language, site_folder, own in (("en", english, "https://sazips.com"), ("es", spanish, "https://es.sazips.com")):
                listed = entries((site_folder / "sitemap.xml").read_text(encoding="utf-8"))
                self.assertEqual([address for address, _, _ in listed], [f"{own}/"] + [f"{own}/{month}/" for month in snapshot.editions])
                self.assertEqual({day for _, day, _ in listed}, {snapshot.pulled})
                self.assertEqual([sorted(twins) for _, _, twins in listed], [["en", "es"]] * len(listed))
                self.assertEqual((site_folder / "robots.txt").read_text(encoding="utf-8"), sitemap.robots(language))

    def test_a_preview_is_told_where_the_other_is_and_its_list_still_names_each_sites_own_address(self):
        with tempfile.TemporaryDirectory() as folder:
            _, _, english, spanish = self.built(folder, **self.PREVIEWS)
            for site_folder in (english, spanish):
                for name in ("sitemap.xml", "robots.txt"):
                    self.assertNotIn("pages.dev", (site_folder / name).read_text(encoding="utf-8"))

    def test_a_run_that_builds_only_the_english_site_names_no_spanish_page(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot, _, english, spanish = self.built(folder, spanish=False)
            text = (english / "sitemap.xml").read_text(encoding="utf-8")
            self.assertEqual(len(entries(text)), len(snapshot.editions) + 1)
            self.assertNotIn("es.sazips.com", text)
            self.assertFalse(spanish.exists())

    def test_a_month_that_could_not_be_built_is_not_listed_and_the_rest_are(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot, failed, english, _ = self.built(folder, fails=("2026-09",))
            self.assertEqual((snapshot.editions, failed), (["2026-09", "2026-10"], ["2026-09"]))
            listed = [address for address, _, _ in entries((english / "sitemap.xml").read_text(encoding="utf-8"))]
            self.assertEqual(listed, ["https://sazips.com/", "https://sazips.com/2026-10/"])

    def test_a_site_too_large_for_one_list_stops_the_job_and_says_why(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(sitemap, "MOST", 1):
            with self.assertRaisesRegex(job.JobError, "one sitemap lists 1 at most"):
                self.built(folder)


if __name__ == "__main__":
    unittest.main()
