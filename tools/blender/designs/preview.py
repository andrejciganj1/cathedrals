"""Preview build of a transept design study: python with Blender's `bpy` module, or
blender -b --python tools/blender/designs/preview.py -- <romanesque|gothic> <short|long|now> <out dir>.
Runs build_church.py --preview with the study in place of the church script (models/ is not touched).
Windows of one size share one drawing (kept in .cache/design-glass), because drawing glass takes minutes."""
import hashlib
import importlib
import os
import pickle
import runpy
import sys

import bpy  # noqa: F401  (outside Blender it has to come before bmesh)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
cid, option, out = argv

import glass_panel  # noqa: E402
import glass_pattern  # noqa: E402

CACHE = os.path.join(HERE, "..", "..", "..", ".cache", "design-glass")
draw = glass_pattern.pattern


def shared(seed, wp, hp, shape, stained, panel=None):
    name = hashlib.sha256(repr((wp, hp, shape, stained)).encode()).hexdigest()[:16]
    path = os.path.join(CACHE, name + ".pickle")
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        with open(f"{path}.{os.getpid()}.tmp", "wb") as f:
            pickle.dump(draw(7, wp, hp, shape, stained), f)
        os.replace(f"{path}.{os.getpid()}.tmp", path)
    with open(path, "rb") as f:
        return pickle.load(f)


glass_pattern.pattern = shared
glass_panel.load = glass_panel.resample = lambda *a: None  # figure panels in the glass: slow, not needed here
study = importlib.import_module(f"{cid}_transept")
church = importlib.import_module(f"churches.{cid}")
live = church.build
church.build = live if option == "now" else lambda: study.make(option)  # "now": the live church, to compare
sys.argv = ["blender", "--", cid, out, "--preview", "--no-glass-cache"]
runpy.run_path(os.path.join(HERE, "..", "build_church.py"), run_name="__main__")
