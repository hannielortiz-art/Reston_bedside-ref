# addtext.py <scans_dir> <scanpages.json> <redact.json> <tsvdir>... : add invisible OCR text to each scan PDF, skipping redacted areas
import sys,json,os,csv,fitz
sd,sp,rd=sys.argv[1:4]; tdirs=sys.argv[4:]
S=json.load(open(sp)); R=json.load(open(rd))
def tsv(f,p):
    for d in tdirs:
        q=f'{d}/{f}/p{p:03d}.tsv'
        if os.path.exists(q): return q
def words(q):
    W=[];pw=ph=None
    with open(q,newline='') as fh:
        for r in csv.DictReader(fh,delimiter='\t',quoting=csv.QUOTE_NONE):
            try: lv=int(r['level'])
            except: continue
            if lv==1: pw,ph=int(r['width']),int(r['height'])
            if lv==5 and (r.get('text') or '').strip() and float(r['conf'])>=0:
                W.append((int(r['left']),int(r['top']),int(r['width']),int(r['height']),r['text'].strip()))
    return pw,ph,W
tot=0;skip=0
for i,pp in S.items():
    fn=f'{sd}/{i}.pdf'; doc=fitz.open(fn)
    assert len(doc)==len(pp),(i,len(doc),len(pp))
    for pg,(f,p) in zip(doc,pp):
        pw,ph,W=words(tsv(f,p)); k=pg.rect.width/pw
        boxes=R.get(f,{}).get(str(p),[])
        for x,y,w,h,t in W:
            cx,cy=x+w/2,y+h/2
            if any(b[0]<=cx<=b[2] and b[1]<=cy<=b[3] for b in boxes): skip+=1; continue
            fs=max(3,h*k*0.9); tw=fitz.get_text_length(t,fontname='helv',fontsize=fs)
            pg.insert_text((x*k,(y+h)*k),t,fontsize=fs,fontname='helv',render_mode=3,morph=(fitz.Point(x*k,(y+h)*k),fitz.Matrix(max(0.05,w*k/tw) if tw else 1,1)))
            tot+=1
    doc.save(fn+'.tmp',garbage=3,deflate=True); doc.close(); os.replace(fn+'.tmp',fn)
print('words',tot,'skipped in redacted areas',skip)
