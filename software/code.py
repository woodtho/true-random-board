# True random number board v1.3. Copy this file, settings.toml, words.txt and names.txt onto the XIAO's CIRCUITPY drive.
# ROLL rolls. WHAT (printed DICE on the board) picks what to roll (hold it to jump to the next group), HOW MANY picks how many (hold it to go back to 1).
# MODIFY (printed ADV/DIS on the board) steps through normal, advantage and disadvantage for dice. For a code it picks capitals, small letters, both, or both with symbols,
# and for 16 DIGITS it allows minus numbers.
# For cards and names it picks one deck that runs down, or a new deck each time. For most other things it turns "no repeats" on and off.
# Hold WHAT while switching on to set the two noise trimmers.
import gc
import time
from array import array

import analogio
import board
import digitalio
import hashlib

DICE = [("D4", 4), ("D6", 6), ("D8", 8), ("D10", 10), ("D12", 12), ("D20", 20), ("D100", 100), ("COIN", 2),
        ("1 to 10", 10), ("1 to 100", 100), ("1 to 1000", 1000), ("1 to 1000000", 1000000),
        ("-10 to 10", 21), ("-100 to 100", 201), ("-999 to 999", 1999), ("16 DIGITS", 9 * 10 ** 15)]
# Add your own above, such as ("D3", 3) or ("1 to 37", 37): the name, then how many different results there are (up to 4 billion).
# A name with "to" in it gives plain numbers, starting from the first one: no total, and no advantage. So ("-5 to 5", 11) works too.
# Numbers as long as the screen: how many sides the dice for each letter has. The first digit is never 0. MODIFY adds a plus or minus.
LONG = {"16 DIGITS": [9] + [10] * 15, "+-15 DIGITS": [2, 9] + [10] * 14}
YEARS = 2000, 2099          # random dates run from 1 January of the first year to 31 December of the last
CLOCK = 12                  # 12 shows 2:05 PM, 24 shows 14:05
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"               # what a random CODE is made of
SYMBOLS = "!#$%()*+-/:;=?@[]_"                               # the screen can't show a backslash or ~
CASES = {"CODE": CHARS, "code": CHARS.lower(), "Code": CHARS + "".join(c for c in CHARS.lower() if c not in CHARS)}     # capitals, small letters, both
CASES["Code!"] = CASES["Code"] + SYMBOLS
LOTTO = 6, 49               # how many balls (up to 8), and the highest number (up to 99)
FIRST = 1                   # which of those it starts on: 0 is the D4, 1 is the D6, and so on
MOST = 20                   # the most dice at once
SAMPLES = 512               # readings taken from each noise source for every roll
QUIET, LOUD = 0.06, 0.60    # volts of noise (RMS) allowed
CLIPPED = 0.02              # share of readings allowed to hit the top or bottom
SLEEP = 60                  # seconds without a button before the screen and the noise circuit turn off, to save the battery
HOLD = 0.6                  # seconds to hold WHAT to jump to the next group, or HOW MANY to go back to 1
WARM = 0.7                  # seconds the noise circuit needs after it turns on
LOW, FULL = 3.5, 4.1        # battery volts
VOLT = 65535 / 3.3
MODES = ("", "ADV", "DIS")
DAYS = ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY")
RANKS = ("ACE", "2", "3", "4", "5", "6", "7", "8", "9", "10", "JACK", "QUEEN", "KING")
SUITS = ("SPADES", "HEARTS", "DIAMONDS", "CLUBS")
BALL = ("YES", "OH YES", "FOR SURE", "YES DEFINITELY", "LOOKS GOOD", "GO FOR IT", "I THINK SO", "COUNT ON IT",
        "NO", "NOPE", "NO WAY", "NOT A CHANCE", "I DOUBT IT", "BETTER NOT", "NOT THIS TIME", "DREAM ON",
        "MAYBE", "ASK AGAIN", "HARD TO SAY", "TOO SOON TO SAY")          # 8 yes, 8 no, 4 not sure
MONTHS = ("JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER")


def before(year):
    """Days from 1 January of year 1 (a Monday) to 1 January of this year."""
    y = year - 1
    return y * 365 + y // 4 - y // 100 + y // 400


SPAN = before(YEARS[1] + 1) - before(YEARS[0])              # how many different dates there are
DATES = [("DATE", SPAN), ("TIME", 1440), ("DATE+TIME", SPAN * 1440), ("WEEKDAY", 7), ("MONTH", 12)]


def find(file):
    """Where each word starts in a file with one on each line. Skips any the screen can't show or that would upset a list."""
    spots, at = array("L"), 0
    try:
        with open(file, "rb") as f:
            for line in f:
                w = line.strip()
                if 0 < len(w) <= 16 and max(w) < 127 and b"," not in w and b"+" not in w:
                    spots.append(at)
                at += len(line)
    except OSError:                                         # no such file: everything else still works
        pass
    return spots


FILES = {"WORD": "words.txt", "NAME": "names.txt"}
SPOTS = {k: find(FILES[k]) for k in FILES}
LETTERS = ([("WORD", len(SPOTS["WORD"]))] if SPOTS["WORD"] else []) + [("CODE", len(CHARS)), ("LETTER", 26)]
PICK = "LOTTO %d/%d" % LOTTO
GAMES = [("CARD", 52)] + ([("NAME", len(SPOTS["NAME"]))] if SPOTS["NAME"] else []) + [("8 BALL", len(BALL)), (PICK, LOTTO[1])]
HATS = [g[0] for g in GAMES if g[0] in ("CARD", "NAME")]    # these never repeat until everything has come out
DICE += DATES + LETTERS + GAMES                             # each is rolled like a dice with that many sides, then put into words


class Screen:
    """A 1602 text screen, driven through a 74HCT595: its outputs B to G go to RS, E, D4, D5, D6 and D7."""

    def __init__(self):
        self.data, self.clock, self.latch = [digitalio.DigitalInOut(p) for p in (board.D4, board.D5, board.D6)]
        for d in (self.data, self.clock, self.latch):
            d.switch_to_output(value=False)
        self.lines = ["", ""]

    def send(self, b):
        for i in range(7, -1, -1):
            self.data.value = bool(b >> i & 1)
            self.clock.value = True
            self.clock.value = False
        self.latch.value = True
        self.latch.value = False

    def nibble(self, n, rs):
        b = n << 3 | rs << 1
        for e in (0, 4, 0):                                 # settle, E up, E down: the screen reads on the way down
            self.send(b | e)

    def byte(self, v, rs=0):
        self.nibble(v >> 4, rs)
        self.nibble(v & 15, rs)

    def begin(self):
        """Start the screen after its power comes on (the HD44780's own reset steps)."""
        time.sleep(0.1)
        for wait in (0.005, 0.001, 0.001):
            self.nibble(3, 0)
            time.sleep(wait)
        self.nibble(2, 0)
        time.sleep(0.001)
        for c in (0x28, 0x08, 0x01, 0x06):                  # 4 wires, 2 lines; off; clear; left to right
            self.byte(c)
            time.sleep(0.003)
        self.byte(0x40)                                     # five little batteries, empty to full, as characters 0 to 4
        for full in (0, 2, 3, 4, 6):
            for row in range(8):
                self.byte(14 if row == 0 else 31 if row in (1, 7) or row > 6 - full else 17, 1)
        self.byte(0x0C)
        self.lines = ["", ""]

    def show(self, one, two=""):
        for i, s in enumerate((one, two)):
            s = (s + " " * 16)[:16]
            if s != self.lines[i]:
                self.lines[i] = s
                self.byte(0x80 | 0x40 * i)
                for ch in s:
                    self.byte(ord(ch), 1)

    def off(self):
        """Every wire low, so nothing leaks into the unpowered screen."""
        for d in (self.data, self.clock, self.latch):
            d.value = False
        self.lines = ["", ""]                               # and forget what was on it


def gather(a, b):
    """Fresh readings from both noise sources, a pair at a time."""
    xs, ys = array("H", [0] * SAMPLES), array("H", [0] * SAMPLES)
    for i in range(SAMPLES):
        xs[i] = a.value
        ys[i] = b.value
    return xs, ys


def measure(xs):
    """(RMS volts, share clipped, likeness of neighbours 0-1, share of the commonest reading). Whole numbers keep it exact."""
    n, s, q, d, clip, seen, last = len(xs), 0, 0, 0, 0, [0] * 256, xs[0]
    lo, hi = int(0.06 * VOLT), int(3.05 * VOLT)
    for x in xs:
        s += x
        q += x * x
        d += (x - last) * (x - last)
        last = x
        clip += x < lo or x > hi
        seen[x >> 8] += 1
    var = n * q - s * s                                     # n squared times the variance
    return (var ** 0.5) / n / VOLT, clip / n, (1 - n * d / (2 * var)) if var else 1, max(seen) / n


def alike(xs, ys):
    """How closely the two sources follow each other, 0 to 1."""
    n, sx, sy = len(xs), sum(xs), sum(ys)
    xx = yy = xy = 0
    for i in range(n):
        x, y = xs[i], ys[i]
        xx += x * x
        yy += y * y
        xy += x * y
    vx, vy = n * xx - sx * sx, n * yy - sy * sy
    return abs(n * xy - sx * sy) / ((vx ** 0.5) * (vy ** 0.5)) if vx and vy else 1


def fault(xs, ys, volts12):
    """What is wrong, in a few words, or None. No number is ever shown unless this says None."""
    if not 10.5 < volts12 < 15:
        return "12V IS %.1fV" % volts12
    for name, v in (("A", xs), ("B", ys)):
        rms, clip, slow, same = measure(v)
        if rms < QUIET:
            return name + " TOO QUIET"
        if clip > CLIPPED or rms > LOUD:
            return name + " TOO LOUD"
        if slow > 0.8:
            return name + " IS HUMMING"                     # slow, regular swings aren't random
        if same > 0.25:
            return name + " IS STUCK"
    if alike(xs, ys) > 0.5:
        return "A COPIES B"                                 # both picking up the same interference
    return None


class Power:
    """The 5 V switch (noise circuit and screen) and the battery. The battery's pins are inside the XIAO nRF52840."""

    def __init__(self, screen):
        self.screen = screen
        self.five = digitalio.DigitalInOut(board.D7)
        self.five.switch_to_output(value=False)
        self.cell = None
        if hasattr(board, "VBATT"):
            self.read = digitalio.DigitalInOut(board.READ_BATT_ENABLE)
            self.read.switch_to_output(value=False)         # always low: high could harm the reading pin while charging
            self.rate = digitalio.DigitalInOut(board.CHARGE_RATE)
            self.rate.switch_to_output(value=False)         # low = charge at 100 mA instead of 50
            self.cell = analogio.AnalogIn(board.VBATT)

    def volts(self):
        return self.cell.value / VOLT * 1510 / 510 if self.cell else None

    def picture(self):
        v = self.volts()
        return " " if v is None else chr(max(0, min(4, int((v - LOW) / (FULL - LOW) * 4 + 0.5))))

    def low(self):
        v = self.volts()
        return v is not None and 2.5 < v < LOW              # under 2.5 there's no battery fitted

    def on(self, one, two=""):
        """Wake up, showing these lines while the noise circuit warms. Just shows them if it's already awake."""
        asleep = not self.five.value
        if asleep:
            self.five.value = True
            self.screen.begin()
        self.screen.show(one, two)
        if asleep:
            time.sleep(WARM)

    def off(self):
        self.screen.off()
        self.five.value = False


class Roller:
    def __init__(self, a, b, mon):
        self.a, self.b, self.mon, self.pool = a, b, mon, bytes(32)

    def volts12(self):
        return self.mon.value / VOLT * 122 / 22

    def refill(self):
        """Mix fresh noise into the pool. Returns the fault, if any."""
        for _ in range(3):                                  # an odd bad batch is thrown away and taken again
            xs, ys = gather(self.a, self.b)
            why = fault(xs, ys, self.volts12())
            if not why:
                h = hashlib.new("sha256", self.pool)
                h.update(xs)
                h.update(ys)
                self.pool = h.digest()
            for v in (xs, ys):                              # wipe the readings
                for i in range(len(v)):
                    v[i] = 0
            if not why:
                return None
        return why

    def roll(self, sides, count):
        """(a list of count numbers from 1 to sides, None), every side equally likely; or (None, the fault)."""
        return self.pick([sides] * count)

    def pick(self, sides):
        """The same, for a list of dice that may each have a different number of sides."""
        why = self.refill()
        if why:
            return None, why
        out, block = [], 0
        while True:
            words = hashlib.new("sha256", bytes((block,)) + self.pool).digest()     # the pool itself is never shown
            block += 1
            for i in range(0, 32, 4):
                v = int.from_bytes(words[i:i + 4], "big")
                if v < 4294967296 // sides[len(out)] * sides[len(out)]:     # the few left over at the top would favour small numbers
                    out.append(v % sides[len(out)] + 1)
                    if len(out) == len(sides):
                        self.pool = hashlib.new("sha256", b"next" + self.pool).digest()      # a one-way step: this roll can't be worked out from what's left
                        return out, None


def draw(rolls, gone):
    """Take things out of a hat. A roll of n takes the nth one still in it, skipping those already gone."""
    new = []
    for n in rolls:
        for g in sorted(gone + new):
            if n >= g:
                n += 1
        new.append(n)
    return new


def play(roller, label, sides, count, mode, out):
    """(the numbers, None) or (None, the fault). out holds what has already come out, for each choice that mustn't repeat."""
    if label in HATS and label not in out:                  # a new deck every time
        out = {label: []}
    if label == PICK:                                       # each ticket starts with every ball
        balls, top = LOTTO
        dice, why = roller.pick([top - i for i in range(balls)] * count)
        return (None, why) if why else ([n for t in range(0, len(dice), balls) for n in sorted(draw(dice[t:t + balls], []))], None)
    if label in LONG:                                       # too big to roll in one go, so a dice for each digit. These come back as text
        size, minus = len(LONG[label]), label[0] == "+"
        dice, why = roller.pick(LONG[label] * count)
        if why:
            return None, why
        out = []
        for t in range(0, len(dice), size):
            d = dice[t + minus:t + size]
            out.append(("-" if minus and dice[t] == 2 else "") + str(d[0]) + "".join(str(n - 1) for n in d[1:]))
        return out, None
    if label not in out:
        return roller.roll(sides, count * (2 if mode else 1))
    gone = out[label] if len(out[label]) < sides else []    # all out? Put everything back
    dice, why = roller.pick([sides - len(gone) - i for i in range(min(count, sides - len(gone)))])
    if why:
        return None, why
    dice = draw(dice, gone)
    out[label] = gone + dice
    return dice, None


def swap(label, out):
    """MODIFY, for anything but dice and codes: keep track of what has come out, or stop. Returns what to say, if ready() wouldn't."""
    if label in out:
        del out[label]
        return "" if label in HATS else "REPEATS ALLOWED"
    if group(label) < 4 or label in HATS:
        out[label] = []
    return ""


def prompt(label, sides, out):
    """The bottom line while it waits for ROLL."""
    if label in CASES:
        return {"CODE": "UPPERCASE", "code": "lowercase", "Code": "Mixed case", "Code!": "+Symbols"}[label] + ": ROLL"
    if label in LONG:
        return "+ OR -: ROLL" if label[0] == "+" else "+ ONLY: ROLL"
    if label in HATS:
        return "%d LEFT: ROLL" % (sides - len(out[label]) or sides) if label in out else "NEW DECK: ROLL" if label == "CARD" else "FULL HAT: ROLL"
    return "NO REPEATS: ROLL" if label in out else "Press ROLL"


def button(pin):
    d = digitalio.DigitalInOut(pin)
    d.switch_to_input(pull=digitalio.Pull.UP)
    return d


def ends(left, right):
    """Left and right on one 16-letter line."""
    return left + " " * max(1, 16 - len(left) - len(right)) + right


def plain(label):
    return " to " in label or label in LONG


def group(label):
    """0 dice, 1 plain numbers, 2 dates and times, 3 words and letters, 4 cards and games. Only dice have totals and advantage."""
    return 1 if plain(label) else 3 if label in CASES else 2 if label in [d[0] for d in DATES] else 3 if label in [d[0] for d in LETTERS] else 4 if label in [d[0] for d in GAMES] else 0


def jump(k):
    """The first choice in the next group."""
    was = group(DICE[k][0])
    while group(DICE[k][0]) == was:
        k = (k + 1) % len(DICE)
    return k


def date(n):
    """Day n as words. Day 1 is 1 January of the first year."""
    n, year = n - 1, YEARS[0]
    week = DAYS[(before(year) + n) % 7]
    while n >= before(year + 1) - before(year):
        n -= before(year + 1) - before(year)
        year += 1
    leap, month = before(year + 1) - before(year) - 365, 0
    for size in (31, 28 + leap, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31):
        if n < size:
            break
        n -= size
        month += 1
    return "%s %d %s %d" % (week[:3], n + 1, MONTHS[month][:3], year)


def clock(n):
    """Minute n of the day as words. Minute 1 is midnight."""
    h, m = (n - 1) // 60, (n - 1) % 60
    return "%02d:%02d" % (h, m) if CLOCK == 24 else "%d:%02d %s" % (h % 12 or 12, m, "PM" if h > 11 else "AM")


def word(label, n):
    """Word n from words.txt, or name n from names.txt."""
    with open(FILES[label], "rb") as f:
        f.seek(SPOTS[label][n - 1])
        return str(f.readline().strip(), "ascii").upper()


def spell(label, n):
    """What the number n stands for."""
    if label in LONG:
        return n
    if plain(label):
        return str(int(label.split(" ")[0]) + n - 1)
    if label == "DATE":
        return date(n)
    if label == "TIME":
        return clock(n)
    if label == "DATE+TIME":
        return date((n - 1) // 1440 + 1) + " " + clock((n - 1) % 1440 + 1)
    if label in FILES:
        return word(label, n)
    if label == "CARD":
        return RANKS[(n - 1) % 13] + " OF " + SUITS[(n - 1) // 13]
    if label == "8 BALL":
        return BALL[n - 1]
    if label in CASES:
        return CASES[label][n - 1]
    return DAYS[n - 1] if label == "WEEKDAY" else MONTHS[n - 1] if label == "MONTH" else chr(64 + n) if label == "LETTER" else str(n)


def short(n):
    """A card in two or three letters, such as QH or 10S."""
    rank = RANKS[(n - 1) % 13]
    return (rank if rank[0] in "123456789" else rank[0]) + SUITS[(n - 1) // 13][0]


def title(label, count, mode):
    if plain(label) or label in ("8 BALL", PICK):
        return label if count == 1 else "%dx %s" % (count, label)
    if label in CASES:                                      # HOW MANY sets its length
        return "%s, %d LONG" % (label, count)
    if group(label):
        return label if count == 1 else "%d %sS" % (count, label)
    s = label if count == 1 else ("%d COINS" % count if label == "COIN" else "%d%s" % (count, label))
    return s + (" " + MODES[mode] if mode else "")


def result(label, sides, count, mode, dice):
    """The two lines for a roll. With advantage everything is rolled twice, and the better (or worse) total counts."""
    sets = [dice[i:i + count] for i in range(0, len(dice), count)]
    name = title(label, count, mode)
    if label == "CARD" and count > 1:
        return name, " ".join(short(v) for v in dice)
    if group(label):
        return name, ("" if label in CASES else ", ").join(spell(label, v) for v in dice)
    if label == "COIN":                                     # 1 is heads
        heads = [s.count(1) for s in sets]
        best = max(heads) if mode < 2 else min(heads)
        if count == 1:
            words = ["HEADS" if h else "TAILS" for h in heads]
            return ends(name, "HEADS" if best else "TAILS"), " and ".join(words) if mode else ""
        return ends(name, "%dH" % best), "%d and %d HEADS" % tuple(heads) if mode else " ".join("TH"[v == 1] for v in dice)
    totals = [sum(s) for s in sets]
    best = max(totals) if mode < 2 else min(totals)
    if mode:
        return ends(name, str(best)), "%d and %d" % tuple(totals)
    if count == 1:
        return ends(name, str(best)), ""
    total = "Total %d" % best
    return ends(name, total if len(name) + len(total) < 16 else str(best)), "+".join(str(v) for v in dice)


def pages(s):
    """A long list in screenfuls, never splitting a number."""
    sep, out = ("+", [""]) if "+" in s else (", ", [""]) if "," in s else (" ", [""])
    parts = s.split(sep)
    for i, word in enumerate(parts):
        word += sep if i < len(parts) - 1 else ""
        if out[-1] and len((out[-1] + word).rstrip()) > 16:
            out.append("")
        out[-1] += word
    return out


def screens(label, sides, count, mode, dice, left=None):
    """Everything to show for a roll, as a list of (top line, bottom line). They take turns. Each date gets a screen of its own.
    left is how many are still in the hat, if there is one."""
    tail = "" if left is None else "%d LEFT" % left
    if label == "CARD" and count == 1:
        rank, suit = spell(label, dice[0]).split(" OF ")
        return [(rank + " OF", ends(suit, tail) if tail else suit)]
    if label in CASES:
        one, two = result(label, sides, count, mode, dice)
        return [(one, two)] if count <= 16 else [(two[i:i + 16], two[i + 16:i + 32]) for i in range(0, count, 32)]     # a long one needs both lines
    if label == PICK:                                       # half the balls on each line
        out, balls, half = [], LOTTO[0], (LOTTO[0] + 1) // 2
        for t in range(0, len(dice), balls):
            nums = ["%2d" % n for n in dice[t:t + balls]]
            out.append((ends(" ".join(nums[:half]), "#%d" % (t // balls + 1) if count > 1 else "%d/%d" % LOTTO), " ".join(nums[half:])))
        return out
    if label not in ("DATE", "DATE+TIME"):
        one, two = result(label, sides, count, mode, dice)
        if tail and len(one) + len(tail) < 16:
            one = ends(one, tail)
        return [(one, p) for p in pages(two)]
    out = []
    for i, v in enumerate(dice):
        one, two = title(label, count, mode), spell(label, v)
        if label == "DATE+TIME":                            # the date on top and the time below
            one, two = date((v - 1) // 1440 + 1), clock((v - 1) % 1440 + 1)
            if count > 1:
                one = one[4:]                               # no weekday, to leave room for the #10
        out.append((ends(one, "#%d" % (i + 1)) if count > 1 else one, two))
    return out


def setup(screen, roller, roll):
    """Live view of the noise, for setting the trimmers. ROLL ends it."""
    while roll.value:
        volts, lines = roller.volts12(), []
        for i, xs in enumerate(gather(roller.a, roller.b)):
            rms, clip, _, _ = measure(xs)
            word = "TOO LOUD" if clip > CLIPPED or rms > LOUD else "TURN UP" if rms < 2 * QUIET else "GOOD"
            lines.append(ends("AB"[i] + " " + word, "%.2fV" % rms))
        if not 10.5 < volts < 15:
            lines[0] = "12V IS %.1fV" % volts
        screen.show(*lines)
    while not roll.value:
        time.sleep(0.02)


def main():
    screen = Screen()
    power = Power(screen)
    keys = [button(p) for p in (board.D3, board.D9, board.D8, board.D10)]           # ROLL, WHAT, HOW MANY, MODIFY
    roller = Roller(analogio.AnalogIn(board.A0), analogio.AnalogIn(board.A1), analogio.AnalogIn(board.A2))
    adjust = not keys[1].value
    power.on("RANDOM DICE", "Warming up...")
    if adjust:
        setup(screen, roller, keys[0])
    k, count, mode, long, held = FIRST, 1, 0, [], None
    turn = {"CODE": "code", "code": "Code", "Code": "Code!", "Code!": "CODE", "16 DIGITS": "+-15 DIGITS", "+-15 DIGITS": "16 DIGITS"}
    kind = {"CODE": "CODE", "16 DIGITS": "16 DIGITS"}       # which version of each MODIFY has picked
    out = {h: [] for h in HATS}

    def chosen():
        label, sides = DICE[k]
        label = kind.get(label, label)
        return label, len(CASES[label]) if label in CASES else sides

    def ready(note=""):
        label, sides = chosen()
        return ends(title(label, count, mode), power.picture()), "LOW BATTERY" if power.low() else note or prompt(label, sides, out)

    screen.show(*ready())
    was, touched, step = [key.value for key in keys], time.monotonic(), 0
    while True:
        now = [key.value for key in keys]
        hit = [w and not n for w, n in zip(was, now)]
        was = now
        if any(hit):
            asleep, long, held = not power.five.value, [], None
            if hit[0]:
                label, sides = chosen()
                m = 0 if group(label) else mode
                power.on(title(label, count, m), "Rolling...")
                dice, why = play(roller, label, sides, count, m, out)
                if why:
                    long = [(why, "SEE THE GUIDE")]
                else:                                       # near the end of a deck there may be fewer left than you asked for
                    shown = len(dice) if label in out or label in HATS else count
                    long = screens(label, sides, shown, m, dice, sides - len(out[label]) if label in out else None)
                for one, two in long:
                    print(one, "|", two)
                if not long[0][1] and power.low():
                    long = [(long[0][0], "LOW BATTERY")]
                screen.show(*long[0])
            else:
                note = ""
                if not asleep:                              # the press that wakes it changes nothing
                    if hit[1]:
                        held = 1, k, time.monotonic()
                        k = (k + 1) % len(DICE)
                    elif hit[2]:
                        held = 2, k, time.monotonic()
                        count = count % MOST + 1
                    elif DICE[k][0] in kind:
                        kind[DICE[k][0]] = turn[kind[DICE[k][0]]]
                    elif group(DICE[k][0]):
                        note = swap(DICE[k][0], out)
                    else:
                        mode = (mode + 1) % 3
                power.on(*ready(note))
            touched, step = time.monotonic(), 0
        elif held and now[held[0]]:
            held = None                                     # let go
        elif held and time.monotonic() - held[2] > HOLD:    # WHAT held down: on to the next group. HOW MANY: back to 1
            if held[0] == 1:
                k = jump(held[1])
            else:
                count = 1
            held = None
            power.on(*ready())
            touched = time.monotonic()
        elif power.five.value:
            idle = time.monotonic() - touched
            if idle > SLEEP:
                power.off()
                long, dice, one, two = [], None, "", ""      # forget the last roll. A deck still remembers what has come out
                gc.collect()
            elif len(long) > 1 and idle > 2.5 * (step + 1):  # too long for the screen: turn the page
                step += 1
                screen.show(*long[step % len(long)])
        time.sleep(0.03)                                    # also steadies the buttons


if __name__ == "__main__":
    main()
