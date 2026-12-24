"""Hashes of the build inputs besides a church's definition (pure Python, stdlib only): the texture
recipes and scan loading, the weathering, and the CC0 assets (their lock). build_church.py writes them
to the manifest as `inputs`; test_models_fresh.py fails when the committed ones differ, so a change
in any of them needs a rebuild of every church."""
from __future__ import annotations

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import cc0  # noqa: E402  (tools/cc0.py)

FILES = ("textures.py", "scanload.py", "weather.py")


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def input_hashes():
    out = {name: _sha(os.path.join(HERE, name)) for name in FILES}
    out["assets"] = cc0.lock_hash()
    return out
