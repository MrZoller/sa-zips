"""One-off: bring the receipt mockup's "What drove it" in line with the built page.

    python scripts/one-off/receipt_types.py

The mockup listed four types by hand. The page lists every type that averages
30 or more a month in the zip, which adds drugs, says so in a line, and words
the sentence from the templates. Run once, from the repository root.
"""
path = "design/mockups/AlmanacReceipt.dc.html"
page = open(path, encoding="utf-8").read()


def change(old, new):
    global page
    assert page.count(old) == 1, old[:60]
    page = page.replace(old, new)


ROW = ('<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px; padding: 10px 0; border-bottom: 1px solid #BDB7A8">'
       '<span style="font-size: 18px">%s</span><span style="display: flex; align-items: baseline; gap: 10px">'
       "<span style=\"font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: #4A463D\">usual %s</span>"
       '<span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 24px; line-height: 1; min-width: 44px; text-align: right">%s</span></span></div>')
vandalism = ROW % ("Vandalism", "49 to 71", "42")
change(vandalism, vandalism + "\n" + ROW % ("Drugs", "21 to 54", "23"))
old = ("Most of the drop is theft, and vandalism is down too. Both were below their usual range in September as well. "
       "Assaults went the other way in October, a little above their usual range.</p>")
change(old, "Most of the drop is theft. Theft and vandalism were below their usual range in October. Both were below their usual range in September as well. "
            "Assault went the other way in October, above its usual range.</p>\n"
            '<p style="margin: 0; font-style: italic; font-size: 15px; line-height: 1.4; color: #4A463D">Only types that average 30 or more a month here are listed.</p>')
open(path, "w", encoding="utf-8").write(page)
print("done")
