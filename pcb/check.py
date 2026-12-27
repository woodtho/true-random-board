r"""Checks the finished board and writes the factory's files. Run with KiCad's Python after make_schematic.py and make_board.py.

The circuit below is written out by hand from the datasheets, on purpose: it doesn't read the drawing, so a slip there shows up.
"""
import csv
import math
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
PCB, SCH = HERE / "trng.kicad_pcb", HERE / "trng.kicad_sch"
CLI = Path(sys.executable).parent / "kicad-cli.exe"
# XIAO: 1-3 = A0-A2, 4-11 = D3-D10, 12 = 3V3, 13 = GND, 14 = 5V.  B0512S: 1 GND, 2 Vin, 3 0V, 4 +Vo.  2N3904: 1 E, 2 B, 3 C.
# MCP6022: 1 OUTA, 2 INA-, 3 INA+, 4 VSS, 5 INB+, 6 INB-, 7 OUTB, 8 VDD.  LED and diodes: 1 cathode, 2 anode.  U1V11F5: 1 SHDN, 2 VIN, 3 GND, 4 VOUT.
# 74HCT595: 14 data, 11 clock, 12 latch, 13 enable (low), 10 clear (high), 15 1-7 outputs A-H, 9 spare output.  1602: 1 GND, 2 5V, 3 contrast, 4 RS, 5 R/W, 6 E, 11-14 D4-D7, 15 A, 16 K  Electrolytics: 1 is +.
WANT = ["U1.14 D2.2", "J2.1 F1.1", "F1.2 D4.1 SW3.2", "SW3.3 U1.BAT+ D3.2", "D2.1 D3.1 U3.2 C8.1", "U3.4 PS1.2 C1.1 U4.16 U4.10 DS1.2 R31.1 C31.1 RV3.1", "U1.8 U3.1 R10.1",
        "PS1.4 R1.1 R2.1 R3.1 TP1.1", "R1.2 D1.2", "R2.2 C2.1 R11.1 R21.1",
        "R3.2 R4.1 C3.1 U1.3", "U1.12 R5.1", "U1.4 SW1.1", "U1.10 SW2.1", "U1.9 SW4.1", "U1.11 SW5.1", "U1.5 U4.14", "U1.6 U4.11", "U1.7 U4.12",
        "U4.1 DS1.4", "U4.2 DS1.6", "U4.3 DS1.11", "U4.4 DS1.12", "U4.5 DS1.13", "U4.6 DS1.14", "RV3.2 DS1.3", "R31.2 DS1.15", "R5.2 C4.1 C5.1 U2.8 R6.1", "R6.2 R7.1 C6.1 R14.1 R24.1",
        "U1.13 PS1.1 PS1.3 C1.2 D1.1 C2.2 R4.2 C3.2 C4.2 C5.2 U2.4 R7.2 C6.2 TP4.1 C11.2 Q1.2 C13.2 C14.2 C21.2 Q2.2 C23.2 C24.2 SW1.2 SW2.2 SW4.2 SW5.2 U4.8 U4.13 DS1.1 DS1.5 DS1.16 C31.2 RV3.3 U1.BAT- J2.2 D4.2 U3.3 C8.2 R10.2"]
for k, (o, m, p, tp, a) in {"1": ("1", "2", "3", "TP2", "1"), "2": ("7", "6", "5", "TP3", "2")}.items():
    WANT += [f"R{k}1.2 C{k}1.1 R{k}2.1", f"R{k}2.2 Q{k}.1 C{k}2.1", f"C{k}2.2 R{k}3.1", f"R{k}3.2 R{k}4.2 U2.{p}",
             f"U2.{m} R{k}5.1 RV{k}.1", f"RV{k}.2 RV{k}.3 R{k}6.1", f"R{k}6.2 C{k}3.1", f"U2.{o} R{k}5.2 {tp}.1 R{k}7.1", f"R{k}7.2 C{k}4.1 U1.{a}"]
VALUES = {"1k": "R1 R2", "47": "R5", "22k": "R4", "100k": "R3 R12 R14 R22 R24", "10k": "R6 R7 R11 R13 R15 R21 R23 R25", "470": "R16 R17 R26 R27", "5k": "RV1 RV2 RV3", "4.7k": "R10", "100": "R31", "74HCT595": "U4", "1N5817": "D2 D3 D4",
          "4.7uF": "C1 C6 C11 C13 C21 C23", "47uF": "C2 C4 C8", "100nF": "C3 C5 C31", "10nF": "C12 C14 C22 C24"}
FREE = {"U4.15", "U4.7", "U4.9", "DS1.7", "DS1.8", "DS1.9", "DS1.10", "SW3.1", "Q1.3", "Q2.3"}

b = pcbnew.LoadBoard(str(PCB))
bad, got, vals, pads = [], {}, {}, {}
for fp in b.GetFootprints():
    vals[fp.GetReference()] = fp.GetValue()
    for p in fp.Pads():
        if p.GetNumber():
            got.setdefault(p.GetNetname(), set()).add(f"{fp.GetReference()}.{p.GetNumber()}")
            pads[f"{fp.GetReference()}.{p.GetNumber()}"] = p.GetPosition()
free = {n for k, v in got.items() if k == "" or k.startswith("unconnected-") for n in v}
want, have = {frozenset(w.split()) for w in WANT}, {frozenset(v) for v in got.values() if not v & free}
bad += [f"missing or wrong: {sorted(w)}" for w in want - have] + [f"not in the circuit: {sorted(w)}" for w in have - want]
bad += [f"unconnected pins differ: {sorted(free ^ FREE)}"] * (free != FREE)
bad += [f"{r} is {vals[r]}, not {v}" for v, rs in VALUES.items() for r in rs.split() if vals[r] != v]
print("circuit:", f"matches the hand-written list, {len(want)} connections and {sum(len(v.split()) for v in VALUES.values())} values" if not bad else "WRONG")
# the converter's tracks must keep well away from the noise nodes
QUIET = {b.FindFootprintByReference(r).FindPadByNumber(p).GetNetname() for r, p in (("Q1", "1"), ("Q2", "1"), ("R13", "1"), ("R23", "1"), ("U2", "3"), ("U2", "5"), ("U2", "2"), ("U2", "6"))}
LOUD = {"/+5V", "/+12V", "/DATA", "/CLOCK", "/LATCH", "/BAT"} | {b.FindFootprintByReference(r).FindPadByNumber(p).GetNetname() for r, p in (("U3", "2"), ("SW3", "2"), ("J2", "1"))}


def pts(nets):
    for t in b.GetTracks():
        if t.GetNetname() in nets:
            s, e = t.GetStart(), t.GetEnd()
            for i in range(21):
                yield pcbnew.ToMM(s.x + (e.x - s.x) * i // 20), pcbnew.ToMM(s.y + (e.y - s.y) * i // 20)


q, l = list(pts(QUIET)), list(pts(LOUD))
gap = min(math.dist(u, v) for u in q for v in l)
print(f"nearest converter or screen track to a sensitive track: {gap:.1f} mm")
bad += ["converter track too close to a sensitive one"] * (gap < 5)


def cli(*a):
    r = subprocess.run([str(CLI), *a], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)


for what, rep, args in (("schematic", "erc-report.txt", ("sch", "erc", "--severity-all")), ("board", "drc-report.txt", ("pcb", "drc", "--severity-all", "--schematic-parity"))):
    cli(*args, "-o", str(HERE / rep), str(SCH if what == "schematic" else PCB))
    t = (HERE / rep).read_text(encoding="utf-8")
    found = [x for x in t.splitlines() if x.startswith("[")]
    print(f"KiCad's {what} check: {len(found)} problems")
    bad += found
if bad:
    print(*sorted(set(bad)), sep="\n")
    sys.exit(1)
g = HERE / "gerbers"
g.mkdir(exist_ok=True)
for f in g.iterdir():
    f.unlink()
cli("pcb", "export", "gerbers", "-o", str(g), "--layers", "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts", str(PCB))
cli("pcb", "export", "drill", "-o", str(g) + "/", "--excellon-separate-th", str(PCB))
with zipfile.ZipFile(HERE / "trng-gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(g.iterdir()):
        z.write(f, f.name)
rows = {}
for fp in b.GetFootprints():
    if fp.GetReference()[0] not in "HT":
        rows.setdefault((fp.GetValue(), str(fp.GetFPID().GetLibItemName())), []).append(fp.GetReference())
with open(HERE / "trng-parts.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Value", "How many", "Where", "Footprint"])
    w.writerows([k[0], len(v), " ".join(sorted(v)), k[1]] for k, v in rows.items())
for side in ("top", "bottom"):
    cli("pcb", "render", "--side", side, "-w", "1500", "-h", "1500", "--zoom", "0.98", "-o", str(HERE / f"render-{side}.png"), str(PCB))
print("factory files:", len(list(g.iterdir())), "in trng-gerbers.zip")
