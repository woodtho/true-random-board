"""Small pieces the guide is made of: pictures with parts ringed, tick-box steps, tables and notes."""
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"
IMG = DOCS / "img"
POS = json.loads((HERE / "positions.json").read_text(encoding="utf-8"))
REPO, SITE = "https://github.com/woodtho/true-random-board", "https://woodtho.github.io/true-random-board/"
steps = [0]


def pictures(src):
    """Crops the renders (cad/parts/render.sh) and saves them for the page."""
    IMG.mkdir(parents=True, exist_ok=True)

    def save(name, out, crop=None, width=1500):
        im = Image.open(src / f"{name}.png").convert("RGB")
        im = im.crop(crop) if crop else im
        if im.width > width:
            im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        im.save(IMG / f"{out}.jpg", quality=86, optimize=True)
    flat = (77, 78, 1602, 1603)
    save("board-top", "sim-board", flat, 1000)
    save("board-bare", "bare", flat, 1100)
    save("board-back", "board-back", flat, 1100)
    save("case-top", "sim-case", (72, 73, 1608, 1609), 1000)
    im = Image.open(src / "case-under.png").convert("RGB").rotate(180).crop((72, 72, 1608, 1608)).resize((1100, 1100), Image.LANCZOS)      # black on black: lightened, so the writing shows
    im.point([round(255 * min(1, i / 60) ** 1.6) if i < 60 else 255 for i in range(256)] * 3).convert("L").save(IMG / "case-under.jpg", quality=88, optimize=True)
    save("case-front", "case-front", (330, 180, 1860, 1488))
    save("case-usb", "case-usb", (150, 120, 1850, 1400))
    save("case-exploded", "case-exploded", None, 1200)
    save("case-open", "case-open", (330, 330, 1860, 1488))
    save("board-front", "board-front", (380, 330, 1760, 1460))
    save("board-side", "board-side", (300, 330, 1640, 1180))


def place(refs, caption, zoom=None, names=None):
    """The bare board with some parts ringed. zoom = (x0, y0, x1, y1) in mm."""
    x0, y0, x1, y1 = zoom or (0, 0, 100, 100)
    k = ((x1 - x0) / 100) ** .5
    whole = '<image href="img/bare.jpg" x="0" y="0" width="100" height="100"'
    cid = "c" + "".join(refs)
    boxes = [POS[r]["box"] for r in refs]
    s = [f'<svg viewBox="{x0} {y0} {x1 - x0} {y1 - y0}" role="img" aria-label="Where {", ".join(refs)} go on the board">{whole}/>',
         f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" class="dim"/><clipPath id="{cid}">',
         *(f'<rect x="{a}" y="{b}" width="{c - a:.2f}" height="{d - b:.2f}"/>' for a, b, c, d in boxes), f'</clipPath>{whole} clip-path="url(#{cid})"/>',
         *(f'<rect x="{a}" y="{b}" width="{c - a:.2f}" height="{d - b:.2f}" rx=".6" class="ring" stroke-width="{.5 * k:.2f}"/>' for a, b, c, d in boxes)]
    fs, used = 2.5 * k, []
    for r, (a, b, c, d) in zip(refs, boxes):
        n = (names or {}).get(r, r)
        w, h = len(n) * fs * .56 + .8, fs * 1.18
        mid = min(max((a + c) / 2, x0 + w / 2 + .3), x1 - w / 2 - .3)
        tries = [(mid, b - h / 2 - .1), (mid, d + h / 2 + .1), (c + w / 2 + .3, (b + d) / 2), (a - w / 2 - .3, (b + d) / 2), ((a + c) / 2, (b + d) / 2)]

        def clash(p):
            q = (p[0] - w / 2, p[1] - h / 2, p[0] + w / 2, p[1] + h / 2)
            if q[0] < x0 or q[1] < y0 or q[2] > x1 or q[3] > y1:
                return 9
            hit = lambda o: q[0] < o[2] and o[0] < q[2] and q[1] < o[3] and o[1] < q[3]
            return sum(3 for o in used if hit(o)) + sum(hit(o) for i, o in enumerate(boxes) if refs[i] != r)
        cx, cy = min(tries, key=clash)
        used.append((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
        s.append(f'<rect x="{cx - w / 2:.2f}" y="{cy - h / 2:.2f}" width="{w:.2f}" height="{h:.2f}" rx=".5" class="tag"/><text x="{cx:.2f}" y="{cy + fs * .35:.2f}" font-size="{fs:.2f}">{n}</text>')
    return f'<figure class="place">{"".join(s)}</svg><figcaption>{caption}</figcaption></figure>'


def photo(name, alt, caption):
    w, h = Image.open(IMG / f"{name}.jpg").size
    return f'<figure><img src="img/{name}.jpg" width="{w}" height="{h}" alt="{alt}"><figcaption>{caption}</figcaption></figure>'


def do(*items):
    out = []
    for s in items:
        steps[0] += 1
        out.append(f'<li><span class="tick" role="checkbox" tabindex="0" aria-checked="false" data-t="{steps[0]}" aria-label="Mark this step done"></span><div>{s}</div></li>')
    return f'<ol class="do">{"".join(out)}</ol>'


def table(head, rows, cls=""):
    row = lambda r: "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>"
    return f'<div class="scroll"><table class="{cls}"><thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead><tbody>{"".join(map(row, rows))}</tbody></table></div>'


def note(title, text, kind=""):
    return f'<div class="callout {kind}"><b>{title}</b><p>{text}</p></div>'


def attempt(what, label):
    return f'<p class="web"><button type="button" class="plain" data-try="{what}">{label}</button></p>'


def bands(*c):
    col = dict(black="#1b1b1b", brown="#7a4420", red="#c9281e", orange="#e8791a", yellow="#f0c419", violet="#8449b8", gold="#c9a227")
    return f'<span class="res" aria-hidden="true">{"".join(f"<i style=background:{col[x]}></i>" for x in c)}</span> {", ".join(c)}'
