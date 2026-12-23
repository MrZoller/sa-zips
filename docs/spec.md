# SA Zips: product spec (draft)

Chris Zoller. First drafted November 24, 2026. Exported from the planning doc on November 25, 2026.

## Summary

SA Zips is a mobile-first website that turns San Antonio's public police data into a plain-language monthly brief for every zip code. A citywide front page says which zips had an unusual month and which were normal. The city already publishes the data and a dashboard; SA Zips adds judgment: a verdict first, with the proof one tap away.

This draft records what was decided in a design session on November 24, 2026. Every screen of the first version is mocked up with real 2026 figures, starting with the [front page, zip brief and receipt](../design/README.md). Nothing is built yet, and the open questions at the end must be settled first.

## Purpose and principles

The site is for residents who want to know what is going on where they live without learning a dashboard.

- **Verdict first, chart second.** Each section opens with a plain answer such as "Normal month". The chart is evidence.
- **One published rule for "unusual".** Every zip and every month gets the same test. Nothing is hand-picked.
- **Say "normal" when it is.** Most months are. Saying so is what makes a flag mean something.
- **Good news counts.** A drop gets the same prominence as a spike.
- **Each zip is judged against its own past,** never against other zips.
- **Human-scale wording.** "1 in 10 waited over an hour", not "90th percentile 67:52".
- **Few callouts.** At most three per page, ordered by how surprising and how large they are.
- **Every limit has a reason.** Where a page leaves something out, folds it away or adds it into a total, the spec says why: too few to judge, no room on a phone, or not what the section is about. A limit with no reason is removed. Room on a phone justifies a fold and never a cut: what is folded is one tap away, and is in the printed page and the text copy. Decided November 26, 2026. The limits are listed under Rules and definitions.
- **Three controls only:** where, when and compare. No filters or settings.
- **Every claim has a receipt:** its numbers, rule, source and date, one tap away.

## Non-goals

The site will not rank places, track people or show anything live.

- No ranking of zips as safest or most dangerous, and no sortable table of zip totals.
- No address-level or incident-level maps. Zip code is the finest grain.
- No real-time feed. The data is monthly.
- Nothing about individuals. The arrests file carries an anonymized person ID; use counts only.
- No accounts, custom dashboards or user-built queries in the first version.
- No official look. The site is independent of the City of San Antonio and SAPD, and says so.

## Data sources

All police data comes from the city's Open Data SA portal under a Creative Commons Attribution license, through a query service that supports filters and SQL.

| Source | Coverage as of November 24, 2026 | Used for |
| --- | --- | --- |
| [SAPD Calls for Service](https://data.sanantonio.gov/dataset/sapd-calls-for-service) | 6.58 million calls, January 2023 to October 2026 | Waits, call types, how calls end |
| [SAPD Offenses](https://data.sanantonio.gov/dataset/sapd-offenses) | 559,843 offenses in 512,214 reports, January 2023 to October 2026 | Reported crime and front-page flags |
| [SAPD Arrests](https://data.sanantonio.gov/dataset/sapd-arrests) | 212,738 rows in 136,158 arrest reports, January 2023 to October 2026 | Later: counts only |
| Fire Department Calls for Service | 1.21 million calls, January 2024 to October 2026 | Later: fire and EMS waits |
| 311 Service Calls | 516,000 requests, a rolling 12 months only | Later: city service response |
| City map layers | Service areas, council districts, neighboring cities, public safety facilities | Groupings and flags |
| Census zip-area boundaries | Shapes for 51 zips, pulled for the mockup map | The map |
| Census population by zip area | 2020 counts for the 51 zips, pulled | Per-resident rates |

Fields in use:

- **Calls:** incident number, response date and time, priority, problem, service area, emergency or non-emergency type, response seconds, weekday, disposition group, disposition type, postal code.
- **Offenses:** report ID, report date, NIBRS code name, NIBRS group, crime against (person, property or society), service area, zip code.
- **Arrests:** report ID, report date, anonymized person ID, offense, severity, service area, zip code.

The city posts whole months and states no schedule. On November 25, 2026 both files ended on October 31 and neither held a November record. The calls file was last modified on November 4. The offenses file's last-modified stamp moves every day, but between November 24 and 25 none of its 2,880 zip-month counts changed, and every row in it carries one date, November 1, 2026. So the stamp is not evidence of a change, and how much the city revises months it has already posted is not yet measured. A daily watch, described under How it runs, records both. The city's own [Police Response Dashboard](https://www.sa.gov/Directory/Departments/SAPD/Transparency-Open-Data/Police-Response-Dashboard) is built on the same files.

## Data quirks

Each quirk below changed a number or a claim during exploration, so each needs a rule in the build.

| Quirk | Handling |
| --- | --- |
| Zip is the only location on a record | Every grouping is a set of whole zips |
| 77 zip codes appear in calls, and 61 have 5,000 or more. The offenses file has 67. Together the two files name 79 | Every zip gets a brief. A measure with too few records is marked too few to judge |
| Twelve zips appear in calls and not in offenses. Four of them average 150 to 560 calls a month (78023, 78073, 78109 and 78112). Three belong to cities far from San Antonio (78404, 78681 and 78758), with 305 calls among them | Settled December 22, 2026: a zip with only calls gets no page. The city says the four belong to Helotes, Von Ormy, Converse and Elmendorf, that it may take a call there, and that an offense there is probably taken by that city's own agency and is not in its data (Trust and corrections, "The city's answer"). Until then this read: open question, and their offenses may sit in the "Out of Jurisdiction" bucket, which holds 5,268 |
| 210,931 calls (3.2%) list no zip | Count them in city totals, not in any zip |
| An "Out of Jurisdiction" bucket sits in the zip field | Exclude it from zip counts. It was once miscounted as a zip |
| One report can list several offenses | Count offenses, which matches the city's totals. Say "offenses", not "reports" |
| A call is not a crime | Keep calls and offenses in separate sections and wording |
| About half of all calls have no usable response time. In the last 12 months 24% had no arrival recorded and 29% were started by an officer. The share varies by zip: it is 41% in 78213 | Report waits only for calls with a recorded arrival, and show that share |
| Response times under 4 seconds are officer-initiated. In the last 12 months every one of them is exactly 0 | Exclude them, as the city does |
| Emergency calls are rare per zip: 107 timed calls in 78213 in 12 months | Show a median with its count, and no finer percentiles |
| 139 of the 1.67 million calls in the last 12 months ended some other way than a report, no report or a cancellation. The file marks them "Other" | Count them in the total and in none of the three shares |
| Close to 3 in 10 rows in the calls file are work an officer started: a traffic stop, a patrol past an address. Thirteen kinds of call are mostly that, and they hold a third of all calls | Mark a kind as started by officers when more than half of its calls citywide have a wait under 4 seconds. List those kinds apart. The kinds divide cleanly: of 92 with 600 calls in 12 months, 75 are under 1 in 10 and 6 are at least 9 in 10 |
| The "NOR" disposition is not defined in the file's own notes | It means No Official Report: the officer wrote no report and closed the call with a short code. Shown as "no report". Sources are under Open questions |
| 30 of the 51 zips have land outside San Antonio | Show a coverage note on those pages. See the Coverage section |
| Hospitals and police substations draw many reports | Flag zips that contain them |
| Totals differ from official FBI counts | Say so on the methods page |
| The city can change any month at any time | Date every page by its pull, log every published figure that changes, and keep snapshots. The daily watch measures how much moves and when |
| The offenses file's last-modified stamp moves daily while its counts stay the same | Compare counts, never the stamp |
| The firewall in front of the city's service refuses some query wording, such as `substr()` | Use wording it accepts, such as `LEFT()`, and treat an HTTP 403 as a wording problem first |
| Service areas and zips do not nest. Of the 76 zips with records in the last 12 months, 10 have a fifth or more of them in a second area | Offer them as two separate views. A zip's row names its patrol area by the rule under Screens and controls |
| Offense and arrest reports share no IDs | No report-to-arrest link. Side-by-side counts only |
| DWI arrests are incomplete in the arrests file | Do not publish DWI arrest counts |
| The 311 file holds only 12 months | Archive it monthly, starting now |
| History starts in January 2023 | Editions start in February 2024, the first month with 13 months behind it. The months before it are counted in usual ranges and charts |

## Coverage: where SAPD's data stops

30 of the 51 zips have land outside San Antonio, so SAPD's files cover only part of them. Eight are less than half inside the city. Shares are by land area, not population, measured on November 24, 2026 from the city's boundary layers and Census zip-area shapes, and again on November 26 when every zip's map was drawn. The shapes had not changed between the two. Two rows of the table below had been a point off, each rounded twice on the way to the page: 78231 is 41% inside and 59% Shavano Park, where the table said 42% and 58%, and 78226 is 81% inside and 19% outside any city, where it said 80% and 20%. A share is now kept to two places and rounded once.

Who is not in the data:

- **Other cities with their own police.** Sixteen touch these zips: Alamo Heights, Balcones Heights, Castle Hills, China Grove, Elmendorf, Helotes, Hill Country Village, Hollywood Park, Kirby, Leon Valley, Live Oak, Olmos Park, Shavano Park, Terrell Hills, Universal City and Windcrest.
- **Land outside any city.** This is taken to be unincorporated county land and military bases, which other agencies serve. What each area is has not been checked.
- **Campus and other police inside the city.** Not measured.

| Zip | In San Antonio | In other cities | Outside any city |
| --- | --- | --- | --- |
| 78253 | 3% | None | 97% |
| 78245 | 16% | None | 84% |
| 78252 | 19% | None | 81% |
| 78254 | 29% | Helotes 2% | 69% |
| 78244 | 40% | None | 60% |
| 78231 | 41% | Shavano Park 59% | 0% |
| 78257 | 42% | None | 58% |
| 78221 | 49% | None | 51% |
| 78223 | 50% | Elmendorf 1% | 49% |
| 78233 | 66% | Live Oak 33%, Universal City 1% | 0% |
| 78209 | 66% | Alamo Heights 18%, Terrell Hills 16% | 0% |
| 78232 | 69% | Hill Country Village 18%, Hollywood Park 12% | 1% |
| 78213 | 70% | Castle Hills 28%, Balcones Heights 1% | 0% |
| 78227 | 71% | None | 29% |
| 78238 | 77% | Leon Valley 23% | 0% |
| 78222 | 78% | China Grove 1% | 21% |
| 78226 | 81% | None | 19% |
| 78219 | 87% | Kirby 13% | 0% |
| 78256 | 88% | None | 12% |
| 78220 | 90% | None | 10% |
| 78258 | 90% | None | 10% |
| 78240 | 90% | Leon Valley 10% | 0% |
| 78212 | 91% | Olmos Park 9% | 0% |
| 78259 | 92% | None | 8% |
| 78201 | 92% | Balcones Heights 8% | 0% |
| 78230 | 96% | Shavano Park 4% | 0% |
| 78218 | 96% | Windcrest 4% | 0% |
| 78249 | 97% | Shavano Park 3% | 0% |
| 78214 | 97% | None | 3% |
| 78216 | 99% | Castle Hills 1% | 0% |

The other 21 zips are fully inside San Antonio: 78202, 78203, 78204, 78205, 78207, 78208, 78210, 78211, 78215, 78217, 78224, 78225, 78228, 78229, 78235, 78237, 78242, 78247, 78248, 78250 and 78251.

78239 is not one of the 51, because its reported crime is too few to judge, and it has a brief all the same. Measured the same way, 19% of it is inside San Antonio, 27% is Windcrest and 54% is outside any city.

Nine more zips have a brief since November 29, 2026. Each has offenses on file and a shape the Census draws. Reported crime in them is almost always too few to judge: it could be judged in 3 of their 297 briefs. Measured the same way:

| Zip | In San Antonio | In other cities | Outside any city |
| --- | --- | --- | --- |
| 78234 | 100% | None | 0% |
| 78264 | 23% | None | 77% |
| 78255 | 20% | None | 80% |
| 78266 | 13% | Garden Ridge 17% | 70% |
| 78260 | 11% | None | 89% |
| 78243 | 3% | None | 97% |
| 78236 | 2% | None | 98% |
| 78261 | 0.44% | None | 99% |
| 78263 | 0.15% | China Grove 10% | 90% |

78234 is fully inside San Antonio, which makes 22 such zips with a brief. The last two rows are under half a percent, the line below which a part of a zip is not listed, so the black on those two maps may be no more than a difference between two drawings. San Antonio police have offenses on file in both all the same. Their briefs said "about 1%", the least that sentence gave. They now say "Less than 1% of the zip's area is inside San Antonio", which the owner settled the same day.

Six zips with offenses on file get no brief, because the Census draws no shape for them and a map cannot be drawn: 78206, 78241, 78246, 78279, 78284 and 78288. Together they had 56 offenses in the 12 months to October 2026, under 5 a month. A reader who types one into the front page's zip box is told so, each has its row in the list of every zip, and the questions page's fifth answer says how many there are.

A part under half a percent of a zip is not listed. The Census's shapes and the city's were drawn separately and do not meet to the foot, so a sliver that thin is as likely a difference between two drawings as land. A zip with no part that large is called fully inside.

What the site does about it:

- **A coverage note** near the top of every partly covered zip's brief. The words under its map give the share inside San Antonio, name every other city in the zip and say that what happens there is not counted. The last line of "How to read this" says it again, and the copy as text carries both. Built November 26, 2026.
- **Flags stay valid.** Each zip is compared with its own past, and its coverage is the same every month.
- **No per-resident rates** for a partly covered zip. Its population includes people SAPD does not serve.
- **The map** draws other cities and outside-city land as not covered.
- **The zip box** answers a reader who types a zip the site has no brief for, in place and in one sentence: the zip has no map, or San Antonio police have calls on file there and no offenses, or they have no records on file there. Built December 4, 2026 (How it runs, "The zip box, for a zip with no brief"). A zip with a brief opens it, and the words under its map give the share inside San Antonio. Until then this entry read "Search explains coverage when someone types a zip that is mostly outside the city", and was not built.
- **The methods page** lists every agency that is not included.

Two of October's three flagged zips are partly covered: 78216 at 99% and 78240 at 90%. This section assumes SAPD's jurisdiction matches the city limits layer.

## Rules and definitions

These are draft rules, version 0. They produced the mockup's figures, and several depend on the open questions at the end.

- **Month:** a calendar month, by report date for offenses and response date for calls. Months are compared per day, so a short month is not marked low, and a page shows the usual range for a month of the same length.
- **Usual range:** the lowest and highest of the 12 months before last month, per day. This month and last month are both measured against it.
- **Flag:** a zip is "unusually high" or "unusually low" when this month and last month are both outside the usual range, on the same side, and each sits at least two standard deviations from that 12-month average. The standard deviation is the sample form, which divides by 11. One month outside the range, or two months without that margin, is called "above" or "below" its usual range. It gets a plain marker and counts as normal on the front page. Adopted November 24, 2026, replacing a one-month rule; the test behind the change is recorded below.
- **Small numbers:** each measure is judged on its own. A measure that averages under 30 a month is small, and luck alone moves a small count a long way. So a small measure must also clear a chance check: a month counts as outside its usual range only if luck alone would put a count that far out less than 1 time in 1,000. One where there were usually none comes by luck 1 time in 13 and is not called out. Twenty where there were none is. A small measure that clears the check is called out in the usual words: "above" or "below its usual range" for one month, "unusually high" or "unusually low" for two. One that does not is marked "too few to judge": its total and usual range, with no label. At 30 or more the check is not applied, because it would drop slow, steady changes that last. Decided November 26, 2026, replacing a flat minimum of 30; the test is recorded below. 51 zips average 30 or more offenses a month today. Wait times appear when a zip has at least 100 timed calls in the last 12 months, and call outcomes appear for call types with at least 50 calls. Both numbers are starting values. Emergency and non-emergency calls are counted apart: 78239 has a non-emergency wait, from 2,313 timed calls, and no emergency one, from 13. The front page counts only zips judged on reported crime. 16 zips fall below the offense line today. No zip is ever missing. All 16 get a brief, however short, including the 8 that average under one offense a month. A zip with no San Antonio police records at all still gets a short page that says so and explains why.
- **Types and kinds:** every type of offense and every kind of call the city defines is judged in each zip, by the same rule and the same line of 30. None are grouped by hand. Under 30 a month a type must clear the chance check, as a zip must. Without the check, "3 forgeries against a usual 0 to 2" gets flagged; with it, that is well within luck and it is not. The line was set on November 25, 2026 and the check added on November 26; both tests are recorded below.
- **Kinds of call on a brief:** under "Police calls", after the month's totals and the chart, a brief lists every kind with a call to show, in up to four parts. Outside their usual range: the kinds people start that are called out, the unusually high and low first and then the furthest out, each with the rule's words under its name. Inside their usual range: the kinds people start that are judged and inside, most calls first. Started by officers: the kinds officers mostly start that can be judged, each saying so if it is outside its range. Too few to judge: every kind that is small and not called out, whoever starts it, with its count and usual range and no label. Under "Started by officers" a row with no label reads as inside its range, so a kind too few to judge is never listed there. Each part shows its first eight rows on a phone and opens the rest on a tap. The brief's sentence about kinds is drawn from the first two parts. A kind with no call this month, last month or in the 12 months of its usual range has no row. Decided November 26, 2026.
- **Reported crime on a brief:** the month's count against its usual range and against the same month last year, the chart of two years, then two lists. The change from last year is a percent from 30 offenses in that month, and that month's count from fewer; calls follow the same line. By type, over the last 12 months: every type the city defines that had a report in those 12 months or the 12 before, most first, each with its count and how it changed. The change is a percent from 30 offenses the year before, and that year's count from fewer. Then how the 12 months split by the city's three classes, against property, against a person and against society, beside the city's split. By year: January through the month, for each year on record, with the change since the first. A zip whose crime is too few to judge gets the same lists, and in place of a percent against last year, its typical month. Every brief ends the section with a button that opens the month's records at the city. Decided November 26, 2026.
- **Where a zip's figures stop:** the city's files hold what happens inside San Antonio's limits. Each zip is measured by area: the share inside San Antonio, the share in each other city, and the share outside any city. A brief gives the share inside as a whole percent, with "about", names every other city, largest first, and says nothing there is counted. A part under half a percent of the zip is not listed, and a zip with no such part is said to be all inside San Antonio. The shares are measured when the zip's map is drawn, from the same shapes, so the picture and the words cannot disagree. A zip that has not been measured gets no brief. Built November 26, 2026.
- **Citywide check first:** test the city total with the same rule before the zips. When the city is outside its own usual range, the front page says so once, in the sentence under its headline, and says how many of the flagged zips moved the same way. No zip's flag changes. Decided November 25, 2026; the test is recorded below.
- **Callouts:** at most three per page, ordered by size of departure. In a brief's sentence on kinds of call, and in the list under it, a kind that is unusually high or low comes before one that is a single month outside its range, however far that one moved. Decided November 27, 2026; the test is recorded below.
- **Dates:** every page gives the last day its records cover and the day SA Zips pulled them from the city. No month is called final or provisional, because the city can change any month at any time. Decided November 25, 2026, replacing a "provisional" label on the latest month.
- **Waits:** for non-emergency calls, the median, the 75th and 90th percentiles, the share over an hour, and the median by hour of call. Emergency calls get a median and a count. A percentile is read the way a spreadsheet reads one: the waits are lined up shortest first, and where the mark falls between two of them it is the point that far between. It is worked out exactly and given to the nearest second. Over an hour means more than 3,600 seconds. By hour, every hour with 50 timed calls is on the chart and the rest are marked as too few. The sentence names the slowest hour and gives the range of the others.
- **Stored form:** waits are saved as counts of calls by zip, month, type, hour of the call and whole seconds waited, so any set of zips can be combined correctly. Medians cannot be averaged. The steps are one second, as in the city's file, so nothing is rounded on the way in and every figure matches what the city's own records give. Outcomes are saved as counts by zip, month, kind of call and outcome.
- **Outcomes:** the share of calls ending in a written report, no report, or a cancellation, by call type. A share is a share of every call counted. A brief lists every kind with 50 calls in the 12 months, most calls first, and adds the smaller kinds together in a last row, so every call is in the list. Kinds officers mostly start themselves are listed apart. The sentence under the list names the kind most and least likely to lead to a report, from the kinds people start.
- **Comparisons:** a zip against its own past first, and against the city as rates of change second. Per-resident rates are shown only for zips fully inside San Antonio.
- **Category names:** plain words mapped from the city's codes, such as Theft for Larceny/Theft and Burglary for Breaking and Entering. The full mapping table is still to be written.

### Every limit, and its reason

Decided November 26, 2026: if the site limits what it presents, it must be able to say why. Each limit below was checked that day.

| Limit | Reason | Where the rest is |
| --- | --- | --- |
| A measure, or a type within a zip, that averages under 30 a month is called out only when its change is more than luck could explain: under 1 time in 1,000 | Luck alone moves a small count a long way. Tested over history, twice | The count and usual range are shown with no label, as "too few to judge" |
| A wait is given from 100 timed calls, for a zip and for its emergency calls | Too few: a median of a few dozen waits jumps around. A starting value, not yet tested. It leaves out 11 of the 74 zips with calls | The number of timed calls is shown |
| An hour of the day is given its wait from 50 timed calls | Too few. Tested: from 50 calls a typical wait lands within about 5 minutes of the truth 9 times in 10. From 30 it is off by over 5 minutes nearly 1 time in 5 | An hour with too few is blank on the chart, the key under it says why, and the sentence counts those hours |
| A kind of call gets its own row in "how it ends" from 50 calls in 12 months | Too few: the share of a few dozen calls swings. A starting value | The smaller kinds are added together in the list's last row |
| A page's copy as text leaves out what draws the page or steers it: a map, its legend and the words read aloud for it, a bar's caption, the month picker, the zip box with what it answers and the line that points to it, the methods page's list of sections, the footer's links and the credit | Not what a copy is about: it carries the page's words and figures to a reader who has no page in front of them, and each of these belongs to the drawn page | The page itself, at the address on the copy's last line. What a map shows is in the copy's rows, and the credit is in the About page's copy |
| A brief's data file leaves out the page's sentences but its opening, what to keep in mind, the rule, the line that dates it and the one on where the figures stop; the map; and "Look further" | Not what a data file is about: each sentence left out says a figure the file gives as a number, the map is a picture, and "Look further" is a set of links for a reader | The copy as text has every sentence, and the file gives its address. The page has the map and the links |
| A receipt's data file leaves out the 12 months as per-day figures, "Look further" and "Report a problem" | Not what a data file is about: the file gives each of the 14 months as a count with its number of days, which the per-day figures are worked out from, and the links are for a reader | The copy as text has the 12 per-day figures, and the file gives its address. The page has the links |
| A front page's data file and a list's leave out each row's sentence, the map, the month picker and the zip box with what it answers | Not what a data file is about: a row's sentence says the count, the range and the side that the file gives as numbers and codes, the map is a picture, and the controls steer the page | The copy as text has each row's sentence, and the file gives its address. The page has the map |
| The methods page, the questions page, the About page and the corrections log have no data file | Not what a data file is about: it holds a page's readings as numbers for a program, and these four state none | Each has a copy as text. The corrections log links each entry's own file of every count that changed. What each reading means is in the index for agents |
| The index for agents links every month's front page, and no brief or receipt | Not what an index is about: 2,013 briefs and 978 receipts would bury the 39 links that lead to them | Each month's list of every zip gives the address of each zip's brief, and a brief's data file gives the address of each receipt it has. The index says both, and gives the form of every address |
| The sitemap lists a site's pages, and not a page's copy as text, its data file or the page that answers a wrong address | Not what a sitemap is about: it tells a search engine which pages to show a person. A copy as text and a data file say again what their page says, and the not-found page has no address of its own | Each page's head links its copy as text and its data file, and the index for agents leads to every copy |
| A long list on a phone shows its first eight rows | Room. This is a fold, not a cut | "Show all" opens the rest in place. The printed page and the text copy hold the whole list |
| Kinds of call officers mostly start are listed apart, in "how it ends" and in the list of kinds under "Police calls", and left out of the sentence about each list | They are not what people call about: a traffic stop or a patrol past an address is logged as a call | Under their own heading in the same list. One too few to judge is listed with the other kinds too few to judge, since nothing is said about it |
| A kind of call with no call this month, last month or in the 12 months of its usual range has no row in the list of kinds under "Police calls" | Too few to judge, taken to none: its row would read "0, usually none" | There is no call to show. In 78213 that is 6 of the 128 kinds on record there since 2023 |
| On a brief, a type of offense's change from the year before is a percent only from 30 offenses that year | Too few: from fewer, one report moves the percent by more than 3 points, and five homicides against one would read "up 400%". A starting value, not tested: it is the site's line of 30. Even above it a change can be luck, and the list gives the change without judging it | That year's count is given beside this year's, and a line under the list says why |
| On a brief, a month's change from the same month last year is a percent only from 30 in that month, for reported crime and for calls. The city's change is then not set beside it | Too few: from fewer, one report moves the percent by more than 3 points, and 78235's 82 offenses against 24 read "Up 242%". It is the line a type of offense has, and how often it applies was tested November 28, 2026. A zip is set beside the city only by how much each changed, so with no percent for the zip the city's has nothing to stand beside | That month's count is given in place of the percent: "up from 25 last October" in the opening, and as the figure, which says "too few for a percent". The table beside the city says "too few" for the zip and keeps the city's own figure. The city's change in reported crime is on the front page |
| How a zip's reported crime splits by class is said only from 30 offenses in the 12 months, and its change since the first year on record only from 30 in that year | Too few: a share or a percent of a handful | The list of types gives every count, and the counts by year are all shown |
| A type of offense with no report in the last 12 months or the 12 before has no row | There is nothing to count: its row would read "0, none the year before" | Nothing more to show |
| A sentence names at most three things | A sentence is not a list | The list under it holds every one |
| A brief's chart of months shows two years | The chart is about this month: it shows the 12 months of the usual range, last month, and the same month one and two years back. Earlier months are not what it judges against | Every month from February 2024 has its own brief, and its chart reaches back two years, or to January 2023 where the files start |
| Emergency calls get a median and a count, and no finer percentiles | Rare in one zip: 107 timed calls in 78213 in 12 months | The count is shown |
| Waits cover only calls with a recorded arrival | Nothing else can be timed | Each brief gives the share that was timed |
| A second patrol area is named from a fifth of a zip's records, and at most two are named | A sliver of a zip in another area would point a reader to the wrong substation | No zip has three areas with a fifth each today |
| A zip under half a percent inside San Antonio is said to be "less than 1%" inside, with no figure | Too small to measure, as in the row below: 78261 is 0.44% inside and 78263 0.15% | The map still draws in black whatever lies inside the city's limits |
| A part of a zip in another city, or outside any city, is listed from half a percent of the zip's area | Too small to measure: the Census's zip shapes and the city's boundary files do not meet to the foot. A starting value, not tested | The picture hatches whatever lies outside the city's limits, however thin |
| On a brief's map, another city is named on the picture from a twentieth of the zip | Room: a smaller part cannot carry a name on a phone. Balcones Heights is 1.4% of 78213 | It is hatched on the picture, and named in the words under the map, in the words that stand in for it and in "How to read this" |
| A brief's map names eight highways, where one crosses the picture and its name has room clear of the other names: I-10, I-35, I-37, Loop 410, Loop 1604, US 90, US 281 and Highway 151 | Not what the map is about: it says where the zip is, and on a phone it has room for the roads people steer by. A zip's name and a city's always come first. On the 52 maps drawn, 166 highway names are set and 37 are left off for room | Every primary road is drawn. The script that draws a map prints the ones left without a name |
| On a brief's map, a zip is named as bordering when the two shapes come within 25 metres on the ground | Too close to call: the Census draws these shapes to about 20 metres. Of the pairs of zips near each other, 320 are within 20 metres and the next is 48 metres apart, so the line falls in a gap | A zip farther off is drawn on the picture without a name |
| On a brief's map, a bordering zip's name is tapped across less than 44 px where another name is nearer than that | No room on a phone: two names closer than 44 px would each take taps meant for the other. On six maps a tap on one zip's name opened another's brief | The name itself is always the link's to tap, and two links split the gap between them. On a phone 390 wide, 167 of the 268 links keep the full 44 px |
| A receipt lists the types of offense with 30 a month, and a smaller type only when its change is more than luck could explain | Too few to judge | The button that opens the two months' records at the city shows every type |
| A receipt for a zip's calls lists the kinds of call that can be judged: those with 30 a month, and a smaller kind only when its change is more than luck could explain | Too few to judge | The brief lists every kind with a call, the small ones under "Too few to judge". The button that opens the two months' records at the city shows every kind |
| On a receipt for a zip's calls, the sentence that says how many kinds were outside their usual range counts the kinds people start | Not what the sentence is about: it is the brief's own, which speaks of what people call about | The kinds police start are listed under it, each with its count and usual range |
| The receipt for the whole city does not say how many police reports its offenses came from | The snapshot does not hold it: reports are counted zip by zip, and a report that lists offenses in two zips is in both, so they do not add up to the city's | A zip's receipt gives the reports behind its own month |
| The page that answers a wrong address has no card for a shared link | It has no address of its own to give: the host serves it at whatever address was asked for | A link to it shows the page's own title, "Page not found" |
| A button opens at most 32,000 records | The city's query service gives no more to one question, and the page it shows does not say the answer was cut. A receipt that would pass it stops the build. The city's table has no such limit, and the query is still the link under a button that opens the table | No button comes near: the most is two months of the whole city, 23,564 |
| The city's table of records is offered for reported crime and not for calls | It cannot be set to a month of calls: it takes exact values, and the calls file keeps the time of day in the same field as the date | The city's query, from the same button, with a line under it that says what will open (How it runs, "The city's records, as a table") |
| On the list of every zip, a row links the city's table and not the query | Room: the query would be a second link on each of some 60 rows | The list's copy as text and its data file give the query for every zip |
| A receipt for one kind of call has no "What drove it" | Not what the page is about: a kind has no parts, and the city's file gives nothing finer | The button opens the two months' records of that kind at the city |
| A receipt says neither that one kind, or type, holds most of a change nor that none does, when the one that holds most is too few to judge | Too few to judge. It cannot name what the rule does not judge, and to say none holds most would be false. Once in the 55 receipts for a zip's calls: 78252 in April 2025 | The brief lists that kind with its count and usual range, under "Too few to judge" |
| The front page's count of zips covers those judged on reported crime: the 51 that average 30 a month, and any smaller zip called out that month | Too few to judge | The list of all zips, and a brief for every one. On the page's map each is outlined, and the legend says why |
| On the list of every zip, a zip too few to judge has no bar | Too few to judge: the bar sets the month's mark against the usual range, and that is the comparison the rule does not make for a count this small | Its count and its usual range are given in words with no label, as for a kind of call too few to judge on a brief |
| On the list of every zip, a zip with no offense on file that month has no link to the city's records | There is nothing to open: the city's service would answer with no record | Its count, 0, and its usual range |
| A corrections-log entry's headline counts only a zip's monthly counts of offenses reported and of calls, and adds every other count that differs into one row | Not what the headline is about: one late call moves six counts and one offense four, and a headline that counted them all would be large and hard to picture. The owner's choice of December 2, 2026 | The row names what those counts are counts of, and the file the entry links to lists each one |
| A corrections-log entry names up to three months, and gives more as the first and the last | Room | The file the entry links to gives each count's month |
| On the front page's map, a zip too few to judge that runs past the frame of the 51 is cut at the edge: 78260, 78261, 78264 and 78266 | No room on a phone: drawn whole they make the map a quarter taller and the city smaller | Each one's brief, with a map of its own |
| Three controls only, and fixed links only under "Look further" | A dashboard is a non-goal, and the figures cannot say why | Non-goals, and Look further |
| Records start in January 2023 | The city's files start there | Nothing earlier is published |
| A type of offense's change from the 12 months before, and a zip's calls over 12 months against the 12 before, are given only where those earlier 12 months are all on file | Nothing to compare with: the city's files start in January 2023, so the editions for February to November 2024 have no whole 12 months before their last 12 | Each type's count is shown, under the heading "Count." in place of "Count, and change from the 12 months before." The row "Calls, 12 months" reads "no record" for the zip and the city |
| A zip gets a brief only when it has offenses on file and a shape the Census draws: 61 of the 67 with offenses | A brief has to show where its figures stop, and its map and the share of the zip inside the city are measured from the Census's shape. It draws none for 78206, 78241, 78246, 78279, 78284 and 78288 | Their counts are in the city's totals and in each month's list of every zip. On the front page a row for a zip with no brief is set like the others and is not a link, and the zip box says why such a zip has no brief and links that list |
| The first edition is February 2024 | Too few months to judge: the rule needs 13 behind a month, the 12 of its usual range and the month before it, and the files start in January 2023. A page that cannot say whether a month was unusual has little to say | The 13 months before it are in the usual ranges and the charts of the editions after them, and the methods page says which month is the first that can be judged |

Eight limits had no reason and were removed the same day:

- "How it ends" showed eight kinds of call chosen by hand. In 78213 the eight most common kinds people start hold 41% of calls, and the eight on the mockup held less. It now lists every kind with 50 calls.
- The chart of waits by hour was hidden whole when any hour had under 100 timed calls. It now shows every hour that has enough. The line itself was then tested and lowered to 50: 60 of the 63 zips with a wait get a chart, where 39 did.
- That chart marked two hours in red. Red means unusually high and nothing else, so the slowest hour is now ink.
- The section on calls on a brief, then headed "Is this month unusual?", judged seven groups of kinds of call, put together by hand for the 78213 mockup. Nothing said why these seven. It now judges and lists every kind the city defines. In 78213 in October 2026 that is 122 kinds, and one of them, assist the public, is below its usual range where the seven groups had shown nothing outside. The 78239 mockup had listed no kinds at all and now lists 104.
- "By type, last 12 months" on a brief listed the seven types of offense that have a plain name. A name not yet written is not a reason. It now lists every type with a report in either year, behind the same fold: 20 in 78213. The rest kept the city's own name until every type was named on November 28, 2026.
- The 78239 brief did not break reported crime down by type or by year, because the zip's crime is too few to judge, and had a section saying what it left out. A count over 12 months can be shown without judging the month. It now has both lists, as every brief does, and that section is gone.
- The map on the 78213 mockup named four of the six zips that border it. The rule that places names had found no room for 78201 and 78231, which each share about four miles of border with it. A rule that finds no room is not a reason. Both are now named, by a rule reworked when every zip's map was drawn, and the script that draws a map stops if a bordering zip has no place.
- The words under that map said the part left out was "mostly Castle Hills", and the foot of the page named Castle Hills alone. Balcones Heights is 1.4% of the zip and has its own police too. Every other city in a zip is now named.

No limit on the site is known to stand without a reason.

### How the flag rule was tested

Run on November 24, 2026, on reported offenses for the 51 judged zips, January 2025 to October 2026. Each figure is flags a month, set against the number chance alone would give with nothing going on.

- One month outside the range and two standard deviations out, the old rule: 4.0 against 3.9. Lows outnumbered highs 63 to 24, and February 2025 marked 14 zips low.
- The same rule per day: 4.2 against 3.9. February's bunching went away, but 31-day winter months took it up.
- Three standard deviations, per day: 0.9 against 0.8.
- Judging zips against the city when the city itself is flagged: 3.8 against 3.9.
- Two months running, per day, the rule adopted: 1.1 against 0.3. Of 22 flags that could be followed, 15 were still more than one standard deviation out the next month. 9 of 22 months flag nothing, and the worst has 5.
- One month outside the range with no other test: 8.05 against 7.85.

Lows still outnumber highs under the adopted rule, 19 to 6, because the citywide trend is down.

The scripts behind this test are in the project repository, under scripts: flag_test.py, flag_null.py and flag_fixes.py.

### How the category minimum and the citywide check were tested

Run on November 25, 2026, over the same 22 months. The full record is in docs/type-and-city-tests.md.

Category minimum, with the rule run on every zip-and-type series and no minimum:

- Under 10 a month, a flag is mostly noise. Offense types flag at 1.3 times chance and 30% of flags are still out the next month. For call types it is 46%.
- From 10 to 30 a month, 60% of offense flags hold but only 48% of call flags.
- At 30 and up, 68% of offense flags and 66% of call flags hold. Whole-zip flags hold 68%.
- The cost: at 30 a typical zip has two offense types that can be judged, and 11 of the 51 zips have none. A typical zip keeps 15 call types.

Citywide check, on offenses:

- The city was outside its usual range in 5 of the 22 months, always on the low side. 13 of the 19 unusually low zip flags came in those five months, and no zip was flagged high in them.
- The city was below the same month a year earlier in 21 of the 22 months, by 8.2% on average.
- Flagging a zip on the city's side only when it moved more than the city would keep 14 of the 25 flags. It was not adopted: it adds a second rule, and judging a zip by its share of the city holds less well, 61% against 68%.
- For calls the city was outside its range in one month of 22.

The scripts are fetch_type_counts.py, category_minimum_test.py and citywide_check_test.py.

### How small numbers were tested

A measure under 30 a month was "too few to judge", whatever it did. The owner asked whether that should be a limit at all: 20 vehicle thefts where there are usually none is plainly unusual. On November 26, 2026 a chance check was tested in place of the flat line, over the same 22 months, and adopted for measures under 30. The full record is in docs/small-numbers-test.md.

- With no minimum and no check, small kinds of call are noise: 1,363 were flagged, nearly what chance gives, and 34% were still outside their range the next month.
- With the check at 1 in 1,000, 217 were flagged and 60% were still outside the next month. Today's flags on kinds at 30 or more hold 51% of the time.
- About 7% of the one-month call-outs are what luck alone would give. At 1 in 100 it would be 29%.
- A brief gains, on average, one "above" or "below its usual range" every month or two and one "unusually high" or "unusually low" every eight months, all among its kinds of call. Reported crime barely changes: 3 new flags on types across the city in 22 months.
- Whole zips under 30 a month would have been called out 4 times in 22 months, never flagged. October 2026 is unchanged.
- The check is not applied at 30 or more. Tried there, it drops 16 of the 25 whole-zip crime flags, and the ones it drops lasted more often than the ones it keeps: 8 of 16 against 2 of 6. They are slow, steady changes, which two months running is built to catch.

### How the hourly minimum was tested

A brief leaves an hour of the day blank when it has too few timed calls for a typical wait. The line was 100, carried over from the line for a zip's wait as a whole and never tested. On November 26, 2026 it was tested on the 12 months to October 2026 and lowered to 50. The full record is in docs/hour-minimum-test.md.

- At 100, 300 of the 1,512 hour slots in the 63 zips with a wait were blank, and 8 of those zips had no chart at all. At 50 it is 172 and 3.
- From 100 calls a typical wait lands within 3.7 minutes of the truth 9 times in 10. From 50 it is 5.4 minutes, and from 30 it is 7.1.
- At 30, nearly 1 hour in 5 is off by more than 5 minutes, enough for the sentence under the chart to name the wrong slowest hour.

## Screens and controls

Every screen of the first version is mocked up but the not-found page and the list of every zip, which were built without one. Compare waits for version 1.1. Every page carries the dates line set out under Trust and corrections. That means every page, with no exceptions: the owner settled it on November 28, 2026, when the methods page and the questions page were built from mockups that had none. Both carry it at the foot, under "How current this is", as the not-found page, About and the corrections log do.

| Screen | What it holds | Status |
| --- | --- | --- |
| Front page | The month's verdict sentence, a line on the city, a map with flagged zips lit, a row per flagged zip with its patrol area, a row for each zip that was flagged last month and is no longer unusual, a zip search that answers in place a zip with no brief. In a month with nothing unusual, about 4 months in 10: the headline says all were normal, then come any zips that are no longer unusual, the zips outside their range that month with a note that they are not flagged, and a link to the full list of zips as the receipt | Mocked up for October 2026, with three flags, and for July 2026, with none |
| Zip brief | The map, summary sentences, reported crime, calls, waits, how calls end, comparison with the city, where to look further, how to read it | Mocked up for 78213, and for 78239, where crime is too few to judge. Both are built whole |
| Receipt | The claim, its numbers, the rule, what was counted, the source with a live link to the records, caveats, where to look further, the date | Mocked up for 78216, unusually low two months running. The receipts for a zip's calls, for one kind of call and for the whole city are the same page with their own words, built December 2 and 3, 2026 with no mockup of their own ("The receipt for a zip's calls", "The receipt for a kind of call", "The receipt for the whole city") |
| Compare | Two or three zips or groups side by side | Not designed |
| Methods | Every rule, mapping and known limit on one page | Mocked up and built, with every plain name |
| FAQ | Plain questions, eight to start, with short answers that link to the methods page, the About page or a receipt | Mocked up and built |
| About | Who makes it, what the site is and is not, how to get in touch, what happens when a number looks wrong | Mocked up, and built December 1, 2026 with the project's address. The link to the code waits until the code can be read |
| Corrections log | Corrections, city revisions and rule changes, newest first, each with what was published and what stands now | Built December 2, 2026 (How it runs, "The corrections log"). The mockup has sample entries |
| Not found | One sentence that there is no page at the address, and a button to the front page | Built December 1, 2026, with no mockup (How it runs, "The not-found page") |
| List of every zip | Every zip with offenses on file for one month, under the reading the rule gave it: its count, its usual range, and links to its brief, to its receipt if it is flagged, and to the city's records | Built December 1, 2026, with no mockup (How it runs, "The list of every zip") |

Controls:

- **Where:** tap the map or type a zip.
- **When:** any month from February 2024, the first the rule can judge. The city's files start in January 2023, and the rule needs 13 months behind a month. Settled November 29, 2026.
- **Compare:** add up to two more zips or groups.
- **Links:** every link opens in the tab it is in, the links to the city's records included. Settled December 3, 2026, when the owner asked whether links off the site should open a new tab. In the same tab the Back button brings a reader back to the page, and a reader who wants a new tab can ask the browser for one. A new tab takes that choice away, and on a phone it is easy to lose the page behind it. A test holds that no page sets where a link opens.
- **Share:** one Share link on each brief and each receipt. It opens the phone's share sheet, or copies the link on a desktop. No social logos and no third-party scripts.
- **Print:** one "Print this brief" or "Print this receipt" link beside Share. It opens the browser's print dialog, where a reader can also save a PDF. A print stylesheet drops the buttons and the navigation, and keeps the dates line, the source credit and the page's address, so a printout says how current it is and where it came from. The site makes no PDF files: that would add a file for every brief and receipt each month, and a saved file goes stale when the city changes a number. Decided November 25, 2026.

Groupings, from most to least solid:

1. The whole city.
2. SAPD's seven service areas: West, Prue, South, North, East, Central and Downtown. Every record is already tagged with one. The site calls them patrol areas and shows Prue as Northwest, the city's other name for it.
3. Build your own: a set of zips saved in the link.
4. Named sides of town, offered as presets. These are editorial definitions and must be published as zip lists.

Patrol area on a zip's row: where a zip number appears in a list, the words after it say where it is, as in "78240, Northwest patrol area". The area is the one on most of the zip's records in the last 12 months, counting both files. A second area is named when it is on at least a fifth of them, as in "Central and North patrol areas" for 78213. The methods page gives the rule and says the city's files call these service areas and call Northwest "Prue". Decided November 25, 2026, replacing a bare "Prue" or "North" that nothing explained. scripts/patrol_areas.py prints every zip's label.

Every zip, month and receipt has a permanent address, and a shared link previews the one-line finding with its count and usual range. The site is designed for phones first.

Each zip brief carries a small locator map under its masthead. It shows the zip in solid black where it is inside San Antonio, any part outside the city hatched, the highways that cross the picture, every zip that borders it, and an inset of the whole city. A bordering zip is a link where the site has its brief. The words under the map say how much of the zip is inside San Antonio, name every other city in it, and say that what happens there is not counted. The picture is a static image, drawn by a script from Census zip shapes, the city's boundary files and Census primary roads, and kept in the repository. It is drawn again when those change, not every month. It has no pan or zoom. Until November 26, 2026 this paragraph said the monthly job would draw the map; "The brief: its map" says why that changed.

A shared link shows a preview card. Its title is the finding with the count and usual range, for example "78216: 411 offenses reported in October 2026, below its usual 443 to 583 for a second month". Its description adds one fact and says each zip is compared only with its own past and this is not a ranking. Its picture is the page's share image once those exist; until then every link shows one plain site image. Built December 4, 2026 (How it runs, "The card a shared link shows").

### Look further

Every brief and every receipt closes its content with a "Look further" block. The figures show what changed and cannot say why, so the block says where to take the question. Decided November 25, 2026.

It holds three things. All are fixed links that the build fills in from the zip's patrol area.

- **Who to ask.** The SAFFE unit of each patrol area the zip's row names, linked to the city's page for that substation, with a line saying what SAFFE officers are: police assigned to particular streets and neighborhoods. Then the city's address lookup, which names the council member, the substation and the neighborhood association for an address, so a reader has someone to ask besides the police.
- **The city's own view.** The city's Police Response Dashboard, which draws on the same two files and on arrest reports.
- **For an AI assistant.** One button, "Copy this brief as text" or "Copy this receipt as text". It copies the page's plain-text copy, described under Agent access: the figures, the rule, what was counted, what to keep in mind and the source. The reader pastes it into any assistant and asks their own question, and the caveats travel with the numbers. The site calls no AI service and loads no third-party script.

What the block never holds:

- News articles or other stories. A story set beside a number implies it explains the number, and that claim has no receipt. Stories are also about incidents and people, which the site stays away from.
- Ready-made search queries. News rarely names a zip code, and the site would appear to endorse whatever came back.
- Suggested prompts, or any sentence of the site's own about why a number moved.

The links, as found on the city's site on November 25, 2026:

| Link | Address |
| --- | --- |
| Central substation and SAFFE unit | https://www.sa.gov/Directory/Departments/SAPD/About/Substations/Central |
| East | https://www.sa.gov/Directory/Departments/SAPD/About/Substations/East |
| North | https://www.sa.gov/Directory/Departments/SAPD/About/Substations/North |
| Northwest (Prue in the files) | https://www.sa.gov/Directory/Departments/SAPD/About/Substations/Northwest-Prue |
| South | https://www.sa.gov/Directory/Departments/SAPD/About/Substations/South |
| West | https://www.sa.gov/Directory/Departments/SAPD/About/Substations/West |
| Address lookup: council member, substation, neighborhood association | https://gis.sanantonio.gov/mycouncilmember/default.html |
| Police Response Dashboard | https://www.sa.gov/Directory/Departments/SAPD/Transparency-Open-Data/Police-Response-Dashboard |

Two things to settle in the build:

- The files have a Downtown area, and the city's site has no substation page of that name. It is probably the area the site calls N. St. Mary's, by elimination, and that is not confirmed. Until it is, a zip in the Downtown patrol area gets the address lookup and no substation link.
- The monthly job checks that each of these links still answers.

## Design direction: Almanac

The site looks like a small printed almanac: serif type on warm paper, black rules and one red accent. Chris chose it on November 24, 2026 over two other directions, Signal (transit signage) and Ledger (a printed receipt). The Almanac screens in the [mockup](../design/README.md) are the visual contract, and the [SA Zips design system](../design/design-system/README.md) holds the tokens.

Principles:

- Words lead. Every screen opens with a sentence headline, and charts back it up.
- Ink on paper. Red marks only "unusually high". This month and last month are ink, or red or navy when what their chart counts is unusually high or low: the zip's reported crime on a receipt, and each chart's own count on a brief. Navy marks only "unusually low".
- Shape as well as color. High is a circle and low is a square, so a flag never depends on color alone.
- Rules and space, not cards. No shadows, gradients, rounded cards, pill badges, emoji or decorative icons.
- Phone first. One column, 480 px at most, touch targets at least 44 px. One exception, with its reason under "Every limit": a bordering zip's name on a brief's map, where another name sits nearer than that.
- On a wide screen the page is a sheet. From 720 px wide the page is drawn 562 px wide, with a hairline edge at each side, on a ground of `fill`. The column inside it stays 480 px, because every chart, map and line of text is sized for a phone: stretched to a desktop's width they would be worse. The owner chose it on December 3, 2026, after asking whether the site looked odd on a desktop. He saw the front page and a brief at 1,440 px three ways: bare paper from edge to edge, as it was; the sheet on a darker ground; and the two edges alone. Bare, the page was one narrow column in a field of empty paper. The ground makes the narrow column look chosen, and suits a printed almanac. An upright phone is never 720 px wide, so no phone's page changes. A tablet and a phone on its side get the sheet. A printout has no ground.

Colors, on a paper background of #F3F0E8:

| Token | Hex | Use | Contrast on paper |
| --- | --- | --- | --- |
| ink | #15130F | Text, rules, usual-range band, an unflagged current month | 16.3 to 1 |
| ink-soft | #4A463D | Captions and labels | 8.3 to 1 |
| red | #C8321A | Unusually high only: marker and flagged bar | 4.7 to 1 |
| red-text | #B32A14 | Kickers and link hover | 5.7 to 1 |
| navy | #1E3A5F | Unusually low only: marker and flagged bar | 10.1 to 1 |
| bar | #857F71 | Earlier-month bars, chart axes | 3.5 to 1 |
| hairline | #BDB7A8 | Row dividers and the sheet's two edges on a wide screen, decorative only | 1.8 to 1 |
| fill | #E7E1D3 | Normal zips on the map, and the ground outside the sheet on a wide screen | 1.1 to 1 |

Text needs 4.5 to 1 and chart marks need 3 to 1. The bar color was darkened from the first mockup's #9A9486, which reached only 2.7 to 1.

Type:

| Role | Face | Size |
| --- | --- | --- |
| Masthead | Fraunces 700 | 60 px |
| Headline | Fraunces 600 | 37 px |
| Section heading | Fraunces 600 | 26 px |
| Zip and count numerals | Fraunces 600 | 34 and 28 px |
| Body | Newsreader 400 | 18 px, line height 1.45 |
| Captions | Newsreader italic | 15 px |
| Labels and kickers | Libre Franklin 700, capitals, 0.14 em tracking | 11 to 12 px |

Components: masthead with the dated postmark and a double rule, kicker and headline, ruled section label with a count, zip row with its range bar, monthly bars, the boxed "How we know" teaser and a footer note.

Mark: a postmark, chosen November 25, 2026 over five other directions. Zip codes come from the mail, and a postmark gives a place and a date, which is what every page is. It has three cuts. The full cut has two rings, SAN ANTONIO and TEXAS between them and SA in the middle, for 48 px and up. The plain cut is one ring and SA, for browser tabs and for the top strip of every page but the front page, where it sits beside the name as the link home. The dated cut is the full cut with the month and year of the edition in the middle, and it sits in the front page's masthead, so each month's edition is postmarked. On Spanish pages the month is abbreviated in Spanish. The mark is ink on paper, never red or navy, and nothing is added to it: no star, no seal, no "official", because the site is independent. The icon files are in the repository under design/logo, with every letter as an outline.

Fonts: all three faces are open-licensed (SIL Open Font License). The build serves them from the site itself, so a page makes no third-party requests.

## Spanish

The site is built in English and Spanish from the first version. Decided November 24, 2026.

No fluent reviewer is available, so on November 25, 2026 the owner chose a review that needs none:

1. An AI model writes the Spanish strings, with the screens and a glossary of the fixed terms in view.
2. A second, independent system, Google's Cloud Translation, turns each Spanish string back into English. A string that does not come back meaning the same thing is reworked. Until December 4, 2026 this step named Google Translate, whose page does not answer a program ("Reading the Spanish back", below).
3. Every Spanish page says it is a translation and invites corrections through a "Report a problem" link of its own ("The line that says a page is a translation", below).

The same three steps apply to every string added later. This is not a native reader's review, which is why every Spanish page carries the label. No such review is planned: until December 5, 2026 this line said the label stays until a native reader has read the pages, and the owner is not looking for one.

- Every word on the site lives in one strings file per language. Summary sentences are filled from templates in each language, never machine-translated at build time.
- Spanish pages are a site of their own at es.sazips.com, with the English site's addresses: es.sazips.com/78213/2026-10 is the Spanish of sazips.com/78213/2026-10. The owner's choice of December 4, 2026, over one site with the Spanish under /es/ ("A site of its own", below). A language link sits in the masthead strip of every page.
- The fixed terms are settled first, in a glossary: usual range, unusually high, unusually low, above its usual range, below its usual range, offenses reported, and the category names. Each has one Spanish form, used everywhere. The glossary was written and approved on December 4, 2026 ("The glossary", below).
- Sentences with numbers carry Spanish grammar in the template: singular and plural forms, and dates written the Spanish way, such as "31 de octubre de 2026".
- Layouts leave slack, because Spanish runs longer than English.
- Numbers keep U.S. formatting in both languages.

This relies on templated summary sentences, which were chosen on November 25, 2026. The check above runs once for each string, not every month.

### A site of its own

Chosen December 4, 2026. Until then this section put the Spanish pages under /es/ on the one site.

**Why.** The host's free plan allows 20,000 files per site (Built with). The English site as built on December 3, 2026 is 9,287 files, and all but 105 of them are a page, its copy as text or its data file, which Spanish repeats. One site with both languages would hold about 18,500 files at today's 33 editions and pass the limit about three months later.

**The three ways considered,** with Cloudflare's limits and prices as checked that day:

| Way | Cost | What it changes |
| --- | --- | --- |
| 1. A second site for Spanish, at es.sazips.com. Chosen | Nothing | A Spanish address names another host, not a folder under /es/ |
| 2. A paid plan for Pages, Pro or higher | Pro is $20 a month billed yearly, or $25 month to month | Nothing moves. One site may hold 100,000 files |
| 3. Move the site from Pages to Workers | $5 a month, the Workers plan | One site, 100,000 files, and a new upload step with its checks to write again. Not tried |

The owner chose the first: it costs nothing and moves nothing that is built. Its one cost is the form of a Spanish address, and it was settled before a Spanish page existed, because an address must not move.

**What follows from it.**

- **The same address on another host.** Every English address has its Spanish at the same path on es.sazips.com: a brief, a receipt, a front page, a list of every zip, the site's own pages, each copy as text and each data file. Nothing Spanish sits under sazips.com.
- **Each site is whole.** The Spanish site serves its own fonts, stylesheet, script, marks and maps, and has its own not-found page, corrections log and index for agents. A page asks no third party for anything, and that holds between the two sites: a Spanish page asks sazips.com for nothing.
- **The language link names the other site in full,** host and path. A page's other links to the site's own pages are written from where the page sits.
- **A second project at the host,** in the same account, `sazips-es`. `scripts/upload_site.sh` takes the project's name from `PROJECT`, and what it refuses holds for both.
- **Room.** The Spanish site holds what the English one does, so each is 9,287 files at 33 editions and gains about 279 a month: about three years before either reaches 20,000. What to do then is the owner's choice then: a paid plan, fewer files, or the move to Workers.

**Not built, and not settled.** The builder can build the Spanish site since December 5, 2026, with the line that says a page is a translation and its own two pictures since December 6, and since that day the one command builds both sites in one run and the three jobs build and upload both, each as a preview ("Building the Spanish site", below). The Español link on every page still points under `/es/` on the English site, where it opens the not-found page. It changes in a build that is told where the Spanish site is served and not before, so that no page links a host that does not answer. Since launch the rebuild is told, and the link names es.sazips.com. How a preview of one site finds the preview of the other, which has a different address at the host, was settled on December 6, 2026: each build is told where the other will be served ("Building the Spanish site", step 4). Pointing es.sazips.com at the Spanish project is the owner's, as the domain's other records were. He does it on launch day, last, by his choice of December 9, 2026 (Phases, "The two addresses are pointed on launch day, last").

### The glossary

Written and approved on December 4, 2026. The owner chose among the ways offered for eight of its words, and approved the rest as written by merging it. A new or changed word is his to approve.

- **Where it is.** The words are in `sazips/strings/glossary.toml`, and `python -m sazips.glossary` writes the page that lists them, `docs/glossary-es.md`, with what Google read each one back as. A test keeps the page in step with both.
- **What it holds.** 201 terms in nine groups: the fixed terms, the words every page leans on, page names and labels, and, since December 5, 2026, the words the plain names lean on ("The plain names in Spanish", below) and the words each of the four parts of the sentences leans on: the front page, the brief, the receipts and the site's own pages ("The site's sentences in Spanish", below that). The ninth is the words the translation line leans on. The first three, 67 terms, are the ones approved on December 4. Each has the English, one Spanish form and the writer's own English for the Spanish, which is not an independent reading. Some have a sentence that uses the word, so that it is read back in its place and not only alone. A term whose Spanish was changed after it was read back keeps the form that was tried, and the page lists it with what it read as. A file that lists a term twice, or leaves a part out, is refused.
- **Eight choices were the owner's,** each offered with the other ways to say it, what differs, and what Google read each way back as. He took the way proposed for all eight:

  | English | Chosen | Read back as | Not chosen |
  | --- | --- | --- | --- |
  | How the reader is addressed | usted | "you" | tú, which read back the same |
  | offenses reported | delitos reportados | "reported crimes" | delitos denunciados |
  | police calls | llamadas policiales | "police calls" | llamadas de servicio; llamadas a la policía |
  | brief | resumen | "summary" | boletín; informe |
  | receipt | comprobante | "voucher" alone, "receipt" in a sentence | recibo |
  | too few to judge | demasiado pocos para evaluar | "too few to assess" | demasiado pocos para juzgar |
  | flagged | marcado | "marked" | señalado |
  | zip code | código postal | "zip code" | código ZIP |

  The closest was "receipt". "Recibo" read back as "receipt" alone and in a sentence, where "comprobante" alone read back as "voucher". He kept "comprobante": it is a paper that proves something, and "recibo" is what a store hands over, or a bill.
- **The glossary says whether it is approved,** and the day (`approved`, `approved_on`), and its page says so in its first line. A draft says it is a draft. A choice or a group added after that day carries `open = true` until the owner has approved it too, and the page marks it as proposed and counts what is waiting. Once he has, it carries the day instead (`approved_on`), and the page gives the day beside it. A day on something still open, or in a draft, is refused.
- **How the words were picked.** Plain words a neighbor would use, as in English. The city's own Spanish where it has a word, because a reader meets the same words on the city's pages: its Spanish companion to its Police Response dashboard for January to April 2025 says "llamadas de servicio", "delitos reportados" and "reporte policial", and a city memo in Spanish of April 1, 2026 says "oficiales de SAPD" and uses "agentes" for federal agents. Each was read in part on December 4, 2026. No word that judges a place or alarms, and a test holds the proposed words to that.
- **Not in it.** The plain names for kinds of call and types of offense, 173 of them, which came next ("The plain names in Spanish", below). Nor the sentences, which are written a part at a time ("The site's sentences in Spanish", below that), nor the line that says a page is a translation. Each is the owner's to approve.

### Reading the Spanish back

Chosen December 4, 2026.

**What was found.** The review the owner chose on November 25 has Google Translate turn each Spanish string back into English. Asked from the workspace the site is written in, Google Translate's page answered with a refusal, HTTP 429, at both addresses tried: its check for automated traffic. The refusal was not worked around.

**The three ways considered:**

| Way | What it takes | What it changes |
| --- | --- | --- |
| 1. Google's Cloud Translation, the service Google offers to programs. Chosen | A Google Cloud account with billing turned on, and one key kept as a secret of the repository | The step names Cloud Translation, not Google Translate |
| 2. Google Translate's own page in the owner's browser, driven for him | The owner at his computer, now and each time words are added | Nothing |
| 3. An open-source translator run where the site is written, Argos Translate | One file of 285 MB from the project's host | The step names another system, and a weaker reader: more strings would come back wrong through its fault |

The owner chose the first. It is Google's, it answers a program, and a job can run it without him. Google's price list, read that day, gives the first 500,000 characters a month free and $20 a million after. The glossary's Spanish is 2,393 characters. The site's English strings are 63,188, so its Spanish would be about 80,000.

Cloud Translation is not claimed to give word for word what Google Translate's page gives. A page that says how the Spanish was checked says "Google's Cloud Translation".

**How it works.**

- **One command,** `python -m sazips.readback`, with the standard library only. It asks Google for every Spanish text the record does not hold, from Spanish to English, as plain text. It reads the glossary (`--glossary`) and, since December 5, 2026, the plain names (`--names`) and the site's sentences, each filled as a reader meets it (`--sentences`).
- **The record** is the `read-back` branch: `es-en.json` holds each Spanish text, Google's English for it and the day it was asked, and `status.json` says how the last run ended. A text is sent once. Its reading is never asked for again or changed, so the record also shows what a word read as on the day it was chosen.
- **A reading reaches a pull request as a copy,** `sazips/strings/readback.json`, taken from the record with `--take`, which asks Google nothing and needs no key. The job then holds the copy to the record: a Spanish text with no reading in the copy, or with a reading or a day that is not the record's, fails the run. So a pull request cannot carry a reading Google did not give.
- **The job** is `.github/workflows/read-back.yml`. It runs for a pull request that touches the glossary, the Spanish strings file, the copy, the four modules or the job itself, and by hand. Since a sentence is read back filled by the site's own code, it also runs for one that touches that code, the English strings file or the counts pinned for the tests: any of them can change what a reader meets. It never runs for a fork. It may write the `read-back` branch and nothing else: no issue, no pull request, no page.
- **The key** is one secret of the repository, `GOOGLE_TRANSLATE_KEY`, handed to the one step that asks. It goes to Google in a header, never in an address, and it is never printed or written. A refusal is recorded as its number and Google's own codes for it, never as Google's sentence, so the record shows why a run failed without the log.
- **The status counts what Google read,** texts and characters, on a run that fails as on one that passes, so the record of what was used is whole.
- **A run sends at most 100,000 characters,** and refuses whole when it would send more, so a mistake cannot run up a bill. One request holds at most 100 texts and 4,500 characters: Google takes 128 texts and recommends at most 5,000 characters, by its documentation as read on December 4, 2026.
- **What is read back for the glossary** is every Spanish text in it: each word proposed, each other way, each sentence that uses one, and each form that was tried and dropped. 111 texts when it was approved, and 233 since the words for the names and for the front page were added.

**What reading back shows, and what it cannot.** It shows a Spanish text whose meaning has moved: the owner sets the English that came back beside the English that went in, and reads no Spanish. It cannot show Spanish grammar, such as a word that should change with "delitos" or "llamadas". It cannot show tone: "usted" and "tú" read back as the same "you". It is not a native reader's review, which is why every Spanish page says it is a translation.

**The first reading.** The owner made the key on the evening of December 4, 2026, and Google read all 109 Spanish texts of the glossary, 2,393 characters. The record dates them December 5, because the job's clock is UTC. Google took the key in the header.

Two words did not come back meaning the same thing, and each was reworked and read again, 191 characters more:

| English | Tried | Read back as | Now | Read back as |
| --- | --- | --- | --- | --- |
| What was counted | Qué se contó | "What was said" | Qué se incluyó en el conteo | "What was included in the count" |
| the city's files | los archivos de la ciudad | "the city archives" | los archivos de datos de la ciudad | "the city's data files" |

"Contar" is both to count and to tell, which the writer had not seen. That is the kind of fault this step is for.

What else it showed:

- **Most words came back as the English or a word that means the same:** "usual range", "unusually high", "above its usual range", "police calls", "too few to assess", "two months in a row".
- **"Delitos" comes back as "crimes".** Spanish has one plain word where English has "offenses" and "crime", so "offenses reported" and the heading "Reported crime" are both "delitos reportados".
- **A word alone and in a sentence can read differently.** "Comprobante" alone came back "voucher", and "Ver el comprobante completo" came back "View full receipt". "Rango habitual" alone came back "usual range", and in a sentence once as "Typical range". A sentence is the better test, which is why each is read back filled in.
- **"Usted" and "tú" came back the same,** word for word, as expected.
- **No word for "flagged" comes back as "flagged".** "Marcado" came back "marked", and "señalado" came back "indicated" alone and "listed" in a sentence.

**Not built.** The Spanish site itself, which is built in steps ("Building the Spanish site", below). Its sentences are written in four parts and the line that says a page is a translation in a fifth, each read back filled as a reader meets it, and a test holds every Spanish string to its reading ("The site's sentences in Spanish" and "The line that says a page is a translation", below).

**What was checked.** 24 tests for the command and the glossary, and three for the job, with a stand-in for Google that keeps what it was sent. Broken 70 ways in a scratch copy, each was noticed by a test, once two checks were added: that a text given twice is sent once, and that what was tried for a term is a list and not one word. One of the tests searches everything a run prints or writes for the key, with Google refusing and with Google saying the key back. The job's first run, with no key, wrote "no key" to the record's status, which showed that its checkout, its one permission and its push work. With the key it failed twice more, as it should: once with every reading missing from the pull request's copy, and once with the three new ones missing. It passed when the copy held all 111.

The reviewer found one fault: when Google answered one request and refused the next, the run's status said it had sent nothing, though the readings it was given were kept. The counts are now kept as each request is answered, and a test refuses the second request to hold it.

### The plain names in Spanish

Written December 5, 2026, and **approved by the owner that day**, as each English name was: he took the way proposed for each of the seven choices below, and merging the names approved the rest as written. The file says so and gives the day (`approved`, `approved_on`), its page says so in its first line, and a file that says it is approved and gives no day is refused. A new or changed name is his to approve.

- **Where they are.** `sazips/strings/es.toml`, the Spanish strings file, which so far holds only the names and how a count of a kind of call is said. No page is built from it yet. `python -m sazips.names` writes `docs/names-es.md`, which sets each name beside its English and beside what Google read it back as, and a test keeps the page in step.
- **What it holds.** 174 names: 24 types of offense and 150 kinds of call, each under the city's own name for it, as in the English file. It was 173 until "Forced entry alarm" was added on the city's answer of December 21, 2026 (below, "Two names from the city's answer"). A file that names anything the English file does not, leaves one out, or lists them in another order is refused. A kind of call with no plain English name has no Spanish one either.
- **Each name is read back three ways,** because a word alone can come back as another sense of itself: as its label, as a count of one, and inside a sentence. A kind of call is read as "1 llamada sobre pelea" and "El código postal 78216 tuvo 11 llamadas sobre pelea en octubre." A type of offense is read with its article, "Los hurtos estuvieron por encima de su rango habitual en octubre." Those sentences are in the Spanish file and no page shows them.
- **An offense says how a word beside it agrees:** whether it is feminine and whether it is plural, which give "el", "la", "los" or "las". Reading back cannot check those, since English has one "the". A test holds them to the ending of the name's first word.

**The words the names lean on** are in the glossary, as a group of their own, so that each is said one way in every name:

| English | Spanish | Why |
| --- | --- | --- |
| assault | agresión | The Texas courts' glossary for interpreters gives it. "Asalto" is in no name: it is read two ways, as an assault and as a holdup |
| robbery | robo con violencia | "Robo" alone is any stealing |
| theft | hurto | The courts' word for taking without force |
| burglary | robo con allanamiento | The city's own name for it is "Breaking & Entering" |
| violation, of a law or an order | infracción, incumplimiento | Never "violación", which is the word for rape |
| rape | violación | In a count, "la violación de una persona" |
| in progress | en curso | |
| gun, knife | arma de fuego, cuchillo | |
| crash | choque vehicular | "Choque" alone read back as "shock" |
| a call about | llamada sobre | Not "llamada por" |

**What the readings found.** Four readings on December 5, 2026. The first found the faults below, and each was reworked and read again. What was tried is kept in the two files, and the two pages list it with what it read back as.

| English | Tried | Read back as | Now | Read back as |
| --- | --- | --- | --- | --- |
| a count of calls | 1 llamada por pelea | "1 call per fight" | 1 llamada sobre pelea | "1 call about a fight" |
| calls reporting a rape | 11 llamadas que reportan una violación | "11 calls reporting a violation" | 11 llamadas que reportan la violación de una persona | "11 calls reporting the rape of a person" |
| the same, a second try | 11 llamadas que reportan una violación sexual | "11 calls reporting sexual assault" | as above | |
| Major crash | Choque grave | "Severe shock" | Choque vehicular grave | "Serious vehicle collision" |
| Traffic stop | Parada de tránsito | "Transit stop" | Detención de tránsito | "Traffic stop" |
| Patrol-by | Paso de patrulla | "Patrol step" | Ronda de patrulla | "Patrol round" |
| Wanted person | 1 llamada sobre persona buscada | "1 call about a missing person" | Persona buscada por la policía | "Person wanted by police" |
| Weather related | Asuntos del clima | "Climate issues" | Asuntos del estado del tiempo | "Weather issues" |
| Assist an outside agency | 11 llamadas por asistencia a una agencia externa | "calls for assistance from an external agency" | Ayuda a una agencia externa | "Help an external agency" |
| Officer in trouble in progress | Oficial en peligro en curso | "Officer in danger ongoing" | Oficial en problemas en curso | "Officer in trouble" |
| Assault, inside a sentence | La agresión estuvo por encima de su rango habitual | "The aggression was above its usual range" | Los delitos de agresión estuvieron por encima de su rango habitual | "Assault crimes were above their usual range" |
| Bribery, inside a sentence | El soborno estuvo por encima de su rango habitual | "The bribe was above its usual range" | Los sobornos estuvieron por encima de su rango habitual | "Bribes were above their usual range" |

- **"Por" reads two ways.** "11 llamadas por persona sospechosa" is 11 calls about a suspicious person, and also 11 calls for each suspicious person. It came back as "per" for 19 names. "Sobre" came back as "per" for none.
- **An offense that can be counted is said in the plural inside a sentence.** "El soborno" and "el incendio provocado" came back as "The bribe" and "The arson", as if there had been one. "Los sobornos" and "los incendios provocados" came back as "Bribes" and "Arson".
- **Rape is not softened.** "Violación sexual" cannot be misread, and it came back as "sexual assault", which is a wider and softer word in English. "La violación de una persona" cannot be misread either, and came back as rape. The label is "Violación", which alone came back as "Rape". Suicide is "Suicidio", a death is "Muerte", and a sexual offense against a child is "Delito sexual contra un menor".

**What came back in other words and was kept.** 82 of the 173 labels came back as the English, word for word. Most of the rest came back in another order or with a near word, as "Minor vehicle collision" for "Minor crash". These are the ones a reader of English might stop at:

| English | Spanish | Read back as | Why it stands |
| --- | --- | --- | --- |
| High water | Inundación | "Flood" | The plain word for water over a road |
| Vehicle break-in | Robo al interior de un vehículo | "Theft from inside a vehicle" | Kept apart from "Robo de vehículo", the theft of the vehicle |
| Criminal mischief | Daños en propiedad ajena | "Damage to other people's property" | The Texas courts' Spanish for it |
| Assist the public | Ayuda al público | "Public assistance" | Help to the public. "Asistencia al público" read back the same |
| Panhandling | Mendicidad | "Begging" | |
| Holdup alarm in progress | Alarma de atraco en curso | "Robbery alarm in progress" | |
| Disturbance | Disturbio | "Riot" alone, "disturbance" in a sentence | One of the owner's choices |
| Family violence | Violencia familiar | "Domestic violence" | One of the owner's choices |
| Weapons | Armas | "Arms" alone, "weapons" in a sentence | |

**Seven choices were the owner's,** added to the glossary with the other ways to say each and what Google read each way back as. On December 5, 2026 he took the way proposed for all seven:

| English | Chosen | Not chosen |
| --- | --- | --- |
| assault | agresión | asalto |
| robbery | robo con violencia | atraco; robo a mano armada |
| theft | hurto | robo |
| burglary | robo con allanamiento | allanamiento de morada; robo a casa o negocio |
| family violence | violencia familiar | violencia intrafamiliar; violencia doméstica |
| rape | violación, and in a count "la violación de una persona" | violación sexual; caso de violación |
| disturbance | disturbio | altercado |

The glossary gives that day on each of the seven and on the group of words the names lean on, which he approved with them.

**Two names from the city's answer.** The city said what two labels mean on December 21, 2026 (Trust and corrections, "The city's answer"), and the owner chose an English name for each the next day. Their Spanish was written from the names already on file: "Infracción de ordenanza de clase C" beside "Infracción de ordenanza", and "Alarma de entrada forzada" beside "Alarma de incendio". Google was sent six texts, 325 characters: each name alone, as a count of one and in a sentence. Each came back as it went in. "Alarma de entrada forzada" read "Forced entry alarm", and in a sentence "Zip code 78216 had 11 calls about forced entry alarms in October." "Infracción de ordenanza de clase C" read "Class C ordinance violation", and in a sentence "Zip code 78216 had 11 calls regarding Class C ordinance violations in October." Neither was reworked. The three texts of the name it replaces, "Infracción de ordenanza C", are out of the repository's copy of the readings and stay in the record. Each name is the owner's to approve, and he does by merging the pull request that adds them.

**What reading back could not show.** Whether "hurto" sounds bookish to a reader in San Antonio, whether "disturbio" sounds like unrest in the street, and whether a name's gender is right. Those rest on the writer and on the sources named in "The glossary".

**What was checked.** 16 tests for the names, with a stand-in for Google. Seven of them hold the names themselves to the choices above: "violación" in a rape's name and no other, no "asalto", the glossary's word wherever the English has its term, "en curso" exactly where the English says "in progress", and "llamada" for one and "llamadas" for more. Broken 55 ways in a scratch copy, the approval's lines among them, each was noticed by a test. The job failed after each reading, as it should, until the pull request's copy held every reading, and then passed.

Google has now been sent 1,016 texts in all, 45,832 characters, the glossary's included.

### The site's sentences in Spanish

The Spanish strings file is written a part at a time, and each part is the owner's to approve. Part 1 was written on December 5, 2026, and **approved by the owner that day**: he took the way proposed for each of the six choices below, and merging the part approved the rest as written. Part 2, the brief, was written the same day and **approved by the owner that day** too, with five choices of its own: it has its own section below ("Part 2: the brief"). Part 3, the receipts, was written and **approved by the owner that day** as well, with three choices ("Part 3: the receipts"). Part 4, the site's own pages, was written the same day and **approved by the owner that day** as well, with four choices ("Part 4: the site's own pages"). With it every string of the English file has its Spanish. A new or changed sentence is his to approve.

- **What a part is.** A part names the tables of the English strings file it holds (`[[part]]` in `sazips/strings/es.toml`) and holds every string of them, under the English key and with the English fields. A file that leaves a string out, adds one, drops or adds a field, or shortens a list is refused. So is a part that is neither open nor dated: it carries `open = true` until the owner approves it, and then the day, `approved_on`.
- **Part 1 is the front page and the words every page shares:** 248 strings under 17 tables. They are the front page's sentences and labels, the words that are the list of every zip's own, the not-found page, the title of a shared link's card, and the parts every page's sentences are filled with: numbers as words, months, hours, dates, a change against last year, a share, a usual range beside a count, lists and patrol areas.
- **Part 2 is the brief:** 350 strings under 65 tables. They are the brief's opening sentences, reported crime, police calls, the kinds of call, the waits, how calls end, the comparison with the city, the map's words, "How to read this", a zip whose crime is too few to judge, the "Look further" block and the brief's copy as text.
- **Part 3 is the receipts:** 149 strings under 46 tables. They are the receipt for a flagged zip, for a zip's calls, for one kind of call and for the city's own total, the letter that "Report a problem" starts, and the receipt's copy as text.
- **Part 4 is the site's own pages:** 293 strings under 86 tables. They are the methods page, the questions page, the About page and the corrections log, the copies as text of those pages, of a front page and of a list of every zip, the index for agents, and the line that says how to cite a page, which a brief's and a receipt's copy as text take too.
- **The line that says a page is a translation** is a part of its own, seven strings under one table, written on December 5, 2026 ("The line that says a page is a translation", below). No page is built from the file until the Spanish site is.
- **The page.** `python -m sazips.spanish` writes `docs/sentences-es.md`, which sets each string beside its English and beside what Google read it back as. A test keeps the page in step with the two strings files and the readings.

**How a string is read back.** Filled, as a reader meets it, by the site's own code.

- **A sentence** is filled with the figures of its most recent real use over the counts pinned for the tests: the catalogue's own examples, run with the Spanish words. 39 of part 1's 58 sentences have one. The other 19 have not been needed in any month on record. They are filled with made-up figures that add up, a count above, inside or below its range as the sentence says, and the page says which sentences those are.
- **A part of a sentence** is read alone and in its place, because a word alone can come back as another sense of itself. A change against last year, a share, a usual range and a patrol area each stand in a sentence that is in the Spanish file only to read them back, and no page shows it. A card's count and its reading stand in a card's title.
- **A number word** is read alone and before a noun, a month alone and in a date, and a short month only with its year, as a chart's axis writes it: alone, "mar" is the sea.
- **A fixed label** is read as it is.
- **The Spanish words are laid over the English ones** to run the code, so a sentence of a part not written yet comes out half English. Each English string is marked, a text with a mark in it is never read back, and a part that leans on a string the file does not hold is refused.
- That makes 322 texts, and 14 more that were tried and dropped. A test holds every one to a reading in the pull request's copy, and the job holds the copy to the record.

**What the readings found.** Four readings on December 5, 2026. 102 of the 285 texts that have English beside them came back as the site's own English, word for word. Most of the rest came back in other words that mean the same, as the glossary's own readings had shown: "postal code" for zip, "marked" for flagged, "summary" for brief, "reported crimes" for offenses reported. These ten did not. Each was reworked and read again, and what was tried is kept in the file and listed on the page with its reading.

| English | Tried | Read back as | Now | Read back as |
| --- | --- | --- | --- | --- |
| About eight are in any month, by chance. | Cerca de ocho lo están en cualquier mes, por azar. | "About eight of them are flagged in any given month, by chance." | Alrededor de ocho quedan fuera de su rango en cualquier mes, por azar. | "Around eight of them fall outside their range in any given month, by chance." |
| Offenses a day in 78240 over fourteen months. | Delitos por día en 78240 durante catorce meses. | "Crimes per day totaled 78,240 over fourteen months." | Delitos por día en el código postal 78240 durante catorce meses. | "Crimes per day in zip code 78240 over fourteen months." |
| Its count of offenses is in the list of every zip. | Su número de delitos está en la lista de todos los códigos postales. | "Its crime rate is listed for all ZIP codes." | El número de delitos reportados en ese código postal se puede ver en la lista de todos los códigos postales. | "The number of crimes reported in that ZIP code can be seen in the list of all ZIP codes." |
| below its usual 269 to 334 for a second month | por debajo de su rango habitual de 269 a 334 por segundo mes | "below its usual range of 269 to 334 per second month" | por debajo de su rango habitual de 269 a 334 por segundo mes seguido | "below its usual range of 269 to 334 for the second month in a row" |
| About two of every three calls | Cerca de dos de cada tres llamadas terminaron sin un reporte escrito. | "Nearly two out of every three calls ended without a written report." | Alrededor de dos de cada tres llamadas terminaron sin un reporte escrito. | "About two out of every three calls ended without a written report." |
| This page counts them as they were on November 25, 2026 | Esta página los cuenta tal como estaban el 25 de noviembre de 2026 | "This page shows them as they stood on November 25, 2026" | Esta página hizo su conteo con los registros tal como estaban el 25 de noviembre de 2026 | "This page compiled its count using records as they stood on November 25, 2026" |
| The dark band on each bar is the zip's usual range. | La franja oscura de cada barra es el rango habitual del código postal. | "The dark band on each bar represents the standard postal code range." | En cada barra, la franja oscura es el rango habitual de ese código postal. | "In each bar, the dark band represents the typical range for that postal code." |
| Pick a zip to see its full brief. | Elija un código postal para ver su resumen completo. | "Choose a postal code to see your full summary." | Elija un código postal para ver el resumen completo. | "Choose a postal code to see the full summary." |
| its usual range and its reading are in one list | su rango habitual y su evaluación están en una sola lista | "its usual range, and its rating are all in one list" | su rango habitual y su lectura están en una sola lista | "its usual range, and its reading are in a single list" |
| Map shapes: U.S. Census Bureau. Independent, not affiliated with the City of San Antonio. | Formas del mapa: Oficina del Censo de EE. UU. Independiente, sin afiliación con la Ciudad de San Antonio. | "Map shapes: Independent U.S. Census Bureau, no affiliation with the City of San Antonio." | Formas del mapa: Oficina del Censo de los Estados Unidos. Independiente, sin afiliación con la Ciudad de San Antonio. | "Map shapes: United States Census Bureau. Independent, no affiliation with the City of San Antonio." |

- **A word that points back is read to the nearest thing.** "Lo están" was meant for "outside their range" and was read as "flagged", which stood nearer. The sentence now says "quedan fuera de su rango" over again.
- **A bare zip beside a count is read as a count.** "El código postal" now stands before it.
- **"Número de delitos" came back as "crime rate",** twice. The site gives no rate. It took a third and a fourth wording before the sentence came back as a count that "can be seen in" the list.
- **"Por" reads two ways again.** After a range of numbers, "por segundo mes" is "per second month", as "llamadas por" was "calls per".
- **"Cerca de" is "nearly",** which is only the low side of "about". "Alrededor de" came back as "about" and "around".
- **"Su" is "its" and "your",** since the reader is "usted". Where it could be either, the sentence does without it.
- **An abbreviation with periods ends a sentence for Google.** "EE. UU." is spelled out.
- **Alone, "San Antonio" came back as "Saint Anthony" and "Fuente" as "Fountain".** In their places they came back as themselves. Both are kept, and both show why a word is read where it stands.

**Where the Spanish does not follow the English word for word, and why.**

- **A month is written small, so no sentence opens with one:** "En septiembre también estuvo por encima de su rango." A front page's card does open with its month, and the code gives that one its capital.
- **"Last October" is "octubre del año pasado".**
- **A count stands after the month, never before it:** "los 25 de octubre" is a day of the month. "Down from 25 last October" is "menos que en octubre del año pasado, cuando hubo 25". A test holds every text to it.
- **A share is feminine,** because what is counted is calls: "una de cada diez llamadas", "la mitad de las llamadas". A share of anything else would need forms of its own.
- **"Usually none" beside a count is "habitualmente cero".** "Ninguno" must agree with what is counted, and the same line serves offenses and calls. It was one of the owner's choices.
- **In the map's words, "Inusualmente alto:" is the legend's own label,** and does not change with how many zips follow it.
- **A card's title keeps the fixed term whole:** "por debajo de su rango habitual de 269 a 334", where the English shortens it to "below its usual 269 to 334". Spanish has no short form that is still Spanish. The title of the receipt for 78240 in October 2026 is 118 letters where the English is 91, so an app that cuts a title cuts the Spanish sooner.
- **An hour is "1 p.m."** A number keeps its comma and a decimal its point, as Spanish in Mexico and in the United States writes them.
- **The patrol areas are compass points, and are translated:** Norte, Sur, Este, Oeste, Noroeste. Central is Central. Downtown keeps the city's name, and was one of the owner's choices.

**Three small changes to the code,** none of which changes an English page:

- A short month with its year has a form of its own, `dates.month_short`, because Spanish writes "oct 2026" on an axis and "octubre de 2026" in a sentence. English writes both the same way.
- A front page's card gives the month that opens its title a capital.
- An offense's name with no form of its own for a sentence is said as its label with a small first letter, as a kind of call's already was. The Spanish names leave that form out where it is the label.

**Six choices were the owner's,** each in the glossary with the other ways to say it and what Google read each way back as. On December 5, 2026 he took the way proposed for all six:

| English | Chosen | Not chosen | What turned it |
| --- | --- | --- | --- |
| ranking | ranking | clasificación; lista de posiciones | Every page says the site is not one. "Ranking" is the word Spanish-language news uses. "Clasificación" also means sorting into classes |
| a reading: what the rule found for a zip | lectura | evaluación; resultado | "Evaluación" came back as "its rating", and a rating is what the site does not give |
| the site's line, "Police data, zip by zip" | Datos policiales por código postal | Datos policiales, código postal por código postal | Said twice, "código postal" runs to 49 letters under the name |
| Downtown, the patrol area | Downtown | Centro | "Centro" is one letter from "Central", which is another area |
| usually none, beside a count | habitualmente cero | habitualmente ninguno; habitualmente no hay | "Ninguno" agrees with offenses and not with calls |
| a second month | por segundo mes seguido | por segundo mes; por segundo mes consecutivo | "Por segundo mes" came back as "per second month" |

The last one changes a word he approved on December 4, 2026. The glossary's term is "por segundo mes seguido" from here on, and the form it had is kept with its reading. The glossary gives the day on each of the six and on the group of words the front page leans on, which he approved with them.

**Left for the build of the Spanish site,** and none of it a word:

- A label that opens with a month, as the masthead's "octubre de 2026" does, takes its capital from the builder. A test names the one string that waits on that.
- The dated postmark is a picture, and its month is drawn in English letters: "JAN", "APR", "AUG" and "DEC" are not Spanish. Drawn in Spanish since December 6, 2026 ("Building the Spanish site", step 3).
- "12 a.m." is two letters longer than "12 am" on a chart's axis, and a card's title is longer too. Both need a look on a phone.

**Found in the English on the way, and fixed the same day.** When exactly one of several flagged zips moved with the city, the front page would have said "One of the three flagged zips were low along with the city." No month on record has needed that sentence. Since December 5, 2026 it has a form of its own, in both languages and on both sides of the range: "One of the three flagged zips was low along with the city." and "Uno de los tres códigos postales marcados estuvo bajo, junto con la ciudad." The Spanish takes a comma that the other forms do not. Without it Google read "estuvo bajo junto con la ciudad" as "was located along with the city", and with it as "was low, along with the city". The other forms say "estuvo bajo junto con la ciudad" too, had come back as "was low", and stand as approved. Which sentence is said is tried with a stand-in for an edition, for one, two, three and twelve flagged zips and each number of them that moved, and broken four ways in a scratch copy, each noticed by a test. The two English sentences and the two Spanish ones are the owner's, and merging them approved them.

**What was checked.** 38 tests for the sentences, with a stand-in for Google. Eight of them hold the sentences themselves to rules: a fixed term is said the glossary's way wherever the English has it, nothing is left in English but a name or a code, no sentence opens with a small letter where the English opens with a capital, the reader is never "tú", and no count stands before "de" and a month. Broken 95 ways in a scratch copy, each is noticed by a test. On the first run two were not, a part that names the plain names and a string no part holds, and each got a test. The job failed after each reading, as it should, until the pull request's copy held every reading, and then passed.

Google had by then been sent 1,399 texts in all, 66,727 characters.

#### Part 2: the brief

Written on December 5, 2026, and **approved by the owner that day**: he took the way proposed for each of the five choices below, and merging the part approved the rest as written. The part, the five choices and the group of words the brief leans on in the glossary each give the day.

**How it is read back.** The same way as part 1, with more of it real.

- **118 of its 157 sentences have a real use** over the pinned counts and are read as the site last said them. 24 have not been needed in any month on record and are filled with made-up figures that add up. 15 take no figure and are read as they are.
- **A made-up count sits on the side its sentence names.** A kind of call is 12 against a usual 3 to 9, or 2 where the sentence says below. A zip too few to judge has 3 offenses against 2 to 9. A test holds every string that states a range to it, 31 below, 31 above and 10 inside.
- **A part of a sentence stands in the brief's own sentence.** One kind of call in the list of kinds outside their range. A count in the words read aloud in place of a chart. Seconds and minutes in the comparison with the city. What a zip is besides San Antonio in the map's caption. A type's change, "9% menos", stands in a line that is in the Spanish file only to read it back.
- **Each hour is read alone and inside a sentence,** all 24 of them, because Spanish says "la 1 p.m." and "las 2 p.m.".
- **A line of the copy as text** is read with a brief's own smaller lines in it, as the copy writes them.
- That makes 416 texts for part 2, and 33 more that were tried and dropped. With part 1 there are 738.

**What the readings found.** Three readings on December 5, 2026. 51 of the 406 texts with English beside them came back as the site's own English, word for word, and most of the rest in other words that mean the same. 31 strings did not, and each was reworked and read again. What was tried is kept in the file and listed on the page with its reading. The ones that taught something:

| English | Tried | Read back as | Now | Read back as |
| --- | --- | --- | --- | --- |
| so each has its own row | así que cada uno tiene su propia fila | "so each one has its own queue" | así que cada uno tiene su propia fila en la tabla | "so each one has its own row in the table" |
| a patrol past an address | una ronda de patrulla por una dirección | "a patrol round in a given direction" | un patrullaje frente a un domicilio | "a patrol outside a residence" |
| Open this record at the city | Abrir este registro en el sitio de la ciudad | "Open this registration on the city website" | Abrir 1 registro en el sitio de la ciudad | "Open 1 record on the city website" |
| no record | sin registro | "without registration" | sin registros | "no records" |
| Open the city's dashboard | Abrir el tablero de la ciudad | "Open the city board" | Abrir el tablero de datos de la ciudad | "Open the city data dashboard" |
| What people call about, and how it ends | Por qué llama la gente, y cómo termina | "Why do people call, and how does it end?" | De qué tratan las llamadas, y cómo terminan | "What the calls are about, and how they end" |
| No bar: under 50 timed calls | Sin barra: menos de 50 llamadas con espera registrada | "No bar: fewer than 50 recorded calls on hold" | Sin barra: menos de 50 llamadas con una espera registrada | "No bar: fewer than 50 calls with a recorded wait" |
| September was below it too. | En septiembre también estuvieron por debajo. | "September was also below average." | En septiembre también estuvieron por debajo del rango. | "September was also below the range." |
| the usual range, the lowest and highest of the 12 months before September | el rango habitual, el más bajo y el más alto de los 12 meses anteriores a septiembre | "the usual, lowest, and highest ranges for the 12 months prior to September" | el rango habitual, que va del mes más bajo al más alto de los 12 meses anteriores a septiembre | "the typical range, from the lowest to the highest month of the 12 months prior to September" |
| a percent from 30 offenses the year before | como porcentaje a partir de 30 delitos el año anterior | "based on a number of crimes exceeding 30 in the previous year" | como porcentaje cuando hubo 30 delitos o más el año anterior | "when there were 30 or more crimes in the previous year" |
| Two hours have enough calls to judge. | Dos horas tienen suficientes llamadas para evaluar. | "Two hours is enough time for calls to be evaluated." | Dos horas del día tienen suficientes llamadas para evaluar. | "Two hours of the day provide enough calls for evaluation." |
| Waits cover the 59% of calls with a recorded arrival. | Las esperas abarcan el 59% de las llamadas que tienen una llegada registrada. | "Waiting accounts for 59% of calls with a recorded arrival." | Las esperas se calculan con el 59% de las llamadas, las que tienen una llegada registrada. | "Waiting times are calculated using 59% of calls, those with a recorded arrival." |
| So crime here is called out only when a change is more than luck could explain. | Por eso aquí los delitos se señalan solo cuando un cambio es más de lo que el azar podría explicar. | "That's why crimes are only reported here when a change is more than chance could explain." | Por eso esta página señala un cambio en los delitos de aquí solo cuando es más de lo que el azar podría explicar. | "That's why this page only points to a change in crime here when it's more than chance could explain." |
| These average fewer than 30 calls a month here. | Estos promedian menos de 30 llamadas al mes aquí. | "These callers average fewer than 30 calls per month here." | Estos tipos de llamada promedian menos de 30 llamadas al mes aquí. | "These types of calls average fewer than 30 calls per month here." |
| the zip averages fewer than 30 a month of that measure | el código postal promedia menos de 30 al mes en esa medida | "the zip code averages fewer than 30 changes per month in that metric" | el código postal tiene en promedio menos de 30 al mes de lo que se cuenta | "the postal code has, on average, fewer than 30 cases per month being counted" |
| land outside any city | terreno fuera de toda ciudad | "outside the city limits" | terreno que no pertenece a ninguna ciudad | "land that doesn't belong to any city" |

- **A word with two senses takes the wrong one beside calls.** "Fila" is a row and a queue, "dirección" an address and a direction, "tablero" a dashboard and a board. Each now says which: a row "en la tabla", an address as "un domicilio", "tablero de datos".
- **One "registro" is a registration.** The plural came back as "records" every time, as the glossary has it. The button for one record now gives the count, "Abrir 1 registro", and an empty cell says "sin registros".
- **"Por qué llama la gente" is "why people call".** It is good Spanish for what people call about, and the site never says why. The heading now asks what the calls are about.
- **"Llamadas con espera registrada" came back three times as calls on hold,** because "llamada en espera" is one. With "una" before "espera", none of the eleven sentences that have it came back that way. It was one of the owner's choices below.
- **"Por debajo" alone drifts.** It came back as "below average" and as "lower". The sentence now says "por debajo del rango".
- **Three things after a comma are read as a list.** "El rango habitual, el más bajo y el más alto" came back as three ranges.
- **"A partir de 30" came back as "exceeding 30",** which leaves 30 out. It is now "30 delitos o más".
- **A verb with no noun finds one.** "Estos promedian" came back as "these callers average", and "promedia menos de 30 al mes" as "fewer than 30 changes per month", twice. Each now names what is counted.
- **"Se señalan", said of crimes, came back as "are reported".** The page is now the one that points: "esta página señala un cambio".
- **One reading is still loose.** In a map's caption for a zip whose rest is only land, "terreno que no pertenece a ninguna ciudad" came back as "land outside the city limits". Alone, and in the four other sentences that have it, it came back as "land that does not belong to any city". The wording is kept, as "San Antonio" was in part 1.

**Where the Spanish does not follow the English word for word, and why.**

- **A word agrees with what is counted.** Offenses are masculine and calls are feminine: "los delitos reportados fueron bajos", "las llamadas policiales fueron bajas", "las llamadas policiales aquí son demasiado pocas para evaluar". A kind of call is a "tipo", so "uno estuvo inusualmente alto".
- **A kind in a list is "un número inusualmente alto":** "12 llamadas sobre pelea, un número inusualmente alto, por segundo mes seguido por encima del rango habitual de 3 a 9". It agrees with one call and with many alike.
- **A month that is the subject of a sentence is "el mes de octubre",** so that no sentence opens with a small letter: "El mes de octubre quedó por debajo del rango habitual."
- **A count stands after the month:** "October's 96 were inside their usual range" is "en octubre hubo 96, dentro de su rango habitual".
- **An hour takes its article in a sentence:** "alrededor de la 1 p.m.", "alrededor de las 4 p.m.". On a chart's axis it takes none.
- **A wait is named again where the English leaves it out:** "Other hours ran 11 to 39" is "En las otras horas fue de 11 a 39".
- **"Is counted" is "entra en el conteo",** because "contar" is also to tell, as part 1 found.
- **"Your council member" has no "su":** the city's lookup "dice quién es el concejal y cuál es la asociación de vecinos de una dirección".
- **A change beside a type of offense is "9% menos", "9% más", "al mismo nivel"** and "25 el año anterior".
- **"Look further" is "Para saber más",** and the heading over the waits is a question, "¿Cuánto dura la espera?".

**Two changes to the code,** neither of which changes an English page:

- **An hour inside a sentence has a form of its own,** `brief.hours.said`, 24 words in each language. English writes them as a chart's axis does, and a test holds its two lists to being the same. `Words.hour(hour, said=True)` reads them, and the sentences under "Typical wait by hour of the call" ask for them.
- **The Spanish file's reader takes a part that holds a table with the plain names' own strings in it.** How a count of a kind of call is said sits under `brief.`, was approved with the names, and is no part's.

**Five choices were the owner's,** each in the glossary with the other ways to say it and what Google read each way back as. On December 5, 2026 he took the way proposed for all five:

| English | Chosen | Not chosen | What bore on it |
| --- | --- | --- | --- |
| called out: named on a page because it is outside its range | se señala | se destaca; se menciona | "Se destaca" came back as "stands out", which the site never says of a place. "Se menciona" is only to mention |
| timed calls | llamadas con una espera registrada | llamadas cronometradas | The first says what the city has, a wait on record. The second is shorter and came back as "timed calls" every time. It is a stopwatch's word |
| council member | concejal | miembro del concejo municipal | One plain word against a city notice's four |
| The month in five sentences | El mes en cinco oraciones | El mes en cinco frases | Both came back the same. "Oración" is the grammar word and also a prayer. "Frase" is also a phrase |
| the reading "too few to judge", as the label under police calls | Demasiado pocos para evaluar, one form for every count | a second form for calls, Demasiado pocas para evaluar | Calls are feminine, so the second is better Spanish. The data file lists each of the rule's six readings once, with one form of the site's words for each, and a second form would change that settled shape |

**Left for the build of the Spanish site,** besides what part 1 left:

- The slowest hour is set in bold on a brief, and in Spanish the bold takes in the article: "alrededor de **la 1 p.m.**".
- Several labels are longer than the English: "Demasiado pocos para evaluar", "3 de cada 4 en", "Espera típica según la hora de la llamada". Each needs a look at 320 px.

**What was checked.** 43 tests for the sentences. The rules that hold the sentences themselves now cover the brief: "too few to judge" is "demasiado pocos" or "demasiado pocas" and nothing else, a second month is "por segundo mes seguido", and a string that opens with "¿" opens with a capital after it. Broken 117 ways in a scratch copy, 22 of them new for the brief, each is noticed by a test. Two of the older ways no longer matched the code they break and were written again. The job failed after each reading, as it should, until the pull request's copy held every reading, and then passed.

Google had by then been sent 1,935 texts in all, 121,481 characters.

#### Part 3: the receipts

Written on December 5, 2026, and **approved by the owner that day**: he took the way proposed for each of the three choices below, and merging the part approved the rest as written. The part, the three choices and the group of words the receipts lean on in the glossary each give the day.

**How it is read back.** As parts 1 and 2 are.

- **67 of its 101 sentences have a real use** over the pinned counts. 24 have not been needed and are filled with made-up figures, and 10 take no figure.
- **A made-up receipt is a flag.** A zip has 247 offenses against a usual 269 to 334, or 351 where the string says high. A kind of call has 2 against 3 to 9, a usual count of one number, or none before. The side is the nearest word in the string's own key that names one. A kind the zip had none of is a tenth of a call a day, not eight.
- **A type of offense is read with its article,** alone and as the subject of the sentence that names a type, once for each gender and number a name can have: "el vandalismo", "los hurtos", "la falsificación", "las infracciones de armas".
- That makes 153 texts for part 3, and 8 more that were tried and dropped. With parts 1 and 2 there are 891.

**What the readings found.** Two readings on December 5, 2026. 25 of the 151 texts with English beside them came back as the site's own English, word for word, and most of the rest in other words that mean the same. Eight strings did not:

| English | Tried | Read back as | Now | Read back as |
| --- | --- | --- | --- | --- |
| What drove it | Qué lo movió | "What moved him" | Qué movió el número | "What moved the number" |
| fewer stops and patrols by police | la policía hace menos detenciones y patrullajes | "the police are making fewer arrests and patrolling less" | la policía hace menos detenciones de tránsito y patrullajes | "the police are making fewer traffic stops and patrols" |
| So each month also had to be lower than luck could explain | Por eso cada mes también tuvo que ser más bajo de lo que el azar podría explicar | "each month's crime rate also had to be lower than what chance alone could explain" | Por eso el conteo de cada mes también tuvo que ser más bajo de lo que el azar podría explicar | "the count for each month also had to be lower than what chance alone could explain" |
| Most of the drop is in one kind of call: disturbance. | La mayor parte de la baja está en un tipo de llamada: disturbio. | "Most of the low call volume is in one type of call: disturbance." | La mayor parte de la baja está en un solo tipo de llamada: disturbio. | "Most of the downturn is in a single type of call: disturbance." |
| For: the whole city | Para: toda la ciudad | "To: the entire city" | Sobre: toda la ciudad | "About: the entire city" |
| SA Zips receipt · zip 78216 · October 2026 | SA Zips · comprobante del código postal 78216 · octubre de 2026 | "SA Zips · proof of postal code 78216 · October 2026" | SA Zips · comprobante · código postal 78216 · octubre de 2026 | "SA Zips · receipt · postal code 78216 · October 2026" |

- **A bare "detención" is an arrest.** "Detención de tránsito" is the approved name for a traffic stop and came back as one. Alone, in the plural, it came back as arrests, which a stop is not. The sentence now says "detenciones de tránsito".
- **"Lo" alone is a man.** "Qué lo movió" and "Qué lo impulsó" came back as "What moved him" and "What prompted him". The heading now names what moved.
- **"Crime rate" again.** "Cada mes tuvo que ser más bajo" came back as "each month's crime rate". The site gives no rate, and the sentence now says "el conteo de cada mes". The same words for calls and for one kind of call had not come back as a rate, and were changed with it so that the three read alike.
- **In a letter, "Para:" is who it is to.** The line that says a receipt is the whole city's is now "Sobre: toda la ciudad".
- **"Comprobante del código postal" is proof of a postal code.** The four titles of a receipt's copy as text now set their parts apart with dots, as the English does.

**Where the Spanish does not follow the English word for word, and why.**

- **A type of offense takes its article when a sentence names it:** "Los hurtos estuvieron por debajo de su rango habitual en octubre." The names were approved that way, each read back with its article. English names a type bare.
- **"Most of the drop is theft" is "La mayor parte de la baja está en los hurtos".** "En" does not run into the article after it, as "de el" and "a el" would.
- **"Both" and "all three" are "los dos tipos" and "los tres tipos".** A type is a "tipo", so the words agree whatever the gender of the names before them.
- **"It was" and "they were" have no word of their own:** "También estuvo por debajo de su rango habitual en septiembre."
- **A month does not open a label:** "October, by type of offense" is "Por tipo de delito en octubre".
- **"Went the other way" is "fue en sentido contrario".**
- **"Files as" is "clasifica como".** The city's own name for a kind stays in English, in quotes, because it is what a reader will see in the records.
- **"Finding" is "Lectura",** the owner's word of December 5 for what the rule found. It was one of the choices below.

**Two changes to the code,** neither of which changes an English page:

- **A type of offense has a named form,** `receipt.types.named`, four strings for the genders and numbers a name can have. English writes all four as the bare name, and a test holds it to that. `Words.named` picks one, and the sentences under "What drove it" ask for it.
- **A receipt's copy as text says its reading in the receipt's own words,** `ui.receipt.high` and `ui.receipt.low`. It had taken them from the rule, which has them in English only. In English the two are the same words, and a test holds them together.

**Three choices were the owner's,** each in the glossary with the other ways to say it and what Google read each way back as. On December 5, 2026 he took the way proposed for all three:

| English | Chosen | Not chosen | What bore on it |
| --- | --- | --- | --- |
| What drove it, the heading over the month by type | Qué movió el número | De dónde vino el cambio; Qué lo movió; Qué lo impulsó | The first two came back as what they say. The last two came back as "What moved him" and "What prompted him", and "impulsó" is nearer to a cause than the list under it can show |
| Finding, the label before the reading in a receipt's copy as text | Lectura | Hallazgo; Resultado | "Lectura" is the word already chosen for what the rule found. "Hallazgo" reads as a discovery. "Resultado" was set aside for "reading" on December 5 |
| chance check | prueba de azar | prueba de probabilidad; verificación de azar | "Prueba de azar" keeps the glossary's word for luck and came back as "chance test" in the rule. Alone it came back as "random test". "Prueba de probabilidad" is a statistician's word |

**Left for the build of the Spanish site,** besides what parts 1 and 2 left:

- The label over a receipt, "Inusualmente alto" or "Inusualmente bajo", keeps one form on a receipt for calls, as the reading's label does on a brief.
- A receipt's copy as text ends with the line that says how to cite it, which came with part 4.

**What was checked.** 47 tests for the sentences, 1,094 in all. A type's article is tried in "What drove it" with made-up counts, in both languages, and so is a receipt's copy as text. Broken 134 ways in a scratch copy, 17 of them new for the receipts, each is noticed by a test. One of the older ways matched the code in two places after this part and was written again. The job failed after each reading, as it should, until the pull request's copy held every reading, and then passed.

Google had by then been sent 2,130 texts in all, 140,898 characters.

#### Part 4: the site's own pages

Written on December 5, 2026, and **approved by the owner that day**: he took the way proposed for each of the four choices below, and merging the part approved the rest as written. The part, the four choices and the group of words the site's own pages lean on in the glossary each give the day.

It is the last part: 293 strings under 86 tables, and with them every table of the English strings file has its Spanish. They are the methods page, the questions page, the About page and the corrections log, the copy as text of each of those and of a front page and a list of every zip, the index for agents, and the line that says how to cite a page.

**How it is read back.** As parts 1 to 3 are.

- **28 of its 293 strings have a real use** over the pinned counts: the sentences of the methods page and the questions page that carry a figure. 42 are filled with made-up figures, and 223 take no figure.
- **A line of the corrections log is said of a made-up pull.** No pull is pinned yet, so the catalogue has no entry to show. The site's own code says each line of an entry (`sentences.correction`) of a pull made up so that the log says that line of it: no published figure changed, one, or twelve; over two months or a run of five; one other table or three; one reading moved or two. A made-up pull the log says another line of is refused. When the first real note is pinned, the catalogue's examples take their place. It was pinned on December 7, 2026 (How it runs, "The first real month"): the six lines the log says of that pull are read back as it says them, with its figures, and the other seven are still said of a made-up pull.
- **The line that says how to cite a page is said by the site's own code** (`sentences.cite`), once for each of the eleven kinds of page it is written for.
- **A copy's marks are read with a page's own lines between them.** A copy as text sets a label before its words, a zip before its patrol area, a count before its usual range. Each is filled with lines the pages already say, so it is read as a copy carries it.
- That makes 293 texts for part 4, and 45 more that were tried and dropped. With parts 1 to 3 there are 1,184.

**What the readings found.** Five readings on December 5, 2026. 89 of the 293 texts came back as the site's own English, word for word, and most of the rest in other words that mean the same. 29 strings did not:

| English | Tried | Read back as | Now | Read back as |
| --- | --- | --- | --- | --- |
| How SA Zips counts, compares and flags. | Cómo cuenta, compara y marca SA Zips. | "How SA Zips counts, compares, and brands." | Cómo SA Zips cuenta, compara y decide qué queda marcado. | "How SA Zips counts, compares, and decides what gets ticked." |
| Flag line, 9.9 | Línea de marca, 9.9 | "Brand line, 9.9" | Límite para quedar marcado, 9.9 | "Limit to get marked, 9.9" |
| and past the flag line of 10.6, of a month below its range (two strings) | y más allá de la línea de marca de 10.6 | "and above the 10.6 mark" | y también por debajo de 10.6, el límite para quedar marcado | "and also below 10.6, the threshold for triggering a flag" |
| Both are past the line, of two months below it | Los dos pasan el límite | "Both exceed the threshold" | Los dos están por debajo de ese límite | "Both are below that threshold" |
| Calls and reported crime are kept apart | Las llamadas y los delitos reportados se mantienen separados | "Reported calls and crimes are kept separate" | Los delitos reportados y las llamadas se mantienen separados | "Reported crimes and calls are kept separate" |
| The city's own figure comes from all of its timed calls together | La cifra de la ciudad sale de todas sus llamadas con una espera registrada juntas | "The city's total number of calls with recorded wait times is calculated by combining all of its calls" | La espera típica de la ciudad se calcula con todas las llamadas de la ciudad que tienen una espera registrada | "The city's typical wait time is calculated using all citywide calls with a recorded wait time" |
| Reported, not proven | Reportado, no probado | "Reported, not tested" | Reportado, no demostrado | "Reported, not proven" |
| Recent months change | Los meses recientes cambian | "Recent months have changed" | Los meses recientes pueden cambiar | "Recent months may change" |
| A zip that has one, of a hospital or a substation | Un código postal que tiene uno | "A postal code you have" | Un código postal donde hay un hospital o una subestación | "A postal code that includes a hospital or substation" |
| the months behind the number (two strings) | los meses detrás del número | "the months following the number" | los meses de los que sale el número | "the months from which the number comes" |
| only when luck would put the month that far out | solo cuando el azar pondría el mes así de lejos | "only flagged when chance would place the month less than once in 1,000" | solo cuando el azar pondría el mes tan lejos de su rango | "only flagged when chance would place the month so far outside its range" |
| It holds 559,843 offenses since January 2023. | Contiene 559,843 delitos desde enero de 2023. | "It contains 559,843 crimes as of January 2023." | Contiene 559,843 delitos, de enero de 2023 en adelante. | "It contains 559,843 crimes, from January 2023 onward." |
| No published number changes without a line here. | Ningún número publicado cambia sin una línea aquí. | "No published issue changes without a line here." | Ninguna cifra publicada cambia sin una línea aquí. | "No published figure changes without a line here." |
| waits, a table's name in an entry | esperas | "you wait" | tiempos de espera | "waiting times" |
| Every month is rechecked | Cada mes se vuelve a revisar | "It is reviewed again every month." | Todos los meses publicados se vuelven a revisar | "All published months are reviewed again." |
| City revision, and figures the city has revised (two strings) | Revisión de la ciudad | "City review" | Cambio de la ciudad | "City change" |
| A rule on the methods page changed. | Cambió una regla de la página de métodos. | "He changed a rule on the methods page." | Una regla de la página de métodos cambió. | "A rule on the methods page changed." |
| the receipt points you to the city (three strings) | el comprobante indica cómo llegar a la ciudad | "the receipt will tell you how to get to the city" | el comprobante dirige al lector a la ciudad | "the receipt directs the reader to the city" |
| the "Report a problem" link on the number's receipt | del comprobante de ese número | "on that billing receipt" | del comprobante donde aparece ese número | "on the receipt where that number appears" |
| Addresses, the index's heading | Direcciones | "Directions" | Direcciones de las páginas | "Page addresses" |
| The receipt for a zip's reported crime (four strings) | El comprobante de los delitos reportados de un código postal | "Proof of reported crimes from a postal code" | El comprobante, para los delitos reportados de un código postal | "The receipt, for reported crimes from a postal code" |

- **"Marca" is also a brand, and "marcar" is also to dial, to score and to tick.** "Marca SA Zips" came back as "brands", "Línea de marca" as "Brand line", "Línea para marcar" as "Dial line", "Umbral para marcar" as "Threshold for dialing" and "Límite para marcar," before a number as "Limit for scoring". "Marcado", the approved word for flagged, comes back as marked or flagged. So the flag line is said in the words the site already has for what a flag takes, "para quedar marcado", and the headline says "decide qué queda marcado". That headline still comes back with "ticked" for marked.
- **"Past the line" names its side.** English says "past the flag line" of a month above its range and of a month below it. "Más allá de" came back as "above" in the example of a month below, and "pasan el límite" as "exceed" of two months below. The Spanish says "por debajo de" or "por encima de" each time, and a test holds the four examples to that.
- **"Revisión" is a review.** The kind of entry the city's change makes is "Cambio de la ciudad", and the About page speaks of figures "que la ciudad ha cambiado".
- **"Probado" is tested.** "Demostrado" is proven.
- **A verb before its subject finds a man.** "Cambió una regla" came back as "He changed a rule". The subject now comes first, there and in "Todos los meses publicados se vuelven a revisar".
- **A word that stands for a thing is read as something else.** "Que tiene uno" came back as "you have", the table name "esperas" as "you wait", "número publicado" as a published issue and "el comprobante de ese número" as a billing receipt. Each now names its thing.
- **"Direcciones" are directions, and "cómo llegar" is how to get there.** The index's heading is "Direcciones de las páginas". "Points you to the city" is "dirige al lector a la ciudad" in all three places: "remite a la ciudad" came back once as errors "reported to the city", which the site does not do.
- **"Comprobante de" is proof of, again.** The four names of a receipt's address in the index set "El comprobante" apart with a comma.
- **"Detrás del número" is after it, and "desde enero" is as of January.**
- **An adjective after the second of two things is read with the first.** "Las llamadas y los delitos reportados" came back as "Reported calls and crimes". The two are turned round.
- **One reading leaves words out.** The methods page says a zip too few to judge "tiene en promedio menos de 30 al mes de lo que se cuenta", the words of the brief's approved sentence, where they came back as "fewer than 30 cases per month being counted". Here Google's English is "averages fewer than 30 cases per month", with nothing for "of that measure". Four other ways to say it came back worse, as "than are counted", "According to the data" and "In the postal code system", and are kept as tried. "En esa medida" came back as "in that metric", but to a reader it is also "to that extent". The Spanish joins its two halves with "así que", as the brief's sentence does, where the English says "and".

**Where the Spanish does not follow the English word for word, and why.**

- **A pull is a "descarga",** a download: "La descarga de diciembre difiere de 12 cifras publicadas aquí". A page says its records were "obtenidos" on a day. The noun of that word, "obtención", is stiff, and in the log's sentence it came back as "The December figure". It is one of the choices below.
- **The log's "verdict" is a "lectura".** The English log counts the verdicts a pull changed, and the front page says a flag is not a verdict. The Spanish log says "Dos lecturas cambiaron", in the owner's word for what the rule found, so that the two pages do not say opposite things. It is one of the choices below. Since December 9, 2026 the English log says "reading" too (How it runs, "The corrections log").
- **The count opens a line of an entry:** "12 cifras publicadas cambiaron", "Dos lecturas cambiaron". The code gives the line its capital.
- **The flag line is a limit, "límite para quedar marcado",** and a sentence names the side a month is on.
- **"City revision" is "Cambio de la ciudad",** and **"Get in touch" is "Contacto":** "Para comunicarse" came back as "To communicate".
- **"Recent months change" is "Los meses recientes pueden cambiar".** The bare present came back as "have changed".
- **"Points you to the city" has no "you":** "dirige al lector a la ciudad".
- **The city's own words stay in English:** its two files, "SAPD Offenses" and "SAPD Calls for Service", on the methods page and in the line that says how to cite a page; its three labels for how a call ended, "Cleared", "NOR" and "Cancelled Call"; and its "Police Response Dashboard". They are what a reader will see at the city.
- **The methods page quotes a brief's own count,** "llamadas que reportan la violación de una persona", the approved form of the name. A test holds the two together, as one does in English.
- **How to cite a page:** "SA Zips, código postal 78216, octubre de 2026, https://sazips.com/78216/2026-10. Datos: SAPD Offenses y SAPD Calls for Service, Open Data SA, Ciudad de San Antonio, CC BY."

**No code of the English site changed.** `sazips/spanish.py` gained the made-up pull, the made-up pages a cite line is said of, and the lines a copy's marks are filled with. A comment in `sazips/readback.py` now says what the budget means for a file this size.

**Four choices were the owner's,** each in the glossary with the other ways to say it and what Google read each way back as. On December 5, 2026 he took the way proposed for all four:

| English | Chosen | Not chosen | What bore on it |
| --- | --- | --- | --- |
| a pull, of the city's files | descarga | obtención; extracción | "Descarga" is a download, the word a neighbor would use. In the log's sentence it came back as "The December download", and alone as "discharge". "Obtención" keeps the root of "obtenidos" and came back as "The December figure". "Extracción" is a database's word |
| flag line | límite para quedar marcado | límite para marcar; línea de marca; línea de marcado | The chosen way uses the site's own words for what a flag takes. On the chart it came back as "Limit to get marked", and in a sentence as "the threshold for being flagged". "Límite para marcar" is shorter and came back as "Limit for scoring" on the chart. "Línea de marca" came back as "brand line", and "línea de marcado" as "marking line" and "target line" |
| a verdict, in the corrections log | lectura | veredicto | "Lectura" is the word chosen for what the rule found. The front page says a flag is "no un veredicto", so a log that counts "veredictos" would say the opposite |
| land outside any city | terreno que no pertenece a ninguna ciudad | terreno fuera de toda ciudad | The brief's sentences, approved on December 5, already said it the chosen way, because "fuera de toda ciudad" came back as "outside the city limits". The glossary still had the word of December 4. This brings it in line |

**Left for the build of the Spanish site,** besides what parts 1 to 3 left:

- **The line that says a page is a translation** was not written. It came next, in a part of its own.
- **The line that says how to cite a page gives the page's address.** The Spanish site's are at es.sazips.com.
- **The label on an example's bar is longer:** "Límite para quedar marcado, 9.9" where the English has "Flag line, 9.9". `scripts/check_examples.py` draws every month, and must be run for the Spanish page.
- **A month on an example's bar is written small,** as on a chart's axis: "mar 9.6, abr 10.6".
- **The texts are now more than one run's budget.** The sentences alone come to 109,809 characters, and one run sends at most 100,000 (`readback.BUDGET`). Nothing changes day to day, because a run sends only what the record lacks. Reading everything again from an empty record would be refused whole. That would take the owner raising the budget, or the reading done in parts.

**What was checked.** 52 tests for the sentences, 1,099 in all. Each line of an entry is held to being the line the log says of its made-up pull, in both languages. Broken 158 ways in a scratch copy, 24 of them new for the pages. One got through: the made-up side of a reading that changed could give the reading as it is now where it should give the one published. The test of a copy's marks now reads that line, and each of the 158 is noticed. The job failed after each reading, as it should, until the pull request's copy held every reading, and then passed.

Google had by then been sent 2,502 texts in all, 175,156 characters.

### The line that says a page is a translation

Written on December 5, 2026, and **approved by the owner that day**. He chose what the line says, where it sits, what its link does and where the site says how the Spanish was made, and then approved the words of the link, the letter and the About page's entry as written. The part and the group of words it leans on in the glossary each give the day.

**What the owner chose,** on December 5, 2026:

| Question | Chosen | Not chosen |
| --- | --- | --- |
| What the line says | That the page is a translation from English and may have mistakes, and that the English page is the one to go by where the two differ | Only that it is a translation. Or that no fluent Spanish reader has checked it "yet" |
| Where the site says how the Spanish was made | One entry on the Spanish site's About page | In the line itself, on every page. Or nowhere on the site |
| Where the line sits | At the foot of every page, above the credit, so that it prints with the page | Under the top strip. Or a short tag at the top and the line at the foot |
| What its link does | Starts a letter to the project's address with the page's address filled in, as a receipt's link does | No link, and the address in words |

**It promises no review.** The line first proposed said that no fluent Spanish reader had checked the page "yet". The owner is not looking for one, and "yet" said that he was. So the line says the page may have mistakes, and the About page's entry says plainly that no fluent Spanish reader has reviewed the Spanish. A test holds what a translated page says of itself to never saying "yet", "soon" or "until", in either language. The sentence at the top of this section that said the label stays until a native reader has read the pages was reworded with it.

**The words.** Seven strings under `ui.translation`, in both strings files:

| What | English | Spanish | Read back as |
| --- | --- | --- | --- |
| The line | This page is a translation from English and may have mistakes. Where the two differ, go by the English page. | Esta página es una traducción del inglés y puede tener errores. Si las dos no dicen lo mismo, guíese por la página en inglés. | "This page is a translation from English and may contain errors. If the two do not say the same thing, refer to the English page." |
| Its link | Report a problem with the translation | Reportar un problema con la traducción | "Report a problem with the translation" |
| The letter's subject | A problem with the translation | Un problema con la traducción | "A problem with the translation" |
| The letter's two lines | Page: and What looks wrong: | Página: and Qué se ve mal: | A receipt's letter's own lines, approved with the receipts |
| The About entry's name | This translation | Esta traducción | "This translation" |
| The About entry | An AI model wrote the Spanish from a glossary of the site's terms. Google's Cloud Translation then turned each sentence back into English, and any that came back meaning something else was written again. No fluent Spanish reader has reviewed it. | Un modelo de inteligencia artificial escribió el español a partir de un glosario de los términos del sitio. Después, Cloud Translation de Google tradujo cada oración de vuelta al inglés, y las que volvieron con otro significado se escribieron de nuevo. Ninguna persona que domine el español ha revisado esta traducción. | "An artificial intelligence model wrote the Spanish translation using a glossary of the site's terms. Google Cloud Translation then translated each sentence back into English, and those that returned with a different meaning were rewritten. No one fluent in Spanish has reviewed this translation." |

- **The English is in the English strings file and on no English page.** Every Spanish string is written from an English one and read back against it, so the line's English sits in `sazips/strings/en.toml` with the rest. English is the original. A test holds every English page and copy as text to carrying none of it: not the line, its link's words or the About entry.
- **The entry is the first place the site says an AI model wrote something.** It says what the three steps at the top of this section say, and no more: a model wrote the Spanish, Google's Cloud Translation read it back, and no fluent reader has reviewed it.
- **The letter** names the page a reader is on, at the Spanish site, and asks what looks wrong. Its last two lines are a receipt's letter's own, and a test holds the two together.

**How it was read back, and what the reading found.** One reading on December 5, 2026. Each string is read as it is, and the letter's line with a made-up page of the Spanish site. Every one came back meaning the same. Two other ways to end the line were read beside the one kept, and so was "que hable español con fluidez" for a fluent reader. Each came back right too, "vale la página en inglés" as "the English version prevails", so none is kept as tried.

**Where the Spanish does not follow the English word for word, and why.**

- **"Where the two differ" is "Si las dos no dicen lo mismo":** if the two do not say the same thing.
- **"Go by" is "guíese por",** which addresses the reader as "usted".
- **"Has reviewed it" names the thing again,** "ha revisado esta traducción": "lo" alone is read as a man.
- **"A fluent Spanish reader" is "una persona que domine el español".**

**Left for the build of the Spanish site.**

- **Drawing it.** The line and its link go at the foot of every page of the Spanish site, above the credit, in each of the nine page templates. The entry goes on the Spanish About page under "What it is". No English page changes. Drawn on December 6, 2026 ("Building the Spanish site", step 2).
- **The copies as text.** A copy carries every fixed word its page shows, so each Spanish copy as text carries the line.
- **The index for agents.** Whether the Spanish site's index says the site is a translation, in the line's own words, was settled with the build: it does, by the owner's choice of December 6, 2026.
- **The data file.** Its shape is the owner's choice of December 3, 2026. Whether a Spanish page's data file says it is a translation was his to choose with the build: it does not, by his choice of December 6, 2026.
- **The words "la página en inglés"** can carry the link to the same page on the English site, which the top strip already gives.

**What was checked.** 54 tests for the sentences, 1,102 in all. Broken 165 ways in a scratch copy, seven of them new for the line, each is noticed by a test. The job failed after the reading, as it should, until the pull request's copy held every reading, and then passed.

Google has now been sent 2,520 texts in all, 176,679 characters.

### Building the Spanish site

The Spanish site is built in steps, each merged before the next. Nothing is uploaded until the last.

#### Step 1: the builder takes a language

Built on December 5, 2026. The page builder is told a language (`--language`, English when it is told none) and builds that language's site whole. The job is not told one yet, so no job builds Spanish, and nothing is uploaded.

**What a language changes.**

- **The words.** `sentences.Words.load("es")` gives the Spanish strings file laid over the English one it was written from (`spanish.site`). It is refused, and nothing is written, while a part of the Spanish waits on the owner or a string is still the English one. A language the site is not written in is refused too.
- **The language a page says it is in.** `<html lang="es">`, where each page had said "en" whatever it was built from.
- **The site's own address.** Each language is a site of its own (`build.SITES`), so a Spanish page's card, its copy as text, its data file, the line that says how to cite it and the index for agents all give es.sazips.com. They had given sazips.com.
- **The link to the other language.** A Spanish page names the same page on the English site in full, host and path: "English", to `https://sazips.com/78213/2026-10`. The English link is unchanged: it still points under `/es/` on its own site, until the Spanish site answers.
- **A month that opens a label has its capital** (`build.edition_label`): "Octubre de 2026" in the top strip and in the month picker. Spanish writes a month small, and the strings file has it small. Inside a sentence it stays small.
- **A data file says its language.** It had said "en" whatever words it was built from.

**No English page changes.** The October 2026 edition was built from the pull of November 29 before and after: 360 files, and every page, copy as text and data file is the same, byte for byte. The one file that differs is the stylesheet, which gains a rule that applies only to a Spanish page.

**A look at phone width.** The same edition was built in Spanish, 99 pages, and each kind of page was measured at 320, 360 and 390 px wide in both languages: the front page, a brief, the three kinds of receipt, the list of every zip, the methods, questions and About pages, the corrections log and the not-found page.

- **Nothing runs past the screen and no text is cut off,** but for one control. Beside the zip box the month picker cut "Septiembre de 2026" short at 390 px, by 19 px. Half a row holds it with room to spare from 440 px, so on a Spanish page the two controls stack below that (`html[lang="es"]`, the one place the stylesheet goes by the language). English still stacks below 390 px. This look opened one page of each kind and asked only whether it was wider than the screen. A closer one on December 8, 2026 found six places where words ran past their box, two of them with their own rule for a Spanish page (How it runs, "Words past their box on a narrow phone").
- **No English sentence is left.** The Spanish site's 290 pages, copies and data files were searched for each of the 336 fixed English sentences the Spanish says another way, and none was found. A test makes the same search over the site the pinned tables build. What stays in English is the city's own: its files' names, its labels for kinds of call, its dashboard's name.
- **Tighter in Spanish, and left as they are.** Each wraps where the English does at a narrower width, and none is cut off. Lines counted at 320, 360 and 390 px:

| Where | English | Spanish |
| --- | --- | --- |
| The line under the name | One at every width | Two at 320 and 360 px: "Datos policiales por código / postal". One at 390 |
| A receipt's top strip | Two at 320 and 360 px, one at 390 | "SA Zips · Cómo lo sabemos" takes two at every width |
| The footer's four links | Two rows at 320 and 360 px, one at 390 | Two rows at every width: "Correcciones" goes to the next |
| The button that opens the city's records | Two lines at 320 px, one at 390 | Two at every width |
| A patrol area beside a zip on the front page | Two at 320 px, one from 360 | Three at 320 px, "zona de / patrullaje / Noroeste", two at 360, one at 390 |

**What was checked.** 14 tests in `tests/test_languages.py`, which build the whole site once in each language from the pinned tables. 1,116 in all. Broken 26 ways in a scratch copy, each is noticed by a test. A 27th changed nothing the site writes and was dropped: the index for agents never prints the address it is handed, and takes each address from the list it is given. The 165 ways of breaking the Spanish sentences' code were not run again: that code is unchanged, and each still finds its target.

#### Step 2: the line that says a page is a translation

Built on December 6, 2026. Every Spanish page carries the line the owner approved on December 5, and the Spanish About page its entry. No English page changes, no job builds Spanish yet, and nothing is uploaded.

- **On a page.** At the foot, above the credit, in each of the nine page templates (`templates/translated.html`, `build.translated`): the line, then its link, "Reportar un problema con la traducción". The link starts a letter to the project's address with the page's own address in it and one line for the reader to finish, "Qué se ve mal:", as a receipt's letter does (`sentences.translation_mail`, `build.letter`). The not-found page is served at whatever address was asked for, so its letter names it as `404.html`. On a printed page the line stays and the link is left off, as every link that steers is.
- **On the About page.** "Esta traducción" is the fifth entry under "Qué es", after "Abierto". The English About page keeps its four.
- **In a copy as text.** The line follows the lines every page ends on, and comes before the line that says how to cite the page. Under it is the same page on the English site, as a copy gives each link, its words and its address in full: "English: https://sazips.com/78213/2026-10". A copy has no top strip to find that page in. The link that starts a letter is not in a copy, as a receipt's "Report a problem" is not: it steers the page.
- **In the index for agents,** by the owner's choice of December 6, 2026: the line, in its own words, and under it the English index, "English: https://sazips.com/llms.txt". It stands above everything the index gives to read a figure by, so that a program reading es.sazips.com knows which site to go by.
- **Not in a data file,** by his choice of the same day. A data file says its language, and its names stay the same in both languages. The other way was a field that names the English page, which the English files would have had to carry too, left empty.

**No English page changes.** The October 2026 edition was built again: every page, copy as text and data file is still the same as before step 1, byte for byte. The stylesheet gains one rule, for the line's link, and its rule for a printed page leaves that link off.

**A look at phone width.** Every kind of Spanish page was measured again at 320, 360 and 390 px. Nothing runs past the screen and nothing is cut off. The line is in its foot's own text: the footer's 16 px on every page but a receipt, where the whole foot is small print. At the foot of a brief it takes three lines at 390 px and its link a fourth. The link has 49 px of room for a finger, 45 px on a receipt, and the room under it is real space: the credit below holds a link of its own, and the first cut's room lay over it, by 2 px on a brief and by 10 px of that link's 15 on a receipt, where it was also 43 px tall, under the brand book's 44.

**What was checked.** Ten more tests, which makes 24 in `tests/test_languages.py` and 1,126 in all. They hold every Spanish page to carrying the line once, right above the credit; its letter to naming the page; every English page, copy and data file to carrying none of it; each Spanish copy and the index to the line and then the English page; the About page to its entry; and a data file to saying nothing of it. Broken 69 ways in a scratch copy. Three got through: the copy as text of the city's receipt, of a zip's calls and of a kind of call could lose its English page, because the month the tests build flags none of those. A test now builds each of the three in Spanish, from the month its own tests use, and each of the 69 is noticed. The October 2026 edition was then built in Spanish from the pull of November 29 and read by a script: 99 pages and 98 copies as text, receipts for 3 zips' offenses, 3 zips' calls and 24 kinds of call among them. Each page carries the line once above its credit and its letter names it, each copy gives the line and then its own page on the English site, and that page is in the English edition. 0 problems.

#### Step 3: the pictures with words in them

Built on December 6, 2026. Two pictures have words in them, and each now has a Spanish cut. No English page or picture changes, no job builds Spanish yet, and nothing is uploaded.

- **The dated postmark names its month.** It draws the month's short name, in capitals, in each language (`sentences.postmark_letters`): the name an axis of the site's own charts gives the month (`months.short.names`), which the owner approved on December 5 with the words every page shares. So the mark takes no word of its own. Eight months are the same letters in both languages, and four differ: ENE, ABR, AGO and DIC. The ring's "SAN ANTONIO" and "TEXAS" are the same in both.
- **Where the marks are kept.** English in the folder of the mark, as before, and Spanish in a folder of its own there, `design/logo/es` (`build.drawn`). One run of `scripts/mkmark.py` draws a month in both. Every month is drawn in Spanish, the eight whose letters are the English ones too: the builder then needs no rule about which months differ, and a month not drawn in Spanish stops the build and says how to draw it, as a month not drawn in English does. A Spanish page is never set with the English mark. 59 months are drawn in each language, February 2024 to December 2028. The Spanish ones are 736 KB.
- **Letters too wide for the ring are refused** by the script. The widest month is MAR in both languages, 11.8 of the mark's 32 units, and the ring has room for 12.6 where the tops of the letters meet it.
- **What is said in place of the picture** was Spanish already: "Matasellos: San Antonio, Texas, agosto de 2026" (`ui.site.postmark`, `sentences.postmark_label`). Each file says it too, written by the same run from the same strings. That is how a test knows a file was drawn for its language and its month: letters drawn as outlines cannot be read.
- **The picture a shared link's card shows says the site's line.** The Spanish cut is `design/logo/es/share.png`, 14 KB: the same masthead with "Datos policiales por código postal". That line is 420 px wide on one line and the name is 381. On one line the mark and the words would run past both ends of the masthead's rules and come within 1 px of the middle square some apps crop to. So the site's line is never wider than the name: a longer one takes two lines of even length, in the same letters, as the masthead's does on a narrow phone. The English line is 278 px and stays on one. The other way was one line in letters a tenth smaller, 30 px for 33. The owner chose the two lines on December 6, 2026.
- **The icons have no words in them** and are the same files for both sites.

**No English page or picture changes.** The changed scripts drew each of the 59 English marks, the four plain cuts and the English share picture again: every one is the same file, byte for byte. The October 2026 edition, built again, is still the same as before step 1 but for the stylesheet.

**What was checked.** Eight more tests, which makes 32 in `tests/test_languages.py` and 1,134 in all. They hold the mark's letters to the month's short name in capitals, in both languages; every month to being drawn in each language, and each file to saying its own language and month; a Spanish mark to being another drawing in the four months whose letters differ and the same drawing in the other eight; a front page to the mark of its language; a month not drawn in a language to being refused; each site to the picture drawn for its language; and the icons to being the same files. The test that holds the marks drawn six months ahead now reads both folders. Broken 26 ways in a scratch copy, the code and the picture files both, each is noticed by a test. The two scripts need the faces and run in no test: what they drew is held instead. The August 2026 edition was then built in Spanish from the pull of November 29 and its front page looked at: AGO over 2026.

#### Step 4: the one command builds both sites

Built on December 6, 2026. One run builds each edition in English and in Spanish, from the same pull. No workflow builds Spanish yet, no English page changes, and nothing is uploaded.

- **One run, two folders.** `python -m sazips.job snapshots --all --out site --spanish site-es`. Each edition is built in English and then in Spanish, from one cut of the pull (`job.build`). A month is built in both or it is reported as not built: the Spanish one is not tried when the English one could not be built, and what stops the Spanish one is said as that, "2026-09: not built: the Spanish site: ...". The command ends badly when any month failed, so a site with a month missing in either language is never uploaded. With no folder for Spanish the command does what it did.
- **The proposal builds both too,** given a folder (`monthly.propose`, `--spanish`). An edition that cannot be built in either language stops the proposal, as one that cannot be built in English always has.
- **How a preview of one site finds the preview of the other.** Each build is told where the other site will be served, and each page's language link opens the same page there (`--other-site` to the builder, `--english-at` and `--spanish-at` to the command and to the proposal). A preview's address is its name and its project's own address at the host, so a job can know both before it builds either. Asking the host for them is the upload step's.
- **Only the link a reader taps goes by it.** A copy as text, a data file, a card and a letter name every page by its site's own address, as they did. So a preview's address is in nothing a reader keeps, and a Spanish copy still says "English: https://sazips.com/78213/2026-10". The October 2026 edition was built both ways from the pull of November 29, 364 files a site: told the other's address, the 99 pages of each site differ in that one link and in nothing else, and no other file differs.
- **An English page names the Spanish site only in a run that builds it and is told where it will be.** Not told, its link stays under `es/` on its own site, where it opens the not-found page, and a Spanish page names sazips.com. Saying where the sites will be with no folder for the Spanish one is refused, before the city or the bucket is asked anything. At launch the rebuild is told es.sazips.com: that is part of the launch switch, and the owner's.
- **Where a site is served is https and a host, and nothing after it** (`build.site_address`). It starts a link on every page, so anything else is refused before a file is written.
- **The two sites go in two folders.** Naming one folder for both is refused.
- **Time.** On the machine this was built on, an edition takes about 25 seconds in English and 17 more in Spanish: about 23 minutes for all 33 in both languages, where English alone takes 14. The cut is made once for both.

**No English page changes.** The October 2026 edition, built again with no Spanish site, is still the same as before step 1 but for the stylesheet.

**What was checked.** 16 more tests, 1,150 in all: five build each site from the pinned tables told where the other is, eight hold the command and three the proposal. They hold every page's language link to the same page on the site it was told, and everything else on either site to being as it was; a Spanish copy to the English site's own address; an address to https and a host; the builder to being told Spanish for the second site, and each site the other's address; a month to being built in both or reported; and a run that says where the sites are with no folder for the Spanish one to being refused before the city or the bucket is asked. Broken 56 ways in a scratch copy, each is noticed by a test. Both sites were then built in one run from the pull of November 29, with the two addresses and without, and compared file by file, as said above.

#### Step 5: the three jobs build both sites and upload both

Built on December 6, 2026. The job started by hand, the proposal and the rebuild that follows a merge each build every edition in English and in Spanish, and upload the two sites as previews that link each other. Every upload is still a preview: nothing reaches sazips.com or es.sazips.com.

- **A project for each site.** The Spanish site goes to a second Pages project in the same account, `sazips-es`. The upload script takes the project's name from `PROJECT`, and everything it refuses holds for both. It makes a project the account does not have, as it made the English one.
- **Where the previews will be is asked first.** A preview's address is its name and its project's own address at the host. Each job asks the host for each project's own address before it builds anything (`scripts/upload_site.sh --host`), and tells each site's build where the other's preview will be. The answer is read from Cloudflare's list of the account's projects and never reckoned from a project's name, because Cloudflare gives a name that is taken another address. The English project's is sazips.pages.dev.
- **The proposal names its own preview** for its month, which is known only once the pull is read. So it is told the two hosts and makes the two addresses itself (`--english-previews`, `--spanish-previews`). The job started by hand and the rebuild use one name each, `preview` and `staging`, and are told the two addresses.
- **The Spanish site is uploaded first,** so that the English pages' link to it opens a page from the start.
- **After an upload the script reads where Cloudflare's tool says the preview is.** Anywhere but where the other site's pages were told fails the run. The tool says where only once Cloudflare confirms the upload, and it stops asking after about half a minute. When it does not say, the run goes on with a warning that gives the address to open: an upload the tool could not confirm is most often fine, and failing there would stop a month's proposal for nothing.
- **What a run says, without its log.** Run by GitHub, the script leaves a note on the run for each thing it found: where a project serves its previews, where an upload is, a warning, or what stopped it. None holds the token or the account's id.
- **The pull request for a month** gives the Spanish preview's addresses under the English ones, after one new line: "The same in Spanish:".
- **On a pull request** that changes the job started by hand or the upload script, the check asks about both projects. It makes neither and uploads nothing.
- **The rebuild may take 90 minutes** where it had 60. A run builds twice the pages and uploads two sites.

**What the check found.** It ran on the pull request that made this change, against Cloudflare, and left two notes: previews of the project `sazips` are served under sazips.pages.dev, and the account has no project named `sazips-es` yet. So the token was accepted and Cloudflare's list was read as the script expects.

**What its first run found.** The owner started the job by hand at 2:57 pm the same day, right after the change was merged. It finished in 29 minutes with every step done. It was the first time the Spanish project was made, the first time a job built both sites, and the first time two previews were uploaded and checked.

- The token could make a project. Cloudflare serves the Spanish project's previews under sazips-es.pages.dev, its own name, and the English one's under sazips.pages.dev.
- Every edition was built in both languages, and the two sites were uploaded, the Spanish one first.
- Cloudflare's tool said where it put each upload, and each was where the other site's pages had been told: preview.sazips-es.pages.dev and preview.sazips.pages.dev. No warning was left.
- The run left four notes: where each project serves its previews, and where each upload is. They were read without its log, which showed that GitHub keeps a note the script writes to the error stream, as it does when another step reads the script's answer.
- The owner then opened the two previews and checked the links between them.

**What was checked.** Nine more tests, 1,159 in all. The upload script is run for real against a stand-in for Cloudflare's tool, which keeps an account's projects as the tool lists them. Asked for a host, the script answers the project's own address and nothing else, also when a domain is listed before it and when the address is not the project's name. It makes a missing project and reads its address back. A token that is refused stops it at the first question. The check makes nothing. An upload the tool places somewhere else fails, and one it does not place gets the warning. The three workflows are held to asking for both hosts before they build, to handing the answers to the shell through the environment, to building both sites with each told the other's preview under the name it is then uploaded by, and to uploading the Spanish site first. Broken 52 ways in a scratch copy, the two scripts, the three workflows and the proposal, each is noticed by a test.

**Left.** Launch. Pointing es.sazips.com at the Spanish project is the owner's, and the rebuild is told es.sazips.com with the launch switch. He points it once that rebuild has published both sites, and sazips.com after it (Phases, "The two addresses are pointed on launch day, last"). The launch pull request tells the rebuild both addresses (Phases, "The launch").

Also for a later step: the hour a brief sets in bold takes in its article in Spanish, "**la 1 p.m.**".

## Agent access

Every page has a plain-text copy beside it, and every page that states a reading has a data file too, so AI agents and other tools can read and quote the site correctly. Decided November 24, 2026, for every page. On December 4, 2026 the owner left the data file off the four pages that state no reading: the methods page, the questions page, the About page and the corrections log (How it runs, "How to cite a page, and the index for agents").

- Addresses are predictable, for example /78213/2026-10.json and /78213/2026-10.txt beside /78213/2026-10. Each page links to its two copies. A receipt's text copy is the first one built: /78216/2026-10/offenses.txt. Every page has had its text copy since December 3, 2026 (How it runs, "The copies as text"), and every brief, receipt, front page and list of every zip its data file ("The data file beside a brief" and the section after it). The site's four other pages have a copy as text and no data file, by the owner's choice of December 4, 2026.
- Each copy carries the page's figures, usual ranges, flags and receipt links, in both languages.
- Each copy also carries the caveats: this is not a ranking, how much of the zip San Antonio police cover, that the city can still change its records, and that offenses are reports, not convictions. An agent that quotes a number then has the context with it.
- Each copy names its source, the last day its records cover, the day they were pulled and how to cite it. Every copy as text has had the line that says how to cite its page since December 3, 2026 (How it runs, "How to cite a page, and the index for agents").
- Pages are static, with every word in the page as text, so a plain fetch gets everything. Map labels are text too.
- An llms.txt index at the site root lists the address patterns and the definitions. It is a proposed convention, so nothing depends on it. Built December 3, 2026 (the same section).
- A person can use the text copy too. The "Look further" block on each brief and receipt has a button that copies it, ready to paste into an AI assistant.

## How it runs

A monthly job turns the city's files into small summary files, and the website only displays them.

1. When the daily watch reports a new month in the city's files, pull the calls and offenses files through the city's query service.
2. Save a dated snapshot of what was pulled.
3. Compute for each zip and month: counts, usual ranges, flags, wait histograms, outcomes and receipts.
4. Compare against the previous snapshot. Where a published figure changed, write a revision note.
5. Write the summaries as static files in both languages, with a data file and a text copy beside each page.
6. Open a pull request with the new month. Code checks and a reviewer agent report on it, as set out under Checks and review.
7. The owner reads the month's flags and the reports, then merges. Merging rebuilds and publishes the site. Nothing is published before that.

No server runs when someone visits. The site calls the city's service only when a reader opens the records link on a receipt.

### The one command

`python -m sazips.job <folder>` does steps 1 to 3 for the pages the site has so far. It pulls a snapshot of the city's files into `<folder>/<today>` and builds the newest whole month from it. `--month` builds another month, `--all` builds every edition, and `--snapshot <dated folder>` builds from a pull already made and asks the city nothing. `--bucket` keeps the snapshot in the project's bucket, described under "The bucket". `--spanish <folder>` builds the Spanish site too, from the same pull (Spanish, "Building the Spanish site", step 4). Built November 29, 2026.

**The pull** (`sazips/pull.py`) asks the city's service to add up every table an edition is read from, for every month the two files hold. No record is fetched. A snapshot holds:

| Table | What it counts |
| --- | --- |
| `offenses.csv`, `calls.csv` | Offenses and calls by zip and month |
| `offense-types.csv`, `call-kinds.csv` | The same by the city's type of offense or kind of call |
| `reports.csv` | Police reports by zip and month |
| `offense-groups.csv` | The city's class for each type of offense |
| `areas.csv` | Records by zip, month and patrol area, both files together |
| `calls/<month>/waits.csv`, `outcomes.csv`, `starts.csv` | One month's calls by the seconds they waited, by how they ended, and by whether an officer started them |
| `manifest.json` | The day of the pull, what each file held (its records, first day and last day), and each table's size and checksum |

**A pull is whole or it is nothing.** The city can change a file while it is being read, so the tables are checked against each other at the end. Counted by zip and month and counted by type, each file must add up to the records it holds. For each month, the calls counted by zip must equal the calls in that month's three tables. And each file must hold the same records, first day and last day as when the pull began. If anything disagrees, no manifest is written and the pull is run again. The job builds only from a folder with a manifest, and checks every table against its checksum first, so a snapshot is built from only as it was pulled. A pull that is cut off picks up where it stopped the same day.

What the check cannot see: it compares totals, so a record that moved from one type to another during the pull, with every total unchanged, would pass. The city seems to refresh its files once, early in the month, and in its first five days the daily watch saw no count move.

**An edition is cut from the snapshot at its month.** Every table is cut at the edition's month before the page builder reads it, so a page for March 2025 holds nothing from a later month. Its patrol areas, waits and outcomes are read from the 12 months that end with it. Its dates line gives the last day of its month and the day of the pull: a past month is shown as the city's files held it on that day, not as they held it then. The first edition is the first month with 13 months of records behind it, February 2024, and an earlier month is refused. A zip gets a brief when it has a map and calls in those 12 months. Only the newest month writes the pages that are the site's and not a month's. The masthead's mark is drawn ahead for each month (`scripts/mkmark.py`), and the job says so when a month has none.

**The first full run, November 29, 2026.** One pull asked the city 442 questions in 13 and a half minutes. A snapshot is 145 tables and 146 MB. October 2026 built from it came out the same as October built from the tables the separate scripts pulled on November 25 and 26: 178 files, none different. Then every month on file was put through the command, at about 24 seconds a month:

| What happened | Months | Where it stands |
| --- | --- | --- |
| Built: a front page, 52 briefs with their text copies, and a receipt for each flagged zip. 40 flags in all, 13 months with none. 3,644 files, 162 MB | 33: February 2024 to October 2026 | Done |
| Not built: the rule needs 13 months behind an edition, and the builder stops without them | 13: January 2023 to January 2024 | Settled the same day: the site's history starts in February 2024. This spec had said "any month from January 2023" |
| Built, with two lines on every brief that lean on the 12 months before the last 12, which the city's files do not hold: the offenses by type are headed "Count, and change from the 12 months before" and show no change, and the row "Calls, 12 months" reads "no record" | 10: February to November 2024, 520 briefs | Settled the same day: in those editions the list is headed "Count." and its text copy promises no brackets. The row keeps "no record" |
| Built, with a front page that links a brief the site does not have: a zip judged on reported crime in that one month, with no map | 2: 78255 in July 2024, 78264 in June 2025 | Settled the same day: the nine zips with offenses on file and a Census shape get a map and a brief, these two among them, and a row for a zip with no brief is not a link |
| Built, with links to pages not built yet: About, Corrections, the list of every zip, and the Spanish copy of each page | All 33 | Steps 3 and 4 of the road to Version 1 |
| No mark was drawn for the month | 31 | Drawn with `scripts/mkmark.py` |

Across the 33 months the same 51 zips are judged on reported crime every month. 78239 is judged in three, and 78241, 78255, 78264 and 78266 in one each. No page or text copy, of 3,548 read by a script, held a blank a template left unfilled.

**Run again the same day, after the owner's three decisions.** All 33 editions built, with 61 briefs each: 4,247 files and 177 MB, at about 40 seconds a month. Every link from one page to another goes somewhere, apart from the pages not built yet. The nine small zips brought out two lines, and reading them brought out a third. The owner settled the first two the same day, and the third needed no new words:

- 78261 and 78263 are under half a percent inside San Antonio, and their 66 briefs said "about 1%" of the zip is. They say "Less than 1% of the zip's area is inside San Antonio", and under the map "less than 1% of its area".
- 78263 had no offenses in any of the 12 months of its usual range in 7 of its 33 briefs. Those said "usual range of 0 to 0", in the opening and beside the count. The opening says "This zip usually has none, but counts this small swing too much to judge", and the count is followed by "Usually none", as a kind of call always was. What is read aloud in place of the chart ends the same way.
- What is read aloud in place of each chart of months said the chart starts two years back, whatever the files hold: in the edition for February 2024, "from February 2022", eleven months before the city's files start. The chart itself starts at January 2023, and the words now start where the chart does. Every brief in the 11 editions before January 2025 had it, on both charts.

And one thing for the month picker: an older edition's front page listed the months up to its own and none after, because its tables are cut there. February 2024's listed one month. Closed on November 30, 2026, the evening the owner met it on the first preview: a reader who picked an older month could not pick a newer one. See "The first page".

### Comparing two pulls

`python -m sazips.compare <earlier snapshot> <later snapshot>` is step 4, built November 29, 2026 (`sazips/compare.py`). It says what the city changed between two pulls, and whether anything the site has published moved.

**Counts.** Every table of the two snapshots is set side by side, and each count that differs is listed: the table, the row, and the number before and after. Only the months the earlier pull held whole are revisions. A month it did not hold whole is new, or was still filling in, and is only named. A type of offense that first appears in such a month is new with it, and so is the city's class for it. A month's call tables whose checksum is the same in both manifests are counted and not read, so a quiet month takes seconds.

**Verdicts.** For every edition the earlier pull could build, each verdict a changed count can reach is worked out again from the later pull and set beside the earlier one. A count for one month reaches the edition of that month and the 13 after it, because an edition reads its own month, the month before and the 12 before that. A verdict is what the rule says of one measure in one month:

| Measure | Where the site shows it | Checked for |
| --- | --- | --- |
| The city's reported crime | The front page says once when it is outside its usual range | The city. Its calls are judged on no page: a brief sets a zip's change in calls beside the city's, which is a figure and not a verdict |
| A zip's reported crime | The front page, the brief and a flagged zip's receipt | Every zip |
| A zip's calls, and each kind of call in it | The brief | A zip with a brief, in the editions where it had one: it has a map, and calls in the 12 months that end with the edition |
| Each type of offense in a zip | A flagged zip's receipt | Every zip, in an edition where the earlier pull flagged it: a flagged zip has a receipt with or without a brief |

Each verdict that differs gets its own line, with the count and the usual range before and after. A flag that came or went is listed first.

**What it writes.** It prints the summary as plain lines, for the monthly pull request. With `--out`, the full list of changed counts goes to `changes.csv` and the summary to `revision.json`. These are step 4's revision note, and the corrections log is written from them ("The corrections log").

**What it does not do.** It words no page and publishes nothing. It does not say which sentences changed: a figure that is neither a count nor a verdict, such as a typical wait or a percent, is worked out from the counts, so the count behind it is listed and the figure is not. What the corrections log counts as "a figure that moved" was settled with that page, on December 2, 2026 ("The corrections log").

**How it was tried.** Nothing the city has published has changed since the first snapshot, so there is no real revision to compare yet. The first comes with the city's next refresh. It came on December 3, 2026, and the first real comparison is the one in the proposal of December 7 ("The first real month"). Until then:

- In the tests a made-up city is pulled twice, with records taken out of a published month, a record moved from one type to another, a new month, and a month that was still filling in. A record that changes type moves no total, so the daily watch cannot see it and this comparison can.
- The real snapshot was set beside a copy of itself with a made-up revision. Sixty-three more offenses in 78216 in September 2026 would put that month back inside its usual range, and October would no longer be a second month below it: the comparison lists the flag that went, for the zip and for its thefts, in under three seconds. The copy was not kept.

### The bucket

Snapshots are kept in object storage: a bucket named `sazips-snapshots` in the project's Cloudflare account, set up by the owner on November 30, 2026. `sazips/store.py` puts a snapshot there and brings one back, built the same day. The bucket holds one folder a day, named for the day of the pull. In it, `snapshot.json` names the pull the day holds, by the checksum of that pull's manifest. The pull's tables and its manifest sit in a folder of their own, named for that checksum.

- **A stored snapshot is never changed.** A day is stored once. Storing the same snapshot again sends nothing, and another pull for a day already stored is refused. Only today's copy of the city's files exists, so a snapshot that is lost or altered cannot be pulled again: the bucket is the project's record of what the files said on the day of each pull.
- **One write settles a day.** `snapshot.json` is written only if the day has none, and Cloudflare's storage lets at most one such write succeed however many arrive at once. Each pull is sent to a folder of its own, so two pulls of one day sent at the same time cannot touch each other's tables: one becomes the day's, and the other is refused. What a refused or interrupted pull sent stays in its folder and is read by nothing.
- **Whole or nothing, as on disk.** Only a snapshot with its manifest is stored, and it is read with every table checked against its checksum. Each table and the manifest are read back after they are sent and must come back as they went. `snapshot.json` goes up last, so the bucket holds a day only when every table is there.
- **Checked again on the way back.** The fetched manifest must match the checksum in `snapshot.json`, and each table must match the manifest's. The manifest is written last.
- **One snapshot a day.** `python -m sazips.job <folder> --bucket` fetches the day's snapshot if the bucket holds it and asks the city nothing. If the bucket does not hold today's, it is pulled and stored before anything is built from it. So everything built from a day is built from the same pull, and running the job twice in a day asks the city once. `--day` builds from a day already stored. A day that is not today and is not in the bucket cannot be had: the city's files are read as they stand now.
- **The key** is three values kept as secrets of the GitHub repository, which the owner set. It was made to read and write this one bucket and nothing else. The code never prints it.

A snapshot is about 146 MB. Cloudflare stores the first 10 GB free, which is about 68 snapshots, and charges $0.015 a month for each gigabyte after that. Limits as of November 2026.

### The job started by hand

`.github/workflows/build-site.yml`, built November 30, 2026. The owner starts it from the repository's Actions page. It is the first time the pieces run together away from one machine: the pull, the bucket, the build and the host.

1. It gets the day's snapshot through the bucket, as above.
2. It builds every edition from it, with the typefaces fetched at the version the names on the maps were measured from. If one edition cannot be built, the job stops and nothing is uploaded.
3. It uploads the finished folder to Cloudflare Pages as a preview. Since December 6, 2026 it builds each edition in Spanish too and uploads the two sites, each to its own project (Spanish, "Building the Spanish site", step 5). The run's summary gives each preview's address and the number of files in each site. The tool that uploads is Cloudflare's own, Wrangler, fetched at one exact version because it is handed the upload token.

**It cannot publish.** A Pages project serves one branch at the project's own address, which is where sazips.com will point, and gives an upload to any other branch a preview address. This job uploads under the name `preview` and no other. Every upload goes through one script, `scripts/upload_site.sh`, which refuses the branch the project's own address serves, and tests hold both to that. Anyone who has a preview's address can open it. The upload carries a header that asks search engines not to list it. The upload that publishes belongs to the rebuild that follows a merge ("The month's edition"), and until launch that one uploaded a preview too.

**On a pull request** that changes this job or the store, a short check runs in its place. It asks the bucket whether it holds today's snapshot, asks Cloudflare to list the account's Pages projects and says where each of the two serves its previews, and fetches the typefaces. Either answer from the bucket shows that its key was accepted. The check reads nothing else and changes nothing.

**What its first run found.** The check ran on the pull request that added the job, on November 30, 2026, and passed: the bucket accepted its key, Cloudflare accepted the upload token, and the typefaces were fetched. That was the first time the four secrets were used.

The owner started the job itself at 9:04 pm the same day. It finished in 23 minutes with every step done: today's snapshot was pulled and stored in the bucket, every edition was built, the Pages project was made and the site was uploaded as a preview. The pull, the 146 MB sent to the bucket and read back, the write that can only create, and the upload of the whole site had none of them been tried against the real services before. Looking at the preview, the owner found that a reader who picked an older month could not pick a newer one. That gap was known from the first full run and is closed ("The first page").

A second run, on December 1, 2026, was given the day of the first. It fetched that snapshot from the bucket, asked the city nothing, and finished in 16 minutes. Building and uploading are most of a run: the pull and its storing added about 7 minutes to the first.

The first run that built both sites and uploaded both was on December 6, 2026, and finished in 29 minutes (Spanish, "Building the Spanish site", step 5).

### The month's edition

Built December 1, 2026: the job that runs on its own, and the rebuild that follows a merge. This is steps 1 to 7 at the top of this part. What is still to come is named at the end.

**The record.** `published/site.toml` names the pull the site is built from: the day it was pulled, which is its folder in the bucket, and the newest edition it builds. Only a pull request the owner merges changes that file. It began as the pull of November 30, 2026, the first one stored. Beside it, `published/revisions/` gets one revision note for each pull after the first: the comparison of that pull with the one before it, as data, and with it the full list of the counts that differ. The corrections log is written from them ("The corrections log").

**The job** is `.github/workflows/edition.yml`. What it decides and writes is `sazips/monthly.py`, and whether it has anything to do is `sazips/published.py`.

1. It runs every evening, half an hour after the daily watch's check, and the owner can start it by hand.
2. It first asks whether a month is due, from the watch's own record of its checks. A month is due when the newest reading of each of the city's files runs to the last day of a month after the site's newest edition. Most evenings none is, and the job ends there in a few seconds, having installed nothing and asked the city nothing.
3. When a month is due, it still does nothing if a pull request for that month is already open, or if an issue says an earlier run failed.
4. Otherwise it runs the tests, then gets the day's snapshot through the bucket, so the pull is stored before anything else. If the pull itself does not hold the month whole, it stops there.
5. It fetches the published pull from the bucket and sets the two beside each other ("Comparing two pulls"), and builds every edition from the new pull, with the corrections log's entry for this pull in it. Then it works the newest edition's flags out again straight from the city's service ("Each flag, worked out again"). It uploads the site as a preview under the name `edition-` and the month. Since December 6, 2026 it builds every edition in Spanish too and uploads the Spanish site under the same name in its own project (Spanish, "Building the Spanish site", step 5).
6. It commits three files on a branch of its own, the record's change, the revision note and the full list beside it, and opens a pull request assigned to the owner.

**The question is asked again every evening,** which is why it is a question and not a signal. A month stays due until a pull request for it is merged, so an evening the job fails, or a day the city's files are caught half loaded, is made up the next. A month that arrives in parts is due on the day it is whole. If the owner closes a proposal without merging it, the next evening proposes the month again from that day's pull: a proposal being looked at is left open.

**When it fails** on an evening run it opens one issue, assigned to the owner, and while that issue is open the evening run does nothing. So a fault that lasts does not pull the city's files and store a snapshot every day. Closing the issue lets it ask again. The tests run before the city is asked anything, and one of them holds that the postmark is drawn for the six months after the site's newest edition, because an edition cannot be built without its month's mark. The marks are drawn through December 2028.

**What the pull request says.** The dates line as the pages will carry it; which pull would replace which, and which months arrived; the preview's address, and under it the Spanish preview's; the month as the front page will say it, in the page's own sentences, with every zip the page names; the comparison's own report of what the city changed in months already published; and the check's own report of each flag worked out again. If a reading does not hold, the pull request says that before anything else. Then what was checked before it opened and what was not. No sentence in it is written by a model: each is fixed, or filled from the same figures as the page.

**It proposes nothing unless every edition builds and the check of its flags could be run,** and it never proposes a pull older than the published one, or one that no longer holds a month the site has. Each of those stops the job with the reason.

**By hand only,** a pull that adds no month can be proposed: the box "even without a new month". That is for a test, or to rebuild from a newer pull. The evening run never does it, because the site is a monthly edition and what the city changes in between goes in the next edition's revision note. A run started by hand skips the evening's questions and goes straight to the pull.

**What merging does.** `.github/workflows/publish.yml` runs when `published/site.toml` changes on main, and since December 4, 2026 when an entry of the corrections log that was written by hand is merged under `published/entries/` ("The corrections log"). It fetches the pull that file names, builds every edition and uploads the site, and since December 6, 2026 the Spanish site with it, to its own project. Until launch each upload is a preview, under the name `staging`, and not the address sazips.com or es.sazips.com will serve: the owner chose that on December 1, 2026, because the site is not finished. He chose the same day that the job starts on its own and does not wait to be started by hand, since nothing it does publishes. Launch changes it in a pull request of its own. It did: since launch the job publishes (Phases, "The launch").

**A merge that changes what the site is built from rebuilds it too,** by the owner's choice of December 9, 2026. Until then a fix to a page reached the site only with the next month's edition, or when he started the job by hand: three such merges of December 8, the fixes for a narrow phone, answer 5 and the lifeline's line, were on no preview the next day. The job now runs as well when a merge changes anything under `sazips/`, which holds the code, the strings and the maps, or under `design/logo/`, which holds the marks, or `requirements-site.txt`, or the job itself, which names the typefaces. A change to the spec, the tests, the mockups, the watch or another job starts nothing. Merges close together do not pile up: a run under way is never cut short, which could leave one site uploaded and the other not, and of the runs that wait behind it GitHub keeps only the newest. A run takes about half an hour. The same holds after launch, so a fix the owner merges is on the site within about that. Two more tests hold the job to what starts it and to one run at a time.

**Three previews, three names.** `preview` is the job started by hand. `edition-` and a month is a proposal waiting for the owner. `staging` is the site as rebuilt from the published pull. None is the branch the project's own address serves, and the upload script refuses that one.

**What GitHub requires.** The repository must let a job open a pull request; the owner turned that on on December 1, 2026. A pull request opened by a job starts no checks of its own, so the job runs the tests itself before it proposes anything.

**Not built.**

- A reviewer that reads the built pages.

**What its first run found.** The rebuild first ran on December 1, 2026, when the pull request that added it was merged, because that one added the record. It took 14 minutes and every step was done: the published pull was fetched from the bucket, all 33 editions were built and the site was uploaded under `staging`. The front page, a brief, a receipt, the methods page, the questions page and an older edition were opened there, and each was the page it should be. The run showed one fault, in the site and not in the job: an address the site has no page for was answered with the front page ("The not-found page"). As of December 1 the evening job has not run: its first evening is December 2.

**The first real month.** November 2026, proposed and merged on December 7, 2026: the first month to go the whole way with no step started by hand.

- **The watch saw it.** The city's calls file gained November that day, with no change to an earlier month, and its offenses file had gained it on December 3. The watch's check of 5:19 pm recorded the 74 new counts and opened its issue for a new month.
- **The job proposed it.** The evening job found a month due, ran the tests, pulled the city's files, built all 34 editions in both languages, worked November's flags out again and opened the pull request at 6:29 pm, with a preview of each site.
- **What it said.** "49 of 51 zip codes had a normal November. Two didn't." 78205 is unusually high at 351 and 78230 unusually low at 213. The city's total, 10,036, is below its usual range. October's three flags are flags no longer. The check asked the city 94 questions, and all 33 flags the edition makes held.
- **What the city had changed in months already published** was the first refresh: 436 counts in four kinds of table, 82 of them a zip's offenses for a month, and the two readings worked out from the watch's counts on December 4. It was the first real comparison of two pulls.
- **How it was read before the merge.** No reviewer that reads the built pages is built, so it was done by hand, and nothing in the proposal was found wrong.
  - The city's files were pulled again the same evening on another machine and set beside a pull of November 29. The list of 436 changed counts came out the proposal's, byte for byte, and the note differed only in the day of the older pull.
  - The rules engine, run on the daily watch's own counts, gave November's readings as the proposal states them.
  - November was built from that second pull in both languages, and all 200 pages were opened at 320 and 390 px wide. The previews gave the same figures wherever they were asked: the front page, the corrections log, January's edition and the Spanish front page.
  - Merged in a scratch copy, the proposal changed its three files under `published/` and nothing else, and the tests and the check on the log's entries passed.
- **The owner merged it** at 8:43 pm. Main's tests passed. The rebuild took 26 minutes and uploaded both sites under `staging`.
- **What changed in older editions,** as the corrections log's first entry says: January 2026 gains a sixth flag, 78250, and its front page goes from five flagged zips to six; in October 2026, 78229 goes from inside its usual range to below it. No flag the site had shown stopped being one.
- **The daily check on published readings,** merged an hour before, was run against the new record. The watch's counts add up to the records the note gives for each file, 569,748 offenses and 6,710,311 calls: the first time that rule met a real note. Nothing has changed since the pull. So no issue was opened for the first refresh: the log's first entry carries it.
- **The first real note is pinned for the tests,** with the list beside it, under `tests/fixtures/revisions/`. The catalogue shows six of the log's sentences as the log said them of this pull, and the Spanish of the same six is read back with its figures: Google read five new texts, and each came back meaning what the English says, "The December download differs from 82 figures published here, in 24 months from April 2023 to October 2026." among them. Five more tests hold the entry's figures as a worked example, 1,237 in all. Broken 14 ways in a scratch copy, the pinned note, its list, the catalogue and the copy of the readings, each is noticed by a test.
- **Found while reading, and not the proposal's doing.** On a Spanish brief, "Demasiado pocas" in the wait section's large figure runs past its column below about 370 px wide, and the page scrolls sideways at 320: 46 of the 61 briefs, in October's edition as much as November's. The earlier look at the Spanish site missed it. It is not fixed here. And the log's first entry says "Two verdicts changed": whether "verdict" is the word is a question the owner has left open, and it now shows on a real page.

### Each flag, worked out again

Built December 1, 2026: the second code check under "Checks and review". The first, that every way of counting a file gives the same total, is the pull's own ("The one command").

**Why.** An edition is built from a snapshot: one pull of counts for every zip at once, saved, stored in the bucket, fetched, cut at the month and read back. A fault anywhere on that way would put a wrong flag in a pull request, and nothing would notice. So after the editions are built and before a pull request opens, `sazips/recheck.py` asks the city's service again for the counts behind what the newest edition says, runs the same rule on the answers, and sets the two readings beside each other.

**What is worked out again.** The owner chose this on December 1, 2026, from three: only the flags an edition makes; those and every zip's reading on the front page; or every reading on every brief, about 8,000 in October 2026, which is a second pull by another route and several more minutes of load on the city each month. He chose the second.

| Where the site shows it | Worked out again | In October 2026 |
| --- | --- | --- |
| The front page | The city's reported crime and every zip's, flagged or not. The page counts the zips that had a normal month, so a flag that should have been made is caught as well as one that should not | The city and 67 zips, 3 of them flagged |
| A flagged zip's receipt | Every type of offense in the zip, since the receipt names types by their reading | 65 types in 3 zips, 2 of them flagged |
| A brief | Each flag: a zip's calls, and each kind of call, where the rule says unusually high or low | 3 zips' calls and 24 kinds of call |

That is 160 readings, 32 of them flags, from 95 questions. Three types of offense that the rule flags in October are in zips with no receipt, so no page judges them and they are not among the 32.

- **Each question is about one zip, or about the whole city:** its records month by month over the 14 months the rule reads, and by type of offense or kind of call as well for a receipt or a brief. The pull asks about every zip at once over every month a file holds. A question holds a five-digit zip and nothing else from the tables: no name of a type or a kind is put in one.
- **The answers are judged with the file's first month as the city gives it now,** not as the snapshot recorded it. A file that no longer holds the month whole, or now starts too late for the rule, stops the check.
- **A reading comes out one of three ways.** Every count is what the pull holds. Or a count differs and the reading is the same. Or the reading itself differs, whether or not it is a flag: a zip that was inside its usual range and is now above it is said, because the front page counts and lists such zips. The city can change any month at any time, so a count that differs may be the city's doing since the pull.
- **It changes nothing:** not a number, a sentence or a flag. The pages and the record stay the pull's. Its report is fixed lines filled with its figures, as the comparison's is.

**What the job does with it** ("The month's edition"). With no check there is no proposal: if the city's service does not answer, the job stops before anything is written and its failure is the owner's to see. When the check runs, its report goes in the pull request under "Each flag, worked out again". A reading that does not hold is the first thing the pull request says, and the proposal still opens: the owner decides, and a proposal he closes is made again the next evening from that day's pull.

**By hand:** `python -m sazips.recheck <snapshot> [--month <YYYY-MM>]` prints the report. It ends with 0 when every reading holds, 1 when one does not, and 2 when it could not be run.

Every limit, and its reason:

| What is not worked out again | Why |
| --- | --- |
| On a brief, a zip's calls or a kind of call that the edition does not flag | The owner's choice above: it would be a second pull. A flag a brief should have made is not caught by this check. The pull request says so each time |
| Any edition but the newest | An older edition was the newest once. The 33 editions built before this check existed were never checked this way |
| The waits and the call outcomes on a brief | Neither is a flag: the rule does not judge them |

**Tried against the city's service on December 2, 2026.** The city's open-data site was down on December 1 ("The daily watch"), the day the check was built, so it first ran only against a stand-in that holds what a pull holds. The site was answering again the next morning, and the check was run for real on the October 2026 edition, built from the pull of November 29: 160 readings from 95 questions, in 56 seconds. The city's firewall refused none of them. All 32 flags held, every reading was what the edition says, and every count was what the pull holds.

### The rules engine

Built November 25, 2026, as the first piece of the monthly job. It is the `sazips` package in the repository.

- It takes a table of counts by zip and month, the same form the daily watch records, and judges any month: the city first, then every zip.
- The rule is written once, in one file, and knows nothing about zips, offenses or calls. The same code judges every measure.
- Its arithmetic is exact, so the same counts give the same verdict on any machine. No rounding decides a flag.
- Its tests reproduce the worked example at the end of this spec, the quiet July front page, and the 22-month totals from the test of the flag rule.
- It fills the sentences a page carries, writes the front page and the receipts, and reads waits and outcomes from two tables of counts. Each is described next.

### The sentences

Every sentence the site fills in from its figures comes from a template. No model writes or rewrites a sentence when the site is built. Decided November 25, 2026.

- The words are in one strings file per language, `sazips/strings/en.toml` for English. `sazips/sentences.py` picks which sentence fits and fills in the figures, and does nothing else.
- A sentence can only say what its figures say, so the same counts always give the same page, and a test can check every word.
- The first draft covers the front page, the five summary sentences of a brief, and the lead of a brief whose crime is too few to judge. It was taken from the mockups and reproduces their sentences word for word from the engine's verdicts. The wording is the owner's to change.
- docs/sentences.md lists every sentence with when it is used and a real example, found by running the code over every month on record. A sentence with no example has not been needed yet. A test keeps that file in step with the strings file.
- Counts of zips, kinds and months up to ten are written as words, and counts of records as digits. Percents are whole, with halves rounded up. A share is said as the nearest plain fraction, such as "two of every three calls", with "about" when it is more than 1.5 points away.
- A sentence about one month never claims more than the rule knows. "One low month does not count as unusual" is used only when last month was inside the range; when both months were outside without the margin a flag needs, the sentence says so.
- A model still has two jobs, both outside the build: drafting wording for the owner to approve, and reviewing the monthly pull request.

### The first page

Built November 25, 2026: the front page for any month, in `sazips/site`. It is the first page the code writes.

- `python -m sazips.site <offenses.csv> <areas.csv> <YYYY-MM> --pulled <YYYY-MM-DD>` writes the page, its map and the site's shared files under `build/`.
- Nothing in it computes a figure or words a sentence. The verdicts come from the rules engine, the sentences from the templates, the labels and footer from the strings file, and a Jinja2 template lays them out.
- The look is one stylesheet, `sazips/site/static/site.css`, written from the mockups' own values. The faces are served from the site itself, and the page asks no third party for anything.
- The map is drawn from the Census Bureau's zip shapes, kept as a small file in the repository. A flagged zip is filled and named. In a month with no flags, each zip outside its range gets a dot.
- A flagged zip too small to hold its name gets a marker beside the name: a circle when unusually high and a square when unusually low, as everywhere else, so a flag does not rest on its color alone. Until December 1, 2026 the marker was a circle either way, and four editions had drawn a navy circle: December 2024 for 78229, July and November 2025 for 78204, and January 2026 for 78215. The fault was found by reading the code, when the owner asked why 78235 had a dot.
- **The map draws every zip with a brief, and outlines the ones too few to judge.** Changed December 1, 2026. It had drawn only the 51 zips judged on reported crime, so a zip with a brief and too few offenses on file was a hole in the map or missing from its edge: 78234 in the middle of the city, 78236 and 78243 in the southwest, and 78239 at the northeast edge, part of which is Windcrest. The first is taken to be Fort Sam Houston and the next two Lackland Air Force Base, which has not been checked, and the page names neither. Nothing said what the holes were, and the owner asked. All 61 zips with a brief are drawn now. One the month does not judge is outlined and left the color of the page, and the legend ends with "Too few to judge", the rule's own words. A small zip judged in one month, as 78255 was in July 2024, is filled that month.
- **The map keeps the frame of the 51.** The owner chose this from three, with a drawing of each: the legend alone; the ten others outlined in the same frame; or the frame grown to hold all ten whole. The ten are large and mostly outside San Antonio, and holding them whole makes the map a quarter taller and the city smaller. So the frame is the 51's, as the shapes file records, and four of the ten run past its edge and are cut there: 78260, 78261, 78264 and 78266. The page's count of zips and its sentences are unchanged: they cover the zips judged, and the picture's words for a screen reader do not name the outlined zips.
- A zip's patrol area comes from a table of its records by service area for the last 12 months, by the rule under Screens and controls.
- The one script on the page makes the month picker and the zip box go to a page, and since December 4, 2026 it answers a zip that has no brief ("The zip box, for a zip with no brief"). Without it the page reads the same.
- **The zip box has a button, "Go".** Added December 1, 2026. The box brings up a phone's keypad for digits, and on the owner's iPhone that keypad has no key that sends the box, only one that closes it: a reader there typed a zip and had no way to go. Until then the page had been tried with a keyboard, where Enter sends it. The owner chose a button over going when the keypad closes. It is there to see, it works on every phone and keyboard, and a screen reader can say it. Going when the keypad closes would show nothing, and would send a reader off for tapping anywhere else after typing a zip. Enter still sends the box where there is a key for it. The button is the front page's one solid button, as tall as the box. A zip the site has no brief for opened the not-found page until December 4, 2026, and is now answered under the box ("The zip box, for a zip with no brief").
- **Under 390 px wide the month picker and the zip box stack.** Changed December 1, 2026. Side by side, the picker cut months short on narrower phones: "September 2026", the longest it shows, needs 119 px, and the picker had 114 at 375 px wide, 106 at 360 and 86 at 320. At 375 that cut September, November and December; at 360 February as well; at 320 every month but April to July. The owner chose stacking over a shorter month, which is new wording and still tight at 320, and over smaller type, which helps at 375 only. Each control is then the full width. From 390 px they sit side by side as the mockup has them, with 125 px for the month.

Checked against the mockups, drawn in the same browser at the same width, by `scripts/compare_page.py`:

| Month | Words | Pixels |
| --- | --- | --- |
| October 2026, three flags | Every line the same, less one mockup-only button | The same down to that button, but for the order the map's outlines are drawn in (0.03% of pixels) |
| July 2026, no flags | Every line the same, less that button, plus the caption under the range bar | The same down to the map |

What the page does that the mockups did not settle:

- **Which receipt the box leads into.** In a month with flags, the "How we know" box shows one flagged zip: the one with the most offenses that month, so the example has the most records behind it. October's is 78216, as on the mockup.
- **The caption under a range bar.** "The dark band on each bar is the zip's usual range" now appears wherever a row has a bar. The quiet month's mockup had a bar and no caption.
- **The month picker lists every edition, on every edition.** An edition's tables are cut at its month, so its page cannot see the months after it. The job tells it every edition by name (`--editions`), for the picker and nothing else: the picker is the one place an older edition's page names a later month, and no figure on the page comes from one. Before November 30, 2026 an older edition listed only the months up to its own.
- **The picker shows the page's own month.** A browser that goes back to a page restores the month last picked on it, so the picker named one month over another month's page, and picking the named month again did nothing. The script now sets the picker to the page's own month whenever the page is shown. Checked in Chrome: newest to March 2025, on to October 2026, then back twice.
- **Addresses.** A brief is at /78213/2026-10, as set under Agent access. New here: a month's front page at /2026-10/, with the latest month also at the top of the site; a receipt at /78216/2026-10/offenses; and the list of every zip at /2026-10/zips. They are in one place in the code and easy to change.

- **A month with a flag links the list of every zip under "Everything else".** Added December 2, 2026, with the list (How it runs, "The list of every zip"). The mockup has the link too.

Left out on purpose: the mockups' "See an example brief: 78213" button, which was there to move between mockups.

Not built yet: the map on a brief, and the other pages the front page links to; the Spanish pages; the data file beside each page; and the dated postmark for months other than the two already drawn, which `scripts/mkmark.py` makes.

### The receipt

Built November 25, 2026: a receipt for each zip a month flags on reported offenses, with its copy as plain text. Given counts by type (`--types`) and police reports by month (`--reports`), the same command that writes the front page writes them.

- The built receipt for 78216 and its mockup are the same, word for word and pixel for pixel, once the mockup's "What drove it" was brought in line with the rules below.
- **Types listed.** Every type of offense that averages 30 or more a month in the zip, with its count and usual range, and a smaller type only when its change is more than luck could explain. The type that makes up most of the drop, or rise, comes first. A line under the list says which types are listed. For 78216 that adds drugs to the four the mockup had. For 78235, where no type averages 30, the chance check lists theft: 44 against a usual 9 to 36. Its receipt had said no type could be broken out. It now says most of the rise is theft.
- **"Most of the drop is theft."** Said when one type makes up more than half of the gap between this month and the zip's 12-month average. Otherwise the page says no one type accounts for most of it.
- **Then, in order:** which types were outside their own usual range this month, which of those were outside it last month as well, and which went the other way. Each is a template, filled from the same rule that judges a zip.
- **"The two lowest months since the city's records begin"** appears only when it is true.
- **Place notes.** A line such as "78216 holds the airport and a large mall" is written by hand, one zip at a time, and kept in the strings file. Only 78216 has one so far.
- **Plain names.** Seven offense groups had the site's plain name when this was built, and any other kept the city's own. The table was finished on November 28, 2026: "Plain names", below.
- **The copy as text.** It is written beside the page, at /78216/2026-10/offenses.txt, and it is what the "Copy this receipt as text" button copies: the claim, the 12 months, the types, what was counted, the rule in one sentence, what to keep in mind, the source and the page's address.
- **Share and print.** Share opens the phone's share sheet, or copies the link where there is none. Print opens the browser's print dialog, and a first print stylesheet drops the buttons and the navigation.
- "Report a problem" starts a letter to the project's address with the zip, the month and the receipt's claim in it, since December 1, 2026 ("The About page"). Until then it led to the About page, which was not built.

Not built yet for receipts: a note on how much of the zip San Antonio police cover. Every flag has had its receipt since December 2, 2026 ("Which claims get a receipt", next).

### Which claims get a receipt

Decided December 2, 2026, by the owner: **every flag gets a receipt, and only a flag.** A zip's reported crime, a zip's calls, and each kind of call in a zip, wherever the rule says unusually high or unusually low. Since December 3 the city's own total is on that list too ("The receipt for the whole city", below): it had been left off, and in four months it is flagged. That is what the methods page promises, "Every flagged number has a receipt", and what the flag check works out again each month ("Each flag, worked out again").

He chose from three, with the counts over the 33 editions built from the snapshot of November 29, 2026, 61 briefs each:

| Choice | Receipts it adds to the 40 for reported crime | What it would mean |
| --- | --- | --- |
| Every flag | 55 for a zip's calls and 879 for a kind of call: about 28 a month | Chosen |
| Every reading outside its usual range | About 6,950 more, nearly all kinds of call one month outside | A receipt is a page and its copy as text, so about 13,900 more files. The site is about 4,300, and the host's free plan allows 20,000 |
| Only a zip's two totals | 55 | The 879 flagged kinds of call would have none |

**For every other reading the brief is its own receipt:** the chart of months, the rule under "How to read this", and a button that opens the month's records at the city. Reported crime has had that button from the start, and calls since December 3, 2026 ("The month's calls at the city", below).

**A flag on a brief opens its receipt.** Since December 2, 2026 the status line of a flagged "Reported crime" carries "How we know", the front page's words, and the brief's copy as text gives the receipt's address with that line: "How we know: https://sazips.com/78216/2026-10/offenses". A flagged "Police calls" has had the same since later that day ("The receipt for a zip's calls", below), and so has the row of each flagged kind of call ("The receipt for a kind of call"). No other reading has the link. The link was tapped on a touch screen at 320, 360 and 390 px wide on October's flagged briefs and opened the receipt. Neither mockup of a brief shows a flagged one, so there was none to bring in line.

**Answer 7 on the questions page** said "Every claim has a 'How we know' link". With this choice it is every flagged number, and the owner reworded it on December 3, 2026: "Every number that is unusually high or low has a "How we know" link. It opens a receipt with the months behind the number, what was counted, and a link to the same records on the city's site. For the rest, each zip's page has buttons that open the month's records at the city." Writing it turned up the one flag with no receipt, the city's own, which was built the same day so that the answer is true.

**The month's calls at the city.** Built December 3, 2026: every brief ends "Police calls" with a button, "Open these 2,041 records at the city". It is the sentence of the button under "Reported crime", filled with the month's calls, and it opens the zip's calls for that month in the city's own records, every kind. A month with no call would have no button. None of the 2,013 briefs on file has such a month.

- **Outlined, not solid.** The brand book allows a screen one solid button, and a brief's is the one under "Reported crime". This one takes the outlined form, which the brand book says does not count. As a link, the outlined button stood 50 px tall where the mockup's is 48, its edge added on top of its height, and its words turned the color of the page under a pointer. Both are fixed in the stylesheet, and a test holds them.
- **Tried against the city** on December 3, 2026, as a phone's browser asks: the busiest month of any brief on file, 78207 in August 2026, gave 9,859 records, 6.0 MB, in about two seconds; the busiest October, 78207 again, 9,011; and the quietest, 78243, 5. Each is the count the snapshot holds.
- **The mockups** of the briefs for 78213 and 78239 carry it, and the built pages match them as before: 78213 in every pixel and every line but the one that gives the day of the pull.
- **Checked** at 320, 360 and 390 px wide on the busiest, the quietest and the mocked brief: the button is 48 px tall, as wide as the column, on one line, and the last thing in its section.

### The receipt for a zip's calls

Built December 2, 2026: when the rule flags a zip's calls, its brief's "Police calls" status line carries "How we know", and the link opens a receipt at `/<zip>/<month>/calls`, with its copy as plain text at `/<zip>/<month>/calls.txt`. The brief's copy as text gives the address with that line. Over the 33 editions that is 55 receipts, three of them in October 2026: 78216, 78221 and 78240, each unusually low.

- **One page draws both.** It is the receipt's template, and the receipt's sentences wherever they do not speak of offenses: the month before, why it was flagged, the two lowest or highest months on record, the per-day line, the place note, the foot. Its strip closes to the brief, where its link is. The receipt for reported crime closes to the front page, where its row is.
- **Written with the brief.** The kinds of call on the receipt are the brief's own judging of them (`sazips/kinds.py`), so the two cannot disagree. A zip with no brief has no reading for calls anywhere on the site, so it has no flag to give a receipt to. Counted over every zip with calls on file there were 59 flagged months, four of them in zips with no brief.
- **Its words for calls.** The receipt for reported crime is written for offenses throughout, so each line that says what was counted has wording of its own for calls, under `receipt.calls` in the strings file: the claim ("78216 had 4,653 police calls in October. Its usual range is 4,862 to 5,581."), the chart's caption and what is read aloud in its place, "4,653 calls", what was counted, the source, the note for a zip under 30 calls a month, and what to keep in mind. A test holds the page and its text to saying "offense" nowhere. In the copy as text the rule says "a zip, or a kind of call within it".
- **What was counted** says every kind of call the city publishes is counted, and that calls police start themselves are counted too: "a traffic stop or a patrol past an address is logged as a call."
- **Keep in mind** says what the count cannot tell: "Fewer calls can mean less happening, fewer people calling, or fewer stops and patrols by police. These figures cannot tell which." The receipt says no more about why.
- **What drove it** lists every kind that can be judged, with its count and usual range: the kinds people start, then the kinds police start under "Started by officers", with the brief's note on why they are apart. Within each, the kind that makes up most of the drop, or rise, comes first. A phone shows the first eight kinds people start and opens the rest on a tap; with no script, on paper and in the copy as text the list is whole. 78216's has 24 and 6.
- **Which kinds were outside their usual range** is said in the brief's own sentence, not a new one. That sentence counts the kinds people start. So it sits under their list and above "Started by officers": under both lists, "Six kinds of call were outside their usual range" would have read as counting the five kinds police start that were outside theirs too. Where only kinds police start can be judged, the sentence is left out: it would say no kind can be judged, over a list of some that are.
- **"Most of the drop is in one kind of call: traffic related."** Said when one kind makes up more than half of the gap between this month and the zip's 12-month average, as on the receipt for reported crime. When police mostly start that kind, the next sentence says so: "Police mostly start that kind themselves." Of the 55 receipts, one kind holds most of the change in 16, and in 15 of those it is a kind police start: traffic related in eight, on-site activity in three, patrol-by in three and a high-visibility crime plan in one. The other is 911 hang-ups, in 78260 in June 2024. In 38 no kind does.
- **When the kind that holds most is too few to judge, neither sentence is said.** Whether one kind holds most is worked out over every kind, the ones the receipt does not list included (`sentences.most_of`). In one of the 55, 78252 in April 2025, 61 of the 113 calls over the zip's average were a high-visibility crime plan, which is too few to judge there. Naming it would call out a kind the rule does not judge, and "No one kind of call accounts for most of the rise" would be false. The brief lists the kind, with its count and usual range, under "Too few to judge". The receipt for reported crime now goes by the same: its sentence had been worked out over the types it lists alone. None of its 40 receipts changes, because the one with a small type holding most, 78253 in October 2024, lists no type and already says so.
- **The records link** opens the two months of the zip's calls at the city. It was tried on December 2, 2026 for 78216: 9,142 records, 5.5 MB, in under two seconds, the 4,489 and 4,653 the receipt counts.
- **Checked.** All 55 were opened at 320 and 390 px wide with the list unfolded: nothing ran past the edge, overlapped or stayed hidden. October's three were opened from their briefs by a tap on a touch screen at 320, 360 and 390.
- **No mockup.** The receipt's mockup is of 78216's reported crime. This page is that one with its words for calls and its two lists.
- **The flag check** already works out a zip's flagged calls again each month, and each flagged kind ("Each flag, worked out again"). It does not ask the city about every kind on this receipt's list, as it does about every type on a receipt for reported crime. Widening it is the owner's choice.

### The receipt for a kind of call

Built December 2, 2026: each kind of call the rule calls unusually high or unusually low on a brief carries "How we know" under its name, and the link opens a receipt at `/<zip>/<month>/calls/<kind>`, with its copy as plain text at the same address ending `.txt`. The brief's copy as text gives the address with the kind: "Shots fired or heard 32 (usual 48 to 101, unusually low; how we know: https://sazips.com/78213/2026-09/calls/shot-fired-heard)". Over the 33 editions that is 879 receipts, 24 of them in October 2026. Each is a page and its copy as text, so the site goes from 4,393 files to 6,151 of the 20,000 the host's free plan allows.

- **Which kinds.** The kinds people start that are unusually high or low, 600 of the 879, and the kinds police start that are, 279. A kind too few to judge is never flagged, so it never has one. The receipt is the brief's own judging of the kind, so the row and the receipt cannot disagree. A zip needs no receipt for its calls as a whole to have one for a kind: 824 of the 879 are in months when the zip's calls were not flagged. They are spread over 657 briefs.
- **The page.** The receipt's template, with no "What drove it": a kind has no parts. The claim, the chart, the 12 months, why it was flagged, what was counted, the source and its records, what to keep in mind and where to look further are all there. It closes to the brief.
- **The claim** counts the kind as the brief does: "78221 had 20 shots fired or heard calls in October. The usual range is 34 to 74." A usual range with no call in it reads "There are usually none", 43 of the 879, and the month before reads "September was above it too, with 61 where there are usually none." A range of one number reads "The usual count is 31." None of the 879 has one, and a steady kind could.
- **Decimals.** A receipt gives calls a day to one decimal. A kind can run to a few calls a month, where one decimal shows nothing: a usual range of "0.0 to 0.0", an average of "0.0 a day". So a kind's receipt takes the fewest decimals, up to three, at which each of the two months reads apart from the edge of the range it is past, the range's two edges read apart, and neither edge nor the average reads as nothing when it is something (`sentences.places_for`). Of the 879, 754 take one, 111 take two and 14 take three. The receipts for a zip keep one.
- **"No call of this kind is on record here before January 2026."** Said under "Why it was flagged" when the zip's first call of the kind falls inside the 14 months the receipt shows, so that part of the usual range is from before the zip had any. 101 of the 879 say it, and 88 of those are automatic crash alerts, a kind the city's file has no call of anywhere before January 2026. That one kind is 1 in 10 of every flagged kind of call on the site. The rule judges every kind the city defines and none is set aside by hand, so these are flagged as any other is. The receipt says what the record shows and no more. Whether a kind this new should be flagged at all was put to the owner on December 9, 2026, and he left the rule as it is. Of the 906 flagged kinds in the 34 editions, automatic crash alerts are 88: 26 in February 2026's edition, 28 in March's, 18 in April's, 9 in May's, 6 in June's and 1 in July's, and none since: once the usual range holds months of the kind's own, a month has to be higher than those to be flagged. In the editions of February, March and April they were 72 of the 134 flagged kinds. Each of those receipts says the line above. Setting a new kind aside would be a change to the rule: tested over history, and said on the methods page, the receipts and the corrections log, in both languages. It can be taken up if the city begins another kind as large.
- **What was counted** gives the city's own name for the kind, which is what a reader sees in the records: "Calls to San Antonio police that the city files as "Shot Fired/Heard", located in zip 78221, dated September 1 to October 31, 2026." For a kind police start it adds that work an officer starts is logged as a call.
- **Keep in mind** has three forms. A kind people start: "A call is a request for police, not a confirmed crime", then "Fewer calls of one kind can mean less of it happening, fewer people calling, or the city filing such calls under another kind. These figures cannot tell which." A kind police start: "Fewer of these calls can mean officers doing less of this work, or the city filing it under another kind. These figures cannot tell which." Each has its other side for a rise.
- **The address** uses the city's name for the kind, in lower case with a hyphen for whatever is not a letter or a digit: "Shot Fired/Heard" is `shot-fired-heard`. The site's plain name can be reworded and an address must not move. Of the 163 kinds on file no two share an address, and a test holds the 153 in the pinned table to that.
- **The records link** opens the two months of that kind in that zip at the city. It was tried on December 2, 2026 for ten kinds, among them names with a slash, a hyphen and brackets: the city's firewall passed each, and each gave the count the snapshot holds. A name with a quote in it could not be written into the query and is refused when the site is built. None has one. The link shows what the city publishes about those calls and nothing the site holds: the site's own pages still carry counts only.
- **The flag check** already works each flagged kind out again every month ("Each flag, worked out again").
- **Checked.** All 879 and the 657 briefs that link them were opened at 320 and 390 px wide. Every link has 44 px to tap, none overlaps another or the row's figures, and each lands on its page. At 320, eight receipts ran 2 or 3 px past the edge: their table of the 12 months held figures such as "0.000", and a quarter of the row holds "156.9" and no more. So a table whose figures have more than one decimal and run to five characters takes three months to a row, 15 of the 879. Those were opened again at 320, 360 and 390, and nothing runs past the edge. The receipts for a zip keep four to a row, as the mockup draws them. Measured again December 8, 2026: that check saw only what left the screen, and at 320 px a quarter of the row holds no figure of four characters or more. Below 390 px every table is now three to a row ("Words past their box on a narrow phone").
- **Not done.** The rows of the list on the receipt for a zip's calls are not links to these.
- **No mockup.** It is the receipt's page with its words for one kind.

### The receipt for the whole city

Built December 3, 2026. The city's total is judged first, by the same rule, and the front page says its reading once, under the headline. In four of the 33 editions that reading is a flag, each time unusually low: November and December 2024, December 2025 and January 2026. November 2024's front page said "Citywide there were 11,197 offenses reported, unusually low against a usual 12,126 to 13,703", with no "How we know" and no receipt behind it, while answer 7 was about to say every such number has one and the methods page already said "Every flagged number has a receipt". The owner chose to give the city's flag its receipt and not to narrow those words to zips.

- **Where.** "How we know" sits under the sentence about the city, on the month's front page and on the site's first page, and opens `/<month>/offenses`, with its copy as plain text at `/<month>/offenses.txt`. It closes to the front page. Only a flag has one: a city one month below its range has no link.
- **A zip's receipt, but for the lines that name the place.** The claim is said as the front page says it: "Citywide there were 11,197 offenses reported in November. The usual range is 12,126 to 13,703." What is read aloud for the chart says "citywide", the two months are "the city's two lowest months since its records begin", and what was counted reads "Offenses reported to San Antonio police, wherever in the city they were located ... Records that list no zip are counted too." In the copy as text the rule opens "the city's total is unusually high or unusually low when", and the last line reads "This is not a ranking. The city is compared only with its own past." The letter "Report a problem" starts is headed "the whole city". Every other line is the receipt's, under `receipt.city` in the strings file.
- **What drove it** is the city's 24 types of offense, each judged by the same rule: 13 can be judged and are listed in November 2024. It never names a zip. The front page says how many flagged zips moved with the city; the receipt says which types did.
- **No line on police reports.** A zip's receipt says how many reports its offenses came from. The snapshot counts reports zip by zip, and a report that lists offenses in two zips is in both counts: added up, November 2024 gives 10,320, where the city's service asked for the whole city gives 10,309. So the city's receipt leaves the line out.
- **Look further** names the city's address lookup and no substation: no one patrol area is the whole city's.
- **The records link** opens the two months citywide, with no zip in the question. It was tried on December 3, 2026 for December 2025 and January 2026, as a phone's browser asks: 21,128 records, 9.1 MB, in under two seconds. The snapshot of November 29 holds 21,131, so the city has changed three records since: the receipt says its counts are as pulled on that day, and the corrections log records such a change when the next pull is published.
- **No button may open more than 32,000 records.** That is the most the city's service gives one question: asked on December 3, 2026 for three months of the whole city's offenses, 41,845 records, it gave 32,000, and the page it shows a reader does not say it was cut. So a receipt whose two months pass 32,000 stops the build (`build.openable`). The four receipts for the city open 21,131 to 23,564, and two months of the whole city have never passed 28,447, in July and August 2023. A zip's largest button opens about 19,000.
- **The flag check** already works the city's reading out again every month ("Each flag, worked out again").
- **Checked.** The four were opened from their front pages by a tap on a touch screen at 320, 360 and 390 px wide, and closed again: the link has 44 px to tap, nothing runs past the edge, and each lands where it should. October 2026, with the city inside its range, has no link and no page.
- **No mockup.** Neither mockup of the front page shows the city flagged, and the receipt is a zip's page with its words for the city.

### The city's records, as a table

Built December 3, 2026. A page's link to the city's records opened the city's query service, which answers in raw data: a wall of text on a phone. The owner asked whether that was meant. It was, because the number of records the city returns is the number on the page with no step of the site's in between, and no page said what would open.

**What he chose.** Three ways were set out: leave the links as they were; say on the page what will open; or, for reported crime, open the city's own table of the records. He asked about a fourth, a viewer of the site's own that every link could go through, and took the third "for now".

- **Reported crime's button opens the city's table.** The city keeps a table of its offenses file that a person can read, sort and page through, and its address can set it to a zip and to days. It says how many records it holds: "Showing 1 to 25 of 409 entries". The brief's solid button, the button on a zip's receipt and on the city's, and each row's link on the list of every zip now open it, set to the zip and the month, or the receipt's two months.
- **The query stays, as the link under the button:** "The same records as raw data". It is what the count is checked by, and what a program reads. On the list of every zip it is left off the page, for room, and is in the list's two copies.
- **Calls keep the query.** The city's table takes exact values, and the calls file keeps the time of day in the same field as the date, so no value names a day of calls. A calls button still opens the query, and a line under it says so: "This opens the city's raw data, as text. The city's own table cannot be set to a month of calls."
- **A copy as text and a data file give the query,** for both files. A program can read the query's answer. The table is drawn by a script on the city's page.
- **The table's address names every day,** because the table takes one value at a time and no range: about 950 characters for a month and 1,700 for two (`build.table_address`).
- **Tried against the city's site on December 3, 2026.** One month and two, for one zip and for the whole city: the table's count was the query's each time, 409, 795 and 20,922. Then four links were followed from pages built that day, a brief's, a receipt's and two rows of the list: 170, 795, 81 and 3, and the query counted the same each time.
- **The table shows the city's count as it is that day.** The page's count is from its pull. On December 3 the city's table held 170 offenses for 78213 in October, and the brief, pulled November 29, says 171. The dates line on every page says which pull its figures are from, and the next pull brings the page in line. Since December 4, 2026 a line under the button says so ("The city's count today", below).
- **One more thing that can break.** The table is a view of the file, and the city names it by an id (`build.OFFENSES_TABLE`). If the city rebuilds the view, these links open nothing until the id is changed here. The query is the city's documented service and does not depend on it. Since December 4, 2026 the daily watch asks the city's service for the table by that id, once a day, and opens an issue for the owner when the city has no table by it or the id names a table of another file (`watch/README.md`, "The city's table"). A refusal or a failure of the service is not taken for a missing table. Nothing is recorded for the check: the watch's record holds counts and nothing else. The watch keeps its own copy of the id, and a test holds the two together.
- **New words:** the link and the line, under `ui.records`. Each was the owner's to approve, with the pull request that added them.
- **Held by tests.** Twelve new tests hold the table's address to the days the query asks for, and each page's links. Thirty ways of breaking the code were tried in a scratch clone, and a test caught each.
- **Read over every edition.** A script read every page of a full build. Of the 2,013 briefs, the 1,945 with an offense that month have the button, set to the brief's zip and month, with the query under it, and all 2,013 have the calls button with its line. The 44 receipts for reported crime open the table for their two months, the city's four with no zip. The 934 receipts for calls open the query and carry the line. The 33 lists link the table on 2,001 rows, and their copies give the query for the same zips. The longer addresses add 4 MB: the site is 9,287 files and 262 MB.
- **The mockups and screens were changed with it:** both briefs and the receipt. The built pages are the same height as their mockups, 8,469, 7,664 and 3,431 px at 390 px wide, and nothing scrolls sideways at 320.

**The viewer, not built.** The city's service lets a page on another site read its answers, checked the same day, so a page of the site's own could ask for the records in the reader's browser and draw them as a table, for calls as well. It would change three things, and each is the owner's to decide: the site would show single offenses and calls, where it shows counts today; a page would ask a third party, which no page does; and the site's code would stand between the reader and the records. It is a larger build than any since the receipts. He may take it up later.

**The city's count today.** Added December 4, 2026. That day the owner pressed the button on 78216's receipt on the preview. It said "Open these 798 records at the city", and the city's table showed 795.

- **Both counts were right.** The preview was built from the pull of November 30, when the city held 387 offenses for 78216 in September and 411 in October, and the daily watch's record held those two counts through December 2. On December 3 the city posted November's offenses and changed earlier months with them (The road to Version 1, "The first refresh"): 78216 lost one offense in September and two in October. The table shows the city's records as they are that day.
- **Nothing at the button said so.** The line that dates the records sits above the button on a receipt, and "Keep in mind" says the city can change them, but a reader who met two counts had to work out why. On December 4, 40 of the 61 October briefs opened a count other than the one on their button.
- **Three ways were set out, and he chose the first:** a line that gives both days; a line that says what a difference means; or no line, and no count on the button. The second reads oddly under a calls button, where the raw data shows no count. The third leaves a reader who counts with a difference and no reason for it.
- **The line:** "The city shows its records as they are today. This page counts them as they were on November 30, 2026, so the two counts can differ." It says no more than that: not which count is right, and not why the city changed a record. It names no count, so one wording serves every page, the 50 buttons that open a single record among them.
- **Where.** Under each button that opens the city's records. Under reported crime's it comes before the link to the raw data. Under a calls button it comes after the line that says what opens. A brief has it under each of its two buttons, and every receipt under its one. The list of every zip says it once, at the top, for every row's link. A count with nothing to open has no button and no line.
- **In each copy as text,** after the line that dates the records: a brief's, a receipt's and the list's. An agent that asks the city for the records itself meets the same two counts.
- **Not in a data file.** The file gives the day of the pull as a date, under `pulled`, which a program can compare. Its shape is as the owner chose it.
- **Not on the front page, the methods page, the questions page, the About page or the corrections log.** None opens the city's records.
- **New words:** the line, `dates.today` in the strings file, in the owner's choice of wording.
- **Held by tests.** Nine new tests hold the line to each page and each copy, with the day the page itself gives for its pull. Seventeen ways of breaking it were tried in a scratch clone, and a test caught each.
- **Read over every edition.** A script read every page, copy and data file of a full build. All 4,936 buttons that open the city's records have the line under them, in its place: 3,958 on the 2,013 briefs and 978 on the receipts, 1,989 of them under a button that opens the table and 2,947 under one that opens the query. Fifty are under a button for one record. The 68 briefs with no offense that month have no button for reported crime and no line for it. Each of the 33 lists says it once. The 3,024 copies as text of those pages say it once, the other 38 text files do not, and no data file does. Then 157 pages were opened at 320, 360 and 390 px wide: the line takes three or four lines of type, sits 12 to 14 px from what is above and below it, and nowhere runs past the edge. It adds no file: the site is 9,287 files and 263 MB.
- **The mockups and screens were changed with it:** both briefs and the receipt. The built pages are the same height as their mockups, 8,623, 7,818 and 3,506 px at 390 px wide, and nothing scrolls sideways at 320.

### The call tables

Built November 25, 2026, as the first step of the zip brief: the two tables a brief's waits and "how it ends" are read from. No page uses them yet.

- **Waits** (`sazips/waits.py`): calls counted by zip, month, type, hour of the call and whole seconds waited. **Outcomes** (`sazips/outcomes.py`): calls counted by zip, month, kind of call and outcome, in the city's own words.
- `scripts/fetch_call_tables.py` asks the city's service to add both up, so no record is fetched. Twelve months for the whole city is 1.67 million calls in 94 queries: about 812,000 rows of waits and 111,000 of outcomes. The wait table is close to one row for each timed call, because few calls in one zip, month and hour wait the same number of seconds. A row holds no date, no incident number and no place below the zip.
- Both tables are pinned with the tests for 78213 and 78239, the two zips with a mocked-up brief, as pulled November 25, 2026. They match, call for call, the same tables built from those zips' records as fetched earlier, and month by month the counts the daily watch keeps.
- The tests reproduce every wait and outcome figure on both brief mockups, and the worked example below. The whole city's table gives the city's 17:34 and 66:18. It is too large to pin. Its sum over the 12 months is pinned in its place, since November 26, 2026, and gives the same figures as a test.
- Two figures were wrong and are corrected. The 78213 mockup said calls placed around 9 pm waited a typical 40 minutes. It is 39 minutes 29 seconds, so 39: the figure had been rounded twice. This spec and the methods mockup said about 4 in 10 calls cannot be timed. That was 78213's share. Citywide it is about half, as the data quirks now say, and the methods mockup gives the two parts: about 1 in 4 with no arrival recorded and about 3 in 10 started by an officer.
- The engine gives no wait from under 100 timed calls, for a zip and for its emergency calls, and none for an hour of the day from under 50. It gives a kind of call its own row from 50 calls.
- Added November 26, 2026, with the two decisions above. A third table, **starts** (`sazips/starts.py`), counts for the whole city how many calls of each kind an officer started. It is pinned whole: 153 kinds over 12 months. `outcomes.listing` builds a brief's list, and two new sentences say the hours and the list. 80 kinds of call had a plain name; the rest kept the city's own, among them the ones whose wording is unclear or should not be softened. Since November 28, 2026, 149 have one: "Plain names", below.
- The two brief mockups show both decisions. The page itself is the next step.
- Added November 26, 2026: `sazips/kinds.py` judges every kind of call in a zip and sorts it into the four parts of the list under "Police calls". Counts by kind and month are pinned for it for 78213 and 78239: 128 kinds and 118. The brief's sentence about kinds is now filled from that list. It had been filled from a file holding the mockup's seven groups, which is gone.

### The brief: its calls half

Built November 26, 2026, as the second step of the zip brief: the page from its top through the calls, in `sazips/site`. The section on reported crime was the third step, set out after this one, and the map is the fourth.

- `sazips/brief.py` gathers the figures: the rule's verdicts on the zip's offenses and calls, every kind of call judged, waits and outcomes over the last 12 months, and the city's change and typical wait to set beside the zip's. It words nothing.
- The page holds the opening, calls by month with every kind of call, waits, how calls end, the comparison with the city, Look further and how to read it. The opening is five sentences, or for a zip whose crime is too few to judge, a headline and two paragraphs.
- With the five call tables, `python -m sazips.site` writes a brief for each zip: `--calls`, `--kinds`, `--waits`, `--outcomes` and `--starts`, and `--city-waits` when the wait table does not hold every zip. A brief is at /78213/2026-10 and its copy as text at /78213/2026-10.txt.
- **Long lists.** A list is whole in the page. A phone shows its first eight rows, and the button opens the rest in place. With no script, and on paper, the list is shown whole. The copy as text holds every row.
- **The list of how calls end, opened.** After the kinds people start come the kinds officers start, under their own heading, and last the smaller kinds added together, set off by a rule. The mockups show the list folded, so this is new.
- **The city's wait.** It is read from the city's wait table summed over every zip: one row for each number of seconds a call waited, 15,588 rows for the 12 months where the table itself has about 812,000. `scripts/city_waits.py` writes it, and it gives the same waits to the second. It is pinned with the tests, so the city's 17:34 and 66:18 are tests now, not a check run by hand.
- **The copy as text.** The opening, the month's calls, every kind of call with its count and usual range, the waits, how calls ended by kind, the comparison with the city, the rule in one sentence, what to keep in mind and the source. It says that a call is not a confirmed crime on every brief.
- **New sentences**, all from templates. A line under the chart says where its two newest bars sit against the range, when either is outside it. The share of timed calls that waited over an hour is said as "1 in 8", to the nearest whole number. The zip's wait beside the city's is "about the same" when the two are under a minute apart, with the seconds given, and otherwise a gap in whole minutes.

Checked against both mockups, drawn in the same browser at the same width, by `scripts/compare_page.py`. It can now take the parts not yet built off the mockup first:

| Brief | Words | Pixels |
| --- | --- | --- |
| 78213, October 2026 | Every line the same | The same |
| 78239, October 2026, crime too few to judge | Every line the same | The same |

Taken off the mockups for the comparison: the map, the section on reported crime, the line at the foot on where the zip's police coverage stops, and on 78239 "What this brief leaves out".

Building one page for both mockups showed three places where they disagreed with each other and no rule said why. Both were changed to agree, by `scripts/one-off/mock_brief_page.py`:

- "How to read this" gave its lines in a different order on each. Both now follow the order the page uses the terms: what too few to judge means, on a brief whose crime is too few; usual range; unusual; waits; no report; and last, where the zip's police coverage stops. The 78239 mockup gains the line on "unusual", a word it uses for its fight calls and had not explained.
- **"How to read this" opens with a key to the marks.** Added December 1, 2026. Each reading on a brief has a mark in front of it: a red circle for unusually high, a navy square for unusually low, a solid black circle for a reading that is not flagged, and a ring for too few to judge. Nothing on a brief said so. On a small zip's brief the ring is the first mark a reader meets, under the map, and the owner took it for a stray bullet. He was offered three ways out: drop the ring from those lines, keep the marks and add a key, or make the ring heavier. He chose the key, because the other three marks would want explaining too. It is one row of the four marks, each with its words: "Unusually high", "Unusually low", "Not flagged" and "Too few to judge". Three are the words a status line says. "Not flagged" is the one new label, and the owner approved it in the pull request that added the key. The copy as text has no marks and so no key.
- The 78239 mockup said too few to judge covers "most single kinds of call". The page cannot say "most" without another rule, so it says "the kinds of call listed as too few".
- The 78213 mockup drew its charts of months 119px tall at the tallest month and the 78239 mockup 118px. Both are 119px.

A fourth difference was a design choice: how the section on calls by month is headed and what it holds. The owner settled it the same day, and every brief now follows the 78239 mockup. `scripts/one-off/mock_police_calls.py` changed the 78213 mockup to match:

- The section is headed "Police calls" and gives the month's count, its usual range and the change from last year over the chart. It had been headed "Is this month unusual?", with the totals left to the five sentences.
- One sentence of its old caption stays under the chart: "September dipped below the range, and October is back inside." The totals do not say it. The line is there on any brief when one of the two newest bars is outside the range, and 78239 has none because both are inside.
- The section now says that a call is not a confirmed crime, so the line that said so under "How to read this" is gone. The copy as text still carries it.
- The 78213 mockup is now 7,950 px tall, and the canvas shows at most 8,000 px of a board. The crime half will need room that is not there, so that mockup may have to be shown as two boards.

### The brief: reported crime

Built November 26, 2026, as the third step of the zip brief: the section on reported crime. Only the map was left, and it is the next section.

- `sazips/brief.py` now also gathers offenses by type over the last 12 months and the 12 before, how they split by the city's three classes, and the year so far beside each year on record.
- The class of each type is the city's own: `scripts/fetch_offense_groups.py` asks the city's service for it and stops if any type has two. All 24 types have one. `python -m sazips.site` takes it as `--groups`, and the city's offenses by type as `--city-types` when `--types` does not hold every zip.
- Offenses by type are pinned for 78213 and 78239, and for the city as a whole. They count the same offenses as the pinned counts by month, month for month. The classes were fetched the next day, when the city's file still held the same 559,843 records.
- New sentences, all from templates: what the chart shows; where the month sits against its range, then last month, then what the rule makes of the two; how crime splits; and the change since the first year on record. "Fewer than any month in two years" is said only when the month is lower than each of the 24 before it, by its count and by its count a day, and two full years are on record.

Checked against both mockups by `scripts/compare_page.py`, with only the map and the line on police coverage taken off:

| Brief | Words | Pixels |
| --- | --- | --- |
| 78213, October 2026 | Every line the same | The same |
| 78239, October 2026, crime too few to judge | Every line the same | The same |

Settled on the way, and written onto both mockups by `scripts/one-off/mock_reported_crime.py`:

- **Every type is listed**, behind the fold a long list has everywhere. The 78213 mockup had listed seven.
- **A percent needs 30 the year before.** With every type listed, the small ones would read badly: homicides in 78213 were 5 against 1, which is "up 400%". From under 30 the year before, the row gives that year's count: "1 the year before". The line is the site's 30 and is a starting value, not tested.
- **78239 has the same lists.** Its mockup gave no types and no years, and a section on what it left out. That section is gone. Its second figure stays "A typical month", since a percent against last October is what its opening warns about.
- **The records button is on every brief.** "Open these 171 records at the city" ends the section: the receipt for the month's count. Only 78239's mockup had it.
- **The split is said in percents**: "66% were property crimes", where the mockup said "Two thirds". The city's split beside it is in numbers, so the zip's is too.
- **Two boards on the canvas.** With the section whole, the 78213 mockup is 8,168 px tall, and the canvas shows at most 8,000 px of a board. The mockup stays one file, and `scripts/continue_board.py` cuts two boards from it for the canvas, at "Police calls". A test keeps them in step.

One example in the list of sentences changed for a reason worth knowing. A receipt for 78213 in February 2025 had been shown saying "Theft was below its usual range", from a table that held only two of the zip's types. With every type pinned the receipt names more than one, as it would on the site.

### The brief: its map

Built November 26, 2026, as the fourth and last step of the zip brief: the map under the masthead, and the line on where the zip's figures stop. Both mockups' briefs are now built whole.

- `scripts/make_locator.py` draws a zip's picture, places the names on it and measures how much of the zip lies inside San Antonio. It writes two files to `sazips/site/data/locators/`: the picture, and a record of the shares and of where each name sits. It needs the Census's zip shapes and primary roads, the city's boundary files and a geometry library.
- The page builder needs none of those. `sazips/coverage.py` reads the shares, `sazips/site/maps.py` reads the names, and the brief's template sets each name over the picture as text. There is still no map library.
- The picture has no words in it. Every name is text on the page, so it can be read aloud, translated and tapped. The picture is written once for a zip, at `/<zip>/map.svg`, and every month's brief points at it.
- Three sentences are filled from the shares, all from templates: the words under the map, the words that stand in for it, and the last line of "How to read this". The copy as text opens with "Where the figures stop".
- The two pictures are the ones on the mockups, byte for byte. A test keeps them the same.

**Where this differs from what the spec said.** The spec had the monthly job draw each map. Three things argue against that. The boundaries move when the city annexes land or the Census redraws a zip, not month to month. Drawing needs a geometry library and the boundary files, which nothing else in the job needs. And a map's names have to be looked at before it is published: the rule set 78239's name and Windcrest's on top of each other, and no test would have seen it. So the picture is drawn by a script, looked at, and kept in the repository, as the front page's zip shapes already are. The monthly job only places it. Each record gives the day its shapes were fetched. Nothing yet watches for the boundaries changing.

How a name is placed, in this order, each clear of the names already down:

- **The zip's own name** sits in paper at the middle of the largest black part, when the whole name is on black there and clear of the roads. Failing that, it takes the best spot on black. Where no black part holds it, as in 78239, it sits in ink on a paper chip at the middle of the zip.
- **Another city** is named on the picture from a twentieth of the zip, at the middle of its part. The words under the map name every city.
- **Every zip that borders it** is named. A name goes at the middle of the open part of its zip, where it sits clear of this zip, the roads, the inset and the other names. Failing that, it takes the spot inside its zip where it lies most on its own zip and least across a road. A name that would sit across hatching gets a paper chip. So does the name of a zip this one surrounds, which has to sit partly over it.
- **A highway** is named on its own line, away from the zip and the inset, where its name has room. One with no room is drawn without a name.
- **By hand, where the rule fails.** `scripts/locators.toml` holds every hand setting. The script sets them down first and places everything else around them, and it stops if a bordering zip is left without a place.

A bordering zip is a link only where the site has a brief for it. Whether 78109, beside 78239, gets a brief is one of the open questions, and nothing here decides it: with no brief, its name is plain text. The builder takes the zips with a brief from the wait table, or from `--has-brief` when the table does not hold every zip.

Checked against both mockups by `scripts/compare_page.py`, whole, with nothing taken off:

| Brief | Words | Pixels |
| --- | --- | --- |
| 78213, October 2026 | Every line the same | The same |
| 78239, October 2026, crime too few to judge | Every line the same | The same |

Settled on the way, and written onto both mockups by `scripts/one-off/mock_locator.py`:

- **Every bordering zip is named.** The 78213 mockup named four of six. 78201 and 78231 are added.
- **Every other city is named in words.** The 78213 mockup said "mostly Castle Hills". The words now name Balcones Heights too.
- **One wording for every zip.** The two mockups had worded the map and the line at the foot differently, by hand. Both now read from the same templates: "Zip 78213 is black where it is inside San Antonio, about 70% of its area."
- **A share is a share of area**, and the words say so. The mockups said "about 70% of it".
- **"Figures", not "calls".** The 78213 mockup's line at the foot said "San Antonio Police calls only". A brief covers reported offenses too.
- **No compass words.** The mockups' descriptions for a screen reader said "in northeast San Antonio" and "between I-10 on the west and US 281 on the east". Those were written by hand, and which side of town a zip is on is close to the open question of named sides. The description now gives the highways named on the picture and the shares.
- **Three names stay where the rule puts them.** The 78213 mockup had moved "I-10", "78230" and "78212" by hand. The rule's places read well, so they are kept, and 78212's name gets a chip where it meets Olmos Park's hatching.

Not done yet:

- **Maps for zips outside the 51.** Done for the 51 on the next step, below. A zip without a map gets no brief: the builder stops and says which is missing.
- **What "outside any city" is.** It is taken to be county land and military bases, as under Coverage. It has not been checked zip by zip.
- **A name's size is fixed and the picture's is not.** Done November 27, 2026, below: every size on the picture is now a share of its width, so the map is one picture on every phone. Names had been placed for a phone 390 wide and kept their size on any other. On a narrower phone they crowded.

### The maps for every zip

Drawn November 26, 2026: a map for each of the 51 zips judged on reported crime, and 78239. Each was looked at, twice, on a sheet that draws it as its brief does.

- **One fetch for every map.** `scripts/fetch_locator_shapes.py` fetches the city's limits, the other cities, every Census zip shape around the city and the Census's primary roads in one go, and notes the day. `scripts/make_locator.py data/shapes <zip> ...` draws from that folder. The first two maps had each been drawn from shapes fetched around one zip.
- **52 maps, 551 names.** 52 zips' own names, 320 bordering zips, 13 other cities and 166 highways. (550 since the maps were drawn again on November 27, with 165 highways: below.) The rule places all but four. By hand: 78239's own name and Windcrest's, as before, and "I-10" on 78256 and 78257, which would otherwise name no road. Two maps are framed by hand: 78201 is drawn a little smaller and 78258 a little higher, to give the zips along their edges room.
- **A sheet for looking them over.** `scripts/preview_locators.py` writes one page with every map on it, each drawn by the brief's own template at a phone's width, with whatever the script flagged under it. The map's figure is now a template of its own, `locator.html`, which the brief includes, so the sheet cannot drift from the page.
- **The script says what to look at**: names on top of each other, off the picture, over the inset or across a road. After the changes below it lists 26 things on 18 maps, all of them a bordering zip's name across a road or on a chip over the zip, in places with no better spot. (22 on 14 maps since November 27.)

What the first full run showed, and what changed:

- **The rule had no room for a bordering zip on 27 of the 52 maps.** It wanted an open circle in the middle of each neighbor. It now tries that first and then looks for the best spot for the name itself, so none is placed by hand for want of room.
- **Bordering has to run both ways.** It was measured on the picture, so it depended on how large a map was drawn: 78258's map named 78231, and 78231's did not name 78258. It is now measured on the ground, at 25 metres, and a test checks every pair. The two are 48 metres apart and do not border.
- **A zip's own name was set by the middle of a circle too**, which let a digit hang off the black on a narrow zip. It now goes where the whole name is on black.
- **A highway's name gives way.** With every bordering zip named, a highway's name sometimes had nowhere clear to go. It is then left off, and the road is still drawn.
- **The 78213 map gained a piece of road.** Its roads had been fetched around the zip alone, and the picture reaches farther: a stretch of Wurzbach Parkway at its right edge was missing. Both mockups' pictures are redrawn from the one fetch. On 78213 the names of 78201, 78212 and 78231 moved a little, by rule.
- **Two rows of the coverage table were a point off**, as said under Coverage.

24 of the bordering zips named on these maps have no map of their own: they are outside the 51. Their names are plain text. Nine of them are in the offenses file and would need a map before they could have a brief: 78234, 78236, 78243, 78255, 78260, 78261, 78263, 78264 and 78266.

The pictures add 3.7 MB to the repository, 72 KB a map on average and about a third of that when a server compresses it. Most of the weight is hatching.

**Nine more maps, November 29, 2026.** The nine zips named above now have a map each, drawn the same way and looked at on the sheet: 61 maps and 625 names. The nine carry 75 names: their own, 45 bordering zips, two other cities and 19 highways. The rule placed every one.

- 78243 is framed by hand, drawn smaller so that Loop 410 is in the picture: at the usual size its map showed no highway.
- 78261's map names no highway, the one map that does not. No primary road crosses its picture. Framed wide enough to take one in, the rule set "US 281" where it read as the name of Loop 1604, so the usual frame stands.
- The script lists five things to look at on four of the nine, each a bordering zip's name across a road, in places with no better spot.
- On 20 of the first 52 maps, 26 names that were plain text are links now, because the zip they name has a brief. No picture or record of those maps changed: a name is a link or not when the page is built.
- 19 bordering zips named on the 61 maps have no map of their own, and none of them is in the offenses file.
- All 61 October briefs were opened in a browser at 320, 360 and 390 px wide. Nothing runs past the edge of a page, and the nine new maps hold to the same measure as the first 52.

### What all 52 briefs showed

Built and read November 27, 2026: every brief for October 2026, the 51 zips judged on reported crime and 78239, from the whole-city call tables of the November 25 pull. Those tables stay on the machine that fetched them, as the city's records always do. Only two zips' tables are pinned for tests, so this was the first time the builder met the other 50.

Each page was opened in a browser at four widths, from a phone 320 px wide to one 390 wide, with its lists folded and unfolded, and checked for anything past the edge, clipped or overlapping. The text copies were searched for the slips a template can make: a count of one, two numbers in a row, a range with nothing in it, a value left unfilled. Then the openings were read, all 52, and the whole text of five zips the mockups never showed: the one flagged high, one flagged low, one above its range for a second month, and the two smallest that are still judged.

What held:

- All 52 build, and no figure is left unfilled.
- At 390 and 375 px wide nothing off the map ran past the edge, clipped or overlapped, folded or unfolded.
- The brief of a flagged zip reads right. 78235 is the one zip unusually high in October: its opening, its chart and the lines under it say so in the rule's words, and its types and years follow.
- The briefs use 87 of the sentences. 43 of them had never been needed by either mockup, and they read as meant apart from the five slips below.

Faults in the page, fixed the same day:

- **A tap on one zip's name could open another's brief.** Each bordering zip's name on the map had a tap area 44 px square. Where two names sit closer than that the squares overlapped, and the one later on the page took the tap: on 78216's map a tap on 78231 opened 78248. Six maps had a name whose own digits were under another's square. A link is now tapped across 44 px only where it has the room. Where another name is nearer, its tap area stops at that name's edge, or halfway across the gap when the other name is a link too. The page builder works that out from the room each name takes. A plain name, of a zip with no brief, takes no taps at all.
- **On a phone narrower than 390 px the map's names crowded.** A name's place was a percent of the picture and its size was fixed, so as the picture shrank the names closed in: at 360 px wide, 17 maps had names touching or a tap landing on the wrong name, and "Highway 151" ran off the edge of two. Every size on the picture is now a share of its width. The map is one picture at any width, and what is checked at one width holds at all of them. A browser too old for that keeps the fixed sizes.
- **And a long row of the offense list pushed the page sideways** on the same phones, by 2 px at 360 wide and on every brief at 320. The figures of such a row now drop to a line of their own.

Finding the first fault showed another, under it:

- **A name's size had been reckoned from its number of letters.** The script that draws a map took a neighbor's name as 36 px wide, a city's as 4.6 px a letter and a highway's as 6.3. Letters differ: "Alamo Heights" came out 11 px short and "Highway 151" 8 px short, and five digits run from 35.6 to 40.8 px. So its check for names on top of each other was looser than the page. Measured with the real sizes, the maps as drawn on November 26 had three pairs of names touching, two names off the picture and five over the inset. On 78242's map, 78243 and 78226 read as one number.
- The script now measures each name from the faces the site serves, with the browser's own shaping, and agrees with the browser to a fiftieth of a pixel on all 550 names. It writes the room each name takes into the zip's record, which is what the page builder reads to keep taps apart.
- A neighbor's name is now checked with its paper chip where it would get one, a name is kept a hair clear of the inset, and of the names that find no open spot the one with the smallest shape is placed first, since it has the fewest places to go. 78235, which 78223 surrounds, had lost its only spot to a larger neighbor's name.
- All 52 maps were drawn again and looked at. 94 names moved on 35 maps, two in three of them by under 5 px. No picture changed, and neither mockup's names moved. One highway's name gave way, US 90 on 78223: 550 names now. The script lists 22 things to look at on 14 maps, down from 26 on 18: a bordering zip's name across a road, or on a chip over the zip, where there is no better spot. Nothing touches, runs off the picture or sits over the inset.
- Checked in a browser on all 52 briefs at 320, 360, 375, 390 and 480 px wide: no two names touch, none leaves the picture, and a tap at the middle or a corner of a name, or at a corner of its tap area, lands on that name. A test holds the same from the records alone.

Five slips in the wording, fixed in the strings file:

| What a brief said | What it says now | Why |
| --- | --- | --- |
| "1 protective order violation calls" (78207) | "1 protective order violation call" | One call is a call |
| "328 911 hang-up calls" (12 openings) | "328 hang-up calls to 911" | A count set against a name that starts with a number reads as one figure. Such a name now says how a count of it reads |
| "3 Accident Major Officer calls, above the usual 0 to 0" (78232), and "usual 0 to 0" on 74 rows | "3 Accident Major Officer calls, where there are usually none", and "usually none" | A range from none to none says less than "none". A range from a number to itself is said as the number, "usually 2", though no brief for October has one |
| "15 mental health, routine calls" (3 openings) | "15 routine mental health calls" | A name's comma, set inside a list, reads as the list's. A row in a list still says "Mental health, routine" |
| "One low month does not count as unusual." twice in one opening (78222) | The second sentence: "Police calls were low as well: 1,555, below the usual range of 1,563 to 1,882. That does not count as unusual either." | Sentences 1 and 2 each end on a line about what counts as unusual. When both would end on the same line, the second does not say it over |

No rule changed, and no figure. A test holds each fix, and docs/sentences.md has the new sentences with a real example where the pinned counts give one.

Left as found, for the owner:

- **Three questions about what a brief says** are added to the open questions: which kinds an opening names when more than three stood out, whether "stood out" is the word for one month outside, and whether a zip's change from last year is a percent when that month had under 30. The first was settled the same day and the other two the day after, in the next three sections.
- **The city's own wording reaches the opening** of five briefs: "11 Rape calls", "20 Suicide In Progress calls", "29 Narcotic Laws calls", "7 Cutting In Progress calls" and "3 Accident Major Officer calls". 74 of the 154 kinds of call the 52 briefs list and 17 of the 24 types of offense have no plain name yet. The strings file kept the city's name wherever its meaning was unclear or should not be softened. Those names are the owner's to write. Written November 28, 2026: "Plain names", below. The count of five was short: the sentence on how calls end carried the city's wording in 20 more briefs.
- **The chart's two newest months are black on a flagged brief**, with the status above them in red or navy. A receipt colors those bars. Neither mockup shows a flagged brief. Settled November 28, 2026: the brief colors them too, "The two newest bars on a brief", below.

### Words past their box on a narrow phone

Found December 7, 2026, in the first real proposal, and fixed the next day. A Spanish brief says "Demasiado pocas" where a wait is from too few timed calls, and at 320 px the first word ran off its half of the row. The earlier looks at phone width had opened one page of each kind and asked one thing of it, whether the page was wider than the screen. The page's margin is 20 px at each side, so a word can run 20 px past its column and that check sees nothing.

So every page of the November 2026 edition was opened in a browser, 100 in each language, from 320 to 390 px wide, with its long lists folded and opened. Each run of words was measured against the box it sits in and against the page's column. Six places ran over:

| Where | On | What ran over | Now |
| --- | --- | --- | --- |
| A brief's wait, said in words | Spanish, 45 of the 61 briefs | "Demasiado" is 150 px wide at the figure's 28 px, and half a row is 125 px at 320: 25 px over, and the page 5 px wider than the screen. Over below 371 px | Below 380 px a Spanish page sets a wait said in words at 22 px, 119 px wide. The builder tells the page which waits are words. A figure keeps its size, and so does the English "Too few", which half a row holds at every width |
| A brief's list of kinds of call | Spanish at 320 px, 3 briefs | A row kept its figures on the name's line. With a range and a count in the thousands, "habitual de 722 a 1,040" and "1,208", the count ran up to 24 px off the column and the page was 4 or 5 px wider than the screen | A row may wrap. The name's words go to the next line first. Where the name's longest word and the figures cannot share a line, the figures take a line of their own, at the right, as a type of offense's do |
| A brief's table beside the city | Spanish, the 5 briefs that say "demasiado pocas" there | "demasiado" is 94 px and the zip's column 80 px at 320: 14 px into the city's figure beside it. Over below 371 px | Below 380 px on a Spanish page the zip's column takes the label's share, 100 px each at 320. The label's longest word, "septiembre", is 81 px |
| A receipt's table of 12 months | Both languages, 30 of the 31 receipts | Four to a row. At 320 px a quarter of the row is 59 px, and "May" beside "0.00" needs 70: the figure ran 10 px past its cell, toward the next month's name or off the column. A quarter stops holding a figure of four characters below 362 px and one of five, as "156.9", below 383 | Below 390 px every table is three to a row: 84 px each at 320, which holds "0.000", the widest figure, 83 px. At 390 px it is four to a row, as the mockup draws it |
| The methods page's table of plain names | Both languages | A name's longest word is 108 px in English, "Embezzlement", and 119 px in Spanish, "estacionamiento". The first column was 97 px at 320 and 112 at 360. A word ran toward the city's label, 12 px away, below 349 px in English and below 378 in Spanish: by 10 px at 320 in English, and by 21 in Spanish, into the label | Below 380 px the two columns are 1 to 1.2, and the first is 122 px at 320 |
| The same table, the city's label | Both languages, with the list opened | The city writes "Destruction/Damage/Vandalism of Property", and a browser takes the first three words for one, 196 px wide. At 320 px it ran 25 px past its column and the page was 5 px wider than the screen | A label may go to the next line after a slash. The mark that says so is no character: the label reads the same and copies the same. A word with no slash that still does not fit breaks where the line ends |

**The earlier check on the 12 months was wrong about 320 px.** "The receipt for a kind of call" says a quarter of the row holds "156.9" at 320 px. It does not: that check saw only the eight receipts that left the screen, by 2 or 3 px, and a figure that ran 15 px into the margin passed. It is true at 390 px, and the builder's rule for figures with more decimals (`build.WIDE_FIGURE`) still decides there.

**What changes on an English page.** Of the edition's 368 files, 47 differ from before: the stylesheet, the methods page and the 45 briefs with a wait said in words, which gain a class name and nothing a reader sees. No copy as text and no data file differs. Pictured before and after, every page, at 320, 360 and 390 px:

- **Every brief, the front page, the list of every zip and the site's other pages** look the same, pixel for pixel, at all three widths.
- **The receipts** are the same at 390 px. Below it, 30 are three months to a row and 34 px taller.
- **The methods page** differs in its table of names below 380 px. At 390 px one label in view, "Drug/Narcotics Offenses", sits a fraction of a pixel differently where the line may now break.

On a Spanish page at 390 px nothing differs but those labels.

**Three rules go by the language now**, where one did (`html[lang="es"]`): the front page's two controls, the wait said in words, and the table beside the city. Each is for a Spanish word that is longer than the English one and cannot go to the next line. A test holds the stylesheet to those three.

**Left as it is.** At 390 px and a little wider, a figure of five characters and wide digits, as "200.0", runs up to 5 px past its cell where the table is four to a row. It runs into the 14 px between the cells: nothing meets and nothing is cut. Only the busiest zips' calls and the city's own total have such figures, and the mockup draws four to a row there.

**What was checked.** Both sites were measured again after the change, 100 pages each at 320, 340, 360, 379, 380 and 390 px with every list opened, and at 320, 360, 375, 389 and 390 px with the lists folded: no run of words is past its box or the column. The measuring is `scripts/check_widths.py`, kept for the next change: it takes a built site and lists every run of words past its box. It does not measure a map's names, which `make_locator.py` places and checks, and it cannot see two things that meet inside one box that holds them both. Nine tests hold each rule to the widths that were measured, in `tests/test_languages.py`: no test opens a browser, so a new word or a new size is measured there first. 1,246 in all. Broken 44 ways in a scratch copy, each is noticed by a test.

### Which kinds an opening names

Decided November 27, 2026, by the owner: a kind of call that is unusually high or low is named before one that is a single month outside its range.

Sentence 3 of a brief names three kinds at most. It had named the three furthest from their own average, in standard deviations. A kind can be unusually low and not be one of those three: the flag takes two months outside the range, each two standard deviations out, and a single month can go much further than that. So an opening could name three kinds the rule does not call unusual and leave out one it does, straight after two sentences that say one month outside does not count as unusual.

Tested over every month the rule can judge, February 2024 to October 2026, for the 52 zips with a brief. The kinds officers start were taken from the 12 months to October 2026 for every month, the one window on hand, so the earlier months are close and not exact.

| | October 2026 | All 33 months |
| --- | --- | --- |
| Briefs | 52 | 1,716 |
| With a kind of call that stood out | 46 | 1,530 |
| With more than three | 18 | 722 |
| With a kind unusually high or low | 15 | 481 |
| Whose opening left such a kind out | 2 | 73 |
| With more than three kinds unusually high or low | 0 | 4 |

- **It was not rare.** An opening left out an unusual kind in 31 of the 33 months, in up to 9 briefs a month: 73 of the 481 briefs that had one, and 98 of their 604 unusual kinds.
- **Three ways were weighed.** Keep the three furthest out. Name the unusual first, then the furthest out of the rest. Or name those same three with the furthest out first. The second follows the rule's own order of what matters. This line first said that a single month, however far out, is the likeliest to be gone the next. That had not been measured. It was the next day, and the table under "Stood out" has it: a kind that is unusually high or low is still outside the same range a month later 54% of the time, and a kind a single month outside 29%. A single month further out lasts a little more often, not less, and still less often than an unusual kind.
- **What it costs.** The kind named first is often not the one that moved furthest: in 215 of the 481 briefs the furthest-out kind was a single month outside. And an unusual kind can sit only just outside its range this month: 63 of the 604 were within 3 calls of it. 78212's 144 welfare check calls, against a usual 145 to 207, are now named ahead of 145 miscellaneous calls against a usual 67 to 91.
- **So the sentence says what makes the kind unusual:** "a second month below the usual 145 to 207". This month's count alone does not show it.
- **Last month's count is not given.** The range is stated for this month's number of days. Set beside it, a count from a month of another length can read as inside a range it was outside: 78207 had 132 assault in progress calls in February 2025 after 145 in January, each below its own range, of 134 to 196 and of 148 to 217. "After 145 in January, against a usual 134 to 196" would read as a month inside. 20 of the 604 unusual kinds are so.

The sentence now has three shapes:

| When | What it says, October 2026 |
| --- | --- |
| Three kinds or fewer stood out: one list, the unusual first | 78221: "Three kinds of call stood out: 20 shots fired or heard calls, unusually low, a second month below the usual 34 to 74; 51 information calls, above the usual 30 to 46; and 15 routine mental health calls, below the usual 22 to 114." |
| More than three, and none is unusual: as before | 78214: "Four kinds of call stood out. The three furthest out: 39 assault in progress calls, below the usual 42 to 75; 18 traffic violation calls, below the usual 19 to 42; and 275 disturbance calls, below the usual 285 to 366." |
| More than three, and some are unusual: those first, then the furthest out of the rest | 78212: "Six kinds of call stood out. One was unusually low: 144 welfare check calls, a second month below the usual 145 to 207. The two furthest out of the rest: 145 miscellaneous calls, above the usual 67 to 91, and 34 homeless camp calls, above the usual 8 to 20." |

- The sentences above are as they read that day. The next day "stood out" became "were outside their usual range" in each: the next section.
- When more than three kinds are unusual the sentence says how many and names the three furthest out of them. No brief for October has that, and 4 of the 1,716 did.
- In October, 15 openings name an unusual kind and now say "a second month". In 8 of them the order changed as well, and two name a kind they had left out: animal related in 78201 and welfare check in 78212.
- The list under "Police calls" follows the same order, so the sentence and the list agree.
- No rule changed. Which kinds are judged, and how, is as it was. This is which of them the sentence names, and in what order.

### "Stood out"

Decided November 28, 2026, by the owner: a kind of call one month outside its usual range is said to be outside it, in the site's own term, and a brief no longer says it "stood out".

Tested over the same 33 months and 52 zips as the section above, with the same kinds taken as started by officers.

| | October 2026 | All 33 months |
| --- | --- | --- |
| Briefs | 52 | 1,716 |
| Whose opening said a kind of call stood out | 46 | 1,530 |
| Kinds of call judged | 762 | 26,818 |
| Of those, outside their usual range | 144 | 5,841 |

- **Nearly every brief said it:** 89% of them. A brief judges about 16 kinds of call, and in any month about one judged kind in five is outside its range, 22%. Some of that is arithmetic. A usual range is the lowest and highest of 12 months, so a kind whose level never changed would still land outside it 2 months in 13.
- **Most do not last.** Of the kinds a single month outside, 71% were back inside the same range the next month. 44% were less than two standard deviations from their own average, and 34% within 3 calls of their range.

Whether a kind outside its range is still outside that same range a month later, per day, from the counts alone:

| The kind is | Kinds | Still outside a month later |
| --- | --- | --- |
| Unusually high or low | 588 | 54% |
| A single month outside | 5,109 | 29% |
| ... and under 2 standard deviations from its average | 2,230 | 30% |
| ... 2 to 3 | 1,628 | 25% |
| ... 3 to 4 | 533 | 27% |
| ... 4 or more | 718 | 39% |

- **A bar was tested and not adopted.** An opening could name a single-month kind only from some distance out. From 4 standard deviations, 23 of the 52 October openings would name a kind, and 875 of the 1,716. But no line in the table separates the kinds that last from the ones that do not, so a bar would be a cutoff without a reason.
- **Three ways were weighed.** Keep "stood out". Say what it is. Or say it with the normal part first: "16 of 22 kinds of call were inside their usual range. Of the other six, ...". The owner chose the second.

| A brief said | It says now |
| --- | --- |
| "One kind of call stood out: 29 assist the public calls, below the usual 31 to 57." (78213) | "One kind of call was outside its usual range: 29 assist the public calls, below the usual 31 to 57." |
| "Six kinds of call stood out. One was unusually low: ..." (78212) | "Six kinds of call were outside their usual range. One was unusually low: ..." |
| "Four kinds of call stood out. The three furthest out: ..." (78214) | "Four kinds of call were outside their usual range. The three furthest out: ..." |
| "No kind of call stood out. All 14 kinds with enough calls to judge were inside their usual range." (78213, June 2026) | "All 14 kinds of call with enough calls to judge were inside their usual range." |

- Eight sentences changed, and nothing else: which kinds are named, their order and their figures are as they were.
- The 78213 mockup's third sentence changed with it. It takes one more line, so that board is 26 px taller.
- No rule changed.

### A percent from under 30

Decided November 28, 2026, by the owner: on a brief, a month's change from the same month last year is a percent only from 30 in that month. From fewer, the brief gives that month's count. A type of offense already had this line; a zip's own month gave a percent whatever it was taken from.

Tested over the same 33 months and 52 zips as the two sections above.

| | October 2026 | All 33 months |
| --- | --- | --- |
| Briefs | 52 | 1,716 |
| Whose reported crime can be judged | 51 | 1,686 |
| Of those, set against a month with under 30 offenses | 2 | 12 |
| ... where the opening gave the percent | 1 | 9 |
| ... where the percent was 50 or more | 1 | 4 |
| Briefs whose calls were set against a month with under 30 | 0 | 0 |

- **It is rare, and it is the same few zips.** The 12 are in five zips: 78235 and 78248 four times each, 78239 twice in 2024, when its crime could still be judged, and 78231 and 78252 once. Four of them have 30 to 55 offenses in an average month, so one month can fall under 30.
- **The percents were large because the months were small.** 78235 in 2026: 40 offenses against 15 in August read "up 167%", 62 against 28 in September "Up 121%", and 82 against 24 in October "Up 242%".
- **Only a month inside its range says the change in its opening**, so 9 of the 12 openings gave the percent. All 12 gave it as the second figure under "Reported crime".
- **Three ways were weighed.** Keep the percent. Give the earlier count, as a type of offense does. Or keep the percent and give both counts beside it. The owner chose the second. The page already declines a percent for a type under 30, and 78239's opening warns that nine more reports "would read as a 47% jump".
- **The city's change goes with it.** A zip is set beside the city only by how much each changed. Where the zip has no percent, the city's is left out of that sentence and that figure. The front page gives it.
- **The line has an edge.** 78252's 30 offenses against 25 give a count; against 30 they would give a percent. A type of offense has the same edge.
- **The line itself is still a starting value.** It is the site's 30, and no other line was tried.
- **Counted again on November 29, 2026, with nine zips added**: 61 zips and 2,013 briefs. Neither the rule nor a figure above changed; more zips were counted. Reported crime: 15 of the 1,689 briefs that can be judged, the 12 above and one each for 78255, 78264 and 78266. Each of the three was above its usual range in the one month it was judged, so no opening would have given a percent. Calls, which had none: 16 of the 1,903 briefs whose calls can be judged, all in four of the nine: 78236 eight times, 78234 six, 78243 and 78261 once. Eleven of those openings would have given a percent, and 78234's 50 calls against 18 in February 2025 would have read "up 178%". The line already held for calls, so those briefs give the earlier count.

| A brief said | It says now |
| --- | --- |
| "Reported crime was normal: 30 offenses, inside the usual range of 25 to 43 and up 20% from last October, while the city was down 9%." (78252) | "Reported crime was normal: 30 offenses, inside the usual range of 25 to 43 and up from 25 last October." |
| The second figure under "Reported crime": "Against last October", "Up 20%", "city down 9%" (78252) | "Last October", "25", "too few for a percent" |
| The same figure: "Up 242%", "city down 9%" (78235) | "24", "too few for a percent" |

- Two of October's 52 briefs changed, in those three places, and nothing else on any page. Neither mockup changed: 78213's months are in the hundreds, and 78239's crime is too few to judge, so its second figure is a typical month.
- The same count as last year is still "level with last October", with no city beside it from under 30.
- A month set against none the year before still says nothing of last year in its opening. Its figure had read "No calls then", under "Reported crime" as well. It now gives the count, 0. No brief on record has one.
- Calls follow the same line: the sentence, the figure, and the table beside the city, which says "too few" for the zip. No brief on record reaches it.
- What counts as unusual did not change.

### Plain names

Decided November 28, 2026, by the owner, name by name: 69 kinds of call and 17 types of offense get the site's plain name. With the 80 and 7 written before, 149 of the 154 kinds of call on October's 52 briefs have one, and all 24 types of offense. The names live in `sazips/strings/en.toml` and nowhere else.

A draft put each name in one of four groups, with how a count of it would read, made by the site's own templates. The owner approved the plain ones together and went through the other 35.

| | Kinds of call | Types of offense |
| --- | --- | --- |
| Plain: the city's words respelled | 43 | 13 |
| A short form read out | 14 | 1 |
| Kept in the city's words | 7 | 3 |
| Unclear: tidied only, or left as it is | 10 | 0 |

- **The city's wording was in 25 sentences of 22 briefs, not five.** Five openings named a kind in the city's words. The sentence on how calls end did too, and the reading of November 27 had not counted it: "DOA" was the kind most likely to lead to a written report in 19 briefs, "Sexual Offense-Child" in one, and "Holdup Alarm Res In Progress" the least likely in one.
- **Small letters and the patterns already there.** "Bomb threat", "Grass fire". A weapon follows "Disturbance with a gun": "Family disturbance with a gun", "Fight with a knife".
- **A sensitive word is not softened.** "Rape", "Suicide", "Suicide in progress" and "Sexual offense against a child" keep the city's words. A count reads "11 calls reporting a rape" and "20 calls about a suicide in progress", because a call is not a confirmed crime.
- **A long name says its count the same way:** "3 calls about a major crash involving an officer".
- **A short form is read out where a source or its standard meaning supports it.** DOA is "dead on arrival", said as "Death": it does not say how the person died. CRT is SAPD's [Crisis Response Team](https://www.ksat.com/news/local/2019/11/25/changes-to-sapd-crisis-response-team-address-domestic-violence-epidemic), which follows up on family violence cases. "Crime Plan - High Visibility" is the [hot-spot policing](https://sanantonioreport.org/city-rolls-out-violent-crime-reduction-plan/) of the city's Violent Crime Reduction Plan. "Cutting" is said as "Stabbing or cutting". [SAPD's calls page](https://webapp3.sanantonio.gov/policecalls/FAQ.aspx) spells several short forms out, and those spellings are used.
- **A type of offense keeps the FBI's group.** "Homicide", not "murder": the group also holds negligent manslaughter and justifiable homicide. "Forcible sex offenses" and "Pornography or obscene material" are not softened.
- **Five kinds are left as the city writes them**, because nothing found says what they mean: "ALARMS DOTL", "ALARMS FORCED", "Austin-Pot Threat Life/Prop", "Austin-Threat to Life" and "SAFD CALLTAKER ACA". Each is listed in one or two briefs and had no call in October 2026. A guess does not go on the site. The city answered for all five on December 21, 2026: it is unsure of two, two are Austin's call types in its file by mistake, and "ALARMS FORCED" is an alarm that indicates forced entry, which gets a plain name in a pull request of its own (Trust and corrections, "The city's answer"). It has that name now, "Forced entry alarm", and four kinds are left as the city writes them.

Seventeen names wait on an answer from SAPD. A reading still unconfirmed at launch goes back to the city's wording. None was confirmed by launch, so the seven names that read a short form went out of use with it (`sentences.UNCONFIRMED`): the site shows the city's own name for each, the names stay on file in both languages, and the methods page lists the 142 names in use. The city answered on December 21, 2026 and confirmed all seven as worded. They are in use again and the methods page lists 149. The table below is what was asked, and the answers are under Trust and corrections, "The city's answer".

| The city's name | The site's name | Not confirmed |
| --- | --- | --- |
| Accident Major Officer, Accident Minor Officer | Major crash involving an officer, Minor crash involving an officer | That "Officer" means an officer was in the crash |
| Holdup Alarm Res In Progress | Home holdup alarm in progress | "Res" as residential |
| Officer EMS In Trouble in Pro | Officer or EMS in trouble in progress | Who "EMS" is: read as an ambulance crew |
| Disturbance Child Protect Serv | Disturbance, Child Protective Services | What kind of disturbance |
| AOA INSPECTION | Air operations area inspection | AOA as the airfield side of an airport |
| INSPECTION PRIM GATE | Primary gate inspection | "Prim" as primary |
| SAPD Call - Emerg, SAPD Call - NonEmerg | SAPD emergency call, SAPD non-emergency call | What they cover. In all 52 briefs, with 514 and 147 calls in October |
| Crime Plan - Proactive | Crime plan, proactive | What "proactive" covers |
| Move to Another Location | Move to another location | What it records |
| C-Ordinance Viol | C-ordinance violation | What the "C" stands for |
| The five left as the city writes them | The same | What they mean |

- **"C-Ordinance Viol" was checked twice.** The owner brought an answer that read the "C" as a clearance code or a Class C misdemeanor. SAPD's [Procedure 402](https://www.sa.gov/files/assets/main/sapd/policy-and-procedures/402differentialpoliceresponse.pdf) has codes C01 to C22, but they record how a call was cleared, which is another field, and it names no kind of call with a C and "ordinance". A 2021 [UTSA study](https://www.sanantonio.gov/Portals/47/Files/UTSA-Report-20201-04.pdf?ver=2021-05-06-121643-027) for the city spells the kind "C-Ordinance Violation". The city's file holds 60 such calls since January 2023, against 3,000 to 4,300 a year of "Ordinance Violation". So "Viol" is spelled out and the "C" stays unexplained.
- **A receipt's sentence took one singular name.** "Drug offenses" alone would have read "Drug offenses was below its usual range". A plural name now takes "were" and "their", and "They were ..." in the line about last month. Five names are marked plural: drug offenses, forcible sex offenses, nonforcible sex offenses, weapons violations and stolen property offenses.
- **A name that holds "and" ran into the name beside it.** "Forgery and counterfeiting" is the one name that holds the word, and in a row of names it read as three things. Three sentences said so, all on the city's own receipts: "Theft, vandalism, vehicle theft and forgery and counterfeiting were below their usual range in November" (November 2024), and for December 2025 "Theft, vandalism, vehicle theft, forgery and counterfeiting and embezzlement were below their usual range in December" and "Vandalism, vehicle theft and forgery and counterfeiting were below their usual range in November as well". By the owner's choice of December 9, 2026, when a name in a row holds the joining word, the last name takes a comma before that word as well: "Theft, vandalism, vehicle theft, and forgery and counterfeiting", and "forgery and counterfeiting, and embezzlement". Every other row is as it was, and the word counts only when it stands alone in a name: "Sandy Oaks" does not hold it. The rule is in the one place that joins a row of names (`Words.listed`) and goes by each language's own comma and word, so it adds no string. No zip's receipt has had such a row: of the 47 receipts for reported crime in the 34 editions, the three sentences are all it changes. No Spanish name holds "y", so no Spanish sentence changes and none was read back; a test holds that, because a Spanish name that does would change the sentences that list it.

| A brief said | It says now |
| --- | --- |
| "The kind most likely to lead to a written report was DOA, at 98%." (78205) | "The kind most likely to lead to a written report was death, at 98%." |
| "11 Rape calls, above the usual 0 to 6" (78217) | "11 calls reporting a rape, above the usual 0 to 6" |
| "20 Suicide In Progress calls, above the usual 2 to 10" (78245) | "20 calls about a suicide in progress, above the usual 2 to 10" |
| "29 Narcotic Laws calls" (78229) | "29 drug calls" |
| "7 Cutting In Progress calls" (78233) | "7 calls about a stabbing or cutting in progress" |
| "3 Accident Major Officer calls, where there are usually none" (78232) | "3 calls about a major crash involving an officer, where there are usually none" |

- All 52 briefs were rebuilt. Every line that changed keeps its figures, and the order of every list is as it was: only names changed. No receipt changed.
- Nothing overflows at 320, 360, 375 or 390 px. A long name wraps inside its row.
- Three names show on the mockups: "Forcible sex offenses" and "Crime plan, high visibility" on 78213's, and "Forgery and counterfeiting" on 78239's. That last one is too long for one line beside its figures, so the figures drop to a line of their own, as the site's rows have done since November 27. The mockups' rows now do the same, and 78239's board is 16 px taller.
- No rule changed.

### The lifeline's line

Settled by the owner on December 8, 2026, the open question raised with the plain names: does a brief that names suicide calls carry the 988 line?

**What the pages show.** In the November 2026 edition 57 of the 61 briefs list "Suicide in progress" among their kinds of call, each with its count and usual range, and 35 of them list "Suicide" too. No sentence named either that month. In October one opening did: 78245's said "20 calls about a suicide in progress". So the question was wider than it read: a reader meets the row on almost every brief.

Three ways were set before him: one fixed line on every page that gives a count of suicide calls, a line only where a sentence names such calls, or no line. He chose the first:

> If you or someone you know is in crisis, call or text 988, the Suicide & Crisis Lifeline, at any hour. It is free.

- **Which pages.** A page that lists a kind of suicide call with a count: a brief, the receipt for a zip's calls when its list holds such a kind, and such a kind's own receipt when the rule flags it. A kind is one when the city's name for it says "suicide", in any letters: "Suicide" and "Suicide In Progress" today, and any the city adds with the word. It goes by the city's name, never the site's, which can change and is another word in Spanish (`sentences.lifeline`).
- **Where.** Once, under the kinds of call: on a brief after the last list and above the button that opens the month's calls, on a receipt under the list or the months it counts. In upright type at 16 px, between the italic notes around it. It is plain words, with no link, no color and no box: it is not a figure and not a flag.
- **The same words on every page,** so it says nothing of the count beside it and nothing of why. "Never say why" holds.
- **It says what the site can stand behind:** by call or by text, at any hour, free. Those are the lifeline's own account of itself, checked that day. The lifeline also calls itself confidential. The line does not: whether a call stays private is the lifeline's to say.
- **In Spanish** the line gives the lifeline's own directions for Spanish, option 2 on a call and the word AYUDA by text, under the name the lifeline uses in Spanish: "Si usted o alguien que conoce está en crisis, la Línea 988 de Prevención del Suicidio y Crisis atiende a cualquier hora: llame al 988 y presione 2, o envíe la palabra AYUDA por mensaje de texto al 988. Es gratis."
- **In the copy as text, and not in the data file.** A copy carries it after the kinds of call, as the page does. A data file gives the page's figures and this is none, as with the line under the buttons that open the city's records.
- **Nothing else changes.** No count, no list's order, no flag. A page that lists no such kind is as it was: four briefs in November, every receipt for reported crime, and the site's own pages. The methods page names the two kinds in its table of plain names and gives no count, so it has no line.
- **The mockups** of the two briefs carry the line and are drawn again, 83 and 84 px taller. Each built brief matches its mockup in height and in every word.

### The two newest bars on a brief

Decided November 28, 2026, by the owner: on a brief's chart of months, the two newest bars are red when what the chart counts is unusually high and navy when it is unusually low, as on a receipt. Otherwise they are black.

- **The built brief had departed from the design.** The brand book and "Design direction" both say this month and last month are ink unless flagged. The brief painted them black whatever the status, and its caption said "The two black bars". Neither mockup shows a flagged brief, so the comparison with the mockups never caught it. Found November 27 by reading all 52 briefs.
- **Each chart goes by its own count.** A brief has two charts of months, reported crime and police calls. 78221's calls are unusually low while its reported crime is not, so its chart of calls has navy bars and its chart of reported crime has black ones. The front page flags a zip by reported crime, so it does not list 78221. The status over each chart already said so in the same color.
- **One month outside its range stays black.** Red and navy mark unusually high and unusually low and nothing else.
- **The caption names the color it shows:** "The two red bars are September and October", "The two navy bars", or "The two black bars". The chart of calls has no such sentence and needed none.
- **In October 2026 six charts change, on four briefs:** reported crime on 78216, 78235 and 78240, and police calls on 78216, 78221 and 78240. No other page changed, and both mockups still match their built pages.
- Navy on a short bar is close to black. The status marker and the caption carry the same thing in words.
- No rule changed.

### The methods page

Built November 28, 2026, from its mockup, while the owner was away. Where the mockup had gone stale or left a gap, the page took the smallest step that was true and listed the choice. The owner settled each one on November 28 and 29, 2026, and each is dated below.

- **One page, at `methods/`, written with the newest edition.** It says "51 today" and "Two examples from October", so its figures move with the newest month. It is the site's page, not a month's: the build writes it only with `--latest`, so rebuilding an older month cannot put that month's figures on it.
- **An example opens its brief only when the site has it**, as a bordering zip on a brief's map does. The example is still the one the rule picks; without its brief it is shown with no link. A reviewer found this and the line above on the pull request, and both were right.
- **Every figure comes from the tables**, through `sazips/methods.py`, and each is a test: 559,843 offenses and 6.58 million calls on file; about 3 calls in 100 with no zip; of the city's non-emergency calls in the 12 months, about 1 in 4 with no recorded arrival and about 3 in 10 started by an officer; 16 other cities, by name; 30 of the 51 judged zips with land outside San Antonio; February 2024 as the first month that can be judged. All of them matched the mockup.
- **"About 8 of 51 zips land here every month by chance"** is the 51 judged zips times 2 in 13: a usual range is the lowest and highest of 12 months, so a level count lands outside it 2 months in 13.
- **"About one zip every three months" is filled in too.** Decided November 28, 2026, by the owner. It is the rule test's chance figure: with nothing going on, the adopted rule flags a zip in about 1 month in 150, which is 0.3 flags a month among 51 zips (`docs/flag-rule-test.md`, and `scripts/flag_chance.py` draws it). The page divides 150 by the zips judged that month and spells the result, so it moves with the count in the line above it: "three" from 43 to 60 zips.
- **"Above or below its usual range" is defined as the rule has it.** The mockup said "Outside the range this month, but not for two months running". A reviewer found that too narrow, and it was: a zip outside its range two months running, but not by two standard deviations both times, is also above or below and not flagged. In October that was 2 of the 9 such zips, 78205 and 78223. The owner chose on November 28, 2026: "Outside the range this month, but not by a wide margin two months running", in the words a brief and the questions page use for a flag. The mockup says the same. No other page had the narrow wording.
- **Its fixed words are the mockup's, line for line.** They were read out of the mockup by script, not retyped. The lines with a figure are sentences like any other, in the catalogue with real examples.
- **Both examples are picked by one rule.** Decided November 28, 2026, by the owner: of the zips that fit, the one with the most offenses that month. The first is a flagged zip, as in the front page's box. The second is a zip judged on reported crime that is one month outside its usual range, after a month inside it, and past its flag line. In October four zips fit the second, 78213, 78221, 78227 and 78230, and the rule picks 78227, with 311 offenses. The mockup had 78213, named by hand; `scripts/one-off/mock_example.py` drew 78227 on it from the tables. A flag line can sit inside the usual range, as 78227's does, at 10.6 against a range of 10.5 to 13.6: both tests must be met.
- **A month shows the examples it has.** Decided November 28, 2026, by the owner. Of the 33 months the rule can judge, 20 have both examples, 11 have one and 2 have none: 13 had no flagged zip. With one example the heading reads "One example from March", and with none the heading and the block are left out, because there is nothing to show. A month with no flagged zip has no receipt for a zip either. Its receipt is the list of every zip, as on its front page, so "See a receipt" under "Check it yourself" becomes "See all 51 zips", in the front page's own words. The owner chose that the same day. The list was built on December 1, 2026 (How it runs, "The list of every zip").
- **The other side has the same sentences with one word changed.** The owner approved both the same day: "Two standard deviations above that average" for a zip that is unusually high, and "is above the usual range" for a zip a month above its range. Ten of the 33 months need one of them. A zip that fits neither example has no sentence, and the build refuses it.
- **Figures that would read alike get a second decimal.** An example gives its figures per day to one decimal. In 4 of the 51 examples the 33 months show, a month then read the same as the line it is past: "above that average is 2.5. March came in at 2.5 a day". The owner chose on November 28, 2026: such an example, and only such an example, says every figure to two decimals, "is 2.49. March came in at 2.55 a day". Two decimals separate all four, and October's examples are not among them.
- **A label gives way to stay on its bar.** The mockup's bars were drawn for October. Drawn for all 33 months at 320, 360 and 390 px, a month's label hung past the end of its bar in eight of them, and once the range's label ran up against the flag line's. Now the flag line's label sits at the end its line is nearer, the range's label keeps clear of it, a month's label is centred no nearer an end than half its width, and two months whose labels would touch share one. The band, the line and the marks stay where the figures put them, and October sits where it did. `scripts/check_examples.py` draws every month again and checks.
- **The two examples are drawn from the engine.** Each bar runs to the nearest half an offense a day on each side, a quarter clear of what it shows. Four of the mockup's positions had been rounded by hand and were a tenth of a percent off; the mockup now has the tables' positions, and its one bare mark has the ring the others have.
- **The page is dated.** Its mockup had no dates line. The owner chose on November 28, 2026: every page carries one. It sits at the foot, in the words the front page and a brief use, and the mockup has the same block.
- **The page matches its mockup exactly**, words and pixels, but for the link to the code. Nothing overflows at 320, 360, 375 or 390 px.
- **The mockup is now two boards on the canvas.** With eight names of each kind and its dates line it is 8,775 px tall, past the 8,000 the canvas shows, so it is cut at "Wait times" as the 78213 brief is cut at "Police calls". The whole mockup is still the file to edit and the one the built page is compared with.

The last four questions the page raised, settled by the owner on November 29, 2026:

| | What the page does | Settled |
| --- | --- | --- |
| Plain names | Every name, in the order of the site's own words, eight showing and the rest behind "Show all" | Kept. The mockup showed three of each, chosen by hand, and said the rest were still to come |
| The code | No link | It stayed off until the repository was public, which it is from launch, by the owner's choice of December 8, 2026 ("The About page"). The mockup said "[link to come]" until then. The launch turned the link on and drew it on the mockup |
| What the page leaves unsaid | Nothing added then. Two entries since December 3, 2026 | Of the decisions made since the mockup, two could trip a reader: a change is a percent only from 30, and "calls reporting". The owner chose each entry's words on December 3, 2026 ("The two entries of December 3", below) |
| Copies of the page | None then. A copy as text since December 3, 2026 ("The copies as text") | The data file and Spanish come later, with the rest of the site's |

**The two entries of December 3.** Each was drafted three ways and the owner chose, on December 3, 2026.

- **"Percent changes"**, in "The fine print" after "The city goes first": "A change is given as a percent only when the earlier count was 30 or more. From fewer, a few reports would swing it, so the earlier count is given instead. The change is then not compared with the city's, because there is no percent to set beside it." Its 30 is the line a brief takes a percent from (`brief.PERCENT_FROM`), filled in and never typed.
- **Its last sentence was checked against every page before it was built, and changed.** The owner's pick ended "The city's change is then left off too, because there is no percent to set it beside." That is true of a brief's opening and of the figure beside the month's count. It is not true of the table "Compared with the city", which says "too few" for the zip and keeps the city's own figure ("Every limit, and its reason"): it does so in 124 of the 2,013 briefs. "Not compared with the city's" is true of all three, and the pull request put that difference first for the owner to approve or change.
- **How often a reader meets it.** The figure beside a month's count reads "too few for a percent" in 139 of the 2,013 briefs: 15 for reported crime and 124 for calls. The note under the list of types of offense, which says the same of a type, is on 1,403.
- **"Calls reporting"**, in "What is counted" under "Calls are not crimes": "Some kinds of call carry the name of a crime. They are still calls: "calls reporting a rape" counts calls, not rapes." Three kinds are counted in those words: the city's "Rape", "Rape In Progress" and "Sexual Offense-Child" ("Plain names"). Ten of the 2,013 briefs say it, each in its opening, and no receipt does: none of the three kinds has been flagged. A test holds the words the entry quotes to the ones a brief says.
- **It does not say what a caller said.** Nothing found says who sets a call's kind in the city's file, or when. The entry says only that the kind carries a crime's name.
- **The mockup has both**, and its first board is 335 px taller. The built page still matches it, words and pixels, but for the link to the code, and nothing overflows at 320, 360 or 390 px.

### The questions page

Built November 28, 2026, from its mockup, while the owner was away, on top of the methods page. The owner settled what it raised on November 28 and 29, 2026, and each is dated below.

- **One page, at `questions/`, written with the newest edition.** Like the methods page it is the site's, not a month's, so the build writes it only with `--latest`. It has no script.
- **Every word is the mockup's.** The questions, answers and link words were read out of the mockup by script, and a test holds each against the mockup. The page matches it exactly, words and pixels, and nothing overflows at 320, 360, 375 or 390 px.
- **The build fills in four things**, through `sazips/questions.py`, and each is a test:

| In the answer | Where it comes from | October 2026 |
| --- | --- | --- |
| "about eight zips land there every month by chance" (4) | The zips judged on reported crime times 2 in 13, as on the methods page, spelled out | 51 judged, so eight |
| "fewer than 30 offenses a month" (5) | The rule's own minimum | 30 |
| "See an example: 78239" (5) | The zip with a brief whose reported crime is too few to judge. With several, the one with the most offenses in the 12 months | 78239, with 309. It would be picked from all 16 such zips: the next has 171 |
| "See a receipt: 78216" (7) | The flagged zip with the most offenses that month, as on the methods page. A month with no flagged zip opens the list of every zip | 78216, with 411 |

- **Answer 5 names two cities, Castle Hills and Alamo Heights.** They were chosen by hand on the mockup and stay. The build stops if either no longer holds part of a zip the site judges.
- **The page is dated**, like the methods page. Its mockup had no dates line, and the owner chose on November 28, 2026: every page carries one. So answer 3 is true as written: "Every page gives the day its records were pulled." The mockup now has the block the front page's footer has.
- **A month with no flagged zip opens the list of every zip under answer 7.** Decided November 28, 2026, by the owner. Such a month has no receipt for a zip: its receipt is that list, as on its front page, and the link reads "See all 51 zips", in the front page's own words. That was 13 of the 33 months the rule can judge. The link under answer 5 is left out in a month with no zip that fits it.
- **The questions are asked in the order of one list in the code**, so adding one is a new entry there and its words in the strings file.

What the answers say that the built site does not do yet. None is a decision. Each must be true before launch, or its answer changes:

| Answer | It says | Today |
| --- | --- | --- |
| 1 and 8 | A link to "About this site", and "the address on the About page" | True since December 1, 2026: the About page is built and carries contact@sazips.com |
| 3 | "the corrections log records it", with a link | True since December 2, 2026 for what a monthly pull changes: the log is built (How it runs, "The corrections log"), and it has its first entry since December 7, 2026 |
| 5 | "Every zip where San Antonio police have recorded offenses has a brief, except 6 that have no area on the Census's maps. Those are in the list of every zip" | True since December 8, 2026, when the owner reworded it ("Answer 5, and the six zips with no brief", below). It had said every such zip has a brief, and 61 of the 67 do |
| 7 | "Every number that is unusually high or low has a 'How we know' link", and "each zip's page has buttons that open the month's records at the city" | True since December 3, 2026, when the owner reworded it: a zip's reported crime, its calls, each kind of call and the city's own total each have a receipt wherever the rule flags them, and every brief has a button to the month's offenses and one to its calls (How it runs, "Which claims get a receipt") |
| 8 | "use the 'Report a problem' link on any receipt" | A receipt's link reads "Report a problem with this receipt" and, since December 1, 2026, starts a letter to the project's address with the zip, the month and the claim |
| 7, in a month with no flagged zip | A link to the list of every zip | True since December 1, 2026: the list is built (How it runs, "The list of every zip") |

The last two questions the page raised, settled by the owner on November 29, 2026:

| | What the page does | Settled |
| --- | --- | --- |
| How long an answer runs | Answers 4, 5 and 8 have four, five and six sentences, as drafted | Kept. "FAQ" now asks for short answers, two or three sentences where the answer allows |
| Copies of the page | None then. A copy as text since December 3, 2026 ("The copies as text") | Spanish comes later, with the rest of the site's. The title line and the address line a text copy needs were written with it |

**Answer 5, and the six zips with no brief.** Settled by the owner on December 8, 2026. The answer opened "Every zip where San Antonio police have recorded offenses has a brief", and six of the 67 have none: the Census draws no shape for them, so no map can be drawn (78206, 78241, 78246, 78279, 78284 and 78288). It was the only place the site made that claim. Three ways to make it true were set before him: say the exception and how many, qualify the sentence with no count, or drop it. He chose the first:

> Every zip where San Antonio police have recorded offenses has a brief, except 6 that have no area on the Census's maps. Those are in the list of every zip.

- **The count comes from the tables and the site's own maps,** as the front page's zip box tells such a zip apart: an offense on file, no map, and not a zip the build was told has a brief. So the answer, the zip box and the list of every zip count the same zips, and a test holds the first two together. It is never counted from the zips a build was handed.
- **"No area on the Census's maps"** are the zip box's words for the same zips, which he approved on December 4, 2026.
- **Worded for several.** With one such zip "except 1 that have" would be wrong, and with none the answer would say another thing. Neither has words he approved, so with fewer than two the page is not written and the build says why. The six do not change from month to month.
- **The rest of the answer is as it was.** It is two lines longer on a phone, and the mockup and its screen are drawn again.
- **In Spanish:** "…tiene un resumen, excepto 6 que no tienen área en los mapas del Censo. Esos están en la lista de todos los códigos postales." Each word is one he approved for the zip box's answer, and it was read back by Google before it was merged (Spanish, "The site's sentences in Spanish"). The part it is in keeps its day, December 5, 2026: this sentence is his by the merge of December 8.

### The About page

Built December 1, 2026, from its mockup: the first of the missing pages (step 3 of the road to Version 1).

- **One page, at `about/`, written with the site's first page.** It is the site's, not a month's, and it needs no table, so a site never has a first page without it. It has no script.
- **Every word is the mockup's, and a test holds it so.** The mockup left two things open. The address is filled in: contact@sazips.com, as a link that starts a letter. It is the only address on the page, and a test holds that too. The link to the code is left out until the code can be read, as on the methods page.
- **It is dated like every page.** The mockup had no dates line. The page and the mockup now carry it at the foot, under "How current this is".
- **"Report a problem" starts a letter.** The page says the link on a receipt "fills in the zip, the month and the claim for you". That link had opened the About page, which sent a reader in a circle. It now starts a letter to the project's address. Its subject is "A problem with a receipt: 78216, October 2026". It says "Zip: 78216", "Month: October 2026", "The receipt says:" with the receipt's own headline, and "Page:" with its address, then leaves "What looks wrong:" for the reader to finish. The words are in the strings file under `receipt.report_mail`, and the owner approved them in the pull request that added them. Nothing is sent by the site: the letter opens in the reader's own mail, and the reader sends it or does not.
- **The built page matches its mockup:** the same height at 390 px, and the same words but for the link to the code. Checked at 320 and 360 px as well.
- **His name opens no other site,** by the owner's choice of December 3, 2026. The mockup linked it to zoller.ai, here and in every page's credit. He asked whether the name should start a letter instead, to the project's address or to a new one of his own. Of the ways offered he chose that the name in each credit opens the About page, which says who he is, and the site keeps its one address. On the About page itself the name is plain words, in its opening line and in its credit, because the page it would open is the one being read. The page's copy as text no longer gives an address after his name. The mockups and the About screen were changed with it, and a test holds that no page names zoller.ai.
- **His name has room for a finger.** Since December 6, 2026. As a link in a line of small print the name was 15 px tall in the credit of every page, on both sites, against the brand book's 44 px for anything a reader taps. It has 45 px now, with the name in the middle (`.credit a` in the stylesheet). Over the name the room is real space, so it stops short of the links above it: the site's four links on an English page, the translation's link on a Spanish one. Under the name it lies on the page's own bottom margin, where nothing else is, and moves nothing. So the credit sits one row under the links, as far under them as their rows are from each other: 5 px lower than it was on most pages, and 13 px lower on a receipt, whose foot sets its lines closer. A foot that sets its lines 8 px apart counts that gap as part of the room, and no more than the gap. On the About page the name is plain words and takes no room, and a printed page is as it was. Measured in a browser at 320, 360, 390 and 800 px wide, on each of the eight kinds of page whose credit holds the link, in both languages, 64 in all: the room is 45 px tall, meets no other link, and ends more than 20 px above the end of the page. Tapped on a touch screen at its middle and just inside its top and bottom edges, on ten kinds of page at 320, 360 and 390 px in both languages, 180 taps in all: each opened the About page. The mockups carry the same room and their eight screens were drawn again: each differs from the one before only at its foot, and the built receipt and questions page still match their mockups pixel for pixel. Six more tests, 1,182 in all, hold every page and every page template to ending its foot with the credit the rule reaches, the room to 44 px or more, the gap taken back to the foot's own, and paper to being as it was. Broken 35 ways in a scratch copy, each is noticed by a test.

What the page says that the site does not do yet. None is a decision. Each must be true before launch, or its line changes:

| It says | Today |
| --- | --- |
| "The rules and the code are public, so anyone can rerun the numbers" | The rules are on the methods page. The repository is private until launch and public from it, by the owner's choice of December 8, 2026, and the link to the code turns on with it ("The code is public at launch", below) |
| "Every fix goes in a public corrections log", with a link | True since December 4, 2026. The log is built, since December 2, and the link opens it. A fix of the site's own is an entry written by hand (How it runs, "The corrections log") |
| "Use the 'Report a problem' link on the number's receipt" | Every flag has a receipt since December 2, 2026: a zip's reported crime, its calls, and each kind of call, each linked from the brief (How it runs, "Which claims get a receipt") |

**The code is public at launch.** Settled by the owner on December 8, 2026. The About page says "The rules and the code are public, so anyone can rerun the numbers", and the repository is private. Three ways to make the line true were set before him: make the repository public at launch, keep it private and reword the line, or keep it private and publish a copy with no history. He chose the first.

- **The link waits for the launch.** "The code" is a link on the About page and on the methods page, under "Check it yourself", in each language and in each page's copy as text. All of them go by one address in the code (`build.CODE`), which is unset. A link to a private repository opens GitHub's not-found page, so the address is set by the launch and not before, after the owner has made the repository public. A test builds both pages in both languages with the address set and holds the link to being there once. The launch set the address, and both mockups draw "The code" where they said "[link to come]" (Phases, "The launch").
- **What a public repository shows, read on December 8, 2026.** Every line any commit ever added and every commit's message, on all 92 branches and the commits of all 89 pull requests still on GitHub: 355 commits and 137,000 lines. Then the 93 issues and pull requests and their 119 comments. In all of it:
  - **No key.** The keys are secrets of the repository and no file, message or comment holds one. Two values in the bucket's tests are shaped like one: they are the example Amazon publishes for checking a signature.
  - **No address but the project's,** contact@sazips.com, beside GitHub's own no-reply addresses and made-up ones in tests. No phone number and no street address.
  - **No employer is named,** in any file, message, issue or comment.
  - **One thing of the owner's:** the first three commits, of November 25, 2026, give a personal email address as their author. The history is not rewritten, so they stay as they are. He chose the public repository knowing it.
  - **What else is read by anyone:** every pull request and issue, the reviewer's comments, the two branches that hold records (`watch-data`, counts by zip and month, and `read-back`, Google's readings), and the links in commit messages to the sessions the code was written in, which open only for him.
- **A stranger cannot reach a key.** The jobs start on a schedule, by hand, on a push and on a pull request, and by nothing else. GitHub gives a pull request from a copy of the repository no secret and a token that can only read, and it holds a first-time contributor's run until the owner approves it. Only the owner can start a job by hand or push.
- **The owner's at launch:** making the repository public, in GitHub's settings. Worth setting with it: a rule that `main` changes only through a pull request, which GitHub offers a public repository at no cost and which is how the project already works.
- **The repository's own front page,** `README.md`, was brought up to the day with this: it had said building had only started.

### The not-found page

Built December 1, 2026, the day the first rebuild showed it was missing.

**What was wrong.** Cloudflare Pages treats a site with no `404.html` at its top as one page that handles its own addresses: every address the site has no file for is answered with the first page, as if the address were right (Cloudflare's documentation, "Serving Pages"). On the rebuilt site the links to About, Corrections and the Spanish copies each opened October's front page again. So did any zip typed into the front page's box that the site has no brief for. Nothing said the address was wrong.

- **One page, `404.html` at the top of the site.** The host serves it, with "not found", for every address the site has no page for. It is the site's, not a month's: the build writes it with the site's first page, so only with `--latest`, and a site never has one without the other. It has no script.
- **What it says.** A kicker, "Not found". One sentence: "There is no page at this address." A line under it: "The address may be mistyped, or it may be for a zip code or a month that SA Zips has no page for." One button: "Go to the front page". The words are fixed, under `ui.notfound` in the strings file, and the owner approved them in the pull request that added the page.
- **It names no cause as the cause.** The page is one file. It cannot tell a mistyped address from a zip with no brief or a month before February 2024, so it names the three and claims none. It states no figure.
- **Every link starts at the top of the site.** Every other page writes its links from where it sits. This one is served at whatever address was asked for, however deep, and a link written that way would open a different place from each. One test holds every link and file the page names to the top of the site, and another follows each into a built site.
- **It is dated like every page,** with the footer the questions page has: the dates line, the source, whose site it is not, and the links to the other pages.
- **No mockup.** It was the first screen built without one, from pieces the other screens have: the top strip, a kicker and a headline, the italic line under them, the one solid button and the footer. It was drawn at 320, 360 and 390 px wide from a site served on one machine the way the host serves it (`scripts/serve_site.py`), at wrong addresses of several depths, and its typefaces and styles loaded at every one. Typing a zip with no brief into the front page's box opened it, and its button went back to the front page.
- **The upload script refuses a site without it,** so no upload can go back to answering a wrong address with the first page.

**What a reader who types a zip with no brief is told** was left open here, and was settled on December 4, 2026: the front page's zip box answers in place ("The zip box, for a zip with no brief"), so a reader no longer comes to this page from the box. Until then they did, and this page is true and says little. It still answers an address for such a zip that is typed or followed from somewhere else.

Not decided here:

- **The Spanish copy.** Spanish is a site of its own since December 4, 2026 (Spanish, "A site of its own"), so it has a `404.html` of its own at its top, in Spanish. Before that choice this entry put it at `es/404.html`, which the host would have served for wrong addresses under `es/`. It comes with the Spanish pages. Until then the Español link on this page opens this page, as the one on every page now does.

It adds one file to the site.

### The zip box, for a zip with no brief

Built December 4, 2026. Until then the front page's zip box sent every five-digit zip on to an address, and a zip with no brief met the not-found page, which cannot say why.

**The choice.** The owner chose a line under the zip box, with three answers, on December 4, 2026. It adds three sentences and no page. When a typed zip has no brief the page stays where it is and says why, under both controls, in the caption's voice.

**The three answers.** Each is under `front.zip` in the strings file, with the words of the first one's link, and each is the owner's to approve.

| The zip typed | What the page says | In October 2026 |
| --- | --- | --- |
| Has an offense on file, and the site has no map of it | "78206 has no brief. It is a zip with no area on the Census's maps, so there is no map of it to draw. Its count of offenses is in the list of every zip." The last five words open that month's list | 6: 78206, 78241, 78246, 78279, 78284 and 78288 |
| Has calls on file and no offense | "78109 has no brief. San Antonio police have calls on file there and no offenses reported. A brief needs both." | 12: 78006, 78015, 78023, 78073, 78109, 78112, 78130, 78154, 78155, 78404, 78681 and 78758 |
| Any other five digits | "78148 has no brief. San Antonio police have no records on file there. They do not cover the other cities or the county land around San Antonio." | Every other zip |

- **Which zips are sent on.** Every zip the site has a map of, 61, because a zip gets a brief when it has a map, and any other the build is told has a brief. It goes by the site's own maps and not by which zips a build was handed tables for: a build of two pinned zips still sends the other 59 on, and tells no reader that a zip with a map has none.
- **Where the two lists come from** (`build.no_brief`). The first is every zip with an offense on file in the edition's table that is not sent on. The second is every zip with a call on file through the edition's month, no offense and no brief. The builder reads the calls from the table of calls by zip and month (`--calls`), which the job always hands it.
- **Not told the calls, the page answers only the first kind** and sends the rest on, as it did before. It cannot say the files hold nothing for a zip when it has not seen one of the two files.
- **An edition answers from its own tables, cut at its month,** like every other line on it. So the lists differ by edition: 5 zips and 9 in February and March 2024, 5 and 10 in April 2024, 6 and 10 from May 2024, 6 and 11 from June 2025, and 6 and 12 in October 2026. 78206's first offense on file is in May 2024 and it has no calls, so the three oldest editions give it the third answer. That is true of the records through those months, and those months' lists of every zip have no row for it. It is not true of the files today. An edition is told nothing of the months after it, so it cannot say more. The same holds for the three zips whose first call comes later: 78681 from April 2024, 78006 from June 2025 and 78758 from October 2026.
- **The second answer stays as it is, and the twelve get no page.** Until December 22, 2026 whether a zip with only calls gets a page of some kind was an open question, and this answer decided nothing about it. The owner settled it that day, on the city's answer to the note: no page (Open questions, "Which zips get a brief?"). The sentence says what a brief needs, and nothing of why a zip has no offense on file.
- **The reason given is the site's own rule, not a cause of anything in the figures.** "Never say why" is about why a count changed. Why a zip has no brief is a fact about the site: no map, or one of the two files empty.
- **How the page does it.** The page carries the three lists on the box and the answers in `<template>` elements, each with a gap for the zip. The script reads five digits and nothing else, writes what was typed into the gap as text and never as markup, and shows the answer in a paragraph a screen reader announces. Typing again takes the answer away. The first answer's link has 45 px to tap. Without the script the page reads the same and no answer shows.
- **Not in a copy as text or a data file.** The box steers the page, and "Every limit, and its reason" has the two rows. What the first answer points to, the list of every zip, is linked from every front page and its copy.

**What was checked.** 22 tests hold the words, the lists and the page, and one of them reads every month on record. Broken 31 ways in a scratch copy, each was noticed by a test, once a check was added that a zip sent on is in no other list. All 33 editions were built and the 34 front pages read by a script: every zip sent on has its brief in that month, no zip answered has one, each zip said to be in the list has a row there, no zip said to have no offense is in the list, and the first answer's link opens that month's list. 0 problems. The box was then tried in a browser on four editions at 320, 360 and 390 px wide, with the button and with Enter, 57 tries: each kind of zip, four digits, a zip with a brief, the link, typing again, and the script turned off. 0 problems. No test runs the script itself: tests hold its lines, and a browser tried it.

It adds no file to the site.

### The list of every zip

Built December 1, 2026: the second of the missing pages (step 3 of the road to Version 1). The owner agreed its shape that day, before it was built.

- **One page a month, at /2026-10/zips.** It is written with the month's front page, from the same two tables, so every edition has one: 33 today, about 57 KB each. It has no script.
- **Every zip with offenses on file, once, under the reading the rule gave it.** 67 zips. October 2026 has 1 unusually high, 2 unusually low, 9 outside their range and not flagged, 39 inside and 16 too few to judge. The first four add up to the 51 the front page counts. A group with no zip is left out.
- **The groups are in the front page's order and carry its labels:** "Unusually high", "Unusually low", "Outside its range in October" with the front page's note that none of these is flagged, then the two the front page gives no rows, "Inside its usual range" and "Too few to judge", in the words a brief uses for them. The front page lists the zips outside their range by row only in a month with no flag. This list has them every month.
- **Within a group, zips are in the order of their numbers, never of their counts.** A list by count would be a ranking. Among the zips outside their range, those above come before those below, as on the front page.
- **It opens with the front page's own sentence,** then the front page's line for this list: "Every zip's October count, its usual range and its reading are in one list, each with a link to the city's records." The line that explains the bar comes before the first row, not after the last.
- **A row is the front page's row:** the zip, its patrol area, the month's count, the bar and one sentence. A flagged zip's sentence and a zip's outside its range are the front page's. A zip inside its range gets the one new sentence, "Usual range 80 to 122.", which is how a flagged zip's sentence starts. A flagged zip's row is the front page's size. The rest are set smaller, for room: the page has 67 rows, and at 390 px it is about 9,000 px tall.
- **A zip too few to judge gets its count and its usual range, and no bar.** The range is in the words a brief's lists use: "usual 17 to 37", "usually none". The group's note is the line a brief has under "How to read this". The limit and its reason are in "Every limit, and its reason".
- **What a row opens.** The row opens the zip's brief, where the site has one: 61 of the 67. Under it are up to two links. "How we know" opens a flagged zip's receipt. "The city's records" opens the city's own query for that zip and month, the one a receipt's source link uses. A zip with no offense on file that month has no such link: five of the 67 in October 2026.
- **A flagged zip's row opens its brief here and its receipt on the front page.** On the front page the row carries "How we know" and opens the receipt. Here that link sits under the row, beside the city's records, so that every row on the list opens the same kind of page.
- **The zip flagged last month and not this one is listed under this month's reading,** with no word about last month. 78217 is under "Inside its usual range" in October 2026. The front page's row for it says what changed.
- **It is dated like every page,** with the front page's "How to read this" and its dates line. Its source line is the front page's without the credit for the map's shapes, because the page draws no map.
- **Words of its own:** the title and the kicker, "Every zip, October 2026"; the sentence for a zip inside its range; the label "The city's records"; and the source line. They are in the strings file under `ui.zips` and `front.row.inside`, and the owner approved them in the pull request that added the page. A test holds that nothing else on the page is new.
- **No mockup.** It is the second screen built without one, from pieces the front page and the brief have. It was drawn at 320, 360 and 390 px wide from the snapshot of November 29, 2026: nothing runs past the side of the screen, and every link is at least 44 px tall.
- **Every month's front page links its list, once.** Decided December 2, 2026, by the owner. In a month with no flagged zip the front page's box is the link, as it was, and the methods page and answer 7 on the questions page link the list too. In a month with a flag the box opens a receipt, so the link is the last line under "Everything else", in the words the box uses: "See all 51 zips". Until then a month with a flag had no link to its list, and October 2026's was reached only by its address. The link was tapped on a touch screen at 320, 360 and 390 px wide and opened the list.

Not decided here:

- **Its copy as text.** Built December 3, 2026, with the other pages' ("The copies as text"). It was not decided here.
- **The Spanish copy.** The Español link opens the not-found page until the Spanish pages are built, as on every page.

It adds 33 files to the site, 1.9 MB in all.

### The corrections log

Built December 2, 2026: the third of the missing pages (step 3 of the road to Version 1). It is the site's page, not a month's, at /corrections, written with the newest edition. The dates line of every page points to it.

- **Its fixed parts are the mockup's,** word for word, and a test holds that: what the log is, the three kinds of entry, and how the log works, with the dates line every page carries.
- **An entry for each monthly pull.** A pull that replaces a published one leaves a revision note under `published/revisions/` ("The month's edition"). `sazips/corrections.py` reads the notes and words nothing, and the log gets one entry a note, newest first under the month of each. A pull that changed nothing gets an entry too, which says so.
- **What an entry counts.** The owner chose this on December 2, 2026, from three: every count the comparison checks; only each zip's monthly totals; or the monthly totals as the headline and the rest in a line of its own. He chose the third. A **figure** is one zip's count for one month, of offenses reported or of calls, and the headline counts the figures that differ: "38 published figures changed". Under it, a row for offenses reported, a row for calls, and a row for every other count that differs, with what those are counts of: types of offense, police reports, kinds of call, waits and so on. One late call moves six counts (the zip's calls, the kind, the patrol area, the wait, how it ended and who started it) and one offense four, so counting every count in the headline would make it large and hard to picture. Counting only the totals would leave out a record the city moves from one type to another, which changes a receipt and no total. This way the headline is readable and nothing the site shows can change unseen.
- **The page calls it a reading.** Until December 9, 2026 the English log counted verdicts: "Two verdicts changed", "When a verdict changes". The front page says a flag is "a reason to look closer, not a verdict", so the two pages said opposite things. The Spanish log has said "lecturas" from the start, for that reason (Spanish, "The site's sentences in Spanish"). By the owner's choice of that day the English log says "Two readings changed", "One reading changed" and "When a reading changes", which is what Google had read the Spanish back as, word for word. The mockup and its screen say so too. The code, the notes and this spec keep their word for what the rule found, a verdict.
- **A verdict that changed gets its own lines:** the zip, or the city; the measure and the edition, "Reported crime, September 2026"; and what was published beside what stands now, each with its count, its reading with the mark a brief gives it, and its usual range. A flag that came or went is listed first, as the comparison orders them. A type of offense or a kind of call goes by the site's plain name.
- **The full list is a file beside the page.** Each entry links to it: every count that differs, with the table, the month, the row, and the number before and after. The proposal now keeps that list beside its note, as `published/revisions/<day>.csv`, so the site can serve it. It holds counts by zip, never a record.
- **The proposal's preview shows the entry.** The note is written under `published/` only after the editions are built and the flags are worked out again. So the proposal stages the notes the site has published and its own in a folder of the job's, and the preview is built from that.
- **A note the log cannot read whole is refused,** and the site is not built: a table or a measure it has no name for, or a note that is not named for the day of its pull. A count it could not name would be counted nowhere a reader could see.
- **With no entry the log says so:** "No entries yet. Nothing published here has changed." No pull has replaced another yet, so that is how it stands. The mockup asks for the line and does not word it.

**Words that are new,** each approved by the owner in the pull request that added the page: the line for an empty log; a sentence added to "After each monthly pull" that says what a figure is; the headline for one figure and for none, and the sentence for one, for none and for more than three months; the three rows' labels and the name of each table; "The city"; the heading for more than one verdict; and the label of the link to a list of one.

**What the mockup's sample had and the page does not.** "Most moved by one or two": a note does not record how far a count moved. And a sentence that explained why a verdict changed, written by hand for the sample. A sentence can only say what its figures say, so the page gives each verdict's count, reading and usual range, before and after, and no account of why. The mockup's sample now shows the entry as the page draws it, and a test holds the two to each other.

**How it was tried.** No real pull has replaced another, so there is no real note. The tests make one with the comparison itself, from two pulls of a made-up city, and others by hand for what that city does not reach. The page was drawn at 320, 360 and 390 px wide from the snapshot of November 29, 2026, empty and with the mockup's sample as a note: nothing runs past the side of the screen and every link is at least 44 px tall. The first real entry comes with the first monthly proposal, and it is the owner's to read on the preview. It came on December 7, 2026 ("The first real month"): 82 published figures and two verdicts. Built from a second pull in both languages, the page was opened at 320 and 390 px wide, and nothing runs past the side of the screen.

**No test counts on the log being empty.** A proposal adds a note under `published/`, and the tests run before the site is rebuilt, so a test that held the site's notes to none would stop the first proposal's own publication. The reviewer found one on the pull request, and the catalogue of sentences had the same fault. The tests now read whatever the site has published and hold that each note can be read and drawn, which was tried with a note put in a scratch copy. The catalogue takes its examples from notes pinned beside the pinned tables: none yet, so it lists an entry's sentences as not needed yet. Pin the first real note when it comes. It is pinned since December 7, 2026: the note of the first real month and the list beside it, under `tests/fixtures/revisions/`, copied as the job wrote them.

**Entries written by hand.** Built December 4, 2026. The log names three kinds of entry and could enter one of them, the city revision a monthly pull leaves. A correction, when the site got something wrong and fixed it, and a rule change, when a rule on the methods page changed, are written by hand, and until now had nowhere to go.

- **One file an entry,** under `published/entries/`, named for its day and a few words: `2026-10-20-one-zip-too-many.toml`. Only a pull request the owner merges puts one there, as with everything under `published/`.
- **Its words are its own.** A pull's entry is filled in from the comparison, by templates. A correction is about one mistake, and no template knows it. So the file holds the entry's headline and its sentences, written for that one entry, and the owner approves them by merging. Nothing words one when the site is built, and no model does. It speaks of the site, its mistake or its rule, and never of why a count moved.
- **What a file holds:** the kind, `correction` or `rule`; the day; and for each language the site is built in, a headline and the entry's words. Where it has them it also holds two things set side by side, who found it, and links to pages of the site. The two sides are figures with what they count, "52 zip codes" beside "51 zip codes", or a sentence each.
- **What the page adds:** the day, the kind's name, and the label over each side. A correction's sides are "Published" and "Now". A rule change's are "Before" and "Now". "Before" is the one new fixed word, and it is the mockup's.
- **It is drawn as the mockup draws its two samples,** word for word: the rule change of November 24 and the correction of October 20. Those two are pinned beside the tests as files, and a test holds the page's log with all three kinds of entry to the mockup's. At 390 px wide that page is 3,245 px tall and the mockup 3,247. At 320 nothing runs past the edge, and each link is 44 px tall.
- **A file that is not what an entry is, is refused,** and the site is not built: another kind, a day that is not one, a name that is not for its day, a key the log does not know, no headline, one side with no other, a figure beside a sentence, a link that is not a page of the site, or no words in the language being built. A mistyped key would otherwise drop a line the owner approved, and nobody would see it go. A day is held to the calendar and not only to its shape: the reviewer found on the pull request that February 31 got through, and a revision note's day is now held the same way.
- **Newest first, among the pulls' entries.** On a day with both, the pull's comes first, and two written by hand keep the order of their files' names.
- **In the copy as text,** in the page's order, with each link's address in full.
- **Merging one rebuilds the site.** The rebuild that follows a change to the record runs for a change under `published/entries/` too ("The month's edition"). Until launch it uploads the preview.
- **A link is not checked against the built site.** It is written as a page's address from the top of the site, and nothing more is asked of it. A receipt is there only while its flag is, so a link to one stops opening if the city's revisions take the flag away. That is the owner's to weigh when one is written.
- **Spanish.** A file carries its words once for each language, and a site is not built in a language an entry has no words in.
- **None is written.** The site has published nothing yet. The first is the owner's to write, or to approve.
- **Held by tests.** Sixteen new tests. Thirty-eight ways of breaking it were tried in a scratch clone. Three got through at first and were closed: a headline with no words at all, the order on a day with both kinds, and the builder's option that names the folder. A test now catches each of the 38, and each of three more for the day.
- **One test counted on the site's own log being empty,** against "No test counts on the log being empty", above: the one that holds every page to linking its copy, added with the copies as text. With a note put under `published/revisions/` in a scratch copy it failed. The rebuild runs the tests before it builds, so the rebuild that follows the first monthly proposal would have stopped there, and the month would not have gone up. It now builds its site from an empty folder. With a note and an entry put under `published/` in a scratch copy, all 956 tests pass.

**An entry is left as it was.** Built December 6, 2026. The log's page says "Entries are not edited or removed. If an entry is wrong, a new entry corrects it." Nothing held the repository to that until then.

- **An entry's files** are a pull's revision note and the full list of changed counts beside it, under `published/revisions/`, and an entry written by hand, under `published/entries/`.
- **The check** is `python -m sazips.kept <base commit>`. It asks git which of those files the base holds, and whether each is still there and the same, byte for byte. A new file is a new entry, and is fine. A file that was changed or removed is named, and the check fails with the page's own reason. A file moved to another name counts as removed, because the log links an entry's file by its name.
- **When it runs.** On every pull request, against the pull request's base, and on every change to main, against main as it was before (`.github/workflows/tests.yml`).
- **A month's proposal holds itself to it.** A pull request a job opens starts no checks of its own ("The month's edition"). So the proposal refuses to write over a note that is already on file, before it builds anything, and the check runs on main when the owner merges.
- **A check, not a lock.** The owner can still merge a change that fails it. What it gives is that an entry cannot be edited or removed unseen.
- **What it does not see.** How an entry from a pull reads is its note and the log's sentences in the strings file. A change to one of those sentences rewords every such entry and leaves its figures as they were. Those sentences are the owner's to approve, and the check holds the files only.
- **A check that cannot be made is an error of its own,** not a pass: a base commit that git cannot find ends it with another code than an entry that was touched.
- **Held by tests.** Seventeen new tests, 1,176 in all. Each test of the check makes a small repository of its own, so none counts on what the site's own two folders hold. Broken 27 ways in a scratch copy, the check, the proposal's refusal and the job's step, each is noticed by a test.

What the page says that the site does not do yet. Each must be true before launch:

| What the page says | What is so today |
| --- | --- |
| "Three kinds of entry": a correction, a city revision and a rule change | True since December 4, 2026: a correction or a rule change is a file written by hand under `published/entries/` ("Entries written by hand", above). None is written yet |
| "Entries are not edited or removed" | True since December 6, 2026: a check fails any change that edits or removes a file of an entry that main holds ("An entry is left as it was", above) |

Every limit, and its reason, is in "Every limit, and its reason".

### The copies as text

Built December 3, 2026: the first part of step 4. A brief and a receipt each had a copy as plain text. Six pages had none: a month's front page, its list of every zip, and the methods page, the questions page, the About page and the corrections log. Each now has one beside it, at the page's address ending `.txt`: `/2026-10.txt`, `/2026-10/zips.txt`, `/methods.txt`, `/questions.txt`, `/about.txt`, `/corrections.txt`. Over the 33 editions that is 70 copies, 929 KB in all.

- **A copy is its page, in the page's order.** It is made from what the page's template is given (`sazips/site/copies.py`): the page's own words, every list whole, and each link's address in full after the link's own words: "See all 51 zips: https://sazips.com/2026-10/zips". A page writes a link from where it sits. A copy is read anywhere, so every address in it names its site.
- **Its own words are a title, the page's address and "Its brief",** and since later the same day "How to cite:" ("How to cite a page, and the index for agents"). A copy opens with a title and ends with "This page:" and the page's address, as a brief's and a receipt's do. In a list of zips, a row that opens a brief on the page names it: "Its brief: https://sazips.com/78217/2026-10". The six titles: "SA Zips front page · October 2026", "SA Zips list of every zip · October 2026", "SA Zips methods", "SA Zips questions and answers", "About SA Zips" and "SA Zips corrections log". These are the owner's to approve, with the pull request. Everything else a copy adds is punctuation, and it is in the strings file with them (`ui.copy`) so that Spanish can set its own.
- **A row of a list says its count with its noun.** The page shows a bare "82" under a line that says what is counted. The copy says "78235, South patrol area: 82 offenses. Usual range 22 to 62. September was above its range too." A zip too few to judge has its usual range in brackets, as a kind of call too few to judge has in a brief's copy: "78288, Northwest patrol area: 3 offenses (usual 1 to 9)."
- **The list of every zip gives each zip's records at the city.** That link is what the list is for: it is the receipt for every reading that is not a flag. So the list's copy carries the city's address for each zip with an offense that month, after the zip's brief and, for a flagged zip, its receipt. It makes the copy about 26 KB. A brief's and a receipt's copies name the source and leave the address to the page, and that is not changed here.
- **What a copy leaves out** draws the page or steers it: a map, its legend and the words read aloud for it, a bar's caption, the month picker, the zip box with its three answers and "Pick a zip to see its full brief", the methods page's list of sections, the footer's links and the credit. "Every limit, and its reason" has the row. The front page's own last line credits the Census for the map's shapes. Its copy draws no map, so it ends on the list of every zip's last line, which is the same without that credit.
- **Two labels that share one line.** On the methods page "Unusually high" and "Unusually low" stand over one sentence. The copy says the sentence under each. Its two tables of names are whole: 24 types of offense and 150 kinds of call, one to a line, as "Theft | Larceny/Theft Offenses" under the table's own two headings.
- **The corrections log's copy has every entry whole:** its day and kind, its headline and sentence, each count, and each reading that changed with the number published and the number now. The link to an entry's data file is its address in full.
- **A page links its copy from its head,** as a brief and a receipt do, and the site's first page links the newest month's. None of the six has a button that copies it. A brief's and a receipt's button sits in "Look further", which these pages do not have, and no mockup draws one.
- **No page is drawn differently.** The link is in the page's head, so every page still matches its mockup.
- **Held by tests.** Every run of words in a copy, but for its own, must be on its page, and every fixed word a page shows must be in its copy, but for a named list of what is left out. Forty-four ways of breaking the code were tried in a scratch clone: a test caught 41, and three tests were added for the rest.
- **Read over every edition.** A script read all 70 copies of a full build. None holds a blank or markup. Every run of words is on its page. Each of the 2,345 addresses on the site that a copy gives opens a page or a file of that build, and each list's copy has the page's rows: 2,208 in all. The host serves a copy as plain text in UTF-8, as it does a brief's on staging.

Not built then: the data file beside each page, the index of addresses for agents (`llms.txt`), and the Spanish copies. A brief's data file came the same day, below.

### The data file beside a brief

Built December 3, 2026: the second part of step 4. Every brief has a data file beside it, at the brief's address ending `.json`: `/78213/2026-10.json`. The copy as text is for a reader. The data file is for a program: the same figures as numbers under fixed names, so that code does not have to pull "171" out of a sentence. Over the 33 editions that is 2,013 files, 63 MB in all: 34 KB at the median, 41 KB at the most.

- **The owner chose its shape** on December 3, 2026, from a draft for 78213 with October's own figures. He kept data files in Version 1 after asking what they are for, and chose four things: numbers and the page's sentences, not numbers alone; a reading as a short code, with the site's words for each code listed once; everything the brief shows, the 103 kinds of call too few to judge included; and a line that says how to cite the page.
- **A figure is a number.** A count is a count and a wait is in seconds. Every list is whole: each type of offense, each kind of call in the four parts of the page's list, each hour of the day, how calls ended for each kind. The months each chart draws are there, count by count.
- **A change is the two counts, never a percent.** The site says a percent only from 30 ("A percent from under 30"). The file gives the count now and the earlier count, so a program sees what a percent would be taken from. The city's counts are there for the changes the brief sets beside its own, and no others: a file never gives the city's reading, which is the front page's to say once.
- **Its words are the page's.** `summary` is the brief's opening. `keep_in_mind` is what the copy as text carries with the figures: what a call is, what an offense report is, each line of "How to read this", which says how much of the zip San Antonio police cover where that is not all of it, and "This is not a ranking". The rule, the line that dates the records and the sentence on where the figures stop are the page's too. Each type of offense and kind of call has the site's name and the city's.
- **Its one line of its own says how to cite it:** "SA Zips, zip 78213, October 2026, https://sazips.com/78213/2026-10. Data: SAPD Offenses and SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY." The owner's words. This document asks it of every copy ("Agent access"), and the copies as text have had it since later the same day ("How to cite a page, and the index for agents").
- **Its names are its own, and the same in every language:** `usual_low`, `usual_high`, `reading`, `same_month_last_year`, `typical_seconds`. They are in the code (`sazips/site/data.py`), not the strings file, because a program reads the file by them: the Spanish file will have Spanish words under the same names. `version` is 1. A change that renames a name or takes one away raises it.
- **A reading is one of the rule's six, as a code:** `high`, `low`, `above`, `below`, `inside` or `few`. `readings` gives the site's words for each, "Unusually high" through "Too few to judge". Last month has a `side` and no reading: the rule makes a reading of two months.
- **`null` means the brief has nothing to give,** never a figure left out: no record that far back, no receipt because the reading is not a flag, or too few timed calls for a wait, where `needed` says how many it takes, 100 for the zip and 50 for an hour of the day.
- **Every address is in full:** the page, its copy as text, the city's two files, the corrections log, each flag's receipt, and the month's records at the city behind each of the two counts.
- **One file a language.** This is the English brief's. The Spanish brief gets its own, with the Spanish pages.
- **The page links it from its head,** beside the link to its copy as text. No page is drawn differently, and the file is one line of UTF-8 with no padding.
- **What it leaves out** is in "Every limit, and its reason": the page's other sentences, the map and "Look further".
- **Held by tests.** The file's figures are held to the pinned tables and to the brief's copy as text, type by type and kind by kind. Forty-five ways of breaking the code were tried in a scratch clone: a test caught 43, and two tests were added for the rest.
- **Read over every edition.** A script read all 2,013 files of a full build beside each brief's copy as text. Each is JSON, names its own zip and month, and is linked from its page. Every sentence in it is in the copy as text, with each count, each type of offense and each kind of call. Its receipts are the copy's: 974 addresses, which is the 40 for a zip's reported crime, the 55 for a zip's calls and the 879 for a kind of call, and each opens a page of that build. Every reading is one of the six. 148 of its 150 names are in every file: the other two are a row of `other_cities`, which a zip wholly inside San Antonio has none of.

Not built then: the data file beside a receipt, a front page, a list of every zip and the site's four pages; the index of addresses for agents; and Spanish. The first three came the same day, below.

### The data files beside a receipt, a front page and a list of every zip

Built December 3, 2026, after a brief's: the third part of step 4. Each receipt, each month's front page and each month's list of every zip has a data file beside it, at the page's address ending `.json`: `/78216/2026-10/offenses.json`, `/2026-10.json`, `/2026-10/zips.json`. Over the 33 editions that is 1,044 files, 5.3 MB in all: 978 receipts, 33 front pages and 33 lists. A receipt's is about 4 KB, a front page's 3.5 KB and a list's 37 KB.

- **The shape is the brief's,** which the owner chose on December 3, 2026 ("The data file beside a brief"): numbers and the page's sentences, a reading as one of the six codes with the site's words for each listed once, `null` for nothing to give, a change as the two counts and never a percent, every address in full, one file a language, one line of UTF-8, linked from the page's head. `file` says which page a file is beside: `brief`, `receipt`, `front_page` or `every_zip`. `version` is 1 for all four, and a change that renames a name or takes one away raises it for all four.
- **A receipt's file** has the claim and why it is a flag (`summary`), what was counted, what to keep in mind, the rule worded for what was counted, the count with its usual range and reading, and last month's with its side. `by_month` is the 14 months the chart draws, each with its number of days, so a program can work out the per-day figures the rule judged. `per_day` gives the usual range and the average per day to three decimals. `of` says what was counted: `reported_crime`, `police_calls` or `kind_of_call`, and a kind has the site's name and the city's. `zip` is `null` on the city's own receipt.
- **What drove it** is the page's sentences and the page's list: each type of offense under a zip's or the city's reported crime, and each kind of call under a zip's calls with the kinds police start apart, each with its count, usual range and reading. A kind of call has no parts, so its file gives `null`. Only a zip's reported crime says how many police reports its offenses came from: the tables count those zip by zip, and they do not add up to the city's.
- **A front page's file** has what the page says, the number of zips judged, flagged, and outside their range without a flag, and the city's own count, range, reading and same month last year, with its receipt in a month when the rule flags it. A brief's file never gives the city's reading. The front page says it once, so its file does. The zips are the page's rows in the page's groups: unusually high, unusually low, no longer unusual, and, in a month with no flag, the zips outside their range that the page lists then. It names the receipt the page leads into, and gives the three addresses of the month's list of every zip.
- **A list's file** has every zip with an offense on file once, under its reading, in the page's five groups and in the order of the zips' numbers, never of their counts. A row has the count, the usual range, the reading, the patrol area, and every address its row on the page opens: the brief where the site has one, the receipt for a flag, and the month's records at the city where the month has any. The line the page sets over a group is under `notes`, by its group, and a group with no zip in it keeps no line.
- **Six lines say how to cite a page,** one for each kind of page, after the brief's, which is the owner's. Each names what the page counts and the one file of the city's it is read from: "SA Zips, zip 78216, reported crime, October 2026, https://sazips.com/78216/2026-10/offenses. Data: SAPD Offenses, Open Data SA, City of San Antonio, CC BY." For a zip's calls, "police calls" and "SAPD Calls for Service". For a kind of call, the site's name for the kind after "police calls". For the city's receipt, "the whole city". For a front page, "SA Zips, October 2026, https://sazips.com/2026-10. Data: SAPD Offenses, Open Data SA, City of San Antonio, CC BY." For a list, "every zip" after the name. The six were new words, and the owner approved them with the pull request that added them.
- **What they leave out** is in "Every limit, and its reason": a receipt's 12 per-day figures and its links for a reader, a row's sentence, the map and the controls.
- **Held by tests.** Thirty-six tests hold the files to the pinned tables, to each page's copy as text and to the brief's shape. Fifty-five ways of breaking the code were tried in a scratch clone: a test caught 53, and two tests were added for the rest. One of the two could only be tested once the rule it guards, no line for an empty group, was moved from the page builder into the file's own code.
- **Read over every edition.** A script read all 1,044 files of a full build beside each page's copy as text. Each is JSON, names its own page and is linked from it once. Every sentence in it is in the copy as text. Each zip in a front page's file or a list's is in the copy with its count, and each type or kind in a receipt's. Every receipt's file is for a flag, its 14 months end on the two the claim is about, and its per-day range is the lowest and highest of the 12 before them. The files give 5,565 addresses on the site, and each opens a page or a file of that build. Every reading is one of the six, and no name holds a percent.

Not built then: the data file beside the site's four pages, which are the methods page, the questions page, the About page and the corrections log; the line that says how to cite a page in the copies as text; the index of addresses for agents; and Spanish. The line and the index came the same day, below.

### How to cite a page, and the index for agents

Built December 3, 2026: the fourth part of step 4. "Agent access" asks two things that were not done. Every copy is to say how to cite its page, and the site is to have an index of its addresses for agents.

**How to cite a page.** Every copy as text now carries the line, under "How to cite:", on the line before its last, which is the page's address:

    How to cite: SA Zips, zip 78213, October 2026, https://sazips.com/78213/2026-10. Data: SAPD Offenses and SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY.
    This brief: https://sazips.com/78213/2026-10

- **A page with a data file says the file's own line.** A brief, a receipt, a front page and a list of every zip each had the line in their data file. One function fills it for both copies (`sentences.cite`), and a test holds the two to the same words.
- **The site's four pages have four new lines.** The methods page, the questions page, the About page and the corrections log have no data file, so their lines are new: "SA Zips, methods, October 2026, https://sazips.com/methods. Data: SAPD Offenses and SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY." The questions page is "questions and answers" and the log "corrections log", with the same two files. The About page states no figure, so its line names no file of the city's: "SA Zips, About, October 2026, https://sazips.com/about."
- **The month in those four is the newest edition's.** Each is the site's page, not a month's, and is written with the newest edition, so that month says how current the page was.
- **The address in the line ends on a full stop,** as in the brief's line, which is the owner's. The copy's last line gives the address alone.
- **A brief's and a receipt's copy button copy the line too,** because the button copies the copy as text.
- **New words:** the label "How to cite:" and the four lines. Each was the owner's to approve, with the pull request that added them.

**The index for agents** is one file at the top of the site, `/llms.txt`. The name and the form are a proposed convention: a title, one quoted line, plain blocks, then headed lists of links. Nothing on the site depends on it, and no page links it.

- **What it says, in order:** what the site is, in one line; the last day the records cover, the day they were pulled, and the source; how to read a figure; what each reading means; what is counted; where each kind of page is; then links.
- **It words almost nothing.** How to read a figure is the front page's three lines, a brief's line on what a call is, a receipt's line on rankings, and the methods page's count of zips San Antonio police cover only in part. What a reading means and what is counted are the methods page's own entries, whole, as its copy as text has them. A test holds every line before the links to being one of those or one of the index's own.
- **Its own words** are the line on what the site is, "SA Zips turns San Antonio's public police data into a plain monthly brief for every zip code."; the heading "Addresses" and five lines under it; a name for each of the seven kinds of address; and three headings over the links. They are under `ui.index` in the strings file, and each was the owner's to approve.
- **An address is written by the function that writes it for the site,** with `{month}`, `{zip}` and `{kind}` standing for its parts: `https://sazips.com/{zip}/{month}/calls/{kind}`. So the index cannot fall behind the site. It says what each part is, that the first month is February 2024 and which is the newest, that a receipt is written only for a reading that is unusually high or unusually low, and where to find a brief's and a receipt's address without working one out.
- **The links open copies as text,** each named by its copy's own title: the newest month's front page and its list, the site's four pages, and every month's front page, newest first. What the index leaves out is in "Every limit, and its reason".
- **It is written with the methods page,** from the same tables, for the newest edition only (`build.build_methods`). The job names every edition, and the list of months is those.
- **One file a language.** This is the English index. The Spanish one will sit with the Spanish pages.
- **Held by tests.** Fifteen new tests hold the index. One new test and seven older ones hold the line in the copies. Forty-eight ways of breaking the code were tried in a scratch clone, and a test caught each.
- **Read over every edition.** A script read all 3,061 copies of a full build. Each has the line once, before its address, and the line names that address. The 3,057 with a data file say the file's own line. The index's 39 links each open a copy with that title, its list of months is the site's 33, and each of the site's 3,061 pages is at one of the seven kinds of address or is one of the site's four: 33 front pages, 33 lists, 2,013 briefs and 978 receipts.

**The four pages with no data file.** Decided December 4, 2026. The methods page, the questions page, the About page and the corrections log have a copy as text and no data file. A data file holds a page's readings as numbers for a program: a count, its usual range, its reading. These four state none. The questions page and the About page are words. The methods page's figures explain the rule: they are in its copy as text, and what each reading means is in the index for agents. The corrections log links, from each entry, that entry's own file of every count that changed. So "Agent access" now asks a data file of every page that states a reading, and a text copy of every page. A test holds each of the four to linking its copy as text and no data file.

Not built yet: Spanish.

### The card a shared link shows

Built December 4, 2026. A link pasted into a text or a chat is drawn as a card by the app it is pasted into: a title, a line under it, and a picture. The app reads them from the page's head. Until now a page gave its browser tab's title and a description written for a search engine, and no picture: a link to a brief read "78213, October 2026: zip code brief | SA Zips". Many apps show the title and little else, so the title has to carry the finding.

- **Every page's head gives one,** in ten tags, after the page's own description: what it is, the site's name, the title, the line under it, the page's address, and the picture with its size and what it shows in words (`templates/card.html`, `build.card`). An app draws the card its own way. The site draws nothing.
- **A brief's title is the zip's reported crime that month, in one line:** "78213 in October 2026: 171 offenses reported, below its usual 197 to 265". Each of the six readings has its words: inside, above or below its usual range, the same with "for a second month" for a flag, and "too few to judge", which gives no range because the rule sets the count against none.
- **A receipt's title is what was flagged:** "78216: 411 offenses reported in October 2026, below its usual 443 to 583 for a second month". A zip's calls read "1,993 police calls", and one kind of call is counted in the site's own words for it, "32 shots fired or heard calls". The whole city's names the city where a zip's names the zip: "San Antonio: 11,197 offenses reported in November 2024, below its usual 12,126 to 13,703 for a second month".
- **A front page's title is the month and the page's own headline:** "October 2026: 48 of 51 zip codes had a normal October. Three didn't."
- **A page with no one finding gives its tab's title:** the list of every zip, the methods page, the questions page, the About page and the corrections log.
- **The year is in every title.** The two mockups said "in October". A card stands alone, away from the page's own date, and the site holds the same month of three years.
- **A usual range of none is said as that:** "a second month where there are usually none", for a kind of call with no call in the 12 months before, as 43 of the 879 receipts for a kind have. A range of one number is said as the number. A count cannot be below none, so no words say it, and a reading with no words for its shape stops the build.
- **The line under the title is made of sentences the page already says.** A brief gives its line on the month's calls, as its copy as text does: "Police calls in October: 2,041. Usual range 1,993 to 2,453. Inside its usual range." A receipt gives its sentence on last month: "September was below its range too, with 387 against a usual 429 to 565." A front page gives its line on the city. Each then says "This is not a ranking. Each zip is compared only with its own past.", and the city's receipt its own form of that. The mockups had "Police calls were normal at 2,041." and "Most of the drop is theft.": the first would need a new sentence for each of six readings, and the second is one a receipt cannot always say.
- **The picture is one plain image for every page:** the front page's masthead on paper, 1200 by 630. The full cut of the mark, the name, and the site's line "Police data, zip by zip", between the masthead's two rules, all inside the middle square, because some apps crop a card's picture to one. `scripts/mkshare.py` draws it from the strings file and the mark, and it is kept at `design/logo/share.png` and copied to the top of the site. It is 13 KB. The Spanish site has its own cut, with the site's line in Spanish (Spanish, "Building the Spanish site", step 3). A picture for each page, with its own count and range, is the brand book's "Share image" and a later version: the two mockups show that one.
- **The address and the picture's are given in full,** at sazips.com: an app does not read them from where a page sits. The site's first page gives the site's own address, and each month's front page its own.
- **The page that answers a wrong address has no card.** It is served at whatever address was asked for and has none of its own.
- **Not seen in a real app.** The picture's address is at sazips.com, which serves nothing yet, so a link to the preview shows its title and its line and no picture. Opening a card in a message is a launch check.
- **New words,** each the owner's to approve: the three titles, "San Antonio" for the city's receipt, what a title counts ("no offenses reported", "1 offense reported", "411 offenses reported", "1 police call", "2,041 police calls"), and how it says each reading, 12 short phrases, all under `card` in the strings file. The line under a title and the picture's words are the site's own already.
- **The tab's title and the page's description are as they were.**
- **Held by tests.** Twenty-five new tests hold each kind of page's card, each reading's words and the picture's size. Thirty-seven ways of breaking it were tried in a scratch clone, and a test caught each.
- **Read over every edition.** A script read the head of every page of a full build: 3,062 pages carry a card, and the page for a wrong address does not. Every brief's title is one of the six readings' forms, 1,371 inside, 205 below, 73 above, 30 and 10 flagged, and 324 too few to judge. Every receipt's says "for a second month" or "a second month". A title that carries a finding runs 44 to 109 characters, and the longest are receipts for a kind of call with a long name. The site is 9,288 files and 266 MB: one more file, and 3 MB of tags.
- **The two mockups' words were changed with it,** to the title and the line as built, and their screens redrawn.

### The sitemap

Built December 10, 2026, the evening of the launch, when the owner asked whether the site needs one. A reader does not need it. A search engine does, to find most of the site.

- **No link leads from one month to another.** A reader gets there by the month picker, which is a control the site's script works and not a link. No page of the newest edition links an older one, and none of the site's own pages does. A crawler follows links. Starting at the first page it reaches the newest edition and the site's own pages, 99 of the 3,157 pages each language's site holds, and none of the 33 editions before it.
- **Google's guidance names three kinds of site a list helps, and this is all three:** one with pages no link leads to; one that is new, with few links to it from elsewhere, as this is by design while the quiet period holds back sharing; and one that is large.
- **The month picker was left as it is.** A plain link from each edition to the others would also let a crawler through. It would be new on every page and is the owner's to decide: nothing was added.
- **When the owner asked, he was first told that every page could be reached by links.** That was wrong, and reading the first page's links while building the list showed it.
- **Each site has its own two files, at its top:** `sitemap.xml`, the list of every page it holds, and a `robots.txt` that points to the list. Each language is a site of its own, and a list names its own site's pages.
- **The list is made from the folder the site is built in,** once every edition wanted has been tried (`sazips/site/sitemap.py`). So it cannot name a page that is not there or leave out one that is. One edition's build sees nothing of another's pages, which is why the one command writes the list (`job.build_each`) and the page builder does not. The proposal and the three jobs all build through that command, so a preview has its list too.
- **An address is listed as the host serves it, with a closing slash:** `https://sazips.com/78213/2026-11/`. A page is a folder's `index.html`. The host serves it at the folder's address with the slash, and sends the address without it on to that one. A page's card, its copies and the line that says how to cite it give the address without the slash, as they did, and it still opens the page. A list for a crawler names the address that answers.
- **The first page comes first and the rest follow in the order of their addresses,** never of any count.
- **Each address is the site's own, never a preview's.** A preview's list names sazips.com, as its cards and copies do, and the preview's own header asks search engines not to list it.
- **What it leaves out:** a page's copy as text and its data file, and the page that answers a wrong address ("Every limit, and its reason").
- **Every entry gives a day, and it is the day of the pull the site is built from.** Every page states that day in its foot, and a test holds each page to it. When a new pull is published every page's day changes, an old edition's too, so the list tells a crawler to read each again. Google goes by the day only where it proves true. One case where it is not: a merge that changes a page's words with no new pull leaves the day as it was.
- **In a run that builds both sites, an entry names the same page in each language,** itself included, in the form search engines read: `en` at sazips.com and `es` at es.sazips.com. A search engine goes by a pair only when each page names the other, and the two lists say the same of every page, which a test holds. So a search in Spanish can be given the Spanish page. A page only one site holds names no twin. A run that builds only the English site names no Spanish page.
- **The twin of a site's first page is the other site's first page.** The language link on a first page still opens the month's front page on the other site.
- **`robots.txt` is three lines:** every crawler, nothing closed, and where the list is.

      User-agent: *
      Allow: /

      Sitemap: https://sazips.com/sitemap.xml

- **Before it, Cloudflare answered for `/robots.txt` itself,** with a text of its own about "content signals": every line a comment, and no rule. So nothing was closed before either, and nothing pointed to a list.
- **One file is enough for a long time.** The format allows one file 50,000 addresses. A site holds 3,157 and a month adds about 93: about 42 years. Past 50,000 the build stops and says so.
- **No page was changed, and no page links either file.** A page's head could also name its own address and its twin. The list says both, so nothing was added to a page.
- **It words nothing a reader sees.** The three lines of `robots.txt` are the only words, and they are for a crawler.
- **Not done: handing the list to a search engine.** A crawler finds it through `robots.txt`. Giving it to Google's Search Console is the owner's to do, with his own account, if he wants it read sooner.
- **Held by tests.** Eighteen new tests hold what the list names and how, on made-up folders, and that the one command writes it. Three more build the whole site in both languages from the pinned tables and hold each entry to the address its own page gives, to its twin, and to the day its page states. 1,315 in all. Broken 38 ways in a scratch copy, the code is noticed by a test each time, and so are a page that stops stating the day of the pull and a card that gives another address.
- **Read over every edition.** Every edition of both sites was built from the pull of December 7, 2026 by the one command, as the rebuild builds them. Each list names 3,157 pages: the first page, 34 front pages, 34 lists of every zip, 2,074 briefs, 1,010 receipts, four of them the whole city's, and the site's four own pages. Each address is the one its own page's card gives, with the closing slash. Each entry names its twin, and the two lists say the same of all 3,157. Every page states the day its entry gives. A list is under 0.9 MB, against the 50 the format allows. Following links alone from the English site's first page, a script reached 99 pages: November's 94, the first page and the site's four. Then the two live sites were asked for every address the lists name, 6,314 in all, and every one answered with its page.
- **Published the same evening.** It was merged on the owner's word at 8:47 pm, and the rebuild published both sites in 30 minutes. Each live list is the built one, byte for byte, with its 3,157 pages. Each site's `robots.txt` is its own three lines, and Cloudflare's text is gone. The host's own addresses still send the header that asks not to be listed, on the two new files too.

### Built with

Decided November 25, 2026.

- **Python** for the monthly job and the site build. Pages are plain HTML filled in from Jinja2 templates.
- **GitHub Actions** runs the daily watch and the monthly job. The code, the mockups and the design system are in the project's GitHub repository, MrZoller/sa-zips.
- **Cloudflare** hosts the site, on Cloudflare Pages by direct upload: GitHub Actions builds the pages and hands Cloudflare the finished folder. Pages was the owner's choice on November 25, 2026, and he kept it when the account was set up on November 30. By then Cloudflare pointed new projects at Workers, which serves a folder of files the same way under the same free limit. Pages is still supported, and moving later would change only the upload step.
- **The free plan is enough for now.** It allows 20,000 files per site. The site as built on November 29, 2026 is 4,247 files for 33 editions, and a month adds about 126: a page and a text copy for each of 61 zips, the front page, its mark and the month's receipts. The not-found page, added December 1, is one more. At that rate the limit is about ten years off. As built on December 3, 2026, with a receipt for every flag and a copy as text beside every page, the site is 6,229 files, and a month holds 155 to 245 of them, 186 on average: at that rate the limit is about six years off. With a data file beside every brief, built the same day, it is 8,242 files and 252 MB, and a month holds 247 on average: about four years. With one beside every receipt, front page and list of every zip as well, also built that day, it is 9,286 files and 257 MB, and a month holds 232 to 367 of them, 279 on average: about three years. All but 105 of those files are a page, its copy as text or its data file, which Spanish would repeat: about 18,500 files at today's 33 editions, and over the limit about three months later. So how Spanish fits was a choice to make before it was built, and the owner made it on December 4, 2026: Spanish is a site of its own, with 20,000 files of its own (Spanish, "A site of its own"). The index for agents, added the same day, is one more file: 9,287, and 258 MB with the line that says how to cite each page. The picture a shared link's card shows, added December 4, is one more: 9,288. An earlier estimate here put the site at about 21,800 files at launch, over the limit from the first day. It counted 79 zips, 46 months and six files for each zip and month. Sixty-one zips have a brief, the history starts in February 2024, and of the six files only the page and its text copy are built. At the size of November 29, Spanish would have about doubled the count, to roughly 8,300 files, and a share image for every page as well would have made it roughly 12,300. The site has more than doubled since, and the figures above are the ones that stand. Until December 4, 2026 this entry said a paid tier "from $5 a month" allowed 100,000 files. That was wrong. On Pages, 100,000 files per site takes a paid Cloudflare plan, Pro or higher, and Pro is $20 a month billed yearly or $25 month to month. $5 a month is the Workers plan, which allows 100,000 files only to a site served from Workers. Limits and prices as checked on December 4, 2026, in Cloudflare's documentation for Pages and for Workers. With the sitemap and its `robots.txt`, added December 10, 2026 ("The sitemap"), each language's site is 9,577 files for 34 editions: 275 MB in English and 304 MB in Spanish.
- **Object storage** holds the dated snapshots of the city's files: a bucket in the project's Cloudflare account (How it runs, "The bucket"). They do not go in the repository.
- **No map library.** Every map is a static image drawn by the monthly job.
- **Google's Cloud Translation** reads the Spanish back into English, by the owner's choice of December 4, 2026 (Spanish, "Reading the Spanish back"). It is asked when Spanish words are written or changed, never when the site is built, and no page asks it for anything.

The exploration used Python against the city's query service, which handled filtered pulls and citywide aggregates over 6.58 million rows.

### The daily watch

Running since November 25, 2026. Once a day a job asks the city's service for the number of records by zip and month in both files, compares the answer with the one before, and records every change.

- It shows the first day a new month appears, whether months already posted change, and for how long. A revision nobody recorded cannot be recovered later.
- It compares counts. The city's last-modified stamp is recorded but not relied on.
- It does not publish. The site stays a monthly edition, and what the watch records feeds the next entry in the corrections log. A change that would alter a published reading is raised with the owner, since December 7, 2026 ("A published reading that would change", below).
- It tells the owner through GitHub's own notifications: an issue when a new month appears, an issue when the watch itself fails, an issue when a reading the site has published would change, and a comment every Monday on one standing issue that says which posted months changed, by how much, and whether the check ran every day. Each is assigned to the owner.
- Since December 4, 2026 it also asks one thing that is not a count: whether the city's own table of the offenses file is still at the id the site's links to it use (How it runs, "The city's records, as a table"). When the city has no table by that id, it opens one more issue for the owner, which says what broke and how to mend it. Nothing is recorded for it, and a table that is gone does not count as the watch failing.
- Its record of each check is what the month's edition reads every evening to see whether a month is due (How it runs, "The month's edition"). The watch itself starts nothing.
- It watches totals by zip and month. A record that moves between offense types without changing a zip's monthly total goes unseen until the monthly job's snapshots are compared.

**Its first failed check** was on December 1, 2026, and the fault was neither the watch's nor in the city's files. OpenGov, which hosts the city's open-data site, had an outage across its products from 9:30 that morning. Every address on data.sanantonio.gov answered with the host's status page, a web page where the watch expects data. The check failed after three tries, recorded the failure and opened its issue, as built. A pull tried that evening stopped the same way in half a minute, with nothing written. The outage was still on at 7 that evening. A day without a check leaves a gap in the record and no more: the month's edition reads the newest check that held a reading, and a failed one holds none.

The code is in `watch/`, with its own notes in [`watch/README.md`](../watch/README.md). The record is on the repository's `watch-data` branch, which holds counts only.

### A published reading that would change

Built December 7, 2026: the check the daily watch's section had left for later.

**Why.** The site's pages keep the counts of their pull until a newer pull is merged. In between the city can change any month. The daily watch wrote each change down, and a comment every Monday said which months had moved. Nothing said whether a reading the site shows would be another. After the city's first refresh that was worked out by hand ("The first refresh", under Phases).

**What it does.** Each day, once the watch's record is saved, `python -m sazips.since record` sets two sets of counts beside each other: the ones the site was built from, and the ones the watch last read. It judges every edition the site has again by the one rule. When a reading is not what the site shows, the job opens an issue assigned to the owner, flags first.

- **It reads the watch's record and the published record,** and asks nothing of the city or of the bucket. The counts as they are, are the watch's. The counts the site was built from are those with every change undone that the watch saw after the day of the published pull. Checked on the real record: with the refresh of December 3 undone, the watch's two tables are, count for count, those of a pull made on November 29, 2,880 counts of offenses and 3,359 of calls. The watch saw no count move between that day and the published pull of November 30.
- **A change the watch saw on the day of the pull is taken to be in the pull.** A pull is dated by the day in San Antonio, so each change is too, and the evening job pulls half an hour after the watch's check. A pull made by hand before the city reloaded a file that day would not hold the change. So where the published pull has a revision note, the counts worked out for it must add up to the records the note says the pull counted in each file. When they do not, nothing is said about any reading and the step fails.
- **A record that does not add up is not judged from.** Each change must undo cleanly: the count it left is the count that is there. When one does not, the step fails and says which. A failure here is said in the failing watch's issue, with the check's own words, and the watch's record is saved before the step runs.
- **What is judged is what the watch can see:** the city's reported crime and each zip's, which the front page judges, and each zip's calls where it has a brief. A type of offense or a kind of call is not judged, because the watch counts records by zip and month. The comparison of two pulls judges those when the next pull is proposed ("Comparing two pulls"). Which readings are on a page is decided in the comparison's own code (`compare.judged_again`), and the rule still lives nowhere else.
- **A new month is not a revision.** Only the months up to the site's newest edition are counted, and only the editions the site has are judged. A record with no usable date is in no month: the watch keeps its count under a blank month, it counts toward the pull's records, and it is behind no reading. The reviewer found that such a count would have stopped the check, and it was fixed before merging.
- **It is a standing question,** asked again each day from the whole record. A day that is missed is made up the next, and it is asked on a day the watch's check failed too.
- **One issue for one finding.** The title says how many readings would change, how many of them are flags, and the newest day a count behind them was seen to change: "Published readings would change after a city revision (2 readings, 1 flag, seen 2026-12-03)". Before it opens one, the job looks through every issue, open or closed, for that exact title. So a finding the owner has read and closed is not raised again, and a new finding is. When GitHub cannot be asked, no issue is opened and the step fails.
- **What the issue says.** What the watch has seen change in each file since the pull. Then each reading, in the line the comparison would say of it, with the changed counts behind it under it: "2026-01, zip 78250, reported crime: below its usual range, now unusually low. Count 134 both times. Usual range 178 to 226 both times." and under it "The counts behind it that changed: 2025-12, 165 now 164." For the city's reading, whose count is every zip's, it gives how many counts changed and in which months. It says what was judged and what was not, and that nothing was published or changed. Its words are fixed lines filled with its figures.
- **It publishes nothing and changes no page.** The pages keep the counts of their pull, and the corrections log lists the change when a newer pull is merged.
- **It runs before launch too.** The daily watch's section had said "once the site is live". The record already names a pull, the previews are built from it, and whether a published flag holds after a revision is what the quiet period tests. So the first issue is for the first refresh.
- **On a pull request that changes it,** the job runs it and records nothing, and leaves its finding as a note on the run.

**What it found on the real record.** Run on December 7, 2026 against the watch's record as its check of December 6 left it: the 82 counts and 131 fewer offenses of the first refresh, no change in the calls file, and the two readings that were worked out by hand: January 2026 for 78250, where a flag would come, and October 2026 for 78229.

**Held by tests.** 50 more, 1,232 in all. The watch's record of the first refresh is pinned as the watch wrote it, and its figures under "The first refresh" are held as a worked example: the 82 counts in 48 zips, 73 down and 9 up, October's 41 zips and 97 fewer offenses, the largest change, and the two readings. The job's two steps are run for real against a stand-in for GitHub's tool. Broken 56 ways in a scratch copy, the check and the job's steps, each is noticed by a test.

### Checks and review

Decided November 25, 2026. Nothing in this list can change a number, a sentence or a flag, and nothing in it can publish.

1. **Code checks run first.** Zip totals must add up to the city's row counts. Each flag is recomputed directly from the city's query service, apart from the snapshot it was first computed from.
2. **One reviewer agent reads the monthly pull request.** It is an AI model with no memory of how the month was produced. It reports sentences that do not match their numbers, wording that ranks zips or calls a place safe or dangerous, and flags that look like a fault in the data rather than a change in the zip.
3. **The owner decides.** The reviewer's report is advice, and only the owner merges.

Both code checks are built. The pull checks every table against the others and against the records each file holds (How it runs, "The one command"), and each flag is worked out again from the city's service before a month is proposed (How it runs, "Each flag, worked out again"), since December 1, 2026. The reviewer agent is not built.

This does not settle whether summary sentences are templated or model-written, which is still an open question.

## Trust and corrections

Every figure can be traced to the city's records, and every rule is public.

- **Receipts** on every claim, in one format.
- **A methods page** with all rules, category mappings and known limits.
- **Open code,** so anyone can rerun the monthly job.
- **Dates on everything:** every page carries a dates line of two sentences. The first gives the last day the records cover and the day SA Zips pulled them: "Records through October 31, 2026, as pulled from the city's files on November 24, 2026." The second says that if the city later changes a number shown, the corrections log says so. The date is always the site's own pull date, never the city's last-modified stamp, which moves when nothing has changed. "Last updated" is never used alone, because it does not say whether the site or the data is meant. Two more lines wait until the daily watch has a few months of history: when the next edition is expected, and when the city's files were last checked.
- **A corrections log,** fed by the revision notes. Each monthly pull is compared with every figure already published, for old months as well as new, and gets one entry that counts the figures that moved, with the full list in a data file. A change that alters a verdict gets its own line, with the number before and after. Rule changes are logged too. Entries are never edited or removed; a wrong entry is corrected by a new one.
- **A standing statement** that this is not a ranking of safe or dangerous places, and that the site is independent of the city.
- **Attribution** to Open Data SA on every page, as the license requires.

Wording standards:

- "Offenses reported" and "calls". Never "crimes" for calls.
- "Unusually high" or "unusually low" for flags, always relative to the zip's own range.
- Never "safest", "most dangerous" or similar.

Before launch, ask the city's Integrated Community Safety Office to confirm the definitions the site relies on. The note about the 17 names of kinds of call goes to that office first, on its own, from contact@sazips.com: a short note on one subject is likelier to be answered. The definitions, such as "NOR", follow once the office replies. The owner chose that order on November 29, 2026.

**The launch does not wait for the answer,** by the owner's choice of December 8, 2026. Two ways were set before him: send the note and launch when ready, or send it and hold the launch up to two weeks for a reply. He chose the first, because the rule of November 28 already says what an unanswered name does.

- **Seven of the 17 are readings, and those are what the rule is about.** The site reads a short form in seven names: "Officer" in two, "Res", "EMS", "Child Protect Serv", "AOA" and "Prim". At launch each of the seven that the city has not confirmed is taken out of use in both languages, and the site shows the city's own name for that kind of call. Its English and Spanish names stay on file. The launch did that for all seven, the city not having been asked yet: they are one list in the code (`sentences.UNCONFIRMED`), and a name leaves it by a pull request of its own.
- **The other ten have no reading to take back.** Five are the city's words tidied and say no more than the city does: "SAPD emergency call", "SAPD non-emergency call", "Crime plan, proactive", "Move to another location" and "C-ordinance violation". Five are left as the city writes them. They stay as they are at launch, and the note asks what each records.
- **Sending the note is the owner's,** and he sent it on launch day, December 10, 2026 (Phases, "Launch day"). The office takes messages through the contact form on [its page](https://www.sa.gov/Directory/Departments/ICSO), and the reply goes to contact@sazips.com. The note was written again on December 8, 2026 from the table under "Plain names", and is below as drafted.
- **He holds it until the day the site goes up,** by his choice of the same day. sazips.com answers nothing before then, and someone at the city who looks the project up would find an error. Holding it costs nothing: the launch does not wait for the reply. One line of the note changes that day: "when the site launches will be shown" becomes "is shown". The launch pull request changed it below. On launch day the owner asked whether the note should say the site had just launched, and its opening changed too, with his approval: "I am building SA Zips" became "I have just launched SA Zips". He also asked why "ten more" was followed by fewer numbered lines than ten: the 17 call types had been grouped into 11 lines, the ten into five of them. Each call type now has a number of its own, 1 to 7 and 8 to 17, so that the counts the note states are the counts a reader sees.
- **The note asks one more thing,** since December 9, 2026: why four zips have calls on file and no offense. It is its last paragraph, in the owner's words by his approval of that day, and it is there because the question of a page for those zips waits on the answer (Open questions, "Which zips get a brief?").
- **A name is restored by a pull request of its own** when the city confirms it, or reworded if the city corrects it, which is a new name for the owner to approve. The city confirmed all seven on December 21, 2026, and one pull request restored them together ("The city's answer", below the note).
- **What taking the seven out touches,** measured that day: the methods page's table of names and its mockup, where "Air operations area inspection" is one of the first eight rows; four lines of the tests; and the pages written from the strings. No brief's mockup shows any of the seven. What it touched when the launch took them out: the methods page lists 142 names where it listed 149, and the eighth row its mockup shows is now "Assault"; three tests of sentences now hold both the city's name and the name on file; and in November 2026's edition 56 pages show one of the seven under the city's name, among them the receipt for "AOA INSPECTION" in 78216. A sentence reads as it did before the plain names: "3 Accident Major Officer calls", and in Spanish "3 llamadas sobre Accident Major Officer". Nothing runs past its box on a narrow phone in either language.

> Subject: A question about 17 call types in SAPD Calls for Service
>
> Hello,
>
> I have just launched SA Zips (sazips.com), an independent, non-commercial site that turns the SAPD Calls for Service and SAPD Offenses files on Open Data SA into a plain-language monthly summary for each zip code. It is not affiliated with the City or SAPD, and every page says so.
>
> The site gives each call type a plain name. In seven of them I am reading a short form, and I would rather ask than guess. Could someone confirm or correct these?
>
> 1. Accident Major Officer: does "Officer" mean an officer was in the crash?
> 2. Accident Minor Officer: the same question.
> 3. Holdup Alarm Res In Progress: is "Res" residential?
> 4. Officer EMS In Trouble in Pro: who is "EMS" here? I read it as an ambulance crew.
> 5. Disturbance Child Protect Serv: is this Child Protective Services, and what kind of disturbance does it record?
> 6. AOA INSPECTION: is AOA the air operations area of the airport?
> 7. INSPECTION PRIM GATE: is "Prim" primary?
>
> For ten more I do not know what the call type records:
>
> 8. SAPD Call - Emerg
> 9. SAPD Call - NonEmerg
> 10. Crime Plan - Proactive
> 11. Move to Another Location
> 12. C-Ordinance Viol: what does the "C" stand for?
> 13. ALARMS DOTL
> 14. ALARMS FORCED
> 15. Austin-Pot Threat Life/Prop
> 16. Austin-Threat to Life
> 17. SAFD CALLTAKER ACA
>
> Any reading I have not confirmed is shown exactly as the City writes it. If there is a data dictionary for the file's call types, a pointer to it would answer all of this at once.
>
> One more question, about the two files together: zip codes 78023, 78073, 78109 and 78112 each have about 150 to 580 calls a month in Calls for Service and no offense in SAPD Offenses. Are offenses there recorded under another zip code, or under "Out of Jurisdiction"?
>
> Thank you,
> Chris Zoller
> SA Zips
> contact@sazips.com

**The city's answer.** The city's Integrated Community Safety Office answered the note on December 21, 2026, in a message from its IT data analytics manager to the project's address. This record names the office and not the person: the repository is public, and the answer is the office's. The office says there is no data dictionary for the problem types yet, that it is compiling one, and that it is still working on the kinds it is unsure of.

| In the note | The city's name | The city's answer | What the site does |
| --- | --- | --- | --- |
| 1, 2 | Accident Major Officer, Accident Minor Officer | "Yes, officer-involved crash." | Confirmed: "Major crash involving an officer", "Minor crash involving an officer" |
| 3 | Holdup Alarm Res In Progress | "Res" is residential: "Yes" | Confirmed: "Home holdup alarm in progress" |
| 4 | Officer EMS In Trouble in Pro | "Officer/EMS would be any officer or EMS person regardless of jurisdiction." | Confirmed: "Officer or EMS in trouble in progress". The note had read "EMS" as an ambulance crew, and the city says any EMS person. The name says "officer or EMS" and no more, so it stands |
| 5 | Disturbance Child Protect Serv | Child Protective Services: "Yes, any general disturbance." | Confirmed: "Disturbance, Child Protective Services" |
| 6 | AOA INSPECTION | The air operations area of the airport: "Yes" | Confirmed: "Air operations area inspection" |
| 7 | INSPECTION PRIM GATE | "Prim" is primary: "Yes" | Confirmed: "Primary gate inspection" |
| 8, 9 | SAPD Call - Emerg, SAPD Call - NonEmerg | "Generic Emergency Call", "Generic Non-Emergency Call" | The names stay: "SAPD emergency call", "SAPD non-emergency call" |
| 10 | Crime Plan - Proactive | "Crime Plan Activity" | The name stays: "Crime plan, proactive" |
| 11 | Move to Another Location | "When an officer moves to another location." | The name stays: "Move to another location" |
| 12 | C-Ordinance Viol | The "C" is "Class C Misdemeanor" | A new name: "Class C ordinance violation", where the site said "C-ordinance violation" |
| 13 | ALARMS DOTL | "Unsure" | Stays as the city writes it |
| 14 | ALARMS FORCED | "Alarm Forced Entry indication." | A new name: "Forced entry alarm", where the site showed the city's own |
| 15, 16 | Austin-Pot Threat Life/Prop, Austin-Threat to Life | "An Austin call type, in our data by mistake" | Stay as the city writes them |
| 17 | SAFD CALLTAKER ACA | "Unsure, Fire Department Type" | Stays as the city writes it |

- **All seven readings are confirmed as the site words them,** and each is in use again in both languages: `sentences.UNCONFIRMED` is empty. The list stays in the code for the next reading that is not confirmed. The seven hold 1,892 calls in the 12 months to November 2026: 1,059 home holdup alarms in progress, 411 Child Protective Services disturbances, 232 minor and 97 major crashes involving an officer, 73 air operations area inspections, 19 calls for an officer or EMS in trouble and one primary gate inspection.
- **One pull request restores the seven together.** The rule says a name is restored "by a pull request of its own". Asked whether that meant one for each name, the owner approved one for the seven on December 22, 2026: a pull request of its own is one that is not mixed with other work. This one changes nothing else on the site.
- **What it changes on the site.** Every edition of both sites was built from the pull of December 7, 2026 and set beside the site as published, file by file. In each language 1,919 pages change, with the copy as text and the data file beside each: 1,914 of the 2,074 briefs, whose lists of kinds of call hold one of the seven; four receipts, all 78216's, for its calls in October 2026 and for its air operations area inspections in September, October and November 2026; and the methods page, which lists 149 names where it listed 142. Fifty-six of the pages are in November 2026's edition, the same 56 that went to the city's label at launch. On every line that changed only a name differs, and the figures are the same. No address moves: a kind's receipt is at the city's name for the kind. No file is added or taken away, and the sitemap is the same. A sentence reads as it did before launch: "78216 had 33 air operations area inspection calls in November." Nothing runs past its box at 320, 360 or 390 px in November's 94 pages or on the methods page, in either language.
- **The methods page's mockup lists the 149 again.** "Air operations area inspection" is back among its first eight rows of kinds of call, the line under them says "Show all 149 kinds", and the continued board is 23 px taller. The built page from the pinned tables differs from the mockup by the one line it did before.
- **Held by tests.** 1,320 in all, five more than before. The seven are pinned as the city confirmed them, in both languages, so another wording fails a test. What a name does while it is not confirmed is still held, by taking the seven out again inside the tests. Broken 12 ways in a scratch copy, the change is noticed by a test each time.
- **No word of the Spanish is new.** The seven Spanish names were approved and read back on December 5, 2026 and stayed on file. No text was sent to be read again.
- **Four of the five tidy names stay as they are.** "Generic emergency call", "crime plan activity" and "when an officer moves to another location" say no more than the names in use do.
- **Two names are new on the answer, in a pull request of their own,** by the owner's choice of December 22, 2026: "Class C ordinance violation" for "C-Ordinance Viol", and "Forced entry alarm" for "ALARMS FORCED". The two kinds hold 60 calls and 2 calls on file. The "C" had been checked twice with no answer found ("Plain names").
- **Their Spanish** is "Infracción de ordenanza de clase C" and "Alarma de entrada forzada", read back before it was his to approve (Spanish, "Two names from the city's answer").
- **What the two change on the site.** Every edition of both sites was built again and set beside the site as published with the seven names back, file by file. In each language 255 pages change, with the copy as text and the data file beside each: 254 briefs, in 18 zips and all 34 editions, and the methods page, which lists 150 names where it listed 149. Of the briefs, 230 said "C-ordinance violation" and 27 showed "ALARMS FORCED", three of them both. Ten are in November 2026's edition. Each kind is a row in a brief's list of kinds of call, in no sentence and on no receipt, so no reading changes. On every changed line only a name differs. A data file still gives the city's own name beside the plain one. No address moves, no file is added or taken away, and the sitemap is the same. Nothing runs past its box at 320, 360 or 390 px in November's 94 pages or on the methods page, in either language.
- **The seven were on the site first.** The rebuild that followed their pull request published in 26 minutes on December 23, 2026, and all 6,314 pages of the two live sites were then the built pages, byte for byte.
- **Held by tests for the two.** 1,324 in all, four more. Each name is pinned in both languages, as a label and as a count, and the old name is held to being nowhere on file. Broken nine ways in a scratch copy, the change is noticed by a test each time.
- **Four kinds stay in the city's words.** The city is unsure of two, "ALARMS DOTL" and "SAFD CALLTAKER ACA", and two are Austin's call types, in San Antonio's file by mistake. They are in the city's file, so they are counted and judged like every other kind: 5, 2, 2 and 1 calls on file, each too few to judge. The rule sets no kind aside by hand.
- **The four zips.** The note asked why 78023, 78073, 78109 and 78112 have calls on file and no offense. The city says they are zip codes for Helotes, Von Ormy, Converse and Elmendorf, that calls there are outside its jurisdiction, that it may take the call for service, and that the offense is "probably" taken by that city's own agency and would not be in San Antonio's data.
- **A zip with only calls gets no page,** by the owner's choice of December 22, 2026, on that answer (Open questions, "Which zips get a brief?"). San Antonio police take some of the calls in those places and other agencies take the rest, so a page of San Antonio's calls there would be a part of each place's calls and would read as all of them. The zip box's answer for such a zip stays as it is: it says a brief needs both files, and nothing of why one is empty.
- **What the answer leaves open.** By area, 17% to 28% of each of the four zips is inside San Antonio. The answer does not say where an offense that San Antonio police take in that part is recorded. Nothing on the site depends on it.
- **The reply is the owner's to send,** from the project's address. Two drafts were written for him on December 22, 2026: one that thanks the office, and one that also asks that last question.

## About, contact and corrections

The site names its maker, takes mail through a project address, and treats corrections as a public record. Being useful comes first; standing as public work under the maker's name comes second. The site is not monetized.

About page:

- The maker's name, Chris Zoller, with one line on who he is by trade and why he built the site. The name is plain words there. In every other page's credit it opens the About page. Until December 3, 2026 it linked to zoller.ai, and the owner took that link off: that site is a landing page with nothing on it about this one. No page links a site of his own, and the project's address is the one way to reach him.
- A plain statement that the site is independent and non-commercial, with no ads and nothing for sale.
- Links to the open code and the methods page.
- No employer named. Everything runs on personal accounts.
- A short credit in the footer of every page.

Contact:

- One project address on sazips.com: contact@sazips.com, chosen by the owner on November 28, 2026. It is a plain address for the site, not one in a person's name.
- It is a mailbox of its own, in a mail account that holds nothing but this project, so a reply comes from contact@sazips.com and shows no other address. Mail from it carries the name SA Zips. The owner set it up on November 30, 2026, and mail to it and from it works. An earlier plan here forwarded the address to an inbox already in use. A forwarded address can receive and cannot send, so a reply would have shown that inbox's address.
- No personal email address, phone number or street address anywhere on the site.

Feedback and requests, decided November 25, 2026:

- The site asks for them in two places only: one line on the About page, and one sentence in the last answer on the FAQ page. Both point to the project address. There is no form, no account and no third-party widget.
- The same line says what will not be added, because those will be the common requests: rankings of zip codes, street addresses, and maps of single incidents.
- A first draft, on the About page under the address: "Ideas for making this more useful are welcome. Three things will not be added: rankings of zip codes, street addresses, and maps of single incidents." On the FAQ page: "Ideas for making the site more useful are welcome at the address on the About page."
- Errors still go through "Report a problem" on a receipt, which carries the zip, month and claim.
- Any promise about replies stays modest, as with corrections.

Corrections:

- A "Report a problem" link on every receipt, pre-filled with the zip, month and claim.
- Two cases, stated on the page. If the site's math is wrong, it is fixed and logged. If the city's data is wrong, the reader is pointed to the city.
- Reader-reported fixes go in the same public corrections log as the revision notes.
- Any promise about response time stays modest. This is a personal project.

## FAQ

The site has one FAQ page, linked from the footer of every page. Decided November 24, 2026. Its headline is "What people ask about SA Zips." and gives no count, so the list can grow; it starts with the eight questions below. The answers are a first draft. The page was built on November 28, 2026: "The questions page", under How it runs, says what the build fills in and what the answers say that the site does not do yet.

- Each answer is short, two or three sentences where the answer allows, and links to the methods page, the About page or a receipt for depth, so nothing is explained twice. Answers 4, 5 and 8 run to four, five and six, and the owner kept them on November 29, 2026.
- The answers live in the strings file, so they exist in both languages and in the plain-text copy.
- Counts and dates inside an answer are filled in by the build, never typed by hand.
1. **Is this an official city or police site?** No. SA Zips is independent and is not affiliated with the City of San Antonio or the San Antonio Police Department. It is a non-commercial project by Chris Zoller, built on data the city publishes.
2. **Where does the data come from?** From two files the San Antonio Police Department publishes on Open Data SA, the city's open data site: Calls for Service and Offenses. The city licenses them for reuse with credit. Map shapes come from the U.S. Census Bureau and the city.
3. **How often is it updated, and can numbers change?** Once a month, after the city adds the month that just ended. Every page gives the day its records were pulled. The city can change any month at any time, and when a figure the site has published changes, the corrections log records it.
4. **What do "usual range" and "unusually high" mean?** A zip's usual range is the lowest and highest count from its own past year. A zip is unusually high or unusually low when it is outside that range two months running, by a wide margin both times. One month outside is called above or below its usual range and is not flagged, because about eight zips land there every month by chance. The methods page has the exact rule.
5. **Why does my zip say "too few to judge", or show only part of the zip?** Every zip where San Antonio police have recorded offenses has a brief, except 6 that have no area on the Census's maps. Those are in the list of every zip. Where a zip averages fewer than 30 offenses a month, its crime figures are marked too few to judge, because luck alone swings a small count a long way. Such a zip is called out only when a change is more than luck could explain. Many zips also reach into other cities, such as Castle Hills or Alamo Heights, which have their own police. Only the San Antonio part is counted, and each brief's map shows what is left out.
6. **Which zip is safest?** SA Zips does not rank zips and never calls one safe or dangerous. Counts depend on how many people live, work and visit in a zip and on how much police activity there is, so zips cannot be compared fairly with each other. Each zip is compared only with its own past.
7. **How can I check a number myself?** Every number that is unusually high or low has a "How we know" link. It opens a receipt with the months behind the number, what was counted, and a link to the same records on the city's site. For the rest, each zip's page has buttons that open the month's records at the city.
8. **Where can I get more detail, report an error or suggest something?** The methods page explains every rule, and the city's [Police Response Dashboard](https://www.sa.gov/Directory/Departments/SAPD/Transparency-Open-Data/Police-Response-Dashboard) is built on the same files. To report an error, use the "Report a problem" link on any receipt. A mistake in the site's math is fixed and logged, and for a mistake in the city's data the page points you to the city. Ideas for making the site more useful are welcome at the address on the About page. This site cannot take crime reports, so contact San Antonio police for that.

## Phases

The first version covers offenses and calls for zips and the city. Everything else waits.

| Phase | What is in it |
| --- | --- |
| Now | Settle the open questions. Validate the rules over history. Run the daily watch on the city's files, started November 25, 2026. Build the rules engine, done the same day. Start archiving the 311 file monthly |
| Version 1 | Launched December 10, 2026 ("The road to Version 1", "Launch day"). Offenses and calls. Zips and the city. Front page, zip brief, receipts, month picker, methods page, FAQ, permanent addresses, a data file and text copy of every page. Built in English and Spanish; Spanish goes live once its strings pass the check set out under Spanish, labeled as a translation |
| Quiet period | Wait for two of the city's monthly refreshes before sharing widely, to see whether flags survive the city's revisions. Two is the owner's choice of December 9, 2026 ("The road to Version 1"); this row had said two or three monthly cycles |
| Version 1.1 | Service areas, build-your-own groups, compare, per-resident rates |
| Version 2 | Fire and EMS tab, 311 tab, arrest counts |
| Later | Email alert, share images, named sides of town |

First readers come from low-key channels: a post in r/sanantonio, per-zip links that preview well, the owner's own neighborhood, and a request to list the site on the city portal's showcase.

### The road to Version 1

Written November 29, 2026, with the owner: what is left, in the order the pieces depend on each other. The monthly job comes first because the quiet period runs on the calendar. It cannot start until the job publishes an edition, so each month without the job puts sharing back a month.

| Step | What is in it | Why here |
| --- | --- | --- |
| 1. One command builds a month | One script fetches every table an edition needs and saves the dated snapshot. Maps for the zips still without one, once "which zips get a brief" is settled. Then every month the rule can judge is built with it: 33, from February 2024 through October 2026. The command was built on November 29, 2026 and builds them. The maps wait on which zips get a brief | Building an edition is several scripts run by hand today. Running every past month through one command is its test, and it gives the site its history |
| 2. The job runs on its own | When the daily watch reports a new month, GitHub Actions builds the edition and opens a pull request. It compares against the last snapshot and notes each published figure that changed: the comparison was built on November 29, 2026 (How it runs, "Comparing two pulls"). Cloudflare serves the site at sazips.com, published when the owner merges. Built in parts: the bucket that keeps each snapshot and a job started by hand, on November 30, 2026; and on December 1 the evening job that proposes a month in a pull request once the watch's record shows it whole, and the rebuild that follows a merge (How it runs, "The bucket", "The job started by hand" and "The month's edition"). Until launch a merge uploads a preview. The check that works each flag out again from the city's service was built on December 1 too ("Each flag, worked out again"). The first month went through it on December 7, 2026: November 2026, proposed by the job and merged by the owner ("The first real month"). The merge uploaded a preview, as every merge does until launch | The quiet period starts with the first edition published this way. That is November 2026's: an edition that went to a preview counts as published, by the owner's choice of December 9, 2026, so the quiet period began on December 7 ("The quiet period waits for two refreshes", below) |
| 3. The missing pages | About and the list of every zip, both built December 1, 2026, and the corrections log, built December 2 (How it runs, "The About page", "The list of every zip" and "The corrections log"); receipts for a brief's flags, built December 2, 2026: a zip's calls and each kind of call (How it runs, "Which claims get a receipt"); and the button on every brief that opens the month's calls at the city, a receipt for the whole city when its own total is flagged, answer 7 in the owner's words, and the two methods entries in his words ("The methods page"), all built December 3; and what the zip box says of a zip with no brief, built December 4 ("The zip box, for a zip with no brief") | Alongside the quiet period. The corrections log's first entry came with the first monthly proposal, on December 7, 2026 |
| 4. Copies | A text copy for every page and a data file for every page that states a reading, then Spanish. Every page has had its text copy since December 3, 2026 (How it runs, "The copies as text"), and every brief, receipt, front page and list of every zip its data file ("The data file beside a brief" and the section after it). Every copy as text says how to cite its page, and the index for agents is written, since the same day ("How to cite a page, and the index for agents"). The site's four other pages state no reading, and the owner left the data file off them on December 4, 2026. Spanish is left, and it is a site of its own at es.sazips.com, by the owner's choice of the same day (Spanish, "A site of its own"). Its glossary and its plain names are written and approved. Its sentences are written and approved, in four parts: the front page, the brief, the receipts and the site's own pages (Spanish, "The site's sentences in Spanish"). The line that says a page is a translation is written and approved too (Spanish, "The line that says a page is a translation"). Left is the build of the Spanish site, which goes in steps: the builder takes a language since December 5, 2026, and since December 6 it draws the line that says a page is a translation and sets each site with its own cut of the two pictures that have words in them, and the one command and the three jobs build both sites in one run and upload both as previews. Left is launch (Spanish, "Building the Spanish site") | Once the pages stop changing, so each is done once |
| 5. Launch checks | Every answer on the questions page is true of the site. The owner makes the repository public, and the link to the code is turned on (`build.CODE`) and drawn on the About and methods mockups in place of "[link to come]". The city's replies are in, or a reading it has not confirmed goes back to the city's wording: the launch does not wait for them, by the owner's choice of December 8, 2026. The 988 question is settled, which it was on December 8, 2026 (How it runs, "The lifeline's line"). A link pasted into a message shows its card, picture and all, which cannot be seen until sazips.com serves the site (How it runs, "The card a shared link shows"). Then share, through the channels above. The launch pull request, prepared on December 9, 2026, does the parts of this that are code ("The launch", below) | Last |

The owner's along the way: sending the note to the city; which zips get a brief; the 988 question; and pointing es.sazips.com at the Spanish site once it is built, which he does on launch day with sazips.com (below). The Cloudflare account, its storage, the domain's records and the mailbox for contact@sazips.com were the owner's too, and he set them up on November 30, 2026. The About page is small and can be built at any point. Per-resident rates and the named sides of town stay in later versions.

**The two addresses are pointed on launch day, last,** by the owner's choice of December 9, 2026. Two ways were set before him: then, or ahead of launch.

- **What it is.** At Cloudflare each project takes its address as a custom domain: `sazips-es` takes es.sazips.com and `sazips` takes sazips.com. It is the owner's, in his account, as the domain's other records were. The domain's name servers are Cloudflare's, as looked up that day, so Cloudflare writes the record itself when an address is added. By Cloudflare's own account, read that day, it attaches a bare address such as sazips.com only when the domain is in the same account as the project.
- **The order that day.** The launch's rebuild publishes both sites, each told sazips.com and es.sazips.com. Both are checked at the host's own addresses, sazips.pages.dev and sazips-es.pages.dev. Then he adds es.sazips.com, and then sazips.com: the Spanish one first, as with every upload, so that an English page's link to it opens a page from the start.
- **Why last.** Neither address answers today: sazips.com has no record of where it is served, and es.sazips.com does not exist. Pointed last, each goes from no answer to the whole site. Pointed ahead, each would lead to a project with nothing published until launch.
- **Why not ahead.** It would save one step on the day. But an address that is pointed serves whatever is uploaded to the branch it serves, at once. The upload script refuses that branch and a test holds it to that. While the addresses do not answer, a slip there would reach only the host's own address, which nobody has been given.
- **Between the rebuild and the pointing,** the pages at the host's own addresses name sazips.com and es.sazips.com, which do not answer yet, so an Español link there opens nothing. Nobody is sent to those addresses, and it lasts as long as the check does.

**The launch.** The pull request that launches the site was prepared on December 9, 2026, at the owner's word, and merging it is the launch. Nothing is at the site's own addresses until it is merged.

- **The rebuild publishes.** `.github/workflows/publish.yml` uploads each site to the branch its project's own address serves, which is what its domain shows, and tells each site's pages the other's address, sazips.com and es.sazips.com. Publishing is a step of its own in the upload script, `--publish`. The script takes it only from GitHub's run on `main`: a run started by hand on another branch, a run for a pull request and a person at a keyboard are each refused before Cloudflare is asked anything. The job's own first step refuses another branch too, which saves the half hour of building. No other job has the step, and a preview still cannot take the published branch's name: tests hold both.
- **Search engines may list the published site,** at its own domain. A preview carries a header that asks them not to, and by Cloudflare's own account, read that day, Cloudflare adds the same to every preview's address. The published site keeps the header for the addresses at the host that serve the same pages, sazips.pages.dev and sazips-es.pages.dev and each upload's own, so that a page is listed once. The quiet period holds back sharing, and being found by a search is not sharing. Whether the whole site should ask not to be listed until the quiet period ends was put to the owner with the pull request, twice, and he merged it as proposed.
- **The link to the code is on.** `build.CODE` is the repository's address, and the About page and the methods page draw "The code" in each language, as their mockups do. The owner makes the repository public before he merges, so that the link opens. It is the one link on the site that leaves it for anywhere but the city.
- **The seven unconfirmed readings are out of use** (Trust and corrections, "The launch does not wait for the answer"): the site shows the city's own name for each of those kinds of call, in both languages. They came back on the city's answer of December 21, 2026.
- **The order of the day.** The owner makes the repository public. He merges the pull request, and the merge starts the rebuild, which publishes both sites in about half an hour, the Spanish one first. Both are checked at the host's own addresses. He points es.sazips.com and then sazips.com ("The two addresses are pointed on launch day, last", above). He sends the note to the city. Then the last launch check: a link pasted into a message shows its card.
- **What stays as it is.** The job started by hand and the monthly proposal upload previews and cannot publish. A month still reaches the site by the proposal's pull request: merging it changes the published record, and the rebuild publishes. So does a merged change to what the site is built from, within about half an hour ("The month's edition").
- **Not set up: www.sazips.com.** Only the two addresses are pointed. Whether www sends a reader on to sazips.com is the owner's to set at Cloudflare, and nothing on the site links it. He set it up on launch day ("Launch day", below).
- **What was checked before it was proposed.** November 2026's edition was built in both languages as the rebuild will build it, each site told the other's address: every page's language link names sazips.com or es.sazips.com, the link to the code is on the About and methods pages of both, and nothing runs past its box at 320, 360 and 390 px. The built About page matches its mockup in every word and every pixel. The upload script is run for real against a stand-in for Cloudflare's tool: published, a site goes to the branch `main` of its own project, with the header for the host's addresses and none for every address. Twenty more tests, 1,294 in all. Broken 40 ways in a scratch copy, the list of names out of use, the link to the code, the two mockups, the upload script and the three jobs are each noticed by a test.

**Launch day: December 10, 2026.** Times are San Antonio's.

- **The repository went public** at about 5:40 pm, by the owner, and he set its description, its website and its topics.
- **He gave the word and the launch pull request was merged at 5:49 pm,** after a check that the repository was public. The merge started the rebuild, which published both sites in 31 minutes, the Spanish one first.
- **At the host's own addresses,** sazips.pages.dev and sazips-es.pages.dev: both front pages showed November 2026, and each site's link to the other named sazips.com or es.sazips.com. "The code" was on the About and methods pages in both languages, and the repository opened. The brief for 78216 showed "AOA INSPECTION", and the methods page offered 142 kinds. The index for agents, a data file, a copy as text, the corrections log, the oldest edition and the not-found page all answered. Both addresses sent the header that asks search engines not to list them.
- **He pointed es.sazips.com and then sazips.com** at about 6:30 pm. es.sazips.com answered at once. sazips.com answered with Cloudflare's own error for about a minute while it was made active, and then with the site.
- **At the site's own addresses:** both sites open and each links to the same page on the other. Neither sends the header that asks not to be listed, and the host's addresses still do, so the rule in the upload script works as written. Plain http is sent on to https, and a wrong address gets the not-found page with its 404. A brief's card gives its title, its line and the picture, and the picture at sazips.com is the repository's own file, byte for byte, at 1200 by 630. What a messaging app draws from them cannot be seen from the workspace: the owner pastes a link to see it.
- **www.sazips.com sends a reader on to sazips.com,** set up by the owner that evening at Cloudflare, as Cloudflare's guide for Pages has it: a bulk redirect list of one entry, a rule that uses it, and a record for `www` that Cloudflare answers itself. A link to a page, what follows a question mark and plain http are all carried over. It is Cloudflare's setting and no file of the site's: nothing in the repository makes it, and nothing on the site links it.
- **The note went to the city** at about 6:45 pm, sent by the owner through the office's contact form, with the project's address for the reply. The form's receipt number is 9. It is the note as it stands under Trust and corrections: it opens "I have just launched SA Zips" and gives each of the 17 call types a number of its own.
- **He answered the city's survey about Open Data SA** later that evening. The survey is the City's own, about its open data website, and closes December 18, 2026. He asked for four things, each of which this site has had to work around: a date on each file that says what day its records run through; a dated log of the changes the city makes to past months; a data dictionary for the call types, in English and Spanish; and how an offense is given its zip, with what "Out of Jurisdiction" holds. It is his answer as a user of the data, sent by him, and nothing on the site depends on it.

**Cloudflare was rewriting pages, and the owner switched that off at about 9:35 pm.** Found the same evening, when the live pages were compared with the built ones after the sitemap was published.

- **What it did.** Cloudflare's Email Address Obfuscation is on for a new domain. At the two domains it replaced every link to the project's address with a link to an address of Cloudflare's own, put "[email protected]" where the address is shown, and added a script of Cloudflare's to the page.
- **Where.** Every page that holds the project's address: the About page and all 1,010 receipts in English, 1,011 pages, and every one of the 3,157 Spanish pages, because the line that says a page is a translation holds the link that starts a letter. A page's copy as text was not touched, nor was anything at the host's own addresses.
- **What a reader got.** With scripts on, Cloudflare's script put the link back whole, a letter's subject and body too: tried here with the live pages and that script served from one machine. With scripts off, and for a program that reads the page, the address read "[email protected]" and its link opened a page of Cloudflare's that says the address cannot be reached.
- **Why it mattered.** The site's one script is its own, and a page is what the build wrote. Neither held at the two domains from the evening they were pointed there, about three hours.
- **Why the launch checks missed it.** They compared a first page and a brief with the built ones, and neither holds the project's address in English.
- **The fix was a setting, not a file.** The owner switched Email Address Obfuscation off for the domain, under Security, Settings, in Cloudflare's dashboard. No rebuild was needed.
- **Checked after.** Every page of both live sites was compared with the built page: all 6,314 are the same, byte for byte.
- **From here on,** after any change at Cloudflare, compare a live page that holds the project's address with the built one. The About page will do.

**The repository's settings, as the owner set them on launch day.** They are GitHub's and not in any file, so they are written here.

- **`main` changes only by a pull request,** by a ruleset: a pull request with no approval asked, since he works alone, no force push and no deletion. Nobody is let past it.
- **No test is required to pass before a merge, on purpose.** The monthly proposal's pull request is opened by a job, and GitHub starts no job for a pull request another job opened: November's, pull request 90, had no check at all. A required check would stop every month's edition from being merged. The tests still run on every pull request a person opens and on every change to `main`.
- **`watch-data` and `read-back` cannot be force-pushed or deleted,** by a second ruleset. They hold the daily record and Google's readings, and the jobs add to them by plain pushes. The owner's first try named both branches in one pattern, which matched neither: each is a pattern of its own.
- **A pull request from someone's copy of the repository waits for the owner before any job runs,** by the setting under Actions, as he set it. It cannot be read from the workspace. Such a pull request is given no secret either way.
- **Jobs may open pull requests.** That setting under Actions stays on: the monthly proposal needs it.
- **Issues stay on,** because the jobs tell the owner things through issues. Wikis and Projects are off. A merged pull request's branch is deleted by GitHub.
- **One option was on that nobody chose:** in the ruleset for `main`, an extra approval for changes GitHub calls unattributed. It did not stop the launch's merge. If a merge is refused for it, that is where to look.

**What the quiet period is for, and what a replay cannot show.** The site can go live as soon as step 2 is done: the quiet period only holds back sharing it widely. It tests one thing, whether a flag the site publishes still holds after the city revises the month. Replaying past months tests the build, and step 1 does that. It cannot test revisions, because only today's copy of the city's files exists: nobody kept what they said three months ago. The daily watch has kept that record since November 25, 2026. In its first four days no count moved in either file. The calls file was last changed on November 4 and the offenses file is stamped November 1 inside, so the city seems to refresh both early in the month. The first evidence comes when November is posted: whether October and the months before it change with it. Two or three such refreshes are what the quiet period waits for, and how many is the owner's call once the first one is in. He made it on December 9, 2026: two (below).

**The first refresh.** The city posted November's offenses on December 3, 2026, and the daily watch recorded what moved with them in the months already on file: 82 counts in 48 zips, 73 of them down and 9 up, 131 fewer offenses in all. Half were October's, 41 zips and 97 fewer offenses, and the rest reach back to April 2023. The largest was ten: 78201 in October, from 336 to 326. Every edition was judged again from the watch's counts of December 2 and of December 3. Of the 33 editions' readings, two move:

- **January 2026, 78250: from below its usual range to unusually low.** Its January count did not change. Its December 2025 count went from 165 to 164, and the rule's line for well below that zip's average is 164.04. At 165 December was outside its range and short of that line. At 164 it is past it, which makes two months running. One record, a year old, adds a flag to January's edition.
- **October 2026, 78229: from inside its usual range to below it,** at 304 against a usual 308 to 343, down from 311. Not a flag.

October's three flags hold, 78216, 78235 and 78240, each with a count one to three lower, and the city's total goes from 10,593 to 10,496 and stays inside its usual range. No flag the site has shown stops being one. The calls file had not been refreshed by December 4. It was on December 7: November's 74 counts, and no change to any earlier month. The site's pages keep the counts of their pull until the next pull is merged, and the corrections log lists the change then, 78250's new flag first. It did on December 7, when the owner merged the November edition (How it runs, "The first real month"). Since December 7, 2026 the daily job works this out each day and tells the owner (How it runs, "A published reading that would change"). How many such refreshes the quiet period waits for was still the owner's call, and he made it two days later.

**The quiet period waits for two refreshes,** by the owner's choice of December 9, 2026. Three ways were set before him: two, three, or the one already in. He chose two.

- **The first is the one above,** of December 3 to 7, 2026. No flag the site had shown stopped being one.
- **The second is the next one,** when the city posts December's records. Going by the two months on record that is in the first days of January 2027: the offenses came on December 3, and the calls on November 4 and December 7. It is in when the daily watch's record holds December 2026 whole in both files, which is also when the job proposes December's edition.
- **It is the first to test an edition the monthly job proposed.** November's two flags, 78205 unusually high and 78230 unusually low, have been through no refresh. On December 8 the daily check found no count changed since the pull of December 7, and no reading changed in any of the 34 editions.
- **An edition that went to a preview counts as published.** November's went the whole way (How it runs, "The first real month"): proposed by the job, its flags worked out again from the city's service, and merged by the owner on December 7. What the quiet period tests is the published record, and the daily check judges that record wherever the site is served. So the quiet period began on December 7, 2026, and does not start again at launch.
- **What it asks is what it asked:** whether a flag in any edition the site has stops being one. A flag gained, as 78250's was for January 2026, or a reading that moves and is no flag, goes in the corrections log and holds nothing back.
- **No new check is built for it.** The daily check tells the owner when a published reading would change, flags first (How it runs, "A published reading that would change"), and the proposal for December's edition carries the comparison with the published pull: every reading that differs, flags first ("Comparing two pulls" and "The month's edition").
- **If a flag is lost,** nothing is shared until the owner has seen it and said what follows.
- **Why not three.** A third refresh would put sharing back to February for little more. Once the site is shared, the same daily check and the corrections log deal with whatever the city changes.
- **Why not the one already in.** It came before the monthly job had proposed a month, and November's two flags were not on the site yet.
- **It holds back sharing and nothing else.** The launch does not wait for it. Sharing is through the low-key channels named under Phases.
- **It does not settle how long months keep moving** after the city posts them. That open question stays open, to be decided after two or three monthly cycles, as it says.

## Open questions

Five questions are still open, and the twenty-eight ticked ones are settled. Of the four older ones, the first three change what the site says and the last changes how it is built. Two came with the plain names on November 28, 2026, and the second of them, the 988 line, was settled on December 8. Three came with the first full run of the one command on November 29, and all three were settled the same day.

- [x] What does the "NOR" disposition mean exactly? Settled November 25, 2026: No Official Report. No official report is taken and the call is resolved another way, with brief notes and an "N-code" kept in the system. That is the definition in a 2021 UTSA study of SAPD calls [presented to the city](https://www.sanantonio.gov/Portals/47/Files/UTSA-Presentation-2021-04.pdf?ver=2021-05-06-121630-063), found by the owner. SAPD's [Procedure 402](https://www.sa.gov/files/assets/main/sapd/policy-and-procedures/402differentialpoliceresponse.pdf), in effect since December 1, 2024, describes the same thing without the name: an officer clears a call with an N-code in place of a written report, and a criminal offense still needs a written report. The site's reading, "no report", stands. It is still one of the definitions to confirm with the city before launch.
- [x] Is the flag test right: outside the 12-month range and two standard deviations away? Settled November 24, 2026: count per day and require two months running. The test is recorded under Rules and definitions.
- [x] What is the minimum count for flagging a category? Settled November 25, 2026: 30 a month in that zip, the same line as for everything else. The test is recorded under Rules and definitions. Changed November 26, 2026: under that line a category is no longer left unjudged. It is called out when its change is more than luck could explain.
- [x] How does the citywide check change zip flags when the whole city moves? Settled November 25, 2026: it does not. The front page says once that the city is outside its usual range, and every zip is still judged against its own past. The test is recorded under Rules and definitions.
- [x] One definition of usual range. The 78213 brief mockup uses a 10th-to-90th percentile band for calls, while receipts use lowest to highest. Pick one.
- [ ] Per-resident rates: how to estimate the population SAPD serves in the 30 partly covered zips, and what to do with zips that have few residents, like downtown?
- [ ] How long do months keep moving after the city posts them? Only a record of the city's revisions can show it. The daily watch has kept one since November 25, 2026. If changes stop after a month or two, the site can say so, with the numbers. Decide after two or three monthly cycles.
- [x] Which zips get a brief? Settled in part on November 29, 2026: every zip with offenses on file that the Census draws a shape for, 61 of the 67. Nine maps were drawn that day, for 78234, 78236, 78243, 78255, 78260, 78261, 78263, 78264 and 78266, and on the front page a row for a zip with no brief is not a link. The first full run of the one command had found two such rows: 78255 in July 2024 and 78264 in June 2025, each judged on reported crime in that one month. The Census draws no shape for the other six with offenses, so they get no brief, and since December 8, 2026 the questions page says so and how many ("The questions page"). Still open: the twelve zips that appear only in calls. Four have 150 to 570 calls a month and no offenses on file, and three are in cities far from San Antonio. A brief needs both files, so one for them would be a new kind of page. One of the four, 78109, borders 78239: its name on that brief's map is a link only if it gets a brief. Since December 4, 2026 the front page's zip box tells a reader who types one of the twelve that police have calls on file there and no offenses reported, and that a brief needs both (How it runs, "The zip box, for a zip with no brief"). That says what the site does today and settles nothing here. Measured on December 9, 2026, from the daily watch's counts and the shapes the maps are drawn from: the four are 78023, 78073, 78109 and 78112, with 155 to 579 calls a month over the 12 months to November 2026, and 17% to 28% of each one's area is inside San Antonio. That is about what 78239 has, at 19%, and it has a brief. A fifth, 78154, has about 100 calls a month and almost none of its area in the city. The other seven average about ten calls a month or fewer. Why the four have no offense on file is not known. Of three ways set before him that day, a calls-only page for the four before launch, never a page, or neither yet, the owner chose the last: the launch goes without a page for them, the note he is holding for the city asks why they have calls and no offense (Trust and corrections, the note as drafted), and whether they get a page waits on the answer. **Settled December 22, 2026.** The city answered on December 21: the four are zip codes for Helotes, Von Ormy, Converse and Elmendorf, San Antonio police may take a call there, and an offense there is probably taken by that city's own agency and is not in San Antonio's data. On that answer the owner chose that a zip with only calls gets no page. San Antonio's calls there are a part of each place's calls, and a page of them would read as all of them. The zip box's answer stays as it is (Trust and corrections, "The city's answer").
- [x] Which kinds of call does "What people call about, and how it ends" list? Settled November 26, 2026: every kind with 50 calls in the 12 months, most calls first, with the smaller kinds added together in a last row. A phone shows the first eight and opens the rest on a tap. Kinds officers mostly start are listed apart. The mockups had shown eight, chosen by hand.
- [x] Does a brief show waits by hour when only some hours have 100 timed calls? Settled November 26, 2026: yes. Every hour with enough timed calls is on the chart and the others are marked as too few. Enough is 50, tested the same day. 78239 has 20 such hours, and its mockup now shows them.
- [x] Which kinds of call does "Is this month unusual?" judge? Settled November 26, 2026: every kind the city defines. A kind at 30 calls a month is judged by the rule as it stood. A smaller kind is judged by the same rule plus the chance check, so it is called out only when its change is more than luck could explain. No kinds are grouped by hand. The 78213 mockup had judged seven groups. Both brief mockups now list every kind, in the four parts set out under Rules and definitions. The section has since been headed "Police calls" on every brief.
- [x] Does a month with flags also list the zips that are no longer unusual? Settled November 25, 2026: yes, every month. October 2026 has one, 78217, and its mockup now lists it under "No longer unusual". Found by the sentence templates.
- [ ] Which zip lists define West Side, South Side and the other named sides?
- [x] Which kinds of call does a brief's opening name when more than three stood out? Settled November 27, 2026: a kind that is unusually high or low first, then the furthest out of the rest, three in all. It had named the three furthest from their usual range, and in October 2026 that left a kind that was unusually low out of two openings, each of which named three kinds that were only one month outside: animal related in 78201 (15 calls) and welfare check in 78212 (144). Found by building all 52 briefs that day; the test over 33 months is under "Which kinds an opening names".
- [x] Is "stood out" the word for a kind of call one month outside its usual range? Settled November 28, 2026: no. A brief says the kind was outside its usual range, the site's own term, and no more. 46 of the 52 openings for October 2026 said a kind stood out, and 42 of the 144 kinds they counted were within 3 calls of their range: 78209's 231 disturbance calls against a usual 234 to 296. Found November 27; the test is under "Stood out".
- [x] Is a zip's change from the same month last year a percent when that month had under 30? Settled November 28, 2026: no. From under 30 the brief gives that month's count, as a type of offense does, and does not set the city's change beside it. A judged zip had given the percent whatever the earlier month held: 78235's brief showed "Up 242%", 82 offenses against 24, and 78252's opening said "up 20%", 30 against 25. Found November 27; the test is under "A percent from under 30".
- [x] Should every brief lay out its section on calls by month the same way? Settled November 26, 2026: yes. Every brief heads it "Police calls", like "Reported crime" before it, and gives the month's count, its usual range and the change from last year over the chart, as the 78239 mockup did. The 78213 mockup had headed it "Is this month unusual?" and left the totals to the five sentences above; it was changed to match. Found when one page was built for both.
- [x] Are the summary sentences templated or model-written? Settled November 25, 2026: templated. No model writes a sentence when the site is built. The first draft of the templates is recorded under How it runs.
- [x] Name and domain: SA Zips and sazips.com. Settled November 25, 2026: the owner has registered sazips.com.
- [x] Language, site generator, host and map library. Settled November 25, 2026: Python with Jinja2 templates, GitHub Actions, Cloudflare, and no map library. Recorded under How it runs.
- [x] Mockup fixes: the 78213 summary does not mention crime, and its "Lowest in 2 years" label disagrees with the flag rule, which calls that month normal.
- [x] Spanish: offer the site in Spanish as well as English? Templated sentences would make it cheap, but the wording needs a fluent reviewer.
- [x] Agent access: publish a data file and a plain-text copy beside every page, each carrying the same caveats, so AI agents can read and quote the site correctly? Yes. Since December 4, 2026 the data file is for every page that states a reading: four pages that state none have the text copy alone.
- [x] Who reviews the Spanish wording before it goes live? Settled November 25, 2026: no fluent reviewer is available. An AI model writes the strings, Google Translate turns them back into English as an independent check, and the Spanish pages are labeled as a translation that invites corrections.
- [x] Does the postmark sit in the masthead, with the month of the edition in its middle? Settled November 25, 2026: yes on the front page, and the plain cut sits beside the name in every other page's top strip.
- [x] Should "too few to judge" be decided per measure? 78239 averages 25 offenses a month but 295 calls, with 2,326 timed calls in the last 12 months. The page-level rule hides its waits and call outcomes.
- [x] What do the 17 names that wait on SAPD mean? Seven are readings of a short form and ten have no reading at all: the table is under "Plain names". Ask SAPD before launch. A reading still unconfirmed then goes back to the city's wording. The launch does not wait for the answer, by the owner's choice of December 8, 2026: the note goes to the city, and a name is restored when the city confirms it ("Trust and corrections"). **Answered December 21, 2026.** The city confirmed all seven readings, which are in use again, said what the "C" and "ALARMS FORCED" are, which get new names in a pull request of their own, and said two kinds are Austin's, in its file by mistake. It is unsure of two, "ALARMS DOTL" and "SAFD CALLTAKER ACA", which stay in its words until it knows ("The city's answer").
- [x] Does a brief that names suicide calls carry the 988 line? 78245's opening for October 2026 says "20 calls about a suicide in progress". Raised with the plain names and left for the owner. Settled December 8, 2026: every page that gives a count of suicide calls carries one fixed line, under the kinds of call, in the same words everywhere: "If you or someone you know is in crisis, call or text 988, the Suicide & Crisis Lifeline, at any hour. It is free." Not only a brief whose opening names such calls: 57 of the 61 briefs list a kind of suicide call with its count (How it runs, "The lifeline's line").
- [x] Where does the site's history start? Settled November 29, 2026: in February 2024, the first month the rule can judge. The city's files start in January 2023 and the rule needs 13 months behind a month, so the 13 months before February 2024 have no edition. They are counted in the usual ranges and the charts of the editions after them. This spec had said "any month from January 2023", and the first full run of the one command could not build those months (How it runs, "The one command"). The other choices were pages for them that judge nothing, which would need new words for a month that cannot be judged, and a start in December 2024, the first month with two full years behind it, which would drop ten months whose flags are sound.
- [x] What does a brief say when the city's files do not reach back 24 months? Settled November 29, 2026: it drops the promise and nothing else. In the editions for February to November 2024, two lines on each of the 520 briefs leaned on the 12 months before the last 12. The offenses by type were headed "Count, and change from the 12 months before" and showed no change, and their text copy said "with the 12 months before in brackets" and had none. There the list is now headed "Count." and the text copy says "Offenses by type over the last 12 months:" and no more. The row "Calls, 12 months" keeps "no record", which is true as it stands. The other choices were a sentence saying why, a row left out, and no change. Found by the first full run of the one command.
- [x] What does a brief say for the smallest zips? Settled November 29, 2026: all nine keep their brief, and two lines changed. 78261 and 78263 are 0.44% and 0.15% inside San Antonio, and their briefs had said "about 1% of the zip's area", the least that sentence gave. Under half a percent they now say "Less than 1% of the zip's area is inside San Antonio". And in 7 of its 33 briefs 78263 had no offenses in any month of its usual range, so the opening said "inside this zip's usual range of 0 to 0" and the figure "Usual range 0 to 0". They say "This zip usually has none, but counts this small swing too much to judge" and "Usually none". The other choice was no brief for a zip under half a percent inside the city, which would have left two zips with offenses on file off the site.
- [x] The methods page: what did it raise that was the owner's to settle? Settled November 28 and 29, 2026, one question at a time: its dates line, how its examples are picked and worded in every month, two figures, one definition, and what waits for later. Each is under "The methods page".
- [x] The questions page: what did it raise that was the owner's to settle? Settled November 28 and 29, 2026: its dates line, its link in a month with no flagged zip, how long an answer runs, and its copies, which wait. Each is under "The questions page", with the list of what its answers say that the site does not do yet.

## Worked example: October 2026

The build should reproduce these figures, which came from the city's files as of November 24, 2026. The rules engine's tests do so for every figure here that the rule produces, from a table of counts pinned on November 25, 2026. The wait and outcome figures for the two zips are tested from the call tables pinned the same day.

Citywide:

- 10,593 offenses in October 2026, against 11,587 in October 2025.
- 109,727 offenses from January through October 2026, matching the city's published total.
- 138,193 calls in October 2026, against 145,521 in October 2025.
- 1,668,505 calls in the 12 months to October 2026, against 1,718,411 in the 12 before: down 3%.
- 131,115 offenses in the same 12 months: 84,971 against property, 30,960 against a person and 15,184 against society, which is 65%, 24% and 12%. Each of the city's 24 types of offense has one class.
- January through October: 133,445 offenses in 2023, 131,048 in 2024, 115,302 in 2025 and 109,727 in 2026, down 18% since 2023.
- Non-emergency wait over the last 12 months: median 17:34, 90th percentile 66:18, from 784,590 timed calls.
- 48 of 51 zips normal and 3 flagged. Nine of the 48 were outside their usual range in October without being flagged. Two of the nine, 78205 and 78223, were outside it in September too, so the page no longer says "in October alone".
- One zip is no longer unusual: 78217 was unusually low in September and is back inside its range of 233 to 303.

Flagged zips, by offenses:

| Zip | Patrol area | September | October | Usual range for October | Flag |
| --- | --- | --- | --- | --- | --- |
| 78235 | South | 62 | 82 | 22 to 62 | High |
| 78216 | North | 387 | 411 | 443 to 583 | Low |
| 78240 | Northwest | 224 | 247 | 269 to 334 | Low |

Zip 78213:

- 171 offenses, 5.5 a day. The usual range is 6.4 to 8.6 a day, which is 197 to 265 for a 31-day month, and October is past the flag line of 5.6. September's 201 was inside its range, so the zip is not flagged. The brief calls it below its usual range.
- 2,041 calls, down 16.8% from October 2025. The usual range for October is 1,993 to 2,453, so it is inside. September's 1,859 was below its range.
- Non-emergency wait over the last 12 months: median 17:22, 90th percentile 67:52, from 14,714 timed calls.
- The same waits in full: three in four within 34:49, and 1,797 of the 14,714 waited more than an hour, about 1 in 8. Of 25,111 non-emergency calls, 6,946 have no arrival recorded and 3,451 were started by an officer. Emergency calls: 107 timed of 141, median 4:18. By hour of the call, 1 pm is the slowest at 55 minutes, and the other hours run 11 to 39. Every hour has at least 260 timed calls.
- How calls ended over the same 12 months: 25,252 calls, 17,095 with no report, 7,344 with a report written, which is 29%, and 813 cancelled. Burglar alarms: 680 calls, 3% with a report.
- The list of kinds: 56 that people start and 5 that officers start have 50 calls, and hold 24,203 calls. The other 60 kinds hold 1,049. The first eight rows are 911 hang-up, disturbance, welfare check, loud music, minor crash, shots fired or heard, suspicious person and family disturbance: 10,299 calls, 41% of the zip's. Most likely to lead to a report: shoplifting, 88%. Least likely: burglar alarm, 3%.
- City non-emergency wait over the same 12 months: median 17:34, 90th percentile 66:18. The brief compares the two and does not rank zips.
- Compared with the city: calls were down 17% from last October, against 5% citywide. Over 12 months they were 25,252 against 28,730 in the 12 before, down 12%, against 3% citywide. The typical wait is 12 seconds under the city's, which the brief calls about the same. Waits rest on 14,821 of the zip's 25,252 calls, 59%.
- By type, with the minimum of 30 a month: theft was 49 against a usual 57 to 100, below its usual range, and assault was 46, inside 43 to 66. Fight calls (19, usual 7 to 13) average 9.3 a month and major crashes (45, usual 17 to 41) average 29.1. Both are small, and luck alone does each about 1 time in 140, so both are too few to judge and carry no label.
- Kinds of call in October: 122 of the zip's 128 kinds have a row. One is outside its usual range: assist the public, 29 against a usual 31 to 57, below. Fourteen are inside. The first eight are disturbance (227, usual 187 to 253), 911 hang-up (211, 179 to 261), welfare check (100, 81 to 116), loud music (92, 51 to 106), minor crash (74, 43 to 92), suspicious person (65, 50 to 77), assault in progress (55, 48 to 65) and theft (54, 41 to 59). Four kinds officers start can be judged, and all are inside: traffic related (144, 129 to 228), on-site activity (132, 88 to 190), patrol-by (41, 27 to 58) and crime plan, high visibility (0, 0 to 159). The other 103 are too few to judge, three of them kinds officers start. The brief's third sentence: "One kind of call was outside its usual range: 29 assist the public calls, below the usual 31 to 57."
- Patrol area: Central and North. 57% of the zip's records in the last 12 months are in Central and 39% in North.
- October's 171 offenses were fewer than in any of the 24 months before it. The next fewest was February 2026, with 181.
- By type over the last 12 months, with the 12 before: theft 848 and 898, down 6%; assault 654 and 629, up 4%; vandalism 299 and 367, down 19%; fraud 190 and 189, up 1%; vehicle theft 172 and 278, down 38%; drugs 126 and 125, up 1%; burglary 109 and 121, down 10%. Twenty types had a report in either year, 2,542 offenses in the last 12 months. Weapon law violations were 16 against 30, the smallest base that takes a percent: down 47%. Homicides were 5 against 1, and the brief gives both counts.
- The split: 1,668 against property, 707 against a person and 167 against society, which is 66%, 28% and 7%.
- January through October: 3,342 in 2023, 3,013 in 2024, 2,271 in 2025 and 2,077 in 2026, down 38% since 2023.

Small numbers, by the chance check:

- 78235, October 2026: thefts were 44 against a usual 9 to 36. Thefts there average 18 a month, and luck alone does that 1 time in 713,685, so theft is above its usual range. Vehicle thefts were 9 against a usual 1 to 7. Luck does that 1 time in 48, so they are too few to judge.
- Whole zips: in the 22 months to October 2026, four zip-months under 30 a month would have been called out, each for one month. 78264 had 18 offenses in June 2025 against a usual 2 to 9. 78241 had 4 in September 2026 against 0 to 1. 78279 had 10 calls in October 2025 against 0 to 5. 78261 had 1 call in September 2026 against 6 to 21.
- October 2026 is unchanged: 51 zips judged, 16 too few to judge, 3 flagged.

A change from under 30:

- 78252, October 2026: 30 offenses, inside the usual 25 to 43, against 25 in October 2025. Its opening says "up from 25 last October", and its second figure is "Last October: 25".
- 78235, October 2026: 82 offenses against 24 in October 2025. It is unusually high, so its opening says nothing of last year, and its second figure is "Last October: 24".
- From February 2024 to October 2026, 15 of the 1,689 briefs whose crime can be judged were set against a month with under 30 offenses, and 16 of the 1,903 whose calls can be judged against a month with under 30 calls. For the 52 zips with a brief when this was first counted, on November 28, the figures were 12 of 1,686 and none.

Zip 78239, where crime is too few to judge:

- 28 offenses in October, inside the usual 17 to 37. The 12 months of that range hold 295 offenses, 24.6 a month, which the brief rounds to 25 and gives as a typical month.
- By type over the last 12 months, with the 12 before: assault 85 and 75, up 13%; theft 66 and 65, up 2%; fraud 41 and 39, up 5%. Vehicle theft was 40 against 28 and vandalism 39 against 29, each under 30 the year before, so the brief gives both counts. Sixteen types, 309 offenses.
- The split: 207 against property, 90 against a person and 12 against society, which is 67%, 29% and 4%.
- January through October: 273 in 2023, 273 in 2024, 218 in 2025 and 264 in 2026, down 3% since 2023.
- Non-emergency wait over the last 12 months: median 21:44, three in four within 43:12, 90th percentile 77:52, from 2,313 timed calls. 364 of them waited more than an hour, about 1 in 6. Emergency calls: 13 timed, too few for a wait.
- How calls ended: 3,511 calls, 2,244 with no report, 1,144 with a report written, which is 33%, and 123 cancelled. 16 kinds that people start and 3 that officers start have 50 calls. The other 83 kinds hold 1,060 calls. Most likely to lead to a report: major crash, 95%. Least likely: burglar alarm, 2%.
- By hour: 20 hours have 50 timed calls. Of those, 1 pm is the slowest at 61 minutes and the others run 14 to 40. The other four, 3 am to 6 am, have 35 to 49 and are marked as too few.
- Compared with the city: calls were down 10% from last October, against 5% citywide. Over 12 months they were 3,511 against 3,102, up 13%, where the city was down 3%. The typical wait is 4 minutes 10 seconds over the city's, which the brief gives as about four minutes longer. Waits rest on 2,326 of 3,511 calls, 66%.
- Kinds of call in October: 104 of the zip's 118 kinds have a row. Fight calls were 7 against a usual 0 to 2. They average 1 a month, and luck alone does that 1 time in 2,566, so they are above their usual range. Disturbance, the one kind at 30 a month, was 25, inside 20 to 41. The other 102 are too few to judge, among them all five kinds officers start, so this brief has no "Started by officers" part. Minor crashes were 11 against a usual 15 to 27. Luck does that 1 time in 58, so they carry no label.

Zip 78216 receipt:

- The 12 months before the pair, September 2025 to August 2026, in offenses a day: 18.8, 16.0, 18.0, 16.4, 14.3, 17.7, 16.9, 16.4, 16.6, 15.4, 15.9, 15.5. The average is 16.5 and the flag line is 14.0.
- September 2026: 387 offenses, 12.9 a day. October 2026: 411 offenses in 379 reports, 13.3 a day. They are the zip's two lowest months since January 2023.
- Theft in October: 147, against a usual 179 to 240. September's 155 was below its usual 174 to 232, and both months clear the flag line, so theft in 78216 is unusually low.
- 78205, the earlier receipt example, had 354 offenses in October against a usual 214 to 311, and 306 in September against a usual 208 to 300. September was not two standard deviations out, so 78205 now reads above its usual range.

A month when the city moved, January 2026:

- 10,409 offenses citywide against a usual 11,022 to 12,093, and December's 10,722 was below its range too. The city is unusually low.
- Five zips are flagged, all unusually low: 78214, 78215, 78221, 78224 and 78237. The other 46 of the 51 count as normal.
- The front page says once that the city is unusually low. The five flags stand as they are.
- Over the 22 months, 13 zip flags came in the five months when the city was outside its range. All 13 were on the city's side.
