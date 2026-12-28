"""Runs code.py on a PC with a pretend XIAO: pretend noise, buttons, 74HCT595 and 1602 screen.
The pretend screen follows the HD44780 datasheet from the actual wire changes, and complains about bad ones.

It proves the logic, not the hardware: the noise here comes from Python's random module. Needs Pillow. Writes screens.png.
"""
import collections
import datetime
import importlib.util
import math
import os
import random
import sys
import tempfile
import types
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
T = {"now": 0.0}


class Stop(Exception):
    pass


def mod(name, **k):
    m = types.ModuleType(name)
    m.__dict__.update(k)
    sys.modules[name] = m


class Analog:
    def __init__(self, pin): self.pin = pin
    @property
    def value(self):
        T["now"] += 60e-6
        return max(0, min(65535, int(SRC[self.pin](T["now"]) / 3.3 * 65535)))


class Pin:
    def __init__(self, pin): self.pin = pin
    def switch_to_input(self, pull): assert pull == "up"
    def switch_to_output(self, value): wire(self.pin, value)
    @property
    def value(self): return OUT[self.pin][0] if self.pin in OUT else not any(p == self.pin and a <= T["now"] < b for p, a, b in PRESSES)
    @value.setter
    def value(self, v): wire(self.pin, v)


class Lcd:
    """74HCT595 outputs B-G to RS, E, D4-D7, then an HD44780."""

    def __init__(self):
        self.shift, self.out, self.power = 0, 0, False
        self.reset()

    def reset(self):
        self.ram, self.cg, self.at, self.cgat, self.four, self.half, self.on = [32] * 128, [0] * 64, 0, None, False, None, False

    def edge(self, pin, v):
        if pin == "D5" and v:
            self.shift = (self.shift << 1 | int(OUT["D4"][0])) & 255
        if pin == "D6" and v:
            old, self.out = self.out, self.shift
            if not self.power:
                return
            if self.out & 4 and not old & 4:
                assert (old ^ self.out) & 0b1111010 == 0, "RS or data changed as E went up"
            if old & 4 and not self.out & 4:
                assert (old ^ self.out) & 0b1111010 == 0, "RS or data changed as E went down"
                self.nibble(old >> 3 & 15, old >> 1 & 1)

    def nibble(self, n, rs):
        if not self.four:
            assert not rs and n in (2, 3)
            self.four = n == 2
        elif self.half is None:
            self.half = n
        else:
            v, self.half = self.half << 4 | n, None
            self.data(v) if rs else self.command(v)

    def data(self, v):
        if self.cgat is not None:
            self.cg[self.cgat] = v
            self.cgat += 1
        else:
            self.ram[self.at] = v
            self.at += 1

    def command(self, c):
        if c & 128: self.at, self.cgat = c & 127, None
        elif c & 64: self.cgat = c & 63
        elif c & 32: assert c == 0x28
        elif c & 8: self.on = bool(c & 4)
        elif c == 1: self.ram, self.at, self.cgat = [32] * 128, 0, None
        else: assert c == 6

    def lines(self):
        return ["".join(map(chr, self.ram[o:o + 16])) for o in (0, 64)] if self.power and self.on else ["", ""]

    def picture(self):
        im = Image.new("RGB", (16 * 12 + 12, 2 * 20 + 12), "#1d3fd1" if self.power else "#26304a")
        d = ImageDraw.Draw(im)
        for r, s in enumerate(self.lines()):
            for i, ch in enumerate(s):
                x, y = 6 + i * 12, 6 + r * 20
                if ord(ch) < 8:
                    for row in range(8):
                        for c in range(5):
                            if self.cg[ord(ch) * 8 + row] >> (4 - c) & 1: d.rectangle((x + c * 2, y + row * 2, x + c * 2 + 1, y + row * 2 + 1), fill="white")
                else:
                    d.text((x, y), ch, font=FONT, fill="white")
        return im


FONT = ImageFont.truetype("consola.ttf", 17)


def wire(pin, v):
    was = OUT.get(pin, (False, 0))[0]
    if v != was or pin not in OUT:
        OUT[pin] = (v, T["now"])
        if pin == "D7":
            LCD.power = v
            LCD.reset()
            assert not v or not any(OUT[p][0] for p in ("D4", "D5", "D6")), "driving an unpowered chip"
        if v != was:
            assert pin not in ("D4", "D5", "D6") or not v or LCD.power, "driving an unpowered chip"
            LCD.edge(pin, v)


def sleep(s):
    T["now"] += s
    for at, label in SHOTS:
        if label not in PICS and T["now"] >= at:
            PICS[label], TEXT[label] = LCD.picture(), LCD.lines()
    if T["now"] > END[0]:
        raise Stop


OUT, TEXT, LCD = {}, {}, Lcd()
PRESSES, SHOTS, PICS, END = [], [], {}, [0]
mod("analogio", AnalogIn=Analog)
mod("board", A0="A0", A1="A1", A2="A2", D7="D7", VBATT="VB", READ_BATT_ENABLE="P14", CHARGE_RATE="P13", **{f"D{i}": f"D{i}" for i in (3, 4, 5, 6, 8, 9, 10)})
mod("digitalio", DigitalInOut=Pin, Pull=types.SimpleNamespace(UP="up"))
os.chdir(HERE)                                            # words.txt is here
spec = importlib.util.spec_from_file_location("trng_code", HERE / "code.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
C.time = types.SimpleNamespace(sleep=sleep, monotonic=lambda: T["now"])

rnd = random.Random(7)
hiss = lambda s: lambda t: 1.58 + rnd.gauss(0, s)
twelve = lambda v: lambda t: v * 22 / 122
hum = lambda t: 1.58 + 0.5 * math.sin(2 * math.pi * 60 * t) + rnd.gauss(0, 0.01)
last = [1.58]
def lead(t):
    last[0] = 1.58 + rnd.gauss(0, 0.3)
    return last[0]
copy = lambda t: last[0] + rnd.gauss(0, 0.1)              # B is mostly A
GOOD = {"A0": hiss(0.3), "A1": hiss(0.25), "A2": twelve(12.0), "VB": lambda t: 3.9 * 510 / 1510}


def powered(f):
    """In the whole program the noise only comes once the circuit has been on for half a second."""
    return lambda t: f(t) if OUT["D7"][0] and t - OUT["D7"][1] > 0.5 else 0.02


SRC = dict(GOOD)
dice = C.Roller(Analog("A0"), Analog("A1"), Analog("A2"))

# 1. every fault is caught, and no number comes out
cases = [("good noise", {}, None), ("no 12 V", {"A2": twelve(4.6)}, "12V IS"), ("A dead", {"A0": hiss(0.002)}, "A TOO QUIET"), ("B dead", {"A1": hiss(0.002)}, "B TOO QUIET"),
         ("A stuck at 0", {"A0": lambda t: 0.0}, "A TOO QUIET"), ("B far too loud", {"A1": hiss(3)}, "B TOO LOUD"), ("A only mains hum", {"A0": hum}, "A IS HUMMING"),
         ("A two-level", {"A0": lambda t: 1.3 if rnd.random() < .5 else 1.8}, "A IS STUCK"), ("both the same", {"A0": lead, "A1": copy}, "A COPIES B")]
for label, change, want in cases:
    SRC.clear(); SRC.update(GOOD); SRC.update(change)
    v, why = dice.roll(6, 1)
    assert (v is not None and why is None) if want is None else (v is None and why.startswith(want)), (label, v, why)
    print(f"{label:18} -> {'a number' if want is None else why}")

# 2. good noise is never turned away, and the numbers are even
SRC.clear(); SRC.update(GOOD)
# hats: nothing comes out twice until everything has, and every order is equally likely
for label, n, hand in (("CARD", 52, 5), ("NAME", 8, 3), ("WEEKDAY", 7, 10), ("1 to 100", 100, 1)):
    for m, start in ((0, []), (0, [2, 5])):
        out = {label: list(start)}
        got = []
        while len(got) + len(start) < n:
            v, why = C.play(dice, label, n, hand, m, out)
            assert not why and len(v) == min(hand, n - len(start) - len(got))
            got += v
        assert sorted(got + start) == list(range(1, n + 1))
        assert len(C.play(dice, label, n, hand, m, out)[0]) == min(hand, n) == len(out[label]), "it starts again"
for _ in range(30):                                       # a new deck each time: never two the same in one hand, and nothing is remembered
    out = {}
    assert len(set(C.play(dice, "CARD", 52, 10, 0, out)[0])) == 10 and out == {}
orders = collections.Counter(tuple(C.play(dice, "HAT", 4, 4, 0, {"HAT": []})[0]) for _ in range(4800))
chi = sum((v - 200) ** 2 / 200 for v in orders.values())
print(f"4800 shuffles of 4 things: {len(orders)} of 24 orders seen, chi-squared {chi:.1f} (under 49.7 is normal)")
assert len(orders) == 24 and chi < 49.7
balls = collections.Counter()
for _ in range(400):
    v = C.play(dice, C.PICK, 49, 10, 0, {})[0]
    assert len(v) == 60 and all(t == sorted(set(t)) and len(t) == 6 for t in (v[i:i + 6] for i in range(0, 60, 6)))
    balls.update(v)
chi = sum((balls[i] - 24000 / 49) ** 2 / (24000 / 49) for i in range(1, 50)) * 48 / 43     # six different balls spread a little more evenly
print(f"4000 lottery tickets: no doubles, every ball seen, chi-squared {chi:.1f} (under 84.0 is normal)")
assert set(balls) == set(range(1, 50)) and chi < 84.0
SRC["A0"] = hiss(0.002)
out = {"CARD": [1, 2]}
assert C.play(dice, "CARD", 52, 5, 0, out) == (None, "A TOO QUIET") and out == {"CARD": [1, 2]} and C.play(dice, C.PICK, 49, 1, 0, out) == (None, "A TOO QUIET")
SRC.update(GOOD)
N, count = 3000, collections.Counter()
for _ in range(N // 10):
    v, why = dice.roll(6, 10)
    assert why is None and len(v) == 10
    count.update(v)
chi = sum((count[i] - N / 6) ** 2 / (N / 6) for i in range(1, 7))
print(f"{N} D6, ten at a time: {[count[i] for i in range(1, 7)]}, chi-squared {chi:.1f} (under 20.5 is normal)")
assert set(count) == set(range(1, 7)) and chi < 20.5
SMALL = [d for d in C.DICE if d[1] <= 100]
for label, n in SMALL:                                    # every dice reaches every side, and nothing outside it
    seen = {x for _ in range(max(4, n * 12 // 20)) for x in dice.roll(n, 20)[0]}
    assert seen == set(range(1, n + 1)), (label, seen)
print("every side comes up on:", ", ".join(d[0] for d in SMALL))
for label, n in [d for d in C.DICE if d[1] > 100 and d[0] not in C.LONG]:        # the big ranges: inside the limits, and spread evenly over ten slices
    v = [x for _ in range(400) for x in dice.roll(n, 10)[0]]
    ten = collections.Counter((x - 1) * 10 // n for x in v)
    chi = sum((ten[i] - 400) ** 2 / 400 for i in range(10))
    print(f"{label}: lowest {min(v)}, highest {max(v)}, chi-squared {chi:.1f} (under 27.9 is normal)")
    assert 1 <= min(v) and max(v) <= n and chi < 27.9
best = [max(dice.roll(20, 2)[0]) for _ in range(1500)]
print(f"D20 advantage averages {sum(best) / 1500:.2f} (theory 13.82)")
assert abs(sum(best) / 1500 - 13.825) < 0.5
false = sum(bool(C.fault(*C.gather(dice.a, dice.b), 12.0)) for _ in range(500))
print(f"good batches wrongly refused: {false} of 500")
dice.refill = lambda: None                                # the leftover rule on its own: 0xffffffff is skipped, 7 mod 6 + 1 = 2
real, C.hashlib = C.hashlib, types.SimpleNamespace(new=lambda *a: types.SimpleNamespace(digest=lambda: b"\xff\xff\xff\xff" + b"\x00\x00\x00\x07" * 7))
assert dice.roll(6, 9) == ([2] * 9, None) and dice.pick([6, 5, 4]) == ([2, 3, 4], None)
C.hashlib = real
del dice.refill                                           # fresh noise again
# after a roll, the memory no longer holds what made it
seen, real = [], C.gather
C.gather = lambda a, b: seen.append(real(a, b)) or seen[-1]
v = dice.roll(1000000, 5)[0]
C.gather = real
assert len(seen) == 1 and not any(seen[0][0]) and not any(seen[0][1]), "the readings are wiped"
dice.refill = lambda: None                                # someone who copies the memory now can't get that roll back
assert dice.roll(1000000, 5)[0] != v
del dice.refill
assert "CIRCUITPY_BLE_WORKFLOW = false" in (HERE / "settings.toml").read_text(encoding="ascii").splitlines(), "Bluetooth is off"
print("the readings are wiped, the last roll can't be worked out from the memory, and Bluetooth is off")
# the words on the screen, for every kind of roll
for args, want in ((("D20", 20, 1, 0, [17]), ("D20           17", "")), (("D20", 20, 1, 1, [6, 17]), ("D20 ADV       17", "6 and 17")), (("D20", 20, 1, 2, [6, 17]), ("D20 DIS        6", "6 and 17")),
                   (("D6", 6, 2, 0, [4, 5]), ("2D6      Total 9", "4+5")), (("D6", 6, 2, 1, [4, 5, 6, 1]), ("2D6 ADV        9", "9 and 7")), (("D100", 100, 10, 2, [100] * 20), ("10D100 DIS  1000", "1000 and 1000")),
                   (("COIN", 2, 1, 0, [1]), ("COIN       HEADS", "")), (("COIN", 2, 3, 0, [1, 2, 1]), ("3 COINS       2H", "H T H")), (("COIN", 2, 1, 2, [1, 2]), ("COIN DIS   TAILS", "HEADS and TAILS")),
                   (("1 to 1000", 1000, 1, 0, [732]), ("1 to 1000", "732")), (("1 to 100", 100, 3, 0, [7, 41, 100]), ("3x 1 to 100", "7, 41, 100")),
                   (("COIN", 2, 10, 1, [1] * 10 + [2] * 10), ("10 COINS ADV 10H", "10 and 0 HEADS"))):
    assert C.result(*args) == want, (args, C.result(*args))
# dates and times, against Python's own calendar
for years in ((2000, 2099), (1897, 1905), (2024, 2024)):
    C.YEARS = years
    days = C.before(years[1] + 1) - C.before(years[0])
    first = datetime.date(years[0], 1, 1)
    assert first + datetime.timedelta(days - 1) == datetime.date(years[1], 12, 31)
    for i in range(days):
        d = first + datetime.timedelta(i)
        assert C.date(i + 1) == f"{d:%a} {d.day} {d:%b} {d.year}".upper(), d
    print(f"every date from {years[0]} to {years[1]} is right: {days}")
C.YEARS = (2000, 2099)
for i in range(1440):
    t = datetime.datetime(2000, 1, 1) + datetime.timedelta(minutes=i)
    assert C.clock(i + 1) == f"{t:%I:%M %p}".lstrip("0")
    C.CLOCK = 24
    assert C.clock(i + 1) == f"{t:%H:%M}"
    C.CLOCK = 12
last_moment = dict(C.DICE)["DATE+TIME"]
assert C.spell("DATE+TIME", 1) == "SAT 1 JAN 2000 12:00 AM" and C.spell("DATE+TIME", last_moment) == "THU 31 DEC 2099 11:59 PM"
assert C.screens("DATE", 0, 1, 0, [60]) == [("DATE", "TUE 29 FEB 2000")]
assert C.screens("DATE+TIME", 0, 1, 0, [last_moment]) == [("THU 31 DEC 2099", "11:59 PM")]
assert C.screens("DATE+TIME", 0, 10, 0, [last_moment] * 10)[9] == ("31 DEC 2099  #10", "11:59 PM")
assert C.screens("MONTH", 12, 2, 0, [9, 11]) == [("2 MONTHS", "SEPTEMBER, "), ("2 MONTHS", "NOVEMBER")]
assert [C.DICE[C.jump(k)][0] for k in (0, 7, 8, 15, 16, 20, 21, 23, 24, 27)] == ["1 to 10", "1 to 10", "DATE", "DATE", "WORD", "WORD", "CARD", "CARD", "D4", "D4"]
# negative numbers, and numbers as long as the screen
for label, n in C.DICE:
    if " to " in label:
        lo, hi = map(int, label.split(" to "))
        assert n == hi - lo + 1 and C.spell(label, 1) == str(lo) and C.spell(label, n) == str(hi) and C.group(label) == 1, label
assert C.screens("-10 to 10", 21, 3, 0, [1, 11, 21]) == [("3x -10 to 10", "-10, 0, 10")]
for label, sizes in (("16 DIGITS", {16}), ("+-15 DIGITS", {15, 16})):
    got = [x for _ in range(300) for x in C.play(dice, label, 0, 10, 0, {})[0]]
    assert {len(x) for x in got} == sizes and all(x.lstrip("-")[0] != "0" and str(int(x)) == x for x in got) and len(set(got)) == 3000
    size = len(got[0].lstrip("-"))
    for i in range(size):
        tally = collections.Counter(x.lstrip("-")[i] for x in got)
        wide = 10 if i else 9
        chi = sum((tally[str(d)] - 3000 / wide) ** 2 / (3000 / wide) for d in range(10 - wide, 10))
        assert len(tally) == wide and chi < 40, (label, i, chi)
    minus = sum(x[0] == "-" for x in got)
    assert minus == 0 if len(sizes) == 1 else 1360 < minus < 1640, minus
    assert [p[1].rstrip(", ") for p in C.screens(label, 0, 3, 0, got[:3])] == got[:3]
    print(f"3000 of {label}: every digit in every place is even, {minus} are minus. The first: {got[0]}")
# words and codes
listed = (HERE / "words.txt").read_text(encoding="ascii").upper().split("\n")[:-1]
assert [C.word("WORD", i + 1) for i in range(len(C.SPOTS["WORD"]))] == listed == sorted(set(listed)), "every word is usable, sorted and listed once"
assert C.screens("CODE", 36, 8, 0, [11, 1, 36, 27, 26, 2, 3, 4]) == [("CODE, 8 LONG", "KA90ZBCD")] and C.result("CODE", 36, 1, 0, [36]) == ("CODE, 1 LONG", "9")
assert [len(C.CASES[c]) for c in C.CASES] == [36, 36, 62, 80] == [len(set(C.CASES[c])) for c in C.CASES]
assert all(32 < ord(c) < 126 and c != "\\" for c in C.CASES["Code!"]), "the screen can show them all"
assert C.screens("Code!", 80, 5, 0, [70, 1, 80, 63, 37]) == [("Code!, 5 LONG", "+A_!a")]
assert C.screens("CODE", 36, 16, 0, list(range(1, 17))) == [("CODE, 16 LONG", "ABCDEFGHIJKLMNOP")] and C.screens("CODE", 36, 20, 0, list(range(1, 21))) == [("ABCDEFGHIJKLMNOP", "QRST")]
assert C.screens("code", 36, 10, 0, [11, 1, 36, 27, 26, 2, 3, 4, 5, 6]) == [("code, 10 LONG", "ka90zbcdef")] and C.screens("Code", 62, 4, 0, [1, 36, 37, 62]) == [("Code, 4 LONG", "A9az")]
assert C.screens("WORD", 0, 2, 0, [listed.index("ZOO") + 1, listed.index("ROLLER COASTER") + 1]) == [("2 WORDS", "ZOO, "), ("2 WORDS", "ROLLER COASTER")]
with tempfile.TemporaryDirectory() as t:                  # someone else's list: Windows line ends, gaps, no last line end, and words that can't be used
    os.chdir(t)
    assert not len(C.find("words.txt"))                        # no file at all
    Path("words.txt").write_bytes("Alice\r\n\r\n  bob \r\ncaf\u00e9\r\nsalt, pepper\r\nfar too long for the screen\r\nHot Dog".encode())
    ours, C.SPOTS = C.SPOTS, {"WORD": C.find("words.txt")}
    assert [C.word("WORD", i + 1) for i in range(len(C.SPOTS["WORD"]))] == ["ALICE", "BOB", "HOT DOG"]
    C.SPOTS = ours
    os.chdir(HERE)
# cards, names, the 8 ball and the lottery
deck = [C.spell("CARD", n) for n in range(1, 53)]
assert len(set(deck)) == len({C.short(n) for n in range(1, 53)}) == 52 and deck[0] == "ACE OF SPADES" and deck[-1] == "KING OF CLUBS"
for n in range(1, 53):
    r, s = deck[n - 1].split(" OF ")
    assert C.short(n) == (r if r.isdigit() else r[0]) + s[0]
assert C.screens("CARD", 52, 1, 0, [38], 47) == [("QUEEN OF", "DIAMONDS 47 LEFT")] and C.screens("CARD", 52, 3, 0, [38, 23, 1], 0) == [("3 CARDS   0 LEFT", "QD 10H AS")]
assert C.screens(C.PICK, 49, 1, 0, [3, 12, 19, 27, 33, 45]) == [(" 3 12 19    6/49", "27 33 45")]
assert C.screens(C.PICK, 49, 2, 0, [3, 12, 19, 27, 33, 45, 1, 2, 3, 4, 5, 49])[1] == (" 1  2  3      #2", " 4  5 49")
assert len(set(C.BALL)) == 20 and max(map(len, C.BALL)) <= 16
print(f"all {len(listed)} words read back correctly, and an untidy list is coped with")
for label, n in C.DICE + [(c, len(C.CASES[c])) for c in ("code", "Code", "Code!")] + [("+-15 DIGITS", 9)]:      # nothing ever runs off the top line, or off the bottom one except long lists
    for c in range(1, C.MOST + 1):
        for o in ({}, {label: []}, {label: [1]}):
            assert len(C.prompt(label, n, o)) <= 16
        for m in (0,) if C.group(label) else range(3):    # only dice have advantage
            one, two = C.result(label, n, c, m, ["-" + "9" * 15 if label in C.LONG else 1 if label == "COIN" else n] * (c * (2 if m else 1)))
            assert len(one) <= 16 and (len(two) <= 16 or not m or C.group(label)), (one, two)
            for v, left in ((n, None), (rnd.randint(1, n), 0), (rnd.randint(1, n), n - 1)):
                assert all(len(x) <= 16 and len(y.rstrip(", ")) <= 16 for x, y in C.screens(label, n, c, m, ["-" + "9" * 15 if label in C.LONG else v] * (c * (C.LOTTO[0] if label == C.PICK else 2 if m else 1)), left)), (label, c, v)
assert C.pages("6+14+4+16+1+17+6+19+19+7") == ["6+14+4+16+1+17+", "6+19+19+7"] and C.pages("") == [""] and C.pages("H T H") == ["H T H"]
assert C.pages("SIXTEEN LETTERS!, OWL, SIXTEEN LETTERS!") == ["SIXTEEN LETTERS!, ", "OWL, ", "SIXTEEN LETTERS!"], "no blank page in front"
assert C.pages("436890, 316914, 960661") == ["436890, 316914, ", "960661"]
for n, sep in ((100, "+"), (1000000, ", ")):
    s = sep.join([str(n)] * 10)
    assert "".join(C.pages(s)) == s and all(len(x.rstrip()) <= 16 for x in C.pages(s))
print("every line fits the screen, and no number is split")


# 3. the whole program, buttons and screen
def run(presses, shots, end, src={}):
    SRC.clear(); SRC.update(GOOD); SRC.update(src)
    for a in ("A0", "A1", "A2"): SRC[a] = powered(SRC[a])
    T["now"] = 0.0; OUT.clear()
    PRESSES[:], SHOTS[:], END[0] = presses, shots, end
    try:
        C.main()
    except Stop as e:                                     # what main() had in its memory at the end
        t = e.__traceback__
        while t.tb_frame.f_code.co_name != "main":
            t = t.tb_next
        return dict(t.tb_frame.f_locals)


tap = lambda p, t: (p, t, t + 0.15)
ROLL, KIND, MANY, ADV = "D3", "D9", "D8", "D10"
taps = [tap(ROLL, 4)] + [tap(KIND, 6 + i) for i in range(4)] + [tap(ADV, 11), tap(ROLL, 13), tap(ADV, 15), tap(ROLL, 17), tap(ADV, 19)] + [tap(MANY, 21 + i / 2) for i in range(3)] \
    + [tap(ROLL, 25)] + [tap(MANY, 27 + i / 2) for i in range(6)] + [tap(ROLL, 32), tap(ROLL, 300)]
run(taps, [(0.5, "switching on"), (3, "ready"), (5.5, "one D6"), (12, "advantage chosen"), (14.5, "advantage"), (18.5, "disadvantage"), (24, "four D20"), (26.5, "four D20 rolled"),
           (33, "ten D20 rolled"), (35.5, "ten, next page"), (200, "asleep"), (303, "awake again")], 304)
assert OUT["P14"][0] is False and OUT["P13"][0] is False and OUT["D7"][0] is True
assert TEXT["asleep"] == ["", ""] and TEXT["advantage"][0].startswith("D20 ADV") and TEXT["disadvantage"][0].startswith("D20 DIS")
hi, lo = (sorted(map(int, TEXT[k][1].split(" and "))) for k in ("advantage", "disadvantage"))
assert int(TEXT["advantage"][0].split()[-1]) == hi[1] and int(TEXT["disadvantage"][0].split()[-1]) == lo[0]
numbers = [tap(KIND, 4 + i / 2) for i in range(9)] + [tap(ADV, 9), tap(ROLL, 10), tap(KIND, 12), tap(ROLL, 13), tap(MANY, 15), tap(MANY, 15.5), tap(ROLL, 17)]
run(numbers, [(9.5, "plain numbers"), (11.5, "1 to 1000"), (14.5, "1 to a million"), (18.2, "three at once")], 20)
assert TEXT["1 to 1000"][0].strip() == "1 to 1000" and 1 <= int(TEXT["1 to 1000"][1]) <= 1000 and "ADV" not in TEXT["plain numbers"][0]
hold = lambda t: (KIND, t, t + 1)
run([hold(4), hold(6), tap(ROLL, 8), tap(KIND, 10), tap(ROLL, 11), tap(KIND, 13), tap(ROLL, 14), tap(MANY, 16), tap(MANY, 16.5), tap(ROLL, 18), hold(300), tap(ADV, 303), hold(305), tap(ROLL, 307), tap(KIND, 311), tap(ROLL, 313), hold(316), tap(ROLL, 318), tap(ADV, 320), tap(ADV, 320.4), tap(ROLL, 322), tap(KIND, 324), tap(ROLL, 325), tap(ROLL, 327), tap(ROLL, 329), tap(KIND, 332), tap(ROLL, 333), tap(KIND, 336), tap(ROLL, 337), hold(341), hold(343), tap(ADV, 345), tap(ROLL, 347), tap(ADV, 349)],
    [(5.3, "held: numbers"), (7.3, "held: dates"), (9.5, "a date"), (12.5, "a time"), (15.5, "date and time"), (19.4, "three of them"), (21.9, "the second"), (302, "woken by a hold"), (306.8, "held: words"), (308.5, "three words"), (314.5, "a code"), (317.5, "held: games"), (319.5, "three cards"), (321, "shuffled"), (323.5, "after a shuffle"), (326.5, "three names"), (330.5, "the last two"), (334.5, "8 ball"), (338.5, "lottery"), (342.5, "held: dice"), (346, "no repeats"), (348.5, "numbers, no repeats"), (350, "repeats again")], 351)
assert TEXT["held: numbers"][0].startswith("1 to 10 ") and TEXT["held: dates"][0].startswith("DATE ") and TEXT["held: dice"][0].startswith("3D4 ")
assert TEXT["woken by a hold"][0].startswith("3 DATE+TIMES") and TEXT["three of them"][0].endswith("#1") and TEXT["the second"][0].endswith("#2")
assert TEXT["held: words"][0].startswith("3 WORDS ") and TEXT["three words"][1].split(",")[0].strip() in listed
assert TEXT["a code"][0].strip() == "CODE, 3 LONG" and len(TEXT["a code"][1].strip()) == 3 and set(TEXT["a code"][1].strip()) <= set(C.CHARS)
assert TEXT["three cards"][0] == TEXT["after a shuffle"][0] == "3 CARDS  49 LEFT" and TEXT["shuffled"][1].strip() == "52 LEFT: ROLL"
assert TEXT["three names"][0] == "3 NAMES   5 LEFT" and TEXT["the last two"][0] == "2 NAMES   0 LEFT" and TEXT["lottery"][0].endswith("#1")
assert TEXT["no repeats"][1] == "NO REPEATS: ROLL" and len(set(TEXT["numbers, no repeats"][1].split(","))) == 3 and TEXT["repeats again"][1].strip() == "REPEATS ALLOWED"
datetime.datetime.strptime(TEXT["a date"][1].strip(), "%a %d %b %Y"), datetime.datetime.strptime(TEXT["a time"][1].strip(), "%I:%M %p")
run([(KIND, 4, 5)] + [(KIND, 6 + 2 * i, 7 + 2 * i) for i in range(3)] + [tap(MANY, 13 + i / 2) for i in range(4)] + [tap(ROLL, 16), tap(MANY, 18), tap(MANY, 18.5), tap(ROLL, 20), (MANY, 22, 23), tap(ROLL, 24), tap(ADV, 26), tap(ROLL, 28), tap(ROLL, 30), tap(ADV, 32)],
    [(15.4, "a deck of cards"), (17.5, "five cards"), (19.4, "same deck"), (21.5, "seven more"), (23.5, "held: back to 1"), (25.5, "one card"), (27, "new deck each time"), (29.5, "a new deck"), (33.4, "the deck again")], 34)
assert TEXT["same deck"][1].strip() == "47 LEFT: ROLL" and TEXT["seven more"][0] == "7 CARDS  40 LEFT" and TEXT["held: back to 1"][0].startswith("CARD ") and TEXT["one card"][1].endswith("39 LEFT")
assert TEXT["new deck each time"][1].strip() == "NEW DECK: ROLL" and "LEFT" not in "".join(TEXT["a new deck"]) and TEXT["the deck again"][1].strip() == "52 LEFT: ROLL"
run([(KIND, 4 + 2 * i, 5 + 2 * i) for i in range(3)] + [tap(KIND, 10)] + [tap(MANY, 11 + i / 2) for i in range(9)] + [tap(ADV, 16), tap(ROLL, 17), tap(ADV, 19), tap(ROLL, 20), tap(ADV, 21.7), tap(ADV, 22), (MANY, 24, 25)] + [tap(ADV, 26 + i / 2) for i in range(3)] + [tap(MANY, 28 + i / 4) for i in range(19)] + [tap(ROLL, 34), tap(MANY, 37)],
    [(16.7, "lowercase"), (18.5, "a small code"), (19.7, "mixed case"), (21.5, "a mixed code"), (23, "capitals"), (25.4, "back to one"), (33.5, "symbols"), (36, "20 long"), (38, "20 wraps to 1")], 39)
assert TEXT["a small code"][0].strip() == "code, 10 LONG" and TEXT["a small code"][1].strip() == TEXT["a small code"][1].strip().lower() and len(TEXT["a mixed code"][1].strip()) == 10
assert TEXT["capitals"][1].strip() == "UPPERCASE: ROLL" and TEXT["back to one"][0].startswith("CODE, 1 LONG")
assert TEXT["symbols"][0].startswith("Code!, 20 LONG") and TEXT["symbols"][1].strip() == "+Symbols: ROLL" and len("".join(TEXT["20 long"]).strip()) == 20 and TEXT["20 wraps to 1"][0].startswith("Code!, 1 LONG")
run([(KIND, 4, 5)] + [tap(KIND, 6 + i / 2) for i in range(4)] + [tap(MANY, 8.5), tap(ROLL, 9), tap(KIND, 11), tap(KIND, 11.5), tap(KIND, 12), tap(ADV, 13), tap(ROLL, 14), tap(ADV, 19), (MANY, 20, 21), tap(ROLL, 22)],
    [(10.5, "minus numbers"), (12.6, "long numbers"), (13.6, "with minus"), (15.5, "15 digits"), (18, "the other one"), (24, "16 digits")], 25)
assert TEXT["minus numbers"][0].startswith("2x -10 to 10") and all(-10 <= int(x) <= 10 for x in TEXT["minus numbers"][1].split(","))
assert TEXT["with minus"][1].strip() == "+ OR -: ROLL" and len(str(abs(int(TEXT["15 digits"][1].strip(" ,"))))) == 15 and len(str(int(TEXT["16 digits"][1]))) == 16
left = run([tap(ROLL, 4)], [(90, "")], 91)
assert left["long"] == [] and left["dice"] is None and left["one"] == left["two"] == "" and left["screen"].lines == ["", ""], "the last roll is forgotten"
assert OUT["D7"][0] is False                              # the noise circuit and the screen are off while asleep
del PICS[""]
run([tap(ROLL, 4)], [(6, "a fault")], 7, {"A0": hiss(0.002)})
run([], [(3, "battery low")], 4, {"VB": lambda t: 3.45 * 510 / 1510})
OUT.clear(); PRESSES[:] = [(ROLL, 2.5, 2.6)]; T["now"] = 0; END[0] = 9
SRC.clear(); SRC.update(GOOD); SRC["A1"] = hiss(0.08)
s = C.Screen(); q = C.Power(s); q.on("")
C.setup(s, C.Roller(Analog("A0"), Analog("A1"), Analog("A2")), Pin(ROLL))
PICS["setting the trimmers"] = LCD.picture()
sheet = Image.new("RGB", (4 * 220 + 16, -(-len(PICS) // 4) * 84 + 8), "#444444")
for i, (label, p) in enumerate(PICS.items()):
    x, y = 16 + i % 4 * 220, 12 + i // 4 * 84
    sheet.paste(p, (x, y))
    ImageDraw.Draw(sheet).text((x, y + 55), label, fill="white")
sheet.save(HERE / "screens.png")
print("screens drawn:", ", ".join(PICS))
