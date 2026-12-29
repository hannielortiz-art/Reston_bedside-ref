"""Personal Bedside Ref build: adds a 'Reston policies' page to a copy of the shipped app.
Usage: python3 personal_build.py <shipped index.html> <reston_policies.json> <out index.html>
Never push the output to GitHub. It holds hospital policy text."""
import json, sys
src, data, out = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
D = json.load(open(data, encoding='utf-8'))
# 18. Hanniel's handoff (12/12): Reston keeps the three-part P-A-S handoff (I-PASS without illness severity and receiver
#     synthesis). The General app moved to five-part I-PASS on 12/11, so swap in the saved P-A-S chapter (s11_pas.html,
#     the c15 template from public build 2026-12-11.2130) before any other step, and put the index entry back.
import os as _os
_pas = open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 's11_pas.html'), encoding='utf-8').read()
_a = s.find('<template id="c15">'); _b = s.find('</template>', _a) + len('</template>')
assert _a >= 0 and '<h2 id="s11"' in s[_a:_a + 200]
if 'P&ndash;A&ndash;S' not in s[_a:_b]:
    s = s[:_a] + _pas + s[_b:]
    s = s.replace('Handoff, I-PASS, <strong><a class="xr" href="#s11">11</a></strong>', 'Handoff, P&ndash;A&ndash;S (I-PASS), <strong><a class="xr" href="#s11">11</a></strong>')
    s = s.replace('<tr><td>11</td><td><strong>Changed</strong></td><td>Handoff now teaches standard five-part I-PASS, with illness severity and receiver synthesis.</td></tr>', '')

def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (old[:80], n)
    s = s.replace(old, new)

ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/>'
        '<path d="M14 3v5h5"/><line x1="8.5" y1="13" x2="15.5" y2="13"/><line x1="8.5" y1="17" x2="13" y2="17"/></svg>')
# 1. drawer button after My unit
old = '<span>My unit</span><small>Your own unit notes, on this device</small></button>'
rep(old, old + '\n    <button data-go="policies">' + ICON + '<span>Reston policies</span><small>All 103: summaries and full text</small></button>')
# 2. hash route
rep("if (h === 'unit') return { ch: -12 };", "if (h === 'unit') return { ch: -12 };\n    if (h === 'policies') return { ch: -14 };")
# 3. router
rep("if (r.ch === -12) { renderUnit(); updateBack(); return; }",
    "if (r.ch === -12) { renderUnit(); updateBack(); return; }\n    if (r.ch === -14) { renderPolicies(); updateBack(); return; }")
# 4. back-button list
rep("g.dataset.go === 'unit' || g.dataset.go === 'mock'", "g.dataset.go === 'unit' || g.dataset.go === 'policies' || g.dataset.go === 'mock'")
# 5. renderer, placed in the app's own scope right after renderUnit
JS = r"""
  // ---------- Reston policies (personal build only; added by personal_build.py) ----------
  let RPOL = null;
  function rpolData() { if (!RPOL) { const el = document.getElementById('rpol'); RPOL = el ? JSON.parse(el.textContent) : { policies: [] }; } return RPOL; }
  const RPMON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const rpDate = (t) => { const m = /^(\d{1,2})\/(\d{4})$/.exec(String(t || '').trim()); return m && +m[1] >= 1 && +m[1] <= 12 ? RPMON[+m[1] - 1] + ' ' + m[2] : String(t || ''); };
  function rpolList() {
    const D = rpolData(), P = D.policies;
    const qv = ($('#rpq') || {}).value || '', terms = qv.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const cv = ($('#rpc') || {}).value || '', fo = ($('#rpo') || {}).checked;
    const mk = (t) => { let x = esc(t); terms.forEach((w) => { const re = new RegExp('(' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi'); x = x.replace(re, '<mark class="hit">$1</mark>'); }); return x; };
    let h = '', n = 0, last = '';
    P.forEach((p) => {
      if (cv && p.category !== cv) return; if (fo && !p.open_item) return;
      const hay = (p.title + ' ' + p.id + ' ' + p.category + ' ' + p.key_points.join(' ') + ' ' + (p.open_item || '')).toLowerCase();
      for (const w of terms) if (hay.indexOf(w) < 0) return;
      n++;
      if (p.category !== last) { h += '<h3 class="rpcat">' + esc(p.category) + '</h3>'; last = p.category; }
      const ch = [];
      if (p.outdated_emr_steps) ch.push('Expanse note'); if (p.on_hold) ch.push('On hold'); else if (p.open_item) ch.push('Open item');
      h += '<details class="rpol"' + (terms.length && n <= 5 ? ' open' : '') + '><summary><b>' + mk(p.title) + '</b> ' + ch.map((c) => '<span class="rpchip">' + c + '</span>').join(' ') + '</summary>' +
        '<p class="rvnote">Reston policy ' + esc(p.id) + ', approved ' + esc(rpDate(p.last_approved)) + ', next review ' + esc(rpDate(p.next_review)) + '</p>' +
        (p.open_item ? '<p class="exwarn"><b>' + (p.on_hold ? 'On hold' : 'Open item') + ':</b> ' + esc(p.open_item) + '</p>' : '') +
        '<ul>' + p.key_points.map((k) => '<li>' + mk(k) + '</li>').join('') + '</ul></details>';
    });
    const box = $('#rplist'); if (box) box.innerHTML = h || '<p>No policies match.</p>';
    const c = $('#rpcount'); if (c) c.textContent = n + ' of ' + P.length + ' policies';
  }
  function renderPolicies() {
    cur = -1;
    $('#bartitle').textContent = 'Reston policies'; document.title = 'Reston policies | Bedside Ref';
    const D = rpolData(), cats = [...new Set(D.policies.map((p) => p.category))].sort();
    const h = '<h2><span class="h2ttl">Reston policies</span></h2>' +
      '<p class="rvnote">Personal copy. Summaries of Reston Hospital Center policies, read from scanned PolicyStat printouts (last updated ' + esc(D.as_of_text || D.as_of || '') + '). Check numbers against the current policy. ' +
      'Steps that name Meditech, the electronic medication administration record (e-MAR), or bar-code medication administration (BCMA) are outdated because the unit documents in Expanse.</p>' +
      '<p class="exwarn"><b>On the unit, the current policy and the provider order win.</b> The charge nurse or educator settles anything unclear. Do not share this copy.</p>' +
      '<div class="rpctl ui"><input id="rpq" type="search" autocomplete="off" placeholder="Search, eg, vanco, SLED, K" aria-label="Search policies">' +
      '<select id="rpc" aria-label="Category"><option value="">All categories</option>' + cats.map((c) => '<option>' + esc(c) + '</option>').join('') + '</select>' +
      '<label><input id="rpo" type="checkbox"> Open items only</label></div>' +
      '<p class="exfine" id="rpcount" role="status" aria-live="polite"></p><div id="rplist"></div>';
    page.innerHTML = '<div id="content" class="terms about review rpolpage">' + h + '</div><div class="chnav ui"><button data-act="home"><small>&larr; Back to</small><b>Home</b></button></div>';
    markToc(-1); $('#prog i').style.width = '0'; window.scrollTo(0, 0);
    rpolList();
  }
  document.addEventListener('input', (e) => { if (e.target && /^rp[qcon]$/.test(e.target.id)) rpolList(); });
  document.addEventListener('change', (e) => { if (e.target && /^rp[con]$/.test(e.target.id)) rpolList(); });
"""
rep("  let unitT = 0;", JS + "  let unitT = 0;")
# 6. data and styles
CSS = ('<style id="rpolcss">.rpctl{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}'
       '.rpctl input[type=search]{flex:1 1 220px;min-width:0;font:inherit;padding:8px 10px;border:1px solid currentColor;border-radius:8px;background:transparent;color:inherit}'
       '.rpctl select{-webkit-appearance:none;appearance:none;font:inherit;color:inherit;max-width:56%;padding:8px 44px 8px 10px;border:1px solid currentColor;border-radius:8px;background-color:transparent;background-image:linear-gradient(45deg,transparent 50%,currentColor 50%),linear-gradient(135deg,currentColor 50%,transparent 50%);background-position:calc(100% - 23px) 52%,calc(100% - 17px) 52%;background-size:6px 6px,6px 6px;background-repeat:no-repeat}.rpctl select option{color:#000;background:#fff}'
       '.rpctl label{display:flex;gap:4px;align-items:center}'
       '.rpctl input[type=search],.rpctl select{font-size:max(16px,1em)}'   # iPhone zooms on focus under 16 px (General build 2026-12-15.2337 rule)
       'details.rpol{border:1px solid currentColor;border-radius:10px;margin:8px 0;padding:0 12px}details.rpol summary{cursor:pointer;padding:10px 0}'
       '.rpchip{display:inline-block;font-size:.72em;font-weight:700;border:1px solid currentColor;border-radius:999px;padding:0 7px;margin:2px 2px 0 0}'
       'h3.rpcat{margin-top:1.4em}</style>')
data_tag = '<script id="rpol" type="application/json">' + json.dumps(D, ensure_ascii=False).replace('</', '<\\/') + '</script>'
rep('</head>', CSS + '\n<meta name="robots" content="noindex, nofollow">\n</head>')
i = s.rfind('<script>')
s = s[:i] + data_tag + '\n' + s[i:]
# 7. app name: "Reston Bedside Ref" everywhere the app names itself (not "Bedside Reference" in the book title)
import re, os
s = re.sub(r'(?<!Reston )Bedside Ref(?!erence)', 'Reston Bedside Ref', s)
# 10. Reston policies on Home (tile) and in the main search (Hanniel, 12/05)
rep("""'<b>My unit' + (unitLabel() ? ': ' + esc(unitLabel()) : '') + '</b><small>Your phone numbers, places, policies</small></button>';""",
    """'<b>My unit' + (unitLabel() ? ': ' + esc(unitLabel()) : '') + '</b><small>Your phone numbers, places, policies</small></button>' +
      '<button class="btn alt toolsbtn tile" data-go="policies" type="button">' + ico('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><line x1="8.5" y1="13" x2="15.5" y2="13"/><line x1="8.5" y1="17" x2="13" y2="17"/>') + '<b>Reston policies</b><small>All 103, searchable</small></button>';""")
rep("""    // drug monographs first: searching a drug name should land on its full entry
    if (wantMono) {""",
    """    // personal build: Reston policy summaries, right after the answer cards
    if (filt === 'all') {
      const rp = rpolData().policies.filter((x) => hasT(x.title + ' ' + x.key_points.join(' ')));
      if (rp.length) {
        html += '<div class="rgrp">Reston policies <small>(' + rp.length + ')</small></div>';
        rp.slice(0, 8).forEach((x) => { html += '<button class="res rpres" data-go="policies" data-q="' + esc(raw) + '"><b>' + esc(x.title) + '</b><span class="loc">Reston policy ' + esc(x.id) + ' &middot; ' + esc(x.category) + '</span></button>'; });
        if (rp.length > 8) html += '<button class="res rpres" data-go="policies" data-q="' + esc(raw) + '"><b>See all ' + rp.length + ' matching policies</b></button>';
        total += rp.length;
      }
    }
    // drug monographs first: searching a drug name should land on its full entry
    if (wantMono) {""")
rep("    markToc(-1); $('#prog i').style.width = '0'; window.scrollTo(0, 0);\n    rpolList();",
    "    markToc(-1); $('#prog i').style.width = '0'; window.scrollTo(0, 0);\n    if (window.__rpq) { $('#rpq').value = window.__rpq; window.__rpq = ''; }\n    rpolList();")
rep("  document.addEventListener('input', (e) => { if (e.target && /^rp[qcon]$/.test(e.target.id)) rpolList(); });",
    "  document.addEventListener('input', (e) => { if (e.target && /^rp[qcon]$/.test(e.target.id)) rpolList(); });\n  document.addEventListener('click', (e) => { const r = e.target.closest && e.target.closest('.rpres'); if (r) window.__rpq = r.dataset.q || ''; }, true);")
# 9. Learning focus, not CCRN prep (Hanniel, 12/05): no exam countdown, mock exam or CCRN prep level; Part VII hidden
#    from Contents (still reachable by search and links); book subtitle without "Orientation to CCRN".
import re as _re
_btn = _re.search(r'\s*<button data-go="exam">.*?</button>', s, _re.S); assert _btn
s = s[:_btn.start()] + s[_btn.end():]
rep("order: ['tools', 'exam', 'pearl', 'shelf'] }", "order: ['tools', 'pearl', 'shelf'] }")
rep("order: ['list', 'pearl', 'tools', 'exam', 'shelf'] }", "order: ['list', 'pearl', 'tools', 'shelf'] }")
rep("order: ['tools', 'exam', 'shelf', 'list', 'pearl'] },", "order: ['tools', 'shelf', 'list', 'pearl'] },")
_c = _re.search(r",\s*ccrn: \{ name: 'CCRN prep'.*?order: \['exam', 'list', 'pearl', 'tools', 'shelf'\] \}", s, _re.S); assert _c
s = s[:_c.start()] + s[_c.end():]
rep("const LV_KEYS = ['all', 'newgrad', 'experienced', 'ccrn'];", "const LV_KEYS = ['all', 'newgrad', 'experienced'];")
rep('<button data-v="ccrn">CCRN prep</button>', '')
rep("list.innerHTML = html + (open ? '</div></div>' : '');",
    "list.innerHTML = html + (open ? '</div></div>' : '');\n    $$('#toclist .tgrp').forEach((gr) => { const h = $('.tgt', gr); if (h && /CCRN/i.test(h.textContent)) gr.hidden = true; });   // personal build: Part VII hidden")
rep('<b>Orientation to CCRN<small>An ICU Nurse&rsquo;s Bedside Reference</small></b>', '<b>Reston Bedside Ref<small>An ICU Nurse&rsquo;s Bedside Reference</small></b>')
rep("<small>Orientation to CCRN: An ICU Nurse&rsquo;s Bedside Reference</small>", "<small>An ICU nurse&rsquo;s bedside reference for learning on the unit</small>")
rep(' &bull; CCRN Prep</p>', '</p>')
rep(', and CCRN prep puts the examination sections first;', ';')
rep('opens them for Experienced and CCRN prep.', 'opens them for Experienced.')   # "Quick hides them." removed in General build 2026-12-16.0554
rep('content="Orientation to CCRN: An ICU Nurse\'s Bedside Reference as an offline reader', 'content="An ICU nurse\'s bedside reference as an offline reader')
# 16. Status bar test (Hanniel 12/07): iOS draws a frosted haze over the black-translucent status bar
#     (WebKit bug 301994). 'default' makes iOS draw its own solid bar (theme-color) instead.
s = s.replace('<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">',
    '<meta name="apple-mobile-web-app-status-bar-style" content="default">')  # public app has it from 2026-12-07.0255; kept as a no-op guard
# 8. HCA Virginia colors, sampled from the HCAVa logo Hanniel sent (12/05): navy #163c75, rust #b14e2d, sage #7da292.
# Rust passes 4.5:1 on white for text; sage is only used for light fills and borders (too light for text).
NAVY, NAVY_D, RUST, RUST_D = '#163c75', '#0e284f', '#b14e2d', '#8a3a20'
for a, b in [('--chrome: #8c2f3f', '--chrome: ' + NAVY), ('--chrome: #5a1d28', '--chrome: ' + NAVY_D),
             ('<meta name="theme-color" content="#8c2f3f">', '<meta name="theme-color" content="' + NAVY + '">'),
             ("dark ? '#5a1d28' : '#8c2f3f'", "dark ? '" + NAVY_D + "' : '" + NAVY + "'"),
             ('background: #e9eef3; color: #8c2f3f', 'background: #e9eef3; color: ' + NAVY),
             ('#bartitle .n { background: #fff; color: #8c2f3f', '#bartitle .n { background: #fff; color: ' + NAVY)]:
    # General build 2026-12-16.0155 (B5 lighter bars) dropped the wine theme-color meta and the dark ternary: optional now.
    assert s.count(a) >= 1 or a.startswith('<meta name="theme-color"') or a.startswith("dark ?"), a
    s = s.replace(a, b)
for a, b in [('#8c2f3f', RUST), ('#9b3446', RUST), ('#6b1f2c', RUST_D), ('#5a1d28', NAVY_D), ('#234a63', NAVY), ('#1f3d52', NAVY),
             ('#e8c6cc', '#baccc4'), ('#dcb3ba', '#e2b3a2'), ('#e4c0c7', '#c5d6ce'), ('#f7ecee', '#eef3f1'),
             ('#fbf4f5', '#f6f9f7'), ('#f5e9eb', '#e8f0ec'), ('#eadfe1', '#e3e8e5'), ('#f3e6e8', '#e3ece8')]:
    s = re.sub(a, b, s, flags=re.I)
# 11. Reston policies inside the book (Hanniel, 12/05): a "Reston policy" box after the first Institutional
#     Variation Alert of each mapped section (or at the section's end if it has none). Map: rpol_map.json beside the data.
from html import escape as _e
MAPF = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(data)), 'rpol_map.json')
RMAP = {k: v for k, v in json.load(open(MAPF, encoding='utf-8')).items() if not k.startswith('_')}
PBY = {x['id']: x for x in D['policies']}
FTF = os.path.join(os.path.dirname(os.path.abspath(data)), 'policies_fulltext.json')
FT = json.load(open(FTF, encoding='utf-8')) if os.path.exists(FTF) else {}
# 21. Scanned policies (Hanniel 12/14: "view the scanned policies within the app"): scans/<id>.pdf beside the app,
#     one small PDF per policy (110 dpi gray, approver names covered). Not precached; loaded only when opened.
SCDIR = os.path.join(os.path.dirname(os.path.abspath(out)), 'scans')
SC = {}
if os.path.isdir(SCDIR):
    for f in sorted(os.listdir(SCDIR)):
        if f.endswith('.pdf'):
            b = open(os.path.join(SCDIR, f), 'rb').read()
            n = len(re.findall(rb'/Type\s*/Page\b', b))
            SC[f[:-4]] = '%d page%s, %.1f MB' % (n, '' if n == 1 else 's', len(b) / 1e6)
def sclink(i):
    return ('<p class="rpscan"><a href="scans/' + i + '.pdf" target="_blank" rel="noopener">View the scan</a> <span>(' + SC[i] + ')</span></p>') if i in SC else ''
_MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
def _date(t):
    m = re.match(r'^(\d{1,2})/(\d{4})$', (t or '').strip())
    return _MON[int(m.group(1)) - 1] + ' ' + m.group(2) if m and 1 <= int(m.group(1)) <= 12 else (t or '?')
def rpbox(ids):
    h = '<div class="rpiv"><p class="rpivh">Reston policy</p>'
    for i in ids:
        x = PBY[i]
        chips = []
        if x.get('outdated_emr_steps'): chips.append('Meditech steps, now Expanse')
        if x.get('on_hold'): chips.append('on hold')
        if x.get('open_item'): chips.append('open question')
        meta = 'Approved ' + _e(_date(x.get('last_approved'))) + ' &middot; review ' + _e(_date(x.get('next_review')))
        h += ('<details class="rpivp"><summary><b>' + _e(x['title']) + '</b><span class="rpivm">' + meta +
              ''.join('<span class="rpchip">' + c + '</span>' for c in chips) + '</span></summary><ul>' +
              ''.join('<li>' + _e(k) + '</li>' for k in x['key_points']) + '</ul>' +
              ('<p class="rpivo"><strong>Open question:</strong> ' + _e(x['open_item']) + '</p>' if x.get('open_item') else '') +
              ('<details class="rpft" data-id="' + _e(i) + '"><summary>Full text (scanned)</summary><div class="rpftb"></div></details>' if i in FT else '') +
              sclink(i) +
              '<p><a class="rpres" href="#/policies" data-go="policies" data-q="' + _e(x['title']) + '">Open in Reston policies</a></p></details>')
    return h + '</div>'
placed = 0
for sec, ids in RMAP.items():
    m = re.search(r'<h3[^>]*\bid="' + re.escape(sec) + '"', s)
    assert m, sec
    ends = [j for j in (s.find('<h3', m.end()), s.find('<h2', m.end())) if j > 0]
    end = min(ends) if ends else len(s)
    k = s.find('<div class="iva">', m.end(), end)
    at = s.find('</div>', k) + 6 if k > 0 else end
    s = s[:at] + rpbox(ids) + s[at:]
    placed += 1
s = s.replace('</style>\n<meta name="robots"', '.rpiv{border:1px solid #7da292;border-left:5px solid #163c75;border-radius:8px;padding:6px 12px;margin:10px 0;background:rgba(125,162,146,.12)}'
    '.rpivh{margin:4px 0;font-weight:800;font-size:.8em;letter-spacing:.06em;text-transform:uppercase}'
    'details.rpivp{margin:4px 0;border-top:1px solid rgba(125,162,146,.5)}details.rpivp summary{cursor:pointer;padding:6px 0}'
    '.rpivm{display:block;font-size:.78em;opacity:.85}.rpivm .rpchip{margin-left:6px}.rpivo{font-size:.9em}</style>\n<meta name="robots"', 1)
print('book boxes', placed)
# 12. Full policy text (Hanniel, 12/05: "as much text from the original policies as possible"). OCR of the scans,
#     from make_fulltext.py; shown on demand under each policy on the Reston policies page and in the book boxes.
if FT:
    rep("        '<ul>' + p.key_points.map((k) => '<li>' + mk(k) + '</li>').join('') + '</ul></details>';",
        "        '<ul>' + p.key_points.map((k) => '<li>' + mk(k) + '</li>').join('') + '</ul>' + (rpolFT()[p.id] ? '<details class=\"rpft\" data-id=\"' + esc(p.id) + '\"' + (ftHit ? ' open' : '') + '><summary>Full text (scanned)' + (ftHit ? ' &middot; your search is in here' : '') + '</summary><div class=\"rpftb\"></div></details>' : '') + '</details>';")
    rep("      const hay = (p.title + ' ' + p.id + ' ' + p.category + ' ' + p.key_points.join(' ') + ' ' + (p.open_item || '')).toLowerCase();\n      for (const w of terms) if (hay.indexOf(w) < 0) return;",
        "      const hay = (p.title + ' ' + p.id + ' ' + p.category + ' ' + p.key_points.join(' ') + ' ' + (p.open_item || '')).toLowerCase();\n      let ftHit = false;\n      for (const w of terms) if (hay.indexOf(w) < 0) { if (fts && ftText(p.id).toLowerCase().indexOf(w) >= 0) ftHit = true; else return; }")
    rep("    const cv = ($('#rpc') || {}).value || '', fo",
        "    const fts = ($('#rpf') || {}).checked !== false;\n    const cv = ($('#rpc') || {}).value || '', fo")
    rep("<label><input id=\"rpo\" type=\"checkbox\"> Open items only</label></div>' +",
        "<label><input id=\"rpo\" type=\"checkbox\"> Open items only</label><label><input id=\"rpf\" type=\"checkbox\" checked> Search full text</label></div>' +")
    rep("  function rpolList() {", r"""  let RPFT = null;
  function rpolFT() { if (!RPFT) { const el = document.getElementById('rpolft'); RPFT = el ? JSON.parse(el.textContent) : {}; } return RPFT; }
  function ftText(id) { const v = rpolFT()[id]; if (!v) return ''; if (typeof v === 'string') return v; return v.map((b) => b.tb ? b.tb.map((r) => r.join(' ')).join(' ') : (b.m ? b.m + ' ' : '') + (b.h || b.p || b.li || '')).join('\n'); }
  function rpftFill(d) {
    const v = rpolFT()[d.dataset.id] || '', b = d.querySelector('.rpftb'); if (!b) return;
    const qv = (($('#rpq') || {}).value || '').trim().toLowerCase().split(/\s+/).filter(Boolean);
    const mk = (x) => { x = esc(x); qv.forEach((w) => { const re = new RegExp('(' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi'); x = x.replace(re, '<mark class="hit">$1</mark>'); }); return x; };
    const BUL = /^[*•°®+»«·◦▪o\-–]$/;
    let h = '<p class="rpftn">Machine-read from the paper scans and laid out to follow the printed page: headings, numbered steps, indents, and two-column tables. Expect some misread words, especially where the COPY watermark crosses the text. Approval signatures are left out. Check anything important against the current policy.</p>';
    if (typeof v === 'string') h += v.split(/\n\s*\n/).map((para) => '<p>' + para.split('\n').map(mk).join('<br>') + '</p>').join('');
    else v.forEach((x) => {
      const ind = 'margin-left:' + (1.6 * (x.i || 0)) + 'em';
      if (x.h) h += '<p class="rpfh">' + mk(x.h) + '</p>';
      else if (x.li != null) h += '<div class="rpfli" style="' + ind + '"><span class="rpfm">' + (BUL.test(x.m) ? '&bull;' : esc(x.m)) + '</span><span>' + mk(x.li) + '</span></div>';
      else if (x.tb) {
        const head = x.tb.length && /procedure|steps|key points|rationale/i.test(x.tb[0].join(' ')) && x.tb[0].join(' ').length < 60;
        h += '<div class="rpftw"><table class="rpftt c2' + (x.g ? ' rpftg' : '') + '">' + x.tb.map((r, k) => { const c = head && k === 0 ? 'th' : 'td'; return '<tr>' + r.map((cl) => '<' + c + '>' + mk(cl) + '</' + c + '>').join('') + '</tr>'; }).join('') + '</table></div>';
      } else if (x.p) h += '<p style="' + ind + '">' + mk(x.p) + '</p>';
    });
    b.innerHTML = h;
    d.dataset.done = '1';
  }
  document.addEventListener('toggle', (e) => { const d = e.target; if (d && d.classList && d.classList.contains('rpft') && d.open && !d.dataset.done) rpftFill(d); }, true);
  document.addEventListener('change', (e) => { if (e.target && e.target.id === 'rpf') rpolList(); });
  function rpolList() {""")
    i = s.rfind('<script>')
    s = s[:i] + '<script id="rpolft" type="application/json">' + json.dumps(FT, ensure_ascii=False).replace('</', '<\\/') + '</script>\n' + s[i:]
    s = s.replace('</style>\n<meta name="robots"', 'details.rpft{margin:6px 0 8px;border:1px dashed rgba(125,162,146,.9);border-radius:8px;padding:0 10px}details.rpft summary{cursor:pointer;padding:6px 0;font-weight:700}'
        '.rpftb{font-size:.92em;line-height:1.5;overflow-wrap:anywhere}.rpftb p{margin:.35em 0}.rpfh{font-weight:800;margin-top:.9em!important;letter-spacing:.02em}'
        '.rpfli{display:flex;gap:.5em;margin:.25em 0}.rpfm{flex:0 0 1.9em;text-align:right;font-weight:600}'
        '.rpftw{overflow-x:auto;margin:.5em 0}.rpftt{border-collapse:collapse;width:100%;table-layout:fixed;font-size:.95em}.rpftt td:first-child,.rpftt th:first-child{width:56%}.rpftt.rpftg{table-layout:auto}.rpftt.rpftg td:first-child{width:auto}.rpftt td,.rpftt th{border:1px solid rgba(125,162,146,.7);padding:4px 6px;vertical-align:top;text-align:left}.rpftt th{background:rgba(125,162,146,.18)}'
        '.rpftn{font-size:.85em;opacity:.85;font-style:italic}</style>\n<meta name="robots"', 1)
    print('full text', len(FT))
# 13. Personal front matter (Hanniel, 12/05): Foreword, Preface and Introduction rewritten for this edition;
#     Questions and answers, Recommend this app and Contact the author removed from the menu and About page.
def body_swap(tid, new_body):
    global s
    a = s.index('<template id="' + tid + '">'); h = s.index('</h2>', a) + 5; e = s.index('</template>', h)
    s = s[:h] + new_body + s[e:]
FWD = """
<p>This is your own edition of Bedside Ref, set up for one purpose: learning critical care well on the intensive care unit (ICU) at
Reston Hospital Center, through orientation, the move to nights, and the years after.</p>

<p>The book underneath is the same learning guide and bedside reference, built from national guidelines and
published evidence. What is different here is that the hospital&rsquo;s own rules sit beside it. Wherever the book
says a practice varies between hospitals, a <strong>Reston policy</strong> box now shows the policy that answers the
question: its dates, its key points, and the full text read from the paper copy. The Reston policies page holds all
103 of them in one searchable place.</p>

<p>Use it the way you would use a good preceptor&rsquo;s advice: to know what to look for before a shift, to make
sense of what happened after one, and to look something up in the quiet hour when a question has been bothering
you. Read Part I early. Skim the rest so you know what is in it. Come back to each chapter in the week you need it,
and read the Reston policy box as the last word on how the unit does it.</p>

<p>The most important material here is not the pharmacology. It is Section <a class="xr" href="#s10">10</a>, on
recognizing deterioration, and Sections <a class="xr" href="#s3">3</a> to <a class="xr" href="#s5">5</a>, on how to
get through the first year. Knowledge builds on its own if you stay curious. The habit of escalating early, and the
habit of taking care of the person doing the work, have to be practiced on purpose.</p>

<p>The patient in front of you, the current Reston policy, and the provider&rsquo;s order always come first. This book
is here to help you understand them.</p>"""
body_swap('c0', FWD)
rep("""<p>This is a learning guide and bedside reference for registered nurses starting in an adult intensive care
unit: the precepted orientation (usually 12 to 16 weeks in a nurse residency), the first year of
independent practice on days and nights, and the second and third years, including preparation for the Critical Care Registered Nurse (CCRN)
examination.</p>""", """<p>This is a personal edition of Bedside Ref, a learning guide and bedside reference for registered nurses in an
adult intensive care unit. It is set up for learning on the intensive care unit (ICU) at Reston Hospital Center: the precepted
orientation, the move to nights, and the first years of independent practice. Because it is for learning on the
unit rather than examination prep, the Critical Care Registered Nurse (CCRN) preparation part is hidden from the Contents (search still finds it).</p>""")
rep("""oxygenation, transplantation) are covered for recognition, stabilization, and transfer, and to the depth the
CCRN examination expects.</p>""", """oxygenation, transplantation) are covered for recognition, stabilization, and transfer.</p>

<p><strong>Reston policies are built in.</strong> After each Institutional Variation Alert that has a matching
policy, a <strong>Reston policy</strong> box shows the policy&rsquo;s approval and review dates, its key points, and
its full text read from the paper scans. All 103 policies are also on the <a href="#/policies" data-go="policies">Reston
policies</a> page, searchable by title, key point, or full text. Flags mark policies that still describe Meditech steps and policies with an open question. The summaries are personal study
notes, and the scanned text can contain reading errors, so check numbers against the current policy.</p>

<p><strong>Unit facts the general book does not know.</strong> The unit documents in Expanse, not Meditech. Its renal
replacement therapy is sustained low-efficiency dialysis (SLED), so read the continuous renal replacement therapy (CRRT) material as background. Curos caps are not used.</p>""")
rep("""It has not been reviewed or approved by any hospital, health system, or credentialing body.""",
    """It has not been reviewed or approved by any hospital, health system, or credentialing body, including Reston
Hospital Center. The Reston policy summaries in this edition are personal study notes, not official copies.""")
rep("""<p><strong>Where this guide and your unit disagree, your unit is right.</strong> Where this guide and a
physician order disagree, ask, and escalate if the answer does not resolve your concern.</p></div>""",
    """<p><strong>Where this guide and a current Reston policy disagree, the policy is right.</strong> Where a policy seems out of
step with current practice, ask the charge nurse or educator. Where this guide
and a provider order disagree, ask, and escalate if the answer does not resolve your concern.</p></div>""")
rep("""the crosswalk in Section <a class="xr" href="#s40">32</a> to plan which skills to get signed off on
your next shift.</p>""", """the crosswalk in Section <a class="xr" href="#s40">32</a> to plan which skills to get signed off on
your next shift.</p>
<p>In this edition, read the <strong>Reston policy</strong> box at the end of a topic as part of the topic. The book
explains the why; the box tells you how the unit actually does it. When something on a shift sends you to a policy,
search the <a href="#/policies" data-go="policies">Reston policies</a> page and then read the chapter it belongs
to.</p>""")
rep("""<p>The guide is in <strong>8 parts</strong>. Each part opens""",
    """<p>The guide is in <strong>8 parts</strong>, 7 of them shown in this edition. Each part opens""")
rep("""<td>The examination and the Synergy Model, test-plan topics not covered elsewhere, an item-by-item coverage map,
and thinking across systems.</td></tr>""", """<td>Hidden from the Contents in this edition, which is for learning on the unit rather than examination prep. Search and
cross-references still reach it.</td></tr>""")
rep("""<tr><td><strong>Back matter</strong></td>""", """<tr><td><strong>Reston policies</strong></td><td>Own page</td>
<td>All 103 Reston Hospital Center policies with dates, key points, and full scanned text, on their own
<a href="#/policies" data-go="policies">page</a> and in a box at each matching Institutional Variation Alert.</td></tr>
<tr><td><strong>Back matter</strong></td>""")
# menu and About page: no Questions and answers, Recommend this app or Contact the author
s, n = re.subn(r'\s*<button class="dplain" data-go="faq"><span>Questions and answers</span></button>', '', s); assert n == 1
s, n = re.subn(r'\s*<button class="dplain" data-act="recommend"><span>Recommend this app</span></button>', '', s); assert n == 1
s, n = re.subn(r'\s*<button class="dplain" data-act="feedback"><span>Contact the author</span></button>', '', s); assert n == 1
s, n = re.subn(r'<h3>Recommend This App</h3>.*?(?=<h3>)', '', s, count=1, flags=re.S); assert n == 1
s, n = re.subn(r'<h3>Contact the Author</h3>.*?(?=<h3>)', '', s, count=1, flags=re.S); assert n == 1
s, n = re.subn(r' &middot; <a href="#" data-act="feedback"[^>]*>Contact the author</a>', '', s); assert n >= 1
print('front matter and menu done')
# 14. Unit uses SLED (Hanniel's unit facts): red-flag cards name SLED where the public text says kidney replacement therapy.
rep('<td>Diuretic or kidney replacement therapy question</td>', '<td>Diuretic or SLED question</td>')
rep('<td>Kidney replacement therapy question</td>', '<td>SLED question (the unit&rsquo;s kidney replacement therapy)</td>')
for _cell, _old, _new in [('<td>Diuretic or SLED question</td>', 'Abbreviations: MAP, mean arterial pressure.</p>', 'Abbreviations: MAP, mean arterial pressure; SLED, sustained low-efficiency dialysis.</p>'),
                          ('<td>SLED question (the unit&rsquo;s kidney replacement therapy)</td>', 'Abbreviations: BP, blood pressure.</p>', 'Abbreviations: BP, blood pressure; SLED, sustained low-efficiency dialysis.</p>')]:
    _i = s.index(_cell); _t = s.index('</table>', _i); _n = s.index('<p class="tabnote">', _t)
    assert _n - _t < 20 and s.startswith(_old, _n + len('<p class="tabnote">')), _cell
    s = s[:_n] + '<p class="tabnote">' + _new + s[_n + len('<p class="tabnote">') + len(_old):]
# 15. Personal app (Hanniel 12/06): no "Report" button on selected text (it emailed the author).
rep('<button class="sbtn" id="selCopy">Copy</button><button class="sbtn" id="selReport">Report</button>', '<button class="sbtn" id="selCopy">Copy</button>')
s, n = re.subn(r'<details class="qa"><summary>How do I report an error or ask a question\?</summary>.*?</details>\n?', '', s, count=1, flags=re.S); assert n == 1
# 17. Reston unit fact (Hanniel's unit): 16.7 keeps "your unit doesn't do open hearts or transplants"; the General app made it neutral 12/11.
s = s.replace("failure evaluation. If PA catheters are rare where you work, treat this section as", "failure evaluation. Because your unit does not take patients after open-heart surgery or transplant, treat this section as")
# 22. Reston residency is 13 weeks: undo the General-only orientation wording from public ED1 (12/14).
for _o, _n in [('learn in orientation is escalation.', 'learn in 13 weeks is escalation.'),
               ('Your weeks with a preceptor will follow', 'Your 13 weeks with a preceptor will follow'),
               ('you will develop in orientation is', 'you will develop in 13 weeks is'),
               ('only one of them is achievable by the end of orientation.', 'only one of them is achievable in 13 weeks.'),
               ('The six things that matter most in your first weeks', 'The six things that matter most in your first 13 weeks')]:
    s = s.replace(_o, _n)
s = re.sub(r'<tr><td>Throughout</td><td><strong>Changed</strong></td><td>Orientation length is no longer given as 13 weeks[^<]*</td></tr>', '', s)
# 22b. Public ED2/ED3 (12/14) General-only orientation wording: Reston keeps 13 weeks.
# 22c. Public ED5 (12/14, AMA pass): title-cased heading, Section 44 focus row, its REV row.
s = s.replace('The 6 Things That Matter Most in Your First Weeks', 'The 6 Things That Matter Most in Your First 13 Weeks')
s = s.replace('<tr><td>Orientation</td><td>Safe routines, assessment, drips,', '<tr><td>Orientation (weeks 1 to 13)</td><td>Safe routines, assessment, drips,')
s = s.replace('<tr><td>44</td><td><strong>Changed</strong></td><td>The focus table row reads \u201cOrientation\u201d without a fixed number of weeks.</td></tr>\n', '')
s = s.replace('heparin in dialysis circuits (hemodialysis [HD], SLED, or CRRT)', 'heparin in dialysis (SLED) circuits')
s = s.replace(',"Part I no longer assumes a 13-week orientation: the week-by-week plan is now an example you can fit to your own program."', '')
s, _k = re.subn(r'<tr><td>1, 3, 6</td><td><strong>Changed</strong></td><td>Orientation length is no longer fixed at 13 weeks:.*?</td></tr>\n?', '', s, flags=re.S)
for _o, _n in [('How Orientation Will Actually Unfold', 'How the 13 Weeks Will Actually Unfold'),
               ('Top 10 Tips for Orientation', 'Top 10 Tips for Your First 13 Weeks'),
               ('Your Orientation Study Plan', 'Your 13-Week Study Plan'),
               ('your orientation study plan (6)', 'your 13-week study plan (6)'),
               ('If you are still feeling behind at the end of orientation, you are on schedule.', 'If you are still feeling behind at week 13, you are on schedule.'),
               ("you're still feeling behind at the end of orientation, you are on schedule, not failing.", "you're still feeling behind at week 13, you are on schedule, not failing."),
               ('if you still feel behind at the end of orientation, you are on schedule.', 'if you still feel behind at week 13, you are on schedule.'),
               ('What orientation will actually look like', 'What the 13 weeks will actually look like'),
               ('Build those deliberately during orientation, because', 'Build those deliberately in the first 13 weeks, because'),
               ('you will develop in\norientation is not titration', 'you will develop in\n13 weeks is not titration'),
               ('</strong> Orientation does\nnot produce a comfortable nurse.', '</strong> Thirteen weeks of orientation does\nnot produce a comfortable nurse.'),
               (' The table uses a 13-week program as the example; stretch or compress the weeks to fit yours.', '')]:
    s = s.replace(_o, _n)
# 19. Reston unit uses SLED: 22.50 keeps "heparin in dialysis (SLED) circuits" (General says "HD, SLED or CRRT" since 12/13 build 2018).
s = s.replace("heparin in dialysis circuits (HD, SLED or CRRT)", "heparin in dialysis (SLED) circuits")
s = s.replace('<tr><td>22</td><td><strong>Changed</strong></td><td><a class="xr" href="#x22-50">22.50</a>: stopping heparin names dialysis circuits of any kind (HD, SLED or CRRT).</td></tr>\n', '')
# 21b. Scan links on the Reston policies page, and the service worker must not treat a scan as the app page.
if SC:
    old = """<div class="rpftb"></div></details>' : '') + '</details>';"""
    assert s.count(old) == 1, s.count(old)
    s = s.replace(old, """<div class="rpftb"></div></details>' : '') + (RPSC[p.id] ? '<p class="rpscan"><a href="scans/' + esc(p.id) + '.pdf" target="_blank" rel="noopener">View the scan</a> <span>(' + RPSC[p.id] + ')</span></p>' : '') + '</details>';""")
    assert s.count('  function rpolList() {') == 1
    s = s.replace('  function rpolList() {', '  const RPSC = ' + json.dumps(SC) + ';\n  function rpolList() {')
    s = s.replace('</style>\n<meta name="robots"', '.rpscan{margin:6px 0}.rpscan a{font-weight:700}.rpscan span{font-size:.85em;opacity:.8}</style>\n<meta name="robots"', 1)
    swp = os.path.join(os.path.dirname(os.path.abspath(out)), 'sw.js')
    if os.path.exists(swp):
        w = open(swp, encoding='utf-8').read()
        a = "  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;\n"
        g = "  if (/\\/scans\\/[^/]+\\.pdf$/.test(new URL(req.url).pathname)) return;   // Reston: scanned policies load from the network\n"
        if g not in w:
            assert w.count(a) == 1
            w = w.replace(a, a + g); open(swp, 'w', encoding='utf-8').write(w)
    print('scans linked', len(SC))
# 24. Reston is hosted only on GitHub Pages (its own github.io site), so the privacy text keeps the one-host wording
#     (General names Cloudflare for app.vantageinfusions.com since build 2026-12-15.1227). Contact, Report and
#     Recommend are removed in Reston (step 13/15), so its What's new line keeps only what applies here.
for _o, _n in [('the services that host the app (GitHub Pages, and Cloudflare for app.vantageinfusions.com) log visitors’ IP addresses for security, under their own privacy policies.',
                'the service that hosts the app (GitHub Pages) logs visitors’ IP addresses for security, under its own privacy policy.'),
               ('the services that host the app (GitHub Pages, and Cloudflare for app.vantageinfusions.com) log visitors’ IP addresses for security, under the GitHub and Cloudflare privacy policies.',
                'the service that hosts the app (GitHub Pages) logs visitors’ IP addresses for security, under the GitHub privacy statement.'),
               ('Contact the author and Report now open an email to admin@vantageinfusions.com, the publisher’s address. The privacy policy is now online at vantageinfusions.com, and Recommend this app and printed pages give the new web address, app.vantageinfusions.com.',
                'The privacy policy is now online at vantageinfusions.com, and printed pages give the public Bedside Ref web address, app.vantageinfusions.com.')]:
    s = s.replace(_o, _n)
# 25. Reston has no iPhone app: drop What's new items about it (General build 2026-12-16.0155 items 3 and 7).
s = re.sub(r',"In the iPhone app, [^"]*"', '', s)
# 26. Copy-and-paste answer pages (personal build only). Each set is its own page in the menu, under Reston policies.
#     Each answer and each labeled part has a Copy button that copies plain text only, exactly as shown.
#     - MyPath answers (Hanniel 12/16: "I need to copy and paste the information into MyPath"): his Stage 3 critical
#       thinking answers, de-identified; route #/mypath; data mypath_stage3.json.
#     - Self-evaluation answers (Hanniel 12/21: "Add these responses to Reston Bedside Ref"): the Overall section of
#       his 2026 performance plan self-evaluation; route #/selfeval; data self_eval.json.
#     - End of shift note (Hanniel 12/22, temporary: he types it into Expanse at work, then asks for it to be removed;
#       already de-identified, add nothing); route #/eosnote; data end_of_shift_note.json. Remove = delete the file.
#     A set whose data file is missing is skipped. Optional data keys: copy_all (show Copy all), numbered (false hides 1., 2.), copy_section + section_label (a copy button under each section heading), and per question
#     section / section_note (a heading before the first question of each section; numbering restarts per section).
_here = _os.path.dirname(_os.path.abspath(__file__))
ANSETS = []   # (key, route, ch, menu label, menu note, file)
for _k, _r, _c, _lab, _note, _f in [('mp', 'mypath', -15, 'MyPath answers', 'Stage 3 critical thinking, tap to copy', 'mypath_stage3.json'),
                                    ('se', 'selfeval', -16, 'Self-evaluation answers', 'Performance plan, Overall, tap to copy', 'self_eval.json'),
                                    ('eos', 'eosnote', -17, 'End of shift note', 'Temporary, tap to copy', 'end_of_shift_note.json')]:
    _p = _os.path.join(_here, _f)
    if _os.path.exists(_p):
        _d = json.load(open(_p, encoding='utf-8')); _d['page'] = _lab
        ANSETS.append((_k, _r, _c, _lab, _note, _d))
MP = {'as_of': max([a[5].get('as_of', '') for a in ANSETS] or [''])} if ANSETS else None   # step 23 reads MP['as_of']
if ANSETS:
    _ic = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
           '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/></svg>')
    _pb = '<span>Reston policies</span><small>All 103: summaries and full text</small></button>'
    rep(_pb, _pb + ''.join('\n    <button data-go="' + r + '">' + _ic + '<span>' + lab + '</span><small>' + note + '</small></button>' for k, r, c, lab, note, d in ANSETS))
    rep("    if (h === 'policies') return { ch: -14 };", "    if (h === 'policies') return { ch: -14 };" + ''.join("\n    if (h === '%s') return { ch: %d };" % (r, c) for k, r, c, lab, note, d in ANSETS))
    rep("    if (r.ch === -14) { renderPolicies(); updateBack(); return; }", "    if (r.ch === -14) { renderPolicies(); updateBack(); return; }" + ''.join("\n    if (r.ch === %d) { renderAnswers('%s'); updateBack(); return; }" % (c, k) for k, r, c, lab, note, d in ANSETS))
    rep("g.dataset.go === 'policies' || g.dataset.go === 'mock'", "g.dataset.go === 'policies' || " + ''.join("g.dataset.go === '%s' || " % r for k, r, c, lab, note, d in ANSETS) + "g.dataset.go === 'mock'")
    MJS = r"""
  // ---------- Copy-and-paste answer pages (personal build only; added by personal_build.py step 26) ----------
  let ANS = null;
  function ansData(k) { if (!ANS) { const el = document.getElementById('ansdata'); ANS = el ? JSON.parse(el.textContent) : {}; } return ANS[k] || { questions: [] }; }
  const mpPart = (p) => p.label ? (p.text.indexOf('\n') >= 0 ? p.label + ':\n' + p.text : p.label + ': ' + p.text) : p.text;
  const mpAnswer = (q) => q.parts.map(mpPart).join('\n\n');
  function mpCopyText(t) {
    const fb = () => { const ta = document.createElement('textarea'); ta.value = t; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0;font-size:16px';
      document.body.appendChild(ta); ta.focus(); ta.setSelectionRange(0, t.length); let ok = false; try { ok = document.execCommand('copy'); } catch (er) {} ta.remove(); return ok; };
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(t).then(() => true, () => fb());
    return Promise.resolve(fb());
  }
  function renderAnswers(set) {
    cur = -1;
    const D = ansData(set), ttl = D.page || 'Answers', where = D.where || 'the form';
    $('#bartitle').textContent = ttl; document.title = ttl + ' | Reston Bedside Ref';
    const cb = (k, lab, aria) => '<button class="mpcopy" type="button" data-set="' + set + '" data-mp="' + k + '" aria-label="' + esc(aria) + '">' + lab + '</button>';
    let h = '<h2><span class="h2ttl">' + esc(ttl) + '</span></h2>' +
      (D.intro ? '<p class="rvnote">' + esc(D.intro) + '</p>' : '') +
      '<p class="rvnote">Tap <b>Copy</b>, then paste into the matching box in ' + esc(where) + '. It copies plain text only, exactly as shown here. You can also press and hold to select part of an answer.</p>' +
      (D.copy_all ? '<div class="ui mpall">' + cb('all', D.all_label || 'Copy all ' + D.questions.length + ' answers', D.all_label || 'Copy all answers') + '</div>' : '');
    let sec = '';
    D.questions.forEach((q, i) => {
      const multi = q.parts.length > 1;
      if (q.section && q.section !== sec) { sec = q.section; h += '<h3 class="mpsec">' + esc(sec) + '</h3>' + (q.section_note ? '<p class="rvnote">' + esc(q.section_note) + '</p>' : '') + (D.copy_section ? '<div class="ui mpall">' + cb('sec:' + i, D.section_label || 'Copy this section', (D.section_label || 'Copy this section') + ': ' + sec) + '</div>' : ''); }
      h += '<section class="mpq" id="mpq' + (i + 1) + '"><div class="mphead"><h3>' + (D.numbered === false ? '' : q.n + '. ') + esc(q.title) + '</h3>' + cb(String(i), 'Copy', 'Copy answer ' + q.n) + '</div>';
      q.parts.forEach((p, j) => {
        h += '<div class="mppart"><div class="mptext">' + (p.label ? '<b>' + esc(p.label) + ':</b>' + (p.text.indexOf('\n') >= 0 ? '\n' : ' ') : '') + esc(p.text) + '</div>' +
          (multi ? '<div class="mpbar ui">' + cb(i + '.' + j, 'Copy part', 'Copy ' + (p.label || 'first part') + ', answer ' + q.n) + '</div>' : '') + '</div>';
      });
      h += '</section>';
    });
    page.innerHTML = '<div id="content" class="terms about review mppage">' + h + '</div><div class="chnav ui"><button data-act="home"><small>&larr; Back to</small><b>Home</b></button></div>';
    markToc(-1); $('#prog i').style.width = '0'; window.scrollTo(0, 0);
  }
  document.addEventListener('click', (e) => {
    const b = e.target.closest && e.target.closest('.mpcopy'); if (!b) return;
    const D = ansData(b.dataset.set), k = b.dataset.mp; let t = '';
    if (k.indexOf('sec:') === 0) { const s0 = D.questions[+k.slice(4)].section; t = D.questions.filter((q) => q.section === s0).map((q) => (D.numbered === false ? q.title + ':' : q.n + '. ' + q.title) + '\n' + mpAnswer(q)).join('\n\n'); }
    else if (k === 'all') t = D.questions.map((q) => (D.numbered === false ? q.title + ':' : q.n + '. ' + q.title) + '\n' + mpAnswer(q)).join('\n\n');
    else if (k.indexOf('.') > 0) { const [i, j] = k.split('.').map(Number); t = mpPart(D.questions[i].parts[j]); }
    else t = mpAnswer(D.questions[+k]);
    mpCopyText(t).then((ok) => {
      document.querySelectorAll('.mpcopy.done').forEach((x) => { x.classList.remove('done'); x.textContent = x.dataset.lab; });
      if (!b.dataset.lab) b.dataset.lab = b.textContent;
      if (ok) { b.classList.add('done'); b.textContent = 'Copied'; toast('Copied. Paste it into ' + (D.where || 'the form') + '.'); setTimeout(() => { b.classList.remove('done'); b.textContent = b.dataset.lab; }, 2500); }
      else toast('Could not copy. Press and hold the text to select it instead.');
    });
  });
"""
    rep("  let unitT = 0;", MJS + "  let unitT = 0;")
    rep('</style>\n<meta name="robots"',
        '.mpall{margin:10px 0 4px}.mpq{border:1px solid currentColor;border-radius:12px;padding:4px 12px 10px;margin:14px 0}'
        '.mphead{display:flex;align-items:center;justify-content:space-between;gap:10px}'
        '#content.terms h3.mpsec{margin:1.4em 0 .2em;font-size:1.2em}#content.terms .mphead h3{margin:.6em 0 .3em}.mppart{margin:8px 0 0}.mppart+.mppart{border-top:1px dashed currentColor;padding-top:8px}.mpbar{display:flex;justify-content:flex-end;margin-top:6px}'
        '.mptext{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.5;-webkit-user-select:text;user-select:text}'
        '.mpcopy{flex:none;font:inherit;font-size:max(15px,.9em);font-weight:700;min-height:44px;min-width:72px;padding:0 14px;border:1.5px solid currentColor;border-radius:999px;background:transparent;color:inherit;cursor:pointer}'
        '.mpbar .mpcopy{min-height:40px;font-size:max(14px,.82em);font-weight:600;padding:0 12px}'
        '.mpcopy.done{background:var(--fg);color:var(--bg)}</style>\n<meta name="robots"')
    _i = s.rfind('<script>')
    s = s[:_i] + '<script id="ansdata" type="application/json">' + json.dumps({a[0]: a[5] for a in ANSETS}, ensure_ascii=False).replace('</', '<\\/') + '</script>\n' + s[_i:]
    print('answer pages', [(a[1], len(a[5]['questions'])) for a in ANSETS])
# 27. Stage 4 study map (Hanniel 12/29: "Yes. As much as you can add would be outstanding."): the MyPath Consolidated
#     Stage 4 items with tap-through links to the sections that cover them, and the questions only the unit can answer.
#     Route #/stage4; data stage4.json. It carries no name and no rating (the site is public). Ticks stay on the device.
_p = _os.path.join(_here, 'stage4.json')
if _os.path.exists(_p):
    ST4 = json.load(open(_p, encoding='utf-8'))
    for _g in ST4['groups']:
        for _it in _g['items']:
            for _l in _it['links']: assert 'id="' + _l[1] + '"' in s, _l
    MP = {'as_of': max((MP or {}).get('as_of', ''), ST4.get('as_of', ''))}
    _n4 = sum(len(g['items']) for g in ST4['groups'])
    _ck = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
           '<path d="M4 6l1.5 1.5L8 5"/><path d="M4 13l1.5 1.5L8 12"/><path d="M4 20l1.5 1.5L8 19"/><path d="M12 6.5h8"/><path d="M12 13.5h8"/><path d="M12 20.5h8"/></svg>')
    _pb = '<span>Reston policies</span><small>All 103: summaries and full text</small></button>'
    rep(_pb, _pb + '\n    <button data-go="stage4">' + _ck + '<span>' + ST4['title'] + '</span><small>' + str(_n4) + ' items, tap to open the section</small></button>')
    rep("    if (h === 'policies') return { ch: -14 };", "    if (h === 'policies') return { ch: -14 };\n    if (h === 'stage4') return { ch: -18 };")
    rep("    if (r.ch === -14) { renderPolicies(); updateBack(); return; }", "    if (r.ch === -14) { renderPolicies(); updateBack(); return; }\n    if (r.ch === -18) { renderStage4(); updateBack(); return; }")
    rep("g.dataset.go === 'policies' || ", "g.dataset.go === 'policies' || g.dataset.go === 'stage4' || ")
    SJS = r"""
  // ---------- Stage 4 study map (personal build only; added by personal_build.py step 27) ----------
  const S4K = 'bref.stage4';
  const s4get = () => { try { return JSON.parse(localStorage.getItem(S4K)) || {}; } catch (er) { return {}; } };
  function s4count() { const o = s4get(), n = document.querySelectorAll('.s4ck').length, d = [...document.querySelectorAll('.s4ck')].filter((c) => o[c.dataset.k]).length; const el = $('#s4n'); if (el) el.textContent = d + ' of ' + n + ' reviewed'; }
  function renderStage4() {
    cur = -1;
    const el = document.getElementById('st4data'), D = JSON.parse(el.textContent), o = s4get();
    $('#bartitle').textContent = D.title; document.title = D.title + ' | Reston Bedside Ref';
    let h = '<h2><span class="h2ttl">' + esc(D.title) + '</span></h2><p class="rvnote">' + esc(D.intro) + '</p><p class="s4n" id="s4n" role="status"></p>';
    D.groups.forEach((g) => {
      h += '<h3>' + esc(g.h) + ' (' + g.items.length + ')</h3><ul class="s4l">';
      g.items.forEach((it) => {
        h += '<li><label class="s4t"><input type="checkbox" class="s4ck" data-k="' + esc(it.t) + '"' + (o[it.t] ? ' checked' : '') + '><b>' + esc(it.t) + '</b></label>' + (it.pol ? ' <span class="rpchip">Policy</span>' : '') +
          (it.note ? '<p class="s4note">' + esc(it.note) + '</p>' : '') +
          '<p class="s4a">' + it.links.map((l) => '<a href="#' + l[1] + '">' + esc(l[0]) + '</a>').join('') + '</p></li>';
      });
      h += '</ul>';
    });
    h += '<h3>Ask your unit (' + D.ask.length + ')</h3><p>' + esc(D.ask_intro) + '</p><ol>' + D.ask.map((q) => '<li>' + esc(q) + '</li>').join('') + '</ol><p class="s4a"><a href="#/unit" data-go="unit">Open My unit</a><a href="#/policies" data-go="policies">Open Reston policies</a></p>';
    page.innerHTML = '<div id="content" class="terms about review s4page">' + h + '</div><div class="chnav ui"><button data-act="home"><small>&larr; Back to</small><b>Home</b></button></div>';
    markToc(-1); $('#prog i').style.width = '0'; window.scrollTo(0, 0); s4count();
  }
  document.addEventListener('change', (e) => {
    const c = e.target; if (!c.classList || !c.classList.contains('s4ck')) return;
    const o = s4get(); if (c.checked) o[c.dataset.k] = 1; else delete o[c.dataset.k];
    try { localStorage.setItem(S4K, JSON.stringify(o)); } catch (er) {} s4count();
  });
"""
    rep("  let unitT = 0;", SJS + "  let unitT = 0;")
    rep('</style>\n<meta name="robots"',
        '#content .s4l{list-style:none;padding:0!important;margin:8px 0!important}#content .s4l>li::before{content:none}#content .s4l>li{border:1px solid #7da292;border-radius:12px;padding:6px 12px 8px;margin:8px 0;background:var(--card,transparent)}'
        '.s4t{display:inline-flex;align-items:center;gap:10px;min-height:44px;cursor:pointer}.s4t input{width:22px;height:22px;flex:none;margin:0}'
        '.s4note{margin:0 0 4px!important;font-size:.9em}.s4n{font-weight:700}'
        '.s4a{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 6px!important}.s4a a{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border:1.5px solid currentColor;border-radius:999px;font-weight:700;text-decoration:none}'
        '.rnote ul{margin:.3em 0 .5em}</style>\n<meta name="robots"')
    _i = s.rfind('<script>')
    s = s[:_i] + '<script id="st4data" type="application/json">' + json.dumps(ST4, ensure_ascii=False).replace('</', '<\\/') + '</script>\n' + s[_i:]
    # What's new: one Reston line on top of the newest General entry
    _k = s.index('"items":[', s.index('"news":[{')) + len('"items":[')
    s = s[:_k] + '"The menu has a new page, ' + ST4['title'] + ', with a link to the sections that cover each item. New \u201cAt Reston\u201d boxes list what the policies say and what to ask your unit.",' + s[_k:]
    print('stage 4 map', _n4, 'items')
# 28. "At Reston" boxes (12/29): what the Reston policies say about 6 topics that have no Reston procedure of their own,
#     and what is still unknown. They follow the Reston policy box (step 11), or the Institutional Variation Alert.
_p = _os.path.join(_here, 'reston_notes.json')
if _os.path.exists(_p):
    for _sec, _n in json.load(open(_p, encoding='utf-8')).items():
        _m = re.search(r'<h3[^>]*\bid="' + re.escape(_sec) + '"', s); assert _m, _sec
        _end = min(j for j in (s.find('<h3', _m.end()), s.find('<h2', _m.end())) if j > 0)
        _k = s.find('<div class="rpiv">', _m.end(), _end)
        if _k < 0: _k = s.find('<div class="iva">', _m.end(), _end)
        assert _k > 0, _sec
        _d, _at = 0, 0
        for _x in re.compile(r'<(/?)div\b[^>]*>').finditer(s, _k):
            _d += -1 if _x.group(1) else 1
            if _d == 0: _at = _x.end(); break
        s = s[:_at] + '<div class="rpiv rnote"><p class="rpivh">At Reston</p><ul>' + ''.join('<li>' + t + '</li>' for t in _n['items']) + '</ul></div>' + s[_at:]
        print('At Reston box', _sec)
# 20. Policy counts come from the data (they read "103" before the 12/13 batch).
NPOL = str(len(D['policies']))
for a in ('All 103: summaries and full text', 'All 103, searchable', '103 of them in one searchable place', 'All 103 policies are also on', 'All 103 Reston Hospital Center policies'):
    s = s.replace(a, a.replace('103', NPOL))
open(out, 'w', encoding='utf-8').write(s)
# 23. Reston-only data changes (new policies) must reach installed copies too: the cache version carries the
#     Reston data date, so a rebuild with new policies on the same public build still updates phones.
#     The answer pages' dates count too (step 26): the latest date is used.
swp = os.path.join(os.path.dirname(os.path.abspath(out)), 'sw.js')
if os.path.exists(swp):
    import re as _re
    w = open(swp, encoding='utf-8').read()
    w2, n = _re.subn(r"const VERSION = '([0-9.\-]+?)(?:-r[0-9\-]+)?';", lambda m: "const VERSION = '%s-r%s';" % (m.group(1), max(D.get('as_of', ''), (MP or {}).get('as_of', ''))), w, count=1)
    assert n == 1
    open(swp, 'w', encoding='utf-8').write(w2)
man = os.path.join(os.path.dirname(os.path.abspath(out)), 'manifest.webmanifest')
if os.path.exists(man):
    M = json.load(open(man, encoding='utf-8'))
    M['name'] = 'Reston Bedside Ref'; M['short_name'] = 'Reston Bedside Ref'; M['theme_color'] = M['background_color'] = '#163c75'
    json.dump(M, open(man, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('ok', len(s), D.get('count'))
