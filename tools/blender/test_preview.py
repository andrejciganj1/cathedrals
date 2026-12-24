"""Tests for tools/preview.py (which churches a saved file rebuilds). Run: python3 -I tools/blender/test_preview.py"""
import importlib.util
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("preview", os.path.join(os.path.dirname(HERE), "preview.py"))
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)

IDS = ["romanesque", "gothic"]


class Affected(unittest.TestCase):
    def test_church_file_rebuilds_that_church(self):
        self.assertEqual(preview.affected({"churches/gothic.py"}, IDS), ["gothic"])

    def test_shared_file_rebuilds_all_in_layout_order(self):
        self.assertEqual(preview.affected({"kit.py"}, IDS), IDS)
        self.assertEqual(preview.affected({"churches/gothic.py", "geom.py"}, IDS), IDS)

    def test_church_not_being_previewed_is_ignored(self):
        self.assertEqual(preview.affected({"churches/baroque.py"}, IDS), [])
        self.assertEqual(preview.affected({"churches/gothic.py"}, ["romanesque"]), [])

    def test_sources_skip_tests_and_include_church_files(self):
        found = preview.sources()
        self.assertIn("kit.py", found)
        self.assertIn(os.path.join("churches", "romanesque.py"), found)
        self.assertFalse(any(os.path.basename(k).startswith("test_") for k in found))

    def test_layout_ids(self):
        world = os.path.join(os.path.dirname(os.path.dirname(HERE)), "src", "world")
        with open(os.path.join(world, "periods.json")) as fh:
            periods = json.load(fh)["periods"]
        expected = []
        for p in periods:
            if p.get("planned"):
                continue
            with open(os.path.join(world, p["layout"])) as fh:
                expected += [c["id"] for c in json.load(fh)["churches"]]
        self.assertEqual(preview.church_ids(), expected)
        self.assertEqual(set(IDS) - set(expected), set())


if __name__ == "__main__":
    unittest.main()
