"""Writes guide/signals.json: the way each signal really travels, along the board's own copper tracks. Run with KiCad's Python.

Each route is a list of pins. Two pins on the same connection are joined along the copper (the shortest way); two pins of one part
are joined straight through it. Anything else is an error, so a route here can't show a path that the board doesn't have.
"""
import heapq
import json
import math
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
ROUTES = {
    "battery": ["J2.1 F1.1 F1.2 SW3.2 SW3.3 U1.BAT+", "SW3.3 D3.2 D3.1 U3.2"],
    "press": ["SW1.1 U1.4"],
    "five": ["U1.8 U3.1", "U3.4 PS1.2", "U3.4 DS1.2", "U3.4 U4.16"],
    "twelve": ["PS1.4 R1.1 R1.2 D1.2", "PS1.4 R2.1 R2.2 R11.1 R11.2 R12.1 R12.2 Q1.1", "R2.2 R21.1 R21.2 R22.1 R22.2 Q2.1"],
    "noise": ["Q1.1 C12.1 C12.2 R13.1 R13.2 U2.3", "Q2.1 C22.1 C22.2 R23.1 R23.2 U2.5"],
    "amplify": ["U2.1 R17.1 R17.2 U1.1", "U2.7 R27.1 R27.2 U1.2"],
    "check": ["PS1.4 R3.1 R3.2 U1.3"],
    "send": ["U1.5 U4.14", "U1.6 U4.11", "U1.7 U4.12"],
    "draw": ["U4.1 DS1.4", "U4.2 DS1.6", "U4.3 DS1.11", "U4.4 DS1.12", "U4.5 DS1.13", "U4.6 DS1.14"],
}
b = pcbnew.LoadBoard(str(HERE.parent / "pcb" / "trng.kicad_pcb"))
at = lambda v: (round(v.x / 1e6 - 100, 3), round(v.y / 1e6 - 80, 3))
pads, tracks = {}, {}
for f in b.GetFootprints():
    for p in f.Pads():
        pads.setdefault(f"{f.GetReference()}.{p.GetNumber()}", []).append((at(p.GetPosition()), p.GetNetname(), max(p.GetSize().x, p.GetSize().y) / 2e6))
for t in b.GetTracks():
    tracks.setdefault(t.GetNetname(), []).append(t)


def graph(net):
    """Every joint on this connection. Tracks are cut wherever another track, a via or a pin touches them."""
    segs, marks, g = [], {0: set(), 1: set()}, {}
    join = lambda p, q, d: (g.setdefault(p, []).append((q, d)), g.setdefault(q, []).append((p, d)))
    for t in tracks[net]:
        if t.Type() == pcbnew.PCB_VIA_T:
            p = at(t.GetPosition())
            marks[0].add(p), marks[1].add(p)
            join((p, 0), (p, 1), 0.01)
        else:
            k = 0 if t.GetLayer() == pcbnew.F_Cu else 1
            segs.append((at(t.GetStart()), at(t.GetEnd()), k))
            marks[k].update(segs[-1][:2])
    for many in pads.values():
        for p, n, r in many:
            if n == net:
                join((p, 0), (p, 1), 0.01)
                for k in (0, 1):                            # a track may stop anywhere on the pad
                    for q in list(marks[k]):
                        if q != p and math.dist(p, q) <= r:
                            join((p, k), (q, k), math.dist(p, q))
                    marks[k].add(p)
    for a, c, k in segs:
        size = math.dist(a, c)
        on = [p for p in marks[k] if size and abs(math.dist(a, p) + math.dist(p, c) - size) < 0.002]
        on.sort(key=lambda p: math.dist(a, p))
        for p, q in zip(on, on[1:]):
            join((p, k), (q, k), math.dist(p, q))
    return g


def along(net, a, c):
    g, todo, seen, goal = graph(net), [(0, (p, 0), None) for p in a], {}, set(c)
    while todo:
        d, n, prev = heapq.heappop(todo)
        if n in seen:
            continue
        seen[n] = prev
        if n[0] in goal:
            way = [n[0]]
            while seen[n]:
                n = seen[n]
                if n[0] != way[-1]:
                    way.append(n[0])
            return way[::-1]
        for q, w in g.get(n, []):
            if q not in seen:
                heapq.heappush(todo, (d + w, q, n))
    raise SystemExit(f"no copper between {a} and {c} on {net}")


out = {}
for scene, routes in ROUTES.items():
    out[scene] = []
    for r in routes:
        pins, line, stops = r.split(), [], []
        for p, q in zip(pins, pins[1:]):
            P, Q = pads[p], pads[q]
            if P[0][1] == Q[0][1]:
                way = along(P[0][1], [line[-1]] if line else [x[0] for x in P], [x[0] for x in Q])
            else:
                assert p.split(".")[0] == q.split(".")[0], (p, q)
                way = [P[0][0], Q[0][0]]
            line += way[1:] if line else way
        out[scene].append({"pins": r, "line": [[round(x, 2), round(y, 2)] for x, y in line]})
        print(f"{scene:8} {r}: {sum(math.dist(x, y) for x, y in zip(line, line[1:])):.0f} mm")
(HERE / "signals.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
