"""Painted decoration of the Romanesque interior: layout of the paint image and the thin panels
that carry it.

One image (assets/murals/romanesque.webp, drawn by tools/murals.py) holds four horizontal strips,
each as wide as the image, so a strip repeats along a wall by its u coordinate alone:

  frieze    band of ornament between the storeys (a Greek key between borders)
  drapery   painted drapery on the low parts of the walls
  masonry   drawn masonry lines with a small flower in each block
  hanging   a woven hanging with roundels (hung in the arches of the choir)

A panel is a thin shell (a front and four edges, no back) that reaches EMBED into the wall behind
it and stands PROUD in front of it (coplanar faces bake black); its uvs come from position, so it
needs no box_uv.
Pure Python: tools/murals.py imports the layout, the church the panels.
"""
from __future__ import annotations

import hashlib
import json

import kit
from church import placed_wall
from geom import Mesh, signed_volume

MATERIAL = "paint_romanesque"
IMAGE = "assets/murals/romanesque.webp"
SIZE = (2048, 2048)  # px; square: the lightmap unwrap follows the image's aspect (build_church.unwrap_lightmap)
GUTTER = 4  # px of repeated edge rows above and below each strip (filtering never reaches a neighbour)
# name -> (first row, rows, width of one repeat in m, height in m)
STRIPS = {
    "frieze": (0, 256, 5.6, 0.7),
    "drapery": (256, 512, 6.8, 1.7),
    "masonry": (768, 512, 9.6, 2.4),
    "hanging": (1280, 768, 6.4, 2.4),
}
EMBED = 0.05
PROUD = 0.02


def layout_hash(version):
    """Hash of the layout and the painter's version (assets/murals/romanesque.json records it)."""
    blob = json.dumps({"size": SIZE, "gutter": GUTTER, "strips": STRIPS, "painter": version}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def strip_uv(strip, along, up):
    """uv of the point `along` m along a strip and `up` m above its bottom edge."""
    row0, rows, repeat, height = STRIPS[strip]
    row = row0 + GUTTER + (1.0 - up / height) * (rows - 2 * GUTTER)
    return (along / repeat, 1.0 - row / SIZE[1])


def without(m, buried):
    """`m` without the faces whose vertices all satisfy buried(p): a panel's back lies inside the
    wall, but inside an interior box too, where the never-visible test hides nothing; baked black, it
    took half the paint lightmap and pulled the church's interiorAmbient down 15% (2026-12-08). So a
    panel is an open shell: its front and its four edges."""
    keep = [i for i, f in enumerate(m.faces) if not all(buried(m.verts[k]) for k in f)]
    return Mesh(list(m.verts), [m.faces[i] for i in keep], m.material, m.tag,
                None if m.uvs is None else [m.uvs[i] for i in keep])


def project(m, strip, along, up):
    """`m` with the paint material and uvs from each vertex: along(p), up(p) in metres."""
    uvs = [[strip_uv(strip, along(m.verts[k]), up(m.verts[k])) for k in f] for f in m.faces]
    return Mesh(list(m.verts), [tuple(f) for f in m.faces], MATERIAL, m.tag, uvs)


def wall_panel(strip, x0, x1, z0, z1, y_face, proud=PROUD, embed=EMBED):
    """Panel on a wall face at y = y_face that looks toward -y: x0..x1, z0..z1, the strip's bottom
    edge at z0 and its repeat centred on the panel."""
    box = kit.box(x0, x1, y_face - proud, y_face + embed, z0, z1, MATERIAL)
    mid = (x0 + x1) / 2
    return without(project(box, strip, lambda p: p[0] - mid, lambda p: p[2] - z0), lambda p: p[1] > y_face)


def arcade_panel(strip, x0, x1, z0, z1, y_face, openings, proud=PROUD, embed=EMBED):
    """wall_panel with arched openings (kit.Opening, left measured from x0, sill and spring from z0)."""
    m, _ = placed_wall(x1 - x0, z1 - z0, proud + embed, openings, MATERIAL, 0, (x0, y_face - proud, z0))
    mid = (x0 + x1) / 2
    return without(project(m, strip, lambda p: p[0] - mid, lambda p: p[2] - z0), lambda p: p[1] > y_face)


def ring_panel(strip, inner, z0, z1, centre, proud=PROUD, embed=EMBED, scale=1.0):
    """Panel along the inside of a polygonal wall: `inner` are the wall face's plan vertices in
    order, `centre` a point the wall faces. One shell, mitred at the vertices. `scale`: m of wall per
    m of the strip's drawing (the strip drawn larger, the same in both directions)."""
    n = len(inner)

    def offset(i, d):
        # move vertex i along the bisector of its two edges so both edges shift d toward the centre
        x, y = inner[i]
        ns = []
        for a, b in ((i - 1, i), (i, i + 1)):
            if a < 0 or b >= n:
                continue
            ex, ey = inner[b][0] - inner[a][0], inner[b][1] - inner[a][1]
            ln = (ex * ex + ey * ey) ** 0.5
            nx, ny = -ey / ln, ex / ln
            if nx * (centre[0] - x) + ny * (centre[1] - y) < 0:
                nx, ny = -nx, -ny
            ns.append((nx, ny))
        if len(ns) == 1:
            return (x + d * ns[0][0], y + d * ns[0][1])
        bx, by = ns[0][0] + ns[1][0], ns[0][1] + ns[1][1]
        k = d / (1.0 + ns[0][0] * ns[1][0] + ns[0][1] * ns[1][1])
        return (x + k * bx, y + k * by)

    verts, along, s = [], [], 0.0
    for i in range(n):
        if i:
            s += ((inner[i][0] - inner[i - 1][0]) ** 2 + (inner[i][1] - inner[i - 1][1]) ** 2) ** 0.5
        a, b = offset(i, proud), offset(i, -embed)
        verts += [(a[0], a[1], z0), (a[0], a[1], z1), (b[0], b[1], z1), (b[0], b[1], z0)]
        along += [s] * 4
    faces = [(0, 1, 2, 3), tuple(4 * (n - 1) + k for k in (3, 2, 1, 0))]
    for i in range(n - 1):
        p, q = 4 * i, 4 * (i + 1)
        for k in range(4):
            j = (k + 1) % 4
            faces.append((p + k, q + k, q + j, p + j))
    m = Mesh(verts, faces, MATERIAL)
    if signed_volume(m) < 0:
        m.faces = [tuple(reversed(f)) for f in m.faces]
    m.uvs = [[strip_uv(strip, (along[k] - s / 2) / scale, (verts[k][2] - z0) / scale) for k in f] for f in m.faces]
    back = {v for i, v in enumerate(verts) if i % 4 in (2, 3)}
    return without(m, lambda p: p in back)
