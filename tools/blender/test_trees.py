"""Tests for trees.py (pure Python, no Blender): the species the surroundings use, deterministic growth,
cards and images, LODs drawn from one growth, the leaf photo's lock entry, and models/trees/manifest.json
fresh against trees.py and matching the committed glbs.
Run: python3 -I tools/blender/test_trees.py (needs numpy and Pillow)"""
import hashlib
import json
import os
import re
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
ROOT = os.path.dirname(os.path.dirname(HERE))

import cc0  # noqa: E402
import trees  # noqa: E402

MANIFEST = os.path.join(ROOT, "models", "trees", "manifest.json")


def surroundings_kinds():
    with open(os.path.join(ROOT, "src", "sim", "surroundings.js")) as fh:
        src = fh.read()
    kinds = set(re.findall(r'trees\.push\(\{[^}]*kind: "(\w+)"', src))
    for group in re.findall(r"kinds: \[([^\]]*)\]", src):
        kinds |= set(re.findall(r'"(\w+)"', group))
    return kinds


class Species(unittest.TestCase):
    def test_every_species_the_surroundings_use(self):
        self.assertEqual(set(trees.SPECIES), surroundings_kinds())

    def test_parameters_are_complete(self):
        flame = {"height", "lean", "radius", "taper", "branches", "start", "segment", "width", "leaf_from_h",
                 "inside", "density", "leaf_size", "cards", "far_cards", "bark", "leaf"}
        branching = {"height", "trunks", "lean", "radius", "taper", "depth", "branches", "start", "angle",
                     "angle_sd", "length_ratio", "radius_ratio", "shape", "curve", "tropism", "segment",
                     "leaf_depth", "density", "leaf_size", "leaf_from_t", "cards", "far_cards", "bark", "leaf"}
        for sp, P in trees.SPECIES.items():
            with self.subTest(species=sp):
                need = flame if P["form"] == "flame" else branching
                self.assertEqual(need - set(P), set())
                if P["form"] != "flame":
                    for key in ("branches", "start", "angle", "length_ratio", "radius_ratio"):
                        self.assertEqual(len(P[key]), P["depth"], key)
                self.assertIn(P["cards"], ("random", "flat", "shell", "spray"))
                self.assertIn(P["bark"]["style"], ("furrowed", "plates", "birch"))


class Growth(unittest.TestCase):
    def test_deterministic_per_seed(self):
        for sp in trees.SPECIES:
            with self.subTest(species=sp):
                a, b = trees.stats(sp), trees.stats(sp)
                self.assertEqual(a, b)
                self.assertNotEqual(a["lods"][0]["hash"], trees.stats(sp, seed=1)["lods"][0]["hash"])

    def test_lods_come_from_one_growth(self):
        for sp, P in trees.SPECIES.items():
            with self.subTest(species=sp):
                g = trees.grow(sp)
                cs = trees.cards(g, P)
                near = {tuple(np.round(c[0], 6)) for c in trees.lod_cards(cs, P, 0)}
                counts = []
                for lod in trees.LODS:
                    drawn = trees.lod_cards(cs, P, lod)
                    self.assertTrue({tuple(np.round(c[0], 6)) for c in drawn} <= near, lod)
                    V, F, UV, MAT, SM, _ = trees.mesh(g, cs, P, lod)
                    self.assertEqual(len(F), len(UV))
                    self.assertEqual(len(F), len(MAT))
                    self.assertTrue(np.isfinite(V).all())
                    self.assertEqual(set(MAT), {0, 1})
                    counts.append(trees.triangles(F))
                self.assertEqual(len(trees.lod_cards(cs, P, 2)), min(P["far_cards"], len(cs)))
                self.assertEqual(counts, sorted(counts, reverse=True), "triangles must fall with each LOD")
                self.assertLess(counts[0], 15000)
                self.assertLess(counts[2], 1000)

    def test_oak_sprays(self):
        """The oak's cards: small sprays that leave their branch forward (never back along it), one
        more on the end of every leafy branch, and only the `cross` share crossed in the near LOD."""
        P = trees.SPECIES["oak"]
        self.assertEqual(P["cards"], "spray")
        g = trees.grow("oak")
        cs = trees.cards(g, P)
        self.assertEqual(len(cs), len(g.leaves))
        leafy = [b for b in g.branches if b[2] >= P["leaf_depth"]]
        tips = [(leaf, c) for leaf, c in zip(g.leaves, cs) if leaf[3] is not None]
        self.assertEqual(len(tips), len(leafy))
        ends = {tuple(np.round(b[0][-1], 6)) for b in leafy}
        for (pos, _, tang, _), c in tips:
            self.assertTrue(any(np.linalg.norm(pos - np.array(e)) < 0.06 for e in ends))
            self.assertGreater(float(np.dot(c[3], tang)), 0.7)        # straight on from the branch's end
        for (pos, _, tang, up), c in zip(g.leaves, cs):
            nrm, a, b = c[1], c[2], c[3]
            self.assertAlmostEqual(float(np.dot(nrm, b)), 0.0, places=6)
            self.assertAlmostEqual(float(np.linalg.norm(np.cross(a, b))), 1.0, places=6)
            if up is None:
                self.assertGreater(float(np.dot(b, tang)), -0.35)
            self.assertLess(c[4], 1.0)                                  # small cards (m)
        near = trees.lod_cards(cs, P, 0)
        share = sum(1 for c in near if c[6]) / len(near)
        self.assertAlmostEqual(share, P["cross"], delta=0.04)
        self.assertFalse(any(c[6] for c in trees.lod_cards(cs, P, 1)))
        self.assertTrue(all(c[6] for c in trees.lod_cards(cs, P, 2)))
        # bent cards: two triangles each, corners 1 and 3 off the plane of 0 and 2, in every LOD
        V, F, UV, MAT, SM, drawn = trees.mesh(g, cs, P, 0)
        leaf = [f for f, m in zip(F, MAT) if m == 1]
        self.assertTrue(all(len(f) == 3 for f in leaf))
        self.assertEqual(len(leaf), 2 * sum(2 if c[6] else 1 for c in drawn))
        a, b = leaf[0], leaf[1]
        self.assertEqual((a[0], a[2]), (b[0], b[1]))                     # they share the diagonal
        n = np.cross(V[a[1]] - V[a[0]], V[a[2]] - V[a[0]])
        off = abs(float(np.dot(V[b[2]] - V[a[0]], n / np.linalg.norm(n))))
        self.assertGreater(off, 0.1 * drawn[0][4])                       # folded, not flat
        # the crown's top: a fork of limbs on the trunk's end, and no shoot standing above the crown
        trunk = g.branches[0][0]
        forked = [bb for bb in g.branches if bb[2] == 1 and np.linalg.norm(bb[0][0] - trunk[-1]) < 1e-6]
        self.assertEqual(len(forked), P["fork"][0])
        z = np.sort(np.array([c[0][2] for c in cs]))
        self.assertLess(z[-1] - z[int(len(z) * 0.97)], 1.25, "a tuft above the crown")
        for sp in ("lime", "birch", "pine"):                             # the others cross every near card
            Q = trees.SPECIES[sp]
            self.assertTrue(all(c[6] for c in trees.lod_cards(trees.cards(trees.grow(sp), Q), Q, 0)))

    def test_trees_stand_on_the_origin(self):
        for sp, P in trees.SPECIES.items():
            with self.subTest(species=sp):
                g = trees.grow(sp)
                V = trees.mesh(g, trees.cards(g, P), P, 0)[0]
                self.assertLess(V[:, 2].min(), 0.0)          # the trunk's foot is buried
                self.assertGreater(V[:, 2].max(), 4.0)


class Images(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.photo = trees.photo_leaves(trees.photo_rgb_pillow())

    def test_photo_leaves(self):
        self.assertEqual(len(self.photo), 8)

    def test_images_are_deterministic_and_covered(self):
        for sp in trees.SPECIES:
            with self.subTest(species=sp):
                bark, leaves = trees.images(sp, self.photo)
                self.assertEqual(bark.shape, (trees.BARK_PX, trees.BARK_PX, 4))
                self.assertEqual(leaves.shape, (trees.LEAF_PX, trees.LEAF_PX, 4))
                self.assertGreaterEqual(float((leaves[..., 3] > 0).mean()), 0.3, "leaf atlas too sparse")
                if sp == "oak":
                    b2, l2 = trees.images(sp, self.photo)
                    self.assertTrue(np.array_equal(bark, b2) and np.array_equal(leaves, l2))

    def test_photo_is_the_locked_asset(self):
        a = cc0.load_lock()["assets"][trees.PHOTO_ASSET]
        self.assertEqual(a["licence"], "CC0-1.0")
        self.assertEqual(a.get("kind"), "image")   # kept out of cc0.lock_hash: no church goes stale
        self.assertEqual(cc0.sha256_file(trees.PHOTO), a["derivatives"]["color"]["sha256"])
        works = cc0.works()
        self.assertIn(a["page"], [w["source"] for w in works["materials"]])     # a texture, not an artwork
        self.assertNotIn(a["page"], [w["source"] for w in works["artworks"]])


class Manifest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(MANIFEST) as fh:
            cls.man = json.load(fh)

    def test_fresh(self):
        self.assertEqual(self.man["version"], trees.VERSION)
        self.assertEqual(self.man["inputs"], trees.inputs_hash(),
                         "trees.py or the leaf photo changed: rebuild the trees (see trees.py)")

    def test_shape_and_files(self):
        self.assertEqual(set(self.man["species"]), set(trees.SPECIES))
        for sp, e in self.man["species"].items():
            with self.subTest(species=sp):
                path = os.path.join(os.path.dirname(MANIFEST), e["file"])
                self.assertEqual(e["file"], f"{sp}.glb")
                self.assertEqual(os.path.getsize(path), e["bytes"])
                with open(path, "rb") as fh:
                    self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), e["sha256"])
                self.assertGreater(e["height"], 4.0)
                self.assertTrue(0.3 <= e["leaf_cover"] <= 0.8)
                self.assertEqual([l["mesh"] for l in e["lods"]], [f"{sp}_lod{i}" for i in trees.LODS])
                tris = [l["triangles"] for l in e["lods"]]
                self.assertEqual(tris, sorted(tris, reverse=True))
                for lod in e["lods"]:
                    c = lod["crown"]
                    self.assertEqual(len(c["centre"]), 3)
                    self.assertEqual(len(c["radii"]), 3)
                    self.assertGreater(c["radius"], 0.5)
                    self.assertGreater(c["centre"][1], 1.0)   # glTF y up: the crown is above the ground


if __name__ == "__main__":
    unittest.main()
