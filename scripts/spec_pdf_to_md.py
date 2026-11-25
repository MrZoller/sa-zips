"""Turn the exported spec PDF into Markdown. Headings by type size, lists by indent, tables by ruled cells."""
import re, sys
import pdfplumber
src, out = sys.argv[1], sys.argv[2]
pdf = pdfplumber.open(src)
def fmt(words, links):
    """words -> markdown text with **bold** and [links](uri)."""
    parts, cur = [], None
    for w in words:
        cx, cy = (w['x0'] + w['x1']) / 2, (w['top'] + w['bottom']) / 2
        uri = next((h['uri'] for h in links if h['x0'] - 1 <= cx <= h['x1'] + 1 and h['top'] - 1 <= cy <= h['bottom'] + 1), None)
        key = ('Semibold' in w['fontname'], uri)
        if cur is not None and key == cur[0]: cur[1].append(w['text'])
        else: cur = (key, [w['text']]); parts.append(cur)
    s = []
    for (bold, uri), ws in parts:
        t = ' '.join(ws)
        if uri: t = '[%s](%s)' % (t, uri)
        if bold: t = '**%s**' % t
        s.append(t)
    return ' '.join(s)
def lines_of(words):
    words = sorted(words, key=lambda w: (round(w['top']), w['x0'])); lines = []
    for w in words:
        if lines and abs(w['top'] - lines[-1][0]['top']) < 4: lines[-1].append(w)
        else: lines.append([w])
    return [sorted(l, key=lambda w: w['x0']) for l in lines]
def join(a, b):
    if a.endswith('-') and b[:1].islower(): return a + b
    return a + ' ' + b
blocks = []   # (kind, text) or ('table', rows)
for p in pdf.pages:
    links = p.hyperlinks; tables = [t for t in p.find_tables() if max(len(r.cells) for r in t.rows) > 1]
    words = [w for w in p.extract_words(extra_attrs=['fontname', 'size'], keep_blank_chars=False, x_tolerance=1.5) if w['size'] > 7]
    def in_table(w):
        cx, cy = (w['x0'] + w['x1']) / 2, (w['top'] + w['bottom']) / 2
        return any(t.bbox[0] <= cx <= t.bbox[2] and t.bbox[1] <= cy <= t.bbox[3] for t in tables)
    items = []
    for t in tables:
        rows = []
        for r in t.rows:
            cells = []
            for c in r.cells:
                if c is None: cells.append(''); continue
                cw = [w for w in words if c[0] <= (w['x0'] + w['x1']) / 2 <= c[2] and c[1] <= (w['top'] + w['bottom']) / 2 <= c[3]]
                txt = ''
                for l in lines_of(cw):
                    seg = fmt(l, links); txt = seg if not txt else join(txt, seg)
                cells.append(txt.replace('|', '\\|'))
            rows.append(cells)
        items.append((t.bbox[1], 'table', rows))
    boxes = [r for r in p.rects if 10 <= r['width'] <= 14 and 10 <= r['height'] <= 14 and r['x0'] < 70]
    strikes = [r for r in p.rects if r['height'] <= 1.6 and r['width'] > 40 and r['x0'] >= 70]
    prev = None
    for l in lines_of([w for w in words if not in_table(w)]):
        x0, top, size = l[0]['x0'], l[0]['top'], l[0]['size']; text = fmt(l, links)
        gap = top - prev['top'] if prev else 99
        kind = 'h1' if size > 20 else 'h2' if size > 15 else 'h3' if size > 13 else None
        if kind: prev = dict(top=top, kind=kind); items.append((top, kind, text)); continue
        m = re.match(r'^(\d+)\. ', text)
        if 60 < x0 < 70 and m: prev = dict(top=top, kind='ol'); items.append((top, 'ol', text)); continue
        if x0 > 70:
            if prev and prev['kind'] in ('ol', 'ul', 'check') and gap < 19.6:
                k = items[-1]; items[-1] = (k[0], k[1], join(k[2], text)); prev['top'] = top; continue
            box = any(abs(b['top'] - top) < 8 for b in boxes)
            if box:
                done = any(top - 2 <= s['top'] <= top + 16 for s in strikes)
                prev = dict(top=top, kind='check'); items.append((top, 'check', ('[x] ' if done else '[ ] ') + text)); continue
            prev = dict(top=top, kind='ul', fresh=top < 70); items.append((top, 'ul', text)); continue
        if prev and prev['kind'] == 'p' and gap < 19.6:
            k = items[-1]; items[-1] = (k[0], k[1], join(k[2], text)); prev['top'] = top; continue
        prev = dict(top=top, kind='p'); items.append((top, 'p', text))
    items.sort(key=lambda i: i[0])
    first = True
    for top, kind, val in items:
        if first and blocks:
            pk, pv = blocks[-1]
            if kind == 'table' and pk == 'table' and len(val[0]) == len(pv[0]):
                blocks[-1] = ('table', pv + (val[1:] if val[0] == pv[0] else val)); first = False; continue
            if kind in ('p', 'ul') and pk in ('p', 'ul', 'ol', 'check') and not re.search(r'[.:?!"”)]$', pv) and (kind == 'p') == (pk == 'p'):
                blocks[-1] = (pk, join(pv, val)); first = False; continue
        first = False; blocks.append((kind, val))
md, last = [], None
for kind, val in blocks:
    if kind == 'table':
        md.append(''); md.append('| ' + ' | '.join(val[0]) + ' |'); md.append('|' + ' --- |' * len(val[0]))
        md += ['| ' + ' | '.join(r) + ' |' for r in val[1:]]; md.append('')
    elif kind in ('h1', 'h2', 'h3'):
        md += ['', '#' * int(kind[1]) + ' ' + val.replace('**', ''), '']
    elif kind in ('ul', 'check', 'ol'):
        if last not in ('ul', 'check', 'ol'): md.append('')
        md.append(val if kind == 'ol' else '- ' + val)
    else:
        md += ['', val]
    last = kind
text = re.sub(r'\n{3,}', '\n\n', '\n'.join(md)).strip() + '\n'
text = re.sub(r'\[([^\]]+?)([.,;:])\]\(([^)]+)\)', r'[\1](\3)\2', text)
i, j = text.index('## Open questions'), text.index('## Worked example')
text = text[:i] + re.sub(r'(?m)^- (?!\[[x ]\] )', '- [ ] ', text[i:j]) + text[j:]
open(out, 'w', encoding='utf-8').write(text)
print('bytes', len(text.encode()), 'lines', text.count('\n'), 'tables', sum(1 for k, _ in blocks if k == 'table'), 'headings', [v for k, v in blocks if k in ('h2', 'h3')])
print('checks:', [(v[:4], v[4:40]) for k, v in blocks if k == 'check'])
