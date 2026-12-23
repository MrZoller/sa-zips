# SA Zips

SA Zips turns San Antonio's public police data into a plain-language monthly brief for every zip code. A citywide front page says which zips had an unusual month and which were normal, and every claim has a receipt one tap behind it.

**Status: launched December 10, 2026.** [sazips.com](https://sazips.com) serves the site in English and [es.sazips.com](https://es.sazips.com) in Spanish. The first version covers 34 monthly editions, February 2024 through November 2026: the citywide front page, a brief with its map for each of 61 zips, a receipt behind every flag, the list of every zip, the methods, questions and About pages, and the corrections log. A daily watch on the city's files is running. Each new month is proposed in a pull request by the monthly job, and merging it rebuilds and publishes both sites. What comes after the launch is in the [spec](docs/spec.md#the-road-to-version-1).

![The front page, a zip brief and a receipt](design/screens/overview.png)

## What the site does

- **Front page.** One sentence on the month, such as "48 of 51 zip codes had a normal October. Three didn't."
- **A brief for every zip.** Reported crime, police calls, wait times and how calls end, each compared with the zip's own past year.
- **A receipt for every claim.** The months behind the number, the rule that flagged it, and a link to the same records on the city's site.
- **No rankings.** Zips are never compared with each other or called safe or dangerous. The data is by zip code only, with no addresses and nothing about any person.

## What is in this repository

| Path | What it holds |
| --- | --- |
| [`docs/spec.md`](docs/spec.md) | The product spec: principles, data sources, rules, screens, phases and open questions |
| [`docs/flag-rule-test.md`](docs/flag-rule-test.md) | How the rule for "unusual" was tested, and why it takes two months running |
| [`docs/sentences.md`](docs/sentences.md) | Every sentence the site can say, with when it is used and a real example |
| [`docs/type-and-city-tests.md`](docs/type-and-city-tests.md) | Why a type of offense or call needs 30 a month to be judged, and why a citywide move changes no zip's flag |
| [`docs/small-numbers-test.md`](docs/small-numbers-test.md) | Why a measure under 30 a month is judged by a chance check and not left out, and why the check stops at 30 |
| [`docs/hour-minimum-test.md`](docs/hour-minimum-test.md) | Why an hour of the day needs 50 timed calls before its typical wait is shown |
| [`design/`](design/README.md) | Mockups of every screen in the first version, as images and as source files, and the mark with its icon files |
| [`design/design-system/`](design/design-system/README.md) | The Almanac design system: voice, color, type and components |
| [`sazips/`](sazips/rules.py) | The rules engine: it judges every zip and month from a table of counts. The rule itself is one file, `rules.py`. It also fills the site's sentences from the templates in `strings/en.toml`, reads wait times and call outcomes from three tables of counts (`waits.py`, `outcomes.py`, `starts.py`), judges every kind of call in a zip (`kinds.py`), reads how much of a zip lies inside San Antonio (`coverage.py`) and gathers a brief's figures (`brief.py`) |
| [`sazips/site/`](sazips/site/build.py) | The page builder: a template for each page, a stylesheet and the map, laid out from the engine's verdicts and the sentences. It writes the front page, a zip's brief with its map, the receipts, the list of every zip, the methods, questions and About pages and the corrections log, each in English and in Spanish, with a copy as plain text beside every page and a data file beside every page that states a reading. `data/locators/` holds each zip's map and how much of the zip lies inside San Antonio |
| `tests/` | Tests for the engine, the sentences and the pages, which reproduce the spec's worked examples and the mockups' words from pinned tables of counts |
| [`watch/`](watch/README.md) | The daily watch: a job that records when the city posts a new month and when it changes an old one |
| [`scripts/`](scripts/README.md) | Exploration scripts that fetch the city's data, apply the rules and draw the maps |
| [`CLAUDE.md`](CLAUDE.md) | Short working notes for coding agents |

## The rule, in brief

Each zip is measured against its own past, per day, so a short month is not marked low.

- **Usual range:** the lowest and highest of the 12 months before last month.
- **Unusually high or low:** this month and last month are both outside that range, on the same side, and each is at least two standard deviations from the 12-month average.
- **Above or below its usual range:** outside the range, but not for two months running. It is not flagged. About 8 of 51 zips land here every month by chance.
- **Too few to judge:** the zip averages fewer than 30 a month of that measure, and its change is no more than luck could explain. A small measure is still called out when luck alone would put the month that far out less than 1 time in 1,000: 20 where there are usually none is, and 1 is not. [The test](docs/small-numbers-test.md) has the numbers.

A one-month version of this rule flagged about as many zips as chance alone would. [The test](docs/flag-rule-test.md) has the numbers.

## Running the rules engine

It needs Python 3.11 or later and nothing else.

```
python -m sazips tests/fixtures/counts-2026-11-25/offenses.csv 2026-10
```

The first line prints October 2026 as the rule sees it: the city, the three flagged zips and the nine outside their usual range. The table of counts has three columns, zip, month and count, which is what the daily watch records. To judge the latest counts, check out the `watch-data` branch and point the engine at `counts/offenses.csv` or `counts/calls.csv`.

## Building the front page and its receipts

The pages are laid out with Jinja2, the one thing to install.

```
pip install -r requirements-site.txt
F=tests/fixtures
python -m sazips.site $F/counts-2026-11-25/offenses.csv $F/areas-2026-11-25/areas.csv 2026-10 --pulled 2026-11-24 --latest \
    --types $F/types-2026-11-25/worked-examples.csv --reports $F/reports-2026-11-25/reports.csv \
    --groups $F/groups-2026-11-26/offense-groups.csv --city-types $F/types-2026-11-25/city-offenses.csv \
    --calls $F/counts-2026-11-25/calls.csv --kinds $F/types-2026-11-25/worked-examples.csv \
    --waits $F/calls-2026-11-25/waits.csv --outcomes $F/calls-2026-11-25/outcomes.csv \
    --starts $F/calls-2026-11-25/starts.csv --city-waits $F/calls-2026-11-25/city-waits.csv
python -m unittest discover -s tests -t .
```

The third line writes October's front page under `build/`, which git ignores: the page, its map, the stylesheet and the one small script. With the two tables after `--types` and `--reports`, it also writes a receipt for each of the three flagged zips, and each receipt's copy as plain text. With the tables on the last four lines, it writes a brief, and its copy as plain text, for the two zips those tables are pinned for: 78213 and 78239. A brief has everything but its map. Add `--fonts scripts/render/node_modules/@fontsource-variable` to copy in the three typefaces after `npm install` in `scripts/render`. The third line runs every test for the engine, the sentences and the page.

`scripts/compare_page.py` sets a built page beside its mockup and marks every pixel that differs.

## Building an edition from the city's files

One command pulls every table an edition needs and builds the edition:

```
python -m sazips.job data/snapshots
```

It asks the city's query service to add up the tables, which takes about 13 minutes and fetches no record. It saves them as a dated snapshot under `data/snapshots/`, which git ignores, and builds the newest whole month under `build/`. `--month 2025-03` builds another month, `--all` builds every edition from February 2024, the first month the rule can judge, and `--snapshot data/snapshots/2026-11-29` builds from a pull already made and asks the city nothing. `python -m sazips.pull data/snapshots` pulls without building.

`python -m sazips.compare data/snapshots/2026-11-29 data/snapshots/2026-12-08` sets two pulls beside each other: which counts the city changed in months already pulled, and whether any verdict in an edition already built came out differently.

With `--bucket`, the snapshot is kept in the project's storage bucket: the day's snapshot is fetched if the bucket holds it, and today's is pulled and stored if it does not. A stored snapshot is never changed. That needs the bucket's key in the environment, so it is for the job on GitHub. That job, [`build-site.yml`](.github/workflows/build-site.yml), is started by hand: it builds every edition and uploads the site to Cloudflare as a preview. It cannot publish.

Every evening a second job, [`edition.yml`](.github/workflows/edition.yml), reads the watch's record. Once both of the city's files hold a whole month the site does not have, it pulls and stores a snapshot, compares it with the one the site is built from, builds every edition, works the newest one's flags out again straight from the city's service ([`sazips/recheck.py`](sazips/recheck.py)), uploads a preview and opens a pull request for the owner. [`published/site.toml`](published/site.toml) names the pull the site is built from, and merging a change to it rebuilds the site ([`publish.yml`](.github/workflows/publish.yml)). So does merging a change to what the site is built from: the code, the strings, the maps or the marks. That rebuild publishes: it is the one job that uploads to the addresses sazips.com and es.sazips.com serve, and only from `main`.

`python -m sazips.recheck data/snapshots/2026-12-08` works an edition's flags out again straight from the city's service, one zip at a time, and says whether each reading holds. The monthly job runs it before it proposes a month.

A snapshot is whole or it is nothing: the tables are checked against each other and against the records each file holds, and only then does the folder get its `manifest.json`. The [spec](docs/spec.md#the-one-command) says what a snapshot holds, how an edition is cut from it, and what the first run over every month found.

## Data

All police data comes from [Open Data SA](https://data.sanantonio.gov/), the City of San Antonio's open data site, under a Creative Commons Attribution license.

- [SAPD Offenses](https://data.sanantonio.gov/dataset/sapd-offenses): reported crime.
- [SAPD Calls for Service](https://data.sanantonio.gov/dataset/sapd-calls-for-service): calls, wait times and how calls end.
- Zip code shapes and roads come from the U.S. Census Bureau. City limits come from the city's map layers.

The city's records are never committed here. The scripts fetch them into `data/`, which git ignores. The daily watch keeps one thing, counts by zip and month, on the [`watch-data`](https://github.com/MrZoller/sa-zips/tree/watch-data) branch. One dated copy of those counts is pinned under `tests/fixtures/`, so the tests can reproduce the spec's figures without the network. Beside it are smaller tables for the zips the tests use, among them calls counted by the whole seconds they waited for 78213 and 78239. That table is close to one row for each timed call: a month, an hour of the day and a number of seconds, with no date, no incident number and no place below the zip.

## The daily watch

The city states no schedule for its files, and its "last modified" stamp moves on days when nothing in the file changed. So once a day a job asks the city's service for the count of records by zip and month, compares it with the day before, and writes down what moved. It publishes nothing. [`watch/README.md`](watch/README.md) explains what it records and why.

## How it is built

- **Python**, with pages filled in from Jinja2 templates. No map library: every map is a static image.
- **GitHub Actions** for the daily watch and the monthly job. The monthly job opens a pull request, and nothing is published until the owner merges it.
- **Cloudflare** for hosting, on Cloudflare Pages, with dated snapshots of the city's files in a storage bucket.

The [spec](docs/spec.md#how-it-runs) has the reasons and the limits.

## Running the exploration scripts

The scripts are written to be run from the repository root.

```
pip install -r requirements.txt

# every offense's zip and date, about 560,000 rows
python scripts/fetch_cols.py data/off/off_all.json f36bb931-8fb4-481c-83d9-a3589108bb20 "Zip_Code,Report_Date"

# the test of the flag rule
python scripts/flag_test.py
python scripts/flag_null.py
python scripts/flag_fixes.py
```

[`scripts/README.md`](scripts/README.md) lists every script and what it needs.

## What comes next

The phases are set out in the [spec](docs/spec.md#phases). In short:

1. The site runs quietly through two of the city's monthly refreshes, to see whether its flags hold when the city revises its files, before it is shared widely. The first was in December 2026, and the second is due in January 2027.
2. The city answered the note about 17 call types on December 21, 2026. The seven names that had gone by the city's own label are back in plain words, and two kinds have new names from the answer. Two kinds the city is unsure of stay in its words until it knows. The spec has the answer under "Trust and corrections".
3. Later versions, which the spec lists.

## About

SA Zips is an independent, non-commercial project by Chris Zoller. It is not affiliated with the City of San Antonio or the San Antonio Police Department.

## License

The code, documents and designs in this repository are under the [MIT License](LICENSE).

The police data is the City of San Antonio's, published on Open Data SA under a Creative Commons Attribution license. That license covers the data and the figures drawn from it, and it asks for credit to the city. The fonts in the designs are not part of this repository; each is under the SIL Open Font License.
