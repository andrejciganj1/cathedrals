"""Gate for the built clerics (assets/people/LOCK.json): input records and licences, and every model in
models/clergy/ fresh against tools/blender/build_cleric.py. Run: python3 -I tools/blender/test_people.py"""
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import people  # noqa: E402


class PeopleTest(unittest.TestCase):
    def test_lock_and_models(self):
        self.assertEqual(people.verify(people.load()), [])

    def test_rules_are_enforced(self):
        lock = people.load()
        for name, change, needle in (("makehuman_system_assets", {"licence": "CC-BY-ND-4.0"}, "is not one of"),
                                     ("makehuman_system_assets", {"page": ""}, "page"),
                                     ("mpfb", {"licence": "proprietary"}, "tool licence"),
                                     ("mpfb", {"sha256": ""}, "no sha256")):
            bad = copy.deepcopy(lock)
            bad["inputs"][name].update(change)
            self.assertTrue(any(needle in e for e in people.verify(bad)), (change, people.verify(bad)))

    def test_stale_and_unlisted_models(self):
        lock = people.load()
        for mid in lock["models"]:
            bad = copy.deepcopy(lock)
            bad["models"][mid]["inputs"] = "0" * 64
            self.assertTrue(any("stale" in e for e in people.verify(bad)))
            bad = copy.deepcopy(lock)
            del bad["models"][mid]
            self.assertTrue(any("not in the lock" in e for e in people.verify(bad)))


if __name__ == "__main__":
    unittest.main()
