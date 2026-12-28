"""The case's parts as STEP files for KiCad's renderer, placed against the screen's footprint (DS1). Usage: case_models.py <folder>"""
import sys
from pathlib import Path
from build123d import Color, Compound, Plane, Pos, Solid, export_step
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import case
OUT = Path(sys.argv[1])
P = case.build()
COL = {"case-base": (.10, .085, .07), "case-lid": (.64, .60, .50), "paint": (.85, .80, .68), "panel": (.03, .03, .035), "slider": (.10, .085, .07), "key-roll": (.80, .13, .04), "key-dice": (.20, .175, .15), "key-many": (.20, .175, .15), "key-adv": (.20, .175, .15),
       "stripe-1": (.75, .07, .05), "stripe-2": (.90, .32, .03), "stripe-3": (.93, .66, .05), "stripe-4": (.05, .42, .50)}
def put(n, dz=0):
    r = []
    for s in (Pos(-9.2, 50.4, dz) * P[n].mirror(Plane.XZ)).solids():
        q = Solid(s.wrapped); q.color = Color(*COL.get(n, (.05, .05, .06))); r.append(q)
    return r
P["paint"] = Pos(0, 0, -0.15) * case.LETTERING["panel"][0][1]                   # the name, with paint rubbed into it
TOPS = [n for n in P if n != "case-base"]
export_step(Compound(children=[q for n in P for q in put(n)]), str(OUT / "case.step"))
export_step(Compound(children=put("case-base", -28) + put("case-lid", 34) + [q for n in TOPS if n != "case-lid" for q in put(n, 52 if n in ("panel", "paint") else 64 if n.startswith("stripe") else 14)]), str(OUT / "case-exploded.step"))
export_step(Compound(children=put("case-base")), str(OUT / "case-open.step"))
