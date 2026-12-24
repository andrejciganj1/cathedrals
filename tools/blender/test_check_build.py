"""Tests for check_build.py. Run: python3 -I tools/blender/test_check_build.py"""
import contextlib
import io
import json
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import check_build as cb  # noqa: E402


def glb_bytes(doc, bin_len=1000):
    js = json.dumps(doc).encode()
    js += b" " * (-len(js) % 4)
    binc = b"\0" * (bin_len + (-bin_len % 4))
    total = 12 + 8 + len(js) + 8 + len(binc)
    return (struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(js), b"JSON") + js
            + struct.pack("<I4s", len(binc), b"BIN\0") + binc)


def prim(uv1=True):
    attrs = {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}
    if uv1:
        attrs["TEXCOORD_1"] = 3
    return {"attributes": attrs}


def make(d, glb_doc=None, files=None, **overrides):
    """A valid build in `d`: one lightmapped mesh, one window."""
    m = {
        "id": "test", "era": 3, "door": {"x": 0, "z": 0, "width": 3},
        "bounds": {"min": [0, 0, 0], "max": [1, 1, 1]}, "colliders": [], "interiors": [],
        "windows": [{"id": "w-0", "corners": [], "inward": [1, 0, 0], "glass": "clear", "shape": "round",
                     "texture": "glass/w-0.webp", "mesh": "test_glass_w-0"}],
        "quiz": [], "panel": [0, 0, 0], "candles": [],
        "model": "test.glb", "source": "ab" * 32,
        "lightmaps": {"test_stone": {"file": "lightmaps/test_stone.webp", "intensity": 1.5}},
        "bakeSun": {"elevationDeg": 50, "azimuthDeg": 180},
        "lightmapEncoding": {"transfer": "srgb"},
        "interiorAmbient": 0.0005,
    }
    m.update(overrides)
    os.makedirs(os.path.join(d, "lightmaps"), exist_ok=True)
    os.makedirs(os.path.join(d, "glass"), exist_ok=True)
    doc = glb_doc or {"asset": {"version": "2.0"},
                      "meshes": [{"name": "test_stone", "primitives": [prim()]},
                                 {"name": "test_glass_w-0", "primitives": [prim(False)]}]}
    with open(os.path.join(d, "test.glb"), "wb") as fh:
        fh.write(glb_bytes(doc))
    for rel, n in (files or {"lightmaps/test_stone.webp": 2000, "glass/w-0.webp": 500}).items():
        with open(os.path.join(d, rel), "wb") as fh:
            fh.write(b"x" * n)
    with open(os.path.join(d, "manifest.json"), "w") as fh:
        json.dump(m, fh)
    return m


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_valid(self):
        make(self.d)
        self.assertEqual(cb.check(self.d, "test"), [])

    def test_size_not_gated_by_default(self):
        """Download size is reported, not gated, unless a budget is passed (owner, 2026-12-02)."""
        make(self.d)
        self.assertEqual(cb.check(self.d, "test"), [])
        self.assertEqual(len(cb.check(self.d, "test", budget_mb=0.003)), 1)

    def test_over_budget(self):
        make(self.d)
        errs = cb.check(self.d, "test", budget_mb=0.003)  # about 3.1 KB < 1.1 + 2 + 0.5 KB
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("budget", errs[0])

    def test_total_bytes(self):
        m = make(self.d)
        glb = os.path.getsize(os.path.join(self.d, "test.glb"))
        self.assertEqual(cb.total_bytes(self.d, m), glb + 2000 + 500)

    def test_missing_lightmap_file(self):
        make(self.d, files={"glass/w-0.webp": 500})
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("lightmaps/test_stone.webp", errs[0])

    def test_missing_glass_file(self):
        make(self.d, files={"lightmaps/test_stone.webp": 2000})
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("glass/w-0.webp", errs[0])

    def test_missing_key(self):
        m = make(self.d)
        del m["bakeSun"]
        with open(os.path.join(self.d, "manifest.json"), "w") as fh:
            json.dump(m, fh)
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("bakeSun", errs[0])

    def test_window_without_texture(self):
        make(self.d, windows=[{"id": "w-0", "corners": [], "inward": [1, 0, 0], "glass": "clear", "shape": "round"}])
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("w-0", errs[0])

    def test_lightmap_mesh_missing_in_glb(self):
        make(self.d, glb_doc={"asset": {"version": "2.0"}, "meshes": [{"name": "other", "primitives": [prim()]},
                                                                {"name": "test_glass_w-0", "primitives": [prim(False)]}]})
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("test_stone", errs[0])

    def test_lightmap_mesh_without_second_uv(self):
        make(self.d, glb_doc={"asset": {"version": "2.0"},
                              "meshes": [{"name": "test_stone", "primitives": [prim(False)]},
                                         {"name": "test_glass_w-0", "primitives": [prim(False)]}]})
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("TEXCOORD_1", errs[0])

    def test_window_mesh_missing_in_glb(self):
        make(self.d, glb_doc={"asset": {"version": "2.0"}, "meshes": [{"name": "test_stone", "primitives": [prim()]}]})
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("test_glass_w-0", errs[0])

    def test_lightmap_material_matches_glb(self):
        doc = {"asset": {"version": "2.0"}, "materials": [{"name": "stone"}, {"name": "glass_clear"}],
               "meshes": [{"name": "test_stone", "primitives": [dict(prim(), material=0)]},
                          {"name": "test_glass_w-0", "primitives": [dict(prim(False), material=1)]}]}
        lm = {"test_stone": {"file": "lightmaps/test_stone.webp", "intensity": 1.5, "material": "stone", "part": "all"}}
        make(self.d, glb_doc=doc, lightmaps=lm)
        self.assertEqual(cb.check(self.d, "test"), [])
        lm["test_stone"]["material"] = "plaster"
        make(self.d, glb_doc=doc, lightmaps=lm)
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("plaster", errs[0])

    def test_quick_build_rejected(self):
        make(self.d, quick=True)
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("quick", errs[0])
        self.assertEqual(cb.check(self.d, "test", allow_quick=True), [])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cb.main([self.d, "test"]), 1)
        self.assertEqual(cb.main([self.d, "test", "--allow-quick"]), 0)

    def test_blender_version_optional_but_a_string(self):
        make(self.d)
        self.assertEqual(cb.check(self.d, "test"), [])  # old manifest without the field
        make(self.d, blenderVersion="5.3.0")
        self.assertEqual(cb.check(self.d, "test"), [])
        make(self.d, blenderVersion=5.3)
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("blenderVersion", errs[0])

    def test_missing_model(self):
        make(self.d)
        os.remove(os.path.join(self.d, "test.glb"))
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("test.glb", errs[0])

    def test_wrong_id(self):
        make(self.d)
        errs = cb.check(self.d, "other")
        self.assertTrue(any("id" in e for e in errs), errs)

    def test_candles_and_lamps_are_points(self):
        make(self.d, candles=[[0.5, 0.5, 0.5]], lamps=[[0.2, 0.9, 0.1], [1, 1, 1]])
        self.assertEqual(cb.check(self.d, "test"), [])
        make(self.d, candles=[[0.5, 0.5, 0.5]])  # lamps optional
        self.assertEqual(cb.check(self.d, "test"), [])
        for bad, word in (([[0, 1]], "lamps[0]"), ([[0, "1", 0]], "lamps[0]"), ([[0, 0, float("nan")]], "lamps[0]"),
                          ({"x": 0}, "lamps must be a list"), ([[0.5, 0.5, 0.5], [0, 5, 0]], "lamps[1]")):
            with self.subTest(bad=bad):
                make(self.d, lamps=bad)
                errs = cb.check(self.d, "test")
                self.assertEqual(len(errs), 1, errs)
                self.assertIn(word, errs[0])
        make(self.d, candles=[[0, 0, 2]])
        errs = cb.check(self.d, "test")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("candles[0]", errs[0])

    def test_side_doors(self):
        make(self.d, sideDoors=[{"x": 0, "z": -12, "width": 3, "inward": [1, 0, 0]},
                                {"x": 5, "z": 9, "width": 2.5, "inward": [0, 0, -1]}])
        self.assertEqual(cb.check(self.d, "test"), [])
        for bad, word in (({"x": 0}, "must be a list"), ([{"x": 0, "z": 0, "width": 0, "inward": [1, 0, 0]}], "width"),
                          ([{"x": 0, "z": 0, "width": 3}], "inward"),
                          ([{"x": 0, "z": 0, "width": 3, "inward": [0.6, 0, 0.8]}], "inward"),
                          ([{"x": 0, "z": 0, "width": 3, "inward": [0, 1, 0]}], "inward")):
            with self.subTest(bad=bad):
                make(self.d, sideDoors=bad)
                errs = cb.check(self.d, "test")
                self.assertEqual(len(errs), 1, errs)
                self.assertIn(word, errs[0])

    def test_interior_ambient_positive(self):
        for bad in (0, -1, "x", None):
            make(self.d, interiorAmbient=bad)
            self.assertTrue(any("interiorAmbient" in e for e in cb.check(self.d, "test")), bad)

    def test_full_light_build(self):
        doc = {"asset": {"version": "2.0"},
               "meshes": [{"name": "test_stone", "primitives": [prim()]}, {"name": "test_apron", "primitives": [prim()]},
                          {"name": "test_glass_w-0", "primitives": [prim(False)]}]}
        lm = {"test_stone": {"file": "lightmaps/test_stone.webp", "intensity": 0.8, "stops": 12.5},
              "test_apron": {"file": "lightmaps/test_apron.webp", "intensity": 0.6, "stops": 6.0}}
        files = {"lightmaps/test_stone.webp": 2000, "lightmaps/test_apron.webp": 900, "glass/w-0.webp": 500}
        good = dict(lighting="full", lightmaps=lm, lightmapEncoding={"transfer": "log2"},
                    bakeSun={"elevationDeg": 35.7, "azimuthDeg": 217.5, "includesDirect": True},
                    apron={"mesh": "test_apron", "min": [-20, -40], "max": [60, 20], "open": [0.6, 0.59, 0.57]})
        make(self.d, glb_doc=doc, files=files, **good)
        self.assertEqual(cb.check(self.d, "test"), [])
        bad_cases = (
            ({"lighting": "baked"}, "lighting"),
            ({"lightmapEncoding": {"transfer": "srgb"}}, "log2"),
            ({"lightmaps": dict(lm, test_stone={"file": "lightmaps/test_stone.webp", "intensity": 0.8})}, "stops"),
            ({"apron": None}, "apron"),
            ({"apron": dict(good["apron"], mesh="test_ground")}, "test_ground"),
            ({"apron": dict(good["apron"], min=[70, -40])}, "min"),
            ({"apron": dict(good["apron"], open=[0.6, 0.5])}, "open"),
            ({"bakeSun": {"elevationDeg": 35.7}}, "includesDirect"),
        )
        for change, word in bad_cases:
            with self.subTest(change=change):
                make(self.d, glb_doc=doc, files=files, **dict(good, **change))
                errs = cb.check(self.d, "test")
                self.assertEqual(len(errs), 1, errs)
                self.assertIn(word, errs[0])

    def test_light_sets(self):
        """manifest.lightSets (the night looks): the day's meshes with the set's own apron."""
        doc = {"asset": {"version": "2.0"},
               "meshes": [{"name": "test_stone", "primitives": [prim()]}, {"name": "test_apron", "primitives": [prim()]},
                          {"name": "test_apron_night", "primitives": [prim()]},
                          {"name": "test_glass_w-0", "primitives": [prim(False)]}]}
        lm = {"test_stone": {"file": "lightmaps/test_stone.webp", "intensity": 0.8, "stops": 12.5},
              "test_apron": {"file": "lightmaps/test_apron.webp", "intensity": 0.6, "stops": 6.0}}
        nlm = {"test_stone": {"file": "lightmaps/night_moonlit/test_stone.webp", "intensity": 0.004, "stops": 12.5},
               "test_apron_night": {"file": "lightmaps/night_moonlit/test_apron_night.webp", "intensity": 0.003, "stops": 9.0}}
        files = {"lightmaps/test_stone.webp": 2000, "lightmaps/test_apron.webp": 900, "glass/w-0.webp": 500,
                 "lightmaps/night_moonlit/test_stone.webp": 1500, "lightmaps/night_moonlit/test_apron_night.webp": 700}
        apron = {"mesh": "test_apron", "min": [-20, -40], "max": [60, 20], "open": [0.6, 0.59, 0.57]}
        nset = {"look": "moonlit", "lightmaps": nlm, "interiorAmbient": 0.00002,
                "apron": dict(apron, mesh="test_apron_night", open=[0.0014, 0.0018, 0.0024])}
        good = dict(lighting="full", lightmaps=lm, lightmapEncoding={"transfer": "log2"},
                    bakeSun={"elevationDeg": 35.7, "azimuthDeg": 217.5, "includesDirect": True}, apron=apron,
                    night={"looks": {"moonlit": {"set": "night_moonlit"}}}, lightSets={"night_moonlit": nset})
        os.makedirs(os.path.join(self.d, "lightmaps", "night_moonlit"), exist_ok=True)
        make(self.d, glb_doc=doc, files=files, **good)
        self.assertEqual(cb.check(self.d, "test"), [])
        bad_cases = (
            ({"lightSets": None}, "no light set"),
            ({"night": {"looks": {"moonlit": {"set": "night_moonlit"}, "other": {"set": "night_other"}}}}, "'other'"),
            ({"lightSets": {"night_moonlit": dict(nset, lightmaps={"test_apron_night": nlm["test_apron_night"]})}}, "differ"),
            ({"lightSets": {"night_moonlit": dict(nset, lightmaps=dict(nlm, test_stone={"file": "lightmaps/night_moonlit/test_stone.webp", "intensity": 0.004}))}}, "stops"),
            ({"lightSets": {"night_moonlit": dict(nset, interiorAmbient=0)}}, "interiorAmbient"),
            ({"lightSets": {"night_moonlit": dict(nset, apron=None)}}, "apron"),
        )
        for change, word in bad_cases:
            with self.subTest(change=change):
                make(self.d, glb_doc=doc, files=files, **dict(good, **change))
                errs = cb.check(self.d, "test")
                self.assertEqual(len(errs), 1, errs)
                self.assertIn(word, errs[0])
        # a set's lightmap file must exist
        make(self.d, glb_doc=doc, files={k: v for k, v in files.items() if "night_moonlit/test_stone" not in k}, **good)
        os.remove(os.path.join(self.d, "lightmaps", "night_moonlit", "test_stone.webp"))
        self.assertTrue(any("night_moonlit/test_stone.webp" in e for e in cb.check(self.d, "test")))

    def test_glb_json_reader(self):
        make(self.d)
        doc = cb.glb_json(os.path.join(self.d, "test.glb"))
        self.assertEqual([m["name"] for m in doc["meshes"]], ["test_stone", "test_glass_w-0"])
        with open(os.path.join(self.d, "bad.glb"), "wb") as fh:
            fh.write(b"not a glb at all")
        with self.assertRaises(ValueError):
            cb.glb_json(os.path.join(self.d, "bad.glb"))


if __name__ == "__main__":
    unittest.main()
