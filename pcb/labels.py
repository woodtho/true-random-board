# the printing on the board (run from make_board.py): part number, value and a few plain words
for r_, x_, y_ in (("C2", 42.6, 5.9), ("C4", 38.2, 21.0), ("C6", 37.6, 30.82), ("C11", 61.4, 41.3), ("C21", 61.4, 8.7),
                   ("C13", 62.2, 44.4), ("C23", 62.2, 5.6), ("C3", 31.6, 33.1), ("C1", 32.6 - S, 13.9), ("C8", 23.4 - S, 43.0)):
    text(f"{r_} {PARTS[r_][0].replace('uF', 'u').replace('nF', 'n')}", x_ + S, y_, 0.8)
for k_, y_ in (("1", 26.6), ("2", 23.4)):
    text(f"C{k_}2 10n", AT[f"C{k_}2"][0], y_, 0.8)
    x_, y_ = AT[f"RV{k_}"][:2]
    text(f"RV{k_} GAIN {'AB'[int(k_) - 1]}", x_, y_ - 1.65, 0.8); text("5k (502)", x_, y_ + 1.65, 0.8)
    x_, y_ = AT[f"Q{k_}"][:2]
    text(f"Q{k_} 2N3904", x_, y_ + 3.0, 0.8); text("E", x_ - 3.9, y_ - 1.4, 0.8); text("C", x_ + 3.9, y_ - 1.4, 0.8)
    text(f"C{k_}4 10n", 40.4, 47.4 if k_ == "1" else 33.7, 0.8)
    text(f"OUT {'AB'[int(k_) - 1]}", 38.5 + S, AT["TP2" if k_ == "1" else "TP3"][1] + 1.8, 0.8)
text("NOISE A", 93.2, 36.4, 1.1, bold=True); text("NOISE B", 93.2, 14.4, 1.1, bold=True)
text("C5", 51.0, 22.6, 0.8); text("100n", 51.0, 23.8, 0.8)
text("D1 POWER", 58.8, 3.9, 0.9); text("PS1 5V TO 12V", 31.2, 3.7, 0.8); text("NME0512SC", 31.2, 5.2, 0.8)
text("12V", 39.2, 10.3, 0.8); text("GND", 13.4, 46.0, 0.9)
text("U1  XIAO", 13.5, 25.5, 1.2, bold=True); text("USB", 3.6, 25.5, 1.2, bold=True, angle=90)
for i_, n_ in enumerate(("A0", "A1", "A2")):
    text(n_, AT["U1"][0] - 7.62 + 2.54 * i_, 31.4, 0.8)
for i_, n_ in enumerate(("5V", "GND", "3V3")):
    text(n_, AT["U1"][0] - 7.62 + 2.54 * i_, 19.6 + (0 if i_ != 1 else 1.1), 0.8)
for p_, y_ in (("BAT+", 0), ("BAT-", 0)):
    v_ = FPS["U1"].FindPadByNumber(p_).GetPosition()
    text(p_[-1], pcbnew.ToMM(v_.x) - OX, pcbnew.ToMM(v_.y) - OY - 1.7, 1.0, bold=True)
text("BAT", 14.6, 29.4, 0.8)
text("U2 MCP6022", 63.5, 25.0, 0.8)
text("U3 U1V11F5", 31.2, 25.5, 0.9); text("5V STEP-UP", 31.2, 27.2, 0.9)
for i_, n_ in enumerate(("SHDN", "VIN", "GND", "VOUT")):
    text(n_, 27.39 + 2.54 * i_, 20.9, 0.8, angle=90)
for r_ in ("D2", "D3", "D4"):
    text(r_, AT[r_][0] + 1.0, AT[r_][1] - 0.62, 0.8); text("5817", AT[r_][0] + 1.0, AT[r_][1] + 0.62, 0.8)
text("F1 0.5A", 91.0, 70.2, 0.8)
text("J2 BATTERY", 90.4, 58.1, 0.8)
for n_, s_ in (("1", "+"), ("2", "-")):
    v_ = FPS["J2"].FindPadByNumber(n_).GetPosition()
    text(s_, pcbnew.ToMM(v_.x) - OX, 56.4, 1.2, bold=True)
text("OFF", 85.6, 77.7, 1.1, bold=True); text("ON", 96.2, 77.7, 1.1, bold=True); text("SW3", 91.0, 77.7, 0.8)
text("RV3 CONTRAST", 15.0, 3.75, 0.8); text("5k (502)", 15.0, 7.05, 0.8)
text("U4 74AHCT595", 13.0, 67.6, 0.9, angle=90); text("C31 100n", 13.0, 83.6, 0.8)
for i_, n_ in ((0, "GND"), (1, "5V"), (14, "A"), (15, "K")):
    text(n_, AT["DS1"][0] + 2.54 * i_, 48.2, 0.8)
text("SCREEN 1602", 28.2, 48.2, 0.9, bold=True)
text("SCREEN POST", 11.6, 85.4, 0.8)
text("ROLL", 87.5, 85.2, 1.6, bold=True); text("DICE", 17.0, 88.3, 1.2, bold=True); text("HOW MANY", 37.0, 88.3, 1.2, bold=True); text("ADV/DIS", 57.0, 88.3, 1.2, bold=True)
for r_, n_ in (("SW2", 5.9), ("SW4", 5.9), ("SW5", 5.9)):
    text(r_, AT[r_][0] + n_, 93.3, 0.8)
text("SW1", 74.6, 93.0, 0.8)
text("BATTERY UNDER THE SCREEN", 47.4, 63.0, 1.5, bold=True); text("3.7V LiPo, UP TO 34 x 50 x 6 mm", 47.4, 67.0, 1.1)
text("WITH PROTECTION BOARD", 47.4, 69.5, 1.1); text("CHECK + AND - FIRST", 47.4, 72.0, 1.1)
text("TRUE RANDOM NUMBER BOARD v1.3", 37.0, 98.3, 1.0, bold=True)
text("TRUE RANDOM NUMBER BOARD v1.3", W / 2, 87.3, 1.3, layer=pcbnew.B_SilkS, bold=True)
