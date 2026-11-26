# The site's sentences

A first draft of every sentence SA Zips fills in from its figures, taken from the mockups. The wording is the owner's to change.

- The words are in `sazips/strings/en.toml`. `sazips/sentences.py` picks which sentence fits and fills in the figures.
- No model writes a sentence when the site is built, so the same counts always give the same words.
- Each example is real: the code was run over every month on record, from the counts pinned under `tests/fixtures`. The example shown is the most recent.
- 66 of the 95 sentences have been needed so far. The rest are marked "not needed yet".
- Counts of zips, kinds and months up to ten are written as words. Counts of records are digits.
- This file is written by `python -m sazips.catalogue`. Change the strings file, not this.

## Front page: the headline

**No zip is flagged.** `front.headline.all`

> All {judged} zip codes had a normal {month}.

August 2026: All 51 zip codes had a normal August.

**One zip is flagged.** `front.headline.one`

> {normal} of {judged} zip codes had a normal {month}. One didn't.

June 2026: 50 of 51 zip codes had a normal June. One didn't.

**Two or more zips are flagged.** `front.headline.some`

> {normal} of {judged} zip codes had a normal {month}. {Flagged} didn't.

October 2026: 48 of 51 zip codes had a normal October. Three didn't.

## Front page: the line on the city

**The city is inside its usual range.** `front.city.inside`

> Citywide there were {count} offenses reported, inside the usual range and {change}.

October 2026: Citywide there were 10,593 offenses reported, inside the usual range and down 9% from last October.

**The city is above its usual range this month, and not flagged.** `front.city.above`

> Citywide there were {count} offenses reported, above the usual range of {low} to {high} and {change}.

Not needed yet.

**The city is below its usual range this month, and not flagged.** `front.city.below`

> Citywide there were {count} offenses reported, below the usual range of {low} to {high} and {change}.

November 2025: Citywide there were 10,666 offenses reported, below the usual range of 10,798 to 11,968 and down 5% from last November.

**The city is unusually high.** `front.city.high`

> Citywide there were {count} offenses reported, unusually high against a usual {low} to {high}.

Not needed yet.

**The city is unusually low.** `front.city.low`

> Citywide there were {count} offenses reported, unusually low against a usual {low} to {high}.

January 2026: Citywide there were 10,409 offenses reported, unusually low against a usual 11,022 to 12,093.

## Front page: when the city itself is outside its range

**The city is on the low side of its range, and the one flagged zip is unusually low too.** `front.with_city.low.one`

> The one flagged zip was low along with the city.

January 2025: The one flagged zip was low along with the city.

**The city is on the low side of its range, and both flagged zips are unusually low too.** `front.with_city.low.both`

> Both flagged zips were low along with the city.

November 2025: Both flagged zips were low along with the city.

**The city is on the low side of its range, and all three or more flagged zips are unusually low too.** `front.with_city.low.all`

> All {flagged} flagged zips were low along with the city.

January 2026: All five flagged zips were low along with the city.

**The city is on the low side of its range, and some of the flagged zips are unusually low, not all.** `front.with_city.low.some`

> {With} of the {flagged} flagged zips were low along with the city.

Not needed yet.

**The city is on the low side of its range, and no flagged zip is unusually low.** `front.with_city.low.none`

> None of the flagged zips was low along with the city.

Not needed yet.

**The city is on the high side of its range, and the one flagged zip is unusually high too.** `front.with_city.high.one`

> The one flagged zip was high along with the city.

Not needed yet.

**The city is on the high side of its range, and both flagged zips are unusually high too.** `front.with_city.high.both`

> Both flagged zips were high along with the city.

Not needed yet.

**The city is on the high side of its range, and all three or more flagged zips are unusually high too.** `front.with_city.high.all`

> All {flagged} flagged zips were high along with the city.

Not needed yet.

**The city is on the high side of its range, and some of the flagged zips are unusually high, not all.** `front.with_city.high.some`

> {With} of the {flagged} flagged zips were high along with the city.

Not needed yet.

**The city is on the high side of its range, and no flagged zip is unusually high.** `front.with_city.high.none`

> None of the flagged zips was high along with the city.

Not needed yet.

## Front page: a flagged zip

**A zip flagged unusually high.** `front.row.flagged.high`

> Usual range {low} to {high}. {last_month} was above its range too.

78235, October 2026: Usual range 22 to 62. September was above its range too.

**A zip flagged unusually low.** `front.row.flagged.low`

> Usual range {low} to {high}. {last_month} was below its range too.

78240, October 2026: Usual range 269 to 334. September was below its range too.

## Front page: the line that leads into a receipt

**Under a zip flagged unusually low.** `front.teaser.low`

> {last_month} and {month} were each lower than any of the twelve months before them, and well below their average.

78240, October 2026: September and October were each lower than any of the twelve months before them, and well below their average.

**Under a zip flagged unusually high.** `front.teaser.high`

> {last_month} and {month} were each higher than any of the twelve months before them, and well above their average.

78235, October 2026: September and October were each higher than any of the twelve months before them, and well above their average.

## Front page: a zip that is no longer unusual

**Flagged unusually high last month, and inside its range now.** `front.row.no_longer.high.inside`

> Usual range {low} to {high}. Unusually high in {last_month}, back inside in {month}.

78225, July 2026: Usual range 61 to 108. Unusually high in June, back inside in July.

**Flagged unusually high last month, and still above its range, but not flagged.** `front.row.no_longer.high.above`

> Usual range {low} to {high}. Unusually high in {last_month}. Above its range in {month}, but no longer flagged.

78221, August 2025: Usual range 275 to 320. Unusually high in July. Above its range in August, but no longer flagged.

**Flagged unusually high last month, and below its range now.** `front.row.no_longer.high.below`

> Usual range {low} to {high}. Unusually high in {last_month}, below its range in {month}.

Not needed yet.

**Flagged unusually high last month, and its yearly average has since fallen under 30 a month.** `front.row.no_longer.high.few`

> Unusually high in {last_month}. Its counts are now too few to judge.

Not needed yet.

**Flagged unusually low last month, and inside its range now.** `front.row.no_longer.low.inside`

> Usual range {low} to {high}. Unusually low in {last_month}, back inside in {month}.

78217, October 2026: Usual range 233 to 303. Unusually low in September, back inside in October.

**Flagged unusually low last month, and still below its range, but not flagged.** `front.row.no_longer.low.below`

> Usual range {low} to {high}. Unusually low in {last_month}. Below its range in {month}, but no longer flagged.

78204, August 2025: Usual range 135 to 176. Unusually low in July. Below its range in August, but no longer flagged.

**Flagged unusually low last month, and above its range now.** `front.row.no_longer.low.above`

> Usual range {low} to {high}. Unusually low in {last_month}, above its range in {month}.

78253, November 2024: Usual range 32 to 60. Unusually low in October, above its range in November.

**Flagged unusually low last month, and its yearly average has since fallen under 30 a month.** `front.row.no_longer.low.few`

> Unusually low in {last_month}. Its counts are now too few to judge.

Not needed yet.

## Front page: a zip outside its range, not flagged

**Above its range this month, and inside it last month.** `front.row.outside.above`

> Above its usual range of {low} to {high}.

78242, August 2026: Above its usual range of 160 to 216.

**Below its range this month, and inside it last month.** `front.row.outside.below`

> Below its usual range of {low} to {high}.

78253, August 2026: Below its usual range of 38 to 61.

**Above its range this month and last, without the margin a flag needs.** `front.row.outside.above_again`

> Above its usual range of {low} to {high}. Above it in {last_month} too.

78249, July 2026: Above its usual range of 303 to 366. Above it in June too.

**Below its range this month and last, without the margin a flag needs.** `front.row.outside.below_again`

> Below its usual range of {low} to {high}. Below it in {last_month} too.

78259, August 2026: Below its usual range of 85 to 122. Below it in July too.

## Front page: the note over those zips

**A month with no flags, over the list of zips outside their range.** `front.outside.note`

> None of these is flagged. About eight zips land outside their usual range in any month by chance. A zip is flagged only when it is well outside two months running.

August 2026: None of these is flagged. About eight zips land outside their usual range in any month by chance. A zip is flagged only when it is well outside two months running.

## Front page: everything else

**A month with flags, and no other zip outside its range.** `front.rest.flags.none`

> The other {normal} zip codes were inside their usual range.

Not needed yet.

**A month with flags, and one other zip outside its range.** `front.rest.flags.one`

> The other {normal} zip codes were not unusual. One of them was outside its usual range in {month} without being flagged. About eight are in any month, by chance.

Not needed yet.

**A month with flags, and two or more other zips outside their range. They are counted here, not listed.** `front.rest.flags.some`

> The other {normal} zip codes were not unusual. {Outside} of them were outside their usual range in {month} without being flagged. About eight are in any month, by chance.

October 2026: The other 48 zip codes were not unusual. Nine of them were outside their usual range in October without being flagged. About eight are in any month, by chance.

**A month with no flags and no zip outside its range.** `front.rest.quiet.all`

> All {judged} zip codes were inside their usual range.

Not needed yet.

**A month with no flags. The zips outside their range are listed above this line.** `front.rest.quiet.other`

> The other {inside} zip codes were inside their usual range.

August 2026: The other 45 zip codes were inside their usual range.

## Front page: the map, in words

**A month with flags. Read aloud in place of the map.** `front.map.alt_flags`

> Map of San Antonio zip codes. {flags} The other {normal} are normal.

October 2026: Map of San Antonio zip codes. Unusually high: 78235. Unusually low: 78216 and 78240. The other 48 are normal.

**A month with no flags and two or more zips outside their range.** `front.map.alt_quiet`

> Map of San Antonio zip codes. None is unusual this month. {Outside} were outside their usual range in {month}: {zips}.

August 2026: Map of San Antonio zip codes. None is unusual this month. Six were outside their usual range in August: 78217, 78219, 78240, 78242, 78253 and 78259.

**A month with no flags and one zip outside its range.** `front.map.alt_quiet_one`

> Map of San Antonio zip codes. None is unusual this month. One was outside its usual range in {month}: {zips}.

Not needed yet.

**A month with no flags and no zip outside its range.** `front.map.alt_quiet_none`

> Map of San Antonio zip codes. None is unusual this month, and all {judged} are inside their usual range.

Not needed yet.

## Front page: the small chart, in words

**Read aloud in place of the small chart for a zip flagged unusually low.** `front.bars.low`

> Offenses a day in {zip} over fourteen months. The last two, {last_month} and {month}, are the lowest.

78240, October 2026: Offenses a day in 78240 over fourteen months. The last two, September and October, are the lowest.

**Read aloud in place of the small chart for a zip flagged unusually high.** `front.bars.high`

> Offenses a day in {zip} over fourteen months. The last two, {last_month} and {month}, are the highest.

78235, October 2026: Offenses a day in 78235 over fourteen months. The last two, September and October, are the highest.

## Brief, sentence 1: reported crime

**Reported crime inside its usual range.** `brief.crime.inside`

> Reported crime was normal: {count} offenses, inside the usual range of {low} to {high} and {change}{city}.

78259, October 2026: Reported crime was normal: 84 offenses, inside the usual range of 80 to 122 and down 9% from last October, against 9% citywide.

**The same, when the same month a year earlier has nothing to compare with.** `brief.crime.inside_plain`

> Reported crime was normal: {count} offenses, inside the usual range of {low} to {high}.

Not needed yet.

**Reported crime below its range this month, and inside it last month.** `brief.crime.below`

> Reported crime was low: {count} offenses, below the usual range of {low} to {high}. One low month does not count as unusual.

78249, October 2026: Reported crime was low: 298 offenses, below the usual range of 303 to 383. One low month does not count as unusual.

**Reported crime above its range this month, and inside it last month.** `brief.crime.above`

> Reported crime was high: {count} offenses, above the usual range of {low} to {high}. One high month does not count as unusual.

78235, September 2026: Reported crime was high: 62 offenses, above the usual range of 15 to 60. One high month does not count as unusual.

**Reported crime below its range this month and last, without the margin a flag needs.** `brief.crime.below_again`

> Reported crime was low: {count} offenses, below the usual range of {low} to {high}. {last_month} was below it too. To count as unusual, both months must be well outside the range.

78223, October 2026: Reported crime was low: 430 offenses, below the usual range of 438 to 530. September was below it too. To count as unusual, both months must be well outside the range.

**Reported crime above its range this month and last, without the margin a flag needs.** `brief.crime.above_again`

> Reported crime was high: {count} offenses, above the usual range of {low} to {high}. {last_month} was above it too. To count as unusual, both months must be well outside the range.

78205, October 2026: Reported crime was high: 354 offenses, above the usual range of 214 to 311. September was above it too. To count as unusual, both months must be well outside the range.

**Reported crime unusually low.** `brief.crime.low`

> Reported crime was unusually low: {count} offenses, below the usual range of {low} to {high} for a second month.

78240, October 2026: Reported crime was unusually low: 247 offenses, below the usual range of 269 to 334 for a second month.

**Reported crime unusually high.** `brief.crime.high`

> Reported crime was unusually high: {count} offenses, above the usual range of {low} to {high} for a second month.

78235, October 2026: Reported crime was unusually high: 82 offenses, above the usual range of 22 to 62 for a second month.

## Brief, sentence 2: police calls

**Police calls inside its usual range.** `brief.calls.inside`

> Police calls were normal: {count}, inside the usual range of {low} to {high} and {change}{city}.

78288, October 2026: Police calls were normal: 96, inside the usual range of 80 to 238 and down 15% from last October, against 5% citywide.

**The same, when the same month a year earlier has nothing to compare with.** `brief.calls.inside_plain`

> Police calls were normal: {count}, inside the usual range of {low} to {high}.

Not needed yet.

**Police calls below its range this month, and inside it last month.** `brief.calls.below`

> Police calls were low: {count}, below the usual range of {low} to {high}. One low month does not count as unusual.

78264, October 2026: Police calls were low: 137, below the usual range of 156 to 220. One low month does not count as unusual.

**Police calls above its range this month, and inside it last month.** `brief.calls.above`

> Police calls were high: {count}, above the usual range of {low} to {high}. One high month does not count as unusual.

78237, October 2026: Police calls were high: 4,311, above the usual range of 3,714 to 4,268. One high month does not count as unusual.

**Police calls below its range this month and last, without the margin a flag needs.** `brief.calls.below_again`

> Police calls were low: {count}, below the usual range of {low} to {high}. {last_month} was below it too. To count as unusual, both months must be well outside the range.

78229, October 2026: Police calls were low: 3,987, below the usual range of 4,040 to 4,665. September was below it too. To count as unusual, both months must be well outside the range.

**Police calls above its range this month and last, without the margin a flag needs.** `brief.calls.above_again`

> Police calls were high: {count}, above the usual range of {low} to {high}. {last_month} was above it too. To count as unusual, both months must be well outside the range.

78232, August 2026: Police calls were high: 2,334, above the usual range of 1,932 to 2,326. July was above it too. To count as unusual, both months must be well outside the range.

**Police calls unusually low.** `brief.calls.low`

> Police calls were unusually low: {count}, below the usual range of {low} to {high} for a second month.

78240, October 2026: Police calls were unusually low: 3,028, below the usual range of 3,199 to 3,806 for a second month.

**Police calls unusually high.** `brief.calls.high`

> Police calls were unusually high: {count}, above the usual range of {low} to {high} for a second month.

78154, October 2026: Police calls were unusually high: 129, above the usual range of 64 to 125 for a second month.

**Calls average under 30 a month.** `brief.calls.few`

> Police calls here are too few to judge: {count} in {month}.

78758, October 2026: Police calls here are too few to judge: 1 in October.

## Brief, sentence 3: kinds of call

**No kind of call averages 30 a month in this zip.** `brief.kinds.none`

> No kind of call has enough calls here to judge.

Not needed yet.

**One kind can be judged, and it is inside its range.** `brief.kinds.inside_one`

> No kind of call stood out. The one kind with enough calls to judge was inside its usual range.

Not needed yet.

**Two kinds can be judged, and both are inside their range.** `brief.kinds.inside_both`

> No kind of call stood out. Both kinds with enough calls to judge were inside their usual range.

Not needed yet.

**Three or more kinds can be judged, and all are inside their range.** `brief.kinds.inside_all`

> No kind of call stood out. All {judged} kinds with enough calls to judge were inside their usual range.

78213, October 2026: No kind of call stood out. All five kinds with enough calls to judge were inside their usual range.

**One kind is outside its range.** `brief.kinds.out_one`

> One kind of call stood out: {items}.

Not needed yet.

**Two or three kinds are outside their range.** `brief.kinds.out_some`

> {Outside} kinds of call stood out: {items}.

Not needed yet.

**More than three kinds are outside their range. The three furthest from average are named.** `brief.kinds.out_many`

> {Outside} kinds of call stood out. The three furthest out: {items}.

Not needed yet.

## Brief, sentence 4: the wait

**The zip has enough timed calls to give a typical wait.** `brief.wait.typical`

> A typical non-emergency call waited {median} minutes. One in ten waited more than {slowest} minutes.

78213, October 2026: A typical non-emergency call waited 17 minutes. One in ten waited more than 68 minutes.

**The zip has too few timed calls.** `brief.wait.few`

> Too few calls here have a recorded wait to give a typical one.

Not needed yet.

## Brief, sentence 5: how calls end

**Most calls ended with no report.** `brief.outcome.no_report`

> {Fraction} ended with no report written.

78213, October 2026: Two of every three calls ended with no report written.

**Most calls ended with a written report.** `brief.outcome.report`

> {Fraction} ended with a report written.

Not needed yet.

**Most calls were cancelled.** `brief.outcome.cancelled`

> {Fraction} were cancelled.

Not needed yet.

## Brief for a zip whose crime is too few to judge

**No offenses this month.** `small.count.none`

> San Antonio police recorded no offenses here in {month}.

78284, October 2026: San Antonio police recorded no offenses here in October.

**One offense this month.** `small.count.one`

> San Antonio police recorded one offense here in {month}.

78263, October 2026: San Antonio police recorded one offense here in October.

**Two or more offenses this month.** `small.count.other`

> San Antonio police recorded {count} offenses here in {month}.

78288, October 2026: San Antonio police recorded 3 offenses here in October.

**The count is inside the zip's usual range.** `small.range.inside`

> That is inside this zip's usual range of {low} to {high}, but counts this small swing too much to judge.

78288, October 2026: That is inside this zip's usual range of 1 to 9, but counts this small swing too much to judge.

**The count is above the zip's usual range.** `small.range.above`

> That is above this zip's usual range of {low} to {high}, but counts this small swing too much to judge.

78241, October 2026: That is above this zip's usual range of 0 to 3, but counts this small swing too much to judge.

**The count is below the zip's usual range.** `small.range.below`

> That is below this zip's usual range of {low} to {high}, but counts this small swing too much to judge.

78288, July 2026: That is below this zip's usual range of 2 to 9, but counts this small swing too much to judge.

**One more offense than the same month last year.** `small.swing.more_one`

> Last {month} had {year_ago}, and one more report would read as a {percent}% jump.

78264, September 2026: Last September had 8, and one more report would read as a 13% jump.

**More offenses than the same month last year.** `small.swing.more`

> Last {month} had {year_ago}, and {difference} more reports would read as a {percent}% jump.

78266, October 2026: Last October had 6, and three more reports would read as a 50% jump.

**One fewer offense than the same month last year.** `small.swing.fewer_one`

> Last {month} had {year_ago}, and one fewer report would read as a {percent}% drop.

78288, October 2026: Last October had 4, and one fewer report would read as a 25% drop.

**Fewer offenses than the same month last year.** `small.swing.fewer`

> Last {month} had {year_ago}, and {difference} fewer reports would read as a {percent}% drop.

78264, October 2026: Last October had 11, and six fewer reports would read as a 55% drop.

**The same count as the same month last year.** `small.swing.same`

> Last {month} had the same number.

78264, August 2026: Last August had the same number.

**Always, after the lines above.** `small.calls.never`

> So crime here is never flagged.

78288, October 2026: So crime here is never flagged.

**Calls can be judged, and are inside their usual range.** `small.calls.inside`

> Police calls are frequent enough to judge, and {month}'s {count} were inside their usual range.

78288, October 2026: Police calls are frequent enough to judge, and October's 96 were inside their usual range.

**Calls can be judged, and are above their usual range.** `small.calls.above`

> Police calls are frequent enough to judge, and {month}'s {count} were above their usual range of {low} to {high}.

78234, October 2026: Police calls are frequent enough to judge, and October's 62 were above their usual range of 25 to 55.

**Calls can be judged, and are below their usual range.** `small.calls.below`

> Police calls are frequent enough to judge, and {month}'s {count} were below their usual range of {low} to {high}.

78264, October 2026: Police calls are frequent enough to judge, and October's 137 were below their usual range of 156 to 220.

**Calls can be judged, and are unusually high.** `small.calls.high`

> Police calls are frequent enough to judge, and {month}'s {count} were unusually high, above their usual range of {low} to {high} for a second month.

78266, May 2026: Police calls are frequent enough to judge, and May's 203 were unusually high, above their usual range of 99 to 157 for a second month.

**Calls can be judged, and are unusually low.** `small.calls.low`

> Police calls are frequent enough to judge, and {month}'s {count} were unusually low, below their usual range of {low} to {high} for a second month.

Not needed yet.

**Calls average under 30 a month too.** `small.calls.few`

> Police calls here are too few to judge as well.

78284, October 2026: Police calls here are too few to judge as well.

## Every page: the dates line

**On every page.** `dates.records`

> Records through {last_day}, as pulled from the city's files on {pulled}.

October 2026: Records through October 31, 2026, as pulled from the city's files on November 25, 2026.

**On every page, after the line above.** `dates.changes`

> If the city later changes a number shown here, the corrections log says so.

October 2026: If the city later changes a number shown here, the corrections log says so.

## Building blocks

Parts that the sentences above are filled with.

- `dates.day`: {month} {day}, {year}
- `change.down`: down {percent}% from last {month}
- `change.up`: up {percent}% from last {month}
- `change.level`: level with last {month}
- `city_change.same`: , against {percent}% citywide
- `city_change.up`: , while the city was up {percent}%
- `city_change.down`: , while the city was down {percent}%
- `city_change.level`: , while the city was level
- `fractions.1/10`: one in ten {things}
- `fractions.1/8`: one in eight {things}
- `fractions.1/6`: one in six {things}
- `fractions.1/5`: one in five {things}
- `fractions.1/4`: one in four {things}
- `fractions.1/3`: one in three {things}
- `fractions.2/5`: two in five {things}
- `fractions.1/2`: half of all {things}
- `fractions.3/5`: three in five {things}
- `fractions.2/3`: two of every three {things}
- `fractions.3/4`: three in four {things}
- `fractions.4/5`: four in five {things}
- `fractions.9/10`: nine in ten {things}
- `fractions.about`: about {fraction}
- `things.calls`: calls
- `lists.two`: {a}, and {b}
- `lists.three`: {a}; {b}; and {c}
- `lists.comma`: , 
- `lists.last`:  and 
- `front.map.alt_high`: Unusually high: {zips}.
- `front.map.alt_low`: Unusually low: {zips}.
- `brief.kinds.item.above`: {count} {name}, above the usual {low} to {high}
- `brief.kinds.item.below`: {count} {name}, below the usual {low} to {high}
- `brief.kinds.item.high`: {count} {name}, unusually high against a usual {low} to {high}
- `brief.kinds.item.low`: {count} {name}, unusually low against a usual {low} to {high}
- `areas.one`: {a} patrol area
- `areas.two`: {a} and {b} patrol areas
- `areas.names.CENTRAL`: Central
- `areas.names.DOWNTOWN`: Downtown
- `areas.names.EAST`: East
- `areas.names.NORTH`: North
- `areas.names.PRUE`: Northwest
- `areas.names.SOUTH`: South
- `areas.names.WEST`: West

- Fixed text: 38 labels, headings and footer lines that do not change with the figures. They are under `ui` in the strings file.
- Numbers as words: zero, one, two, three, four, five, six, seven, eight, nine, ten.
- Months: January, February, March, April, May, June, July, August, September, October, November, December.
