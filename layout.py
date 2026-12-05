"""Rebuild the printed layout of a scanned policy page from tesseract TSV (word boxes).
Rows are rebuilt from word positions, so a list letter in its own column ("A.") rejoins its text,
wrapped lines rejoin their paragraph, indents become list levels, and two-column tables
(Procedure Steps / Key Points) become table rows.
Blocks: {"h": text} heading, {"p": text, "i": level} paragraph, {"li": text, "m": marker, "i": level},
{"tb": [[left, right], ...]} table."""
import re
from statistics import median

MARK = re.compile(r'^(\(?\d{1,2}[.,)]|\(?[A-Za-z][.,)]|\(?(?:i{1,3}|iv|v|vi{1,3}|ix|x)[.)]|[*•°®+»«·◦▪o\-–])(?=\s)')
BULLETS = set('*•°®+»«·◦▪o-–')

def read_tsv(path):
    W = []
    for ln in open(path, encoding='utf-8', errors='ignore').read().split('\n')[1:]:
        c = ln.split('\t')
        if len(c) < 12 or c[0] != '5' or not c[11].strip(): continue
        x, y, w, h = map(int, c[6:10])
        W.append(dict(x=x, y=y, w=w, h=h, t=c[11].strip(), key=(c[2], c[3], c[4])))
    return W

def rows_of(W):
    """tesseract lines, then lines that sit at the same height merged into one visual row"""
    L = {}
    for w in W: L.setdefault(w['key'], []).append(w)
    units = []
    for ws in L.values():
        ws.sort(key=lambda a: a['x'])
        hs = [a['h'] for a in ws if a['t'].isalnum() or len(a['t']) > 1] or [a['h'] for a in ws]
        units.append(dict(ws=ws, x0=ws[0]['x'], x1=max(a['x'] + a['w'] for a in ws),
                          yc=median(a['y'] + a['h'] / 2 for a in ws), h=median(hs)))
    if not units: return [], 30
    H = median(u['h'] for u in units)
    units.sort(key=lambda u: u['yc'])
    rows = []
    for u in units:
        r = next((r for r in rows[-4:] if abs(r['yc'] - u['yc']) < 0.55 * H and
                  all(u['x1'] < v['x0'] - 5 or u['x0'] > v['x1'] + 5 for v in r['us'])), None)
        if r: r['us'].append(u); r['yc'] = median(v['yc'] for v in r['us'])
        else: rows.append(dict(us=[u], yc=u['yc']))
    for r in rows:
        r['us'].sort(key=lambda u: u['x0'])
        ws = [a for u in r['us'] for a in u['ws']]
        r['x0'] = ws[0]['x']; r['x1'] = max(a['x'] + a['w'] for a in ws)
        # split the row into segments at wide gaps (table columns)
        segs = [[ws[0]]]
        for a, b in zip(ws, ws[1:]):
            gap = b['x'] - (a['x'] + a['w'])
            if gap > 2.6 * H and not (len(segs[-1]) == 1 and MARK.match(segs[-1][0]['t'] + ' ')):
                segs.append([b])
            else: segs[-1].append(b)
        r['segs'] = [dict(x=s[0]['x'], t=' '.join(a['t'] for a in s)) for s in segs]
        r['ws'] = ws
        r['t'] = ' '.join(a['t'] for a in ws)
        dm = re.match(r'^([A-Z])([a-z])\.(?=\s)', r['t'])
        if dm and dm.group(2) == dm.group(1).lower(): r['t'] = dm.group(1) + '.' + r['t'][3:]   # "Cc." read for "C." 
        # text start after a list marker (hanging indent)
        m = MARK.match(r['t'] + ' ')
        r['m'] = m.group(1) if m else None
        u0 = r['us'][0]['ws']
        if not r['m'] and len(r['us']) > 1 and len(u0) == 1 and re.fullmatch(r"[A-Z0-9]{1,2}[.,)]?|[a-z][.)]", u0[0]['t']):
            r['m'] = u0[0]['t']   # a list letter tesseract read as its own column
        r['tx'] = ws[1]['x'] if (r['m'] and len(ws) > 1) else r['x0']
    rows.sort(key=lambda r: r['yc'])
    gaps = sorted(b['yc'] - a['yc'] for a, b in zip(rows, rows[1:]) if 0 < b['yc'] - a['yc'] < 4 * H)
    P = median(gaps[:max(1, len(gaps) * 2 // 3)]) if gaps else 2 * H   # usual line pitch
    for r in rows: r['P'] = P
    return rows, H

def is_heading(t):
    letters = re.sub(r'[^A-Za-z]', '', t)
    return (len(letters) >= 4 and letters.isupper() and len(t) <= 70) or \
           (len(t) <= 40 and t.endswith(':') and t[:1].isupper() and len(t.split()) <= 4)

def page_blocks(path, keep_row=None):
    """keep_row(text) -> 'drop' | 'stop' | 'keep' (footers, headers, signature table)"""
    W = read_tsv(path)
    rows, H = rows_of(W)
    if not rows: return []
    kept = []
    for r in rows:
        k = keep_row(r['t']) if keep_row else 'keep'
        if k == 'stop': break
        if k == 'keep': kept.append(r)
    rows = kept
    if not rows: return []
    base = min(r['x0'] for r in rows)
    x1s = sorted(r['x1'] for r in rows); RIGHT = x1s[int(len(x1s) * 0.9)]
    STEP = 2.2 * H   # one indent level is roughly half an inch at 300 dpi
    # table regions: 2+ nearby rows split at a similar column x
    colx = [r['segs'][-1]['x'] for r in rows if len(r['segs']) >= 2]
    tcol = None
    if len(colx) >= 2:
        colx.sort(); tcol = median(colx)
        for r in rows:   # re-split rows whose column gap was narrower than the first pass allowed
            if len(r['segs']) >= 2: continue
            ws = r['ws']
            for k in range(1, len(ws)):
                gap = ws[k]['x'] - (ws[k - 1]['x'] + ws[k - 1]['w'])
                if ws[k]['x'] >= tcol - 1.5 * H and ws[k - 1]['x'] + ws[k - 1]['w'] < tcol - 0.3 * H and gap >= 0.8 * H:
                    r['segs'] = [dict(x=ws[0]['x'], t=' '.join(a['t'] for a in ws[:k])),
                                 dict(x=ws[k]['x'], t=' '.join(a['t'] for a in ws[k:]))]
                    break
    # data tables with 3+ columns (lab values, dosing tables): columns from segment positions
    gx = sorted(s['x'] for r in rows if len(r['segs']) >= 3 for s in r['segs'])
    gcols = []
    for x in gx:
        if gcols and x - gcols[-1][-1] < 2.5 * H: gcols[-1].append(x)
        else: gcols.append([x])
    gcols = [min(c) for c in gcols if len(c) >= 2]
    def gcells(r):
        cells = [''] * len(gcols)
        for s in r['segs']:
            k = max([i for i, c in enumerate(gcols) if c <= s['x'] + 1.5 * H] or [0])
            cells[k] = (cells[k] + ' ' + s['t']).strip()
        return cells
    blocks = []; prev = None; tab = None; grid = None
    for r in rows:
        if len(gcols) >= 3 and (len(r['segs']) >= 3 or (grid is not None and len(r['segs']) >= 2 and r['yc'] - prev['yc'] < 2.2 * r['P'])):
            if grid is None:
                grid = []; blocks.append({'tb': grid, 'g': 1})
            grid.append(gcells(r)); tab = None; prev = r; continue
        if grid is not None and len(gcols) >= 3 and r['yc'] - prev['yc'] < 1.6 * r['P'] and not is_heading(r['t']) and len(r['segs']) == 1 \
                and r['x0'] < gcols[1] - H and r['x1'] < gcols[1] + 2 * H:
            grid.append(gcells(r)); prev = r; continue   # a row with only its first cell filled
        grid = None
        two = tcol and len(r['segs']) >= 2 and abs(r['segs'][-1]['x'] - tcol) < 4 * H
        in_tab = tab is not None and prev is not None and r['yc'] - prev['yc'] < 3 * r['P']
        crosses = (len(r['segs']) < 2 and r['x0'] < tcol - 2 * H and r['x1'] > tcol + 3 * H) if tcol else False
        if two or (in_tab and not crosses and not is_heading(r['t'])):
            left = ' '.join(s['t'] for s in r['segs'] if s['x'] < tcol - 2 * H)
            right = ' '.join(s['t'] for s in r['segs'] if s['x'] >= tcol - 2 * H)
            if tab is None:
                tab = []; blocks.append({'tb': tab})
            lm = MARK.match(left + ' ') if left else None
            newrow = not tab or (lm and lm.group(1) not in BULLETS) or (left and r['m'] and left.startswith(r['m']))
            if newrow: tab.append([left, right])
            else:
                if left: tab[-1][0] = (tab[-1][0] + ' ' + left).strip()
                if right: tab[-1][1] = (tab[-1][1] + ' ' + right).strip()
            prev = r; continue
        tab = None
        t = r['t']
        last = blocks[-1] if blocks else None
        close = prev is not None and r['yc'] - prev['yc'] < 1.35 * r['P']
        if r['m']:
            body = t[len(r['m']):].strip()
            blocks.append({'li': body, 'm': r['m'], 'x': r['x0'], 'tx': r['tx']})
        elif is_heading(t) and not (last and close and 'p' in last and not last['p'].rstrip().endswith(('.', ':'))):
            blocks.append({'h': t})
        elif last and close and prev['x1'] > RIGHT - 0.18 * (RIGHT - base) and ('li' in last and r['x0'] >= last['tx'] - 1.5 * H or
                                 'p' in last and abs(r['x0'] - last['x']) < 2.5 * H or
                                 ('li' in last or 'p' in last) and not re.search(r'[.:;!?]["\')]?$', last.get('li', last.get('p', '')))):
            k = 'li' if 'li' in last else 'p'
            last[k] = last[k] + ' ' + t if not last[k].endswith('-') else last[k][:-1] + t
        else:
            blocks.append({'p': t, 'x': r['x0']})
        prev = r
    for b in blocks: b.pop('tx', None)
    return blocks

def set_levels(blocks):
    """indent levels from the x positions of list markers across a whole policy"""
    xs = sorted(b['x'] for b in blocks if 'li' in b)
    cl = []
    for x in xs:
        if cl and x - cl[-1][-1] < 60: cl[-1].append(x)
        else: cl.append([x])
    cent = [median(c) for c in cl if len(c) >= 2] or [median(c) for c in cl]
    base = min([b['x'] for b in blocks if 'x' in b] or [0])
    for b in blocks:
        if 'x' not in b: continue
        x = b.pop('x')
        if 'li' in b:
            b['i'] = min(range(len(cent)), key=lambda k: abs(cent[k] - x)) if cent else 0
        else:
            under = [k for k, c in enumerate(cent) if c <= x + 40]
            b['i'] = (under[-1] + 1) if under and x - base > 80 else 0
    return blocks
