"""One-off: add the "Look further" block to the receipt and both brief mockups.

    python scripts/one-off/look_further.py

Run once, from the repository root, on mockups that do not have the block yet.
docs/spec.md, under Look further, says what the block holds and what it never holds.
"""
SUBSTATION = "https://www.sa.gov/Directory/Departments/SAPD/About/Substations/"
PAGES = {"Central": "Central", "East": "East", "North": "North", "Northwest": "Northwest-Prue", "South": "South", "West": "West"}
LOOKUP = "https://gis.sanantonio.gov/mycouncilmember/default.html"
DASHBOARD = "https://www.sa.gov/Directory/Departments/SAPD/Transparency-Open-Data/Police-Response-Dashboard"

KICKER = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase"
LABEL = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: #4A463D"
LINK = ("align-self: flex-start; display: flex; align-items: center; min-height: 44px; font-family: 'Libre Franklin', Arial, sans-serif; "
        "font-size: 12px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase")
ROW = "display: flex; flex-direction: column; gap: 4px; padding: 12px 0; border-bottom: 1px solid #BDB7A8"
BODY = "font-size: 16px; line-height: 1.45"
BUTTON = ("display: flex; align-items: center; justify-content: center; min-height: 48px; padding: 0 16px; border: 1px solid #15130F; "
          "background: transparent; color: #15130F; cursor: pointer; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; "
          "font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase")


def link(href, text):
    return f'<a href="{href}" style="{LINK}">{text}</a>'


def rows(zip_code, areas, page):
    if len(areas) == 1:
        where = f"{zip_code}'s records fall mostly in the {areas[0]} patrol area. Its"
    else:
        where = f"{zip_code}'s records fall in the {areas[0]} and {areas[1]} patrol areas. Their"
    who = (f"{where} SAFFE officers are police assigned to particular streets and neighborhoods. "
           "The city's address lookup names your council member and neighborhood association.")
    links = "".join(link(SUBSTATION + PAGES[a], f"SAFFE officers, {a} substation") for a in areas) + link(LOOKUP, "Look up an address at the city")
    return f'''<div style="display: flex; flex-direction: column; border-top: 1px solid #BDB7A8">
<div style="{ROW}"><span style="{LABEL}">Who to ask</span><span style="{BODY}">{who}</span>{links}</div>
<div style="{ROW}"><span style="{LABEL}">The city's own view</span><span style="{BODY}">The city's Police Response Dashboard draws on the same two files, and on arrest reports.</span>{link(DASHBOARD, "Open the city's dashboard")}</div>
<div style="display: flex; flex-direction: column; gap: 8px; padding: 12px 0 0"><span style="{LABEL}">For an AI assistant</span><span style="{BODY}">Copy this {page} as plain text and paste it into any assistant, then ask your own question. The numbers travel with the rule and with what to keep in mind.</span>
<button type="button" style="{BUTTON}">Copy this {page} as text</button>
</div>
</div>'''


def on_receipt(zip_code, areas):
    return f'''<section style="display: flex; flex-direction: column; gap: 12px">
<div style="display: flex; align-items: center; gap: 10px; {KICKER}"><span>Look further</span><span style="flex: 1; border-top: 1px solid #15130F"></span></div>
<p style="margin: 0; font-size: 18px; line-height: 1.45">These figures show what changed. They cannot say why. Here is where to take the question.</p>
{rows(zip_code, areas, "receipt")}
</section>

'''


def on_brief(zip_code, areas):
    return f'''<section style="display: flex; flex-direction: column; gap: 14px; border-top: 1px solid #15130F; padding-top: 14px">
<h2 style="margin: 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 26px; line-height: 1.15; letter-spacing: -0.01em">Look further</h2>
<p style="margin: 0; font-size: 18px; line-height: 1.45">These figures show what was counted. They cannot say why. Here is where to take a question.</p>
{rows(zip_code, areas, "brief")}
</section>

'''


REPORT = '<a href="#report" style="align-self: flex-start; display: flex; align-items: center; min-height: 44px; margin: -10px 0;'
FOOTER = '<footer style="border-top: 1px solid #15130F; padding-top: 12px; display: flex; flex-direction: column; gap: 8px; font-size: 16px; line-height: 1.45; color: #4A463D">'
# The patrol areas are what scripts/patrol_areas.py 2026-10 prints for each zip.
for name, anchor, block in (
    ("AlmanacReceipt", REPORT, on_receipt("78216", ["North"])),
    ("AlmanacBrief", FOOTER, on_brief("78213", ["Central", "North"])),
    ("AlmanacBriefSmall", FOOTER, on_brief("78239", ["North", "East"])),
):
    path = f"design/mockups/{name}.dc.html"
    page = open(path, encoding="utf-8").read()
    assert page.count(anchor) == 1 and "Look further" not in page, name
    open(path, "w", encoding="utf-8").write(page.replace(anchor, block + anchor))
    print("added to", name)
