"""The sitemap: every page a site holds, listed for a search engine's crawler, and the robots.txt that points to it.

A crawler follows links, and no link leads from one month to another: a reader gets there by the month picker, which
is a control and not a link. So a crawler that starts at the first page finds the newest edition and the site's own
pages, and none of the editions before it. The list is how a search engine finds those. It also suits a site that is
new, with few links to it from elsewhere, and large (docs/spec.md, "The sitemap").

Each language is a site of its own, so each has its own two files at its top: `sitemap.xml` and `robots.txt`.

- The list is made from the pages the site's folder holds once every edition is built, so it cannot name a page that
  is not there or leave out one that is. One edition's build cannot see another's pages, which is why the one command
  writes it (`job.build_each`) and the page builder does not.
- A page is a folder's `index.html`, and its address is the folder's with a closing slash: the host serves the page
  there and sends the address without the slash on to it. A list for a crawler names the address that answers.
- Each address is the site's own, never a preview's: a preview's list names sazips.com too.
- A page's copy as text and its data file are not listed. Each page's head links its own, and the index for agents
  leads to the copies. The page that answers a wrong address is not listed either: it has no address of its own.
- Every entry gives the day of the pull the site is built from, which is the day every page states.
- In a run that builds both sites, an entry names the same page in each language the page is built in, itself
  included, as a search engine asks: the two lists then name each other.

It words nothing a reader sees.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from .build import SITES    # each site's own address

SITEMAP = "sitemap.xml"
ROBOTS = "robots.txt"
PAGE = "index.html"         # a page is a folder's: the host serves it at the folder's address
MOST = 50_000               # the most addresses the sitemaps protocol lets one file list
HEAD = ('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n')
FOOT = "</urlset>\n"


class SitemapError(Exception):
    """A site's pages cannot be listed in one file."""


def pages(folder) -> list:
    """Where each page a built site holds is, under the site: "" for its first page and "78213/2026-11/" for a brief.
    The first page comes first and the rest follow in the order of their addresses, never of any count. A folder
    that is not there holds none."""
    folder = Path(folder)
    held = sorted(path.parent.relative_to(folder).as_posix() for path in folder.rglob(PAGE))
    return ["" if at == "." else at + "/" for at in held]


def entry(at: str, language: str, twins: list, pulled: str) -> str:
    """One page's entry. `twins` is each language the page is built in, this one included, when there is another."""
    same = "".join(f'<xhtml:link rel="alternate" hreflang={quoteattr(other)} href={quoteattr(f"{SITES[other]}/{at}")}/>' for other in twins)
    return f"<url><loc>{escape(f'{SITES[language]}/{at}')}</loc><lastmod>{escape(pulled)}</lastmod>{same}</url>\n"


def sitemap(language: str, held: dict, pulled: str) -> str:
    """A site's list. `held` is {language: where each of its site's pages is} for every site the run builds."""
    mine = held[language]
    if len(mine) > MOST:
        raise SitemapError(f"the site in {language} holds {len(mine):,} pages, and one sitemap lists {MOST:,} at most: "
                           "it is time for a sitemap for each year and an index of them")
    elsewhere = {other: set(theirs) for other, theirs in held.items() if other != language}
    said = []
    for at in mine:
        twins = [other for other in SITES if other == language or at in elsewhere.get(other, ())]
        said.append(entry(at, language, twins if len(twins) > 1 else [], pulled))
    return HEAD + "".join(said) + FOOT


def robots(language: str) -> str:
    """A site's robots.txt: nothing is closed to a crawler, and the list is at the site's own address."""
    return f"User-agent: *\nAllow: /\n\nSitemap: {SITES[language]}/{SITEMAP}\n"


def write(folders: dict, pulled: str) -> list:
    """Write each built site's list and its robots.txt, at its top. `folders` is {language: the folder its site is
    built in} for every site the run builds, and `pulled` the day of the pull they are built from. A folder with no
    page gets neither file. Returns what was written."""
    held = {language: pages(folder) for language, folder in folders.items()}
    written = []
    for language, folder in folders.items():
        if not held[language]:
            continue
        for name, text in ((SITEMAP, sitemap(language, held, pulled)), (ROBOTS, robots(language))):
            (Path(folder) / name).write_text(text, encoding="utf-8")
            written.append(Path(folder) / name)
    return written
