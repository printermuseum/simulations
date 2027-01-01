#!/usr/bin/env python3
"""pages.py [--check]: every simulation and every model gets its own page, sims/NAME/ and models/NAME/, so a link to it shows its own picture and
title in Discord, Slack and the like (those read the page without running it, so ?sim=NAME can't do that). The start page and the viewer get
the site's card. Written from simulations.json and view/index.html: run it after changing either, or a card. --check only says what is out of date.

pages.py --collection DIR --out SITE: the other layout, one folder per printer (collection.json "layout"), model files in
.../simulation/ and prints in .../simulation/prints/NAME/. Builds a whole static site in SITE from DIR; DIR is not changed.
The pictures, card.jpg, come from tools/cards.mjs."""
import hashlib,html,json,re,shutil,sys
from pathlib import Path
if "--collection" not in sys.argv and ("--stamp" in sys.argv or len(sys.argv)>2 and not any(x in sys.argv for x in ("--out","--site"))):
    import os
    os.execv(sys.executable,[sys.executable,str(Path(__file__).with_name("brand_pages.py")),*sys.argv[1:]])
def arg(n): return Path(sys.argv[sys.argv.index(n)+1]).resolve() if n in sys.argv else None
TOOL=Path(__file__).resolve().parent.parent; SRC=arg("--collection"); R=arg("--out") if SRC else TOOL; stale=[]; A,Z="<!--card-->","<!--/card-->"
C=json.loads((TOOL/"collection.json").read_text()) if (TOOL/"collection.json").exists() else {}
SITE=json.loads((SRC/"collection.json").read_text()).get("site") if SRC and (SRC/"collection.json").exists() else None
J={"simulations":[],"models":[]} if SRC else json.loads((R/"simulations.json").read_text()); view=(TOOL/"view/index.html").read_text()
SITE=(sys.argv[sys.argv.index("--site")+1] if "--site" in sys.argv else None) or SITE or J.get("site")
if not SITE: sys.exit("Give the public site address with --site URL (or set site in collection.json).")
if not re.match(r"^https?://[^/]+(?:/|$)",SITE): sys.exit("--site needs an absolute http or https address")
SITE=SITE.rstrip("/")+"/"
def card(title,about,url,pic):
    f=R/pic
    if not f.exists() and not SRC: sys.exit(f"{pic} is missing: run tools/cards.mjs")
    v=hashlib.sha1(f.read_bytes()).hexdigest()[:8] if f.exists() else "0"; e=lambda s:html.escape(s,quote=True); p=f"{SITE}{pic}?v={v}"      # a new picture gets a new address, else the old one stays cached
    m=[("name","description",about),("property","og:type","website"),("property","og:site_name","Printer simulations"),("property","og:title",title),("property","og:description",about),("property","og:url",SITE+url),("property","og:image",p),("property","og:image:type","image/jpeg"),("property","og:image:width","1200"),("property","og:image:height","630"),("property","og:image:alt",title),("name","twitter:card","summary_large_image"),("name","twitter:title",title),("name","twitter:description",about),("name","twitter:image",p),("name","theme-color","#e8792b")]
    return A+"".join(f'<meta {k}="{n}" content="{e(c)}">' for k,n,c in m)+f'<link rel="canonical" href="{SITE+url}">'+Z
def put(path,text):
    f=R/path
    if "--check" not in sys.argv: f.parent.mkdir(parents=True,exist_ok=True)
    if f.exists() and f.read_text()==text: return
    stale.append(path)
    if "--check" not in sys.argv: f.write_text(text)
def collection():
    L=C["layout"]; found=sorted(SRC.glob(L["printer"].replace("{brand}","*").replace("{machine}","*")+"/"+L["simulation"]))
    def copytree(source,target):
        if "--check" not in sys.argv:
            shutil.copytree(source,target,dirs_exist_ok=True); return
        for f in source.rglob("*"):
            if f.is_file():
                if source==TOOL/"view" and f.relative_to(source).as_posix()=="index.html": continue
                to=target/f.relative_to(source)
                if not to.exists() or to.read_bytes()!=f.read_bytes(): stale.append(str(to.relative_to(R)))
    if "--check" not in sys.argv: R.mkdir(parents=True,exist_ok=True)
    copytree(TOOL/"view",R/"view"); listed=[]
    if "--check" not in sys.argv and (TOOL/"card.jpg").exists() and not (R/"card.jpg").exists(): shutil.copy(TOOL/"card.jpg",R/"card.jpg")
    for d in found:
        if not (d/"motion.json").exists(): continue
        at=d.relative_to(SRC).as_posix(); here=d.parent.relative_to(SRC).as_posix(); m=json.loads((d/"motion.json").read_text())["machine"]
        if not re.fullmatch(r"[\w.-]+(/[\w.-]+)*",at): sys.exit(f"{at}: folder names may hold letters, digits, . _ and -")
        copytree(d,R/at); title=m.get("title",d.parent.name); about=m.get("about") or f"{title}: move it by hand"
        listed.append({"k":"model","n":here,"q":f"at={at}","out":f"{here}/card.jpg","t":title,"l":[about]})
        for p in sorted((d/L["prints"]).glob("*/sim.json")):
            n=p.parent.name; j=json.loads(p.read_text())
            listed.append({"k":"sim","n":here+"/"+n,"q":f"at={at}&print={n}","out":f"{here}/{n}/card.jpg","t":j.get("card") or j.get("title",n),"l":[x for x in (j.get("firmware"),j.get("length")) if x] or [title],"at":j.get("card_at",3994)})
    return listed
def withcard(s,c): return re.sub(re.escape(A)+".*?"+re.escape(Z),lambda _:c,s,flags=re.S) if A in s else s.replace("</title>","</title>"+c,1)
HOME=("Printer simulations","3D printers in their own CAD, moved by their real firmware. Watch a print, turn the printer around and take its covers off, in your browser.","","card.jpg")
if SRC:
    listed=collection(); view=withcard(view,card(*HOME)); put("view/index.html",view)
    put("pages.json",json.dumps(listed,indent=1)+"\n")
    items="".join(f'<li><a href="{html.escape(e["out"][:-len("card.jpg")])}">{html.escape(e["t"])}</a></li>' for e in listed)
    put("index.html",f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{HOME[0]}</title>{card(*HOME)}</head><body><h1>{HOME[0]}</h1><ul>{items}</ul></body></html>')
    for e in listed:
        d=e["out"][:-len("card.jpg")]; up="../"*d.count("/")
        s=withcard(view,card(e["t"],e["l"][0],d,e["out"])); s=re.sub("<title>.*?</title>",lambda _:f"<title>{html.escape(e['t'])}</title>",s,count=1)
        q=dict(x.split("=",1) for x in e["q"].split("&")); q["repo"]=C.get("repo_url"); j=json.dumps(q).replace("<","\\u003c")
        put(d+"index.html",s.replace('<meta charset="utf-8">',f'<meta charset="utf-8"><base href="{up}view/">',1).replace('<link rel="stylesheet"',f'<script>window.SIM_PAGE={j}</script><link rel="stylesheet"',1))
else:
    put("index.html",withcard((R/"index.html").read_text(),card(*HOME))); view=withcard(view,card(*HOME)); put("view/index.html",view)
def page(kind,name,title,about):
    d=f"{kind}s/{name}/"; s=withcard(view,card(title,about,d,d+"card.jpg")); s=re.sub("<title>.*?</title>",lambda _:f"<title>{html.escape(title)}</title>",s,count=1)
    put(d+"index.html",s.replace('<meta charset="utf-8">','<meta charset="utf-8"><base href="../../view/">',1).replace('<link rel="stylesheet"',f"<script>window.SIM_PAGE={json.dumps({kind:name})}</script><link rel=\"stylesheet\"",1))
for s in J["simulations"]: page("sim",s["sim"],s.get("card",s["title"]),f"{s['firmware']} on {s['board']}, simulated down to the motor pulses. {s['length']}. Play it, turn the printer around, take the covers off.")
for m in J["models"]: page("model",m["model"],m["title"],f"{m['about'].rstrip('.')}. The whole printer in CAD, in your browser.")
print("out of date: "+", ".join(stale) if stale and "--check" in sys.argv else f"{len(stale)} pages written" if stale else "all pages up to date"); sys.exit(bool(stale) and "--check" in sys.argv)
