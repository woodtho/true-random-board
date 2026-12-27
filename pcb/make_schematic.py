r"""Writes trng.kicad_sch, the circuit. make_board.py takes its connections from this drawing.

Run with KiCad's own Python: "%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" make_schematic.py
"""
import re
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
KICAD = Path(sys.executable).resolve().parent.parent
SYMS = KICAD / "share" / "kicad" / "symbols"
NAME = "trng"
ROOT = str(uuid.uuid5(uuid.NAMESPACE_DNS, "trng-root"))
_n = 0


def uid():
    global _n
    _n += 1
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"trng-{_n}"))


def block(text, start):
    d, q = 0, False
    for j in range(start, len(text)):
        c = text[j]
        if c == '"' and text[j - 1] != "\\":
            q = not q
        if not q:
            d += (c == "(") - (c == ")")
            if d == 0 and c == ")":
                return text[start:j + 1]


def library(lib, name):
    """A library symbol, with 'extends' flattened the way KiCad embeds it in a drawing."""
    t = (SYMS / f"{lib}.kicad_sym").read_text(encoding="utf-8")
    b = block(t, t.index(f'(symbol "{name}"'))
    m = re.search(r'\(extends "([^"]+)"\)', b)
    if m:
        base = library(lib, m[1])
        base = base.replace(f'(symbol "{lib}:{m[1]}"', f'(symbol "{lib}:{name}"', 1).replace(f'(symbol "{m[1]}_', f'(symbol "{name}_')
        for p in re.finditer(r'\(property "([^"]+)"', b):                  # the derived part's own name, footprint and description
            new, i = block(b, p.start()), base.find(f'(property "{p[1]}"')
            base = base.replace(block(base, i), new, 1) if i >= 0 else base.replace(f'(symbol "{name}_', new + f'\n(symbol "{name}_', 1)
        return base
    return b.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)


def own(name, ref, w, h, pins):
    """A plain box symbol: pins are (number, name, type, side, y)."""
    s = [f'(symbol "trng:{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
         f'(property "Reference" "{ref}" (at 0 {h + 1.5} 0) (effects (font (size 1.27 1.27))))',
         f'(property "Value" "{name}" (at 0 {-h - 1.5} 0) (effects (font (size 1.27 1.27))))',
         '(property "Footprint" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))',
         '(property "Datasheet" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))',
         f'(symbol "{name}_0_1" (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))',
         f'(symbol "{name}_1_1"']
    for n, label, kind, side, y in pins:
        x, a = (-w - 2.54, 0) if side == "L" else (w + 2.54, 180)
        s.append(f'(pin {kind} line (at {x:g} {y:g} {a}) (length 2.54) (name "{label}" (effects (font (size 1.27 1.27)))) (number "{n}" (effects (font (size 1.27 1.27)))))')
    return "\n".join(s) + "))"


XP = ["D0/A0", "D1/A1", "D2/A2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10"]
LIB = {
    "trng:XIAO": own("XIAO", "U", 10.16, 15.24,
                     [(str(i + 1), XP[i], "bidirectional", "L", 7.62 - 2.54 * i) for i in range(7)]
                     + [("14", "5V", "power_out", "R", 7.62), ("13", "GND", "power_in", "R", 5.08), ("12", "3V3", "power_out", "R", 2.54)]
                     + [(str(11 - k), XP[10 - k], "bidirectional", "R", -2.54 * k) for k in range(4)]
                     + [("BAT+", "BAT+", "passive", "R", -10.16), ("BAT-", "BAT-", "passive", "R", -12.7)]),   # the pads on its underside
    "trng:B0512S-1W": own("B0512S-1W", "PS", 7.62, 5.08, [("2", "Vin", "power_in", "L", 2.54), ("1", "GND", "power_in", "L", -2.54),
                                                          ("4", "+Vo", "power_out", "R", 2.54), ("3", "0V", "power_out", "R", -2.54)]),
    "trng:U1V11F5": own("U1V11F5", "U", 7.62, 6.35, [("1", "SHDN", "input", "L", 3.81), ("2", "VIN", "passive", "L", 0), ("3", "GND", "power_in", "L", -3.81), ("4", "VOUT", "power_out", "R", 0)]),
}
out, used = [], {}


def sym(lib_id, ref, value, x, y, rot=0, unit=1, fp="", text=None):
    """Place a symbol; returns {pin number: (x, y)} on the sheet."""
    if lib_id not in LIB:
        LIB[lib_id] = library(*lib_id.split(":"))
    b = used.setdefault(lib_id, LIB[lib_id])
    pins, cos, sin = {}, {0: 1, 90: 0, 180: -1, 270: 0}[rot], {0: 0, 90: 1, 180: 0, 270: -1}[rot]
    short = lib_id.split(":")[1]
    for part in re.finditer(r'\(symbol "' + re.escape(short) + r'_(\d+)_(\d+)"', b):
        if part[1] not in ("0", str(unit)):
            continue
        for m in re.finditer(r'\(pin \w+ \w+\s+\(at (\S+) (\S+) \S+\).*?\(number "([^"]*)"', block(b, part.start()), re.S):
            px, py = float(m[1]), float(m[2])
            pins[m[3]] = (round(x + px * cos - py * sin, 3), round(y - px * sin - py * cos, 3))
    power = lib_id.startswith("power:")
    tx, ty, just = text or ((x + 2.6, y - 1.27, "left") if rot in (0, 180) else (x, y - 4.6, ""))
    j = f"(justify {just})" if just else ""
    hide = " (hide yes)" if power else ""
    out.append(f'(symbol (lib_id "{lib_id}") (at {x:g} {y:g} {rot}) (unit {unit}) (exclude_from_sim no) (in_bom {"no" if power else "yes"}) (on_board yes) (dnp no) (uuid "{uid()}")\n'
               f'(property "Reference" "{ref}" (at {tx:g} {ty:g} {rot % 180}){hide} (effects (font (size 1.27 1.27)) {j}))\n'
               f'(property "Value" "{value}" (at {tx:g} {ty + 2.2:g} {rot % 180}){hide} (effects (font (size 1.27 1.27)) {j}))\n'
               f'(property "Footprint" "{fp}" (at {x:g} {y:g} 0) (hide yes) (effects (font (size 1.27 1.27))))\n'
               f'(property "Datasheet" "" (at {x:g} {y:g} 0) (hide yes) (effects (font (size 1.27 1.27))))\n'
               + "".join(f'(pin "{n}" (uuid "{uid()}"))' for n in pins)
               + f'\n(instances (project "{NAME}" (path "/{ROOT}" (reference "{ref}") (unit {unit})))))')
    return pins


def wire(*pts):
    for (a, b), (c, d) in zip(pts, pts[1:]):
        if (a, b) != (c, d):
            out.append(f'(wire (pts (xy {a:g} {b:g}) (xy {c:g} {d:g})) (stroke (width 0) (type default)) (uuid "{uid()}"))')


def dot(x, y):
    out.append(f'(junction (at {x:g} {y:g}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))')


def label(name, x, y, rot=0):
    out.append(f'(label "{name}" (at {x:g} {y:g} {rot}) (effects (font (size 1.27 1.27) (bold yes)) (justify {"right" if rot in (180, 270) else "left"} bottom)) (uuid "{uid()}"))')


def nc(p):
    out.append(f'(no_connect (at {p[0]:g} {p[1]:g}) (uuid "{uid()}"))')


def note(s, x, y, size=1.8):
    s = s.replace("\n", "\\n")
    out.append(f'(text "{s}" (exclude_from_sim no) (at {x:g} {y:g} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{uid()}"))')


_g = [0, 0]


def gnd(p):
    _g[0] += 1
    sym("power:GND", f"#PWR{_g[0]:02}", "GND", *p)


def flag(p):
    _g[1] += 1
    sym("power:PWR_FLAG", f"#FLG{_g[1]:02}", "PWR_FLAG", *p)


RES = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
CER, CER5 = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
EL5, EL6 = "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm"
R = lambda ref, v, x, y, rot=0: sym("Device:R", ref, v, x, y, rot, fp=RES)
C = lambda ref, v, x, y, f=CER: sym("Device:C", ref, v, x, y, 0, fp=f)
CP = lambda ref, v, x, y, f=EL5: sym("Device:C_Polarized", ref, v, x, y, 0, fp=f)
TP = lambda ref, v, x, y: sym("Connector:TestPoint", ref, v, x, y, 0, fp="trng:TestPad", text=(x - 2, y - 4.5, "right"))
u = 2.54


def g(a, b):
    return round(a * u, 3), round(b * u, 3)


# --- controller -------------------------------------------------------------------------------------------
note("CONTROLLER AND USB\nany XIAO with A0-A2", *g(5, 6))
x = sym("trng:XIAO", "U1", "XIAO", *g(16, 16), fp="trng:XIAO", text=(16 * u - 3, 16 * u - 19, "left"))
for n, l in (("1", "NOISE_A"), ("2", "NOISE_B"), ("3", "MON12"), ("4", "ROLL"), ("5", "DATA"), ("6", "CLOCK"), ("7", "LATCH")):
    p = x[n]; q = (p[0] - 4 * u, p[1]); wire(p, q); label(l, *q)
for n, l in (("14", "USB5V"), ("12", "+3V3"), ("8", "POWER_ON"), ("9", "HOW_MANY"), ("10", "DICE"), ("11", "ADV_DIS"), ("BAT+", "BAT")):
    p = x[n]; q = (p[0] + 5 * u, p[1]); wire(p, q); label(l, *q, 180)
p = x["BAT-"]; wire(p, (p[0] + 2 * u, p[1])); gnd((p[0] + 2 * u, p[1]))
p = x["13"]; wire(p, (p[0] + 6 * u, p[1]), (p[0] + 6 * u, p[1] + u)); gnd((p[0] + 6 * u, p[1] + u))

# --- 12 volts ---------------------------------------------------------------------------------------------
note("12 V FOR THE NOISE SOURCES\nthe light is also the load the converter needs (9 mA)", *g(33, 6))
d = sym("trng:B0512S-1W", "PS1", "B0512S-1W", *g(45, 14), fp="trng:SIP4_B0512S", text=(45 * u - 5, 14 * u - 9.6, "left"))
c = CP("C1", "4.7uF", *g(37, 14.5))
y5 = d["2"][1]
wire(g(33, 13), d["2"]); label("+5V", *g(33, 13))
wire(c["1"], (c["1"][0], y5)); dot(c["1"][0], y5); gnd(c["2"])
gnd((d["1"][0], 17 * u)); wire(d["1"], (d["1"][0], 17 * u))
gnd((d["3"][0], 17 * u)); wire(d["3"], (d["3"][0], 17 * u))
wire(d["4"], g(56, 13)); label("+12V", *g(49.5, 13)); 
r = R("R1", "1k", *g(53, 14.5)); wire(r["1"], g(53, 13)); dot(*g(53, 13))
led = sym("Device:LED", "D1", "green", *g(53, 18), rot=90, fp="LED_THT:LED_D3.0mm", text=(53 * u + 7, 18 * u - 1, ""))
wire(r["2"], led["2"]); gnd(led["1"])
r = R("R2", "1k", *g(57.5, 13), 90); wire(g(56, 13), r["1"])
wire(r["2"], g(66, 13)); label("+12F", *g(66, 13), 180)
c = CP("C2", "47uF", *g(61, 14.5), EL6); wire(c["1"], g(61, 13)); dot(*g(61, 13)); gnd(c["2"])
t = TP("TP1", "12V", *g(55, 13)); dot(*g(55, 13))

# --- 12 V monitor --------------------------------------------------------------------------------------------
note("12 V CHECK\nreads about 2.2 V", *g(70, 6))
label("+12V", *g(72, 10)); r1 = R("R3", "100k", *g(74, 11.5)); wire(g(72, 10), r1["1"])
r2 = R("R4", "22k", *g(74, 15.5)); wire(r1["2"], r2["1"]); mid = (74 * u, 13.5 * u)
wire(mid, g(82, 13.5)); dot(*mid); label("MON12", *g(82, 13.5), 180); gnd(r2["2"])
c = C("C3", "100nF", *g(78, 15.5)); wire(c["1"], g(78, 13.5)); dot(*g(78, 13.5)); gnd(c["2"])

# --- quiet 3.3 V, half supply, op-amp power ------------------------------------------------------------------------
note("QUIET 3.3 V AND HALF VOLTAGE", *g(88, 5))
label("+3V3", *g(88, 9)); r = R("R5", "47", *g(91, 9), 90); wire(g(88, 9), r["1"])
wire(r["2"], g(108, 9)); label("AVDD", *g(93, 9))
c = CP("C4", "47uF", *g(95, 10.5), EL6); wire(c["1"], g(95, 9)); dot(*g(95, 9)); gnd(c["2"])
c = C("C5", "100nF", *g(99, 10.5)); wire(c["1"], g(99, 9)); dot(*g(99, 9)); gnd(c["2"])
flag(g(103, 9)); dot(*g(103, 9))
pw = sym("Amplifier_Operational:MCP6022", "U2", "MCP6022", *g(109, 12), unit=3, fp="Package_DIP:DIP-8_W7.62mm_Socket", text=(109 * u - 5, 12 * u - 1, "right"))
wire(g(108, 9), pw["8"]); gnd(pw["4"])
label("AVDD", *g(91, 15)); r1 = R("R6", "10k", *g(93, 16.5)); wire(g(91, 15), r1["1"])
r2 = R("R7", "10k", *g(93, 20.5)); wire(r1["2"], r2["1"]); mid = g(93, 18.5); dot(*mid); gnd(r2["2"])
wire(mid, g(101, 18.5)); label("VMID", *g(101, 18.5), 180)
c = CP("C6", "4.7uF", *g(97, 20.5)); wire(c["1"], g(97, 18.5)); dot(*g(97, 18.5)); gnd(c["2"])
t = TP("TP4", "GND", *g(105, 19)); gnd(t["1"])


# --- the two noise channels --------------------------------------------------------------------------------------
def channel(k, unit, adc, tp, y):
    """k: first digit of the part numbers; y: the row, in 2.54 mm steps."""
    wire(g(6, y), g(8, y)); label("+12F", *g(6, y))
    r = R(f"R{k}1", "10k", *g(9.5, y), 90)
    wire(r["2"], g(19.5, y))
    c = CP(f"C{k}1", "4.7uF", *g(14, y + 1.5)); wire(c["1"], g(14, y)); dot(*g(14, y)); gnd(c["2"])
    r = R(f"R{k}2", "100k", *g(21, y), 90)
    wire(r["2"], g(30.5, y))
    q = sym("Transistor_BJT:2N3904", f"Q{k}", "2N3904", *g(28, y + 4), rot=180, fp="Package_TO_SOT_THT:TO-92_Inline_Wide", text=(28 * u - 17, (y + 4) * u - 1, "left"))
    wire(q["1"], (q["1"][0], y * u)); dot(q["1"][0], round(y * u, 3)); nc(q["3"])
    wire(q["2"], (q["2"][0], q["2"][1] + u)); gnd((q["2"][0], q["2"][1] + u))
    c = sym("Device:C", f"C{k}2", "10nF", *g(32, y), rot=90, fp=CER5, text=(32 * u, y * u - 6.4, ""))
    r = R(f"R{k}3", "10k", *g(37.5, y), 90); wire(c["2"], r["1"])
    a = sym("Amplifier_Operational:MCP6022", "U2", "MCP6022", *g(51, y + 1), unit=unit, fp="Package_DIP:DIP-8_W7.62mm_Socket", text=(51 * u - 1, (y - 2) * u, "left"))
    po, plus, minus = ("1", "3", "2") if unit == 1 else ("7", "5", "6")
    wire(r["2"], a[plus])
    r = R(f"R{k}4", "100k", *g(43, y - 2)); wire(r["2"], g(43, y)); dot(*g(43, y))
    wire(r["1"], g(46, y - 3.5)); label("VMID", *g(46, y - 3.5), 180)
    # feedback, and the gain trimmer to ground
    ym = y + 2
    wire(a[minus], g(46, ym), g(46, ym + 3)); dot(*g(46, ym + 3))
    r = R(f"R{k}5", "10k", *g(51, ym + 3), 90); wire(g(46, ym + 3), r["1"])
    wire(r["2"], g(56, ym + 3), g(56, y + 1)); dot(*g(56, y + 1))
    v = sym("Device:R_Potentiometer", f"RV{k}", "5k", *g(46, ym + 6), fp="Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical", text=(46 * u - 16, (ym + 6) * u - 1, "left"))
    wire(g(46, ym + 3), v["1"])
    wire(v["2"], (v["2"][0], (ym + 8) * u), (v["3"][0], (ym + 8) * u)); dot(v["3"][0], round((ym + 8) * u, 3))
    r = R(f"R{k}6", "470", *g(46, ym + 10)); wire(v["3"], r["1"])
    c = CP(f"C{k}3", "4.7uF", *g(46, ym + 13.5)); wire(r["2"], c["1"]); gnd(c["2"])
    # out to the controller
    wire(a[po], g(59.5, y + 1)); TP(tp, f"OUT {'AB'[k - 1]}", *g(58, y + 1)); dot(*g(58, y + 1))
    r = R(f"R{k}7", "470", *g(61, y + 1), 90)
    wire(r["2"], g(69, y + 1)); label(adc, *g(69, y + 1), 180)
    c = C(f"C{k}4", "10nF", *g(65, y + 2.5)); wire(c["1"], g(65, y + 1)); dot(*g(65, y + 1)); gnd(c["2"])


note("NOISE CHANNEL A: transistor run backwards so it breaks down and hisses, then an amplifier with adjustable gain (about 3 to 20 times)", *g(5, 25))
channel(1, 1, "NOISE_A", "TP2", 31)
note("NOISE CHANNEL B: the same again, on its own", *g(5, 51))
channel(2, 2, "NOISE_B", "TP3", 57)
note("Q1, Q2: the emitter goes to +, the base to ground and the collector\nto nothing. That is on purpose.\n"
     "+12F = filtered 12 V. Each channel has its own filter,\nso the two hiss independently.\n"
     "The op-amp runs from 3.3 V so it can never put more\nthan 3.3 V on the controller's pins.", *g(74, 31), 1.5)

# --- screen and buttons -----------------------------------------------------------------------------------------
note("SCREEN AND BUTTONS@U4 turns the controller's 3.3 V signals into the 5 V ones the screen needs.@It must be an HCT chip: a plain 74HC595 may not hear 3.3 V.".replace("@", chr(10)), *g(74, 64))
s = sym("74xx:74HCT595", "U4", "74HCT595", *g(86, 82), fp="Package_DIP:DIP-16_W7.62mm", text=(86 * u + 2.5, 82 * u - 19, "left"))
m = sym("Display_Character:WC1602A", "DS1", "LCD1602", *g(112, 82), fp="trng:LCD1602", text=(112 * u + 2.5, 82 * u - 23.5, "left"))
for n, l in (("14", "DATA"), ("11", "CLOCK"), ("12", "LATCH")):
    q = (s[n][0] - 5 * u, s[n][1]); wire(s[n], q); label(l, *q)
for n, l in (("1", "RS"), ("2", "EN"), ("3", "LD4"), ("4", "LD5"), ("5", "LD6"), ("6", "LD7")):
    q = (s[n][0] + 4 * u, s[n][1]); wire(s[n], q); label(l, *q, 180)
for n in ("15", "7", "9"):
    nc(s[n])
q = (s["13"][0] - u, s["13"][1]); wire(s["13"], q, (q[0], q[1] + 3 * u)); gnd((q[0], q[1] + 3 * u))
q = (s["10"][0] - 5 * u, s["10"][1]); wire(s["10"], q); label("+5V", *q)
q = (s["16"][0], s["16"][1] - 2 * u); wire(s["16"], q, (q[0] - 4 * u, q[1])); label("+5V", q[0] - 4 * u, q[1]); gnd(s["8"])
for n, l in (("4", "RS"), ("6", "EN"), ("11", "LD4"), ("12", "LD5"), ("13", "LD6"), ("14", "LD7")):
    q = (m[n][0] - 4 * u, m[n][1]); wire(m[n], q); label(l, *q)
for n in "7 8 9 10".split():
    nc(m[n])
q = (m["5"][0] - 6 * u, m["5"][1]); wire(m["5"], q, (q[0], q[1] + 2 * u)); gnd((q[0], q[1] + 2 * u))
q = (m["2"][0], m["2"][1] - 2 * u); wire(m["2"], q, (q[0] - 4 * u, q[1])); label("+5V", q[0] - 4 * u, q[1]); gnd(m["1"])
q = (m["3"][0] + 5 * u, m["3"][1]); wire(m["3"], q); label("CONTRAST", *q, 180)
q = (m["15"][0] + 5 * u, m["15"][1]); wire(m["15"], q); label("LIGHT", *q, 180)
q = (m["16"][0] + 2 * u, m["16"][1]); wire(m["16"], q, (q[0], q[1] + 2 * u)); gnd((q[0], q[1] + 2 * u))
label("+5V", *g(74, 95)); q = R("R31", "100", *g(80, 95), 90); wire(g(74, 95), q["1"]); wire(q["2"], g(85, 95)); label("LIGHT", *g(85, 95), 180); flag(g(83, 95)); dot(*g(83, 95))
label("+5V", *g(90, 93)); c = C("C31", "100nF", *g(92, 94.5)); wire(g(90, 93), c["1"]); gnd(c["2"])
v = sym("Device:R_Potentiometer", "RV3", "5k", *g(104, 97), fp="Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical", text=(104 * u - 12, 97 * u - 1, "left"))
wire(v["1"], (v["1"][0], v["1"][1] - u), g(100, 94.5)); label("+5V", *g(100, 94.5)); wire(v["2"], (v["2"][0] + 5 * u, v["2"][1])); label("CONTRAST", v["2"][0] + 5 * u, v["2"][1], 180); gnd(v["3"])
for ref, l, cy, f in (("SW1", "ROLL", 70, "12mm"), ("SW2", "DICE", 77, "6mm"), ("SW4", "HOW_MANY", 84, "6mm"), ("SW5", "ADV_DIS", 91, "6mm")):
    s = sym("Switch:SW_Push", ref, l, *g(138, cy), fp="Button_Switch_THT:SW_PUSH" + ("-" if f == "12mm" else "_") + f, text=(138 * u, cy * u - 7.5, ""))
    q = (s["1"][0] - 5 * u, s["1"][1]); wire(s["1"], q); label(l, *q)
    q = (s["2"][0] + 2 * u, s["2"][1]); wire(s["2"], q, (q[0], q[1] + u)); gnd((q[0], q[1] + u))

# --- battery and 5 volts ------------------------------------------------------------------------------------------
note("BATTERY AND 5 V@F1 and D4 guard against a battery plugged in backwards.@The controller charges the battery from its USB socket.".replace("@", chr(10)), *g(122, 6))
j = sym("Connector_Generic:Conn_01x02", "J2", "BATTERY", *g(126, 16), rot=180, fp="Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical", text=(126 * u - 4, 16 * u - 7, "left"))
f = sym("Device:Polyfuse", "F1", "0.5A", *g(134, 16), rot=90, fp="Fuse:Fuse_Bourns_MF-RHT050")
wire(j["1"], (j["1"][0] + u, j["1"][1]), (j["1"][0] + u, f["1"][1] if f["1"][0] < f["2"][0] else f["2"][1]), min(f["1"], f["2"]))
wire(j["2"], (j["2"][0] + 2 * u, j["2"][1]), (j["2"][0] + 2 * u, 19 * u)); gnd((j["2"][0] + 2 * u, 19 * u))
s = sym("Switch:SW_SPDT", "SW3", "POWER", *g(145, 16), fp="trng:SLIDE_2.54", text=(145 * u - 4, 16 * u - 9, "left"))
wire(max(f["1"], f["2"]), s["2"]); dot(*g(139, 16)); nc(s["1"])
d = sym("Device:D_Schottky", "D4", "1N5817", *g(139, 19), rot=270, fp="Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", text=(139 * u + 3, 19 * u - 0.5, "left")); wire(d["1"], g(139, 16)); gnd(d["2"])
q = (s["3"][0] + 4 * u, s["3"][1]); wire(s["3"], q); label("BAT", *q, 180)
for ref, l, cy in (("D2", "USB5V", 27), ("D3", "BAT", 31)):
    d = sym("Device:D_Schottky", ref, "1N5817", *g(130, cy), rot=180, fp="Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", text=(130 * u - 3, cy * u - 6, "left"))
    wire(g(124, cy), d["2"]); label(l, *g(124, cy)); wire(d["1"], g(134, cy))
wire(g(134, 27), g(134, 31))
m = sym("trng:U1V11F5", "U3", "U1V11F5", *g(148, 27), fp="trng:U1V11F5", text=(148 * u - 6, 27 * u - 11, "left"))
wire(g(134, 27), m["2"]); dot(*g(134, 27)); c = CP("C8", "47uF", *g(138, 28.5), EL6); wire(c["1"], g(138, 27)); dot(*g(138, 27)); gnd(c["2"])
wire(m["1"], (m["1"][0] - 5 * u, m["1"][1])); label("POWER_ON", m["1"][0] - 5 * u, m["1"][1])
wire(m["3"], (m["3"][0], 31 * u)); gnd((m["3"][0], 31 * u)); wire(m["4"], g(157, 27)); label("+5V", *g(157, 27), 180)
label("POWER_ON", *g(124, 37)); r = R("R10", "4.7k", *g(131, 38.5)); wire(g(124, 37), r["1"]); gnd(r["2"])
note("R10 keeps the 5 V off (noise and screen)@until the software asks for it".replace("@", chr(10)), *g(136, 37), 1.5)

ver = re.search(r"\(version (\d+)\)", (SYMS / "Device.kicad_sym").read_text(encoding="utf-8")[:300])[1]
head = f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0") (uuid "{ROOT}") (paper "A3")\n' \
       '(title_block (title "True random number board") (rev "1.3") (date "2026-12-27"))\n'
(HERE / f"{NAME}.kicad_sch").write_text(head + "(lib_symbols\n" + "\n".join(used.values()) + ")\n" + "\n".join(out)
                                       + '\n(sheet_instances (path "/" (page "1")))\n)\n', encoding="utf-8")
(HERE / "trng.kicad_sym").write_text('(kicad_symbol_lib (version 20241209) (generator "trng")\n' + "\n".join(
    LIB[k].replace('(symbol "trng:', '(symbol "', 1) for k in ("trng:XIAO", "trng:B0512S-1W", "trng:U1V11F5")) + ")\n", encoding="utf-8")
def table(kind, ext, var, names):
    rows = [("trng", f"${{KIPRJMOD}}/trng.{ext}")] + [(n, f"${{{var}}}/{n}.{ext}") for n in names]
    (HERE / f"{kind}-lib-table").write_text(f"({'sym' if kind == 'sym' else 'fp'}_lib_table\n  (version 7)\n" + "".join(
        f'  (lib (name "{n}")(type "KiCad")(uri "{p}")(options "")(descr ""))\n' for n, p in rows) + ")\n")


table("sym", "kicad_sym", "KICAD10_SYMBOL_DIR", ["Device", "power", "Transistor_BJT", "Amplifier_Operational", "Connector", "Connector_Generic", "Switch", "74xx", "Display_Character"])
table("fp", "pretty", "KICAD10_FOOTPRINT_DIR", ["Resistor_THT", "Capacitor_THT", "LED_THT", "Package_DIP", "Package_TO_SOT_THT", "Potentiometer_THT", "MountingHole", "Button_Switch_THT", "Connector_JST", "Fuse", "Diode_THT"])
if not (HERE / "trng.kicad_pro").exists():
    (HERE / "trng.kicad_pro").write_text('{"meta": {"filename": "trng.kicad_pro", "version": 3}}\n')
cli = str(KICAD / "bin" / "kicad-cli.exe")
for a in (["sch", "erc", "--severity-all", "-o", "erc-report.txt", "trng.kicad_sch"], ["sch", "export", "netlist", "-o", "trng.net", "trng.kicad_sch"],
          ["sch", "export", "pdf", "-o", "trng-schematic.pdf", "trng.kicad_sch"]):
    p = subprocess.run([cli, *a], cwd=HERE, capture_output=True, text=True)
    print(" ".join(a[:3]), p.returncode, (p.stdout + p.stderr).strip()[-300:])
n = HERE / "trng.net"                                    # keep this computer's folder names out of the file
n.write_text(re.sub(r'\(source "[^"]*"\)', '(source "trng.kicad_sch")', n.read_text(encoding="utf-8")), encoding="utf-8")
