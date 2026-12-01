"""One pull of the city's files: a dated folder of tables with its manifest.

`sazips/pull.py` writes a snapshot, and gives it a manifest only when the pull is whole. Everything that reads one
reads it through here: the job that builds an edition (`sazips/job.py`) and the comparison of two pulls
(`sazips/compare.py`). A snapshot is read only as it was pulled: every table is checked against the manifest's
checksum first.

The standard library only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from . import months, pull, rules


def whole_through(last_day: str) -> str:
    """The newest whole month in a file whose newest record is dated `last_day`: that month if the day is its last, else the one before."""
    month = last_day[:7]
    return month if int(last_day[8:10]) == months.days_in(month) else months.shift(month, -1)


class SnapshotError(Exception):
    """The folder is not a whole snapshot, or is not as it was pulled."""


@dataclass(frozen=True)
class Snapshot:
    folder: Path
    pulled: str       # the day of the pull
    files: dict       # for each of the city's two files: its records, first day and last day when pulled
    months: tuple     # every month the calls file held
    tables: dict = field(default_factory=dict)      # each table's size and checksum, by its path in the folder

    @classmethod
    def load(cls, folder) -> "Snapshot":
        """Read a snapshot's manifest, and check every table against it: a snapshot is read only as it was pulled."""
        folder = Path(folder)
        path = folder / pull.MANIFEST
        if not path.exists():
            raise SnapshotError(f"{folder} has no {pull.MANIFEST}: a snapshot gets one only when its pull is whole. Pull again.")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        changed = [name for name, was in manifest["tables"].items()
                   if not (folder / name).is_file() or pull.checksum(folder / name) != was["sha256"]]
        if changed:
            raise SnapshotError(f"{folder} is not as it was pulled: {len(changed)} of its {len(manifest['tables'])} tables are missing or changed, "
                                f"{', '.join(changed[:3])}{' and others' if len(changed) > 3 else ''}. Pull again.")
        return cls(folder, manifest["pulled"], manifest["files"], tuple(manifest["months"]), manifest["tables"])

    @property
    def newest(self) -> str:
        """The newest month both of the city's files hold whole: each runs to its last day."""
        return whole_through(min(held["last"] for held in self.files.values()))

    @property
    def first(self) -> str:
        """The first edition: the first month with the 13 months the rule needs behind it, in both of the city's files."""
        return months.shift(max(held["first"] for held in self.files.values())[:7], rules.BASELINE + 1)

    @property
    def editions(self) -> list:
        """Every month an edition can be asked for: from the first the rule can judge to the newest whole one."""
        return [month for month in self.months if self.first <= month <= self.newest]
