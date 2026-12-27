"""The drawings in "How the random numbers work". The noise is simulated: random numbers with the shape that real hiss has."""
import hashlib
import json
import random

from helpers import HERE

R = random.Random(12)


def svg(w, h, label, body, caption):
    return f'<figure class="draw"><svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">{body}</svg><figcaption>{caption}</figcaption></figure>'


def text(x, y, s, size=13, cls="", anchor="middle"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" class="{cls}" text-anchor="{anchor}">{s}</text>'


def hiss():
    v = [R.gauss(0, 15) for _ in range(141)]
    pts = [(10 + i * 4.85, 60 - y) for i, y in enumerate(v)]
    body = '<path class="x" d="M10 60H690" stroke-dasharray="3 4"/><path class="l" d="M' + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + '"/>'
    body += "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="a"/>' for x, y in pts[4::12])
    return svg(700, 122, "A jagged, irregular line with dots on it", body, "The hiss jumps around with no pattern. Each dot is one reading: the XIAO writes down how high the line is at that moment.")


def bars(counts, x0, title):
    top, s = max(counts), text(x0 + 160, 16, title, 15)
    for i, c in enumerate(counts):
        s += f'<rect x="{x0 + i * 20}" y="{130 - 100 * c / top:.1f}" width="17" height="{100 * c / top:.1f}" rx="2" class="a"/>'
    return s + f'<path class="x" d="M{x0 - 3} 130.5H{x0 + 320}"/>'


def mixing():
    raw = [min(15, max(0, int(8 + R.gauss(0, 2.6)))) for _ in range(6000)]
    mixed = [b >> 4 for i in range(190) for b in hashlib.sha256(bytes(raw[i * 31:i * 31 + 31]) + bytes([i])).digest()]
    count = lambda v: [v.count(i) for i in range(16)]
    body = bars(count(raw), 10, "Before: straight from the noise") + bars(count(mixed), 370, "After: mixed with SHA-256")
    body += text(12, 148, "low readings", 12, "m", "start") + text(328, 148, "high readings", 12, "m", "end") + text(530, 148, "every value about as often", 12, "m")
    return svg(700, 156, "Two bar charts: a hill before mixing, level after", body, "Taller bars came up more often. Before mixing, middle readings win. After mixing, everything has about the same chance.")


def leftovers():
    s = text(10, 18, "Ten possible numbers, 0 to 9:", 14, "", "start")
    for i in range(10):
        ok, x = i < 6, 10 + i * 68
        s += f'<rect x="{x}" y="30" width="60" height="42" rx="6" class="{"a" if ok else "bad"}"/>' + text(x + 30, 58, i, 20, "w" if ok else "")
        s += text(x + 30, 94, f"rolls a {i + 1}" if ok else "try again", 13, "" if ok else "m")
    return svg(700, 104, "Numbers 0 to 5 become 1 to 6. Numbers 6 to 9 are thrown away", s, "Fair sharing. If 6 to 9 were kept, they'd wrap round to 1, 2, 3 and 4, and those sides would come up twice as often as 5 and 6.")


def path():
    """For the PDF: the way both hisses travel, on the real board."""
    r = json.loads((HERE / "signals.json").read_text(encoding="utf-8"))
    s = '<image href="img/bare.jpg" width="100" height="100"/><rect width="100" height="100" class="dim"/>'
    for k in ("noise", "amplify"):
        for route, c in zip(r[k], ("#59e08d", "#ffc24a")):
            s += f'<path d="M{"L".join(f"{x} {y}" for x, y in route["line"])}" fill="none" stroke="{c}" stroke-width="1" stroke-linejoin="round"/>'
    for x, y, n in ((90, 34, "Q1: noise A"), (90, 15.5, "Q2: noise B"), (63.5, 25, "amplifier"), (12, 25, "XIAO")):
        w = len(n) * 1.5 + 1.4
        s += f'<rect x="{x - w / 2}" y="{y - 2}" width="{w}" height="3.6" rx=".6" class="tag"/><text x="{x}" y="{y + .8}" font-size="2.6">{n}</text>'
    return f'<figure class="place"><svg viewBox="0 0 100 100">{s}</svg><figcaption>The way the two hisses travel along the copper: from the transistors, through the amplifier, to the XIAO.</figcaption></figure>'
