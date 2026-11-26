"""Sum the whole city's wait table over a run of months, for the line a brief sets beside a zip's own wait.

    python scripts/city_waits.py <waits.csv> <first YYYY-MM> <last YYYY-MM> <out.csv>

`waits.csv` is the table scripts/fetch_call_tables.py writes when it is run for every zip. The sum has one row for each
number of seconds a call waited, citywide: about 16,000 rows for 12 months, where the table itself has about 800,000.
It gives the same waits, to the second (sazips/waits.py, City).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sazips import months, waits  # noqa: E402


def main(table, first, last, out):
    summed = waits.city(waits.load(table), months.span(first, last))
    waits.save_city(summed, out)
    reading = summed.reading()
    print(f"{out}: {len(summed.rows()):,} rows. Non-emergency: {reading.calls:,} calls, {reading.timed:,} timed, "
          f"median {reading.median // 60}:{reading.median % 60:02d}, 9 in 10 within {reading.nine_in_ten // 60}:{reading.nine_in_ten % 60:02d}.")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
