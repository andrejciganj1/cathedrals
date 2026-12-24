"""Scanned sculpture for the churches: reads the committed derivatives of assets/sculpture (pure
Python, stdlib only, so the church definitions, the tests and the preview builds can import it).

A derivative is a `.mesh` file made by tools/sculpture.py (tools/blender/derive_sculpture.py):

    b"CSM1", uint32 vertex count, uint32 triangle count (little endian),
    vertices as 3 float32 each (metres), triangles as 3 uint32 each

in the figure's own frame: +z up with the base at z = 0, the figure facing -x with its back at
x = 0, centred on y = 0. So a figure placed with `figure(name, material, (x, y, z))` stands on z
with its back against a west face at x, looking west; `deg` turns it about its vertical axis first
(counter-clockwise seen from above).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import struct

from geom import Mesh

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(ROOT, "assets", "sculpture")
LOCK = os.path.join(ASSETS, "LOCK.json")
MAGIC = b"CSM1"

_cache = {}


def path(name):
    return os.path.join(ASSETS, name + ".mesh")


def read_mesh(file):
    with open(file, "rb") as fh:
        data = fh.read()
    if data[:4] != MAGIC:
        raise ValueError(f"{file}: not a sculpture mesh")
    nv, nf = struct.unpack_from("<II", data, 4)
    verts = struct.unpack_from(f"<{3 * nv}f", data, 12)
    faces = struct.unpack_from(f"<{3 * nf}I", data, 12 + 12 * nv)
    return ([verts[i:i + 3] for i in range(0, 3 * nv, 3)], [faces[i:i + 3] for i in range(0, 3 * nf, 3)])


def write_mesh(file, verts, faces):
    with open(file, "wb") as fh:
        fh.write(MAGIC + struct.pack("<II", len(verts), len(faces)))
        fh.write(struct.pack(f"<{3 * len(verts)}f", *[c for v in verts for c in v]))
        fh.write(struct.pack(f"<{3 * len(faces)}I", *[i for f in faces for i in f]))


def load(name):
    if name not in _cache:
        _cache[name] = read_mesh(path(name))
    return _cache[name]


def sha(name):
    """sha256 of a figure's derivative: a church records it in its manifest (`sculpture`), so the
    church goes stale when the figure changes."""
    with open(path(name), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def size(name):
    """(depth, width, height) in metres."""
    verts, _ = load(name)
    return tuple(max(v[i] for v in verts) - min(v[i] for v in verts) for i in range(3))


def figure(name, material, at, deg=0.0, tag=None, scale=1.0):
    """The figure as a geom Mesh, turned `deg` about its vertical axis and moved to `at`."""
    verts, faces = load(name)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    x0, y0, z0 = at
    pts = [(x0 + scale * (c * x - s * y), y0 + scale * (s * x + c * y), z0 + scale * z) for x, y, z in verts]
    return Mesh(pts, [tuple(f) for f in faces], material, tag)


def lock():
    with open(LOCK) as fh:
        return json.load(fh)
