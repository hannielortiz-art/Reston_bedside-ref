"""Full policy text with the printed layout (headings, nested lists, indents, two-column tables).
Usage: python3 make_layout_text.py policies_raw.json reston_policies.json <tsv dir> eng_words.txt <old policies_fulltext.json> out.json [extra_rescans.json]
<tsv dir>: tesseract TSV per page, <scan file>/pNNN.tsv (originals and rescans, 300 dpi, psm 3).
Pages with no TSV fall back to the plain text. Drops page headers and footers, the approval signature
table (names) and attached journal articles."""
import json, os, re, sys, difflib
from collections import Counter
import layout
raw, pol, TSV, words, oldft, out = sys.argv[1:7]
RL = json.load(open(raw, encoding='utf-8'))
R = {q['id']: q for q in RL if q['id']}
P = json.load(open(pol, encoding='utf-8'))['policies']
OLD = json.load(open(oldft, encoding='utf-8'))
DICT = {w.strip().lower() for w in open(words, encoding='utf-8')}
# rescans replace the original pages: (scan file, pages to keep)
RESCAN = {'13785044': ('Accessing and Deaccessing the Dialysis CVC, Permacath-Quinton', None),
          '21549211': ('Active Surveillance Culture (ASC) Protocol - MRSA and MSSA', None),
          '18364769': ('Blood Culture Collection Policy', None),
          '21551740': ('Cardiac Surgery Insulin Infusion Drip Policy', [1, 2, 3, 4]),   # then ASC flowchart and a JAMA article
          '19188382': ('Critical Tests & Values, NPSG 2C', None),
          '10469754': ('Dialysis Parameters for Physician Notification', None),
          '19329828': ('Fecal Management System, Flexi-Seal Protect with ENFit connector', [1, 2, 3, 4, 5, 6, 9, 10, 11, 12]),
          '17446210': ('Gastric tubes and tube feeding, and volume-based feeding', None),
          '18397119': ('Gastrointestinal Insertion and Tube Feeding', None),
          '21438582': ('Hip Fracture Protocol', None),   # this scan holds the TBI policy
          '15522161': ('Vancomycin Dosing Protocol for Adults', None),
          '19315461': ('Vesicant Therapy and Extravasation, Non-Cytotoxic Medications', None)}

# optional 7th argument: JSON {id: [scan file, pages or null]} with more rescans and new scans
if len(sys.argv) > 7:
    RESCAN.update({k: tuple(v) for k, v in json.load(open(sys.argv[7], encoding='utf-8')).items()})

def page_names(q):
    mk = re.findall(r'^\x0c?=== PAGE (p\d+)', q['text'], flags=re.M)
    segs = re.split(r'^\x0c?=== PAGE.*$', q['text'], flags=re.M)
    names = (['p%03d' % (int(mk[0][1:]) - 1)] + mk) if mk else [None]
    if not mk and q.get('id'):
        d = os.path.join(TSV, q['file'])
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if q['id'] in ''.join(l.split('\t')[-1] for l in open(os.path.join(d, f), encoding='utf-8', errors='ignore')):
                names = [f[:-4]]; break
    # the last marker often opens the next policy's first page: keep only pages with real text
    return [n for n, s in zip(names, segs) if n and len(s.strip()) > 40]

def pages_for(pid):
    if pid in RESCAN:
        d, keep = RESCAN[pid]
        n = len([f for f in os.listdir(os.path.join(TSV, d)) if f.endswith('.tsv')])
        return [os.path.join(TSV, d, 'p%03d.tsv' % k) for k in (keep or range(1, n + 1))]
    q = R[pid]
    if sum(1 for x in RL if x['file'] == q['file']) == 1:   # a scan that holds only this policy: every page
        d = os.path.join(TSV, q['file'])
        return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith('.tsv')]
    return [os.path.join(TSV, q['file'], n + '.tsv') for n in page_names(q)]

FOOT = re.compile(r'Retrieved \d+/\d{4}|Official copy at|Copyright\s*©|policystat\s*\.?\s*com|Page \d+ of \d+', re.I)
SIG = re.compile(r'^(Approval\s+)?Signatures\b|Step Description Approver', re.I)
HEAD = re.compile(r'^(Status\b|.*PolicyStat ID|Origination\b|Last Approved\b|Last\b|Approved\b|Effective\b|Next Review\b|Policy Area\b|Owner\b|HCA Virginia|Reston\b|Hospital Center|& Policies|Procedures,?\s*Protocols|Department\b|Area\b|Revised\b)', re.I)

# misread-word fixes (same rules as make_fulltext.py)
C = Counter()
for v in OLD.values():
    C.update(w.lower() for w in re.findall(r"[A-Za-z][a-z]+", v if isinstance(v, str) else ''))
VOC = {w for w, n in C.items() if n >= 3} | DICT
COMMON = [w for w, n in C.items() if n >= 20 and len(w) >= 4]
KEEPW = {'medicating', 'repleting', 'resuscitator', 'thromboses', 'venepuncture'}
FIX = {}
def fixwords(t):
    def sub(m):
        w = m.group(0); lw = w.lower()
        if lw in KEEPW or lw in VOC or len(w) < 6 or not w.islower() or "'" in w: return w
        if lw not in FIX:
            c = difflib.get_close_matches(lw, COMMON, n=2, cutoff=0.86)
            ok = c and (len(c) == 1 or C[c[0]] >= 5 * C[c[1]]) and not (c[0] in lw or c[0][:-1] in lw[:len(c[0])])
            FIX[lw] = c[0] if ok else None
        return FIX[lw] or w
    return re.sub(r"\b[a-z][a-zA-ZÀ-ɏ']+\b", sub, t)

STRAY = lambda s: re.sub(r'^[\u2018\u2019\u201c\u201d"|`]+(?=[A-Za-z0-9])', '', s.strip())
def build(x):
    pid, title = x['id'], x['title']
    paths = pages_for(pid)
    if not paths or not all(os.path.exists(p) for p in paths): return None
    tkey = re.sub(r'[^a-z]', '', title.lower())[:14]
    state = {'started': False, 'stopped': False}
    blocks = []
    for k, path in enumerate(paths):
        state['stopped'] = False   # the signature table ends its page; attachments can follow on later pages
        def keep_row(t):
            if SIG.search(t.strip()): state['stopped'] = True; return 'stop'
            if FOOT.search(t): return 'drop'
            if not state['started']:
                if tkey and tkey in re.sub(r'[^a-z]', '', t.lower()): state['started'] = True; return 'drop'
                if k == 0:   # page 1: skip the PolicyStat header box until the title or the first section heading
                    if layout.is_heading(t.strip()) and len(t.strip()) > 5 and not HEAD.search(t.strip()): state['started'] = True; return 'keep'
                    return 'drop'
                state['started'] = True
            return 'keep'
        pb = layout.page_blocks(path, keep_row)
        if k == 0 and not state['started']:
            pass
        state['started'] = True
        # a list item cut by a page break continues on the next page
        if blocks and pb and ('p' in pb[0]) and ('li' in blocks[-1] or 'p' in blocks[-1]) and \
                not re.search(r'[.:;!?]["\')]?$', blocks[-1].get('li', blocks[-1].get('p', ''))):
            key = 'li' if 'li' in blocks[-1] else 'p'
            blocks[-1][key] += ' ' + pb.pop(0)['p']
        blocks += pb
    # drop title lines repeated at the top (two-line titles)
    tw = re.sub(r'[^a-z0-9]', '', title.lower())
    while blocks and ('p' in blocks[0] or 'h' in blocks[0]) and re.sub(r'[^a-z0-9]', '', (blocks[0].get('p') or blocks[0].get('h')).lower())[:10] in tw:
        blocks.pop(0)
    merged = []   # a table interrupted only by a page break is one table
    for b in blocks:
        if 'tb' in b and merged and 'tb' in merged[-1] and bool(b.get('g')) == bool(merged[-1].get('g')) and \
                len(b['tb'][0]) == len(merged[-1]['tb'][0]): merged[-1]['tb'] += b['tb']
        else: merged.append(b)
    blocks = merged
    # numbered steps printed without a key point sit just outside a table: pull them in
    out2 = []
    for k, b in enumerate(blocks):
        nxt = blocks[k + 1] if k + 1 < len(blocks) else {}
        if 'li' in b and b.get('m', '')[:1].isdigit() and (('tb' in nxt and not nxt.get('g')) or (out2 and 'tb' in out2[-1] and not out2[-1].get('g'))):
            row = [b['m'] + ' ' + b['li'], '']
            if out2 and 'tb' in out2[-1] and not out2[-1].get('g'): out2[-1]['tb'].append(row); continue
            nxt['tb'].insert(0, row); continue
        if 'p' in b and out2 and 'tb' in out2[-1] and 'tb' in nxt and len(b['p']) < 200 and not out2[-1].get('g'):
            out2[-1]['tb'][-1][0] += ' ' + b['p']; continue
        if 'tb' in b and out2 and 'tb' in out2[-1] and not b.get('g') and not out2[-1].get('g'): out2[-1]['tb'] += b['tb']; continue
        out2.append(b)
    blocks = out2
    for k, b in enumerate(blocks):   # "Procedure Steps   Key Points" printed above a table is its header row
        nxt = blocks[k + 1] if k + 1 < len(blocks) else {}
        hm = re.match(r"^\W*(Procedure Steps?|Steps?)\s+\W*(Key Points?|Rationale)\W*$", b.get('p', '') or b.get('h', ''), re.I)
        if hm and 'tb' in nxt:
            nxt['tb'].insert(0, [hm.group(1), hm.group(2)]); b.clear()
    blocks = [b for b in blocks if b]
    for b in blocks:
        if b.get('m') and re.fullmatch(r'[A-Z]|\d{1,2}', b['m']): b['m'] += '.'   # "B" read without its period
    for b in blocks:   # a one-row "table" of short bits is a header line, not a table
        if 'tb' in b and len(b['tb']) == 1 and len(' '.join(b['tb'][0])) < 60 and not b.get('g'):
            row = b.pop('tb')[0]; b.update({'p': ' '.join(c for c in row if c), 'x': 0})
    for b in blocks:   # table rules read as "|" or "." cells; drop them and any column left empty
        if 'tb' in b:
            rows_ = [[('' if re.fullmatch(r"[\W_]{1,3}", c.strip()) else c.strip()) for c in r] for r in b['tb']]
            n = max(len(r) for r in rows_)
            rows_ = [r + [''] * (n - len(r)) for r in rows_]
            keep = [k for k in range(n) if any(r[k] for r in rows_)]
            b['tb'] = [[r[k] for k in keep] for r in rows_ if any(r[k] for k in keep)]
    blocks = [b for b in blocks if 'tb' not in b or b['tb']]
    layout.set_levels(blocks)
    for b in blocks:
        for key in ('p', 'li', 'h'):
            if key in b: b[key] = fixwords(STRAY(re.sub(r'\s+', ' ', b[key]).strip()))
        if 'tb' in b: b['tb'] = [[fixwords(STRAY(c)) for c in row] for row in b['tb']]
    return [b for b in blocks if any(b.get(k) for k in ('p', 'li', 'h', 'tb'))]

D = {}
miss = []
for x in P:
    b = build(x)
    if b: D[x['id']] = b
    else: D[x['id']] = OLD.get(x['id'], ''); miss.append(x['id'])
# scans whose header box was not caught: drop blocks before this text
START = {'12697661': 'TITLE:'}
for pid, st in START.items():
    b = D.get(pid)
    if isinstance(b, list):
        k = next((i for i, x in enumerate(b) if str(x.get('p', x.get('h', ''))).startswith(st)), 0)
        D[pid] = b[k:]
# approver name lines printed in the body of the 12/13 scans
NAMES = re.compile(r'^(Salina Roby, CCRN, CVICU CNC Monica White.*|Joshua Smith, Director Cardiac.*)$|\s*Joni Arp \d\d/\d{4}$')
for pid in ('19458475', '1531608', '18778941'):
    b = D.get(pid)
    if isinstance(b, list):
        for x in b:
            for key in ('p', 'li'):
                if isinstance(x.get(key), str): x[key] = NAMES.sub('', x[key]).strip()
        D[pid] = [x for x in b if any(x.get(k) for k in ('p', 'li', 'h', 'tb'))]
# only page 1 of the current US-guided PIV policy was scanned; add the older full version as plain text
if isinstance(D.get('10020358'), list) and isinstance(OLD.get('10020358'), str) and 'older 02/2021 version' in OLD['10020358']:
    i = OLD['10020358'].index('[Only the first page')
    D['10020358'] += [{'p': para.strip(), 'i': 0} for para in OLD['10020358'][i:].split('\n\n') if para.strip()]
json.dump(D, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(D), 'policies;', len(D) - len(miss), 'with layout; plain text kept for', miss)
