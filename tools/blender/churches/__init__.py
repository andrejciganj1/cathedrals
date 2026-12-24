"""Church definitions: each module has build() -> church.Church (pure Python)."""
import os
import sys

# the definitions import the flat tools/blender modules (geom, kit, church)
_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
