"""The month's edition, proposed: what runs when the city's files hold a new month.

    python -m sazips.monthly snapshots --out site --notes notes              today's pull, through the bucket
    python -m sazips.monthly snapshots --day 2026-12-03 --out site --notes notes     a pull already stored
    python -m sazips.monthly snapshots --even-without-a-new-month --out site --notes notes     by hand only

`published/site.toml` names the pull the site is built from (sazips/published.py). Only a pull request the owner
merges changes it. This command gets the day's snapshot through the bucket (sazips/store.py) and proposes it in that
pull's place when it holds a whole month the site does not have. A pull that adds no month is stored and nothing is
proposed: the site is a monthly edition, and what the city changed in between goes in the next one's revision note.

To propose a pull it:

1. fetches the published pull from the bucket and sets the two beside each other (sazips/compare.py),
2. builds every edition from the new pull, and proposes nothing if one cannot be built,
3. works the newest edition's flags out again straight from the city's service (sazips/recheck.py), and proposes
   nothing if that cannot be done. What the check finds goes in the pull request, first if a reading does not hold,
4. writes the change to `published/site.toml` and the revision note, `published/revisions/<day>.json`, in the
   repository's working tree, for the job to commit on a branch of its own,
5. writes what the job needs under `--notes`: `proposal.json`, the pull request's `body.md`, the commit's message,
   the check's report and the full list of changed counts.

It words the pull request from the front page's own sentences, the comparison's own report and the check's own
report. It opens nothing and publishes nothing: the job does the first (.github/workflows/edition.yml) and merging
does the second.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from . import compare, counts as counts_module, edition, job, months, pull, recheck, rules, sentences, store
from .published import RECORD, REVISIONS, Published, RecordError
from .snapshot import Snapshot, SnapshotError

PREVIEW_MARK = "<!-- the preview's address goes here -->"


class MonthlyError(Exception):
    """The month cannot be proposed, and why."""


def branch(month: str, day: str) -> str:
    """The branch a proposal is committed on. A pull is never changed, so the branch for one never needs rewriting."""
    return f"edition/{month}/{day}"


def preview(month: str) -> str:
    """The name the proposal's preview is uploaded under. Never the name the site's own address serves."""
    return f"edition-{month}"


def the_month(new: Snapshot, month: str, words: sentences.Words) -> list:
    """The month as the front page will say it, in the page's own sentences: the headline, the city, and each zip named."""
    with tempfile.TemporaryDirectory(prefix="sazips-month-") as work:    # the counts cut at the month, as the builder is given them
        source, cut = new.folder / "offenses.csv", Path(work) / "offenses.csv"
        columns = job.header(source)
        pull.write(cut, columns, ([row[column] for column in columns] for row in job.rows(source) if row["month"] <= month))
        ed = edition.build(counts_module.load(cut), month)
    said, ui = sentences.front_page(words, ed), words.raw("ui")["front"]
    lines = [f"> {said['headline'].text}", ">", f"> {said['city'].text}"]
    if said["with_city"]:
        lines += [">", f"> {said['with_city'].text}"]
    row = lambda zip_code, line: f"- **{zip_code}**: {words.number(ed.zips[zip_code].this.count)}. {line.text}"
    groups = [(ui["group_high"], {z: said["flagged"][z] for z in ed.flagged if ed.zips[z].status == rules.HIGH}),
              (ui["group_low"], {z: said["flagged"][z] for z in ed.flagged if ed.zips[z].status == rules.LOW}),
              (ui["group_no_longer"], said["no_longer"] or {}),
              (ui["group_outside"].format(month=words.month(month)), said["outside"] or {})]
    for label, rows in groups:
        if rows:
            lines += ["", f"**{label}**", ""] + [row(zip_code, rows[zip_code]) for zip_code in sorted(rows)]
    return lines


def body(before: Published, new: Snapshot, added: list, comparison: compare.Comparison, built: int, words: sentences.Words,
         checked: recheck.Result) -> str:
    month = new.newest
    name = f"{words.month(month)} {months.split(month)[0]}"
    reason = (f"The city's files now hold {' and '.join(f'{words.month(m)} {months.split(m)[0]}' for m in added)} whole."
              if added else "The pull adds no month. This was asked for by hand.")
    last_day = f"{month}-{months.days_in(month):02d}"
    lost = len(checked.lost)
    # A reading that does not hold is the first thing the pull request says.
    warning = [f"**Look before merging.** Worked out again from the city's service, {recheck.many(lost, 'reading is', 'readings are')} "
               f"not what this edition says. {'It is' if lost == 1 else 'They are'} listed under \"Each flag, worked out again\".", ""] if lost else []
    lines = [
        *warning,
        sentences.dates(words, last_day, new.pulled)[0].text, "",
        f"This proposes building the site from the pull of {words.day(new.pulled)} in place of the pull of {words.day(before.snapshot)}. {reason}", "",
        "Merging rebuilds the site from that pull. Until launch the rebuilt site goes to a preview address and not to sazips.com.", "",
        PREVIEW_MARK, "",
        f"## {name} on the front page", "",
        *the_month(new, month, words), "",
        "## What the city changed in months already published", "",
        "```text", compare.report(comparison).rstrip("\n"), "```", "",
        f"The summary is in `{(REVISIONS / (new.pulled + '.json')).as_posix()}` and the full list of changed counts beside it, in "
        f"`{(REVISIONS / (new.pulled + '.csv')).as_posix()}`. The corrections log gets one entry from them, and the preview shows it. "
        "Both can be made again from the two pulls, which the bucket keeps: `python -m sazips.compare`.", "",
        "## Each flag, worked out again", "",
        f"After the edition was built, the city's service was asked again for the counts behind what {name} says, one zip at a time, "
        "and the same rule was run on its answers.", "",
        "```text", recheck.report(checked).rstrip("\n"), "```", "",
        "## Checked before this was opened", "",
        "- The tests passed in the run that opened this.",
        "- Every table of the pull agrees with the others and with the records each of the city's files holds.",
        f"- All {built} editions were built from this pull.",
        f"- {name}'s flags were worked out again straight from the city's service, as set out above.", "",
        "## Not checked", "",
        "- On a brief, only the flags were worked out again. A zip's calls or a kind of call that the edition does not flag was not.",
        "- No edition before this one was worked out again.",
        "- No reviewer has read the built pages.", "",
    ]
    return "\n".join(lines)


def propose(repo, folder, bucket, ask, out, notes, day: str | None = None, forced: bool = False, fonts=None, say=print,
            words: sentences.Words | None = None, spanish=None, english_previews: str | None = None, spanish_previews: str | None = None) -> dict:
    """Get the day's snapshot and propose it if it holds a month the site does not have. Returns what `proposal.json` says.

    `repo` is the repository's working tree: the record is read from it, and a proposal's three files are written in it.
    `forced` proposes a pull that adds no month, which the automatic run never does. `spanish` is the folder the
    Spanish site is built in as well: an edition that cannot be built in either language stops the proposal.

    A proposal's preview is named for its month (`preview`), which is known only once the pull is read. So the job
    cannot say where the two previews will be: it says which host each project serves its previews under, as in
    sazips.pages.dev, and each site's pages are told the other's preview at its name under that host.
    """
    job.both_or_one(out, spanish, english_previews, spanish_previews)       # before the bucket or the city is asked anything
    repo, notes = Path(repo), Path(notes)
    notes.mkdir(parents=True, exist_ok=True)
    words = words or sentences.Words.load("en")
    before = Published.read(repo / RECORD)

    def decided(result: dict) -> dict:
        (notes / "proposal.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        say(result["why"])
        return result

    new = Snapshot.load(store.snapshot(bucket, folder, ask, day, say))
    nothing = {"propose": False, "published": {"snapshot": before.snapshot, "edition": before.edition}, "snapshot": new.pulled}
    if new.pulled == before.snapshot:
        return decided({**nothing, "why": f"The site is already built from the pull of {new.pulled}. Nothing is proposed."})
    if new.pulled < before.snapshot:
        raise MonthlyError(f"the pull of {new.pulled} is older than the one the site is built from, {before.snapshot}: an older pull is never proposed")
    if new.newest < before.edition:
        raise MonthlyError(f"the pull of {new.pulled} holds whole months only to {new.newest}, and the site already has {before.edition}. "
                           "A month the city has taken back is the owner's to look at: nothing is proposed.")
    added = [month for month in new.editions if month > before.edition]
    if not added and not forced:
        files = new.files
        return decided({**nothing, "why": f"The pull of {new.pulled} holds no whole month after {before.edition}: the offenses file runs to "
                                          f"{files['offenses']['last']} and the calls file to {files['calls']['last']}. "
                                          "The snapshot is stored. Nothing is proposed."})

    # The note this pull would leave is an entry of the corrections log, and an entry is not edited or removed
    # (sazips/kept.py). A proposal only ever adds one: it never writes over a note that is on file.
    note, full = REVISIONS / f"{new.pulled}.json", REVISIONS / f"{new.pulled}.csv"
    on_file = [name.as_posix() for name in (note, full) if (repo / name).exists()]
    if on_file:
        raise MonthlyError(f"{' and '.join(on_file)} {'is' if len(on_file) == 1 else 'are'} already on file for the pull of {new.pulled}, and an "
                           "entry of the corrections log is not edited or removed: nothing is proposed.")

    older = Snapshot.load(store.fetch(bucket, before.snapshot, folder, say))
    comparison = compare.compare(older, new)
    compare.write(comparison, notes)       # the full list of changed counts, beside a copy of the summary
    # The corrections log gets an entry for this pull. The preview is built with it: from the notes the site has
    # published and this pull's, staged beside the job's other notes. Nothing under published/ is written yet.
    staged = notes / "revisions"
    if staged.exists():
        shutil.rmtree(staged)
    if (repo / REVISIONS).is_dir():
        shutil.copytree(repo / REVISIONS, staged)
    staged.mkdir(parents=True, exist_ok=True)
    shutil.copy(notes / "revision.json", staged / f"{new.pulled}.json")
    shutil.copy(notes / "changes.csv", staged / f"{new.pulled}.csv")
    at = lambda host: job.site.site_address(f"https://{preview(new.newest)}.{host}") if host else None       # where this proposal's preview will be
    failed = job.build_each(new, new.editions, out, fonts, say, revisions=staged, spanish=spanish,
                            english_at=at(english_previews), spanish_at=at(spanish_previews))
    if failed:
        raise MonthlyError(f"{len(failed)} of {len(new.editions)} editions could not be built from the pull of {new.pulled}: {', '.join(failed)}. Nothing is proposed.")

    month, after = new.newest, Published(new.pulled, new.newest)
    try:        # before anything is written: with no check there is no proposal
        checked = recheck.check(new, month, ask, say=say)
    except (recheck.RecheckError, pull.PullError) as error:
        raise MonthlyError(f"the {month} edition could not be worked out again from the city's service: {error}. Nothing is proposed.") from None
    name = f"{words.month(month)} {months.split(month)[0]}"
    title = f"The {name} edition" if added else f"{name}, rebuilt from the pull of {words.day(new.pulled)}"
    (repo / RECORD).write_text(after.text(), encoding="utf-8")
    (repo / note).parent.mkdir(parents=True, exist_ok=True)
    (repo / note).write_text(json.dumps(compare.summary(comparison), indent=2) + "\n", encoding="utf-8")
    shutil.copy(notes / "changes.csv", repo / full)      # the full list, which the log's entry links to
    (notes / "body.md").write_text(body(before, new, added, comparison, len(new.editions), words, checked), encoding="utf-8")
    (notes / "recheck.txt").write_text(recheck.report(checked), encoding="utf-8")
    (notes / "commit.txt").write_text(
        f"{title}\n\nBuild the site from the city's files as pulled on {new.pulled}, in place of the pull of {before.snapshot}.\n"
        f"The revision note is {note.as_posix()}, with the full list of changed counts in {full.as_posix()}.\n", encoding="utf-8")
    return decided({
        "propose": True, "published": {"snapshot": before.snapshot, "edition": before.edition}, "snapshot": new.pulled, "edition": month,
        "new_months": added, "title": title, "branch": branch(month, new.pulled), "preview": preview(month),
        "files": [RECORD.as_posix(), note.as_posix(), full.as_posix()], "editions": len(new.editions),
        "counts_changed": sum(len(table.changed) for table in comparison.tables), "verdicts_changed": len(comparison.moved),
        "rechecked": recheck.summary(checked),
        "why": f"{title}: the pull of {new.pulled} is proposed in place of the pull of {before.snapshot}.",
    })


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Propose the month: get the day's snapshot and, if it holds a month the site does not have, "
                                                 "write what a pull request for it needs.")
    parser.add_argument("snapshots", help="where snapshots are kept on this machine")
    parser.add_argument("--out", required=True, help="where to build the site")
    parser.add_argument("--notes", required=True, help="where to write proposal.json, the pull request's body and the commit's message")
    parser.add_argument("--repo", default=".", help="the repository's working tree (default: here)")
    parser.add_argument("--bucket", default=store.BUCKET, metavar="NAME", help=f"the bucket's name (default: {store.BUCKET})")
    parser.add_argument("--day", help="propose the snapshot stored for this day, YYYY-MM-DD. The city is asked only for the check of the "
                                      "edition's flags (default: today's pull)")
    parser.add_argument("--even-without-a-new-month", action="store_true", dest="forced",
                        help="propose the pull even when it adds no month. By hand only: the site is a monthly edition")
    parser.add_argument("--fonts", help="folder of @fontsource-variable packages to copy the faces from")
    parser.add_argument("--spanish", metavar="FOLDER", help="build the Spanish site too, in this folder: an edition that cannot be built in "
                                                            "either language stops the proposal")
    parser.add_argument("--english-previews", type=job.site.previews_host, metavar="HOST",
                        help="with --spanish: the host the English site's project serves its previews under, as in sazips.pages.dev. The "
                             "Spanish pages' link to English opens this proposal's preview there")
    parser.add_argument("--spanish-previews", type=job.site.previews_host, metavar="HOST",
                        help="with --spanish: the host the Spanish site's project serves its previews under, as in sazips-es.pages.dev. The "
                             "English pages' link to Spanish opens this proposal's preview there")
    args = parser.parse_args(argv)
    try:
        propose(args.repo, args.snapshots, store.Bucket.from_environment(args.bucket), pull.Service().ask, args.out, args.notes,
                day=args.day, forced=args.forced, fonts=args.fonts, say=lambda line: print(line, flush=True),
                spanish=args.spanish, english_previews=args.english_previews, spanish_previews=args.spanish_previews)
    except (MonthlyError, RecordError, pull.PullError, SnapshotError, job.JobError, store.StoreError, compare.CompareError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
