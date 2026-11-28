# SA Zips: working notes

SA Zips will be a mobile-first static website that turns San Antonio's public police data into a plain-language monthly brief for every zip code. The design is done and building has started. The daily watch runs on a schedule, and the monthly job is being built in `sazips/`: the rules engine, the sentences, the front page, a receipt for each flagged zip, the tables a brief's waits and call outcomes are read from, the list of every kind of call a brief judges, and the brief itself, with its map. A map is drawn for the 51 zips judged on reported crime and for 78239. The other pages are not generated yet.

## Where things are

- `docs/spec.md` is the product spec and the source of truth. If code and the spec disagree, say so; do not pick one quietly.
- `docs/flag-rule-test.md` explains why "unusual" takes two months running.
- `docs/type-and-city-tests.md` explains why a type needs 30 a month to be judged, and why a citywide move changes no zip's flag.
- `docs/small-numbers-test.md` explains why a measure under 30 a month is judged by a chance check, and why the check stops at 30.
- `docs/hour-minimum-test.md` explains why an hour of the day needs 50 timed calls before its wait is shown.
- `design/screens/` has an image of every screen. `design/mockups/` has their source. The 78213 brief is taller than the canvas can show: edit `AlmanacBrief.dc.html`, then run `python scripts/continue_board.py AlmanacBrief "Police calls"` to cut its two boards again. `design/design-system/README.md` is the brand book. `design/logo/` has the mark and its icon files.
- `sazips/` is the rules engine: `python -m sazips <counts.csv> <YYYY-MM>`. The rule is `sazips/rules.py` and lives nowhere else. Its tests are in `tests/`: `python -m unittest discover -s tests -t .`
- `sazips/strings/en.toml` holds every sentence the site fills in, and `sazips/sentences.py` picks and fills them. `docs/sentences.md` lists them with real examples and is written by `python -m sazips.catalogue > docs/sentences.md`. To change wording, change the strings file and run that. A count of a kind of call is said through `sentences.counted` ("1 fight call", "328 hang-up calls to 911"), and a usual range beside a count through `sentences.usual_said` ("usually none", never "usual 0 to 0").
- `sazips/waits.py`, `sazips/outcomes.py` and `sazips/starts.py` hold the three call tables: calls counted by the whole seconds they waited, by how they ended, and, for the whole city, by whether an officer started them. `scripts/fetch_call_tables.py <first> <last> <folder> [--zips ...]` asks the city's service to add them up. Read a wait through `waits.read`, which gives none from under 100 timed calls, or under 50 for one hour of the day; do not work one out another way.
- `sazips/kinds.py` judges every kind of call in a zip for the list under a brief's "Police calls" and sorts it into the list's four parts: outside its usual range, inside, started by officers, too few to judge. A kind too few to judge is listed as that whoever starts it. A kind that is unusually high or low comes before one that is a single month outside its range, in the list and in the brief's opening (`kinds.called_out`), and its sentence says "a second month", never last month's count: the range is stated for this month's number of days. Do not group kinds by hand.
- `sazips/brief.py` gathers what a brief says about a zip from the tables, and words nothing. A change is said as a percent only from 30 in the earlier period (`brief.in_percent`), a zip's own month against the same month last year included; from fewer, give the earlier count, and do not set the city's change beside it. The class of each type of offense is the city's own, fetched by `scripts/fetch_offense_groups.py`: do not class a type by hand. The city's wait comes from its table summed over every zip (`waits.City`, written by `scripts/city_waits.py`): the whole table is too large to pin or to read for each brief.
- `sazips/coverage.py` reads how much of a zip lies inside San Antonio, in each other city and outside any city, by area. `scripts/fetch_locator_shapes.py data/shapes` fetches every map's shapes in one go, and `scripts/make_locator.py data/shapes <zip> ...` measures each zip, draws its map and places its names, and writes both to `sazips/site/data/locators/`. It needs shapely, numpy and the fetched shapes, and it measures every name from the faces the site serves (`--fonts`, with fonttools, brotli and uharfbuzz) and writes the room each takes: never reckon a name's size from its number of letters. The page builder needs none of them. A name placed by hand, or a map framed by hand, goes in `scripts/locators.toml`, never in the record the script writes. After drawing, look: `scripts/preview_locators.py` writes a sheet of every map as its brief draws it, and the script lists what to look at. Every zip that borders the brief's zip is named on its map, and every other city in the zip is named in words: never drop one for room. A highway's name is the one thing that gives way. A zip with no map gets no brief.
- `sazips/site/` builds the pages with Jinja2: `python -m sazips.site <offenses.csv> <areas.csv> <YYYY-MM> --pulled <YYYY-MM-DD>` writes the front page under `build/`, with `--types <types.csv> --reports <reports.csv>` a receipt and its text copy for each flagged zip, and with `--groups` and the five call tables (`--calls --kinds --waits --outcomes --starts`, and `--city-types` and `--city-waits` when the tables do not hold every zip) a brief, its text copy and its map for each zip. On a brief's map a bordering zip is a link only when the site has its brief: `--has-brief` names those zips when the tables do not hold every zip. A long list is whole in the page: the first eight rows show, and the rest carry the class `more`. Every size on a brief's map is a share of the picture's width (`--u` in the stylesheet), and a linked name's tap area comes from `maps.Locator.taps`, which stops it short of the name next to it: give a name on the map no fixed size and no fixed tap area. Check a change to a page at 320 and 360 px wide as well as 390. One template a page, with the brief's map in a template of its own (`locator.html`) so the sheet of maps draws it the same way; one stylesheet (`static/site.css`) and one small script. In a template, never name a value `copy`, `items`, `keys` or `values`: Jinja2 returns the table's own method. `scripts/compare_page.py` compares a built page with its mockup, words and pixels; `--without` takes a part not built yet off the mockup first. The page tests need Jinja2 (`requirements-site.txt`); nothing else in `sazips/` does.
- `watch/` is the daily watch, described in `watch/README.md`. It uses the standard library only and has tests: `python -m unittest discover -s watch`.
- `scripts/` holds exploration scripts, described in `scripts/README.md`. Run them from the repository root.
- `data/`, `work/`, `render/`, `build/` and `record/` are local only. The city's records are fetched, never committed. The daily watch keeps counts by zip and month on the `watch-data` branch, and nothing else belongs there. One dated copy of those counts is pinned under `tests/fixtures/` for the worked-example tests, beside tables of counts by type, records by patrol area and police reports for the zips those tests use, the call tables for 78213 and 78239, the whole city's waits summed over the 12 months to October 2026, the city's offenses by type, and the city's class for each type of offense.

## How it is built

- Python 3.11 or later, with pages from Jinja2 templates. A page asks no third party for anything: fonts, styles and the one script are served from the site. GitHub Actions runs the jobs. Cloudflare hosts the site. Snapshots of the city's files go to object storage. No map library: maps are static images.
- The daily watch records and never publishes. It compares counts, because the city's last-modified stamp moves when nothing changed.
- Nothing reaches `main` or the live site except through a pull request the owner merges.
- A reviewer agent may report on a pull request. It may not change a number, a sentence or a flag, and it may not publish.
- The city's firewall refuses some query wording. `substr()` gets an HTTP 403; `LEFT()` passes.

## Rules that must hold

- **No rankings.** Never compare zips with each other, and never call a place safe or dangerous. Each zip is compared with its own past, and with the city only by how much each changed.
- **Zip level only.** No addresses, no incident maps, nothing about any person.
- **Calls are not crimes.** Say "offenses reported" for the offenses file and "calls" for the calls file, and keep them in separate sections.
- **One rule for unusual, applied to every zip and month.** Months are compared per day. The usual range is the lowest and highest of the 12 months before last month. A zip is unusually high or low only when this month and last month are both outside that range, on the same side, and each is at least two sample standard deviations from that 12-month average. One month outside is "above" or "below" its usual range and is not flagged. A measure that averages under 30 a month must also clear a chance check: a month counts as outside only if luck alone would put it that far out less than 1 time in 1,000. One that does not is "too few to judge". That holds for a zip and for each type of offense or call within it, and every type the city defines is judged: none are grouped by hand.
- **The city is said once.** The city total is judged first by the same rule. When it is outside its usual range, the front page says so once. No zip's flag changes because of it.
- **Sentences come from templates.** No model writes or rewrites a sentence when the site is built. A sentence can only say what its figures say.
- **Every claim has a receipt.** A figure on a page must be reproducible from the city's files, with the rule and the source shown.
- **Say normal when it is.** Most months are. The front page must work in a month with no flags.
- **Every limit has a reason.** If a page leaves something out, folds it away or adds it into a total, the spec must say why: too few to judge, no room on a phone, or not what the section is about. Room justifies a fold, never a cut. Before adding a cutoff, add its row to "Every limit, and its reason" in the spec.
- **Never say why.** The figures show what changed, not why. The "Look further" block on a brief or receipt points to who to ask, the city's dashboard and a copy of the page as text. It holds fixed links only: no news stories, no search queries, no suggested prompts.
- **Every page is dated.** Each page gives the last day its records cover and the day they were pulled, never the city's last-modified stamp. No month is called final or provisional, because the city can change any month at any time. A published figure that changes goes in the corrections log.

## Voice and look

- Plain words a neighbor would use: "1 in 10 waited over an hour", not "90th percentile 67:52".
- Every screen opens with a sentence, and the chart is the evidence.
- Fixed terms: usual range, unusually high, unusually low, above its usual range, below its usual range, too few to judge, offenses reported. One month outside a usual range is said as that and no more: never "stood out". In any month about one kind of call in five is outside its range, and seven in ten of those are back inside the next.
- Where a zip sits is given as its patrol area, spelled out: "Northwest patrol area", never a bare "Prue" or "North". The city's files call these service areas and call Northwest "Prue".
- Red marks unusually high and nothing else. Navy marks unusually low and nothing else. Follow the design system for everything else.
- The mark is a postmark, ink on paper. Nothing is added to it: no star, no seal, no "official". It must never suggest the city or the police. The front page's masthead carries it with the month of the edition in the middle, and every other page carries the plain cut beside the name in its top strip.

## The project

- Independent and non-commercial, by Chris Zoller. Not affiliated with the City of San Antonio or SAPD, and every page says so.
- No employer is named anywhere. Contact goes through a project address, never a personal one.
- Attribute the data to Open Data SA on every page; the license requires it.
- Spanish: every string comes from the Spanish strings file, written from a glossary of the fixed terms and checked by translating it back into English with a second system. Never translate at build time. Spanish pages are labeled as a translation.

## Before changing a rule

A rule change touches the spec, the methods page, the receipts and the corrections log. Test it over history first, the way `docs/flag-rule-test.md` does, and record the result.

`tests/test_worked_example.py` holds the spec's worked examples as tests. If one fails, either the rule changed or a figure in the spec is wrong. Say which, and change the code or the spec in the same pull request. Do not quietly edit the number.

The open questions at the end of the spec are not settled. Do not decide them in code.
