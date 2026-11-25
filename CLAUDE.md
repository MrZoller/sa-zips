# SA Zips: working notes

SA Zips will be a mobile-first static website that turns San Antonio's public police data into a plain-language monthly brief for every zip code. This repository is in the design phase: a spec, mockups and exploration scripts. No site code exists yet.

## Where things are

- `docs/spec.md` is the product spec and the source of truth. If code and the spec disagree, say so; do not pick one quietly.
- `docs/flag-rule-test.md` explains why "unusual" takes two months running.
- `design/screens/` has an image of every screen. `design/mockups/` has their source. `design/design-system/README.md` is the brand book.
- `scripts/` holds exploration scripts, described in `scripts/README.md`. Run them from the repository root.
- `data/`, `work/` and `render/` are local only. The city's data is fetched, never committed.

## Rules that must hold

- **No rankings.** Never compare zips with each other, and never call a place safe or dangerous. Each zip is compared with its own past, and with the city only by how much each changed.
- **Zip level only.** No addresses, no incident maps, nothing about any person.
- **Calls are not crimes.** Say "offenses reported" for the offenses file and "calls" for the calls file, and keep them in separate sections.
- **One rule for unusual, applied to every zip and month.** Months are compared per day. The usual range is the lowest and highest of the 12 months before last month. A zip is unusually high or low only when this month and last month are both outside that range, on the same side, and each is at least two sample standard deviations from that 12-month average. One month outside is "above" or "below" its usual range and is not flagged. Under 30 a month is "too few to judge".
- **Every claim has a receipt.** A figure on a page must be reproducible from the city's files, with the rule and the source shown.
- **Say normal when it is.** Most months are. The front page must work in a month with no flags.
- **The latest month is provisional.** The city revises its files, so published figures that change go in the corrections log.

## Voice and look

- Plain words a neighbor would use: "1 in 10 waited over an hour", not "90th percentile 67:52".
- Every screen opens with a sentence, and the chart is the evidence.
- Fixed terms: usual range, unusually high, unusually low, above its usual range, below its usual range, too few to judge, offenses reported.
- Red marks unusually high and nothing else. Navy marks unusually low and nothing else. Follow the design system for everything else.

## The project

- Independent and non-commercial, by Chris Zoller. Not affiliated with the City of San Antonio or SAPD, and every page says so.
- No employer is named anywhere. Contact goes through a project address, never a personal one.
- Attribute the data to Open Data SA on every page; the license requires it.

## Before changing a rule

A rule change touches the spec, the methods page, the receipts and the corrections log. Test it over history first, the way `docs/flag-rule-test.md` does, and record the result.

The open questions at the end of the spec are not settled. Do not decide them in code.
