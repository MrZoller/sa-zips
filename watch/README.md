# The daily watch

Once a day a job asks the city's query service how many records its two police files hold for every zip and month. It compares the answer with the one before and writes down what changed. It publishes nothing and judges nothing.

It has run since November 25, 2026. The site depends on three things it measures:

- **When a new month appears.** The city states no schedule. On November 25, 2026 both files ended on October 31 and neither held a November record, so the city posts whole months.
- **Whether posted months change.** The site dates every page by its pull, because the city can change any month at any time. This record shows how often that happens, and to which months.
- **How long a month keeps moving.** If changes stop after a month or two, the site can say so. That is an open question in the spec.

Revisions cannot be recovered later. A count the city changes before anyone wrote it down is gone.

## Why it compares counts

The city's "last modified" stamp is not evidence of a change. On November 25, 2026 the stamp on the offenses file had moved since the day before, and all 2,880 of its zip-month counts were the same. Every row in that file also carries one date, November 1, 2026, in a column named `DateTime`. The city does not document the column; it looks like the day the file was built.

So the watch records both stamps and relies on neither. Only a change in a count is a change.

## What it records

The record lives on the [`watch-data`](https://github.com/MrZoller/sa-zips/tree/watch-data) branch, apart from the code, so `main` only changes through a pull request. That branch holds counts and nothing else. The city's records themselves are never committed.

| File | What it holds |
| --- | --- |
| `counts/offenses.csv` | Offenses reported, by zip and month, as of the last check |
| `counts/calls.csv` | Calls, by zip and month, as of the last check |
| `changes.csv` | Every count that changed, appeared or disappeared, and when the watch first saw it. A blank `before` means the count is new |
| `checks.csv` | One line per file per check: when, how many rows, the newest record, what moved, and both stamps. A failed check gets a line too, so a gap in the record is visible |

Zip values are recorded as the city writes them, including "Not Listed" and "Out of Jurisdiction". Times are UTC.

## How it decides

1. Ask for the count of records by zip and month, the total rows, and the oldest and newest record dates.
2. If the counts match the record, note the check and stop.
3. If they differ, wait a minute and ask again. Only two readings in a row that agree are believed. A file caught in the middle of a reload stays out of the record.
4. If a file lost more than a tenth of its rows, stop and record nothing for it. That is more likely a half-loaded file than a revision. A person can accept it by running the job by hand with "accept shrink" ticked.
5. Write the changes, then the new counts.

## What it tells the owner

Everything goes through GitHub's own notifications, so there is nothing else to run.

- **A new month.** The first time a month appears in either file, the job opens an issue that says so.
- **A failing watch.** When the job fails, it opens one issue and leaves it open until someone closes it.
- **The city's table has moved.** See "The city's table" below. One issue, left open until someone closes it.
- **A published reading that would change.** Once the record is saved, a later step of the same job sets the counts the site was built from beside the counts as they are now, judges every edition the site has again, and opens an issue when a reading the site shows would be another, flags first. One issue for one finding: the same finding opens no second, open or closed. The judging is not the watch's: it is [`sazips/since.py`](../sazips/since.py), which reads this record and the rule in `sazips/rules.py`. See "A published reading that would change" in the spec.
- **A weekly summary.** Every Monday morning a second job, in [`data-watch-weekly.yml`](../.github/workflows/data-watch-weekly.yml), reads the record and adds a comment to one standing issue: which posted months the city changed and by how much, any new month, and whether the check ran every day. Without it, a change to a posted month would be written down and never mentioned.

Each issue is assigned to the repository's owner, so it arrives even if the owner stops watching the repository.

## The city's table

The site's buttons for reported crime's records open the city's own table of its offenses file, set to a zip and to days. The city names that table by an id, and the site's links carry it (`OFFENSES_TABLE` in `sazips/site/build.py`). If the city rebuilds the table, the id changes and those buttons open nothing.

So once a day, after the counts, the watch asks the city's service for the table by that id. It is one request, and nothing is recorded for it: the record holds counts and nothing else.

- **The table is there:** the check says so and that is all.
- **The table is gone:** the city's service has no table by that id, or the id now names a table of another file. The job opens an issue that says what broke and how to mend it. The watch itself has not failed, so its own failure issue is not opened.
- **The service could not be asked:** a refusal or a failure of the service is not taken for a missing table. The check says it could not be made, and tries again the next day.

The watch keeps its own copy of the id (`TABLE` in `watch/watch.py`), because it runs with nothing installed. A test holds the two to the same id.

## What it does not do

- **It does not publish or republish.** The site is a monthly edition. What the watch records feeds the next entry in the corrections log.
- **It does not judge.** No usual ranges, no flags. A change that would alter a published reading is raised with the owner by a later step of the job, since December 7, 2026: `python -m sazips.since record`, which judges with the site's one rule and reads this record. The watch's own code still judges nothing, and a failure of that step leaves the record saved.
- **It does not see inside a zip's month.** It watches totals. A record that moves from one offense type to another, without changing the zip's total for the month, goes unseen. The monthly job's dated snapshots will cover that.

## Running it

It needs Python 3.9 or later and nothing else. The step that judges published readings is the site's code and needs Python 3.11, with nothing to install either.

```
python watch/watch.py work/watch --dry-run     # check against a local record, write nothing
python watch/watch.py work/watch               # check and record
python watch/summary.py work/watch             # the weekly summary, for the week ending yesterday
python -m unittest discover -s watch           # the tests, which never touch the network
python -m sazips.since record                  # what the city has changed since the published pull, and which readings it would move
```

The first run against an empty folder takes about two minutes, because it reads each file twice. To check against the real record, check out the `watch-data` branch into a folder and point the script at it:

```
git worktree add record watch-data
python watch/watch.py record --dry-run
```

The schedule is in [`.github/workflows/data-watch.yml`](../.github/workflows/data-watch.yml): every day at 23:17 UTC, which is early evening in San Antonio. The same workflow runs on any pull request that touches this folder, without recording anything, to prove the watch still works from GitHub's network.

## Two things to know about the city's service

- A firewall sits in front of it and refuses some query wording. `substr()` in a query gets an HTTP 403; `LEFT()` passes. A 403 after a change to the queries most likely means the wording, not the network.
- One query returns at most 32,000 rows. The counts by zip and month are about 2,900 rows for offenses and 3,400 for calls, and grow by about 70 a month. The watch refuses a reply that reaches the limit.

## If the record branch is lost

The workflow expects the `watch-data` branch to exist. To start a new one:

```
git worktree add --orphan -b watch-data record
python watch/watch.py record
cd record && git add -A && git commit -m "Start the record" && git push origin watch-data
```
