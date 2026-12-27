import sys
from pathlib import Path
from build123d import *
OUT = Path(sys.argv[1])
# local coordinates: x right, y up the board, z up from the board's face
def B(x0, x1, y0, y1, z0, z1, c, r=0):
    s = Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
    if r: s = fillet(s.edges().filter_by(Axis.Z), r)
    s = Solid(s.solids()[0].wrapped); s.color = Color(*c); return s
def Cy(x, y, z0, z1, d, c):
    s = Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0); s = Solid(s.solids()[0].wrapped); s.color = Color(*c); return s
def T(txt, x, y, z, size, c, font="Consolas", h=.08):
    out = []
    for f in Text(txt, font_size=size, font=font, align=(Align.CENTER, Align.CENTER)).faces():
        for q in extrude(Pos(x, y, z) * f, h).solids():
            q = Solid(q.wrapped); q.color = Color(*c); out.append(q)
    return out
def wire(pts, d, c):
    p = Spline(*pts); s = sweep((p ^ 0) * Circle(d / 2), path=p); s = Solid(s.solids()[0].wrapped); s.color = Color(*c); return s
def save(n, parts):
    export_step(Compound(children=parts), str(OUT / f"{n}.step")); print(n, len(parts))
K, SI, GOLD, W = (.05, .05, .055), (.78, .79, .8), (.85, .68, .25), (.95, .95, .95)
PCBG, PCBK, BLUE = (.03, .30, .17), (.06, .07, .08), (.05, .15, .75)

p = [B(s * 7.62 - 1.25, s * 7.62 + 1.25, -8.89, 8.89, 0, 8.5, K) for s in (-1, 1)] + [B(s * 7.62 - 1.25, s * 7.62 + 1.25, -8.89, 8.89, 8.55, 11, K) for s in (-1, 1)]
p += [B(-8.9, 8.9, -10.5, 10.5, 11, 12.1, PCBK, 1.6), B(-4.5, 4.5, 4.6, 12, 12.1, 15.3, (.55, .56, .58), .4), B(-3.7, 3.7, 11.9, 12.05, 12.8, 14.6, K), B(-5.6, 5.6, -7.2, 2.6, 12.1, 13.6, (.62, .63, .65), .5)]
p += [B(-7.4, -5.4, 5.6, 8.0, 12.1, 13.2, K), B(5.4, 7.4, 5.6, 8.0, 12.1, 13.2, K)] + [Cy(s * 7.62, 7.62 - 2.54 * i, 12.1, 12.9, 1.0, GOLD) for s in (-1, 1) for i in range(7)]
save("xiao", p + T("nRF52840", 0, -2.3, 13.6, 1.8, (.25, .25, .25), "Arial"))

p = [B(-1.27, 39.37, -1.25, 1.25, 0, 8.5, K), B(-1.27, 39.37, -1.25, 1.25, 8.55, 11, K), B(-8, 72, -33.5, 2.5, 11, 12.6, PCBG, 1)]
p += [B(-3.6, 67.6, -28.1, -2.9, 12.6, 21.5, K, .8), B(-.25, 64.25, -23.5, -7.5, 21.5, 21.6, BLUE)] + [Cy(2.54 * i, 0, 12.6, 13.3, 1.1, GOLD) for i in range(16)]
for r, s in enumerate(("D20 ADV       17", "17 and 6        ")):
    for i, ch in enumerate(s):
        p.append(B(4.3 + 3.55 * i - 0, 4.3 + 3.55 * i + 2.95, -14.9 - 5.95 * r, -9.7 - 5.95 * r, 21.6, 21.62, (.06, .165, .78)))
        if ch != " ": p += T(ch, 4.3 + 3.55 * i + 1.47, -12.3 - 5.95 * r, 21.62, 5.0, W)
for x in (-5.5, 69.5):
    p += [Cy(x, -31, 0, 11, 5, W), Cy(x, -31, 12.6, 14.2, 4.6, SI)]
for x in (-5.5, 69.5): p.append(Cy(x, 0, 12.6, 12.65, 4.2, GOLD))
# the battery under it, its two wires and its plug
p += [B(14.2, 62.2, -33.9, -3.9, .5, 5.5, (.55, .56, .60), 1.5), B(59.2, 62.25, -33, -4.8, .45, 5.55, (.80, .62, .12))]
for dy, c, px in ((0, (.8, .05, .05), 82.2), (-1.8, K, 80.2)):
    p.append(wire([(62, -11 + dy, 3), (68, -11 + dy, 3), (75, -9 + dy, 4), (px, -5.5, 6.5), (px, -4.2, 6.2)], 1.3, c))
p.append(B(78.4, 84.0, -4.9, -.6, 3.2, 8.2, W))
save("lcd", p)

save("conv", [B(-5.75, 5.75, -1.25, 4.75, .4, 10.4, K, .3)] + T("RO-0512S", 0, 1.75, 10.4, 2.0, W, "Arial") + [Cy(-3.81, .2, 10.4, 10.45, .9, W)])
p = [B(-5.08, 5.08, -1.27, 1.27, 0, 2.5, K), B(-5.75, 5.75, -13.9, 1.4, 2.5, 4.1, (.03, .22, .12)), B(-3, 3, -9.6, -3.6, 4.1, 6.6, (.25, .25, .27), .8), B(-1.6, 1.6, -13, -10.6, 4.1, 5.1, K)]
p += [Cy(-3.81 + 2.54 * i, 0, 4.1, 5.2, 1.1, GOLD) for i in range(4)] + [B(s * 4.6 - .7, s * 4.6 + .7, -11.5, -8.5, 4.1, 5.2, (.7, .6, .45)) for s in (-1, 1)]
save("boost", p)
save("slide", [B(-5.8, 5.8, -2, 2, 0, 5.4, K, .2), B(-3, 3, -1.1, 1.1, 5.4, 5.45, (.2, .2, .2)), B(.25, 2.25, -1, 1, 5.4, 7.4, K)])
save("roll", [B(.25, 12.25, -8.5, 3.5, .1, 3.4, K, .6), B(.9, 11.6, -7.85, 2.85, 3.4, 3.8, SI), B(4.35, 8.15, -4.4, -.6, 3.8, 6.4, K), B(.25, 12.25, -8.5, 3.5, 5.6, 11.1, (.04, .20, .75), 1.2)])
save("roll-bare", [B(.25, 12.25, -8.5, 3.5, .1, 3.4, K, .6), B(.9, 11.6, -7.85, 2.85, 3.4, 3.8, SI), B(4.35, 8.15, -4.4, -.6, 3.8, 7.3, K)])
save("chip8", [B(-1.05, 8.67, -8.67, 1.05, 4.0, 4.01, K), B(.65, 6.97, -8.66, 1.04, 4.0, 7.4, K), Cy(1.6, .2, 7.4, 7.42, 1, (.4, .4, .4))] + [])
s = Pos(1.27, 0, 0) * (Pos(0, 0, 2.6) * Cylinder(1.5, 3.2) + Pos(0, 0, 4.2) * Sphere(1.5) + Pos(0, 0, 1.4) * Cylinder(1.9, .9)); s = Solid(s.solids()[0].wrapped); s.color = Color(.05, .75, .15)
save("led", [s] + [B(1.27 + a - .25, 1.27 + a + .25, -.25, .25, -1.5, 1.2, SI) for a in (-1.27, 1.27)])
s = Pos(2.55, -.6, 5.2) * Rot(90, 0, 0) * Cylinder(3.7, 2.6); s = Solid(s.solids()[0].wrapped); s.color = Color(.88, .70, .10)
save("fuse", [s] + [B(x - .3, x + .3, y - .3, y + .3, -1.5, 3, SI) for x, y in ((0, 0), (5.1, -1.2))])
b = [B(-3, 3, -3, 3, .1, 3.5, K, .3), B(-2.8, 2.8, -2.8, 2.8, 3.5, 3.7, SI), Cy(0, 0, 3.7, 9.5, 3.5, K)]
save("key", [Solid((Pos(3.25, -2.25, 0) * q).wrapped) for q in b] and [B(.25, 6.25, -5.25, .75, .1, 3.5, K, .3), B(.45, 6.05, -5.05, .55, 3.5, 3.7, SI), Cy(3.25, -2.25, 3.7, 9.5, 3.5, K)])
