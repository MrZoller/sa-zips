# SA Zips: record of the city's files

This branch is written by a daily job, not by a person. It holds no code
and no police records, only counts.

Once a day the job asks San Antonio's open data service how many records
its two police files hold for every zip code and month. It compares the
answer with the one before and writes down what changed.

| File | What it holds |
| --- | --- |
| `counts/offenses.csv` | Offenses reported, by zip and month, as of the last check |
| `counts/calls.csv` | Calls, by zip and month, as of the last check |
| `changes.csv` | Every count that changed, appeared or disappeared, and when the job first saw it. A blank `before` means the count is new |
| `checks.csv` | One line per file per check: when, how many rows, the newest record, and what moved. A failed check gets a line too |

Times are UTC. `city_last_modified` is the city's own stamp, recorded but
not relied on. `stamp_in_file` is the date written in every row of the
offenses file.

The job and its documentation are on the `main` branch, in `watch/`.

Data: City of San Antonio, Open Data SA, Creative Commons Attribution.
This project is independent and is not affiliated with the City of San
Antonio or the San Antonio Police Department.
