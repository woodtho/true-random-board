"""A small two-layer track router: A* on a 0.25 mm grid, ripping up whatever is in the way until every net fits.

route(size, pads, nets, blocks) -> {net: [("track", layer, x0, y0, x1, y1, width) | ("via", x, y)]}
mm from the board's back left corner, y down. Layers 0 = top, 1 = bottom. KiCad's DRC is the judge of the result.
"""
import heapq
import random

import numpy as np

G, CLEAR, VIA_R = 0.25, 0.2, 0.35


class Router:
    def __init__(self, size, pads, widths, blocks, seed=1):
        self.nx, self.ny = int(round(size[0] / G)) + 1, int(round(size[1] / G)) + 1
        self.X, self.Y = np.meshgrid(np.arange(self.nx) * G, np.arange(self.ny) * G)
        self.pads, self.widths, self.size = pads, widths, size
        self.radii = sorted({w / 2 for w in widths.values()} | {VIA_R})
        self.rng = random.Random(seed)
        self.hard = {}
        for r in self.radii:
            for net in widths:
                self.hard[r, net] = self._hard(r, net, blocks)
        self.done = {}
        self.history = np.zeros((2, self.ny, self.nx))

    def _rect(self, x0, x1, y0, y1):
        dx, dy = np.maximum(np.maximum(x0 - self.X, self.X - x1), 0), np.maximum(np.maximum(y0 - self.Y, self.Y - y1), 0)
        return np.hypot(dx, dy)

    def _hard(self, r, net, blocks):
        m = (self.X < 0.45 + r) | (self.X > self.size[0] - 0.45 - r) | (self.Y < 0.45 + r) | (self.Y > self.size[1] - 0.45 - r)
        for x0, x1, y0, y1 in blocks:
            m |= self._rect(x0, x1, y0, y1) < r
        for x, y, w, h, n, npth in self.pads:
            if npth or n != net or r == VIA_R:                                        # no vias in pads
                m |= self._rect(x - w / 2, x + w / 2, y - h / 2, y + h / 2) < r + CLEAR + 0.01
        return m

    def _seg(self, x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        L = dx * dx + dy * dy
        t = np.clip(((self.X - x0) * dx + (self.Y - y0) * dy) / L, 0, 1) if L else 0
        return np.hypot(self.X - x0 - t * dx, self.Y - y0 - t * dy)

    def _near(self, item, r):
        """The cells where a track or via of half-width r would be too close to item, per layer."""
        if item[0] == "via":
            m = np.hypot(self.X - item[1], self.Y - item[2]) < VIA_R + r + CLEAR + 0.01
            return [(0, m), (1, m)]
        _, l, x0, y0, x1, y1, w = item
        return [(l, self._seg(x0, y0, x1, y1) < w / 2 + r + CLEAR + 0.01)]

    def _soft(self, r, net):
        m = np.zeros((2, self.ny, self.nx), bool)
        for n, items in self.done.items():
            if n != net:
                for it in items:
                    for l, q in self.near[id(it), r]:
                        m[l] |= q
        return m

    def _path(self, net, starts, goals, pen):
        r = self.widths[net] / 2
        soft, vsoft = self._soft(r, net), self._soft(VIA_R, net).any(axis=0)
        hard, vhard = self.hard[r, net], self.hard[VIA_R, net]
        cost = np.where(hard[None], 1e9, 1 + soft * pen + self.history).reshape(-1).tolist()
        via = np.where(vhard, 1e9, 12 + vsoft * pen).reshape(-1).tolist()
        nx, N = self.nx, self.nx * self.ny
        gx = [(g % N) % nx for g in goals]; gy = [(g % N) // nx for g in goals]
        x0, x1, y0, y1 = min(gx), max(gx), min(gy), max(gy)

        def h(c):
            x, y = (c % N) % nx, (c % N) // nx
            dx, dy = max(x0 - x, x - x1, 0), max(y0 - y, y - y1, 0)
            return max(dx, dy) + 0.414 * min(dx, dy)
        goals, best, prev = set(goals), {s: 0.0 for s in starts}, {}
        q = [(h(s), s, -1) for s in starts]
        heapq.heapify(q)
        steps = [(1, 1.0), (-1, 1.0), (nx, 1.0), (-nx, 1.0), (nx + 1, 1.414), (nx - 1, 1.414), (-nx + 1, 1.414), (-nx - 1, 1.414)]
        closed = set()
        while q:
            _, c, d = heapq.heappop(q)
            if c in closed:
                continue
            closed.add(c)
            if c in goals:
                out = [c]
                while c in prev:
                    c = prev[c]
                    out.append(c)
                return out[::-1]
            b, cell = best[c], c % N
            for i, (s, k) in enumerate(steps):
                e = c + s
                if not 0 <= cell + s < N or cost[e] >= 1e8:
                    continue
                v = b + k * cost[e] + (0.35 if d >= 0 and i != d else 0)
                if v < best.get(e, 1e18):
                    best[e], prev[e] = v, c
                    heapq.heappush(q, (v + h(e), e, i))
            if via[cell] < 1e8:
                e = c + N if c < N else c - N
                v = b + via[cell]
                if v < best.get(e, 1e18) and cost[e] < 1e8:
                    best[e], prev[e] = v, c
                    heapq.heappush(q, (v + h(e), e, -1))
        return None

    def _cells(self, x, y):
        ix, iy = int(round(x / G)), int(round(y / G))
        return [iy * self.nx + ix, iy * self.nx + ix + self.nx * self.ny]

    def _items(self, path, w):
        nx, N = self.nx, self.nx * self.ny
        P = [(c // N, (c % N) % nx, (c % N) // nx) for c in path]
        out, i = [], 0
        while i < len(P) - 1:
            a, b = P[i], P[i + 1]
            if a[0] != b[0]:
                out.append(("via", a[1] * G, a[2] * G)); i += 1; continue
            d, j = (b[1] - a[1], b[2] - a[2]), i + 1
            while j < len(P) - 1 and P[j + 1][0] == a[0] and (P[j + 1][1] - P[j][1], P[j + 1][2] - P[j][2]) == d:
                j += 1
            out.append(("track", a[0], a[1] * G, a[2] * G, P[j][1] * G, P[j][2] * G, w)); i = j
        return out

    def _net(self, net, pen):
        pins = [(x, y) for x, y, _, _, n, npth in self.pads if n == net and not npth]
        w = self.widths[net]
        tree, items = set(self._cells(*pins[0])), []
        stubs = []
        for x, y in pins:                                                             # off-grid pads: a short stub to the grid
            gx, gy = round(x / G) * G, round(y / G) * G
            if abs(gx - x) + abs(gy - y) > 1e-6:
                stubs += [("track", l, x, y, gx, gy, w) for l in (0, 1)]
        left = [self._cells(*p) for p in pins[1:]]
        while left:
            p = self._path(net, list(tree), [c for g in left for c in g], pen)
            if p is None:
                raise SystemExit(f"{net}: no way through, even over other tracks")
            items += self._items(p, w)
            tree |= set(p)
            left = [g for g in left if p[-1] not in g]
            tree |= set(self._cells((p[-1] % (self.nx * self.ny)) % self.nx * G, (p[-1] % (self.nx * self.ny)) // self.nx * G))
        used = {l for t, l, *_ in items if t == "track"}
        return items + [s for s in stubs if s[1] in used]

    def run(self, limit=600):
        order = sorted(self.widths, key=lambda n: self.rng.uniform(0.6, 1.4) * sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a in self.pads for b in self.pads if a[4] == b[4] == n))
        queue, self.near, pen = list(order), {}, 6.0
        for k in range(limit):
            if not queue:
                return self.done
            net = queue.pop(0)
            items = self._net(net, pen)
            for it in items:
                for r in self.radii:
                    self.near[id(it), r] = self._near(it, r)
            clash = [n for n, other in self.done.items() if n != net and self._touch(items, other)]
            self.done[net] = items
            for n in clash:
                for it in self.done.pop(n):
                    if it[0] == "track":
                        for l, m in self.near[id(it), 0.125]:
                            self.history[l] += 0.15 * m
                queue.insert(self.rng.randint(0, len(queue)), n)
            pen = min(pen * 1.03, 60)
        raise SystemExit(f"router gave up; still open: {queue}")

    def _touch(self, a, b):
        for p in a:
            r = VIA_R if p[0] == "via" else p[6] / 2
            pts = [(p[1], p[2], l) for l in (0, 1)] if p[0] == "via" else self._walk(p)
            for q in b:
                near = dict(self.near[id(q), r])
                if any(l in near and near[l][int(round(y / G)), int(round(x / G))] for x, y, l in pts):
                    return True
        return False

    @staticmethod
    def _walk(p):
        _, l, x0, y0, x1, y1, _ = p
        n = max(1, int(round(max(abs(x1 - x0), abs(y1 - y0)) / G)))
        return [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, l) for i in range(n + 1)]
