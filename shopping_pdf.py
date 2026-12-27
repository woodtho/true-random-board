"""Turns SHOPPING.md into docs/shopping-list.pdf, with tick boxes and working links. Usage: python shopping_pdf.py <folder for scratch files>"""
import html
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BROWSER = next(p for p in (Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"), Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")) if p.exists())


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{html.escape(m[2])}">{m[1]}</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", s)


out = []
for block in re.split(r"\n\s*\n", (HERE / "SHOPPING.md").read_text(encoding="utf-8").strip()):
    ls = block.split("\n")
    if ls[0].startswith("#"):
        n = len(ls[0]) - len(ls[0].lstrip("#"))
        out.append(f"<h{n}>{inline(ls[0].lstrip('# '))}</h{n}>")
        ls = ls[1:]
    if not ls:
        continue
    if ls[0].startswith("|"):
        rows = [[c.strip() for c in l.strip("|").split("|")] for l in ls]
        body = "".join("<tr><td class=box><i></i></td>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[2:])
        out.append("<table><thead><tr><th></th>" + "".join(f"<th>{c}</th>" for c in rows[0]) + f"</tr></thead><tbody>{body}</tbody></table>")
    elif ls[0].startswith("- "):
        items = re.split(r"\n- ", block[2:])
        out.append("<ul>" + "".join(f"<li>{inline(' '.join(i.split()))}</li>" for i in items) + "</ul>")
    else:
        out.append(f"<p>{inline(' '.join(ls))}</p>")
tmp = Path(sys.argv[1]).resolve()
tmp.mkdir(exist_ok=True)
(tmp / "shop.html").write_text("""<!doctype html><html lang="en"><meta charset="utf-8"><title>Shopping list: true random number board</title><style>
@page{size:letter;margin:12mm 16mm 14mm;@bottom-right{content:counter(page) " / " counter(pages);font:8.5pt "Segoe UI",sans-serif;color:#555}}
body{font:9.5pt/1.35 "Segoe UI",Arial,sans-serif;color:#111;margin:0}h1{font-size:18pt;margin:0 0 2mm}h2{font-size:13pt;margin:4mm 0 1mm;break-after:avoid}
p{margin:1.5mm 0}ul{margin:1.5mm 0;padding-left:5mm}li{margin-bottom:1mm;break-inside:avoid}a{color:#0b57d0}code{font:9pt Consolas,monospace}
table{border-collapse:collapse;width:100%;margin:2mm 0}th{text-align:left;font-size:9pt;border-bottom:1.2px solid #111;padding:1mm 2mm}
td{border-bottom:.6px solid #bbb;padding:.35mm 2mm;vertical-align:top}tr{break-inside:avoid}thead{display:table-header-group}
.box{width:4mm;padding-right:0}.box i{display:inline-block;width:3.2mm;height:3.2mm;border:1px solid #111;border-radius:.5mm;margin-top:.4mm}
td:nth-child(3){text-align:center;width:9mm}td:nth-child(4){white-space:nowrap}td:nth-child(5){white-space:nowrap}</style>""" + "".join(out), encoding="utf-8")
subprocess.run([str(BROWSER), "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp / 'browser'}", f"--print-to-pdf={HERE / 'docs' / 'shopping-list.pdf'}",
                (tmp / "shop.html").as_uri()], check=True, capture_output=True, timeout=120)
print("shopping-list.pdf written")
