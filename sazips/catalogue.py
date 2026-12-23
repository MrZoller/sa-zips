"""Write docs/sentences.md: every sentence the site can say, with when it is used and a real example.

    python -m sazips.catalogue > docs/sentences.md

The examples come from the counts pinned under tests/fixtures, by running the
same code the site will run over every month on record. A sentence with no
example has not been needed yet. A test keeps docs/sentences.md in step with
the strings file.
"""

from __future__ import annotations

import csv
import dataclasses
from pathlib import Path

from . import areas as areas_module
from . import brief, corrections, counts, coverage, edition, kinds, methods, months, outcomes, questions, rules, sentences, starts, waits
from .site import maps

FIXTURES = Path(__file__).parent.parent / "tests" / "fixtures"
COUNTS = FIXTURES / "counts-2026-11-25"
TYPES = FIXTURES / "types-2026-11-25" / "worked-examples.csv"
PULLED = "2026-11-25"
# Revision notes pinned for the catalogue's examples, as the tables are. Never the site's own under published/: a
# monthly proposal adds a note there and does not write this catalogue again, so the two would fall out of step.
REVISIONS = FIXTURES / "revisions"

# Strings that are parts of sentences, not sentences. They are listed at the end.
BLOCKS = ("numbers.", "months.", "hours.", "dates.day", "dates.month", "dates.span", "change.", "city_change.", "fractions.", "things.", "lists.",
          "brief.kinds.item.", "brief.kinds.counted.", "brief.kinds.flagged.", "brief.kinds.rest.", "usual.", "front.map.alt_high", "front.map.alt_low", "areas.", "receipt.text.", "receipt.count.", "receipt.calls.text.", "receipt.calls.count.", "receipt.kind.text.", "receipt.city.text.",
          "names.", "places.", "look.who.saffe", "brief.text.", "data.", "brief.city.seconds.", "brief.city.minutes.", "brief.chart.calls.", "brief.reported.offenses.",
          "brief.types.down", "brief.types.up", "brief.types.level", "brief.types.before", "brief.types.none_before", "brief.map.rest.",
          "card.counted.", "card.reading.", "card.title.city", "card.picture", "front.zip.list", "receipt.types.named.")
REPORTS = FIXTURES / "reports-2026-11-25" / "reports.csv"
CALL_TABLES = FIXTURES / "calls-2026-11-25"
AREAS = FIXTURES / "areas-2026-11-25" / "areas.csv"
FIXED = "ui."    # words that do not change with the figures: labels, headings and the footer

SECTIONS = [
    ("front.headline.", "Front page: the headline"),
    ("front.city.", "Front page: the line on the city"),
    ("front.with_city.", "Front page: when the city itself is outside its range"),
    ("front.row.flagged.", "Front page: a flagged zip"),
    ("front.teaser.", "Front page: the line that leads into a receipt"),
    ("front.row.no_longer.", "Front page: a zip that is no longer unusual"),
    ("front.row.outside.", "Front page: a zip outside its range, not flagged"),
    ("front.row.inside.", "The list of every zip: a zip inside its range"),
    ("front.outside.", "Front page: the note over those zips"),
    ("front.rest.", "Front page: everything else"),
    ("front.zip.", "Front page: the zip box, for a zip with no brief"),
    ("front.map.", "Front page: the map, in words"),
    ("front.bars.", "Front page: the small chart, in words"),
    ("receipt.city.", "Receipt for the whole city: the lines that speak of the city"),
    ("receipt.calls.", "Receipt for a zip's calls: the lines it words for calls"),
    ("receipt.kind.", "Receipt for one kind of call in a zip: the lines it words for a kind"),
    ("receipt.headline.", "Receipt: the claim"),
    ("receipt.last.", "Receipt: last month"),
    ("receipt.chart.", "Receipt: the chart"),
    ("receipt.why.", "Receipt: why it was flagged"),
    ("receipt.types.", "Receipt: what drove it, by type of offense"),
    ("receipt.counted.", "Receipt: what was counted"),
    ("receipt.source.", "Receipt: the source"),
    ("receipt.mind.", "Receipt: keep in mind"),
    ("receipt.report_mail.", "Receipt: the letter that \"Report a problem\" starts"),
    ("corrections.city.", "The corrections log: the entry for a monthly pull"),
    ("receipt.foot.", "Receipt: the foot of the page"),
    ("look.", "Look further, on a brief or a receipt"),
    ("brief.map.", "Brief: the map, in words and under it"),
    ("brief.crime.", "Brief, sentence 1: reported crime"),
    ("brief.calls.", "Brief, sentence 2: police calls"),
    ("brief.kinds.", "Brief, sentence 3: kinds of call"),
    ("brief.wait.", "Brief, sentence 4: the wait"),
    ("brief.outcome.", "Brief, sentence 5: how calls end"),
    ("brief.reported.", "Brief: reported crime by month"),
    ("brief.types.", "Brief: reported crime by type"),
    ("brief.split.", "Brief: how reported crime splits"),
    ("brief.years.", "Brief: reported crime, the year so far"),
    ("brief.records.", "Brief: the records behind the month's count"),
    ("brief.chart.", "Brief: the chart of calls by month"),
    ("brief.over.", "Brief: waits of more than an hour"),
    ("brief.hours.", "Brief: the wait by hour of the call"),
    ("brief.ended.", "Brief: what people call about, and how it ends"),
    ("brief.city.", "Brief: the wait beside the city's"),
    ("brief.read.", "Brief: how to read this"),
    ("small.", "Brief for a zip whose crime is too few to judge"),
    ("methods.", "Methods page: the lines with a figure in them"),
    ("questions.", "Questions page: the answers with a figure or a zip in them"),
    ("dates.", "Every page: the dates line"),
    ("card.title.", "A shared link's preview card: its title"),
]

SIDE = {"high": "unusually high", "low": "unusually low"}
WHEN = {
    "front.headline.all": "No zip is flagged.",
    "front.headline.one": "One zip is flagged.",
    "front.headline.some": "Two or more zips are flagged.",
    "front.city.inside": "The city is inside its usual range.",
    "front.city.above": "The city is above its usual range this month, and not flagged.",
    "front.city.below": "The city is below its usual range this month, and not flagged.",
    "front.city.high": "The city is unusually high.",
    "front.city.low": "The city is unusually low.",
    "front.outside.note": "A month with no flags, over the list of zips outside their range.",
    "front.map.alt_flags": "A month with flags. Read aloud in place of the map.",
    "front.map.alt_quiet": "A month with no flags and two or more zips outside their range.",
    "front.map.alt_quiet_one": "A month with no flags and one zip outside its range.",
    "front.map.alt_quiet_none": "A month with no flags and no zip outside its range.",
    "front.bars.low": "Read aloud in place of the small chart for a zip flagged unusually low.",
    "front.bars.high": "Read aloud in place of the small chart for a zip flagged unusually high.",
    "front.rest.flags.none": "A month with flags, and no other zip outside its range.",
    "front.rest.flags.one": "A month with flags, and one other zip outside its range.",
    "front.rest.flags.some": "A month with flags, and two or more other zips outside their range. They are counted here, not listed.",
    "front.rest.quiet.all": "A month with no flags and no zip outside its range.",
    "front.rest.quiet.other": "A month with no flags. The zips outside their range are listed above this line.",
    "front.teaser.low": "Under a zip flagged unusually low.",
    "front.teaser.high": "Under a zip flagged unusually high.",
    "front.row.flagged.high": "A zip flagged unusually high.",
    "front.row.flagged.low": "A zip flagged unusually low.",
    "front.row.inside.range": "Inside its usual range this month. Only the list of every zip gives such a zip a row.",
    "front.row.outside.above": "Above its range this month, and inside it last month.",
    "front.row.outside.below": "Below its range this month, and inside it last month.",
    "front.row.outside.above_again": "Above its range this month and last, without the margin a flag needs.",
    "front.row.outside.below_again": "Below its range this month and last, without the margin a flag needs.",
    "brief.kinds.none": "No kind of call averages 30 a month in this zip.",
    "brief.kinds.inside_one": "One kind can be judged, and it is inside its range.",
    "brief.kinds.inside_both": "Two kinds can be judged, and both are inside their range.",
    "brief.kinds.inside_all": "Three or more kinds can be judged, and all are inside their range.",
    "brief.kinds.out_one": "One kind is outside its range.",
    "brief.kinds.out_some": "Two or three kinds are outside their range.",
    "brief.kinds.out_many": "More than three kinds are outside their range, and none is unusually high or low. The three furthest from average are named.",
    "brief.kinds.out_flagged": "More than three kinds are outside their range, and three or more of them are unusually high or low. Those are named, three at most.",
    "brief.kinds.out_flagged_rest": "More than three kinds are outside their range, and one or two of them are unusually high or low. Those are named first, then the furthest out of the rest.",
    "brief.wait.typical": "The zip has enough timed calls to give a typical wait.",
    "brief.wait.few": "The zip has too few timed calls.",
    "brief.outcome.no_report": "Most calls ended with no report.",
    "brief.outcome.report": "Most calls ended with a written report.",
    "brief.outcome.cancelled": "Most calls were cancelled.",
    "brief.hours.all": "Every hour of the day has 50 timed calls.",
    "brief.hours.all_flat": "Every hour has 50 timed calls, and every hour but the slowest has the same typical wait.",
    "brief.hours.some": "Three or more hours have 50 timed calls, and some have fewer.",
    "brief.hours.some_flat": "The same, and every hour but the slowest has the same typical wait.",
    "brief.hours.two": "Two hours have 50 timed calls.",
    "brief.hours.one": "One hour has 50 timed calls.",
    "brief.hours.none": "No hour has 50 timed calls.",
    "brief.hours.few.one": "After the sentence above, when one hour has under 50 timed calls.",
    "brief.hours.few.other": "After the sentence above, when two or more hours have under 50 timed calls.",
    "brief.ended.both": "Two or more kinds the public starts have 50 calls, and they do not all lead to a report equally often.",
    "brief.ended.all": "There is no such contrast to draw.",
    "brief.ended.fold.show": "On the button under the first eight rows, when the list has more.",
    "brief.kinds.fold.show": "On the button under the first eight rows of a list of kinds, when the list has more.",
    "brief.ended.smaller.none": "Under the list, when every kind has 50 calls.",
    "brief.ended.smaller.one": "Under the list, when one kind has fewer than 50 calls.",
    "brief.ended.smaller.other": "Under the list, when two or more kinds have fewer than 50 calls.",
    "small.count.none": "No offenses this month.",
    "small.count.one": "One offense this month.",
    "small.count.other": "Two or more offenses this month.",
    "small.range.inside": "The count is inside the zip's usual range.",
    "small.range.above": "The count is above the zip's usual range.",
    "small.range.below": "The count is below the zip's usual range.",
    "small.range.none": "No offense in any of the 12 months of the usual range: \"usually none\", never a range of 0 to 0.",
    "small.swing.more_one": "One more offense than the same month last year.",
    "small.swing.more": "More offenses than the same month last year.",
    "small.swing.fewer_one": "One fewer offense than the same month last year.",
    "small.swing.fewer": "Fewer offenses than the same month last year.",
    "small.swing.same": "The same count as the same month last year.",
    "small.calls.only": "Always, after the lines above.",
    "small.calls.few": "Calls average under 30 a month too.",
    "dates.records": "On every page.",
    "dates.changes": "On every page, after the line above.",
    "dates.today": "Under each button that opens the city's records, on a brief and a receipt, and once at the top of the list of every zip.",
    "front.zip.no_map": "Under the zip box, when the zip typed has an offense on file and no map, so no brief. The last words link the month's list of every zip.",
    "front.zip.calls_only": "Under the zip box, when the zip typed has calls on file and no offense.",
    "front.zip.nothing": "Under the zip box, when the city's files hold nothing for the zip typed.",
    "card.title.brief": "The title of the card a shared link to a brief shows: the zip's reported crime that month.",
    "card.title.receipt": "The title of the card a shared link to a receipt shows: what was flagged. The whole city's names the city.",
    "card.title.front": "The title of the card a shared link to a month's front page shows: the month, then the page's headline.",
}
WHEN.update({
    "receipt.headline.flagged": "At the top of every receipt.",
    "receipt.chart.alt": "Read aloud in place of the chart.",
    "receipt.chart.caption": "Under the chart.",
    "receipt.chart.table": "Over the table of the 12 months.",
    "receipt.types.label": "Over the list of types.",
    "receipt.types.none": "No type of offense averages 30 a month in the zip, and no smaller type is called out.",
    "receipt.types.listed": "Under the list, whenever a type is listed.",
    "receipt.counted.what": "On every receipt.",
    "receipt.counted.per_day": "On every receipt.",
    "receipt.counted.reports": "When the number of police reports behind the month is known.",
    "receipt.source.credit": "On every receipt for reported crime.",
    "receipt.calls.headline.flagged": "A zip's calls are unusually high or low: the claim.",
    "receipt.calls.chart.alt": "What is read aloud in place of the chart.",
    "receipt.calls.chart.caption": "Under the chart.",
    "receipt.calls.chart.table": "Over the table of the 12 months before.",
    "receipt.calls.small.low": "The zip averages under 30 calls a month and its calls are unusually low.",
    "receipt.calls.small.high": "The same, unusually high.",
    "receipt.calls.kinds.label": "Over the list of kinds of call.",
    "receipt.calls.kinds.none": "No kind of call in the zip could be judged.",
    "receipt.calls.kinds.listed": "Under the list, when it has a kind.",
    "receipt.calls.kinds.most.low": "One kind makes up more than half of the gap between this month and the 12-month average, and the zip's calls are unusually low.",
    "receipt.calls.kinds.most.high": "The same, unusually high.",
    "receipt.calls.kinds.most.low_none": "No one kind does, and the calls are unusually low.",
    "receipt.calls.kinds.most.high_none": "No one kind does, and the calls are unusually high.",
    "receipt.calls.kinds.most.officers": "After the kind that makes up most of it, when police mostly start that kind themselves.",
    "receipt.calls.counted.what": "On every receipt for calls.",
    "receipt.calls.counted.officers": "On every receipt for calls.",
    "receipt.calls.source.credit": "On every receipt for calls.",
    "receipt.calls.mind.low": "The zip's calls are unusually low.",
    "receipt.calls.mind.high": "The zip's calls are unusually high.",
    "receipt.kind.headline.range": "A kind of call in a zip is unusually high or low: the claim.",
    "receipt.kind.headline.flat": "The same, where all 12 months of its usual range had the same count.",
    "receipt.kind.headline.none": "The same, where none of the 12 months had a call of the kind.",
    "receipt.kind.last.low.flat": "The month before, unusually low, where its usual range has one number in it. A range of two is said in the receipt's own words.",
    "receipt.kind.last.high.flat": "The same, unusually high.",
    "receipt.kind.last.high.none": "The month before, where there are usually none.",
    "receipt.kind.chart.alt": "What is read aloud in place of the chart.",
    "receipt.kind.chart.alt_none": "The same, where none of the 12 months had a call of the kind.",
    "receipt.kind.chart.caption_none": "Under the chart, where none of the 12 months had a call of the kind. Otherwise the caption is the one for a zip's calls.",
    "receipt.kind.why.lowest": "The two months are the lowest for the kind in the zip since the records begin.",
    "receipt.kind.why.highest": "The two months are the highest for the kind in the zip since the records begin.",
    "receipt.kind.why.first": "The zip's first call of the kind came inside the 14 months the receipt shows.",
    "receipt.kind.why.small.low": "The kind averages under 30 a month in the zip and is unusually low.",
    "receipt.kind.why.small.high": "The same, unusually high.",
    "receipt.kind.counted.what": "On every receipt for a kind of call: it gives the city's own name for the kind.",
    "receipt.kind.counted.officers": "Police mostly start the kind themselves.",
    "receipt.kind.mind.call": "A kind people start.",
    "receipt.kind.mind.low": "A kind people start, unusually low.",
    "receipt.kind.mind.high": "A kind people start, unusually high.",
    "receipt.kind.mind.officers.low": "A kind police mostly start themselves, unusually low.",
    "receipt.kind.mind.officers.high": "A kind police mostly start themselves, unusually high.",
    "corrections.city.headline": "The pull differs from two or more published figures. A figure is one zip's count for one month, of offenses reported or of calls.",
    "corrections.city.headline_one": "It differs from one.",
    "corrections.city.headline_none": "It differs from none.",
    "corrections.city.text": "Two or more figures differ, in three months or fewer. A month is named with its year when the months are not all in the pull's own year.",
    "corrections.city.text_one": "One figure differs.",
    "corrections.city.text_span": "The figures that differ are in more than three months.",
    "corrections.city.text_none": "No figure differs.",
    "corrections.city.others": "Another count differs: under the row that counts them, what they are counts of, for the tables that changed.",
    "corrections.city.verdicts": "Two or more verdicts are not what was published.",
    "corrections.city.verdicts_one": "One verdict is not what was published.",
    "corrections.city.verdict": "Beside each such verdict: the measure and the edition.",
    "corrections.city.data": "The link to the file that lists every count that differs, when there are two or more.",
    "corrections.city.data_one": "The same, for one.",
    "receipt.city.headline": "The city's own total is unusually high or low: the claim. The front page's sentence about the city opens this receipt.",
    "receipt.city.chart_alt": "What is read aloud in place of the chart.",
    "receipt.city.counted": "On every receipt for the whole city.",
    "receipt.city.why.lowest": "The two months are the city's lowest since its records begin.",
    "receipt.city.why.highest": "The two months are the city's highest since its records begin.",
    "receipt.city.report_mail.subject": "The subject of the letter, on the receipt for the whole city.",
    "receipt.city.report_mail.zip": "The letter's first line, on the receipt for the whole city.",
    "receipt.report_mail.subject": "The subject of the letter a receipt's \"Report a problem\" link starts.",
    "receipt.report_mail.zip": "The letter's first line.",
    "receipt.report_mail.month": "Its second.",
    "receipt.report_mail.claim": "Its third: the receipt's own headline.",
    "receipt.report_mail.page": "Its fourth: the receipt's address.",
    "receipt.report_mail.ask": "Its last, after a blank line, for the reader to finish.",
    "receipt.source.open": "On the button that opens the two months' records at the city.",
    "receipt.mind.changes": "On every receipt, last.",
    "receipt.foot.computed": "On every receipt.",
    "look.lead.receipt": "On a receipt.",
    "look.lead.brief": "On a brief.",
    "look.who.one": "The zip's row names one patrol area.",
    "look.who.two": "The zip's row names two patrol areas.",
    "look.who.none": "The zip's patrol area has no page on the city's site to link to.",
    "look.copy.receipt": "On a receipt, over the copy button.",
    "look.copy.brief": "On a brief, over the copy button.",
})
for side, said in SIDE.items():
    opposite, same_way = ("below", "above") if side == "high" else ("above", "below")
    move = "drop" if side == "low" else "rise"
    WHEN.update({
        f"receipt.last.{side}": f"The zip is {said}.",
        f"receipt.why.{side}": f"The zip is {said}.",
        f"receipt.why.{side}est": f"Last month and this month are also the two {side}est on record.",
        f"receipt.why.small.{side}": f"Added when the zip is {said} and averages under 30 offenses a month.",
        f"receipt.mind.{side}": f"The zip is {said}.",
        f"receipt.types.most.{side}": f"The zip is {said}, and one type makes up more than half of the {move} from its 12-month average.",
        f"receipt.types.most.{side}_none": f"The zip is {said}, and no type makes up more than half of the {move}.",
        f"receipt.types.outside.{side}.one": f"One type is {same_way} its own usual range this month.",
        f"receipt.types.outside.{side}.other": f"Two or more types are {same_way} their own usual range this month, or one whose name is a plural.",
        f"receipt.types.before.{side}.it": f"The one type named was {same_way} its range last month too.",
        f"receipt.types.before.{side}.they": f"The same, when that one type's name is a plural, such as drug offenses.",
        f"receipt.types.before.{side}.both": f"Both types named were {same_way} their range last month too.",
        f"receipt.types.before.{side}.all": f"All three or more types named were {same_way} their range last month too.",
        f"receipt.types.before.{side}.one": f"Only one of the types named was {same_way} its range last month too.",
        f"receipt.types.before.{side}.other": f"Some of the types named, two or more, were {same_way} their range last month too.",
        f"receipt.types.against.{side}.one": f"One type is {opposite} its range while the zip is {said}.",
        f"receipt.types.against.{side}.other": f"Two or more types are {opposite} their range while the zip is {said}.",
    })
for side, said in SIDE.items():
    opposite, same_way = ("below", "above") if side == "high" else ("above", "below")
    word = side
    WHEN.update({
        f"front.with_city.{word}.one": f"The city is on the {word} side of its range, and the one flagged zip is {said} too.",
        f"front.with_city.{word}.both": f"The city is on the {word} side of its range, and both flagged zips are {said} too.",
        f"front.with_city.{word}.all": f"The city is on the {word} side of its range, and all three or more flagged zips are {said} too.",
        f"front.with_city.{word}.one_of": f"The city is on the {word} side of its range, and exactly one of several flagged zips is {said} too.",
        f"front.with_city.{word}.some": f"The city is on the {word} side of its range, and two or more of the flagged zips are {said}, not all.",
        f"front.with_city.{word}.none": f"The city is on the {word} side of its range, and no flagged zip is {said}.",
        f"front.row.no_longer.{word}.inside": f"Flagged {said} last month, and inside its range now.",
        f"front.row.no_longer.{word}.{same_way}": f"Flagged {said} last month, and still {same_way} its range, but not flagged.",
        f"front.row.no_longer.{word}.{opposite}": f"Flagged {said} last month, and {opposite} its range now.",
        f"front.row.no_longer.{word}.few": f"Flagged {said} last month, and its yearly average has since fallen under 30 a month.",
    })
for measure, noun in (("crime", "Reported crime"), ("calls", "Police calls")):
    WHEN.update({
        f"brief.{measure}.inside": f"{noun} inside its usual range.",
        f"brief.{measure}.inside_plain": "The same, when the same month a year earlier has nothing to compare with.",
        f"brief.{measure}.below": f"{noun} below its range this month, and inside it last month.",
        f"brief.{measure}.above": f"{noun} above its range this month, and inside it last month.",
        f"brief.{measure}.below_again": f"{noun} below its range this month and last, without the margin a flag needs.",
        f"brief.{measure}.above_again": f"{noun} above its range this month and last, without the margin a flag needs.",
        f"brief.{measure}.low": f"{noun} unusually low.",
        f"brief.{measure}.high": f"{noun} unusually high.",
    })
WHEN["brief.calls.few"] = "Calls average under 30 a month."
for side in ("below", "above"):
    WHEN.update({
        f"brief.calls.{side}_too": f"Police calls {side} their range this month and inside it last month, when sentence 1 has just said the same of reported crime.",
        f"brief.calls.{side}_again_too": f"Police calls {side} their range this month and last, without the margin a flag needs, when sentence 1 has just said the same of reported crime.",
        f"brief.calls.{side}_again_same": f"Police calls {side} their range this month and last, without the margin, when reported crime was outside its range both months on the other side.",
    })
for status, said in (("inside", "inside their usual range"), ("above", "above their usual range"), ("below", "below their usual range"),
                     ("high", "unusually high"), ("low", "unusually low")):
    WHEN[f"small.calls.{status}"] = f"Calls can be judged, and are {said}."


WHEN.update({
    "brief.chart.alt_inside": "Read aloud in place of the chart, when the month is inside the usual range.",
    "brief.chart.alt_above": "Read aloud in place of the chart, when the month is above the usual range.",
    "brief.chart.alt_below": "Read aloud in place of the chart, when the month is below the usual range.",
    "brief.over.none": "No timed non-emergency call waited more than an hour.",
    "brief.over.one_in": "Some did: the share is given as 1 in so many, to the nearest whole number.",
    "brief.over.most": "More than two in three did.",
    "brief.over.rare": "Fewer than 1 in 100 did.",
    "brief.city.equal": "The zip's typical wait and the city's are the same to the second.",
    "brief.city.same_shorter": "The zip's typical wait is shorter than the city's by under a minute.",
    "brief.city.same_longer": "The zip's typical wait is longer than the city's by under a minute.",
    "brief.city.shorter": "The zip's typical wait is shorter by a minute or more. The gap is given to the nearest minute.",
    "brief.city.longer": "The zip's typical wait is longer by a minute or more.",
    "brief.city.few": "The zip has too few timed calls to give a typical wait.",
    "brief.read.waits": "At the foot of a brief, when the zip had any calls in the 12 months.",
    "brief.read.here.crime_kinds": "On a brief whose crime is too few to judge, after what that means. Calls can be judged, and some kinds of call cannot.",
    "brief.read.here.crime": "The same, when no kind of call is listed as too few.",
    "brief.read.here.all_kinds": "Crime and calls are both too few to judge, and so are some kinds of call.",
    "brief.read.here.all": "Crime and calls are both too few to judge, and no kind of call is listed as too few.",
})
for last, last_said in (("inside", "inside the range"), ("above", "above the range"), ("below", "below the range")):
    for this, this_said in (("inside", "inside it"), ("above", "above it"), ("below", "below it")):
        if (last, this) != ("inside", "inside"):
            WHEN[f"brief.chart.pair.{last}_{this}"] = f"Under the chart: last month was {last_said}, and this month is {this_said}."


WHEN.update({
    "brief.reported.alt_inside": "Read aloud in place of the chart, when the month is inside the usual range.",
    "brief.reported.alt_above": "Read aloud in place of the chart, when the month is above the usual range.",
    "brief.reported.alt_below": "Read aloud in place of the chart, when the month is below the usual range.",
    "brief.reported.alt_none": "Read aloud in place of the chart, when no month of the usual range had an offense.",
    "brief.reported.caption": "Under the chart, on every brief whose reported crime is not unusually high or low.",
    "brief.reported.caption_high": "Under the chart, when reported crime is unusually high: its two newest bars are red.",
    "brief.reported.caption_low": "Under the chart, when reported crime is unusually low: its two newest bars are navy.",
    "brief.reported.month.inside": "Under the caption, where crime can be judged: the month is inside its usual range.",
    "brief.reported.month.below": "The month is below its usual range.",
    "brief.reported.month.below_most": "The same, and the month had fewer offenses than each of the 24 months before it.",
    "brief.reported.month.above": "The month is above its usual range.",
    "brief.reported.month.above_most": "The same, and the month had more offenses than each of the 24 months before it.",
    "brief.reported.last.inside": "Next, when this month is outside the range: last month was inside it.",
    "brief.reported.last.below": "Last month was below the range, and this month is not.",
    "brief.reported.last.above": "Last month was above the range, and this month is not.",
    "brief.reported.last.below_too": "Last month was below the range, as this month is.",
    "brief.reported.last.above_too": "Last month was above the range, as this month is.",
    "brief.reported.rule.below": "Last, what the rule makes of it: below its range this month, and not last month.",
    "brief.reported.rule.above": "Above its range this month, and not last month.",
    "brief.reported.rule.below_again": "Below its range this month and last, without the margin a flag needs.",
    "brief.reported.rule.above_again": "Above its range this month and last, without the margin a flag needs.",
    "brief.reported.rule.low": "Unusually low.",
    "brief.reported.rule.high": "Unusually high.",
    "brief.types.show": "On the button under the first eight types, when the list has more.",
    "brief.types.note": "Under the list, when a type had under 30 offenses the year before and so carries that year's count in place of a percent.",
    "brief.split.shares": "Under the list of types, when the zip had 30 offenses in the 12 months.",
    "brief.split.city": "After the sentence above.",
    "brief.years.down": "Under the counts by year: fewer than in the first year on record, which had at least 30.",
    "brief.years.up": "More than in the first year on record.",
    "brief.years.level": "Within half a percent of the first year on record.",
    "brief.years.city.same_down": "After the sentence above: the city is down too.",
    "brief.years.city.same_up": "The city is up too.",
    "brief.years.city.down": "The city is down, and the zip is not.",
    "brief.years.city.up": "The city is up, and the zip is not.",
    "brief.years.city.level": "The city is within half a percent.",
    "brief.records.one": "On the button that opens the month's records at the city, in a month with one offense.",
    "brief.records.other": "The same, in a month with two or more.",
})
WHEN.update({
    "brief.map.alt": "Read aloud in place of the map, when a highway is named on it.",
    "brief.map.alt_no_roads": "The same, when no highway is named on it.",
    "brief.map.inside.whole": "After the map's description, and in the copy as text: no part of the zip is in another city or outside any city.",
    "brief.map.inside.part": "The same, when part of the zip is. Every other city is named, largest first, then land outside any city.",
    "brief.map.inside.least": "The same, when under half a percent of the zip is: \"about 1%\" would overstate it.",
    "brief.map.caption.whole": "Under the map, when all of the zip is inside San Antonio.",
    "brief.map.caption.part": "Under the map, when part of the zip is in another city or outside any city.",
    "brief.map.caption.least": "Under the map, when under half a percent of the zip is inside San Antonio.",
    "brief.read.covers.whole": "The last line at the foot of a brief, when all of the zip is inside San Antonio.",
    "brief.read.covers.city": "Part of the zip is in one other city, and none is outside any city.",
    "brief.read.covers.cities": "Part of the zip is in two or more other cities, and none is outside any city.",
    "brief.read.covers.outside": "Part of the zip is outside any city, and none is in another city.",
    "brief.read.covers.city_outside": "Part of the zip is in one other city, and part is outside any city.",
    "brief.read.covers.cities_outside": "Part of the zip is in two or more other cities, and part is outside any city.",
})

WHEN.update({
    "methods.data.offenses": "Where the numbers come from: the offenses file and how many offenses it holds.",
    "methods.data.calls": "The same for the calls file, in millions.",
    "methods.counted.zip": "What is counted: zip codes only, with the share of calls that list no zip.",
    "methods.judged.outside": "How a month is judged: one month outside the range, and how many zips land there by chance. That is 2 months in 13 of the zips judged.",
    "methods.judged.few": "Too few to judge, with the site's line of 30 and the chance check's 1 in 1,000.",
    "methods.judged.why": "Under \"Why two months\": how often luck alone flags one of the zips judged, 150 divided by their number.",
    "methods.judged.examples": "The heading over the two worked examples, with the month of the newest edition.",
    "methods.judged.one_example": "The same heading in a month that has one example: no flagged zip, or no zip a month outside its range and past its flag line.",
    "methods.judged.percent": "The fine print: a change is a percent only from the site's line of 30, and a zip with no percent is not compared with the city.",
    "methods.judged.front": "The fine print: how many zips the front page counts, and how many things a page calls out.",
    "methods.judged.dates": "The fine print: the first month on file, and the first month that can be judged.",
    "methods.example.line": "On an example's bar: the flag line, two standard deviations from the average on the side the month fell.",
    "methods.example.usual": "On an example's bar: the usual range, per day.",
    "methods.example.both": "Under an example's bar, when its two months sit close together: both in one label.",
    "methods.example.one": "Under an example's bar, when its two months sit apart: one label under each.",
    "methods.example.low": "Under the example of a zip that is unusually low.",
    "methods.example.below": "Under the example of a zip one month below its range and past the flag line, after a month inside it.",
    "methods.example.high": "Under the example of a zip that is unusually high.",
    "methods.example.above": "Under the example of a zip one month above its range and past the flag line, after a month inside it.",
    "methods.waits.left": "Wait times: the calls that cannot be timed, as shares of the city's non-emergency calls over 12 months, and the two minimums.",
    "methods.outcomes.rows": "How calls end: the minimum for a kind to have a row of its own.",
    "methods.notcovered.cities": "What is not covered: how many other cities hold part of a zip judged on reported crime.",
    "methods.notcovered.names": "Those cities, by name.",
    "methods.notcovered.zips": "How many of the zips judged on reported crime include land outside San Antonio.",
    "questions.range": "Answer 4, on what the terms mean: how many zips land outside their range in a month by chance, spelled out.",
    "questions.few": "Answer 5, on too few to judge and on zips that reach into other cities: the site's line of 30, and two of those cities.",
    "questions.few_link": "The link under answer 5: a zip with a brief whose reported crime is too few to judge.",
    "questions.check_link": "The link under answer 7: a zip the month flags, which has a receipt.",
})


def brief_tables() -> brief.Tables:
    """The tables pinned for the two zips with a mocked-up brief."""
    return brief.Tables(
        offenses=counts.load(COUNTS / "offenses.csv"), calls=counts.load(COUNTS / "calls.csv"),
        types=counts.load_types(TYPES, "offenses"), groups=counts.load_groups(FIXTURES / "groups-2026-11-26" / "offense-groups.csv"),
        city_types=counts.load_city_types(FIXTURES / "types-2026-11-25" / "city-offenses.csv"), kinds=counts.load_types(TYPES, "calls"),
        waits=waits.load(CALL_TABLES / "waits.csv"), outcomes=outcomes.load(CALL_TABLES / "outcomes.csv"),
        starts=starts.load(CALL_TABLES / "starts.csv"), city_waits=waits.load_city(CALL_TABLES / "city-waits.csv"),
        coverage=coverage.load())


def is_block(key: str) -> bool:
    return key.startswith(BLOCKS) or key.startswith(FIXED)


def type_series(file: str, zip_code: str, codes: list) -> dict:
    """Monthly counts for one kind of call: the sum of its city codes, from the pinned table."""
    series = {}
    with open(TYPES, newline="") as handle:
        for row in csv.DictReader(handle):
            if (row["file"], row["zip"]) == (file, zip_code) and row["type"] in codes:
                series[row["month"]] = series.get(row["month"], 0) + int(row["count"])
    return series


def brief_inputs(zip_code: str = "78213", month: str = "2026-10") -> dict:
    """What a brief's last three sentences need, from the pinned tables: every kind of call judged, the wait and the outcomes."""
    pinned = {"zip": zip_code, "month": month}
    words = sentences.Words.load("en")
    year = months.span(months.shift(pinned["month"], -11), pinned["month"])
    by_officers = starts.load(CALL_TABLES / "starts.csv").by_officers(year)
    listed = kinds.judge(counts.load_types(TYPES, "calls"), pinned["zip"], pinned["month"], "2023-01", by_officers)
    call_kinds = [(kind.name, kind.verdict) for kind in listed.judged]
    wait = waits.load(CALL_TABLES / "waits.csv").waited(year, [pinned["zip"]]).non_emergency
    endings = outcomes.load(CALL_TABLES / "outcomes.csv").ending(year, [pinned["zip"]]).counted()
    return {"zip": pinned["zip"], "month": pinned["month"], "call_kinds": call_kinds, "kinds": listed, "endings": endings,
            "median_seconds": wait.median, "slowest_seconds": wait.nine_in_ten}


def examples(words: sentences.Words) -> dict:
    """The most recent real use of each sentence: key -> (where, text)."""
    offenses, calls = counts.load(COUNTS / "offenses.csv"), counts.load(COUNTS / "calls.csv")
    found = {}

    def keep(line, where):
        if line is not None:
            found[line.key] = (where, line.text)

    for month in months.span(edition.first_judgeable(offenses), offenses.last):
        crime, called, label = edition.build(offenses, month), edition.build(calls, month), months.name(month)
        for value in sentences.front_page(words, crime).values():
            if isinstance(value, dict):
                for zip_code, line in value.items():
                    keep(line, f"{zip_code}, {label}")
            else:
                keep(value, label)
        keep(sentences.card_front(words, month, sentences.front_page(words, crime)["headline"].text), label)
        # The zip box's three answers, for a zip of each kind: the first with offenses and no map, the first with only
        # calls, and one the city's files hold nothing for.
        mapped = set(maps.load_shapes()["zips"])
        for why, zips in ((sentences.NO_MAP, sorted(set(crime.zips) - mapped)), (sentences.CALLS_ONLY, sorted(set(called.zips) - set(crime.zips) - mapped)),
                          (sentences.NOTHING, ["78148"])):
            if zips:
                keep(sentences.zip_answer(words, why, zips[0]), f"a reader types {zips[0]}, {label}")
        for zip_code, verdict in sorted(crime.zips.items()):   # the list of every zip: its row for a zip inside its range
            if verdict.status == rules.INSIDE:
                keep(sentences.inside_row(words, verdict), f"{zip_code}, {label}")
        first = {zip_code: sentences.measure(words, "crime", crime.zips[zip_code], crime.city) for zip_code in crime.judged}
        for zip_code, line in first.items():
            keep(line, f"{zip_code}, {label}")
        for zip_code, verdict in sorted(called.zips.items()):
            keep(sentences.measure(words, "calls", verdict, called.city, after=first.get(zip_code)), f"{zip_code}, {label}")
        for zip_code in crime.too_few:
            if zip_code in called.zips:
                for line in sentences.small_brief(words, crime.zips[zip_code], called.zips[zip_code]):
                    keep(line, f"{zip_code}, {label}")
    # Receipts, for the flagged zips whose counts by type are pinned, and the block that closes them.
    types, reports, areas = counts.load_types(TYPES, "offenses"), counts.load_reports(REPORTS), areas_module.load(AREAS)
    for month in months.span(edition.first_judgeable(offenses), offenses.last):
        for zip_code in edition.build(offenses, month).flagged:
            mine = [(name, rules.judge(series, month, offenses.first)) for (z, name), series in sorted(types.items()) if z == zip_code]
            if mine:
                verdict = rules.judge(offenses.by_zip[zip_code], month, offenses.first)
                said = sentences.receipt(words, zip_code, verdict, offenses.by_zip[zip_code], offenses.first, mine,
                                         reports.get((zip_code, month)), PULLED)
                letter = sentences.report_mail(words, zip_code, month, said["headline"].text, f"https://sazips.com/{zip_code}/{month}/offenses")
                keep(sentences.card_receipt(words, zip_code, verdict), f"{zip_code}, {months.name(month)}")
                for value in [*said.values(), letter]:
                    for line in value if isinstance(value, list) else [value]:
                        if isinstance(line, sentences.Line):
                            keep(line, f"{zip_code}, {months.name(month)}")
    # The receipt for the whole city, in each month its own total is flagged: the city's offenses by type are pinned.
    by_type = counts.load_city_types(FIXTURES / "types-2026-11-25" / "city-offenses.csv")
    for month in months.span(edition.first_judgeable(offenses), offenses.last):
        verdict = rules.judge(offenses.city, month, offenses.first)
        if verdict.flagged:
            mine = [(name, rules.judge(series, month, offenses.first)) for name, series in sorted(by_type.items())]
            said = sentences.receipt_city(words, verdict, offenses.city, offenses.first, mine, PULLED)
            letter = sentences.report_mail(words, None, month, said["headline"].text, f"https://sazips.com/{month}/offenses")
            for value in [*said.values(), letter]:
                for line in value if isinstance(value, list) else [value]:
                    if isinstance(line, sentences.Line) and (line.key.startswith("receipt.city.") or line.key.startswith("receipt.types.")):
                        keep(line, f"the whole city, {months.name(month)}")
    for zip_code in sorted(areas):
        named = [area for area in areas_module.named(areas[zip_code]) if area != "DOWNTOWN"]
        for page in ("receipt", "brief"):
            for line in sentences.look_further(words, zip_code, named, page).values():
                if isinstance(line, sentences.Line):
                    keep(line, zip_code)
    given = brief_inputs()
    # Sentence 3 over every month on record, for the two zips whose kinds of call are pinned. The kinds officers
    # start are those of the pinned 12 months for every month: no earlier window is pinned.
    kinds_by_month = counts.load_types(TYPES, "calls")
    by_officers = starts.load(CALL_TABLES / "starts.csv").by_officers(months.span(months.shift(given["month"], -11), given["month"]))
    for month in months.span(edition.first_judgeable(offenses), given["month"]):
        for zip_code in ("78213", "78239"):
            listed = kinds.judge(kinds_by_month, zip_code, month, "2023-01", by_officers)
            verdict = rules.judge(calls.by_zip[zip_code], month, calls.first)
            if verdict.flagged:     # the receipt for the zip's calls: every flag gets one
                said = sentences.receipt_calls(words, zip_code, verdict, calls.by_zip[zip_code], calls.first, listed, PULLED)
                for value in said.values():
                    for line in value if isinstance(value, list) else [value]:
                        if isinstance(line, sentences.Line) and line.key.startswith("receipt.calls."):
                            keep(line, f"{zip_code}, {months.name(month)}")
            for kind, officers in [(kind, False) for kind in listed.outside] + [(kind, True) for kind in listed.officers]:
                if kind.verdict.flagged:     # and the receipt for each kind of call the rule flags there
                    said = sentences.receipt_kind(words, zip_code, kind.name, kind.verdict, kinds_by_month[zip_code, kind.name], calls.first, officers, PULLED)
                    for value in said.values():
                        for line in value if isinstance(value, list) else [value]:
                            if isinstance(line, sentences.Line) and line.key.startswith("receipt.kind."):
                                keep(line, f"{zip_code}, {months.name(month)}")
            keep(sentences.kinds(words, [(kind.name, kind.verdict) for kind in listed.judged]), f"{zip_code}, {months.name(month)}")
    where = f"{given['zip']}, {months.name(given['month'])}"
    keep(sentences.kinds(words, given["call_kinds"]), where)
    keep(words.line("brief.kinds.fold.show", count=words.count(len(given["kinds"].inside))), where)
    keep(sentences.wait(words, given["median_seconds"], given["slowest_seconds"]), where)
    keep(sentences.outcome(words, given["endings"]), where)
    year = months.span(months.shift(given["month"], -11), given["month"])
    waited, ended = waits.load(CALL_TABLES / "waits.csv"), outcomes.load(CALL_TABLES / "outcomes.csv")
    by_officers = starts.load(CALL_TABLES / "starts.csv").by_officers(year)
    for zip_code in ("78239", given["zip"]):
        there = f"{zip_code}, the 12 months to {months.name(given['month'])}"
        for line in sentences.hours(words, waited.waited(year, [zip_code]).by_hour):
            keep(line, there)
        listing = outcomes.listing(ended, year, [zip_code], by_officers)
        keep(sentences.ended(words, listing), there)
        for line in sentences.ended_notes(words, listing).values():
            keep(line, there)
    # The chart of calls by month on a brief, for every zip and month on record.
    for month in months.span(edition.first_judgeable(calls), calls.last):
        for zip_code, verdict in sorted(edition.build(calls, month).zips.items()):
            keep(sentences.chart_alt(words, verdict, max(calls.first, months.shift(month, -24))), f"{zip_code}, {months.name(month)}")
            keep(sentences.chart_pair(words, verdict), f"{zip_code}, {months.name(month)}")
    # The chart of offenses by month, and the lines under it, for every zip and month on record. The city stands in
    # for the comparison by year, since only the counts by zip and month are pinned for every zip.
    for month in months.span(edition.first_judgeable(offenses), offenses.last):
        crime = edition.build(offenses, month)
        for zip_code, verdict in sorted(crime.zips.items()):
            where = f"{zip_code}, {months.name(month)}"
            keep(sentences.reported_alt(words, verdict, max(offenses.first, months.shift(month, -24))), where)
            keep(sentences.card_brief(words, zip_code, verdict), where)
            keep(sentences.reported_caption(words, verdict), where)
            keep(sentences.records(words, verdict.this.count), where)
            if verdict.judged:
                for line in sentences.reported_note(words, verdict, brief.extreme(offenses.by_zip[zip_code], month, offenses.first)):
                    keep(line, where)
            for line in sentences.years(words, brief.so_far(offenses.by_zip[zip_code], month, offenses.first),
                                        brief.so_far(offenses.city, month, offenses.first), brief.PERCENT_FROM):
                keep(line, where)
    # The rest of a brief's page, for the two zips whose tables are pinned.
    tables = brief_tables()
    for zip_code in ("78239", given["zip"]):
        b = brief.build(tables, zip_code, given["month"])
        said = sentences.brief_page(words, b)
        measured = f"{zip_code}, as measured on {words.day(b.coverage.measured)}"
        for line in sentences.locator_alt(words, zip_code, b.coverage, sorted(name.text for name in maps.load_locator(zip_code).named("road"))):
            keep(line, measured)
        keep(said["map_caption"], measured)
        for line in [said["over"], said["city"], said["types"]["show"], said["types"]["note"]] + said["split"] + [line for group in said["read"] for line in group]:
            if line is not None and not line.key.startswith(FIXED):
                keep(line, measured if line.key.startswith("brief.read.covers.") else f"{zip_code}, the 12 months to {months.name(given['month'])}")
    # The methods page states its figures from the same tables, and picks its worked examples by rule. October 2026 has a
    # zip that is unusually low and one a month below its range. April 2026 has the other side of each, and March 2026
    # has one example, not two.
    facts = methods.facts(brief_tables(), offenses.last)
    for line in list(sentences.methods(words, facts).values()):
        keep(line, months.name(offenses.last))
    for month in (offenses.last, "2026-04"):
        for example in methods.picked(edition.build(offenses, month)):
            for line in sentences.methods_example(words, example).values():
                keep(line, f"{example.zip_code}, {months.name(month)}")
    flagged, one_month = methods.picked(edition.build(offenses, "2026-03"))
    keep(sentences.methods(words, dataclasses.replace(facts, month="2026-03", flagged=flagged, one_month=one_month))["examples"], "March 2026")
    # The questions page fills its answers from the same tables. The two zips with pinned tables stand for the zips with a brief,
    # and the zips with no brief are counted from the site's own maps.
    for line in sentences.questions(words, questions.facts(brief_tables(), offenses.last, ("78213", "78239"), maps.load_shapes()["zips"])).values():
        keep(line, months.name(offenses.last))
    for line in sentences.dates(words, f"{offenses.last}-{months.days_in(offenses.last):02d}", PULLED):
        keep(line, months.name(offenses.last))
    keep(sentences.today(words, PULLED), months.name(offenses.last))
    # The corrections log: one entry for each revision note pinned beside the tables. The first real one is pinned, the
    # pull of December 7, 2026, which replaced the pull of November 30. A line the log has not had to say of a real pull
    # is listed as not needed yet. Where an example is from is said the same way in every language, as a month's is.
    for entry in reversed(corrections.read(REVISIONS)):
        month, year = months.name(entry.day[:7]).rsplit(" ", 1)
        where = f"the pull of {month} {int(entry.day[8:])}, {year}"
        for line in sentences.correction(words, entry).values():
            keep(line, where)
        for moved in entry.verdicts[:1]:
            keep(sentences.moved_verdict(words, moved), where)
    return found


def render(language: str = "en") -> str:
    words = sentences.Words.load(language)
    found = examples(words)
    keys = [key for key in words.keys() if not is_block(key)]
    used = sum(1 for key in keys if key in found)
    out = [
        "# The site's sentences",
        "",
        "A first draft of every sentence SA Zips fills in from its figures, taken from the mockups. The wording is the owner's to change.",
        "",
        "- The words are in `sazips/strings/en.toml`. `sazips/sentences.py` picks which sentence fits and fills in the figures.",
        "- No model writes a sentence when the site is built, so the same counts always give the same words.",
        "- Each example is real: the code was run over every month on record, from the counts pinned under `tests/fixtures`. "
        "The example shown is the most recent.",
        "- A brief's sentence on kinds of call is run for the two zips whose kinds are pinned, 78213 and 78239. Before October 2026 "
        "it takes the kinds officers start from the 12 months to October 2026, the one window pinned.",
        "- The receipt for a zip's calls, and the one for each flagged kind of call, are run for those two zips as well. Other zips "
        "need sentences of theirs that these two do not: the spec says how often (\"The receipt for a zip's calls\", "
        "\"The receipt for a kind of call\").",
        f"- {used} of the {len(keys)} sentences have been needed so far. The rest are marked \"not needed yet\".",
        "- Counts of zips, kinds and months up to ten are written as words. Counts of records are digits.",
        "- This file is written by `python -m sazips.catalogue`. Change the strings file, not this.",
        "",
    ]
    for prefix, title in SECTIONS:
        section = [key for key in keys if key.startswith(prefix)]
        if not section:
            continue
        out += [f"## {title}", ""]
        for key in section:
            out += [f"**{WHEN[key]}** `{key}`", "", f"> {words.raw(key)}", ""]
            if key in found:
                where, text = found[key]
                out += [f"{where}: {text}", ""]
            else:
                out += ["Not needed yet.", ""]
    out += ["## Building blocks", "", "Parts that the sentences above are filled with.", ""]
    for key in words.keys():
        if is_block(key) and not key.startswith(("numbers.", "months.", "hours.", "names.", FIXED)):
            out.append(f"- `{key}`: {words.raw(key)}")
    fixed = [key for key in words.keys() if key.startswith(FIXED)]
    out += ["", f"- Fixed text: {len(fixed)} labels, headings and footer lines that do not change with the figures. They are under `ui` in the strings file."]
    named = words.raw("names.offenses")
    out += ["- Plain names for the city's offense groups, so far: " + "; ".join(f"{v['label']} for {k}" for k, v in named.items()) + "."]
    called = words.calls()
    out += [f"- Plain names for {len(called)} of the city's kinds of call, so far: " + "; ".join(f"{v['label']} for {k}" for k, v in called.items()) + "."]
    waiting = {city: name for city, name in words.raw("names.calls").items() if city in sentences.UNCONFIRMED}
    if waiting:     # none since December 21, 2026, when the city confirmed the seven that were
        out += [f"- On file and out of use, {len(waiting)} names whose reading SAPD has not confirmed. The site shows the city's own name for each: "
                + "; ".join(f"{k}, not {v['label']}" for k, v in waiting.items()) + "."]
    out += [f"- Numbers as words: {', '.join(words.raw('numbers.words'))}.", f"- Months: {', '.join(words.raw('months.names'))}.",
            f"- Hours: {', '.join(words.raw('hours.names'))}.", ""]
    return "\n".join(out)


if __name__ == "__main__":
    print(render(), end="")
