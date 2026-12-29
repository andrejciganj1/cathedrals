"""Builds one lay person as a glb: the clerics' body and cloth (build_cleric.py) in everyday dress.

It renders nothing (the optional --shots previews aside) and bakes only a little vertex shading on the CPU, so it
runs through the CPU queue:
  python3 -I tools/people.py fetch                       (once: the inputs, into .cache/mpfb/)
  tools/cpu-run "cathedrals:person gothic-widow" blender -b --factory-startup --python-exit-code 1 \
      --python tools/people_build/build_people.py -- gothic-widow models/people [--shots DIR]
  python3 -I tools/people.py stamp gothic-widow          (records the model in assets/people/LOCK.json)

Dress and behaviour: research/topics/lay-people.md. A person is data in PEOPLE: body, pose (arms by where the hands
are, or kneeling), a cote (tunic) with its hem and belt, and what covers the head.
build_cleric.py is read, not imported: it builds a cleric when it runs, and changing it would make every cleric stale.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
CLERIC = os.path.join(os.path.dirname(HERE), "blender", "build_cleric.py")
with open(CLERIC) as fh:
    _source = fh.read()
_head, _call, _rest = _source.rpartition("\nmain()\n")
if not _call or _rest.strip():
    raise SystemExit("build_cleric.py no longer ends with main(): build_people.py reads it up to there")
__file__, _own = CLERIC, __file__                # build_cleric.py finds the repository from its own path
exec(compile(_head, CLERIC, "exec"), globals())    # noqa: S102  (our own file)
__file__ = _own

LINEN_WHITE = (0.84, 0.81, 0.73)


# ---------------------------------------------------------------- pose

def reach(rig, side, hand, elbow_out=0.5):
    """Bends an arm so that its wrist comes to the point `hand`, the elbow down and a little out."""
    k = 1 if side == "L" else -1
    S, E, W = (bone_head(rig, f"{b}.{side}") for b in ("upperarm01", "lowerarm01", "wrist"))
    a, b = (E - S).length, (W - E).length
    T = Vector(hand)
    d = T - S
    n = min(d.length, (a + b) * 0.995)
    u = d.normalized()
    along = (a * a - b * b + n * n) / (2 * n)
    off = math.sqrt(max(0.0, a * a - along * along))
    pole = Vector((k * elbow_out, 0.15, -1))
    pole = (pole - u * pole.dot(u)).normalized()
    elbow = S + u * along + pole * off
    aim(rig, f"upperarm01.{side}", elbow - S)
    aim(rig, f"lowerarm01.{side}", S + u * n - bone_head(rig, f"lowerarm01.{side}"))


def point_hand(rig, side, direction, palm):
    """Turns a hand so that its fingers point along `direction` and its palm faces `palm`."""
    aim(rig, f"wrist.{side}", direction)
    bpy.context.view_layer.update()
    w, f2, f5 = (bone_head(rig, f"{b}.{side}") for b in ("wrist", "finger2-1", "finger5-1"))
    axis = Vector(direction).normalized()
    normal = (f2 - w).cross(f5 - w) * (1 if side == "R" else -1)     # out of the palm
    flat = lambda v: (v - axis * v.dot(axis)).normalized()  # noqa: E731
    a, b = flat(normal), flat(Vector(palm))
    angle = math.atan2(a.cross(b).dot(axis), a.dot(b))
    pb = rig.pose.bones[f"wrist.{side}"]
    M = rig.matrix_world @ pb.matrix
    R = Matrix.Translation(M.translation) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-M.translation)
    pb.matrix = rig.matrix_world.inverted() @ R @ M
    bpy.context.view_layer.update()


def close_fingers(rig, side, direction):
    """Fingers straight and side by side, the thumb along them."""
    for f in (2, 3, 4, 5):
        for j in (1, 2, 3):
            aim(rig, f"finger{f}-{j}.{side}", direction)
    k = 1 if side == "L" else -1
    d = Vector(direction).normalized()
    for j in (2, 3):
        aim(rig, f"finger1-{j}.{side}", d + Vector((k * 0.05, 0.25, 0.1)))


def stand(rig):
    """Legs straight and together (MakeHuman's stand apart), the feet on the floor again."""
    was = bone_head(rig, "foot.L").z
    for s, k in (("L", 1), ("R", -1)):
        aim(rig, f"upperleg01.{s}", (k * 0.0, -0.04, -1))
        aim(rig, f"lowerleg01.{s}", (k * -0.01, 0.05, -1))
        aim(rig, f"foot.{s}", (k * 0.22, -0.8, -0.55))
    bpy.context.view_layer.update()
    rig.location.z += was - bone_head(rig, "foot.L").z
    bpy.context.view_layer.update()


def curl(rig, side, degrees, fingers=(2, 3, 4, 5)):
    for f in fingers:
        for j in (1, 2, 3):
            turn(rig, f"finger{f}-{j}.{side}", math.radians(degrees), "X")


def kneel(rig, base):
    """Upright on both knees: thighs down, shins and feet back along the floor. The figure's origin stays under its
    knees, and the whole of it comes down until the knees rest on the floor."""
    for s, k in (("L", 1), ("R", -1)):
        aim(rig, f"upperleg01.{s}", (k * 0.05, -0.1, -1))
        aim(rig, f"lowerleg01.{s}", (k * 0.02, 1, -0.02))
        aim(rig, f"foot.{s}", (0, 0.85, -0.5))
    bpy.context.view_layer.update()
    knee = bone_head(rig, "lowerleg01.L")
    rig.location.z -= knee.z - 0.062
    rig.location.y -= knee.y
    bpy.context.view_layer.update()


def pray(rig, height, ahead=0.27, up=0.92, gap=0.024):
    """Hands joined, palm to palm, at `height` above the shoulders' level (negative: below)."""
    z = bone_head(rig, "upperarm01.L").z + height
    y = bone_head(rig, "upperarm01.L").y - ahead
    for s, k in (("L", 1), ("R", -1)):
        reach(rig, s, (k * gap, y, z), 0.75)
        d = (-k * 0.02, -math.sqrt(1 - up * up), up)
        point_hand(rig, s, d, (-k, 0, 0))
        close_fingers(rig, s, d)


def set_pose(rig, base, spec):
    if spec.get("kneels"):
        kneel(rig, base)
    else:
        stand(rig)
    if spec.get("bow"):
        turn(rig, "neck01", math.radians(spec["bow"] * 0.5), "X")
        turn(rig, "head", math.radians(spec["bow"] * 0.5), "X")
    if "pray" in spec:
        pray(rig, **spec["pray"])
    for s in ("L", "R"):
        h = spec.get("hands", {}).get(s)
        if h:
            z0 = bone_head(rig, "upperarm01.L")
            reach(rig, s, (h["at"][0], z0.y + h["at"][1], z0.z + h["at"][2]), h.get("elbow", 0.5))
            point_hand(rig, s, h["point"], h["palm"])
            close_fingers(rig, s, h["point"])
            curl(rig, s, h.get("curl", 10))


# ---------------------------------------------------------------- the cote

def kneeling_rings(pts, arm, hem, margin, flare, shoulder_z, neck_cut, top, ncy):
    """trunk_rings for someone on their knees: the skirt also reaches back over the shins and feet, so each ring keeps
    its own front and back instead of the middle of the one above."""
    import numpy as np
    rings = _trunk_rings(pts, arm, hem, margin, flare, shoulder_z, neck_cut, top, ncy)
    torso = pts[~arm]
    X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
    upper = [r for r in rings if r[0][2] > 0.5]
    c, _, _, w, d = upper[0]
    front, back, wide, z = c[1] - d, c[1] + d, w, c[2]
    lower = []
    while z > hem - 0.12:
        z -= 0.05
        sl = torso[(torso[:, 2] > z - 0.05) & (torso[:, 2] < z + 0.05)]
        wide += flare * 0.05
        front -= flare * 0.03
        if len(sl) > 8:
            wide = max(wide, np.abs(sl[:, 0]).max() + margin)
            front = min(front, sl[:, 1].min() - margin)
            back = max(back, sl[:, 1].max() + margin)
        # the cloth slopes back to the heels rather than stepping out over them
        want = max(torso[torso[:, 2] < 0.3][:, 1].max() - 0.05, back)
        t = min(1.0, max(0.0, (0.5 - z) / 0.42))
        b = back * (1 - t) + want * t
        lower.append(((0, (front + b) / 2, z), X, Y, wide, (b - front) / 2))
    return list(reversed(lower)) + upper


def tunic(rig, pts, arm, hem, margin, flare, pleats=(15, 0.12), segs=132, step=0.022):
    """The cote's body as a smooth tube from the collar to the hem, without sleeves: they are made on the arms
    (`sleeves`). Fusing sleeve and trunk, as the clerics' wide robes are made, glued the forearms of joined hands to
    the chest."""
    import numpy as np
    shoulder_z = bone_head(rig, "upperarm01.L").z
    neck_cut = shoulder_z + NECK
    ncy = bone_head(rig, "neck01").y
    rows = []
    rings = trunk_rings(pts, arm, hem, margin, flare, shoulder_z, neck_cut, neck_cut + 0.02, ncy - 0.012)
    rings = [(c[1], c[2], ru, rv) for c, _, _, ru, rv in sorted(rings, key=lambda q: q[0][2])]
    zs = np.array([q[1] for q in rings])
    level = np.arange(hem, neck_cut, step)
    cy, ru, rv = (np.interp(level, zs, np.array([q[k] for q in rings])) for k in (0, 2, 3))
    for _ in range(2):                                   # no corners between the rings
        for a in (cy, ru, rv):
            a[1:-1] = a[1:-1] * 0.5 + (a[:-2] + a[2:]) * 0.25
    for z, c, a_, b_ in zip(level, cy, ru, rv):
        drop = min(1.0, max(0.0, (shoulder_z + 0.02 - z) / 0.5))
        row = []
        for j in range(segs):
            t = 2 * math.pi * j / segs
            side = min(1.0, max(0.0, (abs(math.sin(t)) - 0.3) / 0.3))
            k = 1 + side * pleats[1] * drop * drop * (3 - 2 * drop) * (0.5 - 0.5 * math.cos(pleats[0] * t))
            row.append((a_ * k * math.cos(t), c + b_ * k * math.sin(t), z))
        rows.append(row)
    me = bpy.data.meshes.new("cote")
    me.from_pydata([p for row in rows for p in row], [],
                   [(i * segs + j, i * segs + (j + 1) % segs, (i + 1) * segs + (j + 1) % segs, (i + 1) * segs + j)
                    for i in range(len(rows) - 1) for j in range(segs)])
    flat_uv(me)
    ob = bpy.data.objects.new("cote", me)
    bpy.context.scene.collection.objects.link(ob)
    n = len(me.vertices)
    ob.vertex_groups.new(name="pin").add(list(range(n - segs, n)), 1.0, "REPLACE")
    return ob


def flat_uv(me):
    """The layout robe_texture paints for: front on the left half, back on the right, 3.2 by 1.6 m."""
    uv = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        p.use_smooth = True
        back = p.normal.y > 0
        for i in p.loop_indices:
            co = me.vertices[me.loops[i].vertex_index].co
            uv.data[i].uv = ((0.75 - co.x / 3.2) if back else (0.25 + co.x / 3.2), co.z / 1.6)


def bare_arm(base):
    """Per vertex of the posed body: how much it belongs to the arm (shoulder to wrist), and which hands' it is."""
    names = {g.index: g.name for g in base.vertex_groups}
    arm, hand = [], []
    for v in base.data.vertices:
        a = h = 0.0
        for g in v.groups:
            n = names[g.group]
            if n.startswith(("upperarm", "lowerarm", "shoulder01")):
                a += g.weight
            elif n.startswith(("wrist", "finger", "metacarpal")):
                h += g.weight
        arm.append(a)
        hand.append(h)
    return arm, hand


def sleeves(rig, base, material):
    """Close sleeves, as the arm is posed: the arm's own shape in wool, looser above, with creases round the elbow."""
    arm, hand = bare_arm(base)
    out = []
    for side, k in (("L", 1), ("R", -1)):
        S, E, W = (bone_head(rig, f"{b}.{side}") for b in ("upperarm01", "lowerarm01", "wrist"))
        keys = {tuple(round(c, 5) for c in v.co) for v in base.data.vertices
                if v.co.x * k > -0.12 and arm[v.index] > 0.12 and hand[v.index] < 0.6
                and ((v.co - S).length < (v.co - bone_head(rig, f"upperarm01.{'R' if side == 'L' else 'L'}")).length or arm[v.index] > 0.9)}

        def loose(co, S=S, E=E, W=W, k=k):
            u = (co - S).dot((E - S).normalized()) / (E - S).length
            f = (co - E).dot((W - E).normalized()) / (W - E).length
            near = math.exp(-((co - E).length / 0.1) ** 2)
            crease = math.sin((co - E).length * 95 + 2.2 * math.sin(co.z * 40 + co.x * 31))
            seam = min(1.0, max(0.0, (k * (co.x - S.x) + 0.05) / 0.06))        # it goes in under the cote at the shoulder
            return 0.004 + seam * (0.009 + 0.006 * max(0.0, 1 - max(0.0, u - 0.4)) * (u < 1)) - 0.004 * max(0.0, min(1.0, f)) + (0.0015 + 0.0045 * near) * crease
        ob = lifted(f"sleeve_{side.lower()}", base, lambda co, keys=keys: tuple(round(c, 5) for c in co) in keys, loose, material, smooth=5)
        flat_uv(ob.data)
        out.append(ob)
    return out


def dyed(name, colour, seed, marks=()):
    """Plain wool: the dye a little uneven, worn paler towards the hem."""
    import numpy as np

    def cloud(rgb, X, Z, front):
        f = 0.5 * np.sin(X * 7.1 + seed) * np.sin(Z * 5.3 + 2 * seed) + 0.5 * np.sin(X * 17 + 3 * seed + Z * 11)
        rgb *= (1 + 0.045 * f)[..., None]
        rgb *= (1 + 0.1 * np.clip(0.25 - Z, 0, 0.25) / 0.25)[..., None]
    return fabric(name, robe_texture(name, colour, [cloud, *marks], seed), 0.92, 0.25, thread=(0.01, 0.01), bump=0.8)


def gird(ob, z, squeeze=0.8, reach_=0.13):
    """Draws a draped cote in at the waist and lays a belt round it there. Returns the belt's (z, ring) for its mesh."""
    import numpy as np
    co = np.array([tuple(v.co) for v in ob.data.vertices])
    near = co[(np.abs(co[:, 2] - z) < 0.03) & (np.abs(co[:, 0]) < 0.24)]
    cx, cy = near[:, 0].mean(), (near[:, 1].max() + near[:, 1].min()) / 2
    for v in ob.data.vertices:
        d = v.co.z - z
        if abs(v.co.x) > 0.27:
            continue
        k = math.exp(-(d / (reach_ if d > 0 else reach_ * 1.5)) ** 2)
        # above the belt the cloth blouses a little over it
        s = 1 - (1 - squeeze) * k
        v.co.x, v.co.y = cx + (v.co.x - cx) * s, cy + (v.co.y - cy) * s
    co = np.array([tuple(v.co) for v in ob.data.vertices])
    near = co[(np.abs(co[:, 2] - z) < 0.02) & (np.abs(co[:, 0]) < 0.25)]
    ang = np.arctan2(near[:, 1] - cy, near[:, 0] - cx)
    r = np.hypot(near[:, 0] - cx, near[:, 1] - cy)
    n = 72
    out = np.array([r[np.abs((ang - a + np.pi) % (2 * np.pi) - np.pi) < 0.13].max(initial=0) for a in np.arange(n) * 2 * np.pi / n])
    out[out == 0] = np.median(out)
    for _ in range(4):
        out = np.maximum(out, (np.roll(out, 1) + np.roll(out, -1)) / 2)
    return [(cx + out[i] * math.cos(2 * math.pi * i / n), cy + out[i] * math.sin(2 * math.pi * i / n), cx, cy) for i in range(n)]


def strip_mesh(name, rows, material, closed=True):
    """A sheet through rows of points (each row as long as the others)."""
    n = len(rows[0])
    verts = [tuple(p) for row in rows for p in row]
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
             for i in range(len(rows) - 1) for j in range(n if closed else n - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def belt(ring, z, material, width=0.032):
    def at(out, dz):
        rows = []
        for x, y, cx, cy in ring:
            d = Vector((x - cx, y - cy, 0))
            rows.append((x + d.normalized().x * out, y + d.normalized().y * out, z + dz))
        return rows
    h = width / 2
    ob = strip_mesh("belt", [at(-0.004, -h), at(0.006, -h), at(0.008, 0), at(0.006, h), at(-0.004, h)], material)
    front = min(ring, key=lambda p: p[1])
    tongue = [[(front[0] + dx + 0.012 * t, front[1] - 0.012 - 0.01 * math.sin(t * 2.4), z - 0.24 * t) for dx in (-0.012, 0.012)]
              for t in (i / 10 for i in range(11))]
    strip_mesh("belt_tongue", tongue, material, closed=False)
    return ob


# ---------------------------------------------------------------- what covers the head

def lifted(name, base, keep, out, material, smooth=6, thick=0.0):
    """A close cover (coif, wimple, sleeve): the body's own faces where `keep(co)` holds, lifted off the skin by `out`
    (metres, or a function of the place) and evened out, its rims drawn smooth."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(base.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(keep(v.co) for v in f.verts)], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    # the largest piece only (no eyelids, no inside of the mouth)
    left, best = set(bm.verts), set()
    while left:
        seen, todo = set(), [next(iter(left))]
        while todo:
            v = todo.pop()
            if v not in seen:
                seen.add(v)
                todo += [e.other_vert(v) for e in v.link_edges]
        left -= seen
        best = seen if len(seen) > len(best) else best
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in best], context="VERTS")
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for _ in range(12):
        rim = {v: [e.other_vert(v) for e in v.link_edges if e.is_boundary] for v in bm.verts if v.is_boundary}
        for v, c in {v: v.co * 0.5 + (n[0].co + n[1].co) * 0.25 for v, n in rim.items() if len(n) == 2}.items():
            v.co = c
    bm.normal_update()
    start = {v: v.co.copy() for v in bm.verts}
    lift = {v: out(v.co) if callable(out) else out for v in bm.verts}
    for v in bm.verts:
        v.co += v.normal * lift[v]
    for _ in range(smooth):
        bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    # smoothing pulls it back towards the skin: never closer than half the lift
    bm.normal_update()
    for v in bm.verts:
        d = (v.co - start[v]).dot(v.normal)
        if d < lift[v] * 0.7:
            v.co += v.normal * (lift[v] * 0.7 - d)
    for layer in list(bm.loops.layers.uv.values()):
        bm.loops.layers.uv.remove(layer)
    for layer in list(bm.verts.layers.deform.values()):
        bm.verts.layers.deform.remove(layer)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
        p.material_index = 0
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("thick", "SOLIDIFY")
    mod.thickness = thick or 0.003
    mod.offset = 1
    freeze(ob)
    return ob


def head_frame(rig, base):
    """Where the head is: its crown, the middle of the face's height, chin level and front, for the covers' cuts."""
    import numpy as np
    shoulder = bone_head(rig, "upperarm01.L").z
    pts = np.array([tuple(v.co) for v in base.data.vertices if v.co.z > shoulder + 0.09])
    top = pts[:, 2].max()
    head = pts[pts[:, 2] > top - 0.2]
    return dict(top=top, front=head[:, 1].min(), back=head[:, 1].max(), wide=np.abs(head[:, 0]).max(),
                mid=(head[:, 1].min() + head[:, 1].max()) / 2, eyes=bone_head(rig, "eye.L").z, chin=bone_head(rig, "special04").z,
                shoulder=shoulder,
                feet={g.index for g in base.vertex_groups if g.name.startswith(("foot", "toe"))})


def coif(rig, base, H, material):
    """The tight cap: over the skull, down over the ears, its strings under the chin."""
    from mathutils.bvhtree import BVHTree
    brow = H["eyes"] + 0.045

    def keep(co):
        if co.z >= brow:
            return True
        return co.z > H["eyes"] - 0.055 and co.y > H["front"] + 0.05 + 0.03 * min(1.0, (brow - co.z) / 0.06)
    cap = lifted("coif", base, keep, 0.004, material, smooth=26)
    tree = BVHTree.FromPolygons([tuple(v.co) for v in base.data.vertices], [tuple(p.vertices) for p in base.data.polygons])
    tie = []
    for i in range(33):                                  # from ear to ear under the jaw, lying on the skin
        a = math.pi * (0.06 + 0.88 * i / 32)
        lean = 0.02 * math.sin(a)
        c = Vector((0, H["front"] + 0.088 - lean, H["eyes"] - 0.05))
        d = Vector((math.cos(a), 0, -math.sin(a)))
        row = []
        for dy in (-0.005, 0.005):
            hit = tree.ray_cast(c + Vector((0, dy, 0)) + d * 0.25, -d)[0]
            row.append((hit or c + d * 0.07) + d * 0.004)
        tie.append(row)
    # down to the jaw on each side: the knot is under the beard
    return [cap] + [strip_mesh(n, part, material, closed=False) for n, part in (("coif_string_l", tie[:9]), ("coif_string_r", tie[-9:]))]


def turnshoes(base, H, material, slabs=9):
    """Soft ankle shoes: hulls of overlapping slices of the foot, fused and smoothed, so that the toes run together."""
    import bmesh
    import numpy as np
    out = []
    for name, k in (("shoe_l", 1), ("shoe_r", -1)):
        foot = np.array([tuple(v.co) for v in base.data.vertices
                         if v.co.x * k > 0 and sum(g.weight for g in v.groups if g.group in H["feet"]) > 0.4])
        mid = foot.mean(axis=0)
        axis = np.linalg.svd(foot - mid)[2][0]
        t = (foot - mid) @ axis
        edges = np.linspace(t.min(), t.max(), slabs + 1)
        bm = bmesh.new()
        for i in range(slabs):
            part = foot[(t >= edges[i] - 0.012) & (t <= edges[i + 1] + 0.012)]
            if len(part) < 5:
                continue
            verts = [bm.verts.new(p) for p in part]
            hull = bmesh.ops.convex_hull(bm, input=verts)
            bmesh.ops.delete(bm, geom=list({g for g in hull["geom_interior"] + hull["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(material)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        fuse = ob.modifiers.new("fuse", "REMESH")
        fuse.mode, fuse.voxel_size = "VOXEL", 0.009
        even = ob.modifiers.new("even", "SMOOTH")
        even.factor, even.iterations = 0.5, 9
        out_ = ob.modifiers.new("leather", "DISPLACE")
        out_.strength, out_.mid_level = 0.009, 0.0
        freeze(ob)
        for v in ob.data.vertices:                      # it stands on the floor, not in it
            v.co.z = max(v.co.z, 0.002)
        for p in ob.data.polygons:
            p.use_smooth = True
            p.material_index = 0
        out.append(ob)
    return out


def wimple(rig, base, H, material):
    """Linen round the neck and under the chin and over the head, the face left free: the veil lies on it."""
    def keep(co):
        if co.z < H["shoulder"] + 0.03:
            return False
        if co.z < H["chin"] - 0.012:
            return True
        up = (co.z - H["chin"]) / (H["eyes"] - H["chin"])
        return co.z > H["eyes"] + 0.047 or co.y > H["front"] + 0.03 + 0.055 * min(1.0, up) ** 0.7
    return lifted("wimple", base, keep, 0.009, material, smooth=12)


def veil(rig, base, H, material, on, folds=0.012):
    """A veil: linen over the head from the brow back, its sides hanging beside the face to the shoulders, its back
    lower. Shaped, not simulated (loose thin cloth crumpled on the head, see README): straight down from the widest place
    above, never through what it hangs over (`on`), with folds that open downwards."""
    from collections import Counter
    import numpy as np
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for o in [base] + on:
        k = len(verts)
        verts += [tuple(o.matrix_world @ v.co) for v in o.data.vertices]
        faces += [tuple(k + i for i in p.vertices) for p in o.data.polygons]
    tree = BVHTree.FromPolygons(verts, faces)
    c = Vector((0, H["mid"], H["eyes"] + 0.01))
    brow = math.atan2(0.052, c.y - H["front"])            # the edge over the forehead, as an angle above the eyes
    na, dome, drop = 160, 26, 46
    side = 1.92                                           # the edges beside the face, from the middle of the back
    turn = np.linspace(-math.pi, math.pi, na, endpoint=False)
    face = np.abs(turn) > side
    t = np.clip((np.abs(turn) - 0.75) / 0.55, 0, 1)
    low = H["shoulder"] - 0.13 + (0.17 * t * t * (3 - 2 * t))
    P = np.zeros((dome + drop, na, 3))
    R = np.zeros((dome + drop, na))
    for a in range(na):
        flat = Vector((math.sin(turn[a]), math.cos(turn[a]), 0))
        for r in range(dome + drop):
            if r < dome:                                  # over the skull, along rays from inside the head
                up = math.pi / 2 - (math.pi / 2 - brow) * r / (dome - 1)
                d = flat * math.cos(up) + Vector((0, 0, math.sin(up)))
                hit = tree.ray_cast(c + d * 0.4, -d)[0]
                q = c + d * ((hit - c).length + 0.007)
            else:
                z0 = P[dome - 1, a, 2]
                z = z0 + (low[a] - z0) * (r - dome + 1) / drop
                hit = tree.ray_cast(Vector((0, c.y, z)) + flat * 0.6, -flat, 0.6)[0]
                q = Vector((0, c.y, z)) + flat * ((Vector((hit.x, hit.y - c.y, 0)).length if hit else 0) + 0.009)
            P[r, a] = q
            R[r, a] = math.hypot(q.x, q.y - c.y)
    floor_ = R.copy()
    for r in range(dome, dome + drop):                    # cloth hangs: it does not follow the neck in
        R[r] = np.maximum(R[r], R[r - 1] - 0.0012)
    for _ in range(14):
        R[dome - 6:] = np.maximum(floor_[dome - 6:], (R[dome - 6:] * 2 + np.roll(R[dome - 6:], 1, 1) + np.roll(R[dome - 6:], -1, 1)) / 4)
        R[dome - 6:-1] = np.maximum(floor_[dome - 6:-1], (R[dome - 6:-1] * 2 + R[dome - 7:-2] + R[dome - 5:]) / 4)
    for r in range(dome - 8, dome + drop):
        k = min(1.0, (r - dome + 8) / 34) ** 1.4
        wave = 0.6 * np.sin(13 * turn + 0.7) + 0.4 * np.sin(21 * turn + 2.1 + 0.02 * r) + 0.25 * np.sin(7 * turn + 1)
        R[r] += k * folds * (1.1 + wave)
    P[1:, :, 0] = R[1:] * np.sin(turn)
    P[1:, :, 1] = c.y + R[1:] * np.cos(turn)
    me = bpy.data.meshes.new("veil")
    index, vs, uvs, fs = {}, [], [], []

    def at(r, a):
        a %= na
        key = (r, a) if r else (0, 0)
        if key not in index:
            index[key] = len(vs)
            vs.append(tuple(P[r, a] if r else P[0].mean(axis=0)))
            uvs.append((0.5 + turn[a] * 0.1 / 3.2, 0.2 + r * 0.008 / 1.6))
        return index[key]
    for r in range(dome + drop - 1):
        for a in range(na):
            if r >= dome - 1 and (face[a] or face[(a + 1) % na]):
                continue
            f = [at(r, a), at(r + 1, a), at(r + 1, a + 1), at(r, a + 1)]
            fs.append(list(dict.fromkeys(f)))
    me.from_pydata(vs, [], fs)
    uv = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        p.use_smooth = True
        for i in p.loop_indices:
            uv.data[i].uv = uvs[me.loops[i].vertex_index]
    # the corner where the brow edge turns down becomes a curve
    rim = {}
    for e in {k for k, n in Counter(k for p in me.polygons for k in p.edge_keys).items() if n == 1}:
        rim.setdefault(e[0], []).append(e[1])
        rim.setdefault(e[1], []).append(e[0])
    for _ in range(40):
        was = {v: me.vertices[v].co.copy() for v in rim}
        for v, n in rim.items():
            if len(n) == 2 and was[v].z > H["chin"]:
                me.vertices[v].co = was[v] * 0.5 + (was[n[0]] + was[n[1]]) * 0.25
    me.materials.append(material)
    ob = bpy.data.objects.new("veil", me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("thick", "SOLIDIFY")
    mod.thickness, mod.offset = 0.0025, 1
    freeze(ob)
    return ob


def hood_down(rig, material, on):
    """The hood (chaperon) pushed back: its cape over the shoulders, a thick roll round the neck, the empty hood
    hanging in a fold behind."""
    cape = chasuble("hood_cape", rig, half_w=0.42, front=0.33, back=0.36, neck_r=0.1, rings=18, segs=120, on=on, e=2.0,
                    tent=((0.6, 0.5), (0.6, 0.5)), size=(3.2, 1.6))
    cape.data.materials.append(material)
    add_cloth(cape, 50, rest_key="rest", bend=0.7, mass=0.45, tension=30)
    settle(cape, 50)
    cape.modifiers.clear()
    freeze(cape, subdivide=1)
    n = bone_head(rig, "neck01")
    z = bone_head(rig, "upperarm01.L").z
    segs, ring = 64, 20
    rows = []
    for i in range(ring):
        b = 2 * math.pi * i / ring
        row = []
        for j in range(segs):
            a = 2 * math.pi * j / segs
            ca, sa = math.cos(a), math.sin(a)              # sa > 0: behind
            behind = max(0.0, sa) ** 2.2
            thick = 0.017 + 0.03 * behind + 0.003 * math.sin(5 * a + 1) + 0.002 * math.sin(11 * a)
            R = 0.092 + 0.004 * math.sin(3 * a)
            zc = z + 0.1 + 0.012 * sa - 0.045 * behind - 0.018 * max(0.0, -sa) ** 3
            r = R + thick * 0.6 + 0.02 * behind + thick * math.cos(b)
            fold = 0.004 * math.sin(3 * b + 7 * a) * (0.4 + behind)
            row.append(((r + fold) * ca, n.y - 0.006 + (r + fold) * sa * 0.98, zc + thick * (1.1 + 1.0 * behind) * math.sin(b)))
        rows.append(row)
    rows.append(rows[0])
    roll = strip_mesh("hood_roll", rows, material)
    return [cape, roll]


# ---------------------------------------------------------------- things in the hand

def stick(rig, hand, top, material):
    """A plain walking stick through a closed hand."""
    mw = rig.matrix_world
    g = Vector((0, 0, 0))
    for k in (2, 3, 4, 5):
        g += (mw @ rig.pose.bones[f"finger{k}-1.{hand}"].head + mw @ rig.pose.bones[f"finger{k}-3.{hand}"].tail) / 8
    X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
    rings = [((g.x + 0.004 * math.sin(z * 9), g.y + 0.005 * math.sin(z * 7 + 1), z), X, Y, r, r)
             for z, r in [(0.0, 0.009)] + [(0.05 * i, 0.0125 + 0.0012 * math.sin(i * 1.7)) for i in range(1, int((g.z + top) / 0.05))]
             + [(g.z + top - 0.02, 0.018), (g.z + top, 0.016), (g.z + top + 0.012, 0.008)]]
    return lofted("stick", rings, 12, material)


def beads(rig, material, cord, count=30, r=0.0062):
    """An open string of beads hanging from the joined hands."""
    a = (bone_head(rig, "finger2-1.L") + bone_head(rig, "finger2-1.R")) / 2
    import bmesh
    bm = bmesh.new()
    pts = []
    for i in range(count):
        t = i / (count - 1)
        s = -1 if t < 0.5 else 1
        u = abs(2 * t - 1)                    # 0 at the hands, 1 at the ends
        pts.append(Vector((s * (0.02 + 0.012 * math.sin(u * 3)), a.y - 0.05 - 0.022 * math.sin(u * math.pi * 0.5), a.z - 0.02 - u * count * r * 1.06)))
    for p in pts:
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(p))
    me = bpy.data.meshes.new("beads")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(material)
    ob = bpy.data.objects.new("beads", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- the people

def body(age, weight, height=0.5, muscle=0.45, woman=False):
    m = macro(age, weight, muscle, height)
    return {**m, "gender": 0.0 if woman else 1.0}


def cote(hem, **shape):
    return dict(hem=hem, margin=0.03, flare=0.17, **shape)


BLUE, RED, GREEN, YELLOW, BROWN = (0.2, 0.29, 0.43), (0.5, 0.17, 0.13), (0.27, 0.34, 0.2), (0.6, 0.46, 0.2), (0.36, 0.26, 0.18)
GREYWOOL, UNDYED = (0.4, 0.38, 0.35), (0.62, 0.55, 0.44)

PEOPLE = {
    # A man of the people on his knees, hands joined; his hood is down.
    "gothic-kneeling-man": {
        "macro": body(0.5, 0.5, 0.45, 0.6), "skin": "middleage_caucasian_male", "eyebrows": "eyebrow004", "hair": "short04", "eyes": "brown",
        "hair_colour": (0.33, 0.24, 0.16),
        "kneels": True, "bow": 16, "pray": dict(height=-0.1, ahead=0.3, gap=0.014),
        "cote": cote(0.02), "colour": GREEN, "belt": 0.27, "hood": BROWN, "hose": (0.25, 0.22, 0.2),
    },
    # An old man in a coif, leaning on his stick.
    "gothic-old-man": {
        "macro": body(0.9, 0.42, 0.4, 0.35), "skin": "old_caucasian_male", "eyebrows": "eyebrow012", "hair": None, "eyes": "grey",
        "hair_colour": "grey", "beard": dict(colour=(0.68, 0.66, 0.62), length=0.05, uv=(0.12, 0.5, 0.36, 0.68), hair="short04"),
        "bow": 12, "hands": {"R": dict(at=(-0.2, -0.36, -0.36), point=(0.25, -0.75, -0.35), palm=(0.6, 0.1, -0.5), curl=48, elbow=0.4),
                             "L": dict(at=(0.27, -0.12, -0.5), point=(0.02, -0.25, -1), palm=(-1, 0, 0), curl=14)},
        "cote": cote(0.16), "colour": GREYWOOL, "belt": 0.4, "coif": True, "stick": "R",
    },
    # A craftsman in his forties: a belted tunic to below the knee, hose, the hood on his shoulders.
    "gothic-craftsman": {
        "macro": body(0.42, 0.55, 0.55, 0.7), "skin": "young_caucasian_male", "eyebrows": "eyebrow010", "hair": "short02", "eyes": "brownlight",
        "hair_colour": (0.45, 0.33, 0.2),
        "bow": 5, "hands": {"R": dict(at=(-0.085, -0.285, -0.42), point=(0.93, -0.2, -0.28), palm=(0, 1, 0), curl=16, elbow=0.9),
                            "L": dict(at=(0.085, -0.25, -0.43), point=(-0.93, -0.12, -0.3), palm=(0, 1, 0), curl=16, elbow=0.9)},
        "cote": cote(0.42), "colour": RED, "belt": 0.4, "hose": (0.17, 0.2, 0.25), "hood": GREYWOOL,
    },
    # A widow: a dark gown, wimple and veil, her beads in her joined hands.
    "gothic-widow": {
        "neck": 0.088, "macro": body(0.78, 0.55, 0.45, 0.4, woman=True), "skin": "old_caucasian_female", "eyebrows": "eyebrow009", "hair": None, "eyes": "brownlight",
        "hair_colour": "grey", "bow": 12, "pray": dict(height=-0.2, ahead=0.27, up=0.8),
        "cote": cote(0.025), "colour": BLUE, "wimple": True, "veil": True, "beads": True,
    },
    # A younger woman on her knees, her veil loose over her hair.
    "gothic-kneeling-woman": {
        "neck": 0.085, "macro": body(0.4, 0.45, 0.5, 0.4, woman=True), "skin": "young_caucasian_female", "eyebrows": "eyebrow001", "hair": None, "eyes": "brown",
        "hair_colour": (0.36, 0.25, 0.16), "kneels": True, "bow": 20, "pray": dict(height=-0.06, ahead=0.27),
        "cote": cote(0.02), "colour": YELLOW, "belt": 0.27, "wimple": True, "veil": True,
    },
}


def collide(ob, outer=0.006):
    ob.modifiers.new("collision", "COLLISION")
    ob.collision.thickness_outer = outer
    ob.collision.thickness_inner = 0.03
    ob.collision.cloth_friction = 12


def build(name, spec, out, shot_dir):
    import bmesh
    bpy.ops.wm.read_homefile(use_empty=True)
    PERIOD[0] = name
    base, rig, parts = build_body({**spec, "hair": spec["hair"] or spec.get("beard", {}).get("hair", "short01")})
    scene = bpy.context.scene
    frames = 44
    scene.frame_start, scene.frame_end = 1, frames
    scene.frame_set(1)
    set_pose(rig, base, spec)
    pts, arm = body_points(base)

    # what the cloth falls on: a still, lighter copy of the posed body, the shoes, the floor
    dg = bpy.context.evaluated_depsgraph_get()
    col = bpy.data.objects.new("collider", bpy.data.meshes.new_from_object(base.evaluated_get(dg)))
    col.matrix_world = base.matrix_world
    scene.collection.objects.link(col)
    col.modifiers.new("decimate", "DECIMATE").ratio = 0.3
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3)
    floor = bpy.data.objects.new("floor", bpy.data.meshes.new("floor"))
    bm.to_mesh(floor.data)
    bm.free()
    scene.collection.objects.link(floor)
    # the cote falls on the trunk alone: its sleeves are separate, and an arm would push the front out
    trunk = bpy.data.objects.new("trunk", col.data.copy())
    trunk.matrix_world = col.matrix_world
    scene.collection.objects.link(trunk)
    bm = bmesh.new()
    bm.from_mesh(trunk.data)
    arm_ = set(int(i) for i in arm.nonzero()[0])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index in arm_], context="VERTS")
    bm.to_mesh(trunk.data)
    bm.free()
    for ob in [trunk, floor]:
        collide(ob)

    globals()["NECK"] = spec.get("neck", 0.108)            # where robe() cuts the collar, above the shoulder joints
    wool = dyed("cote", spec["colour"], 3 + len(name))
    globals()["trunk_rings"] = kneeling_rings if spec.get("kneels") else _trunk_rings
    gown = tunic(rig, pts, arm, **spec["cote"])
    gown.data.materials.append(wool)
    add_cloth(gown, frames, bend=0.7, mass=0.3)
    settle(gown, frames)
    leather = plain("leather", (0.075, 0.045, 0.03), 0.55)
    if spec.get("belt"):
        z = bone_head(rig, "upperarm01.L").z - spec["belt"]
        belt(gird(gown, z), z, leather)
    bpy.data.objects.remove(trunk)
    for ob in [base] + list(parts.values()):         # the body as posed, from here on plain meshes
        freeze(ob)
    arms = sleeves(rig, base, wool)
    # hood and veil fall on the head as it is, and on the body filled out to where the sleeves lie (the sleeves
    # themselves catch the cloth on their open ends)
    cut_at = bone_head(rig, "upperarm01.L").z + 0.07
    wide = bpy.data.objects.new("wide", col.data.copy())
    wide.matrix_world = col.matrix_world
    scene.collection.objects.link(wide)
    for ob, upper in ((col, True), (wide, False)):
        ob.modifiers.clear()
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        mw = ob.matrix_world
        if not upper:
            bm.normal_update()
            for v in bm.verts:
                v.co += v.normal * (0.02 / mw.to_scale().x)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if ((mw @ v.co).z < cut_at) == upper], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
        collide(ob)
    hood = hood_down(rig, dyed("hood", spec["hood"], 11), gown) if spec.get("hood") else []
    for ob in hood[:1]:
        collide(ob)

    recolour(parts, spec)
    name_materials(base, parts)
    H = head_frame(rig, base)
    linen = fabric("linen", robe_texture("linen", LINEN_WHITE, [], 7), 0.9, thread=(0.005, 0.005), bump=0.5)
    white = plain("linen_close", tuple(c ** 2.2 for c in LINEN_WHITE), 0.9)
    extras = []
    if spec.get("beard"):
        extras += [beard(base, rig, parts["Hair"], **{k: v for k, v in spec["beard"].items() if k != "hair"}), bpy.data.objects["beard_fringe"]]
    if not spec["hair"] and "Hair" in parts:
        bpy.data.objects.remove(parts.pop("Hair"))
    if spec.get("coif"):
        extras += coif(rig, base, H, white)
    if spec.get("wimple"):
        w = wimple(rig, base, H, white)
        extras.append(w)
    if spec.get("veil"):
        extras.append(veil(rig, base, H, linen, [gown] + arms + [w]))
    if spec.get("stick"):
        stick(rig, spec["stick"], 0.1, plain("wood", (0.12, 0.07, 0.035), 0.7))
    if spec.get("beads"):
        beads(rig, plain("amber", (0.3, 0.09, 0.02), 0.3), None)
    for ob in [gown] + arms + hood:
        ob.modifiers.clear()
    bpy.data.objects.remove(col)
    bpy.data.objects.remove(wide)
    bpy.data.objects.remove(floor)

    shoulder_z = bone_head(rig, "upperarm01.L").z
    hem = spec["cote"]["hem"]
    shoes = turnshoes(base, H, plain("shoe_leather", (0.1, 0.055, 0.03), 0.75))
    if hem > 0.1 or spec.get("kneels"):      # the legs show below the hem, in hose
        base.data.materials.append(plain("hose", tuple(c ** 2.2 for c in spec.get("hose", (0.3, 0.27, 0.24))), 0.95))
        for p in base.data.polygons:
            if p.center.z < hem + 0.3 and abs(p.center.x) < 0.3:
                p.material_index = len(base.data.materials) - 1
    bm = bmesh.new()                         # the feet go: the shoes are closed, and thinner than a toe in places
    bm.from_mesh(base.data)
    dl = bm.verts.layers.deform.verify()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if sum(v[dl].get(g, 0) for g in H["feet"]) > 0.55], context="VERTS")
    bm.to_mesh(base.data)
    bm.free()
    strip_hidden(base, keep_above=shoulder_z + 0.035, keep_below=hem + 0.12 if hem > 0.1 else 0.16 if spec.get("kneels") else -1,
                 wrists=[bone_head(rig, "wrist.L"), bone_head(rig, "wrist.R")], reach=0.045)
    split_head(base, parts, extras, Vector((0, bone_head(rig, "neck01").y, shoulder_z + 0.07)))
    skin_relief(base)
    lighten()
    shade([o for o in bpy.data.objects if o.type == "MESH" and o.visible_get()])
    face = bone_head(rig, "special03")
    face_y, face_z = face.y, face.z + 0.02
    bpy.data.objects.remove(rig)
    for img in bpy.data.images:              # a passer-by, not the priest: skin and cloth at half his size
        if "diffuse" in img.name and "shoes" not in img.name or img.name.startswith("skin_normal"):
            if img.size[0] > 1024:
                img.scale(1024, 1024)
    export(os.path.join(ROOT, out, name + ".glb"))
    if shot_dir:
        low = spec.get("kneels")
        mid = 0.6 if low else 0.9
        shots(shot_dir, name, {
            "front": ((0, -3.9, mid + 0.1), (0, 0.1, mid), 60),
            "threeq": ((2.4, -3.0, mid + 0.4), (0, 0.1, mid), 50),
            "side": ((-3.8, -0.4, mid + 0.2), (0, 0.1, mid), 50),
            "back": ((-1.6, 3.5, mid + 0.4), (0, 0.1, mid), 50),
            "hands": ((0.35, -1.7, mid + 0.55), (0, -0.05, mid + 0.35), 70),
            "face": ((0.3, face_y - 0.9, face_z + 0.02), (0, face_y + 0.06, face_z), 70),
        })


# the most triangles each piece of clothing keeps
LIMIT = {"cote": 9000, "hood": 6000, "veil": 6000, "sleeve": 3600, "coif": 3600, "wimple": 3600, "shoe": 1600}


def lighten():
    """Fewer triangles where nobody will look closely: close-fitting pieces need the fewest."""
    for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
        limit = next((n for k, n in LIMIT.items() if ob.name.startswith(k)), None)
        if limit is None:
            continue
        n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        if n > limit:
            parent, inverse = ob.parent, ob.matrix_parent_inverse.copy()
            mod = ob.modifiers.new("thin", "DECIMATE")
            mod.ratio = limit / n
            freeze(ob)
            if parent:
                ob.parent, ob.matrix_parent_inverse = parent, inverse
        print("cloth", ob.name, n, "->", sum(len(p.vertices) - 2 for p in ob.data.polygons), "triangles", flush=True)


_trunk_rings = trunk_rings      # noqa: F821  (from build_cleric.py)

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    build(argv[0], PEOPLE[argv[0]], argv[1], argv[argv.index("--shots") + 1] if "--shots" in argv else None)
