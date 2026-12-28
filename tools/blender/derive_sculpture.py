"""Derive a sculpture mesh from a cached scan (Blender, headless; run by tools/sculpture.py derive
through the CPU queue, tools/cpu-run: it neither renders nor bakes):

    blender -b --factory-startup --python-exit-code 1 --python tools/blender/derive_sculpture.py -- \
        <in.stl|in.glb> <out.mesh> '<json: up, front, heightM | widthM, tris>'

Steps (DERIVE_VERSION in tools/sculpture.py): read the binary STL or glb, weld its corners, turn it so
`up` becomes +z and `front` becomes -x (`up` and `front` are axes of the scan, e.g. "+y", "-x"),
scale it to `heightM` (or `widthM`), put the base on z = 0, the back on x = 0 and the middle on
y = 0, drop loose pieces smaller than 1% of the faces, fill the holes, remesh it at 3 mm voxels into one
watertight shell and collapse edges (Decimate modifier) to about `tris` triangles. Writes the format tools/blender/statuary.py reads.
"""
import json
import os
import sys

import bmesh
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statuary  # noqa: E402


VOXEL_MM = 3.0


def axis(s):
    v = np.zeros(3)
    v["xyz".index(s[1])] = 1.0 if s[0] == "+" else -1.0
    return v


def corners_stl(src):
    """The triangles' corners of a binary STL, three rows a triangle."""
    rec = np.fromfile(src, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84)
    return rec["v"].reshape(-1, 3).astype(np.float64)


def corners_glb(src):
    """The same of a glTF binary, in Blender's axes (+z up), its pictures left out."""
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    out = []
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        me.calc_loop_triangles()
        v, t = np.empty(3 * len(me.vertices)), np.empty(3 * len(me.loop_triangles), dtype=np.int64)
        me.vertices.foreach_get("co", v)
        me.loop_triangles.foreach_get("vertices", t)
        m = np.array(ob.matrix_world)
        out.append((v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])[t])
    return np.concatenate(out)


def main(src, dst, spec):
    pts = corners_glb(src) if src.endswith(".glb") else corners_stl(src)
    up, front = axis(spec["up"]), axis(spec["front"])
    # rows: new x (the back: opposite the front), new y, new z; a rotation when y = z cross x
    x = -front
    rot = np.array([x, np.cross(up, x), up])
    pts = pts @ rot.T
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    k = spec["heightM"] / (hi[2] - lo[2]) if "heightM" in spec else spec["widthM"] / (hi[1] - lo[1])
    pts = (pts - np.array([hi[0], (lo[1] + hi[1]) / 2, lo[2]])) * k
    uniq, inv = np.unique(np.round(pts, 6), axis=0, return_inverse=True)
    tris = inv.reshape(-1, 3)
    tris = tris[(tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 0] != tris[:, 2])]

    bpy.ops.wm.read_homefile(use_empty=True)
    me = bpy.data.meshes.new("scan")
    me.from_pydata(uniq.tolist(), [], tris.tolist())
    me.validate()
    ob = bpy.data.objects.new("scan", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    seen, small = set(), []
    for f in bm.faces:  # loose pieces (scan debris)
        if f.index in seen:
            continue
        part, stack = [], [f]
        seen.add(f.index)
        while stack:
            g = stack.pop()
            part.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        if len(part) < 0.01 * len(bm.faces):
            small.extend(part)
    if small:
        bmesh.ops.delete(bm, geom=small, context="FACES")
    close(bm)  # a cast's open back
    bm.to_mesh(me)
    bm.free()

    # a voxel remesh (VOXEL_MM) makes the scan one watertight shell, which decimates to a closed shell
    mod = ob.modifiers.new("remesh", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = VOXEL_MM / 1000.0
    mod.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.data.calc_loop_triangles()
    n0 = len(ob.data.loop_triangles)
    mod = ob.modifiers.new("decimate", "DECIMATE")
    mod.ratio = min(1.0, spec["tris"] / n0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bad = close(bm)
    bm.verts.index_update()
    verts = [tuple(v.co) for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    if bad:
        raise RuntimeError(f"{dst}: {bad} edges are still open or shared by more than two faces")
    statuary.write_mesh(dst, verts, faces)
    print(f"[sculpture] {os.path.basename(dst)}: {len(tris)} -> {len(faces)} triangles, "
          f"{len(small)} faces of loose pieces dropped, size {[round(float(c), 3) for c in (hi - lo) * k]} m")


def close(bm):
    """Makes the mesh a closed triangle shell: slivers dissolved, faces on edges shared by more than
    two faces removed, every hole filled, normals outward. Returns the edges still not shared by
    exactly two faces (0 when it worked)."""
    for _ in range(6):
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        thin = [f for f in bm.faces if f.calc_area() < 1e-7]
        over = [f for e in bm.edges if len(e.link_faces) > 2 for f in e.link_faces]
        if thin or over:
            bmesh.ops.delete(bm, geom=list(set(thin + over)), context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        rim = [e for e in bm.edges if len(e.link_faces) == 1]
        if rim:
            bmesh.ops.holes_fill(bm, edges=rim, sides=0)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        if not any(len(e.link_faces) != 2 for e in bm.edges) and not any(f.calc_area() < 1e-7 for f in bm.faces):
            break
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return sum(1 for e in bm.edges if len(e.link_faces) != 2)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    main(a[0], a[1], json.loads(a[2]))
