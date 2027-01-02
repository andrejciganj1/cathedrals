"""Builds a church in Blender: objects, textures, baked indirect light, glb export, manifest.

Run: blender -b --factory-startup --python-exit-code 1 --python tools/blender/build_church.py -- <id> <out_dir> [--quick | --preview] [--full-light] [--cpu] [--no-glass-cache]

`--quick` bakes with few samples into small lightmaps, for iteration only (never commit its output;
its manifest says `"quick": true` and check_build rejects it without --allow-quick).
`--preview` skips the bake (no lightmaps, no interiorAmbient; manifest `"preview": true`): geometry,
textures, glass and the glb in seconds, for iterating on shapes. The page lights a preview church live
(`?preview`, src/world/preview.js). Preview output goes to models-preview/ (tools/preview.py), never models/.
`--cpu` allows baking on the CPU; without it, a missing Metal GPU is an error.
Experiment flags (bake-speed tests, never for committed models): `--batched` bakes all objects of a pass in one
call, `--samples-scale=X` multiplies the full bake's sample counts, `--sun-samples-scale=X` those of the sun
direct pass only, `--seed=N` sets the Cycles seed.
`--full-light` bakes all light, the sun's direct light included, for the sun standing still at
TUNING.sun.hour (manifest `"lighting": "full"`, log-encoded lightmaps, a baked ground apron; see the
"full light" section below and fulllight.py). The page adds no live sun to such a church. Without it
the build is unchanged (everything below describes that default).

Output in <out_dir>: <id>.glb, manifest.json, lightmaps/<mesh>.webp, glass/<window id>.webp.
Objects (and their meshes, same name): `<id>_<material>` for each opaque material, lightmapped;
`<id>_glass_<window id>` for each window pane, not lightmapped. glTF material names are the
church material names.

Lightmaps hold all light except the live sun's direct light: the sun's indirect light plus the sky's
direct and indirect light. Encoding (also in manifest.lightmapEncoding):
- value = irradiance relative to the bake sun's perpendicular irradiance (sun strength 1);
- per mesh: stored linear = E * 0.9 / p99(E), sRGB-encoded 8-bit WebP; manifest intensity = p99 / 0.9;
- three.js r160 with renderer.useLegacyLights = false (the r160 default): texture.colorSpace =
  SRGBColorSpace, texture.flipY = false, texture.channel = 1 (TEXCOORD_1), material.lightMap = texture,
  material.lightMapIntensity = intensity * S, S = the DirectionalLight intensity standing for the bake sun.
Glass textures (manifest.glassTextureEncoding): sRGB 8-bit WebP, rows top first, texture.flipY = false.
In glTF terms (the exporter stores v_gltf = 1 - v_blender) the pane's TEXCOORD_0 (0,0) is window
corner 3 (top left seen from inside), u runs toward corner 2 (top right) and v runs down toward
corner 0 (bottom left); image row 0 is v = 0, the window top. Black outside the arch shape.
Lightmapped meshes: `<id>_<material>` (the whole object, or its bright part) and `<id>_<material>_dim`
(faces at most 1/8 of the object's p99 brightness), each with its own map; both use the one glTF
material `<material>`, so the page must clone the material per mesh before setting lightMap.
Bake sun (manifest.bakeSun): elevation 50, azimuth 180 in degrees clockwise from north, where north
is Blender +y = three.js -z (so the sun stands due south, +z in three.js); colour SUN_COLOR (linear).
Opaque materials are single sided (glTF doubleSided false); glass is double sided.
Stained windows (ruling R20) are tinted transmitters in the bake: a bake-only copy of each stained pane
with a Transparent BSDF in the glass's mean colour at luminance glass_pattern.BAKE_TRANSMITTANCE (clear
windows stay open holes); the copies are not exported.
manifest.interiorAmbient (ruling R18b): the area-weighted median irradiance (Rec. 709 luminance, same unit
as the lightmaps) of the visible lightmapped faces whose centre, HIDDEN_OFFSET in front of the face, lies
in an interior box; sampled at each face's lightmap uv centroid from the smoothed bake, before encoding.
Objects of the furnishing materials (furnish.FURNISHING_MATERIALS: altars, wood, frontals, metal, linen)
take no part in that median (ruling R24), so furniture does not move the exposure calibration.
"""
from __future__ import annotations

import importlib
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import check_build  # noqa: E402
import church as church_mod  # noqa: E402
import fulllight  # noqa: E402
import furnish  # noqa: E402
import geom  # noqa: E402
import glass_pattern  # noqa: E402
import glass_panel  # noqa: E402
import slab_glass  # noqa: E402
import kit as kit_mod  # noqa: E402
import textures  # noqa: E402
import scanload  # noqa: E402
from smoothing import dilate, masked_diffuse, smooth_lightmap  # noqa: E402
import weather  # noqa: E402
import inputs  # noqa: E402

textures.SCAN_LOADER = scanload.blender_loader  # CC0 scans (assets/cc0) for the texture recipes

# bake: same sun as TUNING.sun.bakeElevationDeg / bakeAzimuthDeg (degrees clockwise from north, north = +y)
SUN_ELEVATION = 50.0
SUN_AZIMUTH = 180.0
SUN_STRENGTH = 1.0  # irradiance unit: the lightmap is relative to the sun's perpendicular irradiance
SUN_COLOR = (1.0, 0.97, 0.92)
# Single-scattering ("Nishita") sky, no sun disc. Its strength is set from Blender's own sky-to-sun ratio:
# with the disc on at 50 degrees, the disc gives about 123 (perpendicular) against the sky's ~9 on a level
# surface (probe in the Task 6 report), so strength 1/123 keeps that ratio to a sun of strength 1.
SKY_STRENGTH = 1.0 / 123.0
GROUND_COLOR = (0.16, 0.15, 0.11)  # linear albedo of the bake-only ground plane (earth and grass)
GROUND_SIZE = 600.0

SAMPLES = 128  # indirect pass (sun bounce + sky bounce), smoothed afterwards (smooth_lightmap)
DIRECT_SAMPLES = 64  # sky direct pass: the importance-sampled sky converges faster
QUICK_SAMPLES, QUICK_DIRECT_SAMPLES = 16, 8
DIFFUSE_BOUNCES = 4
TEXELS_PER_M = 30.0  # lightmap density target (about 3 cm) before clamping to MIN..MAX size
MIN_SIZE, MAX_SIZE = 1024, 2048
QUICK_MAX = 1024
ZONE_MIN_SIZE = 256  # smallest map of a church with light zones (Church.light_zone)
ZONE_DENSITY = {}  # object name -> texels per metre, filled by build() for such a church
HIDDEN_RAYS = 64  # hemisphere rays per face for the never-visible test
HIDDEN_OFFSET = 0.02  # m: rays start this far off the face
PAVED = 0.1  # m: an upward face this close to the ground is paving someone walks on, for the never-visible test
GROUND_CELL = 0.25  # m: the never-visible test asks once per cell whether the ground there is open to the sky
HIDDEN_STEP = 0.5  # m: spacing of the extra test points from a long face's centre toward its corners
HIDDEN_MAX_STEPS = 8  # at most this many per corner (spread evenly on a longer face): a hidden face costs
#                       HIDDEN_RAYS casts per point
BAKE_MARGIN = 4  # px each island is extended by
QUICK_BAKE_MARGIN = 1  # quick maps are small: 4 px margins would squeeze ~600-island objects to points
CORNER = math.cos(math.radians(75))  # faces meeting at a sharper corner get lightmap islands of their own
PERCENTILE = 99.0
TARGET = 0.9  # the 99th-percentile texel is stored at this (linear) value
WEBP_QUALITY = 85
SMOOTH_ANGLE = 35.0  # degrees: edges sharper than this stay hard

LIGHTMAP_ENCODING = {
    "unit": "irradiance relative to the bake sun's perpendicular irradiance (sun strength 1)",
    "includes": "sun indirect + sky direct + sky indirect; excludes sun direct (live in the page)",
    "transfer": "sRGB",
    "percentile": PERCENTILE,
    "target": TARGET,
    "bakeToIrradiance": "pi (Blender's DIFFUSE no-colour bake gives E / pi; stored values are E)",
    "decode": "linear = srgbToLinear(texel) * intensity",
    "scale": "per mesh: stored linear = irradiance * 0.9 / p99(irradiance); intensity = p99 / 0.9",
    "flipY": False,
    "uv": "TEXCOORD_1 (three.js texture.channel = 1)",
    "assumes": "three.js r160 with renderer.useLegacyLights = false (the default): the lightmap is irradiance, "
               "added to the punctual lights' irradiance and multiplied by Lambert albedo / pi",
    "meshes": "<id>_<material> is the whole object (part 'all') or its bright part (part 'bright'); "
              "<id>_<material>_dim (part 'dim') holds the faces at most 1/8 of the object's p99 brightness, "
              "with the same uv layout and its own map. Parts share one glTF material: clone it per mesh "
              "before setting lightMap",
    "threeJs": "texture.colorSpace = SRGBColorSpace, texture.flipY = false, texture.channel = 1, "
               "material.lightMapIntensity = intensity * (the DirectionalLight intensity that stands for the bake sun)",
}

GLASS_TEXTURE_ENCODING = {
    "transfer": "sRGB",
    "format": "8-bit RGB WebP, quality 90",
    "rows": "top first (the image top is the window top)",
    "flipY": False,
    "uv": "glTF TEXCOORD_0 of the pane: (0,0) at window corner 3 (top left seen from inside), u toward "
          "corner 2 (top right), v toward corner 0 (bottom left); image row 0 is v = 0 = the window top",
    "outside": "black (0,0,0) outside the arch shape",
    "pxPerM": glass_pattern.PX_PER_M,
}


def bake_sun_record():
    return {"elevationDeg": SUN_ELEVATION, "azimuthDeg": SUN_AZIMUTH,
            "azimuth": "degrees clockwise from north; north = Blender +y = three.js -z",
            "direction": [round(v, 6) + 0.0 for v in geom.to_three(sun_vector(SUN_ELEVATION, SUN_AZIMUTH))],
            "directionNote": "unit vector toward the sun, three.js church-local axes",
            "color": list(SUN_COLOR), "colorSpace": "linear", "strength": SUN_STRENGTH}


def log(*a):
    print("[build]", *a, flush=True)


# --- scene helpers ---

def clear_scene():
    # read_homefile, not read_factory_settings: resetting the preferences disables the user's
    # extensions, and Blender then removes their Python wheels from the shared
    # extensions/.local/site-packages (reported by another session: Bonsai's wheels went missing).
    # With --factory-startup the home file is the factory startup anyway.
    bpy.ops.wm.read_homefile(use_empty=True)


def use_cycles(samples, allow_cpu=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "METAL"
    except TypeError:  # not a Mac: no such device type
        if not allow_cpu:
            raise
    prefs.get_devices()
    metal = [d for d in prefs.devices if d.type == "METAL"]
    for d in prefs.devices:
        d.use = d.type == "METAL"  # GPU only: a hybrid CPU+GPU bake was slower and loaded every core
    if not metal:
        if not allow_cpu:
            raise RuntimeError("no Metal GPU device for Cycles; pass --cpu to bake on the CPU (slow)")
        log("WARNING: no Metal device, baking on the CPU (--cpu)")
    sc.cycles.device = "GPU" if metal else "CPU"
    log("devices", [(d.name, d.type, d.use) for d in prefs.devices])
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True  # note: Cycles bakes every sample regardless
    sc.cycles.max_bounces = DIFFUSE_BOUNCES
    sc.cycles.diffuse_bounces = DIFFUSE_BOUNCES
    sc.cycles.glossy_bounces = 0
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 4
    sc.cycles.sample_clamp_indirect = 0.0
    sc.cycles.seed = SEED
    log("cycles device", sc.cycles.device, "samples", samples)


def sun_vector(elevation, azimuth):
    """Unit vector toward the sun (Blender axes), azimuth clockwise from north (+y)."""
    e, a = math.radians(elevation), math.radians(azimuth)
    return (math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))


def add_lighting():
    sc = bpy.context.scene
    world = bpy.data.worlds.new("bake_sky")
    sc.world = world
    nt = world.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "SINGLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(SUN_ELEVATION)
    sky.sun_rotation = math.radians(-SUN_AZIMUTH)  # Cycles: sun xy = (-sin rot, cos rot)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = SKY_STRENGTH

    ld = bpy.data.lights.new("bake_sun", "SUN")
    ld.energy = SUN_STRENGTH
    ld.color = SUN_COLOR
    ld.angle = math.radians(0.53)
    sun = bpy.data.objects.new("bake_sun", ld)
    sun.rotation_mode = "QUATERNION"
    sun.rotation_quaternion = Vector(sun_vector(SUN_ELEVATION, SUN_AZIMUTH)).to_track_quat("Z", "Y")
    sc.collection.objects.link(sun)

    h = GROUND_SIZE / 2
    me = bpy.data.meshes.new("bake_ground")
    me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new("bake_ground", me)
    mat = bpy.data.materials.new("bake_ground")
    p = mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*GROUND_COLOR, 1.0)
    p.inputs["Roughness"].default_value = 1.0
    me.materials.append(mat)
    sc.collection.objects.link(ground)
    return sun, ground


# --- images ---

def _to_pixels(rgb, top_first):
    h, w = rgb.shape[:2]
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = rgb
    return px[::-1] if top_first else px


def save_webp(name, rgb, path, colorspace="sRGB", quality=WEBP_QUALITY, top_first=False):
    """Writes an (h, w, 3) array of 0..1 values as WebP, unchanged by colour management (byte image)."""
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(_to_pixels(rgb, top_first).ravel())
    img.file_format = "WEBP"
    img.filepath_raw = path
    img.save(quality=quality)
    bpy.data.images.remove(img)


def load_image(path, colorspace):
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = colorspace
    return img


# --- objects ---

def blender_mesh(name, meshes, uv_fn=None):
    """One Blender object from several geom meshes (concatenated, never welded across meshes).
    uvs: per face corner from the geom meshes (or `uv_fn(point)`). Returns (object, stats)."""
    verts, faces, uvs = [], [], []
    for m in meshes:
        base = len(verts)
        verts.extend(m.verts)
        faces.extend(tuple(i + base for i in f) for f in m.faces)
        for fi, f in enumerate(m.faces):
            if uv_fn is not None:
                uvs.extend(uv_fn(m.verts[k]) for k in f)
            else:
                uvs.extend(m.uvs[fi])
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", [c for p in uvs for c in p])
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    stats = clean_geometry(me)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(SMOOTH_ANGLE))
    me.update()
    return ob, stats


def _boundary_edges(bm):
    return sum(1 for e in bm.edges if e.is_boundary)


def _area(bm):
    return sum(f.calc_area() for f in bm.faces)


def clean_geometry(me, eps=1e-8):
    """Triangulate and remove zero-area triangles (collinear n-gon vertices) without opening holes."""
    bm = bmesh.new()
    bm.from_mesh(me)
    a0, b0 = _area(bm), _boundary_edges(bm)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    tris = len(bm.faces)
    degenerate = sum(1 for f in bm.faces if f.calc_area() < eps)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
    # dissolve_degenerate can leave n-gons where it merged slivers into neighbours
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method="BEAUTY",
                          ngon_method="BEAUTY")
    left = sum(1 for f in bm.faces if f.calc_area() < eps)
    if left:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < eps], context="FACES_ONLY")
    a1, b1 = _area(bm), _boundary_edges(bm)
    stats = {"tris": tris, "degenerate": degenerate, "removed": tris - len(bm.faces),
             "deleted_after_dissolve": left, "area_before": a0, "area_after": a1,
             "boundary_before": b0, "boundary_after": b1}
    bm.to_mesh(me)
    bm.free()
    if b1 > b0:
        raise RuntimeError(f"{me.name}: cleaning opened holes, boundary edges {b0} -> {b1}")
    if abs(a1 - a0) > 1e-4 * max(1.0, a0):
        raise RuntimeError(f"{me.name}: cleaning changed the area {a0:.4f} -> {a1:.4f}")
    return stats


# --- materials ---

def _tex_node(nt, img, uvname, x, y):
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    t.location = (x, y)
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = uvname
    uv.location = (x - 250, y)
    nt.links.new(uv.outputs["UV"], t.inputs["Vector"])
    return t


def make_material(name, tex_dir):
    """Principled material with base colour + normal textures (saved as WebP in tex_dir)."""
    gen, kw, strength, rough = textures.recipe(name)
    a = gen(**kw)
    cpath = os.path.join(tex_dir, f"{name}_color.webp")
    npath = os.path.join(tex_dir, f"{name}_normal.webp")
    save_webp(f"{name}_color", a[..., :3], cpath)
    save_webp(f"{name}_normal", textures.normal_map(a[..., 3], strength), npath, colorspace="Non-Color")
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True  # glTF doubleSided false: cheaper, and no back-face shadow acne
    nt = mat.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = rough
    c = _tex_node(nt, load_image(cpath, "sRGB"), "UVMap", -400, 300)
    nt.links.new(c.outputs["Color"], p.inputs["Base Color"])
    n = _tex_node(nt, load_image(npath, "Non-Color"), "UVMap", -400, -100)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "UVMap"
    nm.location = (-150, -100)
    nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    return mat


ARTWORK_ROUGHNESS = 0.6  # tempera and gilding under varnish


def make_artwork_material(name, image_path):
    """Principled material whose base colour is an artwork image (Church.artwork; e.g. the icon atlas)
    on the mesh's own uvs; no normal map. The glb embeds the image."""
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    nt = mat.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = ARTWORK_ROUGHNESS
    c = _tex_node(nt, load_image(image_path, "sRGB"), "UVMap", -400, 300)
    nt.links.new(c.outputs["Color"], p.inputs["Base Color"])
    return mat


def make_glass_material(name):
    if name not in textures.GLASS:
        raise KeyError(f"no glass recipe for material {name!r}")
    mat = bpy.data.materials.new(name)
    p = mat.node_tree.nodes["Principled BSDF"]
    if name == "glass_clear":
        p.inputs["Base Color"].default_value = (0.62, 0.70, 0.64, 1.0)
        p.inputs["Alpha"].default_value = 0.35
    else:
        p.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        p.inputs["Alpha"].default_value = 0.85
    p.inputs["Roughness"].default_value = 0.1
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False  # glass is seen from both sides (glTF doubleSided true)
    return mat


def make_bake_pane_material(name, tint):
    """Bake-only glass for a stained pane: transmits `tint` (per face) and reflects nothing."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (*tint, 1.0)
    nt.links.new(tr.outputs["BSDF"], nt.nodes["Material Output"].inputs["Surface"])
    return mat


def make_bake_pane_textured_material(name, image_path, mean):
    """Full-light bake glass for a stained pane: transmits the window's own glass image, so sun
    patches carry its pattern and colours (a single mean tint averages a mosaic to near grey). Per
    face the transmission is sqrt(clamp(texel * s)), s scaling the mean to luminance
    BAKE_TRANSMITTANCE as glass_pattern.bake_tint does (R20); black outside the arch and the lead
    lines block light. Uses the pane's uv layer (glass_pattern.pane_uv, image v = window height)."""
    lum = 0.2126 * mean[0] + 0.7152 * mean[1] + 0.0722 * mean[2]
    scale = glass_pattern.BAKE_TRANSMITTANCE / lum if lum > 0 else 0.0
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image(image_path, "sRGB")
    tex.interpolation = "Linear"
    tex.extension = "CLIP"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    comb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(tex.outputs["Color"], sep.inputs["Color"])
    for ch in ("Red", "Green", "Blue"):
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.use_clamp = True
        mul.inputs[1].default_value = scale
        root = nt.nodes.new("ShaderNodeMath")
        root.operation = "POWER"
        root.inputs[1].default_value = 0.5
        nt.links.new(sep.outputs[ch], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], root.inputs[0])
        nt.links.new(root.outputs["Value"], comb.inputs[ch])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(comb.outputs["Color"], tr.inputs["Color"])
    nt.links.new(tr.outputs["BSDF"], nt.nodes["Material Output"].inputs["Surface"])
    return mat


# --- lightmaps ---

def lightmap_size(area_m2, quick, density=None):
    """density: texels per metre of a light zone (Church.light_density), whose maps may be smaller than MIN_SIZE."""
    side = math.sqrt(max(area_m2, 1e-6)) * (density or TEXELS_PER_M) * 1.3  # 1.3: packing and margin overhead
    size = ZONE_MIN_SIZE if density else MIN_SIZE
    while size < side and size < MAX_SIZE:
        size *= 2
    return min(size, QUICK_MAX) if quick else size


def _hemisphere(n):
    """n fixed, roughly uniform directions on the +z hemisphere (Fibonacci spiral), z >= 0.05."""
    out = []
    golden = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 0.05 + 0.95 * (i + 0.5) / n
        r = math.sqrt(1 - z * z)
        out.append(Vector((r * math.cos(i * golden), r * math.sin(i * golden), z)))
    return out


def _scene_bvh(objs, ground_z=0.0, ground=True):
    """BVH of the given objects plus (by default) the bake ground plane (world = mesh coordinates)."""
    from mathutils.bvhtree import BVHTree
    verts, polys = [], []
    for ob in objs:
        base = len(verts)
        verts.extend(v.co.copy() for v in ob.data.vertices)
        polys.extend([base + i for i in p.vertices] for p in ob.data.polygons)
    if ground:
        h = GROUND_SIZE / 2
        base = len(verts)
        verts.extend(Vector(v) for v in ((-h, -h, ground_z), (h, -h, ground_z), (h, h, ground_z), (-h, h, ground_z)))
        polys.append([base, base + 1, base + 2, base + 3])
    return BVHTree.FromPolygons(verts, polys)


LEDGE_REACH = 6.0  # m: how far up a wall looks for something projecting over it
LEDGE_CELL = 0.1   # m: texels of one cell share a ray


def ledge_finder(objs):
    """weather.factor's ctx "ledge": metres from each wall point up to the underside that projects over it, from a
    ray that starts 6 cm in front of the wall; inf when nothing is within LEDGE_REACH."""
    bvh = _scene_bvh(objs, ground=False)
    up = Vector((0.0, 0.0, 1.0))

    def ledge(P, N):
        if len(P) == 0:
            return np.zeros(0, np.float32)
        key = np.round(np.concatenate([P / LEDGE_CELL, N * 4], 1)).astype(np.int32)
        _, first, cell = np.unique(key, axis=0, return_index=True, return_inverse=True)
        top = np.full(len(first), np.inf, np.float32)
        for k, i in enumerate(first):
            hit = bvh.ray_cast(Vector((P[i] + 0.06 * N[i]).tolist()), up, LEDGE_REACH)
            if hit[0] is not None:
                top[k] = hit[0].z
        return np.maximum(top[cell.reshape(-1)] - P[:, 2], 0.0)
    return ledge


def _keep_faces(ob, keep):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep[f.index]], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


DIM_SPLIT = 8.0  # faces at most 1/8 of the object's p99 go to the "_dim" lightmap (about 3 more bits)
DIM_MIN_AREA = 20.0  # m2 of visible faces each part needs, else the object stays whole


FOOTPRINT_REACH = 1.0  # px: texels whose centre lies within this of a face's uv triangle belong to it


def face_maxima(ob, lum, hidden, reach=FOOTPRINT_REACH):
    """Per face, the brightest texel of `lum` in its lightmap footprint: every texel whose centre lies
    within `reach` px of one of the face's uv triangles (bilinear filtering reads that far). Hidden
    faces get -1."""
    h, w = lum.shape
    me = ob.data
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers["Lightmap"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2) * np.array([w, h], np.float32)
    out = np.full(len(me.polygons), -1.0)
    for p in me.polygons:
        if hidden[p.index]:
            continue
        pts = uv[list(p.loop_indices)]
        best = 0.0
        for k in range(1, len(pts) - 1):
            tri = np.array([pts[0], pts[k], pts[k + 1]], np.float64)
            lo = np.floor(tri.min(0) - reach - 0.5).astype(int)
            hi = np.ceil(tri.max(0) + reach).astype(int)
            x0, y0 = max(lo[0], 0), max(lo[1], 0)
            x1, y1 = min(hi[0], w - 1), min(hi[1], h - 1)
            if x1 < x0 or y1 < y0:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            area2 = (tri[1, 0] - tri[0, 0]) * (tri[2, 1] - tri[0, 1]) - (tri[2, 0] - tri[0, 0]) * (tri[1, 1] - tri[0, 1])
            if abs(area2) < 1e-9:
                inside = np.ones_like(xs, bool)  # degenerate: its whole (tiny) box
            else:
                sgn = 1.0 if area2 > 0 else -1.0
                inside = np.ones_like(xs, bool)
                for i in range(3):
                    (ax, ay), (bx, by) = tri[i], tri[(i + 1) % 3]
                    ln = math.hypot(bx - ax, by - ay)
                    if ln < 1e-12:
                        continue
                    d = sgn * ((bx - ax) * (ys - ay) - (by - ay) * (xs - ax)) / ln  # >= 0 inside
                    inside &= d >= -reach
            if inside.any():
                best = max(best, float(lum[y0:y1 + 1, x0:x1 + 1][inside].max()))
        out[p.index] = best
    return out


def hidden_faces(objs, interiors, ground_z=0.0, tol=0.3):
    """Per object, a list of booleans: True for a face no player can see. A point HIDDEN_OFFSET in
    front of the face is seen when it lies in an interior box (expanded by `tol`), or when one of
    HIDDEN_RAYS hemisphere rays from it escapes the church (hits nothing), reaches open ground (ground from which a ray escapes too) or, before its hit, crosses
    an interior box (ruling R21: the player can stand in the box and look back along the ray). A face
    is hidden when its centre and its corners (pulled 5 cm in) are all unseen: faces inside other
    solids (contact faces, wall tops in roof slabs, vault ends in walls) and sealed spaces such as
    the attic over the vaults. Enclosed interior faces far from any box (slanted apse facets) are
    seen through the boxes in front of them. Glass is left out, so window openings count as open."""
    bvh = _scene_bvh(objs, ground_z)
    dirs = _hemisphere(HIDDEN_RAYS)
    boxes = [(tuple(lo), tuple(hi)) for lo, hi in interiors]

    def in_box(p):
        return any(lo[0] - tol <= p.x <= hi[0] + tol and lo[1] - tol <= p.y <= hi[1] + tol
                   and lo[2] - tol <= p.z <= hi[2] + tol for lo, hi in boxes)

    open_cells = {}

    def ground_open(hit):
        """Can anyone stand at this point of the ground? Yes when a ray from it escapes the church.
        The ground inside a sealed hollow (a tower's shell, a pier's core) is closed: without this
        test the whole inside of the Romanesque towers counted as seen (320 m2 of lightmap). The
        ground inside the church is covered by the interior boxes. Kept per GROUND_CELL."""
        key = (round(hit.x / GROUND_CELL), round(hit.y / GROUND_CELL))
        if key not in open_cells:
            o = Vector((hit.x, hit.y, max(hit.z, ground_z) + HIDDEN_OFFSET))
            open_cells[key] = any(bvh.ray_cast(o, d)[0] is None for d in dirs)
        return open_cells[key]

    def point_seen(o, q):
        if o.z < ground_z:
            return False  # below the ground: never seen
        if in_box(o):
            return True
        a = (o.x, o.y, o.z)
        for d in dirs:
            hit, up = bvh.ray_cast(o, q @ d)[:2]
            if hit is None:
                return True
            if abs(hit.z - ground_z) < 1e-4 or (up.z > 0.7 and abs(hit.z - ground_z) < PAVED):
                # the ray reaches open ground: someone standing there looks up along it. Without this
                # an underside whose rays all run down (an arch soffit at its crown, the bottom of an
                # overhanging base or corbel, a pocket under a statue's arm) got no lightmap and drew
                # black (for every material since 2026-12-07, before that for scanned figures only).
                # Paving on the ground counts too: the Early Christian atrium is walled in and paved, and
                # the crowns of its arches and the undersides of its capitals saw nothing else (2026-12-28)
                if ground_open(hit):
                    return True
                continue
            b = (hit.x, hit.y, hit.z)
            if any(geom.segment_hits_box(a, b, box) for box in boxes):
                return True
        return False

    out = {}
    for ob in objs:
        t0 = time.time()
        flags = []
        vs = ob.data.vertices
        for poly in ob.data.polygons:
            n, c = poly.normal, poly.center
            q = n.to_track_quat("Z", "Y")
            # the centre and each corner pulled 5 cm toward it: a face partly in view (a roof underside
            # running out under the eaves) stays visible. A long face also gets a point every
            # HIDDEN_STEP (at most HIDDEN_MAX_STEPS) on the way from the centre to each corner: the strips of wall over the Baroque
            # portal arch run 9 m up the frontispiece with their centre behind the inscription panel
            # and both ends behind the door frame and the entablature, and baked black in between.
            pts = [c]
            for i in poly.vertices:
                d = (c - vs[i].co).length
                pts.append(vs[i].co.lerp(c, min(0.5, 0.05 / d)) if d > 0 else c)
                steps = int(d / HIDDEN_STEP)
                step = HIDDEN_STEP if steps <= HIDDEN_MAX_STEPS else d / (HIDDEN_MAX_STEPS + 1)
                for k in range(1, min(steps, HIDDEN_MAX_STEPS) + 1):
                    pts.append(c.lerp(vs[i].co, k * step / d))
            # a scan's folds are narrower than HIDDEN_OFFSET (the point lands inside the far side
            # and the fold bakes black): a figure's face is also tried close to the surface
            fig = ob.name.endswith("_" + SCULPTURE_MATERIAL)
            offs = (HIDDEN_OFFSET, SCULPTURE_OFFSET) if fig else (HIDDEN_OFFSET,)
            flags.append(not any(point_seen(p + n * off, q) for off in offs for p in pts))
        out[ob.name] = flags
        log(f"hidden-face test {ob.name}: {len(flags)} faces, {time.time() - t0:.1f} s")
    return out


SCULPTURE_MATERIAL = "sculpture"  # scanned figures (tools/blender/statuary.py)
SCULPTURE_OFFSET = 0.003  # m: the second, closer start of the never-visible rays on a figure (hidden_faces)
FAN = 0.6  # how far a figure's sides are spread in its lightmap island (see _fan_uvs)


def _fan_uvs(me, hidden):
    """Lightmap uvs for scanned figures, per loop (flat list): one island per figure instead of the
    thousands smart_project cuts a scan into (6,506 islands collapsed to points in a --quick Gothic
    map). Every figure stands with its back to a wall, so each loose part is projected along the way
    it faces (the mean normal of its visible faces, kept level) onto the plane across it, spread by
    up to 1 + FAN round the part's middle from its front to its back: that opens the flanks, the top
    and the underside outward instead of folding them over the front or squashing them to a line."""
    n = len(me.vertices)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for p in me.polygons:
        vs = p.vertices
        r = find(vs[0])
        for v in vs[1:]:
            parent[find(v)] = r
    facing = {}
    for p in me.polygons:
        if not hidden[p.index]:
            f = facing.setdefault(find(p.vertices[0]), [0.0, 0.0])
            f[0] += p.normal.x * p.area
            f[1] += p.normal.y * p.area
    frame, box = {}, {}
    for r, (fx, fy) in facing.items():
        k = math.hypot(fx, fy)
        frame[r] = (fx / k, fy / k) if k > 1e-9 else (-1.0, 0.0)
    for v in me.vertices:
        r = find(v.index)
        fx, fy = frame.setdefault(r, (-1.0, 0.0))
        d, a, z = -(v.co.x * fx + v.co.y * fy), v.co.y * fx - v.co.x * fy, v.co.z  # depth, across, up
        b = box.get(r)
        box[r] = ((d, d, a, a, z, z) if b is None else
                  (min(b[0], d), max(b[1], d), min(b[2], a), max(b[3], a), min(b[4], z), max(b[5], z)))
    out = [0.0] * (2 * len(me.loops))
    for lp in me.loops:
        co = me.vertices[lp.vertex_index].co
        r = find(lp.vertex_index)
        fx, fy = frame[r]
        d0, d1, a0, a1, z0, z1 = box[r]
        d, a = -(co.x * fx + co.y * fy), co.y * fx - co.x * fy
        k = (1.0 + FAN * (d - d0) / max(d1 - d0, 1e-6)) * 0.01
        out[2 * lp.index] = (a - (a0 + a1) / 2) * k
        out[2 * lp.index + 1] = (co.z - (z0 + z1) / 2) * k
    # An undercut (a face turned away from the front: the underside of an arm, the far wall of a
    # fold) lands flipped on top of the faces in front of it and would bake over them. They are
    # returned too: unwrap_lightmap draws each together to its middle once the island is packed
    # (before, the packer and the gap check would take every one for an island), so it has no texels of its own and
    # shows the light of the surface in front of it.
    turn, areas = {}, []
    for p in me.polygons:
        ls = p.loop_indices
        (u0, v0), (u1, v1), (u2, v2) = ((out[2 * ls[i]], out[2 * ls[i] + 1]) for i in range(3))
        s = (u1 - u0) * (v2 - v0) - (u2 - u0) * (v1 - v0)
        areas.append(s)
        if not hidden[p.index]:
            r = find(p.vertices[0])
            turn[r] = turn.get(r, 0.0) + s
    undercut = [p.index for p in me.polygons
                if not hidden[p.index] and areas[p.index] * turn[find(p.vertices[0])] <= 0.0]
    return out, undercut


def _part_at_corners(me):
    """smart_project may put both sides of a corner in one island (each within its angle limit of the view between
    them), with no gap: the light of one side then shows on the other (a Gothic choir arch, 2026-12-31). Moves the
    faces beyond a corner away, so that the packer takes them for an island of their own."""
    from bpy_extras import bmesh_utils
    bm = bmesh.from_edit_mesh(me)
    layer = bm.loops.layers.uv["Lightmap"]
    for island in bmesh_utils.bmesh_linked_uv_islands(bm, layer):
        left, n = {f for f in island if not f.hide}, 0
        for first in sorted(left, key=lambda f: f.index):  # (in a fixed order: every build lays out the same map)
            if first not in left:
                continue
            left.discard(first)
            part, todo = [], [first]
            while todo:
                f = todo.pop()
                part.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g in left and f.normal.dot(g.normal) > CORNER:
                            left.discard(g)
                            todo.append(g)
            if n:
                for f in part:
                    for lp in f.loops:
                        lp[layer].uv.x += 1.5 * n
            n += 1
    bmesh.update_edit_mesh(me)


def unwrap_lightmap(ob, size, hidden, bake_margin):
    """Lightmap uvs: smart_project, then pack_islands, over the visible faces only; hidden faces get
    a zero-area uv point (no texels, so they cost no bake time). Both would follow the aspect of the
    material's image, and one far from square stretches the islands until they overlap (the 2:1 icon
    atlas, 2026-12-22), so the material is taken off meanwhile: the lightmap itself is square."""
    me = ob.data
    material, me.materials[0] = me.materials[0], None
    uv = me.uv_layers.get("Lightmap") or me.uv_layers.new(name="Lightmap")  # there already on a further try
    me.uv_layers.active = uv
    fanned, undercut = _fan_uvs(me, hidden) if ob.name.endswith("_" + SCULPTURE_MATERIAL) else (None, ())
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bm = bmesh.from_edit_mesh(me)
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        f.select_set(False)
    for f in bm.faces:  # hidden faces are hidden in edit mode too, so no uv operator sees them
        if hidden[f.index]:
            f.hide_set(True)
        else:
            f.select_set(True)
    bm.select_flush_mode()
    bmesh.update_edit_mesh(me)
    margin = (2 * bake_margin + 2) / size  # islands stay this far apart: two bake margins plus 2 empty px
    if fanned:
        bpy.ops.object.mode_set(mode="OBJECT")
        me.uv_layers["Lightmap"].data.foreach_set("uv", fanned)
        bpy.ops.object.mode_set(mode="EDIT")
    else:
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, margin_method="FRACTION",
                                 area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        _part_at_corners(me)
    # smart_project alone left ~11% of the map covered; repacking (any rotation, bounding boxes) reaches ~50-70%
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="ANY", scale=True, margin_method="FRACTION",
                            margin=margin, shape_method="AABB")
    bpy.ops.mesh.reveal(select=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    me.materials[0] = material
    data = me.uv_layers["Lightmap"].data
    corner = (1.0 - 0.5 / size, 1.0 - 0.5 / size)
    for p in me.polygons:
        if hidden[p.index]:
            for li in p.loop_indices:
                data[li].uv = corner
    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True
    return undercut


def collapse_undercuts(ob, undercut):
    """Draws each of a figure's undercut faces (_fan_uvs) together to its middle in the packed
    lightmap; after check_island_gaps, which would take the island for fragments."""
    data = ob.data.uv_layers["Lightmap"].data
    for i in undercut:
        ls = ob.data.polygons[i].loop_indices
        mid = (sum(data[li].uv[0] for li in ls) / len(ls), sum(data[li].uv[1] for li in ls) / len(ls))
        for li in ls:
            data[li].uv = mid


def check_island_gaps(ob, size, hidden, bake_margin):
    """Asserts that the packed lightmap islands (visible faces) stay apart by at least one empty
    texel after each is grown by the bake margin: their pixel bounding boxes, each expanded by
    bake_margin + 1, must not overlap. Returns (the smallest gap in px, the number of islands collapsed
    to a point, the number of islands, the share of the map their boxes fill)."""
    from bpy_extras import bmesh_utils
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    layer = bm.loops.layers.uv["Lightmap"]
    boxes, where = [], []  # where: faces and a face's middle, to name an island in an error
    for isl in bmesh_utils.bmesh_linked_uv_islands(bm, layer):
        if hidden[isl[0].index]:
            continue
        uvs = np.array([lp[layer].uv for f in isl for lp in f.loops]) * size
        boxes.append((*uvs.min(0), *uvs.max(0)))
        where.append((len(isl), [round(x, 2) for x in isl[0].calc_center_median()]))
    bm.free()
    b = np.array(boxes).reshape(-1, 4)
    # islands the packer collapsed to a point (tiny slivers) get no texels and take no part
    point = ((b[:, 2] - b[:, 0]) < 1e-3) & ((b[:, 3] - b[:, 1]) < 1e-3)
    where = [w for w, pt in zip(where, point) if not pt]
    b = b[~point]
    if len(b) == 0:  # every island collapsed (a --quick map too small for the object): nothing to check
        return float("inf"), int(point.sum()), len(point), 0.0
    e = bake_margin + 1.0
    x0, y0, x1, y1 = (b[:, k][:, None] for k in range(4))
    gap_x = np.maximum(x0.T - x1, x0 - x1.T)  # positive when apart in x
    gap_y = np.maximum(y0.T - y1, y0 - y1.T)
    gap = np.maximum(gap_x, gap_y)
    np.fill_diagonal(gap, np.inf)
    smallest = float(gap.min()) if len(b) > 1 else float("inf")
    if smallest < 2 * e - 1.0 - 1e-6:
        i, j = np.unravel_index(int(gap.argmin()), gap.shape)
        raise RuntimeError(f"{ob.name}: lightmap islands only {smallest:.2f} px apart (need {2 * e - 1:.0f}): "
                           f"{b[i].round(2).tolist()} ({where[i][0]} faces, one at {where[i][1]}) and {b[j].round(2).tolist()} "
                           f"({where[j][0]} faces, one at {where[j][1]}) of {len(b)} islands in {size} px")
    if b.min() < e - 1.0 or b.max() > size - e + 1.0:
        bad = b[(b.min(axis=1) < e - 1.0) | (b.max(axis=1) > size - e + 1.0)]
        raise RuntimeError(f"{ob.name}: a lightmap island reaches the map border: {bad[:5].round(2).tolist()}")
    share = float(((b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])).sum()) / size ** 2
    return smallest, int(point.sum()), len(point), share


MARGINS = {}  # object name -> its bake margin in px, when fit_lightmap chose a narrower one
FIT_SHARE, FIT_ISLANDS = 0.30, 100


def fit_lightmap(ob, area, hidden, quick):
    """Unwraps `ob` and returns (size, undercut faces, gap, point islands). Every island costs a gap of
    two bake margins, so an object of many small pieces (railings, grilles, chains, carving) shrinks to
    dots or to nothing at 4 px margins and bakes black: it gets narrower margins and a larger map until
    its islands fill FIT_SHARE of the map, or else the fullest map tried (2026-12-22)."""
    first = lightmap_size(area, quick, ZONE_DENSITY.get(ob.name))
    tries = [(first, BAKE_MARGIN)]
    if not quick:
        tries += [(size, 2) for size in (256, 512, 1024, 2048) if max(first, 1024 if ob.name not in ZONE_DENSITY else 0) <= size <= MAX_SIZE] + [(MAX_SIZE, 1)]
    results = []

    def attempt(size, margin):
        undercut = unwrap_lightmap(ob, size, hidden, margin)
        gap, n_point, n, share = check_island_gaps(ob, size, hidden, margin)
        results.append((share, size, margin))
        return (size, undercut, gap, n_point), n, share

    for size, margin in tries:
        out, n, share = attempt(size, margin)
        if n < FIT_ISLANDS or (share >= FIT_SHARE and not out[3]):
            break
    else:
        share, size, margin = max(results)
        if (size, margin) != tries[-1]:
            out, n, share = attempt(size, margin)
    MARGINS[ob.name] = margin
    if len(results) > 1:
        log(f"lightmap {ob.name}: {n} islands, so {size}px with {margin} px margins (they fill {share:.0%})")
    return out


BATCHED = False  # --batched: one bake call per pass for all objects (experiment: saves per-call scene setup)
SAMPLE_SCALE = 1.0  # --samples-scale=X: multiplies the full bake's sample counts (experiment)
SUN_SAMPLE_SCALE = 1.0  # --sun-samples-scale=X: multiplies the sun direct pass's samples only (experiment)
SEED = 0  # --seed=N: Cycles seed (experiment: two bakes differing only in noise)


def bake_pass(objs, images, pass_filter, samples, timings, label=None):
    """Bakes each object on its own (per-object timings); everything visible to render occludes.
    `label` names the pass in the timings (default: the pass filter)."""
    bpy.context.scene.cycles.samples = samples
    out = {}
    key = label or "+".join(sorted(pass_filter)).lower()
    if BATCHED and len(objs) > 1:
        mats = [ob.data.materials[0].name for ob in objs]
        if len(set(mats)) != len(mats):
            raise RuntimeError("batched bake: objects share a material, so their bake targets would collide")
        bpy.ops.object.select_all(action="DESELECT")
        for ob in objs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        t0 = time.time()
        bpy.ops.object.bake(type="DIFFUSE", pass_filter=pass_filter, uv_layer="Lightmap", margin=BAKE_MARGIN,
                            margin_type="ADJACENT_FACES", use_clear=True)
        dt = time.time() - t0
        timings.setdefault("_batched", {})[key] = round(dt, 1)
        log(f"bake {key} batched {len(objs)} objects: {samples} samples, {dt:.1f} s")
        for ob in objs:
            img = images[ob.name]
            a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
            img.pixels.foreach_get(a)
            out[ob.name] = a.reshape(img.size[1], img.size[0], 4).copy()
        return out
    for ob in objs:
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        t0 = time.time()
        bpy.ops.object.bake(type="DIFFUSE", pass_filter=pass_filter, uv_layer="Lightmap",
                            margin=MARGINS.get(ob.name, BAKE_MARGIN), margin_type="ADJACENT_FACES", use_clear=True)
        dt = time.time() - t0
        timings.setdefault(ob.name, {})[key] = round(dt, 1)
        log(f"bake {key} {ob.name}: {samples} samples, {dt:.1f} s")
        img = images[ob.name]
        a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(a)
        out[ob.name] = a.reshape(img.size[1], img.size[0], 4).copy()  # rgb + alpha (1 where written)
    return out


def srgb_encode(lin):
    lin = np.clip(lin, 0.0, 1.0)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)


def encode_lightmap(irr, covered, name="", all_hidden=False):
    """irradiance (h, w, 3) and coverage mask -> (sRGB-encoded 0..1 array, intensity)."""
    if not covered.any():
        if not all_hidden:
            raise RuntimeError(f"lightmap {name}: no covered texels although it has visible faces")
        return srgb_encode(irr), 1.0
    p = float(np.percentile(irr.mean(axis=2)[covered], PERCENTILE))
    if p <= 0.0:
        log(f"WARNING lightmap {name}: every covered texel is black")
        return srgb_encode(irr), 1.0
    p = max(p, 1e-6)
    scale = TARGET / p
    return srgb_encode(irr * scale), 1.0 / scale


LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def interior_face_samples(ob, irr, covered, hidden, interiors, without=()):
    """(irradiance, area) for each visible face whose centre, HIDDEN_OFFSET in front of it, lies in an
    interior box: the luminance of the smoothed irradiance, bilinear at the face's lightmap uv centroid
    over covered texels only. Faces in a box of `without` (a room with a brightness of its own) are left out."""
    h, w = covered.shape
    lum = irr @ LUMA
    me = ob.data
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers["Lightmap"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    out = []
    for p in me.polygons:
        if hidden[p.index]:
            continue
        o = p.center + p.normal * HIDDEN_OFFSET
        if not any(lo[0] <= o.x <= hi[0] and lo[1] <= o.y <= hi[1] and lo[2] <= o.z <= hi[2] for lo, hi in interiors):
            continue
        if any(lo[0] <= o.x <= hi[0] and lo[1] <= o.y <= hi[1] and lo[2] <= o.z <= hi[2] for lo, hi in without):
            continue
        u, v = uv[list(p.loop_indices)].mean(axis=0) * np.array([w, h], np.float32) - 0.5
        x0, y0 = int(math.floor(u)), int(math.floor(v))
        acc = wsum = 0.0
        for yy, wy in ((y0, 1 - (v - y0)), (y0 + 1, v - y0)):
            for xx, wx in ((x0, 1 - (u - x0)), (x0 + 1, u - x0)):
                if 0 <= xx < w and 0 <= yy < h and covered[yy, xx]:
                    acc += wx * wy * float(lum[yy, xx])
                    wsum += wx * wy
        if wsum > 1e-6:
            out.append((acc / wsum, p.area))
    return out


def bake_lightmaps(objs, out_dir, quick, sun, hidden, interiors):
    """Unwraps, bakes and stores the lightmaps. After the bake each object may be split by brightness:
    faces at most 1/DIM_SPLIT of its p99 move to `<name>_dim`, a copy with the same lightmap uvs and
    bake, stored as its own map normalised to its own range (the dim interior no longer shares 8
    bits with sunlit faces). Returns (lightmaps, stats, objects after splitting)."""
    os.makedirs(os.path.join(out_dir, "lightmaps"), exist_ok=True)
    images, timings, stats = {}, {}, {}
    for ob in objs:
        flags = hidden[ob.name]
        total = sum(p.area for p in ob.data.polygons)
        area = sum(p.area for p in ob.data.polygons if not flags[p.index])
        size, undercut, gap, n_point = fit_lightmap(ob, area, flags, quick)
        collapse_undercuts(ob, undercut)
        # alpha=True: use_clear clears to alpha 0 and the bake writes alpha 1 on every texel it
        # rasterises (faces plus margin), whatever the light; that is the coverage mask
        img = bpy.data.images.new(f"lm_{ob.name}", size, size, alpha=True, float_buffer=True)
        img.colorspace_settings.name = "Linear Rec.709"
        images[ob.name] = img
        mat = ob.data.materials[0]
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.name = "bake_target"
        node.image = img
        node.location = (-400, 700)
        mat.node_tree.nodes.active = node
        stats[ob.name] = {"islandGapPx": round(gap, 1), "pointIslands": n_point, "size": size, "visibleArea": round(area, 1), "hiddenArea": round(total - area, 1),
                          "hiddenFaces": sum(flags), "faces": len(flags)}
        log(f"lightmap {ob.name}: {size}px, visible {area:.0f} m2, hidden {total - area:.0f} m2 "
            f"({sum(flags)} of {len(flags)} faces)")
    s_ind, s_dir = (QUICK_SAMPLES, QUICK_DIRECT_SAMPLES) if quick else (SAMPLES, DIRECT_SAMPLES)
    indirect = bake_pass(objs, images, {"INDIRECT"}, s_ind, timings)
    sun.hide_render = True
    sky_direct = bake_pass(objs, images, {"DIRECT"}, s_dir, timings)
    sun.hide_render = False
    out, final, ambient_samples = {}, [], []
    for ob in objs:
        ind, dirc = indirect[ob.name], sky_direct[ob.name]
        covered = ind[..., 3] > 0.0
        if not np.array_equal(covered, dirc[..., 3] > 0.0):
            raise RuntimeError(f"lightmap {ob.name}: the two bake passes wrote different texels")
        irr = (ind[..., :3] + dirc[..., :3]) * math.pi  # DIFFUSE no-colour value is E / pi
        stray = (irr.max(axis=2) > 0) & ~covered
        if stray.any():
            raise RuntimeError(f"lightmap {ob.name}: {int(stray.sum())} lit texels outside the coverage mask")
        t0 = time.time()
        irr = smooth_lightmap(irr, covered)
        if furnish.measures_ambient(ob.data.materials[0].name):  # R24: furniture is excluded
            ambient_samples.extend(interior_face_samples(ob, irr, covered, hidden[ob.name], interiors))
        _, intensity = encode_lightmap(irr, covered, ob.name, all(hidden[ob.name]))
        stats[ob.name]["coverage"] = round(float(covered.mean()), 3)
        log(f"lightmap {ob.name}: smoothed in {time.time() - t0:.1f} s, covered {covered.mean():.1%} of the map")
        mat = ob.data.materials[0]
        mat.node_tree.nodes.remove(mat.node_tree.nodes["bake_target"])
        bpy.data.images.remove(images[ob.name])

        # brightness split, by each face's brightest footprint texel
        t0 = time.time()
        vals = face_maxima(ob, irr.max(axis=2), hidden[ob.name])
        areas = np.array([p.area for p in ob.data.polygons])
        p_all = intensity * TARGET
        dim = vals <= p_all / DIM_SPLIT  # hidden faces (-1) go with the dim part
        a_dim = float(areas[dim & (vals >= 0)].sum())
        a_bright = float(areas[~dim].sum())
        pieces = [(ob, intensity, "all")]
        if min(a_dim, a_bright) >= DIM_MIN_AREA:
            ob_dim = ob.copy()
            ob_dim.data = ob.data.copy()
            ob_dim.name = ob_dim.data.name = ob.name + "_dim"
            bpy.context.scene.collection.objects.link(ob_dim)
            _keep_faces(ob_dim, dim.tolist())
            _keep_faces(ob, (~dim).tolist())
            vis = dim & (vals >= 0)
            i_dim = max(float(vals[vis].max()), 1e-6) / TARGET  # the brightest dim texel stores 0.9
            # guard: no texel any dim face can sample may clip in the dim map
            hidden_dim = [h for h, k in zip(hidden[ob.name], dim) if k]
            check = face_maxima(ob_dim, irr.max(axis=2) / i_dim, hidden_dim)
            if check.max() > 1.0 + 1e-4:
                raise RuntimeError(f"{ob_dim.name}: a dim-part texel clips ({check.max():.3f} > 1)")
            stats[ob.name]["splitSeconds"] = round(time.time() - t0, 1)
            pieces = [(ob, intensity, "bright"), (ob_dim, i_dim, "dim")]
            log(f"split {ob.name}: {a_bright:.0f} m2 bright, {ob_dim.name}: {a_dim:.0f} m2 dim "
                f"(intensity {intensity:.4f} / {i_dim:.5f})")
            stats[ob_dim.name] = {"splitFrom": ob.name, "visibleArea": round(a_dim, 1)}
        grown = dilate(irr, covered)
        for piece, inten, part in pieces:
            rel = f"lightmaps/{piece.name}.webp"
            save_webp(f"lmw_{piece.name}", srgb_encode(grown / inten), os.path.join(out_dir, rel))
            out[piece.name] = {"file": rel, "intensity": float(f"{inten:.6g}"),
                               "material": piece.data.materials[0].name, "part": part}
            final.append(piece)
            log(f"lightmap {piece.name}: intensity {inten:.5f} ({part})")
    for name, t in timings.items():
        stats[name]["bakeSeconds"] = t
    if not ambient_samples:
        raise RuntimeError("no visible lightmapped face inside an interior box: cannot measure interiorAmbient")
    ambient = geom.weighted_median([v for v, _ in ambient_samples], [a for _, a in ambient_samples])
    log(f"interior ambient {ambient:.6g} over {len(ambient_samples)} faces, "
        f"{sum(a for _, a in ambient_samples):.0f} m2")
    return out, stats, final, ambient


# --- full light (--full-light, manifest lighting "full") ---
# The lightmaps hold all light: sun and sky, direct and indirect, for the sun standing still where the
# page's sun stands (TUNING.sun.hour, fulllight.sun_angles / sun_strength, the formulas of sim/sun.js).
# Three passes per object: indirect (sun and sky bounce), sky direct (sun hidden) and sun direct (sky
# off). The first two are noisy and smoothed as before; the sun pass is nearly noise-free and only
# lightly smoothed, so shadow edges stay at the texel scale. Stored log-encoded (fulllight.py). A ground
# apron around the church (bake ground with a hole where it lies) carries the church's shadow.

SUN_SAMPLES, QUICK_SUN_SAMPLES = 64, 8
SUN_SMOOTH_STEPS = 2  # masked diffusion on the sun pass: sigma ~0.9 texel, antialiases shadow edges
PROBE_SAMPLES = 256
PROBE_Z = 1000.0  # m: the sky probe floats far above everything
APRON_TEXELS_PER_M = 16.0  # about 6 cm: the tower's shadow edge 40 m away is ~35 cm soft (sun disc)
QUICK_APRON_TEXELS_PER_M = 4.0
APRON_MARGIN = 20.0  # m beyond the footprint and the shadow: sky occlusion by the walls has faded
APRON_BAND = 12.0  # m: the outer band blends to the page's exact open ground
APRON_MAX_PX = 2048
LOG_WEBP_QUALITY = 90
APRON_WEBP_QUALITY = 95  # smooth ground compresses well; finer codes keep the edge invisible
APRON_FLOOR_SKY = 0.25  # the apron's log floor, as a share of the open sky's irradiance

LIGHTMAP_ENCODING_FULL = {
    "unit": "irradiance relative to a sun of strength 1 at elevation 50 degrees (TUNING.sun.bakeElevationDeg), "
            "the unit of every lightmap",
    "includes": "everything: sun direct + sun indirect + sky direct + sky indirect, for the sun at bakeSun "
                "(TUNING.sun.hour); the page adds no live sun to this church",
    "transfer": "log2",
    "decode": "linear = intensity * 2^((texel - 1) * stops), per channel; texel = byte / 255, no sRGB curve",
    "scale": "per mesh: intensity = the brightest texel any of its faces samples (nothing clips); stops = log2 "
             "of intensity over the 0.5th percentile of the map's covered texels (min channel), clamped to "
             f"[{fulllight.MIN_STOPS:g}, {fulllight.MAX_STOPS:g}] (darker texels clamp there); the apron's floor "
             f"is {APRON_FLOOR_SKY:g} of the open sky's irradiance",
    "format": f"8-bit RGB WebP, quality {LOG_WEBP_QUALITY} (apron {APRON_WEBP_QUALITY})",
    "flipY": False,
    "uv": "TEXCOORD_1 (three.js texture.channel = 1)",
    "threeJs": "texture.colorSpace = NoColorSpace (the bytes are log values, not sRGB), texture.flipY = false, "
               "texture.channel = 1; the shader decodes as above (world/churches.js bakedSunMaterial) and "
               "skips the DirectionalLight",
    "assumes": "three.js r160 physical lights: the lightmap is irradiance, multiplied by Lambert albedo / pi",
    "meshes": "<id>_<material> (part 'all' or 'bright') and <id>_<material>_dim (part 'dim') as for sRGB maps, "
              "plus <id>_apron (part 'apron'): the ground around the church, see manifest.apron",
}

FULL_LIGHT_NOTE = ("lightmaps hold all light (lighting 'full'); the sky's strength is calibrated so its "
                   "irradiance on open level ground matches the page's TUNING.sky.groundIrradiance in "
                   "luminance (probe), and the apron's sky light is rescaled per channel to its tint")


def _ground_with_hole(rect, size=GROUND_SIZE):
    """The bake-only ground plane (GROUND_COLOR) as four quads around `rect` (x0, y0, x1, y1)."""
    h = size / 2
    x0, y0, x1, y1 = rect
    quads = [((-h, -h), (h, y0)), ((-h, y1), (h, h)), ((-h, y0), (x0, y1)), ((x1, y0), (h, y1))]
    verts, faces = [], []
    for (a, b), (c, d) in quads:
        k = len(verts)
        verts += [(a, b, 0), (c, b, 0), (c, d, 0), (a, d, 0)]
        faces.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new("bake_ground")
    me.from_pydata(verts, [], faces)
    ground = bpy.data.objects.new("bake_ground", me)
    mat = bpy.data.materials.new("bake_ground")
    p = mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*GROUND_COLOR, 1.0)
    p.inputs["Roughness"].default_value = 1.0
    me.materials.append(mat)
    bpy.context.scene.collection.objects.link(ground)
    return ground


def make_apron(cid, rect, density, name=None):
    """The ground apron: one level quad over `rect` (snapped outward to whole texels) at z = 0, ground
    albedo, single sided, with a planar lightmap uv over the whole map. Returns (object, rect, (w, h) px).
    name: the mesh's name (default `<cid>_apron`; the night's apron is `<cid>_apron_night`)."""
    name = name or f"{cid}_apron"
    x0, y0, x1, y1 = rect
    w = int(math.ceil((x1 - x0) * density))
    h = int(math.ceil((y1 - y0) * density))
    if w <= APRON_MAX_PX:
        x1 = x0 + w / density
    else:
        w = APRON_MAX_PX  # coarser texels instead of a bigger map
    if h <= APRON_MAX_PX:
        y1 = y0 + h / density
    else:
        h = APRON_MAX_PX
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0)], [], [(0, 1, 2, 3)])
    uv0 = me.uv_layers.new(name="UVMap")
    uv1 = me.uv_layers.new(name="Lightmap")
    for li, loop in enumerate(me.loops):
        x, y, _ = me.vertices[loop.vertex_index].co
        uv0.data[li].uv = (x / 4.0, y / 4.0)
        uv1.data[li].uv = ((x - x0) / (x1 - x0), (y - y0) / (y1 - y0))
    me.uv_layers.active = uv0
    uv0.active_render = True
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("ground_apron")
    mat.use_backface_culling = True
    p = mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*GROUND_COLOR, 1.0)
    p.inputs["Roughness"].default_value = 1.0
    p.inputs["Metallic"].default_value = 0.0
    me.materials.append(mat)
    return ob, (x0, y0, x1, y1), (w, h)


def sky_probe(sun, samples):
    """The bake sky's irradiance (linear rgb, bake units) on an open level surface: a small upward plane
    far above everything, baked DIRECT with the sun hidden (no indirect light reaches it)."""
    me = bpy.data.meshes.new("sky_probe")
    me.from_pydata([(-5, -5, PROBE_Z), (5, -5, PROBE_Z), (5, 5, PROBE_Z), (-5, 5, PROBE_Z)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="Lightmap")
    for li, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[li].uv = c
    ob = bpy.data.objects.new("sky_probe", me)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("sky_probe")
    me.materials.append(mat)
    img = bpy.data.images.new("lm_sky_probe", 8, 8, alpha=True, float_buffer=True)
    img.colorspace_settings.name = "Linear Rec.709"
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    mat.node_tree.nodes.active = node
    sun.hide_render = True
    res = bake_pass([ob], {ob.name: img}, {"DIRECT"}, samples, {}, label="sky probe")[ob.name]
    sun.hide_render = False
    cov = res[..., 3] > 0
    e = res[..., :3][cov].mean(axis=0) * math.pi
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.materials.remove(mat)
    bpy.data.images.remove(img)
    return tuple(float(v) for v in e)


def add_lighting_full(cid, lit, quick, probe_samples):
    """Sun and sky for the sun at TUNING.sun.hour, the sky's strength calibrated on a probe, the apron
    and the bake ground around it. Returns (sun, world background node, apron, info)."""
    az, el = fulllight.sun_angles(fulllight.HOUR)
    strength = fulllight.sun_strength(el)
    sc = bpy.context.scene
    world = bpy.data.worlds.new("bake_sky")
    sc.world = world
    nt = world.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "SINGLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(el)
    sky.sun_rotation = math.radians(-az)  # Cycles: sun xy = (-sin rot, cos rot)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = SKY_STRENGTH

    ld = bpy.data.lights.new("bake_sun", "SUN")
    ld.energy = strength
    ld.color = SUN_COLOR
    ld.angle = math.radians(0.53)
    sun = bpy.data.objects.new("bake_sun", ld)
    sun.rotation_mode = "QUATERNION"
    toward = fulllight.sun_vector(el, az)
    sun.rotation_quaternion = Vector(toward).to_track_quat("Z", "Y")
    sc.collection.objects.link(sun)

    probe0 = sky_probe(sun, probe_samples)
    k = fulllight.luminance(fulllight.sky_target()) / max(fulllight.luminance(probe0), 1e-12)
    bg.inputs["Strength"].default_value = SKY_STRENGTH * k
    probe = tuple(v * k for v in probe0)
    log(f"full light: sun az {az:.2f} el {el:.4f} strength {strength:.6f}; sky probe {probe0} at strength "
        f"{SKY_STRENGTH:.6g} -> x{k:.4f} = {probe}")

    pts = [tuple(v.co) for ob in lit for v in ob.data.vertices]
    rect = fulllight.apron_rect(pts, toward, APRON_MARGIN)
    apron, rect, px = make_apron(cid, rect, QUICK_APRON_TEXELS_PER_M if quick else APRON_TEXELS_PER_M)
    _ground_with_hole(rect)
    log(f"apron {rect[2] - rect[0]:.1f} x {rect[3] - rect[1]:.1f} m, lightmap {px[0]}x{px[1]}")
    info = {"azimuth": az, "elevation": el, "strength": strength, "toward": toward, "skyStrength": SKY_STRENGTH * k,
            "probe": probe, "rect": rect, "px": px}
    return sun, bg, apron, info


def log_encode_piece(irr, emax, floor):
    """(t array, stops) for one lightmap piece (fulllight.encode_log)."""
    stops = fulllight.log_stops(emax, floor)
    return fulllight.encode_log(irr, emax, stops), stops


def map_floor(irr, covered, emax):
    """The darkness floor of a map: the LOW_PERCENTILE of its covered texels' smallest channel, over
    texels not black (above emax / 2^MAX_STOPS: texels inside walls and under floors)."""
    lo = irr.min(axis=2)[covered]
    lo = lo[lo > emax * 2.0 ** -fulllight.MAX_STOPS]
    return float(np.percentile(lo, fulllight.LOW_PERCENTILE)) if lo.size else 0.0


def weather_context(c):
    """weather.factor's ctx for church c: interiors, flames, doorways, the main axis, the sanctuary."""
    lights = [tuple(p) for p in c.candles] + [tuple(p) for p in c.lamps]
    doors = [(c.door[0], c.door[1], c.door[2])] + [(d[0], d[1], d[2]) for d in c.side_doors]
    altar = c.sanctuary_points()
    x_to = max([p[0] for p in altar], default=c.door[0])
    return {"interiors": [(tuple(lo), tuple(hi)) for lo, hi in c.interiors], "lights": lights, "doors": doors,
            "axis": (c.door[0], x_to), "sanctuary": altar, "seed": sum(map(ord, c.id))}


def bake_geometry(objs, images, timings):
    """World position and normal per lightmap texel (Cycles POSITION and NORMAL bakes, 1 sample), as
    {name: (P (h, w, 3), N (h, w, 3), covered (h, w))}."""
    bpy.context.scene.cycles.samples = 1
    out = {}
    for ob in objs:
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        img = images[ob.name]
        w, h = img.size
        t0 = time.time()
        res = []
        for kind in ("POSITION", "NORMAL"):
            kw = {"normal_space": "OBJECT", "normal_r": "POS_X", "normal_g": "POS_Y", "normal_b": "POS_Z"} \
                if kind == "NORMAL" else {}
            bpy.ops.object.bake(type=kind, uv_layer="Lightmap", margin=0, use_clear=True, **kw)
            a = np.empty(w * h * 4, np.float32)
            img.pixels.foreach_get(a)
            res.append(a.reshape(h, w, 4).copy())
        pos, nor = res
        mw = np.array(ob.matrix_world, np.float32)
        P = pos[..., :3]  # POSITION bakes world coordinates
        n = (nor[..., :3] * 2 - 1) @ mw[:3, :3].T
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
        out[ob.name] = (P, n, nor[..., 3] > 0)
        timings.setdefault(ob.name, {})["geometry"] = round(time.time() - t0, 1)
    return out


def bake_lightmaps_full(objs, out_dir, quick, sun, bg, hidden, interiors, apron, info, wctx=None, night=None, rooms=()):
    """bake_lightmaps for full light: three passes, log encoding, and the apron. Same splitting, smoothing
    and interiorAmbient as bake_lightmaps. wctx: weather.factor's context (weather_context); the
    weathering multiplies each church texel's irradiance after the ambient is measured (the page shows
    albedo x lightmap, so it darkens the surface). Returns (lightmaps, stats, objects after splitting,
    ambient). night: {"church", "cid"} to bake the night light sets too (bake_night), on the same
    unwrap and after the day's passes, which it leaves untouched; filled with "sets" (manifest
    lightSets) and "apron" (the night apron's info). rooms: Church.rooms; each one's own day ambient goes
    to info["rooms"] and its faces take no part in the church's."""
    room_boxes = [b for _, boxes, _ in rooms for b in boxes]
    room_samples = {name: [] for name, _, _ in rooms}
    os.makedirs(os.path.join(out_dir, "lightmaps"), exist_ok=True)
    images, timings, stats = {}, {}, {}
    shared = {}  # light zones share a material, but each bakes into its own image: a copy each for the bake

    def target(ob, w, h):
        img = bpy.data.images.new(f"lm_{ob.name}", w, h, alpha=True, float_buffer=True)
        img.colorspace_settings.name = "Linear Rec.709"
        images[ob.name] = img
        mat = ob.data.materials[0]
        if ob.name in ZONE_DENSITY:
            shared[ob.name] = mat
            mat = ob.data.materials[0] = mat.copy()
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.name = "bake_target"
        node.image = img
        node.location = (-400, 700)
        mat.node_tree.nodes.active = node

    for ob in objs:
        flags = hidden[ob.name]
        total = sum(p.area for p in ob.data.polygons)
        area = sum(p.area for p in ob.data.polygons if not flags[p.index])
        size, undercut, gap, n_point = fit_lightmap(ob, area, flags, quick)
        collapse_undercuts(ob, undercut)
        target(ob, size, size)
        stats[ob.name] = {"islandGapPx": round(gap, 1), "pointIslands": n_point, "size": size, "visibleArea": round(area, 1),
                          "hiddenArea": round(total - area, 1), "hiddenFaces": sum(flags), "faces": len(flags)}
        log(f"lightmap {ob.name}: {size}px, visible {area:.0f} m2, hidden {total - area:.0f} m2 "
            f"({sum(flags)} of {len(flags)} faces)")
    target(apron, *info["px"])
    stats[apron.name] = {"size": list(info["px"]), "visibleArea": round((info["rect"][2] - info["rect"][0]) * (info["rect"][3] - info["rect"][1]), 1)}
    every = objs + [apron]
    geo = bake_geometry(objs, images, timings) if wctx is not None else {}
    if wctx is not None:
        wctx = {**wctx, "ledge": ledge_finder(objs)}
    s_ind, s_dir, s_sun = (QUICK_SAMPLES, QUICK_DIRECT_SAMPLES, QUICK_SUN_SAMPLES) if quick else (SAMPLES, DIRECT_SAMPLES, SUN_SAMPLES)
    if not quick and SAMPLE_SCALE != 1.0:
        s_ind, s_dir, s_sun = (max(1, round(n * SAMPLE_SCALE)) for n in (s_ind, s_dir, s_sun))
        log(f"samples scaled by {SAMPLE_SCALE}: indirect {s_ind}, sky direct {s_dir}, sun direct {s_sun}")
    if not quick and SUN_SAMPLE_SCALE != 1.0:
        s_sun = max(1, round(s_sun * SUN_SAMPLE_SCALE))
        log(f"sun samples scaled by {SUN_SAMPLE_SCALE}: sun direct {s_sun}")
    sky_strength = bg.inputs["Strength"].default_value
    indirect = bake_pass(every, images, {"INDIRECT"}, s_ind, timings, label="indirect")
    sun.hide_render = True
    sky_direct = bake_pass(every, images, {"DIRECT"}, s_dir, timings, label="sky direct")
    sun.hide_render = False
    bg.inputs["Strength"].default_value = 0.0
    sun_direct = bake_pass(every, images, {"DIRECT"}, s_sun, timings, label="sun direct")
    bg.inputs["Strength"].default_value = sky_strength
    nb = bake_night(objs, images, target, apron, quick, sun, night, timings, (s_ind, s_dir, s_sun)) if night else None
    if nb:
        night["sets"] = {fulllight.night_set(look): {"look": look, "lightmaps": {}, "ambient": [], "roomSamples": {name: [] for name, _, _ in rooms}} for look in fulllight.NIGHT_LOOKS}
        stats[nb["apron"].name] = {"size": list(nb["px"])}

    for ob in objs:
        if ob.name in shared:
            copy = ob.data.materials[0]
            ob.data.materials[0] = shared[ob.name]
            bpy.data.materials.remove(copy)

    def passes(name):
        ind, sdir, sund = indirect[name], sky_direct[name], sun_direct[name]
        covered = ind[..., 3] > 0.0
        if not (np.array_equal(covered, sdir[..., 3] > 0.0) and np.array_equal(covered, sund[..., 3] > 0.0)):
            raise RuntimeError(f"lightmap {name}: the bake passes wrote different texels")
        soft = (ind[..., :3] + sdir[..., :3]) * math.pi  # DIFFUSE no-colour value is E / pi
        sharp = sund[..., :3] * math.pi
        if (((soft + sharp).max(axis=2) > 0) & ~covered).any():
            raise RuntimeError(f"lightmap {name}: lit texels outside the coverage mask")
        return covered, smooth_lightmap(soft, covered), masked_diffuse(sharp, covered, SUN_SMOOTH_STEPS)

    out, final, ambient_samples = {}, [], []
    for ob in objs:
        t0 = time.time()
        covered, soft, sharp = passes(ob.name)
        irr = soft + sharp
        measures = furnish.measures_ambient(ob.data.materials[0].name)  # R24: furniture is excluded
        if measures:
            ambient_samples.extend(interior_face_samples(ob, irr, covered, hidden[ob.name], interiors, room_boxes))
            for name, boxes, _ in rooms:
                room_samples[name].extend(interior_face_samples(ob, irr, covered, hidden[ob.name], boxes))
        # the night's light on the same texels, per look (before weathering, as the day's)
        nirr = {}
        if nb:
            for look in fulllight.NIGHT_LOOKS:
                n = night_irradiance(nb, ob.name, look)
                if measures:
                    st = night["sets"][fulllight.night_set(look)]
                    st["ambient"].extend(interior_face_samples(ob, n, covered, hidden[ob.name], interiors, room_boxes))
                    for name, boxes, _ in rooms:
                        st["roomSamples"][name].extend(interior_face_samples(ob, n, covered, hidden[ob.name], boxes))
                nirr[look] = n
            del nb["moon"][ob.name], nb["fire"][ob.name]
        stats[ob.name]["coverage"] = round(float(covered.mean()), 3)
        if ob.name in geo:
            P, N, gcov = geo[ob.name]
            mult = np.ones_like(irr)
            m = covered & gcov
            mult[m] = weather.factor(P[m], N[m], ob.data.materials[0].name, wctx)
            irr = irr * mult
            nirr = {look: n * mult for look, n in nirr.items()}
            if os.environ.get("CATHEDRALS_WEATHER_DEBUG"):  # inspection only: texel positions, normals, factors
                np.savez_compressed(os.path.join(os.environ["CATHEDRALS_WEATHER_DEBUG"], f"{ob.name}.npz"),
                                    P=P[m], N=N[m], mult=mult[m])
            stats[ob.name]["weatherMin"] = round(float(mult[m].min()), 3) if m.any() else None
            stats[ob.name]["weatherMean"] = round(float(mult[m].mean()), 4) if m.any() else None
        mat = ob.data.materials[0]
        if ob.name not in shared:
            mat.node_tree.nodes.remove(mat.node_tree.nodes["bake_target"])
        bpy.data.images.remove(images[ob.name])

        # brightness split as in bake_lightmaps (faces at most 1/DIM_SPLIT of the p99 go to `_dim`)
        vals = face_maxima(ob, irr.max(axis=2), hidden[ob.name])
        nvals = {look: face_maxima(ob, n.max(axis=2), hidden[ob.name]) for look, n in nirr.items()}  # before the split
        areas = np.array([p.area for p in ob.data.polygons])
        p99 = float(np.percentile(irr.mean(axis=2)[covered], PERCENTILE)) if covered.any() else 0.0
        dim = vals <= p99 / DIM_SPLIT  # hidden faces (-1) go with the dim part
        vis = vals >= 0
        a_dim = float(areas[dim & vis].sum())
        a_bright = float(areas[~dim].sum())
        top = max(float(vals.max()), 1e-6)
        pieces = [(ob, top, "all")]
        if min(a_dim, a_bright) >= DIM_MIN_AREA:
            ob_dim = ob.copy()
            ob_dim.data = ob.data.copy()
            ob_dim.name = ob_dim.data.name = ob.name + "_dim"
            bpy.context.scene.collection.objects.link(ob_dim)
            _keep_faces(ob_dim, dim.tolist())
            _keep_faces(ob, (~dim).tolist())
            e_dim = max(float(vals[dim & vis].max()), 1e-6)
            pieces = [(ob, float(vals[~dim].max()), "bright"), (ob_dim, e_dim, "dim")]
            stats[ob_dim.name] = {"splitFrom": ob.name, "visibleArea": round(a_dim, 1)}
            log(f"split {ob.name}: {a_bright:.0f} m2 bright, {ob_dim.name}: {a_dim:.0f} m2 dim")
        floor = map_floor(irr, covered, top) if covered.any() else 0.0
        grown = dilate(irr, covered)
        for piece, emax, part in pieces:
            t, stops = log_encode_piece(grown, emax, floor)
            rel = f"lightmaps/{piece.name}.webp"
            save_webp(f"lmw_{piece.name}", t, os.path.join(out_dir, rel), colorspace="Non-Color", quality=LOG_WEBP_QUALITY)
            out[piece.name] = {"file": rel, "intensity": float(f"{emax:.6g}"), "stops": round(stops, 3),
                               "material": piece.data.materials[0].name, "part": part}
            final.append(piece)
            log(f"lightmap {piece.name}: intensity {emax:.5f}, {stops:.2f} stops ({part})")
        # the night sets: the day's pieces (the split is the day's), each look scaled to its own range
        sel_of = {"all": vis, "bright": ~dim, "dim": dim & vis}
        for look, n in nirr.items():
            name = fulllight.night_set(look)
            v = nvals[look]
            lum = n.mean(axis=2)[covered]
            lum = lum[lum > 0]
            cap = fulllight.NIGHT_CAP * float(np.median(lum)) if lum.size else 0.0
            ntop = max(float(v.max()), 1e-12)
            nfloor = map_floor(n, covered, min(ntop, cap) if cap > 0 else ntop) if covered.any() else 0.0
            ngrown = dilate(n, covered)
            os.makedirs(os.path.join(out_dir, "lightmaps", name), exist_ok=True)
            for piece, _, part in pieces:
                sel = sel_of[part]
                e = max(float(v[sel].max()) if sel.any() else 0.0, 1e-12)
                if cap > 0:
                    e = min(e, cap)
                t, stops = log_encode_piece(ngrown, e, nfloor)
                rel = f"lightmaps/{name}/{piece.name}.webp"
                save_webp(f"lmw_{piece.name}", t, os.path.join(out_dir, rel), colorspace="Non-Color", quality=LOG_WEBP_QUALITY)
                night["sets"][name]["lightmaps"][piece.name] = {
                    "file": rel, "intensity": float(f"{e:.6g}"), "stops": round(stops, 3),
                    "material": piece.data.materials[0].name, "part": part}
                log(f"lightmap {name} {piece.name}: intensity {e:.3g}, {stops:.2f} stops ({part})")
        del nirr, nvals
        log(f"lightmap {ob.name}: done in {time.time() - t0:.1f} s, covered {covered.mean():.1%} of the map")

    # the apron: sky light rescaled to the page's, plus the sun, blended to open ground at its edge
    covered, soft, sharp = passes(apron.name)
    w, h = info["px"]
    x0, y0, x1, y1 = info["rect"]
    xs = x0 + (np.arange(w) + 0.5) * (x1 - x0) / w
    ys = y0 + (np.arange(h) + 0.5) * (y1 - y0) / h
    gx, gy = np.meshgrid(xs, ys)  # image row 0 is v = 0 (bottom), i.e. y0
    weight = fulllight.edge_weight(gx, gy, info["rect"], APRON_BAND)
    open_rgb = fulllight.open_ground(info["strength"], info["elevation"])
    irr = fulllight.correct_apron(soft, sharp, info["probe"], open_rgb, weight)
    inner = weight >= 1.0
    far = (weight > 0) & (weight < 0.05)  # just inside the border: the bake should already be open ground
    raw = soft * (np.array(fulllight.sky_target()) / np.array(info["probe"])) + sharp
    mismatch = (raw[far].mean(axis=0) / np.array(open_rgb) - 1.0) if far.any() else np.zeros(3)
    emax = float(irr.max())
    # floor: a quarter of the open sky (the darkest ground beside a wall, in its shadow, sees about
    # half the sky); texels under the church clamp there unseen. Few stops keep the codes fine
    # (open ground is one code from its exact value, so the apron's edge does not show).
    t, stops = log_encode_piece(irr, emax, APRON_FLOOR_SKY * min(fulllight.sky_target()))
    rel = f"lightmaps/{apron.name}.webp"
    save_webp(f"lmw_{apron.name}", t, os.path.join(out_dir, rel), colorspace="Non-Color", quality=APRON_WEBP_QUALITY)
    out[apron.name] = {"file": rel, "intensity": float(f"{emax:.6g}"), "stops": round(stops, 3),
                       "material": apron.data.materials[0].name, "part": "apron"}
    stats[apron.name]["borderMismatch"] = [round(float(v), 4) for v in mismatch]
    stats[apron.name]["innerMin"] = round(float(irr[inner].mean(axis=1).min()), 5) if inner.any() else None
    log(f"apron: baked open ground at the border differs from the page's by {mismatch.round(4).tolist()} "
        f"(blended away over {APRON_BAND} m); {stops:.2f} stops")
    mat = apron.data.materials[0]
    mat.node_tree.nodes.remove(mat.node_tree.nodes["bake_target"])
    bpy.data.images.remove(images[apron.name])
    final.append(apron)
    if nb:
        night_apron(nb, night, out_dir)
        final.append(nb["apron"])
        for name, st in night["sets"].items():
            samples = st.pop("ambient")
            st["interiorAmbient"] = float(f"{geom.weighted_median([v for v, _ in samples], [a for _, a in samples]):.6g}")
            st["rooms"] = {room: float(f"{geom.weighted_median([v for v, _ in rs], [a for _, a in rs]):.6g}")
                           for room, rs in st.pop("roomSamples").items() if rs}
            log(f"{name}: interior ambient {st['interiorAmbient']}, rooms {st['rooms']}")

    for name, t_ in timings.items():
        if name.startswith("_"):
            log(f"bake seconds {name}: {t_}")
            continue
        stats.setdefault(name, {})["bakeSeconds"] = t_
    if not ambient_samples:
        raise RuntimeError("no visible lightmapped face inside an interior box: cannot measure interiorAmbient")
    ambient = geom.weighted_median([v for v, _ in ambient_samples], [a for _, a in ambient_samples])
    info["rooms"] = {name: float(f"{geom.weighted_median([v for v, _ in st], [a for _, a in st]):.6g}")
                     for name, st in room_samples.items() if st}
    if info["rooms"]:
        log(f"room ambients {info['rooms']}")
    log(f"interior ambient {ambient:.6g} over {len(ambient_samples)} faces, "
        f"{sum(a for _, a in ambient_samples):.0f} m2")
    return out, stats, final, ambient


# --- night (a church with `night`: a second, fully baked light state on the day's unwrap) ---
# After the day's three passes the same lightmap texels are baked again in two groups: the moon (the
# bake sun turned to the moon at strength 1, with a plain night sky calibrated on the probe to
# fulllight.NIGHT_SKY_SHARE of the moon's light on open ground) and the fires (a point light per candle,
# lamp and portal lantern, in candelas). Light adds up, so each look (fulllight.NIGHT_LOOKS) is the
# moon group times that look's moon strength plus the fires times fulllight.CANDELA; one bake serves
# every look. The night has its own ground apron (the low moon's shadow is longer than the sun's)
# and its own bake ground around it; the day's are hidden meanwhile. Everything made here is made
# after the day's passes, so they bake exactly what they baked without a night.

CANDLE_FLAME = 0.27  # m above a candle point (the candlestick's top): the wax (TUNING.candles.waxHeight) and half the flame
LAMP_FLAME = 0.03  # m above a lamp or lantern point (the flame's foot)
FIRE_RADIUS = 0.01  # m: a flame as a light source
FIRE_SMOOTH_STEPS = 2  # masked diffusion on the fires' direct pass, as the sun's


def point_probe(samples):
    """Irradiance (luminance) one metre under a white point light of 1 W, on a small level plane
    facing it, far above everything (DIRECT bake; the caller has switched every other light off)."""
    ld = bpy.data.lights.new("point_probe", "POINT")
    ld.energy = 1.0
    ld.shadow_soft_size = FIRE_RADIUS
    lamp = bpy.data.objects.new("point_probe_light", ld)
    lamp.location = (0.0, 0.0, PROBE_Z + 1.0)
    bpy.context.scene.collection.objects.link(lamp)
    me = bpy.data.meshes.new("point_probe")
    h = 0.05
    me.from_pydata([(-h, -h, PROBE_Z), (h, -h, PROBE_Z), (h, h, PROBE_Z), (-h, h, PROBE_Z)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="Lightmap")
    for li, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[li].uv = c
    ob = bpy.data.objects.new("point_probe", me)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("point_probe")
    me.materials.append(mat)
    img = bpy.data.images.new("lm_point_probe", 8, 8, alpha=True, float_buffer=True)
    img.colorspace_settings.name = "Linear Rec.709"
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    mat.node_tree.nodes.active = node
    res = bake_pass([ob], {ob.name: img}, {"DIRECT"}, samples, {}, label="point probe")[ob.name]
    e = float((res[..., :3][res[..., 3] > 0].mean(axis=0) * math.pi) @ LUMA)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.objects.remove(lamp, do_unlink=True)
    bpy.data.lights.remove(ld)
    bpy.data.materials.remove(mat)
    bpy.data.images.remove(img)
    return e


def fire_points(c):
    """(point, candelas, colour) of every light of church c at night: candles, lamps, portal lanterns
    and electric lamps (a church with those has electric lanterns too)."""
    fire, electric = fulllight.NIGHT_FIRE_COLOR, fulllight.NIGHT_ELECTRIC_COLOR
    out = [((x, y, z + CANDLE_FLAME), 1.0, fire) for x, y, z in c.candles]
    out += [((x, y, z + LAMP_FLAME), fulllight.NIGHT_LAMP, fire) for x, y, z in c.lamps]
    out += [((p[0], p[1], p[2] + LAMP_FLAME), fulllight.NIGHT_LANTERN, electric if c.electric else fire) for p in c.lanterns]
    out += [((x, y, z), cd, electric) for x, y, z, cd in c.electric]
    return out


def bake_night(objs, images, target, day_apron, quick, sun, night, timings, samples):
    """The night's passes (see above). Returns {"moon": {name: irradiance per unit of moon strength},
    "fire": {name: irradiance per candela unit}, "apron", "rect", "px", "probe" (the night sky on open
    level ground per unit of moon strength), "apronParts" (soft, sharp, fire of the apron)}."""
    s_ind, s_dir, s_sun = samples
    sc = bpy.context.scene
    c, cid = night["church"], night["cid"]
    t0 = time.time()
    day = (sc.world, sun.data.energy, tuple(sun.data.color), sun.rotation_quaternion.copy())
    az, el = fulllight.NIGHT_MOON_AZIMUTH, fulllight.NIGHT_MOON_ELEVATION
    toward = fulllight.sun_vector(el, az)
    sun.data.energy = 1.0
    sun.data.color = fulllight.NIGHT_MOON_COLOR
    sun.rotation_quaternion = Vector(toward).to_track_quat("Z", "Y")
    world = bpy.data.worlds.new("bake_night_sky")
    sc.world = world
    nbg = world.node_tree.nodes["Background"]
    nbg.inputs["Color"].default_value = (*fulllight.NIGHT_SKY_TINT, 1.0)
    nbg.inputs["Strength"].default_value = 1.0
    probe0 = sky_probe(sun, 16 if quick else PROBE_SAMPLES)
    want = fulllight.NIGHT_SKY_SHARE * math.sin(math.radians(el)) * fulllight.luminance(fulllight.NIGHT_MOON_COLOR)
    k = want / max(fulllight.luminance(probe0), 1e-12)
    nbg.inputs["Strength"].default_value = k
    probe = tuple(v * k for v in probe0)
    log(f"night: moon az {az:.1f} el {el:.1f}; sky probe {probe0} -> x{k:.5f} = {probe} per unit of moon")

    pts = [tuple(v.co) for ob in objs for v in ob.data.vertices]
    rect = fulllight.apron_rect(pts, toward, APRON_MARGIN)
    apron, rect, px = make_apron(cid, rect, QUICK_APRON_TEXELS_PER_M if quick else APRON_TEXELS_PER_M, name=f"{cid}_apron_night")
    day_ground = bpy.data.objects["bake_ground"]
    ground = _ground_with_hole(rect)
    day_apron.hide_render = day_ground.hide_render = True
    target(apron, *px)
    log(f"night apron {rect[2] - rect[0]:.1f} x {rect[3] - rect[1]:.1f} m, lightmap {px[0]}x{px[1]}")
    every = objs + [apron]

    indirect = bake_pass(every, images, {"INDIRECT"}, s_ind, timings, label="night indirect")
    sun.hide_render = True
    sky_direct = bake_pass(every, images, {"DIRECT"}, s_dir, timings, label="night sky direct")
    sun.hide_render = False
    nbg.inputs["Strength"].default_value = 0.0
    moon_direct = bake_pass(every, images, {"DIRECT"}, s_sun, timings, label="moon direct")
    moon, covered_of, parts = {}, {}, {}
    for ob in every:
        ind, sdir, md = indirect.pop(ob.name), sky_direct.pop(ob.name), moon_direct.pop(ob.name)
        covered = ind[..., 3] > 0.0
        covered_of[ob.name] = covered
        soft = smooth_lightmap((ind[..., :3] + sdir[..., :3]) * math.pi, covered)
        sharp = masked_diffuse(md[..., :3] * math.pi, covered, SUN_SMOOTH_STEPS)
        if ob is apron:
            parts["soft"], parts["sharp"] = soft, sharp
        else:
            moon[ob.name] = soft + sharp
    log(f"night: moon and sky baked in {time.time() - t0:.0f} s")

    # the fires: the moon and the sky off, a point light per flame, 1 candela = 1 unit
    t0 = time.time()
    sun.hide_render = True
    per_watt = point_probe(16 if quick else PROBE_SAMPLES)
    lamps = []
    for i, (p, cd, color) in enumerate(fire_points(c)):
        ld = bpy.data.lights.new(f"bake_fire_{i}", "POINT")
        ld.energy = cd / per_watt
        ld.color = color
        ld.shadow_soft_size = FIRE_RADIUS
        lamp = bpy.data.objects.new(f"bake_fire_{i}", ld)
        lamp.location = p
        sc.collection.objects.link(lamp)
        lamps.append(lamp)
    log(f"night: {len(lamps)} fires; a 1 W point light gives {per_watt:.6g} at 1 m")
    # an electric lamp shines through its glass: the glass casts no shadow in these passes
    glass = [ob for ob in objs if c.electric and ob.data.materials[0].name == c.electric_glass]
    for ob in glass:
        ob.visible_shadow = False
    fire_direct = bake_pass(every, images, {"DIRECT"}, s_sun, timings, label="fire direct")
    fire_indirect = bake_pass(every, images, {"INDIRECT"}, s_ind, timings, label="fire indirect")
    fire = {}
    for ob in every:
        fd, fi = fire_direct.pop(ob.name), fire_indirect.pop(ob.name)
        covered = covered_of[ob.name]
        f = masked_diffuse(fd[..., :3] * math.pi, covered, FIRE_SMOOTH_STEPS) + smooth_lightmap(fi[..., :3] * math.pi, covered)
        if ob is apron:
            parts["fire"] = f
        else:
            fire[ob.name] = f
    log(f"night: fires baked in {time.time() - t0:.0f} s")

    for ob in glass:
        ob.visible_shadow = True

    # back to the day's scene (nothing bakes after this, but the export must find it as it was)
    for lamp in lamps:
        ld = lamp.data
        bpy.data.objects.remove(lamp, do_unlink=True)
        bpy.data.lights.remove(ld)
    gm = ground.data.materials[0]
    bpy.data.objects.remove(ground, do_unlink=True)
    bpy.data.materials.remove(gm)
    day_apron.hide_render = day_ground.hide_render = False
    sun.hide_render = False
    sc.world, sun.data.energy, sun.data.color, sun.rotation_quaternion = day
    bpy.data.worlds.remove(world)
    mat = apron.data.materials[0]
    mat.node_tree.nodes.remove(mat.node_tree.nodes["bake_target"])
    bpy.data.images.remove(images.pop(apron.name))
    return {"moon": moon, "fire": fire, "apron": apron, "rect": rect, "px": px, "probe": probe, "apronParts": parts}


def night_irradiance(nb, name, look):
    """One object's night irradiance in a look: the moon group at the look's moon strength plus the fires."""
    return nb["moon"][name] * fulllight.night_moon(look) + nb["fire"][name] * fulllight.CANDELA


def night_apron(nb, night, out_dir):
    """Stores the night apron per look: the moon's part corrected to the page's night ground and blended
    to it at the border as the day's apron is, plus the fires' light (the lanterns' pools)."""
    apron = nb["apron"]
    w, h = nb["px"]
    x0, y0, x1, y1 = nb["rect"]
    xs = x0 + (np.arange(w) + 0.5) * (x1 - x0) / w
    ys = y0 + (np.arange(h) + 0.5) * (y1 - y0) / h
    gx, gy = np.meshgrid(xs, ys)
    weight = fulllight.edge_weight(gx, gy, nb["rect"], APRON_BAND)
    p = nb["apronParts"]
    night["apron"] = {"rect": nb["rect"], "px": nb["px"], "mesh": apron.name}
    for look in fulllight.NIGHT_LOOKS:
        name = fulllight.night_set(look)
        a = fulllight.night_moon(look)
        sky = fulllight.night_sky(look)
        irr = fulllight.correct_apron(p["soft"] * a, p["sharp"] * a, tuple(v * a for v in nb["probe"]),
                                      fulllight.night_open_ground(look), weight, target=sky)
        irr = irr + p["fire"] * fulllight.CANDELA * weight[..., None]
        emax = min(float(irr.max()), fulllight.NIGHT_CAP * float(np.median(irr.mean(axis=2))))
        t, stops = log_encode_piece(irr, emax, APRON_FLOOR_SKY * min(sky))
        rel = f"lightmaps/{name}/{apron.name}.webp"
        save_webp(f"lmw_{apron.name}", t, os.path.join(out_dir, rel), colorspace="Non-Color", quality=APRON_WEBP_QUALITY)
        night["sets"][name]["lightmaps"][apron.name] = {
            "file": rel, "intensity": float(f"{emax:.6g}"), "stops": round(stops, 3),
            "material": apron.data.materials[0].name, "part": "apron"}
        log(f"night apron {name}: intensity {emax:.3g}, {stops:.2f} stops")


def night_record(cid, night):
    """manifest.lightSets: per night look its lightmaps (the day's meshes, with the night apron in
    place of the day's), interior ambient and apron."""
    out = {}
    x0, y0, x1, y1 = night["apron"]["rect"]
    for name, st in night["sets"].items():
        look = st["look"]
        sky, open_rgb = fulllight.night_sky(look), fulllight.night_open_ground(look)
        out[name] = {
            "look": look, "lightmaps": st["lightmaps"], "interiorAmbient": st["interiorAmbient"],
            **({"rooms": st["rooms"]} if st.get("rooms") else {}),  # each room's own night ambient
            "apron": {"mesh": night["apron"]["mesh"], "min": [round(x0, 4), round(-y1, 4)], "max": [round(x1, 4), round(-y0, 4)],
                      "y": 0.0, "band": APRON_BAND, "open": [float(f"{v:.6g}") for v in open_rgb],
                      "shadowFloor": round(fulllight.luminance(sky) / fulllight.luminance(open_rgb), 6)},
        }
    return out


def full_sun_record(info):
    toward = info["toward"]
    return {"elevationDeg": round(info["elevation"], 6), "azimuthDeg": round(info["azimuth"], 6),
            "hour": fulllight.HOUR,
            "azimuth": "degrees clockwise from north; north = Blender +y = three.js -z",
            "direction": [round(v, 6) + 0.0 for v in geom.to_three(toward)],
            "directionNote": "unit vector toward the sun, three.js church-local axes",
            "color": list(SUN_COLOR), "colorSpace": "linear", "strength": round(info["strength"], 6),
            "strengthNote": "sim/sun.js sunStrength(elevationDeg): relative to a sun at 50 degrees",
            "includesDirect": True,
            "skyStrength": round(info["skyStrength"], 8), "skyProbe": [round(v, 6) for v in info["probe"]],
            "skyNote": FULL_LIGHT_NOTE}


def apron_record(cid, info):
    """manifest.apron, church-local three.js metres: min/max are [x, z] (z = -Blender y)."""
    x0, y0, x1, y1 = info["rect"]
    open_rgb = fulllight.open_ground(info["strength"], info["elevation"])
    return {"mesh": f"{cid}_apron", "min": [round(x0, 4), round(-y1, 4)], "max": [round(x1, 4), round(-y0, 4)],
            "y": 0.0, "band": APRON_BAND, "open": [round(v, 6) for v in open_rgb],
            "shadowFloor": round(fulllight.luminance(fulllight.sky_target()) / fulllight.luminance(open_rgb), 6),
            "note": "ground around the church, baked with all light; the page cuts this rectangle out of its "
                    "ground plane. Its outer `band` metres blend to `open` (the page's open ground: sky "
                    "groundIrradiance * groundTint plus the live sun on a level surface). Live shadows of "
                    "unbaked props scale it down to at most shadowFloor (sky share of open ground)"}


# --- glass ---

GLASS_WEBP_QUALITY = 90
GLASS_CACHE_VERSION = 1  # how a glass image is written (save_webp, _to_pixels)

def _glass_code_hash():
    """sha256 of what a glass image depends on besides its window: the pattern code (glass_pattern.py,
    glass_panel.py and kit.py's arch shapes), how the image is written (GLASS_WEBP_QUALITY, save_webp)
    and the Blender version that writes it. Raise GLASS_CACHE_VERSION when save_webp or _to_pixels changes."""
    import hashlib
    h = hashlib.sha256()
    for mod in (glass_pattern, glass_panel, kit_mod):
        with open(mod.__file__, "rb") as fh:
            h.update(fh.read())
    h.update(f"v{GLASS_CACHE_VERSION} q{GLASS_WEBP_QUALITY} blender {bpy.app.version_string}".encode())
    return h.hexdigest()[:16]


def window_textures(c, out_dir, cache_dir=None):
    """Glass image per window (glass/<id>.webp) and its mean linear colour. The patterns are drawn
    pixel by pixel in plain Python (22 minutes for the Gothic's 44 windows), so with `cache_dir` each
    image is kept there under a key of its inputs, the pattern code and how it is written
    (_glass_code_hash), and reused; --no-glass-cache draws every image again."""
    import shutil
    os.makedirs(os.path.join(out_dir, "glass"), exist_ok=True)
    code = _glass_code_hash() if cache_dir else None
    if cache_dir:
        os.makedirs(cache_dir, exist_ok=True)
    rels, means = {}, {}
    for w in c.windows:
        wm, hm = glass_pattern.window_size(w.corners)
        wp = max(8, int(round(wm * glass_pattern.PX_PER_M)))
        hp = max(8, int(round(hm * glass_pattern.PX_PER_M)))
        stained = w.glass == "stained"
        rel = f"glass/{w.id}.webp"
        dest = os.path.join(out_dir, rel)
        rels[w.id] = rel
        if cache_dir:
            key = f"{code}_{w.seed}_{wp}x{hp}_{w.shape}_{int(stained)}"
            if w.panel:
                key += "_" + glass_panel.cc0.image_sha(w.panel)[:16]
            if w.style:
                key += f"_{w.style}{slab_glass.code_sha()[:12]}"
            cached, meta = os.path.join(cache_dir, key + ".webp"), os.path.join(cache_dir, key + ".json")
            if os.path.exists(cached) and os.path.exists(meta):
                shutil.copyfile(cached, dest)
                with open(meta) as fh:
                    means[w.id] = tuple(json.load(fh))
                continue
        panel = None
        if w.panel:
            x0, y0, pw, ph = glass_pattern.panel_box(wp, hp, w.shape, glass_panel.aspect(w.panel))
            panel = (x0, y0, glass_panel.resample(glass_panel.load(w.panel), pw, ph))
        img = (slab_glass.pattern(w.seed, wp, hp) if w.style == "slab"
               else glass_pattern.pattern(w.seed, wp, hp, w.shape, stained, panel=panel))
        rgb = np.array(img, dtype=np.float32) / 255.0
        save_webp(f"glass_{w.id}", rgb, dest, top_first=True, quality=GLASS_WEBP_QUALITY)
        means[w.id] = glass_pattern.mean_linear(img)
        if cache_dir:
            shutil.copyfile(dest, cached)
            with open(meta, "w") as fh:
                json.dump(list(means[w.id]), fh)
    return rels, means


def _centre(points):
    n = len(points)
    return tuple(sum(p[a] for p in points) / n for a in range(3))


# --- export ---

# Blender's glTF exporter encodes positions (and normals) with meshopt's exponential filter at 12 bits,
# an exponent shared per vertex: about a 3 cm grid 30 to 60 m from the origin, 6 cm beyond. That
# collapsed thin furniture (a 3 cm panel into the wall behind it, a 1 cm offset on a rood) and made
# them flicker. 20 bits gives a 0.1 mm grid at 70 m. The exporter has no option for it, so the module
# constant is set before each export (deterministic; same Blender version recorded in the manifest).
MESHOPT_EXP_BITS = 20


def export_glb(objs, path):
    from io_scene_gltf2.io.exp import meshopt as gltf_meshopt
    if not hasattr(gltf_meshopt, "EXP_FILTER_BITS"):
        raise RuntimeError("glTF exporter changed: io_scene_gltf2.io.exp.meshopt.EXP_FILTER_BITS not found")
    gltf_meshopt.EXP_FILTER_BITS = MESHOPT_EXP_BITS
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_tangents=False, export_materials="EXPORT",
        export_image_format="WEBP", export_image_quality=WEBP_QUALITY, export_lights=False,
        export_cameras=False, export_animations=False, export_extras=False,
        export_meshopt_compression_enable=True, export_meshopt_extension="EXT_meshopt_compression")


def build(cid, out_dir, quick, allow_cpu=False, preview=False, glass_cache=None, full=False):
    """glass_cache: a directory to keep and reuse glass images in (None: draw them all).
    full: bake all light, the sun's direct light included (--full-light, manifest lighting "full")."""
    global BAKE_MARGIN
    if quick:
        BAKE_MARGIN = QUICK_BAKE_MARGIN
    t_start = time.time()
    mod = importlib.import_module(f"churches.{cid}")
    c = mod.build()
    if c.id != cid:
        raise RuntimeError(f"churches.{cid}.build() returned id {c.id!r}")
    man = church_mod.manifest(c)
    os.makedirs(out_dir, exist_ok=True)
    tex_dir = os.path.join(out_dir, ".textures")  # intermediate, embedded in the glb
    os.makedirs(tex_dir, exist_ok=True)

    clear_scene()
    if not preview:
        use_cycles(QUICK_SAMPLES if quick else SAMPLES, allow_cpu=allow_cpu)

    # group meshes: opaque by material, glass panes per window
    opaque, panes = {}, []
    for m in c.meshes:
        if m.material.startswith("glass_"):
            panes.append(m)
        else:
            opaque.setdefault(m.material, []).append(m)
    missing = [k for k in opaque if k not in textures.RECIPES and k not in c.artwork]
    if missing:
        raise KeyError(f"no texture recipe for materials {missing}; add them to textures.RECIPES")

    materials = {name: make_artwork_material(name, os.path.join(ROOT, c.artwork[name])) if name in c.artwork
                 else make_material(name, tex_dir) for name in sorted(opaque)}
    lit, removed = [], 0
    zoned = [(f"{cid}_{name}", name, opaque[name], None) for name in sorted(opaque)]
    if c.light_zone:
        zoned = [(f"{full_name}_{zone}" if zone else full_name, name, part, c.light_density[zone]) for full_name, name, meshes, _ in zoned
                 for zone, part in sorted(church_mod.split_zones(meshes, c.light_zone).items())]
    for ob_name, name, meshes, density in zoned:
        ob, st = blender_mesh(ob_name, meshes)
        if density:
            ZONE_DENSITY[ob.name] = density
        ob.data.materials.append(materials[name])
        lit.append(ob)
        removed += st["removed"]
        log(f"object {ob.name}: {len(meshes)} meshes, {st['tris']} tris, removed {st['removed']} "
            f"zero-area ({st['degenerate']} degenerate), boundary edges {st['boundary_before']} -> "
            f"{st['boundary_after']}, area {st['area_before']:.2f} -> {st['area_after']:.2f}")

    for w in c.windows:
        probs = glass_pattern.corner_problems(w.corners, w.inward)
        if probs:
            raise RuntimeError(f"window {w.id}: {'; '.join(probs)}")
    order = glass_pattern.match_panes([_centre(w.corners) for w in c.windows],
                                      [_centre(list(geom.bounds(p))) for p in panes])
    glass_objs, glass_mats = [], {}
    for w, k in zip(c.windows, order):
        pane = panes[k]
        mname = pane.material
        if mname not in glass_mats:
            glass_mats[mname] = make_glass_material(mname)
        ob, st = blender_mesh(f"{cid}_glass_{w.id}", [pane],
                              uv_fn=lambda p, w=w: glass_pattern.pane_uv(w.corners, p))
        ob.data.materials.append(glass_mats[mname])
        glass_objs.append(ob)
        removed += st["removed"]
    log(f"zero-area triangles removed: {removed}")

    t0 = time.time()
    glass, glass_means = window_textures(c, out_dir, glass_cache)
    log(f"window textures: {len(c.windows)} in {time.time() - t0:.1f} s")
    if preview:
        return export_preview(c, cid, man, out_dir, tex_dir, lit, glass_objs, glass, t_start)
    # stained windows transmit tinted light in the bake (R20); clear windows are open holes
    bake_panes = []
    for w, k in zip(c.windows, order):
        if w.glass != "stained":
            continue
        if full:
            # the window's own pattern and colours (the default bake keeps the mean tint, byte-stable)
            ob, _ = blender_mesh(f"bake_pane_{w.id}", [panes[k]],
                                 uv_fn=lambda p, w=w: glass_pattern.pane_uv(w.corners, p))
            ob.data.materials.append(make_bake_pane_textured_material(
                f"bake_pane_{w.id}", os.path.join(out_dir, glass[w.id]), glass_means[w.id]))
        else:
            tint = glass_pattern.bake_tint(glass_means[w.id])
            ob, _ = blender_mesh(f"bake_pane_{w.id}", [panes[k]], uv_fn=lambda p: (0.0, 0.0))
            ob.data.materials.append(make_bake_pane_material(f"bake_pane_{w.id}", tint))
        bake_panes.append(ob)
    log(f"bake-only stained panes: {len(bake_panes)} (transmittance {glass_pattern.BAKE_TRANSMITTANCE}, "
        f"{'textured' if full else 'mean tint'})")

    if full:
        sun, bg, apron, full_info = add_lighting_full(cid, lit, quick, 16 if quick else PROBE_SAMPLES)
    else:
        sun, ground = add_lighting()
    for ob in glass_objs:  # the exported panes take no part in the bake
        ob.hide_render = True
    t_bake = time.time()
    t0 = time.time()
    hidden = hidden_faces(lit, c.interiors)
    log(f"hidden-face test {time.time() - t0:.1f} s")
    if full:
        night = {"church": c, "cid": cid} if c.night else None
        lightmaps, bake_stats, lit, ambient = bake_lightmaps_full(lit, out_dir, quick, sun, bg, hidden, c.interiors,
                                                                  apron, full_info, weather_context(c), night,
                                                                  c.rooms)
    else:
        if c.light_zone:
            raise SystemExit("a church with light zones bakes only with --full-light")
        lightmaps, bake_stats, lit, ambient = bake_lightmaps(lit, out_dir, quick, sun, hidden, c.interiors)
    log(f"lightmaps total {time.time() - t_bake:.0f} s")
    for name, st in bake_stats.items():
        log("bake stats", name, st)
    for ob in glass_objs:
        ob.hide_render = False
    for ob in bake_panes:
        mat = ob.data.materials[0]
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.materials.remove(mat)
    extra = [sc for sc in bpy.data.scenes if sc != bpy.context.scene]
    for sc in extra:  # only the church scene may end up in the glb
        bpy.data.scenes.remove(sc)
    model = f"{cid}.glb"
    export_glb(lit + glass_objs, os.path.join(out_dir, model))

    out = dict(man)
    out["windows"] = [dict(w, texture=glass[w["id"]], mesh=f"{cid}_glass_{w['id']}") for w in man["windows"]]
    out["model"] = model
    out["source"] = church_mod.source_hash(man)  # covers church.manifest() only
    out["inputs"] = inputs.input_hashes()  # textures, weathering, CC0 assets (test_models_fresh)
    out["blenderVersion"] = bpy.app.version_string
    out["lightmaps"] = lightmaps
    out["interiorAmbient"] = float(f"{ambient:.6g}")
    if full:
        out["lighting"] = "full"
        for room in out.get("rooms", []):
            room["ambient"] = full_info["rooms"].get(room["id"])
        out["bakeSun"] = full_sun_record(full_info)
        out["apron"] = apron_record(cid, full_info)
        out["lightmapEncoding"] = LIGHTMAP_ENCODING_FULL
        if night:
            out["lightSets"] = night_record(cid, night)
            out["lightSetsNote"] = ("other fully baked light states on the same meshes and lightmap uvs (same encoding): "
                                    "the page loads one set's lightmaps in place of `lightmaps`, shows its apron mesh "
                                    "instead of the day's, and lights the open ground as manifest.night says")
    else:
        out["bakeSun"] = bake_sun_record()
        out["lightmapEncoding"] = LIGHTMAP_ENCODING
    out["glassTextureEncoding"] = GLASS_TEXTURE_ENCODING
    out["quick"] = bool(quick)
    with open(os.path.join(out_dir, "manifest.json"), "w") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    for f in os.listdir(tex_dir):
        os.remove(os.path.join(tex_dir, f))
    os.rmdir(tex_dir)

    errs = check_build.check(out_dir, cid, allow_quick=quick)
    total = check_build.total_bytes(out_dir, out)
    sizes = {"glb": os.path.getsize(os.path.join(out_dir, model)),
             "lightmaps": sum(os.path.getsize(os.path.join(out_dir, v["file"])) for v in lightmaps.values()),
             "lightSets": {k: sum(os.path.getsize(os.path.join(out_dir, v["file"])) for v in st["lightmaps"].values())
                           for k, st in (out.get("lightSets") or {}).items()},
             "glass": sum(os.path.getsize(os.path.join(out_dir, r)) for r in glass.values())}
    log("sizes", sizes)
    print(f"[build] total size {total} bytes ({total / check_build.MB:.2f} MB), "
          f"{time.time() - t_start:.0f} s", flush=True)
    return errs


def export_preview(c, cid, man, out_dir, tex_dir, lit, glass_objs, glass, t_start):
    """The --preview tail of build(): no bake, so no lightmaps, no uv1 and no interiorAmbient.
    The glb and then the manifest are written to temporary files and moved into place, so the page's
    live reload (which watches the manifest) never pairs a new manifest with a half-written glb, and a
    build that dies leaves the last good one."""
    model = f"{cid}.glb"
    tmp_glb = os.path.join(out_dir, f".{cid}.tmp.glb")
    export_glb(lit + glass_objs, tmp_glb)
    os.replace(tmp_glb, os.path.join(out_dir, model))
    out = dict(man)
    out["windows"] = [dict(w, texture=glass[w["id"]], mesh=f"{cid}_glass_{w['id']}") for w in man["windows"]]
    out["model"] = model
    out["source"] = church_mod.source_hash(man)
    out["inputs"] = inputs.input_hashes()
    out["blenderVersion"] = bpy.app.version_string
    out["lightmaps"] = {}
    out["bakeSun"] = bake_sun_record()  # the page checks its live sun against it
    out["glassTextureEncoding"] = GLASS_TEXTURE_ENCODING
    out["preview"] = True
    out["builtAt"] = time.time()  # changes on every build: the page's live reload watches it
    tmp_manifest = os.path.join(out_dir, ".manifest.tmp.json")
    with open(tmp_manifest, "w") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    os.replace(tmp_manifest, os.path.join(out_dir, "manifest.json"))
    for f in os.listdir(tex_dir):
        os.remove(os.path.join(tex_dir, f))
    os.rmdir(tex_dir)
    print(f"[build] preview {cid}: {os.path.getsize(os.path.join(out_dir, model)) / check_build.MB:.2f} MB glb, "
          f"{time.time() - t_start:.1f} s", flush=True)
    return []


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    quick = "--quick" in argv
    preview = "--preview" in argv
    allow_cpu = "--cpu" in argv
    full = "--full-light" in argv
    no_glass_cache = "--no-glass-cache" in argv
    global BATCHED, SAMPLE_SCALE, SUN_SAMPLE_SCALE, SEED
    BATCHED = "--batched" in argv
    for a in argv:
        if a.startswith("--samples-scale="):
            SAMPLE_SCALE = float(a.split("=", 1)[1])
        if a.startswith("--sun-samples-scale="):
            SUN_SAMPLE_SCALE = float(a.split("=", 1)[1])
        if a.startswith("--seed="):
            SEED = int(a.split("=", 1)[1])
    args = [a for a in argv if a not in ("--quick", "--cpu", "--preview", "--full-light", "--batched", "--no-glass-cache")
            and not a.startswith(("--samples-scale=", "--sun-samples-scale=", "--seed="))]
    if len(args) != 2 or (quick and preview) or (full and preview):
        print("usage: blender -b --python build_church.py -- <id> <out_dir> [--quick | --preview] [--full-light] [--cpu] [--no-glass-cache]",
              file=sys.stderr)
        sys.exit(2)
    # glass images are cached in .cache/glass (git-ignored), wherever the output goes
    cache = None if no_glass_cache else os.path.join(os.path.dirname(os.path.dirname(HERE)), ".cache", "glass")
    errs = build(args[0], os.path.abspath(args[1]), quick, allow_cpu, preview, cache, full)
    if errs:
        for e in errs:
            print("[build] ERROR", e, flush=True)
        sys.exit(1)
    print("[build] OK", flush=True)


if __name__ == "__main__":
    main()
