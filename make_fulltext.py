"""Builds policies_fulltext.json {id: cleaned OCR text} from policies_raw.json plus the 300 dpi rescans.
Usage: python3 make_fulltext.py policies_raw.json <rescan_cat folder> reston_policies.json out.json
Drops page headers and footers, the approval signature table (names), and attached journal articles."""
import json, os, re, sys
raw, rdir, pol, out = sys.argv[1:5]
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
for q in R.values():
    if not q['id']: continue
    pages[q['id']] = ('raw', re.split(r'^\x0c?=== PAGE.*$', q['text'].replace('\x0c\n', '\n'), flags=re.M))
for f in os.listdir(rdir):
    pid, keep = RESCAN[f.split()[0]]
    pg = open(os.path.join(rdir, f), encoding='utf-8').read().split('=== PAGE')[1:]
    pg = [p.split('\n', 1)[1] if '\n' in p else '' for p in pg]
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
    t = re.sub(r'\n{3,}', '\n\n', t).strip()
    return t
if OLD_PIV:   # only page 1 of the current US-guided PIV policy was scanned; the older version was scanned in full
    pages['old-piv'] = ('raw', re.split(r'^\x0c?=== PAGE.*$', OLD_PIV[0]['text'].replace('\x0c\n', '\n'), flags=re.M))
D = {x['id']: clean(x['id'], x['title']) for x in P if x['id'] in pages}
if OLD_PIV:
    D['10020358'] += '\n\n[Only the first page of the current version was scanned. Below is the older 02/2021 version, scanned in full.]\n\n' + clean('old-piv', 'Peripheral Intravenous Catheter Insertion using Ultrasound')
json.dump(D, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
print(len(D), 'policies', sum(map(len, D.values())), 'chars', [x['id'] for x in P if x['id'] not in pages])
