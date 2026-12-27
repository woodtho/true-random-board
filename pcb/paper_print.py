r"""Makes trng-paper-print.pdf: the board at full size on Letter paper, to try the real parts on. Run with KiCad's Python after make_board.py."""
import re
import subprocess
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
CLI = Path(sys.executable).parent / "kicad-cli.exe"
BROWSER = next(p for p in (Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"), Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")) if p.exists())
OX, OY, S = 100, 80, 100                               # the board's corner in the KiCad file, and its size, mm
PCB = HERE / "trng.kicad_pcb"
tmp = Path(sys.argv[1]).resolve()                      # a folder for working files
tmp.mkdir(exist_ok=True)
subprocess.run([str(CLI), "pcb", "export", "svg", "--mode-single", "--layers", "F.Silkscreen", "--black-and-white", "--exclude-drawing-sheet",
                "--page-size-mode", "0", "--drill-shape-opt", "0", "-o", str(tmp / "silk.svg"), str(PCB)], check=True, capture_output=True)
svg = (tmp / "silk.svg").read_text(encoding="utf-8")
view = re.search(r'viewBox="([^"]+)"', svg)[1]
silk = svg[svg.index(">", svg.index("<svg")) + 1:svg.rindex("</svg>")]
board = pcbnew.LoadBoard(str(PCB))
mm = pcbnew.ToMM
pads, holes, at = [], [], {}
for fp in board.GetFootprints():
    for p in fp.Pads():
        v, d = p.GetPosition(), mm(p.GetDrillSize().x)
        x, y = mm(v.x) - OX, mm(v.y) - OY
        at[fp.GetReference(), p.GetNumber()] = (x, y)
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            holes.append(f'<circle cx="{x}" cy="{y}" r="{d / 2}" fill="none" stroke="#000" stroke-width=".25"/><path d="M{x - 1} {y}h2M{x} {y - 1}v2" stroke="#000" stroke-width=".15"/>')
        else:
            b = p.GetBoundingBox()
            w, h = mm(b.GetWidth()), mm(b.GetHeight())
            pads.append(f'<rect x="{x - w / 2}" y="{y - h / 2}" width="{w}" height="{h}" rx="{.1 if p.GetShape() == pcbnew.PAD_SHAPE_RECTANGLE else min(w, h) / 2}" fill="#b9b9b9"/>'
                        f'<circle cx="{x}" cy="{y}" r="{d / 2}" fill="#fff" stroke="#000" stroke-width=".1"/>')
px, py = at["DS1", "1"]
sx, sy = px - 8, py - 2.5                              # the screen: 80 x 36 mm, holes 75 x 31 mm apart, 2.7 mm across
screen = (f'<rect x="{sx}" y="{sy}" width="80" height="36" fill="#1565c0" fill-opacity=".07" stroke="#1565c0" stroke-width=".4" stroke-dasharray="2 1"/>'
          + "".join(f'<circle cx="{sx + a}" cy="{sy + b}" r="1.35" fill="none" stroke="#1565c0" stroke-width=".3"/>' for a in (2.5, 77.5) for b in (2.5, 33.5)))
ticks = "".join(f'<path d="M{i} 0v{-4 if i % 50 == 0 else -3 if i % 10 == 0 else -2 if i % 5 == 0 else -1.2}" stroke="#000" stroke-width=".2"/>'
                + (f'<text x="{i}" y="-4.8" font-size="3" text-anchor="middle">{i}</text>' if i % 10 == 0 else "") for i in range(101))
html = f"""<!doctype html><meta charset="utf-8"><style>@page{{size:215.9mm 279.4mm;margin:0}}body{{margin:0;width:215.9mm;height:279.3mm;position:relative;overflow:hidden;font:3.5mm/1.45 "Segoe UI",Arial,sans-serif}}
svg{{position:absolute;overflow:visible}}h1{{font-size:6mm;margin:0}}div{{position:absolute}}ol{{margin:0;padding-left:5mm}}li{{margin-bottom:1.2mm}}</style>
<div style="left:18mm;top:14mm;width:180mm"><h1>True random number board v1.3: full-size paper print</h1>
<b>Print at 100% ("Actual size"), on Letter paper. Not "Fit to page".</b> Then measure the line below. It must be exactly 100 mm long.<br>No ruler? A bank card is 85.6 mm wide.</div>
<svg style="left:57.95mm;top:60mm;width:100mm;height:100mm" viewBox="0 0 100 100"><g transform="translate(0 -12)"><path d="M0 0H100" stroke="#000" stroke-width=".3"/>{ticks}
<path d="M85.6 0v3" stroke="#1565c0" stroke-width=".3"/><text x="85.6" y="6" font-size="2.8" text-anchor="middle" fill="#1565c0">bank card</text></g>{screen}{"".join(pads)}{"".join(holes)}
<svg x="{-OX}" y="{-OY}" width="{view.split()[2]}" height="{view.split()[3]}" viewBox="{view}">{silk}</svg>
<rect width="100" height="100" rx="3" fill="none" stroke="#000" stroke-width=".3"/></svg>
<div style="left:18mm;top:170mm;width:180mm"><ol>
<li><b>Screen.</b> Lay it face up on the blue dashed outline, with its row of 16 holes over the row marked SCREEN 1602. All 16 should line up, with hole 1 over the square
one marked GND. Its two lower corner holes should sit over the two screen-post holes.</li>
<li><b>Screen's pin names.</b> 1 VSS, 2 VDD, 3 V0, 4 RS, 5 RW, 6 E, 7 to 14 D0 to D7, 15 A (LED+), 16 K (LED&minus;). If yours has a different order, it won't work here.</li>
<li><b>Battery.</b> It should fit inside the box marked BATTERY UNDER THE SCREEN, and be no more than 6 mm thick. Its wire should reach J2 on the right.</li>
<li><b>Small parts.</b> Push the legs through the paper at each part's holes (over cardboard or foam). Try the converter (PS1), step-up module (U3), trimmers, on/off switch and
the buttons. The step-up module's names must match SHDN, VIN, GND, VOUT.</li>
<li><b>XIAO.</b> Its two rows of pins should match the two rows of seven, with its USB socket at the left edge.</li></ol>
<p style="margin:2mm 0 0">Everything lines up? The board is fine to order. If something is more than about half a millimetre out, check the 100 mm line again first.
<b>Don't push anything sharp near the battery.</b></p></div>"""
(tmp / "print.html").write_text(html, encoding="utf-8")
subprocess.run([str(BROWSER), "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp / 'browser'}", f"--print-to-pdf={HERE.parent / 'docs' / 'trng-paper-print.pdf'}", (tmp / "print.html").as_uri()], check=True, capture_output=True, timeout=120)
print("trng-paper-print.pdf written")
