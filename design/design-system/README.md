# SA Zips

SA Zips turns San Antonio's public police data into a plain monthly brief for each zip code. The look is called Almanac: a small printed almanac or a newspaper front page, with serif type on warm paper, black rules and one red accent.

This system was built from the Almanac front-page mockup on November 24, 2026. It holds tokens and rules and has no component bundle: screens are written as plain markup using the values here.

## Voice

- Open every screen with a sentence a neighbor would say: "48 of 51 zip codes had a normal October. Three didn't."
- Use plain words: "offenses reported", "usual range", "unusually high", "unusually low". No "anomaly", no "z-score".
- A zip is "unusually high" or "unusually low" only when it is outside its usual range two months running. One month outside is "above" or "below" its usual range. It gets an `ink` marker, never `red` or `navy`.
- Never rank zips, and never call a zip safe or dangerous. Each zip is compared only with its own past.
- A number comes with its comparison: the count first, then the usual range.
- Every claim has a receipt one tap away, labelled "How we know".
- Date every page: "Records through October 31, 2026, as pulled from the city's files on November 24, 2026." Never call a month final or provisional, because the city can change any month at any time. Never write "last updated" on its own, which does not say whether the site or the data is meant.

## Color

One theme, paper. Everything is ink on paper, and color is used only where it carries meaning.

| Token | Use |
| --- | --- |
| `paper` | Page background. |
| `ink` | Text, rules, the usual-range band, and the current month when it is normal. |
| `ink-soft` | Captions and small labels. |
| `red` | Unusually high, only: the round marker and a flagged bar. Never decoration. |
| `red-text` | Red words: the kicker over a headline and link hover. |
| `navy` | Unusually low, only: the square marker and a flagged bar. |
| `bar` | Earlier months in a bar chart, chart axes, a third chart segment. Marks, not text. |
| `hairline` | Dividers between rows, and the sheet's two edges on a wide screen. Decorative. |
| `fill` | Normal zips on the map and the second segment of a split bar, always edged in `ink`. Also the ground outside the sheet on a wide screen. A zip too few to judge is left `paper` inside its `ink` edge, on the map and in its legend. |

- High is a circle and low is a square, so a flag never rests on color alone. A solid `ink` circle means not flagged, and a hollow `ink` ring means too few to judge.
- Text is `ink`, `ink-soft` or `red-text` on `paper`.
- No other colors, tints, gradients or shadows.

## Type

Three open-licensed faces. Mockups load them from Google Fonts. The site should self-host them.

- Display, Fraunces: the masthead, headlines, section headings and every large numeral.
- Body, Newsreader: sentences and italic captions.
- Label, Libre Franklin: capitals labels, kickers, axis labels and buttons.

| Style | Face | Size |
| --- | --- | --- |
| `masthead` | Fraunces 700 | 60px |
| `headline` | Fraunces 600 | 37px |
| `section` | Fraunces 600 | 26px |
| `numeral-lg` | Fraunces 600 | 34px |
| `numeral` | Fraunces 600 | 28px |
| `body` | Newsreader 400 | 18px, line height 1.45 |
| `body-sm` | Newsreader 400 | 16px |
| `caption` | Newsreader italic | 15px |
| `kicker` | Libre Franklin 700, capitals, 0.14em tracking | 11px |
| `label` | Libre Franklin 500 | 12px |

Sentences never go below 16px.

Font link for a mockup:

```html
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&family=Libre+Franklin:wght@500;600;700&display=swap">
```

## Layout

- One column, 480px at most, with `space-page` at the sides on a phone.
- On a screen 720px wide or wider the page is a sheet: `paper`, 562px wide, with a 1px `hairline` edge at each side and 40px between each edge and the column, on a ground of `fill`. The column stays 480px, and nothing inside the sheet changes with the screen's width. A printout has no ground.
- Sections are separated by a 1px `ink` rule and `space-4`. The masthead ends in a 4px double rule.
- Rows are separated by a 1px `hairline`.
- No cards, rounded corners or shadows. A box is a 1px `ink` border, used sparingly: the "How we know" teaser and one note per screen.
- Touch targets are at least 44px tall. The one exception is a zip's name on a locator map where another name sits nearer than that: its tap area stops short of the other name.

## Components

Written as markup. Sizes are in px.

- **Masthead.** On the front page: a strip in `kicker` over a 1px rule, with the month at its left end and the language link at its right, then the dated postmark at 92px beside the name in `masthead` with an italic tagline under it, then the double rule. On every other page the strip starts with the plain postmark at 20px and the name, as the link home.
- **Kicker and headline.** The kicker in `kicker` and `red-text`, the headline in `headline`.
- **Section label.** `kicker` text, a 1px `ink` rule filling the row, then a count.
- **Zip row.** The zip in `numeral-lg`, its patrol area in `caption` and spelled out, as in "Northwest patrol area", the count in `numeral` at the right, the range bar, then "Usual range 443 to 583. September was below its range too." in `label`, then "How we know" in `kicker` style, underlined. A compact form, for zips that are outside their range but not flagged, drops the range bar: the zip at 24px, the count at 22px, and one `label` line led by an `ink` marker.
- **Range bar.** An 11px strip: a 1px `bar` axis, a 5px `ink` band for the usual range, and an 11px marker for this month with a 2px `paper` ring. The marker is a `red` circle when high, a `navy` square when low and an `ink` circle when normal. On the methods page a range bar can carry one more mark, a 1px `ink` tick 27px tall for the flag line, with its name and value in `label` above it.
- **Monthly bars.** Earlier months in `bar` with `space-1` gaps on a 1px `ink` baseline. Bars show counts per day. This month and last month are `ink`, or `red` or `navy` when what the chart counts is unusually high or low: the zip's reported crime on a receipt, and on a brief each chart's own count, reported crime or calls. One month outside its range stays `ink`. Two dashed 1px `ink` lines across the chart mark the usual range, which is drawn from the 12 months before last month.
- **Split bar.** A 12px bar edged in `ink` with up to three segments: `ink`, `fill` and `bar`.
- **Locator map.** On a zip brief, under the masthead. A framed static map, 7 wide by 4 tall: the zip in solid `ink`, any part outside San Antonio hatched in `ink` on `paper` and named, land outside San Antonio elsewhere on the map hatched in `bar`, neighboring zips in `fill` edged in `ink`, highways in `ink-soft` with a `paper` casing, and a boxed inset of the whole city. Names are live text over the image, never drawn into it: the zip in the display face in `paper`, or in `ink` on a `paper` chip when no black part is large enough to hold it; every zip that borders it in the label face, underlined where it links to that zip's brief, on a `paper` chip where it would sit across hatching or has to sit over the zip itself; another city on a `paper` chip, from a twentieth of the zip; highways in small capitals on a `fill` chip, left off where the name has no clear room. Every size on the map is a share of its width, given here for a phone 390px wide, where the picture is 350px: the zip's name at 18px, a bordering zip's at 12px, a city's and a highway's at 10px. On any other width the names grow and shrink with the picture. The caption under it names every other city in the zip. No pan or zoom.
- **Button.** A solid `ink` block with `paper` text in `kicker`, square, 48px tall. One per screen.
- **Zip box.** On the front page, beside the month picker and as tall as it, 44px: the box in `body` with a 1px `ink` edge, and at its right end a solid `ink` button 48px wide with "Go" in `paper` and `kicker`. It is that screen's one solid button. A phone's keypad for digits has no key that sends the box, so the box is never left without its button.
- **Key to the marks.** On a brief, the first thing under "How to read this": one row in `label`, wrapping as it needs, of the four status markers at 11px, each with its words: "Unusually high", "Unusually low", "Not flagged", "Too few to judge". A reader meets the marks before anything explains them, so a page that uses them carries the key.
- **Look further.** On each brief and each receipt, after the content and before the fine print. On a brief it is a section with its heading in the display face at 26px; on a receipt it takes a section label. One sentence in `body`, then three parts split by 1px `hairline` rules: "Who to ask", "The city's own view" and "For an AI assistant". Each part has its name in `label`, a sentence or two at 16px, and its links in `kicker` style, underlined, each 44px tall. The last part ends in the copy button.
- **Copy button.** The outlined form of the button: `paper` with a 1px `ink` edge and `ink` text in `kicker`, square, 48px tall with its edge. It does not count as the screen's one solid button.
- **Share link.** One on each brief and each receipt: a text button in `kicker` style, underlined, 44px tall. It opens the device's share sheet, or copies the link where there is none. No social logos and no third-party scripts.
- **Hour bars.** Typical wait by hour of the call, 24 bars in `bar` on a 1px `ink` baseline, 100px tall at the slowest hour. The slowest hour is `ink`, as the sentence under the chart names it. Never `red`: red means unusually high. An hour with under 50 timed calls has no bar. A key in `label` under the axis reads "No bar: under 50 timed calls", and a line in `caption` under the sentence counts those hours.
- **Outcome rows.** One row for each kind of call: its name in `body` with the count in `label`, the share that led to a report as a `numeral` at the right, and under them a split bar: `ink` for a report, `fill` for no report, `bar` for cancelled.
- **Type rows.** Under "By type, last 12 months" on a brief, one row for each type of offense: its name in `body`, how it changed in `label`, the count as a `numeral`, and under them a 5px `ink` bar on a 1px `bar` axis, as wide as the count is of the largest type's. The change reads "down 6%", or from under 30 the year before, "22 the year before".
- **Year cells.** "January through October, by year": four cells in a row between two `hairline` rules, split by `hairline` rules, each a year in `label` over its count in the display face at 21px.
- **Records button.** The one solid button on a brief, at the end of "Reported crime": "Open these 171 records at the city". The month's calls open from the outlined form, at the end of "Police calls": "Open these 2,041 records at the city".
- **Kind rows.** Under "Police calls" on a brief, one row for each kind of call: its name in `body`, "usual 31 to 57" in `label` and the month's count as a `numeral` at the right. A kind outside its usual range carries the rule's words under its name in `label`, behind its status marker: "Below its usual range" with a solid `ink` circle, "Unusually high" with the `red` circle, "Unusually low" with the `navy` square. A row with no line under its name is inside its range, or sits under the "Too few to judge" heading, which carries the hollow ring. The parts are headed in the display face at 20px: "Outside their usual range", "Inside their usual range", "Started by officers", "Too few to judge". A part with no rows is not shown.
- **Lifeline line.** On a page that lists a kind of suicide call with a count, once, under the kinds of call and above the button that opens them: "If you or someone you know is in crisis, call or text 988, the Suicide & Crisis Lifeline, at any hour. It is free." In `body-sm`, upright, in `ink`. No link, no color, no box and no marker: it is not a figure and not a flag. The same words on every such page.
- **Show all.** A long list shows its first eight rows on a phone. Under them a link in the style of the Share link, "Show all 61 kinds", opens the rest in place. It is a fold, never a cut: the printed page and the text copy hold the whole list, and a line in `caption` under the list says why any row is left out or added into a total. Opened, the list of how calls end goes on to the kinds officers start, under "Started by officers" in the display face at 20px, and ends with one row that adds the smaller kinds together, set off above by a 1px `hairline` rule. With no script the list is shown whole and the link is not.
- **Print link.** Beside the Share link and in the same style: "Print this brief" or "Print this receipt". It opens the browser's print dialog. The two sit in one row with a 22px gap and wrap on a narrow screen.
- **Share image.** The picture a shared link shows, 1200 by 630: the name and month over a 1px rule, the status with its marker, the zip in the display face, the count at the right, then the range bar and its usual range. All on `paper`. Until each page has its own, every link shows one plain picture of the same size: the front page's masthead, with the full cut, the name and the site's line between its two rules, inside the middle square (`design/logo/share.png`, drawn by `scripts/mkshare.py`). The site's line is never wider than the name: a longer one, as the Spanish is, takes two lines of even length in the same letters (`design/logo/es/share.png`).
- **Definition row.** For rules and terms: the term in the display face at 22px, with its status marker in front when it names one, then the meaning in `body`. Rows are split by 1px `hairline` rules. Minor terms take `label` in place of the display face.
- **Name table.** Two columns under `label` headings, split by 1px `hairline` rules: the site's plain word in `body`, then the city's own label in the label face at 13px in `ink-soft`.
- **On a narrow phone.** Every component is drawn 390px wide. On a narrower phone no word runs past the box it sits in. A kind row's figures take a line of their own, at the right, when they cannot share the name's. A receipt's 12 months are three to a row below 390px. The name table's columns are nearer equal below 380px, and a city's label may go to the next line after a slash. On a Spanish page below 380px a wait said in words, "Demasiado pocas", is set at 22px, and the table beside the city gives the zip's column the label's share. Measure a new word before giving it a share of a row: `scripts/check_widths.py` lists what runs over.
- **Log entry.** On the corrections log, newest first under a section label for each month: the date in `label` at the left and the kind (Correction, City revision or Rule change) in `kicker` at the right, both in `ink`, then a headline in the display face at 24px and a line or two in `body`. Kinds are told apart by their words, never by color.
- **Before and after.** Two cells side by side, split by a 1px `hairline`: "Published" and "Now" in `label`, each over a `numeral` and its status with the status marker. For a change in wording, two stacked rows labelled "Before" and "Now".
- **Dates line.** In the footer of the front page and of every brief, above the source credit: "How current this is" in `kicker`, then two sentences in the footer's own text. The first gives the last day the records cover and the day SA Zips pulled them. The second says that a later change by the city goes in the corrections log. On a receipt the first sentence closes the Source paragraph, and the second sits under "Keep in mind". The date is always the site's pull date, never the city's last-modified stamp.
- **Footer links.** At the end of every page: Questions, About, Methods and Corrections in `kicker` style, underlined, each 44px tall, then the credit line in `label`. The maker's name in the credit is a link on a touch target of 44px or more, with the name in the middle. The target stops short of the links above it, so the credit sits one row under them. On the About page the name is plain words.
- **Footer note.** `label` text in `ink-soft` over a 1px `ink` rule.
- **Translation line.** On a page of a translated site only, between the footer links and the credit line: one sentence in the footer's own text, then "Report a problem with the translation", underlined, on a touch target of 44px or more that stops short of the credit line. On a receipt it is in the footer note's text. A printed page keeps the sentence and leaves the link off. An English page has none.

## Iconography

One mark, a postmark. Zip codes come from the mail, and a postmark gives a place and a date, which is what every page is.

- **Full cut.** Two rings, SAN ANTONIO over the top and TEXAS under the bottom in the label face, and SA in the display face in the middle. For 48px and up: the home screen, share images, print.
- **Plain cut.** One ring and SA. For browser tabs and anything under 48px, and beside the name in the top strip of every page but the front page.
- **Dated cut.** The full cut with a month and year in the middle in place of SA, such as OCT over 2026. Only in the front page's masthead, so each month's edition is postmarked. The month is three capitals, the site's short name for it in the page's language: AGO on the Spanish site where the English has AUG.
- Ink on paper, or paper on ink. Never `red` or `navy`.
- Nothing is added to it: no star, no seal, no "official", no "City of". It names a place and nothing more, because the site is independent.
- Keep clear space around it at least as wide as the gap between its two rings.
- It is never used as a status marker.
- Every letter in the files is an outline, so the mark needs no fonts.

Apart from the mark, the only shapes are the circle, the square and the map, plus a small chevron on the month picker. No other icons, no emoji and no illustrations.

## Don't

- Don't add colors or use red for emphasis.
- Don't use pill badges, cards, drop shadows or rounded corners.
- Don't show a count without its usual range.
- Don't rank zips.
- Don't call a month final or provisional. Date it.
- Don't dress the mark up as a seal or a badge.
