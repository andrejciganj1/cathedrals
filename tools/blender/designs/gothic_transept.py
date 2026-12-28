"""Design study, not a church build: the Gothic cathedral with a transept.

Two options, both made from the live church's own script (churches/gothic.py):

  short   the crossing takes nave bays 5 and 6: about the present length, choir and apse as now
  long    six nave bays, crossing, three choir bays, and a walkway with five chapels round the apse

`make(option)` returns the Church for a --preview build (designs/preview.py). Colliders of the new
parts are left out: this is for looking, not walking. Blender axes as in the church script.
"""
import math

import gothic_relief as gr
import kit
from church import Church, Window, extrude, half_lathe, mirror_window, opening_window, place, placed_wall, repaint
from geom import bounds, box_uv, merge, mirror_y, rotate_z, translate
from kit import Opening
from romanesque_transept import load

ARM = 22.9  # inner face of the arms' end walls: one bay of 8 m beyond the aisles
END_T = 1.0
CROSS = 15.0  # two nave bays


def make(option):
    long = option == "long"
    nb, cb = (6, 3) if long else (4, 2)
    o = load("gothic")
    n = load("gothic", (("BAYS = 8\n", f"BAYS = {nb}\n"),))
    w = load("gothic", (("XB = 9.0 ", f"XB = {9.0 + nb * 7.5 + CROSS} "), ("BAYS = 8\n", f"BAYS = {cb}\n")))
    X1 = n.X1  # west side of the crossing
    x2, x3 = w.XB, w.X1  # its east side; the centre of the apse
    S, P, C, LEAD = n.STONE, n.PIER, n.CARVED, n.LEAD
    n.FLYER_LINES = tuple(range(1, nb))
    n._apse, n._furnish = (lambda c, seed: seed), (lambda c: None)
    c = n.compose()
    east = lambda b: b[0][0] >= X1 - .01 and b[1][0] <= X1 + 1.6
    roofs = [k for k in c.meshes if k.material == LEAD and abs(bounds(k)[1][0] - (X1 + n.AISLE_WALL_T + n.OVERHANG)) < .01]
    c.meshes = [k for k in c.meshes if k not in roofs and not east(bounds(k))]
    c.windows = [k for k in c.windows if not k.id.endswith("-east")]
    c.interiors = [b for b in c.interiors[:2]] + [b for b in c.interiors[2:] if b[0][0] < X1 - 5 or b[1][0] < X1 + .1]
    c.interiors = c.interiors[:2] + c.interiors[-12:]
    add = lambda k: c.add(k, collide=False)
    both = lambda k: (add(k), add(mirror_y(k)))
    ya, yb = n.Y_NW - .2, n.Y_AO + n.OVERHANG
    lean = [(ya, n.aisle_roof_top(ya)), (yb, n.aisle_roof_top(yb)), (yb, n.aisle_roof_underside(yb)), (ya, n.aisle_roof_underside(ya))]
    both(extrude(lean, "x", n.XB + 1.6, X1 - .5, LEAD))
    seed = 0

    def window(wid, size, u, t, deg, origin, mirrored=True, circle=False, nn=12):
        nonlocal seed
        if circle:
            op = Opening(u - size[0] / 2, size[0], 0, size[1], "circle")
        else:
            ww, h, sill = size
            op = Opening(u - ww / 2, ww, sill, sill + h - kit.default_rise("pointed", ww), "pointed")
        win, pane = opening_window(wid, op, t, deg, origin, "front", glass="stained", seed=seed, n=nn)
        seed += 1
        c.windows.append(win)
        add(pane)
        if mirrored:
            c.windows.append(mirror_window(win, wid + "-s"))
            add(mirror_y(pane))
        return op

    # --- choir: the nave's own bays, continued beyond the crossing
    h = w._Half()
    w.FLYER_LINES = tuple(range(1, cb + 1))
    w._elevation(h)
    w._aisle(h)
    w._flyers(h)
    part = Church(id="gothic", era=4)
    w._mirror_into(part, h)
    end = lambda b: long and b[0][0] >= x3 - .01 and b[1][0] <= x3 + 1.2
    for k in part.meshes:
        if not end(bounds(k)):
            add(k)
    c.windows += [_named(k, "choir-" + k.id) for k in part.windows if not (long and k.id.endswith("-east"))]
    tail = 0 if long else n.AISLE_WALL_T + n.OVERHANG
    both(extrude(lean, "x", x2 + .5, x3 + tail, LEAD))
    for i in range(cb):
        x = x2 + i * n.BAY
        for k in kit.cross_vault(14.0, n.BAY, n.VAULT_RISE, "pointed", S, n=n.VAULT_N, rib=(*n.RIB, P)):
            add(n._tag(translate(k, x, 0, n.VAULT_SPRING), "rib-vault"))
        n._boss(c, x + n.BAY / 2, 0.0, n.VAULT_CROWN, .42)
    add(kit.gable_roof(X1 - 2 * n.OVERHANG, x3 - n.OVERHANG, -n.Y_NW, n.Y_NW, n.NAVE_EAVE, n.NAVE_RIDGE, n.OVERHANG, LEAD, thickness=n.ROOF_T))
    add(kit.box(X1, x3, -n.Y_AI, n.Y_AI, -.3, n.FLOOR_TOP, "floor_flag"))

    # --- crossing vault and fleche
    cx = (X1 + x2) / 2
    for k in kit.cross_vault(14.0, CROSS, n.VAULT_RISE, "pointed", S, n=n.VAULT_N, rib=(*n.RIB, P)):
        add(n._tag(translate(k, X1, 0, n.VAULT_SPRING), "rib-vault"))
    n._boss(c, cx, 0, n.VAULT_CROWN, .55)
    add(translate(kit.box(-1.5, 1.5, -1.5, 1.5, 0, 5.5, LEAD), cx, 0, n.NAVE_RIDGE - 1.8))
    add(translate(kit.spire(1.75, 20.0, LEAD, sides=8), cx, 0, n.NAVE_RIDGE + 3.6))

    # --- the arms
    T = n.WALL_T
    top = n.NAVE_WALL_TOP
    y0 = n.NAVE_HALF
    L = ARM + END_T - n.Y_NW
    for x, deg, org, tag in ((X1, 90, n.Y_NW, "w"), (x2, -90, ARM + END_T, "e")):
        u = (lambda y: y - n.Y_NW) if deg == 90 else (lambda y: ARM + END_T - y)
        origin = (x, org, 0.0)
        ops = [Opening(u(n.AISLE_MID) - 2.8, 5.6, 0, 8.0, "pointed", rise=5.6)]
        for i, y in enumerate((n.AISLE_MID, 18.9)):
            ops.append(window(f"arm-{tag}-high-{i}", n.CLERESTORY, u(y), T, deg, origin))
            ops += [Opening(u(y) + d - .55, 1.1, 16.95, 19.4, "pointed") for d in (-2.1, -.7, .7, 2.1)] if False else []
        ops.append(window(f"arm-{tag}-low", n.AISLE_WIN, u(18.9), T, deg, origin))
        both(placed_wall(L, top, T, ops, S, deg, origin)[0])
        s = 1 if deg == 90 else -1
        for z in n.TRIFORIUM:
            a, b = sorted((x, x + s * .15))
            both(kit.box(a, b, n.Y_NW, ARM, z - .2, z, S))
        # the triforium band as a blind arcade, the bay shafts
        for a, b in ((8.3, 14.6), (15.3, 22.5)):
            k = gr.blind_arcade(a, b, 4, 16.6, 19.2, 0.0, P)  # made for a -x face
            k = translate(k, x, 0, 0) if s < 0 else translate(rotate_z(k, 180), x, a + b, 0)
            both(k)
        both(n._shaft(x + s * .05, n.Y_AI, 0, n.VAULT_SPRING, .25))
        both(n._shaft(x + s * .05, ARM - .05, 0, n.VAULT_SPRING, .2))
        # outside: a buttress at the corner and one at the bay line, over the aisle roof
        a, b = sorted((x - s * T, x - s * (T + 2.2)))
        both(kit.box(a + (.05 if s > 0 else -.05), b + (.05 if s > 0 else -.05), ARM - .6, ARM + END_T - .05, 0, 27.0, S))
        px = (a + b) / 2
        both(gr.pinnacle(px, ARM + .2, 26.95, .55, 2.2, 5.5, C))
    for a, b in ((y0, n.Y_AI), (n.Y_AI, ARM)):
        for k in kit.cross_vault(b - a, CROSS, n.VAULT_RISE, "pointed", S, n=n.VAULT_N, rib=(*n.RIB, P)):
            both(n._tag(translate(k, X1, (a + b) / 2, n.VAULT_SPRING), "rib-vault"))
        for s in (1, -1):
            n._boss(c, cx, s * (a + b) / 2, n.VAULT_CROWN, .42)
    for y in (n.Y_AI, y0):  # transverse ribs across the arm
        k = kit.barrel_vault(CROSS - .6, .5, .5, "pointed", P, n=16)
        rise = (CROSS - .6) * math.sqrt(3) / 2
        k.verts = [(a, b, z * (n.VAULT_RISE - .1) / rise) for a, b, z in k.verts]
        both(translate(rotate_z(k, 90), cx, y - .25, n.VAULT_SPRING))

    # end front: portal, a row of lancets, a rose, the gable
    W = CROSS + 2 * T
    org = (X1 - T, ARM, 0.0)
    mid = W / 2
    PW, PH = 4.0, 8.0
    ops = [Opening(mid - PW / 2, PW, 0, PH - kit.default_rise("pointed", PW), "pointed"),
           window("arm-rose", (n.ROSE_D, 26.2), mid, END_T, 0, org, circle=True, nn=n.ROSE_N)]
    for i in range(5):
        ops.append(window(f"arm-lancet-{i}", (1.6, 4.6, 15.4), mid + (i - 2) * 2.5, END_T, 0, org, nn=n.ROSE_N))
    both(placed_wall(W, top, END_T, ops, S, 0, org, n=n.ROSE_N)[0])
    hw = W / 2
    ridge = n.NAVE_RIDGE
    both(extrude([(cx - hw, top), (cx + hw, top), (cx, ridge - n.ROOF_T + n.TUCK)], "y", ARM, ARM + END_T, S))
    r = kit.gable_roof(4.0, ARM + END_T - n.OVERHANG, -hw, hw, n.NAVE_EAVE, ridge, n.OVERHANG, LEAD, thickness=n.ROOF_T)
    both(translate(rotate_z(r, 90), cx, 0, 0))

    def front(k):  # made for the west face x = -1, set on the north end
        return translate(rotate_z(k, -90), cx, ARM + END_T - 1.0, 0)

    f = n._Half()
    n._portal_surround(f, 0.0, PW + 2.0, PH + 3.4, .8, collide_list=[], door_w=PW, door_h=PH, orders=3, finial=.3, pinnacles=(.22, 1.0, 1.4))
    parts = [k for k, _ in f.meshes]
    parts.append(n._rose_tracery(n.ROSE_D, 26.2, 0.0, -.5, n.ROSE_TRACERY_DEPTH))
    parts.append(gr.ring(*n.ROSE_RING, 0.0, 26.2, -1.0, C, proud=.25))
    parts += [gr.string_course(-6.2, 6.2, z, -1.0, C) for z in (14.6, 20.45, 33.0)]
    parts += [gr.hood(1.6, 20.0 - kit.default_rise("pointed", 1.6), (i - 2) * 2.5, -1.0, C) for i in range(5)]
    for s in (1, -1):
        a, b = sorted((s * 6.15, s * 7.75))
        parts += gr.buttress(a, b, ((0, 12, 1.8), (12, 24, 1.3), (24, 38, .8)), -1.0, S)[0]
        parts.append(gr.pinnacle(-1.4, (a + b) / 2, 37.95, .35, 2.0, 3.4, C))
    parts += [kit.box(-.6, -.45, -PW / 2 - .05, PW / 2 + .05, 0, 5.0, "wood_door"), kit.box(-.75, -.3, -PW / 2 - .05, PW / 2 + .05, 4.95, 5.4, C),
              extrude([(-PW / 2 - .05, 5.35), (PW / 2 + .05, 5.35), (1.3, 7.0), (0, 8.1), (-1.3, 7.0)], "x", -.6, -.4, S)]
    for k in parts:
        both(front(k))
    both(kit.box(X1 - T, x2 + T, n.Y_AI, ARM + END_T, -.3, n.FLOOR_TOP, "floor_flag"))

    # --- the east end
    apse = Church(id="gothic", era=4)
    w._apse(apse, 40)
    if not long:
        c.meshes += apse.meshes
        c.windows += apse.windows
        c.interiors += w._apse_boxes()
    else:
        c.meshes += [k for k in apse.meshes if k.tag == "rib-vault" or k.material in (LEAD, "floor_flag", n.furnish.METAL)]
        _east_end(c, w, window, add, x3)
        c.interiors += w._apse_boxes()
        r = n.Y_AI
        c.interiors += [((x3, -r * .95, 0), (x3 + r * .31, r * .95, 14)), ((x3, -r * .8, 0), (x3 + r * .59, r * .8, 14)),
                        ((x3, -r * .5, 0), (x3 + r * .81, r * .5, 14)), ((x3, -3.4, 0), (x3 + 21, 3.4, 13.2))]
    c.interiors[0] = (c.interiors[0][0], (x3, n.NAVE_HALF, n.VAULT_CROWN))
    c.interiors[1] = (c.interiors[1][0], (x3, n.Y_AI, n.AISLE_CROWN))
    c.interiors.append(((X1, -ARM, 0), (x2, ARM, n.VAULT_CROWN)))
    if len(c.interiors) > 24:
        c.interiors = c.interiors[:2] + c.interiors[len(c.interiors) - 22:]

    # --- furnishing: made for the live church, then moved in groups (screen and stalls, altar)
    fur = Church(id="gothic", era=4)
    o._furnish(fur)
    far, choir = x3 - o.X1, x2 - (o.XB + 6 * o.BAY)

    def moved(b):
        (a0, y, _), (a1, y1, _) = b
        mid = (a0 + a1) / 2
        if y > 13.5 or y1 < -13.5:  # benches along the aisle walls
            return None if mid > X1 - .5 else (0, 0)
        if mid > 66.4 or a0 > 66.4:
            return (far, 0)
        if a1 > 52.3:
            return (choir, 0)
        if a0 > 44:
            return (choir, 0)
        return (0, 0)
    for k in fur.meshes:
        b = bounds(k)
        d = moved(b)
        if d is None or (long and k.tag == "side-altar" and abs(b[0][1] + b[1][1]) > 16):
            continue
        if not long and k.tag in ("bamberg-angel", "kunigunde"):
            continue
        if long and abs(b[0][1] + b[1][1]) > 18:  # the aisle altars' panels go with their altars
            continue
        add(translate(k, d[0], 0, 0))
    c.sculpture += [k for k in fur.sculpture if long]
    c.candles = [(x + far, y, z) for x, y, z in fur.candles if x > 66 and not (long and abs(y) > 8)]
    c.lamps = [(x + (far if x > 66 else choir), y, z) for x, y, z in fur.lamps]

    n.X1 = x3
    n.BAYS = round((x3 - n.XB) / n.BAY)
    c.night_lanterns(*n.NIGHT_LANTERNS)
    c.meshes = [k if k.material in (n.AP.MATERIAL, n.CROSS.MATERIAL) else box_uv(k, 2.0) for k in c.meshes]
    c.meshes = repaint(c.meshes, n._painted(c))
    for k in c.meshes:
        if k.tag == "compound-pier" and k.material == n.COAT:
            k.tag = None
    return c


def _named(win, wid):
    return Window(wid, win.corners, win.inward, win.glass, win.seed, win.shape, win.panel)


def _ring(radius, x):
    V = [(x + radius * math.cos(a), radius * math.sin(a)) for a in (math.radians(-90 + 36 * i) for i in range(6))]
    V[0], V[-1] = (x, -radius), (x, radius)
    return V


def _east_end(c, w, window, add, x3):
    """Round the apse: piers and three storeys on the inside, a rib-vaulted walkway, five chapels."""
    S, P, C, LEAD = w.STONE, w.PIER, w.CARVED, w.LEAD
    T = w.WALL_T
    V, normals = w._apse_plan()
    wall_top = w.NAVE_RIDGE - w.NAVE_PITCH * (w.APSE_APOTHEM + T) / math.cos(w.APSE_HALF) - w.ROOF_T + w.TUCK
    zb = w.ARCADE_BAND_Z
    nm = [math.radians(-72 + 36 * i) for i in range(5)]

    def facet(ring, i):
        (ax, ay), (bx, by) = ring[i + 1], ring[i]
        return math.hypot(bx - ax, by - ay), math.degrees(math.atan2(by - ay, bx - ax)), (ax, ay)

    for i in range(5):
        ln, deg, (ax, ay) = facet(V, i)
        org = (ax, ay, zb)
        arc = Opening(ln / 2 - 1.35, 2.7, 0, 9.0 - zb, "pointed", rise=4.4)
        tri = [Opening(ln / 2 + d - .5, 1.0, 17.0 - zb, 19.0 - zb, "pointed") for d in (-1.3, 0, 1.3)]
        ww, h, sill = 2.7, 10.4, 21.0
        clr = window(f"apse-high-{i}", (ww, h, sill - zb), ln / 2, T, deg, org, mirrored=False)
        add(placed_wall(ln, wall_top - zb, T, [arc, *tri, clr], S, deg, org)[0])
        for z in w.TRIFORIUM:
            add(place(kit.box(0, ln, -.12, .02, z - .2, z, S), deg, (ax, ay, 0)))
        a, b = V[i], V[i + 1]  # a dark back behind the triforium openings
        q = [(x + d * math.cos(nm[i]), y + d * math.sin(nm[i])) for (x, y), d in ((a, T + .7), (b, T + .7), (b, T + .9), (a, T + .9))]
        add(extrude(q, "z", 16.6, 19.6, S))
    for i in range(1, 5):
        add(extrude([V[i], w._out(V[i], normals[i - 1]), w._out(V[i], normals[i])], "z", zb, wall_top, S))
        a = math.radians(-90 + 36 * i)
        px, py = x3 + 7.4 * math.cos(a), 7.4 * math.sin(a)
        add(kit.lathe([(0, 0), (.95, 0), (.95, .4), (.62, .5), (.62, 6.9), (.72, 7.0), (.98, 7.6), (.98, 8.0), (0, 8.0)], 16, P, center=(px, py)))
        add(w._shaft(V[i][0], V[i][1], 7.9, w.VAULT_SPRING))

    # walkway
    ri, ro = 7.45, w.Y_AI
    I, O = _ring(ri, x3), _ring(ro, x3)
    N = 12
    us = [u for u, _ in kit._unit_arch("pointed", N)]
    for i in range(5):
        def pt(s, t):  # s along the facet, t outward, both -1..1
            a, b = (s + 1) / 2, (t + 1) / 2
            p = [I[i][k] * (1 - a) + I[i + 1][k] * a for k in (0, 1)]
            q = [O[i][k] * (1 - a) + O[i + 1][k] * a for k in (0, 1)]
            z = w.AISLE_SPRING + w.AISLE_RISE * max(kit.arch_shape("pointed", s), kit.arch_shape("pointed", t))
            return (p[0] * (1 - b) + q[0] * b, p[1] * (1 - b) + q[1] * b, z)
        G = [[pt(s, t) for t in us] for s in us]
        b = kit.Builder()
        up = lambda p: (p[0], p[1], p[2] + .4)
        for j in range(N):
            for k in range(N):
                quad = [G[j][k], G[j + 1][k], G[j + 1][k + 1], G[j][k + 1]]
                cut = [(0, 1, 2), (0, 2, 3)] if (j < N / 2) == (k < N / 2) else [(0, 1, 3), (1, 2, 3)]
                for tri in cut:
                    b.face([quad[m] for m in tri])
                    b.face([up(quad[m]) for m in reversed(tri)])
        for j in range(N):
            for p, q in ((G[j + 1][0], G[j][0]), (G[j][N], G[j + 1][N]), (G[0][j], G[0][j + 1]), (G[N][j + 1], G[N][j])):
                b.face((p, q, up(q), up(p)))
        add(w._tag(w._fix_orientation(b, S), "rib-vault"))
        rb = kit.Builder()
        lines = [[G[j][j] for j in range(N + 1)], [G[j][N - j] for j in range(N + 1)]] + ([[G[0][j] for j in range(N + 1)]] if i else [])
        for line in lines:
            d = kit._unit((line[-1][0] - line[0][0], line[-1][1] - line[0][1], 0.0))
            kit._beam(rb, kit._beam_rings(line, (-d[1], d[0], 0.0), .3, .3, .1))
        add(w._tag(rb.mesh(P), "rib-vault"))
        m0 = pt(0, 0)
        w._boss(c, m0[0], m0[1], w.AISLE_CROWN, .3)
        # roof, a flat slope per facet
        R0, R1 = _ring(7.7, x3), _ring(16.5, x3)
        z = lambda r: w.AISLE_ROOF_HIGH - w.AISLE_SLOPE * (r - 7.9)
        hi = [(*R0[i], z(7.7)), (*R0[i + 1], z(7.7)), (*R1[i + 1], z(16.5)), (*R1[i], z(16.5))]
        lo = [(x, y, zz - .3) for x, y, zz in hi]
        rf = kit.Builder()
        rf.face(hi)
        rf.face(lo[::-1])
        for j in range(4):
            rf.face((hi[j], lo[j], lo[(j + 1) % 4], hi[(j + 1) % 4]))
        add(w._fix_orientation(rf, LEAD))
        # outer wall with the chapel's arch
        ln, deg, (ax, ay) = facet(O, i)
        add(placed_wall(ln, w.AISLE_WALL_TOP, 1.0, [Opening(ln / 2 - 3.2, 6.4, 0, 8.0, "pointed", rise=5.2)], S, deg, (ax, ay, 0.0), n=16)[0])
        add(extrude([O[i], O[i + 1], (x3, 0)], "z", -.3, w.FLOOR_TOP, "floor_flag"))
        _chapel(c, w, window, add, i, nm[i], x3)
    for i in range(6):
        a = math.radians(-90 + 36 * i)
        d, p = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        at = lambda r, s: (x3 + r * d[0] + s * p[0], r * d[1] + s * p[1])
        if 0 < i < 5:
            add(extrude([O[i], *(((O[i][0] + math.cos(q), O[i][1] + math.sin(q))) for q in (nm[i - 1], nm[i]))], "z", 0, w.AISLE_WALL_TOP, S))
            add(kit.lathe([(0, 0), (.3, 0), (.3, 8.0), (0, 8.0)], 12, P, center=at(14.85, 0)))
            pier = [at(15.7, -.7), at(21.0, -.7), at(21.0, .7), at(15.7, .7)]
            add(extrude(pier, "z", 0, 15.0, S))
            add(extrude([at(17.8, -.7), at(21.0, -.7), at(21.0, .7), at(17.8, .7)], "z", 14.95, 24.0, S))
            add(gr.pinnacle(*at(20.2, 0), 23.95, .6, 1.4, 5.0, C))
            for z0, z1, rise in w.FLYERS:
                for k in w._flyer_segments((*at(18.0, 0), z0), (*at(7.8, 0), z1), rise):
                    add(k)


def _chapel(c, w, window, add, i, ang, x3):
    """One chapel on facet i: a short straight bay and a half decagon; the middle one goes deeper."""
    S, P, LEAD = w.STONE, w.PIER, w.LEAD
    deep = 3.6 if i == 2 else .6
    r, t = 3.5, .8
    deg = math.degrees(ang)
    apothem = w.Y_AI * math.cos(math.radians(18))
    base = (x3 + (apothem + .95) * math.cos(ang), (apothem + .95) * math.sin(ang), 0.0)
    put = lambda k: add(place(k, deg, base))
    top = 14.0
    for s in (1, -1):
        a, b = sorted((s * r, s * (r + t)))
        put(kit.box(0, deep + .02, a, b, 0, top, S))
    put(kit.box(-1.0, deep, -r, r, -.3, w.FLOOR_TOP, "floor_flag"))
    k = kit.barrel_vault(2 * r, deep + .05, .3, "pointed", S, n=12)
    rise = 2 * r * math.sqrt(3) / 2
    k.verts = [(x, y, z * 5.2 / rise) for x, y, z in k.verts]
    put(translate(k, 0, 0, 8.0))
    V = [(deep + r * math.cos(a), r * math.sin(a)) for a in (math.radians(-90 + 36 * j) for j in range(6))]
    V[0], V[-1] = (deep, -r), (deep, r)
    nm = [math.radians(-72 + 36 * j) for j in range(5)]
    for j in range(5):
        (ax, ay), (bx, by) = V[j + 1], V[j]
        ln = math.hypot(bx - ax, by - ay)
        fd = math.degrees(math.atan2(by - ay, bx - ax))
        ops = []
        gx, gy, _ = w.place_point((ax, ay, 0.0), deg, base)
        if 1 <= j <= 3:
            ops = [window(f"chapel-{i}-{j}", (1.3, 7.4, 4.0), ln / 2, t, fd + deg, (gx, gy, 0.0), mirrored=False)]
        add(placed_wall(ln, top, t, ops, S, fd + deg, (gx, gy, 0.0))[0])
    for j in range(1, 5):
        q = [V[j]] + [(V[j][0] + t * math.cos(a), V[j][1] + t * math.sin(a)) for a in (nm[j - 1], nm[j])]
        put(extrude(q, "z", 0, top, S))
        a = math.radians(-90 + 36 * j)
        d, p = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        put(extrude([(deep + (r + u) * d[0] + s * .35 * p[0], (r + u) * d[1] + s * .35 * p[1]) for u, s in ((.6, -1), (1.7, -1), (1.7, 1), (.6, 1))], "z", 0, 12.0, S))
        put(kit.lathe([(0, 0), (.12, 0), (.12, 8.0), (0, 8.0)], 10, P, center=V[j]))
    for k in kit.apse_vault(r, 5, 5.2, "pointed", S, n=8, rib=(.22, .25, P)):
        put(w._tag(translate(k, deep, 0, 8.0), "rib-vault"))
    put(extrude(V, "z", -.3, w.FLOOR_TOP, "floor_flag"))
    e = r + t + .3
    put(half_lathe([(0, 17.6), (e, 13.9), (e, 14.15), (0, 17.9)], 5, LEAD, center=(deep, 0)))
    put(extrude([(-e, 13.9), (e, 13.9), (0, 17.9)], "x", -1.5, deep + .01, LEAD))
    put(kit.box(deep + 1.0, deep + 1.9, -1.0, 1.0, 0, 1.0, "altar"))
