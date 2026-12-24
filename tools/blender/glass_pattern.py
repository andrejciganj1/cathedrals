"""Abstract window glass patterns (pure Python, stdlib only).

Images are lists of rows, top row first, of (r, g, b) tuples in 0..255. Pixels outside the window's
arch shape are black (0, 0, 0), so a projected light patch takes the shape of the opening.
Stained glass: lozenges and roundels in a fixed palette with dark lead lines 2 px wide.
Clear glass: pale green-grey quarries with faint diamond leading. No figures, only geometry, except
a window's optional panel: a museum photo of a real medieval panel (assets/cc0, kind "image"), set
into the stained pattern in a lead frame (`panel_box`, `pattern(..., panel=...)`); the caller loads
and resamples it (glass_panel.py).

Also the window/pane helpers the Blender build uses: `window_size`, `pane_uv`, `match_panes`.
"""
from __future__ import annotations

import math
import random

import kit

PALETTE = {
    "cobalt": (18, 42, 148),
    "sapphire": (34, 78, 178),
    "ruby": (158, 16, 30),
    "crimson": (196, 36, 44),
    "gold": (222, 168, 34),
    "ochre": (198, 128, 28),
    "emerald": (22, 118, 62),
    "amethyst": (108, 36, 134),
    "ivory": (232, 224, 198),
}
LEAD = (30, 28, 26)
BLACK = (0, 0, 0)
CLEAR = (196, 212, 198)  # pale green-grey
CLEAR_LEAD = (164, 178, 166)  # faint quarry leading
LEAD_HALF = 1.0  # half the lead line width in px (lines are 2 px wide)
PX_PER_M = 64  # glass texture resolution used by the build (halved from 128: GPU memory)
CELL_M = 1.0  # wide stained windows are leaded in square cells of about this size
# Bake (ruling R20): stained windows are tinted transmitters in the lightmap bake, not open holes.
# BAKE_TRANSMITTANCE is the luminance fraction of daylight a stained window lets through, a design
# value chosen to dim the interior against open openings (deep medieval glass makes interiors far
# darker than clear glass) while keeping the glass's hue in the bounce light. Not a measured figure.
BAKE_TRANSMITTANCE = 0.3
# Rose window (stained circle): stone rings (inner, outer radius as fractions of the radius) and
# spokes (half width as a fraction of the radius) from the inner ring to the outer one; the first
# spoke points up. Gothic tracery follows the same numbers, and the glass leads them.
ROSE = {"spokes": 12, "spoke0_deg": 90.0, "rings": ((0.2, 0.28), (0.57, 0.61), (0.9, 1.0)), "spoke_half": 0.022}


def inside(shape, x, y, w, h):
    """Whether pixel (x, y) (row y from the top) lies inside a window of `shape` filling w x h px.
    Arch heads use kit.arch_shape over the full width; "circle" is the inscribed circle."""
    px, up = x + 0.5, h - (y + 0.5)  # pixel centre, height above the sill
    if shape == "circle":
        r = min(w, h) / 2
        return (px - w / 2) ** 2 + (up - h / 2) ** 2 <= r * r
    rise = kit.default_rise(shape, w)
    spring = h - rise
    if up <= spring:
        return True
    u = (px - w / 2) / (w / 2)
    return up - spring <= rise * kit.arch_shape(shape, u)


def _border(shape, w, h):
    """Inside pixels within 2 px of the outline (the perimeter lead)."""
    mask = [[inside(shape, x, y, w, h) for x in range(w)] for y in range(h)]
    out = set()
    for y in range(h):
        for x in range(w):
            if not mask[y][x]:
                continue
            for dy in (-2, -1, 0, 1, 2):
                for dx in (-2, -1, 0, 1, 2):
                    if abs(dx) + abs(dy) > 2:
                        continue
                    yy, xx = y + dy, x + dx
                    if not (0 <= yy < h and 0 <= xx < w) or not mask[yy][xx]:
                        out.add((x, y))
                        break
                else:
                    continue
                break
    return mask, out


def _near_multiple(v, step):
    """Distance from v to the nearest multiple of step."""
    r = v % step
    return min(r, step - r)


def _stained(rng, w, h, shape):
    """Medieval Chartres-style stained glass: vertical lancet bays with ornamental jewel borders,
    mosaic grounds (a diagonal trellis with jewels at the crossings), and stacked quatrefoil /
    rosette medallions."""
    mask, border = _border(shape, w, h)
    ncols = 2 if w >= 96 else 1
    if w >= 2.5 * CELL_M * PX_PER_M:
        ncols = int(round(w / (CELL_M * PX_PER_M)))
    s = w / ncols
    bw = max(4.5, min(11.0, s * 0.14))  # ornamental side border width per lancet bay
    iw = max(8.0, s - 2 * bw)
    cell_h = max(iw * 1.05, 26.0)
    nrows = int(math.ceil(h / cell_h))

    # Choose a harmonious medieval scheme per window (ground pair, border pair, medallion colours)
    grounds = [("cobalt", "sapphire"), ("cobalt", "amethyst"), ("ruby", "crimson"), ("emerald", "cobalt")]
    g0_name, g1_name = rng.choice(grounds)
    g0, g1 = PALETTE[g0_name], PALETTE[g1_name]
    borders = [("ruby", "gold"), ("gold", "ivory"), ("emerald", "gold"), ("crimson", "ivory")]
    b0_name, b1_name = rng.choice(borders)
    b0, b1 = PALETTE[b0_name], PALETTE[b1_name]
    med_pool = [n for n in ("ruby", "crimson", "gold", "ochre", "emerald", "amethyst", "ivory", "sapphire")
                if n != g0_name]

    # Per medallion cell (mirror symmetric across columns)
    cells = {}
    for j in range(nrows):
        for i in range((ncols + 1) // 2):
            ring_c = PALETTE[rng.choice(("gold", "ivory", "ochre"))]
            body_name = rng.choice(med_pool)
            body_c = PALETTE[body_name]
            core_c = PALETTE[rng.choice([n for n in ("gold", "ivory", "sapphire", "ruby", "emerald") if n != body_name])]
            # 0: quatrefoil, 1: circular rosette, 2: Gothic canopy & haloed figure, 3: 8-point star medallion
            kind = 2 if (shape == "pointed" and nrows >= 3 and j == nrows // 2) else (i + j + rng.randrange(3)) % 4
            if kind == 2 and iw < 28.0:
                kind = 3
            cells[(i, j)] = (ring_c, body_c, core_c, kind)

    r_med = iw * 0.42
    r_inner = r_med * 0.78
    r_core = r_med * 0.34
    q_step = max(9.0, iw / 3.4)
    r_jewel = q_step * 0.24
    accent = PALETTE["cobalt"] if g0_name == "ruby" else PALETTE["ruby"]
    inv_s2 = 1.0 / math.sqrt(2.0)
    b_step = max(8.0, bw * 1.45)

    img = []
    for y in range(h):
        row = []
        cy = h - (y + 0.5)
        j = min(int(cy // cell_h), nrows - 1)
        dy_cell = cy - (j + 0.5) * cell_h
        near_h_bar = _near_multiple(cy, cell_h) < LEAD_HALF
        b_idx = int(cy // b_step)
        near_b_joint = _near_multiple(cy, b_step) < LEAD_HALF
        for x in range(w):
            if not mask[y][x]:
                row.append(BLACK)
                continue
            if (x, y) in border:
                row.append(LEAD)
                continue
            cx = x + 0.5
            # Vertical mullion iron bar between lancet bays
            if ncols > 1 and _near_multiple(cx, s) < LEAD_HALF:
                row.append(LEAD)
                continue
            i = min(int(cx // s), ncols - 1)
            lx = cx - i * s  # local x inside bay 0..s

            # Ornamental side borders of the lancet bay
            if lx < bw or lx > s - bw:
                if abs(lx - bw) < LEAD_HALF or abs(lx - (s - bw)) < LEAD_HALF or near_b_joint:
                    row.append(LEAD)
                else:
                    row.append(b0 if (b_idx + (0 if lx < bw else 1)) % 2 == 0 else b1)
                continue
            if abs(lx - bw) < LEAD_HALF or abs(lx - (s - bw)) < LEAD_HALF:
                row.append(LEAD)
                continue

            ring_c, body_c, core_c, kind = cells[(min(i, ncols - 1 - i), j)]
            dx = lx - s * 0.5
            dy = dy_cell

            # Distance to medallion outline (quatrefoil, rosette, Gothic figure canopy, or 8-point star)
            if kind == 2:
                # Gothic pointed canopy frame housing a stylized haloed figure (Chartres clerestory motif)
                arch_hw = r_med * 0.96
                arch_h = cell_h * 0.44
                # Pointed arch silhouette: straight jambs below dy = 0.08*arch_h, pointed ogive above
                if dy <= arch_h * 0.08:
                    d_out = max(abs(dx) - arch_hw, -dy - arch_h)
                else:
                    t_a = (dy - arch_h * 0.08) / max(1.0, arch_h * 0.92)
                    half_w = arch_hw * max(0.0, 1.0 - t_a * t_a)
                    d_out = max(abs(dx) - half_w, dy - arch_h)
                d_in = d_out + max(3.0, r_med * 0.16)
                if d_out <= LEAD_HALF:
                    if abs(d_out) < LEAD_HALF or abs(d_in) < LEAD_HALF:
                        row.append(LEAD)
                    elif d_in >= 0:
                        row.append(ring_c)
                    else:
                        # Stylized haloed saint: golden nimbus + ivory head + jewel-toned mantle & tunic
                        hy = arch_h * 0.34
                        r_halo = r_med * 0.34
                        r_head = r_med * 0.17
                        d_halo = math.hypot(dx, dy - hy) - r_halo
                        d_head = math.hypot(dx, dy - hy) - r_head
                        # Tapered robe silhouette below head
                        robe_top = hy - r_head * 0.85
                        t_r = max(0.0, min(1.0, (robe_top - dy) / max(1.0, robe_top + arch_h * 0.88)))
                        robe_hw = r_med * (0.24 + 0.34 * t_r)
                        d_robe = max(abs(dx) - robe_hw, dy - robe_top, -dy - arch_h * 0.88)
                        if d_head <= LEAD_HALF:
                            row.append(LEAD if abs(d_head) < LEAD_HALF else PALETTE["ivory"])
                        elif d_halo <= LEAD_HALF:
                            row.append(LEAD if abs(d_halo) < LEAD_HALF else PALETTE["gold"])
                        elif d_robe <= LEAD_HALF:
                            if abs(d_robe) < LEAD_HALF:
                                row.append(LEAD)
                            elif abs(dx) < robe_hw * 0.38:
                                row.append(LEAD if abs(abs(dx) - robe_hw * 0.38) < LEAD_HALF else core_c)
                            else:
                                row.append(body_c)
                        else:
                            row.append(g0 if (int((dx + dy) // q_step) % 2 == 0) else g1)
                    continue
            elif kind == 3:
                # 8-pointed Gothic star medallion (two overlapping rotated squares)
                r_sq = r_med * 0.82
                d_sq1 = max(abs(dx), abs(dy)) - r_sq
                d_sq2 = max(abs(dx + dy) * inv_s2, abs(dy - dx) * inv_s2) - r_sq
                d_out = min(d_sq1, d_sq2)
                d_in = d_out + (r_med - r_inner)
            elif kind == 0:
                # 4 overlapping lobes form a Gothic quatrefoil
                off = r_med * 0.42
                d_lobe = min(
                    math.hypot(dx - off, dy),
                    math.hypot(dx + off, dy),
                    math.hypot(dx, dy - off),
                    math.hypot(dx, dy + off),
                ) - r_med * 0.62
                d_out = d_lobe
                d_in = d_lobe + (r_med - r_inner)
            else:
                rad = math.hypot(dx, dy)
                d_out = rad - r_med
                d_in = rad - r_inner

            if d_out <= LEAD_HALF:
                if abs(d_out) < LEAD_HALF or abs(d_in) < LEAD_HALF:
                    row.append(LEAD)
                elif d_in >= 0:
                    row.append(ring_c)
                else:
                    # Inside medallion body: radial 4-petal cross / star core
                    rad = math.hypot(dx, dy)
                    d_core = rad - r_core
                    if abs(d_core) < LEAD_HALF:
                        row.append(LEAD)
                    elif d_core < 0:
                        row.append(core_c)
                    else:
                        # Subtle diagonal or axial lead rays inside the medallion
                        ray = min(abs(dx), abs(dy)) if kind == 1 else min(abs(dx - dy), abs(dx + dy)) * inv_s2
                        if ray < LEAD_HALF:
                            row.append(LEAD)
                        else:
                            row.append(body_c)
                continue

            # Horizontal iron bar across the diaper ground
            if near_h_bar:
                row.append(LEAD)
                continue

            # Mosaic ground (13th-century medallion windows): small leaded pieces of one ground colour
            # on a diagonal trellis, with a jewel of the accent colour at every crossing
            da = (dx + dy) * inv_s2
            db = (dy - dx) * inv_s2
            d_x = math.hypot(_near_multiple(da, q_step), _near_multiple(db, q_step))
            if abs(d_x - r_jewel) < LEAD_HALF:
                row.append(LEAD)
            elif d_x < r_jewel:
                row.append(accent)
            elif _near_multiple(da, q_step) < LEAD_HALF or _near_multiple(db, q_step) < LEAD_HALF:
                row.append(LEAD)
            else:
                qa = int(math.floor(da / q_step))
                qb = int(math.floor(db / q_step))
                row.append(g1 if (qa * 7 + qb * 3) % 11 == 0 else g0)  # a few pieces of the second tone
        img.append(row)
    return img


def _rose(rng, w, h):
    """Gothic rose window: glass between the ROSE stone tracery (leaded dark), mirror symmetric
    about the vertical axis, with a 12-petal central rosette and pointed jewel petals + medallions
    in each middle and outer sector."""
    mask, border = _border("circle", w, h)
    R = min(w, h) / 2
    n = ROSE["spokes"]
    (c0, c1), (m0, m1), (o0, _) = ROSE["rings"]
    hub_core = PALETTE[rng.choice(("gold", "ivory"))]
    hub_p0 = PALETTE[rng.choice(("ruby", "crimson"))]
    hub_p1 = PALETTE[rng.choice(("cobalt", "sapphire"))]

    pal_pairs = [
        ("cobalt", "gold", "ruby"),
        ("ruby", "ivory", "cobalt"),
        ("sapphire", "gold", "emerald"),
        ("amethyst", "gold", "crimson"),
        ("emerald", "ivory", "ruby"),
    ]
    zones = {}
    for z in ("mid", "out"):
        for k in range(n // 2):
            bg_n, ring_n, fg_n = rng.choice(pal_pairs)
            zones[(z, k)] = (PALETTE[bg_n], PALETTE[ring_n], PALETTE[fg_n])

    spoke0 = math.radians(ROSE["spoke0_deg"])
    sector = 2 * math.pi / n
    img = []
    for y in range(h):
        row = []
        dy = h / 2 - (y + 0.5)
        for x in range(w):
            if not mask[y][x]:
                row.append(BLACK)
                continue
            if (x, y) in border:
                row.append(LEAD)
                continue
            dx = x + 0.5 - w / 2
            r = math.hypot(dx, dy)
            f = r / R
            if f < c0:
                a = (math.atan2(dy, dx) - spoke0) % (2 * math.pi)
                if abs(r - c0 * R) < LEAD_HALF or abs(r - 0.065 * R) < LEAD_HALF:
                    row.append(LEAD)
                elif f < 0.065:
                    row.append(hub_core)
                else:
                    # 12-petal radial rosette in the central hub
                    if abs(r * math.sin(a - round(a / sector) * sector)) < LEAD_HALF:
                        row.append(LEAD)
                    else:
                        pk = int(a // sector) % n
                        row.append(hub_p0 if min(pk, n - 1 - pk) % 2 == 0 else hub_p1)
                continue
            if f <= c1 or m0 <= f <= m1 or f >= o0:
                row.append(LEAD)  # under the stone rings
                continue
            a = (math.atan2(dy, dx) - spoke0) % (2 * math.pi)
            k = int(a // sector) % n
            off = a - (k + 0.5) * sector  # angle from sector mid-line
            if abs(r * math.sin(a - round(a / sector) * sector)) < ROSE["spoke_half"] * R:
                row.append(LEAD)  # under a spoke
                continue
            zone, lo, hi = ("mid", c1, m0) if f < m0 else ("out", m1, o0)
            bg, ring_c, fg = zones[(zone, min(k, n - 1 - k))]

            # Concentric jewel ring border inside the sector + pointed petal medallion
            rc = (lo + hi) * 0.5 * R
            span_r = (hi - lo) * R
            rad_out = 0.36 * span_r
            rad_in = 0.24 * span_r
            px_s = r * math.cos(off) - rc
            py_s = r * math.sin(off)
            d_med = math.hypot(px_s, py_s)
            edge_dist = (0.5 * sector - abs(off)) * r - ROSE["spoke_half"] * R
            if abs(d_med - rad_out) < LEAD_HALF or abs(d_med - rad_in) < LEAD_HALF:
                row.append(LEAD)
            elif d_med < rad_in:
                row.append(fg)
            elif d_med < rad_out:
                row.append(ring_c)
            elif abs(edge_dist - 4.0) < LEAD_HALF:
                row.append(LEAD)
            elif edge_dist < 4.0:
                row.append(ring_c)
            else:
                row.append(bg)
        img.append(row)
    return img


def _clear(rng, w, h, shape):
    mask, border = _border(shape, w, h)
    q = max(10.0, w / 3)  # quarry spacing along each diagonal
    tints = {}
    img = []
    for y in range(h):
        row = []
        cy = h - (y + 0.5)
        for x in range(w):
            if not mask[y][x]:
                row.append(BLACK)
                continue
            if (x, y) in border:
                row.append(CLEAR_LEAD)
                continue
            cx = x + 0.5 - w / 2
            a, b = (cx + cy) / math.sqrt(2), (cy - cx) / math.sqrt(2)
            if _near_multiple(a, q / math.sqrt(2)) < LEAD_HALF or _near_multiple(b, q / math.sqrt(2)) < LEAD_HALF:
                row.append(CLEAR_LEAD)
                continue
            key = (int(math.floor(a / (q / math.sqrt(2)))), int(math.floor(b / (q / math.sqrt(2)))))
            if key not in tints:
                tints[key] = rng.randint(-7, 7)
            t = tints[key]
            row.append(tuple(max(0, min(255, c + t)) for c in CLEAR))
        img.append(row)
    return img


PANEL_MARGIN = 3  # px between the window's perimeter lead and a panel's lead frame
PANEL_BOTTOM = 0.06  # a panel's bottom edge above the sill, as a fraction of the window height


def panel_box(w, h, shape, aspect, bottom=PANEL_BOTTOM, margin=PANEL_MARGIN):
    """(x0, y0, pw, ph) of a panel (width/height `aspect`) in a w x h window, rows from the top: the
    full width inside `margin`, `bottom` of the height above the sill, kept below the arch's springing."""
    pw = w - 2 * margin
    ph = max(1, int(round(pw / aspect)))
    rise = 0 if shape == "circle" else kit.default_rise(shape, w)
    room = h - rise - margin - int(round(bottom * h))
    if ph > room:
        raise ValueError(f"panel {pw}x{ph} px does not fit below the arch of a {w}x{h} window")
    y0 = h - int(round(bottom * h)) - ph
    return margin, y0, pw, ph


def _set_panel(img, panel, shape, w, h):
    """Overlay `panel` = (x0, y0, rows) onto img, with a 2 px lead frame around it."""
    x0, y0, rows = panel
    ph, pw = len(rows), len(rows[0])
    for y in range(max(0, y0 - 2), min(h, y0 + ph + 2)):
        for x in range(max(0, x0 - 2), min(w, x0 + pw + 2)):
            if not inside(shape, x, y, w, h):
                continue
            if y0 <= y < y0 + ph and x0 <= x < x0 + pw:
                img[y][x] = tuple(rows[y - y0][x - x0])
            else:
                img[y][x] = LEAD


def pattern(seed: int, w: int, h: int, shape: str, stained: bool, panel=None):
    """Glass image w x h px (rows top first) for a window of `shape` ("round", "pointed", "rect", "circle").
    `panel` (stained only): (x0, y0, rows) from panel_box, rows top first, pw x ph rgb tuples."""
    if w < 4 or h < 4:
        raise ValueError(f"pattern too small: {w}x{h}")
    if panel is not None:
        if not stained or shape == "circle":
            raise ValueError("a panel goes into a stained lancet")
        img = pattern(seed, w, h, shape, stained)
        _set_panel(img, panel, shape, w, h)
        return img
    rng = random.Random(seed * 7919 + (1 if stained else 0))
    if not stained:
        # quarry tints are visited in raster order, so the rng sequence is deterministic
        return _clear(rng, w, h, shape)
    if shape == "circle":
        return _rose(rng, w, h)
    return _stained(rng, w, h, shape)


# --- bake tint ---

def _srgb_to_linear(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mean_linear(img):
    """Mean linear rgb of the glass pixels (black, outside the arch, left out)."""
    acc, n = [0.0, 0.0, 0.0], 0
    for row in img:
        for px in row:
            if px == BLACK:
                continue
            n += 1
            for k in range(3):
                acc[k] += _srgb_to_linear(px[k])
    return tuple(a / n for a in acc) if n else (0.0, 0.0, 0.0)


def bake_tint(mean, transmittance=BAKE_TRANSMITTANCE):
    """Per-face colour of the bake-only pane (a Transparent BSDF): the pane is a closed prism, so
    light crosses two faces and each gets the square root of the window's transmission. The
    transmission has the glass's hue (its mean linear colour) scaled to luminance `transmittance`,
    each channel clamped to 1."""
    lum = 0.2126 * mean[0] + 0.7152 * mean[1] + 0.0722 * mean[2]
    s = transmittance / lum if lum > 0 else 0.0
    return tuple(math.sqrt(min(1.0, max(0.0, c * s))) for c in mean)


# --- window and pane helpers ---

def _sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def window_size(corners):
    """(width, height) in metres of a window's corner rectangle (c0->c1 across, c0->c3 up)."""
    c0, c1, _, c3 = corners
    return (math.sqrt(_dot(_sub(c1, c0), _sub(c1, c0))), math.sqrt(_dot(_sub(c3, c0), _sub(c3, c0))))


def corner_problems(corners, inward, tol=1e-6):
    """Problems with a window's corner order: corner 0 must be bottom left seen from inside, c0->c1
    must run left to right and level, and c3 must stand straight above c0 (glass texture rows and
    pane uvs rely on it). Empty list when fine."""
    c0, c1, c2, c3 = corners
    view = (-inward[0], -inward[1], -inward[2])  # looking out from inside
    right = (view[1], -view[0], 0.0)  # view x up (0, 0, 1)
    e01, e03 = _sub(c1, c0), _sub(c3, c0)
    out = []
    if _dot(e01, right) <= tol:
        out.append("c0->c1 does not run left to right seen from inside")
    if abs(e01[2]) > 1e-4:
        out.append("c0->c1 is not level")
    if e03[2] <= tol or math.hypot(e03[0], e03[1]) > 1e-4:
        out.append("c3 is not straight above c0")
    return out


def pane_uv(corners, p):
    """uv of point p projected onto the window rectangle: c0 -> (0,0), c1 -> (1,0), c3 -> (0,1).
    Seen from inside, u runs left to right and v bottom to top."""
    c0, c1, _, c3 = corners
    eu, ev, d = _sub(c1, c0), _sub(c3, c0), _sub(p, c0)
    u = _dot(d, eu) / _dot(eu, eu)
    v = _dot(d, ev) / _dot(ev, ev)
    return (round(u, 9) + 0.0, round(v, 9) + 0.0)


def match_panes(window_centres, pane_centres, max_dist=2.0):
    """For each window centre the index of the nearest pane centre; one to one, within max_dist."""
    if len(window_centres) != len(pane_centres):
        raise ValueError(f"{len(window_centres)} windows but {len(pane_centres)} panes")
    out = []
    for wc in window_centres:
        d = [math.dist(wc, pc) for pc in pane_centres]
        k = min(range(len(d)), key=d.__getitem__)
        if d[k] > max_dist:
            raise ValueError(f"no pane within {max_dist} m of window at {wc}")
        out.append(k)
    if len(set(out)) != len(out):
        raise ValueError("two windows match the same pane")
    return out
