"""Dome mosaic and wall paint of the Pre-Romanesque palace chapel: the two atlases' layouts (wallpaint.Atlas).

Dome (research/topics/pre-romanesque-interior.md F25 to F29, F62): twenty-four elders who have risen and
offer their crowns, stars on gold, Christ enthroned on the east; the elders are drawn by tools/murals.py
after the white-robed elders of about 820 in Santa Prassede, Rome; the evangelists' symbols are
photographs of that mosaic and Christ is a miniature of 781 to 783 made at Charlemagne's court (the
Godescalc Evangelistary). The dome's own first picture is lost: subject and date are debated, and this
one is ours. Walls: the inscription in red letters that Einhard describes (F15), and a painted parapet
and bands on lime plaster (plausible, F21). Pure Python (tools/murals.py imports it).
"""
from __future__ import annotations

import wallpaint

PAD = 6
SIZE = (4096, 4096)
ELDERS = ("elder1", "elder2", "elder3", "elder4")  # they turn to the right as drawn; `elder1l` and so on to the left
SYMBOLS = ("matthew", "john", "luke", "mark")
REGIONS = {
    "christ": (1920, 0, 780, 1100), "matthew": (2700, 0, 680, 680), "john": (3380, 0, 680, 680),
    "luke": (2700, 680, 680, 680), "mark": (3380, 680, 680, 680),
    "gold": (2700, 1360, 1036, 1036), "star": (3736, 1360, 300, 300),
    "vine": (0, 1800, 2400, 160), "line": (0, 1960, 2400, 64),
}
REGIONS.update({n: (480 * i, 0, 480, 900) for i, n in enumerate(ELDERS)})
REGIONS.update({n + "l": (480 * i, 900, 480, 900) for i, n in enumerate(ELDERS)})
TILES = {"gold": (2.4, 2.4), "vine": (5.4, 0.36), "line": (5.4, 0.14)}
DOME = wallpaint.Atlas("dome_mosaic", "assets/murals/carolingian_dome.webp", SIZE, PAD, REGIONS, TILES, ground="gold")
# region -> (asset, quarter turns, crop, outline kept), as in byzantine_mosaics.PHOTOS
PHOTOS = {
    "christ": ("godescalc_christ", 0, (0.12, 0.085, 0.86, 0.835), ((0.455, 0.095), (0.36, 0.13), (0.305, 0.20), (0.32, 0.27), (0.30, 0.36), (0.20, 0.45), (0.13, 0.52), (0.17, 0.61),
               (0.24, 0.68), (0.25, 0.80), (0.27, 0.825), (0.74, 0.815), (0.73, 0.68), (0.80, 0.60), (0.83, 0.52), (0.77, 0.45), (0.66, 0.40), (0.66, 0.28), (0.61, 0.20), (0.56, 0.13))),
    "matthew": ("prassede_arch_left", 0, (0.2667, 0.2918, 0.4800, 0.6704), (
        (0.2752, 0.3259), (0.3008, 0.3259), (0.3264, 0.3032), (0.3371, 0.3486), (0.3520, 0.4168), (0.3733, 0.3903), (0.3947, 0.3827), (0.3861, 0.3259), (0.4160, 0.3259),
        (0.4437, 0.3259), (0.4587, 0.4243), (0.4672, 0.5001), (0.4587, 0.5569), (0.4501, 0.5796), (0.4331, 0.6553), (0.3627, 0.6477), (0.3200, 0.6288), (0.3157, 0.5796),
        (0.3264, 0.5341), (0.2987, 0.4887), (0.2880, 0.4054))),
    "john": ("prassede_arch_right", 0, (0.4600, 0.4023, 0.6711, 0.7769), (
        (0.4727, 0.4360), (0.5254, 0.4322), (0.5212, 0.4922), (0.5487, 0.4884), (0.5740, 0.5109), (0.5930, 0.5596), (0.6036, 0.5371), (0.6014, 0.4322), (0.6458, 0.4285),
        (0.6542, 0.5072), (0.6584, 0.5709), (0.6563, 0.6795), (0.6331, 0.7170), (0.6120, 0.7357), (0.5444, 0.7395), (0.5001, 0.7395), (0.4959, 0.6758), (0.4706, 0.6645),
        (0.4663, 0.6083))),
    "luke": ("prassede_arch_right", 0, (0.6611, 0.4141, 0.8633, 0.7730), (
        (0.6874, 0.4356), (0.7359, 0.4356), (0.7299, 0.4966), (0.7622, 0.5074), (0.7926, 0.5648), (0.8006, 0.5218), (0.8027, 0.4392), (0.8451, 0.4392), (0.8552, 0.6115),
        (0.8451, 0.6653), (0.8370, 0.7120), (0.8027, 0.7299), (0.7521, 0.7227), (0.6914, 0.7263), (0.6834, 0.6904), (0.6935, 0.6545), (0.6773, 0.6366), (0.6692, 0.6007),
        (0.6732, 0.5218))),
    "mark": ("prassede_arch_left", 0, (0.0533, 0.2899, 0.2756, 0.6842), (
        (0.0600, 0.3372), (0.0867, 0.3214), (0.1133, 0.3214), (0.1200, 0.4082), (0.1467, 0.3845), (0.1778, 0.3727), (0.1778, 0.3254), (0.2089, 0.3411), (0.2444, 0.3214),
        (0.2600, 0.3885), (0.2756, 0.4673), (0.2733, 0.5265), (0.2600, 0.5856), (0.2289, 0.5817), (0.2289, 0.6488), (0.2000, 0.6566), (0.1867, 0.6724), (0.1644, 0.6527),
        (0.1422, 0.6330), (0.1022, 0.6093), (0.0778, 0.5975), (0.0756, 0.4871), (0.0667, 0.4082))),
}
FIELD = (196, 156, 72)

# --- walls ---
# The verses on the cornice, one line to each of the octagon's eight sides from the east side on, to the
# right (Einhard gives only the last words; the rest after the record of the lost original, F15)
VERSES = ("CUM LAPIDES VIVI PACIS CONPAGE LIGANTUR", "INQUE PARES NUMEROS OMNIA CONVENIUNT",
          "CLARET OPUS DOMINI TOTAM QUI CONSTRUIT AULAM", "EFFECTUSQUE PIIS DAT STUDIIS HOMINUM",
          "QUORUM PERPETUI DECORIS STRUCTURA MANEBIT", "SI PERFECTA AUCTOR PROTEGAT ATQUE REGAT",
          "SIC DEUS HOC TUTUM STABILI FUNDAMINE TEMPLUM", "QUOD KAROLUS PRINCEPS CONDIDIT ESSE VELIT")
VERSE_SIZE = (5.6, 0.42)  # metres
W_REGIONS = {f"verse{k}": (0, 210 * k, 2696, 210) for k in range(8)}
W_REGIONS.update({"parapet": (0, 1680, 2072, 560), "band": (0, 2240, 2072, 130), "plaster": (2696, 0, 1036, 1036)})
W_TILES = {"parapet": (4.8, 1.25), "band": (4.8, 0.28), "plaster": (2.6, 2.6)}
WALL = wallpaint.Atlas("painted_plaster", "assets/murals/carolingian_walls.webp", SIZE, PAD, W_REGIONS, W_TILES, ground="plaster")
