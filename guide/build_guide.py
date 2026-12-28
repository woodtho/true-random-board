r"""Builds the guide: docs/index.html (the web page, with the simulation) and docs/True-Random-Build-Guide.pdf (the same text, for paper).

Run:  python build_guide.py <folder with the renders> <scratch folder>      (needs Pillow, and Chrome or Edge for the PDF)
The words are in parts.py, the look is in style.css and the simulation is sim.html, sim-core.js and sim-ui.js. "Follow a roll" is watch.html and watch.js.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

import helpers as H

H.pictures(Path(sys.argv[1]))
from parts import PARTS                                  # noqa: E402  (needs the pictures' sizes)

PDF = "True-Random-Build-Guide.pdf"
BROWSER = next(p for p in (Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"), Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")) if p.exists())
FLOW = ("words", "software", "solder", "trim", "battery", "trouble", "how")          # these don't start a new page in the PDF
JS = """(function(){const K="true-random-ticks",all=[...document.querySelectorAll(".tick")];let d={};try{d=JSON.parse(localStorage.getItem(K)||"{}")}catch(e){}
const save=()=>{try{localStorage.setItem(K,JSON.stringify(d))}catch(e){}},on=t=>t.getAttribute("aria-checked")==="true",count=()=>{document.getElementById("count").textContent=all.filter(on).length+" of "+all.length+" steps ticked"};
const set=(t,v)=>{t.setAttribute("aria-checked",v);if(v)d[t.dataset.t]=1;else delete d[t.dataset.t]};
all.forEach(t=>{set(t,!!d[t.dataset.t]);const f=()=>{set(t,!on(t));save();count()};t.addEventListener("click",f);t.addEventListener("keydown",e=>{if(e.key===" "||e.key==="Enter"){e.preventDefault();f()}})});
document.getElementById("clear").addEventListener("click",()=>{all.forEach(t=>set(t,false));save();count()});count();
const L=[...document.querySelectorAll("nav a.l")],io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)L.forEach(a=>a.classList.toggle("on",a.hash==="#"+e.target.id))}),{rootMargin:"-10% 0px -80% 0px"});
document.querySelectorAll("section.part").forEach(s=>io.observe(s))})();"""
ICON = ("data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='7' fill='%2317683f'/><g fill='white'>"
        "<circle cx='10' cy='10' r='3'/><circle cx='22' cy='22' r='3'/><circle cx='16' cy='16' r='3'/></g></svg>")
DESC = "Build a pocket box that rolls dice with real electrical noise. Circuit board, software, 3D-printed case, a step-by-step guide and a working simulation."

tmp = Path(sys.argv[2])
tmp.mkdir(parents=True, exist_ok=True)
w, h = Image.open(H.IMG / "case-front.jpg").size
side, body = [], []
for i, (key, title, text, group) in enumerate(PARTS, 1):
    if group:
        side.append(f'<div class="s">{group}</div>')
    side.append(f'<a class="l" href="#{key}"><span>{i}</span>{title}</a>')
    body.append(f'<section class="part{" flow" if key in FLOW else ""}" id="{key}"><h2><span>{i}</span>{title}</h2>{text}</section>')
html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>True Random Board: build guide</title><meta name="description" content="{DESC}">
<meta property="og:title" content="True Random Board"><meta property="og:description" content="{DESC}"><meta property="og:image" content="{H.SITE}img/case-front.jpg"><link rel="icon" href="{ICON}"><style>{(H.HERE / "style.css").read_text(encoding="utf-8")}</style></head><body>
<div class="shell"><nav id="menu" aria-label="Parts of the guide"><b class="t">True Random Board</b><a class="btn" href="{PDF}" download>Download the PDF</a><a class="btn alt" href="{H.REPO}">Files on GitHub</a>
<div class="prog"><span id="count"></span><br><button type="button" id="clear">Clear all ticks</button></div>{"".join(side)}</nav>
<main><header class="cover"><h1>Dice rolled by real electrical noise</h1><p>A pocket box with a screen and four buttons. Try it here, then build your own: circuit board, software, printed case and every step in between.</p>
<div class="btns"><a class="btn" href="#try">Try the simulation</a><a class="btn alt" href="{PDF}" download>Download the PDF</a><a class="btn alt" href="{H.REPO}">Files on GitHub</a></div>
<img src="img/case-front.jpg" width="{w}" height="{h}" alt="The finished box: a beige 1980s-style case with coloured stripes, a blue screen reading D20 ADV 17, three brown keys and a red ROLL key"></header>{"".join(body)}
<footer><p>Version 1.3, December 2026. The pictures are computer renders. Your ticks are kept in this browser only.</p></footer></main></div><a class="top" href="#menu">Menu</a>
<script src="words.js"></script><script src="sim-core.js"></script><script src="sim-ui.js"></script><script src="watch.js"></script><script>{JS}</script></body></html>"""
(H.DOCS / "index.html").write_text(html, encoding="utf-8")
for f in ("sim-core.js", "sim-ui.js"):
    (H.DOCS / f).write_bytes((H.HERE / f).read_bytes())
(H.DOCS / "words.js").write_text("".join(f"window.{k}LIST={json.dumps((H.HERE.parent / 'software' / f).read_text(encoding='ascii'))};\n" for k, f in (("WORD", "words.txt"), ("NAME", "names.txt"))), encoding="utf-8", newline="\n")
pack = lambda x: json.dumps(x, separators=(",", ":"))
routes = json.loads((H.HERE / "signals.json").read_text(encoding="utf-8"))
(H.DOCS / "watch.js").write_text(f"window.SIGNALS={pack({k: [r['line'] for r in v] for k, v in routes.items()})};\nwindow.PLACES={pack({k: v['box'] for k, v in H.POS.items()})};\n" + (H.HERE / "watch.js").read_text(encoding="utf-8"), encoding="utf-8")
paper = H.DOCS / "_paper.html"                            # the PDF's links must lead to the website, not to this computer
paper.write_text(re.sub(r'href="((?!https?:|#|data:)[^"]+)"', lambda m: f'href="{H.SITE}{m[1]}"', html), encoding="utf-8")
subprocess.run([str(BROWSER), "--headless", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=6000", f"--user-data-dir={tmp / 'browser'}", f"--print-to-pdf={H.DOCS / PDF}",
                paper.as_uri()], check=True, capture_output=True, timeout=180)
paper.unlink()
ids = set(re.findall(r'id="([^"]+)"', html))
broken = [a for a in re.findall(r'href="#([^"]+)"', html) if a not in ids] + [a for a in re.findall(r'(?:href|src)="((?!https?:|#|data:)[^"]+)"', html) if not (H.DOCS / a).exists()]
broken += [m for m in re.findall(re.escape(H.REPO) + r"/(?:raw|tree)/main/([^\"]+)", html) if not (H.HERE.parent / m).exists()]
print(len(PARTS), "parts,", H.steps[0], "steps; broken links:", broken or "none", "| PDF", round((H.DOCS / PDF).stat().st_size / 1e6, 1), "MB")
