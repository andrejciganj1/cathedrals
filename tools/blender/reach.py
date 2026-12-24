"""Walkability check over collider footprints (pure Python, stdlib only).

A collider is (x0, x1, y0, y1), a wall of any height, or (x0, x1, y0, y1, top), a box whose upper
face is at `top`. As in the page (src/sim/collide.js), a walker standing at floor height h is
blocked by a box within its radius whose top is more than `step_up` above h and steps onto lower
ones: its floor in a cell is the highest top among the boxes within its radius, else 0 (the ground).
STEP_UP mirrors TUNING.player.stepUp (src/tuning.js; test_church checks it).
"""
from __future__ import annotations

import math
from array import array
from collections import deque

STEP_UP = 0.25
HEADROOM = 1.8
_EPS = 1e-6  # a rise of exactly step_up is a step, despite rounding (as in collide.js)
_NONE = -math.inf


def _top(c):
    return c[4] if len(c) > 4 else math.inf


def _bottom(c):
    return c[5] if len(c) > 5 else 0.0


class _Grid:
    """Cells of `cell` squares covering the colliders and `pts` plus `margin`. Per cell: `near`, the
    highest ground-based (bottom == 0) collider top within `radius` of its centre; `upper`, a sparse
    map of elevated (bottom > 0) (bottom, top) intervals within `radius`; `seen`, the floor heights
    the cell was reached at."""

    def __init__(self, colliders, pts, radius, cell, margin, step_up, headroom=HEADROOM):
        xs = [p[0] for p in pts] + [v for c in colliders for v in c[:2]]
        ys = [p[1] for p in pts] + [v for c in colliders for v in c[2:4]]
        self.cell = cell
        self.step_up = step_up
        self.headroom = headroom
        self.gx0, self.gy0 = min(xs) - margin, min(ys) - margin
        self.nx = int(math.ceil((max(xs) + margin - self.gx0) / cell))
        self.ny = int(math.ceil((max(ys) + margin - self.gy0) / cell))
        nx, ny, gx0, gy0 = self.nx, self.ny, self.gx0, self.gy0
        near = self.near = array("d", [_NONE]) * (nx * ny)
        upper = self.upper = {}
        self.seen = {}
        r2 = radius * radius
        for c in colliders:
            x0, x1, y0, y1 = c[:4]
            top = _top(c)
            bot = _bottom(c)
            i0 = max(0, int(math.floor((x0 - radius - gx0) / cell)))
            i1 = min(nx - 1, int(math.ceil((x1 + radius - gx0) / cell)))
            for i in range(i0, i1 + 1):
                cx = gx0 + (i + 0.5) * cell
                dx = max(x0 - cx, 0.0, cx - x1)
                if dx * dx > r2:
                    continue
                h = math.sqrt(r2 - dx * dx)
                # cells whose centre y lies in [y0 - h, y1 + h]
                j0 = max(0, int(math.ceil((y0 - h - gy0) / cell - 0.5)))
                j1 = min(ny - 1, int(math.floor((y1 + h - gy0) / cell - 0.5)))
                row = i * ny
                if bot == 0.0:
                    for k in range(row + j0, row + j1 + 1):
                        if near[k] < top:
                            near[k] = top
                else:
                    iv = (bot, top)
                    for k in range(row + j0, row + j1 + 1):
                        upper.setdefault(k, []).append(iv)

    def _step_to(self, k, h):
        """Return the new floor height when stepping into cell `k` from floor `h`, or None if blocked."""
        reach = h + self.step_up + _EPS
        head = h + self.headroom - _EPS
        nk = self.near[k]
        if nk > reach:
            return None
        fn = max(nk, 0.0)
        up = self.upper.get(k)
        if up is not None:
            for bot, top in up:
                if top > reach and bot < head:
                    return None
                if top <= reach and top > fn:
                    fn = top
        return fn

    def index(self, x, y):
        i = int(math.floor((x - self.gx0) / self.cell))
        j = int(math.floor((y - self.gy0) / self.cell))
        if 0 <= i < self.nx and 0 <= j < self.ny:
            return i * self.ny + j
        return None

    def fill(self, start, goal=None):
        """Flood from start (standing on the ground); returns True as soon as goal is reached (if
        given)."""
        nx, ny, seen = self.nx, self.ny, self.seen
        s = self.index(*start)
        if s is None:
            return False
        f = self._step_to(s, 0.0)
        if f is None:
            return False
        g = None if goal is None else self.index(*goal)
        seen[s] = {f}
        q = deque([(s, f)])
        while q:
            k, h = q.popleft()
            if k == g:
                return True
            i, j = divmod(k, ny)
            for n, ok in ((k - ny, i > 0), (k + ny, i < nx - 1), (k - 1, j > 0), (k + 1, j < ny - 1)):
                if not ok:
                    continue
                fn = self._step_to(n, h)
                if fn is None:
                    continue
                got = seen.get(n)
                if got is None:
                    seen[n] = {fn}
                elif fn in got:
                    continue
                else:
                    got.add(fn)
                q.append((n, fn))
        return False


class Flood:
    """Every cell a disc of `radius` can reach from a start point (see flood)."""

    def __init__(self, grid):
        self._g = grid

    def reached(self, x, y):
        k = self._g.index(x, y)
        return k is not None and k in self._g.seen

    def floors(self, x, y):
        """The floor heights the cell at (x, y) was reached at (empty if not reached)."""
        k = self._g.index(x, y)
        return set(self._g.seen.get(k, ())) if k is not None else set()

    def points_in(self, x0, x1, y0, y1):
        """Centres (x, y) of reached cells with x0 <= x <= x1 and y0 <= y <= y1."""
        g = self._g
        c = g.cell
        i0 = max(0, int(math.ceil((x0 - g.gx0) / c - 0.5)))
        i1 = min(g.nx - 1, int(math.floor((x1 - g.gx0) / c - 0.5)))
        j0 = max(0, int(math.ceil((y0 - g.gy0) / c - 0.5)))
        j1 = min(g.ny - 1, int(math.floor((y1 - g.gy0) / c - 0.5)))
        for i in range(i0, i1 + 1):
            row = i * g.ny
            for j in range(j0, j1 + 1):
                if row + j in g.seen:
                    yield (g.gx0 + (i + 0.5) * c, g.gy0 + (j + 0.5) * c)

    def drops(self, min_drop):
        """Edges where a walker at floor h steps into a neighbouring cell whose floor is more than
        `min_drop` lower (walking off a ledge): yields (x, y, h, x2, y2, h2), cell centres."""
        g = self._g
        c, ny = g.cell, g.ny
        for k, hs in g.seen.items():
            i, j = divmod(k, ny)
            for h in hs:
                for n, ok in ((k - ny, i > 0), (k + ny, i < g.nx - 1), (k - 1, j > 0), (k + 1, j < ny - 1)):
                    if not ok:
                        continue
                    fn = g._step_to(n, h)
                    if fn is not None and fn < h - min_drop:
                        i2, j2 = divmod(n, ny)
                        yield (g.gx0 + (i + 0.5) * c, g.gy0 + (j + 0.5) * c, h,
                               g.gx0 + (i2 + 0.5) * c, g.gy0 + (j2 + 0.5) * c, fn)

    def levels(self, min_cells=1):
        """Floor heights reached in at least `min_cells` cells, ascending."""
        count = {}
        for hs in self._g.seen.values():
            for h in hs:
                count[h] = count.get(h, 0) + 1
        return sorted(h for h, n in count.items() if n >= min_cells)

    def points(self):
        g = self._g
        return self.points_in(g.gx0, g.gx0 + g.nx * g.cell, g.gy0, g.gy0 + g.ny * g.cell)


def flood(colliders, start_xy, radius, cell=0.1, margin=20, step_up=STEP_UP):
    """4-connected flood fill from start_xy over the grid used by `reachable`."""
    g = _Grid(colliders, [start_xy], radius, cell, margin, step_up)
    g.fill(start_xy)
    return Flood(g)


def reachable(colliders, start_xy, goal_xy, radius, cell=0.1, margin=20, step_up=STEP_UP):
    """True if a disc of `radius` can walk from start to goal: 4-connected flood fill over a grid
    of `cell` squares covering the colliders, start and goal plus `margin`. A cell is blocked for a
    walker at floor h if its centre lies within `radius` of a collider whose top is more than
    `step_up` above h (a collider without a top always blocks)."""
    g = _Grid(colliders, [start_xy, goal_xy], radius, cell, margin, step_up)
    if g.index(*goal_xy) is None:
        return False
    return g.fill(start_xy, goal_xy)
