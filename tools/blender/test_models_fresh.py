"""Freshness of the committed models (pure Python, no Blender).

Each models/<id>/manifest.json carries `source`, the sha256 of church.manifest(build()) at build
time (church.source_hash), and `inputs`, the hashes of the texture, scan and weathering code and of
the CC0 asset lock (inputs.input_hashes). If either changed without a rebuild, they differ.
Run: python3 -I tools/blender/test_models_fresh.py
"""
import importlib
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))

import church  # noqa: E402
import inputs  # noqa: E402

IDS = ("early_christian", "byzantine", "pre_romanesque", "romanesque", "gothic", "renaissance", "baroque", "russian_orthodox",
       "protestant", "neoclassical", "modern")


class ModelsFresh(unittest.TestCase):
    def test_committed_manifests_match_their_definitions(self):
        for cid in IDS:
            with self.subTest(church=cid):
                mod = importlib.import_module(f"churches.{cid}")
                with open(os.path.join(ROOT, "models", cid, "manifest.json")) as fh:
                    committed = json.load(fh)
                fresh = church.source_hash(church.manifest(mod.build()))
                self.assertEqual(
                    committed["source"], fresh,
                    f"models/{cid} is stale: the {cid} definition changed since the last build; "
                    f"rebuild it (see AGENTS.md)")
                self.assertEqual(
                    committed.get("inputs"), inputs.input_hashes(),
                    f"models/{cid} is stale: textures, scans, weathering or the CC0 assets changed "
                    f"since the last build; rebuild it (see AGENTS.md)")


if __name__ == "__main__":
    unittest.main()
