"""Deterministic procedural trees for the period surroundings (ported from the arhitekt project's
jezgra/stabla.py 0.2.0, extended with birch and spruce).

A tree is branches as tapered tubes plus double-sided alpha-tested leaf cards (glTF alphaMode MASK); the
oak's cards are small sprays laid along its twigs (cards "spray", 2026-12-13). The
bark image and the leaf atlas (2 x 2 tiles, each a spray of twigs and leaves) are painted by this script;
broad leaves (and the cypress' scale leaves) are filled with the photographed leaves of Poly Haven's
`island_tree_01` (CC0, assets/cc0/LOCK.json): each photo leaf is stretched from petiole to tip and edge to
edge onto the species' leaf shape and tinted with the species' colour, keeping 80% of its own variation
(veins, spots). Needles are painted plain. The cypress is not grown by branching: a straight trunk, short
steep branches and a flame-shaped shell of outward-facing cards (18% inside, so the column shows no sky).

Lessons from arhitekt (UPUTE.md): crown density in the browser follows the leaf atlas's coverage, not the
card count (a cypress atlas of 16% coverage looked solid outside the browser and was see-through in it),
so each tile is painted until it reaches the species' `cover`, and every species is checked in a browser.

One growth per species; its three levels of detail come from the same branches and leaves, so they agree:
  lod0 near:  every branch, every card crossed with a second card at right angles (oak: its `cross` share)
  lod1 mid:   thin twigs dropped, 40% of the cards (larger, same total area), single cards
  lod2 far:   trunk and main limbs, `far_cards` large crossed cards spread evenly over the crown

Output (models/trees/): <species>.glb holding meshes <species>_lod0, _lod1, _lod2 at the origin (materials
<species>_bark and <species>_leaves, images embedded as WebP), and manifest.json: per species the file's
size and sha256, height, leaf atlas coverage and per LOD the triangle and card counts and the crown
(centre, ellipsoid radii and radius, in glTF axes: metres, y up, the trunk's foot at the origin).

Usage (Blender 5.3; never outside the queues):
  tools/cpu-run "cathedrals:trees" blender -b --factory-startup --python-exit-code 1 \\
      --python tools/blender/trees.py -- build [species ...] [--out DIR]
  tools/gpu-run "cathedrals:trees render" blender -b --factory-startup --python-exit-code 1 \\
      --python tools/blender/trees.py -- render [shots/trees]
  python3 -I tools/blender/trees.py stats        growth and mesh statistics without Blender (needs Pillow)

Everything up to the mesh arrays and images is numpy only (tools/blender/test_trees.py runs it without
Blender); bpy is imported by the build and render functions.
"""
import hashlib
import json
import math
import os
import sys

import numpy as np

VERSION = "1.1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "models", "trees")
CACHE = os.path.join(ROOT, ".cache", "trees")
PHOTO_ASSET = "island_tree_01"   # assets/cc0/LOCK.json
PHOTO = os.path.join(ROOT, "assets", "cc0", PHOTO_ASSET, "color.webp")
LEAF_PX = 1024                   # leaf atlas: 2 x 2 tiles of 512
BARK_PX = 512
WEBP_QUALITY = 85                # as the churches (build_church.WEBP_QUALITY)
# meshopt's exponential filter at 20 bits, as build_church.MESHOPT_EXP_BITS: the exporter's default 12
# bits gives a ~1 cm grid at 15 m, which would crush twigs of a few millimetres.
MESHOPT_EXP_BITS = 20
SEED = 0

# --------------------------------------------------------------------------------------------------
# Species. Lengths in metres, angles in degrees, per branching depth (0 trunk, 1 limbs, 2 branches ...).
#   height: the trunk's length (form "flame": the tree's height); the limbs add to it
#   shape: how limb length varies along the trunk (see shape()); tropism: upward pull per segment
#   fork: (count, degrees off the trunk, share of its length): the trunk ends in this many rising limbs
#   child_taper: a branch on a limb is shorter by this share at the limb's tip (none at its base)
#   bend: a card's corners are moved this share of its width off its plane, two up and two down, so its
#         two triangles fold along a diagonal and it is never edge-on as a whole
#   density: cards per metre of leafy branch (flame: per m^2 of crown shell); leaf_size: card width (m)
#   cards: "random" (arhitekt's), "flat" (sprays lying along the branch: spruce), "shell" (cypress),
#          "spray" (oak: small sprays leaving the branch sideways and forward, lying in loose tiers; with
#          `tips`, one more along the end of every leafy branch, which draws the crown's outline)
#   cross: share of the near LOD's cards crossed with a second card (default: all); card_at: where the
#          card's middle sits along its y axis from the leaf's point, in card widths (default 0.35)
#   leaf: the atlas painter's leaf, in tile units (a tile spans the card): kind (leaf_mask), length,
#         width, spacing along a twig, per_point (leaves or needles per point), spread (degrees off the
#         twig), from_t (where on a twig leaves start), twig (twig width), cover (alpha coverage to reach)
# --------------------------------------------------------------------------------------------------
SPECIES = {
    "cypress": dict(  # Cupressus sempervirens 'Stricta': a dense flame-shaped column, trunk hardly seen
        form="flame", height=(11.0, 13.0), lean=2, radius=0.24, taper=0.85,
        branches=[18], start=[0.08], segment=[1.2],
        width=(0.065, 0.08), leaf_from_h=0.04, inside=0.18, density=26.0, leaf_size=0.6,
        cards="shell", far_cards=90,
        bark=dict(style="furrowed", dark=(0.32, 0.25, 0.19), light=(0.47, 0.39, 0.30)),
        leaf=dict(kind="scale", colour=(0.07, 0.15, 0.06), colour2=(0.20, 0.29, 0.11), count=60,
                  length=0.04, width=0.026, cover=0.6)),
    "pine": dict(  # Pinus pinea, umbrella (stone) pine: tall bare trunk, flat broad crown on forked limbs
        form="branching", height=(9.5, 10.5), trunks=1, lean=4, radius=0.30, taper=0.8,
        depth=2, branches=[10, 6], start=[0.62, 0.3], angle=[62, 40], angle_sd=8,
        length_ratio=[0.72, 0.5], radius_ratio=[0.38, 0.5], shape="umbrella",
        curve=[0.03, 0.06, 0.08], tropism=[0.0, 0.045, 0.09], segment=[1.5, 0.8, 0.5],
        leaf_depth=1, density=11.0, leaf_size=1.2, leaf_from_t=0.45, cards="random", far_cards=90,
        bark=dict(style="plates", dark=(0.24, 0.15, 0.11), light=(0.56, 0.36, 0.24)),
        leaf=dict(kind="needle", colour=(0.13, 0.22, 0.09), colour2=(0.25, 0.34, 0.14), length=0.11,
                  width=0.009, spacing=0.014, per_point=3, spread=(12, 75), from_t=0.35, twig=0.012,
                  cover=0.5)),
    "olive": dict(  # Olea europaea: short gnarled trunk, irregular silvery crown
        form="branching", height=(2.0, 2.5), trunks=1, lean=12, radius=0.26, taper=0.45,
        depth=3, branches=[4, 4, 3], start=[0.75, 0.45, 0.4], angle=[42, 38, 35], angle_sd=10,
        length_ratio=[1.9, 0.6, 0.5], radius_ratio=[0.55, 0.5, 0.5], shape="dome",
        curve=[0.10, 0.12, 0.12, 0.12], tropism=[0.02, -0.02, -0.03, -0.04], segment=[0.35, 0.4, 0.35, 0.3],
        leaf_depth=2, density=20.0, leaf_size=0.7, leaf_from_t=0.25, cards="random", far_cards=90,
        bark=dict(style="furrowed", dark=(0.30, 0.29, 0.26), light=(0.55, 0.53, 0.48)),
        leaf=dict(kind="narrow", colour=(0.30, 0.36, 0.24), colour2=(0.47, 0.52, 0.42), length=0.10,
                  width=0.024, spacing=0.035, per_point=1, spread=(30, 55), twig=0.008, cover=0.5)),
    "oak": dict(  # Quercus robur / pubescens: stout short trunk, heavy level limbs, broad rounded crown
        form="branching", height=(5.2, 6.0), trunks=1, lean=4, radius=0.42, taper=0.6, fork=(2, 30, 0.45), child_taper=0.6,
        depth=3, branches=[10, 5, 3], start=[0.3, 0.2, 0.15], angle=[60, 50, 45], angle_sd=10,
        length_ratio=[0.85, 0.6, 0.45], radius_ratio=[0.5, 0.5, 0.45], shape="broad",
        curve=[0.04, 0.09, 0.11, 0.12], tropism=[0.0, 0.03, 0.01, -0.01], segment=[0.9, 0.8, 0.7, 1.0],
        leaf_depth=2, density=15.5, leaf_size=0.62, leaf_from_t=0.15, cards="spray", tips=True, cross=0.3,
        card_at=0.47, bend=0.16, far_cards=90,
        bark=dict(style="furrowed", dark=(0.22, 0.20, 0.17), light=(0.45, 0.41, 0.36)),
        leaf=dict(kind="lobed", colour=(0.20, 0.33, 0.10), colour2=(0.38, 0.48, 0.17), length=0.17,
                  width=0.1, spacing=0.07, per_point=1, spread=(35, 65), twig=0.011, cover=0.55)),
    "lime": dict(  # Tilia cordata / platyphyllos: straight trunk, tall egg-shaped crown
        form="branching", height=(7.0, 8.0), trunks=1, lean=2, radius=0.36, taper=0.7,
        depth=3, branches=[10, 4, 3], start=[0.35, 0.3, 0.3], angle=[50, 40, 35], angle_sd=8,
        length_ratio=[0.6, 0.55, 0.45], radius_ratio=[0.45, 0.5, 0.5], shape="egg",
        curve=[0.02, 0.06, 0.08, 0.08], tropism=[0.0, 0.03, 0.0, -0.03], segment=[1.0, 0.6, 0.45, 0.3],
        leaf_depth=2, density=8.0, leaf_size=1.1, leaf_from_t=0.2, cards="random", far_cards=90,
        bark=dict(style="furrowed", dark=(0.27, 0.25, 0.22), light=(0.47, 0.44, 0.39)),
        leaf=dict(kind="heart", colour=(0.21, 0.35, 0.10), colour2=(0.35, 0.47, 0.17), length=0.10,
                  width=0.09, spacing=0.065, per_point=1, spread=(40, 70), twig=0.008, cover=0.55)),
    "birch": dict(  # Betula pendula: slender white trunk to the top, light crown of hanging twigs
        form="branching", height=(12.0, 13.5), trunks=1, lean=4, radius=0.19, taper=0.93,
        depth=3, branches=[16, 4, 3], start=[0.3, 0.2, 0.2], angle=[42, 45, 40], angle_sd=8,
        length_ratio=[0.30, 0.6, 0.55], radius_ratio=[0.38, 0.5, 0.5], shape="egg",
        curve=[0.03, 0.08, 0.10, 0.10], tropism=[0.0, 0.03, -0.10, -0.22], segment=[1.0, 0.6, 0.4, 0.3],
        leaf_depth=2, density=7.0, leaf_size=0.85, leaf_from_t=0.1, cards="random", far_cards=90,
        bark=dict(style="birch", dark=(0.10, 0.09, 0.09), light=(0.84, 0.83, 0.79)),
        leaf=dict(kind="birch", colour=(0.25, 0.38, 0.12), colour2=(0.40, 0.50, 0.18), length=0.075,
                  width=0.055, spacing=0.05, per_point=1, spread=(35, 65), twig=0.006, cover=0.5)),
    "spruce": dict(  # Picea abies: straight trunk to the top, narrow cone of drooping branches
        form="branching", height=(17.0, 19.0), trunks=1, lean=1.5, radius=0.30, taper=0.96,
        depth=2, branches=[44, 6], start=[0.08, 0.15], angle=[86, 50], angle_sd=7,
        length_ratio=[0.21, 0.35], radius_ratio=[0.25, 0.5], shape="cone",
        curve=[0.01, 0.04, 0.06], tropism=[0.0, -0.05, -0.08], segment=[1.5, 0.6, 0.4],
        leaf_depth=1, density=9.0, leaf_size=0.9, leaf_from_t=0.1, cards="flat", far_cards=110,
        bark=dict(style="plates", dark=(0.22, 0.17, 0.14), light=(0.44, 0.36, 0.29)),
        leaf=dict(kind="needle", colour=(0.06, 0.14, 0.07), colour2=(0.13, 0.23, 0.10), length=0.028,
                  width=0.008, spacing=0.008, per_point=2, spread=(45, 80), twig=0.007, cover=0.55)),
}

# Per LOD: tube sides (cap), thinnest branch kept (m), deepest branch kept, every n-th tube ring,
# crossed cards, share of cards kept (None: `far_cards` big cards)
LODS = {
    0: dict(sides=8, min_radius=0.007, max_depth=99, ring_step=1, crossed=True, keep=1.0),
    1: dict(sides=5, min_radius=0.02, max_depth=99, ring_step=2, crossed=False, keep=0.4),
    2: dict(sides=4, min_radius=0.06, max_depth=1, ring_step=2, crossed=True, keep=None),
}


# --------------------------------------------------------------------------------------------------
# Maths
# --------------------------------------------------------------------------------------------------
def _norm(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def _perp(v):
    a = np.array([1.0, 0.0, 0.0]) if abs(v[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    return _norm(np.cross(v, a))


def _rotate(v, axis, angle):
    axis = _norm(axis)
    c, s = math.cos(angle), math.sin(angle)
    return v * c + np.cross(axis, v) * s + axis * np.dot(axis, v) * (1 - c)


def shape(name, t):
    """Limb length factor by its position t (0 foot, 1 top) on the trunk."""
    t = float(np.clip(t, 0, 1))
    if name == "sphere":
        return 0.25 + 0.75 * math.sin(math.pi * t)
    if name == "dome":
        return 0.35 + 0.65 * math.sin(0.5 * math.pi * (1 - t) + 0.5 * math.pi * 0.3)
    if name == "egg":
        return 0.25 + 0.75 * math.sin(math.pi * min(1.0, t * 0.85 + 0.1))
    if name == "broad":     # oak: long limbs from the lowest to the top, so the crown closes above
        return 0.72 + 0.28 * math.sin(math.pi * t)
    if name == "umbrella":
        return 0.35 + 0.65 * (1 - abs(t - 0.35) / 0.65)
    if name == "cone":
        return 0.06 + 0.94 * (1 - t) ** 0.9
    return 1.0


def _at(params, depth):
    return params[min(depth, len(params) - 1)]


# --------------------------------------------------------------------------------------------------
# Growth
# --------------------------------------------------------------------------------------------------
class Growth:
    def __init__(self, P, rng, leaf_rng=None):
        self.P, self.rng = P, rng
        self.leaf_rng = leaf_rng or rng   # leaves draw from their own stream: density does not move branches
        self.branches = []   # (points Nx3, radii N, depth)
        self.leaves = []     # (position, outward, branch tangent, shell up or None)
        self.height = 0.0

    def branch(self, p, direction, length, radius, depth, centre):
        P, rng = self.P, self.rng
        n = max(2, int(math.ceil(length / _at(P["segment"], depth))))
        curve, trop = _at(P["curve"], depth), _at(P["tropism"], depth)
        pts = [np.array(p, float)]
        d = _norm(np.array(direction, float))
        for _ in range(n):
            d = _norm(d + rng.normal(0, curve, 3) + np.array([0, 0, trop]))
            pts.append(pts[-1] + d * length / n)
        pts = np.array(pts)
        radii = np.maximum(radius * (1 - np.linspace(0, 1, n + 1) * P["taper"]), 0.004)
        self.branches.append((pts, radii, depth))

        if depth < P["depth"]:
            k = P["branches"][depth]
            start = P["start"][depth]
            for j in range(k):
                t = start + (1 - start) * (j + rng.random()) / k
                i = min(int(t * n), n - 1)
                f = t * n - i
                pos = pts[i] * (1 - f) + pts[i + 1] * f
                tang = _norm(pts[i + 1] - pts[i])
                az = math.radians(j * 137.5 + rng.normal(0, 20))
                ang = math.radians(P["angle"][depth] + rng.normal(0, P["angle_sd"]))
                side = _rotate(_perp(tang), tang, az)
                d2 = _rotate(tang, np.cross(tang, side), ang)
                l2 = length * P["length_ratio"][depth] * shape(P["shape"] if depth == 0 else "", t) \
                    * (0.8 + 0.4 * rng.random())
                if depth > 0 and P.get("child_taper"):   # shorter toward the parent's tip: no long shoots
                    l2 *= 1 - P["child_taper"] * t           # leaving the crown from a limb's end
                r2 = max(radii[i] * P["radius_ratio"][depth], 0.006)
                if l2 > 0.05:
                    self.branch(pos, d2, l2, r2, depth + 1, centre)

            if depth == 0 and P.get("fork"):     # the trunk ends in a fork of rising limbs: the crown's top
                k, ang, share = P["fork"]
                az0 = rng.uniform(0, 2 * math.pi)
                for j in range(k):
                    side = _rotate(_perp(d), d, az0 + 2 * math.pi * j / k + rng.normal(0, 0.25))
                    d2 = _rotate(d, np.cross(d, side), math.radians(ang + rng.normal(0, 6)))
                    self.branch(pts[-1], d2, length * share * (0.85 + 0.3 * rng.random()),
                                radii[-1] * 0.75, 1, centre)

        if depth >= P["leaf_depth"]:
            rng = self.leaf_rng
            for _ in range(int(length * P["density"])):
                t = P["leaf_from_t"] + (1 - P["leaf_from_t"]) * rng.random()
                i = min(int(t * n), n - 1)
                f = t * n - i
                pos = pts[i] * (1 - f) + pts[i + 1] * f
                out = _norm(pos - centre + rng.normal(0, 0.3, 3))
                self.leaves.append((pos, out, _norm(pts[i + 1] - pts[i]), None))
            if P.get("tips"):    # a spray carrying on from the branch's end (cards "spray": 4th item its direction)
                tang = _norm(pts[-1] - pts[-2])
                self.leaves.append((pts[-1] - tang * 0.05, _norm(pts[-1] - centre), tang, tang))


def _grow_flame(P, rng):
    """Cypress: straight trunk, short steep branches (seen only through rare gaps) and a dense shell of
    outward-facing cards shaped like a flame: widest at a third of the height, pointed top, soft bulges."""
    g = Growth(P, rng)
    H = rng.uniform(*P["height"])
    R = H * rng.uniform(*P["width"])
    h0 = P["leaf_from_h"]
    lean, az0 = math.radians(rng.normal(0, P["lean"])), rng.uniform(0, 2 * math.pi)
    axis = np.array([math.sin(lean) * math.cos(az0), math.sin(lean) * math.sin(az0), math.cos(lean)])
    norm = 0.3 ** 0.35 * 0.7 ** 0.8
    phases = rng.uniform(0, 2 * math.pi, 3)

    def profile(h, az=0.0):      # shell radius at height h (m), with bulges by angle and height
        u = min(max((h / H - h0) / (1 - h0), 0.0), 1.0)
        bulge = 1 + 0.10 * math.sin(3 * az + h * 1.1 + phases[0]) + 0.07 * math.sin(5 * az - h * 2.3 + phases[1]) \
            + 0.05 * math.sin(h * 3.7 + phases[2])
        return R * (u ** 0.35) * ((1 - u) ** 0.8) / norm * bulge

    n = max(2, int(H / P["segment"][0]))
    t = np.linspace(0, 1, n + 1)
    pts = np.array([-0.15 * axis + axis * (H * 0.9) * x + rng.normal(0, 0.02, 3) * (0 < x < 1) for x in t])
    g.branches.append((pts, np.maximum(P["radius"] * (1 - t * P["taper"]), 0.01), 0))
    for _ in range(P["branches"][0]):
        h = rng.uniform(P["start"][0], 0.85) * H
        az = rng.uniform(0, 2 * math.pi)
        out = np.array([math.cos(az), math.sin(az), 0.0])
        p0 = axis * h
        p1 = p0 + out * profile(h, az) * 0.8 + np.array([0, 0, profile(h, az) * 1.4])
        g.branches.append((np.array([p0, (p0 + p1) / 2 + rng.normal(0, 0.03, 3), p1]),
                           np.array([0.035, 0.022, 0.01]), 1))
    hs = np.linspace(0, H, 60)
    area = sum(2 * math.pi * profile(h) * (H / 60) for h in hs)
    count = int(area * P["density"])
    while count > 0:
        h = rng.uniform(h0 * H, H)
        az = rng.uniform(0, 2 * math.pi)
        rp = profile(h, az)
        if rng.random() > rp / (R * 1.2):        # cards per area: wider heights get more
            continue
        count -= 1
        f = rng.uniform(0.25, 0.65) if rng.random() < P["inside"] else 1 - abs(rng.normal(0, 0.12))
        out = np.array([math.cos(az), math.sin(az), 0.0])
        slope = (profile(min(H, h + 0.3), az) - profile(max(0.0, h - 0.3), az)) / 0.6
        nrm = _norm(out - np.array([0, 0, slope]))
        g.leaves.append((axis * h + out * rp * f, nrm, axis, _norm(np.array([0, 0, 1.0]) + out * slope)))
    g.height = H
    return g


def grow(species, seed=SEED):
    """The species' tree for a seed: Growth with branches, leaves and the trunk's length."""
    P = SPECIES[species]
    rng = np.random.default_rng(seed * 7919 + sum(map(ord, species)))
    if P["form"] == "flame":
        return _grow_flame(P, rng)
    g = Growth(P, rng, np.random.default_rng(seed * 7919 + sum(map(ord, species)) + 1))
    h = rng.uniform(*P["height"])
    centre = np.array([0, 0, h * (0.95 if P["depth"] > 1 else 0.55)])
    for k in range(P["trunks"]):
        az = 2 * math.pi * (k + rng.random() * 0.5) / P["trunks"]
        lean = math.radians(rng.normal(0, P["lean"]))
        d = np.array([math.sin(lean) * math.cos(az), math.sin(lean) * math.sin(az), math.cos(lean)])
        g.branch(np.array([0, 0, -0.15]), d, h, P["radius"], 0, centre)
    g.height = h
    return g


# --------------------------------------------------------------------------------------------------
# Cards: one orientation per leaf, shared by every LOD
# --------------------------------------------------------------------------------------------------
def cards(g, P, seed=SEED):
    """Per leaf: position, normal, card x and y axes (y: from the twig's base to its tip), width, atlas
    tile (0-3) and rank (0-1, which cards the mid LOD keeps)."""
    rng = np.random.default_rng(seed * 104729 + 17)
    out = []
    for pos, outward, tang, up in g.leaves:
        if P["cards"] == "shell":
            nrm = _norm(outward + rng.normal(0, 0.25, 3))
            b = _norm(up - nrm * np.dot(up, nrm) + rng.normal(0, 0.15, 3))
            a = np.cross(b, nrm)
            w = P["leaf_size"] * rng.uniform(0.8, 1.25)
        elif P["cards"] == "spray":
            if up is not None:          # at a branch's end: straight on
                b = _norm(up + rng.normal(0, 0.15, 3))
            else:                       # along the branch: sideways and forward, pulled out of the crown
                side = _rotate(_perp(tang), tang, rng.uniform(0, 2 * math.pi))
                ang = math.radians(rng.uniform(30, 75))
                b = _norm(tang * math.cos(ang) + side * math.sin(ang) + outward * 0.45)
            # facing out of the crown and up, as the leaves turn to the light (level sprays would show
            # the eye on the ground only their shaded undersides)
            nrm = outward * 0.8 + np.array([0, 0, 0.5]) + rng.normal(0, 0.55, 3)
            nrm = _norm(nrm - b * np.dot(nrm, b))
            a = np.cross(b, nrm)
            w = P["leaf_size"] * rng.uniform(0.8, 1.25)
        elif P["cards"] == "flat":
            nrm = _norm(np.array([0, 0, 1.0]) + rng.normal(0, 0.35, 3))
            b = _norm(tang - nrm * np.dot(tang, nrm) + rng.normal(0, 0.2, 3))
            b = _norm(b - nrm * np.dot(b, nrm))
            a = np.cross(b, nrm)
            w = P["leaf_size"] * rng.uniform(0.8, 1.2)
        else:
            nrm = _norm(outward + rng.normal(0, 0.6, 3) + np.array([0, 0, 0.3]))
            a = _rotate(_perp(nrm), nrm, rng.uniform(0, 2 * math.pi))
            b = np.cross(nrm, a)
            w = P["leaf_size"] * rng.uniform(0.75, 1.25)
        out.append((np.array(pos, float), nrm, a, b, w, int(rng.integers(0, 4)), rng.random()))
    return out


def _spread_pick(points, k):
    """k indices spread evenly over the points (farthest-point sampling from the first)."""
    k = min(k, len(points))
    if k == 0:
        return []
    chosen = [0]
    d = np.linalg.norm(points - points[0], axis=1)
    for _ in range(k - 1):
        i = int(np.argmax(d))
        chosen.append(i)
        d = np.minimum(d, np.linalg.norm(points - points[i], axis=1))
    return sorted(chosen)


def lod_cards(cs, P, lod):
    """The cards one LOD draws: (position, normal, x axis, y axis, width, tile, crossed)."""
    keep, crossed = LODS[lod]["keep"], LODS[lod]["crossed"]
    if keep == 1.0:
        # the species' `cross` share by the cards' rank, taken from its top (the mid LOD keeps the bottom)
        return [c[:6] + (crossed and c[6] >= 1 - P.get("cross", 1.0),) for c in cs]
    if keep is not None:
        k = 1 / math.sqrt(keep)    # same total card area
        return [(p, n, a, b, w * k, t, crossed) for p, n, a, b, w, t, r in cs if r < keep]
    if not cs:
        return []
    pts = np.array([c[0] for c in cs])
    pick = _spread_pick(pts, P["far_cards"])
    span = (pts.max(0) - pts.min(0))[:2].max()
    k = min(math.sqrt(0.5 * len(cs) / len(pick)), 0.8 * span / P["leaf_size"])
    return [(cs[i][0], cs[i][1], cs[i][2], cs[i][3], cs[i][4] * max(k, 1.0), cs[i][5], crossed) for i in pick]


# --------------------------------------------------------------------------------------------------
# Mesh arrays
# --------------------------------------------------------------------------------------------------
def _tube_sides(r, cap):
    return min(cap, 3 if r < 0.015 else 4 if r < 0.04 else 6 if r < 0.15 else 8)


def mesh(g, cs, P, lod):
    """(verts, quads, uvs per quad corner, material per quad (0 bark, 1 leaves), smooth per quad, cards)."""
    L = LODS[lod]
    V, F, UV, MAT, SMOOTH = [], [], [], [], []
    for pts, radii, depth in g.branches:
        if depth > L["max_depth"] or radii[0] < L["min_radius"]:
            continue
        idx = list(range(0, len(pts), L["ring_step"]))
        if idx[-1] != len(pts) - 1:
            idx.append(len(pts) - 1)
        pts, radii = pts[idx], radii[idx]
        s = _tube_sides(radii[0], L["sides"])
        n = len(pts)
        tang = np.array([_norm(t) for t in np.gradient(pts, axis=0)])
        nor = _perp(tang[0])
        ring0 = len(V)
        along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        for i in range(n):
            nor = _norm(nor - tang[i] * np.dot(nor, tang[i]))      # parallel transport of the frame
            bi = np.cross(tang[i], nor)
            for k in range(s):
                a = 2 * math.pi * k / s
                V.append(pts[i] + radii[i] * (math.cos(a) * nor + math.sin(a) * bi))
        girth = 2 * math.pi * max(radii[0], 0.02)
        for i in range(n - 1):
            for k in range(s):
                F.append((ring0 + i * s + k, ring0 + i * s + (k + 1) % s,
                          ring0 + (i + 1) * s + (k + 1) % s, ring0 + (i + 1) * s + k))
                u0, u1 = k / s, (k + 1) / s
                v0, v1 = along[i] / girth, along[i + 1] / girth
                UV.append(((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
                MAT.append(0)
                SMOOTH.append(True)

    drawn = lod_cards(cs, P, lod)
    at, bend = P.get("card_at", 0.35), P.get("bend", 0.0)
    for pos, nrm, a, b, w, tile, crossed in drawn:
        tx, ty = tile % 2, tile // 2
        uv = ((tx * 0.5, ty * 0.5), (tx * 0.5 + 0.5, ty * 0.5), (tx * 0.5 + 0.5, ty * 0.5 + 0.5),
              (tx * 0.5, ty * 0.5 + 0.5))
        for xa, ya in [(a, b)] + ([(nrm, b)] if crossed else []):
            o = pos + ya * w * at
            i0 = len(V)
            V += [o - xa * w / 2 - ya * w / 2, o + xa * w / 2 - ya * w / 2,
                  o + xa * w / 2 + ya * w / 2, o - xa * w / 2 + ya * w / 2]
            if bend:      # two triangles along the diagonal 0-2, which stays put: corners 1 and 3 rise
                za = np.cross(xa, ya) * (w * bend)
                V[i0 + 1] = V[i0 + 1] + za
                V[i0 + 3] = V[i0 + 3] + za
                F += [(i0, i0 + 1, i0 + 2), (i0, i0 + 2, i0 + 3)]
                UV += [(uv[0], uv[1], uv[2]), (uv[0], uv[2], uv[3])]
                MAT += [1, 1]
                SMOOTH += [True, True]    # shared corners (the page replaces the leaves' normals anyway)
                continue
            F.append((i0, i0 + 1, i0 + 2, i0 + 3))
            UV.append(uv)
            MAT.append(1)
            SMOOTH.append(False)
    return np.array(V, float).reshape(-1, 3), F, UV, MAT, SMOOTH, drawn


def crown(drawn):
    """Crown of a LOD's cards in glTF axes (x, z, -y of Blender): bounding-box centre, ellipsoid radii and
    the radius of the sphere round that centre holding every card's centre plus half a card."""
    if not drawn:
        return None
    p = np.array([c[0] for c in drawn])
    half = np.array([c[4] for c in drawn]) * 0.5
    lo, hi = (p - half[:, None]).min(0), (p + half[:, None]).max(0)
    c = (lo + hi) / 2
    r = float((np.linalg.norm(p - c, axis=1) + half).max())
    to_gltf = lambda v: [round(float(v[0]), 3), round(float(v[2]), 3), round(float(-v[1]), 3) + 0.0]  # noqa: E731
    radii = (hi - lo) / 2
    return {"centre": to_gltf(c), "radii": [round(float(radii[0]), 3), round(float(radii[2]), 3),
                                            round(float(radii[1]), 3)], "radius": round(r, 3)}


def geometry_hash(V, F, UV, MAT):
    h = hashlib.sha256()
    h.update(np.round(V, 5).astype("<f8").tobytes())
    # faces flattened (quads, and triangles where cards bend): the same bytes as before for quads alone
    h.update(np.array([i for f in F for i in f], "<i4").tobytes())
    if any(len(f) != 4 for f in F):
        h.update(np.array([len(f) for f in F], "<i4").tobytes())
    h.update(np.round(np.array([c for f in UV for c in f], float), 5).astype("<f8").tobytes())
    h.update(np.array(MAT, "<i4").tobytes())
    return h.hexdigest()


def triangles(F):
    return sum(len(f) - 2 for f in F)


# --------------------------------------------------------------------------------------------------
# Images (numpy, RGBA 0-1, row 0 at the bottom as Blender stores them)
# --------------------------------------------------------------------------------------------------
def _value_noise(rng, h, w, cy, cx):
    """Smooth value noise that tiles both ways, cells of cy x cx pixels."""
    gh, gw = max(1, h // cy), max(1, w // cx)
    g = rng.random((gh, gw))
    y, x = np.arange(h) * gh / h, np.arange(w) * gw / w
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    fy, fx = y - y0, x - x0
    fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None, :]
    y1, x1 = (y0 + 1) % gh, (x0 + 1) % gw
    y0, x0 = y0 % gh, x0 % gw
    a, b = g[y0][:, x0], g[y0][:, x1]
    c, d = g[y1][:, x0], g[y1][:, x1]
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy


def _stretch(s):
    return (s - s.min()) / (np.ptp(s) + 1e-9)


def bark(P, rng, n=BARK_PX):
    """Bark image (tiles both ways; rows run along the branch). Styles: furrowed (long ridges and dark
    furrows), plates (pine: reddish plates between dark cracks), birch (white with dark lenticel dashes)."""
    B = P["bark"]
    dark, light = np.array(B["dark"]), np.array(B["light"])
    if B["style"] == "birch":
        s = 0.85 + 0.15 * _stretch(_value_noise(rng, n, n, 32, 32) + 0.5 * _value_noise(rng, n, n, 8, 8))
        rgb = light[None, None] * s[..., None]
        for _ in range(int(n * 0.35)):          # lenticels: thin dark dashes across the trunk
            r, c = int(rng.integers(n)), int(rng.integers(n))
            hgt, wid = int(rng.integers(1, 4)), int(rng.integers(n // 40, n // 9))
            cols = np.arange(c, c + wid) % n
            rgb[r:r + hgt][:, cols] = dark * rng.uniform(0.8, 2.5)
        patch = _value_noise(rng, n, n, n // 16, n // 8) * 0.7 + 0.3 * _value_noise(rng, n, n, 8, 8)
        rgb = np.where((patch > 0.74)[..., None], dark[None, None] * 2.2, rgb)   # small dark scars
    else:
        long_ = sum(_value_noise(rng, n, n, 6 * c, c) * w for c, w in ((4, 0.5), (16, 0.3), (32, 0.2)))
        s = _stretch(long_)
        if B["style"] == "plates":
            cracks = _value_noise(rng, n, n, 64, 32) * 0.8 + 0.2 * _value_noise(rng, n, n, 8, 8)
            s = s * 0.5 + 0.5 * _stretch(_value_noise(rng, n, n, 32, 32) + 0.4 * _value_noise(rng, n, n, 8, 8))
            s = np.where(np.abs(cracks - 0.5) < 0.05, s * 0.2, s)
        else:
            s = s ** 1.4
        rgb = dark[None, None] * (1 - s[..., None]) + light[None, None] * s[..., None]
    return np.dstack([np.clip(rgb, 0, 1), np.ones((n, n))]).astype(np.float32)


def leaf_mask(xx, yy, cx, cy, angle, length, width, kind):
    """A leaf from (cx, cy) at angle: mask, t (petiole 0 to tip 1) and q (edge -1 to edge 1)."""
    c, s = math.cos(angle), math.sin(angle)
    u = (xx - cx) * c + (yy - cy) * s
    v = -(xx - cx) * s + (yy - cy) * c
    t = u / length
    tc = np.clip(t, 0, 1)
    if kind == "needle":
        half = width * 0.5 * (1 - 0.5 * tc)
    elif kind == "heart":
        half = width * 0.5 * np.clip(np.sin(np.pi * tc ** 0.55), 0, 1) ** 0.8
    elif kind == "lobed":
        half = width * 0.5 * np.sin(np.pi * tc ** 0.85) * (0.74 + 0.26 * np.cos(tc * 9 * np.pi))
    elif kind == "birch":
        half = width * 0.5 * np.sin(np.pi * tc ** 0.62) * (0.93 + 0.07 * np.cos(tc * 40 * np.pi))
    elif kind == "narrow":
        half = width * 0.5 * np.maximum(np.sin(np.pi * tc), 0) ** 1.4
    elif kind == "scale":
        half = width * 0.5 * np.maximum(np.sin(np.pi * tc ** 0.7), 0) ** 1.2
    else:   # ovate
        half = width * 0.5 * np.maximum(np.sin(np.pi * tc), 0) ** 0.9
    m = (t >= 0) & (t <= 1) & (np.abs(v) < half)
    return m, tc, np.clip(v / np.maximum(half, 1e-6), -1, 1)


def _blur(a, k):
    """Box blur (axis 0, then 1), so small leaves do not shimmer from veins thinner than a pixel."""
    if k < 2:
        return a
    for ax in (0, 1):
        pad = [(k // 2, k - 1 - k // 2) if i == ax else (0, 0) for i in range(a.ndim)]
        c = np.cumsum(np.pad(a, pad, mode="edge"), axis=ax)
        c = np.concatenate([np.zeros_like(np.take(c, [0], axis=ax)), c], axis=ax)
        a = (np.take(c, range(k, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - k), axis=ax)) / k
    return a


def _runs(idx, gap=3):
    out, s, p = [], idx[0], idx[0]
    for i in idx[1:]:
        if i > p + gap:
            out.append((s, p))
            s = i
        p = i
    return out + [(s, p)]


def photo_leaves(rgb, rows=96):
    """The photographed leaves (on black; rgb: top row first, 0-1): per leaf its blade without the stalk,
    from base (row 0) to tip, with each row's left and right edge and the blade's mean colour."""
    leaves = []
    m = (rgb.mean(2) > 0.06) & (rgb.mean(2) < 0.8)     # the photo has a few white guide lines
    for r0, r1 in _runs(np.where(m.any(1))[0]):
        for c0, c1 in _runs(np.where(m[r0:r1 + 1].any(0))[0]):
            sl, sm = rgb[r0:r1 + 1, c0:c1 + 1], m[r0:r1 + 1, c0:c1 + 1]
            wid = sm.sum(1)
            rws = np.where(wid > 0.15 * wid.max())[0]          # the blade; the stalk is narrower
            if len(rws) < 20:
                continue
            sl, sm = sl[rws[0]:rws[-1] + 1][::-1], sm[rws[0]:rws[-1] + 1][::-1]
            k = max(1, round(len(sl) / rows))
            weight = _blur(sm.astype(np.float32), k)
            sl = _blur(sl * sm[..., None], k) / np.maximum(weight, 1e-3)[..., None]
            left = np.array([np.argmax(r) if r.any() else 0 for r in sm])
            right = np.array([len(r) - 1 - np.argmax(r[::-1]) if r.any() else 0 for r in sm])
            inner = sm & (_blur(sm.astype(np.float32), 3 * k + 2) > 0.99)
            leaves.append((sl, left, right, sl[inner if inner.sum() > 50 else sm].mean(0)))
    return leaves


def _photo_colour(leaf, t, q, colour):
    """Colour at leaf points (t, q) from a photo leaf, tinted to `colour`, keeping 80% of its variation."""
    sl, left, right, mean = leaf
    r = np.clip((t * (len(sl) - 1)).astype(int), 0, len(sl) - 1)
    x = np.clip(np.round((left[r] + right[r]) / 2 + q * (right[r] - left[r]) / 2).astype(int), 0, sl.shape[1] - 1)
    p = sl[r, x]
    return np.clip(colour[None] * (1 + 0.8 * (p / np.maximum(mean, 1e-3)[None] - 1)), 0, 1)


def _paint(tile, px, py, angle, length, width, kind, colour, rng=None, photo=None, under=False):
    """Paints one leaf (or needle, or twig with under=True: only where the tile is still empty)."""
    half = tile.shape[0]
    r = int(math.ceil(max(length, width) * half)) + 2
    cx, cy = int(px * half), int(py * half)
    x0, x1, y0, y1 = max(0, cx - r), min(half, cx + r), max(0, cy - r), min(half, cy + r)
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    m, t, q = leaf_mask((xx + 0.5) / half, (yy + 0.5) / half, px, py, angle, length, width, kind)
    win = tile[y0:y1, x0:x1]
    if under:
        m &= win[..., 3] == 0
    if not m.any():
        return
    if photo:
        rgb = _photo_colour(photo[int(rng.integers(len(photo)))], t[m], q[m] * (1 if rng.random() < 0.5 else -1),
                            colour)
    elif kind == "needle" and not under:
        rgb = np.clip(colour[None] * (0.7 + 0.45 * t[m])[:, None], 0, 1)
    else:
        rgb = np.clip(colour, 0, 1)
    win[m, :3] = rgb
    win[m, 3] = 1.0


def _cover(tile):
    return float((tile[..., 3] > 0).mean())


def _spray_tile(P, rng, photo, half):
    """A spray growing from the bottom middle of the tile: a main twig, side twigs along it on alternate
    sides, then twigs on random twigs until the tile's coverage reaches the leaf's `cover`."""
    L = P["leaf"]
    tile = np.zeros((half, half, 4), np.float32)
    c1, c2 = np.array(L["colour"]), np.array(L["colour2"])
    twig_rgb = np.array(P["bark"]["dark"]) * (2.2 if P["bark"]["style"] == "birch" else 1.0)
    margin = L["length"] + 0.015
    twigs = []
    use_photo = photo if L["kind"] != "needle" else None

    def point(tw, t):
        sx, sy, ang, length, depth = tw
        return sx + math.cos(ang) * length * t, sy + math.sin(ang) * length * t

    def add(sx, sy, ang, length, depth):
        c, s = math.cos(ang), math.sin(ang)
        for _ in range(20):
            ex, ey = sx + c * length, sy + s * length
            if margin <= ex <= 1 - margin and margin <= ey <= 1 - margin:
                break
            length *= 0.85
        if length < 2.5 * L["spacing"] or length < 0.05:
            return
        twigs.append((sx, sy, ang, length, depth))
        _paint(tile, sx, sy, ang, length, L["twig"] * (1 - 0.2 * depth), "needle", twig_rgb, under=True)
        n = max(2, int(length / L["spacing"]))
        for i in range(n):
            t = (i + 0.5) / n
            if t < L.get("from_t", 0.08):
                continue
            px, py = sx + c * length * t, sy + s * length * t
            for k in range(L["per_point"]):
                side = (1 if i % 2 == 0 else -1) if L["per_point"] == 1 else (1 if k % 2 == 0 else -1)
                a = ang + side * math.radians(rng.uniform(*L["spread"]))
                size = 1.12 - 0.25 * t
                colour = (c1 + (c2 - c1) * rng.random()) * (0.85 + 0.3 * rng.random())
                _paint(tile, px, py, a, L["length"] * rng.uniform(0.85, 1.15) * size,
                       L["width"] * rng.uniform(0.85, 1.15), L["kind"], colour, rng, use_photo)

    add(0.5 + rng.normal(0, 0.03), 0.02, math.radians(90 + rng.normal(0, 5)), 0.94, 0)
    main = twigs[0]
    k = 7
    for j in range(k):
        t = 0.1 + 0.8 * (j + rng.uniform(0.2, 0.8)) / k
        side = 1 if j % 2 == 0 else -1
        add(*point(main, t), main[2] + side * math.radians(rng.uniform(35, 60)),
            0.94 * rng.uniform(0.38, 0.52) * (1 - 0.45 * t), 1)
    for _ in range(400):
        if _cover(tile) >= L["cover"]:
            break
        tw = twigs[int(rng.integers(len(twigs)))]
        if tw[4] >= 3:
            continue
        side = 1 if rng.random() < 0.5 else -1
        add(*point(tw, rng.uniform(0.1, 0.85)), tw[2] + side * math.radians(rng.uniform(30, 60)),
            tw[3] * rng.uniform(0.35, 0.65), tw[4] + 1)
    return tile


def _scale_tile(P, rng, photo, half):
    """Cypress: dense fans of twigs covered in small scale leaves, drawn until the tile is covered."""
    L = P["leaf"]
    tile = np.zeros((half, half, 4), np.float32)
    c1, c2 = np.array(L["colour"]), np.array(L["colour2"])
    twig_rgb = np.array(P["bark"]["dark"])
    for _ in range(60):
        if _cover(tile) >= L["cover"]:
            break
        sx, sy = rng.uniform(0.25, 0.75), rng.uniform(0.0, 0.45)
        ak = math.radians(90 + rng.normal(0, 22))
        dl = rng.uniform(0.3, 0.6)
        n = max(6, int(L["count"] * dl))
        for i in range(n):
            t = (i + 0.5) / n
            px, py = sx + math.cos(ak) * dl * t, sy + math.sin(ak) * dl * t
            colour = (c1 + (c2 - c1) * rng.random()) * (0.8 + 0.35 * rng.random() + 0.2 * t)
            for side in (-1, 1):
                _paint(tile, px, py, ak + side * math.radians(rng.uniform(25, 50)),
                       L["length"] * rng.uniform(0.9, 1.3) * (1.1 - 0.4 * t), L["width"] * rng.uniform(0.85, 1.2),
                       "scale", colour, rng, photo)
        _paint(tile, sx, sy, ak, dl, 0.010, "needle", twig_rgb, under=True)
    return tile


def leaf_atlas(P, rng, photo, n=LEAF_PX):
    """2 x 2 tiles, RGBA; transparent pixels carry the leaves' mean colour (no dark fringe in mipmaps)."""
    half = n // 2
    painter = _scale_tile if P["leaf"]["kind"] == "scale" else _spray_tile
    img = np.zeros((n, n, 4), np.float32)
    for ty in range(2):
        for tx in range(2):
            img[ty * half:(ty + 1) * half, tx * half:(tx + 1) * half] = painter(P, rng, photo, half)
    solid = img[..., 3] > 0
    img[~solid, :3] = img[solid, :3].mean(0)
    return img


def images(species, photo, seed=SEED):
    """(bark, leaf atlas) of a species."""
    P = SPECIES[species]
    rng = np.random.default_rng(10_000 + seed + sum(map(ord, species)))
    return bark(P, rng), leaf_atlas(P, rng, photo)


def photo_rgb_pillow(path=PHOTO):
    from PIL import Image  # tooling only (stats, tests); Blender loads the photo itself
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0


def inputs_hash():
    """What the built trees depend on: this script and the leaf photo."""
    h = hashlib.sha256()
    with open(os.path.abspath(__file__), "rb") as fh:
        h.update(fh.read())
    with open(PHOTO, "rb") as fh:
        h.update(hashlib.sha256(fh.read()).digest())
    return h.hexdigest()


def stats(species, seed=SEED):
    """Pure statistics of one species: height, card count and triangles per LOD, geometry hash."""
    P = SPECIES[species]
    g = grow(species, seed)
    cs = cards(g, P, seed)
    out = {"trunk": round(g.height, 2), "branches": len(g.branches), "leaves": len(cs), "lods": []}
    for lod in LODS:
        V, F, UV, MAT, SM, drawn = mesh(g, cs, P, lod)
        out["lods"].append({"triangles": triangles(F), "cards": len(drawn), "height": round(float(V[:, 2].max()), 2),
                            "crown": crown(drawn), "hash": geometry_hash(V, F, UV, MAT)})
    return out


# --------------------------------------------------------------------------------------------------
# Blender
# --------------------------------------------------------------------------------------------------
def _photo_rgb_blender():
    import bpy
    img = bpy.data.images.load(PHOTO, check_existing=True)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1, :, :3].copy()


def _image(name, arr):
    import bpy
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.pixels.foreach_set(arr.astype(np.float32).ravel())
    os.makedirs(CACHE, exist_ok=True)
    img.filepath_raw = os.path.join(CACHE, name + ".png")
    img.file_format = "PNG"
    img.save()
    return img


def _materials(species, bark_img, leaf_img):
    import bpy
    mb = bpy.data.materials.new(f"{species}_bark")
    mb.use_nodes = True
    nt = mb.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bark_img
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    mb.use_backface_culling = True

    ml = bpy.data.materials.new(f"{species}_leaves")
    ml.use_nodes = True
    nt = ml.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = leaf_img
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    clip = nt.nodes.new("ShaderNodeMath")          # alpha clip: glTF alphaMode MASK, alphaCutoff 0.5
    clip.operation = "GREATER_THAN"
    clip.inputs[1].default_value = 0.5
    nt.links.new(t.outputs["Alpha"], clip.inputs[0])
    nt.links.new(clip.outputs["Value"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.7
    ml.use_backface_culling = False                  # glTF doubleSided
    ml.surface_render_method = "DITHERED"
    return mb, ml


def _object(name, V, F, UV, MAT, SMOOTH, mats):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.array([c for f in UV for c in f], np.float32).ravel())
    me.polygons.foreach_set("material_index", np.array(MAT, np.int32))
    me.polygons.foreach_set("use_smooth", np.array(SMOOTH, bool))
    for m in mats:
        me.materials.append(m)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def make_tree(species, photo, seed=SEED, lods=tuple(LODS)):
    """Blender objects <species>_lod<n> and per LOD its triangles, cards and crown."""
    P = SPECIES[species]
    g = grow(species, seed)
    cs = cards(g, P, seed)
    bark_arr, leaf_arr = images(species, photo, seed)
    mats = _materials(species, _image(f"{species}_bark", bark_arr), _image(f"{species}_leaves", leaf_arr))
    objs, info = [], []
    for lod in lods:
        V, F, UV, MAT, SMOOTH, drawn = mesh(g, cs, P, lod)
        name = f"{species}_lod{lod}"
        objs.append(_object(name, V, F, UV, MAT, SMOOTH, mats))
        info.append({"mesh": name, "triangles": triangles(F), "cards": len(drawn), "crown": crown(drawn),
                     "geometry": geometry_hash(V, F, UV, MAT)})
    cover = float((leaf_arr[..., 3] > 0).mean())
    return objs, info, cover, float(max(objs[0].bound_box[i][2] for i in range(8)))


def _export(objs, path):
    import bpy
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


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _reset():
    import bpy
    bpy.ops.wm.read_homefile(use_empty=True)   # not factory settings: those disable the user's extensions


def build(species_list, out_dir=OUT, seed=SEED):
    import bpy
    os.makedirs(out_dir, exist_ok=True)
    man_path = os.path.join(out_dir, "manifest.json")
    man = {"species": {}}
    if os.path.exists(man_path):
        with open(man_path) as fh:
            man = json.load(fh)
    for sp in species_list:
        _reset()
        photo = photo_leaves(_photo_rgb_blender())
        objs, info, cover, height = make_tree(sp, photo, seed)
        path = os.path.join(out_dir, f"{sp}.glb")
        _export(objs, path)
        man["species"][sp] = {"file": f"{sp}.glb", "bytes": os.path.getsize(path), "sha256": _sha(path),
                              "seed": seed, "height": round(height, 2), "leaf_cover": round(cover, 3), "lods": info}
        print(f"trees: {sp}: {os.path.getsize(path)} bytes, height {height:.1f} m, cover {cover:.2f}, "
              + ", ".join(f"{i['mesh']} {i['triangles']} tris / {i['cards']} cards" for i in info), flush=True)
    man.update({"generator": "tools/blender/trees.py", "version": VERSION, "inputs": inputs_hash(),
                "blender": bpy.app.version_string, "photo": PHOTO_ASSET,
                "axes": "glTF: metres, y up, trunk foot at the origin; crown centre and radii in these axes"})
    man["species"] = {k: man["species"][k] for k in sorted(man["species"]) if k in SPECIES}
    with open(man_path, "w") as fh:
        json.dump(man, fh, indent=2, sort_keys=True)
        fh.write("\n")


def render(out_dir, seed=SEED):
    """Preview renders (Eevee): every species' near LOD side by side (species.png), and each species'
    three LODs (lods.png)."""
    import bpy
    _reset()
    scene = bpy.context.scene
    photo = photo_leaves(_photo_rgb_blender())
    order = sorted(SPECIES, key=lambda s: stats_height(s, seed))
    built = {sp: make_tree(sp, photo, seed) for sp in order}
    for sp, (objs, info, cover, height) in built.items():
        for o in objs:
            o.hide_render = True

    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.52, 0.66, 0.85, 1)
    bg.inputs[1].default_value = 0.9
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4.0
    sun.data.angle = math.radians(1.0)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-40))
    scene.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0))
    ground = bpy.context.active_object
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.33, 0.20, 1)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    ground.data.materials.append(gm)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    os.makedirs(out_dir, exist_ok=True)

    def shoot(path, placed, width, height_m, px_w):
        for o in placed:
            o.hide_render = False
        cam.data.ortho_scale = width
        cam.location = (width / 2 - 2, -60, height_m / 2 - 0.5)
        cam.rotation_euler = (math.radians(90), 0, 0)
        scene.render.resolution_x = px_w
        scene.render.resolution_y = int(px_w * height_m / width)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        for o in placed:
            o.hide_render = True
        print("trees: render", path, flush=True)

    # species side by side, near LOD, spaced by their crowns
    x, placed = 0.0, []
    for sp in order:
        objs, info, cover, height = built[sp]
        r = max(2.0, info[0]["crown"]["radii"][0] if info[0]["crown"] else 2.0)
        x += r
        objs[0].location = (x, 0, 0)
        placed.append(objs[0])
        x += r + 1.5
    top = max(built[s][3] for s in order)
    shoot(os.path.join(out_dir, "species.png"), placed, x + 2, top + 2.5, 2600)

    # each species' three LODs, one row per LOD
    x, placed = 0.0, []
    for sp in order:
        objs, info, cover, height = built[sp]
        r = max(2.0, info[0]["crown"]["radii"][0] if info[0]["crown"] else 2.0)
        x += r
        for lod, o in enumerate(objs):
            o.location = (x, 0, -lod * (top + 2.0))
            placed.append(o)
        x += r + 1.5
    for o in placed:
        o.location.z += 2 * (top + 2.0)
    shoot(os.path.join(out_dir, "lods.png"), placed, x + 2, 3 * (top + 2.0) + 0.5, 2600)


def stats_height(species, seed=SEED):
    g = grow(species, seed)
    V = mesh(g, cards(g, SPECIES[species], seed), SPECIES[species], 2)[0]
    return float(V[:, 2].max())


def main(argv):
    if not argv or argv[0] not in ("build", "render", "stats"):
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "stats":
        for sp in rest or SPECIES:
            s = stats(sp)
            print(sp, f"trunk {s['trunk']} m, {s['branches']} branches, {s['leaves']} leaves")
            for lod, d in enumerate(s["lods"]):
                print(f"  lod{lod}: {d['triangles']:6d} tris, {d['cards']:5d} cards, height {d['height']} m, "
                      f"crown {d['crown']}")
        return 0
    if cmd == "build":
        out = OUT
        if "--out" in rest:
            i = rest.index("--out")
            out = os.path.abspath(rest[i + 1])
            rest = rest[:i] + rest[i + 2:]
        bad = [s for s in rest if s not in SPECIES]
        if bad:
            raise SystemExit(f"unknown species {bad}; known: {', '.join(SPECIES)}")
        build(rest or list(SPECIES), out)
        return 0
    render(os.path.join(ROOT, rest[0]) if rest else os.path.join(ROOT, "shots", "trees"))
    return 0


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    sys.exit(main(args))
