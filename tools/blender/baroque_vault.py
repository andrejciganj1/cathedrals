"""Gaulli's paintings from Il Gesù on the Baroque church's vaults, in one square image (wallpaint.Atlas): the Triumph of
the Name of Jesus on the nave vault, Paradise in the dome and the four pendentives (research/topics/baroque-furnishings.md
F14, F15, F21). Pure Python; the photographs of the crossing are laid out by tools/murals_photos.py `crossing`."""
from __future__ import annotations

import math

import wallpaint

SIZE = (3072, 3072)
PAD = 4
REGIONS = {"triumph": (0, 0, 1704, 3072), "ground": (1704, 0, 512, 512), "dome": (1704, 512, 1368, 1368),
           "pendentive_0": (1704, 1880, 684, 596), "pendentive_1": (2388, 1880, 684, 596),
           "pendentive_2": (1704, 2476, 684, 596), "pendentive_3": (2388, 2476, 684, 596)}
VAULT = wallpaint.Atlas("vault_painting", "assets/murals/baroque_vault.webp", SIZE, PAD, REGIONS, {"ground": (1.0, 1.0)})
PHOTOS = {"triumph": ("gaulli_vault", 0, (0.05, 0.10, 0.95, 0.985), None)}
FILL = (150, 120, 84)
LENGTH = 15.6  # metres along the nave; the width across the vault follows from the picture
X0 = 2.7  # its west end

# The dome, photographed straight up from the crossing's floor with the altar at the bottom of the picture, so the picture's
# right is the church's south. Fractions of the photograph: (centre x, centre y, radius) of the painting's rim and of the
# ring round its eye.
DOME_PHOTO = ("gaulli_dome", tuple((v / 960 - 0.17) / 0.66 for v in (477.5, 479.0)) + (283 / 960 / 0.66,),
              tuple((v / 960 - 0.17) / 0.66 for v in (479.0, 477.0)) + (44 / 960 / 0.66,))
DOME_EYE = 0.16  # radius of the eye's ring in the dome region, the rim being 1
DOME_FILL = 0.985  # radius of the rim in the region, half its width being 1

# The pendentives, from one photograph of the whole crossing taken the same way up. Pixels of its 1920 x 1280 preview: the
# middle of the drum, and each painted edge at the pendentive's foot, halfway (as seen) and at the arch's crown.
PEND_PHOTO = ("gaulli_pendentives", (1920, 1280), (1003.0, 646.0))
_E, _N, _W, _S = (1003, 1110), (530, 640), (1003, 183), (1478, 640)
# Pendentive k stands between the angles 90 k and 90 k + 90 degrees from the east towards the north.
PEND_EDGES = ((((520, 1235), (751, 1145), _E), ((455, 1165), (523, 917), _N)),
              (((398, 130), (493, 385), _N), ((455, 95), (721, 180), _W)),
              (((1530, 38), (1266, 158), _W), ((1578, 112), (1492, 365), _S)),
              (((1575, 1165), (1513, 917), _S), ((1528, 1200), (1281, 1146), _E)))
PEND_FOOT = 0.08  # the pendentive meshes start this far up (renaissance._pendentives)
PEND_EYE = 3.9  # the camera's depth under the springing, in half spans of the crossing


def dome_uv(dx, dy, z, eye_z, z0, r0, z_eye, r_eye):
    """Atlas uv of a point of the inner shell, (dx, dy) from its axis: as seen from eye height on the floor, so the
    painting looks from there as it does in the photograph. z0, r0: the rim; z_eye, r_eye: the edge of the eye."""
    seen = lambda r, h: r / (h - eye_z)
    rim, eye, here = seen(r0, z0), seen(r_eye, z_eye), seen(math.hypot(dx, dy), z)
    p = (DOME_EYE + (1 - DOME_EYE) * (here - eye) / (rim - eye)) * DOME_FILL
    a = math.atan2(dy, dx)
    return VAULT.region_uv("dome", 0.5 - 0.5 * p * math.sin(a), 0.5 - 0.5 * p * math.cos(a))


def pendentive_point(k, u, t):
    """Where the photograph shows the point u (0 to 1 around), t (foot to top) of pendentive k: arrays or numbers."""
    import numpy as np
    fr = PEND_FOOT + (1 - PEND_FOOT) * t
    w = np.sqrt(np.maximum(0.0, 1 - fr * fr)) / (PEND_EYE + fr) / (math.sqrt(1 - PEND_FOOT ** 2) / (PEND_EYE + PEND_FOOT))
    cx, cy = PEND_PHOTO[2]
    ends = []
    for foot, mid, crown in PEND_EDGES[k]:
        ends.append([foot[i] * w * (2 * w - 1) + mid[i] * 4 * w * (1 - w) + crown[i] * (1 - w) * (1 - 2 * w) for i in (0, 1)])
    r = [np.hypot(x - cx, y - cy) for x, y in ends]
    a = [np.arctan2(y - cy, x - cx) for x, y in ends]
    turn = (a[1] - a[0] + np.pi) % (2 * np.pi) - np.pi
    rr = (r[0] + (r[1] - r[0]) * u) * (1 + 0.03 * np.sin(np.pi * u) * t)
    aa = a[0] + turn * u
    return cx + rr * np.cos(aa), cy + rr * np.sin(aa)
