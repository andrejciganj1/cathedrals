"""Altarpieces: which painting hangs in which retable, the canvas sizes, and the atlas layout, one
`Layout` per church (pure Python, stdlib only; shared by churches/baroque.py, churches/renaissance.py,
tools/altarpieces.py (which builds the atlases) and the tests).

Every painting is a public-domain reproduction recorded in assets/cc0/LOCK.json (a `kind: "image"`
asset; facts in research/topics/altarpieces.md for the Baroque, renaissance-altarpieces.md for the
Renaissance). One square atlas image per church (assets/altarpieces/<church>.webp, built by
tools/altarpieces.py) holds its paintings, and the front face of each retable's canvas maps one
rectangle of it (ATLAS_PX square, image row 0 at the top).

A canvas keeps its retable's height and takes the painting's proportions, unless that makes it wider
than the retable leaves room for; then the width is held and the height shrinks. The churches are
idealised: the grouping of the paintings is the game's choice, not a real church's programme.
"""
from __future__ import annotations

import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LOCK = os.path.join(ROOT, "assets", "cc0", "LOCK.json")

MATERIAL = "altarpieces"  # the canvases (a furnishing: left out of interiorAmbient); one per church's glb
ATLAS_PX = 4096
PAD = 8  # px of bled edge round every painting (mipmaps never mix neighbours)
SKY = 8  # px: skyline packing column width

_LOCK = {}


def _lock():
    if "lock" not in _LOCK:
        with open(LOCK) as fh:
            _LOCK["lock"] = json.load(fh)
    return _LOCK["lock"]


def image_px(name, lock=None):
    """(width, height) px of a painting's derivative (its proportions)."""
    w, h = (lock or _lock())["assets"][name]["derivatives"]["color"]["px"]
    return w, h


def _pack(sizes, scale, atlas_px=ATLAS_PX):
    """Skyline (bottom-left) packing of {name: (w px float, h px float)} at `scale` in a square of
    `atlas_px`, tallest first (ties by name). {name: (x0, y0, x1, y1)} of the image area (PAD px inside
    its cell), or None if it does not fit."""
    order = sorted(sizes, key=lambda n: (-sizes[n][1], n))
    cols = atlas_px // SKY
    sky = [0] * cols
    rects = {}
    for n in order:
        w = max(8, round(sizes[n][0] * scale))
        h = max(8, round(sizes[n][1] * scale))
        cw = -(-(w + 2 * PAD) // SKY)
        ch = h + 2 * PAD
        if cw > cols:
            return None
        best = None
        for c in range(cols - cw + 1):
            y = max(sky[c:c + cw])
            if best is None or y < best[0]:
                best = (y, c)
        y, c = best
        if y + ch > atlas_px:
            return None
        for k in range(c, c + cw):
            sky[k] = y + ch
        x = c * SKY
        rects[n] = (x + PAD, y + PAD, x + PAD + w, y + PAD + h)
    return rects


class Cut:
    """The outline of a panel that is not a rectangle (a painted cross), measured on its photo at
    `size` px (row 0 at the top): `rects` (x0, y0, x1, y1), which touch or overlap, and `discs`
    (cx, cy, rx, ry), the haloes and roundels that stand a little proud. The atlas shows the board's
    colour everywhere else, so no background of the photo reaches the model."""

    def __init__(self, size, rects, discs=()):
        w, h = size
        self.rects = tuple((x0 / w, y0 / h, x1 / w, y1 / h) for x0, y0, x1, y1 in rects)
        self.discs = tuple((x / w, y / h, rx / w, ry / h) for x, y, rx, ry in discs)

    def data(self):
        return {"rects": self.rects, "discs": self.discs}


class Layout:
    """One church's altarpieces.

    slots: slot -> (painting, (canvas height m, widest canvas m)); tags: slot -> quiz and label tag
    (`<church>.<tag>` in src/text/en.js); ref: the slot whose canvas gives `density`; arched:
    round-headed paintings whose photographs show white outside the arch (the atlas fills what is
    white and reaches a top corner with `spandrel`, so the arch reads as framed by gilded spandrels);
    cuts: painting -> Cut, for panels that are not rectangles; gain: how much
    brighter (linear light) the photos are shown, for a dark photo seen in the shade, one number or painting -> number; material: the glb material of the canvases (a furnishing); atlas_px: the side of the square atlas
    (a church with few images takes a smaller one)."""

    PAD = PAD

    def __init__(self, church, slots, tags, ref, arched=(), spandrel=(168, 130, 66), material=MATERIAL,
                 atlas_px=ATLAS_PX, cuts=None, gain=1.0):
        assert set(tags) == set(slots), church
        self.church = church
        self.MATERIAL = material
        self.ATLAS_PX = atlas_px
        self.IMAGE = f"assets/altarpieces/{church}.webp"  # repo-relative (Church.artwork)
        self.JSON = f"assets/altarpieces/{church}.json"
        self.SLOTS = slots
        self.TAGS = tags
        self.REF = ref
        self.ARCHED = tuple(arched)
        self.SPANDREL = tuple(spandrel)
        self.CUTS = dict(cuts or {})
        self.GAIN = gain
        self._rects = None

    def canvas(self, slot, lock=None):
        """(width, height) m of a slot's canvas: the retable's height at the painting's proportions, or
        the retable's widest canvas and the height that keeps the proportions."""
        name, (h, w_max) = self.SLOTS[slot]
        pw, ph = image_px(name, lock)
        w = h * pw / ph
        if w > w_max:
            w, h = w_max, w_max * ph / pw
        return round(w, 4), round(h, 4)

    def atlas(self, lock=None):
        """{painting: (x0, y0, x1, y1)} in atlas pixels (row 0 at the top): every painting at the same
        density (px per metre of canvas), the largest whole density at which all fit."""
        if lock is None and self._rects is not None:
            return dict(self._rects)
        sizes = {name: self.canvas(slot, lock) for slot, (name, _) in self.SLOTS.items()}
        lo, hi = 1.0, 4000.0
        for _ in range(24):
            mid = (lo + hi) / 2
            if _pack(sizes, mid, self.ATLAS_PX) is None:
                hi = mid
            else:
                lo = mid
        rects = _pack(sizes, float(int(lo)), self.ATLAS_PX)
        if lock is None:
            self._rects = rects
        return dict(rects)

    def density(self, lock=None):
        """px per metre of canvas in the atlas."""
        r = self.atlas(lock)
        name, _ = self.SLOTS[self.REF]
        return (r[name][3] - r[name][1]) / self.canvas(self.REF, lock)[1]

    def uv_rect(self, slot, rects=None):
        """(u0, v0, u1, v1) Blender uvs (v up, image bottom at v = 0) of a slot's atlas rectangle."""
        x0, y0, x1, y1 = (rects or self.atlas())[self.SLOTS[slot][0]]
        n = self.ATLAS_PX
        return (x0 / n, 1 - y1 / n, x1 / n, 1 - y0 / n)

    def layout_hash(self, lock=None):
        """sha256 of the atlas layout (tools/altarpieces.py records it next to the atlas image)."""
        data = {"size": self.ATLAS_PX, "pad": PAD, "rects": self.atlas(lock), "arched": list(self.ARCHED),
                "spandrel": list(self.SPANDREL),
                "sources": {n: (lock or _lock())["assets"][n]["derivatives"]["color"]["sha256"]
                            for n, _ in self.SLOTS.values()}}
        if self.GAIN != 1.0:
            data["gain"] = self.GAIN
        if self.CUTS:
            data["cuts"] = {n: c.data() for n, c in self.CUTS.items()}
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


# --- Baroque (churches/baroque.py) ---
# Retable kinds: (canvas height m, widest canvas the retable has room for m). North is on the left of a
# visitor facing the high altar (east), so St Ignatius stands in the north transept and St Francis
# Xavier in the south one, as in Il Gesu. Chapels: "chapel_<n|s><i>", i = 0 the westernmost.
_B_HIGH, _B_TRANSEPT, _B_CHAPEL = (5.0, 3.9), (4.2, 2.74), (2.4, 1.64)
BAROQUE = Layout(
    "baroque",
    slots={
        "high": ("altar_guercino_petronilla", _B_HIGH),
        "transept_n": ("altar_rubens_ignatius", _B_TRANSEPT),
        "transept_s": ("altar_rubens_xavier", _B_TRANSEPT),
        "chapel_n0": ("altar_caravaggio_entombment", _B_CHAPEL),
        "chapel_n1": ("altar_caravaggio_loreto", _B_CHAPEL),
        "chapel_n2": ("altar_domenichino_jerome", _B_CHAPEL),
        "chapel_s0": ("altar_reni_peter", _B_CHAPEL),
        "chapel_s1": ("altar_sacchi_romuald", _B_CHAPEL),
        "chapel_s2": ("altar_valentin_processus", _B_CHAPEL),
    },
    tags={
        "high": "petronilla",
        "transept_n": "ignatius",
        "transept_s": "xavier",
        "chapel_n0": "entombment",
        "chapel_n1": "loreto",
        "chapel_n2": "jerome",
        "chapel_s0": "crucifixion-peter",
        "chapel_s1": "romuald",
        "chapel_s2": "processus",
    },
    ref="high",
    arched=("altar_guercino_petronilla", "altar_reni_peter"),
    # the chapels are dark (research/periods/06-baroque.md F23) and so are their paintings
    gain={"altar_caravaggio_entombment": 1.9, "altar_caravaggio_loreto": 1.9, "altar_domenichino_jerome": 1.6,
          "altar_reni_peter": 1.7, "altar_sacchi_romuald": 1.4, "altar_valentin_processus": 1.8},
)

# --- Renaissance (churches/renaissance.py) ---
# Six chapel altars against the transept walls (renaissance.SIDE_ALTARS): east_<n|s>0 nearer the
# crossing and east_<n|s>1 nearer the end wall, on each arm's east wall; west_<n|s> on its west wall.
# Every frame holds a canvas up to 2.2 m high and 2.3 m wide (most Florentine pale are near square).
_R_CHAPEL = (2.2, 2.3)
RENAISSANCE = Layout(
    "renaissance",
    slots={
        "east_n0": ("altar_lippi_annunciation", _R_CHAPEL),
        "east_n1": ("altar_veneziano_lucy", _R_CHAPEL),
        "west_n": ("altar_botticelli_bardi", _R_CHAPEL),
        "east_s0": ("altar_raphael_baldacchino", _R_CHAPEL),
        "east_s1": ("altar_ghirlandaio_shepherds", _R_CHAPEL),
        "west_s": ("altar_sarto_harpies", _R_CHAPEL),
    },
    tags={
        "east_n0": "annunciation",
        "east_n1": "st-lucy",
        "west_n": "bardi",
        "east_s0": "baldacchino",
        "east_s1": "shepherds",
        "west_s": "harpies",
    },
    ref="east_n0",
)

# --- Byzantine (churches/byzantine.py) ---
# The two proskynetaria on the west faces of the eastern piers flanking the templon: the Virgin on the
# north (left), Christ on the south (right), the usual places from the 10th century on
# (research/topics/byzantine-icons.md F1). Every frame holds an icon up to 1.1 m high and 0.8 m wide;
# both icons are shown larger than they are (the game's choice). With the podea's silk, a 2560 px atlas
# keeps the icons at the density they had alone in 2048 px (about 1300 px/m).
BYZANTINE = Layout(
    "byzantine",
    slots={
        "proskynetarion_n": ("icon_kastoria_hodegetria", (1.1, 0.8)),
        "proskynetarion_s": ("icon_christ_merciful", (1.1, 0.8)),
        # a silk cloth (podea) hung below each icon, cut from one Byzantine silk of before about 1000
        # (research/topics/byzantine-lamps-textiles.md F22 to F25; both slots share its image)
        "podea_n": ("textile_aachen_elephant_silk", (0.86, 0.84)),
        "podea_s": ("textile_aachen_elephant_silk", (0.86, 0.84)),
    },
    tags={
        "proskynetarion_n": "hodegetria",
        "proskynetarion_s": "christ-merciful",
        "podea_n": "podea",
        "podea_s": "podea",
    },
    ref="proskynetarion_s",
    material="icons",
    atlas_px=2560,
)

# --- Gothic (churches/gothic.py) ---
# Two low early retables from the Wiesenkirche, Soest (research/topics/gothic-retables.md), shown at
# their real size: the Crucifixion retable (about 1240, 86 x 195.5 cm) on the back of the high altar
# and the Mercy Seat retable (about 1250/60, 71.6 x 122.7 cm) on the north side altar. The south side
# altar carries Margarito d'Arezzo's panel (probably about 1263-4, 92.1 x 183.1 cm with its frame),
# which stood on an altar table (research/topics/gothic-statues-textiles.md), and the Halberstadt
# Charlemagne tapestry (second quarter of the 13th century, 158 x 144 cm without its sewn-on border)
# hangs above the north choir stalls. Four images at the density of two: a 4096 px atlas.
GOTHIC = Layout(
    "gothic",
    slots={
        "high": ("retable_soest_crucifixion", (0.86, 1.955)),
        "side_n": ("retable_soest_mercy_seat", (0.716, 1.227)),
        "side_s": ("retable_margarito_arezzo", (0.921, 1.831)),
        "dorsal": ("hanging_halberstadt_karlsteppich", (1.58, 1.44)),
    },
    tags={
        "high": "crucifixion-retable",
        "side_n": "mercy-seat",
        "side_s": "margarito-panel",
        "dorsal": "charlemagne-tapestry",
    },
    ref="high",
    atlas_px=4096,
)

# --- The great crosses at the choir entrance (research/topics/painted-crosses.md) ---
# Romanesque: Cross no. 432 of the Uffizi (Pisan, about 1180 to 1200, 2.77 x 2.31 m); Gothic: Cimabue's
# cross of San Domenico, Arezzo (3.36 x 2.67 m). Both at their real size, each alone in its atlas (a
# material of its own, so the Gothic retables keep their density).
ROOD_MATERIAL = "rood_panel"
ROMANESQUE_ROOD = Layout(
    "romanesque_rood",
    slots={"rood": ("rood_cross_432", (2.888, 2.6))},
    tags={"rood": "rood-beam"},
    ref="rood", material=ROOD_MATERIAL, atlas_px=2048, gain=1.7,
    cuts={"rood_cross_432": Cut(
        (1003, 1180),
        rects=((402, 26, 591, 60), (412, 60, 580, 262), (150, 262, 846, 397), (29, 236, 150, 425),
               (846, 236, 965, 425), (276, 397, 723, 825), (417, 825, 591, 1156)),
        discs=((495, 220, 86, 85),))},
)
GOTHIC_ROOD = Layout(
    "gothic_rood",
    slots={"rood": ("rood_cimabue_arezzo", (3.374, 3.0))},
    tags={"rood": "painted-cross"},
    ref="rood", material=ROOD_MATERIAL, atlas_px=2048, gain=2.0,
    cuts={"rood_cimabue_arezzo": Cut(
        (968, 1180),
        rects=((364, 112, 613, 236), (427, 236, 552, 383), (148, 383, 829, 507), (24, 347, 148, 535),
               (829, 349, 951, 538), (319, 507, 659, 940), (427, 940, 547, 988), (390, 988, 584, 1102),
               (427, 1102, 533, 1176)),
        discs=((488, 54, 59, 52), (453, 385, 78, 75)))},
)

# --- Neoclassical (churches/neoclassical.py) ---
# Three altar paintings of the period (research/periods/neoclassical.md F49 to F53), brought together
# by the game: Prud'hon's Christ on the Cross over the high altar, Ingres' Vow of Louis XIII on the
# north side altar and David's St Roch on the south one. All are shown smaller than they are, except Prud'hon's.
NEOCLASSICAL = Layout(
    "neoclassical",
    slots={
        "high": ("altar_prudhon_crucifixion", (3.6, 2.4)),
        "side_n": ("altar_ingres_vow", (2.9, 2.2)),
        "side_s": ("altar_david_roch", (2.9, 2.2)),
    },
    tags={"high": "crucifixion", "side_n": "vow-louis", "side_s": "st-roch"},
    ref="high",
    atlas_px=3072,
)

LAYOUTS = {"baroque": BAROQUE, "renaissance": RENAISSANCE, "byzantine": BYZANTINE, "gothic": GOTHIC, "neoclassical": NEOCLASSICAL,
           "romanesque_rood": ROMANESQUE_ROOD, "gothic_rood": GOTHIC_ROOD}
