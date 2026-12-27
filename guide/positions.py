"""Writes guide/positions.json: where each part sits on the board, in mm from the back left corner. Run with KiCad's Python."""
import json
from pathlib import Path
import pcbnew
HERE = Path(__file__).resolve().parent
b = pcbnew.LoadBoard(str(HERE.parent / "pcb" / "trng.kicad_pcb"))
mm, out = pcbnew.ToMM, {}
for fp in b.GetFootprints():
    r = fp.GetReference()
    if r.startswith("H"):
        continue
    fp.BuildCourtyardCaches()
    c = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    out[r] = {"box": [round(mm(v), 2) for v in (c.GetLeft() - pcbnew.FromMM(100), c.GetTop() - pcbnew.FromMM(80), c.GetRight() - pcbnew.FromMM(100), c.GetBottom() - pcbnew.FromMM(80))],
              "value": fp.GetValue(), "pins": {p.GetNumber(): [round(mm(p.GetPosition().x) - 100, 2), round(mm(p.GetPosition().y) - 80, 2)] for p in fp.Pads() if p.GetNumber()}}
(HERE / "positions.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
print(len(out), "parts")
