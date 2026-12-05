"""Builds policies_fulltext.json {id: cleaned OCR text} from policies_raw.json plus the 300 dpi rescans.
Usage: python3 make_fulltext.py policies_raw.json <rescan_cat folder> reston_policies.json out.json
Drops page headers and footers, the approval signature table (names), and attached journal articles."""
import json, os, re, sys
raw, rdir, pol, out = sys.argv[1:5]
O3 = sys.argv[5] if len(sys.argv) > 5 else None
DICT = {w.strip().lower() for w in open(sys.argv[6], encoding='utf-8')} if len(sys.argv) > 6 else set()   # tesseract's English word list   # folder of 300 dpi psm 3 page OCR: <file>/pNNN.txt
RL = json.load(open(raw, encoding='utf-8'))
R = {q['id']: q for q in RL if q['id']}
OLD_PIV = [q for q in RL if not q['id'] and 'Ultrasound' in q['title']]
P = json.load(open(pol, encoding='utf-8'))['policies']
RESCAN = {'Accessing': ('13785044', None), 'Active': ('21549211', None), 'Blood': ('18364769', None),
          'Cardiac': ('21551740', 4), 'Critical': ('19188382', None), 'Dialysis': ('10469754', None),
          'Fecal': ('19329828', [1, 2, 3, 4, 5, 6, 9, 10, 11, 12]), 'Gastric': ('17446210', None),
          'Gastrointestinal': ('18397119', None), 'Hip': ('21438582', None),   # "Hip Fracture Protocol.pdf" holds the TBI policy
          'Vancomycin': ('15522161', None), 'Vesicant': ('19315461', None)}
pages = {}
WORD = re.compile(r"[A-Za-z][a-z]+")
def toks(x): return WORD.findall(x)
VOC = {}; FREQ = {}
def page_names(q):
    # a "=== PAGE pNNN" marker opens page NNN; the text before the first marker is the page before it
    mk = re.findall(r'^\x0c?=== PAGE (p\d+)', q['text'], flags=re.M)
    if mk: return ['p%03d' % (int(mk[0][1:]) - 1)] + mk
    if O3 and q.get('id'):   # one-page policy: find the page whose footer carries the id
        d = os.path.join(O3, q['file'])
        for f in sorted(os.listdir(d)):
            if q['id'] in re.sub(r'\s', '', open(os.path.join(d, f), encoding='utf-8').read()): return [f[:-4]]
    return [None]
def alt(q, name):
    if not O3 or not name: return None
    f = os.path.join(O3, q['file'], name + '.txt')
    return open(f, encoding='utf-8').read() if os.path.exists(f) else None
if O3:   # vocabulary = words seen 3+ times across both readings; misreads are mostly one-offs
    from collections import Counter
    C = Counter()
    for q in RL:
        C.update(w.lower() for w in toks(q['text']))
        for n in page_names(q):
            a = alt(q, n)
            if a: C.update(w.lower() for w in toks(a))
    for f in os.listdir(rdir):
        C.update(w.lower() for w in toks(open(os.path.join(rdir, f), encoding='utf-8').read()))
    VOC = {w for w, n in C.items() if n >= 3} | {w for w in C if w in DICT}
    FREQ = C
def score(x):
    T = toks(x); good = sum(1 for w in T if w.lower() in VOC)
    junk = len(re.findall(r'\S*[^\sA-Za-z0-9.,;:()%/\-\'"&+<>=*]\S*', x))
    return good - 0.5 * junk
STATS = [0, 0, 0]
import difflib
FIXC = {}
KEEPW = {'medicating', 'repleting', 'resuscitator', 'thromboses', 'venepuncture'}   # real words the matcher would change
COMMON = None
def fixwords(t):
    # misread words: a lowercase word seen only once or twice, one or two letters off a word seen 20+ times
    global COMMON
    if COMMON is None: COMMON = [w for w, n in FREQ.items() if n >= 20 and len(w) >= 4]
    def sub(m):
        w = m.group(0); lw = w.lower()
        if lw in KEEPW or lw in VOC or lw in DICT or len(w) < 6 or not w.islower() or "'" in w: return w
        if lw not in FIXC:
            c = difflib.get_close_matches(lw, COMMON, n=2, cutoff=0.86)
            ok = c and (len(c) == 1 or FREQ[c[0]] >= 5 * FREQ[c[1]])
            if ok and (c[0] in lw or c[0][:-1] in lw[:len(c[0])]): ok = False   # prefix or suffix forms (re-, mal-, -s, -ing): leave alone
            FIXC[lw] = c[0] if ok else None
        if FIXC[lw]: STATS[2] += 1; return FIXC[lw]
        return w
    return re.sub(r"\b[a-z][a-zA-Z\u00c0-\u024f']+\b", sub, t)
def best_pages(q):
    pg = re.split(r'^\x0c?=== PAGE.*$', q['text'].replace('\x0c\n', '\n'), flags=re.M)
    out = []
    nm = page_names(q); nm = (nm + [None] * len(pg))[:len(pg)]
    for n, old in zip(nm, pg):
        a = alt(q, n)
        ow = {w.lower() for w in toks(old)} & VOC
        same = a and len(ow) >= 8 and len(ow & {w.lower() for w in toks(a)}) >= 0.6 * len(ow)   # same page, not a neighbor
        if same and score(a) > score(old): out.append(a); STATS[0] += 1
        else: out.append(old); STATS[1] += 1
    return out
for q in R.values():
    pages[q['id']] = ('raw', best_pages(q))
for f in os.listdir(rdir):
    pid, keep = RESCAN[f.split()[0]]
    pg = open(os.path.join(rdir, f), encoding='utf-8').read().split('=== PAGE')[1:]
    pg = [p.split('\n', 1)[1] if '\n' in p else '' for p in pg]
    if O3:   # same page read again with layout analysis (psm 3): keep the better reading
        d = os.path.join(O3, f[:-4])
        for k in range(len(pg)):
            fp = os.path.join(d, 'p%03d.txt' % (k + 1))
            if os.path.exists(fp):
                a = open(fp, encoding='utf-8').read(); old = pg[k]
                ow = {w.lower() for w in toks(old)} & VOC
                if len(ow) >= 8 and len(ow & {w.lower() for w in toks(a)}) >= 0.6 * len(ow) and score(a) > score(old):
                    pg[k] = a; STATS[0] += 1
                else: STATS[1] += 1
    if isinstance(keep, int): pg = pg[:keep]
    elif keep: pg = [pg[k - 1] for k in keep]
    pages[pid] = ('rescan', pg)
FOOT = re.compile(r'Retrieved \d+/\d{4}|Official copy at|Copyright\s*©|policystat\s*\.?\s*com', re.I)
HEAD = re.compile(r'^(Status\b|.*PolicyStat ID|Origination\b|Last Approved\b|Last\s*$|Approved\s*$|Effective\b|Last Revised\b|Next Review\b|Policy Area\b|Owner\b|HCA Virginia Health System|Reston\s*$|Hospital Center\s*$|& Policies|Procedures,\s*Protocols|Department\b|Area\b)', re.I)
SIG = re.compile(r'^(Approval\s+)?Signatures\b|Step Description Approver', re.I)
def clean(pid, title):
    src, pg = pages[pid]
    outp = []
    for n, p in enumerate(pg):
        lines = [l.rstrip() for l in p.split('\n')]
        if n == 0 or (src == 'raw' and n == 1 and not outp):
            key = re.sub(r'[^a-z]', '', title.lower())[:14]
            for k, l in enumerate(lines[:40]):
                if key and key in re.sub(r'[^a-z]', '', l.lower()):
                    rest = lines[k + 1:]
                    tw = re.sub(r'[^a-z0-9]', '', title.lower())
                    while rest and rest[0].strip() and re.sub(r'[^a-z0-9]', '', rest[0].lower()) and re.sub(r'[^a-z0-9]', '', rest[0].lower())[:10] in tw:
                        rest = rest[1:]
                    lines = rest; break
            else:
                lines = [l for l in lines if not HEAD.search(l.strip())]
        keep = []
        for l in lines:
            if SIG.search(l.strip()): break          # signature table runs to the page end
            if FOOT.search(l): continue
            keep.append(l)
        outp.append('\n'.join(keep))
    t = '\n\n'.join(outp)
    # reflow hard-wrapped lines: join when the next line continues the sentence
    L = t.split('\n'); res = []
    for l in L:
        s = l.strip()
        if res and res[-1] and s and re.match(r'[a-z(]', s) and not re.search(r'[.:;]$', res[-1]):
            res[-1] += ' ' + s
        else:
            res.append(s)
    t = '\n'.join(res)
    t = t.replace('\x0c', '')
    if O3: t = fixwords(t)
    t = re.sub(r'\n{3,}', '\n\n', t).strip()
    return t
if OLD_PIV:   # only page 1 of the current US-guided PIV policy was scanned; the older version was scanned in full
    pages['old-piv'] = ('raw', best_pages(OLD_PIV[0]))
D = {x['id']: clean(x['id'], x['title']) for x in P if x['id'] in pages}
if OLD_PIV:
    D['10020358'] += '\n\n[Only the first page of the current version was scanned. Below is the older 02/2021 version, scanned in full.]\n\n' + clean('old-piv', 'Peripheral Intravenous Catheter Insertion using Ultrasound')
json.dump(D, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
print('pages: 300 dpi chosen', STATS[0], 'old kept', STATS[1], 'words fixed', STATS[2]); json.dump({k: v for k, v in FIXC.items() if v}, open(out + '.fixes.json', 'w'), indent=0); print(len(D), 'policies', sum(map(len, D.values())), 'chars', [x['id'] for x in P if x['id'] not in pages])
