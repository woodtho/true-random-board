"""Adds the 3D models to copies of the board: with and without the case. Usage: attach.py <folder of STEP files> <board>"""
import re, sys, pcbnew
d, src = sys.argv[1:3]
M = {"U1": "xiao", "DS1": "lcd", "PS1": "conv", "U3": "boost", "SW3": "slide", "SW1": "roll", "D1": "led", "F1": "fuse", "SW2": "key", "SW4": "key", "SW5": "key"}
STACK = """(stackup (layer "F.SilkS" (type "Top Silk Screen") (color "White")) (layer "F.Mask" (type "Top Solder Mask") (color "Green") (thickness 0.01))
(layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
(layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (color "Green") (thickness 0.01))
(layer "B.SilkS" (type "Bottom Silk Screen") (color "White")) (copper_finish "HAL lead-free") (dielectric_constraints no))"""
for name in ("full", "bare", "case", "case-exploded", "case-open"):
    b = pcbnew.LoadBoard(src)
    for fp in b.GetFootprints():
        r = fp.GetReference()
        def add(n):
            m = pcbnew.FP_3DMODEL(); m.m_Filename = f"{d}/{n}.step"; fp.Models().push_back(m)
        if name == "bare":
            fp.Models().clear(); continue
        if r in M:
            fp.Models().clear(); add("roll-bare" if r == "SW1" and name in ("case", "case-exploded", "case-open") else M[r])
        if r == "U2": add("chip8")
        if r == "DS1" and name.startswith("case"): add(name)
    p = f"{d}/{name}.kicad_pcb"; pcbnew.SaveBoard(p, b)
    t = open(p, encoding="utf-8").read()
    if "(stackup" not in t: open(p, "w", encoding="utf-8").write(re.sub(r"\(setup\b", lambda m: "(setup\n" + STACK, t, count=1))
