"""Builds the lectern of one period (tools/blender/lecterns.py) as a glb and its numbers as json:
models/lecterns/<period>.glb and <period>.json. It neither renders nor bakes (the page lights a lectern
with the outdoor sky level and the live sun, src/world/lectern.js), so it runs through the CPU queue in
seconds and is deterministic on one machine:
  tools/cpu-run "cathedrals:lectern <period>" blender -b --factory-startup --python-exit-code 1 \\
      --python tools/blender/build_lectern.py -- <period|all> models/lecterns
The json's `source` is lecterns.source_hash(): test_lecterns.py fails when the geometry, the material
recipes or the texture code changed since the build.
"""
import json
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import geom  # noqa: E402
import lecterns  # noqa: E402
import textures  # noqa: E402
from build_church import _tex_node, blender_mesh, clear_scene, export_glb, load_image, save_webp  # noqa: E402


def interlace(size=512, width=0.46, height=0.62, seed=71):
    """A carved panel of woven interlace (the plutei of the 8th-10th centuries): a raised frame and two
    sets of diagonal three-strand bands passing over and under each other in turn, sunk ground between.
    Returns (size, size, 4): linear-ish rgb in 0..1 and a height channel, as textures' generators do."""
    rng = np.random.default_rng(seed)
    v, u = np.mgrid[0:size, 0:size].astype(np.float32)
    x = (u + 0.5) / size * width
    y = (v + 0.5) / size * height
    frame = 0.045
    inner = (x > frame) & (x < width - frame) & (y > frame) & (y < height - frame)
    pitch = (width - 2 * frame) / 3.0  # three crossings across
    w = pitch * 0.26  # half-width of a band
    a = (x - frame + y - frame) / pitch
    b = (x - frame - (y - frame)) / pitch
    ia, ib = np.round(a), np.round(b)
    da = np.abs(a - ia) * pitch / np.sqrt(2)
    db = np.abs(b - ib) * pitch / np.sqrt(2)

    def band(d):
        edge = np.clip((w - d) / (w * 0.22), 0, 1)
        groove = 0.28 * np.exp(-((d - w / 3) / (w * 0.09)) ** 2)
        return (1.0 - groove) * (edge * edge * (3 - 2 * edge))

    ha, hb = band(da), band(db)
    # which band is on top at the nearest crossing alternates like a chequer
    ca = np.round((a + b) / 2)
    cb = np.round((a - b) / 2)
    a_over = ((ca + cb) % 2) == 0
    under = 0.82
    h = np.where(a_over, np.where(ha > 0.02, ha, hb * under), np.where(hb > 0.02, hb, ha * under))
    # the frame: raised, with one cut line along it
    fd = np.minimum.reduce([x, width - x, y, height - y])
    fh = np.where(fd < frame - 0.006, 1.0 - 0.3 * np.exp(-((fd - frame * 0.45) / 0.0025) ** 2), 0.0)
    h = np.where(inner, h, fh)
    h = np.clip(h, 0, 1).astype(np.float32)
    grain = textures.tile_noise(rng, size, 16, 3)
    tone = np.array([214, 202, 176], np.float32) / 255.0
    shade = 0.62 + 0.38 * h + 0.06 * (grain - 0.5)
    color = tone[None, None, :] * shade[..., None]
    height_ch = 0.15 + 0.7 * h + 0.03 * grain
    return np.concatenate([np.clip(color, 0, 1), height_ch[..., None]], axis=2)



# --- carved and inlaid faces (lecterns.MATERIALS "relief") ---
# Each pattern takes the face's coordinates in metres (x across, y up, from its lower left corner) and
# returns (relief height 0..1, light-wood inlay 0..1). Edges are soft over a few millimetres.

def _fill(d, soft=0.003):
    """1 inside a shape whose signed distance is d (negative inside), easing to 0 across `soft` metres."""
    t = np.clip(0.5 - d / soft, 0, 1)
    return t * t * (3 - 2 * t)


def _seg(x, y, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(x - ax - t * dx, y - ay - t * dy)


def _frame(x, y, w, h, band):
    """A raised frame `band` wide with a cut line along its middle; 0 inside it."""
    fd = np.minimum.reduce([x, w - x, y, h - y])
    f = _fill(fd - band)
    cut = np.exp(-((fd - band * 0.5) / 0.0025) ** 2)
    return f * (1 - 0.35 * cut)


def _rosette(x, y, cx, cy, R):
    """A four-petalled rosette in a ring, a boss at its heart."""
    r = np.hypot(x - cx, y - cy)
    th = np.arctan2(y - cy, x - cx)
    petals = _fill(r - R * (0.22 + 0.62 * np.abs(np.cos(2 * th)) ** 0.8))
    ring = _fill(np.abs(r - R) - R * 0.07)
    boss = _fill(r - R * 0.16)
    return np.maximum.reduce([petals * 0.85, ring, boss])


def _ambo_front(x, y, w, h):
    cx, cy = w / 2, h * 0.54
    shapes = [
        _fill(np.abs(np.hypot(x - cx, y - cy) - 0.16) - 0.014),  # the ring
        _fill(_seg(x, y, cx - 0.105, cy - 0.105, cx + 0.105, cy + 0.105) - 0.013),  # chi
        _fill(_seg(x, y, cx - 0.105, cy + 0.105, cx + 0.105, cy - 0.105) - 0.013),
        _fill(_seg(x, y, cx, cy - 0.14, cx, cy + 0.14) - 0.013),  # rho: the stem
        _fill(np.where(x >= cx, np.abs(np.hypot(x - cx, y - cy - 0.09) - 0.05) - 0.012, 1.0)),  # and its loop
        _rosette(x, y, cx - 0.4, cy, 0.09), _rosette(x, y, cx + 0.4, cy, 0.09),
    ]
    field = 0.25 + 0.75 * np.maximum.reduce(shapes)
    fr = _frame(x, y, w, h, 0.045)
    return np.maximum(field, fr), np.zeros_like(x)


def _ambo_side(x, y, w, h):
    band, rib = 0.04, 0.007
    cols, rows = 2, 3
    fw, fh = (w - 2 * band) / cols, (h - 2 * band) / rows
    u, v = (x - band) / fw, (y - band) / fh
    cu, cv = np.floor(u), np.floor(v)
    lx, ly = (u - cu) * fw, (v - cv) * fh
    grid = _fill(np.minimum.reduce([lx, fw - lx, ly, fh - ly]) - rib)
    ros = _rosette(lx, ly, fw / 2, fh / 2, min(fw, fh) * 0.36)
    field = 0.25 + 0.75 * np.maximum(grid, ros)
    return np.maximum(field, _frame(x, y, w, h, band)), np.zeros_like(x)


def _vine(x, y, yc, amp, period, stem=0.008, leaf=0.02):
    """A vine scroll: a wavy stem about the line yc(x) with a round leaf in every bend."""
    phase = 2 * np.pi * x / period
    ys = yc + amp * np.sin(phase)
    slope = amp * 2 * np.pi / period * np.cos(phase)
    stem_d = np.abs(y - ys) / np.sqrt(1 + slope ** 2) - stem
    k = np.round(x / (period / 2) - 0.5)
    lx = (k + 0.5) * period / 2
    side = np.where(k % 2 == 0, 1.0, -1.0)
    ly = yc + side * (amp * 0.15)
    leaves = np.hypot(x - lx, y - ly) - leaf
    veins = np.exp(-(((x - lx) * 0.7 + (y - ly) * 0.7) / 0.002) ** 2) * (leaves < 0)
    return np.maximum(_fill(stem_d), _fill(leaves) * (1 - 0.4 * veins))


def _vine_side(x, y, w, h):
    top = 0.145 + 0.42 * x  # the sloping upper edge of the desk's side
    band = 0.02
    fd = np.minimum.reduce([x, w - x, y, top - y])
    fr = _fill(fd - band)
    yc = top * 0.5
    v = _vine(x, y, yc, top * 0.22, 0.16, leaf=0.018)
    return np.maximum(fr, 0.2 + 0.8 * v * (fd > band)), np.zeros_like(x)


def _vine_front(x, y, w, h):
    band = 0.018
    fr = _frame(x, y, w, h, band)
    v = _vine(np.abs(x - w / 2), y, h / 2, 0.028, 0.15, leaf=0.016)
    v = v * (np.abs(x - w / 2) > 0.05)  # room for the beast's head the vine springs from
    return np.maximum(fr, 0.2 + 0.8 * v), np.zeros_like(x)


def _wing(x, y, w, h):
    """Stiff feathers spreading from the shoulder (upper inner corner) toward the wing's outer edge,
    in rows with scalloped ends."""
    sx, sy = 0.42, 0.0
    r = np.hypot(x - sx, y - sy)
    phi = np.arctan2(y - sy, sx - x)
    n = 26.0
    ridge = np.abs(np.sin(phi * n / 2)) ** 0.6
    row = (r / 0.085) % 1.0
    scallop = np.clip(row * 1.3 - 0.15 * np.abs(np.cos(phi * n / 2)), 0, 1)
    return 0.3 + 0.7 * ridge * (0.55 + 0.45 * scallop), np.zeros_like(x)


def _stringing(d, at, width=0.003):
    return (np.abs(d - at) < width / 2).astype(np.float32)


def _intarsia_board(x, y, w, h):
    fd = np.minimum.reduce([x, w - x, y, h - y])
    lines = np.maximum(_stringing(fd, 0.03), _stringing(fd, 0.062))
    band = (fd > 0.032) & (fd < 0.06)
    q = 0.014
    chk = ((np.floor(x / q) + np.floor(y / q)) % 2 == 0) & band
    return np.full_like(x, 0.5), np.maximum(lines, chk.astype(np.float32))


def _intarsia_end(x, y, w, h):
    cx = w / 2
    top = 0.04 + 0.19 * (1 - np.abs(x - cx) / cx)  # the head's end, a low gable
    d_top = (top - y) * np.cos(np.arctan(0.19 / cx))
    fd = np.minimum.reduce([x, w - x, y, d_top])
    lines = np.maximum(_stringing(fd, 0.012), _stringing(fd, 0.024))
    # an eight-pointed star of light wood
    sy = 0.085
    r = np.hypot(x - cx, y - sy)
    th = np.arctan2(y - sy, x - cx)
    star = (r < 0.05 * (0.55 + 0.45 * np.abs(np.cos(4 * th)) ** 3)).astype(np.float32)
    heart = (r < 0.012).astype(np.float32)
    return np.full_like(x, 0.5), np.clip(np.maximum(lines, star) - heart, 0, 1)


PATTERNS = {"ambo_front": _ambo_front, "ambo_side": _ambo_side, "vine_side": _vine_side, "vine_front": _vine_front,
            "wing": _wing, "intarsia_board": _intarsia_board, "intarsia_end": _intarsia_end}
LIGHT_WOOD = np.array([217, 195, 147], np.float32) / 255.0  # boxwood or maple stringing


def relief(pattern, size, width, height, base):
    """A carved or inlaid face: the base material (a textures generator) shaded by the relief (sunk
    ground darker) and with light wood where the pattern inlays it."""
    gen, kw = base
    a = getattr(textures, gen)(**kw)
    v, u = np.mgrid[0:size, 0:size].astype(np.float32)
    x = (u + 0.5) / size * width
    y = (v + 0.5) / size * height
    h, inlay = PATTERNS[pattern](x, y, width, height)
    h = np.clip(h, 0, 1).astype(np.float32)
    color = a[..., :3] * (0.66 + 0.34 * h)[..., None]
    lum = a[..., :3].mean(axis=2, keepdims=True)
    light = LIGHT_WOOD[None, None, :] * (0.85 + 0.3 * (lum / max(float(lum.mean()), 1e-3) - 1))
    color = color * (1 - inlay[..., None]) + light * inlay[..., None]
    height_ch = 0.15 + 0.7 * h + 0.05 * (a[..., 3] - 0.5) + 0.04 * inlay
    return np.concatenate([np.clip(color, 0, 1), height_ch[..., None]], axis=2).astype(np.float32)


def make_material(name, tex_dir):
    gen, kw, strength, rough, metal, double, _tile = lecterns.MATERIALS[name]
    if gen == "interlace":
        a = interlace(**kw)
    elif gen == "relief":
        a = relief(**kw)
    else:
        a = getattr(textures, gen)(**kw)
    cpath = os.path.join(tex_dir, f"{name}_color.webp")
    npath = os.path.join(tex_dir, f"{name}_normal.webp")
    save_webp(f"{name}_color", a[..., :3], cpath)
    save_webp(f"{name}_normal", textures.normal_map(a[..., 3], strength), npath, colorspace="Non-Color")
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = not double  # glTF doubleSided: the cloth is seen from both sides
    nt = mat.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    c = _tex_node(nt, load_image(cpath, "sRGB"), "UVMap", -400, 300)
    nt.links.new(c.outputs["Color"], p.inputs["Base Color"])
    n = _tex_node(nt, load_image(npath, "Non-Color"), "UVMap", -400, -100)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "UVMap"
    nm.location = (-150, -100)
    nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    return mat


def build(period, out_dir):
    lec = lecterns.build(period)
    clear_scene()
    tex_dir = os.path.join(out_dir, ".textures", period)  # intermediate, embedded in the glb
    os.makedirs(tex_dir, exist_ok=True)
    by_mat = {}
    for m in lec.meshes:
        if m.uvs is None:
            m = geom.box_uv(m, lecterns.MATERIALS[m.material][6])
        by_mat.setdefault(m.material, []).append(m)
    objs = []
    for name in sorted(by_mat):
        ob, stats = blender_mesh(f"lectern_{period}_{name}", by_mat[name])
        ob.data.materials.append(make_material(name, tex_dir))
        objs.append(ob)
        print(f"[lectern] {period} {name}: {stats['tris']} tris", flush=True)
    glb = os.path.join(out_dir, f"{period}.glb")
    export_glb(objs, glb)
    man = lecterns.manifest(lec)
    man["period"] = period
    man["source"] = lecterns.source_hash(period)
    man["blender"] = bpy.app.version_string
    with open(os.path.join(out_dir, f"{period}.json"), "w") as f:
        json.dump(man, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"[lectern] {period}: {os.path.getsize(glb)} bytes", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(argv) != 2:
        print("usage: blender -b --python build_lectern.py -- <period|all> <out_dir>", file=sys.stderr)
        sys.exit(2)
    out = os.path.abspath(argv[1])
    os.makedirs(out, exist_ok=True)
    for p in (sorted(lecterns.DESIGNS) if argv[0] == "all" else [argv[0]]):
        build(p, out)
    print("[lectern] OK", flush=True)


if __name__ == "__main__":
    main()
