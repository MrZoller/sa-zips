"""One-off: three small additions to the mockups, decided November 25, 2026.

    python scripts/one-off/mock_follow_ups.py

- The October front page lists 78217, which was unusually low in September and is back inside its range.
- The About page and the last FAQ answer ask for ideas, and say what will not be added.
- Each brief and the receipt get a print link beside Share.

Run once, from the repository root. The 78217 figures are what `python -m sazips` prints for October 2026.
"""
KICKER = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase"
TEXT_BUTTON = ("display: flex; align-items: center; min-height: 44px; padding: 0; border: 0; background: transparent; cursor: pointer; "
               "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.06em; "
               "text-transform: uppercase; text-decoration: underline; color: #15130F")


def change(name, old, new):
    path = f"design/mockups/{name}.dc.html"
    page = open(path, encoding="utf-8").read()
    assert page.count(old) == 1, (name, page.count(old), old[:60])
    open(path, "w", encoding="utf-8").write(page.replace(old, new))


# ---- The October front page: a zip that is no longer unusual.
zip_code, area, count, low, high = "78217", "North patrol area", 240, 233, 303
at = lambda n: round(n / high * 80, 1)      # the bar's scale: the top of the usual range sits at 80%
row = f'''<div style="display: flex; align-items: center; gap: 10px; {KICKER}; padding-top: 8px"><span>No longer unusual</span><span style="flex: 1; border-top: 1px solid #15130F"></span><span>1</span></div>
<a href="#brief" style="display: flex; flex-direction: column; gap: 10px; padding: 14px 0; text-decoration: none; color: #15130F">
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px"><div style="display: flex; align-items: baseline; gap: 10px"><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 34px; line-height: 1; letter-spacing: -0.01em">{zip_code}</span><span style="font-style: italic; font-size: 15px; color: #4A463D">{area}</span></div><div style="text-align: right"><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 28px; line-height: 1">{count}</span></div></div>
<div aria-hidden="true" style="position: relative; height: 11px"><div style="position: absolute; left: 0; right: 0; top: 5px; border-top: 1px solid #857F71"></div><div style="position: absolute; left: {at(low)}%; width: {round(80 - at(low), 1)}%; top: 3px; height: 5px; background: #15130F"></div><div style="position: absolute; left: calc({at(count)}% - 6px); top: 0; width: 11px; height: 11px; border-radius: 50%; background: #15130F; box-shadow: 0 0 0 2px #F3F0E8"></div></div>
<div style="font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: #4A463D">Usual range {low} to {high}. Unusually low in September, back inside in October.</div>
</a>
'''
caption = '<p style="margin: 0; font-style: italic; font-size: 15px; line-height: 1.4; color: #4A463D">The dark band on each bar is the zip\'s usual range. The mark is October.</p>'
change("AlmanacFront", caption, row + caption)

# ---- About and the last FAQ answer: ask for ideas, and say what will not be added.
change("AlmanacAbout", '''<p style="margin: 0; font-size: 18px; line-height: 1.45">A reply may take a while. This is one person's project.</p>''',
       '''<p style="margin: 0; font-size: 18px; line-height: 1.45">Ideas for making this more useful are welcome. Three things will not be added: rankings of zip codes, street addresses, and maps of single incidents.</p>
<p style="margin: 0; font-size: 18px; line-height: 1.45">A reply may take a while. This is one person's project.</p>''')
change("AlmanacFaq", "<span>Where can I get more detail, or report an error?</span>", "<span>Where can I get more detail, report an error or suggest something?</span>")
change("AlmanacFaq", "for a mistake in the city's data the page points you to the city. This site cannot take crime reports",
       "for a mistake in the city's data the page points you to the city. Ideas for making the site more useful are welcome at the address on the About page. This site cannot take crime reports")

# ---- A print link beside Share.
for name, page, margin in (("AlmanacBrief", "brief", ""), ("AlmanacBriefSmall", "brief", ""), ("AlmanacReceipt", "receipt", " margin: -8px 0;")):
    old_margin = " margin: -8px 0;" if margin else ""
    share = f'<button type="button" style="align-self: flex-start; display: flex; align-items: center; min-height: 44px;{old_margin} padding: 0; border: 0; background: transparent; cursor: pointer; font-family: \'Libre Franklin\', Arial, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; text-decoration: underline; color: #15130F">Share this {page}</button>'
    both = (f'<div style="display: flex; flex-wrap: wrap; gap: 0 22px;{margin}"><button type="button" style="{TEXT_BUTTON}">Share this {page}</button>'
            f'<button type="button" style="{TEXT_BUTTON}">Print this {page}</button></div>')
    change(name, share, both)
print("done")
