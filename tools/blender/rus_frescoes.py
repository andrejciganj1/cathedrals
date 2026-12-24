"""Wall paintings of the Rus' and Muscovy church: the layout of the fresco atlas and the pass that puts
it on the inside plaster.

The scheme follows Dionisy's painting of the Nativity cathedral at Ferapontov, 1502 (research/topics/
russian-furnishings-painting.md F3 to F16): painted cloths to 1.65 m, a tier of figures and Church
Councils on light blue above a green ground strip, scenes above, miracles and parables on the vaults,
medallions on the arches, soft red bands between. The pictures are photographs of those paintings (and
Rublev's Christ of 1408 at Vladimir for the dome, whose Pantocrator has no free photograph); the cloths,
grounds, bands and roundels' frames are drawn (tools/murals.py draw russian_orthodox). Which picture
hangs where is ours, except where the research names the place.

The pass that puts it on the walls is wallpaint.py's. Pure Python: tools/murals.py imports the layout too.
"""
from __future__ import annotations

import hashlib
import json

import wallpaint

MATERIAL = "frescoes"
IMAGE = "assets/murals/russian_orthodox.webp"
SIZE = (4096, 4096)
PAD = 6  # px round every region that repeat its edge (filtering never reaches a neighbour)

# name -> (x, y, w, h) px in the atlas, row 0 at the top, padding included
REGIONS = {
    "lepta": (0, 0, 1024, 768), "banquet": (1024, 0, 1024, 768), "cana": (2048, 0, 1024, 768), "jairus": (3072, 0, 1024, 768),
    "nestorius": (0, 768, 808, 880), "fifth": (808, 768, 934, 880), "third": (1742, 768, 568, 880),
    "bishop": (2310, 768, 531, 880), "michael": (2841, 768, 480, 880), "angel": (3321, 768, 431, 880),
    "birth": (0, 1648, 1140, 740), "virgin_child": (1140, 1648, 1140, 740), "nicholas": (2280, 1648, 1000, 507),
    "christ": (3280, 1648, 740, 740),
    "m_archangel": (0, 2388, 512, 512), "m_boris": (512, 2388, 512, 512), "m_gleb": (1024, 2388, 512, 512),
    "m_cross": (1536, 2388, 512, 512), "ground": (2048, 2388, 512, 512),
    "beam": (2560, 2388, 1536, 112), "velvet": (2560, 2500, 768, 244),  # the icon screen's painted beams and cloths
    "cloth": (0, 2900, 4096, 700), "ornament": (0, 3600, 4096, 216), "band": (0, 3816, 4096, 64), "grass": (0, 3880, 4096, 96),
}
# strips and tiles: metres of wall that one region covers (width, height); they repeat along u ("ground" both ways)
TILES = {"cloth": (9.6, 1.65), "ornament": (9.6, 0.5), "band": (9.6, 0.15), "grass": (9.6, 0.22), "ground": (1.6, 1.6)}
# photographs: region -> (asset in assets/cc0, crop as fractions, saturation, contrast)
PHOTOS = {
    "lepta": ("fer_lepta", (0.01, 0.01, 0.99, 0.99), 1.0, 1.0), "banquet": ("fer_banquet", (0.01, 0.01, 0.99, 0.99), 1.0, 1.0),
    "cana": ("fer_cana", (0.01, 0.01, 0.99, 0.99), 1.0, 1.0), "jairus": ("fer_jairus", (0.01, 0.01, 0.99, 0.99), 1.0, 1.0),
    "nestorius": ("fer_council_nestorius", (0.02, 0.03, 0.955, 0.885), 0.9, 1.0),
    "fifth": ("fer_council_fifth", (0.015, 0.015, 0.985, 0.985), 1.1, 1.05),
    "third": ("fer_council_third", (0.13, 0.09, 0.83, 0.94), 1.3, 1.25),
    "bishop": ("fer_bishop", (0.165, 0.09, 0.775, 0.865), 1.0, 1.0),
    "michael": ("fer_portal", (0.022, 0.437, 0.232, 0.718), 0.85, 1.0), "angel": ("fer_portal", (0.792, 0.447, 0.965, 0.71), 0.85, 1.0),
    "birth": ("fer_portal", (0.055, 0.207, 0.435, 0.4), 0.85, 1.0), "virgin_child": ("fer_portal", (0.555, 0.207, 0.962, 0.4), 0.85, 1.0),
    "nicholas": ("fer_nicholas", (0.0, 0.0, 1.0, 1.0), 0.6, 0.9), "christ": ("rublev_christ", (0.016, 0.022, 0.970, 0.988), 0.95, 1.05),
    "m_archangel": ("fer_archangel", (0.02, 0.0, 0.98, 0.72), 0.95, 1.0),
    "m_boris": ("fer_boris_gleb", (0.0, 0.15, 0.51, 0.98), 0.75, 1.0), "m_gleb": ("fer_boris_gleb", (0.51, 0.16, 1.0, 0.98), 0.75, 1.0),
}

PHOTO_LUM = 150  # mean brightness (0 to 255) the photographs are drawn toward
CLOTH_TOP = 1.65  # F15
BAND = 0.15
T1 = (CLOTH_TOP + BAND, 4.0)  # the first figured tier (F16: 2.3 m high, up to the window sills)
T2 = (4.0 + BAND, 6.9)  # between and over the lower windows
T3 = (6.9 + BAND, 9.3)  # scenes on the middle bays
BEAM_REPEAT = 1.575  # metres of beam per repeat of its painted flowers
MEDALLIONS = ("m_archangel", "m_boris", "m_cross", "m_gleb")


ATLAS = wallpaint.Atlas(MATERIAL, IMAGE, SIZE, PAD, REGIONS, TILES)
board, paint = ATLAS.board, ATLAS.paint


def layout_hash(version, sources):
    """Hash of the layout, the photographs and the painter's version (assets/murals/russian_orthodox.json)."""
    blob = json.dumps({"size": SIZE, "pad": PAD, "regions": REGIONS, "tiles": TILES, "photos": PHOTOS, "sources": sources,
                       "painter": version}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


class Wall(wallpaint.Wall):
    def __init__(self):
        super().__init__(ATLAS)

    def lower(self):
        """The painted cloths, the first tier's bands and its strip of green ground."""
        return self.strip("cloth", 0.0).strip("band", CLOTH_TOP).strip("grass", T1[0]).strip("band", T1[1])
