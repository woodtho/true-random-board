r"""Builds trng.kicad_pcb from the connections in trng.net (written by make_schematic.py). Run with KiCad's Python."""
import math
import re
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from router import Router                            # noqa: E402

OUT = HERE / "trng.kicad_pcb"
FPLIB = Path(sys.executable).resolve().parent.parent / "share" / "kicad" / "footprints"
W, H, R = 100.0, 100.0, 3.0
OX, OY = 100.0, 80.0
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 2
mm, F, B = pcbnew.FromMM, pcbnew.F_Cu, pcbnew.B_Cu
SCREWS = [(3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5)]

# where each part's middle goes (mm from the top left corner) and its turn in degrees
S = 16.0                                              # the noise circuit sits this far right, leaving a strip for the 5 V supply
AT = {
    "U1": (11.8, 25.5, 90), "PS1": (31.2, 7.6, 0), "C1": (25.5, 12.8, 180),
    "R1": (27.5 + S, 4.0, 0), "D1": (35.5 + S, 4.0, 180), "TP1": (23.2 + S, 8.4, 0), "R2": (29.6 + S, 8.4, 0), "C2": (38.0 + S, 10.0, 0),
    "R5": (29.0 + S, 13.4, 0), "C4": (38.2 + S, 17.1, 0), "C5": (39.2 + S, 23.1, 180), "R6": (29.0 + S, 17.6, 0), "R7": (29.0 + S, 21.4, 0), "C6": (37.6 + S, 27.55, 0),
    "R3": (29.0 + S, 25.2, 0), "R4": (29.0 + S, 29.0, 0), "C3": (37.4 + S, 32.85, 0),
    "R27": (31.5 + S, 36.0, 180), "C24": (24.4 + S, 37.6, 90), "R17": (31.5 + S, 40.0, 180), "C14": (24.4 + S, 43.6, 90),
    "TP3": (38.5 + S, 36.0, 0), "TP2": (38.5 + S, 40.0, 0), "TP4": (10.5, 46.0, 0),
    "U2": (47.5 + S, 25.0, 90),
    # battery and 5 V
    "U3": (31.2, 17.6, 0), "R10": (15.0, 12.0, 180), "D2": (31.0, 34.8, 0), "D3": (31.0, 39.0, 0), "C8": (31.0, 44.1, 0),
    "J2": (90.4, 53.0, 180), "D4": (91.0, 61.0, 0), "F1": (91.0, 67.0, 0), "SW3": (91.0, 74.0, 0),
    # the screen on its socket, with its chip and the battery underneath it, and the buttons along the front
    "DS1": (9.2, 50.4, 0), "R31": (13.0, 54.6, 0), "U4": (13.0, 67.6, 0), "C31": (13.0, 80.6, 0), "RV3": (15.0, 5.4, 0),
    "SW2": (17.0, 93.3, 0), "SW4": (37.0, 93.3, 0), "SW5": (57.0, 93.3, 0), "SW1": (84.0, 92.6, 0),
}
BATTERY = (22.0, 72.8, 52.2, 86.4)                    # a 603450 cell, 34 x 50 mm; nothing with legs goes in here
# channel A in the bottom half; B is its mirror image about y = 25
CH = {"5": (47.5, 32.6, 0), "RV": (48.1, 37.4, 0), "6": (47.5, 42.0, 0), "C3": (56.0, 44.2, 0),
      "3": (58.0, 28.8, 0), "4": (58.0, 32.6, 0), "C2": (66.7, 28.8, 0), "Q": (75.5, 30.2, 0), "2": (68.2, 34.6, 0),
      "C1": (58.5, 38.2, 0), "1": (68.2, 39.0, 0)}
for k in "12":
    for n, (x, y, a) in CH.items():
        ref = n + k if n in ("RV", "Q") else f"C{k}{n[1]}" if n[0] == "C" else f"R{k}{n}"
        AT[ref] = (x + S, y if k == "1" else 50 - y, a)

# --- the drawing's parts and connections ------------------------------------------------------------------
net = (HERE / "trng.net").read_text(encoding="utf-8")
PARTS = {m[1]: (m[2], m[3]) for m in re.finditer(r'\(comp\s+\(ref "([^"]+)"\)\s+\(value "([^"]*)"\)\s+\(footprint "([^"]*)"\)', net)}
PATHS = {}
for c in re.split(r"\(comp\s", net)[1:]:
    ref = re.search(r'\(ref "([^"]+)"\)', c)[1]
    PATHS[ref] = re.search(r'\)\s*\(tstamps "([^"]+)"', c)[1].split()[0]
NET_OF, NETNAMES = {}, []
for n in re.split(r"\(net\s", net[net.index("(nets"):])[1:]:
    name = re.search(r'\(name "([^"]*)"\)', n)[1]
    NETNAMES.append(name)
    for m in re.finditer(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', n):
        NET_OF[m[1], m[2]] = name
assert set(PARTS) == set(AT), set(PARTS) ^ set(AT)

board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetBoardThickness(mm(1.6))
ds.m_MinClearance, ds.m_TrackMinWidth, ds.m_ViasMinSize = mm(0.2), mm(0.2), mm(0.6)
ds.m_MinThroughDrill, ds.m_CopperEdgeClearance, ds.m_HoleToHoleMin = mm(0.3), mm(0.4), mm(0.3)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(mm(0.2)); nc.SetTrackWidth(mm(0.3)); nc.SetViaDiameter(mm(0.7)); nc.SetViaDrill(mm(0.35))
NETS = {n: pcbnew.NETINFO_ITEM(board, n) for n in sorted(NETNAMES)}
for n in NETS.values():
    board.Add(n)
SEG = pcbnew.SHAPE_T_SEGMENT


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def line(layer, w, a, b, mid=None):
    s = pcbnew.PCB_SHAPE(board)
    if mid:
        s.SetShape(pcbnew.SHAPE_T_ARC); s.SetArcGeometry(pt(*a), pt(*mid), pt(*b))
    else:
        s.SetShape(SEG); s.SetStart(pt(*a)); s.SetEnd(pt(*b))
    s.SetLayer(layer); s.SetWidth(mm(w)); board.Add(s)


def text(s, x, y, size=0.9, layer=pcbnew.F_SilkS, bold=False, angle=0, just=None):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(pt(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(angle); t.SetMirrored(layer == pcbnew.B_SilkS)
    if just:
        t.SetHorizJustify(just)
    board.Add(t)


k = R * (1 - math.sqrt(0.5))
for a, b in (((R, 0), (W - R, 0)), ((W, R), (W, H - R)), ((W - R, H), (R, H)), ((0, H - R), (0, R))):
    line(pcbnew.Edge_Cuts, 0.1, a, b)
for a, m, b in (((W - R, 0), (W - k, k), (W, R)), ((W, H - R), (W - k, H - k), (W - R, H)), ((R, H), (k, H - k), (0, H - R)), ((0, R), (k, k), (R, 0))):
    line(pcbnew.Edge_Cuts, 0.1, a, b, m)


def custom(name, pads, silk, yard):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("trng", name)); fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    for n, x, y, d, dr, sq in pads:
        p = pcbnew.PAD(fp)
        p.SetNumber(n); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH if n else pcbnew.PAD_ATTRIB_NPTH)
        p.SetShape(pcbnew.PAD_SHAPE_RECTANGLE if sq else pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.VECTOR2I(mm(d), mm(d))); p.SetDrillSize(pcbnew.VECTOR2I(mm(dr), mm(dr)))
        p.SetLayerSet(pcbnew.PAD.PTHMask() if n else pcbnew.PAD.UnplatedHoleMask()); p.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.Add(p)

    def box(x0, x1, y0, y1, layer, w):
        for a, b, c, d in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
            s = pcbnew.PCB_SHAPE(fp)
            s.SetShape(SEG); s.SetStart(pcbnew.VECTOR2I(mm(a), mm(b))); s.SetEnd(pcbnew.VECTOR2I(mm(c), mm(d)))
            s.SetLayer(layer); s.SetWidth(mm(w)); fp.Add(s)
    if silk:
        box(*silk, pcbnew.F_SilkS, 0.15)
    box(*yard, pcbnew.F_CrtYd, 0.05)
    return fp


OWN = {
    # XIAO on two 7-pin headers, USB towards -y; pins 1-7 down the left, 8-14 up the right
    "XIAO": lambda: custom("XIAO", [(str(i + 1), -7.62, -7.62 + 2.54 * i, 1.7, 1.0, i == 0) for i in range(7)]
                           + [(str(8 + i), 7.62, 7.62 - 2.54 * i, 1.7, 1.0, False) for i in range(7)]
                           + [("BAT+", -4.47, -0.31, 1.5, 1.0, False), ("BAT-", -4.47, -2.22, 1.5, 1.0, False)], (-8.9, 8.9, -10.5, 10.5), (-9.2, 9.2, -10.9, 10.8)),
    # Mornsun B_S-1WR2 datasheet page 4: 11.6 x 6.0 body, 2.54 pitch, 1.0 holes, pins 0.9 from the front edge
    "SIP4_B0512S": lambda: custom("SIP4_B0512S", [(str(i + 1), -3.81 + 2.54 * i, 0, 1.7, 1.0, i == 0) for i in range(4)], (-5.9, 5.9, -5.2, 1.15), (-6.15, 6.15, -5.45, 1.4)),
    # a standard 1602 text screen, 80 x 36 mm, on a 16-pin socket; the two holes are for its lower posts (sizes from KiCad's WC1602A)
    "LCD1602": lambda: custom("LCD1602", [(str(i + 1), 2.54 * i, 0, 1.7, 1.0, i == 0) for i in range(16)] + [("", x, 31.0, 3.2, 3.2, False) for x in (-5.5, 69.5)],
                              None, (-1.5, 39.6, -1.5, 1.5)),
    # Pololu U1V11F5: 4 pins along its 11.5 mm edge, 15.3 mm deep. SS12D00-type slide switch: 3 pins, 2.54 apart
    "U1V11F5": lambda: custom("U1V11F5", [(str(i + 1), -3.81 + 2.54 * i, 0, 1.7, 1.0, i == 0) for i in range(4)], (-5.9, 5.9, -1.4, 14.2), (-6.2, 6.2, -1.7, 14.5)),
    "SLIDE_2.54": lambda: custom("SLIDE_2.54", [(str(i + 1), -2.54 + 2.54 * i, 0, 1.7, 1.0, i == 0) for i in range(3)], (-4.6, 4.6, -2.2, 2.2), (-4.9, 4.9, -2.5, 2.5)),
    "TestPad": lambda: custom("TestPad", [("1", 0, 0, 2.0, 1.0, False)], None, (-1.25, 1.25, -1.25, 1.25)),
}
SAVED = set()
FPS = {}
for ref, (value, fpid) in PARTS.items():
    lib, name = fpid.split(":")
    fp = OWN[name]() if lib == "trng" else pcbnew.FootprintLoad(str(FPLIB / f"{lib}.pretty"), name)
    if lib != "trng":
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
    elif name not in SAVED:
        SAVED.add(name)
        (HERE / "trng.pretty").mkdir(exist_ok=True)
        fp.SetReference("REF**"); fp.SetValue(name)
        for t in (fp.Reference(), fp.Value()):
            t.SetVisible(False)
        pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(HERE / "trng.pretty"), fp)
    fp.SetReference(ref); fp.SetValue(value)
    fp.SetPath(pcbnew.KIID_PATH("/" + PATHS[ref]))
    board.Add(fp)
    x, y, a = AT[ref]
    fp.SetOrientationDegrees(a)
    fp.SetPosition(pt(0, 0))
    ps = [p.GetPosition() for p in fp.Pads()]
    cx, cy = (min(p.x for p in ps) + max(p.x for p in ps)) // 2, (min(p.y for p in ps) + max(p.y for p in ps)) // 2
    if lib == "trng":
        fp.SetPosition(pt(x, y))
    else:
        fp.SetPosition(pcbnew.VECTOR2I(mm(OX + x) - (cx - mm(OX)), mm(OY + y) - (cy - mm(OY))))
    fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    for p in fp.Pads():
        n = NET_OF.get((ref, p.GetNumber()))
        if n:
            p.SetNet(NETS[n])
    FPS[ref] = fp
for i, (x, y) in enumerate(SCREWS, 1):
    h = pcbnew.FootprintLoad(str(FPLIB / "MountingHole.pretty"), "MountingHole_3.2mm_M3")
    h.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_3.2mm_M3"))
    h.SetReference(f"H{i}"); h.Reference().SetVisible(False); h.Value().SetVisible(False)
    h.SetAttributes(h.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    board.Add(h); h.SetPosition(pt(x, y))

# --- anything overlapping? ------------------------------------------------------------------------------------
boxes = {}
for fp in board.GetFootprints():
    fp.BuildCourtyardCaches()
    b = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    boxes[fp.GetReference()] = [round(pcbnew.ToMM(v), 2) for v in (b.GetLeft() - mm(OX), b.GetRight() - mm(OX), b.GetTop() - mm(OY), b.GetBottom() - mm(OY))]
rs = sorted(boxes)
bad = [(a, b) for i, a in enumerate(rs) for b in rs[i + 1:] if boxes[a][0] < boxes[b][1] and boxes[b][0] < boxes[a][1] and boxes[a][2] < boxes[b][3] and boxes[b][2] < boxes[a][3]]
bad += [(r, "edge") for r, b in boxes.items() if r != "U1" and (b[0] < 0 or b[1] > W or b[2] < 0 or b[3] > H)]
if bad:
    for a, b in bad:
        print(a, boxes[a], b, boxes.get(b))
    if "--anyway" not in sys.argv:
        sys.exit("parts overlap")

FPS["C14"].FindPadByNumber("2").SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)     # hemmed in by tracks, so joined solidly
# --- tracks: everything but ground --------------------------------------------------------------------------
pads = []
for fp in board.GetFootprints():
    for p in fp.Pads():
        v, b = p.GetPosition(), p.GetBoundingBox()
        w, h = pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight())
        hole = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
        if hole:
            w = h = 6.4
        pads.append((pcbnew.ToMM(v.x) - OX, pcbnew.ToMM(v.y) - OY, w, h, p.GetNetname(), hole))
GND = next(n for n in NETS if n.strip("/") == "GND")
widths = {n: 0.5 if n.strip("/") in ("+5V", "+12V", "USB5V", "BAT") or "Net-(D2-K)" in n or "F1" in n or "J2" in n or "D4" in n else 0.4 if n.strip("/") in ("+12F", "AVDD", "+3V3") else 0.3
          for n in NETS if n != GND and sum(q[4] == n for q in pads) > 1}
done = Router((W, H), pads, widths, [], seed=SEED).run()
VIAS = []


def via(x, y, n):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pt(x, y)); v.SetWidth(mm(0.7)); v.SetDrill(mm(0.35)); v.SetNet(NETS[n]); board.Add(v); VIAS.append((x, y))


length = 0
for n, items in done.items():
    for it in items:
        if it[0] == "via":
            via(it[1], it[2], n)
        else:
            _, l, x0, y0, x1, y1, w = it
            length += math.hypot(x1 - x0, y1 - y0)
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pt(x0, y0)); t.SetEnd(pt(x1, y1)); t.SetWidth(mm(w)); t.SetLayer((F, B)[l]); t.SetNet(NETS[n]); board.Add(t)
print(f"seed {SEED}: {length:.0f} mm of track, {len(VIAS)} signal vias")

for layer in (F, B):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(NETS[GND]); z.SetLocalClearance(mm(0.25)); z.SetMinThickness(mm(0.25))
    z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.5)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in ((0.45, 0.45), (W - 0.45, 0.45), (W - 0.45, H - 0.45), (0.45, H - 0.45)):
        o.Append(mm(OX + x), mm(OY + y))
    board.Add(z)
segs = [i for v in done.values() for i in v if i[0] == "track"]


def free(x, y, r=0.35):
    if not (1.2 < x < W - 1.2 and 1.2 < y < H - 1.2):
        return False
    if any(math.hypot(max(abs(x - px) - w / 2, 0), max(abs(y - py) - h / 2, 0)) < r + 0.3 for px, py, w, h, _, _ in pads):
        return False
    if any(math.hypot(x - u, y - v) < 1.1 for u, v in VIAS):
        return False
    for _, _, a0, b0, a1, b1, w in segs:
        dx, dy = a1 - a0, b1 - b0
        L = dx * dx + dy * dy
        t = max(0, min(1, ((x - a0) * dx + (y - b0) * dy) / L)) if L else 0
        if math.hypot(x - a0 - t * dx, y - b0 - t * dy) < r + w / 2 + 0.27:
            return False
    return True


n0 = len(VIAS)
for x, y in sorted(((x * 0.5, y * 0.5) for y in range(int(H * 2)) for x in range(int(W * 2))), key=lambda p: (round(p[0]) % 5, round(p[1]) % 5)):
    if free(x, y) and all(math.hypot(x - u, y - v) > 5.0 for u, v in VIAS[n0:]):
        via(x, y, GND)

LX0, LY0 = AT["DS1"][0] - 8.0, AT["DS1"][1] - 2.5      # the screen's own outline, in pieces so it misses the printing and holes
for a, b in (((LX0, LY0 + 6), (LX0, LY0 + 28)), ((LX0 + 80, LY0 + 6), (LX0 + 80, LY0 + 28)), ((LX0 + 74, LY0), (LX0 + 80, LY0)), ((LX0 + 80, LY0), (LX0 + 80, LY0 + 5))):
    line(pcbnew.F_SilkS, 0.15, a, b)
for p, q in (((0, 2), (1, 2)), ((1, 2), (1, 3)), ((1, 3), (0, 3)), ((0, 3), (0, 2))):
    line(pcbnew.F_SilkS, 0.15, (BATTERY[p[0]], BATTERY[p[1]]), (BATTERY[q[0]], BATTERY[q[1]]))
hit = [r for r, b in boxes.items() if b[1] > BATTERY[0] and b[0] < BATTERY[1] and b[3] > BATTERY[2] and b[2] < BATTERY[3]]
if hit:
    sys.exit(f"under the battery: {hit}")
# --- printing on the board: each part's number and value -----------------------------------------------------------
Rt = pcbnew.GR_TEXT_H_ALIGN_LEFT
SHOW = {"uF": "u", "nF": "n"}
for ref, (value, fpid) in PARTS.items():
    x, y, a = AT[ref]
    v = value.replace("uF", "u").replace("nF", "n")
    x0, x1, y0, y1 = boxes[ref]
    if ref[0] == "R" and ref[1] != "V":
        text(f"{ref} {v}", x, y, 0.8)
LABELS = HERE / "labels.py"
if LABELS.exists():
    exec(LABELS.read_text(encoding="utf-8"))

tb = board.GetTitleBlock()
tb.SetTitle("True random number board"); tb.SetRevision("1.3"); tb.SetDate("2026-12-27")
board.SetFileName(str(OUT))
pcbnew.SaveBoard(str(OUT), board)
board = pcbnew.LoadBoard(str(OUT))
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
areas = [round(z.GetFilledArea() / 1e12) for z in board.Zones()]
print("ground copper, mm2 (top, bottom):", areas)
if min(areas) < 1500:
    sys.exit("the ground didn't fill")
pcbnew.SaveBoard(str(OUT), board)
