"""The case's parts as STEP files for KiCad's renderer, placed against the screen's footprint (DS1). Usage: case_models.py <folder>"""
import sys
from pathlib import Path
from build123d import Color, Compound, Plane, Pos, Solid, export_step
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import case
OUT = Path(sys.argv[1])
P = case.build()
COL = {"case-base": (.10, .11, .12), "case-lid": (.62, .62, .60), "slider": (.05, .05, .06), "key-roll": (.75, .08, .06)}
def put(n, dz=0):
    r = []
    for s in (Pos(-9.2, 50.4, dz) * P[n].mirror(Plane.XZ)).solids():
        q = Solid(s.wrapped); q.color = Color(*COL.get(n, (.05, .05, .06))); r.append(q)
    return r
TOPS = [n for n in P if n != "case-base"]
export_step(Compound(children=[q for n in P for q in put(n)]), str(OUT / "case.step"))
export_step(Compound(children=put("case-base", -28) + put("case-lid", 34) + [q for n in TOPS if n != "case-lid" for q in put(n, 14)]), str(OUT / "case-exploded.step"))
export_step(Compound(children=put("case-base")), str(OUT / "case-open.step"))
