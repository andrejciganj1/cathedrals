"""Builds one cleric as a glb: a MakeHuman body (MPFB 2, CC0 assets) under scripted, cloth-draped vestments.

It renders nothing (the optional --shots previews aside) and bakes only a little vertex shading on the CPU, so it
runs through the CPU queue, a few minutes, and is deterministic on one machine:
  python3 -I tools/people.py fetch                       (once: the inputs, into .cache/mpfb/)
  tools/cpu-run "cathedrals:cleric gothic" blender -b --factory-startup --python-exit-code 1 \
      --python tools/blender/build_cleric.py -- gothic models/clergy [--stage pose|cloth|all] [--shots DIR]
  python3 -I tools/people.py stamp gothic                (records the model in assets/people/LOCK.json)

Inputs (assets/people/LOCK.json; git-ignored, in .cache/mpfb/):
  repo/mpfb/   the MPFB 2 add-on, unpacked (extensions.blender.org, GPL-3.0-or-later code, CC0 data)
  assets/      makehuman_system_assets_cc0.zip, unpacked (skins, eyes, hair, shoes: CC0)
MPFB is enabled from that folder for this run only (factory startup, preferences are not saved).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE = os.path.join(ROOT, ".cache", "mpfb")
ASSETS = os.path.join(CACHE, "assets")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def enable_mpfb():
    prefs = bpy.context.preferences
    prefs.extensions.repos.new(name="cathedrals", module="cathedrals", custom_directory=os.path.join(CACHE, "repo"))
    import addon_utils
    addon_utils.modules_refresh()
    bpy.ops.preferences.addon_enable(module="bl_ext.cathedrals.mpfb")
    from bl_ext.cathedrals.mpfb.services.humanservice import HumanService
    from bl_ext.cathedrals.mpfb.services.targetservice import TargetService
    return HumanService, TargetService


def asset(*parts):
    path = os.path.join(ASSETS, *parts)
    if not os.path.exists(path):
        raise SystemExit(f"missing asset {path}")
    return path


# A calm face: MakeHuman's neutral one frowns. The inner ends of the brows lifted, the mouth's corners a little up.
CALM = {"eyebrows-left-inner-up": 0.45, "eyebrows-right-inner-up": 0.45, "mouth-corner-puller": 0.12}


def build_body(spec):
    HumanService, TargetService = enable_mpfb()
    base = HumanService.create_human(scale=0.1, macro_detail_dict=spec["macro"])
    base.name = "body"
    units = os.path.join(CACHE, "repo", "mpfb", "data", "targets", "expression", "units", "caucasian")
    for name, weight in {**CALM, **spec.get("face", {})}.items():
        TargetService.load_target(base, os.path.join(units, name + ".target.gz"), weight=weight, name="face-" + name)
    rig = HumanService.add_builtin_rig(base, "default_no_toes")
    HumanService.set_character_skin(asset("skins", spec["skin"], spec["skin"] + ".mhmat"), base, skin_type="GAMEENGINE")
    parts = {}
    for kind, rel, extra in [
        ("Eyes", ("eyes", "low-poly", "low-poly.mhclo"), {"alternative_materials": None}),
        ("Eyebrows", ("eyebrows", spec["eyebrows"], spec["eyebrows"] + ".mhclo"), {}),
        ("Eyelashes", ("eyelashes", "eyelashes01", "eyelashes01.mhclo"), {}),
        ("Hair", ("hair", spec["hair"], spec["hair"] + ".mhclo"), {}),
        ("Shoes", ("clothes", spec.get("shoes"), str(spec.get("shoes")) + ".mhclo"), {}),
    ]:
        if rel[1] is None:
            continue
        before = set(bpy.data.objects)
        HumanService.add_mhclo_asset(asset(*rel), base, asset_type="Clothes" if kind == "Shoes" else kind, subdiv_levels=0,
                                     material_type="GAMEENGINE")
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            parts[kind] = o
    return base, rig, parts


# ---------------------------------------------------------------- measuring the body

def body_points(base):
    """World positions of the visible body as posed now (helper geometry is masked) and which are arm."""
    import numpy as np
    dg = bpy.context.evaluated_depsgraph_get()
    ev = base.evaluated_get(dg)
    me = ev.to_mesh()
    groups = {g.index: g.name for g in base.vertex_groups}
    arm_names = ("upperarm", "lowerarm", "wrist", "finger", "metacarpal", "shoulder01")
    mw = ev.matrix_world
    pts, arm = [], []
    for v in me.vertices:
        pts.append(tuple(mw @ v.co))
        arm.append(sum(g.weight for g in v.groups if groups[g.group].startswith(arm_names)) > 0.45)
    ev.to_mesh_clear()
    return np.array(pts), np.array(arm)


def bone_head(rig, name):
    return rig.matrix_world @ rig.pose.bones[name].head


# ---------------------------------------------------------------- garment solids

def loft(bm, rings, segs=40):
    """A closed tube through elliptical rings (centre, u axis, v axis, ru, rv), capped at both ends."""
    loops = []
    for c, u, v, ru, rv in rings:
        loops.append([bm.verts.new(Vector(c) + Vector(u) * (ru * math.cos(a)) + Vector(v) * (rv * math.sin(a)))
                      for a in (2 * math.pi * i / segs for i in range(segs))])
    for a, b in zip(loops, loops[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1])


def trunk_rings(pts, arm, hem, margin, flare, shoulder_z, neck_cut, top, ncy):
    """Rings of a robe's trunk from below the hem to above the neck: the body's extent per slice plus a
    margin, never narrower going down (a robe hangs from the widest point above), widening by `flare` per m."""
    import numpy as np
    torso = pts[~arm]
    X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
    rows = []
    z = shoulder_z
    while z > hem - 0.12:
        sl = torso[(torso[:, 2] > z - 0.06) & (torso[:, 2] < z + 0.06)]
        if len(sl) < 8:       # below the body (feet hidden in shoes): as the slice above
            rows.append([z] + rows[-1][1:])
            z -= 0.08
            continue
        rows.append([z, np.abs(sl[:, 0]).max() + margin, (sl[:, 1].max() - sl[:, 1].min()) / 2 + margin,
                     (sl[:, 1].max() + sl[:, 1].min()) / 2])
        z -= 0.08
    for i in range(1, len(rows)):
        dz = rows[i - 1][0] - rows[i][0]
        rows[i][1] = max(rows[i][1], rows[i - 1][1] + flare * dz)
        rows[i][2] = max(rows[i][2], rows[i - 1][2] + flare * dz)
        rows[i][3] = rows[i - 1][3] * 0.9 + rows[i][3] * 0.1
    # the collar: round the neck itself (its width only: the jaw overhangs it in front), just above where
    # the shoulders run into it; between the shoulder joints and the collar the robe follows the shoulders' slope
    neck = torso[(torso[:, 2] > neck_cut) & (torso[:, 2] < neck_cut + 0.02)]
    nr = np.abs(neck[:, 0]).max() + min(margin * 0.5, 0.02)
    slope = torso[(torso[:, 2] > shoulder_z + 0.075) & (torso[:, 2] < shoulder_z + 0.095) & (torso[:, 1] > ncy - 0.1)]
    rings = [((0, r[3], r[0]), X, Y, r[1], r[2]) for r in reversed(rows)]
    s = rows[0]
    rings.append(((0, s[3] * 0.5 + ncy * 0.5, shoulder_z + 0.05), X, Y, s[1] * 0.72, s[2] * 0.85))
    rings.append(((0, (slope[:, 1].max() + slope[:, 1].min()) / 2, shoulder_z + 0.085), X, Y,
                  np.abs(slope[:, 0]).max() + margin, (slope[:, 1].max() - slope[:, 1].min()) / 2 + margin))
    rings.append(((0, ncy, neck_cut - 0.005), X, Y, nr, nr * 0.9))
    rings.append(((0, ncy, top), X, Y, nr, nr * 0.9))
    return rings


def sleeve_rings(S, E, C, r0, r1, top=0.065):
    """Rings of a sleeve from inside the trunk at the shoulder S, past the elbow E, to its cuff C."""
    d1, d2 = (E - S).normalized(), (C - E).normalized()

    def frame(d):
        u = d.cross(Vector((0, 1, 0))).normalized()
        return u, d.cross(u).normalized()
    mid = (d1 + d2).normalized()
    out = []
    for c, d, r in ((S - d1 * 0.09, d1, r0), (S + d1 * 0.02, d1, r0), (E, mid, (r0 + r1) / 2), (C, d2, r1)):
        u, v = frame(d)
        c = c - Vector((0, 0, max(0.0, r - top)))     # a wide sleeve lies `top` above the arm's axis and hangs below it
        out.append((tuple(c), u, v, r, r))
    return out


NECK = 0.108      # the base of the neck above the shoulder joints: collars sit here


def robe(name, rig, pts, arm, hem, margin, flare, sleeve_r, sleeve_end, voxel=0.02, sleeve_top=0.06, pleats=None, wide_cuffs=False):
    """A sleeved robe as an open shell: lofted solids (trunk, two sleeves) fused by a voxel remesh, then cut
    open at the hem, the neck and the cuffs. `pleats` (count, depth): fullness gathered at the shoulders, as folds
    in the cut that deepen downwards, in front and behind (none under the arms);
    `wide_cuffs`: the cuffs are cut open where a wide sleeve really hangs, below the arm's axis."""
    import bmesh
    shoulder_z = bone_head(rig, "upperarm01.L").z
    neck_cut = shoulder_z + NECK
    bm = bmesh.new()
    loft(bm, trunk_rings(pts, arm, hem, margin, flare, shoulder_z, neck_cut, neck_cut + 0.15, bone_head(rig, "neck01").y - 0.012))
    cuffs = []
    for side in ("L", "R"):
        S, E, W = (bone_head(rig, f"{b}.{side}") for b in ("upperarm01", "lowerarm01", "wrist"))
        C = E + (W - E) * sleeve_end       # the cuff, a fraction of the forearm
        loft(bm, sleeve_rings(S, E, C, *sleeve_r, top=sleeve_top), segs=28)
        cuffs.append((C - Vector((0, 0, max(0.0, sleeve_r[1] - sleeve_top) if wide_cuffs else 0.0)), (W - E).normalized()))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_solid")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("remesh", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel
    mod.adaptivity = 0
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me2
    bm = bmesh.new()
    bm.from_mesh(me2)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, hem), plane_no=(0, 0, -1), clear_outer=True)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, neck_cut), plane_no=(0, 0, 1), clear_outer=True)
    # open the cuffs: drop the flat cap that closed each sleeve (the trunk beside it is left alone)
    for co, no in cuffs:
        cap = [f for f in bm.faces
               if abs((f.calc_center_median() - co).dot(no)) < voxel * 0.75
               and ((f.calc_center_median() - co) - no * (f.calc_center_median() - co).dot(no)).length < sleeve_r[1] - voxel * 0.3
               and f.normal.dot(no) > 0.5]
        bmesh.ops.delete(bm, geom=cap, context="FACES")
        # the cut follows the voxels: even out the cuff's edge
        rim = [v for v in bm.verts if v.is_boundary and (v.co - co).length < sleeve_r[1] + 0.05]
        for _ in range(8):
            new = {}
            for v in rim:
                nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
                if len(nb) == 2:
                    new[v] = v.co * 0.5 + (nb[0].co + nb[1].co) * 0.25
            for v, c in new.items():
                v.co = c
    if pleats:
        cy = bone_head(rig, "neck01").y
        for v in bm.verts:
            drop = min(1.0, max(0.0, (shoulder_z + 0.02 - v.co.z) / 0.5))
            a = math.atan2(v.co.x, -(v.co.y - cy))
            side = min(1.0, max(0.0, (abs(math.cos(a)) - 0.45) / 0.3)) if abs(v.co.x) < 0.3 else 0.0
            k = 1 + side * pleats[1] * drop * drop * (3 - 2 * drop) * (0.5 - 0.5 * math.cos(pleats[0] * a))      # outwards only
            v.co.x, v.co.y = v.co.x * k, cy + (v.co.y - cy) * k
    bm.normal_update()
    # UV: a flat projection of the hanging robe, front on the left half, back on the right (3.2 m per unit u)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        back = f.normal.y > 0
        for l in f.loops:
            x, z = l.vert.co.x, l.vert.co.z
            l[uv].uv = ((0.75 - x / 3.2) if back else (0.25 + x / 3.2), z / 1.6)
    bm.to_mesh(me2)
    bm.free()
    for p in me2.polygons:
        p.use_smooth = True
    # the collar is held at the neck: without it the whole robe slides down off the shoulders
    ob.vertex_groups.new(name="pin").add([v.index for v in me2.vertices if v.co.z > neck_cut - voxel * 0.6], 1.0, "REPLACE")
    return ob


FLAT = {}


def strain_report(ob):
    """How far the draped cloth's edges are from their length in the flat pattern (1 = unstretched)."""
    import numpy as np
    flat = FLAT.get(ob.name)
    if not flat:
        return
    co = np.array([tuple(v.co) for v in ob.data.vertices])
    fl = np.array(flat)
    e = np.array([tuple(ed.vertices) for ed in ob.data.edges])
    now = np.linalg.norm(co[e[:, 0]] - co[e[:, 1]], axis=1)
    was = np.linalg.norm(fl[e[:, 0]] - fl[e[:, 1]], axis=1)
    r = now / was
    print("strain", ob.name, "median", round(float(np.median(r)), 3), "p5", round(float(np.percentile(r, 5)), 3),
          "p95", round(float(np.percentile(r, 95)), 3), "bbox", co.min(axis=0).round(2), co.max(axis=0).round(2), flush=True)


def panel_outline(front, back):
    """Outline of a chasuble cut as two panels (Renaissance, Baroque): `front` and `back` are
    (half-width at a distance y below the neck, length, corner radius). Returns radius(ca, sa)."""
    def radius(ca, sa):
        w, L, rc = front if sa > 0 else back
        c, sn = abs(ca), abs(sa)

        def half(y):
            k = w(min(y, L))
            if y > L - rc:
                k *= math.sqrt(max(0.0, 1 - ((y - (L - rc)) / rc) ** 2)) * 0.6 + 0.4
            return k
        hi = min(L / sn if sn > 1e-6 else 9.0, 9.0)
        if hi * c <= half(hi * sn):
            return hi
        lo = 0.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if mid * c > half(mid * sn):
                hi = mid
            else:
                lo = mid
        return lo
    return radius


def chasuble(name, rig, half_w, front, back, neck_r=0.112, rings=36, segs=168, on=None, e=1.85, outline=None,
             tent=((0.8, 0.6), (0.6, 0.8)), size=(1.6, 2.8)):
    """A chasuble (planeta, phelonion): a flat pattern with a neck hole, started as a tent over the shoulders.
    The flat pattern is the cloth's rest shape (a shape key), so it drapes without stretch. The outline is
    a superellipse of exponent `e` (half_w wide, front and back long: 1.85 a pointed oval, 2 an ellipse) or
    `outline(ca, sa)`; `tent` is the (run, drop) per metre of the start, front and back; `size` the pattern
    the UVs span, in metres."""
    import bmesh
    shoulder_z = bone_head(rig, "upperarm01.L").z
    z0 = shoulder_z + 0.1
    neck_y = bone_head(rig, "neck01").y
    bm = bmesh.new()
    flat = []
    grid = []
    for i in range(rings + 1):
        t = i / rings
        row = []
        for j in range(segs):
            a = 2 * math.pi * j / segs
            ca, sa = math.cos(a), math.sin(a)          # sa > 0: front
            L = front if sa > 0 else back
            k = outline(ca, sa) if outline else (abs(ca / half_w) ** e + abs(sa / L) ** e) ** (-1 / e)
            r = neck_r * (1 - t) + k * t
            px, py = r * ca, r * sa + 0.02 * (1 - t)
            ax = max(0.0, abs(px) - 0.16)
            x = math.copysign(min(abs(px), 0.16) + ax * 0.82, px)
            run, drop = tent[0] if py > 0 else tent[1]      # flatter in front: clear of the forearms
            run, drop = run * abs(py), drop * abs(py)
            y = neck_y - math.copysign(0.03 + run, py) if abs(py) > 1e-6 else neck_y
            z = z0 - ax * 0.57 - drop
            row.append(bm.verts.new((x, y, z)))
            flat.append((px, -py, z0))
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bm.verts.index_update()
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops:
            px, py, _ = flat[l.vert.index]
            l[uv].uv = (0.5 + px / size[0], 0.5 - py / size[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    FLAT[name] = flat
    # the neckline stays where it is put: a chasuble hangs from the neck, whatever the arms lift. It is put
    # on the garment below (`on`), outside that garment's collar, so the cloth does not hang from a ring in the air
    if on is not None:
        from mathutils.bvhtree import BVHTree
        tree = BVHTree.FromPolygons([tuple(v.co) for v in on.data.vertices], [tuple(p.vertices) for p in on.data.polygons])
        for v in me.vertices[:segs]:
            hit = tree.ray_cast(Vector((v.co.x, v.co.y, shoulder_z + 0.3)), Vector((0, 0, -1)))[0]
            v.co.z = min(hit.z + 0.012, shoulder_z + NECK + 0.015) if hit is not None else shoulder_z + NECK
    ob.vertex_groups.new(name="pin").add(list(range(segs)), 1.0, "REPLACE")
    ob.shape_key_add(name="Basis")
    rest = ob.shape_key_add(name="rest")
    for i, co in enumerate(flat):
        rest.data[i].co = co
    for p in me.polygons:
        p.use_smooth = True
    return ob


# ---------------------------------------------------------------- pose and cloth

def aim(rig, name, direction):
    """Turns a pose bone (about its head) so that it points along a world direction."""
    from mathutils import Matrix
    bpy.context.view_layer.update()
    pb = rig.pose.bones[name]
    M = rig.matrix_world @ pb.matrix
    head = M.translation.copy()
    cur = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(Vector(direction).normalized())
    R = Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head)
    pb.matrix = rig.matrix_world.inverted() @ R @ M


def turn(rig, name, angle, axis="Y"):
    from mathutils import Matrix
    bpy.context.view_layer.update()
    pb = rig.pose.bones[name]
    pb.matrix = pb.matrix @ Matrix.Rotation(angle, 4, axis)


def key_pose(rig, frame):
    bpy.context.view_layer.update()
    for pb in rig.pose.bones:
        path = "rotation_quaternion" if pb.rotation_mode == "QUATERNION" else "rotation_euler"
        pb.keyframe_insert(path, frame=frame)
        pb.keyframe_insert("location", frame=frame)


def pose(rig, spec):
    """spec: "aim" [(bone, direction)], then "turn" [(bone, degrees, axis)], then "ops" in order:
    ("aim", bone, direction) | ("at", bone, point: the bone points at it) | ("turn", bone, degrees, axis)."""
    for name, d in spec.get("aim", []):
        aim(rig, name, d)
    for name, angle, axis in spec.get("turn", []):
        turn(rig, name, math.radians(angle), axis)
    for op in spec.get("ops", []):
        if op[0] == "aim":
            aim(rig, op[1], op[2])
        elif op[0] == "at":
            aim(rig, op[1], Vector(op[2]) - bone_head(rig, op[1]))
        else:
            turn(rig, op[1], math.radians(op[2]), op[3])


def add_cloth(ob, frames, rest_key=None, bend=0.6, mass=0.25, self_collide=False, tension=18):
    m = ob.modifiers.new("cloth", "CLOTH")
    s = m.settings
    s.quality = 6
    s.mass = mass
    s.tension_stiffness = s.compression_stiffness = tension
    s.shear_stiffness = 6
    s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = s.shear_damping = 6
    s.bending_damping = 0.6
    s.air_damping = 1.0
    if rest_key:
        s.rest_shape_key = ob.data.shape_keys.key_blocks[rest_key]
    if "pin" in ob.vertex_groups:
        s.vertex_group_mass = "pin"
        s.pin_stiffness = 1.0
    c = m.collision_settings
    c.use_collision = True
    c.distance_min = 0.007
    c.collision_quality = 2
    c.use_self_collision = self_collide
    c.self_distance_min = 0.006
    m.point_cache.frame_start = 1
    m.point_cache.frame_end = frames
    return m


def freeze(ob, subdivide=0):
    """The object as it is evaluated now (pose, cloth), with every modifier and shape key applied."""
    if subdivide:
        sub = ob.modifiers.new("sub", "SUBSURF")
        sub.levels = subdivide
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    world = ob.matrix_world.copy()
    ob.modifiers.clear()
    if ob.data.shape_keys:
        ob.shape_key_clear()
    ob.data = me
    me.transform(world)
    ob.parent = None
    ob.matrix_world.identity()


# ---------------------------------------------------------------- textures

def weave(X, Z, rng, period=0.004, depth=0.05, grain=0.035):
    import numpy as np
    w = np.sin(X * 2 * np.pi / period) * np.sin(Z * 2 * np.pi / period)
    return 1 + depth * w + grain * rng.standard_normal(X.shape)


PERIOD = ["none"]


def paint(name, w, h, rgb):
    """An sRGB image from an (h, w, 3) array (row 0 at the bottom), saved beside the cache so glTF can embed it."""
    import numpy as np
    img = bpy.data.images.new(name, w, h, alpha=False)
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel())
    folder = os.path.join(ROOT, ".cache", "cleric_tex", PERIOD[0])     # per period: builds run side by side
    os.makedirs(folder, exist_ok=True)
    img.filepath_raw = os.path.join(folder, name + ".png")
    img.file_format = "PNG"
    img.save()
    return img


def robe_texture(name, base, marks, seed):
    """Texture of a robe in its UV layout: X, Z in metres, front half then back half."""
    import numpy as np
    w, h = 2048, 1024
    rng = np.random.default_rng(seed)
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    front = u < 0.5
    X = np.where(front, (u - 0.25) * 3.2, (0.75 - u) * 3.2)
    Z = v * 1.6
    rgb = np.empty((h, w, 3))
    rgb[:] = base
    for fn in marks:
        fn(rgb, X, Z, front)
    rgb *= weave(X, Z, rng)[..., None]
    return paint(name, w, h, rgb)


def weave_normal():
    """A small tiling normal map of a plain weave (one tile is four threads each way)."""
    import numpy as np
    if "weave_normal" in bpy.data.images:
        return bpy.data.images["weave_normal"]
    n = 128
    u, v = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
    warp = np.cos(u * 2 * np.pi * 4) * np.where(np.sin(v * 2 * np.pi * 2) > 0, 1, -1)
    weft = np.cos(v * 2 * np.pi * 4) * np.where(np.sin(u * 2 * np.pi * 2) > 0, -1, 1)
    hgt = 0.5 * (warp + weft)
    dx = (np.roll(hgt, -1, axis=1) - np.roll(hgt, 1, axis=1)) * 0.6
    dy = (np.roll(hgt, -1, axis=0) - np.roll(hgt, 1, axis=0)) * 0.6
    nz = 1 / np.sqrt(dx * dx + dy * dy + 1)
    rgb = np.stack([-dx * nz * 0.5 + 0.5, -dy * nz * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    img = paint("weave_normal", n, n, rgb)
    img.colorspace_settings.name = "Non-Color"
    return img


def fabric(name, image, roughness, sheen=0.0, thread=(0.012, 0.012), bump=0.5, size=(3.2, 1.6)):
    """A cloth material: the painted colour, plus a weave normal map tiled every `thread` metres over a UV
    layout that spans `size` metres."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    uv = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (size[0] / thread[0], size[1] / thread[1], 1)
    ntex = nt.nodes.new("ShaderNodeTexImage")
    ntex.image = weave_normal()
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = bump
    nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ntex.inputs["Vector"])
    nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = roughness
    if name in GOLDEN:                                # gold thread shines, silk does not: roughness and metalness as an image
        import numpy as np
        g = GOLDEN[name]
        orm = paint(name + "_orm", g.shape[1], g.shape[0], np.stack([np.ones_like(g), roughness + (0.36 - roughness) * g, 0.6 * g], axis=-1))
        orm.colorspace_settings.name = "Non-Color"
        otex, sep = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeSeparateColor")
        otex.image = orm
        nt.links.new(otex.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    if sheen:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    mat.use_backface_culling = False
    return mat


def dist_segment(X, Y, a, b):
    import numpy as np
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(X - ax - t * dx, Y - ay - t * dy)


RED = (0.63, 0.17, 0.19)
GOLDC = (0.86, 0.71, 0.42)
LINEN = (0.87, 0.85, 0.79)
WOOL = (0.89, 0.87, 0.83)
DALMATIC = (0.80, 0.70, 0.48)


def S(lin):
    """sRGB of a linear albedo (the colours of the procedural figures in src/world/clergy.js are linear)."""
    return tuple(max(0.0, c) ** (1 / 2.2) for c in lin)


def canvas(size, seed, base, width=2048):
    """A chasuble's pattern as an image: PX across (his left positive), PY front (negative) to back."""
    import numpy as np
    w = width
    h = min(2048, int(round(w * size[1] / size[0] / 64)) * 64)
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    PX, PY = (u - 0.5) * size[0], (0.5 - v) * size[1]
    rgb = np.empty((h, w, 3))
    rgb[:] = base
    return PX, PY, rgb, np.random.default_rng(seed), (w, h)


def orphrey(rgb, PX, PY, segments, half, colour=GOLDC, edge=(0.5, 0.36, 0.16), lozenge=None):
    """Bands along segments of the pattern: gold ground, a dark edging and cord, and a chain of quatrefoils
    (coloured with `lozenge`, else in darker gold)."""
    import numpy as np
    ds = np.stack([dist_segment(PX, PY, a, b) for a, b in segments])
    near = ds.argmin(axis=0)
    d = ds.min(axis=0)
    band = d < half
    rgb[band] = colour
    along = np.zeros_like(PX)
    for k, ((ax, ay), (bx, by)) in enumerate(segments):
        L = math.hypot(bx - ax, by - ay)
        along = np.where(near == k, ((PX - ax) * (bx - ax) + (PY - ay) * (by - ay)) / L, along)
    q = (along % (half * 1.9)) - half * 0.95
    foil = np.minimum.reduce([np.hypot(np.abs(q) - half * 0.27, d), np.hypot(q, np.abs(d - half * 0.27))])
    ink = lozenge or tuple(0.55 * c for c in colour)
    rgb[band & (foil < half * 0.24)] = ink
    rgb[band & (np.hypot(q, d) < half * 0.13)] = colour
    link = np.hypot(np.abs(q) - half * 0.95, d) < half * 0.16
    rgb[band & link] = ink
    rgb[band & ((np.abs(d - half * 0.8) < 0.0022) | (d > half - 0.0025))] = edge
    return band


def damask(rgb, PX, PY, gain=1.14, cell=(0.16, 0.24)):
    """The same ogee pattern tone on tone, as a satin figure on its own ground."""
    import numpy as np
    m = brocade(rgb.copy(), PX, PY, (0, 0, 0), cell)
    rgb[m] *= gain
    return m


def y_orphrey(fork=0.3, reach=0.34, length=1.6):
    return [((0, -fork), (0, -length)), ((0, fork), (0, length)), ((0, -fork), (reach, 0.0)), ((0, -fork), (-reach, 0.0)),
            ((0, fork), (reach, 0.0)), ((0, fork), (-reach, 0.0))]


GOLDEN = {}        # material name -> where its pattern is metal thread (0..1)


def finish(name, rgb, PX, PY, rng, dims, grain=0.03, gold=None):
    if gold is not None:
        GOLDEN[name] = gold.astype(float)
    rgb *= weave(PX, PY, rng, period=0.003, depth=0.035, grain=grain)[..., None]
    return paint(name, dims[0], dims[1], rgb)


def apparel(rgb, X, Z, front):       # the embroidered panel on the alb's hem (F29)
    import numpy as np
    m = front & (np.abs(X) < 0.1) & (Z > 0.1) & (Z < 0.3)
    rgb[m] = (0.60, 0.20, 0.26)
    cx, cz = (X + 0.1) % 0.1 - 0.05, (Z - 0.1) % 0.1 - 0.05
    cross = m & (((np.abs(cx) < 0.006) & (np.abs(cz) < 0.03)) | ((np.abs(cz) < 0.006) & (np.abs(cx) < 0.03)))
    rgb[cross] = GOLDC


def alb_material(marks=(), name="alb"):
    return fabric(name, robe_texture(name, LINEN, list(marks), 1), 0.9, thread=(0.006, 0.006), bump=0.6)


def gothic_textures(size=(1.6, 2.8)):
    import numpy as np

    def clavi(rgb, X, Z, front):         # two bands down the dalmatic and one across
        m = ((np.abs(np.abs(X) - 0.15) < 0.022) & (Z < 1.3)) | ((np.abs(Z - 0.52) < 0.03) & (np.abs(X) < 0.3))
        rgb[m] = (0.62, 0.2, 0.2)

    dal = robe_texture("dalmatic", DALMATIC, [clavi], 2)
    PX, PY, rgb, rng, dims = canvas(size, 3, RED)
    damask(rgb, PX, PY)
    gold = orphrey(rgb, PX, PY, y_orphrey(), 0.04, lozenge=(0.55, 0.16, 0.18))
    cha = finish("chasuble", rgb, PX, PY, rng, dims, gold=gold)
    return {"alb": alb_material([apparel]),
            "dalmatic": fabric("dalmatic", dal, 0.6, 0.12, thread=(0.008, 0.008), bump=0.4),
            "chasuble": fabric("chasuble", cha, 0.5, 0.15, thread=(0.008, 0.008), bump=0.35, size=size)}


def early_christian_textures(size=(1.6, 2.5)):
    import numpy as np

    def clavi(rgb, X, Z, front):         # two dark stripes down the dalmatic (F9)
        rgb[(np.abs(np.abs(X) - 0.15) < 0.02) & (Z < 1.35)] = S((0.2, 0.025, 0.05))

    dal = robe_texture("dalmatic", WOOL, [clavi], 2)
    PX, PY, rgb, rng, dims = canvas(size, 3, S((0.2, 0.09, 0.045)))
    # the pallium (F10): a white band round the shoulders, dipping to a V in front, an end hanging in
    # front and one behind from the left shoulder, with black crosses
    R, A = np.hypot(PX, PY), np.arctan2(-PY, PX)          # A = pi/2: front centre
    ring = 0.2 + 0.1 * np.clip(np.sin(A), 0, 1) ** 3 + 0.03 * np.clip(-np.sin(A), 0, 1)
    band = np.abs(R - ring) < 0.032
    ends = (np.abs(PX - 0.13) < 0.032) & (((PY < -0.17) & (PY > -0.62)) | ((PY > 0.17) & (PY < 0.72)))
    rgb[band | ends] = WOOL
    for cx, cy in ((0.0, -0.3), (0.13, -0.5), (0.13, 0.55), (0.0, 0.23), (-0.21, 0.0), (0.21, 0.0)):
        cross = ((np.abs(PX - cx) < 0.005) & (np.abs(PY - cy) < 0.022)) | ((np.abs(PY - cy) < 0.005) & (np.abs(PX - cx) < 0.022))
        rgb[cross] = (0.08, 0.07, 0.07)
    cha = finish("chasuble", rgb, PX, PY, rng, dims, grain=0.05)
    return {"alb": alb_material(),
            "dalmatic": fabric("dalmatic", dal, 0.95, thread=(0.008, 0.008), bump=0.6),
            "chasuble": fabric("chasuble", cha, 0.95, thread=(0.01, 0.01), bump=0.6, size=size)}


def pre_romanesque_textures(size=(1.7, 2.7)):
    PX, PY, rgb, rng, dims = canvas(size, 3, S((0.2, 0.045, 0.05)))      # illustrative: a madder red
    cha = finish("chasuble", rgb, PX, PY, rng, dims, grain=0.05)
    return {"alb": alb_material(), "chasuble": fabric("chasuble", cha, 0.92, thread=(0.01, 0.01), bump=0.6, size=size)}


def romanesque_textures(size=(1.6, 2.5)):
    PX, PY, rgb, rng, dims = canvas(size, 3, S((0.06, 0.15, 0.07)))
    damask(rgb, PX, PY, gain=1.12, cell=(0.18, 0.2))
    gold = orphrey(rgb, PX, PY, y_orphrey(), 0.038)
    cha = finish("chasuble", rgb, PX, PY, rng, dims, gold=gold)
    return {"alb": alb_material(), "chasuble": fabric("chasuble", cha, 0.85, 0.08, thread=(0.008, 0.008), bump=0.45, size=size)}


def byzantine_textures(size=(2.9, 2.9)):
    import numpy as np

    def epitrachelion(rgb, X, Z, front):     # the stole's two ends sewn together, hanging in front (F15)
        m = front & (np.abs(X) < 0.085) & (Z > 0.12) & (Z < 1.36)
        rgb[m] = S((0.5, 0.06, 0.04))
        rgb[m & ((np.abs(np.abs(X) - 0.075) < 0.006) | (np.abs(X) < 0.003))] = GOLDC
        cz = (Z - 0.12) % 0.2 - 0.1
        cross = m & (((np.abs(np.abs(X) - 0.04) < 0.005) & (np.abs(cz) < 0.025)) | ((np.abs(cz) < 0.005) & (np.abs(np.abs(X) - 0.04) < 0.022)))
        rgb[cross] = GOLDC
        rgb[front & (np.abs(X) < 0.085) & (Z > 0.09) & (Z <= 0.12) & ((X * 250).astype(int) % 2 == 0)] = GOLDC   # fringe

    PX, PY, rgb, rng, dims = canvas(size, 3, S((0.3, 0.035, 0.03)))
    damask(rgb, PX, PY, gain=1.14, cell=(0.22, 0.26))
    cha = finish("chasuble", rgb, PX, PY, rng, dims)
    return {"alb": alb_material([epitrachelion]),
            "chasuble": fabric("chasuble", cha, 0.75, 0.1, thread=(0.008, 0.008), bump=0.45, size=size)}


def roman_orphreys(rgb, PX, PY, front_w, bar, back_w):
    """A tall cross in front and a pillar behind (F38)."""
    a = orphrey(rgb, PX, PY, [((0, -0.1), (0, -1.5))], front_w)
    b = orphrey(rgb, PX, PY, [((-bar[0], -bar[1]), (bar[0], -bar[1]))], front_w * 0.85)
    c = orphrey(rgb, PX, PY, [((0, 0.1), (0, 1.5))], back_w)
    return a | b | c


def ogee(PX, PY, cell):
    """The two staggered fields of an ogee lattice: distance (metres, about) from its lines, and the place (qx, qy)
    from the centre of the field a point lies in."""
    import numpy as np
    cx, cy = cell
    f = np.cos(2 * np.pi * PX / cx) + np.cos(2 * np.pi * PY / cy)
    g = np.hypot(2 * np.pi / cx * np.sin(2 * np.pi * PX / cx), 2 * np.pi / cy * np.sin(2 * np.pi * PY / cy)) + 2.5 / cx
    odd = np.where(f < 0, 0.5, 0.0)
    qx, qy = ((PX / cx + 0.5 + odd) % 1 - 0.5) * cx, ((PY / cy + 0.5 + odd) % 1 - 0.5) * cy
    return np.abs(f) / g, qx, qy


def brocade(rgb, PX, PY, ink, cell=(0.2, 0.3), light=None):
    """A large ogee brocade in metal thread: a double leafed stem round each field and in it a pomegranate with a
    seeded core, a ring of petals and a crown, on a stalk with two leaves. Returns the mask of the metal thread."""
    import numpy as np
    cx, cy = cell
    k = cx / 0.2
    d, qx, qy = ogee(PX, PY, cell)
    # the stem, with small leaves along it
    stem = (np.abs(d - 0.0045 * k) < 0.0017 * k)
    leaf = (d < (0.0165 * k) * np.clip(np.sin(PY / cy * 2 * np.pi * 7) * np.sign(np.sin(PX / cx * 2 * np.pi)), 0, 1) ** 0.7) & (d > 0.006 * k)
    # the fruit (his up is -qy in front, so it is drawn symmetric top and bottom but for crown and stalk)
    X, Y = qx / k, (qy + 0.004) / k
    a, rad = np.arctan2(X, -Y), np.hypot(X, Y * 0.82)
    lobes = 0.047 + 0.0085 * np.abs(np.cos(a * 4.5)) ** 0.6
    petals = (rad < lobes) & (rad > 0.034 + 0.004 * np.abs(np.cos(a * 4.5)))
    veins = petals & (np.abs(np.sin(a * 9)) < 0.16) & (rad > 0.04)
    core = rad < 0.028
    seeds = core & ((np.abs((X + Y) % 0.0095 - 0.00475) < 0.0011) | (np.abs((X - Y) % 0.0095 - 0.00475) < 0.0011))
    crown = (np.abs(X) < 0.017 * np.clip((-Y - 0.052) / 0.02, 0, 1)) & (-Y < 0.076 - 0.006 * np.abs(np.cos(X * 480))) & (-Y > 0.054)
    stalk = (np.abs(X) < 0.0022) & (Y > 0.05) & (Y < 0.1)
    lx, ly = np.abs(X) - 0.021, Y - 0.079
    u, v = lx * 0.8 - ly * 0.6, lx * 0.6 + ly * 0.8
    leaves = ((np.abs(v) < 0.0085 * np.clip(1 - (u / 0.024) ** 2, 0, 1)) & ~(np.abs(v) < 0.0009))
    m = stem | leaf | (petals & ~veins) | (core & ~seeds) | crown | stalk | leaves
    rgb[m] = ink
    if light is not None:
        rgb[(core & ~seeds) | crown] = light
    return m


def renaissance_textures(size=(0.95, 2.3)):
    PX, PY, rgb, rng, dims = canvas(size, 3, S((0.32, 0.025, 0.03)))
    gold = brocade(rgb, PX, PY, S((0.55, 0.36, 0.13)))
    gold |= roman_orphreys(rgb, PX, PY, 0.06, (0.3, 0.36), 0.08)
    cha = finish("chasuble", rgb, PX, PY, rng, dims, gold=gold)
    return {"alb": alb_material(), "chasuble": fabric("chasuble", cha, 0.55, 0.12, thread=(0.006, 0.006), bump=0.35, size=size)}


def baroque_textures(size=(0.8, 2.2)):
    import numpy as np

    def lace(rgb, X, Z, front):          # a deep lace hem, to below the knee (F43)
        m = Z < 0.42
        holes = (np.sin(X * 2 * np.pi / 0.014) * np.sin(Z * 2 * np.pi / 0.014) > 0.25)
        qx, qz = (X % 0.09) - 0.045, ((Z - 0.03) % 0.09) - 0.045
        motif = (np.abs(np.hypot(qx, qz) - 0.03) < 0.006) | (np.hypot(qx, qz) < 0.01)
        rgb[m & holes & ~motif] *= 0.72
        rgb[m & (np.abs(Z - 0.42) < 0.006)] *= 0.8

    PX, PY, rgb, rng, dims = canvas(size, 3, S((0.1, 0.022, 0.13)))
    gold = brocade(rgb, PX, PY, S((0.58, 0.4, 0.15)), cell=(0.15, 0.21))
    gold |= roman_orphreys(rgb, PX, PY, 0.045, (0.2, 0.3), 0.07)
    cha = finish("chasuble", rgb, PX, PY, rng, dims, gold=gold)
    return {"alb": alb_material([lace]), "chasuble": fabric("chasuble", cha, 0.5, 0.15, thread=(0.006, 0.006), bump=0.3, size=size)}


def stole(rgb, X, Z, front):
    """The epitrachelion, its two ends joined down the front (F51)."""
    import numpy as np
    m = front & (np.abs(X) < 0.095) & (Z > 0.14) & (Z < 1.36)
    rgb[m] = S((0.3, 0.03, 0.035))
    rgb[m & ((np.abs(np.abs(X) - 0.085) < 0.006) | (np.abs(X) < 0.004) | (np.abs((Z - 0.14) % 0.24) < 0.008))] = GOLDC
    cz = (Z - 0.14) % 0.24 - 0.124
    ax, az = np.abs(np.abs(X) - 0.045), np.abs(cz)
    rgb[m & (((ax < 0.006) & (az < 0.034)) | ((az < 0.006) & (ax < 0.024)))] = GOLDC
    rgb[m & (np.abs(np.hypot(ax, cz) - 0.036) < 0.002)] = GOLDC
    rgb[front & (np.abs(X) < 0.095) & (Z > 0.1) & (Z <= 0.14) & ((X * 250).astype(int) % 2 == 0)] = GOLDC      # fringe


RUS_PHELONION = dict(half_w=0.98, front=0.74, back=1.36, e=2.0, size=(2.9, 2.9), rings=46, segs=184)
YOKE = (0.35, 0.40, 0.44)      # how far the stiff yoke reaches from the neck: front, side, back


def yoke_reach(a):
    """The yoke's edge in the flat pattern at angle(s) a (pi/2: front)."""
    import numpy as np
    s = np.sin(a)
    return YOKE[1] + np.where(s > 0, YOKE[0] - YOKE[1], YOKE[2] - YOKE[1]) * s * s


def russian_orthodox_textures():
    """A phelonion of heavy gold brocade with an embroidered yoke and a band along its hem (F46 to F48)."""
    import numpy as np

    def hem(rgb, X, Z, front):
        rgb[(Z < 0.16) & (Z > 0.04)] = S((0.3, 0.03, 0.035))
        rgb[(np.abs(Z - 0.16) < 0.006) | (np.abs(Z - 0.05) < 0.006)] = GOLDC
        q = (X % 0.12) - 0.06
        rgb[np.abs(np.hypot(q, Z - 0.105) - 0.032) < 0.005] = GOLDC

    size = RUS_PHELONION["size"]
    PX, PY, rgb, rng, dims = canvas(size, 3, S((0.42, 0.27, 0.085)))
    base = np.ones(PX.shape, bool)
    brocade(rgb, PX, PY, S((0.68, 0.5, 0.22)), cell=(0.22, 0.32), light=S((0.33, 0.05, 0.04)))
    R, A = np.hypot(PX, PY), np.arctan2(-PY, PX)
    L = np.where(PY < 0, RUS_PHELONION["front"], RUS_PHELONION["back"])
    edge = (np.abs(np.cos(A) / RUS_PHELONION["half_w"]) ** 2 + np.abs(np.sin(A) / L) ** 2) ** -0.5
    red, pearl = S((0.2, 0.018, 0.03)), (0.9, 0.87, 0.8)
    silk = np.zeros(PX.shape, bool)
    for d, w in ((yoke_reach(A) - R, 0.3), (edge - R, 0.1)):       # from the outer edge inwards: the yoke, the hem band
        zone = (d > 0) & (d < w)
        silk |= zone
        rgb[zone] = red
        arc = A * np.maximum(R, 0.05)
        n = np.round(2 * np.pi / 0.13 * 0.4)
        t = ((A / (2 * np.pi) * n) % 1 - 0.5) * 2 * np.pi * R / n        # metres along the band from the nearest motif
        for c in ((0.075, 0.2) if w > 0.2 else (0.05,)):
            h = d - c
            r_, th = np.hypot(t, h), np.arctan2(h, t)
            flower = (r_ < 0.022 + 0.009 * np.cos(4 * th)) & (r_ > 0.008)
            ring = np.abs(r_ - 0.04) < 0.0028
            scroll = np.abs(h - 0.026 * np.sin(np.abs(t) * 2 * np.pi / 0.13)) < 0.0024
            m = zone & (flower | ring | (scroll & (r_ > 0.04) & (np.abs(h) < 0.045)))
            rgb[m] = GOLDC
            silk &= ~m
        for c in (0.008, w - 0.008 if w < 0.2 else 0.138):               # gold braid with a row of pearls beside it
            braid = zone & (np.abs(d - c) < 0.0055)
            rgb[braid] = GOLDC
            silk &= ~braid
            p = ((A / (2 * np.pi) * n * 14) % 1 - 0.5) * 2 * np.pi * R / (n * 14)
            dot = zone & (np.hypot(p, d - c - 0.011) < 0.0034)
            rgb[dot] = pearl
    # a cross at the back of the yoke
    cy = PY - 0.3
    cross = ((np.abs(PX) < 0.011) & (np.abs(cy) < 0.075)) | ((np.abs(cy + 0.02) < 0.011) & (np.abs(PX) < 0.05))
    near = (np.abs(PX) < 0.066) & (np.abs(cy) < 0.09)
    rgb[near] = red
    rgb[cross] = GOLDC
    silk = (silk | near) & ~cross
    cha = finish("chasuble", rgb, PX, PY, rng, dims, gold=base & ~silk)
    return {"alb": alb_material([hem, stole]),
            "chasuble": fabric("chasuble", cha, 0.62, 0.05, thread=(0.007, 0.007), bump=0.45, size=size)}


def raise_yoke(ob, rig):
    """The stiff yoke of the draped phelonion: the cloth round the neck is set on a cone that stands off the shoulders,
    high behind and hardly raised in front (F47)."""
    import numpy as np
    n = bone_head(rig, "neck01")
    zc = bone_head(rig, "upperarm01.L").z + NECK
    for v, (px, my, _) in zip(ob.data.vertices, FLAT[ob.name]):
        r, a = math.hypot(px, my), math.atan2(-my, px)
        reach = float(yoke_reach(np.array(a)))
        t = (reach + 0.1 - r) / 0.2
        if t <= 0:
            continue
        w = min(1, t)
        w = w * w * (3 - 2 * w)
        front = max(0.0, math.sin(a))
        w *= 1 - 0.75 * front ** 1.5
        out, back = r - 0.112, max(0.0, -math.sin(a))
        rho = 0.125 + out * 0.88
        to = Vector((rho * math.cos(a), n.y - 0.01 - rho * 0.86 * math.sin(a), zc + 0.03 + 0.03 * back - out * (0.42 + 0.1 * back)))
        v.co = v.co.lerp(to, w)
    ob.data.update()


def wrist_bands(rig, sleeve):
    """The cuffs that hold the sleeves at the wrists (F52): stiff bands round the draped sleeve."""
    import numpy as np
    pts = np.array([tuple(v.co) for v in sleeve.data.vertices])
    red, gold = S((0.24, 0.022, 0.032)), GOLDC
    w, h = 1024, 256
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    rgb = np.empty((h, w, 3))
    rgb[:] = red
    q = ((u * 6) % 1 - 0.5) * 0.06
    z = (v - 0.5) * 0.105
    m = (np.abs(np.abs(z) - 0.044) < 0.005) | (np.abs(np.hypot(q, z) - 0.024) < 0.0022) | ((np.abs(q) < 0.003) & (np.abs(z) < 0.018)) | ((np.abs(z) < 0.003) & (np.abs(q) < 0.014))
    rgb[m] = gold
    GOLDEN["cuff"] = m.astype(float)
    mat = fabric("cuff", paint("cuff", w, h, rgb), 0.6, thread=(0.05, 0.05), bump=0.3, size=(1, 0.3))
    out = []
    for side in ("L", "R"):
        W, E = bone_head(rig, f"wrist.{side}"), bone_head(rig, f"lowerarm01.{side}")
        ax = (E - W).normalized()
        X = ax.cross(Vector((0, 1, 0))).normalized()
        Y = ax.cross(X).normalized()
        rel = pts - np.array(W)
        t = rel @ np.array(ax)
        rad = np.linalg.norm(rel - t[:, None] * np.array(ax), axis=1)
        rings = []
        for k in (0.0, 0.035, 0.07, 0.105):
            near = rad[(np.abs(t - k) < 0.018) & (rad < 0.085)]
            rr = min(0.066, float(np.percentile(near, 92)) + 0.004) if len(near) > 5 else 0.05
            rings.append((tuple(W + ax * k), X, Y, rr, rr))
        ob = lofted("cuff_" + side, rings, 40, mat, open_ends=True)
        uv = ob.data.uv_layers.new(name="UVMap")
        for poly in ob.data.polygons:
            js = [ob.data.vertices[i].co - W for i in poly.vertices]
            us = [math.atan2(c.dot(Y), c.dot(X)) / (2 * math.pi) % 1 for c in js]
            if max(us) - min(us) > 0.5:
                us = [x + 1 if x < 0.5 else x for x in us]
            for li, x, c in zip(poly.loop_indices, us, js):
                uv.data[li].uv = (x, c.dot(ax) / 0.105)
        out.append(ob)
    return out


# ---- the minister, the priest after the Council, the priest of the early 19th century

ARMS = {}          # side -> (elbow, wrist) of the posed body, for ornament on the sleeves


def protestant_textures():
    """A black cassock and over it the wide black gown (F54, F55); its front edges are faced in a denser black."""
    def facing(rgb, X, Z, front):
        import numpy as np
        d = np.abs(X) - GOWN_OPENING[1] * np.clip(GOWN_OPENING[0] - Z, 0, 9)
        rgb[front & (d < 0.05)] = (0.115, 0.108, 0.108)
        rgb[front & (np.abs(d - 0.05) < 0.0035)] = (0.09, 0.085, 0.085)

    def buttons(rgb, X, Z, front):
        import numpy as np
        rgb[front & (np.abs(X) < 0.003)] = (0.07, 0.068, 0.07)
        rgb[front & (np.hypot(X - 0.012, (Z % 0.045) - 0.0225) < 0.007)] = (0.24, 0.23, 0.23)

    return {"cassock": fabric("cassock", robe_texture("cassock", (0.15, 0.145, 0.15), [buttons], 1), 0.85, thread=(0.006, 0.006), bump=0.5),
            "gown": fabric("gown", robe_texture("gown", (0.17, 0.16, 0.16), [facing], 2), 0.72, 0.12, thread=(0.007, 0.007), bump=0.5)}


GOWN_OPENING = (1.28, 0.035)


def open_front(ob, top, spread):
    """Cuts the draped gown open down the front from the height `top`, `spread` metres to either side per metre below
    it, and turns the cut edges in. (Cut before the drape, the free edges tore the cloth.)"""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)

    def front(f):
        c = f.calc_center_median()
        return abs(c.x) < 0.2 and c.y < 0 and c.z < top + 0.03
    for sgn in (-1, 1):
        fs = [f for f in bm.faces if front(f)]
        geom = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, top), plane_no=(sgn, 0, spread), dist=0.0005)
    gap = [f for f in bm.faces if front(f) and abs(f.calc_center_median().x) < spread * (top - f.calc_center_median().z)]
    before = {e for e in bm.edges if e.is_boundary}
    bmesh.ops.delete(bm, geom=gap, context="FACES")
    edges = [e for e in bm.edges if e.is_boundary and e not in before and max(v.co.z for v in e.verts) < top + 0.01]
    uv = bm.loops.layers.uv.active
    new = bmesh.ops.extrude_edge_only(bm, edges=edges)["geom"]
    for v in (g for g in new if isinstance(g, bmesh.types.BMVert)):
        v.co += Vector((0.012 * (1 if v.co.x > 0 else -1), 0.016, 0))
    for f in (g for g in new if isinstance(g, bmesh.types.BMFace)):
        for l in f.loops:
            l[uv].uv = (0.25 + l.vert.co.x / 3.2, l.vert.co.z / 1.6)
        f.smooth = True
    bm.normal_update()
    bm.to_mesh(ob.data)
    bm.free()


def stiff_panel(ob, below, side):
    """A panel (side -1 the front, 1 the back) of the early 19th-century chasuble as the board its makers made of it
    (F64): below the chest it hangs straight and flat off the alb, only a little bent round the body."""
    import numpy as np
    flat = np.array([(px, -side * my) for px, my, _ in FLAT[ob.name]])      # y grows less down the panel
    flip = np.array([1, -side, 1])               # worked out as if it were the front
    co = np.array([tuple(v.co) for v in ob.data.vertices]) * flip
    alb = np.array([tuple(v.co) for v in below.data.vertices]) * flip
    top, step = 0.14, 0.02
    ring = co[(np.abs(-flat[:, 1] - top) < 0.03) & (np.abs(flat[:, 0]) < 0.1)]
    y, z = float(np.percentile(ring[:, 1], 20)), float(ring[:, 2].mean())
    prof = [(y, z)]
    for _ in range(int(1.0 / step)):
        near = alb[(np.abs(alb[:, 0]) < (0.17 if side < 0 else 0.24)) & (np.abs(alb[:, 2] - (z - step)) < 0.03)]
        want = float((near[:, 1] - near[:, 0] ** 2).min()) - 0.014       # clear of the alb across its whole bend
        y1 = min(y + 0.0004, want)                 # it bridges every hollow, and falls all but plumb from the belly
        y1 = max(y1, y - step * 0.75)
        z -= math.sqrt(step * step - (y1 - y) ** 2)
        y = y1
        prof.append((y, z))
    prof = np.array(prof)
    k = np.ones(9) / 9
    prof[:, 0] = np.convolve(np.pad(prof[:, 0], 4, mode="edge"), k, mode="valid") - 0.003
    arc = top + np.arange(len(prof)) * step
    for v, (px, my) in zip(ob.data.vertices, flat):
        t = (-my - top) / (0.2 if side < 0 else 0.36)
        if t <= 0:
            continue
        w = min(1.0, t)
        w = w * w * (3 - 2 * w)
        to = Vector((px * 0.985, -side * (float(np.interp(-my, arc, prof[:, 0])) + 1.0 * px * px), float(np.interp(-my, arc, prof[:, 1]))))
        v.co = v.co.lerp(to, w)
    ob.data.update()


def maniple(rig, sleeve):
    """The band over the left forearm, of the chasuble's silk: equal falls, spade-shaped ends (F69)."""
    import numpy as np
    length, half, spade = 1.0, 0.045, 0.078
    w, h = 384, 2048
    size = (0.18, length)
    X, Y = np.meshgrid(((np.arange(w) + 0.5) / w - 0.5) * size[0], (0.5 - (np.arange(h) + 0.5) / h) * size[1])
    rgb = np.empty((h, w, 3))
    rgb[:] = np.array((0.90, 0.86, 0.75)) * np.array((0.985, 0.94, 0.82))
    n = Needle(rgb, size)

    def wide(y):
        t = np.clip((abs(y) - length / 2 + 0.17) / 0.14, 0, 1)
        return half + (spade - half) * t * t * (3 - 2 * t)
    for sg in (-1, 1):
        n.line([(sg * (wide(y) - 0.006), y) for y in np.linspace(-length / 2, length / 2, 90)], 0.0055, NEO_GOLD)
        e = sg * length / 2
        for q, r in ((0.012, 0.012), (0.024, 0.002)):
            n.line([(-spade, e - sg * q), (spade, e - sg * q)], r, NEO_GOLD)
        n.line([(0, e - sg * 0.045), (0, e - sg * 0.125)], 0.006, NEO_GOLD)
        n.line([(-0.036, e - sg * 0.085), (0.036, e - sg * 0.085)], 0.006, NEO_GOLD)
        for y in (0.255, 0.16):
            for ang in (0.5, 2.6, 3.7, 5.7):
                n.leaf(0, sg * y, ang, 0.036, 0.008, LEAF if ang < 3 else LEAF2)
            n.rose(0, sg * y, 0.019, ROSE if y > 0.2 else BLUSH, y * 20)
    GOLDEN["maniple"] = n.gold.astype(float)
    mat = fabric("maniple", paint("maniple", w, h, rgb * weave(X, Y, np.random.default_rng(6), depth=0.02, grain=0.02)[..., None]), 0.46, 0.12, thread=(0.006, 0.006), bump=0.28, size=size)
    E, W = ARMS["L"]
    ax = (W - E).normalized()
    M = E + (W - E) * 0.6
    pts = np.array([tuple(v.co) for v in sleeve.data.vertices]) - np.array(M)
    t = pts @ np.array(ax)
    rad = np.linalg.norm(pts - t[:, None] * np.array(ax), axis=1)
    along = Vector((ax.x, ax.y, 0)).normalized()       # its width lies along the arm, seen from above
    out = Vector((-along.y, along.x, 0))
    if out.x < 0:
        out = -out
    slope = ax.z / math.hypot(ax.x, ax.y)
    near = pts[(np.abs(t) < 0.05) & (rad < 0.12)]
    top = float(np.percentile(near[:, 2], 97)) + 0.006      # it rests on the sleeve
    outer = near @ np.array(out)
    mid, r = float(np.percentile(outer, 97) + np.percentile(outer, 3)) / 2, float(np.percentile(outer, 97) - np.percentile(outer, 3)) / 2 + 0.006
    rows, cols = 96, 8
    P = []
    for j in range(rows + 1):
        q = (j / rows - 0.5) * length
        arch = r * math.pi / 2
        a = min(abs(q), arch) / r
        sg = 1 if q > 0 else -1
        fall = max(0.0, abs(q) - arch)
        side = r * math.sin(a) + 0.012 * min(1, fall / 0.3)
        for i in range(cols + 1):
            u = (i / cols * 2 - 1) * wide(q)
            tilt = slope * u * max(0.0, 1 - fall / 0.12)        # over the arm it follows the arm's slope, below it hangs level
            P.append(M + along * u + out * (mid + sg * side) + Vector((0, 0, top - r * (1 - math.cos(a)) - fall + tilt)))
    m, N = cols + 1, len(P)
    me = bpy.data.meshes.new("maniple")
    nrm = []
    for j in range(rows + 1):
        A, B = P[max(j - 1, 0) * m + 4], P[min(j + 1, rows) * m + 4]
        nrm += [(B - A).cross(along).normalized() * 0.0012] * m
    if nrm[(rows // 2) * m].z < 0:
        nrm = [-q for q in nrm]
    verts = [tuple(a + b) for a, b in zip(P, nrm)] + [tuple(a - b) for a, b in zip(P, nrm)]
    faces = []
    for j in range(rows):
        for i in range(cols):
            a = j * m + i
            faces += [(a, a + 1, a + m + 1, a + m), (a + N, a + m + N, a + m + 1 + N, a + 1 + N)]
    rim = list(range(m)) + [j * m + cols for j in range(1, rows + 1)] + [rows * m + i for i in range(cols - 1, -1, -1)] + [j * m for j in range(rows - 1, 0, -1)]
    faces += [(b, a, a + N, b + N) for a, b in zip(rim, rim[1:] + rim[:1])]
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        poly.use_smooth = True
        for li, vi in zip(poly.loop_indices, poly.vertices):
            k = vi % N
            q = (k // m / rows - 0.5) * length
            uv.data[li].uv = (0.5 + ((k % m) / cols * 2 - 1) * wide(q) / size[0], k // m / rows)
    me.materials.append(mat)
    me.validate()
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("maniple", me))


def neck_bands(rig, gown):
    """The white linen band at the minister's neck: a close collar and two square-ended halves lying on his chest (F55)."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
    n, z = bone_head(rig, "neck01"), bone_head(rig, "upperarm01.L").z
    y = n.y - 0.012
    w, h = 256, 512
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    rgb = np.empty((h, w, 3))
    rgb[:] = (0.9, 0.89, 0.85)
    hem = np.minimum(np.minimum(u, 1 - u) * 0.065, v * 0.15)
    rgb[np.abs(hem - 0.007) < 0.0007] *= 0.86
    linen = fabric("bands", paint("bands", w, h, rgb * weave(u * 0.065, v * 0.15, np.random.default_rng(4), period=0.002, depth=0.02, grain=0.015)[..., None]),
                   0.8, thread=(0.004, 0.004), bump=0.3, size=(0.065, 0.15))
    lofted("collar", [((0, y, z + 0.085), X, Y, 0.088, 0.084), ((0, y, z + 0.1), X, Y, 0.078, 0.075),
                      ((0, y - 0.001, z + 0.118), X, Y, 0.071, 0.071), ((0, y - 0.002, z + 0.129), X, Y, 0.069, 0.07)], 48,
           plain("collar", (0.8, 0.79, 0.74), 0.8), open_ends=True)
    tree = BVHTree.FromPolygons([tuple(q.co) for q in gown.data.vertices], [tuple(q.vertices) for q in gown.data.polygons])
    top, length, cols, rows = z + 0.116, 0.165, 8, 22
    for side in (-1, 1):
        P = np.zeros((rows + 1, cols + 1, 3))
        for j in range(rows + 1):
            t = j / rows
            for i in range(cols + 1):
                x = side * (0.002 + 0.004 * t + (0.048 + 0.02 * t) * i / cols)
                zz = top - length * t - 0.006 * (i / cols) * (1 - t)
                hit = tree.ray_cast(Vector((x, -1, zz)), Vector((0, 1, 0)))[0]
                ring = y - 0.073 * math.sqrt(max(0.0, 1 - (x / 0.073) ** 2)) - 0.003
                P[j, i] = (x, min(ring if j < 2 or hit is None else hit.y - 0.007, ring + 0.2), zz)
        for _ in range(3):                    # starched: it bridges the hollows of the gown under it
            yy = P[:, :, 1]
            for j in range(1, rows):
                yy[j] = np.minimum(yy[j], (yy[j - 1] + yy[j + 1]) / 2)
            yy[:, 1:-1] = np.minimum(yy[:, 1:-1], (yy[:, :-2] + yy[:, 2:]) / 2)
        for j in range(rows - 1, -1, -1):     # and never folds back under itself
            P[j, :, 1] = np.maximum(P[j, :, 1], P[j + 1, :, 1] - 0.001)
        verts = [tuple(map(float, q)) for q in P.reshape(-1, 3)] + [tuple(map(float, q + np.array([0, 0.0016, 0]))) for q in P.reshape(-1, 3)]
        N, m = (rows + 1) * (cols + 1), cols + 1
        faces = []
        for j in range(rows):
            for i in range(cols):
                a = j * m + i
                quad = (a, a + 1, a + m + 1, a + m)
                faces += [quad if side < 0 else quad[::-1], tuple(q + N for q in (quad[::-1] if side < 0 else quad))]
        rim = [i for i in range(m)] + [j * m + cols for j in range(1, rows + 1)] + [rows * m + i for i in range(cols - 1, -1, -1)] + [j * m for j in range(rows - 1, 0, -1)]
        faces += [(a, b, b + N, a + N) for a, b in zip(rim, rim[1:] + rim[:1])]
        me = bpy.data.meshes.new("band")
        me.from_pydata(verts, [], faces)
        uv = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices):
                k = vi % N
                uv.data[li].uv = ((k % m) / cols, 1 - (k // m) / rows)
        for poly in me.polygons[:2 * rows * cols]:
            poly.use_smooth = True
        me.materials.append(linen)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("band_" + ("R" if side < 0 else "L"), me))


def slub(rng, shape, axis, runs=60):
    """Uneven hand-spun threads: long streaks along one axis."""
    import numpy as np
    n = rng.standard_normal(shape)
    c = np.cumsum(n, axis=axis)
    r = (np.roll(c, -runs, axis=axis) - c) / math.sqrt(runs)
    return np.clip(r, -2, 2)


def modern_textures(size=(1.6, 2.6)):
    """A plain, ample chasuble of green wool, its only ornament a cross of woven bands (F58 to F62);
    the stole hangs below it on the alb (F60)."""
    import numpy as np

    def stole_ends(rgb, X, Z, front):
        m = front & (np.abs(np.abs(X) - 0.085) < 0.04) & (Z > 0.2) & (Z < 1.36)
        rgb[m] = GREEN
        q = np.abs(np.abs(X) - 0.085)
        rgb[m & (Z > 0.25) & (Z < 0.262)] = OCHRE
        rgb[m & (Z > 0.275) & (Z < 0.3)] = CREAM
        rgb[m & (Z > 0.313) & (Z < 0.325)] = OCHRE
        rgb[front & (q < 0.04) & (Z > 0.172) & (Z <= 0.2) & ((X * 300).astype(int) % 2 == 0)] = CREAM

    GREEN, CREAM, OCHRE, RUST = S((0.075, 0.13, 0.05)), S((0.62, 0.56, 0.42)), S((0.42, 0.27, 0.07)), S((0.3, 0.075, 0.035))
    PX, PY, rgb, rng, dims = canvas(size, 3, GREEN)
    for bar in ([(0.0, 0.0115, OCHRE), (0.031, 0.008, CREAM), (0.055, 0.0045, OCHRE)],):
        for c, half, colour in bar:
            rgb[(np.abs(np.abs(PX) - c) < half) & (np.abs(PY) > 0.1)] = colour
            for y0 in (-0.36, 0.33):
                rgb[(np.abs(np.abs(PY - y0) - c) < half) & (np.abs(PX) < 0.3)] = colour
    for y0 in (-0.36, 0.33):                      # where the bands cross, one plain field
        d = np.maximum(np.abs(PX), np.abs(PY - y0))
        for half, colour in ((0.0645, GREEN), (0.059, RUST), (0.021, CREAM), (0.0125, RUST)):
            rgb[d < half] = colour
    rgb *= (1 + 0.045 * slub(rng, PX.shape, 1) + 0.03 * slub(rng, PX.shape, 0))[..., None]
    cha = finish("chasuble", rgb, PX, PY, rng, dims, grain=0.05)
    return {"alb": alb_material([stole_ends]),
            "chasuble": fabric("chasuble", cha, 0.92, 0.1, thread=(0.012, 0.012), bump=0.8, size=size)}


def glasses(parts, base):
    """Plain dark spectacles of the 1960s: heavy along the brow, thin below, with straight side pieces."""
    import numpy as np
    E = np.array([tuple(v.co) for v in parts["Eyes"].data.vertices])
    skin = np.array([tuple(v.co) for v in base.data.vertices])
    front = float(E[:, 1].min()) - 0.012
    mat = plain("glasses", (0.028, 0.02, 0.016), 0.28)
    out = []

    def tube(name, pts, radii, segs=8):
        rings = []
        for i, c in enumerate(pts):
            d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
            u = d.cross(Vector((0, 1, 0)))
            u = (u if u.length > 0.2 else d.cross(Vector((0, 0, 1)))).normalized()
            rings.append((c, u, d.cross(u).normalized(), radii[i][0], radii[i][1]))
        out.append(lofted(name, rings, segs, mat))
    centres = {}
    for sgn in (1, -1):
        e = E[E[:, 0] * sgn > 0]
        cx, cz = float(e[:, 0].mean()), float(e[:, 2].mean()) - 0.001
        centres[sgn] = (cx, cz)
        loop, rad = [], []
        for k in range(49):
            a = 2 * math.pi * k / 48
            ca, sa = math.cos(a), math.sin(a)
            x = 0.0245 * math.copysign(abs(ca) ** 0.72, ca)
            zz = 0.0185 * math.copysign(abs(sa) ** 0.72, sa)
            loop.append((cx + x, front + 0.0035 * (abs(cx + x) / 0.055) ** 2, cz + zz))
            brow = max(0.0, sa) ** 0.7
            rad.append((0.0013 + 0.0014 * brow, 0.0013 + 0.0009 * brow))
        tube("glasses_rim", loop, rad)
        side = skin[(np.abs(skin[:, 2] - cz - 0.008) < 0.02) & (skin[:, 0] * sgn > 0)]
        wide = float((side[:, 0] * sgn).max())
        ear_y = float(side[side[:, 0] * sgn > wide - 0.012][:, 1].mean())
        x0 = cx * sgn + 0.0255
        arm, last = [(sgn * x0, front + 0.004, cz + 0.011)], x0
        for k in range(1, 7):                      # back along the temple, clear of the skin
            y = front + 0.004 + (ear_y - front - 0.004) * k / 6
            near = side[np.abs(side[:, 1] - y) < 0.012]
            last = max(last + 0.0005, float((near[:, 0] * sgn).max()) + 0.0025 if len(near) and k < 6 else last)
            arm.append((sgn * last, y, cz + 0.011))
        arm.append((sgn * last, ear_y + 0.014, cz + 0.002))
        tube("glasses_arm", arm, [(0.0022, 0.0014)] * len(arm))
    (ax, az), (bx, bz) = centres[1], centres[-1]
    xs = [ax - 0.0235, (ax - 0.0235) * 0.4, (bx + 0.0235) * 0.4, bx + 0.0235]
    tube("glasses_bridge", [(xs[0], front, az + 0.006), (xs[1], front - 0.001, az + 0.0095), (xs[2], front - 0.001, az + 0.0095), (xs[3], front, az + 0.006)], [(0.0018, 0.0016)] * 4)
    return out


NEO_FRONT = (lambda y: 0.27 if y < 0.08 else (0.27 - 0.095 * min(1, (y - 0.08) / 0.24) if y < 0.4
                                              else 0.175 + 0.105 * (lambda t: t * t * (3 - 2 * t))(min(1, (y - 0.4) / 0.42))), 0.98, 0.2)
NEO_BACK = (lambda y: 0.275 + 0.055 * min(1.0, y / 0.8), 1.05, 0.2)


class Needle:
    """Embroidery on a pattern canvas: every motif is drawn only in its own small window."""

    def __init__(self, rgb, size):
        import numpy as np
        self.np, self.rgb, self.size = np, rgb, size
        self.h, self.w = rgb.shape[:2]
        self.gold = np.zeros((self.h, self.w), bool)

    def window(self, cx, cy, r):
        np = self.np
        i0, i1 = (int(max(0, min(self.w, (x / self.size[0] + 0.5) * self.w))) for x in (cx - r, cx + r))
        j0, j1 = (int(max(0, min(self.h, (0.5 - y / self.size[1]) * self.h))) for y in (cy + r, cy - r))
        X, Y = np.meshgrid(((np.arange(i0, i1) + 0.5) / self.w - 0.5) * self.size[0] - cx,
                           (0.5 - (np.arange(j0, j1) + 0.5) / self.h) * self.size[1] - cy)
        return (slice(j0, j1), slice(i0, i1)), X, Y

    def put(self, at, m, colour, gold=False):
        view = self.rgb[at]
        view[m] = colour[m] if getattr(colour, "ndim", 1) == 3 else colour
        self.gold[at][m] = gold

    def line(self, pts, half, colour=GOLDC, gold=True):
        np = self.np
        for a, b in zip(pts, pts[1:]):
            c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            at, X, Y = self.window(*c, math.hypot(b[0] - a[0], b[1] - a[1]) / 2 + half * 1.5)
            d = dist_segment(X + c[0], Y + c[1], a, b)
            tw = 0.86 + 0.14 * np.sin((X - Y) * 2 * np.pi / 0.0032)
            self.put(at, d < half, np.array(colour) * tw[..., None], gold)

    def leaf(self, cx, cy, ang, L, w, colour, gold=False):
        """A leaf from its foot (cx, cy) along `ang`, satin stitch slanting off a vein."""
        np = self.np
        at, X, Y = self.window(cx, cy, L * 1.05)
        u, v = X * math.cos(ang) + Y * math.sin(ang), -X * math.sin(ang) + Y * math.cos(ang)
        t = np.clip(u / L, 0, 1)
        edge = w * np.sin(np.pi * t ** 0.8)
        m = (u > 0) & (u < L) & (np.abs(v) < edge)
        shade = 0.82 + 0.22 * (v > 0) + 0.1 * np.sin((u - np.abs(v)) * 2 * np.pi / 0.0036)
        self.put(at, m, np.array(colour) * shade[..., None], gold)
        self.put(at, m & (np.abs(v) < min(0.0009, w * 0.12)), tuple(0.6 * c for c in colour), gold)

    def rose(self, cx, cy, r, colour, turn=0.0):
        """A full rose: wound petals, light at their edges and deep between them."""
        np = self.np
        at, X, Y = self.window(cx, cy, r * 1.1)
        rad, a = np.hypot(X, Y) / r, np.arctan2(Y, X) + turn
        m = rad < 0.9 + 0.1 * np.abs(np.cos(a * 2.5))
        k = (rad * 3.1 + a / (2 * np.pi) + 0.12 * np.cos(a * 5)) % 1
        light = 0.62 + 0.5 * k ** 1.4
        c = np.array(colour) * light[..., None] + (np.clip(k - 0.6, 0, 1) * 0.35)[..., None]
        self.put(at, m, np.clip(c, 0, 1))
        self.put(at, m & (rad < 0.12), tuple(0.55 * q for q in colour))

    def star(self, cx, cy, r, colour, petals=5, turn=0.0, heart=(0.86, 0.7, 0.3)):
        np = self.np
        at, X, Y = self.window(cx, cy, r * 1.1)
        rad, a = np.hypot(X, Y) / r, np.arctan2(Y, X) + turn
        c = np.abs(np.cos(a * petals / 2))
        m = rad < 0.35 + 0.65 * c ** 0.7
        self.put(at, m, np.array(colour) * (0.7 + 0.4 * rad)[..., None])
        self.put(at, rad < 0.24, heart)


ROSE, BLUSH, BLUE, LEAF, LEAF2, NEO_GOLD = (0.80, 0.36, 0.36), (0.90, 0.62, 0.50), (0.38, 0.50, 0.70), (0.30, 0.44, 0.24), (0.46, 0.55, 0.28), (0.80, 0.62, 0.30)


def neoclassical_textures(size=(0.8, 2.2)):
    """Cream silk embroidered in gold and coloured silks (F66, F67): laurel, palmettes and roses, a pillar in front and
    a cross behind (F65), gold galloon along the edges; the alb with a deep lace hem and lace cuffs (F43)."""
    import numpy as np

    def openwork(rgb, m, s, t):          # s along the edge, t up from it; the black cassock shows through the holes
        rgb[m] = (0.93, 0.92, 0.88)
        net = (np.sin((s + t) * 2 * np.pi / 0.017) * np.sin((s - t) * 2 * np.pi / 0.017) > 0.12)
        q, r = (s % 0.16) - 0.08, t - 0.2
        a, rad = np.arctan2(q, r), np.hypot(q, r)
        flower = (rad < 0.05 * (0.62 + 0.38 * np.abs(np.cos(a * 4)))) & (rad > 0.009) & ~((np.abs(np.sin(a * 4)) < 0.1) & (rad > 0.02))
        q2, r2 = ((s + 0.08) % 0.16) - 0.08, t - 0.3
        spray = np.zeros(s.shape, bool)
        for k in (-2, -1, 0, 1, 2):
            c, sn = math.cos(k * 0.5), math.sin(k * 0.5)
            u, v = q2 * sn + (r2 + 0.035) * c, q2 * c - (r2 + 0.035) * sn
            spray |= (u > 0.006) & (u < 0.07) & (np.abs(v) < 0.0085 * np.sin(np.pi * np.clip(u / 0.07, 0, 1)))
        swag = np.abs(t - 0.115 - 0.022 * np.cos(s * 2 * np.pi / 0.16)) < 0.008
        beads = np.hypot((s % 0.02) - 0.01, t - 0.075) < 0.0065
        edge = (t < 0.018 + 0.012 * np.abs(np.cos(s * np.pi / 0.04))) | (np.abs(t - 0.056) < 0.004) | (np.abs(t - 0.092) < 0.004)
        solid = flower | spray | swag | beads | edge
        rgb[m & net & ~solid] = (0.58, 0.57, 0.55)
        rgb[m & (np.abs(t - 0.056) >= 0.004) & (t > 0.056) & (t < 0.092) & ~beads] = (0.68, 0.67, 0.65)

    def lace(rgb, X, Z, front):
        openwork(rgb, Z < 0.44, X, Z - 0.035)
        rgb[np.abs(Z - 0.44) < 0.005] *= 0.8

    def cuffs(rgb, X, Z, front):
        for E, W in ARMS.values():
            d = Vector((W.x - E.x, W.z - E.z))
            L = d.length
            d /= L
            t = L * 0.97 - ((X - E.x) * d.x + (Z - E.z) * d.y)
            m = (np.abs((X - E.x) * d.y - (Z - E.z) * d.x) < 0.085) & (t > -0.05) & (t < 0.15)
            openwork(rgb, m, (X - E.x) * d.y - (Z - E.z) * d.x, np.clip(t, 0, 1) * 1.6)

    def stole_ends(rgb, X, Z, front):           # crossed on the breast, its ends come out below the chasuble (F70)
        x = np.abs(X) - 0.115
        half = 0.043 + 0.03 * np.clip((0.44 - Z) / 0.14, 0, 1) ** 1.5
        m = front & (np.abs(x) < half) & (Z > 0.3) & (Z < 1.2)
        rgb[m] = (0.885, 0.81, 0.62)
        gold = m & ((half - np.abs(x) < 0.009) | (Z < 0.312) | (np.abs(Z - 0.325) < 0.003) | ((np.abs(x) < 0.006) & (np.abs(Z - 0.39) < 0.036)) | ((np.abs(Z - 0.39) < 0.006) & (np.abs(x) < 0.032)))
        rgb[gold] = NEO_GOLD
        rgb[front & (np.abs(x) < half) & (Z > 0.275) & (Z <= 0.3) & ((X * 320).astype(int) % 2 == 0)] = NEO_GOLD

    alb = fabric("alb", robe_texture("alb_lace", LINEN, [lace, cuffs, stole_ends], 1), 0.9, thread=(0.006, 0.006), bump=0.6)

    PX, PY, rgb, rng, dims = canvas(size, 3, (0.90, 0.86, 0.75))
    damask(rgb, PX, PY, gain=0.955, cell=(0.1, 0.14))
    n = Needle(rgb, size)

    def bouquet(y, down, s=1.0):
        """A rose with leaves, buds and two small blue flowers over a gold palmette; `down` points to the hem."""
        for k in range(-3, 4):
            n.leaf(0, y + down * 0.074 * s, -down * math.pi / 2 + k * 0.42, (0.05 - 0.005 * abs(k)) * s, 0.0068 * s, NEO_GOLD, True)
        n.star(0, y + down * 0.076 * s, 0.009 * s, NEO_GOLD, 6)
        for sg in (-1, 1):
            curl = [((0.036 + (0.026 - 0.0045 * t) * math.cos(t)) * sg * s, y + down * (0.078 + (0.021 - 0.0036 * t) * math.sin(t)) * s)
                    for t in (math.pi * 0.95 - k * 0.2 for k in range(26))]
            n.line(curl, 0.0024)
            n.line([(q[0], 2 * (y + down * 0.1 * s) - q[1]) for q in curl[:18]], 0.0018)
            n.star(*curl[0], 0.005 * s, NEO_GOLD, 6)
            for ang, L in ((0.35, 0.05), (1.0, 0.045), (-0.35, 0.046)):
                n.leaf(sg * 0.012, y, math.pi / 2 - sg * (math.pi / 2 - ang), L * s, 0.011 * s, LEAF if ang > 0 else LEAF2)
            n.star(sg * 0.043 * s, y + 0.03 * s, 0.0115 * s, BLUE, 5, sg)
            n.star(sg * 0.045 * s, y - 0.028 * s, 0.010 * s, BLUSH, 5, -sg)
        n.rose(0, y, 0.0285 * s, ROSE if s >= 1 else BLUSH, y * 9)

    def trail(sgn, y0, y1, half, inner):
        """A winding laurel stem with roses in its bends, between the pillar and the edge."""
        N = 60
        P = []
        for i in range(N + 1):
            y = y0 + (y1 - y0) * i / N
            lo, hi = inner + 0.012, half(abs(y)) - 0.03
            mid, amp = (lo + hi) / 2, max(0.0, min(0.028, (hi - lo) / 2 - 0.012))
            P.append((sgn * (mid + amp * math.sin(2 * math.pi * (y - y0) / 0.24)), y))
        n.line(P, 0.0019)
        step = max(1, int(round(0.02 / (abs(y1 - y0) / N))))
        for i in range(2, N - 1, step):
            (ax, ay), (bx, by) = P[i - 1], P[i + 1]
            a = math.atan2(by - ay, bx - ax)
            room = half(abs(P[i][1])) - inner > 0.1
            for sg in (-1, 1):
                n.leaf(P[i][0], P[i][1], a + sg * 0.75, 0.026 if room else 0.02, 0.0052, NEO_GOLD if (i // step) % 3 else LEAF, bool((i // step) % 3))
        y, k = y0 + (y1 - y0) / abs(y1 - y0) * 0.06, 0
        while min(y0, y1) + 0.04 < y < max(y0, y1) - 0.03:
            i = int(round((y - y0) / (y1 - y0) * N))
            wide = half(abs(y)) - inner
            r = 0.0165 if wide < 0.12 else 0.023
            for ang in (0.6, 2.4, 4.3):
                n.leaf(P[i][0], P[i][1], ang + k, r * 1.9, r * 0.45, LEAF2 if k % 2 else LEAF)
            n.rose(P[i][0], P[i][1], r, (ROSE, BLUSH)[k % 2], k)
            y += (y1 - y0) / abs(y1 - y0) * 0.12
            k += 1

    def braid(a, b, w=0.0085):
        n.line([a, b], w)
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for i in range(int(L / 0.014)):
            c = (a[0] + dx * (i + 0.5) * 0.014, a[1] + dy * (i + 0.5) * 0.014)
            n.star(*c, w * 0.62, (0.55, 0.38, 0.15), 4, math.atan2(dy, dx), heart=NEO_GOLD)

    pillar = 0.078
    cloth = (np.abs(PX) < pillar) | ((np.abs(PY - 0.25 - pillar) < pillar) & (np.abs(PX) < 0.33))      # the orphreys' own ground
    rgb[cloth] = rgb[cloth] * np.array((0.985, 0.94, 0.82))
    # in front: the pillar with its bouquets, a trail on either side
    for y in (-0.2, -0.395, -0.59, -0.785):
        bouquet(y, -1)
    for sg in (-1, 1):
        trail(sg, -0.12, -0.9, NEO_FRONT[0], pillar)
        braid((sg * pillar, -0.05), (sg * pillar, -1.0))
    # behind: a cross, its arms level with the shoulder blades, a wreath with rays where they meet
    bar = (0.25, 0.25 + 2 * pillar)
    for y in (0.17, 0.52, 0.71, 0.89):
        bouquet(y, 1)
    mid = (bar[0] + bar[1]) / 2
    for sg in (-1, 1):
        trail(sg, bar[1] + 0.02, 0.98, NEO_BACK[0], pillar)
        trail(sg, 0.1, bar[0] - 0.01, NEO_BACK[0], pillar)
        braid((sg * pillar, 0.05), (sg * pillar, bar[0]))
        braid((sg * pillar, bar[1]), (sg * pillar, 1.08))
        for y in bar:
            braid((sg * pillar, y), (sg * 0.33, y))
        for k, x in enumerate((0.15, 0.235)):
            for ang in range(6):
                n.leaf(sg * x, mid, ang * math.pi / 3 + 0.3, 0.046, 0.0095, LEAF if ang % 2 else NEO_GOLD, not ang % 2)
            n.rose(sg * x, mid, 0.022, (BLUSH, ROSE)[k], k)
    for k in range(32):
        a = k * math.pi / 16
        r = 0.074 if k % 2 else 0.062
        n.line([(0.03 * math.cos(a), mid + 0.03 * math.sin(a)), (r * math.cos(a), mid + r * math.sin(a))], 0.0017)
    for k in range(22):
        a = k * 2 * math.pi / 22
        n.leaf(0.036 * math.cos(a), mid + 0.036 * math.sin(a), a + math.pi / 2 + (0.45 if k % 2 else -0.45), 0.018, 0.0045, LEAF if k % 2 else LEAF2)
    at, X, Y = n.window(0, mid, 0.036)
    n.put(at, np.hypot(X, Y) < 0.03, (0.9, 0.86, 0.76))
    n.line([(0, mid - 0.021), (0, mid + 0.021)], 0.0035)
    n.line([(-0.014, mid - 0.007), (0.014, mid - 0.007)], 0.0035)
    # the galloon along the edge
    outline = panel_outline(NEO_FRONT, NEO_BACK)
    ring = []
    for k in range(361):
        a = 2 * math.pi * k / 360
        r = outline(math.cos(a), math.sin(a)) - 0.012
        ring.append((r * math.cos(a), -r * math.sin(a)))
    n.line(ring, 0.0125, NEO_GOLD)
    run = 0.0
    for a, b in zip(ring, ring[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        while run < L:
            c = (a[0] + (b[0] - a[0]) * run / L, a[1] + (b[1] - a[1]) * run / L)
            n.star(*c, 0.0075, (0.56, 0.39, 0.16), 4, math.atan2(b[1] - a[1], b[0] - a[0]), heart=(0.93, 0.8, 0.5))
            run += 0.019
        run -= L
    cha = finish("chasuble", rgb, PX, PY, rng, dims, grain=0.02, gold=n.gold)
    return {"alb": alb, "chasuble": fabric("chasuble", cha, 0.46, 0.12, thread=(0.006, 0.006), bump=0.28, size=size)}


TEXTURES = {"russian_orthodox": russian_orthodox_textures, "gothic": gothic_textures, "early_christian": early_christian_textures, "pre_romanesque": pre_romanesque_textures,
            "romanesque": romanesque_textures, "byzantine": byzantine_textures, "renaissance": renaissance_textures,
            "baroque": baroque_textures, "protestant": protestant_textures, "modern": modern_textures,
            "neoclassical": neoclassical_textures}


def settle(ob, frames):
    """Runs the cloth of one garment from frame 1 and keeps the result as plain geometry (a collider next)."""
    scene = bpy.context.scene
    for f in range(1, frames + 1):
        scene.frame_set(f)
    freeze(ob)
    strain_report(ob)
    ob.modifiers.new("collision", "COLLISION")
    ob.collision.thickness_outer = 0.005
    ob.collision.cloth_friction = 8
    print("settled", ob.name, len(ob.data.vertices), "verts", flush=True)


def dress(base, rig, spec, period, frames=36):
    """Garments are built round the posed body and draped one layer at a time, each on the layers below.
    (Draping while the arms move into the pose was tried on 2026-12-06: the cloth tore against the moving
    collider and the run took 18 minutes instead of 80 seconds.)"""
    import bmesh
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, frames
    scene.frame_set(1)
    pose(rig, spec["pose"])
    bpy.context.view_layer.update()
    pts, arm = body_points(base)
    # a still, lighter copy of the posed body to collide with
    dg = bpy.context.evaluated_depsgraph_get()
    col = bpy.data.objects.new("collider", bpy.data.meshes.new_from_object(base.evaluated_get(dg)))
    col.matrix_world = base.matrix_world
    scene.collection.objects.link(col)
    dec = col.modifiers.new("decimate", "DECIMATE")
    dec.ratio = 0.3
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3)
    floor = bpy.data.objects.new("floor", bpy.data.meshes.new("floor"))
    bm.to_mesh(floor.data)
    bm.free()
    scene.collection.objects.link(floor)
    if spec.get("crozier"):
        crozier(rig, spec["crozier"])
    shoes = [o for o in bpy.data.objects if o.type == "MESH" and "shoes" in o.name]
    for ob in [col, floor] + shoes:      # not the staff: the falling cloth catches on it and hangs from it
        ob.modifiers.new("collision", "COLLISION")
        ob.collision.thickness_outer = 0.006
        ob.collision.thickness_inner = 0.03
        ob.collision.cloth_friction = 12
    ARMS.update({s: (bone_head(rig, f"lowerarm01.{s}"), bone_head(rig, f"wrist.{s}")) for s in ("L", "R")})
    mats = TEXTURES[period]()
    out, below, bands = [], None, []
    for g in spec["garments"]:
        if g["kind"] == "robe":
            ob = robe(g["name"], rig, pts, arm, **g["shape"])
            n = frames
        else:
            ob = chasuble(g["name"], rig, on=below, **g["shape"])
            n = frames + g.get("extra", 54)
        ob.data.materials.append(mats[g["name"]])
        add_cloth(ob, n, rest_key="rest" if g["kind"] == "chasuble" else None, **g.get("cloth", {}))
        settle(ob, n)
        if g.get("yoke"):
            raise_yoke(ob, rig)
        if g.get("board"):
            stiff_panel(ob, below, -1)
            stiff_panel(ob, below, 1)
        if g.get("opening"):
            open_front(ob, *g["opening"])
        if spec.get("wrist_bands") and g["name"] == "alb":
            bands = wrist_bands(rig, ob)
            for band in bands:                      # the cloak falls over them
                band.modifiers.new("collision", "COLLISION")
                band.collision.thickness_outer = 0.008
        out.append(ob)
        below = ob
    bpy.data.objects.remove(col)
    bpy.data.objects.remove(floor)
    for ob in shoes + bands:
        for m in [m for m in ob.modifiers if m.type == "COLLISION"]:
            ob.modifiers.remove(m)
    return out


# ---------------------------------------------------------------- headgear

def world_points(obs, zmin):
    import numpy as np
    return np.array([tuple(o.matrix_world @ v.co) for o in obs for v in o.data.vertices if (o.matrix_world @ v.co).z > zmin])


def mitre(head_obs, height=0.2, low=0.06):
    """A Gothic mitre: two pointed shields, front and back, rising from a band that fits the head and hair."""
    import bmesh
    import numpy as np
    pts = world_points(head_obs, 1.5)
    z0 = pts[:, 2].max() - 0.085
    sl = pts[(pts[:, 2] > z0 - 0.01) & (pts[:, 2] < z0 + 0.04)]
    cx, cy = (sl[:, 0].max() + sl[:, 0].min()) / 2, (sl[:, 1].max() + sl[:, 1].min()) / 2
    rx, ry = (sl[:, 0].max() - sl[:, 0].min()) / 2 + 0.006, (sl[:, 1].max() - sl[:, 1].min()) / 2 + 0.006
    segs, rows = 72, 10
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    grid, uvs = [], {}
    for i in range(rows + 1):
        t = i / rows
        row = []
        for j in range(segs):
            a = 2 * math.pi * j / segs
            ca, sa = math.cos(a), math.sin(a)
            h = low + (height - low) * (1 - abs(ca)) ** 0.85
            v = bm.verts.new((cx + rx * ca * (1 + 0.1 * t), cy + ry * sa * (1 - 0.35 * t * abs(sa)), z0 + t * h))
            uvs[v] = (j / segs, t * h / height)
            row.append(v)
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((a[j], a[k], b[k], b[j]))
    top = grid[-1]
    # the lining between the two shields
    for j in range(1, segs // 2 - 1):
        bm.faces.new((top[j], top[segs - j], top[segs - j - 1], top[j + 1]))
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = uvs[l.vert]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("mitre")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("mitre", me)
    bpy.context.scene.collection.objects.link(ob)
    # white silk, a gold band round the head (circulus) and one up each shield (titulus)
    w, h = 1024, 256
    rng = np.random.default_rng(5)
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    rgb = np.empty((h, w, 3))
    rgb[:] = (0.9, 0.88, 0.82)
    gold = (v * height < 0.032) | (np.abs(np.abs(u - 0.5) - 0.25) < 0.022)
    rgb[gold] = GOLDC
    rgb *= (1 + 0.04 * rng.standard_normal(u.shape))[..., None]
    ob.data.materials.append(fabric("mitre", paint("mitre", w, h, rgb), 0.5, 0.3))
    return ob


def lofted(name, rings, segs, material, open_ends=False):
    import bmesh
    bm = bmesh.new()
    loft(bm, rings, segs)
    if open_ends:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def plain(name, colour, roughness=0.6, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*colour, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    mat.use_backface_culling = False
    return mat


def amice(rig):
    """The amice as it shows: linen close round the neck, widening onto the shoulders. The chasuble is
    draped onto it, so its neckline rests on the linen."""
    X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
    n = bone_head(rig, "neck01")
    z = bone_head(rig, "upperarm01.L").z
    y = n.y - 0.012
    rings = [((0, y, z + 0.08), X, Y, 0.1, 0.092), ((0, y, z + 0.1), X, Y, 0.082, 0.078),
             ((0, y, z + 0.118), X, Y, 0.071, 0.07), ((0, y, z + 0.126), X, Y, 0.069, 0.069)]
    return lofted("amice", rings, 48, plain("amice", (0.86, 0.83, 0.76), 0.9), open_ends=True)


def crozier(rig, hand="L", top=1.78):
    """A staff with a spiral crook, standing just beyond the hand that holds it."""
    # through the closed hand: between the knuckles and the fingertips
    mw = rig.matrix_world
    g = Vector((0, 0, 0))
    for k in (2, 3, 4, 5):
        g += (mw @ rig.pose.bones[f"finger{k}-1.{hand}"].head + mw @ rig.pose.bones[f"finger{k}-3.{hand}"].tail) / 8
    gold = plain("crozier", (0.83, 0.62, 0.25), 0.35, 1.0)
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    rings = [((g.x, g.y, z), X, Y, r, r) for z, r in ((0.0, 0.011), (0.02, 0.014), (top - 0.07, 0.013), (top - 0.06, 0.024),
                                                     (top - 0.035, 0.024), (top - 0.025, 0.013), (top, 0.012))]
    turns = 1.55 * math.pi
    for i in range(1, 37):
        a = turns * i / 36
        rho = 0.085 * (1 - 0.45 * a / turns)
        rho0 = 0.085
        c = Vector((g.x, g.y - rho0, top)) + Vector((0, rho * math.cos(a), rho * math.sin(a)))
        t = Vector((0, -math.sin(a), math.cos(a)))
        rings.append((tuple(c), X, t.cross(X).normalized(), 0.012 * (1 - 0.4 * i / 36), 0.012 * (1 - 0.4 * i / 36)))
    return lofted("crozier", rings, 12, gold)


def tonsure(hair, base, radius=0.062):
    """Shaves the crown: the hair's faces round the top of the head go, the scalp shows."""
    import bmesh
    top = max(base.data.vertices, key=lambda v: v.co.z).co
    c = Vector((0, top.y + 0.035, top.z))
    bm = bmesh.new()
    bm.from_mesh(hair.data)
    gone = [f for f in bm.faces if (Vector((f.calc_center_median().x, f.calc_center_median().y, 0)) - Vector((c.x, c.y, 0))).length < radius
            and f.calc_center_median().z > c.z - 0.06]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(hair.data)
    bm.free()


def shorten(hair, chin, length):
    """Long hair cut to end `length` below the chin: what hangs below the mouth is drawn up, so that the strands keep
    their thin ends, and the ends turn in a little to the neck."""
    low, top = min(v.co.z for v in hair.data.vertices), chin + 0.05
    level = [v.co.y for v in hair.data.vertices if top <= v.co.z < top + 0.02]
    back = max(level) - 0.012
    wide = max(abs(v.co.x) for v in hair.data.vertices if top <= v.co.z < top + 0.02) - 0.006
    for v in hair.data.vertices:
        if v.co.z < top:
            v.co.y = min(v.co.y, back + 0.12 * (v.co.y - back))      # it no longer lies out over the back
            if abs(v.co.x) > wide:
                v.co.x = math.copysign(wide + 0.12 * (abs(v.co.x) - wide), v.co.x)
            t = (top - v.co.z) / (top - low)
            v.co.z = top - t * (0.05 + length)
            v.co.x *= 1 - 0.1 * t * t
            # the locks end at different heights, not along one cut line
            a = math.atan2(v.co.x, v.co.y)
            v.co.z += t * t * 0.022 * (0.6 * math.sin(9 * a + 0.7) + 0.4 * math.sin(23 * a + 2.1))


def beard_shell(base, vmask, inside, hair, length, uv, mz, my, chin, ear_y):
    """The beard itself, made as MakeHuman makes hair: one smooth solid shape wearing the hair's own
    strand texture (a patch `uv` of it where the strands are dense and opaque), so beard and hair are of
    one kind and one colour. The lower face's own faces are lifted off the skin: nothing at the edge of
    the mask (the beard grows out of the cheek), thick on the chin and the upper lip, and drawn down and
    a little forward below the chin by `length`."""
    import numpy as np
    me = base.data
    polys = [list(pl.vertices) for pl in me.polygons if max(vmask[i] for i in pl.vertices) > 0]
    used = sorted({i for pl in polys for i in pl})
    index = {v: k for k, v in enumerate(used)}
    polys = [[index[i] for i in pl] for pl in polys]
    P = np.array([me.vertices[i].co[:] for i in used])
    Nn = np.array([me.vertices[i].normal[:] for i in used])
    count = {}
    for pl in polys:
        for a, b in zip(pl, pl[1:] + pl[:1]):
            count[(min(a, b), max(a, b))] = count.get((min(a, b), max(a, b)), 0) + 1
    near = [set() for _ in used]
    for a, b in count:
        near[a].add(b)
        near[b].add(a)
    ring = np.full(len(used), 99)
    for (a, b), c in count.items():
        if c == 1:
            ring[a] = ring[b] = 0
    # The outline is the mask's own curve, not the mesh's stair of faces: a vertex outside the mask
    # slides along its edges to where they cross the curve.
    loose = []
    for k, i in enumerate(used):
        if vmask[i] > 0:
            continue
        ring[k] = 0
        hits = []
        for j in near[k]:
            if vmask[used[j]] > 0:
                a, b = P[j].copy(), P[k].copy()
                for _ in range(12):
                    c = (a + b) / 2
                    a, b = (c, b) if inside(c) else (a, c)
                hits.append((a + b) / 2)
        if hits:
            P[k] = np.mean(hits, axis=0)
        else:
            loose.append(k)
    for k in loose:                    # across a face's diagonal from the mask: follows its neighbours on the curve
        on = [P[j] for j in near[k] if j not in loose]
        if on:
            P[k] = np.mean(on, axis=0)
    for r in range(1, 6):                                  # rings of vertices in from the edge
        for k in np.where(ring == 99)[0]:
            if any(ring[j] == r - 1 for j in near[k]):
                ring[k] = r
    m = np.clip(ring / 3.0, 0, 1)
    m = m * m * (3 - 2 * m)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    te = np.clip((y - my) / (ear_y - my), 0, 1)
    lip = (z > mz + 0.004) & (np.abs(x) < 0.05) & (te < 0.4)
    w = np.clip((mz + 0.03 - z) / (mz + 0.03 - chin.z), 0, 1)
    w = w * w * (3 - 2 * w) * (1 - 0.6 * te)
    m = np.where(lip, np.clip(ring, 0, 1) * 1.0, m)        # the moustache is full from its first ring: the strip is narrow
    thick = np.where(lip, 0.014, 0.006 + 0.01 * w)
    drop = np.where(lip, 0.011, length * w)
    Q = P + Nn * (thick * m + 0.0006)[:, None] + np.array([0, -0.22, -1.0]) * (drop * m * m)[:, None]
    for _ in range(3):                                     # the lifted shape, smoothed; its edge stays on the skin
        avg = np.array([Q[list(near[k])].mean(axis=0) if near[k] else Q[k] for k in range(len(used))])
        Q = np.where((ring > 0)[:, None], 0.5 * Q + 0.5 * avg, Q)
    mesh = bpy.data.meshes.new("beard")
    mesh.from_pydata([tuple(map(float, q)) for q in Q], [], polys)
    u0, v0, u1, v1 = uv
    ang = np.arctan2(x, -(y - (ear_y + 0.02))) / 3.0 + 0.5
    top, low = Q[:, 2].max(), Q[:, 2].min()
    layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        poly.use_smooth = True
        for li, vi in zip(poly.loop_indices, poly.vertices):
            layer.data[li].uv = (u0 + (u1 - u0) * float(np.clip(ang[vi], 0, 1)), v1 - (v1 - v0) * float((top - Q[vi, 2]) / (top - low)))
    mesh.materials.append(hair.material_slots[0].material)
    ob = bpy.data.objects.new("beard", mesh)
    bpy.context.scene.collection.objects.link(ob)
    fringe(Q, polys, mesh, dict(mz=mz, my=my, chin=chin, ear_y=ear_y, length=length, uv=uv))
    print("beard shell", len(used), "verts", len(polys), "faces, z", round(float(low), 3), round(float(top), 3), flush=True)
    return ob



def fringe(Q, polys, shell, d, count=2600):
    """Tapered locks standing a little off the beard's solid shape, in the same hair texture and with the shape's own
    normals, so that beard, fringe and hair are lit alike and only the outline and the surface break up into hair."""
    import numpy as np
    rng = np.random.default_rng(7)
    tris = np.array([(pl[0], pl[k], pl[k + 1]) for pl in polys for k in range(1, len(pl) - 1)])
    A, B, C = Q[tris[:, 0]], Q[tris[:, 1]], Q[tris[:, 2]]
    nor = np.cross(B - A, C - A)
    area = np.linalg.norm(nor, axis=1) + 1e-12
    nor = nor / area[:, None]
    vn = np.array([v.normal[:] for v in shell.vertices])
    pick = rng.choice(len(tris), count, p=area / area.sum())
    a, b = rng.random((2, count))
    flip = a + b > 1
    a[flip], b[flip] = 1 - a[flip], 1 - b[flip]
    w = np.stack([1 - a - b, a, b], axis=1)
    P = (Q[tris[pick]] * w[..., None]).sum(axis=1)
    N = (vn[tris[pick]] * w[..., None]).sum(axis=1)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    te = np.clip((P[:, 1] - d["my"]) / (d["ear_y"] - d["my"]), 0, 1)
    lip = (P[:, 2] > d["mz"] + 0.002) & (np.abs(P[:, 0]) < 0.05) & (te < 0.4)
    keep = ~((te < 0.4) & (np.abs(P[:, 0]) < 0.034) & (np.abs(P[:, 2] - d["mz"] + 0.002) < 0.009))     # the lips stay free
    down = np.clip((d["mz"] + 0.03 - P[:, 2]) / (d["mz"] + 0.03 - d["chin"].z), 0, 1) * (1 - 0.6 * te)
    size = np.where(lip, 0.0085, 0.011 + 0.34 * d["length"] * down) * rng.uniform(0.65, 1.3, count)
    way = np.where(lip[:, None], np.stack([np.sign(P[:, 0]) * (0.5 + 16 * np.abs(P[:, 0])), np.full(count, -0.05), np.full(count, -0.5)], axis=1),
                   np.stack([P[:, 0] * 1.5, np.full(count, -0.15), np.full(count, -1.0)], axis=1))
    way = way + rng.normal(0, 0.16, (count, 3))
    way -= N * (way * N).sum(axis=1, keepdims=True)
    way /= np.linalg.norm(way, axis=1, keepdims=True) + 1e-9
    side = np.cross(way, N)
    lift, bend = rng.uniform(0.08, 0.3, count), rng.normal(0, 0.22, count)
    half = rng.uniform(0.0007, 0.0016, count)
    u0, v0, u1, v1 = d["uv"]
    uc = rng.uniform(u0 + 0.01, u1 - 0.01, count)
    verts, faces, uvs, normals = [], [], [], []
    for i in np.flatnonzero(keep):
        base = len(verts)
        for k, taper in ((0, 1.0), (0.4, 0.95), (0.75, 0.6), (1.0, 0.06)):
            c = P[i] - N[i] * 0.001 + size[i] * (way[i] * k + N[i] * lift[i] * (k - 0.75 * k * k) + side[i] * bend[i] * k * k)
            for sgn in (-1, 1):
                verts.append(tuple(map(float, c + side[i] * sgn * half[i] * taper)))
                uvs.append((float(uc[i] + sgn * 0.004), float(v1 - (v1 - v0) * k)))
                normals.append(tuple(map(float, N[i])))
        faces += [(base + 2 * k, base + 2 * k + 1, base + 2 * k + 3, base + 2 * k + 2) for k in range(3)]
    mesh = bpy.data.meshes.new("beard_fringe")
    mesh.from_pydata(verts, [], faces)
    layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        poly.use_smooth = True
        for li, vi in zip(poly.loop_indices, poly.vertices):
            layer.data[li].uv = uvs[vi]
    mesh.normals_split_custom_set_from_vertices(normals)
    mesh.materials.append(shell.materials[0])
    ob = bpy.data.objects.new("beard_fringe", mesh)
    bpy.context.scene.collection.objects.link(ob)


def beard(base, rig, hair, colour, uv, length=0.03, strength=0.5):
    """A full beard and moustache: a solid shape in the hair's texture (`beard_shell`) over an undercoat
    painted into the skin's colour image, which shades the skin where the beard thins out at its edge. For the undercoat the faces of the lower face
    (below a line from under the nose to the ears, round the lips, under the jaw) are rasterised into
    the skin's UV layout as a mask, the mask is blurred and streaked, and the hair colour is laid in.
    Painted alone the beard read as a tattoo, and as separate strand cards it did not match the hair (owner, 2026-12-06)."""
    import numpy as np
    lower, upper = bone_head(rig, "oris01"), bone_head(rig, "oris05")
    mz, my = (lower.z + upper.z) / 2, min(lower.y, upper.y)
    chin = bone_head(rig, "special04")
    # The beard ends in front of the ear (the sideburn): the ears are what stands furthest out at their height.
    band = [v.co for v in base.data.vertices if mz + 0.02 < v.co.z < mz + 0.12]
    wide = max(c.x for c in band)
    ear_y = min(c.y for c in band if c.x > wide - 0.012) - 0.006
    print("beard: mouth y", round(my, 3), "ear front y", round(ear_y, 3), "jaw bone y", round(bone_head(rig, "jaw").y, 3), flush=True)

    def inside(co):
        x, y, z = co
        if y > ear_y or z < chin.z - 0.055 or z > mz + 0.085:
            return False
        if (x / 0.027) ** 2 + ((z - mz) / 0.009) ** 2 < 1 and y < my + 0.035:      # the lips
            return False
        t = min(1.0, max(0.0, (y - my) / (ear_y - my)))                            # 0 at the mouth, 1 at the ear
        # The upper edge: the moustache from under the nose out past the corners of the mouth, then the
        # cheek line, which sags below the cheekbone and climbs steeply into the sideburn; a little uneven.
        k = min(1.0, max(0.0, (t - 0.2) / 0.8))
        top = upper.z + 0.013 - 0.014 * math.sin(math.pi * k) + (mz + 0.07 - upper.z - 0.013) * k ** 2.6
        top += 0.002 * math.sin(y * 700) + 0.0012 * math.sin(y * 1900 + x * 800)
        if z > top:
            return False
        return not (z < chin.z - 0.01 and y > my + 0.11)                           # not down the throat

    me = base.data
    vmask = np.array([1.0 if inside(v.co) else 0.0 for v in me.vertices])
    img = next(n.image for n in image_nodes(base) if n.image.colorspace_settings.name == "sRGB")
    W, H = img.size
    N = 1024
    mask = np.zeros((N, N), dtype=np.float32)
    uvs = me.uv_layers.active.data
    for poly in me.polygons:
        vi = list(poly.vertices)
        if not any(vmask[i] for i in vi):
            continue
        li = list(poly.loop_indices)
        for k in range(1, len(vi) - 1):
            tri = [0, k, k + 1]
            P = np.array([[uvs[li[t]].uv.x * N, uvs[li[t]].uv.y * N] for t in tri])
            m = [vmask[vi[t]] for t in tri]
            x0, y0 = np.floor(P.min(axis=0)).astype(int)
            x1, y1 = np.ceil(P.max(axis=0)).astype(int) + 1
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, N), min(y1, N)
            if x1 <= x0 or y1 <= y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            d = (P[1, 1] - P[2, 1]) * (P[0, 0] - P[2, 0]) + (P[2, 0] - P[1, 0]) * (P[0, 1] - P[2, 1])
            if abs(d) < 1e-9:
                continue
            a = ((P[1, 1] - P[2, 1]) * (gx - P[2, 0]) + (P[2, 0] - P[1, 0]) * (gy - P[2, 1])) / d
            b = ((P[2, 1] - P[0, 1]) * (gx - P[2, 0]) + (P[0, 0] - P[2, 0]) * (gy - P[2, 1])) / d
            c = 1 - a - b
            ins = (a >= -0.02) & (b >= -0.02) & (c >= -0.02)
            val = np.clip(a * m[0] + b * m[1] + c * m[2], 0, 1)
            sub = mask[y0:y1, x0:x1]
            sub[ins] = np.maximum(sub[ins], val[ins])
    for _ in range(2):                                # soften the edge
        mask = (mask + np.roll(mask, 1, 0) + np.roll(mask, -1, 0) + np.roll(mask, 1, 1) + np.roll(mask, -1, 1)) / 5
    rng = np.random.default_rng(11)
    k = max(1, H // N)
    full = np.kron(mask, np.ones((k, max(1, W // N)), dtype=np.float32))[:H, :W]
    for _ in range(2):
        full = (full + np.roll(full, 1, 0) + np.roll(full, -1, 0) + np.roll(full, 1, 1) + np.roll(full, -1, 1)) / 5
    streak = rng.random((H // 8 + 1, W)).repeat(8, axis=0)[:H]     # hairs: one pixel across, a few long
    streak = (streak + np.roll(streak, 3, 0)) / 2
    full = full * (0.6 + 0.4 * streak)
    px = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(H, W, 4)
    a = (np.clip(full[:H, :W], 0, 1) * strength)[..., None]
    shade = 0.75 + 0.5 * px[..., :3].mean(axis=2, keepdims=True)
    px[..., :3] = px[..., :3] * (1 - a) + np.array(colour) * shade * a
    img.pixels.foreach_set(px.ravel())
    img.pack()
    print("beard", int(vmask.sum()), "verts, mask", round(float(mask.mean()), 4), "image", W, H, flush=True)
    return beard_shell(base, vmask, inside, hair, length, uv, mz, my, chin, ear_y)


def biretta(head_obs, square=False, height=0.075):
    """A biretta: a black cap, round at the head and square on top. Soft with low ridges to its corners
    (15th and 16th centuries), or stiff with three raised ridges (front, right, back) and a tuft."""
    import bmesh
    pts = world_points(head_obs, 1.5)
    z0 = pts[:, 2].max() - 0.066
    sl = pts[(pts[:, 2] > z0 - 0.005) & (pts[:, 2] < z0 + 0.02)]
    cx, cy = (sl[:, 0].max() + sl[:, 0].min()) / 2, (sl[:, 1].max() + sl[:, 1].min()) / 2
    rx, ry = (sl[:, 0].max() - sl[:, 0].min()) / 2 + 0.004, (sl[:, 1].max() - sl[:, 1].min()) / 2 + 0.004
    half = (rx + ry) / 2 * (0.95 if square else 0.9)
    segs, rows = 64, 8
    bm = bmesh.new()
    grid = []
    for i in range(rows + 1):
        t = i / rows
        e = 2 + (4.5 if square else 3.0) * t          # round at the head, square on top
        ax, ay = rx + (half - rx) * t, ry + (half - ry) * t
        bulge = 1 + (0.03 if square else 0.07) * math.sin(math.pi * t)
        row = []
        for j in range(segs):
            a = 2 * math.pi * (j + 0.5) / segs
            ca, sa = math.cos(a), math.sin(a)
            row.append(bm.verts.new((cx + ax * bulge * math.copysign(abs(ca) ** (2 / e), ca),
                                     cy + ay * bulge * math.copysign(abs(sa) ** (2 / e), sa), z0 + height * t)))
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((a[j], a[k], b[k], b[j]))
    crown = bm.verts.new((cx, cy, z0 + height + (0.004 if square else 0.018)))
    top = grid[-1]
    for j in range(segs):
        bm.faces.new((top[j], top[(j + 1) % segs], crown))
    # ridges from the crown: to three sides when square, low ones to the four corners when soft
    rise = 0.034 if square else 0.012
    dirs = [(0, -1), (-1, 0), (0, 1)] if square else [(0.7071, 0.7071), (-0.7071, 0.7071), (0.7071, -0.7071), (-0.7071, -0.7071)]
    for dx, dy in dirs:
        L = half * (1.0 if square else 1.3)
        px, py = -dy * 0.005, dx * 0.005
        zt = z0 + height - 0.004
        ring = []
        for k in range(9):
            u = k / 8
            h = rise * math.sin(math.pi * min(1.0, 0.15 + u)) if square else rise * (1 - u)
            for sgn in (1, -1):
                ring.append((bm.verts.new((cx + dx * L * u + px * sgn, cy + dy * L * u + py * sgn, zt)),
                             bm.verts.new((cx + dx * L * u + px * sgn * 0.4, cy + dy * L * u + py * sgn * 0.4, zt + 0.006 + h))))
        for k in range(8):
            (a0, a1), (b0, b1) = ring[2 * k], ring[2 * k + 1]
            (c0, c1), (d0, d1) = ring[2 * k + 2], ring[2 * k + 3]
            bm.faces.new((a0, c0, c1, a1))
            bm.faces.new((b0, b1, d1, d0))
            bm.faces.new((a1, c1, d1, b1))
    if square:
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.011,
                                   matrix=__import__("mathutils").Matrix.Translation((cx, cy, z0 + height + 0.018)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("biretta")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(plain("biretta", (0.03, 0.028, 0.028), 0.85))
    ob = bpy.data.objects.new("biretta", me)
    bpy.context.scene.collection.objects.link(ob)
    return [ob]


# ---------------------------------------------------------------- finishing and export

def image_nodes(ob):
    for slot in ob.material_slots:
        if slot.material and slot.material.node_tree:
            for n in slot.material.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    yield n


def recolour(parts, spec):
    """Eye colour from the asset pack's iris textures; hair turned grey in place."""
    import numpy as np
    for n in image_nodes(parts["Eyes"]):
        n.image = bpy.data.images.load(asset("eyes", "materials", spec["eyes"] + "_eye.png"))
    for slot in parts["Eyes"].material_slots:             # wet: they catch the windows and the candles
        for n in slot.material.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Roughness"].default_value = 0.08
    if "Shoes" in parts:                 # plain dark leather
        for n in image_nodes(parts["Shoes"]):
            if n.image.colorspace_settings.name != "sRGB":
                continue
            px = np.empty(len(n.image.pixels), dtype=np.float32)
            n.image.pixels.foreach_get(px)
            px = px.reshape(-1, 4)
            lum = px[:, :3].mean(axis=1, keepdims=True)
            px[:, :3] = (0.12 + 0.5 * lum) * np.array(spec.get("shoe_tint", (0.55, 0.22, 0.16)))
            n.image.pixels.foreach_set(px.ravel())
            n.image.pack()
    tint = GREY if spec.get("hair_colour") == "grey" else spec.get("hair_colour")
    if tint and "Hair" in parts:
        for n in image_nodes(parts["Hair"]):
            if n.image.colorspace_settings.name == "sRGB":
                strands(n.image, tint)
    for n in image_nodes(parts["Eyebrows"]):              # the brows are the hair's colour, a little darker
        px = pixels(n.image)
        lum = px[..., :3].mean(axis=2, keepdims=True)
        px[..., :3] = np.clip(np.array(tint) * (0.62 + 1.2 * lum), 0, 1)
        px[..., 3] *= 0.8
        store(n.image, px)


GREY = (0.75, 0.71, 0.65)


def pixels(img):
    import numpy as np
    px = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(img.size[1], img.size[0], 4)


def store(img, px):
    img.pixels.foreach_set(px.astype("float32").ravel())
    img.pack()


def blur(a, r):
    """Box blur of an (h, w) array, radius r, wrapping at the edges."""
    import numpy as np
    for axis in (0, 1):
        c = np.cumsum(np.concatenate([a.take(range(-r - 1, 0), axis=axis), a, a.take(range(0, r), axis=axis)], axis=axis, dtype=np.float64), axis=axis)
        n = a.shape[axis]
        a = (c.take(range(2 * r + 1, 2 * r + 1 + n), axis=axis) - c.take(range(0, n), axis=axis)) / (2 * r + 1)
    return a


def strands(img, tint):
    """Hair of the colour `tint` (sRGB) that keeps the painted strands: each pixel's brightness against its
    surroundings, so dark and light strands stay apart whatever the asset's own colour was."""
    import numpy as np
    px = pixels(img)
    lum, alpha = px[..., :3].mean(axis=2), px[..., 3]
    weight = blur(alpha, 48) + 1e-4
    ratio = np.clip(lum / (blur(lum * alpha, 48) / weight + 0.012), 0.15, 2.4) ** 1.25
    shade = 0.26 + 0.74 * ratio
    warm = np.clip(ratio - 1, -1, 1)[..., None] * np.array([0.05, 0.0, -0.05])      # light strands warmer
    px[..., :3] = np.clip(np.array(tint) * shade[..., None] * (1 + warm), 0, 0.95)
    store(img, px)


def skin_relief(base):
    """Pores and fine lines as a normal map in the skin's own layout: the fine detail of its colour image, read as
    height, with a grain of pores."""
    import numpy as np
    mat = base.material_slots[0].material
    nt = mat.node_tree
    img = next(n.image for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name == "sRGB")
    lum = pixels(img)[..., :3].mean(axis=2)
    rng = np.random.default_rng(5)
    pores = blur(rng.standard_normal(lum.shape), 1)
    hgt = (blur(lum, 1) - blur(lum, 7)) * 9.0 - np.clip(pores / pores.std() - 0.7, 0, 2) * 0.16
    dx = np.roll(hgt, -1, axis=1) - np.roll(hgt, 1, axis=1)
    dy = np.roll(hgt, -1, axis=0) - np.roll(hgt, 1, axis=0)
    nz = 1 / np.sqrt(dx * dx + dy * dy + 1)
    nimg = paint("skin_normal", lum.shape[1], lum.shape[0], np.stack([-dx * nz * 0.5 + 0.5, -dy * nz * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1))
    nimg.colorspace_settings.name = "Non-Color"
    tex, nmap = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
    tex.image = nimg
    nmap.inputs["Strength"].default_value = 0.7
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    nt.links.new(tex.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.52


def shade(objects, reach=0.45, samples=96):
    """Soft shadow in folds, under the garments, round the eyes and between the fingers: ambient occlusion baked into
    the vertices' colour, which the game multiplies into the material (the light round him has no shadows of its own).
    On skin the shadow is reddish, as light scatters in it. Brows, lashes and the beard's fringe cast none."""
    import numpy as np
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.seed = 1
    if scene.world is None:
        scene.world = bpy.data.worlds.new("shade")
    scene.world.light_settings.distance = reach
    scene.render.bake.target = "VERTEX_COLORS"
    thin = [o for o in objects if o.name.startswith(("eyebrow", "eyelash", "beard_fringe"))]
    for o in thin:
        o.hide_render = True
    for o in objects:
        o.data.color_attributes.new("shade", "FLOAT_COLOR", "POINT")
        o.data.color_attributes.active_color = o.data.color_attributes["shade"]
        o.data.attributes.active_color_name = o.data.attributes.default_color_name = "shade"
    for o in objects:
        n = len(o.data.vertices)
        rgba = np.ones((n, 4), dtype=np.float32)
        if o not in thin:
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.bake(type="AO")
            o.data.color_attributes["shade"].data.foreach_get("color", rgba.ravel())
            got = np.empty(n * 4, dtype=np.float32)
            o.data.color_attributes["shade"].data.foreach_get("color", got)
            ao = got.reshape(n, 4)[:, 0]
            # a crease that touches itself would come out black: even the shade out over neighbours, with a floor
            ed = np.empty(len(o.data.edges) * 2, dtype=np.int64)
            o.data.edges.foreach_get("vertices", ed)
            a_, b_ = ed.reshape(-1, 2).T
            deg = np.bincount(ed, minlength=n)
            for _ in range(3):
                mean = (np.bincount(a_, ao[b_], n) + np.bincount(b_, ao[a_], n)) / np.maximum(deg, 1)
                ao = np.where(deg > 0, 0.4 * ao + 0.6 * mean, ao)
            ao = 0.22 + 0.78 * np.clip(ao, 0, 1)
            skin = o.data.materials[0].name.startswith("skin")
            for k, e in enumerate((0.5, 0.8, 0.92) if skin else (1.05, 1.08, 1.1)):
                rgba[:, k] = ao ** e
            print("shade", o.name, n, "verts, mean", round(float(ao.mean()), 3), "darkest tenth", round(float(np.percentile(ao, 10)), 3), flush=True)
        elif o.name.startswith("beard_fringe"):
            rgba[:, :3] = 0.9
        o.data.color_attributes["shade"].data.foreach_set("color", rgba.ravel())
    for o in thin:
        o.hide_render = False


def split_head(base, parts, extras, pivot):
    """Puts the head (skin above the pivot, hair, eyes, headgear) under an empty named "head", which the
    game turns for the idle look-around. The cut lies inside the amice, so the seam is never seen."""
    import bmesh
    head = base.copy()
    head.data = base.data.copy()
    head.name = "head_skin"
    bpy.context.scene.collection.objects.link(head)
    for ob, upper in ((head, True), (base, False)):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.z < pivot.z if upper else v.co.z > pivot.z + 0.03)], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
    node = bpy.data.objects.new("head", None)
    node.location = pivot
    bpy.context.scene.collection.objects.link(node)
    bpy.context.view_layer.update()
    for ob in [head] + [parts[k] for k in ("Eyes", "Eyebrows", "Eyelashes", "Hair") if k in parts] + extras:
        ob.parent = node
        ob.matrix_parent_inverse = node.matrix_world.inverted()


def strip_hidden(base, keep_above, keep_below=0.13, wrists=(), reach=0.15, hands=True):
    """Drops the body that the vestments cover: all but the head and neck, the hands with the end of the
    forearm (a sleeve slides back on a raised arm, and the hand must not float beyond its cuff) and the feet.
    Without `hands` they go too (hidden in the cloth they lift, where a fingertip would come through it)."""
    import bmesh
    hand = [g.index for g in base.vertex_groups if g.name.startswith(("wrist", "finger", "metacarpal"))]
    bm = bmesh.new()
    bm.from_mesh(base.data)
    dl = bm.verts.layers.deform.verify()
    doomed = [v for v in bm.verts if keep_below < v.co.z < keep_above and (not hands or (
              sum(v[dl].get(g, 0) for g in hand) < 0.3 and all((v.co - w).length > reach for w in wrists)))]
    bmesh.ops.delete(bm, geom=doomed, context="VERTS")
    bm.to_mesh(base.data)
    bm.free()


def name_materials(base, parts):
    """Names the game reads: skin is opaque, hair and lashes are cut out by their alpha ("_cutout")."""
    for slot in base.material_slots:
        slot.material.name = "skin"
    for kind, ob in parts.items():
        for slot in ob.material_slots:
            slot.material.name = kind.lower() + ("" if kind == "Shoes" else "_cutout")


def export(path, max_texture=1024):
    for img in bpy.data.images:
        if img.name.startswith(("chasuble", "skin_normal", "alb_lace")) or "diffuse" in img.name and "shoes" not in img.name:
            continue                    # skin, hair and the outer vestment are seen up close: full size
        if img.size[0] > max_texture or img.size[1] > max_texture:
            k = max_texture / max(img.size)
            img.scale(int(img.size[0] * k), int(img.size[1] * k))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_image_format="WEBP",
                              export_image_quality=85, export_animations=False, export_skins=False, export_vertex_color="ACTIVE",
                              export_morph=False, export_cameras=False, export_lights=False)
    print("exported", path, os.path.getsize(path), "bytes")


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def shots(folder, name, views):
    os.makedirs(folder, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 900, 1200
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.55, 0.58, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(55), 0, math.radians(-35))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    for view, (pos, target, lens) in views.items():
        cam.location = pos
        cam.data.lens = lens
        look_at(cam, target)
        scene.render.filepath = os.path.join(folder, f"{name}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("shot", scene.render.filepath)


def macro(age, weight, muscle=0.45, height=0.5):
    return {"gender": 1.0, "age": age, "muscle": muscle, "weight": weight, "proportions": 0.5, "height": height,
            "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0}}


def relaxed(side, out=0.34, fwd=0.3, curl=14):
    """An arm hanging relaxed, fingers loosely curled (held a little out from the body: closer, the hand
    is lost inside the skirts of the garments)."""
    k = 1 if side == "L" else -1
    return {"aim": [(f"upperarm01.{side}", (k * out, -0.02, -0.94)), (f"lowerarm01.{side}", (k * (out - 0.04), -fwd, -0.9))],
            "turn": [(f"finger{f}-{j}.{side}", curl + 3 * f, "X") for f in (2, 3, 4, 5) for j in (1, 2, 3)]}


def both(a, b):
    return {"aim": a["aim"] + b["aim"], "turn": a["turn"] + b["turn"]}


ALB = {"kind": "robe", "name": "alb", "cloth": {"bend": 0.4},
       "shape": dict(hem=0.035, margin=0.03, flare=0.11, sleeve_r=(0.082, 0.064), sleeve_end=0.97)}


def dalmatic(hem):
    return {"kind": "robe", "name": "dalmatic", "cloth": {"bend": 1.2, "mass": 0.3},
            "shape": dict(hem=hem, margin=0.075, flare=0.1, sleeve_r=(0.125, 0.14), sleeve_end=0.62, sleeve_top=0.08)}


def full_chasuble(half_w, front, back, size, e=2.0, **cloth):
    return {"kind": "chasuble", "name": "chasuble",
            "cloth": {"bend": 1.0, "mass": 0.35, "self_collide": True, "tension": 40, **cloth},
            "shape": dict(half_w=half_w, front=front, back=back, e=e, size=size)}


SPECS = {
    # A bishop of about 500: an old man, grey, bearded, bare-headed; tunic, dalmatic with clavi, the
    # planeta, the pallium (painted on the planeta's pattern).
    "early_christian": {
        "macro": macro(0.82, 0.5), "skin": "old_caucasian_male", "eyebrows": "eyebrow012", "hair": "short04", "eyes": "grey",
        "hair_colour": "grey", "beard": dict(colour=(0.7, 0.69, 0.67), length=0.03, uv=(0.12, 0.5, 0.36, 0.68)), "shoes": "shoes03",
        "pose": both(relaxed("L", 0.3, 0.34), relaxed("R", 0.34, 0.26)),
        "garments": [ALB, dalmatic(0.3), full_chasuble(0.74, 1.05, 1.12, (1.6, 2.5))],
    },
    # A Carolingian priest of about 800: tonsured, bare-headed; alb and the plain full chasuble.
    "pre_romanesque": {
        "macro": macro(0.55, 0.45), "skin": "middleage_caucasian_male", "eyebrows": "eyebrow004", "hair": "short01", "eyes": "brownlight",
        "hair_colour": (0.4, 0.29, 0.19), "tonsure": True, "shoes": "shoes03",
        "pose": both(relaxed("L", 0.36, 0.24), relaxed("R", 0.32, 0.32)),
        "garments": [ALB, full_chasuble(0.8, 1.22, 1.3, (1.7, 2.7))],
    },
    # A middle Byzantine priest: bearded, long dark hair, bare-headed; sticharion, epitrachelion, the
    # phelonion to the feet, short in front as if lifted by his arms, hands low before him.
    "byzantine": {
        "macro": macro(0.6, 0.5), "skin": "middleage_caucasian_male", "eyebrows": "eyebrow001", "hair": "long01", "eyes": "brown",
        "hands_hidden": True,
        "hair_colour": (0.33, 0.235, 0.165), "beard": dict(colour=(0.25, 0.18, 0.13), length=0.07, uv=(0.06, 0.72, 0.2, 0.9)), "shoes": "shoes03",
        "pose": both(relaxed("L", 0.3, 0.5), relaxed("R", 0.3, 0.5)),
        "garments": [ALB, {**full_chasuble(1.36, 0.62, 1.38, (2.9, 2.9), mass=0.4), "extra": 74,
                           "shape": dict(half_w=1.36, front=0.62, back=1.38, e=2.0, size=(2.9, 2.9), rings=46, segs=184)}],
    },
    # A priest of Muscovy in the 16th and 17th centuries: full beard, long hair, bare-headed; the phelonion of
    # heavy gold brocade, long behind and cut away in front, its stiff yoke standing off the shoulders; under it the
    # epitrachelion with joined ends and the cuffs at the wrists.
    "russian_orthodox": {
        "macro": macro(0.7, 0.6), "skin": "middleage_caucasian_male", "eyebrows": "eyebrow010", "hair": "long01", "eyes": "grey",
        "hair_colour": (0.47, 0.36, 0.26), "beard": dict(colour=(0.42, 0.32, 0.23), length=0.09, uv=(0.06, 0.72, 0.2, 0.9)), "shoes": "shoes03",
        "wrist_bands": True,
        "pose": both(relaxed("L", 0.24, 0.42), relaxed("R", 0.27, 0.36)),
        "garments": [ALB, {**full_chasuble(0.98, 0.74, 1.36, (2.9, 2.9), mass=0.5, bend=2.2), "extra": 60, "yoke": True,
                           "shape": RUS_PHELONION}],
    },
    # A priest of the 11th and 12th centuries: tonsured; alb, amice, the full chasuble with a Y orphrey.
    "romanesque": {
        "macro": macro(0.45, 0.55), "skin": "young_caucasian_male", "eyebrows": "eyebrow010", "hair": "short04", "eyes": "bluegreen",
        "hair_colour": (0.46, 0.34, 0.22), "tonsure": True, "amice": True, "shoes": "shoes03",
        "pose": both(relaxed("L", 0.33, 0.3), relaxed("R", 0.36, 0.22)),
        "garments": [ALB, full_chasuble(0.74, 1.05, 1.15, (1.6, 2.5))],
    },
    # A Gothic bishop: an older man, clean-shaven, grey hair under the mitre.
    "gothic": {
        "macro": macro(0.86, 0.6),
        "skin": "old_caucasian_male", "eyebrows": "eyebrow009", "hair": "short02", "eyes": "grey", "hair_colour": "grey", "mitre": True, "amice": True, "crozier": "L", "shoes": "shoes03",
        # crozier in the left hand, the right arm hanging relaxed, fingers loosely curled (held a little out
        # from the body: closer, the hand is lost inside the dalmatic's skirt)
        "pose": {"turn": [("lowerarm02.L", -80, "Y")] + [(f"finger{f}-{k}.L", 50, "X") for f in (2, 3, 4, 5) for k in (1, 2, 3)]
                         + [("finger1-2.L", 25, "X"), ("finger1-3.L", 30, "X")]
                         + [(f"finger{f}-{k}.R", 14 + 3 * f, "X") for f in (2, 3, 4, 5) for k in (1, 2, 3)],
                 "aim": [("upperarm01.L", (0.36, -0.1, -0.92)), ("lowerarm01.L", (0.75, -0.62, 0.15)),
                         ("upperarm01.R", (-0.34, -0.02, -0.94)), ("lowerarm01.R", (-0.3, -0.3, -0.9))]},
        "garments": [ALB, dalmatic(0.4), full_chasuble(0.62, 1.15, 1.25, (1.6, 2.8), e=1.85)],
    },
    # A priest of the 15th and 16th centuries: clean-shaven, a soft biretta; alb and a brocade chasuble
    # cut back to the shoulders, a tall cross in front and a pillar behind.
    "renaissance": {
        "macro": macro(0.5, 0.6), "skin": "middleage_caucasian_male", "eyebrows": "eyebrow008", "hair": "short02", "eyes": "brownlight",
        "hair_colour": (0.34, 0.25, 0.17), "biretta": {"square": False}, "shoes": "shoes03",
        "pose": both(relaxed("L", 0.3, 0.3), relaxed("R", 0.33, 0.24)),
        "garments": [ALB, {"kind": "chasuble", "name": "chasuble", "extra": 30,
                           "cloth": {"bend": 2.5, "mass": 0.45, "tension": 60},
                           "shape": dict(half_w=0.37, front=1.0, back=1.06, size=(0.95, 2.3), tent=((0.45, 0.89), (0.4, 0.92)),
                                         outline=panel_outline((lambda y: 0.29 + 0.07 * min(1.0, y / 0.3), 1.0, 0.3),
                                                               (lambda y: 0.29 + 0.08 * min(1.0, y / 0.3), 1.06, 0.3)))}],
    },
    # A priest of the Baroque church: clean-shaven, the square biretta with three ridges and a tuft; alb
    # with a deep lace hem, the stiff "fiddleback" chasuble.
    "baroque": {
        "macro": macro(0.4, 0.5), "skin": "young_caucasian_male", "eyebrows": "eyebrow001", "hair": "short01", "eyes": "brown",
        "hair_colour": (0.29, 0.21, 0.15), "biretta": {"square": True}, "shoes": "shoes03",
        "pose": both(relaxed("L", 0.32, 0.26), relaxed("R", 0.3, 0.32)),
        "garments": [ALB, {"kind": "chasuble", "name": "chasuble", "extra": 30,
                           "cloth": {"bend": 5.0, "mass": 0.55, "tension": 80},
                           "shape": dict(half_w=0.31, front=0.92, back=1.0, size=(0.8, 2.2), tent=((0.4, 0.92), (0.35, 0.94)),
                                         outline=panel_outline(
                                             (lambda y: 0.27 if y < 0.08 else (0.27 - 0.09 * min(1, (y - 0.08) / 0.24) if y < 0.42
                                                                              else 0.18 + 0.07 * min(1, (y - 0.42) / 0.35)), 0.92, 0.2),
                                             (lambda y: 0.27 + 0.03 * min(1.0, y / 0.3), 1.0, 0.22)))}],
    },
    # A Dutch Reformed minister of about 1670: clean-shaven, his hair over his ears; a black cassock, the wide black
    # gown hanging open below the chest, a white band of two square halves at his neck (F54, F55).
    "protestant": {
        "macro": macro(0.6, 0.55), "skin": "middleage_caucasian_male", "eyebrows": "eyebrow004", "hair": "long01", "hair_to": 0.1, "eyes": "brown",
        "hair_colour": (0.36, 0.27, 0.19), "neck_bands": True, "shoes": "shoes03", "shoe_tint": (0.16, 0.13, 0.12),
        "pose": both(relaxed("L", 0.4, 0.6), relaxed("R", 0.41, 0.54)),
        "garments": [{**ALB, "name": "cassock", "shape": {**ALB["shape"], "hem": 0.05}},
                     {"kind": "robe", "name": "gown", "cloth": {"bend": 0.9, "mass": 0.35},
                      "shape": dict(hem=0.085, margin=0.07, flare=0.12, sleeve_r=(0.12, 0.135), sleeve_end=0.66, sleeve_top=0.08,
                                    pleats=(17, 0.075), wide_cuffs=True), "opening": GOWN_OPENING}],
    },
    # A Catholic priest of about 1965 to 1970, after the Council: clean-shaven, short parted hair, spectacles; alb,
    # stole, an ample chasuble of plain wool with a woven cross.
    "modern": {
        "macro": macro(0.58, 0.5), "skin": "middleage_caucasian_male", "eyebrows": "eyebrow009", "hair": "short04", "eyes": "brownlight",
        "hair_colour": (0.38, 0.32, 0.26), "amice": True, "glasses": True, "shoes": "shoes03", "shoe_tint": (0.14, 0.12, 0.11),
        "pose": both(relaxed("L", 0.34, 0.34), relaxed("R", 0.33, 0.4)),
        "garments": [ALB, full_chasuble(0.78, 1.17, 1.25, (1.6, 2.6), bend=1.6)],
    },
    # A Catholic priest of the early 19th century: elderly, clean-shaven, bare-headed; alb with deep lace, the stiff
    # chasuble cut narrow in front, cream silk embroidered in gold and colours.
    "neoclassical": {
        "macro": macro(0.78, 0.6), "skin": "old_caucasian_male", "eyebrows": "eyebrow012", "hair": "short02", "eyes": "brownlight",
        "hair_colour": (0.66, 0.62, 0.57), "amice": True, "shoes": "shoes03", "shoe_tint": (0.14, 0.12, 0.11),
        "maniple": True,
        "pose": both({**relaxed("L", 0.33, 0.3), "aim": [("upperarm01.L", (0.4, -0.1, -0.9)), ("lowerarm01.L", (-0.3, -0.8, -0.42))]},
                     relaxed("R", 0.31, 0.36)),
        "garments": [ALB, {"kind": "chasuble", "name": "chasuble", "extra": 30, "board": True,
                           "cloth": {"bend": 90.0, "mass": 0.55, "tension": 80},
                           "shape": dict(half_w=0.33, front=0.98, back=1.05, size=(0.8, 2.2), tent=((0.4, 0.92), (0.35, 0.94)),
                                         outline=panel_outline(NEO_FRONT, NEO_BACK))}],
    },
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    period, out = argv[0], argv[1]
    stage = argv[argv.index("--stage") + 1] if "--stage" in argv else "all"
    shot_dir = argv[argv.index("--shots") + 1] if "--shots" in argv else None
    bpy.ops.wm.read_homefile(use_empty=True)
    spec = SPECS[period]
    PERIOD[0] = period
    base, rig, parts = build_body(spec)
    bpy.context.view_layer.update()
    zs = [(base.matrix_world @ v.co).z for v in base.data.vertices]
    print("body", len(base.data.vertices), "verts, z", min(zs), max(zs), "parts", {k: o.name for k, o in parts.items()})
    print("bones", [b.name for b in rig.data.bones][:80])
    garments = []
    face_z = 1.62
    if stage == "pose":
        names = ("upperarm01.L", "lowerarm01.L", "wrist.L", "upperarm01.R", "lowerarm01.R", "wrist.R", "neck01")
        print("rig world", [tuple(round(x, 3) for x in r) for r in rig.matrix_world], "base parent", base.parent, base.parent_type)
        print("rest", {n: tuple(round(x, 3) for x in bone_head(rig, n)) for n in names})
        print("modes", {n: rig.pose.bones[n].rotation_mode for n in names[:2]}, "constraints", sum(len(b.constraints) for b in rig.pose.bones))
        pose(rig, spec["pose"])
        bpy.context.view_layer.update()
        print("face bones", [b.name for b in rig.data.bones if any(k in b.name for k in ("jaw", "oris", "head", "special", "eye", "chin", "tongue"))])
        print("face heads", {b: tuple(round(x, 3) for x in bone_head(rig, b)) for b in [b.name for b in rig.data.bones] if any(k in b for k in ("jaw", "oris", "special", "levator"))})
        print("posed", {n: tuple(round(x, 3) for x in bone_head(rig, n)) for n in names})
    if stage in ("cloth", "all"):
        garments = dress(base, rig, spec, period)
        for ob, g in zip(garments, spec["garments"]):
            ob.modifiers.clear()
            freeze(ob, subdivide=1 if g["kind"] == "chasuble" else 0)
        for ob in [base] + list(parts.values()):
            freeze(ob)
        recolour(parts, spec)
        name_materials(base, parts)
        if spec.get("hair_to"):
            shorten(parts["Hair"], bone_head(rig, "special04").z, spec["hair_to"])
        if spec.get("tonsure") and "Hair" in parts:
            tonsure(parts["Hair"], base)
        head_obs = [base] + ([parts["Hair"]] if "Hair" in parts else [])
        extras = []
        if spec.get("beard"):
            extras.append(beard(base, rig, parts["Hair"], **spec["beard"]))
            extras.append(bpy.data.objects["beard_fringe"])
        if spec.get("mitre"):
            extras.append(mitre(head_obs))
        if spec.get("biretta"):
            extras += biretta(head_obs, **spec["biretta"])
        if spec.get("amice"):
            amice(rig)
        if spec.get("neck_bands"):
            neck_bands(rig, garments[-1])
        if spec.get("maniple"):
            maniple(rig, garments[0])
        if spec.get("glasses"):
            extras += glasses(parts, base)
        shoulder_z = bone_head(rig, "upperarm01.L").z
        strip_hidden(base, keep_above=shoulder_z + 0.035, keep_below=-1 if "Shoes" in parts else 0.13,
                     wrists=[bone_head(rig, "wrist.L"), bone_head(rig, "wrist.R")], hands=not spec.get("hands_hidden"))
        split_head(base, parts, extras, Vector((0, bone_head(rig, "neck01").y, shoulder_z + 0.07)))
        skin_relief(base)
        shade([o for o in bpy.data.objects if o.type == "MESH" and o.visible_get()])
        face_z = bone_head(rig, "special03").z + 0.02
        bpy.data.objects.remove(rig)
        export(os.path.join(ROOT, out, period + ".glb"))
    if shot_dir:
        shots(shot_dir, f"{period}_{stage}", {
            "front": ((0, -4.2, 1.0), (0, 0, 0.95), 50),
            "threeq": ((2.6, -3.3, 1.3), (0, 0, 0.95), 50),
            "back": ((-1.2, 4.0, 1.2), (0, 0, 0.95), 50),
            "right": ((-3.2, -2.7, 1.2), (0, 0, 0.95), 50),
            "face": ((0.25, -0.9, face_z + 0.06), (0, 0, face_z), 70),
            **({"hands": ((0.5, -1.3, 1.35), (0, -0.2, 1.1), 70), "handsr": ((-0.9, -1.0, 1.3), (0, -0.2, 1.1), 70)}
               if stage == "pose" else {}),
        })


main()
