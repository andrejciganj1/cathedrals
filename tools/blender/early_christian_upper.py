"""The mosaics high on the Early Christian nave walls and under the arches: the layout of their atlas
(wallpaint.Atlas), drawn by tools/murals.py.

Facts: research/topics/early-christian-textiles-mosaics.md F30, F37, F39 (Sant'Apollinare Nuovo in Ravenna,
the two upper zones of Theodoric's time: robed men with books and scrolls between the windows, small scenes
of Christ above) and research/periods/01-early-christian.md F117 (arch soffits in patterns like weaving),
F129. The figures and scenes are photographs (assets/cc0); the gold ground, the borders and the soffits'
pattern are drawn. Which figure stands where is ours. Pure Python (tools/murals.py imports it).
"""
from __future__ import annotations

import byzantine_mosaics
import wallpaint

SIZE = (4096, 4096)
PAD = 6
SAINTS = tuple(f"saint{k}" for k in range(6))
SCENES = tuple(f"scene{k}" for k in range(4))
REGIONS = {n: (680 * i, 0, 680, 1500) for i, n in enumerate(SAINTS)}
REGIONS.update({n: (1024 * i, 1500, 1024, 531) for i, n in enumerate(SCENES)})
REGIONS["shell"] = (2300, 2220, 816, 548)
REGIONS.update({"gold": (0, 2220, 1036, 1036), "soffit": (1036, 2220, 1236, 836), "border": (0, 3256, 4096, 140)})
TILES = {"gold": (2.4, 2.4), "soffit": (1.2, 0.8), "border": (6.4, 0.2)}
UPPER = wallpaint.Atlas("mosaic_upper", "assets/murals/early_christian_upper.webp", SIZE, PAD, REGIONS, TILES, ground="gold",
                        others=(byzantine_mosaics.MARBLE,))
# region -> (asset, quarter turns clockwise, crop, outline or None), as byzantine_mosaics.PHOTOS
PHOTOS = {
    "saint0": ("ravenna_nuovo_03", 0, (0.410, 0.395, 0.655, 0.925), None), "saint1": ("ravenna_nuovo_05", 0, (0.402, 0.280, 0.640, 0.835), None),
    "saint2": ("ravenna_nuovo_06", 0, (0.408, 0.335, 0.625, 0.905), None), "saint3": ("ravenna_nuovo_08", 0, (0.393, 0.285, 0.632, 0.935), None),
    "saint4": ("ravenna_nuovo_10", 0, (0.372, 0.270, 0.632, 0.875), None), "saint5": ("ravenna_nuovo_01", 0, (0.310, 0.270, 0.505, 0.880), None),
    "scene0": ("ravenna_nuovo_03", 0, (0.080, 0.207, 0.360, 0.362), None), "scene1": ("ravenna_nuovo_08", 0, (0.076, 0.047, 0.353, 0.230), None),
    "scene2": ("ravenna_nuovo_08", 0, (0.637, 0.047, 0.910, 0.230), None), "scene3": ("ravenna_nuovo_10", 0, (0.355, 0.038, 0.650, 0.217), None),
    "shell": ("ravenna_nuovo_08", 0, (0.388, 0.047, 0.622, 0.255), None),
}
SAINT_H, SAINT_Z = 3.1, 10.95  # metres: between the windows (sills 10.7, crowns 14.1)
SCENE_H, SCENE_Z = 1.05, 14.52  # and the shell niches over the figures (F37)
BORDERS = (14.28, 15.62)  # foot of the borders under and over the scenes
