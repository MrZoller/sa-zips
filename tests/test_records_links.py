"""The links that open the city's records.

The owner's choice of December 3, 2026: a button that opens reported crime's records opens the city's own table of
them, set to the zip and the month, and the city's query, whose answer is raw data, is the link under it. The city's
table cannot be set to a month of calls, so a calls button still opens the query, and a line under it says what opens.
A copy as text and a data file give the query, which a program can read.

His choice of December 4, 2026: under whatever opens the city's records a line says the city shows them as they are
that day and the page counts them as they were on the day of its pull. He had pressed a button that said 798 and the
city showed 795: it had changed three of the records four days after the pull.
"""

import copy
import json
import re
import sys
import unittest
import urllib.parse
from pathlib import Path

from sazips import months, sentences
from sazips.site import build
from tests import test_brief, test_calls_receipt, test_city_receipt, test_copies, test_data, test_kind_receipt, test_site

sys.path.insert(0, str(Path(__file__).parent.parent / "watch"))
import watch  # noqa: E402

WORDS, MONTH = test_copies.WORDS, test_copies.MONTH
TABLE = "https://data.sanantonio.gov/dataset/sapd-offenses/resource/f36bb931-8fb4-481c-83d9-a3589108bb20/view/86d6f03f-939a-447b-885b-1899e54ac16b?filters="
RAW_LINK = re.compile(r'<a class="text-link start raw" href="([^"]+)">The same records as raw data</a>')
CALLS_LINE = '<p class="caption">This opens the city&#39;s raw data, as text. The city&#39;s own table cannot be set to a month of calls.</p>'
SOLID = re.compile(r'<a class="button" href="([^"]+)">')
OUTLINED = re.compile(r'<a class="button outline" href="([^"]+)">')
TODAY = "The city shows its records as they are today. This page counts them as they were on {day}, so the two counts can differ."
PULLED = re.compile(r"as pulled from the city(?:&#39;|')s files on ([A-Z][a-z]+ \d{1,2}, \d{4})\.")


def parts(address: str) -> list:
    """What a table's address sets the table to, in order."""
    return urllib.parse.unquote(address.removeprefix(TABLE)).split("|")


class TheCitysTable(unittest.TestCase):
    def test_its_address_names_the_zip_and_every_day_of_the_month(self):
        address = build.table_address("78216", "2026-10", "2026-10")
        self.assertTrue(address.startswith(TABLE))
        self.assertEqual(parts(address), ["Zip_Code:78216"] + [f"Report_Date:2026-10-{day:02d}" for day in range(1, 32)])
        # The table takes one value at a time, so the address is long. It was tried as written here: a stroke between
        # two values is %7C, and a colon is left as it is.
        self.assertEqual(address.removeprefix(TABLE)[:54], "Zip_Code:78216%7CReport_Date:2026-10-01%7CReport_Date:")
        self.assertNotRegex(address, r"[ |\"']")
        self.assertLess(len(address), 1000)

    def test_the_file_and_the_table_are_the_citys_own_ids(self):
        # The table is a view of the offenses file, and the city names both by an id. A change here is the city's change.
        self.assertEqual((build.OFFENSES_RESOURCE, build.OFFENSES_TABLE), ("f36bb931-8fb4-481c-83d9-a3589108bb20", "86d6f03f-939a-447b-885b-1899e54ac16b"))
        self.assertEqual(build.DATASET, "https://data.sanantonio.gov/dataset/sapd-offenses")

    def test_the_daily_watch_asks_for_the_same_table(self):
        # The watch asks the city for the table by its id once a day and tells the owner when it is gone
        # (watch/watch.py, `check_table`). It keeps its own copy of the id, because it runs with nothing installed.
        self.assertEqual(watch.TABLE["view"], build.OFFENSES_TABLE)
        self.assertEqual(watch.FILES[watch.TABLE["file"]]["resource"], build.OFFENSES_RESOURCE)

    def test_a_receipts_two_months_and_a_month_of_any_length(self):
        two = parts(build.table_address("78216", "2026-09", "2026-10"))
        self.assertEqual((len(two), two[1], two[30], two[31], two[-1]),
                         (1 + 30 + 31, "Report_Date:2026-09-01", "Report_Date:2026-09-30", "Report_Date:2026-10-01", "Report_Date:2026-10-31"))
        self.assertEqual(len(parts(build.table_address("78216", "2024-02", "2024-02"))), 1 + 29)          # a leap year
        self.assertEqual(len(parts(build.table_address("78216", "2026-02", "2026-02"))), 1 + 28)
        over = parts(build.table_address("78216", "2025-12", "2026-01"))                                  # across the turn of a year
        self.assertEqual((len(over), over[31], over[32]), (1 + 31 + 31, "Report_Date:2025-12-31", "Report_Date:2026-01-01"))
        # The longest any page asks for is two months.
        self.assertLess(max(len(build.table_address("78216", months.shift(month, -1), month)) for month in months.span("2024-02", "2026-10")), 1900)

    def test_the_whole_city_has_no_zip(self):
        city = parts(build.table_address(None, "2024-10", "2024-11"))
        self.assertEqual((len(city), city[0], city[-1]), (31 + 30, "Report_Date:2024-10-01", "Report_Date:2024-11-30"))
        self.assertNotIn("Zip_Code", build.table_address(None, "2024-10", "2024-11"))

    def test_the_days_it_names_are_the_days_the_query_asks_for(self):
        # The query asks from the first day of one month to before the first day of the month after the last.
        for first, last in (("2026-10", "2026-10"), ("2026-09", "2026-10"), ("2024-02", "2024-02"), ("2025-12", "2026-01")):
            query = urllib.parse.unquote(build.records_address("78216", first, last))
            start, end = re.search(r'"Report_Date">=\'([\d-]+)\' AND "Report_Date"<\'([\d-]+)\'', query).groups()
            days = [part.removeprefix("Report_Date:") for part in parts(build.table_address("78216", first, last))[1:]]
            self.assertEqual((days[0], len(days)), (start, len(set(days))), (first, last))
            self.assertTrue(all(start <= day < end for day in days), (first, last))
            last_day = f"{last}-{months.days_in(last):02d}"
            self.assertEqual((days[-1], months.shift(last, 1) + "-01"), (last_day, end), (first, last))
            self.assertEqual(days, sorted(days), (first, last))


class TheWords(unittest.TestCase):
    def test_they_are_these(self):
        # Each is the owner's to approve.
        self.assertEqual(WORDS.raw("ui.records"), {
            "raw": "The same records as raw data",
            "calls": "This opens the city's raw data, as text. The city's own table cannot be set to a month of calls."})


class OnAReceipt(unittest.TestCase):
    def test_reported_crimes_button_opens_the_table_and_the_query_is_the_link_under_it(self):
        receipt = test_site.receipt("78216")
        page = build.render_receipt(receipt)
        table, query = build.table_address("78216", "2026-09", "2026-10"), build.records_address("78216", "2026-09", "2026-10")
        self.assertEqual((receipt["source"]["table"], receipt["source"]["records"]), (table, query))
        self.assertEqual(SOLID.findall(page), [table])                       # still one solid button
        self.assertEqual(RAW_LINK.findall(page), [query])
        self.assertLess(page.index('<a class="button" href='), page.index('<a class="text-link start raw"'))
        self.assertLess(page.index('<a class="text-link start raw"'), page.index(">About this dataset</a>"))
        self.assertNotIn("cannot be set to a month of calls", page)
        # The data file gives the query: a program reads it, and the table is drawn by a script.
        self.assertEqual(receipt["data"]["records_at_the_city"], query)

    def test_the_citys_receipt_opens_the_table_for_every_zip(self):
        receipt = test_city_receipt.PAGE["2024-11"]
        page = build.render_receipt(receipt)
        self.assertEqual(SOLID.findall(page), [build.table_address(None, "2024-10", "2024-11")])
        self.assertNotIn("Zip_Code", SOLID.findall(page)[0])
        self.assertEqual(RAW_LINK.findall(page), [build.city_records_address("2024-10", "2024-11")])

    def test_a_calls_button_opens_the_query_and_a_line_says_what_opens(self):
        for name, receipt in (("calls", test_calls_receipt.PAGE["78213"]), ("kind", test_kind_receipt.SHOTS), ("kind, by officers", test_kind_receipt.PLAN)):
            page = build.render_receipt(receipt)
            self.assertIsNone(receipt["source"]["table"], name)
            self.assertEqual(SOLID.findall(page), [receipt["source"]["records"]], name)
            self.assertTrue(receipt["source"]["records"].startswith(build.QUERY), name)
            self.assertEqual(page.count(CALLS_LINE), 1, name)
            self.assertLess(page.index('<a class="button" href='), page.index(CALLS_LINE), name)
            self.assertEqual(RAW_LINK.findall(page), [], name)
            self.assertNotIn("/view/", page, name)                              # no table of calls is linked


class OnABrief(unittest.TestCase):
    def test_reported_crimes_button_opens_the_table_and_calls_the_query(self):
        for zip_code in ("78213", "78239"):
            context = test_brief.PAGES[zip_code]
            page = build.render_brief(context)
            table, query = build.table_address(zip_code, MONTH, MONTH), build.records_address(zip_code, MONTH, MONTH)
            self.assertEqual(SOLID.findall(page), [table], zip_code)             # the screen's one solid button
            self.assertEqual(RAW_LINK.findall(page), [query], zip_code)
            self.assertEqual(OUTLINED.findall(page), [build.calls_records_address(zip_code, MONTH, MONTH)], zip_code)
            self.assertEqual(page.count(CALLS_LINE), 1, zip_code)
            crime = page[page.index("<h2>Reported crime</h2>"):page.index("<h2>Police calls</h2>")]
            calls = page[page.index("<h2>Police calls</h2>"):page.index("<h2>How long is the wait?</h2>")]
            self.assertEqual((len(RAW_LINK.findall(crime)), crime.count(CALLS_LINE), len(RAW_LINK.findall(calls)), calls.count(CALLS_LINE)), (1, 0, 0, 1), zip_code)
            self.assertLess(calls.index('<a class="button outline"'), calls.index(CALLS_LINE), zip_code)

    def test_its_two_copies_give_the_query(self):
        held = test_data.BIG
        self.assertEqual(held["reported_crime"]["records_at_the_city"], build.records_address("78213", MONTH, MONTH))
        self.assertEqual(held["police_calls"]["records_at_the_city"], build.calls_records_address("78213", MONTH, MONTH))
        self.assertNotIn("/view/", str(held))


class OnTheListOfEveryZip(unittest.TestCase):
    def test_a_rows_link_opens_the_table_and_its_copies_give_the_query(self):
        context = test_copies.every_zip()
        page = build.render_zips(context)
        rows = [row for group in context["groups"] for row in group["rows"]]
        with_records = [row for row in rows if row["records"]]
        # A zip with no offense on file that month has nothing to open, in either form.
        self.assertEqual([row["zip"] for row in rows if not row["records"]], [row["zip"] for row in rows if row["count"] == "0"])
        self.assertEqual((len(rows), len(with_records)), (67, 62))
        for row in rows:
            self.assertEqual(row["table"], build.table_address(row["zip"], MONTH, MONTH) if row["records"] else None, row["zip"])
        links = re.findall(r'<a class="text-link" href="([^"]+)">The city&#39;s records</a>', page)
        self.assertEqual(links, [row["table"] for row in with_records])
        self.assertNotIn("datastore_search_sql", page)
        # The copy as text and the data file give the query for the same zips.
        copy = test_copies.COPIES["zips"]
        self.assertEqual(re.findall(r"The city's records: (\S+)", copy), [row["records"] for row in with_records])
        self.assertTrue(all(address.startswith(build.QUERY) for address in re.findall(r"The city's records: (\S+)", copy)))
        held = [row["records_at_the_city"] for rows in context["data"]["zips"].values() for row in rows if row["records_at_the_city"]]
        self.assertEqual(sorted(held), sorted(row["records"] for row in with_records))


class WhatTheCityShowsToday(unittest.TestCase):
    """The line under whatever opens the city's records."""

    def line(self, page: str) -> str:
        """The line as the page should show it: with the day the page itself says its records were pulled."""
        days = set(PULLED.findall(page))
        self.assertEqual(len(days), 1, days)
        return f'<p class="caption">{TODAY.format(day=days.pop())}</p>'

    def test_its_words_are_these(self):
        # The owner's words. It says the two counts can differ, and neither which is right nor why the city changed one.
        self.assertEqual(WORDS.raw("dates.today"), TODAY.replace("{day}", "{pulled}"))
        self.assertEqual(sentences.today(WORDS, "2026-11-30").text, TODAY.format(day="November 30, 2026"))
        # One wording for every page: it names no count, so it reads the same under a button that opens one record.
        self.assertNotRegex(WORDS.raw("dates.today"), r"\{(?!pulled\})")
        self.assertEqual(WORDS.raw("brief.records.one"), "Open this record at the city")

    def test_a_receipt_for_reported_crime_says_it_between_its_button_and_the_raw_data(self):
        for name, receipt in (("a zip's", test_site.receipt("78216")), ("the city's", test_city_receipt.PAGE["2024-11"])):
            page = build.render_receipt(receipt)
            line = self.line(page)
            self.assertEqual(page.count(line), 1, name)
            self.assertRegex(page, r'<a class="button" href="[^"]+">[^<]+</a>\n' + re.escape(line) + r'\n<a class="text-link start raw" ', name)
            self.assertIn(receipt["today"], line, name)

    def test_a_receipt_for_calls_says_it_after_the_line_that_says_what_opens(self):
        for name, receipt in (("calls", test_calls_receipt.PAGE["78213"]), ("kind", test_kind_receipt.SHOTS), ("kind, by officers", test_kind_receipt.PLAN)):
            page = build.render_receipt(receipt)
            line = self.line(page)
            self.assertEqual(page.count(line), 1, name)
            self.assertRegex(page, r'<a class="button" href="[^"]+">[^<]+</a>\n' + re.escape(CALLS_LINE + "\n" + line + "\n"), name)

    def test_a_brief_says_it_under_each_of_its_two_buttons(self):
        for zip_code in ("78213", "78239"):
            page = build.render_brief(test_brief.PAGES[zip_code])
            line = self.line(page)
            crime = page[page.index("<h2>Reported crime</h2>"):page.index("<h2>Police calls</h2>")]
            calls = page[page.index("<h2>Police calls</h2>"):page.index("<h2>How long is the wait?</h2>")]
            self.assertEqual((page.count(line), crime.count(line), calls.count(line)), (2, 1, 1), zip_code)
            self.assertRegex(crime, r'<a class="button" href="[^"]+">[^<]+</a>\n' + re.escape(line) + r'\n<a class="text-link start raw" ', zip_code)
            self.assertRegex(calls, r'<a class="button outline" href="[^"]+">[^<]+</a>\n' + re.escape(CALLS_LINE + "\n" + line + "\n"), zip_code)

    def test_a_count_with_nothing_to_open_has_no_line(self):
        # A month with no offense on file has no button, and the line is about what a button opens.
        context = copy.deepcopy(test_brief.PAGES["78239"])
        line = self.line(build.render_brief(context))
        context["crime"]["records"] = None
        page = build.render_brief(context)
        crime = page[page.index("<h2>Reported crime</h2>"):page.index("<h2>Police calls</h2>")]
        self.assertEqual((page.count(line), crime.count(line), crime.count('class="button"')), (1, 0, 0))
        context["calls"]["records"] = None
        self.assertEqual(build.render_brief(context).count(line), 0)

    def test_the_list_of_every_zip_says_it_once_for_every_rows_link(self):
        context = test_copies.every_zip()
        page = build.render_zips(context)
        line = self.line(page)
        header = page[page.index("<header"):page.index("</header>")]
        self.assertEqual((page.count(line), header.count(line)), (1, 1))
        # After the sentence that promises the links, and before the caption for the bars, which sits on the rows.
        self.assertLess(header.index(context["lead"].replace("'", "&#39;")), header.index(line))
        self.assertIn(line + '\n<p class="caption">' + context["bar_caption"].replace("'", "&#39;") + "</p>", header)
        self.assertGreater(page.count(">The city&#39;s records</a>"), 60)

    def test_each_copy_as_text_says_it_after_the_line_that_dates_the_records(self):
        said = TODAY.format(day="November 24, 2026")
        receipts = (test_site.receipt("78216"), test_city_receipt.PAGE["2024-11"], test_calls_receipt.PAGE["78213"], test_kind_receipt.SHOTS, test_kind_receipt.PLAN)
        for receipt in receipts:
            dated = [line for line in receipt["text"].splitlines() if said in line]
            self.assertEqual((receipt["text"].count(said), len(dated)), (1, 1), receipt["title"])
            self.assertRegex(dated[0], r"License CC BY\. Records through [A-Z][a-z]+ \d+, \d{4}, as pulled from the city's files on November 24, 2026\. "
                             + re.escape(said) + "$", receipt["title"])
        for zip_code in ("78213", "78239"):
            text = test_brief.PAGES[zip_code]["text"]
            self.assertEqual(text.count(said), 1, zip_code)
            self.assertIn("as pulled from the city's files on November 24, 2026. If the city later changes a number shown here, "
                          "the corrections log says so. " + said + "\n", text, zip_code)
        # The list's copy gives every zip's records at the city, and says it once before them.
        for name in ("zips", "zips, a quiet month"):
            blocks = test_copies.COPIES[name].split("\n\n")
            self.assertEqual((test_copies.COPIES[name].count(said), blocks[1].splitlines()[-1]), (1, said), name)
            self.assertLess(test_copies.COPIES[name].index(said), test_copies.COPIES[name].index("The city's records: "), name)

    def test_a_page_that_opens_no_records_does_not_say_it(self):
        # The front page, the methods page, the questions page, the About page and the corrections log link no records.
        for name, text in test_copies.COPIES.items():
            if not name.startswith("zips"):
                self.assertNotIn("as they are today", text, name)

    def test_a_data_file_gives_the_day_of_the_pull_and_not_the_sentence(self):
        # A program compares dates: the file already gives the day of the pull, and its shape is the owner's choice.
        files = (test_data.BIG, test_site.receipt("78216")["data"], test_kind_receipt.SHOTS["data"], test_copies.every_zip()["data"])
        for held in files:
            self.assertNotIn("as they are today", json.dumps(held), held["file"])
            self.assertEqual(held["source"]["pulled"], "2026-11-24", held["file"])


if __name__ == "__main__":
    unittest.main()
