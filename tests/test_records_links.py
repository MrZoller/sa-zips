"""The links that open the city's records.

The owner's choice of December 3, 2026: a button that opens reported crime's records opens the city's own table of
them, set to the zip and the month, and the city's query, whose answer is raw data, is the link under it. The city's
table cannot be set to a month of calls, so a calls button still opens the query, and a line under it says what opens.
A copy as text and a data file give the query, which a program can read.
"""

import re
import sys
import unittest
import urllib.parse
from pathlib import Path

from sazips import months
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


if __name__ == "__main__":
    unittest.main()
