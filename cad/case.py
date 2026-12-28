r"""The 3D-printed case for the true random number board: base, lid, screen panel, four stripes, four button keys and a switch slider.
Styled like a 1980s home computer: beige, a black panel, coloured stripes, vent lines and sloped keys.

Run:  python case.py          (needs build123d)      Writes out/*.stl and checks the fit against the board's parts.

mm. x runs left to right and y from the back edge to the front, as on the board; z = 0 is the board's top face.
"""
import sys
from pathlib import Path

from build123d import (Align, Axis, Box, Cone, Cylinder, FontStyle, Part, Pos, Rectangle, RectangleRounded, Rot, Text, chamfer, export_stl,
                       extrude, fillet, loft, Plane)

OUT = Path(__file__).resolve().parent / "out"
# --- the board (pcb/make_board.py) --------------------------------------------------------------------------------
W = 100.0
HOLES = [(3.5, 3.5), (96.5, 3.5), (3.5, 96.5), (96.5, 96.5)]
LCD = (41.2, 65.9)                      # middle of the screen
LCD_TOP = 21.5                          # its front face: 11 mm socket + 10.5 mm (maker's drawing; 14.0 mm is the most the whole screen can be)
USB = (25.5, 13.7)                      # y and z of the XIAO's USB-C socket, at the left edge
KEYS = {"dice": (17.0, 93.3), "many": (37.0, 93.3), "adv": (57.0, 93.3)}      # TL1105: plunger 3.5 mm across, 9.5 mm tall
ROLL = (84.0, 92.6)                     # B3F-4055: plunger 3.8 mm square, 7.3 mm tall
SWITCH = (91.0, 74.0)                   # EG1218: knob 2 x 2 mm, its top at 7.4 mm, slides 2.5 mm
LED = (51.5, 4.0)
TRIM = {"RV3": (18.4, 6.6), "RV2": (67.5, 13.8), "RV1": (67.5, 38.6)}         # the trimmers' screws
# --- the case ---------------------------------------------------------------------------------------------------------
GAP, WALL, FLOOR, TOP = 0.8, 2.4, 2.4, 2.4
UNDER = 5.0                             # room under the board for cut legs
Z_IN = LCD_TOP + 1.1                    # inside of the lid
Z_TOP = Z_IN + TOP
Z_BOT = -1.6 - UNDER - FLOOR
INSERT = (4.1, 6.0)                     # heat-set M3 insert: hole across, deep
FIT = 1.1                               # this printer's holes come out about 0.6 mm small, so moving parts get 1.1 mm
C, M = Align.CENTER, Align.MIN
A, B_ = -GAP, W + GAP                   # inside faces


def box(x0, x1, y0, y1, z0, z1, r=0.0):
    s = Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * extrude(RectangleRounded(x1 - x0, y1 - y0, r) if r else Rectangle(x1 - x0, y1 - y0), z1 - z0)
    return s


def cyl(x, y, z0, z1, d):
    return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=(C, C, M))


def cone(x, y, z0, z1, d0, d1):
    return Pos(x, y, z0) * Cone(d0 / 2, d1 / 2, z1 - z0, align=(C, C, M))


LETTERING = {"case-lid": [], "case-base": [], "panel": []}              # filled in by lid() and base(), cut out by build()


def words(s, x, y, size, deep=0.6):
    # y runs towards the reader on the board, so text is turned over to read the right way
    t = Pos(x, y, Z_TOP - deep) * extrude(Text(s, font_size=size, font="Arial", font_style=FontStyle.BOLD, align=(C, C)).mirror(Plane.XZ), deep + 0.1)
    LETTERING["case-lid"].append((s, t))


def under(s, x, y, size=3.2, side=C, deep=0.6):
    """Lettering on the underside, to read with the case tipped over backwards or forwards: there y runs up the page."""
    t = Pos(x, y - 0.36 * size, Z_BOT - 0.1) * extrude(Text(s, font_size=size, font="Arial", font_style=FontStyle.BOLD, align=(side, Align.NONE)), deep + 0.1)
    LETTERING["case-base"].append((s, t))


# The quick guide on the underside. It has to stay true of software/code.py.
GUIDE = [("WHAT", "PICK. HOLD: NEXT GROUP"), ("HOW MANY", "1 TO 20. HOLD: BACK TO 1"), ("MODIFY", "DICE: BEST OR WORST OF 2"), ("", "CARDS: NEW DECK EACH TIME"),
         ("", "CODES: aA AND SYMBOLS"), ("", "MOST OTHERS: NO REPEATS"), ("CHARGE", "SWITCH ON, THEN USB-C"), ("SET NOISE", "HOLD WHAT + SWITCH ON")]


PANEL = 3.2, 79.2, 43.2, 77.6            # the black panel round the screen: x and y
INLAY, PROUD = 1.4, 0.8                  # how far it's let into the lid, and how far it stands out
Z_PANEL = Z_TOP + PROUD
STRIPES = 46.6, 75.6, 45.4               # x from and to, y of the first; each is 2.05 further on
ERAS = Path(r"C:\Windows\Fonts\ERASBD.TTF")                                   # an 80s typeface that comes with Office; Arial does if it's missing


def panel():
    LETTERING["panel"].clear()
    x0, x1, y0, y1 = PANEL
    s = box(x0, x1, y0, y1, Z_TOP - INLAY, Z_PANEL, 2.0)
    s = chamfer(s.faces().sort_by(Axis.Z)[-1].edges(), 0.5)
    x, y = LCD
    s -= box(x - 33, x + 33, y - 9, y + 9, Z_IN, Z_PANEL + 1, 0.6)
    s -= loft([Pos(x, y, Z_TOP - INLAY + 0.6) * Rectangle(66, 18), Pos(x, y, Z_PANEL + 0.01) * Rectangle(69, 20)])
    x0, x1, y0 = STRIPES
    s -= box(x0 - 0.2, x1 + 0.2, y0 - 0.2, y0 + 8.3, Z_IN, Z_PANEL + 1)
    face = {"font_path": str(ERAS)} if ERAS.exists() else {"font": "Arial", "font_style": FontStyle.BOLD}
    t = Pos(24.9, 49.4, Z_PANEL - 0.6) * extrude(Text("TRUE RANDOM", font_size=4.5, align=(C, C), **face).mirror(Plane.XZ), 0.7)
    LETTERING["panel"].append(("TRUE RANDOM", t))
    return s


def stripe(i):
    """Four little bars, all the same, one of each colour."""
    x0, x1, y0 = STRIPES
    return box(x0, x1, y0 + 2.05 * i, y0 + 2.05 * i + 1.95, Z_TOP - INLAY, Z_PANEL)


def base():
    LETTERING["case-base"].clear()
    s = box(A - WALL, B_ + WALL, A - WALL, B_ + WALL, Z_BOT, 0, 6.2)
    s = chamfer(s.faces().sort_by(Axis.Z)[0].edges(), 0.8)
    s -= box(A, B_, A, B_, Z_BOT + FLOOR, 1, 3.8)
    lip = box(A - 1.0, B_ + 1.0, A - 1.0, B_ + 1.0, -1, 2.4, 4.8) - box(A, B_, A, B_, -2, 3, 3.8)       # the lid drops over this
    for x, y in HOLES:
        lip -= box(x - 7.6, x + 7.6, y - 7.6, y + 7.6, 0, 3)
    s += lip
    for x, y in HOLES:
        s += cyl(x, y, Z_BOT + 0.1, -1.6, 8.0)
        s -= cyl(x, y, Z_BOT - 1, 1, 3.8)                                     # M3 x 10 from underneath
        s -= cyl(x, y, Z_BOT - 1, -5.4, 7.0)
    for i in range(5):                                                        # air, and a way for a swelling battery to show itself
        s -= box(35 + i * 6, 38 + i * 6, 58, 80, Z_BOT - 1, Z_BOT + FLOOR + 1, 1.4)
    under("TRUE RANDOM", 50, 89, 5.5)
    for i, (name, what) in enumerate(GUIDE):
        if name:
            under(name, 8, 52.5 - 5 * i, side=M)
        under(what, 32, 52.5 - 5 * i, side=M)
    under("woodtho.github.io/true-random-board", 50, 9.5)                # small letters: the web address needs them
    return s


KEY_W, KEY_H = 14.0, 11.0
TAPER = 1.2                              # the keys slope in by this much on every side
ROLL_W, ROLL_H, ROLL_DX = 15.0, 12.5, -1.0
FRONT = 100.5


def key_flange(y):
    return min(14.4, 2 * (FRONT - y))


def sloped(w, h, z0, z1, z2, r):
    """A keycap: straight from z0 to z1, then sloping in to its face at z2."""
    s = Pos(0, 0, z0) * extrude(RectangleRounded(w, h, r), z1 - z0)
    s += loft([Pos(0, 0, z1) * RectangleRounded(w, h, r), Pos(0, 0, z2) * RectangleRounded(w - 2 * TAPER, h - 2 * TAPER, r)])
    return chamfer(s.faces().sort_by(Axis.Z)[-1].edges(), 0.4)


def lid():
    LETTERING["case-lid"].clear()
    s = box(A - WALL, B_ + WALL, A - WALL, B_ + WALL, 0, Z_TOP, 6.2)
    s = chamfer(s.faces().sort_by(Axis.Z)[-1].edges(), 1.0)
    s -= box(A, B_, A, B_, -1, Z_IN, 3.8)
    s -= box(A - 1.3, B_ + 1.3, A - 1.3, B_ + 1.3, -1, 2.8, 5.1)              # room for the base's lip
    for x, y in HOLES:
        s += (box(x - 7.6, x + 7.6, y - 7.6, y + 7.6, 0, 3) & (box(A - WALL, B_ + WALL, A - WALL, B_ + WALL, 0, 3, 6.2) - box(A, B_, A, B_, -1, 4, 3.8)))
        s += cyl(x, y, 0, Z_IN + 0.1, 8.0)
        sx, sy = (-1 if x < 50 else 1), (-1 if y < 50 else 1)                 # web the pillar into its corner
        s += box(*sorted((x, x + sx * 4.5)), *sorted((y, y + sy * 4.5)), 0, Z_IN + 0.1) & box(A - 1, B_ + 1, A - 1, B_ + 1, -1, Z_TOP, 4.8)
        s -= cyl(x, y, -0.1, INSERT[1], INSERT[0])
        s -= cone(x, y, -0.1, 0.5, INSERT[0] + 1.0, INSERT[0])
    # the screen. The panel's own opening is smaller, so it hides this edge
    x, y = LCD
    s -= box(x - 33.8, x + 33.8, y - 9.8, y + 9.8, Z_IN - 1, Z_TOP + 1, 0.6)
    x0, x1, y0, y1 = PANEL
    s -= box(x0 - 0.25, x1 + 0.25, y0 - 0.25, y1 + 0.25, Z_TOP - INLAY, Z_TOP + 1, 2.25)
    # vent lines: on top, and round the sides below the USB-C opening. They don't go through
    for i in range(6):
        s -= box(6, 60, 29.2 + 2.2 * i, 30.3 + 2.2 * i, Z_TOP - 0.8, Z_TOP + 1, 0.5)
    for z in (4.4, 6.2, 8.0):
        s -= box(A - 5, B_ + 5, A - 5, B_ + 5, z - 0.45, z + 0.45) - box(A - WALL + 0.8, B_ + WALL - 0.8, A - WALL + 0.8, B_ + WALL - 0.8, z - 1, z + 1, 5.4)
    # USB-C plug
    y, z = USB
    s -= Pos(A - WALL / 2, y, z) * Rot(0, 90, 0) * extrude(RectangleRounded(9.0, 14.6, 2.6), 3, both=True)
    # keys and slider
    for kx, ky in KEYS.values():
        s -= box(kx - (KEY_W + FIT) / 2, kx + (KEY_W + FIT) / 2, ky - (KEY_H + FIT) / 2, ky + (KEY_H + FIT) / 2, Z_IN - 1, Z_TOP + 1, 1.8)
    kx, ky = ROLL[0] + ROLL_DX, ROLL[1]
    s -= box(kx - (ROLL_W + FIT) / 2, kx + (ROLL_W + FIT) / 2, ky - (ROLL_H + FIT) / 2, ky + (ROLL_H + FIT) / 2, Z_IN - 1, Z_TOP + 1, 3.5)
    x, y = SWITCH
    s -= box(x - (6 + 2.5 + FIT) / 2, x + (6 + 2.5 + FIT) / 2, y - (5 + FIT) / 2, y + (5 + FIT) / 2, Z_IN - 1, Z_TOP + 1, 1.0)
    # little holes: the light, and a screwdriver to each trimmer
    s -= cyl(*LED, Z_IN - 1, Z_TOP + 1, 5.0)
    for x, y in TRIM.values():
        s -= cyl(x, y, Z_IN - 1, Z_TOP + 1, 5.0)
    words("WHAT", KEYS["dice"][0], 80.3, 3.4)
    words("HOW MANY", KEYS["many"][0], 80.3, 3.4)
    words("MODIFY", KEYS["adv"][0], 80.3, 3.4)
    words("HOLD: JUMP", KEYS["dice"][0], 84.5, 2.8)
    words("HOLD: 1", KEYS["many"][0], 84.5, 2.8)
    words("ROLL", ROLL[0] + ROLL_DX, 82.0, 5.4)
    words("OFF", 85.0, 67.6, 3.6)
    words("ON", 97.0, 67.6, 3.6)
    words("CONTRAST", 34.5, 6.6, 3.4)
    words("POWER", 51.5, 10.8, 3.4)
    words("NOISE B", 79.5, 13.8, 3.4)
    words("NOISE A", 79.5, 38.6, 3.4)
    words("< USB-C", 9.5, USB[0], 3.4)
    return s


def key(kind, x, y):
    """Sits on the switch's own plunger; the collar keeps it in. Printed face down."""
    if kind == "roll":
        face, up, pocket = 3.2, 7.3, 3.8
        cx = x + ROLL_DX
        s = Pos(cx, y, 0) * sloped(ROLL_W, ROLL_H, Z_IN - 0.4 - 1.8, Z_TOP + 0.5, Z_TOP + face, 3.0)
        collar = Pos(cx, y, 0) * loft([Pos(0, 0, Z_IN - 0.4 - 3.6) * RectangleRounded(ROLL_W, ROLL_H, 3.0), Pos(0, 0, Z_IN - 0.4 - 1.6) * RectangleRounded(ROLL_W + 3.6, ROLL_H + 3.4, 3.4)])
        collar += box(cx - ROLL_W / 2 - 1.8, cx + ROLL_W / 2 + 1.8, y - ROLL_H / 2 - 1.7, y + ROLL_H / 2 + 1.7, Z_IN - 0.4 - 1.6, Z_IN - 0.4, 3.4)
        s += collar
        s += cyl(x, y, up - 1.4, Z_IN - 0.6, 9.0)
        s -= box(x - (pocket + 1.0) / 2, x + (pocket + 1.0) / 2, y - (pocket + 1.0) / 2, y + (pocket + 1.0) / 2, 0, up + 0.1)
    else:
        face, up, pocket = 3.0, 9.5, 3.5
        f = key_flange(y)
        w, top = KEY_W + 3.2, Z_IN - 0.4
        s = Pos(x, y, 0) * sloped(KEY_W, KEY_H, top - 1.8, Z_TOP + 0.5, Z_TOP + face, 1.3)
        s += Pos(x, y, top - 1.6) * extrude(RectangleRounded(w, f, 2.4), 1.6)
        s += Pos(x, y, 0) * loft([Pos(0, 0, top - 1.6 - 3.4) * RectangleRounded(w - 6.8, f - 6.8, 2.4), Pos(0, 0, top - 1.6) * RectangleRounded(w, f, 2.4)])
        s += cyl(x, y, up - 1.4, Z_IN - 0.6, 7.6)
        s -= cyl(x, y, 0, up + 0.1, pocket + 1.1)
    return s


def slider(on=True):
    x, y = SWITCH[0] + (1.25 if on else -1.25), SWITCH[1]
    s = box(x - 3, x + 3, y - 2.5, y + 2.5, 5.7, Z_TOP + 1.4, 0.8)
    s = chamfer(s.faces().sort_by(Axis.Z)[-1].edges(), 0.5)
    s += box(x - 6.6, x + 6.6, y - 5.5, y + 5.5, Z_IN - 0.4 - 1.8, Z_IN - 0.4, 1.0)
    s -= box(x - 1.45, x + 1.45, y - 1.45, y + 1.45, 5, 7.6)                    # over the switch's knob
    return s


def board_parts():
    """Everything on the board as simple blocks, a little generous. Used only for the fit check and the pictures."""
    p = {"board": box(0, W, 0, W, -1.6, 0, 3), "legs": box(3, 97, 9, 91, -4.2, -1.6)}
    p["screen circuit board"] = box(1.2, 81.2, 47.9, 83.9, 8.1, 12.6)
    p["screen"] = box(5.6, 76.8, 53.3, 78.5, 12.6, LCD_TOP)
    p["battery"] = box(22, 72.8, 52.2, 86.4, 0, 6.5)
    p["XIAO"] = box(1.3, 22.3, 16.6, 34.4, 0, 13.6)
    p["USB socket"] = box(-0.2, 7.2, 21, 30, 12.1, 15.3)
    p["converter"] = box(25.3, 37.1, 2.4, 8.9, 0, 10.6)
    p["trimmers"] = box(10.2, 19.8, 3, 7.8, 0, 11.6) + box(59.3, 68.9, 10, 15, 0, 11.6) + box(59.3, 68.9, 35, 39.9, 0, 11.6)
    p["tall capacitors"] = box(22.8, 57.6, 6.7, 47.4, 0, 12.5) + box(69.4, 77.2, 3.2, 14.8, 0, 12.5) + box(69.4, 77.2, 35.4, 46.9, 0, 12.5)
    p["noise parts"] = box(58, 97, 8, 42, 0, 9)
    p["battery plug and fuse"] = box(86.5, 94.4, 49.5, 56, 0, 10.5) + box(86.8, 95, 65.2, 69, 0, 9.6)
    p["slide switch"] = box(85.2, 96.8, 72, 76, 0, 5.4)
    p["roll switch"] = box(78, 90, 86.6, 98.6, 0, 4.3)
    p["small switches"] = Part() + [box(x - 3.2, x + 3.2, y - 3.2, y + 3.2, 0, 3.8) for x, y in KEYS.values()]
    p["screen posts"] = Part() + [cyl(x, 81.4, 0, 15.5, 5.4) for x in (3.7, 78.7)]
    return p


def build(lettered=True):
    parts = {"case-base": base(), "case-lid": lid(), "panel": panel(), "slider": slider(), "key-roll": key("roll", *ROLL)}
    for n, p in KEYS.items():
        parts[f"key-{n}"] = key("small", *p)
    for i in range(4):
        parts[f"stripe-{i + 1}"] = stripe(i)
    for n in LETTERING if lettered else ():
        parts[n] = Part() + (parts[n] - [q for _, t in LETTERING[n] for q in t.solids()])
    return parts


def vol(a, b):
    r = a & b
    return 0 if r is None else (r.volume if hasattr(r, "volume") else sum(q.volume for q in r))


def check(P):
    bad = []
    brd = board_parts()
    for n, p in P.items():
        k = len(p.solids())
        if k != 1:
            bad.append(f"{n} is in {k} pieces")
        for m, q in brd.items():
            v = vol(p, q)
            if v > 0.05:
                bad.append(f"{n} runs into the {m}: {v:.1f} mm3")
    names = list(P)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = vol(P[a], P[b])
            if v > 0.05:
                bad.append(f"{a} runs into {b}: {v:.1f} mm3")
    # keys still clear everything when pressed, and at the switch's other end
    for n in ("key-roll", "key-dice", "key-many", "key-adv"):
        for z in (-0.8, 0.35):
            q = Pos(0, 0, z) * P[n]
            for m in ("case-lid", "panel", "screen circuit board", "screen", "screen posts", "battery"):
                v = vol(q, P.get(m) or brd[m])
                if v > 0.05:
                    bad.append(f"{n} moved {z} mm hits the {m}")
    off = slider(False)
    if vol(off, P["case-lid"]) > 0.05 or vol(off, brd["screen"]) > 0.05 or vol(off, brd["screen circuit board"]) > 0.05:
        bad.append("the slider can't reach OFF")
    # is this check awake? a lid 3 mm too low, and a key one row out, must both be caught
    if vol(Pos(0, 0, -3) * P["case-lid"], brd["screen"]) < 1 or vol(Pos(0, -8, 0) * P["key-roll"], P["case-lid"]) < 1:
        bad.append("the fit check itself isn't working")
    # lettering: all of it on solid plastic, and none of it touching any other
    for n, dz in (("case-lid", -0.8), ("panel", -0.8), ("case-base", 0.8)):
        for i, (s, t) in enumerate(LETTERING[n]):
            if vol(Pos(0, 0, dz) * t, P[n]) < 0.99 * t.volume:
                bad.append(f"'{s}' on {n} runs over an edge or a hole")
            a = t.bounding_box()
            for s2, t2 in LETTERING[n][i + 1:]:
                b = t2.bounding_box()
                if min(a.max.X, b.max.X) - max(a.min.X, b.min.X) > -0.8 and min(a.max.Y, b.max.Y) - max(a.min.Y, b.min.Y) > -0.8:
                    bad.append(f"'{s}' and '{s2}' on {n} are too close")
    # the whole of the screen's lit part must show through the panel and the lid
    if any(vol(box(LCD[0] - 32.3, LCD[0] + 32.3, LCD[1] - 8, LCD[1] + 8, LCD_TOP, 40), P[n]) > 0.01 for n in ("case-lid", "panel")):
        bad.append("something covers the screen")
    # openings: a plug, the screen and a screwdriver must get through
    y, z = USB
    if vol(Pos(-5, y, z) * Box(12, 12.4, 6.6), P["case-lid"]) > 0.01:
        bad.append("a USB-C plug doesn't fit the opening")
    for x, y in TRIM.values():
        if vol(cyl(x, y, 12, 40, 3.5), P["case-lid"]) > 0.01:
            bad.append("no way in to a trimmer")
    return bad


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    P, plain = build(), build(False)                      # lettering only takes plastic away, so the plain ones are quicker to check, and stricter
    for n, p in P.items():
        b = p.bounding_box()
        print(f"{n:10} {b.size.X:6.1f} x {b.size.Y:6.1f} x {b.size.Z:5.1f} mm  {p.volume / 1000 * 1.24:5.0f} g solid")
    bad = check(plain) + [f"{n} is in {len(p.solids())} pieces" for n, p in P.items() if len(p.solids()) != 1]
    print("fit check:", "no clashes" if not bad else "")
    print(*bad, sep="\n")
    down = Rot(180, 0, 0)
    flip = Plane.XZ                                                          # board y runs forwards; mirror into a right-handed print
    for n, p in P.items():
        if n in ("stripe-2", "stripe-3", "stripe-4"):                        # the same as the first
            continue
        q, n = p.mirror(flip), n.replace("stripe-1", "stripe")
        q = q if n == "case-base" else down * q
        b = q.bounding_box()
        q = Pos(-b.center().X, -b.center().Y, -b.min.Z) * q
        export_stl(q, str(OUT / f"{n}.stl"), tolerance=0.02, angular_tolerance=0.2)
    # a quick test print: the lid's front right corner, with the ROLL hole and one screw post
    q = down * Part((P["case-lid"] & box(69, 110, 78, 110, 8, 40)).solids()[0].wrapped).mirror(flip)
    b = q.bounding_box()
    export_stl(Pos(-b.center().X, -b.center().Y, -b.min.Z) * q, str(OUT / "fit-test.stl"), tolerance=0.02, angular_tolerance=0.2)
    if bad:
        sys.exit(1)
