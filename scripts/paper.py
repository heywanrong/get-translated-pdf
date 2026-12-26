#!/usr/bin/env python3
"""Local layout-preserving PDF translation. Translation text comes from the agent."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from statistics import median
from unicodedata import normalize

sys.dont_write_bytecode = True
try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        sys.exit("Run with a Python containing PyMuPDF >= 1.24.2.")
if not hasattr(fitz, "VersionBind") or tuple(map(int,fitz.VersionBind.split('.')[:3])) < (1,24,2):
    sys.exit("Use PyMuPDF >= 1.24.2 (not the unrelated package named fitz).")

HERE = Path(__file__).resolve().parent
REF = re.compile(r'^(?:[0-9IVX.]+\s*[|.:)]?\s*)?(?:references(?: cited)?|bibliography|literature cited|works cited|参考文献|參考文獻|引用文献|참고\s*문헌|références(?: bibliographiques)?|literatur(?:verzeichnis)?|bibliograf[ií]a|referências|referencias(?: bibliográficas)?|библиография|список литературы|المراجع)\s*[:.]?$', re.I)
AFTER = re.compile(r'^(?:appendi(?:x|ces)\b|supplement(?:ary|al)? (?:material|information)|supporting information|acknowledg[e]?ments?\s*$|author contributions\s*$|abbreviations\s*$|附录|附錄|付録|補足資料|부록|annexes?\b|anhang\b|ap[eéê]ndice|приложение|الملحق)',re.I)
CITE = re.compile(r'\[\s*\d+(?:\s*[,，–—-]\s*\d+)*\s*\]')
def load(f):
    return json.loads(f.read_text(encoding="utf-8"))
def save(f, obj):
    f.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda:file.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()
def require(test, msg):
    if not test:
        raise ValueError(msg)
def compact(ids):
    spans = []
    for i in sorted(ids):
        if spans and i == spans[-1][1]+1:
            spans[-1][1] = i
        else:
            spans.append([i,i])
    return ",".join(str(a) if a==b else f"{a}-{b}" for a,b in spans)
def expand(spec, count):
    ids = []
    for part in spec.split(","):
        if part == "*":
            ids += list(range(count))
            continue
        a, sep, b = part.partition("-")
        start, end = int(a), count-1 if b=="*" else int(b if sep else a)
        require(0 <= start <= end < count, f"Bad line range {spec}, page has {count} lines")
        ids.extend(range(start,end+1))
    require(ids==sorted(set(ids)), "Ranges must be ordered and distinct: "+spec)
    return ids
def backend():
    override=os.environ.get("PDF_REPORTLAB_PYTHON")
    bundled=Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
    candidates=[override] if override else [sys.executable,str(bundled),shutil.which("python3")]
    for exe in dict.fromkeys(candidates):
        if exe and Path(exe).is_file() and not subprocess.run([exe,"-B","-c","from reportlab.pdfbase.ttfonts import TTFont"],capture_output=True).returncode:
            return exe
    raise ValueError("ReportLab unavailable. Set PDF_REPORTLAB_PYTHON to an interpreter path with reportlab.")
def extract(page):
    result=[]
    blocks=page.get_text("dict",flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)["blocks"]
    for bi, block in enumerate(blocks):
        for line in block.get("lines",[]):
            spans=line["spans"]
            text="".join(s["text"] for s in spans).strip()
            if not text:
                continue
            main=max(spans,key=lambda s:len(s["text"].strip()))
            sz=main["size"]
            blue=any((s['color'] & 255) > ((s['color'] >> 16) & 255)+40 for s in spans)
            strips=[]
            for sp in spans:
                if not sp["text"].strip():
                    continue
                x,_,r,_=sp["bbox"]
                y=sp["origin"][1]
                if r>x+.02:
                    strips.append([x+.01,y-sp["size"]*.54,r-.01,y-sp["size"]*.19])
            result.append(dict(b=bi,t=text,rect=line["bbox"],size=sz,
                cy=main["origin"][1]-.34*sz,font=main["font"],color=main["color"],
                blue=blue,bold=bool(main["flags"]&16),vertical=abs(line["dir"][1])>.01 or line["dir"][0]<0,
                strips=strips))
    return result
def boundary_key(l, height):
    if .09*height<l["cy"]<.91*height or len(l["t"])>160:
        return None
    return (round(l["cy"]/height*100),re.sub(r'\d+','#',l['t']))
def language(value):
    names = load(HERE / "languages.json")
    key = value.strip().lower().replace("_", "-")
    if value.strip() in names:
        return key
    for code, labels in names.items():
        if value.strip() in labels:
            return code
    if key in names:
        return key
    for code, labels in names.items():
        if value.strip().casefold() in (s.casefold() for s in labels):
            return code
    # Preserve locale/script requests in filenames without counting variants as languages.
    if key.split("-")[0] in names and re.fullmatch(r"[a-z]{2,3}(?:-[a-z]{4})?(?:-[a-z]{2}|-[0-9]{3})?", key):
        return key
    raise ValueError("Unknown target. Run 'paper.py languages' and select a language code.")

def translations(w, m):
    target = language(m.get("target", "zh"))
    files = list(w.glob(f"*.{target}.txt"))
    if target == "zh":
        files.extend(w.glob("*.zh"))  # v1.0 work directories
    return sorted(files)

def prepare(src,w,target=None):
    code = language(target or "zh")
    name = load(HERE / "languages.json")[code.split("-")[0]][0]
    filename = f"translation.{code}.txt" if target else "translation.zh"
    src=src.resolve()
    require(src.is_file(),"PDF not found")
    require(not w.exists() or not any(w.iterdir()),"Choose an empty new work directory. Existing jobs can resume with audit/build.")
    try:
        print("ReportLab:", backend())
    except ValueError:
        print("ReportLab unavailable, using MuPDF layout.")
    doc=fitz.open(src)
    require(doc.is_pdf and not doc.needs_pass and len(doc)>0,"Provide an accessible, unlocked PDF.")
    require(not any(p.rotation for p in doc),"Rotated pages: normalize rotation on a separate working PDF before preparing.")
    w.mkdir(parents=True,exist_ok=True)
    raster=w/"pages"
    raster.mkdir()
    stats=Counter()
    pages=[]
    for n,p in enumerate(doc,1):
        lines=extract(p)
        width,height=p.rect.width,p.rect.height
        notes=[]
        images=p.get_image_info()
        if not lines or sum(len(x['t']) for x in lines)<55:
            notes.append("sparse/scan")
        if any(l["vertical"] for l in lines):
            notes.append("rotated text")
        if any("\ufffd" in l["t"] for l in lines):
            notes.append("unmapped glyphs")
        if images:
            notes.append(f"{len(images)} image(s)")
        try:
            trace=sum(chr(g[0]).isalpha() for t in p.get_texttrace() for g in t["chars"] if 0<=g[0]<=0x10ffff)
            if trace>sum(c.isalpha() for l in lines for c in l["t"])+15:
                notes.append("possible missing text")
        except (ValueError,RuntimeError):
            pass
        stats.update(set(boundary_key(l,height) for l in lines))
        pages.append(dict(size=[width,height],lines=lines,notes=notes))
        scale=min(1.4,1150/max(width,height))
        p.get_pixmap(matrix=fitz.Matrix(scale,scale)).save(str(raster/f"{n:03d}.png"))
    refs=False
    for page in pages:
        for l in page["lines"]:
            key=boundary_key(l,page["size"][1])
            l["margin"]=bool(key and len(pages)>=2 and stats[key]>=max(min(3,len(doc)),len(doc)*.4))
            if REF.fullmatch(l["t"]):
                refs=True
                l["margin"]=False
            elif refs and AFTER.match(l["t"]):
                refs=False
                l["margin"]=False
            l["ref"]=refs and not l["margin"]
    manifest=dict(source=str(src),sha256=digest(src),pages=pages,target=code)
    save(w/"source.json",manifest)
    (w/filename).touch()
    print(f"Translate directly into {name} ({code}) → {filename}")
    (w/"layout.json").write_text("{}\n",encoding="utf-8")
    print("Work:",w.resolve())
    print("PDF pages:",len(pages)," | all original lines in pages/NNN.txt | compact input in brief.txt")
    briefs=[]
    for n,page in enumerate(pages,1):
        lines=page["lines"]
        groups=[]
        flat=[]
        for i,l in enumerate(lines):
            tag="R" if l["ref"] else "H" if l["margin"] else "-"
            rect=",".join(f"{v:.1f}" for v in l["rect"])
            flat.append(f"{i} {tag} {rect} {l['size']:.1f} {l['t']}")
            if tag!='-':
                continue
            if groups and i==groups[-1][-1]+1 and joinable(lines[i-1],l):
                groups[-1].append(i)
            else:
                groups.append([i])
        brief=[]
        for group in groups:
            raw=" ".join(lines[i]["t"] for i in group)
            raw=re.sub("\u00ad *","",raw)
            brief.append(f"{n} {compact(group)} {raw}")
        briefs+=brief
        (raster/f"{n:03d}.txt").write_text("\n".join(flat)+"\n",encoding="utf-8")
        (raster/f"{n:03d}.brief").write_text("\n".join(brief)+"\n",encoding="utf-8")
        r=compact(i for i,l in enumerate(lines) if l["ref"])
        if r or page["notes"]:
            print(n,("refs "+r if r else ""),", ".join(page["notes"]))
    (w/"brief.txt").write_text("\n".join(briefs)+"\n",encoding="utf-8")
def joinable(a,b):
    if a["b"]!=b["b"] or abs(a["size"]-b["size"])>.65:
        return False
    dy=b["cy"]-a["cy"]
    x,_,r,_=a["rect"]
    l,_,right,_=b["rect"]
    if not .65*a["size"]<dy<1.42*a["size"] or min(r,right)-max(x,l)<0:
        return False
    if re.match(r'^(?:[•○●▪]|\d+\.\s)',b["t"]) or l>x+7:
        return False
    return abs(x-l)<18

def read_job(w):
    m=load(w/"source.json")
    require(m["sha256"]==digest(Path(m["source"])),"Source changed. Prepare a fresh work directory.")
    cfg=load(w/"layout.json")
    require(isinstance(cfg,dict) and not set(cfg)-{"references","styles","labels","protect","bookmarks"},"Unrecognized layout.json keys.")
    pages=m["pages"]
    if "references" in cfg:
        for pn in cfg["references"]:
            require(1<=int(pn)<=len(pages),f"Invalid references page {pn}")
        for n,page in enumerate(pages,1):
            spec=cfg["references"].get(str(n))
            ids=set(expand(spec,len(page["lines"]))) if spec else set()
            for i,l in enumerate(page["lines"]):
                l["ref"]=i in ids
    return m,cfg

def box(vals,dim):
    require(len(vals)==4 and all(isinstance(x,(float,int)) and math.isfinite(x) for x in vals),f"Invalid box {vals}")
    x,y,r,b=vals
    require(0<=x<r<=dim[0]+.02 and 0<=y<b<=dim[1]+.02,f"Box outside page {vals}")
    return list(vals)
def estimate(part,lines,dim):
    left,top,right,bottom=zip(*(l["rect"] for l in part))
    size=median(l["size"] for l in part)
    x,r=min(left),max(right)
    y0,y1=min(l["cy"] for l in part),max(l["cy"] for l in part)
    major=max(part,key=lambda l:len(l["t"]))
    heading=major["bold"] or "Medium" in major["font"]
    busy=any(y0-.58*size<l["cy"]<y1+.58*size and
             (l["rect"][0]>=r-1 or l["rect"][2]<=x+1) and l not in part and
             (l["rect"][0]-r < 25 and x-l["rect"][2]<25)
             for l in lines)
    # Estimate a consistent right edge from other lines sharing this left margin.
    edges=Counter(round(l["rect"][2]) for l in lines if abs(l["rect"][0]-x)<3 and
                  l["rect"][2]-x>dim[0]*.26)
    if edges:
        edge,hits=edges.most_common(1)[0]
        if hits>=3 and r<=edge+2 and (not busy or r-x>.26*dim[0]):
            r=max(edge,r)
    # Only a genuinely centered short element gets extra title width.
    centered=(len(part)<=4 and all(abs(a+b-dim[0])<12 for a,b in zip(left,right))
              and not busy and (len(part)==1 or max(left)-min(left)>4))
    cell=(len(part)>1 and max(left)-min(left)>1.3 and
          max(a+b for a,b in zip(left,right))-min(a+b for a,b in zip(left,right))<6)
    if cell:
        x,r=min(left),max(right)
    if centered:
        extra=min(.08*dim[0],x-2,dim[0]-r-2)
        if extra>0:
            x-=extra
            r+=extra
    flow=(len(part)>1 and y1>y0 and r-x>=dim[0]*.3 and not centered and not heading)
    # A shared baseline in a table or another column always caps expansion.
    others=[l['rect'][0] for l in lines if l not in part and y0-.6*size<=l["cy"]<=y1+.6*size and l["rect"][0]>max(right)+.8]
    if centered:
        previous=[l['rect'][2] for l in lines if l not in part and
                  y0-.6*size<=l["cy"]<=y1+.6*size and l["rect"][2]<min(left)-.8]
        if previous:
            x=min(min(left),max(x,max(previous)+3))
    if others:
        r=max(max(right),min(r,min(others)-3))
        if not cell and len(part)==1 and r-x<size*6:
            r=max(r,min(min(others)-4,x+size*8))
    if not others and not (centered or cell) and r-x<6*size:
        r=min(dim[0]-4,max(r,x+8*size))
    if cell:
        flow=False
    x=max(0,x)
    bounds=[x,max(0,y0-size*.55),min(r,dim[0]),min(dim[1],y1+size*.55)]
    font="bold" if heading else "regular"
    if "Helvetica" in major["font"] or "Arial" in major["font"]:
        font="sans"
    c=major["color"]
    rgb=[((c>>shift)&255)/255 for shift in (16,8,0)]
    first=min(left[0]-x,2*size) if flow else 0
    rest=min(max(0,left[1]-x),2*size) if flow and re.match(r'^(?:[•○●]|\d+\.)',part[0]["t"]) else 0
    return dict(box=bounds,size=round(size*(1.04 if flow else 1),2),font=font,
                align="center" if centered or cell else ("justify" if flow else "left"),
                first=first,rest=rest,flow=flow,cite=any(l.get("blue", True) for l in part),color=rgb)

def unbold(t):
    return re.sub(r'(?<!\*)\*\*([^*]+?)\*\*(?!\*)',r'\1',t)
def numerals(t):
    t=re.sub(r'(?<=\d)[,  ](?=\d{3}(?!\d))','',t)
    t=normalize('NFKC', t)
    return Counter(re.findall(r'\d+(?:\.\d+)*',t))
def audit(w,m,cfg):
    """Treat omissions as pending unless the agent explicitly marked the source to keep."""
    rows=defaultdict(list)
    hit=defaultdict(set)
    warnings=[]
    pending=[]
    for f in translations(w,m):
        for line_no,row in enumerate(f.read_text(encoding="utf-8").splitlines(),1):
            if not row.strip() or row.lstrip().startswith("#"):
                continue
            try:
                nn, key, text=row.strip().split(None,2)
                n=int(nn)
                require(1<=n<=len(m["pages"]),"Unknown page")
                lines=m["pages"][n-1]["lines"]
                ids=expand(key,len(lines))
                require(not hit[n].intersection(ids),"Repeated source line(s) "+compact(hit[n].intersection(ids)))
                hit[n].update(ids)
                if text=="=" or text.startswith("= "):
                    continue
                require(not any(lines[i]["ref"] for i in ids),"Protected references. Verify and correct 'references' in layout.json if needed.")
                require(ids,"No source lines to translate")
                text=text.replace("\\n","\n")
                orig=" ".join(lines[i]["t"] for i in ids)
                if numerals(orig)!=numerals(text):
                    warnings.append(f"{n}:{key} verify numbers: {dict(numerals(orig)-numerals(text))} → {dict(numerals(text)-numerals(orig))}")
                if [numerals(x) for x in CITE.findall(orig)]!=[numerals(x) for x in CITE.findall(text)]:
                    warnings.append(f"{n}:{key} check citations")
                rows[n].append((key,ids,text))
            except (ValueError,IndexError) as exc:
                raise ValueError(f"{f.name}:{line_no}: {exc}") from exc
    for n,page in enumerate(m["pages"],1):
        lines=page["lines"]
        remaining=[i for i,l in enumerate(lines) if i not in hit[n] and not (l["ref"] or l["margin"])]
        if remaining:
            pending.append(f"{n} {compact(remaining)}  ({lines[remaining[0]]['t'][:43]}…)")
        if page['notes']:
            warnings.append(f"{n} visually check: "+", ".join(page['notes']))
    report=dict(pending=pending,warnings=warnings,target=m.get("target","zh"))
    (w/"audit.txt").write_text("Pending rows\n"+"\n".join(pending)+"\nReview\n"+"\n".join(warnings)+"\n",encoding="utf-8")
    print("Mapped:",sum(map(len,rows.values())),"translated blocks | pending:",len(pending),"pages | review:",len(warnings),"→",w/"audit.txt")
    if pending:
        print("\n".join(pending[:10]))
    return rows,report

def clipped(l,dim):
    x,_,r,_=l["rect"]
    return [max(0,x),max(0,l["cy"]-.53*l["size"]),min(dim[0],r),min(dim[1],l["cy"]+.53*l["size"])]
def makeplan(m,cfg,rows):
    plan=[]
    styles=cfg.get("styles",{}).copy()
    labels=defaultdict(list)
    for label in cfg.get("labels",[]):
        require(1<=label["page"]<=len(m["pages"]) and label["text"].strip(),"Bad label page or empty text")
        labels[label["page"]].append(label)
    for pn in cfg.get("protect",{}):
        require(1<=int(pn)<=len(m["pages"]),"Bad protected page")
    seen_refs=False
    for n,page in enumerate(m["pages"],1):
        dim,ls=page["size"],page["lines"]
        include=set()
        items=[]
        erase=[]
        paint=[]
        for key,ids,text in sorted(rows[n],key=lambda z:z[1][0]):
            part=[ls[i] for i in ids]
            opts=styles.pop(f"{n}:{key}",{}).copy()
            params=estimate(part,ls,dim)
            if seen_refs or any(l["ref"] for l in ls[:ids[0]]):
                params["cite"]=False
            if "box" in opts:
                params.update(flow=False,first=0,rest=0)
            if "erase" in opts:
                erase.append(box(opts.pop("erase"),dim))
            if "mask" in opts:
                paint.append([box(opts.pop("mask"),dim),opts.pop("fill",[1,1,1])])
            require(not set(opts)-set(params),f"Unknown style field at {n}:{key}")
            params.update(opts)
            params["box"]=box(params["box"],dim)
            require(not any(l["vertical"] for l in part) or "box" in opts,f"{n}:{key} rotated text requires an explicit box")
            items.append(dict(id=key,text=text,**params))
            include.update(ids)
            for l in part:
                erase.extend(l["strips"])
        for j,label in enumerate(labels[n]):
            dest=box(label["box"],dim)
            if "mask" in label:
                paint.append([box(label["mask"],dim),label.get("fill",[1,1,1])])
            opts=dict(id=f"label{j}",text=label["text"].replace("\\n","\n"),box=dest,
                      align="center",size=9,color=[0,0,0],font="sans",first=0,rest=0,flow=False,cite=False)
            opts.update({k:label[k] for k in ("size","align","color","font") if k in label})
            items.append(opts)
        seen_refs=seen_refs or any(l["ref"] for l in ls)
        keep=[l for i,l in enumerate(ls) if i not in include]
        protect=[box(r,dim) for r in cfg.get("protect",{}).get(str(n),[])]
        if items:
            protect.extend(clipped(l,dim) for l in keep if l["ref"] and l["rect"][2]>l["rect"][0])
        for area in erase+[q[0] for q in paint]:
            if any(fitz.Rect(area).intersects(fitz.Rect(safe)) for safe in protect):
                raise ValueError(f"p{n}: text removal or mask intersects protected region at {area}")
        plan.append(dict(size=dim,items=items,keep=keep,protect=protect,erase=erase,paint=paint))
    require(not styles,"Unmatched style keys: "+str(list(styles)[:6]))
    require(any(p["items"] for p in plan),"No translated content found.")
    return plan

def restore_links_and_toc(doc,m,plan,cfg):
    refs={}
    names={}
    def normalized(t):
        return re.sub(r'[\s\u00ad]+','',t).casefold()
    for n,(page,spec) in enumerate(zip(m["pages"],plan)):
        for l in page["lines"]:
            if not l["ref"]:
                continue
            match=re.match(r'^\s*(?:\[(\d+)\]|(\d+)[.)](?:\s|$))',l["t"])
            if match:
                v=int(match[1] or match[2])
                refs.setdefault(v,(n,fitz.Point(max(0,l["rect"][0]-25),max(0,l["rect"][1]-15))))
        if not spec["items"]:
            continue
        p=doc[n]
        for item in spec["items"]:
            if item["id"].startswith("label"):
                continue
            ids=expand(item["id"],len(page["lines"]))
            orig=" ".join(page["lines"][i]["t"] for i in ids)
            names[n,normalized(orig)]=unbold(item["text"]).replace("\n","")
    if cfg.get("bookmarks"):
        doc.set_toc(cfg["bookmarks"])
    elif names:
        toc=doc.get_toc(simple=False)
        for j,entry in enumerate(toc):
            name=names.get((entry[2]-1,normalized(entry[1])))
            if name:
                doc.set_toc_item(j,title=name)
    for n,spec in enumerate(plan):
        if not refs or not spec["items"]:
            continue
        p=doc[n]
        # Re-link bracketed numeric citations only inside translated text.
        for item in spec["items"]:
            if not item["cite"]:
                continue
            seen=set()
            for match in CITE.finditer(item["text"]):
                t=match.group()
                if t in seen:
                    continue
                seen.add(t)
                for area in p.search_for(t,clip=fitz.Rect(item["box"])):
                    indices=list(re.finditer(r'\d+',t))
                    for i,num in enumerate(indices):
                        if int(num[0]) not in refs:
                            continue
                        dest,pt=refs[int(num[0])]
                        x0=area.x0+i*area.width/len(indices)
                        r=fitz.Rect(x0,area.y0,x0+area.width/len(indices),area.y1)
                        p.insert_link({"kind":fitz.LINK_GOTO,"from":r,"page":dest,"to":pt,"zoom":0})

def build(w,m,cfg,rows,audit_result):
    import quality
    save(w/"qc.json",{"errors":["Build incomplete"],"pending":[]})
    plan=makeplan(m,cfg,rows)
    save(w/"plan.json",plan)
    target = language(m.get("target", "zh"))
    # Use shaping and bidi-aware layout for joined, reordered and stacked scripts.
    shaped = re.compile(r"[\u0590-\u109f\u1780-\u17ff\u1900-\u1cff\ua980-\uaaff\ufb1d-\ufeff\U00011000-\U00011fff]")
    use_story = any(shaped.search(item["text"]) for page in plan for item in page["items"])
    if not use_story:
        try:
            engine = backend()
        except ValueError:
            use_story = True
        else:
            process = subprocess.run([engine,"-B",str(HERE/"typeset.py"),str(w/"plan.json"),
                                      str(w/"overlay.pdf"),str(w/"places.json"),"--target",target],
                                      capture_output=True, text=True)
            if process.returncode:
                if not any(msg in process.stderr for msg in ("missing glyph", "No usable fonts")):
                    raise ValueError(process.stderr.strip() or "Typeset failed")
                print(process.stderr.strip(), "Switching to MuPDF layout.")
                use_story = True
            elif process.stderr:
                print(process.stderr,file=sys.stderr,end="")
    if use_story:
        import shaping
        shaping.typeset(plan, target, w)
        audit_result["warnings"].append("Shaped text: check reading order, ligatures and selection in your PDF reader.")
    src=Path(m["source"])
    doc=fitz.open(src)
    overlay=fitz.open(w/"overlay.pdf")
    issues=[]
    fitz.TOOLS.set_small_glyph_heights(True)
    for n,spec in enumerate(plan):
        if not spec["items"]:
            continue
        p=doc[n]
        if spec["erase"]:
            for rect in spec["erase"]:
                p.add_redact_annot(rect,fill=False,cross_out=False)
            p.apply_redactions(images=0,graphics=0,text=0)
            clean=lambda s:re.sub(r'[\s\u200b\u00ad]+','',s)
            planned=Counter(clean("".join(l["t"] for l in spec["keep"])))
            actual=Counter(clean(p.get_text()))
            if planned-actual:
                issues.append(f"p{n+1}: removal affected retained text, check ranges and erase boxes ({sum((planned-actual).values())} characters)")
            if actual-planned:
                audit_result["warnings"].append(f"p{n+1}: {sum((actual-planned).values())} extra source glyphs after removal; inspect.")
        for rect,color in spec["paint"]:
            p.draw_rect(rect,color=None,fill=color)
        p.show_pdf_page(p.rect,overlay,n)
    restore_links_and_toc(doc,m,plan,cfg)
    path=w/"preview.pdf"
    doc.save(path,garbage=3,deflate=True)
    doc.close()
    overlay.close()
    fitz.TOOLS.set_small_glyph_heights(False)
    places=load(w/"places.json")
    report=quality.check(src,path,plan,places,w/"qc")
    for n,(spec,lines) in enumerate(zip(plan,places),1):
        target={item["id"]:item["size"] for item in spec["items"]}
        small=sorted({l["id"] for l in lines if l["size"]<.8*target[l["id"]]})
        if small:
            report["warnings"].append(f"p{n} check reduced type: {', '.join(small)}")
    report["errors"]+=issues
    report["warnings"]+=audit_result["warnings"]
    report["pending"]=audit_result["pending"]
    report["inputs"]=fingerprint(w,m)
    save(w/"qc.json",report)
    print("Preview:",path,"| sheets:",len(report["sheets"]),"in",w/"qc")
    print("Pixel checks:",report["protected"],"| errors:",len(report["errors"]),"| review:",len(report["warnings"]),"→",w/"qc.json")
    for message in report["errors"][:10]:
        print(message)
    if report["errors"]:
        raise SystemExit(2)
def fingerprint(w,m):
    return {p.name:digest(p) for p in [w/"preview.pdf",w/"source.json",w/"layout.json",*translations(w,m)]}

def publish(w,m,dest):
    report=load(w/"qc.json")
    require(not (report["pending"] or report["errors"]),"Resolve pending rows and errors, then build again.")
    require(fingerprint(w,m)==report["inputs"],"Translation or preview changed; rebuild first.")
    code = language(m.get("target", "zh"))
    suffix = "_中文译版" if code=="zh" else "_"+code
    dst=dest or Path("output/pdf")/(Path(m["source"]).stem+suffix+".pdf")
    require(dst.suffix.lower()==".pdf" and not dst.exists() and not dst.is_symlink(),"Choose a new, unused PDF filename.")
    dst.parent.mkdir(parents=True,exist_ok=True)
    with (w/"preview.pdf").open("rb") as a, dst.open("xb") as b:
        shutil.copyfileobj(a,b)
    print(dst.resolve())

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="cmd",required=True)
    sub.add_parser("languages", help="List target codes and names")
    p=sub.add_parser("prepare",help="Extract lines, paragraph prompts and page previews")
    p.add_argument("source",type=Path)
    p.add_argument("--target", help="Target language code or name, e.g. ja, ko, fr or Spanish")
    p.add_argument("-w","--work",type=Path,required=True)
    for cmd,help_text in [("audit","Check translations and print unhandled lines"),
                          ("build","Build and inspect a preview, even for a partial job"),
                          ("publish","Copy a reviewed complete preview to a new output file")]:
        p=sub.add_parser(cmd,help=help_text)
        p.add_argument("work",type=Path)
        if cmd=="publish":
            p.add_argument("-o","--output",type=Path)
    a=cli.parse_args()
    if a.cmd=="languages":
        names = load(HERE/"languages.json")
        print(f"{len(names)} target languages (model and font coverage vary)")
        for code, (name, native) in sorted(names.items(),key=lambda x:x[1][0]):
            print(code, name, native, sep="\t")
        return
    w=a.work
    if a.cmd=="prepare":
        prepare(a.source,w,a.target)
    else:
        m,cfg=read_job(w)
        if a.cmd=="publish":
            publish(w,m,a.output)
        else:
            rows,report=audit(w,m,cfg)
            if a.cmd=="build":
                build(w,m,cfg,rows,report)

if __name__=="__main__":
    try:
        main()
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,subprocess.CalledProcessError) as exc:
        sys.exit(f"paper: {exc}")
