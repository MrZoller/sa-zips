"""Which kinds of call officers mostly start themselves.

Close to 3 in 10 rows in the city's calls file are not calls from the public.
An officer logs a traffic stop, a patrol past an address or other work on
site, and the city's file shows it as a call with a wait of 0 seconds. The
kinds divide cleanly: of the 92 kinds with 600 calls or more in the 12 months
to October 2026, 75 were started by an officer under 1 time in 10 and 6 at
least 9 times in 10. Only "Traffic Related" sits between half and nine tenths.

The table has four columns: month, type, by_officer and calls. It is for the
whole city, because what a kind of call is does not change from zip to zip,
and a zip's own share can rest on a handful of calls.

The rule: a kind is "started by officers" when, citywide over the months
asked about, more than half of its calls have a wait under 4 seconds
(sazips/waits.py). A brief still lists such a kind and marks it. The mark
explains what the kind is; it hides nothing.
"""

from __future__ import annotations

import csv

COLUMNS = ["month", "type", "by_officer", "calls"]


class Starts:
    """(month, kind of call) -> [calls an officer started, all calls], citywide."""

    def __init__(self):
        self.cells = {}

    def add(self, month: str, kind: str, by_officer: int, calls: int) -> None:
        if not 0 <= by_officer <= calls:
            raise ValueError(f"{kind} in {month}: {by_officer} of {calls} calls cannot have been started by an officer")
        cell = self.cells.setdefault((month, kind), [0, 0])
        cell[0] += by_officer
        cell[1] += calls

    def counted(self, months) -> dict:
        """Kind of call -> (calls an officer started, all calls) over `months`."""
        months, out = set(months), {}
        for (month, kind), (by_officer, calls) in self.cells.items():
            if month in months:
                was = out.get(kind, (0, 0))
                out[kind] = (was[0] + by_officer, was[1] + calls)
        return out

    def by_officers(self, months) -> frozenset:
        """The kinds officers started more than half the time over `months`."""
        return frozenset(kind for kind, (by_officer, calls) in self.counted(months).items() if 2 * by_officer > calls)

    def rows(self) -> list:
        return sorted([month, kind, by_officer, calls] for (month, kind), (by_officer, calls) in self.cells.items())


def load(path) -> Starts:
    table = Starts()
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            table.add(row["month"], row["type"], int(row["by_officer"]), int(row["calls"]))
    return table


def save(table: Starts, path) -> None:
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(table.rows())
