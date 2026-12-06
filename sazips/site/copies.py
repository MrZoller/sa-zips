"""The copy as plain text of each page that is not a brief or a receipt: the front page, the list of every zip, the
methods page, the questions page, the About page and the corrections log.

A copy is made from what its page's template is given (sazips/site/build.py), in the template's order: the page's own
words, every list whole, and each link's address after its label. It has two lines of its own, a title and the page's
address, and a row of a list names its zip's brief. Those words, and the punctuation that sets a label before what it
labels, are under `ui.copy` in the strings file. A copy words nothing else.

What stands on a page for a picture or a control is left out: a map and its legend, a bar and its caption, the month
picker, the zip box, the list of sections, the footer's links. A brief's and a receipt's copies are older and are made
in sazips/sentences.py.
"""

from __future__ import annotations

import re

OUTSIDE = re.compile(r"[a-z][a-z0-9+.-]*:")      # an address that already names its site: the city's


class Copy:
    """The lines of one page's copy. `c` is what the page's template is given, `site` the site's own address, and `at`
    where the page sits under it."""

    def __init__(self, c: dict, site: str, at: str):
        self.c, self.site, self.at = c, site, at
        self.ui, self.t, self.root = c["ui"], c["ui"]["copy"], c["root"]
        self.sections = []

    def address(self, href: str) -> str:
        """A link's address in full. A page writes its links from where it sits; a copy is read anywhere."""
        if OUTSIDE.match(href):
            return href
        if not href.startswith(self.root):
            raise ValueError(f"the link {href!r} does not start at the top of the site, {self.root!r}")
        return f"{self.site}/{href[len(self.root):]}"

    def link(self, item: dict) -> str:
        return self.t["link"].format(label=item["label"], address=self.address(item["href"]))

    def entry(self, term, text) -> str:
        return self.t["entry"].format(term=term, text=text)

    def entries(self, rows) -> list:
        return [self.entry(row["term"], row["text"]) for row in rows]

    def add(self, *lines) -> None:
        """One section: its lines, with a blank line before the next."""
        self.sections.append([line for line in lines if line])

    def zip_row(self, row: dict) -> str:
        """One zip of a list: where it is, its count and what the page says of it, then where each of its links leads."""
        who = self.t["where"].format(zip=row["zip"], area=row["area"]) if row["area"] else row["zip"]
        said = self.t["counted_few" if row["few"] else "counted"].format(offenses=row["offenses"], note=row["note"])
        links = [self.t["brief"].format(address=self.address(row["brief"]))] if row["brief"] else []
        if row["receipt"]:
            links.append(self.link({"label": self.ui["front"]["how_we_know"], "href": row["receipt"]}))
        if row.get("records"):
            links.append(self.link({"label": self.ui["zips"]["records"], "href": row["records"]}))
        return " ".join([self.entry(who, said), *links])

    def group(self, label: str, rows: list, note: str | None = None) -> None:
        """A group of zips under its label and how many it holds, as the page heads it."""
        self.add(self.entry(label, len(rows)), note, *[self.zip_row(row) for row in rows])

    def translated(self) -> list:
        """What a translated page's copy carries after the lines every page ends on: the line that says the page is a
        translation, then the same page on the English site, under the words the page's top strip links it by. Its
        address is the English site's own, whatever a preview's link opens. Nothing in English."""
        if not self.c.get("translated"):
            return []
        return [self.c["translated"]["line"], self.t["link"].format(label=self.c["other_language"]["label"], address=self.c["translated"]["english"])]

    def text(self, title: str, *foot) -> str:
        """The whole copy: the title, the sections, the lines every page ends on, how to cite the page, and its address."""
        blocks = [[title], *self.sections, [line for line in (*foot, *self.translated()) if line],
                  [self.t["cite"].format(cite=self.c["cite"]), self.t["address"].format(address=f"{self.site}/{self.at}")]]
        return "\n\n".join("\n".join(str(line) for line in block) for block in blocks if block) + "\n"


def front(c: dict, site: str, at: str) -> str:
    """A month's front page."""
    k, page = Copy(c, site, at), c["ui"]["front"]
    k.add(" ".join(part for part in (c["headline"], c["city"], c["with_city"], k.link(c["city_how"]) if c["city_how"] else None) if part),
          page["map_caption"])
    for group in c["groups"]:
        k.group(group["label"], group["rows"])
    if c["outside"]:
        k.group(c["outside"]["label"], c["outside"]["rows"], c["outside"]["note"])
    box = c["box"]
    k.add(k.entry(box["label"], box["text"]) + " " + k.link({"label": box["link"], "href": box["href"]}))
    k.add(" ".join([k.entry(page["rest"], c["rest"]), *([k.link(c["all_zips"])] if c["all_zips"] else [])]))
    # The page's own source line credits the map's shapes. The copy draws no map, so it ends as the list of every zip does.
    return k.text(k.t["title"]["front"].format(month=c["edition"]),
                  k.entry(page["read"], " ".join(page["read_lines"])), " ".join(c["dates"]), c["ui"]["zips"]["source"])


def zips(c: dict, site: str, at: str) -> str:
    """The list of every zip for a month."""
    k, page = Copy(c, site, at), c["ui"]["front"]
    k.add(f'{c["headline"]} {c["lead"]}', c["today"])
    for group in c["groups"]:
        k.group(group["label"], group["rows"], group["note"])
    return k.text(k.t["title"]["zips"].format(month=c["edition"]),
                  k.entry(page["read"], " ".join(page["read_lines"])), " ".join(c["dates"]), c["source"])


def readings(k: Copy, c: dict) -> list:
    """What each reading means, in the methods page's own entries: its copy has them, and so has the index for agents."""
    page, judged = c["page"]["judged"], c["judged"]
    return [*k.entries([judged["range"], judged["inside"]]), k.entry(page["outside"], judged["outside"]),
            # On the page the two labels share one line of words. Here each label carries it.
            k.entry(page["high"], page["flagged"]), k.entry(page["low"], page["flagged"]),
            k.entry(page["few"], f'{judged["few"]} {page["each"]}')]


def methods(c: dict, site: str, at: str) -> str:
    """The methods page, with every name in its two tables."""
    k, page, judged = Copy(c, site, at), c["page"], c["judged"]
    pairs = lambda rows: [k.t["pair"].format(says=page["says"], city=page["label"])] + [k.t["pair"].format(says=row["says"], city=row["city"]) for row in rows]
    k.add(f'{page["headline"]} {page["lead"]}')
    k.add(page["data"]["heading"], page["data"]["intro"], *k.entries(c["data"]["entries"]), page["data"]["after"], *[k.link(link) for link in c["data"]["links"]])
    k.add(page["counted"]["heading"], *k.entries(c["counted"]))
    k.add(page["judged"]["heading"], page["judged"]["intro"], *readings(k, c))
    if judged["examples"]:
        k.add(judged["examples_heading"], *[" ".join([k.entry(k.t["example"].format(zip=example["zip"], status=example["status"]["label"]), example["said"]),
                                                      *([k.link(example["link"])] if example["link"] else [])]) for example in judged["examples"]])
    k.add(page["judged"]["fine"], *k.entries(judged["fine"]))
    k.add(page["waits"]["heading"], page["waits"]["intro"], *k.entries(c["waits"]))
    k.add(page["outcomes"]["heading"], page["outcomes"]["intro"], *pairs(c["outcomes"]["rows"]), c["outcomes"]["said"],
          k.entry(page["outcomes"]["nor_heading"], page["outcomes"]["nor"]))
    k.add(page["notcovered"]["heading"], page["notcovered"]["intro"],
          *[" ".join([k.entry(row["term"], row["text"]), *([row["listed"]] if "listed" in row else [])]) for row in c["notcovered"]["entries"]],
          c["notcovered"]["zips"])
    k.add(page["limits"]["heading"], *k.entries(c["limits"]))
    k.add(page["names"]["heading"], page["names"]["intro"])
    k.add(page["names"]["offenses"], *pairs(c["names"]["offenses"]))
    k.add(page["names"]["calls"], *pairs(c["names"]["calls"]))
    k.add(page["check"]["heading"], page["check"]["text"], *[k.link(link) for link in c["check"]])
    return k.text(k.t["title"]["methods"], " ".join(c["dates"]), page["foot"]["source"])


def questions(c: dict, site: str, at: str) -> str:
    """The questions page: each question, its answer, and where its link leads."""
    k, page = Copy(c, site, at), c["page"]
    k.add(f'{page["headline"]} {page["lead"]}')
    for number, row in enumerate(c["asked"], 1):
        k.add(k.t["question"].format(number=number, question=row["question"]), row["answer"], k.link(row["link"]) if row["link"] else None)
    return k.text(k.t["title"]["questions"], " ".join(c["dates"]), page["foot"]["source"])


def about(c: dict, site: str, at: str) -> str:
    """The About page. One of its lines holds a link on the page, the project's address for mail: the copy gives the words."""
    k, page = Copy(c, site, at), c["page"]
    plain = lambda marked: str(marked.striptags())
    k.add(f'{page["headline"]} {page["lead"]}')
    k.add(page["who"]["heading"], " ".join([plain(c["made"]), page["who"]["why"], page["who"]["own"]]))
    k.add(page["what"]["heading"], *k.entries(c["what"]), *[k.link(link) for link in c["links"]])
    k.add(page["touch"]["heading"], " ".join([plain(c["write"]), page["touch"]["ideas"], page["touch"]["reply"]]))
    k.add(page["wrong"]["heading"], page["wrong"]["use"], *k.entries(c["wrong"]), page["wrong"]["log"],
          k.link({"label": page["wrong"]["link"], "href": c["corrections"]}))
    return k.text(k.t["title"]["about"], " ".join(c["dates"]), page["foot"]["source"])


def corrections(c: dict, site: str, at: str) -> str:
    """The corrections log: its fixed words, and every entry with each count and each reading that changed."""
    k, page = Copy(c, site, at), c["page"]
    side = lambda s: k.t["side"].format(label=s["label"], count=s["count"], status=s["status"], usual=s["usual"])
    k.add(f'{page["headline"]} {page["lead"]}')
    k.add(k.entry(page["rechecked"]["heading"], page["rechecked"]["text"]))
    k.add(page["kinds"]["heading"], *k.entries(c["kinds"]))
    if not c["log"]:
        k.add(page["empty"])
    for group in c["log"]:
        k.add(k.entry(group["month"], len(group["entries"])))
        for e in group["entries"]:
            if e["by_hand"]:        # a correction or a rule change, in the page's order: its two sides, its words, where it points
                k.add(k.entry(e["day"], e["kind"]), e["headline"],
                      *[k.entry(s["label"], s["said"] or f'{s["figure"]} {s["unit"]}') for s in e["sides"]],
                      e["text"], e["credit"], *[k.link(link) for link in e["links"]])
                continue
            k.add(k.entry(e["day"], e["kind"]), k.entry(e["headline"], e["text"]),
                  *[k.entry(row["label"], row["count"]) for row in e["rows"]], e["others"], e["verdicts_heading"],
                  *[k.t["verdict"].format(who=v["who"], what=v["what"], published=side(v["sides"][0]), now=side(v["sides"][1])) for v in e["verdicts"]],
                  k.link(e["data"]) if e["data"] else None)
    k.add(page["works"]["heading"], *k.entries(c["works"]), *[k.link(link) for link in c["links"]])
    return k.text(k.t["title"]["corrections"], " ".join(c["dates"]), page["foot"]["source"])


def index(c: dict, site: str, listed: dict) -> str:
    """The index for agents: llms.txt at the top of the site, in the form that name asks for. A title, one line on what
    the site is, then how its figures are read, what a reading means, what is counted and where each kind of page is,
    and under three headings a link to the copy as text of the newest month's two pages, of the site's four, and of
    every month's front page.

    `c` is what the methods page's template is given: what a reading means and what is counted are that page's own
    entries. `listed` is the rest (`build.index_context`): the lines to read the figures by, each kind of page's
    address, and each link's title and address. The index words nothing but `ui.index`."""
    k, t, page, ui = Copy(c, site, ""), c["ui"]["index"], c["page"], c["ui"]
    item = lambda text: t["item"].format(text=text)
    links = lambda rows: [t["link"].format(title=row["title"], address=row["address"]) for row in rows]
    blocks = [
        [f'# {ui["site"]["name"]}'],
        [f'> {t["summary"]}'],
        [" ".join(c["dates"]), listed["source"], *listed["translated"]],
        [f'### {ui["front"]["read"]}', "", *[item(line) for line in listed["read"]]],
        [f'### {page["judged"]["heading"]}', "", page["judged"]["intro"], "", *[item(line) for line in readings(k, c)]],
        [f'### {page["counted"]["heading"]}', "", *[item(line) for line in k.entries(c["counted"])]],
        [f'### {t["addresses"]}', "", *listed["where"], "",
         *[t["pattern"].format(address=row["address"], what=row["what"]) for row in listed["patterns"]]],
        [f'## {t["newest"]}', "", *links(listed["newest"])],
        [f'## {t["site"]}', "", *links(listed["site"])],
        [f'## {t["every"]}', "", *links(listed["months"])],
    ]
    return "\n\n".join("\n".join(block) for block in blocks) + "\n"
