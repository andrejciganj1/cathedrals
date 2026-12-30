"""High Gothic cathedral, c. 1250 (idealised): a three-storey elevation (pointed arcade on compound
piers, triforium, tall clerestory), quadripartite rib vaults crowned at 32 m, rib-vaulted aisles,
flying buttresses at every bay, a transept with a rose over each portal, a polygonal apse (half
decagon) with a rib-vaulted walkway and five chapels round it, a west front with three portals, a
rose window and two towers with octagonal spires. Stained glass everywhere,
lead roofs, bare stone inside.

Blender axes, metres; origin at the centre of the west door threshold at floor level; the nave
runs toward +x (east). The north half is built once and mirrored to the south.

Plan: the west front (x -1..1) and a tower bay (x 1..9) between the two towers, then 6 bays of
7.5 m (x 9..54), the crossing (x 54..69) with the transept arms (|y| to 22.9), 3 bays of the choir
(x 69..91.5), then the apse centred on x = 91.5. The towers stand over the west ends of the aisles,
so the aisles start at the towers' east faces (x = 9). Each tower's ground storey is a rib-vaulted
hall entered by the side portal and opening east into its aisle through an arch, so all three
portals are ways in. A small stained rose in each tower's west wall, above the side portal's gable,
lights the hall (in the manner of the roses over the aisle portals at Amiens).
"""
from __future__ import annotations

import math

import altarpiece_layout
import furnish
import glass_pattern
import gothic_relief as gr
import kit
import statuary
from church import (Church, _fix_orientation, extrude, half_lathe, mirror_footprint, mirror_window,
                    opening_outline, opening_window, place, place_point, placed_wall, repaint)
from geom import bounds as geom_bounds, box_uv, clip, cut, merge, mirror_y, rotate_z, translate
from kit import Opening

# --- plan ---
BAY = 7.5
BAYS = 6  # of the nave, from the towers to the crossing
WALL_T = 0.9  # nave walls (clerestory level) and apse walls
FACADE_T = 2.0  # west front, centred on the door threshold
X0 = FACADE_T / 2  # facade inner face
XB = 9.0  # tower bay east end: the towers' east faces and the first arcade bay line
XT = XB + BAYS * BAY  # last bay line of the nave = west side of the crossing (54.0)
CROSS_W = 2 * BAY  # the crossing and the arms are two nave bays wide
XC = XT + CROSS_W  # east side of the crossing: the choir begins (69.0)
CHOIR_N = 3  # bays of the choir
X1 = XC + CHOIR_N * BAY  # last bay line of the choir = apse centre (91.5)
XM = (XT + XC) / 2  # the transept arms' axis
NAVE_HALF = 7.0  # clear half-width of the nave (14 m)
Y_NW = NAVE_HALF + WALL_T  # nave wall outer face (7.9)
AISLE_W = 7.0
Y_AI = Y_NW + AISLE_W  # aisle wall inner face (14.9)
AISLE_WALL_T = 1.0
Y_AO = Y_AI + AISLE_WALL_T  # aisle wall outer face (15.9)
AISLE_MID = (Y_NW + Y_AI) / 2  # 11.4
SUPPORT_Y = (NAVE_HALF + Y_NW) / 2  # arcade piers stand under the nave wall (7.45)
FLOOR_TOP = 0.02  # just above the page's ground plane

# --- elevation ---
PIER_CORE, PIER_SHAFT = 0.9, 0.25  # compound pier: core radius, four attached shafts
PIER_EXT = PIER_CORE + PIER_SHAFT  # 1.15
PLINTH, PLINTH_H = 1.25, 0.4  # half width, height
CAPITAL, CAPITAL_Z = 1.3, 7.4  # half width, bottom
ARCADE_SPRING = 8.0
ARCADE_BAND_Z = 7.8  # the arcade wall starts inside the capitals
TRIFORIUM = (16.6, 20.8)  # band (brief 17 to 21 m)
TRIFORIUM_DEPTH = 0.45  # the arcade layer; walkable gallery runs behind it
TRIFORIUM_BACK = 8.95  # inner face of the walkable triforium back wall (1.5 m clear passage)
TRIFORIUM_CEIL = 19.25  # underside of the triforium ceiling slab (under the aisle lean-to roof)
TURRET = (4.0, 8.8, 17.0, 21.8)  # north tower stair turret: 4.8 x 4.8 m outer, 3.6 x 3.6 m inner
TURRET_WALL = 0.6
TURRET_TOP = 39.2
TURRET_SPIRE = 44.5
TURRET_DOOR_X = (5.9, 7.1)  # ground doorway from north tower hall into stair turret
BELFRY_DOOR_X = (6.8, 8.0)  # doorway at z = 36.0 from stair turret into north tower belfry
CLERESTORY_Z = TRIFORIUM[1]
VAULT_SPRING, VAULT_RISE = 22.0, 10.0
VAULT_CROWN = VAULT_SPRING + VAULT_RISE  # 32
AISLE_SPRING, AISLE_RISE = 8.0, 6.0
AISLE_CROWN = AISLE_SPRING + AISLE_RISE  # 14
SHAFT_R = 0.2  # vaulting shafts
RIB = (0.35, 0.4)  # rib width, depth
VAULT_N = 12
ROOF_T = 0.3  # roof slabs (vertical thickness)
TUCK = 0.15  # walls and gables reach this far up into the roof slabs
OVERHANG = 0.4
NAVE_EAVE = 34.0  # roof top surface at the nave wall outer face
NAVE_PITCH = 1.4  # rise per metre (54.5 degrees)
NAVE_RIDGE = NAVE_EAVE + NAVE_PITCH * Y_NW
NAVE_WALL_TOP = NAVE_EAVE - ROOF_T + TUCK
AISLE_ROOF_HIGH = 20.6  # lean-to top surface at the nave wall outer face, under the clerestory sills
AISLE_SLOPE = 0.6875  # 34.5 degrees
AISLE_WALL_TOP = AISLE_ROOF_HIGH - AISLE_SLOPE * (Y_AO - Y_NW) - ROOF_T + TUCK

# --- windows: (width, height, sill) ---
CLERESTORY = (4.0, 10.0, 21.0)  # brief 4 x 11 m; 10 m keeps the head under the 32 m crown
AISLE_WIN = (3.0, 7.0, 3.5)
APSE_WIN = (2.7, 9.0, 21.0)  # over the arcade and the triforium
WEST_WIN = (1.6, 6.0, 9.8)  # two lancets under the rose; tips (15.8) under the west gallery slab (16.25)
WEST_WIN_Y = 5.0
ROSE_D, ROSE_Z = 10.0, 24.0
ROSE_N = 24  # arch samples of the facade wall (the rose outline is a 48-gon)
ROSE_TRACERY_DEPTH = 0.4
TRIFORIUM_OPS = (1.1, 0.4, 2.9, (-2.175, -0.725, 0.725, 2.175))  # width, sill, spring, offsets per bay
PORTAL_W, PORTAL_H = 4.0, 9.0
SIDE_W, SIDE_H = 3.0, 7.0
LINTEL_Z, LINTEL_H = 5.0, 0.55  # the main door's lintel: its underside (the doorway's clear height), its height
TYMPANUM_X = (-0.6, 0.9)  # the wall filling the arch over the lintel, inside the 2 m reveal (x -1 to 1)
JAMB_Z = 2.4  # the jamb figures' feet
JAMB_SCALE = 1.4  # the Freiberg figures (1.31 m) at about life size
TYMPANUM_SCALE = 1.3  # the Bamberg relief (3.01 m wide) across the 4 m doorway
JAMB_FIGURES = (("freiberg_sheba", "freiberg_solomon"), ("freiberg_bathsheba", "freiberg_aaron"))  # north, south; outer first
SCULPTURE = "sculpture"  # the scanned figures: jointless pale stone (Church.artwork), a lightmap of their own
SCULPTURE_STONE = "assets/sculpture/stone.webp"
PORTAL_ORDERS, SIDE_ORDERS = 3, 2  # receding arches (archivolts) of the central and the side portals

# --- west front relief (gothic_relief): heights of the string courses, the blind arcade, buttresses ---
COURSES = (17.85, 29.9, 33.35)  # over the portal gables and lancets, over the rose, under the gable
ARCADE = (COURSES[1] + 0.45, 31.75)  # blind arcade: colonnette feet (on the course), springing
BUTTRESS_STAGES = ((0.0, 12.0, 1.6), (12.0, 24.0, 1.1), (24.0, 42.0, 0.7))  # (z0, z1, depth)
BUTTRESS_Y = ((6.2, 7.8), (15.4, 16.9))  # per side: at the tower's inner edge, near its outer corner
ROSE_RING = (5.08, 5.5)  # moulded frame round the rose
TOWER_ROSE_RING = (1.27, 1.45)

# --- apse: half decagon ---
APSE_R = 7.0  # clear radius (inner polygon vertices lie on it)
APSE_FACETS = 5
# Real 13th-century panels (Metropolitan Museum photos, CC0; research/topics/glass.md F1 to F5) in the
# axial windows of the chapels round the choir, 0 (south) to 4 (north): the Annunciation angel's chapel lies
# north of the middle one, the Virgin's south of it; the Saint Vincent window (French, c. 1245) in the middle one.
APSE_PANELS = ("glass_prophet_jesse", "glass_virgin_annunciation", "glass_saint_vincent",
               "glass_angel_annunciation", "glass_saint_figure")
APSE_HALF = math.pi / (2 * APSE_FACETS)
APSE_APOTHEM = APSE_R * math.cos(APSE_HALF)  # 6.657: the facets' inner faces
APSE_ROOF_R = Y_NW + OVERHANG  # the half-cone roof's eave radius along the vertex rays (8.3)
APSE_BUTTRESS = (15.7, 21.0, 0.7, 24.0)  # the walkway's radial piers: from, to, half width, top

# --- towers, flying buttresses ---
TOWER = (-X0, XB, NAVE_HALF, NAVE_HALF + 10.0)  # north tower footprint: 10 x 10 m
TOWER_MID = (TOWER[2] + TOWER[3]) / 2  # side portal axis (12.0)
TOWER_SOLID = 36.0
# tower hall: the tower's ground storey behind the side portal, walls TOWER_WALL thick (the west wall
# is the facade), rib-vaulted with an aisle bay's rise but springing higher, so the rose fits between
# the portal gable outside and the vault's wall rib inside; a solid slab above the vault up to TOWER_SOLID
TOWER_WALL = 1.5
HALL = (X0, XB - TOWER_WALL, TOWER[2] + TOWER_WALL, TOWER[3] - TOWER_WALL)  # x0, x1, y0, y1 (1, 7.5, 8.5, 15.5)
HALL_SPRING = 12.0  # crown 18; the wall rib's underside over the west wall is 17.6 at the axis
HALL_CROWN = HALL_SPRING + AISLE_RISE
HALL_SLAB = HALL_CROWN + 1.0  # slab underside, clear of the vault's extrados and ribs
# tower rose: in the thin outer layer (FACADE_T - embrasure depth) of the tower's west wall on the side
# portal axis, its foot 0.48 m above the portal gable's apex (13.52); the thick inner layer opens round
# it in a pointed embrasure with a sloping sill, so the glass is seen from the hall floor, under the
# vault's wall rib
TOWER_ROSE_D, TOWER_ROSE_Z = 2.4, 15.2  # diameter, centre height (14.0 to 16.4)
TOWER_RECESS = (3.4, 9.8, 14.2, 1.5)  # embrasure: width, sill at its mouth, spring (apex about 17.1), depth
TOWER_RECESS_BACK = 13.85  # the sloping sill's top at the back of the embrasure, just under the rose
TOWER_ROSE_TRACERY_DEPTH = 0.3
ROSE_BOX_TOP = 16.0  # top of the hall's interior strip under the rose (see hall_boxes)
HALL_ARCH = (5.0, 6.5)  # pointed arch from the hall into the aisle: width, spring (apex about 10.8)
HALL_ARCH_MID = (HALL[2] + Y_AI) / 2  # 11.7: centred where the hall and the aisle overlap
TOWER_TOP = 50.0
SPIRE_TOP = 75.0
BELFRY_T = 1.0
FLYER_XS = (*(XB + k * BAY for k in range(1, BAYS)), *(XC + k * BAY for k in range(1, CHOIR_N + 1)))  # bay lines with flying buttresses
FLYER_PIER = (1.5, 3.0, 24.0, 12.0)  # outer pier: width (x), depth (y), top, quiz split height
FLYERS = ((18.0, 22.0, 1.0), (23.6, 27.7, 0.8))  # (z at the pier, z at the wall, rise) per flyer
FLYER_W, FLYER_D = 0.8, 0.95
FLYER_PARTS = 3  # each flyer is built as three beams along its curve (one quiz box each)

# --- furnishing (docs/superpowers/plans/2026-11-29-interior-furnishings.md, section 1) ---
# The high altar stands on a stone footpace of two steps (research/topics/gothic-statues-textiles.md F20),
# a carpet runs up them to the altar (F18, F19) and curtains (riddels) hang on rods between four brass
# posts on either side of it (F13 to F17).
# --- transept, choir walkway and chapels (docs/superpowers/specs/2026-12-28-transepts-design.md) ---
ARM_END = 22.9  # inner face of the arms' end walls: one bay of 8 m beyond the aisles
ARM_END_T = 1.0
IN_ARM = 0.3  # the aisles' walls and vaults and the triforium stop this deep inside the arms' side walls: an end
# face in the plane of the arm's own wall bakes black
RIB_IN_WALL = 0.05  # the aisle vaults' ribs go this deep into those walls
ARM_MID = (Y_AI + ARM_END) / 2  # 18.9
AISLE_ARCH = (5.6, 8.0, 5.4)  # from the aisles into the arms: width, springing, rise (its soffit stays 14 cm clear
# under the aisle vault's first rib: at 5.6 the two met in one plane and baked black)
ARM_PORTAL = (4.0, 8.0)
ARM_LANCET = (1.6, 4.6, 15.4)
ARM_ROSE_Z = 26.2
FLECHE_TOP = 68.7
HEMI_R = 7.4  # the apse's round piers stand on this radius
HEMI_ARCH = (2.7, 9.0, 4.4)  # width, springing, rise
ENCLOSURE_H, ENCLOSURE_T = 2.2, 0.3  # the low wall between the apse piers
CHAPEL_ARCH = (6.4, 8.0, 5.2)
CHAPEL_R, CHAPEL_T, CHAPEL_TOP = 3.5, 0.8, 14.0  # clear radius, wall, wall top
CHAPEL_SHORT, CHAPEL_DEEP = 0.6, 3.6  # straight bay before the half decagon; the middle chapel's
CHAPEL_SPRING, CHAPEL_RISE = 8.0, 5.2
CHAPEL_WIN = (1.3, 7.4, 4.0)
CHAPEL_ALTAR = (1.0, 1.9)  # from the half decagon's centre

STEP_H = 0.15  # each step's rise (the player steps up 0.25)
LOWER_STEP = (X1 + 0.35, X1 + 3.75, 2.6)  # x0, x1, half width
FOOTPACE = (X1 + 0.75, X1 + 3.35, 2.2)  # the upper step, on which the altar and the riddel posts stand
FOOTPACE_TOP = FLOOR_TOP + 2 * STEP_H  # 0.32
ALTAR = (X1 + 1.6, X1 + 2.8, -1.3, 1.3, FOOTPACE_TOP + 1.03)  # high altar, table form: x0, x1, y0, y1, mensa top
CARPET = (X1 - 0.45, X1 + 1.5, 0.9)  # runner: west end on the floor, east end under the mensa (before the frontal), half width
CARPET_T = (0.015, 0.03)  # above and below the stone it lies on (sunk in it, never flush)
RIDDEL_POSTS = ((X1 + 1.0, X1 + 3.1), 2.0)  # x of the west and east posts, |y| (clear of the mensa, 1.38)
RIDDEL_POST = (0.035, 3.0)  # radius, top
RIDDEL_ROD = (2.85, 0.012)  # rod centre height, half thickness
RIDDEL_HANG = (0.42, 2.835)  # curtain bottom and top (just under the rod, as on rings)
RIDDEL_PLEAT = (0.24, 0.03, 0.012)  # fold period, amplitude, cloth thickness
RIDDEL = "frontal_gothic"  # silk-like (F16); the frontal's own cloth is the game's choice; the carpet another cloth
CARPET_CLOTH = "frontal_romanesque"
PANEL = (-14.0, 9.0, 0.0)
FRONTAL = "frontal_gothic"
ALTAR_CANDLES = ((X1 + 2.25, 1.1), (X1 + 2.25, -1.1))  # two candlesticks flanking the retable carry the candle lights
ALTAR_CANDLESTICK_H = 0.35  # the candle stands on the pan, 1.4 above the footpace
# Low panel retables standing on the altar tables (research/topics/gothic-retables.md): the real
# Crucifixion retable from Soest (about 1240) on the high altar, which shows the Crucifixion in place of
# a standing cross, and the Mercy Seat retable (about 1250/60) on the north side altar. Front face (west)
# x of each panel; both are 6 cm boards, buried 5 cm in the mensa.
AP = altarpiece_layout.GOTHIC
CROSS = altarpiece_layout.GOTHIC_ROOD  # the painted cross on the screen loft
RETABLE_X = {"high": X1 + 2.55, "side_n": XC - 0.22, "side_s": XC - 0.22}
RETABLE_DEPTH = 0.06
# Top edge of the Crucifixion retable (image fractions, fy from the top): its two gables and the arch
# over the Crucifixion, traced on the derivative (the first run of saturated pixels below the grey
# museum wall in each column, median of 9, 2 px inside, simplified to 4 px).
RETABLE_HIGH_TOP = (
    (0.0, 0.032), (0.018, 0.027), (0.048, 0.04), (0.057, 0.059), (0.08, 0.079), (0.081, 0.087),
    (0.086, 0.086), (0.089, 0.099), (0.105, 0.118), (0.124, 0.152), (0.152, 0.154), (0.167, 0.147),
    (0.168, 0.155), (0.197, 0.155), (0.217, 0.106), (0.224, 0.105), (0.237, 0.033), (0.253, 0.022),
    (0.258, 0.029), (0.267, 0.074), (0.282, 0.12), (0.296, 0.148), (0.311, 0.156), (0.357, 0.159),
    (0.37, 0.157), (0.404, 0.092), (0.426, 0.063), (0.445, 0.047), (0.483, 0.027), (0.519, 0.026),
    (0.547, 0.038), (0.577, 0.062), (0.598, 0.091), (0.636, 0.162), (0.694, 0.155), (0.701, 0.162),
    (0.709, 0.156), (0.723, 0.128), (0.747, 0.027), (0.769, 0.026), (0.787, 0.11), (0.802, 0.15),
    (0.808, 0.158), (0.828, 0.16), (0.881, 0.16), (0.894, 0.135), (0.897, 0.12), (0.909, 0.1),
    (0.92, 0.094), (0.926, 0.076), (0.969, 0.043), (1.0, 0.037),
)
# choir screen (pulpitum) on the crossing's east side, its west face at SCREEN_X; loft reached by north stair
SCREEN_X = XC - 1.5  # 67.5
SCREEN_DEPTH = 3.0
SCREEN_HALF = 6.3  # to the pier shafts (|y| 6.3); the plinths (|y| 6.2) close the ends at the floor
SCREEN_DOOR_W = 2.4
SCREEN_DOOR_SPRING = 2.52  # pointed head at about 4.6
SCREEN_LOFT_Z = 5.0  # loft floor top
SCREEN_PARAPET_H = 1.1  # open arcade to 6.1
SCREEN_ENTRY = (0.0, 1.4)  # north-west stair landing gap in the front parapet (church y = 4.9..6.3)
LOFT_STAIR_X = (SCREEN_X - 7.65, SCREEN_X - furnish.LOFT_OVER)  # 25 steps of 0.30 m tread, 0.20 m rise
LOFT_STAIR_Y = (4.82, 6.18)  # balustrades 4.82..5.00 and 6.00..6.18, clear tread 5.00..6.00
ROOD_POST = (2.4, 0.22, 0.2)  # the painted cross stands on a wooden post on the loft: foot above it, width, thickness
ROOD_LAMPS = (-2.0, 0.0, 2.0)  # y of the three lights on the front parapet (lamps)
LAY_ALTAR = (SCREEN_X - 1.0, SCREEN_X, 2.6, 4.6, 1.05)  # against the screen's west face, north; mirrored
LAY_PANEL = (1.2, 3.4)  # painted panel on the screen behind each lay altar: bottom, top
# choir stalls in the first two bays of the choir (x 69 to 84): two rows a side, the back row with a high back and a canopy
STALLS_X = (XC + 2.0, XC + 12.3)  # east end 1.45 m short of the pier's plinth: the aisles reach the sanctuary there
STALLS_Y = 3.9  # front row desk front; the back row from STALLS_Y + STALLS_ROW
STALLS_ROW = 1.1  # depth of each row
STALLS_SEATS = 15  # per row
FRONT_BACK_H = 1.0  # the front row's back is the back row's desk
BACK_BACK_H = 3.6  # the back panel rises to the canopy (no open gap below it)
CANOPY = (3.6, 3.9)
TIPPED_FRONT = (2, 5, 8, 11, 14)  # every third seat tipped up, showing its misericord ledge
TIPPED_BACK = (1, 4, 7, 10, 13)
# sanctuary
SEDILIA = (3, 0.8, 0.7, 3.0)  # seats, seat width, depth, height: against apse facet 0, south of the altar
SEDILIA_ALONG = 0.4  # shifted from the facet centre toward the east, clear of the last pier's plinth
PISCINA = (0.5, 0.75, 1.35)  # width, height, offset along apse facet 1 from its centre toward facet 0
SANCTUARY_LAMP = ((X1 + 0.5, 0.0), 3.0)  # hanging lamp before the altar: centre, bowl bottom; hung from the vault
SIDE_ALTAR = (XC - 1.1, XC - 0.1, ARM_MID - 1.0, ARM_MID + 1.0, 1.0)  # north arm, against its east wall (x = XC); mirrored
SIDE_CANDLES = ((XC - 0.5, ARM_MID - 0.8), (XC - 0.5, ARM_MID + 0.8))  # two candlesticks flanking the north side altar's retable; mirrored
# Figures on consoles under canopies on the nave piers of bay line 5 (F1 to F12), from casts: the angel
# of Bamberg's east choir on the north pier, turned to face the axis at the pier's south-west corner
# with its wing laid along the pier's west face, and St Kunigunde of Bamberg's Adam portal on the
# south pier's nave shaft, facing it. (name, at (x, y), deg, console x0, x1, y0, y1)
PIER_STATUES = (
    ("bamberg_angel", (45.42, 7.45), 90, (45.05, 45.95, 6.1, 7.05)),
    ("bamberg_kunigunde", (46.5, -6.33), -90, (46.1, 46.9, -6.8, -5.75)),
)
STATUE_Z = 2.6  # console top
STATUE_TAGS = {"bamberg_angel": "bamberg-angel", "bamberg_kunigunde": "kunigunde"}
# Hangings above the back rows of the choir stalls, on a rod between two posts rising from the canopy
# (F21 to F24): the Halberstadt Charlemagne tapestry to the north, a patterned cloth to the south.
DORSAL = (XC + 3.75, 5.995, 5.62)  # centre x (the choir's first arcade bay), front y, top z
DORSAL_POSTS = ((XC + 2.86, XC + 2.92), (XC + 4.58, XC + 4.64), (6.0, 6.06), 5.75)  # post x ranges, y range, top
DORSAL_CLOTH = CARPET_CLOTH
FONT = ((5.0, -4.5), 0.5, 0.95)  # pedestal font in the tower bay, south of the axis: centre, radius, rim
BENCHES = (((62.4, 2.4), 1.9), ((63.6, -5.5), 1.9))  # loose benches along y: (x, y0), length
STOOLS = ((64.4, 3.6), (61.6, -4.2), (64.8, -3.4))
RESPOND_R = 0.25  # aisle wall responds: shafts centred on the wall face
BENCH_ARCH_CLEAR = 1.0  # the west bench starts this far east of the aisle's west wall (the hall arch)

STONE = "stone_gothic"
PIER = "stone_gothic_pier"
CARVED = "stone_gothic_carved"  # mouldings, colonnettes, crockets, pinnacles, spires: own lightmap, finer texels
LEAD = "roof_lead"
# paint inside (research/topics/medieval-wall-colour.md F8, F12 to F15): an ochre coat with white joints on the
# walls, webs and pier cores; white shafts, capitals, ribs and string courses
COAT, COAT_WEB, WHITE = "coat_gothic", "coat_gothic_web", "limewash"


# --- heights used by the tests ---

def nave_roof_underside(ay):
    return NAVE_EAVE - ROOF_T + NAVE_PITCH * (Y_NW - ay)


def aisle_roof_top(ay):
    return AISLE_ROOF_HIGH - AISLE_SLOPE * (ay - Y_NW)


def aisle_roof_underside(ay):
    return aisle_roof_top(ay) - ROOF_T


def apse_distance(x, y):
    """Distance from the apse centre along the normal of the facet whose sector holds (x, y)."""
    return kit.apse_polygon_distance(x - X1, y, APSE_R, APSE_FACETS)


def apse_roof_underside(x, y):
    """The half-cone roof is planar between the vertex rays: level along lines parallel to a facet."""
    return NAVE_RIDGE - NAVE_PITCH * apse_distance(x, y) / math.cos(APSE_HALF) - ROOF_T


def _nave_bay(x):
    if x < XB:
        return X0, XB - X0
    if XT < x < XC:
        return XT, CROSS_W
    x0, n = (XB, BAYS) if x <= XT else (XC, CHOIR_N)
    i = min(max(int((x - x0) // BAY), 0), n - 1)
    return x0 + i * BAY, BAY


def vault_intrados(x, y):
    """Height of the vault intrados over (x, y): apse, nave or aisle."""
    if x > X1:
        return VAULT_SPRING + kit.apse_vault_z(x - X1, y, APSE_R, APSE_FACETS, VAULT_RISE, "pointed")
    x0, length = _nave_bay(x)
    if abs(y) <= NAVE_HALF + 1e-6:
        return VAULT_SPRING + kit.cross_vault_z(x - x0, y, 2 * NAVE_HALF, length, VAULT_RISE, "pointed")
    return AISLE_SPRING + kit.cross_vault_z(x - x0, abs(y) - AISLE_MID, AISLE_W, BAY, AISLE_RISE, "pointed")


def _tag(m, tag):
    m.tag = tag
    return m


def _retable(slot, top_edge, y, z, back):
    """A retable of AP standing on an altar table (top at z), its front facing west at RETABLE_X[slot],
    centred on y, tagged with its quiz tag."""
    m = furnish.retable(AP, slot, top_edge, 0.0, RETABLE_DEPTH, back=back)
    return _tag(place(m, -90, (RETABLE_X[slot], y, z)), AP.TAGS[slot])


def _sheet(line, up, down, d0, d1, axis, material):
    """A cloth as a closed sheet: along the 2D polyline `line` (in the plane across `axis`, coordinates
    as church.extrude takes them), reaching `up` to the left of it and `down` to the right (mitred at
    its corners), swept along `axis` from d0 to d1. The caps are split into one convex quad per
    segment, so the line may bend either way."""
    def p3(u, v, d):
        return {"x": (d, u, v), "y": (u, d, v), "z": (u, v, d)}[axis]

    n = len(line)
    left = []
    for (u0, v0), (u1, v1) in zip(line, line[1:]):
        k = math.hypot(u1 - u0, v1 - v0)
        left.append((-(v1 - v0) / k, (u1 - u0) / k))
    top, bot = [], []
    for i, (u, v) in enumerate(line):
        a, b = left[max(0, i - 1)], left[min(i, n - 2)]
        mu, mv = a[0] + b[0], a[1] + b[1]
        k = math.hypot(mu, mv)
        mu, mv = mu / k, mv / k
        s = 1.0 / (mu * a[0] + mv * a[1])  # the mitre's length per unit of thickness
        top.append((u + mu * s * up, v + mv * s * up))
        bot.append((u - mu * s * down, v - mv * s * down))
    b = kit.Builder()
    for i in range(n - 1):
        quad = [top[i], top[i + 1], bot[i + 1], bot[i]]
        b.face([p3(u, v, d0) for u, v in quad])
        b.face([p3(u, v, d1) for u, v in reversed(quad)])
    ring = top + bot[::-1]
    for i in range(len(ring)):
        (u0, v0), (u1, v1) = ring[i], ring[(i + 1) % len(ring)]
        b.face((p3(u0, v0, d0), p3(u0, v0, d1), p3(u1, v1, d1), p3(u1, v1, d0)))
    return _fix_orientation(b, material)


def _curtain(x0, x1, y, z0, z1):
    """A riddel: a pleated curtain hanging in the plane y from x0 to x1 (folds of RIDDEL_PLEAT)."""
    period, amp, t = RIDDEL_PLEAT
    steps = max(8, round((x1 - x0) / period * 8))
    line = [(x0 + (x1 - x0) * i / steps, y + amp * math.sin(2 * math.pi * (x1 - x0) * i / steps / period))
            for i in range(steps + 1)]
    return _sheet(line, t / 2, t / 2, z0, z1, "z", RIDDEL)


def _carpet():
    """The runner up the altar steps: on the floor, over both steps and across the footpace to the
    altar; its top 1.5 cm above the stone, the rest sunk in it."""
    xw, xe, hw = CARPET
    z1, z2 = FLOOR_TOP + STEP_H, FOOTPACE_TOP
    line = [(xw, FLOOR_TOP), (LOWER_STEP[0], FLOOR_TOP), (LOWER_STEP[0], z1), (FOOTPACE[0], z1),
            (FOOTPACE[0], z2), (xe, z2)]
    return _sheet(line, CARPET_T[0], CARPET_T[1], -hw, hw, "y", CARPET_CLOTH)


def _sanctuary_textiles(c):
    """The high altar's footpace of two steps, its carpet and its riddels on four posts (F13 to F20)."""
    for (x0, x1, hw), z0, z1 in ((LOWER_STEP, FLOOR_TOP - 0.05, FLOOR_TOP + STEP_H),
                                 (FOOTPACE, FLOOR_TOP + STEP_H, FOOTPACE_TOP)):  # the upper on the lower's top
        c.add(kit.box(x0, x1, -hw, hw, z0, z1, furnish.STONE))
    c.add(_carpet(), collide=False)  # walked on: no quiz box (the riddels label tells of it)
    (xw, xe), yr = RIDDEL_POSTS
    r, ptop = RIDDEL_POST
    zr, rt = RIDDEL_ROD
    for s in (1, -1):
        for x in (xw, xe):
            c.add(kit.lathe([(0, FOOTPACE_TOP - 0.05), (r, FOOTPACE_TOP - 0.05), (r, ptop - 0.07),
                             (1.6 * r, ptop - 0.07), (1.6 * r, ptop), (0, ptop)], 8, furnish.METAL, center=(x, s * yr)))
        c.add(kit.box(xw, xe, s * yr - rt, s * yr + rt, zr - rt, zr + rt, furnish.METAL), collide=False)
        c.add(_tag(_curtain(xw + r + 0.01, xe - r - 0.01, s * yr, *RIDDEL_HANG), "riddels"))


def _dorsals(c):
    """Hangings above the back rows of the choir stalls (F21 to F24), each on a rod between two posts
    standing on the stalls' canopy: the Charlemagne tapestry to the north, a patterned cloth to the south."""
    cx, yf, top = DORSAL
    cw, ch = AP.canvas("dorsal")
    c.add(_tag(translate(furnish.altar_canvas(AP, "dorsal", top - ch / 2, y_front=0.0, y_back=0.01), cx, yf, 0.0),
               AP.TAGS["dorsal"]), collide=False)
    c.add(kit.box(cx - cw / 2, cx + cw / 2, -yf - 0.01, -yf, top - ch, top, DORSAL_CLOTH), collide=False)
    (ax0, ax1), (bx0, bx1), (py0, py1), ptop = DORSAL_POSTS
    frame = [kit.box(ax0, ax1, py0, py1, CANOPY[1] - 0.05, ptop, furnish.WOOD),
             kit.box(bx0, bx1, py0, py1, CANOPY[1] - 0.05, ptop, furnish.WOOD),
             kit.box(ax0 + 0.03, bx1 - 0.03, yf - 0.01, yf + 0.03, top - 0.015, top + 0.025, furnish.WOOD)]
    for m in frame:
        c.add(m, collide=False)
        c.add(mirror_y(m), collide=False)


def _pier_statues(c):
    """Scanned figures (F1 to F12) on consoles of two corbelled courses under a canopy with a small
    spire, against the nave piers of bay line 5; each console narrows toward its pier."""
    e = gr.EMBED
    px = XB + 5 * BAY
    for name, (x, y), deg, (x0, x1, y0, y1) in PIER_STATUES:
        py = SUPPORT_Y if y > 0 else -SUPPORT_Y
        _, _, h = statuary.size(name)
        z = STATUE_Z

        def course(k):  # the console's footprint drawn k metres in from the sides away from the pier
            return (x0 + (k if px > x1 else 0.0), x1 - (k if px < x0 else 0.0),
                    y0 + (k if py > y1 else 0.0), y1 - (k if py < y0 else 0.0))

        for k, z0, z1 in ((0.0, z - 0.13, z), (0.14, z - 0.32, z - 0.13 + e), (0.3, z - 0.55, z - 0.32 + e)):
            c.add(kit.box(*course(k), z0, z1, CARVED), collide=False)
        zt = z + h + 0.1
        c.add(kit.box(x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, zt, zt + 0.15, CARVED), collide=False)
        sx, sy = (x0 + x1) / 2, (y0 + y1) / 2
        c.add(translate(kit.spire(0.22, 0.55, CARVED, sides=4), sx, sy, zt + 0.15 - e), collide=False)
        c.add(_tag(statuary.figure(name, SCULPTURE, (x, y, z - 0.01), deg=deg), STATUE_TAGS[name]), collide=False)
        c.sculpture.append(name)


class _Half:
    """North-half parts, mirrored to the south by `_mirror_into`."""

    def __init__(self):
        self.meshes = []  # (mesh, collide)
        self.colliders = []
        self.windows = []
        self.seed = 0

    def add(self, m, collide=True):
        self.meshes.append((m, collide))

    def window(self, wid, size, z0, u_mid, thickness, deg, origin, n=12):
        w, h, sill = size
        op = Opening(u_mid - w / 2, w, sill - z0, sill - z0 + h - kit.default_rise("pointed", w), "pointed")
        win, pane = opening_window(wid, op, thickness, deg, origin, "front", glass="stained", seed=self.seed, n=n)
        self.seed += 1
        self.windows.append(win)
        self.add(pane, collide=False)
        return op


def _mirror_into(c, half):
    for m, collide in half.meshes:
        c.add(m, collide)
    for m, collide in half.meshes:
        c.add(mirror_y(m), collide)
    c.colliders.extend(half.colliders)
    c.colliders.extend(mirror_footprint(f) for f in half.colliders)
    c.windows.extend(half.windows)
    c.windows.extend(mirror_window(w, w.id.replace("-n-", "-s-")) for w in half.windows)


def _pier(x, y):
    """Compound pier on a plinth with a capital block, as one mesh (its box is the quiz target and
    its footprint the collider)."""
    def octagon(r, z0, z1):  # vertices on the axes, so the box is +-r
        return kit.lathe([(0, z0), (r, z0), (r, z1), (0, z1)], 8, PIER, center=(x, y))

    parts = [octagon(PLINTH, 0, PLINTH_H)]
    parts += [translate(m, x, y, PLINTH_H) for m in kit.compound_pier(PIER_CORE, PIER_SHAFT, CAPITAL_Z - PLINTH_H, PIER)]
    parts += [octagon(PIER_EXT + 0.05, CAPITAL_Z, CAPITAL_Z + 0.25), octagon(CAPITAL, CAPITAL_Z + 0.25, ARCADE_SPRING)]
    return merge(parts, PIER, "compound-pier")


def _shaft(x, y, z0, z1, r=SHAFT_R):
    return kit.lathe([(0, z0), (r, z0), (r, z1), (0, z1)], 12, PIER, center=(x, y))


def _elevation(h, xa=XB, n=BAYS, part=""):
    """Arcade piers, pointed arcade, triforium, clerestory and vaulting shafts of a north wall: n bays from
    x = xa, the nave's or the choir's (`part`, before the windows' names)."""
    xe = xa + n * BAY
    for k in range(n + 1):
        x = xa + k * BAY
        h.add(_pier(x, SUPPORT_Y))
        h.add(_shaft(x, NAVE_HALF - 0.05, ARCADE_SPRING, VAULT_SPRING), collide=False)
    length = xe - xa
    ops = [Opening(i * BAY + PIER_EXT, BAY - 2 * PIER_EXT, 0, ARCADE_SPRING - ARCADE_BAND_Z, "pointed")
           for i in range(n)]
    band, _ = placed_wall(length, TRIFORIUM[0] - ARCADE_BAND_Z, WALL_T, ops, STONE, 0, (xa, NAVE_HALF, ARCADE_BAND_Z))
    h.add(_tag(band, "pointed-arch"))

    tw, tsill, tspring, offs = TRIFORIUM_OPS
    ops = [Opening((i + 0.5) * BAY + d - tw / 2, tw, tsill, tspring, "pointed") for i in range(n) for d in offs]
    tri, _ = placed_wall(length, TRIFORIUM[1] - TRIFORIUM[0], TRIFORIUM_DEPTH, ops, STONE, 0,
                         (xa, NAVE_HALF, TRIFORIUM[0]))
    h.add(_tag(tri, "triforium"))
    # Deep walkable triforium gallery behind the arcade (tucked under the lean-to aisle roof).
    # Floor starts at Y_NW (7.9) so it never overlaps the arcade wall top (7.0..7.9 at z = 16.6).
    # Back wall starts at XB + 1.6 so the north side opens cleanly onto the stair turret bridge;
    # the south side's 1.6 m gap is closed in _upper_levels().
    y_in = NAVE_HALF + TRIFORIUM_DEPTH
    y_out = TRIFORIUM_BACK + 0.4
    ga, ge = _inside_arm(xa, xe)
    h.add(kit.box(ga, ge, Y_NW, y_out, TRIFORIUM[0] - 0.3, TRIFORIUM[0], STONE), collide=False)
    h.add(kit.box(ga + (0.0 if part else 1.6), ge, TRIFORIUM_BACK, y_out, TRIFORIUM[0], TRIFORIUM_CEIL, STONE), collide=False)
    # ceiling and the wall above it reach 5 cm into the arcade layer (never flush with its back face)
    h.add(kit.box(ga, ge, y_in - gr.EMBED, y_out, TRIFORIUM_CEIL, TRIFORIUM_CEIL + 0.3, STONE), collide=False)
    h.add(kit.box(ga, ge, y_in - gr.EMBED, Y_NW, TRIFORIUM_CEIL + 0.3, TRIFORIUM[1], STONE), collide=False)
    h.add(kit.box(xe - 0.35, ge, y_in, TRIFORIUM_BACK, TRIFORIUM[0], TRIFORIUM_CEIL, STONE), collide=False)
    if part:
        h.add(kit.box(ga, xa + 0.35, y_in, TRIFORIUM_BACK, TRIFORIUM[0], TRIFORIUM_CEIL, STONE), collide=False)
    for z in TRIFORIUM:  # string courses
        h.add(kit.box(xa, xe, NAVE_HALF - 0.15, NAVE_HALF, z - 0.2, z, STONE))

    ops = [h.window(f"{part}clerestory-n-{i}", CLERESTORY, CLERESTORY_Z, (i + 0.5) * BAY, WALL_T, 0,
                    (xa, NAVE_HALF, CLERESTORY_Z)) for i in range(n)]
    upper, _ = placed_wall(length, NAVE_WALL_TOP - CLERESTORY_Z, WALL_T, ops, STONE, 0, (xa, NAVE_HALF, CLERESTORY_Z))
    h.add(_tag(upper, "clerestory"))


def _inside_arm(a, b):
    """The run a to b along x, drawn back where it ends on an arm's inner wall face (IN_ARM)."""
    return (a + IN_ARM if a == XC else a), (b - IN_ARM if b == XT else b)


def _aisle(h, xa=XB, n=BAYS, part=""):
    """Outer wall with windows, responds and rib vaults of a north aisle: n bays from x = xa. (The lean-to
    roofs are placed in _upper_levels.)"""
    x0, x1 = _inside_arm(xa, xa + n * BAY)
    ops = [h.window(f"{part}aisle-n-{i}", AISLE_WIN, 0.0, xa + (i + 0.5) * BAY - x0, AISLE_WALL_T, 0, (x0, Y_AI, 0.0))
           for i in range(n)]
    outer, _ = placed_wall(x1 - x0, AISLE_WALL_TOP, AISLE_WALL_T, ops, STONE, 0, (x0, Y_AI, 0.0))
    h.add(outer)
    for k in range(1, n):
        h.add(_shaft(xa + k * BAY, Y_AI, 0.0, AISLE_SPRING, 0.25))
    for i in range(n):
        a, b = _inside_arm(xa + i * BAY, xa + (i + 1) * BAY)
        web, ribs = kit.cross_vault(AISLE_W, b - a, AISLE_RISE, "pointed", STONE, n=VAULT_N, rib=(*RIB, PIER))
        ribs = translate(ribs, a, AISLE_MID, AISLE_SPRING)
        # the ribs end just behind the arm wall's face: a piece mostly inside the wall bakes black where it comes out
        if b == XT - IN_ARM:
            ribs = clip(ribs, 0, XT - WALL_T + RIB_IN_WALL, -1)
        if a == XC + IN_ARM:
            ribs = clip(ribs, 0, XC + WALL_T - RIB_IN_WALL, 1)
        h.add(_tag(translate(web, a, AISLE_MID, AISLE_SPRING), "rib-vault"))
        h.add(_tag(ribs, "rib-vault"))


def _flyers(h):
    """At each bay line: an outer pier against the aisle wall (its upper part a quiz target) with a
    pinnacle, and two flyers (arc_beam) springing from it to the clerestory wall."""
    pw, pd, top, split = FLYER_PIER
    for x in FLYER_XS:
        h.add(kit.box(x - pw / 2, x + pw / 2, Y_AO, Y_AO + pd, 0, split, STONE))
        h.add(kit.box(x - pw / 2, x + pw / 2, Y_AO, Y_AO + pd, split, top, STONE, tag="flying-buttress"))
        pin = translate(kit.spire(pw / 2, 5.0, STONE, sides=4), x, Y_AO + pd - pw / 2, top)
        h.add(pin, collide=False)
        h.add(gr.pyramid_trim(x, Y_AO + pd - pw / 2, top, pw / 2, 5.0, CARVED), collide=False)
        for z_pier, z_wall, rise in FLYERS:
            for m in _flyer_segments((x, Y_AO + 0.3, z_pier), (x, Y_NW - 0.2, z_wall), rise):
                h.add(_tag(m, "flying-buttress"), collide=False)


def _flyer_segments(p0, p1, rise, parts=FLYER_PARTS):
    """A flyer (kit.arc_beam) as `parts` consecutive beams along the same curve: the quadratic
    Bezier cut at equal parameter steps. Each piece is again a vertical-plane arc_beam whose control
    point is its chord midpoint raised by the piece's own rise, and the pieces meet with matching
    end rings. One quiz box per piece hugs the sloping beam, so none holds the triforium below it."""
    c = tuple((p0[a] + p1[a]) / 2 for a in range(3))
    c = (c[0], c[1], c[2] + rise)

    def at(t):
        return tuple((1 - t) ** 2 * p0[a] + 2 * (1 - t) * t * c[a] + t * t * p1[a] for a in range(3))

    out = []
    for i in range(parts):
        a, b = i / parts, (i + 1) / parts
        qa, qb = at(a), at(b)
        ctrl = (1 - a) * (1 - b) * p0[2] + ((1 - a) * b + a * (1 - b)) * c[2] + a * b * p1[2]
        out.append(kit.arc_beam(qa, qb, ctrl - (qa[2] + qb[2]) / 2, FLYER_W, FLYER_D, STONE, n=max(2, 12 // parts)))
    return out


def _tower(h):
    """North-west tower over the aisle's west end: west wall with the open side portal and, above its
    gable, a small rose with stone tracery in a pointed embrasure (its window record and pane are
    made in _tower_roses), a vaulted hall in the base (see _tower_hall), hollow belfry with paired openings, corner pinnacles and an
    octagonal spire."""
    tx0, tx1, ty0, ty1 = TOWER
    side = ty1 - ty0
    door = side_portal()
    # the west wall in two layers: the outer one holds the rose, the inner one its embrasure; both
    # sample the doorway alike (n), so its reveals run flush through; the colliders are the whole
    # wall's, full depth beside the doorway
    depth = TOWER_RECESS[3]
    outer, _ = placed_wall(side, TOWER_SOLID - 0.4, FACADE_T - depth, [door, tower_rose()], STONE, 90,
                           (X0 - depth, ty0, 0.0), n=ROSE_N)
    inner, _ = placed_wall(side, TOWER_SOLID - 0.4, depth, [door, tower_recess()], STONE, 90, (X0, ty0, 0.0), n=ROSE_N)
    h.add(outer, collide=False)
    h.add(inner, collide=False)
    h.colliders.extend((-X0, X0, ty0 + u0, ty0 + u1) for u0, u1, _, _ in kit.wall_footprint(side, FACADE_T, [door]))
    h.add(_rose_tracery(TOWER_ROSE_D, TOWER_ROSE_Z, TOWER_MID, X0 - depth - (FACADE_T - depth) / 2,
                        TOWER_ROSE_TRACERY_DEPTH), collide=False)
    # the embrasure's sloping sill: from its mouth up to the foot of the rose, its ends and underside
    # run into the wall (5 cm into the reveals and the outer layer) so no face lies on a wall face
    w, sill = TOWER_RECESS[:2]
    xb = X0 - depth - 0.05
    zb = TOWER_RECESS_BACK + (TOWER_RECESS_BACK - sill) / depth * 0.05
    wedge = [(xb, sill - 0.2), (X0 - 0.2, sill - 0.2), (X0, sill), (xb, zb)]
    h.add(extrude(wedge, "y", TOWER_MID - w / 2 - 0.05, TOWER_MID + w / 2 + 0.05, STONE), collide=False)
    _tower_hall(h)
    h.add(kit.box(tx0 - 0.15, tx1 + 0.15, ty0 - 0.15, ty1 + 0.15, TOWER_SOLID - 0.4, TOWER_SOLID, STONE), collide=False)
    # the two leaves swung open flat against the hall side of the west wall, and the threshold
    for jamb, sign in ((TOWER_MID - SIDE_W / 2, -1), (TOWER_MID + SIDE_W / 2, 1)):
        _leaf(h, jamb, sign, SIDE_W, SIDE_H)
    h.add(kit.box(-X0, X0, TOWER_MID - SIDE_W / 2, TOWER_MID + SIDE_W / 2, -0.3, FLOOR_TOP, "floor_flag"),
          collide=False)
    # side portal: its gable apex 0.48 m under the tower rose, so no finial and no crockets near the apex
    _portal_surround(h, TOWER_MID, SIDE_W + 1.0, SIDE_H + 3.5, 0.6, collide_list=h.colliders, door_w=SIDE_W,
                     door_h=SIDE_H, orders=SIDE_ORDERS, pinnacles=(0.2, 0.9, 1.2), crocket_clear=0.45)

    bh = TOWER_TOP - TOWER_SOLID
    tx_len = tx1 - tx0
    inner_len = side - 2 * BELFRY_T

    def paired(length):
        w = 1.8
        return [Opening(length / 2 + d - w / 2, w, 1.5, 10.5 - kit.default_rise("pointed", w), "pointed")
                for d in (-1.5, 1.5)]

    # Outer belfry wall (y = ty1 - BELFRY_T) is placed separately in compose() so the north tower
    # can carry a doorway from the stair turret while the south tower stays symmetric.
    for deg, origin, length in ((0, (tx0, ty0, TOWER_SOLID), tx_len),
                                (90, (tx0 + BELFRY_T, ty0 + BELFRY_T, TOWER_SOLID), inner_len),
                                (90, (tx1, ty0 + BELFRY_T, TOWER_SOLID), inner_len)):
        w, _ = placed_wall(length, bh, BELFRY_T, paired(length), STONE, deg, origin)
        h.add(w, collide=False)
    cx, cy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    # Square belfry ceiling slab closing the corners under the octagonal spire (2 cm below spire base)
    h.add(kit.box(tx0 + 0.05, tx1 - 0.05, ty0 + 0.05, ty1 - 0.05, TOWER_TOP - 0.45, TOWER_TOP - 0.02, STONE),
          collide=False)
    for px in (tx0 + 0.7, tx1 - 0.7):
        for py in (ty0 + 0.7, ty1 - 0.7):
            h.add(gr.pinnacle(px, py, TOWER_TOP - gr.EMBED, 0.55, 1.5, 4.5, CARVED), collide=False)
    spire = translate(kit.spire(4.6, SPIRE_TOP - TOWER_TOP, CARVED, sides=8), cx, cy, TOWER_TOP)
    h.add(spire, collide=False)
    h.add(gr.spire_detail(cx, cy, TOWER_TOP, 4.6, SPIRE_TOP - TOWER_TOP, CARVED), collide=False)
    _tower_crown(h)


def _tower_crown(h):
    """A cornice round the top of the belfry and a parapet on it. The bands along y stop inside the
    ones along x and sit 1 cm lower, so no two faces lie in one plane."""
    tx0, tx1, ty0, ty1 = TOWER
    z0, t, out = TOWER_TOP - 0.45, 0.4, 0.3
    e = gr.EMBED
    for x0, x1 in ((tx0 - out, tx0 + e), (tx1 - e, tx1 + out)):
        h.add(kit.box(x0, x1, ty0 - out, ty1 + out, z0, z0 + t, CARVED), collide=False)
    for y0, y1 in ((ty0 - out, ty0 + e), (ty1 - e, ty1 + out)):
        h.add(kit.box(tx0 - out + e, tx1 + out - e, y0, y1, z0 - 0.01, z0 + t - 0.01, CARVED), collide=False)
    pt, ph = 0.35, 1.1
    for x0, x1 in ((tx0, tx0 + pt), (tx1 - pt, tx1)):
        h.add(kit.box(x0, x1, ty0, ty1, TOWER_TOP - e, TOWER_TOP + ph, CARVED), collide=False)
    for y0, y1 in ((ty0, ty0 + pt), (ty1 - pt, ty1)):
        h.add(kit.box(tx0 + pt - e, tx1 - pt + e, y0, y1, TOWER_TOP - e - 0.01, TOWER_TOP + ph - 0.01, CARVED),
              collide=False)


def side_portal():
    """The side portal's doorway in the north tower's west wall (placed from (X0, TOWER y0), running +y)."""
    return Opening(TOWER_MID - TOWER[2] - SIDE_W / 2, SIDE_W, 0, SIDE_H - kit.default_rise("pointed", SIDE_W), "pointed")


def tower_rose():
    """The rose's opening in the outer layer of the north tower's west wall (running +y from TOWER y0)."""
    return Opening(TOWER_MID - TOWER[2] - TOWER_ROSE_D / 2, TOWER_ROSE_D, 0, TOWER_ROSE_Z, "circle")


def tower_recess():
    """The pointed embrasure round the rose in the inner layer of the west wall (running +y from TOWER y0)."""
    w, sill, spring, _ = TOWER_RECESS
    return Opening(TOWER_MID - TOWER[2] - w / 2, w, sill, spring, "pointed")


def hall_arch():
    """The opening of the east hall wall (placed from (XB, HALL y0), running +y)."""
    w, spring = HALL_ARCH
    return Opening(HALL_ARCH_MID - w / 2 - HALL[2], w, 0, spring, "pointed")


def hall_boxes():
    """Interior boxes of the north tower hall, of the arch through its east wall into the aisle, and
    of a strip along the hall's axis up under the rose (1 m either side of it, under the vault and
    its ribs with 0.8 m to spare). The hall box stops at the vault's springing: the vault is seen
    through it (R21), and the sealed space between the vault and the slab stays hidden; the strip
    stays below the vault's extrados."""
    hx0, hx1, hy0, hy1 = HALL
    w, spring = HALL_ARCH
    return [((hx0, hy0, 0.0), (hx1, hy1, HALL_SPRING)),
            ((hx1, HALL_ARCH_MID - w / 2, 0.0), (XB, HALL_ARCH_MID + w / 2, spring)),
            ((hx0, TOWER_MID - 1.0, 0.0), (hx1, TOWER_MID + 1.0, ROSE_BOX_TOP))]


def _tower_hall(h):
    """The tower's ground storey: a hall (HALL) inside walls TOWER_WALL thick on the north, south and
    east, the facade on the west; a rib vault (HALL_SPRING) on corner shafts, a solid slab
    above it up to TOWER_SOLID, a flagged floor, and a pointed arch through the east wall into the
    aisle (the tower's east face is the aisle's west wall)."""
    tx0, tx1, ty0, ty1 = TOWER
    hx0, hx1, hy0, hy1 = HALL
    # South wall of north tower (toward nave): split at triforium level (16.6..19.25) so a
    # wall-thickness passage (y = 7.0..8.25) connects the north/south triforia to the west rose gallery.
    h.add(kit.box(X0, tx1, ty0, hy0, 0, TRIFORIUM[0], STONE), collide=False)
    h.add(kit.box(X0, tx1, ty0, hy0, TRIFORIUM_CEIL, TOWER_SOLID - 0.4, STONE), collide=False)
    h.add(kit.box(X0, tx1, hy0 - 0.25, hy0, TRIFORIUM[0], TRIFORIUM_CEIL, STONE), collide=False)
    h.colliders.append((X0, tx1, ty0, hy0, TRIFORIUM[0]))  # solid ground-to-triforium wall collider
    h.colliders.append((X0, tx1, hy0 - 0.25, hy0, TRIFORIUM_CEIL, TRIFORIUM[0]))  # passage back wall
    h.colliders.append((X0, tx1, ty0, hy0, TOWER_SOLID, TRIFORIUM_CEIL))  # upper tower wall above passage
    # Outer wall (y = hy1..ty1) is added in compose() so the north tower carries the stair turret doorway.
    arch = hall_arch()
    east, fps = placed_wall(hy1 - hy0, TOWER_SOLID - 0.4, TOWER_WALL, [arch], STONE, 90, (tx1, hy0, 0.0))
    h.add(east, collide=False)
    h.colliders.extend(fps)
    h.add(kit.box(hx0, hx1, hy0, hy1, HALL_SLAB, TOWER_SOLID - 0.4, STONE), collide=False)
    for m in kit.cross_vault(hy1 - hy0, hx1 - hx0, AISLE_RISE, "pointed", STONE, n=VAULT_N, rib=(*RIB, PIER)):
        h.add(_tag(translate(m, hx0, (hy0 + hy1) / 2, HALL_SPRING), "rib-vault"))
    for x in (hx0, hx1):
        for y in (hy0, hy1):
            h.add(_shaft(x, y, 0.0, HALL_SPRING, 0.25))
    h.add(kit.box(hx0, hx1, hy0, hy1, -0.3, FLOOR_TOP, "floor_flag"), collide=False)
    a0 = hy0 + arch.u0
    h.add(kit.box(hx1, tx1, a0, a0 + arch.width, -0.3, FLOOR_TOP, "floor_flag"), collide=False)


def _portal_surround(h, y_mid, width, height, depth, collide_list, door_w, door_h, orders, finial=0.0,
                     pinnacles=None, crocket_clear=0.0):
    """A portal standing `depth` in front of the west face round a doorway `door_w` x `door_h`:
    `orders` receding pointed arches (archivolts), the front one `width` x `height`, each next one
    narrower and lower toward the doorway, with a colonnette and capital in every re-entrant corner;
    above it a gable (wimperg) with a raised coping, crockets, a ring in its field, and optionally a
    finial (its size) and flanking pinnacles ((half width, shaft, spire))."""
    length = width + 2 * depth + 0.4
    top = height + 0.5
    step = depth / orders
    ws = [width - (width - door_w) * i / orders for i in range(orders)] + [door_w]
    hs = [height - (height - door_h) * i / orders for i in range(orders)]
    for i in range(orders):
        w, ht = ws[i], hs[i]
        spring = ht - kit.default_rise("pointed", w)
        op = Opening((length - w) / 2, w, 0, spring, "pointed")
        x_back = -X0 - (orders - 1 - i) * step  # order 0 in front
        m, fps = placed_wall(length, top, step, [op], STONE, 90, (x_back, y_mid - length / 2, 0.0))
        h.add(m, collide=False)
        collide_list.extend(fps)
        # the colonnette in the corner between this order's reveal and the face of the next one, set
        # 0.3 r into both, with annulets every 2 to 3 m
        r = min(0.12, step / 2.45, (w - ws[i + 1]) / 2 / 2.45)
        xc = x_back - 0.7 * r
        for sgn in (-1, 1):
            yc = y_mid + sgn * (w / 2 - 0.7 * r)
            h.add(translate(gr.colonnette(r, 0.0, spring, CARVED, rings=int(spring // 2.6)), xc, yc, 0.0),
                  collide=False)
            collide_list.append((xc - 1.7 * r, min(xc + 1.7 * r, x_back), yc - 1.7 * r, yc + 1.7 * r))
    rise = 0.45 * length
    x_front = -X0 - depth
    gable = [(y_mid - length / 2, top), (y_mid + length / 2, top), (y_mid, top + rise)]
    h.add(extrude(gable, "x", x_front, -X0, STONE), collide=False)
    h.add(gr.gable_trim(y_mid, length, top, top + rise, x_front, CARVED, finial_size=finial,
                        crocket_clear=crocket_clear), collide=False)
    rin = gr.gable_inradius(length, rise)
    h.add(gr.ring(0.55 * rin, 0.55 * rin + 0.12, y_mid, top + rin, x_front, CARVED, proud=0.1, n=32), collide=False)
    if pinnacles:
        pw, shaft, spire = pinnacles
        for sgn in (-1, 1):
            h.add(gr.pinnacle(x_front + depth / 2, y_mid + sgn * (length / 2 - 0.35), top - gr.EMBED, pw, shaft, spire,
                              CARVED), collide=False)


def _leaf(h, jamb, sign, width, height):
    """One leaf of a pointed doorway `width` wide and `height` high, swung open flat against the
    inside of the west wall (x = X0): hinged at the jamb at y = `jamb`, it lies toward `sign` (+1
    or -1) from there, its free edge (the doorway's centre line when closed) at jamb + sign * width / 2."""
    half = width / 2
    rise = kit.default_rise("pointed", width) - 0.02
    spring = height - kit.default_rise("pointed", width)
    yh, yf = jamb + sign * 0.02, jamb + sign * half  # hinge edge, free edge
    pts = [(yh, FLOOR_TOP), (yf, FLOOR_TOP)]
    for i in range(9):
        y = yf - (yf - yh) * i / 8
        pts.append((y, spring + rise * kit.arch_shape("pointed", 1 - sign * (y - jamb) / half)))
    h.add(extrude(pts, "x", X0 + 0.02, X0 + 0.12, "wood_door"))


def _door_leaf(h):
    """North leaf of the west door, swung open flat against the inside of the facade: the half of
    the doorway under the lintel that it closes, hinged at the jamb (y = PORTAL_W / 2)."""
    yh, yf = PORTAL_W / 2 + 0.02, PORTAL_W
    h.add(kit.box(X0 + 0.02, X0 + 0.12, yh, yf, FLOOR_TOP, LINTEL_Z - 0.03, "wood_door"))


def _north_half():
    h = _Half()
    _elevation(h)
    _aisle(h)
    _elevation(h, XC, CHOIR_N, "choir-")
    _aisle(h, XC, CHOIR_N, "choir-")
    _flyers(h)
    _arm(h)
    _tower(h)
    _door_leaf(h)
    return h


def _apse_plan():
    """Inner polygon vertices V[0..5] (counter-clockwise from (X1, -R) to (X1, R)) and the
    outward normal of each facet (facet i runs from V[i+1] to V[i])."""
    angs = [-math.pi / 2 + math.pi * i / APSE_FACETS for i in range(APSE_FACETS + 1)]
    V = [(X1 + APSE_R * math.cos(a), APSE_R * math.sin(a)) for a in angs]
    V[0], V[-1] = (X1, -APSE_R), (X1, APSE_R)
    normals = []
    for i in range(APSE_FACETS):
        (ax, ay), (bx, by) = V[i + 1], V[i]
        length = math.hypot(bx - ax, by - ay)
        normals.append((-(by - ay) / length, (bx - ax) / length))
    return V, normals


def _out(p, n, d=WALL_T):
    return (p[0] + d * n[0], p[1] + d * n[1])


def apse_outlines():
    """(inner, outer) plan outlines of the apse wall, counter-clockwise, each closed along x = X1."""
    V, normals = _apse_plan()
    outer = [(X1, _out(V[0], normals[0])[1])]
    for i, n in enumerate(normals):
        outer += [_out(V[i], n), _out(V[i + 1], n)]
    outer.append((X1, _out(V[-1], normals[-1])[1]))
    return list(V), outer


def _bbox(pts):
    return (min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts))


def _apse_boxes():
    """Interior boxes inscribed in the apse polygon, up to the crown. The slanted facets lie outside
    them; the build's hidden-face test sees those faces through the boxes in front of them (R21)."""
    V, _ = _apse_plan()

    def half_width(x):  # of the inner polygon at x (V runs from (X1, -R) round to (X1, R))
        for (ax, ay), (bx, by) in zip(V[3:], V[4:]):
            if ax >= x >= bx - 1e-12:
                t = (x - ax) / (bx - ax) if bx != ax else 0.0
                return ay + t * (by - ay)
        return V[3][1]

    out = []
    for dx in (2.0, 4.0, 5.5, APSE_APOTHEM):
        hw = half_width(X1 + dx)
        out.append(((X1, -hw, 0.0), (X1 + dx, hw, VAULT_CROWN)))
    return out


# --- transept, choir walkway and chapels (docs/superpowers/specs/2026-12-28-transepts-design.md) ---

def _ring(radius):
    """The vertices of the half decagon of `radius` round the apse centre, as _apse_plan's (whose radius is APSE_R)."""
    V = [(X1 + radius * math.cos(a), radius * math.sin(a)) for a in (math.radians(-90 + 36 * i) for i in range(APSE_FACETS + 1))]
    V[0], V[-1] = (X1, -radius), (X1, radius)
    return V


FACET_ANGLES = tuple(math.radians(-72 + 36 * i) for i in range(APSE_FACETS))  # outward normals of the facets


def _edge(ring, i):
    """(length, degrees, start) for placed_wall along facet i of a ring: local +y points outward."""
    (ax, ay), (bx, by) = ring[i + 1], ring[i]
    return math.hypot(bx - ax, by - ay), math.degrees(math.atan2(by - ay, bx - ax)), (ax, ay)


def _strips(c, p, q, n, t, step=0.5, top=None):
    """Colliders for a wall that stands askew: the wall from p to q, t thick along n, cut into short pieces."""
    k = max(1, math.ceil(math.dist(p, q) / step))
    for i in range(k):
        ends = [(p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u) for u in (i / k, (i + 1) / k)]
        box = _bbox([*ends, *((x + n[0] * t, y + n[1] * t) for x, y in ends)])
        c.colliders.append(box if top is None else (*box, top))



def _arm(h):
    """The north transept arm: an arch into the aisle, blind triforium, tall windows; the end wall with its
    portal (shut), a row of lancets and a rose; two vault bays, shafts, buttresses, roof."""
    end = ARM_END + ARM_END_T
    length = ARM_END - Y_NW  # the end wall makes the corners
    for x, deg, y0, tag in ((XT, 90, Y_NW, "w"), (XC, -90, ARM_END, "e")):
        u = (lambda y: y - Y_NW) if deg == 90 else (lambda y: ARM_END - y)
        s = 1 if deg == 90 else -1  # the way into the arm
        origin = (x, y0, 0.0)
        w, spring, rise = AISLE_ARCH
        ops = [Opening(u(AISLE_MID) - w / 2, w, 0, spring, "pointed", rise=rise)]
        ops += [h.window(f"arm-{tag}-n-{i}", CLERESTORY, 0.0, u(y), WALL_T, deg, origin) for i, y in enumerate((AISLE_MID, ARM_MID))]
        ops.append(h.window(f"arm-{tag}-low-n-0", AISLE_WIN, 0.0, u(ARM_MID), WALL_T, deg, origin))
        m, fps = placed_wall(length, NAVE_WALL_TOP, WALL_T, ops, STONE, deg, origin)
        # divided where the aisle ends, so that the part seen from the aisle is painted and the outside is not
        h.add(cut(cut(m, 2, AISLE_CROWN), 1, Y_AI), collide=False)
        h.colliders.extend(fps)
        a, b = sorted((x, x + s * 0.15))
        for z in TRIFORIUM:  # string courses
            h.add(kit.box(a, b, Y_NW, ARM_END, z - 0.2, z, STONE), collide=False)
        for y0_, y1_ in ((8.3, 14.6), (15.3, 22.5)):  # the triforium's band as a blind arcade (made for a -x face)
            k = gr.blind_arcade(y0_, y1_, 4, TRIFORIUM[0], 19.2, 0.0, PIER)
            h.add(translate(k, x, 0, 0) if s < 0 else translate(rotate_z(k, 180), x, y0_ + y1_, 0), collide=False)
        h.add(_shaft(x + s * 0.05, Y_AI, 0, VAULT_SPRING, RESPOND_R))
        h.add(_shaft(x + s * 0.05, ARM_END - 0.05, 0, VAULT_SPRING))
        # outside: a buttress at the corner with a pinnacle
        a, b = sorted((x - s * (WALL_T - 0.05), x - s * (WALL_T + 2.15)))
        h.add(kit.box(a, b, ARM_END - 0.6, end - 0.05, 0, 27.0, STONE))
        h.add(gr.pinnacle((a + b) / 2, ARM_END + 0.2, 26.95, 0.55, 2.2, 5.5, CARVED), collide=False)
    for a, b in ((NAVE_HALF, Y_AI), (Y_AI, ARM_END)):
        for m in kit.cross_vault(b - a, CROSS_W, VAULT_RISE, "pointed", STONE, n=VAULT_N, rib=(*RIB, PIER)):
            h.add(_tag(translate(m, XT, (a + b) / 2, VAULT_SPRING), "rib-vault"))
        _boss(h, XM, (a + b) / 2, VAULT_CROWN, 0.42)
    for y in (NAVE_HALF, Y_AI):  # transverse ribs
        m = kit.barrel_vault(CROSS_W - 0.6, 0.5, 0.5, "pointed", PIER, n=16)
        rise = (CROSS_W - 0.6) * math.sqrt(3) / 2
        m.verts = [(p, q, z * (VAULT_RISE - 0.1) / rise) for p, q, z in m.verts]
        h.add(_tag(translate(rotate_z(m, 90), XM, y - 0.25, VAULT_SPRING), "rib-vault"), collide=False)

    # end wall
    mid = CROSS_W / 2 + WALL_T
    origin = (XT - WALL_T, ARM_END, 0.0)
    dw, dh = ARM_PORTAL
    ops = [Opening(mid - dw / 2, dw, 0, dh - kit.default_rise("pointed", dw), "pointed")]
    rose = Opening(mid - ROSE_D / 2, ROSE_D, 0, ARM_ROSE_Z, "circle")
    win, pane = opening_window("arm-rose-n-0", rose, ARM_END_T, 0, origin, "front", glass="stained", seed=h.seed, n=ROSE_N)
    h.seed += 1
    h.windows.append(win)
    h.add(pane, collide=False)
    ops.append(rose)
    ops += [h.window(f"arm-lancet-n-{i}", ARM_LANCET, 0.0, mid + (i - 2) * 2.5, ARM_END_T, 0, origin, n=ROSE_N) for i in range(5)]
    m, _ = placed_wall(2 * mid, NAVE_WALL_TOP, ARM_END_T, ops, STONE, 0, origin, n=ROSE_N)
    h.add(m, collide=False)
    h.colliders.append((XT - WALL_T, XC + WALL_T, ARM_END, end))  # the portal is shut
    h.add(extrude([(XM - mid, NAVE_WALL_TOP), (XM + mid, NAVE_WALL_TOP), (XM, NAVE_RIDGE - ROOF_T + TUCK)], "y", ARM_END, end, STONE), collide=False)
    roof = kit.gable_roof(4.0, end - OVERHANG + 0.05, -mid, mid, NAVE_EAVE, NAVE_RIDGE, OVERHANG, LEAD, thickness=ROOF_T)
    h.add(translate(rotate_z(roof, 90), XM, 0, 0), collide=False)

    # its outer face, made for the west face x = -1 and turned to the north
    f, rects = _Half(), []
    _portal_surround(f, 0.0, dw + 2.0, dh + 3.4, 0.8, collide_list=rects, door_w=dw, door_h=dh, orders=3, finial=0.3, pinnacles=(0.22, 1.0, 1.4))
    parts = [m for m, _ in f.meshes]
    parts += [_tag(_rose_tracery(ROSE_D, ARM_ROSE_Z, 0.0, -0.5, ROSE_TRACERY_DEPTH), "rose-window"), gr.ring(*ROSE_RING, 0.0, ARM_ROSE_Z, -1.0, CARVED, proud=0.25)]
    parts += [gr.string_course(-6.2, 6.2, z, -1.0, CARVED) for z in (14.6, 20.45, 33.0)]
    lw, lh, sill = ARM_LANCET
    parts += [gr.hood(lw, sill + lh - kit.default_rise("pointed", lw), (i - 2) * 2.5, -1.0, CARVED) for i in range(5)]
    for s in (1, -1):
        a, b = sorted((s * 6.15, s * 7.75))
        parts += gr.buttress(a, b, ((0, 12, 1.8), (12, 24, 1.3), (24, 38, 0.8)), -1.0, STONE)[0]
        rects.append((-2.8, -1.0, a, b))
        parts.append(gr.pinnacle(-1.4, (a + b) / 2, 37.95, 0.35, 2.0, 3.4, CARVED))
    e = dw / 2 + 0.05
    parts += [kit.box(-0.6, -0.45, -e, e, 0, LINTEL_Z, "wood_door"), kit.box(-0.75, -0.3, -e, e, LINTEL_Z - 0.05, LINTEL_Z + 0.4, CARVED),
              extrude([(-e, LINTEL_Z + 0.35), (e, LINTEL_Z + 0.35), (1.3, 7.0), (0, 8.1), (-1.3, 7.0)], "x", -0.6, -0.4, STONE)]
    for m in parts:
        h.add(translate(rotate_z(m, -90), XM, end - 1.0, 0), collide=False)
    h.colliders.extend((XM + r[2], XM + r[3], end - 1.0 - r[1], end - 1.0 - r[0], *r[4:]) for r in rects)
    h.add(kit.box(XT - WALL_T, XC + WALL_T, Y_AI, end, -0.3, FLOOR_TOP, "floor_flag"), collide=False)


def _crossing(c):
    """The crossing's vault and the fleche over it."""
    for m in kit.cross_vault(2 * NAVE_HALF, CROSS_W, VAULT_RISE, "pointed", STONE, n=VAULT_N, rib=(*RIB, PIER)):
        c.add(_tag(translate(m, XT, 0, VAULT_SPRING), "rib-vault"))
    _boss(c, XM, 0, VAULT_CROWN, 0.55)
    c.add(translate(kit.box(-1.5, 1.5, -1.5, 1.5, 0, 5.5, LEAD), XM, 0, NAVE_RIDGE - 1.8), collide=False)
    c.add(translate(kit.spire(1.75, FLECHE_TOP - NAVE_RIDGE - 3.6, LEAD, sides=8), XM, 0, NAVE_RIDGE + 3.6), collide=False)


def hemicycle_piers():
    """(x, y) of the four round piers of the apse arcade."""
    return [(X1 + HEMI_R * math.cos(a), HEMI_R * math.sin(a)) for a in (math.radians(-90 + 36 * i) for i in range(1, APSE_FACETS))]


def _apse(c, seed):
    """The apse in three storeys (arcade on round piers, triforium openings, windows) with its rib vault and
    half-cone roof; the walkway round it, vaulted bay by bay, and five chapels. Returns the next seed."""
    V, normals = _apse_plan()
    wall_top = NAVE_RIDGE - NAVE_PITCH * (APSE_APOTHEM + WALL_T) / math.cos(APSE_HALF) - ROOF_T + TUCK
    zb = ARCADE_BAND_Z
    for i in range(APSE_FACETS):
        ln, deg, (ax, ay) = _edge(V, i)
        org = (ax, ay, zb)
        w, spring, rise = HEMI_ARCH
        ops = [Opening(ln / 2 - w / 2, w, 0, spring - zb, "pointed", rise=rise)]
        ops += [Opening(ln / 2 + d - 0.5, 1.0, TRIFORIUM[0] + 0.4 - zb, 19.0 - zb, "pointed") for d in (-1.3, 0.0, 1.3)]
        w, ht, sill = APSE_WIN
        op = Opening(ln / 2 - w / 2, w, sill - zb, sill - zb + ht - kit.default_rise("pointed", w), "pointed")
        win, pane = opening_window(f"apse-{i}", op, WALL_T, deg, org, "front", glass="stained", seed=seed)
        seed += 1
        c.windows.append(win)
        c.add(pane, collide=False)
        c.add(placed_wall(ln, wall_top - zb, WALL_T, [*ops, op], STONE, deg, org)[0], collide=False)
        for z in TRIFORIUM:
            c.add(place(kit.box(0, ln, -0.12, 0.02, z - 0.2, z, STONE), deg, (ax, ay, 0)), collide=False)
        # a dark back wall behind the triforium's openings
        q = [_out(p, normals[i], d) for p, d in ((V[i], WALL_T + 0.7), (V[i + 1], WALL_T + 0.7), (V[i + 1], WALL_T + 0.9), (V[i], WALL_T + 0.9))]
        c.add(extrude(q, "z", TRIFORIUM[0], 19.6, STONE), collide=False)
    for i, (px, py) in enumerate(hemicycle_piers(), 1):
        c.add(extrude([V[i], _out(V[i], normals[i - 1]), _out(V[i], normals[i])], "z", zb, wall_top, STONE), collide=False)
        c.add(kit.lathe([(0, 0), (0.95, 0), (0.95, 0.4), (0.62, 0.5), (0.62, 6.9), (0.72, 7.0), (0.98, 7.6), (0.98, 8.0), (0, 8.0)], 16, PIER, center=(px, py)))
        c.add(_shaft(V[i][0], V[i][1], 7.9, VAULT_SPRING), collide=False)
    for v, n in ((V[0], normals[0]), (V[-1], normals[-1])):  # between the last nave wall and the first facet
        q = _out(v, n)
        y = math.copysign(Y_NW, v[1])
        c.add(extrude([v, q, (q[0], y), (X1, y)], "z", zb, wall_top, STONE), collide=False)
    for m in kit.apse_vault(APSE_R, APSE_FACETS, VAULT_RISE, "pointed", STONE, n=VAULT_N, rib=(*RIB, PIER)):
        c.add(_tag(translate(m, X1, 0, VAULT_SPRING), "rib-vault"))
    boss = kit.lathe([(0, VAULT_CROWN - 0.45), (0.45, VAULT_CROWN - 0.45), (0.45, VAULT_CROWN + 0.2), (0, VAULT_CROWN + 0.2)],
                     8, PIER, center=(X1, 0.0))
    c.add(_tag(boss, "rib-vault"))
    _rosette(c, X1, 0.0, VAULT_CROWN - 0.45, 0.45)
    z_out = NAVE_RIDGE - NAVE_PITCH * APSE_ROOF_R
    roof = half_lathe([(0, NAVE_RIDGE - ROOF_T), (APSE_ROOF_R, z_out - ROOF_T), (APSE_ROOF_R, z_out), (0, NAVE_RIDGE)],
                      APSE_FACETS, LEAD, center=(X1, 0))
    c.add(roof, collide=False)
    # the choir is closed off from the walkway by a low wall between the piers, open only behind the altar
    for i in (0, 1, 3, 4):
        ln, deg, (ax, ay) = _edge(V, i)
        t = ENCLOSURE_T
        c.add(place(kit.box(0.35, ln - 0.35, 0.02, 0.02 + t, 0, ENCLOSURE_H - 0.15, STONE), deg, (ax, ay, 0)), collide=False)
        c.add(place(kit.box(0.35, ln - 0.35, -0.05, 0.09 + t, ENCLOSURE_H - 0.2, ENCLOSURE_H, CARVED), deg, (ax, ay, 0)), collide=False)
        _strips(c, V[i + 1], V[i], normals[i], t, top=ENCLOSURE_H)
    _walkway(c)
    for i in range(APSE_FACETS):
        seed = _chapel(c, i, seed)
    return seed


def _walkway(c):
    """The walkway: one rib vault a facet between the apse piers and the outer wall, whose arches open into the
    chapels; its roof; the radial piers outside with their flyers."""
    inner, outer = _ring(SUPPORT_Y), _ring(Y_AI)
    n = VAULT_N
    us = [u for u, _ in kit._unit_arch("pointed", n)]
    lift = lambda p: (p[0], p[1], p[2] + 0.4)  # noqa: E731
    for i in range(APSE_FACETS):
        def pt(s, t):  # s along the facet, t outward, both -1..1
            a, b = (s + 1) / 2, (t + 1) / 2
            p = [inner[i][k] * (1 - a) + inner[i + 1][k] * a for k in (0, 1)]
            q = [outer[i][k] * (1 - a) + outer[i + 1][k] * a for k in (0, 1)]
            z = AISLE_SPRING + AISLE_RISE * max(kit.arch_shape("pointed", s), kit.arch_shape("pointed", t))
            return (p[0] * (1 - b) + q[0] * b, p[1] * (1 - b) + q[1] * b, z)
        grid = [[pt(s, t) for t in us] for s in us]
        b = kit.Builder()
        for j in range(n):
            for k in range(n):
                quad = [grid[j][k], grid[j + 1][k], grid[j + 1][k + 1], grid[j][k + 1]]
                for tri in ([(0, 1, 2), (0, 2, 3)] if (j < n / 2) == (k < n / 2) else [(0, 1, 3), (1, 2, 3)]):
                    b.face([quad[m] for m in tri])
                    b.face([lift(quad[m]) for m in reversed(tri)])
        for j in range(n):
            for p, q in ((grid[j + 1][0], grid[j][0]), (grid[j][n], grid[j + 1][n]), (grid[0][j], grid[0][j + 1]), (grid[n][j + 1], grid[n][j])):
                b.face((p, q, lift(q), lift(p)))
        c.add(_tag(_fix_orientation(b, STONE), "rib-vault"), collide=False)
        lines = [[grid[j][j] for j in range(n + 1)], [grid[j][n - j] for j in range(n + 1)]] + ([[grid[0][j] for j in range(n + 1)]] if i else [])
        ribs = []
        for line in lines:
            rb = kit.Builder()
            d = kit._unit((line[-1][0] - line[0][0], line[-1][1] - line[0][1], 0.0))
            kit._beam(rb, kit._beam_rings(line, (-d[1], d[0], 0.0), 0.3, 0.3, 0.1))
            m = _fix_orientation(rb, PIER)
            m.faces = [t for f in m.faces for t in ((f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1))]  # twisted quads
            ribs.append(m)
        c.add(_tag(merge(ribs, PIER), "rib-vault"), collide=False)
        _boss(c, *pt(0, 0)[:2], AISLE_CROWN, 0.3)
        r0, r1 = _ring(7.7), _ring(16.5)  # roof: a flat slope per facet
        hi = [(*r0[i], aisle_roof_top(7.7)), (*r0[i + 1], aisle_roof_top(7.7)), (*r1[i + 1], aisle_roof_top(16.5)), (*r1[i], aisle_roof_top(16.5))]
        lo = [(x, y, z - ROOF_T) for x, y, z in hi]
        rf = kit.Builder()
        rf.face(hi)
        rf.face(lo[::-1])
        for j in range(4):
            rf.face((hi[j], lo[j], lo[(j + 1) % 4], hi[(j + 1) % 4]))
        c.add(_fix_orientation(rf, LEAD), collide=False)
        ln, deg, (ax, ay) = _edge(outer, i)
        w, spring, rise = CHAPEL_ARCH
        c.add(placed_wall(ln, AISLE_WALL_TOP, AISLE_WALL_T, [Opening(ln / 2 - w / 2, w, 0, spring, "pointed", rise=rise)], STONE, deg,
                          (ax, ay, 0.0), n=16)[0], collide=False)
        c.add(extrude([outer[i], outer[i + 1], (X1, 0.0)], "z", -0.3, FLOOR_TOP, "floor_flag"), collide=False)
        nrm = (math.cos(FACET_ANGLES[i]), math.sin(FACET_ANGLES[i]))
        f = (ln - w) / 2 / ln
        p, q = outer[i + 1], outer[i]
        at = lambda u: (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u)  # noqa: E731
        _strips(c, at(0), at(f), nrm, AISLE_WALL_T)
        _strips(c, at(1 - f), at(1), nrm, AISLE_WALL_T)
    for i in range(APSE_FACETS + 1):
        a = math.radians(-90 + 36 * i)
        d, s = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        at = lambda r, o: (X1 + r * d[0] + o * s[0], r * d[1] + o * s[1])  # noqa: E731
        c.add(kit.lathe([(0, 0), (0.3, 0), (0.3, 8.0), (0, 8.0)], 12, PIER, center=at(Y_AI - 0.05, 0)))
        if not 0 < i < APSE_FACETS:
            continue  # (the choir's last bay line has its flyers from _flyers)
        wedge = [outer[i], *((outer[i][0] + math.cos(q), outer[i][1] + math.sin(q)) for q in FACET_ANGLES[i - 1:i + 1])]
        c.add(extrude(wedge, "z", 0, AISLE_WALL_TOP, STONE), collide=False)
        c.colliders.append(_bbox(wedge))
        r0, r1, half, top = APSE_BUTTRESS
        c.add(extrude([at(r0, -half), at(r1, -half), at(r1, half), at(r0, half)], "z", 0, 15.0, STONE), collide=False)
        c.add(_tag(extrude([at(17.8, -half), at(r1, -half), at(r1, half), at(17.8, half)], "z", 14.95, top, STONE), "flying-buttress"), collide=False)
        c.add(gr.pinnacle(*at(r1 - 0.8, 0), top - 0.05, 0.6, 1.4, 5.0, CARVED), collide=False)
        _strips(c, at(r0, -half), at(r1, -half), s, 2 * half)
        for z0, z1, rise in FLYERS:
            for m in _flyer_segments((*at(18.0, 0), z0), (*at(Y_NW - 0.1, 0), z1), rise):
                c.add(_tag(m, "flying-buttress"), collide=False)


def chapel_frame(i):
    """(depth of the straight bay, degrees, origin) of the chapel on facet i; local +x points outward from the
    walkway's outer face. The middle one goes deeper."""
    r = APSE_APOTHEM / APSE_R * Y_AI + AISLE_WALL_T - 0.05
    a = FACET_ANGLES[i]
    return CHAPEL_DEEP if i == 2 else CHAPEL_SHORT, math.degrees(a), (X1 + r * math.cos(a), r * math.sin(a), 0.0)


def chapel_plan(i):
    """The chapel's inner outline in the church, counter-clockwise."""
    deep, deg, org = chapel_frame(i)
    pts = [(-0.95, -CHAPEL_R)] + [(deep + CHAPEL_R * math.cos(a), CHAPEL_R * math.sin(a)) for a in (math.radians(-90 + 36 * j) for j in range(6))] + [(-0.95, CHAPEL_R)]
    return [place_point((x, y, 0.0), deg, org)[:2] for x, y in pts]


def _chapel(c, i, seed):
    """One chapel on facet i: a short straight bay and a half decagon with three windows; the axial window
    holds one of the museum panels, near the eye. An altar stands under it."""
    deep, deg, base = chapel_frame(i)
    r, t = CHAPEL_R, CHAPEL_T
    put = lambda m: c.add(place(m, deg, base), collide=False)  # noqa: E731
    turn = lambda x, y: place_point((x, y, 0.0), deg, base)[:2]  # noqa: E731
    a0 = math.radians(deg)
    turned = lambda x, y: (x * math.cos(a0) - y * math.sin(a0), x * math.sin(a0) + y * math.cos(a0))  # noqa: E731
    for s in (1, -1):
        a, b = sorted((s * r, s * (r + t)))
        put(kit.box(0, deep + 0.02, a, b, 0, CHAPEL_TOP, STONE))
        _strips(c, turn(0, s * r), turn(deep, s * r), turned(0, s), t)
    put(kit.box(-1.0, deep, -r, r, -0.3, FLOOR_TOP - 0.004, "floor_flag"))
    m = kit.barrel_vault(2 * r, deep + 0.05, 0.3, "pointed", STONE, n=12)
    m.verts = [(x, y, z * CHAPEL_RISE / (r * math.sqrt(3))) for x, y, z in m.verts]
    put(_tag(translate(m, 0, 0, CHAPEL_SPRING), "rib-vault"))
    V = [(deep + r * math.cos(a), r * math.sin(a)) for a in (math.radians(-90 + 36 * j) for j in range(6))]
    V[0], V[-1] = (deep, -r), (deep, r)
    for j in range(5):
        (ax, ay), (bx, by) = V[j + 1], V[j]
        ln, fd = math.hypot(bx - ax, by - ay), math.degrees(math.atan2(by - ay, bx - ax))
        gx, gy = turn(ax, ay)
        ops = []
        if 1 <= j <= 3:
            w, ht, sill = CHAPEL_WIN
            op = Opening(ln / 2 - w / 2, w, sill, sill + ht - kit.default_rise("pointed", w), "pointed")
            win, pane = opening_window(f"chapel-{i}-{j - 1}", op, t, fd + deg, (gx, gy, 0.0), "front", glass="stained", seed=seed,
                                       panel=APSE_PANELS[i] if j == 2 else "")
            seed += 1
            c.windows.append(win)
            c.add(pane, collide=False)
            ops = [op]
        c.add(placed_wall(ln, CHAPEL_TOP, t, ops, STONE, fd + deg, (gx, gy, 0.0))[0], collide=False)
        _strips(c, turn(ax, ay), turn(bx, by), turned(math.cos(FACET_ANGLES[j]), math.sin(FACET_ANGLES[j])), t)
    for j in range(1, 5):
        put(extrude([V[j], *((V[j][0] + t * math.cos(a), V[j][1] + t * math.sin(a)) for a in FACET_ANGLES[j - 1:j + 1])], "z", 0, CHAPEL_TOP, STONE))
        a = math.radians(-90 + 36 * j)
        d, s = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        at = lambda u, o: (deep + (r + u) * d[0] + o * s[0], (r + u) * d[1] + o * s[1])  # noqa: E731
        put(extrude([at(0.6, -0.35), at(1.7, -0.35), at(1.7, 0.35), at(0.6, 0.35)], "z", 0, 12.0, STONE))
        _strips(c, turn(*at(0.6, -0.35)), turn(*at(1.7, -0.35)), turned(*s), 0.7)
        put(kit.lathe([(0, 0), (0.12, 0), (0.12, CHAPEL_SPRING), (0, CHAPEL_SPRING)], 10, PIER, center=V[j]))
    for m in kit.apse_vault(r, 5, CHAPEL_RISE, "pointed", STONE, n=8, rib=(0.22, 0.25, PIER)):
        put(_tag(translate(m, deep, 0, CHAPEL_SPRING), "rib-vault"))
    put(extrude(V, "z", -0.3, FLOOR_TOP, "floor_flag"))
    e = r + t + 0.3
    put(half_lathe([(0, 17.6), (e, 13.9), (e, 14.15), (0, 17.9)], 5, LEAD, center=(deep, 0)))
    put(extrude([(-e, 13.9), (e, 13.9), (0, 17.9)], "x", -0.6, deep + 0.01, LEAD))
    k = e * (17.9 - 14.8) / 4.0  # over the walkway only above its vault
    put(extrude([(-k, 14.8), (k, 14.8), (0, 17.9)], "x", -1.5, -0.55, LEAD))
    for m in furnish.altar("block", deep + CHAPEL_ALTAR[0], deep + CHAPEL_ALTAR[1], -1.0, 1.0, 1.0, frontal=FRONTAL):
        put(m)
    _strips(c, turn(deep + CHAPEL_ALTAR[0], -1.0), turn(deep + CHAPEL_ALTAR[0], 1.0), turned(1, 0), CHAPEL_ALTAR[1] - CHAPEL_ALTAR[0], top=1.0)
    return seed


def chapel_roof_underside(x, y):
    """The underside of the chapel roof over (x, y), or None where the walkway's roof covers it."""
    for i in range(APSE_FACETS):
        deep, deg, (ox, oy, _) = chapel_frame(i)
        a = math.radians(deg)
        u, v = (x - ox) * math.cos(a) + (y - oy) * math.sin(a), -(x - ox) * math.sin(a) + (y - oy) * math.cos(a)
        e = CHAPEL_R + CHAPEL_T + 0.3
        if u > 0.5 and abs(v) < e:
            d = abs(v) if u <= deep else kit.apse_polygon_distance(u - deep, v, 1.0, 5) / math.cos(math.pi / 10)
            return 13.9 + 3.7 * (1 - d / e)
    return None


def _slab_boxes(poly, n, z1):
    """n boxes from the floor to z1 inscribed in a convex plan outline: cuts across x, each as deep as the outline at
    both its ends."""
    xs = [p[0] for p in poly]
    x0, x1 = min(xs), max(xs)

    def span(x):
        ys = []
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            if min(ax, bx) - 1e-9 <= x <= max(ax, bx) + 1e-9:
                ys += [ay, by] if abs(ax - bx) < 1e-9 else [ay + (by - ay) * (x - ax) / (bx - ax)]
        return min(ys), max(ys)

    out = []
    for k in range(n):
        a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        (la, ha), (lb, hb) = span(a), span(b)
        if min(ha, hb) - max(la, lb) > 0.2:
            out.append(((a, max(la, lb), 0.0), (b, min(ha, hb), z1)))
    return out


def east_end_inside(p):
    """Is p in the walkway or a chapel (their walls are askew, so no box can say it)?"""
    x, y, z = p
    if x > X1 - 0.05 and z < AISLE_CROWN + 0.05 and kit.apse_polygon_distance(x - X1, y, Y_AI, APSE_FACETS) < APSE_APOTHEM / APSE_R * Y_AI + 0.05:
        return True
    if z > CHAPEL_SPRING + CHAPEL_RISE + 0.05 or x < X1 - 2:
        return False
    for i in range(APSE_FACETS):
        deep, deg, (ox, oy, _) = chapel_frame(i)
        a = math.radians(deg)
        u, v = (x - ox) * math.cos(a) + (y - oy) * math.sin(a), -(x - ox) * math.sin(a) + (y - oy) * math.cos(a)
        if abs(v) < CHAPEL_R + 0.05 and (-1.05 < u <= deep or u > deep and
                                         kit.apse_polygon_distance(u - deep, v, CHAPEL_R, 5) < CHAPEL_R * math.cos(math.pi / 10) + 0.05):
            return True
    return False


def _west_front(c, seed):
    """Facade between the towers: central portal (open), two lancets, the rose with its stone
    tracery, a portal surround with a gable, and the nave gable above."""
    length = 2 * NAVE_HALF
    door = Opening(NAVE_HALF - PORTAL_W / 2, PORTAL_W, 0, PORTAL_H - kit.default_rise("pointed", PORTAL_W), "pointed")
    ops = [door]
    for i, d in enumerate((-WEST_WIN_Y, WEST_WIN_Y)):
        w, ht, sill = WEST_WIN
        op = Opening(NAVE_HALF + d - w / 2, w, sill, sill + ht - kit.default_rise("pointed", w), "pointed")
        win, pane = opening_window(f"west-{i}", op, FACADE_T, 90, (X0, -NAVE_HALF, 0.0), "front", glass="stained",
                                   seed=seed, n=ROSE_N)
        seed += 1
        ops.append(op)
        c.windows.append(win)
        c.add(pane, collide=False)
    rose = Opening(NAVE_HALF - ROSE_D / 2, ROSE_D, 0, ROSE_Z, "circle")
    win, pane = opening_window("rose", rose, FACADE_T, 90, (X0, -NAVE_HALF, 0.0), "front", glass="stained",
                               seed=seed, n=ROSE_N)
    seed += 1
    ops.append(rose)
    c.windows.append(win)
    c.add(pane, collide=False)
    m, fps = placed_wall(length, NAVE_WALL_TOP, FACADE_T, ops, STONE, 90, (X0, -NAVE_HALF, 0.0), n=ROSE_N)
    c.add(m, collide=False)
    c.colliders.extend(fps)
    # the wall over the portal head: the door split leaves the gap open at every height, so the west
    # gallery (z 16.6) would open onto the road
    c.colliders.append((-X0, X0, -PORTAL_W / 2, PORTAL_W / 2, NAVE_WALL_TOP, PORTAL_H))
    c.add(_tag(_rose_tracery(ROSE_D, ROSE_Z, 0.0, 0.0, ROSE_TRACERY_DEPTH), "rose-window"), collide=False)
    under = nave_roof_underside(NAVE_HALF) + TUCK
    gable = [(-NAVE_HALF, NAVE_WALL_TOP), (NAVE_HALF, NAVE_WALL_TOP), (NAVE_HALF, under),
             (0.0, NAVE_RIDGE - ROOF_T + TUCK), (-NAVE_HALF, under)]
    c.add(extrude(gable, "x", -X0, X0, STONE), collide=False)
    front = _Half()
    _portal_surround(front, 0.0, PORTAL_W + 2.0, PORTAL_H + 4.0, 0.8, collide_list=c.colliders, door_w=PORTAL_W,
                     door_h=PORTAL_H, orders=PORTAL_ORDERS, finial=0.4, pinnacles=(0.25, 1.1, 1.5))
    for m, _ in front.meshes:
        c.add(m, collide=False)
    c.add(kit.box(-X0, X0, -PORTAL_W / 2, PORTAL_W / 2, -0.3, FLOOR_TOP, "floor_flag"), collide=False)  # threshold
    return seed


def _portal_sculpture(c):
    """Figure sculpture of the main portal (F56 to F58, F61 to F64), from 3D scans of plaster casts (assets/sculpture):
    a lintel across the doorway and a wall filling the arch above it (the tympanum), on it the Last
    Judgement of the Princes' Portal of Bamberg Cathedral and a ring in the point of the arch; and
    against the jambs, on pedestals under canopies, four figures of the Golden Gate of Freiberg
    Cathedral, the Queen of Sheba and Solomon to the north, Bathsheba and Aaron to the south."""
    e = gr.EMBED
    spring = PORTAL_H - kit.default_rise("pointed", PORTAL_W)
    half = PORTAL_W / 2 + e
    x0, x1 = TYMPANUM_X
    proud = TYMPANUM_SCALE * statuary.size("bamberg_last_judgement")[0] - e + 0.05  # under the whole relief
    c.add(_tag(kit.box(x0 - proud, x1, -half, half, LINTEL_Z, LINTEL_Z + LINTEL_H, CARVED), None), collide=False)
    k = half / (PORTAL_W / 2)  # the arch's outline, 5 cm into the reveal all round
    head = [(y * k, spring + z * k) for y, z in kit.arch_curve("pointed", PORTAL_W, n=ROSE_N)]
    zl = LINTEL_Z + LINTEL_H - e
    head = [(-half, zl)] + [p for p in head if p[1] > zl] + [(half, zl)]
    c.add(_tag(extrude(head, "x", x0, x1, STONE), None), collide=False)
    c.add(_tag(statuary.figure("bamberg_last_judgement", SCULPTURE, (x0 + e, 0.0, LINTEL_Z + LINTEL_H - 0.02),
                               scale=TYMPANUM_SCALE), "tympanum"), collide=False)
    c.add(_tag(gr.ring(0.32, 0.45, 0.0, PORTAL_H - 0.9, x0, CARVED, proud=0.1, n=24), None), collide=False)
    c.sculpture.append("bamberg_last_judgement")

    # The jamb figures stand along the splay (the line through the orders' outer corners, from the
    # doorway's corner out to the surround's front), turned to face square off it, two a side on one
    # plinth under one canopy slab. Built in the splay's frame (back on x = 0, front to -x, y along
    # the splay), then turned and moved.
    run, out = 0.8, 1.0  # the splay: how far it comes forward, how far it widens (a side)
    length = math.hypot(run, out)
    turn = math.degrees(math.atan2(run, out))
    k = JAMB_SCALE
    for sgn, names in ((1, JAMB_FIGURES[0]), (-1, JAMB_FIGURES[1])):  # outer first
        sizes = [statuary.size(n) for n in names]
        depth, tall = k * max(d for d, _, _ in sizes), k * max(h for _, _, h in sizes)
        widths = [k * w for _, w, _ in sizes]
        hl = length / 2 - 0.03
        gap = (2 * hl - sum(widths)) / 3
        ys = [sgn * (hl - gap - widths[0] / 2), -sgn * (hl - gap - widths[1] / 2)]
        deg = sgn * turn
        mx, my = -X0 - run / 2, sgn * (PORTAL_W / 2 + out / 2)
        cs, sn = math.cos(math.radians(deg)), math.sin(math.radians(deg))

        def place(m):
            return translate(rotate_z(m, deg), mx, my, 0.0)

        back = 0.26  # behind the splay line: past the orders' inner corners (0.21), into the wall
        zt = JAMB_Z + tall + 0.12
        for m in (kit.box(-depth - 0.08, back, -hl, hl, JAMB_Z - 0.3, JAMB_Z, CARVED),
                  kit.box(-depth + 0.02, back, -hl + 0.08, hl - 0.08, JAMB_Z - 0.48, JAMB_Z - 0.3 + e, CARVED),
                  kit.box(-depth - 0.1, back, -hl, hl, zt, zt + 0.16, CARVED)):
            c.add(_tag(place(m), None), collide=False)
        for name, yl in zip(names, ys):
            at = (mx + cs * 0.02 - sn * yl, my + sn * 0.02 + cs * yl, JAMB_Z - 0.01)
            c.add(_tag(statuary.figure(name, SCULPTURE, at, deg=deg, scale=k), "jamb-statue"), collide=False)
            c.add(_tag(place(translate(kit.spire(0.2, 0.6, CARVED, sides=4), -depth / 2, yl, zt + 0.16 - e)), None),
                  collide=False)
            c.sculpture.append(name)


def _gargoyles(c):
    """Gargoyles (F59, F60): a spout on each west buttress at the level of the nave gutter, and one on
    every flying-buttress pier, throwing the water of the channel on the flyer's back clear of the aisle."""
    for (y0, y1) in BUTTRESS_Y:
        for sgn in (-1, 1):
            c.add(_tag(gr.gargoyle(-X0 - BUTTRESS_STAGES[-1][2], sgn * (y0 + y1) / 2, COURSES[2] + 0.75, CARVED), "gargoyle"),
                  collide=False)
    pw, pd, top, _ = FLYER_PIER
    for x in FLYER_XS:
        m = gr.gargoyle(0.0, 0.0, 0.0, CARVED, length=1.3)
        for sgn, deg in ((1, -90.0), (-1, 90.0)):  # thrown north and south
            g = translate(rotate_z(m, deg), x, sgn * (Y_AO + pd), top - 1.2)
            c.add(_tag(g, "gargoyle"), collide=False)


def _west_relief(c):
    """Relief on the west face (x = -X0) of the facade and the towers, both sides: a base course,
    four buttresses that step back with weathering slopes and end in pinnacles, three string
    courses, a blind arcade between the second and the third, a moulded ring round the rose and
    round each tower rose, hood moulds over the two lancets, and a ring in the nave gable."""
    xf = -X0
    e = gr.EMBED
    (b0, b1), (o0, o1) = BUTTRESS_Y
    side = TOWER_MID - (SIDE_W + 1.0 + 2 * 0.6 + 0.4) / 2, TOWER_MID + (SIDE_W + 1.0 + 2 * 0.6 + 0.4) / 2
    main = (PORTAL_W + 2.0 + 2 * 0.8 + 0.4) / 2
    for sgn in (-1, 1):
        def ys(a, b):
            return (a, b) if sgn > 0 else (-b, -a)
        # base course between the portals and the buttresses, reaching 5 cm into each (not through a
        # buttress: a face running on inside another solid bakes a dark seam where it comes out)
        for a, b in ((main - e, b0 + e), (b1 - e, side[0] + e), (side[1] - e, o0 + e)):
            c.add(gr.plinth(*ys(a, b), xf, CARVED), collide=False)
            c.colliders.append((xf - gr.PLINTH[0], xf, *ys(a, b), gr.PLINTH[1]))  # in front of the wall face
        for y0, y1 in ((b0, b1), (o0, o1)):
            meshes, fp = gr.buttress(*ys(y0, y1), BUTTRESS_STAGES, xf, STONE)
            for m in meshes:
                c.add(m, collide=False)
            c.colliders.append(fp)
            z_cap = BUTTRESS_STAGES[-1][1]
            d = BUTTRESS_STAGES[-1][2]
            yc = sum(ys(y0, y1)) / 2
            c.add(gr.pinnacle(xf - d / 2, yc, z_cap - e, 0.3, 1.8, 2.6, CARVED), collide=False)
        for z in COURSES:
            c.add(gr.string_course(*ys(b1 - e, o0 + e), z, xf, CARVED), collide=False)
        c.add(gr.blind_arcade(*ys(b1 + 0.1, o0 - 0.1), 5, *ARCADE, xf, CARVED), collide=False)
        c.add(gr.ring(*TOWER_ROSE_RING, sgn * TOWER_MID, TOWER_ROSE_Z, xf, CARVED, proud=0.15, n=32), collide=False)
        w, ht, sill = WEST_WIN
        c.add(gr.hood(w, sill + ht - kit.default_rise("pointed", w), sgn * WEST_WIN_Y, xf, CARVED), collide=False)
    for z in COURSES:
        c.add(gr.string_course(-b0 - e, b0 + e, z, xf, CARVED), collide=False)
    c.add(gr.blind_arcade(-b0 + 0.1, b0 - 0.1, 8, *ARCADE, xf, CARVED), collide=False)
    c.add(gr.ring(*ROSE_RING, 0.0, ROSE_Z, xf, CARVED, proud=0.25), collide=False)
    base = nave_roof_underside(NAVE_HALF) + TUCK
    apex = NAVE_RIDGE - ROOF_T + TUCK
    rin = gr.gable_inradius(2 * NAVE_HALF, apex - base)
    c.add(gr.ring(0.55 * rin - 0.25, 0.55 * rin, 0.0, base + rin, xf, CARVED, proud=0.15), collide=False)


def _rose_tracery(diameter, zc, yc, xc, depth):
    """Stone rings and spokes in a rose opening of `diameter` centred at (yc, zc) in a wall across x,
    `depth` deep centred on x = xc where the pane runs through them; the glass pattern leads the same
    lines (glass_pattern.ROSE)."""
    r = diameter / 2
    spec = glass_pattern.ROSE
    n = 2 * ROSE_N  # ring segments on the opening's own vertices (multiples of 7.5 degrees)
    parts = []
    x0, x1 = xc - depth / 2, xc + depth / 2

    def pt(rad, a):
        return (yc + rad * math.cos(a), zc + rad * math.sin(a))

    for f0, f1 in spec["rings"]:
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            quad = [pt(f0 * r, a0), pt(f1 * r, a0), pt(f1 * r, a1), pt(f0 * r, a1)]
            parts.append(extrude(quad, "x", x0, x1, PIER))
    f_in, f_out = spec["rings"][0][1], spec["rings"][-1][0]
    hw = spec["spoke_half"] * r
    for k in range(spec["spokes"]):
        a = math.radians(spec["spoke0_deg"]) + 2 * math.pi * k / spec["spokes"]
        d, p = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        e = 0.005 * diameter  # spokes reach this far into the rings
        quad = [(yc + rad * d[0] + s * hw * p[0], zc + rad * d[1] + s * hw * p[1])
                for rad, s in ((f_in * r - e, -1), (f_out * r + e, -1), (f_out * r + e, 1), (f_in * r - e, 1))]
        parts.append(extrude(quad, "x", x0, x1, PIER))
    return merge(parts, PIER)


def _tower_roses(c, seed):
    """Window records and panes of the two tower roses (their openings are cut in _tower). The record
    lies on the inner face of the wall layer that holds the rose (the back of the embrasure), the pane
    mid-way through that layer. Numbered after the apse, so the other windows keep their glass."""
    depth = TOWER_RECESS[3]
    win, pane = opening_window("tower-n-rose", tower_rose(), FACADE_T - depth, 90, (X0 - depth, TOWER[2], 0.0),
                               "front", glass="stained", seed=seed, n=ROSE_N)
    c.windows += [win, mirror_window(win, "tower-s-rose")]
    c.add(pane, collide=False)
    c.add(mirror_y(pane), collide=False)
    return seed + 1


def _facet(i):
    """(centre, direction along the facet from V[i] to V[i+1], outward normal) of apse facet i."""
    V, normals = _apse_plan()
    (ax, ay), (bx, by) = V[i], V[i + 1]
    length = math.hypot(bx - ax, by - ay)
    return ((ax + bx) / 2, (ay + by) / 2), ((bx - ax) / length, (by - ay) / length), normals[i]


def _against_facet(i, length, depth, along=0.0):
    """(deg, origin) for `place` that sets a row (x 0..length, front y = 0, back y = depth) with its
    back on the inner face of apse facet i, centred `along` metres from the facet centre toward V[i+1]."""
    (cx, cy), _, (nx, ny) = _facet(i)
    deg = math.degrees(math.atan2(-nx, ny))  # local +y onto the outward normal
    a = math.radians(deg)
    ux, uy = math.cos(a), math.sin(a)  # local +x in the church
    tx, ty = _facet(i)[1]
    px, py = cx + along * tx, cy + along * ty
    return deg, (px - length / 2 * ux - depth * nx, py - length / 2 * uy - depth * ny, 0.0)


def wall_benches():
    """(x0, x1) of the stone benches along the north aisle wall (mirrored to the south), one per bay
    between the responds: the first starting BENCH_ARCH_CLEAR east of the aisle's west wall, clear of
    the arch from the tower hall, the last ending at the transept."""
    lines = [XB + k * BAY for k in range(1, BAYS)]
    starts = [XB + BENCH_ARCH_CLEAR] + [x + RESPOND_R for x in lines]
    ends = [x - RESPOND_R for x in lines] + [XT - WALL_T]
    return list(zip(starts, ends))


def _furnish(c):
    """The Gothic inventory of the furnishing plan. Candles go to c.candles, the rood lights and
    the sanctuary lamp (flame-only lights) to c.lamps. Stone furnishings use the `altar` stone, so
    they stay out of interiorAmbient (ruling R24)."""
    c.candles, c.lamps = [], []
    # high altar, table form, freestanding, with a cloth frontal; the Crucifixion retable on its back and
    # two candlesticks flanking it
    ax0, ax1, ay0, ay1, atop = ALTAR
    lift = FOOTPACE_TOP - FLOOR_TOP  # the altar's legs stand 2 cm into the footpace, as on the floor before
    stone, frontal = furnish.altar("table", ax0, ax1, ay0, ay1, atop - lift, frontal=FRONTAL)
    c.add(translate(stone, 0.0, 0.0, lift))
    c.add(translate(frontal, 0.0, 0.0, lift), collide=False)
    _sanctuary_textiles(c)
    for x, y in ALTAR_CANDLES:
        m, p = furnish.placed(furnish.candlestick(ALTAR_CANDLESTICK_H), 0, (x, y, atop))
        c.add(m, collide=False)
        c.candles.append(p)
    c.add(_retable("high", RETABLE_HIGH_TOP, 0.0, atop, (0.5, 0.99)))

    # sedilia against the low wall in apse facet 0 (south of the altar), piscina on facet 1's beside them
    seats, sw, sd, sh = SEDILIA
    deg, origin = _against_facet(0, seats * sw, sd, along=SEDILIA_ALONG)
    c.add(_tag(place(furnish.sedilia(seats, sw, sd, sh), deg, origin), "sedilia"))
    pw, ph, off = PISCINA
    deg, origin = _against_facet(1, pw, 0.25, along=-off)
    c.add(place(furnish.piscina(pw, ph), deg, origin))

    # hanging sanctuary lamp before the altar, its rod up into the vault
    (lx, ly), lz = SANCTUARY_LAMP
    m, p = furnish.placed(furnish.hanging_lamp(lz, vault_intrados(lx, ly) + 0.1), 0, (lx, ly, 0.0))
    c.add(m, collide=False)
    c.lamps.append(p)

    # choir screen with its walkable loft across the nave east of the crossing; local +x runs toward -y,
    # the front (local -y) faces west
    span = 2 * SCREEN_HALF
    origin = (SCREEN_X, SCREEN_HALF, 0.0)
    lower, upper, loft, parapet = furnish.screen(span, SCREEN_DEPTH, SCREEN_DOOR_W, SCREEN_DOOR_SPRING,
                                                 SCREEN_LOFT_Z, SCREEN_PARAPET_H, entry=SCREEN_ENTRY,
                                                 parapet_parts=True)
    for m in lower:
        c.add(_tag(place(m, -90, origin), "choir-screen"))
    c.add(_tag(place(upper, -90, origin), "choir-screen"))
    c.add(place(loft, -90, origin), collide=False)
    for m in parapet:  # one quiz box per piece, so none holds the loft floor
        c.add(_tag(place(m, -90, origin), "choir-screen"), collide=False)
    # Multi-level 3D colliders for the walkable loft (bottom >= 4.8 so players walk freely under it)
    lx0 = SCREEN_X - furnish.LOFT_OVER
    lx1 = SCREEN_X + SCREEN_DEPTH + furnish.LOFT_OVER
    pt = furnish.PARAPET_T
    p_top = SCREEN_LOFT_Z + SCREEN_PARAPET_H
    c.colliders.extend([
        (lx0, lx1, -SCREEN_HALF, SCREEN_HALF, SCREEN_LOFT_Z, SCREEN_LOFT_Z - furnish.LOFT_T),
        (lx0, lx0 + pt, -SCREEN_HALF, SCREEN_HALF - SCREEN_ENTRY[1], p_top, SCREEN_LOFT_Z),
        (lx1 - pt, lx1, -SCREEN_HALF, SCREEN_HALF, p_top, SCREEN_LOFT_Z),
        (lx0, lx1, -SCREEN_HALF, -SCREEN_HALF + 0.2, p_top, SCREEN_LOFT_Z),
        (lx0, lx1, SCREEN_HALF - 0.2, SCREEN_HALF, p_top, SCREEN_LOFT_Z),
    ])
    # Stone stair rising along the north nave edge up to the choir screen loft (with arched underpass)
    stair_m, stair_cols = furnish.loft_stair(LOFT_STAIR_X[0], LOFT_STAIR_X[1], LOFT_STAIR_Y[0], LOFT_STAIR_Y[1],
                                             SCREEN_LOFT_Z)
    c.add(stair_m, collide=False)
    c.colliders.extend(stair_cols)
    # No nave pulpit: none survive from the 12th or 13th century north of the Alps, and early ones were
    # probably light movable wooden structures (research/topics/furnishings.md F166, F167, F186);
    # readings were given from the screen loft.
    foot, pw, pt_ = ROOD_POST
    at = (SCREEN_X + SCREEN_DEPTH / 2, 0.0, SCREEN_LOFT_Z)
    c.add(place(translate(furnish.painted_cross(CROSS, "rood"), 0.0, 0.0, foot), -90, at), collide=False)
    # behind the cross up to its arms, 4 cm into the board, 5 cm into the loft
    post = place(kit.box(-pw / 2, pw / 2, 0.005, pt_, -0.05, foot + 1.9, furnish.WOOD), -90, at)
    c.add(post, collide=False)
    (rx0, ry0, _), (rx1, ry1, rz1) = geom_bounds(post)
    c.colliders.append((rx0, rx1, ry0, ry1, rz1, SCREEN_LOFT_Z))
    xf = SCREEN_X - furnish.LOFT_OVER + furnish.PARAPET_T / 2  # centre line of the front parapet
    cups = []
    for y in ROOD_LAMPS:
        m, p = furnish.placed(furnish.lamp_cup(), 0, (xf, y, SCREEN_LOFT_Z + SCREEN_PARAPET_H))
        cups.append(m)
        c.lamps.append(p)
    c.add(merge(cups, material=furnish.METAL), collide=False)

    # two lay altars against the screen's west face, a painted panel behind each
    x0, x1, y0, y1, top = LAY_ALTAR
    stone, frontal = furnish.altar("block", x0, x1, y0, y1, top, frontal=FRONTAL, against="x1")
    pz0, pz1 = LAY_PANEL
    panel = place(furnish.panel(y1 - y0, pz1 - pz0, FRONTAL), -90, (SCREEN_X - furnish.PANEL_T, y1, pz0))
    for m in (stone, mirror_y(stone)):
        c.add(_tag(m, "side-altar"))
    for m in (frontal, mirror_y(frontal), panel, mirror_y(panel)):
        c.add(m, collide=False)

    # choir stalls: two rows a side facing the axis; the front row with a desk and a low back, the
    # back row with a high back and a flat canopy; every third seat tipped up
    sx0, sx1 = STALLS_X
    length = sx1 - sx0
    front = furnish.stall_row(length, STALLS_SEATS, STALLS_ROW, back_h=FRONT_BACK_H, desk=True,
                              tipped=TIPPED_FRONT)
    back = furnish.stall_row(length, STALLS_SEATS, STALLS_ROW, back_h=BACK_BACK_H, canopy=CANOPY,
                             tipped=TIPPED_BACK)
    for row, y in ((front, STALLS_Y), (back, STALLS_Y + STALLS_ROW)):
        c.add(_tag(place(row, 0, (sx0, y, 0.0)), "choir-stalls"))
        c.add(_tag(place(row, 180, (sx1, -y, 0.0)), "choir-stalls"))
    _dorsals(c)
    _pier_statues(c)

    # side altars against the transept arms' east walls: the Mercy Seat retable on the north one, Margarito
    # d'Arezzo's panel on the south one (a painting is never mirrored)
    x0, x1, y0, y1, top = SIDE_ALTAR
    (side,) = furnish.altar("block", x0, x1, y0, y1, top, against="x1")
    for m in (side, mirror_y(side)):
        c.add(_tag(m, "side-altar"))
    c.add(_retable("side_n", ((0.0, 0.0), (1.0, 0.0)), (y0 + y1) / 2, top, (0.02, 0.5)))
    c.add(_retable("side_s", ((0.0, 0.0), (1.0, 0.0)), -(y0 + y1) / 2, top, (0.01, 0.5)))
    for x, y in SIDE_CANDLES:  # candle lights on both side altars (the north aisle lies in shade)
        for s in (1, -1):
            m, p = furnish.placed(furnish.candlestick(ALTAR_CANDLESTICK_H), 0, (x, s * y, top))
            c.add(m, collide=False)
            c.candles.append(p)

    # fixed stone benches on a step along the aisle walls (F156), between the responds
    yb = Y_AI - furnish.wall_bench_depth()
    for x0, x1 in wall_benches():
        m = place(furnish.wall_bench(x1 - x0), 0, (x0, yb, 0.0))
        c.add(m)
        c.add(mirror_y(m))

    # pedestal font with a wooden lid in the tower bay, south of the axis
    (fx, fy), fr, fh = FONT
    stone, lid = furnish.font("pedestal", fr, fh)
    c.add(place(stone, 0, (fx, fy, 0.0)))
    c.add(place(lid, 0, (fx, fy, 0.0)), collide=False)

    # a few loose benches (along y, facing east) and stools in the nave in front of the screen
    for (bx, by), bl in BENCHES:
        c.add(_tag(place(furnish.bench(bl), 90, (bx + 0.3, by, 0.0)), "loose-seating"))
    for x, y in STOOLS:
        c.add(translate(furnish.stool(), x, y, 0.0))


def _upper_levels(c):
    """Outer tower walls, north stair turret (square-spiral stone stair from the north tower hall
    up to the 16.6 m triforium and 36.0 m belfry), triforium bridge, and 3D multi-level colliders."""
    tx0, tx1, ty0, ty1 = TOWER
    hx0, hx1, hy0, hy1 = HALL
    bh = TOWER_TOP - TOWER_SOLID
    tx_len = tx1 - tx0

    def paired_belfry(length):
        w = 1.8
        return [Opening(length / 2 + d - w / 2, w, 1.5, 10.5 - kit.default_rise("pointed", w), "pointed")
                for d in (-1.5, 1.5)]

    # South tower outer wall, south belfry outer wall, aisle roofs, and south triforium west closure
    c.add(kit.box(X0, tx1, -ty1, -hy1, 0.0, TOWER_SOLID - 0.4, STONE))
    sb, _ = placed_wall(tx_len, bh, BELFRY_T, paired_belfry(tx_len), STONE, 0, (tx0, ty1 - BELFRY_T, TOWER_SOLID))
    c.add(mirror_y(sb), collide=False)
    c.add(kit.box(XB, XB + 1.6, -(TRIFORIUM_BACK + 0.4), -TRIFORIUM_BACK, TRIFORIUM[0], TRIFORIUM_CEIL, STONE),
          collide=False)
    # Close only the outer strip (-8.95..-8.25) at x = XB so the south triforium opens cleanly into the tower-bay passage
    c.add(kit.box(XB, XB + 0.35, -TRIFORIUM_BACK, -(hy0 - 0.25), TRIFORIUM[0], TRIFORIUM_CEIL, STONE),
          collide=False)
    c.colliders.append((XB, XB + 0.35, -TRIFORIUM_BACK, -(hy0 - 0.25), TRIFORIUM_CEIL, TRIFORIUM[0]))
    # Aisle lean-to roofs: south spans full aisle; north starts cleanly east of the triforium bridge
    ya, yb = Y_NW - 0.2, Y_AO + OVERHANG
    sec = [(ya, aisle_roof_top(ya)), (yb, aisle_roof_top(yb)), (yb, aisle_roof_underside(yb)),
           (ya, aisle_roof_underside(ya))]
    c.add(mirror_y(extrude(sec, "x", XB - 0.2, XT - 0.5, LEAD)), collide=False)
    c.add(extrude(sec, "x", XB + 1.6, XT - 0.5, LEAD), collide=False)
    choir = extrude(sec, "x", XC + 0.5, X1, LEAD)
    c.add(choir, collide=False)
    c.add(mirror_y(choir), collide=False)
    # Stone closure under the north bridge & gable end of the north aisle roof at x = XB + 1.6
    c.add(kit.box(XB, XB + 1.6, TRIFORIUM_BACK, Y_AO, AISLE_WALL_TOP, TRIFORIUM[0] - 0.3, STONE), collide=False)
    roof_end = [(TRIFORIUM_BACK + 0.4, AISLE_WALL_TOP), (Y_AO, AISLE_WALL_TOP),
                (TRIFORIUM_BACK + 0.4, aisle_roof_underside(TRIFORIUM_BACK + 0.4))]
    c.add(extrude(roof_end, "x", XB + 1.6, XB + 1.9, STONE), collide=False)

    # --- 2. North tower outer wall (with ground turret doorway) & north belfry wall (with belfry doorway) ---
    dx0, dx1 = TURRET_DOOR_X
    g_door = Opening(dx0 - X0, dx1 - dx0, 0.0, 2.2, "pointed")
    nw, nw_fps = placed_wall(tx1 - X0, TOWER_SOLID - 0.4, TOWER_WALL, [g_door], STONE, 0, (X0, hy1, 0.0))
    c.add(nw, collide=False)
    c.colliders.extend((*fp, TOWER_SOLID) for fp in nw_fps)
    c.add(kit.box(dx0, dx1, hy1, ty1 + TURRET_WALL, -0.3, FLOOR_TOP, "floor_flag"), collide=False)

    bx0, bx1 = BELFRY_DOOR_X
    b_door = Opening(bx0 - tx0, bx1 - bx0, 0.0, 2.0, "pointed")
    nb, _ = placed_wall(tx_len, bh, BELFRY_T, paired_belfry(tx_len) + [b_door], STONE, 0,
                        (tx0, ty1 - BELFRY_T, TOWER_SOLID))
    c.add(nb, collide=False)

    # --- 3. North stair turret (4.8 x 4.8 m outer, 3.6 x 3.6 m inner, central 1.2 x 1.2 m newel) ---
    # Gameplay simplification: 13th-century tower stairs were usually narrow spiral (vis) stairs; square
    # flights round a square newel give box colliders and an easy climb (docs/superpowers/backlog.md).
    rx0, rx1, ry0, ry1 = TURRET
    tw = TURRET_WALL
    ix0, ix1, iy0, iy1 = rx0 + tw, rx1 - tw, ry0 + tw, ry1 - tw  # 4.6..8.2, 17.6..21.2
    nx0, nx1, ny0, ny1 = ix0 + 1.2, ix1 - 1.2, iy0 + 1.2, iy1 - 1.2  # 5.8..7.0, 18.8..20.0
    t_len = rx1 - rx0
    t_in = iy1 - iy0

    # South turret wall (against north tower): ground doorway + belfry doorway at z = 36.0
    s_ops = [
        Opening(dx0 - rx0, dx1 - dx0, 0.0, 2.2, "pointed"),
        # sill 2 cm above the tower's crown slab, which reaches 15 cm into this wall (coplanar faces bake black)
        Opening(bx0 - rx0, bx1 - bx0, TOWER_SOLID + 0.02, TOWER_SOLID + 2.0, "pointed"),
    ]
    sw, _ = placed_wall(t_len, TURRET_TOP, tw, s_ops, STONE, 0, (rx0, ry0, 0.0))
    c.add(sw, collide=False)

    # North turret wall: historically splayed rectangular arrow-slit windows every turn (narrow outside, wide inside)
    n_ops = [Opening(t_len / 2 - 0.18, 0.36, z, z + 1.10, "rect", splay=0.32) for z in range(3, 36, 4)]
    ntw, _ = placed_wall(t_len, TURRET_TOP, tw, n_ops, STONE, 0, (rx0, iy1, 0.0))
    c.add(ntw, collide=False)

    # West turret wall: splayed rectangular arrow-slit windows every turn
    w_ops = [Opening(t_in / 2 - 0.18, 0.36, z, z + 1.10, "rect", splay=0.32) for z in range(5, 34, 4)]
    ww, _ = placed_wall(t_in, TURRET_TOP, tw, w_ops, STONE, 90, (ix0, iy0, 0.0))
    c.add(ww, collide=False)

    # East turret wall (placed with deg=-90 from (ix1, iy1) so local y=0 is inside for inward splay):
    # triforium doorway at z = 16.0 (y = 17.7..18.8 -> u = 2.40..3.50) + splayed arrow-slit windows
    e_ops = [Opening(iy1 - 18.8, 1.10, 16.0, 18.0, "pointed")]
    e_ops += [Opening(t_in / 2 - 0.18, 0.36, z, z + 1.10, "rect", splay=0.32) for z in (3, 7, 11, 21, 25, 29, 33)]
    ew, _ = placed_wall(t_in, TURRET_TOP, tw, e_ops, STONE, -90, (ix1, iy1, 0.0))
    c.add(ew, collide=False)

    # Turret floor, central newel pier, ceiling and Gothic pyramidal spire
    c.add(kit.box(ix0, ix1, iy0, iy1, -0.3, FLOOR_TOP, "floor_flag"), collide=False)
    c.add(kit.box(nx0, nx1, ny0, ny1, 0.0, TURRET_TOP, PIER))  # solid central newel pier
    c.add(kit.box(rx0, rx1, ry0, ry1, TURRET_TOP, TURRET_TOP + 0.35, STONE), collide=False)
    tspire = translate(kit.spire(t_len / 2 + 0.15, TURRET_SPIRE - (TURRET_TOP + 0.35), CARVED, sides=4),
                       (rx0 + rx1) / 2, (ry0 + ry1) / 2, TURRET_TOP + 0.35)
    c.add(tspire, collide=False)

    # Turret outer wall 3D colliders
    c.colliders.extend([
        (rx0, rx1, iy1, ry1),  # north wall
        (rx0, ix0, ry0, ry1),  # west wall
        # south wall at ground beside doorway, above ground doorway up to belfry, and beside belfry doorway
        (rx0, dx0, ry0, iy0, 3.2),
        (dx1, rx1, ry0, iy0, 3.2),
        (rx0, rx1, ry0, iy0, TOWER_SOLID, 3.2),
        (rx0, bx0, ry0, iy0, TURRET_TOP, TOWER_SOLID),
        (bx1, rx1, ry0, iy0, TURRET_TOP, TOWER_SOLID),
        # east wall split vertically around the triforium doorway (z = 16.0..19.0, y = 17.7..18.8)
        (ix1, rx1, ry0, ry1, 16.0),
        (ix1, rx1, 18.8, ry1, 19.0, 16.0),
        (ix1, rx1, ry0, 17.7, 19.0, 16.0),
        (ix1, rx1, ry0, ry1, TURRET_TOP, 19.0),
    ])

    # 9 turns of 4-flight square-spiral stone stairs (4.0 m per turn -> 0.0 to 36.0 m)
    slab_t = 0.26
    stair_parts = []
    for turn in range(9):
        z0 = turn * 4.0
        # SE corner landing (turn 0 sits on ground floor)
        if turn > 0:
            stair_parts.append(kit.box(nx1, ix1, iy0, ny0, z0 - slab_t, z0, STONE))
            c.colliders.append((nx1, ix1, iy0, ny0, z0, z0 - slab_t))
        # Flight 0 (East, going North): x in nx1..ix1, y in ny0..ny1, z0 -> z0 + 1.0
        for k in range(5):
            top = z0 + (k + 1) * 0.20
            bot = 0.0 if (turn == 0 and k == 0) else top - slab_t
            sy0 = ny0 + k * 0.24
            stair_parts.append(kit.box(nx1 - gr.EMBED, ix1, sy0, sy0 + 0.24, bot, top, STONE))  # into the newel
            c.colliders.append((nx1, ix1, sy0, sy0 + 0.24, top) if bot == 0.0 else (nx1, ix1, sy0, sy0 + 0.24, top, bot))
        # NE corner landing (z0 + 1.0)
        z1 = z0 + 1.0
        stair_parts.append(kit.box(nx1, ix1, ny1, iy1, z1 - slab_t, z1, STONE))
        c.colliders.append((nx1, ix1, ny1, iy1, z1, z1 - slab_t))
        # Flight 1 (North, going West): x in nx0..nx1, y in ny1..iy1, z1 -> z0 + 2.0
        for k in range(5):
            top = z1 + (k + 1) * 0.20
            bot = top - slab_t
            sx1 = nx1 - k * 0.24
            stair_parts.append(kit.box(sx1 - 0.24, sx1, ny1 - gr.EMBED, iy1, bot, top, STONE))
            c.colliders.append((sx1 - 0.24, sx1, ny1, iy1, top, bot))
        # NW corner landing (z0 + 2.0)
        z2 = z0 + 2.0
        stair_parts.append(kit.box(ix0, nx0, ny1, iy1, z2 - slab_t, z2, STONE))
        c.colliders.append((ix0, nx0, ny1, iy1, z2, z2 - slab_t))
        # Flight 2 (West, going South): x in ix0..nx0, y in ny0..ny1, z2 -> z0 + 3.0
        for k in range(5):
            top = z2 + (k + 1) * 0.20
            bot = top - slab_t
            sy1 = ny1 - k * 0.24
            stair_parts.append(kit.box(ix0, nx0 + gr.EMBED, sy1 - 0.24, sy1, bot, top, STONE))
            c.colliders.append((ix0, nx0, sy1 - 0.24, sy1, top, bot))
        # SW corner landing (z0 + 3.0)
        z3 = z0 + 3.0
        stair_parts.append(kit.box(ix0, nx0, iy0, ny0, z3 - slab_t, z3, STONE))
        c.colliders.append((ix0, nx0, iy0, ny0, z3, z3 - slab_t))
        # Flight 3 (South, going East): x in nx0..nx1, y in iy0..ny0, z3 -> z0 + 4.0
        for k in range(5):
            top = z3 + (k + 1) * 0.20
            bot = top - slab_t
            sx0 = nx0 + k * 0.24
            stair_parts.append(kit.box(sx0, sx0 + 0.24, iy0, ny0 + gr.EMBED, bot, top, STONE))
            c.colliders.append((sx0, sx0 + 0.24, iy0, ny0, top, bot))
    # Final SE landing at z = 36.0 (TOWER_SOLID), opening straight south into the north belfry, with a
    # parapet on its north edge over the stairwell (flight 0 of the last turn, 3 m below)
    stair_parts.append(kit.box(nx1, ix1, iy0, ny0, TOWER_SOLID - slab_t, TOWER_SOLID, STONE))
    c.colliders.append((nx1, ix1, iy0, ny0, TOWER_SOLID, TOWER_SOLID - slab_t))
    rail_y = (ny0 - 0.2, ny0)
    stair_parts.append(kit.box(nx1, ix1 + gr.EMBED, *rail_y, TOWER_SOLID - gr.EMBED, TOWER_SOLID + 1.1, STONE))
    c.colliders.append((nx1, ix1, *rail_y, TOWER_SOLID + 1.1, TOWER_SOLID))
    c.add(merge(stair_parts, material=STONE), collide=False)

    # --- 4. Triforium bridge (z = 16.0 -> 16.6) & walkable north triforium colliders ---
    tz = TRIFORIUM[0]  # 16.6
    # Threshold + 3 stone steps rising from turret east doorway (16.0) to bridge landing (16.6)
    # The threshold is the doorway's own sill in the turret's east wall (z = 16.0): a slab here lay
    # inside that wall with its top on the sill (coplanar faces: black and flickering, 2026-12-13).
    c.colliders.append((ix1, rx1, 17.6, 18.85, 16.0, 16.0 - 0.26))
    # The bridge north of the aisle stands on a buttress from the ground (top under the threshold),
    # set into the tower, the turret and the aisle wall; the bridge slabs overhang it 0.3 m east.
    e = gr.EMBED
    pier_top = 16.0 - 0.26
    c.add(kit.box(rx1 - e, XB + 1.3, Y_AO - e, 19.07, 0.0, pier_top, STONE))
    for k in range(3):
        sx0 = rx1 + k * 0.26
        top = 16.2 + k * 0.20
        c.add(kit.box(sx0, sx0 + 0.26, 17.6, 18.85, pier_top, top, STONE), collide=False)
        c.colliders.append((sx0, sx0 + 0.26, 17.6, 18.85, top, top - 0.26))
    sx_end = rx1 + 3 * 0.26  # 9.58: steps finish cleanly before the 16.6 landing
    # Parapeted stone bridge along east face of north tower (x = 9.0..10.6, y = 8.95..18.85, z = 16.6)
    bx_in, bx_out = XB, XB + 1.6  # 9.0..10.6 (1.4 m clear inside the 0.2 m east parapet)
    c.add(kit.box(sx_end, bx_out, 17.6, 18.85, pier_top, tz, STONE), collide=False)
    c.add(kit.box(bx_in - e, bx_out, TRIFORIUM_BACK, Y_AO, tz - 0.3, tz, STONE), collide=False)  # on the closure
    c.add(kit.box(rx1 - e, bx_out, Y_AO, 17.6, pier_top, tz, STONE), collide=False)  # on the buttress
    c.add(kit.box(bx_out - 0.22, bx_out, TRIFORIUM_BACK, 18.85, tz, tz + 1.15, STONE), collide=False)  # east parapet
    c.add(kit.box(rx1, bx_out, 18.85, 19.07, pier_top, tz + 1.15, STONE), collide=False)  # north end parapet
    c.add(kit.box(rx1, bx_in, 17.38, 17.6, tz, tz + 1.15, STONE), collide=False)  # south step cheek
    c.colliders.extend([
        (sx_end, bx_out, 17.6, 18.85, tz, tz - 0.3),
        (bx_in, bx_out, TRIFORIUM_BACK, 17.6, tz, tz - 0.3),
        (bx_out - 0.22, bx_out, TRIFORIUM_BACK, 18.85, tz + 1.15, tz),
        (rx1, bx_out, 18.85, 19.07, tz + 1.15, 16.0),
        (rx1, bx_in, 17.38, 17.6, tz + 1.15, 16.0),
        (bx_in - 0.2, bx_in, TRIFORIUM_BACK, 17.6, tz + 2.5, tz),  # tower east face along bridge
    ])
    # Walkable north & south triforium 3D colliders (the nave's: x = 9.0..54.0, |y| = 7.45..8.95, z = 16.6)
    y_in = NAVE_HALF + TRIFORIUM_DEPTH
    for sgn in (1, -1):
        ya, yb = sorted((sgn * y_in, sgn * TRIFORIUM_BACK))
        pa, pb = sorted((sgn * NAVE_HALF, sgn * y_in))
        ba, bb = sorted((sgn * TRIFORIUM_BACK, sgn * (TRIFORIUM_BACK + 0.4)))
        c.colliders.extend([
            (XB, XT, ya, yb, tz, tz - 0.3),
            (XB, XT, pa, pb, TRIFORIUM[1], tz),  # arcade parapet overlooking nave
            (XB + 1.6 if sgn > 0 else XB, XT, ba, bb, TRIFORIUM_CEIL, tz),  # outer back wall
            (XT - 0.35, XT, ya, yb, TRIFORIUM_CEIL, tz),  # east end wall
        ])
    # West rose gallery (x = 1.0..2.35, y = -7.0..+7.0, z = 16.6) + north/south tower-bay passages
    # connecting the north and south triforia directly beneath the great west rose window.
    wg_x1 = X0 + 1.35  # 2.35 m (1.13 m clear walkway inside the 0.22 m east parapet)
    c.add(kit.box(X0 - 0.05, wg_x1, -NAVE_HALF, NAVE_HALF, tz - 0.35, tz, STONE), collide=False)
    c.add(kit.box(wg_x1 - 0.22, wg_x1, -NAVE_HALF + 0.22, NAVE_HALF - 0.22, tz, tz + 1.05, CARVED), collide=False)
    c.colliders.extend([
        (X0, wg_x1, -NAVE_HALF, NAVE_HALF, tz, tz - 0.35),
        (wg_x1 - 0.22, wg_x1, -NAVE_HALF + 0.22, NAVE_HALF - 0.22, tz + 1.05, tz),
    ])
    for sgn in (1, -1):
        # Tower-bay nave-side gallery floor & parapet (x = 1.0..9.0, |y| = 6.75..8.25, z = 16.6)
        fa, fb = sorted((sgn * (NAVE_HALF - 0.25), sgn * (hy0 - 0.25)))
        pa, pb = sorted((sgn * (NAVE_HALF - 0.25), sgn * NAVE_HALF))
        c.add(kit.box(wg_x1 - 0.22, XB + 0.05, pa, pb, tz - 0.36, tz + 1.04, CARVED), collide=False)
        c.colliders.extend([
            (X0, XB, fa, fb, tz, tz - 0.35),
            (wg_x1 - 0.22, XB, pa, pb, tz + 1.05, tz),  # parapet along tower-bay nave face
            (XB - 0.3, XB, sorted((sgn * (hy0 - 0.25), sgn * TRIFORIUM_BACK))[0],
             sorted((sgn * (hy0 - 0.25), sgn * TRIFORIUM_BACK))[1], TRIFORIUM_CEIL, tz),
        ])

    # --- 5. Walkable north tower belfry colliders (z = 36.0, x = 0.0..8.0, y = 8.0..16.0) ---
    c.colliders.extend([
        (tx0 + BELFRY_T, tx1 - BELFRY_T, ty0 + BELFRY_T, ty1 - BELFRY_T, TOWER_SOLID, TOWER_SOLID - 0.4),
        (bx0, bx1, ty1 - BELFRY_T, iy0, TOWER_SOLID, TOWER_SOLID - 0.4),  # belfry doorway threshold
        (tx0, tx0 + BELFRY_T, ty0, ty1, TOWER_TOP, TOWER_SOLID),
        (tx1 - BELFRY_T, tx1, ty0, ty1, TOWER_TOP, TOWER_SOLID),
        (tx0, tx1, ty0, ty0 + BELFRY_T, TOWER_TOP, TOWER_SOLID),
        (tx0, bx0, ty1 - BELFRY_T, ty1, TOWER_TOP, TOWER_SOLID),
        (bx1, tx1, ty1 - BELFRY_T, ty1, TOWER_TOP, TOWER_SOLID),
    ])


def _rosette(c, x, y, z, r):
    """Gilt leaves under a boss (Chartres, F20): eight pointed leaves round a bud, below z."""
    parts = [kit.lathe([(0.0, z - 0.14), (0.10 * r / 0.42, z - 0.10), (0.16 * r / 0.42, z - 0.02), (0.12 * r / 0.42, z + 0.03), (0.0, z + 0.03)], 8,
                       furnish.METAL, center=(x, y))]
    for k in range(8):
        a = 2 * math.pi * k / 8
        d, t = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        b = kit.Builder()
        ring = [(0.2 * r, 0.0), (0.6 * r, 0.24 * r), (1.02 * r, 0.0), (0.6 * r, -0.24 * r)]
        base = [(x + u * d[0] + v * t[0], y + u * d[1] + v * t[1], z + 0.02) for u, v in ring]
        tip = (x + 0.6 * r * d[0], y + 0.6 * r * d[1], z - 0.07)
        b.face(base)
        for i in range(4):
            b.face((base[(i + 1) % 4], base[i], tip))
        parts.append(_fix_orientation(b, furnish.METAL))
    c.add(merge(parts, furnish.METAL), collide=False)


def _boss(c, x, y, crown, r):
    """A boss where a bay's diagonal ribs cross (crown: the web's height there), with gilt leaves (F20)."""
    z = crown - RIB[1] - 0.06
    c.add(_tag(kit.lathe([(0, z), (r, z), (r * 1.06, z + 0.08), (r * 1.06, crown + 0.1), (0, crown + 0.1)], 12, PIER, center=(x, y)), "rib-vault"), collide=False)
    _rosette(c, x, y, z, r)


def _painted(c):
    """repaint()'s pick for the inside of the church."""
    boxes = [tuple(a - 0.05 for a in lo) + tuple(b + 0.05 for b in hi) for lo, hi in c.interiors]
    piers = [(XB + k * BAY, s * SUPPORT_Y) for k in range(BAYS + 1) for s in (1, -1)] + [(XC + k * BAY, s * SUPPORT_Y) for k in range(CHOIR_N + 1) for s in (1, -1)]
    core = PIER_CORE * math.cos(math.pi / 16)

    def inside(p):
        if X1 - 0.05 < p[0] and abs(p[1]) < NAVE_HALF and p[2] < VAULT_CROWN + 0.05 and apse_distance(p[0], p[1]) < APSE_APOTHEM + 0.05:
            return True
        if p[0] > XC and east_end_inside(p):
            return True
        return any(b[0] <= p[0] <= b[3] and b[1] <= p[1] <= b[4] and b[2] <= p[2] <= b[5] for b in boxes)

    def pick(m, p, n):
        if m.material not in (STONE, PIER):
            return None
        if m.tag == "rib-vault":
            return WHITE if m.material == PIER else COAT_WEB if n[2] < 0.02 else None
        if m.tag != "compound-pier" and not inside(p):
            return None
        if m.material == PIER:
            if m.tag == "compound-pier":
                x, y = min(piers, key=lambda q: math.dist(q, p[:2]))
                d = math.hypot(p[0] - x, p[1] - y)
                if abs(d - core) < 0.012 and (n[0] * (p[0] - x) + n[1] * (p[1] - y)) / d > 0.99:
                    return COAT
            return WHITE
        if NAVE_HALF - 0.16 < abs(p[1]) < NAVE_HALF - 0.01 and any(z - 0.21 < p[2] < z + 0.01 for z in TRIFORIUM):
            return WHITE  # the string courses
        return COAT
    return pick


def compose():
    """The church with closed meshes (before uvs)."""
    c = Church(id="gothic", era=4)
    c.door = (0.0, 0.0, PORTAL_W)
    c.side_doors = [(0.0, y, SIDE_W, (1.0, 0.0)) for y in (TOWER_MID, -TOWER_MID)]  # into the tower halls
    c.panel = PANEL
    c.artwork = {SCULPTURE: SCULPTURE_STONE, AP.MATERIAL: AP.IMAGE, CROSS.MATERIAL: CROSS.IMAGE}
    half = _north_half()
    _mirror_into(c, half)
    seed = len(half.windows)

    # high vaults: tower bay, nave and choir, ribbed
    aisle_bays = [XB + i * BAY for i in range(BAYS)] + [XC + i * BAY for i in range(CHOIR_N)]
    bays = [(X0, XB - X0)] + [(x, BAY) for x in aisle_bays]
    for x0, length in bays:
        for m in kit.cross_vault(2 * NAVE_HALF, length, VAULT_RISE, "pointed", STONE, n=VAULT_N, rib=(*RIB, PIER)):
            c.add(_tag(translate(m, x0, 0, VAULT_SPRING), "rib-vault"))
        _boss(c, x0 + length / 2, 0.0, VAULT_CROWN, 0.42)
    _crossing(c)
    for x in aisle_bays:
        for s in (1, -1):
            _boss(c, x + BAY / 2, s * AISLE_MID, AISLE_CROWN, 0.32)
    c.add(kit.gable_roof(-X0 + OVERHANG, X1 - OVERHANG, -Y_NW, Y_NW, NAVE_EAVE, NAVE_RIDGE, OVERHANG, LEAD,
                         thickness=ROOF_T), collide=False)

    seed = _west_front(c, seed)
    _west_relief(c)
    _portal_sculpture(c)
    _gargoyles(c)
    c.add(kit.box(X0, XB, -NAVE_HALF, NAVE_HALF, -0.3, FLOOR_TOP, "floor_flag"), collide=False)
    c.add(kit.box(XB, X1, -Y_AI, Y_AI, -0.3, FLOOR_TOP, "floor_flag"), collide=False)
    seed = _apse(c, seed)
    seed = _tower_roses(c, seed)
    _furnish(c)
    _upper_levels(c)

    c.interiors = [
        ((X0, -NAVE_HALF, 0.0), (X1, NAVE_HALF, VAULT_CROWN)),  # nave and tower bay up to the crown
        ((XB, -Y_AI, 0.0), (X1, Y_AI, AISLE_CROWN)),  # nave and aisles up to the aisle crowns
        ((XT, -ARM_END, 0.0), (XC, ARM_END, VAULT_CROWN)),  # crossing and transept arms
        *_apse_boxes(),
        *_slab_boxes(_ring(Y_AI), 4, AISLE_CROWN),  # the walkway round the apse
        *(b for i in range(APSE_FACETS) for b in _slab_boxes(chapel_plan(i), 3, CHAPEL_SPRING + CHAPEL_RISE)),  # chapels
        *hall_boxes(),  # the tower halls behind the side portals, north and south
        *[((x0, -y1, z0), (x1, -y0, z1)) for (x0, y0, z0), (x1, y1, z1) in hall_boxes()],
        # North stair turret, walkable north triforium, and belfry ceiling strip (above eye height
        # so the belfry keeps daylight exposure while its ceiling is visible to the hidden-face test)
        ((TURRET[0] + TURRET_WALL, TURRET[2] + TURRET_WALL, 0.0),
         (TURRET[1] - TURRET_WALL, TURRET[3] - TURRET_WALL, TURRET_TOP)),
        ((XB, NAVE_HALF + TRIFORIUM_DEPTH, TRIFORIUM[0]), (XT, TRIFORIUM_BACK, TRIFORIUM_CEIL)),
        ((XB, -TRIFORIUM_BACK, TRIFORIUM[0]), (XT, -(NAVE_HALF + TRIFORIUM_DEPTH), TRIFORIUM_CEIL)),
        ((XC, NAVE_HALF + TRIFORIUM_DEPTH, TRIFORIUM[0]), (X1, TRIFORIUM_BACK, TRIFORIUM_CEIL)),
        ((XC, -TRIFORIUM_BACK, TRIFORIUM[0]), (X1, -(NAVE_HALF + TRIFORIUM_DEPTH), TRIFORIUM_CEIL)),
        # the passages in the tower bay that join the triforia to the west gallery (north, south):
        # without them the eye there counted as out of doors (exposure, 2026-12-13)
        ((X0, NAVE_HALF, TRIFORIUM[0]), (XB, HALL[2] - 0.25, TRIFORIUM_CEIL)),
        ((X0, -(HALL[2] - 0.25), TRIFORIUM[0]), (XB, -NAVE_HALF, TRIFORIUM_CEIL)),
        # the doorway from the north tower hall through the tower and turret walls into the stair
        ((TURRET_DOOR_X[0], HALL[3], 0.0), (TURRET_DOOR_X[1], TURRET[2] + TURRET_WALL, 2.2)),
        ((TOWER[0] + BELFRY_T, TOWER[2] + BELFRY_T, TOWER_TOP - 2.0),
         (TOWER[1] - BELFRY_T, TOWER[3] - BELFRY_T, TOWER_TOP - 0.45)),
    ]
    c.light_zone, c.light_density = light_zone, {"": 30.0, "east": 30.0}
    return c


def light_zone(p, n):
    """Two lightmaps a material instead of one, so the long church keeps its sharpness (Church.light_zone)."""
    return "east" if p[0] > XT - WALL_T else ""


# night: lanterns on the facade between the central portal and the buttresses (wall face x, y off
# the axis, flame height)
NIGHT_LANTERNS = ((-X0, 5.0, 3.0),)


def build():
    c = compose()
    c.night_lanterns(*NIGHT_LANTERNS)
    c.meshes = [m if m.material in (AP.MATERIAL, CROSS.MATERIAL) else box_uv(m, 2.0) for m in c.meshes]
    c.meshes = repaint(c.meshes, _painted(c))
    for m in c.meshes:  # a pier keeps one label: its white shafts, plinth and capital span its whole box
        if m.tag == "compound-pier" and m.material == COAT:
            m.tag = None
    return c
