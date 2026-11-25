"""Render mockup screens at phone width (390px) with the real fonts. Run from the repo root:
    python scripts/render_boards.py AlmanacFront AlmanacBrief ...
Needs: pip install playwright pillow; npm install in scripts/render (fonts); Chrome via CHROME=/path or playwright install chromium."""
import sys, re, os, json
from playwright.sync_api import sync_playwright
from PIL import Image
SRC, OUT = "design/mockups", "render"
os.makedirs(OUT, exist_ok=True)
F = os.path.abspath("scripts/render/node_modules/@fontsource-variable")
FONTS = """
@font-face{font-family:Fraunces;src:url(file://%s/fraunces/files/fraunces-latin-opsz-normal.woff2) format('woff2');font-weight:100 900;font-style:normal}
@font-face{font-family:Newsreader;src:url(file://%s/newsreader/files/newsreader-latin-opsz-normal.woff2) format('woff2');font-weight:200 800;font-style:normal}
@font-face{font-family:Newsreader;src:url(file://%s/newsreader/files/newsreader-latin-opsz-italic.woff2) format('woff2');font-weight:200 800;font-style:italic}
@font-face{font-family:'Libre Franklin';src:url(file://%s/libre-franklin/files/libre-franklin-latin-wght-normal.woff2) format('woff2');font-weight:100 900;font-style:normal}
""" % (F, F, F, F)
BLOBS = {k: "file://" + os.path.abspath("design/mockups/assets/" + v) for k, v in json.load(open("design/mockups/assets/assets.json")).items()}
boards = sys.argv[1:]
W = 390
DIAG = """() => {
  const out = {scrollH: document.documentElement.scrollHeight, scrollW: document.documentElement.scrollWidth, fonts: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.style).filter((v, i, a) => a.indexOf(v) === i), over: [], wraps: []};
  for (const el of document.querySelectorAll('body *')) {
    const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > %d + 0.5 || r.left < -0.5)) out.over.push((el.tagName + ' ' + (el.textContent || '').trim().slice(0, 40) + ' L' + Math.round(r.left) + ' R' + Math.round(r.right)));
  }
  const strip = document.querySelector('header > div'); if (strip) out.strip = Math.round(strip.getBoundingClientRect().height);
  for (const h of document.querySelectorAll('h1, h2, h3')) { const r = h.getBoundingClientRect(); const lh = parseFloat(getComputedStyle(h).lineHeight); out.wraps.push(h.textContent.trim().slice(0, 30) + ': ' + Math.round(r.height / lh) + ' line(s)'); }
  return out;
}""" % W
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox", "--allow-file-access-from-files"])
    for name in boards:
        s = open("%s/%s.dc.html" % (SRC, name), encoding="utf-8").read()
        helmet = re.search(r"<helmet>(.*?)</helmet>", s, re.S).group(1)
        helmet = re.sub(r"<link[^>]*fonts.googleapis[^>]*>", "", helmet)
        body = re.search(r"</helmet>(.*?)</x-dc>", s, re.S).group(1)
        for k, v in BLOBS.items(): body = body.replace(k, v)
        html = "<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><style>%s</style>%s</head><body>%s</body></html>" % (FONTS, helmet, body)
        p = "%s/%s.html" % (OUT, name); open(p, "w", encoding="utf-8").write(html)
        ctx = b.new_context(viewport={"width": W, "height": 844}, device_scale_factor=2)
        page = ctx.new_page(); page.goto("file://" + os.path.abspath(p)); page.evaluate("() => document.fonts.ready"); page.wait_for_timeout(400)
        d = page.evaluate(DIAG)
        page.screenshot(path="%s/%s-full.png" % (OUT, name), full_page=True)
        ctx.close()
        im = Image.open("%s/%s-full.png" % (OUT, name)); colh = 1000 * 2; n = -(-im.height // colh); per = 3; sheets = []
        for si in range(0, n, per):
            cols = list(range(si, min(n, si + per)))
            sheet = Image.new("RGB", (len(cols) * im.width + (len(cols) - 1) * 40, colh), (120, 120, 120))
            for j, c in enumerate(cols): sheet.paste(im.crop((0, c * colh, im.width, min(im.height, (c + 1) * colh))), (j * (im.width + 40), 0))
            sheet = sheet.resize((int(sheet.width * 0.625), int(sheet.height * 0.625)), Image.LANCZOS)
            sp = "%s/%s-sheet%d.png" % (OUT, name, si // per + 1); sheet.save(sp); sheets.append(sp)
        print(name, json.dumps({k: d[k] for k in ("scrollH", "scrollW", "strip", "fonts") if k in d}), "over:", d["over"][:8], "| sheets:", sheets)
        print("   headings:", "; ".join(d["wraps"]))
    b.close()
