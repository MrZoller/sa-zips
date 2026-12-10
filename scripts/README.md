# Scripts

These are the exploration scripts from the design phase. They fetched the city's data, worked out every figure in the mockups, tested the flag rule and drew the maps. They are not the production pipeline: most were written for one question, and several have the month under study (October 2026) written into them. The daily watch, which does run on a schedule, is in [`watch/`](../watch/README.md). The rule that `rules2.py` and `quiet.py` worked out is now real code with tests, in [`sazips/rules.py`](../sazips/rules.py).

Run them from the repository root. Data goes in `data/` and working output in `work/`; git ignores both.

```
pip install -r requirements.txt
```

## Fetching data

All police data comes from the city's query service at `https://data.sanantonio.gov/api/3/action/`.

The monthly job does not use these. It pulls every table an edition needs in one go with `python -m sazips.pull <folder>`, or pulls and builds with `python -m sazips.job <folder>` (the spec, "The one command"). The scripts below stay for exploring one table or one zip at a time.

| Script | Usage | What it fetches |
| --- | --- | --- |
| `fields.py` | `python scripts/fields.py` | Lists the portal's police datasets and their fields |
| `fetch_cols.py` | `fetch_cols.py <out.json> <resource id> "<fields>"` | Chosen columns for every row of a file |
| `fetch_res.py` | `fetch_res.py <out.json> <resource id> <field> <value>` | Every row of a file where one field has one value |
| `fetch_off.py` | `fetch_off.py <out dir> <zip> [<zip> ...]` | All offense records for each zip, as `off_<zip>.json` |
| `fetch_zip.py` | `fetch_zip.py <out dir> <zip>` | All calls for one zip, as `cfs_<zip>.json` |
| `fetch_geo.py` | `fetch_geo.py <flags.json> <out.geojson>` | Census zip shapes for the zips in a flags file |
| `fetch_bounds.py` | `fetch_bounds.py <out dir> <flags.json>` | City limits, the other cities, and finer zip shapes |
| `fetch_small.py` | `fetch_small.py <out dir> <zip>` | Zip shapes around one zip, for a locator map |
| `fetch_roads.py` | `fetch_roads.py <zcta.geojson> <out dir> <zip>` | Census primary and secondary roads around a zip |
| `fetch_locator_shapes.py` | `fetch_locator_shapes.py <out dir>` | Everything a brief's map is drawn from, for the whole city at once: the city's limits, the other cities, every Census zip shape around the city and the Census's primary roads, with a note of the day. `make_locator.py` reads the folder. The three scripts above fetched the same things around one zip at a time, for the first two maps |
| `fetch_call_tables.py` | `fetch_call_tables.py <first month> <last month> <out dir> [--zips <zip> ...]` | The three call tables, added up by the city's service: `waits.csv` (calls by zip, month, type, hour and seconds waited), `outcomes.csv` (calls by zip, month, kind and outcome) and `starts.csv` (for the whole city, calls by month and kind, and how many an officer started). The first two hold every zip unless some are named |
| `city_waits.py` | `city_waits.py <waits.csv> <first month> <last month> <out.csv>` | The whole city's wait table summed over a run of months: one row for each number of seconds a call waited. A brief reads the city's typical wait from it. Needs the wait table for every zip |
| `fetch_offense_groups.py` | `fetch_offense_groups.py <out.csv>` | The city's class for each type of offense: against a person, against property or against society. A brief's split is read from it. It stops if any type has two classes |
| `continue_board.py` | `continue_board.py <mockup board> "<heading>"` | Cuts a mockup taller than the design canvas can show into two boards, at the section with that heading. The mockup stays whole and is the file to edit; a test checks the two boards against it |

Resource ids: SAPD Offenses is `f36bb931-8fb4-481c-83d9-a3589108bb20` and SAPD Calls for Service is `9cb17985-ac16-49a6-ad69-6fe5ad8f2bf5`.

To draw every map again:

```
python scripts/fetch_locator_shapes.py data/shapes
python scripts/make_locator.py data/shapes $(ls sazips/site/data/locators | grep json | cut -c1-5) > work/maps.txt
python scripts/preview_locators.py --notes work/maps.txt
```

The files the later scripts expect:

```
python scripts/fetch_cols.py data/off/off_all.json f36bb931-8fb4-481c-83d9-a3589108bb20 "Zip_Code,Report_Date"
python scripts/fetch_off.py data/off 78213 78216 78240 78235
python scripts/fetch_zip.py data/sapd 78213
python scripts/fetch_zip.py data/small 78239
```

## Rules and figures

| Script | What it does |
| --- | --- |
| `rules2.py` | Applies the adopted rule to October 2026: the city, every zip, and calls for 78213 and 78239. Writes `work/flagtest/rules2.json` and the flag list for the map |
| `receipt2.py` | Works out the receipt for 78216: month by month, by offense type, reports counted |
| `quiet.py [YYYY-MM]` | Counts flags month by month under the adopted rule. Given a month, it also lists that month's zips outside their range and any that are no longer flagged |
| `coverage.py <bounds dir> <out.json>` | Measures how much of each zip lies inside San Antonio, in other cities, or outside any city |

## Testing the flag rule

`flag_test.py`, `flag_null.py` and `flag_fixes.py` are the test written up in [`docs/flag-rule-test.md`](../docs/flag-rule-test.md). Run them in that order; the second reads what the first writes. `flag_chance.py` draws how often luck alone flags a zip under the adopted rule, the figure behind the methods page's "about one zip every three months". It needs numpy and no data.

## Testing the type minimum and the citywide check

These are the tests written up in [`docs/type-and-city-tests.md`](../docs/type-and-city-tests.md).

| Script | Usage | What it does |
| --- | --- | --- |
| `fetch_type_counts.py` | `fetch_type_counts.py <offenses or calls> <out.csv>` | Fetches counts by zip, month and type, one query a month |
| `category_minimum_test.py` | `category_minimum_test.py <types.csv>` | Runs the rule on every zip-and-type series with no minimum, by size, against chance. Also counts the types a brief has left at each minimum |
| `citywide_check_test.py` | `citywide_check_test.py <counts.csv>` | Month by month: the city's verdict, the zip flags on each side, and what judging a zip by its share of the city would change |
| `beyond_chance_test.py` | `beyond_chance_test.py <types.csv>` | Tests a chance check in place of the flat minimum of 30: what it calls out by size, against chance and shuffled series, whether it lasts, and what it would take away at 30 or more. Needs numpy and scipy. Written up in `docs/small-numbers-test.md` |
| `hour_minimum_test.py` | `hour_minimum_test.py <waits.csv> <first month> <last month>` | For each line tried, how many hours of the day would be left blank, and how far a typical wait from that many calls lands from the truth. Needs the whole city's wait table from `fetch_call_tables.py`. Written up in `docs/hour-minimum-test.md` |

```
python scripts/fetch_type_counts.py offenses data/types/offenses.csv
python scripts/category_minimum_test.py data/types/offenses.csv
python scripts/citywide_check_test.py tests/fixtures/counts-2026-11-25/offenses.csv
```

## Patrol areas

`patrol_areas.py <last month, YYYY-MM> [zip ...]` prints the patrol area each zip's row names: the SAPD service area on most of its records in the 12 months ending that month, and a second when it is on at least a fifth of them. `python scripts/patrol_areas.py 2026-10` lists every zip, the split ones first.

## What the jobs call

Three shell scripts that GitHub's jobs run. Their tests run them against stand-ins (`tests/test_workflows.py`).

| Script | Usage | What it does |
| --- | --- | --- |
| `upload_site.sh` | `upload_site.sh <built site> <name>` | Uploads a built site to the project's Cloudflare Pages as a preview, under a name: `preview` or `edition-` and a month. A preview cannot take the name of the branch the project's own address serves. `--publish <built site>` uploads to that branch, which is what the site's domain shows: the script takes that step only from GitHub's run on `main`, and only the rebuild that follows a merge calls it. Either way it refuses a site with no not-found page, since Cloudflare answers every wrong address of such a site with its first page. `--check` only asks Cloudflare whether the upload token is accepted. The three jobs that build the site call it. Needs `npx` and the two Cloudflare values in the environment. |
| `serve_site.py` | `serve_site.py <built site> [port]` | Serves a built site on this machine the way Cloudflare Pages serves it: `/name` for `name.html`, a folder at its address with a slash, and the nearest `404.html`, with "not found", for an address the site has no page for. For looking at a page, the not-found page above all, before it is uploaded. Standard library only |
| `is_a_month_due.sh` | `is_a_month_due.sh <the watch's checks.csv>` | Decides whether the evening run of the month's edition goes on: a month is due by the watch's record, no pull request for it is open, and no issue says an earlier run failed. A run started by hand always goes on. Needs python3 and the GitHub CLI with `GH_TOKEN`. |
| `open_proposal.sh` | `open_proposal.sh <notes>` | Commits what `python -m sazips.monthly` changed under `published/` on the proposal's own branch, pushes it and opens the pull request, or brings the open one's words up to date. The month's edition calls it. Needs git, the GitHub CLI with `GH_TOKEN`, and python3. |

## Checking a built page

| Script | Usage | What it does |
| --- | --- | --- |
| `compare_page.py` | `compare_page.py <built.html> <mockup board> [--without <selector> ...]` | Draws a built page and its mockup 390px wide, compares the words line by line, and writes the two side by side with every differing pixel marked, in `work/compare/`. `--without` takes a part of the mockup that is not built yet off it first |
| `check_widths.py` | `check_widths.py <built site> [--widths 320,360,390] [--only <pattern>] [--folded]` | Opens every page of a built site at a phone's widths, with its long lists opened, and lists each run of words that is past the box it sits in or past the page's column. A page can be no wider than the screen and still have one: its margin hides 20 px. Run it on a whole edition, in each language, after changing a template, a style or a word a page shows. Needs playwright; `CHROME` names the browser. Status 1 when it finds anything. |
| `check_examples.py` | `check_examples.py <built site> <folder>` | Draws the methods page's worked examples for every month the rule can judge, at 320, 360 and 390 px, and reports a label that hangs off its bar or touches the one beside it. The mockup shows one month; the examples move every month. Run it after changing `build.example_bar`, the example's template or its styles. Needs playwright and Chrome via `CHROME=/path`. |
| `make_zip_shapes.py` | `make_zip_shapes.py <zips.geojson> sazips/site/data/zip_shapes.json [more.geojson]` | Turns Census zip shapes, fetched by `fetch_geo.py`, into the small file the front page's map is drawn from. The map is framed by the zips in the first file, the 51 judged on reported crime. The zips in a second file are drawn on the same map and may run past its edge: the ten others with a brief |

## Maps

| Script | Usage | What it draws |
| --- | --- | --- |
| `mkmap_styles.py` | `mkmap_styles.py <zips.geojson> <flags.json> <out dir>` | The front-page map in three styles; `map-almanac.svg` is the one in use |
| `mkmap_quiet.py` | `mkmap_quiet.py <zips.geojson> <flags.json> <out dir> <quiet.json>` | The same map with a dot on each zip listed under `dots` |
| `make_locator.py` | `make_locator.py <shapes dir> <zip> [<zip> ...]` | The map on a zip's brief, and how much of the zip lies inside San Antonio. Writes the picture and a record of the shares and of where each name sits to `sazips/site/data/locators/`, which is all the page builder reads. It places every name by rule, stops if a zip that borders this one has no place for its name, and lists what to look at: names on top of each other, off the picture, over the inset or across a road. A name's room is measured from the faces the site serves, in the folder `--fonts` names (default `scripts/render/node_modules/@fontsource-variable`), and written to the record, where the page builder reads it to keep one name's tap area off the next. `locators.toml` holds what is set by hand. Needs shapely and numpy, and fonttools, brotli and uharfbuzz. This one is not an exploration script: the site's maps come from it |
| `preview_locators.py` | `preview_locators.py [zip ...] [--from <dir>] [--notes <saved output>] [--grid]` | One page with every map on it, each drawn by the brief's own template at a phone's width, for looking them over. `--notes` puts what `make_locator.py` listed under each map, and `--grid` rules each map every tenth, for reading off a place to set by hand. Build the site first: the sheet uses its stylesheet and faces |
| `mkmap.py` | `mkmap.py <zips.geojson> <flags.json> <out.svg>` | The first front-page map, since replaced |

## Other

| Script | What it does |
| --- | --- |
| `render_boards.py` | Renders mockup screens at phone width with the real fonts. See [`design/README.md`](../design/README.md) |
| `mkmark.py <fonts dir> <out dir> [YYYY-MM ...]` | Draws the mark, a postmark, as SVG files with every letter turned into an outline. Each month given gets a dated cut in each language the site is written in, with the month's short name from that language's strings: English in the folder, Spanish in `es` under it |
| `mkshare.py <fonts dir> <out dir> [language ...]` | Draws the one picture every shared link's card shows, `share.png`: the front page's masthead on paper, 1200 by 630, with its words from the strings file. One for each language, or for each one named: English in the folder, Spanish in `es` under it |
| `export_mark.py <dir>` | Turns those SVG files into the PNG and ICO files a site needs |
| `spec_pdf_to_md.py <spec.pdf> <out.md>` | Turns a PDF export of the planning doc into Markdown. It produced `docs/spec.md` |
| `explore.py`, `analyze.py`, `extra.py` | First looks at one zip's calls file: volumes, waits, call types and outcomes |
| `off.py` | A first look at one zip's offenses file |
| `glance.py`, `flags_out.py` | The first citywide pass over offenses, under the one-month rule that has since been replaced |

## `one-off/`

These ran once and will not run again as they stand.

- `brief_rules.py` worked out the 78213 brief under the first rule.
- `dates_line.py` added the dates line to the mockups and took out the word "provisional".
- `nor_definition.py` replaced the mockups' note that "NOR" was an assumption with what it means.
- `look_further.py` added the "Look further" block to the receipt and both briefs.
- `receipt_types.py` brought the receipt mockup's "What drove it" in line with the built page: every type that averages 30 a month, and a sentence from the templates.
- `mock_small_numbers.py` reworded the mockups that said a measure under 30 a month is never called out, brought three lines of the methods mockup up to date, and took three sample rows of plain names off it to stay inside the canvas.
- `mock_list_and_hours.py` rewrote two sections of both brief mockups from the pinned call tables: the list of kinds of call, folded after eight rows, and the chart of waits by hour, with the slowest hour in ink.
- `mock_names.py` rewrote the "Plain names" section of the methods mockup from the names the site holds: the first eight of each kind, and the button that opens the rest. It can be run again.
- `mock_example.py` redrew the second worked example on the methods mockup from the tables, when the owner chose a rule for it: 78227 for October 2026, in place of 78213. It can be run again.
- `mock_locator.py` wrote the map and the line on police coverage on both brief mockups from the page builder: every bordering zip named, every other city named in words, and one wording for both. It can be run again, and was on November 27, 2026, when a link's tap area stopped being 44px square.
- `mock_reported_crime.py` wrote the section on reported crime on both brief mockups from the page builder's figures: every type of offense behind the fold, the lists on 78239, and the button to the month's records. It can be run again.
- `mock_police_calls.py` gave the 78213 brief mockup's section on calls the layout of 78239's: headed "Police calls", with the month's totals over the chart. It can be run again.
- `mock_brief_page.py` brought the two brief mockups in line with each other where building one page for both showed they differed: the order of "How to read this", one line of it on 78239, and the height of 78239's charts of months. It can be run again.
- `mock_kinds.py` wrote the list of every kind of call under "Is this month unusual?" on both brief mockups, from the engine and the pinned counts by kind, in place of the seven groups put together by hand. It can be run again.
- `mock_follow_ups.py` added the "No longer unusual" row to the October front page, the request for ideas to the About and FAQ pages, and the print link beside Share.
- `masthead_mark.py` put the postmark into the mockups: dated in the front page's masthead, plain in every other top strip.
- `favicon_options.py`, `logo_directions.py` and `mark_board.py` wrote the three boards about the mark. The first two take the file to write. The third takes the folder of the mark's SVG files, then the file to write.
- `rework_a.py`, `rework_b.py`, `rework_c.py` and `mk_quiet.py` rewrote the mockup files in place when the rule changed. They look for text that the rewrite itself replaced. They are kept because they show how each figure on the screens was produced from the rule output.

## Known gaps

- The month under study is written into `rules2.py` and `receipt2.py`.
- Calls for 78213 and 78239 sit in two different folders, `data/sapd` and `data/small`, for no good reason.
- There is no script yet that saves a dated snapshot of the city's files, which the monthly job will need in order to see revisions.
