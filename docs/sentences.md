# The site's sentences

A first draft of every sentence SA Zips fills in from its figures, taken from the mockups. The wording is the owner's to change.

- The words are in `sazips/strings/en.toml`. `sazips/sentences.py` picks which sentence fits and fills in the figures.
- No model writes a sentence when the site is built, so the same counts always give the same words.
- Each example is real: the code was run over every month on record, from the counts pinned under `tests/fixtures`. The example shown is the most recent.
- A brief's sentence on kinds of call is run for the two zips whose kinds are pinned, 78213 and 78239. Before October 2026 it takes the kinds officers start from the 12 months to October 2026, the one window pinned.
- The receipt for a zip's calls, and the one for each flagged kind of call, are run for those two zips as well. Other zips need sentences of theirs that these two do not: the spec says how often ("The receipt for a zip's calls", "The receipt for a kind of call").
- 258 of the 356 sentences have been needed so far. The rest are marked "not needed yet".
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

**The city is on the low side of its range, and exactly one of several flagged zips is unusually low too.** `front.with_city.low.one_of`

> One of the {flagged} flagged zips was low along with the city.

Not needed yet.

**The city is on the low side of its range, and two or more of the flagged zips are unusually low, not all.** `front.with_city.low.some`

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

**The city is on the high side of its range, and exactly one of several flagged zips is unusually high too.** `front.with_city.high.one_of`

> One of the {flagged} flagged zips was high along with the city.

Not needed yet.

**The city is on the high side of its range, and two or more of the flagged zips are unusually high, not all.** `front.with_city.high.some`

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

## The list of every zip: a zip inside its range

**Inside its usual range this month. Only the list of every zip gives such a zip a row.** `front.row.inside.range`

> Usual range {low} to {high}.

78259, October 2026: Usual range 80 to 122.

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

## Front page: the zip box, for a zip with no brief

**Under the zip box, when the zip typed has an offense on file and no map, so no brief. The last words link the month's list of every zip.** `front.zip.no_map`

> {zip} has no brief. It is a zip with no area on the Census's maps, so there is no map of it to draw. Its count of offenses is in {list}.

a reader types 78206, October 2026: 78206 has no brief. It is a zip with no area on the Census's maps, so there is no map of it to draw. Its count of offenses is in the list of every zip.

**Under the zip box, when the zip typed has calls on file and no offense.** `front.zip.calls_only`

> {zip} has no brief. San Antonio police have calls on file there and no offenses reported. A brief needs both.

a reader types 78006, October 2026: 78006 has no brief. San Antonio police have calls on file there and no offenses reported. A brief needs both.

**Under the zip box, when the city's files hold nothing for the zip typed.** `front.zip.nothing`

> {zip} has no brief. San Antonio police have no records on file there. They do not cover the other cities or the county land around San Antonio.

a reader types 78148, October 2026: 78148 has no brief. San Antonio police have no records on file there. They do not cover the other cities or the county land around San Antonio.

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

## Receipt for the whole city: the lines that speak of the city

**The city's own total is unusually high or low: the claim. The front page's sentence about the city opens this receipt.** `receipt.city.headline`

> Citywide there were {count} offenses reported in {month}. The usual range is {low} to {high}.

the whole city, January 2026: Citywide there were 10,409 offenses reported in January. The usual range is 11,022 to 12,093.

**What is read aloud in place of the chart.** `receipt.city.chart_alt`

> Offenses reported a day citywide, each month from {first} to {last}. The first twelve months ranged from {low} to {high} a day. {last_month} was {last_rate} and {month} was {rate}.

the whole city, January 2026: Offenses reported a day citywide, each month from December 2024 to January 2026. The first twelve months ranged from 355.5 to 390.1 a day. December 2025 was 345.9 and January 2026 was 335.8.

**On every receipt for the whole city.** `receipt.city.counted`

> Offenses reported to San Antonio police, wherever in the city they were located, dated {days}. Every offense type the city publishes. Records that list no zip are counted too.

the whole city, January 2026: Offenses reported to San Antonio police, wherever in the city they were located, dated December 1, 2025 to January 31, 2026. Every offense type the city publishes. Records that list no zip are counted too.

**The two months are the city's lowest since its records begin.** `receipt.city.why.lowest`

> They are also the city's two lowest months since its records begin, in {first}.

the whole city, January 2026: They are also the city's two lowest months since its records begin, in January 2023.

**The two months are the city's highest since its records begin.** `receipt.city.why.highest`

> They are also the city's two highest months since its records begin, in {first}.

Not needed yet.

**The subject of the letter, on the receipt for the whole city.** `receipt.city.report_mail.subject`

> A problem with a receipt: the whole city, {month}

the whole city, January 2026: A problem with a receipt: the whole city, January 2026

**The letter's first line, on the receipt for the whole city.** `receipt.city.report_mail.zip`

> For: the whole city

the whole city, January 2026: For: the whole city

## Receipt for a zip's calls: the lines it words for calls

**A zip's calls are unusually high or low: the claim.** `receipt.calls.headline.flagged`

> {zip} had {count} police calls in {month}. Its usual range is {low} to {high}.

78213, August 2026: 78213 had 1,993 police calls in August. Its usual range is 2,078 to 2,453.

**What is read aloud in place of the chart.** `receipt.calls.chart.alt`

> Police calls a day in {zip}, each month from {first} to {last}. The first twelve months ranged from {low} to {high} a day. {last_month} was {last_rate} and {month} was {rate}.

78213, August 2026: Police calls a day in 78213, each month from July 2025 to August 2026. The first twelve months ranged from 67.0 to 79.1 a day. July 2026 was 65.6 and August 2026 was 64.3.

**Under the chart.** `receipt.calls.chart.caption`

> Calls a day, by month. The dashed lines mark the usual range, {low} to {high} a day. The last two bars are {last_month} and {month}.

78213, August 2026: Calls a day, by month. The dashed lines mark the usual range, 67.0 to 79.1 a day. The last two bars are July and August.

**Over the table of the 12 months before.** `receipt.calls.chart.table`

> The 12 months before, {first} to {last}, in calls a day

78213, August 2026: The 12 months before, July 2025 to June 2026, in calls a day

**The zip averages under 30 calls a month and its calls are unusually low.** `receipt.calls.small.low`

> This zip averages under 30 calls a month, where luck alone moves the count a long way. So each month also had to be lower than luck could explain: fewer than 1 time in 1,000.

Not needed yet.

**The same, unusually high.** `receipt.calls.small.high`

> This zip averages under 30 calls a month, where luck alone moves the count a long way. So each month also had to be higher than luck could explain: fewer than 1 time in 1,000.

Not needed yet.

**Over the list of kinds of call.** `receipt.calls.kinds.label`

> {month}, by kind of call

78213, August 2026: August, by kind of call

**No kind of call in the zip could be judged.** `receipt.calls.kinds.none`

> No kind of call averages 30 a month in this zip, and none changed by more than luck could explain, so none is broken out.

Not needed yet.

**Under the list, when it has a kind.** `receipt.calls.kinds.listed`

> Kinds that average 30 or more a month here are listed. A smaller kind is listed only when its change is more than luck could explain.

78213, August 2026: Kinds that average 30 or more a month here are listed. A smaller kind is listed only when its change is more than luck could explain.

**One kind makes up more than half of the gap between this month and the 12-month average, and the zip's calls are unusually low.** `receipt.calls.kinds.most.low`

> Most of the drop is in one kind of call: {kind}.

Not needed yet.

**The same, unusually high.** `receipt.calls.kinds.most.high`

> Most of the rise is in one kind of call: {kind}.

Not needed yet.

**No one kind does, and the calls are unusually low.** `receipt.calls.kinds.most.low_none`

> No one kind of call accounts for most of the drop.

78213, August 2026: No one kind of call accounts for most of the drop.

**No one kind does, and the calls are unusually high.** `receipt.calls.kinds.most.high_none`

> No one kind of call accounts for most of the rise.

78239, May 2026: No one kind of call accounts for most of the rise.

**After the kind that makes up most of it, when police mostly start that kind themselves.** `receipt.calls.kinds.most.officers`

> Police mostly start that kind themselves.

Not needed yet.

**On every receipt for calls.** `receipt.calls.counted.what`

> Calls to San Antonio police, located in zip {zip}, dated {days}. Every kind of call the city publishes.

78213, August 2026: Calls to San Antonio police, located in zip 78213, dated July 1 to August 31, 2026. Every kind of call the city publishes.

**On every receipt for calls.** `receipt.calls.counted.officers`

> Calls that police start themselves are counted too: a traffic stop or a patrol past an address is logged as a call.

78213, August 2026: Calls that police start themselves are counted too: a traffic stop or a patrol past an address is logged as a call.

**On every receipt for calls.** `receipt.calls.source.credit`

> SAPD Calls for Service, Open Data SA, City of San Antonio. License CC BY. {records}

78213, August 2026: SAPD Calls for Service, Open Data SA, City of San Antonio. License CC BY. Records through August 31, 2026, as pulled from the city's files on November 25, 2026.

**The zip's calls are unusually low.** `receipt.calls.mind.low`

> Fewer calls can mean less happening, fewer people calling, or fewer stops and patrols by police. These figures cannot tell which.

78213, August 2026: Fewer calls can mean less happening, fewer people calling, or fewer stops and patrols by police. These figures cannot tell which.

**The zip's calls are unusually high.** `receipt.calls.mind.high`

> More calls can mean more happening, more people calling, or more stops and patrols by police. These figures cannot tell which.

78239, May 2026: More calls can mean more happening, more people calling, or more stops and patrols by police. These figures cannot tell which.

## Receipt for one kind of call in a zip: the lines it words for a kind

**A kind of call in a zip is unusually high or low: the claim.** `receipt.kind.headline.range`

> {zip} had {counted} in {month}. The usual range is {low} to {high}.

78213, September 2026: 78213 had 32 shots fired or heard calls in September. The usual range is 48 to 101.

**The same, where all 12 months of its usual range had the same count.** `receipt.kind.headline.flat`

> {zip} had {counted} in {month}. The usual count is {low}.

Not needed yet.

**The same, where none of the 12 months had a call of the kind.** `receipt.kind.headline.none`

> {zip} had {counted} in {month}. There are usually none.

Not needed yet.

**The month before, unusually low, where its usual range has one number in it. A range of two is said in the receipt's own words.** `receipt.kind.last.low.flat`

> {last_month} was below it too, with {count} against a usual {low}.

Not needed yet.

**The same, unusually high.** `receipt.kind.last.high.flat`

> {last_month} was above it too, with {count} against a usual {low}.

Not needed yet.

**The month before, where there are usually none.** `receipt.kind.last.high.none`

> {last_month} was above it too, with {count} where there are usually none.

Not needed yet.

**What is read aloud in place of the chart.** `receipt.kind.chart.alt`

> Calls of this kind a day in {zip}, each month from {first} to {last}. The first twelve months ranged from {low} to {high} a day. {last_month} was {last_rate} and {month} was {rate}.

78213, September 2026: Calls of this kind a day in 78213, each month from August 2025 to September 2026. The first twelve months ranged from 1.6 to 3.4 a day. August 2026 was 1.1 and September 2026 was 1.1.

**The same, where none of the 12 months had a call of the kind.** `receipt.kind.chart.alt_none`

> Calls of this kind a day in {zip}, each month from {first} to {last}. The first twelve months had none. {last_month} was {last_rate} and {month} was {rate}.

Not needed yet.

**Under the chart, where none of the 12 months had a call of the kind. Otherwise the caption is the one for a zip's calls.** `receipt.kind.chart.caption_none`

> Calls a day, by month. The 12 months before had none. The last two bars are {last_month} and {month}.

Not needed yet.

**The two months are the lowest for the kind in the zip since the records begin.** `receipt.kind.why.lowest`

> They are also the two lowest months for this kind of call here since the city's records begin, in {first}.

78213, September 2026: They are also the two lowest months for this kind of call here since the city's records begin, in January 2023.

**The two months are the highest for the kind in the zip since the records begin.** `receipt.kind.why.highest`

> They are also the two highest months for this kind of call here since the city's records begin, in {first}.

78213, May 2026: They are also the two highest months for this kind of call here since the city's records begin, in January 2023.

**The zip's first call of the kind came inside the 14 months the receipt shows.** `receipt.kind.why.first`

> No call of this kind is on record here before {month}.

78213, May 2026: No call of this kind is on record here before January 2026.

**The kind averages under 30 a month in the zip and is unusually low.** `receipt.kind.why.small.low`

> This kind of call averages under 30 a month here, where luck alone moves the count a long way. So each month also had to be lower than luck could explain: fewer than 1 time in 1,000.

Not needed yet.

**The same, unusually high.** `receipt.kind.why.small.high`

> This kind of call averages under 30 a month here, where luck alone moves the count a long way. So each month also had to be higher than luck could explain: fewer than 1 time in 1,000.

78213, May 2026: This kind of call averages under 30 a month here, where luck alone moves the count a long way. So each month also had to be higher than luck could explain: fewer than 1 time in 1,000.

**On every receipt for a kind of call: it gives the city's own name for the kind.** `receipt.kind.counted.what`

> Calls to San Antonio police that the city files as "{city}", located in zip {zip}, dated {days}.

78213, September 2026: Calls to San Antonio police that the city files as "Shot Fired/Heard", located in zip 78213, dated August 1 to September 30, 2026.

**Police mostly start the kind themselves.** `receipt.kind.counted.officers`

> Police mostly start this kind themselves: work an officer starts, such as a traffic stop or a patrol past an address, is logged as a call.

78213, February 2026: Police mostly start this kind themselves: work an officer starts, such as a traffic stop or a patrol past an address, is logged as a call.

**A kind people start.** `receipt.kind.mind.call`

> A call is a request for police, not a confirmed crime.

78213, September 2026: A call is a request for police, not a confirmed crime.

**A kind people start, unusually low.** `receipt.kind.mind.low`

> Fewer calls of one kind can mean less of it happening, fewer people calling, or the city filing such calls under another kind. These figures cannot tell which.

78213, September 2026: Fewer calls of one kind can mean less of it happening, fewer people calling, or the city filing such calls under another kind. These figures cannot tell which.

**A kind people start, unusually high.** `receipt.kind.mind.high`

> More calls of one kind can mean more of it happening, more people calling, or the city filing more calls under this kind. These figures cannot tell which.

78213, May 2026: More calls of one kind can mean more of it happening, more people calling, or the city filing more calls under this kind. These figures cannot tell which.

**A kind police mostly start themselves, unusually low.** `receipt.kind.mind.officers.low`

> Fewer of these calls can mean officers doing less of this work, or the city filing it under another kind. These figures cannot tell which.

Not needed yet.

**A kind police mostly start themselves, unusually high.** `receipt.kind.mind.officers.high`

> More of these calls can mean officers doing more of this work, or the city filing more of it under this kind. These figures cannot tell which.

78213, February 2026: More of these calls can mean officers doing more of this work, or the city filing more of it under this kind. These figures cannot tell which.

## Receipt: the claim

**At the top of every receipt.** `receipt.headline.flagged`

> {zip} had {count} offenses reported in {month}. Its usual range is {low} to {high}.

78240, October 2026: 78240 had 247 offenses reported in October. Its usual range is 269 to 334.

## Receipt: last month

**The zip is unusually low.** `receipt.last.low`

> {last_month} was below its range too, with {count} against a usual {low} to {high}.

78240, October 2026: September was below its range too, with 224 against a usual 261 to 323.

**The zip is unusually high.** `receipt.last.high`

> {last_month} was above its range too, with {count} against a usual {low} to {high}.

78235, October 2026: September was above its range too, with 62 against a usual 22 to 60.

## Receipt: the chart

**Read aloud in place of the chart.** `receipt.chart.alt`

> Offenses reported a day in {zip}, each month from {first} to {last}. The first twelve months ranged from {low} to {high} a day. {last_month} was {last_rate} and {month} was {rate}.

78240, October 2026: Offenses reported a day in 78240, each month from September 2025 to October 2026. The first twelve months ranged from 8.7 to 10.8 a day. September 2026 was 7.5 and October 2026 was 8.0.

**Under the chart.** `receipt.chart.caption`

> Offenses a day, by month. The dashed lines mark the usual range, {low} to {high} a day. The last two bars are {last_month} and {month}.

78240, October 2026: Offenses a day, by month. The dashed lines mark the usual range, 8.7 to 10.8 a day. The last two bars are September and October.

**Over the table of the 12 months.** `receipt.chart.table`

> The 12 months before, {first} to {last}, in offenses a day

78240, October 2026: The 12 months before, September 2025 to August 2026, in offenses a day

## Receipt: why it was flagged

**The zip is unusually low.** `receipt.why.low`

> {last_month} and {month} were each lower than every one of the 12 months before them, and each was well below those months' average of {average} a day. A flag needs all of that, two months running.

78240, October 2026: September and October were each lower than every one of the 12 months before them, and each was well below those months' average of 9.8 a day. A flag needs all of that, two months running.

**The zip is unusually high.** `receipt.why.high`

> {last_month} and {month} were each higher than every one of the 12 months before them, and each was well above those months' average of {average} a day. A flag needs all of that, two months running.

78235, October 2026: September and October were each higher than every one of the 12 months before them, and each was well above those months' average of 1.3 a day. A flag needs all of that, two months running.

**Last month and this month are also the two lowest on record.** `receipt.why.lowest`

> They are also this zip's two lowest months since the city's records begin, in {first}.

78240, October 2026: They are also this zip's two lowest months since the city's records begin, in January 2023.

**Last month and this month are also the two highest on record.** `receipt.why.highest`

> They are also this zip's two highest months since the city's records begin, in {first}.

78235, October 2026: They are also this zip's two highest months since the city's records begin, in January 2023.

**Added when the zip is unusually low and averages under 30 offenses a month.** `receipt.why.small.low`

> This zip averages under 30 offenses a month, where luck alone moves the count a long way. So each month also had to be lower than luck could explain: fewer than 1 time in 1,000.

Not needed yet.

**Added when the zip is unusually high and averages under 30 offenses a month.** `receipt.why.small.high`

> This zip averages under 30 offenses a month, where luck alone moves the count a long way. So each month also had to be higher than luck could explain: fewer than 1 time in 1,000.

Not needed yet.

## Receipt: what drove it, by type of offense

**Over the list of types.** `receipt.types.label`

> {month}, by type of offense

the whole city, January 2026: January, by type of offense

**No type of offense averages 30 a month in the zip, and no smaller type is called out.** `receipt.types.none`

> No type of offense averages 30 a month in this zip, and none changed by more than luck could explain, so none is broken out.

Not needed yet.

**Under the list, whenever a type is listed.** `receipt.types.listed`

> Types that average 30 or more a month here are listed. A smaller type is listed only when its change is more than luck could explain.

the whole city, January 2026: Types that average 30 or more a month here are listed. A smaller type is listed only when its change is more than luck could explain.

**The zip is unusually low, and one type makes up more than half of the drop from its 12-month average.** `receipt.types.most.low`

> Most of the drop is {type}.

78216, October 2026: Most of the drop is theft.

**The zip is unusually high, and one type makes up more than half of the rise from its 12-month average.** `receipt.types.most.high`

> Most of the rise is {type}.

78235, October 2026: Most of the rise is theft.

**The zip is unusually low, and no type makes up more than half of the drop.** `receipt.types.most.low_none`

> No one type accounts for most of the drop.

the whole city, January 2026: No one type accounts for most of the drop.

**The zip is unusually high, and no type makes up more than half of the rise.** `receipt.types.most.high_none`

> No one type accounts for most of the rise.

Not needed yet.

**One type is below its own usual range this month.** `receipt.types.outside.low.one`

> {Types} was below its usual range in {month}.

Not needed yet.

**Two or more types are below their own usual range this month, or one whose name is a plural.** `receipt.types.outside.low.other`

> {Types} were below their usual range in {month}.

the whole city, January 2026: Theft, vandalism, vehicle theft and weapons violations were below their usual range in January.

**One type is above its own usual range this month.** `receipt.types.outside.high.one`

> {Types} was above its usual range in {month}.

78235, October 2026: Theft was above its usual range in October.

**Two or more types are above their own usual range this month, or one whose name is a plural.** `receipt.types.outside.high.other`

> {Types} were above their usual range in {month}.

Not needed yet.

**The one type named was below its range last month too.** `receipt.types.before.low.it`

> It was below its usual range in {last_month} as well.

Not needed yet.

**The same, when that one type's name is a plural, such as drug offenses.** `receipt.types.before.low.they`

> They were below their usual range in {last_month} as well.

Not needed yet.

**Both types named were below their range last month too.** `receipt.types.before.low.both`

> Both were below their usual range in {last_month} as well.

78216, October 2026: Both were below their usual range in September as well.

**All three or more types named were below their range last month too.** `receipt.types.before.low.all`

> All {count} were below their usual range in {last_month} as well.

Not needed yet.

**Only one of the types named was below its range last month too.** `receipt.types.before.low.one`

> {Types} was below its usual range in {last_month} as well.

the whole city, December 2024: Vandalism was below its usual range in November as well.

**Some of the types named, two or more, were below their range last month too.** `receipt.types.before.low.other`

> {Types} were below their usual range in {last_month} as well.

the whole city, January 2026: Theft and vehicle theft were below their usual range in December as well.

**The one type named was above its range last month too.** `receipt.types.before.high.it`

> It was above its usual range in {last_month} as well.

Not needed yet.

**The same, when that one type's name is a plural, such as drug offenses.** `receipt.types.before.high.they`

> They were above their usual range in {last_month} as well.

Not needed yet.

**Both types named were above their range last month too.** `receipt.types.before.high.both`

> Both were above their usual range in {last_month} as well.

Not needed yet.

**All three or more types named were above their range last month too.** `receipt.types.before.high.all`

> All {count} were above their usual range in {last_month} as well.

Not needed yet.

**Only one of the types named was above its range last month too.** `receipt.types.before.high.one`

> {Types} was above its usual range in {last_month} as well.

Not needed yet.

**Some of the types named, two or more, were above their range last month too.** `receipt.types.before.high.other`

> {Types} were above their usual range in {last_month} as well.

Not needed yet.

**One type is above its range while the zip is unusually low.** `receipt.types.against.low.one`

> {Types} went the other way in {month}, above its usual range.

78216, October 2026: Assault went the other way in October, above its usual range.

**Two or more types are above their range while the zip is unusually low.** `receipt.types.against.low.other`

> {Types} went the other way in {month}, above their usual range.

Not needed yet.

**One type is below its range while the zip is unusually high.** `receipt.types.against.high.one`

> {Types} went the other way in {month}, below its usual range.

Not needed yet.

**Two or more types are below their range while the zip is unusually high.** `receipt.types.against.high.other`

> {Types} went the other way in {month}, below their usual range.

Not needed yet.

## Receipt: what was counted

**On every receipt.** `receipt.counted.what`

> Offenses reported to San Antonio police, located in zip {zip}, dated {days}. Every offense type the city publishes.

78240, October 2026: Offenses reported to San Antonio police, located in zip 78240, dated September 1 to October 31, 2026. Every offense type the city publishes.

**On every receipt.** `receipt.counted.per_day`

> Months are compared per day, because some are longer than others.

78240, October 2026: Months are compared per day, because some are longer than others.

**When the number of police reports behind the month is known.** `receipt.counted.reports`

> {month}'s {count} offenses came from {reports} reports, since one report can list several.

78240, October 2026: October's 247 offenses came from 225 reports, since one report can list several.

## Receipt: the source

**On every receipt for reported crime.** `receipt.source.credit`

> SAPD Offenses, Open Data SA, City of San Antonio. License CC BY. {records}

78240, October 2026: SAPD Offenses, Open Data SA, City of San Antonio. License CC BY. Records through October 31, 2026, as pulled from the city's files on November 25, 2026.

**On the button that opens the two months' records at the city.** `receipt.source.open`

> Open these {count} records at the city

78240, October 2026: Open these 471 records at the city

## Receipt: keep in mind

**The zip is unusually low.** `receipt.mind.low`

> Fewer reports can mean less crime or less reporting. These figures cannot tell which.

78240, October 2026: Fewer reports can mean less crime or less reporting. These figures cannot tell which.

**The zip is unusually high.** `receipt.mind.high`

> More reports can mean more crime or more reporting. These figures cannot tell which.

78235, October 2026: More reports can mean more crime or more reporting. These figures cannot tell which.

**On every receipt, last.** `receipt.mind.changes`

> If the city later changes these records, this receipt changes with them, and the corrections log says so.

78240, October 2026: If the city later changes these records, this receipt changes with them, and the corrections log says so.

## Receipt: the letter that "Report a problem" starts

**The subject of the letter a receipt's "Report a problem" link starts.** `receipt.report_mail.subject`

> A problem with a receipt: {zip}, {month}

78240, October 2026: A problem with a receipt: 78240, October 2026

**The letter's first line.** `receipt.report_mail.zip`

> Zip: {zip}

78240, October 2026: Zip: 78240

**Its second.** `receipt.report_mail.month`

> Month: {month}

78240, October 2026: Month: October 2026

**Its third: the receipt's own headline.** `receipt.report_mail.claim`

> The receipt says: {claim}

78240, October 2026: The receipt says: 78240 had 247 offenses reported in October. Its usual range is 269 to 334.

**Its fourth: the receipt's address.** `receipt.report_mail.page`

> Page: {address}

78240, October 2026: Page: https://sazips.com/78240/2026-10/offenses

**Its last, after a blank line, for the reader to finish.** `receipt.report_mail.ask`

> What looks wrong: 

78240, October 2026: What looks wrong: 

## The corrections log: the entry for a monthly pull

**The pull differs from two or more published figures. A figure is one zip's count for one month, of offenses reported or of calls.** `corrections.city.headline`

> {count} published figures changed

the pull of December 7, 2026: 82 published figures changed

**It differs from one.** `corrections.city.headline_one`

> 1 published figure changed

Not needed yet.

**It differs from none.** `corrections.city.headline_none`

> No published figure changed

Not needed yet.

**Two or more figures differ, in three months or fewer. A month is named with its year when the months are not all in the pull's own year.** `corrections.city.text`

> The {pull} pull differs from {count} figures published here, for {months}.

Not needed yet.

**One figure differs.** `corrections.city.text_one`

> The {pull} pull differs from 1 figure published here, for {months}.

Not needed yet.

**The figures that differ are in more than three months.** `corrections.city.text_span`

> The {pull} pull differs from {count} figures published here, in {n} months from {first} to {last}.

the pull of December 7, 2026: The December pull differs from 82 figures published here, in 24 months from April 2023 to October 2026.

**No figure differs.** `corrections.city.text_none`

> The {pull} pull matches every figure published here.

Not needed yet.

**Another count differs: under the row that counts them, what they are counts of, for the tables that changed.** `corrections.city.others`

> {tables}.

the pull of December 7, 2026: Types of offense, police reports and patrol areas.

**Two or more verdicts are not what was published.** `corrections.city.verdicts`

> {count} readings changed

the pull of December 7, 2026: Two readings changed

**One verdict is not what was published.** `corrections.city.verdicts_one`

> One reading changed

Not needed yet.

**Beside each such verdict: the measure and the edition.** `corrections.city.verdict`

> {measure}, {month}

the pull of December 7, 2026: Reported crime, January 2026

**The link to the file that lists every count that differs, when there are two or more.** `corrections.city.data`

> All {count} changes, as a data file

the pull of December 7, 2026: All 436 changes, as a data file

**The same, for one.** `corrections.city.data_one`

> The 1 change, as a data file

Not needed yet.

## Receipt: the foot of the page

**On every receipt.** `receipt.foot.computed`

> Computed {pulled}. Independent, not affiliated with the City of San Antonio.

78240, October 2026: Computed November 25, 2026. Independent, not affiliated with the City of San Antonio.

## Look further, on a brief or a receipt

**On a receipt.** `look.lead.receipt`

> These figures show what changed. They cannot say why. Here is where to take the question.

78758: These figures show what changed. They cannot say why. Here is where to take the question.

**On a brief.** `look.lead.brief`

> These figures show what was counted. They cannot say why. Here is where to take a question.

78758: These figures show what was counted. They cannot say why. Here is where to take a question.

**The zip's row names one patrol area.** `look.who.one`

> {zip}'s records fall mostly in the {a} patrol area. Its SAFFE officers are police assigned to particular streets and neighborhoods. The city's address lookup names your council member and neighborhood association.

78758: 78758's records fall mostly in the South patrol area. Its SAFFE officers are police assigned to particular streets and neighborhoods. The city's address lookup names your council member and neighborhood association.

**The zip's row names two patrol areas.** `look.who.two`

> {zip}'s records fall in the {a} and {b} patrol areas. Their SAFFE officers are police assigned to particular streets and neighborhoods. The city's address lookup names your council member and neighborhood association.

78239: 78239's records fall in the North and East patrol areas. Their SAFFE officers are police assigned to particular streets and neighborhoods. The city's address lookup names your council member and neighborhood association.

**The zip's patrol area has no page on the city's site to link to.** `look.who.none`

> The city's address lookup names the police substation, the council member and the neighborhood association for an address.

78215: The city's address lookup names the police substation, the council member and the neighborhood association for an address.

**On a receipt, over the copy button.** `look.copy.receipt`

> Copy this receipt as plain text and paste it into any assistant, then ask your own question. The numbers travel with the rule and with what to keep in mind.

78758: Copy this receipt as plain text and paste it into any assistant, then ask your own question. The numbers travel with the rule and with what to keep in mind.

**On a brief, over the copy button.** `look.copy.brief`

> Copy this brief as plain text and paste it into any assistant, then ask your own question. The numbers travel with the rule and with what to keep in mind.

78758: Copy this brief as plain text and paste it into any assistant, then ask your own question. The numbers travel with the rule and with what to keep in mind.

## Brief: the map, in words and under it

**Read aloud in place of the map, when a highway is named on it.** `brief.map.alt`

> Map of zip {zip} and the zips around it, with {roads} marked.

78213, as measured on November 26, 2026: Map of zip 78213 and the zips around it, with I-10, Loop 410 and US 281 marked.

**The same, when no highway is named on it.** `brief.map.alt_no_roads`

> Map of zip {zip} and the zips around it.

Not needed yet.

**After the map's description, and in the copy as text: no part of the zip is in another city or outside any city.** `brief.map.inside.whole`

> All of the zip is inside San Antonio.

Not needed yet.

**The same, when part of the zip is. Every other city is named, largest first, then land outside any city.** `brief.map.inside.part`

> About {percent}% of the zip's area is inside San Antonio. The rest is {rest}.

78213, as measured on November 26, 2026: About 70% of the zip's area is inside San Antonio. The rest is Castle Hills and Balcones Heights.

**The same, when under half a percent of the zip is: "about 1%" would overstate it.** `brief.map.inside.least`

> Less than 1% of the zip's area is inside San Antonio. The rest is {rest}.

Not needed yet.

**Under the map, when all of the zip is inside San Antonio.** `brief.map.caption.whole`

> Zip {zip} is shown in black, and all of it is inside San Antonio. The inset shows the whole city.

Not needed yet.

**Under the map, when part of the zip is in another city or outside any city.** `brief.map.caption.part`

> Zip {zip} is black where it is inside San Antonio, about {percent}% of its area. The hatched part is {rest}. What happens there is not counted here. The inset shows the whole city.

78213, as measured on November 26, 2026: Zip 78213 is black where it is inside San Antonio, about 70% of its area. The hatched part is Castle Hills and Balcones Heights, which have their own police. What happens there is not counted here. The inset shows the whole city.

**Under the map, when under half a percent of the zip is inside San Antonio.** `brief.map.caption.least`

> Zip {zip} is black where it is inside San Antonio, less than 1% of its area. The hatched part is {rest}. What happens there is not counted here. The inset shows the whole city.

Not needed yet.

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

**Police calls below their range this month and inside it last month, when sentence 1 has just said the same of reported crime.** `brief.calls.below_too`

> Police calls were low as well: {count}, below the usual range of {low} to {high}. That does not count as unusual either.

78222, October 2026: Police calls were low as well: 1,555, below the usual range of 1,563 to 1,882. That does not count as unusual either.

**Police calls above their range this month and inside it last month, when sentence 1 has just said the same of reported crime.** `brief.calls.above_too`

> Police calls were high as well: {count}, above the usual range of {low} to {high}. That does not count as unusual either.

78235, September 2026: Police calls were high as well: 375, above the usual range of 261 to 363. That does not count as unusual either.

**Police calls below their range this month and last, without the margin a flag needs, when sentence 1 has just said the same of reported crime.** `brief.calls.below_again_too`

> Police calls were low as well: {count}, below the usual range of {low} to {high}. {last_month} was below it too, and the same test applies.

78252, January 2025: Police calls were low as well: 264, below the usual range of 291 to 427. December was below it too, and the same test applies.

**Police calls above their range this month and last, without the margin a flag needs, when sentence 1 has just said the same of reported crime.** `brief.calls.above_again_too`

> Police calls were high as well: {count}, above the usual range of {low} to {high}. {last_month} was above it too, and the same test applies.

Not needed yet.

**Police calls below their range this month and last, without the margin, when reported crime was outside its range both months on the other side.** `brief.calls.below_again_same`

> Police calls were low: {count}, below the usual range of {low} to {high}. {last_month} was below it too, and the same test applies.

Not needed yet.

**Police calls above their range this month and last, without the margin, when reported crime was outside its range both months on the other side.** `brief.calls.above_again_same`

> Police calls were high: {count}, above the usual range of {low} to {high}. {last_month} was above it too, and the same test applies.

Not needed yet.

## Brief, sentence 3: kinds of call

**No kind of call averages 30 a month in this zip.** `brief.kinds.none`

> No kind of call has enough calls here to judge.

78239, April 2026: No kind of call has enough calls here to judge.

**One kind can be judged, and it is inside its range.** `brief.kinds.inside_one`

> The one kind of call with enough calls to judge was inside its usual range.

78239, September 2026: The one kind of call with enough calls to judge was inside its usual range.

**Two kinds can be judged, and both are inside their range.** `brief.kinds.inside_both`

> Both kinds of call with enough calls to judge were inside their usual range.

Not needed yet.

**Three or more kinds can be judged, and all are inside their range.** `brief.kinds.inside_all`

> All {judged} kinds of call with enough calls to judge were inside their usual range.

78213, June 2026: All 14 kinds of call with enough calls to judge were inside their usual range.

**One kind is outside its range.** `brief.kinds.out_one`

> One kind of call was outside its usual range: {items}.

78213, October 2026: One kind of call was outside its usual range: 29 assist the public calls, below the usual 31 to 57.

**Two or three kinds are outside their range.** `brief.kinds.out_some`

> {Outside} kinds of call were outside their usual range: {items}.

78213, September 2026: Two kinds of call were outside their usual range: 32 shots fired or heard calls, unusually low, a second month below the usual 48 to 101, and 120 welfare check calls, above the usual 79 to 113.

**More than three kinds are outside their range, and none is unusually high or low. The three furthest from average are named.** `brief.kinds.out_many`

> {Outside} kinds of call were outside their usual range. The three furthest out: {items}.

78213, December 2025: Five kinds of call were outside their usual range. The three furthest out: 179 hang-up calls to 911, below the usual 225 to 333; 187 disturbance calls, below the usual 217 to 286; and 34 miscellaneous calls, below the usual 40 to 73.

**More than three kinds are outside their range, and three or more of them are unusually high or low. Those are named, three at most.** `brief.kinds.out_flagged`

> {Outside} kinds of call were outside their usual range. {flagged}

78213, February 2025: Five kinds of call were outside their usual range. Three were unusually low: 97 loud music calls, a second month below the usual 114 to 212; 34 suspicious vehicle calls, a second month below the usual 39 to 77; and 213 disturbance calls, a second month below the usual 223 to 278.

**More than three kinds are outside their range, and one or two of them are unusually high or low. Those are named first, then the furthest out of the rest.** `brief.kinds.out_flagged_rest`

> {Outside} kinds of call were outside their usual range. {flagged} {rest}

78213, May 2026: Four kinds of call were outside their usual range. One was unusually high: 6 automatic crash alert calls, a second month above the usual 0 to 4. The two furthest out of the rest: 45 family disturbance calls, below the usual 55 to 75, and 41 major crash calls, above the usual 26 to 36.

**On the button under the first eight rows of a list of kinds, when the list has more.** `brief.kinds.fold.show`

> Show all {count} kinds

78213, October 2026: Show all 14 kinds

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

## Brief: reported crime by month

**Read aloud in place of the chart, when the month is inside the usual range.** `brief.reported.alt_inside`

> Reported offenses a day, by month, from {first} to {last}. {last} had {offenses}, inside the usual range of {low} to {high}.

78288, October 2026: Reported offenses a day, by month, from October 2024 to October 2026. October 2026 had 3 offenses, inside the usual range of 1 to 9.

**Read aloud in place of the chart, when the month is above the usual range.** `brief.reported.alt_above`

> Reported offenses a day, by month, from {first} to {last}. {last} had {offenses}, above the usual range of {low} to {high}.

78241, October 2026: Reported offenses a day, by month, from October 2024 to October 2026. October 2026 had 4 offenses, above the usual range of 0 to 3.

**Read aloud in place of the chart, when the month is below the usual range.** `brief.reported.alt_below`

> Reported offenses a day, by month, from {first} to {last}. {last} had {offenses}, below the usual range of {low} to {high}.

78249, October 2026: Reported offenses a day, by month, from October 2024 to October 2026. October 2026 had 298 offenses, below the usual range of 303 to 383.

**Read aloud in place of the chart, when no month of the usual range had an offense.** `brief.reported.alt_none`

> Reported offenses a day, by month, from {first} to {last}. {last} had {offenses}. Usually none.

78279, October 2026: Reported offenses a day, by month, from October 2024 to October 2026. October 2026 had 0 offenses. Usually none.

**Under the chart, on every brief whose reported crime is not unusually high or low.** `brief.reported.caption`

> Offenses a day, by month. The dashed lines mark the usual range, the lowest and highest of the 12 months before {last_month}. The two black bars are {last_month} and {month}.

78288, October 2026: Offenses a day, by month. The dashed lines mark the usual range, the lowest and highest of the 12 months before September. The two black bars are September and October.

**Under the chart, when reported crime is unusually high: its two newest bars are red.** `brief.reported.caption_high`

> Offenses a day, by month. The dashed lines mark the usual range, the lowest and highest of the 12 months before {last_month}. The two red bars are {last_month} and {month}.

78235, October 2026: Offenses a day, by month. The dashed lines mark the usual range, the lowest and highest of the 12 months before September. The two red bars are September and October.

**Under the chart, when reported crime is unusually low: its two newest bars are navy.** `brief.reported.caption_low`

> Offenses a day, by month. The dashed lines mark the usual range, the lowest and highest of the 12 months before {last_month}. The two navy bars are {last_month} and {month}.

78240, October 2026: Offenses a day, by month. The dashed lines mark the usual range, the lowest and highest of the 12 months before September. The two navy bars are September and October.

**Under the caption, where crime can be judged: the month is inside its usual range.** `brief.reported.month.inside`

> {month} was inside the usual range.

78259, October 2026: October was inside the usual range.

**The month is below its usual range.** `brief.reported.month.below`

> {month} fell below the usual range.

78249, October 2026: October fell below the usual range.

**The same, and the month had fewer offenses than each of the 24 months before it.** `brief.reported.month.below_most`

> {month} had fewer reported offenses than any month in two years, and fell below the usual range.

78230, October 2026: October had fewer reported offenses than any month in two years, and fell below the usual range.

**The month is above its usual range.** `brief.reported.month.above`

> {month} rose above the usual range.

78241, September 2026: September rose above the usual range.

**The same, and the month had more offenses than each of the 24 months before it.** `brief.reported.month.above_most`

> {month} had more reported offenses than any month in two years, and rose above the usual range.

78235, October 2026: October had more reported offenses than any month in two years, and rose above the usual range.

**Next, when this month is outside the range: last month was inside it.** `brief.reported.last.inside`

> {last_month} was inside it.

78249, October 2026: September was inside it.

**Last month was below the range, and this month is not.** `brief.reported.last.below`

> {last_month} was below it.

78259, October 2026: September was below it.

**Last month was above the range, and this month is not.** `brief.reported.last.above`

> {last_month} was above it.

78207, October 2026: September was above it.

**Last month was below the range, as this month is.** `brief.reported.last.below_too`

> {last_month} was below it too.

78240, October 2026: September was below it too.

**Last month was above the range, as this month is.** `brief.reported.last.above_too`

> {last_month} was above it too.

78235, October 2026: September was above it too.

**Last, what the rule makes of it: below its range this month, and not last month.** `brief.reported.rule.below`

> One low month is not counted as unusually low; it takes two in a row.

78249, October 2026: One low month is not counted as unusually low; it takes two in a row.

**Above its range this month, and not last month.** `brief.reported.rule.above`

> One high month is not counted as unusually high; it takes two in a row.

78235, September 2026: One high month is not counted as unusually high; it takes two in a row.

**Below its range this month and last, without the margin a flag needs.** `brief.reported.rule.below_again`

> Two low months count as unusually low only when both are well outside the range.

78223, October 2026: Two low months count as unusually low only when both are well outside the range.

**Above its range this month and last, without the margin a flag needs.** `brief.reported.rule.above_again`

> Two high months count as unusually high only when both are well outside the range.

78205, October 2026: Two high months count as unusually high only when both are well outside the range.

**Unusually low.** `brief.reported.rule.low`

> Two months running, each well outside the range: that is unusually low.

78240, October 2026: Two months running, each well outside the range: that is unusually low.

**Unusually high.** `brief.reported.rule.high`

> Two months running, each well outside the range: that is unusually high.

78235, October 2026: Two months running, each well outside the range: that is unusually high.

## Brief: reported crime by type

**On the button under the first eight types, when the list has more.** `brief.types.show`

> Show all {count} types

78213, the 12 months to October 2026: Show all 20 types

**Under the list, when a type had under 30 offenses the year before and so carries that year's count in place of a percent.** `brief.types.note`

> A change is given as a percent from {line} offenses the year before. From fewer, a few reports would swing it, so that year's count is given.

78213, the 12 months to October 2026: A change is given as a percent from 30 offenses the year before. From fewer, a few reports would swing it, so that year's count is given.

## Brief: how reported crime splits

**Under the list of types, when the zip had 30 offenses in the 12 months.** `brief.split.shares`

> {property}% were property crimes, {person}% were against people, and {society}% were drug, weapon and similar offenses.

78213, the 12 months to October 2026: 66% were property crimes, 28% were against people, and 7% were drug, weapon and similar offenses.

**After the sentence above.** `brief.split.city`

> Citywide the split is {property}, {person} and {society}.

78213, the 12 months to October 2026: Citywide the split is 65, 24 and 12.

## Brief: reported crime, the year so far

**Under the counts by year: fewer than in the first year on record, which had at least 30.** `brief.years.down`

> Down {percent}% since {year}.

78288, October 2026: Down 29% since 2023.

**More than in the first year on record.** `brief.years.up`

> Up {percent}% since {year}.

78260, October 2026: Up 20% since 2023.

**Within half a percent of the first year on record.** `brief.years.level`

> Level with {year}.

78259, September 2026: Level with 2023.

**After the sentence above: the city is down too.** `brief.years.city.same_down`

> Citywide the drop is {percent}%.

78288, October 2026: Citywide the drop is 18%.

**The city is up too.** `brief.years.city.same_up`

> Citywide the rise is {percent}%.

78260, June 2024: Citywide the rise is 1%.

**The city is down, and the zip is not.** `brief.years.city.down`

> Citywide the count fell {percent}%.

78260, October 2026: Citywide the count fell 18%.

**The city is up, and the zip is not.** `brief.years.city.up`

> Citywide the count rose {percent}%.

78266, June 2024: Citywide the count rose 1%.

**The city is within half a percent.** `brief.years.city.level`

> Citywide the count is level.

78266, July 2024: Citywide the count is level.

## Brief: the records behind the month's count

**On the button that opens the month's records at the city, in a month with one offense.** `brief.records.one`

> Open this record at the city

78263, October 2026: Open this record at the city

**The same, in a month with two or more.** `brief.records.other`

> Open these {count} records at the city

78288, October 2026: Open these 3 records at the city

## Brief: the chart of calls by month

**Read aloud in place of the chart, when the month is inside the usual range.** `brief.chart.alt_inside`

> Police calls a day, by month, from {first} to {last}. {last} had {calls}, inside the usual range of {low} to {high}.

78681, October 2026: Police calls a day, by month, from October 2024 to October 2026. October 2026 had 0 calls, inside the usual range of 0 to 0.

**Read aloud in place of the chart, when the month is above the usual range.** `brief.chart.alt_above`

> Police calls a day, by month, from {first} to {last}. {last} had {calls}, above the usual range of {low} to {high}.

78758, October 2026: Police calls a day, by month, from October 2024 to October 2026. October 2026 had 1 call, above the usual range of 0 to 0.

**Read aloud in place of the chart, when the month is below the usual range.** `brief.chart.alt_below`

> Police calls a day, by month, from {first} to {last}. {last} had {calls}, below the usual range of {low} to {high}.

78264, October 2026: Police calls a day, by month, from October 2024 to October 2026. October 2026 had 137 calls, below the usual range of 156 to 220.

**Under the chart: last month was below the range, and this month is inside it.** `brief.chart.pair.below_inside`

> {last_month} dipped below the range, and {month} is back inside.

78261, October 2026: September dipped below the range, and October is back inside.

**Under the chart: last month was above the range, and this month is inside it.** `brief.chart.pair.above_inside`

> {last_month} rose above the range, and {month} is back inside.

78254, October 2026: September rose above the range, and October is back inside.

**Under the chart: last month was inside the range, and this month is below it.** `brief.chart.pair.inside_below`

> {month} fell below the range. {last_month} was inside it.

78264, October 2026: October fell below the range. September was inside it.

**Under the chart: last month was inside the range, and this month is above it.** `brief.chart.pair.inside_above`

> {month} rose above the range. {last_month} was inside it.

78758, October 2026: October rose above the range. September was inside it.

**Under the chart: last month was below the range, and this month is below it.** `brief.chart.pair.below_below`

> Both months are below the range.

78240, October 2026: Both months are below the range.

**Under the chart: last month was above the range, and this month is above it.** `brief.chart.pair.above_above`

> Both months are above the range.

78154, October 2026: Both months are above the range.

**Under the chart: last month was below the range, and this month is above it.** `brief.chart.pair.below_above`

> {last_month} was below the range, and {month} is above it.

78219, February 2025: January was below the range, and February is above it.

**Under the chart: last month was above the range, and this month is below it.** `brief.chart.pair.above_below`

> {last_month} was above the range, and {month} is below it.

78235, June 2026: May was above the range, and June is below it.

## Brief: waits of more than an hour

**No timed non-emergency call waited more than an hour.** `brief.over.none`

> No non-emergency call waited more than an hour.

Not needed yet.

**Some did: the share is given as 1 in so many, to the nearest whole number.** `brief.over.one_in`

> About 1 in {n} non-emergency calls waited more than an hour.

78213, the 12 months to October 2026: About 1 in 8 non-emergency calls waited more than an hour.

**More than two in three did.** `brief.over.most`

> Most non-emergency calls waited more than an hour.

Not needed yet.

**Fewer than 1 in 100 did.** `brief.over.rare`

> Fewer than 1 in 100 non-emergency calls waited more than an hour.

Not needed yet.

## Brief: the wait by hour of the call

**Every hour of the day has 50 timed calls.** `brief.hours.all`

> Calls placed around {slowest} waited the longest, a typical {minutes} minutes. Other hours ran {low} to {high}.

78213, the 12 months to October 2026: Calls placed around 1 pm waited the longest, a typical 55 minutes. Other hours ran 11 to 39.

**Every hour has 50 timed calls, and every hour but the slowest has the same typical wait.** `brief.hours.all_flat`

> Calls placed around {slowest} waited the longest, a typical {minutes} minutes. Every other hour ran {low}.

Not needed yet.

**Three or more hours have 50 timed calls, and some have fewer.** `brief.hours.some`

> Of the {count} hours with enough calls to judge, calls placed around {slowest} waited the longest, a typical {minutes} minutes. The others ran {low} to {high}.

78239, the 12 months to October 2026: Of the 20 hours with enough calls to judge, calls placed around 1 pm waited the longest, a typical 61 minutes. The others ran 14 to 40.

**The same, and every hour but the slowest has the same typical wait.** `brief.hours.some_flat`

> Of the {count} hours with enough calls to judge, calls placed around {slowest} waited the longest, a typical {minutes} minutes. The others all ran {low}.

Not needed yet.

**Two hours have 50 timed calls.** `brief.hours.two`

> Two hours have enough calls to judge. Calls placed around {slowest} waited a typical {minutes} minutes, and around {other} {low}.

Not needed yet.

**One hour has 50 timed calls.** `brief.hours.one`

> Only calls placed around {slowest} have enough timed calls to judge. They waited a typical {minutes} minutes.

Not needed yet.

**No hour has 50 timed calls.** `brief.hours.none`

> No hour of the day has the {line} timed calls it takes to give a typical wait.

Not needed yet.

**After the sentence above, when one hour has under 50 timed calls.** `brief.hours.few.one`

> The other hour has under {line} timed calls, too few to give a typical wait.

Not needed yet.

**After the sentence above, when two or more hours have under 50 timed calls.** `brief.hours.few.other`

> The other {count} hours have under {line} timed calls each, too few to give a typical wait.

78239, the 12 months to October 2026: The other four hours have under 50 timed calls each, too few to give a typical wait.

## Brief: what people call about, and how it ends

**Two or more kinds the public starts have 50 calls, and they do not all lead to a report equally often.** `brief.ended.both`

> The kind most likely to lead to a written report was {most}, at {most_percent}%. The least likely was {least}, at {least_percent}%. Across all calls, {all}% did.

78213, the 12 months to October 2026: The kind most likely to lead to a written report was shoplifting, at 88%. The least likely was burglar alarm, at 3%. Across all calls, 29% did.

**There is no such contrast to draw.** `brief.ended.all`

> Across all calls, {all}% led to a written report.

Not needed yet.

**On the button under the first eight rows, when the list has more.** `brief.ended.fold.show`

> Show all {count} kinds

78213, the 12 months to October 2026: Show all 61 kinds

**Under the list, when every kind has 50 calls.** `brief.ended.smaller.none`

> Every kind of call here has 50 calls or more, so each has its own row.

Not needed yet.

**Under the list, when one kind has fewer than 50 calls.** `brief.ended.smaller.one`

> Every kind with 50 calls has a row. From fewer, a share swings too much to mean anything, so the one smaller kind is in the last row.

Not needed yet.

**Under the list, when two or more kinds have fewer than 50 calls.** `brief.ended.smaller.other`

> Every kind with 50 calls has a row. From fewer, a share swings too much to mean anything, so the {count} smaller kinds are added together in the last row.

78213, the 12 months to October 2026: Every kind with 50 calls has a row. From fewer, a share swings too much to mean anything, so the 60 smaller kinds are added together in the last row.

## Brief: the wait beside the city's

**The zip's typical wait and the city's are the same to the second.** `brief.city.equal`

> The typical non-emergency wait here is the same as the city's.

Not needed yet.

**The zip's typical wait is shorter than the city's by under a minute.** `brief.city.same_shorter`

> The typical non-emergency wait here is about the same as the city's, {seconds} shorter.

78213, the 12 months to October 2026: The typical non-emergency wait here is about the same as the city's, 12 seconds shorter.

**The zip's typical wait is longer than the city's by under a minute.** `brief.city.same_longer`

> The typical non-emergency wait here is about the same as the city's, {seconds} longer.

Not needed yet.

**The zip's typical wait is shorter by a minute or more. The gap is given to the nearest minute.** `brief.city.shorter`

> The typical non-emergency wait here is about {minutes} shorter than the city's.

Not needed yet.

**The zip's typical wait is longer by a minute or more.** `brief.city.longer`

> The typical non-emergency wait here is about {minutes} longer than the city's.

78239, the 12 months to October 2026: The typical non-emergency wait here is about four minutes longer than the city's.

**The zip has too few timed calls to give a typical wait.** `brief.city.few`

> Too few calls here have a recorded wait to set beside the city's.

Not needed yet.

## Brief: how to read this

**At the foot of a brief, when the zip had any calls in the 12 months.** `brief.read.waits`

> Waits cover the {percent}% of calls with a recorded arrival. "Typical" means the median.

78213, the 12 months to October 2026: Waits cover the 59% of calls with a recorded arrival. "Typical" means the median.

**On a brief whose crime is too few to judge, after what that means. Calls can be judged, and some kinds of call cannot.** `brief.read.here.crime_kinds`

> Here that covers reported crime and the kinds of call listed as too few, not calls as a whole.

78239, the 12 months to October 2026: Here that covers reported crime and the kinds of call listed as too few, not calls as a whole.

**The same, when no kind of call is listed as too few.** `brief.read.here.crime`

> Here that covers reported crime, not calls.

Not needed yet.

**Crime and calls are both too few to judge, and so are some kinds of call.** `brief.read.here.all_kinds`

> Here that covers reported crime, calls as a whole and the kinds of call listed as too few.

Not needed yet.

**Crime and calls are both too few to judge, and no kind of call is listed as too few.** `brief.read.here.all`

> Here that covers reported crime and calls.

Not needed yet.

**The last line at the foot of a brief, when all of the zip is inside San Antonio.** `brief.read.covers.whole`

> These are San Antonio Police figures only.

Not needed yet.

**Part of the zip is in one other city, and none is outside any city.** `brief.read.covers.city`

> These are San Antonio Police figures only. Part of {zip} is {cities}, which has its own police department, so nothing there is counted.

Not needed yet.

**Part of the zip is in two or more other cities, and none is outside any city.** `brief.read.covers.cities`

> These are San Antonio Police figures only. Part of {zip} is {cities}, which have their own police departments, so nothing there is counted.

78213, as measured on November 26, 2026: These are San Antonio Police figures only. Part of 78213 is Castle Hills and Balcones Heights, which have their own police departments, so nothing there is counted.

**Part of the zip is outside any city, and none is in another city.** `brief.read.covers.outside`

> These are San Antonio Police figures only. Part of {zip} is land outside any city, which San Antonio police do not cover, so nothing there is counted.

Not needed yet.

**Part of the zip is in one other city, and part is outside any city.** `brief.read.covers.city_outside`

> These are San Antonio Police figures only. {cities} has its own police department, and San Antonio police do not cover land outside the city, so neither is counted.

78239, as measured on November 26, 2026: These are San Antonio Police figures only. Windcrest has its own police department, and San Antonio police do not cover land outside the city, so neither is counted.

**Part of the zip is in two or more other cities, and part is outside any city.** `brief.read.covers.cities_outside`

> These are San Antonio Police figures only. {cities} have their own police departments, and San Antonio police do not cover land outside the city, so none of it is counted.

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

**No offense in any of the 12 months of the usual range: "usually none", never a range of 0 to 0.** `small.range.none`

> This zip usually has none, but counts this small swing too much to judge.

78279, October 2026: This zip usually has none, but counts this small swing too much to judge.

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

**Always, after the lines above.** `small.calls.only`

> So crime here is called out only when a change is more than luck could explain.

78288, October 2026: So crime here is called out only when a change is more than luck could explain.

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

## Methods page: the lines with a figure in them

**Where the numbers come from: the offenses file and how many offenses it holds.** `methods.data.offenses`

> The city's SAPD Offenses file. One row is one offense listed in a police report. It holds {offenses} offenses since {first}.

October 2026: The city's SAPD Offenses file. One row is one offense listed in a police report. It holds 559,843 offenses since January 2023.

**The same for the calls file, in millions.** `methods.data.calls`

> The city's SAPD Calls for Service file. One row is one call. It holds {calls} million calls since {first}.

October 2026: The city's SAPD Calls for Service file. One row is one call. It holds 6.58 million calls since January 2023.

**What is counted: zip codes only, with the share of calls that list no zip.** `methods.counted.zip`

> The zip code is the only location in the city's files. There are no addresses on this site, and nothing about any person. About {no_zip} in 100 calls list no zip, and count only toward the city total.

October 2026: The zip code is the only location in the city's files. There are no addresses on this site, and nothing about any person. About 3 in 100 calls list no zip, and count only toward the city total.

**How a month is judged: one month outside the range, and how many zips land there by chance. That is 2 months in 13 of the zips judged.** `methods.judged.outside`

> Outside the range this month, but not by a wide margin two months running. It is not flagged. About {by_chance} of {judged} zips land here every month by chance.

October 2026: Outside the range this month, but not by a wide margin two months running. It is not flagged. About 8 of 51 zips land here every month by chance.

**Too few to judge, with the site's line of 30 and the chance check's 1 in 1,000.** `methods.judged.few`

> The zip averages fewer than {minimum} a month of that measure, and luck alone swings a count that small. It is called out only when luck would put the month that far out less than 1 time in {chance}. Otherwise the brief shows the total and the usual range, with no label.

October 2026: The zip averages fewer than 30 a month of that measure, and luck alone swings a count that small. It is called out only when luck would put the month that far out less than 1 time in 1,000. Otherwise the brief shows the total and the usual range, with no label.

**The heading over the two worked examples, with the month of the newest edition.** `methods.judged.examples`

> Two examples from {month}

October 2026: Two examples from October

**The same heading in a month that has one example: no flagged zip, or no zip a month outside its range and past its flag line.** `methods.judged.one_example`

> One example from {month}

March 2026: One example from March

**Under "Why two months": how often luck alone flags one of the zips judged, 150 divided by their number.** `methods.judged.why`

> One month outside the range happens often by chance. Two in a row rarely does: about one zip every {months} months.

October 2026: One month outside the range happens often by chance. Two in a row rarely does: about one zip every three months.

**The fine print: a change is a percent only from the site's line of 30, and a zip with no percent is not compared with the city.** `methods.judged.percent`

> A change is given as a percent only when the earlier count was {line} or more. From fewer, a few reports would swing it, so the earlier count is given instead. The change is then not compared with the city's, because there is no percent to set beside it.

October 2026: A change is given as a percent only when the earlier count was 30 or more. From fewer, a few reports would swing it, so the earlier count is given instead. The change is then not compared with the city's, because there is no percent to set beside it.

**The fine print: how many zips the front page counts, and how many things a page calls out.** `methods.judged.front`

> The front page counts only the zips judged on reported crime, {judged} today. Any page calls out at most {callouts} things.

October 2026: The front page counts only the zips judged on reported crime, 51 today. Any page calls out at most three things.

**The fine print: the first month on file, and the first month that can be judged.** `methods.judged.dates`

> Every page gives the last day its records cover and the day they were pulled. The city's files start in {first}, so {first_judged} is the first month that can be judged.

October 2026: Every page gives the last day its records cover and the day they were pulled. The city's files start in January 2023, so February 2024 is the first month that can be judged.

**On an example's bar: the flag line, two standard deviations from the average on the side the month fell.** `methods.example.line`

> Flag line, {line}

78212, April 2026: Flag line, 9.9

**On an example's bar: the usual range, per day.** `methods.example.usual`

> Usual range, {low} to {high}

78212, April 2026: Usual range, 8.0 to 9.8

**Under an example's bar, when its two months sit close together: both in one label.** `methods.example.both`

> {last_month} {last}, {month} {this}

78212, April 2026: Mar 9.6, Apr 10.6

**Under an example's bar, when its two months sit apart: one label under each.** `methods.example.one`

> {month} {rate}

78212, April 2026: Mar 9.6

**Under the example of a zip that is unusually low.** `methods.example.low`

> The 12 months before {last_month} ran from {low} to {high} offenses a day and averaged {average}. Two standard deviations below that average is {line}. {last_month} came in at {last} a day and {month} at {this}. Both are past the line, so the zip is flagged.

78216, October 2026: The 12 months before September ran from 14.3 to 18.8 offenses a day and averaged 16.5. Two standard deviations below that average is 14.0. September came in at 12.9 a day and October at 13.3. Both are past the line, so the zip is flagged.

**Under the example of a zip one month below its range and past the flag line, after a month inside it.** `methods.example.below`

> {month}'s {this} offenses a day is below the usual range of {low} to {high}, and past the flag line of {line}. {last_month}, at {last}, was inside the range. That makes one month, not two, so it is not flagged.

78227, October 2026: October's 10.0 offenses a day is below the usual range of 10.5 to 13.6, and past the flag line of 10.6. September, at 11.2, was inside the range. That makes one month, not two, so it is not flagged.

**Under the example of a zip that is unusually high.** `methods.example.high`

> The 12 months before {last_month} ran from {low} to {high} offenses a day and averaged {average}. Two standard deviations above that average is {line}. {last_month} came in at {last} a day and {month} at {this}. Both are past the line, so the zip is flagged.

78225, April 2026: The 12 months before March ran from 1.96 to 2.52 offenses a day and averaged 2.17. Two standard deviations above that average is 2.49. March came in at 2.55 a day and April at 2.77. Both are past the line, so the zip is flagged.

**Under the example of a zip one month above its range and past the flag line, after a month inside it.** `methods.example.above`

> {month}'s {this} offenses a day is above the usual range of {low} to {high}, and past the flag line of {line}. {last_month}, at {last}, was inside the range. That makes one month, not two, so it is not flagged.

78212, April 2026: April's 10.6 offenses a day is above the usual range of 8.0 to 9.8, and past the flag line of 9.9. March, at 9.6, was inside the range. That makes one month, not two, so it is not flagged.

**Wait times: the calls that cannot be timed, as shares of the city's non-emergency calls over 12 months, and the two minimums.** `methods.waits.left`

> Calls with no recorded arrival, about 1 in {no_arrival}, cannot be timed. Waits under four seconds, about {by_officer} in 10, are calls an officer started, and the city leaves those out too. Every brief says how many calls were timed. Waits appear once a zip has {needed} timed calls in the last 12 months, and for an hour of the day once it has {hourly}.

October 2026: Calls with no recorded arrival, about 1 in 4, cannot be timed. Waits under four seconds, about 3 in 10, are calls an officer started, and the city leaves those out too. Every brief says how many calls were timed. Waits appear once a zip has 100 timed calls in the last 12 months, and for an hour of the day once it has 50.

**How calls end: the minimum for a kind to have a row of its own.** `methods.outcomes.rows`

> Each kind with at least {least} calls has its own row, and the smaller kinds are added together. Kinds that officers mostly start themselves, such as traffic stops, are listed apart.

October 2026: Each kind with at least 50 calls has its own row, and the smaller kinds are added together. Kinds that officers mostly start themselves, such as traffic stops, are listed apart.

**What is not covered: how many other cities hold part of a zip judged on reported crime.** `methods.notcovered.cities`

> {Count} other cities touch these zips, and their police records are not in the city's files.

October 2026: Sixteen other cities touch these zips, and their police records are not in the city's files.

**Those cities, by name.** `methods.notcovered.names`

> {names}.

October 2026: Alamo Heights, Balcones Heights, Castle Hills, China Grove, Elmendorf, Helotes, Hill Country Village, Hollywood Park, Kirby, Leon Valley, Live Oak, Olmos Park, Shavano Park, Terrell Hills, Universal City and Windcrest.

**How many of the zips judged on reported crime include land outside San Antonio.** `methods.notcovered.zips`

> Of the {judged} zips judged on reported crime, {partly} include land outside San Antonio. Each of those briefs says so, and its map marks the part left out.

October 2026: Of the 51 zips judged on reported crime, 30 include land outside San Antonio. Each of those briefs says so, and its map marks the part left out.

## Questions page: the answers with a figure or a zip in them

**Answer 4, on what the terms mean: how many zips land outside their range in a month by chance, spelled out.** `questions.range`

> A zip's usual range is the lowest and highest count from its own past year. A zip is unusually high or unusually low when it is outside that range two months running, by a wide margin both times. One month outside is called above or below its usual range and is not flagged, because about {zips} zips land there every month by chance. The methods page has the exact rule.

October 2026: A zip's usual range is the lowest and highest count from its own past year. A zip is unusually high or unusually low when it is outside that range two months running, by a wide margin both times. One month outside is called above or below its usual range and is not flagged, because about eight zips land there every month by chance. The methods page has the exact rule.

**Answer 5, on too few to judge and on zips that reach into other cities: the site's line of 30, and two of those cities.** `questions.few`

> Every zip where San Antonio police have recorded offenses has a brief, except {without} that have no area on the Census's maps. Those are in the list of every zip. Where a zip averages fewer than {minimum} offenses a month, its crime figures are marked too few to judge, because luck alone swings a small count a long way. Such a zip is called out only when a change is more than luck could explain. Many zips also reach into other cities, such as {first} or {second}, which have their own police. Only the San Antonio part is counted, and each brief's map shows what is left out.

October 2026: Every zip where San Antonio police have recorded offenses has a brief, except 6 that have no area on the Census's maps. Those are in the list of every zip. Where a zip averages fewer than 30 offenses a month, its crime figures are marked too few to judge, because luck alone swings a small count a long way. Such a zip is called out only when a change is more than luck could explain. Many zips also reach into other cities, such as Castle Hills or Alamo Heights, which have their own police. Only the San Antonio part is counted, and each brief's map shows what is left out.

**The link under answer 5: a zip with a brief whose reported crime is too few to judge.** `questions.few_link`

> See an example: {zip}

October 2026: See an example: 78239

**The link under answer 7: a zip the month flags, which has a receipt.** `questions.check_link`

> See a receipt: {zip}

October 2026: See a receipt: 78216

## Every page: the dates line

**On every page.** `dates.records`

> Records through {last_day}, as pulled from the city's files on {pulled}.

October 2026: Records through October 31, 2026, as pulled from the city's files on November 25, 2026.

**On every page, after the line above.** `dates.changes`

> If the city later changes a number shown here, the corrections log says so.

October 2026: If the city later changes a number shown here, the corrections log says so.

**Under each button that opens the city's records, on a brief and a receipt, and once at the top of the list of every zip.** `dates.today`

> The city shows its records as they are today. This page counts them as they were on {pulled}, so the two counts can differ.

October 2026: The city shows its records as they are today. This page counts them as they were on November 25, 2026, so the two counts can differ.

## A shared link's preview card: its title

**The title of the card a shared link to a brief shows: the zip's reported crime that month.** `card.title.brief`

> {zip} in {month}: {counted}, {reading}

78288, October 2026: 78288 in October 2026: 3 offenses reported, too few to judge

**The title of the card a shared link to a receipt shows: what was flagged. The whole city's names the city.** `card.title.receipt`

> {who}: {counted} in {month}, {reading}

78240, October 2026: 78240: 247 offenses reported in October 2026, below its usual 269 to 334 for a second month

**The title of the card a shared link to a month's front page shows: the month, then the page's headline.** `card.title.front`

> {month}: {headline}

October 2026: October 2026: 48 of 51 zip codes had a normal October. Three didn't.

## Building blocks

Parts that the sentences above are filled with.

- `dates.day`: {month} {day}, {year}
- `dates.month`: {month} {year}
- `dates.month_short`: {month} {year}
- `dates.span_year`: {first_month} {first_day} to {last_month} {last_day}, {year}
- `dates.span`: {first} to {last}
- `change.down`: down {percent}% from last {month}
- `change.up`: up {percent}% from last {month}
- `change.level`: level with last {month}
- `change.from.down`: down from {count} last {month}
- `change.from.up`: up from {count} last {month}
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
- `usual.range`: usual {low} to {high}
- `usual.flat`: usually {low}
- `usual.none`: usually none
- `front.map.alt_high`: Unusually high: {zips}.
- `front.map.alt_low`: Unusually low: {zips}.
- `front.zip.list`: the list of every zip
- `brief.kinds.flagged.one_high`: One was unusually high: {items}.
- `brief.kinds.flagged.one_low`: One was unusually low: {items}.
- `brief.kinds.flagged.many_high`: {Flagged} were unusually high: {items}.
- `brief.kinds.flagged.many_low`: {Flagged} were unusually low: {items}.
- `brief.kinds.flagged.many_mixed`: {Flagged} were unusually high or low: {items}.
- `brief.kinds.flagged.more_high`: {Flagged} were unusually high. The three furthest out of them: {items}.
- `brief.kinds.flagged.more_low`: {Flagged} were unusually low. The three furthest out of them: {items}.
- `brief.kinds.flagged.more_mixed`: {Flagged} were unusually high or low. The three furthest out of them: {items}.
- `brief.kinds.rest.one`: The furthest out of the rest: {items}.
- `brief.kinds.rest.two`: The two furthest out of the rest: {items}.
- `brief.kinds.item.above`: {counted}, above the usual {low} to {high}
- `brief.kinds.item.below`: {counted}, below the usual {low} to {high}
- `brief.kinds.item.high`: {counted}, unusually high, a second month above the usual {low} to {high}
- `brief.kinds.item.low`: {counted}, unusually low, a second month below the usual {low} to {high}
- `brief.kinds.item.flat.above`: {counted}, above the usual {low}
- `brief.kinds.item.flat.below`: {counted}, below the usual {low}
- `brief.kinds.item.flat.high`: {counted}, unusually high, a second month above the usual {low}
- `brief.kinds.item.flat.low`: {counted}, unusually low, a second month below the usual {low}
- `brief.kinds.item.none.above`: {counted}, where there are usually none
- `brief.kinds.item.none.high`: {counted}, unusually high, a second month where there are usually none
- `brief.kinds.item.told.high`: {counted}, a second month above the usual {low} to {high}
- `brief.kinds.item.told.low`: {counted}, a second month below the usual {low} to {high}
- `brief.kinds.item.told.flat.high`: {counted}, a second month above the usual {low}
- `brief.kinds.item.told.flat.low`: {counted}, a second month below the usual {low}
- `brief.kinds.item.told.none.high`: {counted}, a second month where there are usually none
- `brief.kinds.counted.one`: {count} {name} call
- `brief.kinds.counted.many`: {count} {name} calls
- `brief.reported.offenses.one`: 1 offense
- `brief.reported.offenses.other`: {count} offenses
- `brief.types.down`: down {percent}%
- `brief.types.up`: up {percent}%
- `brief.types.level`: level
- `brief.types.before`: {count} the year before
- `brief.types.none_before`: none the year before
- `brief.chart.calls.one`: 1 call
- `brief.chart.calls.other`: {count} calls
- `brief.city.seconds.one`: 1 second
- `brief.city.seconds.other`: {count} seconds
- `brief.city.minutes.one`: one minute
- `brief.city.minutes.other`: {count} minutes
- `brief.map.rest.outside`: land outside any city
- `brief.map.rest.city`: {cities}, which has its own police
- `brief.map.rest.cities`: {cities}, which have their own police
- `brief.map.rest.and_outside`: {cities}, and land outside any city
- `brief.text.title`: SA Zips brief · zip {zip} · {month}
- `brief.text.where`: Where the figures stop: {inside}
- `brief.text.crime`: Reported crime in {month}: {offenses}. Usual range {low} to {high}. {status}.
- `brief.text.crime_none`: Reported crime in {month}: {offenses}. Usually none. {status}.
- `brief.text.types`: Offenses by type over the last 12 months, with the 12 months before in brackets: {items}.
- `brief.text.types_alone`: Offenses by type over the last 12 months: {items}.
- `brief.text.type`: {name} {now} ({before})
- `brief.text.type_alone`: {name} {now}
- `brief.text.years`: January through {month}, by year: {items}.
- `brief.text.years_january`: January, by year: {items}.
- `brief.text.year`: {year} {count}
- `brief.text.calls`: Police calls in {month}: {count}. Usual range {low} to {high}. {status}.
- `brief.text.kinds`: Kinds of call in {month}, each against its own usual range.
- `brief.text.part`: {heading}: {items}.
- `brief.text.kind`: {name} {count} ({usual})
- `brief.text.kind_out`: {name} {count} ({usual}, {status})
- `brief.text.kind_flagged`: {name} {count} ({usual}, {status}; how we know: {address})
- `brief.text.waits`: Waits over the last 12 months, non-emergency: half within {half} minutes, 3 in 4 within {three}, 9 in 10 within {nine}, from {timed} timed calls.
- `brief.text.waits_few`: Waits over the last 12 months, non-emergency: {timed} timed calls, too few to give a typical wait.
- `brief.text.emergency`: Emergency: a typical {minutes} minutes, from {timed} timed calls.
- `brief.text.emergency_few`: Emergency: {timed} timed calls, too few to give a typical wait.
- `brief.text.ended`: How calls ended over the last 12 months, by kind, as calls and the share with a report written: {items}.
- `brief.text.ended_officers`: Started by officers: {items}.
- `brief.text.ended_item`: {name} {count}, {percent}%
- `brief.text.ended_smaller`: {name}, together: {count} calls, {percent}%.
- `brief.text.city`: Compared with the city. Calls against last {month}: {here} here, {city} citywide. Calls over 12 months: {here_year} here, {city_year} citywide. Typical non-emergency wait: {wait} here, {city_wait} citywide.
- `brief.text.mind`: Keep in mind: {lines}
- `brief.text.source`: SAPD Calls for Service and SAPD Offenses, Open Data SA, City of San Antonio. License CC BY. {records}
- `brief.text.address`: This brief: {address}
- `brief.text.receipt`: How we know: {address}
- `data.cite.brief`: SA Zips, zip {zip}, {month}, {address}. Data: SAPD Offenses and SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY.
- `data.cite.front`: SA Zips, {month}, {address}. Data: SAPD Offenses, Open Data SA, City of San Antonio, CC BY.
- `data.cite.zips`: SA Zips, every zip, {month}, {address}. Data: SAPD Offenses, Open Data SA, City of San Antonio, CC BY.
- `data.cite.methods`: SA Zips, methods, {month}, {address}. Data: SAPD Offenses and SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY.
- `data.cite.questions`: SA Zips, questions and answers, {month}, {address}. Data: SAPD Offenses and SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY.
- `data.cite.about`: SA Zips, About, {month}, {address}.
- `data.cite.corrections`: SA Zips, corrections log, {month}, {address}. Data: SAPD Offenses and SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY.
- `data.cite.receipt.zip`: SA Zips, zip {zip}, reported crime, {month}, {address}. Data: SAPD Offenses, Open Data SA, City of San Antonio, CC BY.
- `data.cite.receipt.calls`: SA Zips, zip {zip}, police calls, {month}, {address}. Data: SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY.
- `data.cite.receipt.kind`: SA Zips, zip {zip}, police calls, {kind}, {month}, {address}. Data: SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY.
- `data.cite.receipt.city`: SA Zips, the whole city, reported crime, {month}, {address}. Data: SAPD Offenses, Open Data SA, City of San Antonio, CC BY.
- `receipt.count.one`: 1 offense
- `receipt.count.other`: {count} offenses
- `receipt.types.named.one`: {said}
- `receipt.types.named.plural`: {said}
- `receipt.types.named.feminine`: {said}
- `receipt.types.named.feminine_plural`: {said}
- `receipt.calls.count.one`: 1 call
- `receipt.calls.count.other`: {count} calls
- `receipt.calls.text.title`: SA Zips receipt · police calls · zip {zip} · {month}
- `receipt.calls.text.months`: The 12 months before, in calls a day: {items}.
- `receipt.calls.text.types`: By kind in {month}: {items}.
- `receipt.calls.text.officers`: Started by officers: {items}.
- `receipt.calls.text.rule`: The rule: a zip is unusually high or unusually low when this month and last month are both outside its usual range, on the same side, and each is at least two standard deviations from the 12-month average. The usual range is the lowest and highest of the 12 months before last month, counted per day. A zip, or a kind of call within it, that averages under 30 a month must also clear a chance check: a month counts as outside only when luck alone would put it that far out fewer than 1 time in 1,000.
- `receipt.city.text.title`: SA Zips receipt · the whole city · {month}
- `receipt.city.text.rule`: The rule: the city's total is unusually high or unusually low when this month and last month are both outside its usual range, on the same side, and each is at least two standard deviations from the 12-month average. The usual range is the lowest and highest of the 12 months before last month, counted per day. A type of offense that averages under 30 a month must also clear a chance check: a month counts as outside only when luck alone would put it that far out fewer than 1 time in 1,000.
- `receipt.city.text.ranking`: This is not a ranking. The city is compared only with its own past.
- `receipt.kind.text.title`: SA Zips receipt · police calls · {kind} · zip {zip} · {month}
- `receipt.kind.text.rule`: The rule: a kind of call in a zip is unusually high or unusually low when this month and last month are both outside its usual range, on the same side, and each is at least two standard deviations from the 12-month average. The usual range is the lowest and highest of the 12 months before last month, counted per day. A kind that averages under 30 a month must also clear a chance check: a month counts as outside only when luck alone would put it that far out fewer than 1 time in 1,000.
- `receipt.text.title`: SA Zips receipt · zip {zip} · {month}
- `receipt.text.status`: Finding: {status}.
- `receipt.text.rule`: The rule: a zip is unusually high or unusually low when this month and last month are both outside its usual range, on the same side, and each is at least two standard deviations from the 12-month average. The usual range is the lowest and highest of the 12 months before last month, counted per day. A zip, or a type within it, that averages under 30 a month must also clear a chance check: a month counts as outside only when luck alone would put it that far out fewer than 1 time in 1,000.
- `receipt.text.months`: The 12 months before, in offenses a day: {items}.
- `receipt.text.month`: {month} {rate}
- `receipt.text.types`: By type in {month}: {items}.
- `receipt.text.type`: {name} {count} ({usual})
- `receipt.text.mind`: Keep in mind: {lines}
- `receipt.text.ranking`: This is not a ranking. Each zip is compared only with its own past.
- `receipt.text.address`: This receipt: {address}
- `places.78216`: 78216 holds the airport and a large mall, so its counts reflect visitors as much as residents.
- `look.who.saffe`: SAFFE officers, {a} substation
- `areas.one`: {a} patrol area
- `areas.two`: {a} and {b} patrol areas
- `areas.names.CENTRAL`: Central
- `areas.names.DOWNTOWN`: Downtown
- `areas.names.EAST`: East
- `areas.names.NORTH`: North
- `areas.names.PRUE`: Northwest
- `areas.names.SOUTH`: South
- `areas.names.WEST`: West
- `card.picture`: {name}. {tagline}.
- `card.title.city`: San Antonio
- `card.counted.none`: no offenses reported
- `card.counted.one`: 1 offense reported
- `card.counted.other`: {count} offenses reported
- `card.counted.call`: 1 police call
- `card.counted.calls`: {count} police calls
- `card.reading.inside`: inside its usual {low} to {high}
- `card.reading.above`: above its usual {low} to {high}
- `card.reading.below`: below its usual {low} to {high}
- `card.reading.high`: above its usual {low} to {high} for a second month
- `card.reading.low`: below its usual {low} to {high} for a second month
- `card.reading.few`: too few to judge
- `card.reading.flat.above`: above its usual {low}
- `card.reading.flat.below`: below its usual {low}
- `card.reading.flat.high`: above its usual {low} for a second month
- `card.reading.flat.low`: below its usual {low} for a second month
- `card.reading.none.above`: where there are usually none
- `card.reading.none.high`: a second month where there are usually none

- Fixed text: 416 labels, headings and footer lines that do not change with the figures. They are under `ui` in the strings file.
- Plain names for the city's offense groups, so far: Theft for Larceny/Theft Offenses; Assault for Assault Offenses; Vandalism for Destruction/Damage/Vandalism of Property; Vehicle theft for Motor Vehicle Theft; Fraud for Fraud Offenses; Drugs for Drug/Narcotics Offenses; Burglary for Breaking & Entering; Forcible sex offenses for Sex Offenses, Forcible; Weapons violations for Weapon Law Violations; Robbery for Robbery; Forgery and counterfeiting for Counterfeiting/Forgery; Pornography or obscene material for Pornography/Obscene Material; Stolen property for Stolen Property Offenses; Embezzlement for Embezzlement; Extortion or blackmail for Extortion/Blackmail; Animal cruelty for Animal Cruelty; Homicide for Homicide Offenses; Kidnapping or abduction for Kidnapping/Abduction; Arson for Arson; Prostitution for Prostitution Offenses; Human trafficking for Human Trafficking; Bribery for Bribery; Gambling for Gambling Offenses; Nonforcible sex offenses for Sex Offenses, Nonforcible.
- Plain names for 142 of the city's kinds of call, so far: 911 hang-up for 911 Hang Up; Alarm for ALARMS; Checkpoint alarm for ALARMS CHECKPOINT; Fire alarm for ALARMS FIRE; Arson response for ARSON RESPONSE; Assist EMS for ASSIST EMS; Assist law enforcement for ASSIST LEO; Assist an outside agency for ASSIST OUTSIDE AGENCY; Abandoned vehicle for Abandoned Vehicle; Major crash for Accident Major; Minor crash for Accident Minor; Crash on private property for Accident Private Property; Animal bite for Animal Bite; Animal bite in progress for Animal Bite in Progress; Animal related for Animal Related; Assault for Assault; Assault in progress for Assault In Progress; Assist the public for Assist the Public; Automatic crash alert for Automatic Crash Alert; Burglary for Burglary; Burglary in progress for Burglary (In Progress); Burglar alarm for Burglary Alarm; Vehicle break-in for Burglary Vehicle; Vehicle break-in in progress for Burglary Vehicle In Progress; C-ordinance violation for C-Ordinance Viol; Crisis Response Team follow-up for CRT Follow Up; Child locked in a vehicle for Child Locked in Vehicle; Crime plan, high visibility for Crime Plan - High Visibility; Crime plan, proactive for Crime Plan - Proactive; Criminal mischief for Criminal Mischief; Criminal mischief in progress for Criminal Mischief In Progres; Stabbing or cutting for Cutting; Stabbing or cutting in progress for Cutting In Progress; Death for DOA; DWI for DWI; Disturbance for Disturbance; Disturbance with a gun for Disturbance (Gun Involved); Disturbance with a knife for Disturbance (Knife Involved); Barking dog for Disturbance Barking Dog; Family disturbance for Disturbance Family; Family disturbance with a gun for Disturbance Family Gun Inv; Family disturbance with a knife for Disturbance Family Knife Inv; Fireworks for Disturbance Fireworks; Loud music for Disturbance Loud Music; Neighbor disturbance for Disturbance Neighbor; Neighbor disturbance with a gun for Disturbance Neighbor Gun Inv; Neighbor disturbance with a knife for Disturbance Neighbor Knife In; Drowning for Drowning; Drunk person for Drunk; Family violence for Family Violence; Family violence with a gun for Family Violence Gun Inv; Family violence with a knife for Family Violence Knife Inv; Fight for Fight; Fight with a gun for Fight Gun Involved; Fight with a knife for Fight Knife Involved; Fire for Fire; Grass fire for Fire Only-Grass; Forgery for Forgery; Forgery in progress for Forgery In Progress; Graffiti in progress for Graffiti In Progress; High water for High Water; High-water rescue for High Water Rescue; Holdup alarm in progress for Holdup Alarm In Progress; Homeless camp for Homeless Camp; Homeless related for Homeless Related; Homeless welfare check for Homeless Welfare Check; Identity theft for ID Theft; Perimeter inspection for INSPECTION PERIMETER; Random ID inspection for INSPECTION RANDOM ID; Information for Information; Injured or sick person for Injured/Sick Person; Internet predator for Internet Predator; K-9 sweep for K9 SWEEP; Lewd conduct for Lewd Conduct; Liquor law violation for Liquor Law Violation; Mental health disturbance for Mental Health Disturbance; Mental health, in progress for Mental Health In Progress; Mental health, routine for Mental Health Routine; Miscellaneous for Miscellaneous; Missing person, endangered for Missing Person - Endangered; Missing person or runaway for Missing Person/Runaway; Move to another location for Move to Another Location; Drugs for Narcotic Laws; Officer in trouble in progress for Officer In Trouble In Progres; On-site activity for On Site Activity; Ordinance violation for Ordinance Violation; Overdose for Overdose; Overdose in progress for Overdose In Progress; Parking inspection for PARKING INSPECTION; Panhandling for Panhandler; Patrol-by for Patrol By; Prisoner transport for Prisoner Transport; Found property for Property Found; Lost property for Property Lost; Prowler for Prowler; Rape for Rape; Rape in progress for Rape In Progress; Recovered stolen property for Recovered Stolen Property; Robbery for Robbery; Robbery in progress for Robbery In Progress; Robbery of a person for Robbery of Individual; Robbery of a person in progress for Robbery of Individual Progres; SAPD emergency call for SAPD Call - Emerg; SAPD non-emergency call for SAPD Call - NonEmerg; Security breach for SECURITY BREACH; Security violation for SECURITY VIOLATION; SWAT for SWAT; Sexual offense against a child for Sexual Offense-Child; Shooting for Shooting; Shooting in progress for Shooting In Progress; Shoplifting for Shoplifting; Shoplifting in progress for Shoplifting In Progress; Shots fired or heard for Shot Fired/Heard; Shots fired, just occurred for Shots Fired Just Occurred; Suicide for Suicide; Suicide in progress for Suicide In Progress; Suspicious person for Suspicious Person; Suspicious person with a gun for Suspicious Person with Gun; Suspicious person with a knife for Suspicious Person with Knife; Suspicious vehicle for Suspicious Vehicle; Suspicious vehicle with a gun for Suspicious Vehicle with Gun; Terminal inspection for TERMINAL INSPECTION; Theft for Theft; Theft in progress for Theft In Progress; Stolen vehicle for Theft of Vehicle; Vehicle theft in progress for Theft of Vehicle In Progress; Bomb threat with a device for Threat - Bomb with Device; Threats for Threats; Bomb threat for Threats Bomb; Bomb threat in progress for Threats Bomb In Progress; Traffic related for Traffic Related; Traffic stop for Traffic Stop; Traffic violation for Traffic Violation; Vice for Vice; Sex offender registration violation for Violation Sex Off Reg; Protective order violation for Violation of Protective Order; Visitation violation for Visitation Violation; Weather related for WEATHER RELATED; Wanted person for Wanted Person; Weapons for Weapons; Welfare check for Welfare Check; Wrong-way driver for Wrong Way Driver.
- On file and out of use, 7 names whose reading SAPD has not confirmed. The site shows the city's own name for each: AOA INSPECTION, not Air operations area inspection; Accident Major Officer, not Major crash involving an officer; Accident Minor Officer, not Minor crash involving an officer; Disturbance Child Protect Serv, not Disturbance, Child Protective Services; Holdup Alarm Res In Progress, not Home holdup alarm in progress; INSPECTION PRIM GATE, not Primary gate inspection; Officer EMS In Trouble in Pro, not Officer or EMS in trouble in progress.
- Numbers as words: zero, one, two, three, four, five, six, seven, eight, nine, ten.
- Months: January, February, March, April, May, June, July, August, September, October, November, December.
- Hours: 12 am, 1 am, 2 am, 3 am, 4 am, 5 am, 6 am, 7 am, 8 am, 9 am, 10 am, 11 am, 12 pm, 1 pm, 2 pm, 3 pm, 4 pm, 5 pm, 6 pm, 7 pm, 8 pm, 9 pm, 10 pm, 11 pm.
