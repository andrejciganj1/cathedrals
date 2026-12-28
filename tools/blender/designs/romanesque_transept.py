"""Design study, not a church build: the Romanesque abbey church with a transept.

Two options, both made from the live church's own script (churches/romanesque.py), with the new
parts between the nave and the apse:

  short   the nave gives up its two east bays to the crossing: about the present length
  long    all eight nave bays stay; crossing, choir bay and a crypt under the raised choir follow

`make(option)` returns the Church for a --preview build (designs/preview.py). Colliders of the new
parts are left out: this is for looking, not walking. Blender axes as in the church script.
"""
import importlib.util
import math
import os

import kit
import romanesque_relief as rr
from church import Church, extrude, interior_split, opening_window, placed_wall, repaint
from geom import bounds, box_uv, mirror_y, rotate_z, translate
from kit import Opening

HERE = os.path.dirname(os.path.abspath(__file__))


def load(church, subs=()):
    """A private copy of a church script with some constants changed (every derived one follows)."""
    path = os.path.join(HERE, "..", "churches", f"{church}.py")
    src = open(path, encoding="utf-8").read()
    for a, b in subs:
        if src.count(a) != 1:
            raise ValueError(f"{church}.py: {a!r} occurs {src.count(a)} times")
        src = src.replace(a, b)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(f"design_{church}_{abs(hash(src))}", loader=None))
    mod.__file__ = path
    exec(compile(src, path, "exec"), mod.__dict__)
    return mod


ARM_END = 18.0  # inner face of the arms' end walls; two nave bays beyond the nave (Autun)
END_T = 1.2
CROSS = 10.0  # the crossing is a square of the nave's width
STEPS, RISE = 15, 0.22  # stair up to the choir over the crypt
RAISED = STEPS * RISE
CHOIR = {"short": 0.0, "long": 6.6}


def make(option):
    long = option == "long"
    m = load("romanesque", () if long else (("BAYS = 8\n", "BAYS = 6\n"),))
    X1, XA, T = m.X1, m.XA, m.WALL_T
    real_apse, real_furnish = m._apse, m._furnish
    m._apse, m._furnish = (lambda c, seed: seed), (lambda c: None)
    m.CHOIR_BAYS = ()
    c = m.compose()
    m._apse, m._furnish = real_apse, real_furnish
    # the old east wall, its gable and the aisles' end walls go
    drop = lambda b: b[0][0] >= X1 - 1e-3 and b[1][0] <= XA + 1e-3
    c.meshes = [k for k in c.meshes if not drop(bounds(k))]
    c.colliders = [f for f in c.colliders if not (f[0] >= X1 - 1e-3 and f[1] <= XA + 1e-3)]
    c.interiors = c.interiors[:2]

    S, P = m.STONE, m.PIER
    xa, xb = XA, XA + CROSS  # crossing and arms, clear
    xe = xb + T  # east face of the crossing's east wall
    top, hs = m.NAVE_WALL_TOP, m.VAULT_SPRING
    seed = 200
    add = lambda k: c.add(k, collide=False)

    def window(wid, w, h, sill, z0, u, t, deg, origin):
        nonlocal seed
        op = Opening(u - w / 2, w, sill - z0, sill - z0 + h - w / 2, "round", splay=0.3)
        win, pane = opening_window(wid, op, t, deg, origin, "front", glass="clear", seed=seed)
        seed += 1
        c.windows.append(win)
        add(pane)
        return op

    def both(k):
        add(k)
        add(mirror_y(k))

    tower_solid, tower_top = 22.0, 27.5
    # crossing: four round arches as wide and high as the nave vault, the tower's walls on them
    for x, deg, face in ((xa, 90, "w"), (xb, -90, "e")):
        start = -m.Y_NW if deg == 90 else m.Y_NW
        w, _ = placed_wall(2 * m.Y_NW, tower_solid, T, [Opening(m.Y_NW - 5, 10, 0, m.APSE_SPRING if face == "e" and not long else hs, "round")], S, deg, (x, start, 0.0), n=24)
        add(w)
    side, _ = placed_wall(CROSS + 0.2, tower_solid - 0.02, T, [Opening(0.1, CROSS, 0, hs, "round")], S, 0, (xa - 0.1, 5.0, 0.0), n=24)
    both(side)
    add(translate(kit.cross_vault(10.0, CROSS, 5.0, "round", S, n=24)[0], xa, 0, hs))
    # impost bands and tower
    for x0, x1 in ((xa - T - .06, xa + .06), (xb - .06, xe + .06)):
        both(kit.box(x0, x1, 4.9, m.Y_NW + .06, hs - .35, hs, P))
    o, q = m.Y_NW, T
    cx = (xa + xb) / 2
    tri = lambda L: [Opening(L / 2 + d - .5, 1.0, 1.0, 3.0, "round") for d in (-3.6, -2.4, 0 - .6, .6, 2.4, 3.6)]
    bh = tower_top - tower_solid
    for deg, org, L in ((0, (cx - o, -o, tower_solid), 2 * o), (0, (cx - o, o - 1.2, tower_solid), 2 * o),
                        (90, (cx - o + 1.2, -o + 1.2, tower_solid), 2 * o - 2.4), (90, (cx + o, -o + 1.2, tower_solid), 2 * o - 2.4)):
        add(placed_wall(L, bh, 1.2, tri(L), S, deg, org)[0])
    for deg in (0, 90, 180, 270):
        face = [rr.lombard_band(-o + .5, o - .5, 15, tower_solid - .1, -o, P), rr.lombard_band(-o + .5, o - .5, 15, tower_top - .1, -o, P),
                rr.pilaster_strip(-o, -o + .7, 20.3, tower_top, -o, P), rr.pilaster_strip(o - .7, o, 20.3, tower_top, -o, P)]
        for k in face:
            add(translate(rotate_z(k, deg), cx, 0, 0))
    add(translate(kit.spire(o + .3, 6.5, "roof_tile", sides=4), cx, 0, tower_top))

    # arms
    L = ARM_END + END_T - m.Y_NW  # length of an arm's side walls beyond the crossing
    y0 = m.Y_NW
    for s in ("n", "s"):
        put = add if s == "n" else (lambda k: add(mirror_y(k)))
        before = len(c.windows)
        meshes = []
        old_add, tmp = c.meshes, []
        c.meshes = tmp
        # west side: the aisle's arch, windows over the aisle roof and beyond the aisle
        ops = [Opening(m.AISLE_MID - y0 - 1.9, 3.8, 0, 4.6, "round"),
               window(f"arm-w-{s}-0", 1.0, 2.2, 11.2, 0, m.AISLE_MID - y0 + .3, T, 90, (xa, y0, 0.0)),
               window(f"arm-w-{s}-1", 1.0, 2.2, 11.2, 0, 15.7 - y0, T, 90, (xa, y0, 0.0)),
               window(f"arm-w-{s}-2", 1.0, 2.2, 4.4, 0, 15.7 - y0, T, 90, (xa, y0, 0.0))]
        add(placed_wall(L, top, T, ops, S, 90, (xa, y0, 0.0))[0])
        # east side (the wall runs south from its north end): a chapel apse, windows above
        u = lambda y: ARM_END + END_T - y
        ch = 12.4
        ops = [Opening(u(ch) - 1.8, 3.6, 0, 3.7, "round"),
               window(f"arm-e-{s}-0", 1.0, 2.4, 10.6, 0, u(ch - 2.6), T, -90, (xb, ARM_END + END_T, 0.0)),
               window(f"arm-e-{s}-1", 1.0, 2.4, 10.6, 0, u(ch + 2.6), T, -90, (xb, ARM_END + END_T, 0.0))]
        add(placed_wall(L, top, T, ops, S, -90, (xb, ARM_END + END_T, 0.0))[0])
        # chapel apse: round wall, half dome, half-cone roof
        n = 9
        ang = [-math.pi / 2 + math.pi * i / n for i in range(n + 1)]
        for i in range(n):
            quad = [(xe - .05 + r * math.cos(a), ch + r * math.sin(a)) for r, a in ((2.0, ang[i]), (2.9, ang[i]), (2.9, ang[i + 1]), (2.0, ang[i + 1]))]
            add(extrude(quad, "z", 0, 5.6, S))
        add(translate(kit.half_dome(2.3, S, n=18, thickness=.3), xe - .05, ch, 3.7))
        add(m.half_lathe([(0, 7.0), (3.2, 5.4), (3.2, 5.7), (0, 7.3)], 18, "roof_tile", center=(xe - .05, ch)))
        add(extrude([(xe - .05 + 2.05 * math.cos(a), ch + 2.05 * math.sin(a)) for a in ang], "z", -.3, m.FLOOR_TOP, "floor_flag"))
        add(kit.box(xb - .05, xe, ch - 1.8, ch + 1.8, -.3, m.FLOOR_TOP, "floor_flag"))
        add(kit.box(xe - .35, xe + .65, ch - .85, ch + .85, 0, 1.0, "altar"))
        # end wall: three windows below, three above, gable
        ops = []
        for i, d in enumerate((-3, 0, 3)):
            ops.append(window(f"arm-end-{s}-{i}", 1.1, 2.6, 4.6, 0, CROSS / 2 + T + d, END_T, 0, (xa - T, ARM_END, 0.0)))
            ops.append(window(f"arm-end-{s}-{i + 3}", 1.1, 2.6, 10.2, 0, CROSS / 2 + T + d, END_T, 0, (xa - T, ARM_END, 0.0)))
        add(placed_wall(CROSS + 2 * T, top, END_T, ops, S, 0, (xa - T, ARM_END - .003, 0.0))[0])
        add(extrude([(xa - T, top), (xe, top), (cx, m.NAVE_RIDGE - m.ROOF_T + m.TUCK)], "y", ARM_END, ARM_END + END_T, S))
        # relief outside: strips, corbel bands
        yo = ARM_END + END_T
        for k in (rr.lombard_band(-o + .6, o - .6, 15, top - .5, -yo, P), rr.pilaster_strip(-o, -o + .8, 0, top - .4, -yo, P),
                  rr.pilaster_strip(o - .8, o, 0, top - .4, -yo, P), rr.pilaster_strip(-1.9, -1.2, 0, top - 1, -yo, P),
                  rr.pilaster_strip(1.2, 1.9, 0, top - 1, -yo, P),
                  rr.gable_lombard_band(o, top - .1, m.NAVE_PITCH, 7, -yo, P)):
            add(translate(rotate_z(k, -90), cx, 0, 0))
        # vault and roof along the arm
        v = kit.barrel_vault(10.0, ARM_END - 5.9, m.VAULT_T, "round", S, n=24)
        add(translate(rotate_z(v, 90), cx, 5.9, hs))
        rib = kit.barrel_vault(9.2, .8, .45, "round", P, n=24)
        add(translate(rotate_z(rib, 90), cx, 12.0, hs))
        for x0, x1 in ((xa, xa + .4), (xb - .4, xb)):
            add(kit.box(x0, x1, 12.0, 12.8, 9.0 if x0 > xa + 1 else 7.6, hs, P))
        r = kit.gable_roof(o - .9, yo, -o, o, m.NAVE_EAVE, m.NAVE_RIDGE, m.OVERHANG, "roof_tile")
        add(translate(rotate_z(r, 90), cx, 0, 0))
        tmp = c.meshes
        c.meshes = old_add
        for k in tmp:
            put(k)
        if s == "s":
            c.windows[before:] = [m.mirror_window(w, w.id) for w in c.windows[before:]]
    add(kit.box(X1, xe, -ARM_END, ARM_END, -.3, m.FLOOR_TOP, "floor_flag"))
    c.interiors += [((X1 + .05, -ARM_END, 0), (xb, ARM_END, m.VAULT_CROWN)), ((xb, 10.6, 0), (xe + 1.8, 14.2, 5.6)), ((xb, -14.2, 0), (xe + 1.8, -10.6, 5.6))]

    # choir and apse; over the crypt they stand RAISED higher
    lift = RAISED if long else 0.0
    new1 = xe + CHOIR[option] if long else xb
    newA = new1 + T
    if long:
        y0, y1 = 5.0, m.Y_NW
        n_op = [window("choir-n", 1.1, 2.6, 9.8, 0, CHOIR[option] / 2, T, 0, (xe, y0, 0.0)), window("crypt-n", .6, .9, 1.4, 0, CHOIR[option] / 2, T, 0, (xe, y0, 0.0))]
        w, _ = placed_wall(CHOIR[option], top, T, n_op, S, 0, (xe, y0, 0.0))
        both(w)
        for win in list(c.windows[-2:]):
            c.windows.append(m.mirror_window(win, win.id.replace("-n", "-s")))
        for pane in [k for k in c.meshes if k.material == "glass_clear"][-2:]:
            add(mirror_y(pane))
        add(translate(kit.barrel_vault(10.0, new1 - xe + .05, m.VAULT_T, "round", S, n=24), xe - .02, 0, hs))
        add(kit.gable_roof(xe - .5, newA, -o, o, m.NAVE_EAVE, m.NAVE_RIDGE, m.OVERHANG, "roof_tile"))
        w2 = extrude([(-o, top), (o, top), (0, m.NAVE_RIDGE - m.ROOF_T + m.TUCK)], "x", new1, newA, S)
        # the wall over the arch is higher than the side walls (the arch crowns at 17.3)
        w, _ = placed_wall(2 * o, 18.4, T, [Opening(o - 5, 10, 0, m.APSE_SPRING + lift, "round")], S, 90, (newA, -o, 0.0), n=18)
        w = _clip_gable(w, m, o)
        add(w)
        add(w2)
    else:
        # the crossing's east arch opens straight into the apse, as high as the apse
        newA = xe
        new1 = xb

    part = Church(id="romanesque", era=3)
    m.X1, m.XA = new1, newA
    m._apse(part, 400)
    _move(c, part, 0, lift)
    if long:
        V, normals = m._apse_plan()
        for i, nrm in enumerate(normals):
            (ax, ay), (bx, by) = V[i + 1], V[i]
            ln, deg = math.hypot(bx - ax, by - ay), math.degrees(math.atan2(by - ay, bx - ax))
            ops = []
            if i in (1, 4, 7):
                ops = [window(f"crypt-{i}", .6, .9, 1.4, 0, ln / 2, T, deg, (ax, ay, 0.0))]
            add(placed_wall(ln, lift, T, ops, S, deg, (ax, ay, 0.0))[0])
        for i in range(1, len(V) - 1):
            add(extrude([V[i], m._out(V[i], normals[i - 1]), m._out(V[i], normals[i])], "z", 0, lift, S))
        # crypt: groin vaults on columns with cushion capitals, a flat vault field round the apse
        nx, span = 3, 10 / 3
        bx = (newA + .6 - xe) / nx
        for i in range(nx):
            for j in range(3):
                add(translate(kit.cross_vault(span, bx, 1.35, "round", S, n=10)[0], xe + i * bx, -5 + (j + .5) * span, 1.45))
        for i in range(0, nx + 1):
            for y in (-span / 2, span / 2):
                x = xe + i * bx
                if i == 0:
                    continue
                add(kit.lathe([(0, 0), (.36, 0), (.36, .2), (.2, .3), (.2, .95), (0, .95)], 14, P, center=(x, y)))
                add(m._cushion(x, y, .2, .3, .3, .93, 1.3))
                add(kit.box(x - .36, x + .36, y - .36, y + .36, 1.28, 1.47, P))
        add(extrude([(newA + .55, -4.9)] + [v for v in V[1:-1] if v[0] > newA + .55] + [(newA + .55, 4.9)], "z", 2.82, 3.2, S))
        add(kit.box(xe - T, newA + .01, -5, 5, -.3, m.FLOOR_TOP - .004, "floor_flag"))
        add(extrude(V, "z", -.3, m.FLOOR_TOP - .004, "floor_flag"))
        add(kit.box(newA + 2.2, newA + 3.1, -.8, .8, 0, 1.0, "altar"))
        # choir floor, landing, the stair between the two ways down... (level with the nave)
        add(kit.box(xb - .02, new1 + .05, -5, 5, lift - .1, lift + m.FLOOR_TOP - .003, "floor_flag"))
        add(kit.box(xb, xe, -5, 5, 2.75, lift - .1, S))
        for i in range(STEPS):
            x = xb - (STEPS - i) * .3
            add(kit.box(x, xb + .02, -2.8, 2.8, 0 if i == 0 else i * RISE - .02, (i + 1) * RISE, P))
        both(kit.box(xb - .1, xe, 2.8, 3.15, 0, 2.8, S))
        # walls at the choir's edge over the ways into the crypt
        both(kit.box(xb - .02, xb + .28, 2.75, 5, lift - .6, lift + 1.0, P))
        c.interiors += [((xb - .1, -5, 0), (new1, 5, m.VAULT_CROWN)), ((new1, -5, 0), (newA - .1, 5, m.APSE_CROWN + lift)),
                        ((newA + .1, -4.1, 0), (newA + 5, 4.1, m.APSE_CROWN + lift)), ((newA + .1, -5, 0), (newA + 3, 5, m.APSE_CROWN + lift))]
    else:
        c.interiors += [((newA + .1, -4.1, 0), (newA + 5, 4.1, m.APSE_CROWN)), ((newA + .1, -5, 0), (newA + 3, 5, m.APSE_CROWN))]

    # furnishing: the high altar with the apse, the stalls in the crossing, beam and lay altar before it
    d = newA - 42.7
    m.X1, m.XA = X1, XA
    shift = lambda t, k: tuple(a + k for a in t[:2]) + tuple(t[2:])
    m.ALTAR = shift(m.ALTAR, d)
    m.RELIC_CHEST = ((m.RELIC_CHEST[0][0] + d, 0.0), m.RELIC_CHEST[1])
    m.CANDLESTICKS = tuple((x + d, y) for x, y in m.CANDLESTICKS)
    m.STALLS_X = (xa + .3, xa + 7.1)
    m.BEAM_X = X1 + .9
    m.NAVE_HALF, keep = 5.4, m.NAVE_HALF  # the beam spans the arch
    m.HOLY_CROSS = (X1 - 2.6, X1 - 1.6, -.8, .8, 1.0)
    m.SIDE_ALTAR = (X1 - 1.05, X1 - .05, 8.4, 10.2, 1.0)
    part = Church(id="romanesque", era=3)
    m._furnish(part)
    m.NAVE_HALF = keep
    part.meshes = [k for k in part.meshes if not (k.tag == "side-altar" or _is_side_panel(bounds(k), X1))]
    hi = Church(id="romanesque", era=3)
    hi.meshes = [k for k in part.meshes if bounds(k)[0][0] > new1]
    part.meshes = [k for k in part.meshes if bounds(k)[0][0] <= new1]
    hi.candles, part.candles = part.candles, []
    _move(c, part, 0, 0)
    _move(c, hi, 0, lift)
    c.lamps, c.candles = part.lamps, hi.candles

    meshes = [k if k.uvs is not None else box_uv(k, 2.0) for k in c.meshes]
    meshes = interior_split(meshes, c.interiors, {S: m.PLASTER, P: m.LIMEWASH})

    def blocks(k, p, n):
        if k.tag == "barrel-vault" and k.material == m.LIMEWASH:
            return m.LIME_RED if int(math.degrees(math.atan2(p[2] - m.VAULT_SPRING, p[1])) / 7.5) % 2 else None
        return None
    c.meshes = repaint(meshes, blocks)
    c.colliders = c.colliders[:]
    return c


def _is_side_panel(b, x1):
    return abs(b[1][0] - x1) < .02 and b[0][2] > 1.0 and abs(b[0][1] + b[1][1]) > 14 and b[1][0] - b[0][0] < .3


def _clip_gable(w, m, o):
    """Pull the top corners of a wall down under the roof slabs."""
    lim = lambda y: m.nave_roof_underside(abs(y)) + m.TUCK
    w.verts = [(x, y, min(z, lim(y))) if z > m.NAVE_WALL_TOP else (x, y, z) for x, y, z in w.verts]
    return w


def _move(c, part, dx, dz):
    from church import Window
    for k in part.meshes:
        c.add(translate(k, dx, 0, dz), collide=False)
    for w in part.windows:
        c.windows.append(Window(w.id, [(x + dx, y, z + dz) for x, y, z in w.corners], w.inward, w.glass, w.seed, w.shape, w.panel))
    part.candles = [(x + dx, y, z + dz) for x, y, z in part.candles]
