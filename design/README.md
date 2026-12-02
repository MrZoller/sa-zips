# Design

Mockups of every screen in the first version, in the Almanac direction: serif type on warm paper, black rules, and one red accent. All figures are real, taken from the city's files as of November 24, 2026, except where a screen says otherwise.

## Screens

Each image is the full page at phone width (390px, shown at 2x).

| Screen | Image | Source file | Notes |
| --- | --- | --- | --- |
| Front page, October 2026 | [front-page.png](screens/front-page.png) | `AlmanacFront.dc.html` | Three zips flagged, and one no longer unusual |
| Front page, July 2026 | [front-page-quiet-month.png](screens/front-page-quiet-month.png) | `AlmanacFrontQuiet.dc.html` | A month with nothing unusual |
| Zip brief, 78213 | [brief-78213.png](screens/brief-78213.png) | `AlmanacBrief.dc.html` | Crime below its usual range for one month. Every type of offense and every kind of call is listed, each long list folded after its first eight rows. Its map names every zip that borders it. The built page matches it whole. It is taller than the 8,000 px the canvas shows of a board, so the canvas shows it as two boards cut from this file, `AlmanacBriefTop.dc.html` and `AlmanacBriefRest.dc.html`: edit this file and run `scripts/continue_board.py` |
| Zip brief, 78239 | [brief-78239-too-few-to-judge.png](screens/brief-78239-too-few-to-judge.png) | `AlmanacBriefSmall.dc.html` | Crime too few to judge; calls judged, with every kind of call listed: one called out by the chance check, one inside its range and 102 too few to judge. Waits are charted for the 20 hours with enough timed calls. Reported crime is listed by type and by year, as on every brief. The built page matches it whole |
| Receipt, 78216 | [receipt-78216.png](screens/receipt-78216.png) | `AlmanacReceipt.dc.html` | Unusually low two months running |
| Methods | [methods.png](screens/methods.png) | `AlmanacMethods.dc.html` | The names table is partial. The canvas shows at most 8,000 px of a board, and this one is close to that |
| Questions | [questions.png](screens/questions.png) | `AlmanacFaq.dc.html` | The first eight questions; the headline gives no count |
| About | [about.png](screens/about.png) | `AlmanacAbout.dc.html` | The code link is a placeholder. Built December 1, 2026 |
| Corrections log | [corrections-log.png](screens/corrections-log.png) | `AlmanacCorrections.dc.html` | Entries are samples; the log starts empty |
| Share card, brief | [share-card-brief.png](screens/share-card-brief.png) | `AlmanacShareBrief.dc.html` | How a shared link previews |
| Share card, receipt | [share-card-receipt.png](screens/share-card-receipt.png) | `AlmanacShareReceipt.dc.html` | How a shared link previews |
| The mark | [mark.png](screens/mark.png) | `AlmanacMark.dc.html` | The postmark: its two cuts, real sizes and rules |
| Logo directions | [logo-directions.png](screens/logo-directions.png) | `AlmanacLogos.dc.html` | The six directions the postmark was chosen from |
| Favicon options | [favicon-options.png](screens/favicon-options.png) | `AlmanacFavicon.dc.html` | An earlier round: the range bar and the letters SA |

Built with no mockup, from pieces these screens have: the not-found page and the list of every zip, which the quiet-month front page links to (the spec, "The not-found page" and "The list of every zip"). Not designed yet: the Compare screen planned for version 1.1.

## The mark

The site's mark is a postmark. Zip codes come from the mail, and a postmark gives a place and a date, which is what every page is. It was chosen on November 25, 2026.

![The postmark, full cut](logo/postmark-tile.svg)

`logo/` holds the files a site needs. Every letter in them is an outline, so they need no fonts.

| File | What it is |
| --- | --- |
| `postmark.svg` | The full cut, ink only, for use on the paper color |
| `postmark-tile.svg` | The full cut on a paper square |
| `postmark-plain.svg` | The plain cut, ink only: one ring and SA |
| `favicon.svg` | The plain cut on a paper square, for browser tabs |
| `favicon.ico`, `favicon-16.png`, `favicon-32.png` | The plain cut for older browsers, at 16, 32 and 48px |
| `apple-touch-icon.png`, `icon-192.png`, `icon-512.png` | The full cut on paper, for a phone's home screen |
| `postmark-2026-10.svg`, `postmark-2026-07.svg` | The dated cut for the two months in the mockups. The build will draw one for each month |

Use the full cut at 48px and up and the plain cut below that. The front page's masthead carries the dated cut, with the month of the edition in the middle, and every other page carries the plain cut beside the name in its top strip. The rules are in the [design system](design-system/README.md#iconography): ink on paper only, nothing added to it, and never a seal or a badge.

To draw the files again:

```
cd scripts/render && npm install && cd ../..
pip install fonttools brotli uharfbuzz playwright pillow
python scripts/mkmark.py scripts/render/node_modules/@fontsource-variable design/logo 2026-10 2026-07
CHROME=/path/to/chrome python scripts/export_mark.py design/logo
```

## Source files

`mockups/` holds the files as they sit on the design canvas where they were drawn.

- **`Almanac*.dc.html`** are the current screens. Each is one artboard: a `<helmet>` block with the fonts and a few styles, then plain HTML with inline styles.
- **`Front.dc.html`, `Main.dc.html`, `Receipt.dc.html`** are the first wireframes. **`StyleA.dc.html`, `StyleB.dc.html`, `StyleC.dc.html`** are the three style directions that were compared; A became Almanac. These six predate the current rules and are kept for the record.
- **`canvas.json`** is the canvas index: which page each artboard is on, and its position and size.
- **`assets/`** holds the map images. On the canvas they are served from `/_blob/<id>` addresses; `assets/assets.json` maps each address to its file here. The mapping for the three oldest maps (the wireframe and styles B and C) is inferred from which screen uses them.

The files reference `./support.js`, which belongs to the canvas and is not included. To see a screen outside the canvas, render it:

```
cd scripts/render && npm install && cd ../..
pip install playwright pillow
CHROME=/path/to/chrome python scripts/render_boards.py AlmanacFront AlmanacBrief
```

That writes a full-page image and a contact sheet for each screen to `render/`.

## Design system

[`design-system/README.md`](design-system/README.md) is the brand book: voice, color, type, layout and components. `design-system/tokens.json` holds the tokens.

The short version:

- **Words lead.** Every screen opens with a sentence headline, and charts back it up.
- **Red means unusually high and nothing else.** Navy means unusually low and nothing else. Everything unflagged is ink.
- **Shape as well as color.** High is a circle, low is a square, unflagged is an ink circle, and too few to judge is a hollow ring.
- **Rules and space, not cards.** No shadows, rounded corners, pill badges or emoji.
- **Phone first.** One column, 480px at most, with touch targets of at least 44px.

Fonts are Fraunces, Newsreader and Libre Franklin, all under the SIL Open Font License.
