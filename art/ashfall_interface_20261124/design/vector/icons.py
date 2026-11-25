"""Ashfall line-icon set, drawn on a 24 x 24 grid.

Rules: 2 units of clear margin (stroke centre lines stay inside 2.75..21.25),
stroke 1.5, square caps, mitre joins, half-unit geometry where the shape allows,
strokes only except the solids named in the brief.
Run build_icons.py to write icons.json.
"""
from kit import (S, F, pl, poly, circle, arc, arc_arrow, crect, rot_rect, crescent,
                 ngon, polar, fit, stroke_poly, inset_convex, wrench_head)

C = (12, 12)
DIAMOND = [(12, 3.25), (20.75, 12), (12, 20.75), (3.25, 12)]   # mitre tips land on the margin
ICONS = {}
GROUPS = {}


def icon(group):
    def deco(fn):
        name = fn.__name__.rstrip("_").replace("__", "-").replace("_", "-")
        ICONS[name] = fn()
        GROUPS.setdefault(group, []).append(name)
        return fn
    return deco


# ---------------------------------------------------------------- apps
@icon("apps")
def inventory():
    # isometric crate, top open, the two back flaps splayed up and out
    return [S(poly((5, 11), (12, 14.5), (19, 11), (19, 17), (12, 20.5), (5, 17))),
            S(pl((12, 14.5), (12, 20.5))),
            S(poly((5, 11), (12, 7.5), (10, 3.5), (3, 7))),
            S(poly((12, 7.5), (19, 11), (21, 7), (14, 3.5)))]


INV_FACES = [[(5, 11), (12, 14.5), (12, 20.5), (5, 17)],
             [(12, 14.5), (19, 11), (19, 17), (12, 20.5)],
             [(5, 11), (12, 7.5), (10, 3.5), (3, 7)],
             [(12, 7.5), (19, 11), (21, 7), (14, 3.5)]]


@icon("apps")
def inventory_solid():
    # the active tab's crate (concept 1): the same four faces, filled, split by narrow gaps
    return [F(poly(*inset_convex(f, 0.55))) for f in INV_FACES]


@icon("apps")
def equipment():
    # chamfered badge (concept 1 tab), not a pointed shield: the shield meter and pin keep the point
    return [S(poly((8, 3.5), (16, 3.5), (18.5, 6), (18.5, 16.5), (14.5, 20.5), (9.5, 20.5),
                   (5.5, 16.5), (5.5, 6))),
            F(poly((12, 9), (14.5, 11.5), (12, 14), (9.5, 11.5)))]


@icon("apps")
def implants():
    # the implant motif shared with the implant category: diamond, core node, links
    return [S(poly(*DIAMOND)),
            S(circle(12, 12, 2.25)),
            F(circle(12, 12, 0.75)),
            S(pl((12, 6.5), (12, 9.75))),
            S(pl((12, 14.25), (12, 17.5)))]


@icon("apps")
def stats():
    return [S(pl((4, 3.5), (4, 20), (20.5, 20))),
            S(pl((8.5, 17), (8.5, 13))),
            S(pl((12.5, 17), (12.5, 6.5))),
            S(pl((16.5, 17), (16.5, 10)))]


@icon("apps")
def craft():
    # symmetric X as in the concept tab: both handles low, wrench jaw top left,
    # screwdriver blade top right
    return [S(poly((4, 20), (6.5, 19.5), (10, 16), (11, 13), (8, 14), (4.5, 17.5))),
            S(poly((20, 20), (17.5, 19.5), (14, 16), (13, 13), (16, 14), (19.5, 17.5))),
            S(pl((11, 13), (19.5, 4.5))),
            S(pl((13, 13), (7, 7))),
            S(pl((6.5, 3.5), (8.5, 5.5), (5.5, 8.5), (3.5, 6.5)))]


@icon("apps")
def map_():
    return [S(poly((3.5, 6), (9, 4), (15, 6), (20.5, 4), (20.5, 18), (15, 20), (9, 18),
                   (3.5, 20))),
            S(pl((9, 4), (9, 18))),
            S(pl((15, 6), (15, 20)))]


@icon("apps")
def journal():
    return [S(poly((5.5, 3.5), (15, 3.5), (18.5, 7), (18.5, 20.5), (5.5, 20.5))),
            S(pl((9, 9), (15, 9))),
            S(pl((9, 12.5), (15, 12.5))),
            S(pl((9, 16), (13, 16)))]


@icon("apps")
def diagnostics():
    return [S(arc(12, 12, 7.5, 200, 340)),
            S(arc(12, 12, 7.5, 20, 160)),
            S(pl((3, 12), (7.5, 12), (9.5, 8), (12.5, 17), (14.5, 7.5), (16.5, 12), (21, 12)))]


@icon("apps")
def assistant():
    return [S(poly((3.5, 5.5), (5, 4), (19, 4), (20.5, 5.5), (20.5, 15), (19, 16.5),
                   (11, 16.5), (7.5, 20), (7.5, 16.5), (5, 16.5), (3.5, 15))),
            F(poly((12, 6.5), (12.9, 9.35), (15.5, 10.25), (12.9, 11.15), (12, 14),
                   (11.1, 11.15), (8.5, 10.25), (11.1, 9.35)))]


@icon("apps")
def options():
    pts = []
    for k in range(8):
        t = k * 45 - 90
        pts += [polar(C, 6.25, t - 17), polar(C, 8.75, t - 9),
                polar(C, 8.75, t + 9), polar(C, 6.25, t + 17)]
    return [S(poly(*pts)), S(circle(12, 12, 2.5))]


# ---------------------------------------------------------------- categories
# Rifle drawn level in its own units (x along the bore, y down), then turned 28 degrees
# muzzle-up as in concept 2b's category list and fitted to the grid.
RIFLE_ANGLE = -35
RIFLE_SILHOUETTE = [(-10, -2), (-5, -1.4), (-4.5, -2.2), (-2.5, -2.2), (-2.5, -3.4),
                    (1, -3.4), (1, -2.2), (5, -1.9), (5, -0.8), (9.5, -0.8), (9.5, 0.6),
                    (5, 0.6), (5, 1.6), (2, 1.6), (3.2, 5.8), (0.6, 6.2), (-0.4, 1.6),
                    (-2.2, 1.6), (-3.2, 5.4), (-5.6, 5.4), (-4.6, 1.6), (-6, 1.6),
                    (-10, 3.4)]
RIFLE_LINE = {  # the outline rifle: one box, the rest as single strokes
    "body": [(-4.5, -2.5), (5, -2.5), (5, 1.6), (-4.5, 1.6)],
    "stock": [(-4.5, -1.6), (-10.5, -1.6), (-10.5, 3.6), (-4.5, 1.6)],
    "barrel": [(5, -0.45), (10, -0.45)],
    "grip": [(-2.8, 1.6), (-3.8, 5.6)],
    "mag": [(1.6, 1.6), (2.8, 6)],
}


def _rifle_line(box=(3.6, 3.6, 20.4, 20.4)):
    keys = list(RIFLE_LINE)
    out, _, _ = fit([RIFLE_LINE[k] for k in keys], RIFLE_ANGLE, box)
    g = dict(zip(keys, out))
    return [S(poly(*g["body"])), S(pl(*g["stock"])), S(pl(*g["barrel"])),
            S(pl(*g["grip"])), S(pl(*g["mag"]))]


@icon("categories")
def primary():
    return _rifle_line()


@icon("categories")
def primary_solid():
    (sil,), _, _ = fit([RIFLE_SILHOUETTE], RIFLE_ANGLE, (2.3, 2.3, 21.7, 21.7))
    return [F(poly(*sil))]


@icon("categories")
def secondary():
    return [S(crect(4, 5.5, 20, 10, 1.5, "tr")),
            S(pl((6.5, 10), (5, 19.5), (9.5, 19.5), (11, 10))),
            S(pl((10.5, 13.5), (14, 13.5), (15, 10)))]


@icon("categories")
def secondary_solid():
    return [F(poly((3.5, 5), (18.5, 5), (20.5, 7), (20.5, 10.75), (11.5, 10.75), (10, 20),
                   (4.5, 20), (6, 10.75), (3.5, 10.75))),
            S(pl((11, 13.75), (14.25, 13.75), (15.25, 10.75)))]


@icon("categories")
def armour():
    # plate carrier: shoulder straps, armholes, cummerbund with two pouches
    return [S(poly((7, 3.5), (10, 3.5), (10, 6.5), (14, 6.5), (14, 3.5), (17, 3.5), (17, 7),
                   (19.5, 9.5), (19.5, 20.5), (4.5, 20.5), (4.5, 9.5), (7, 7))),
            S(pl((4.5, 13.5), (19.5, 13.5))),
            S(pl((4.5, 17), (19.5, 17)))]


ARMOUR = [(7, 3.5), (10, 3.5), (10, 6.5), (14, 6.5), (14, 3.5), (17, 3.5), (17, 7),
          (19.5, 9.5), (19.5, 20.5), (4.5, 20.5), (4.5, 9.5), (7, 7)]


def _slit(y, x0=5.5, x1=18.5, h=1.0):
    return poly((x0, y - h / 2), (x1, y - h / 2), (x1, y + h / 2), (x0, y + h / 2))


@icon("categories")
def armour_solid():
    return [F(poly(*ARMOUR) + " " + _slit(13.5) + " " + _slit(17), holes=True)]


# The implant category and the implants app share one motif (diamond, core node);
# the category draws it as a chip with pins, the module part keeps the square chip.
@icon("categories")
def implant():
    # a chip with pins (as concept 2b's category picture) carrying the implants app's
    # core node, so the two read as one family; module keeps the plain square chip
    d = [S(crect(7.5, 4, 16.5, 20, 2, "tl")), S(circle(12, 12, 2)), F(circle(12, 12, 0.75))]
    for k in (7.5, 12, 16.5):
        d += [S(pl((4, k), (7.5, k))), S(pl((16.5, k), (20, k)))]
    return d


@icon("categories")
def implant_solid():
    d = [F(crect(7, 3.5, 17, 20.5, 2.25, "tl") + " " + circle(12, 12, 2.5)
           + " " + circle(12, 12, 1.0), holes=True)]
    for k in (7.5, 12, 16.5):
        d += [S(pl((4, k), (7, k))), S(pl((17, k), (20, k)))]
    return d


@icon("categories")
def consumables():
    return [S(poly((6.5, 3.5), (8.5, 3.5), (8.5, 7.5), (11, 10), (11, 20.5), (4, 20.5),
                   (4, 10), (6.5, 7.5))),
            S(pl((4, 14.5), (11, 14.5))),
            S(crect(13.5, 11, 20, 20.5)),
            S(pl((13.5, 13.5), (20, 13.5)))]


@icon("categories")
def consumables_solid():
    return [F(poly((6, 3), (9, 3), (9, 7.5), (11.5, 10), (11.5, 21), (3.5, 21), (3.5, 10),
                   (6, 7.5)) + " " + _slit(14.5, 4.5, 10.5), holes=True),
            F(crect(13, 10.5, 20.5, 21) + " " + _slit(13.5, 14, 19.5), holes=True)]


MATERIALS = [[(4, 20.5), (5.5, 15), (10, 15), (11.5, 20.5)],
             [(12.5, 20.5), (14, 15), (18.5, 15), (20, 20.5)],
             [(8.25, 12.5), (9.75, 7), (14.25, 7), (15.75, 12.5)]]


@icon("categories")
def materials():
    return [S(poly(*m)) for m in MATERIALS]


@icon("categories")
def materials_solid():
    return [F(poly(*inset_convex(m, -0.6))) for m in MATERIALS]


@icon("categories")
def mission():
    return [S(crect(5.5, 5.5, 18.5, 20.5, 1.5, "br")),
            S(crect(9.5, 3.5, 14.5, 7)),
            S(pl((9, 13.5), (11, 15.5), (15, 11.5)))]


@icon("categories")
def mission_solid():
    check = stroke_poly([(9, 13.5), (11, 15.5), (15, 11.5)], 0.75)
    return [F(crect(4.75, 6, 19.25, 21.25, 2, "br") + " " + crect(8, 6.75, 16, 8.5)
              + " " + poly(*check), holes=True),
            F(crect(9.25, 3, 14.75, 7.5))]


@icon("categories")
def misc():
    # bolt in profile (hex head, threaded shank) beside a nut seen face on, full size
    return [S(crect(3.5, 3.5, 12.5, 7.5, 1, "tl tr")),
            S(pl((5.5, 7.5), (5.5, 20.5), (10.5, 20.5), (10.5, 7.5))),
            S(pl((5.5, 12), (10.5, 10.5))), S(pl((5.5, 15.5), (10.5, 14))),
            S(pl((5.5, 19), (10.5, 17.5))),
            S(ngon((16.75, 14), 4, 6, 0)), S(circle(16.75, 14, 1.5))]


@icon("categories")
def misc_solid():
    threads = " ".join(poly((5.75, y + 1), (10.25, y - 0.4), (10.25, y + 0.4), (5.75, y + 1.8))
                       for y in (10.5, 14, 17.5))
    return [F(crect(3, 3, 13, 8, 1.25, "tl tr")),
            F(crect(5, 7.5, 11, 21) + " " + threads, holes=True),
            F(ngon((16.75, 14), 4.6, 6, 0) + " " + circle(16.75, 14, 1.75), holes=True)]


# ---------------------------------------------------------------- meters
# Meters come in pairs: the line icon and a -solid pictogram (the concepts' vitals and
# category pictures are solid). heart is solid by the brief; heart-outline is its pair.
HEART = [(12, 20.5), (3.5, 12), (3.5, 7.5), (6.5, 4.5), (9.5, 4.5), (12, 7),
         (14.5, 4.5), (17.5, 4.5), (20.5, 7.5), (20.5, 12)]
BOLT = [(14.5, 3), (6, 13.5), (11.5, 13.5), (9.5, 21), (18, 10.5), (12.5, 10.5)]
DROP = [(12, 3.5), (18, 11.5), (18, 15.5), (14.5, 20.5), (9.5, 20.5), (6, 15.5), (6, 11.5)]
SHIELD = [(12, 3.5), (19.5, 6), (19.5, 12), (12, 20.5), (4.5, 12), (4.5, 6)]
BAG = [(6.5, 10), (17.5, 10), (20, 20), (4, 20)]


@icon("meters")
def heart():
    return [F(poly(*HEART))]


def _shrink(pts, k, c=(12, 12.4)):
    # the heart is not convex: pull its points toward the centre so the stroke fits
    return [(c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k) for x, y in pts]


@icon("meters")
def heart_outline():
    return [S(poly(*_shrink(HEART, 0.93)))]


@icon("meters")
def energy():
    return [S(poly(*BOLT))]


@icon("meters")
def energy_solid():
    return [F(poly((14.75, 2.5), (5.5, 14), (11, 14), (9, 21.5), (18.5, 10), (13, 10)))]


@icon("meters")
def water():
    return [S(poly(*DROP)), S(pl((9, 14.5), (9, 16), (10.5, 17.5)))]


@icon("meters")
def water_solid():
    hl = stroke_poly([(9, 14), (9, 16), (10.5, 17.5)], 0.6)
    return [F(poly((12, 2.75), (18.75, 11.25), (18.75, 15.75), (15, 21.25), (9, 21.25),
                   (5.25, 15.75), (5.25, 11.25)) + " " + poly(*hl), holes=True)]


@icon("meters")
def food():
    return [S(pl((5.5, 3.5), (5.5, 8.5), (7.5, 10.5), (9.5, 8.5), (9.5, 3.5))),
            S(pl((7.5, 3.5), (7.5, 20.5))),
            S(pl((16, 20.5), (16, 4), (17, 4), (18.5, 6.5), (18.5, 13), (16, 13)))]


@icon("meters")
def food_solid():
    return [F(crect(4.5, 3, 5.75, 8)), F(crect(6.9, 3, 8.1, 8)), F(crect(9.25, 3, 10.5, 8)),
            F(poly((4.5, 7.5), (10.5, 7.5), (10.5, 9), (8.5, 11), (8.5, 21), (6.5, 21),
                   (6.5, 11), (4.5, 9))),
            F(poly((15, 3), (16.5, 3), (19.5, 6.5), (19.5, 13.5), (17.25, 13.5), (17.25, 21),
                   (15, 21)))]


@icon("meters")
def carry():
    return [S(poly(*BAG)),
            S(pl((9, 10), (9, 6.5), (10.5, 5), (13.5, 5), (15, 6.5), (15, 10)))]


@icon("meters")
def carry_solid():
    # bag with the concept's small down chevron cut in
    v = stroke_poly([(9.5, 13.5), (12, 16), (14.5, 13.5)], 0.6)
    return [F(poly((6, 9.25), (18, 9.25), (20.75, 20.75), (3.25, 20.75)) + " " + poly(*v),
              holes=True),
            S(pl((9, 9.5), (9, 6.5), (10.5, 5), (13.5, 5), (15, 6.5), (15, 9.5)))]


@icon("meters")
def shield():
    return [S(poly(*SHIELD)), S(pl((12, 7.5), (12, 16)))]


@icon("meters")
def shield_solid():
    # filled shield, its right half dropped to a darker cut so it is not a plain blob
    return [F(poly((12, 2.75), (20.25, 5.5), (20.25, 12.25), (12, 21.5), (3.75, 12.25),
                   (3.75, 5.5)) + " " + poly((12.75, 5), (18.75, 7), (18.75, 11.75),
                                             (12.75, 18.5)), holes=True)]


@icon("meters")
def regen():
    return [S(arc(12, 12, 8.25, 210, 330)), S(arc(12, 12, 8.25, 30, 150)),
            S(pl((12, 8), (12, 16))), S(pl((8, 12), (16, 12)))]


@icon("meters")
def regen_solid():
    return [S(arc(12, 12, 8.25, 210, 330)), S(arc(12, 12, 8.25, 30, 150)),
            F(poly((10.5, 6.5), (13.5, 6.5), (13.5, 10.5), (17.5, 10.5), (17.5, 13.5),
                   (13.5, 13.5), (13.5, 17.5), (10.5, 17.5), (10.5, 13.5), (6.5, 13.5),
                   (6.5, 10.5), (10.5, 10.5)))]


# exposure: nanotech contamination, never the nuclear trefoil. A tight cluster of three
# small hexagonal cells with grains drifting off it; distinct from the inventory crate.
EXPO_R = 3.2
EXPO_CELLS = [(8.6, 12 - EXPO_R * 0.866), (8.6, 12 + EXPO_R * 0.866), (8.6 + EXPO_R * 1.5, 12)]
EXPO_GRAINS = [(19, 6.5), (20, 12.5), (18.5, 18.5), (14.5, 4)]


@icon("meters")
def exposure():
    d = [S(ngon(c, EXPO_R, 6, 0)) for c in EXPO_CELLS]
    d += [F(crect(x - 0.9, y - 0.9, x + 0.9, y + 0.9)) for x, y in EXPO_GRAINS]
    return d


@icon("meters")
def exposure_solid():
    d = [F(ngon(c, EXPO_R - 0.45, 6, 0)) for c in EXPO_CELLS]
    d += [F(crect(x - 1, y - 1, x + 1, y + 1)) for x, y in EXPO_GRAINS]
    return d


@icon("meters")
def level():
    return [S(pl((6, 10.5), (12, 4.5), (18, 10.5))),
            S(pl((6, 15), (12, 9), (18, 15))),
            S(pl((6, 19.5), (12, 13.5), (18, 19.5)))]


@icon("meters")
def level_solid():
    return [F(poly(*stroke_poly([(5.75, y + 6.25), (12, y), (18.25, y + 6.25)], 1.1)))
            for y in (3.75, 8.5, 13.25)]


@icon("meters")
def heat():
    # burn-zone heat: an angular flame with an inner tongue
    return [S(poly((12.5, 4.5), (16.5, 8.5), (18.5, 13), (17.5, 17.5), (14, 20.5), (10, 20.5),
                   (6.5, 17.5), (5.5, 13), (8, 8.5), (10, 11.5))),
            S(poly((12, 19.25), (10.5, 17), (12, 13.5), (13.5, 17)))]


@icon("meters")
def heat_solid():
    return [F(poly((12, 2.5), (17, 8.25), (19.25, 13), (18.25, 18), (14.25, 21.25),
                   (9.75, 21.25), (5.75, 18), (4.75, 13), (7.75, 7.75), (10, 10.75))
              + " " + poly((12, 13), (13.75, 17.5), (12, 20), (10.25, 17.5)), holes=True)]


# ---------------------------------------------------------------- hud
TRI = [(12, 4.5), (20.25, 19), (3.75, 19)]   # apex, right, left: mitre tips stay inside


@icon("hud")
def objective():
    return [S(poly(*DIAMOND)),
            F(poly((12, 7.5), (16.5, 12), (12, 16.5), (7.5, 12)))]


@icon("hud")
def waypoint():
    return [S(poly((12, 3.5), (20.5, 12), (12, 20.5), (3.5, 12))),
            F(crect(10.5, 10.5, 13.5, 13.5))]


@icon("hud")
def checkbox_empty():
    return [S(crect(4, 4, 20, 20, 2, "tr bl"))]


@icon("hud")
def checkbox_done():
    return [S(crect(4, 4, 20, 20, 2, "tr bl")),
            S(pl((8, 12), (11, 15), (16.5, 9.5)))]


@icon("hud")
def compass_caret():
    return [F(poly((5.5, 6.5), (12, 9.5), (18.5, 6.5), (12, 18)))]


@icon("hud")
def threat():
    # corners only: a targeting frame rather than a sign
    a, r, l = TRI
    def at(p, q, t):
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    return [S(pl(at(a, l, 0.3), a, at(a, r, 0.3))),
            S(pl(at(r, a, 0.3), r, at(r, l, 0.3))),
            S(pl(at(l, r, 0.3), l, at(l, a, 0.3))),
            S(pl((12, 9.5), (12, 13.5))),
            F(crect(11, 15, 13, 17))]


@icon("hud")
def hostile():
    return [S(poly(*DIAMOND)),
            S(pl((9.5, 9.5), (14.5, 14.5))), S(pl((14.5, 9.5), (9.5, 14.5)))]


@icon("hud")
def neutral():
    return [S(poly(*DIAMOND)),
            S(pl((9.5, 12), (14.5, 12)))]


@icon("hud")
def civilian():
    return [S(crect(9, 4, 15, 10, 1.5)),
            S(pl((4.5, 20.5), (4.5, 17), (7.5, 13.5), (16.5, 13.5), (19.5, 17), (19.5, 20.5)))]


@icon("hud")
def scan():
    # scanning frame: corner brackets with a sweep line across and a target point.
    # Distinct from eye (an almond) and inspect (brackets round a cube).
    return [S(pl((3.5, 8), (3.5, 3.5), (8, 3.5))), S(pl((16, 3.5), (20.5, 3.5), (20.5, 8))),
            S(pl((20.5, 16), (20.5, 20.5), (16, 20.5))), S(pl((8, 20.5), (3.5, 20.5), (3.5, 16))),
            S(pl((6.5, 12), (17.5, 12))),
            F(poly((12, 6.5), (13.5, 8), (12, 9.5), (10.5, 8)))]


@icon("hud")
def link():
    left = [(11.25, 4), (8, 4), (5.5, 6), (4.5, 9), (5, 11.5), (4, 14), (5, 17.5),
            (8, 19.5), (11.25, 19.5)]
    right = [(24 - x, y) for x, y in reversed(left)]
    return [S(poly(*(left + right))),
            S(pl((12, 4), (12, 19.5))),
            S(pl((7, 9), (9.5, 10.5))), S(pl((7.5, 15.5), (9.5, 14))),
            S(pl((17, 9), (14.5, 10.5))), S(pl((16.5, 15.5), (14.5, 14)))]


def _signal(lit):
    bars = [(4, 16.5), (8.5, 13), (13, 9.5), (17.5, 6)]
    d = []
    for i, (x, top) in enumerate(bars):
        if i < lit:
            d.append(F(crect(x - 0.75, top - 0.75, x + 3.75, 20.75)))
        else:
            d.append(S(crect(x, top, x + 3, 20), 1))
    return d


for _k in range(5):
    ICONS[f"signal-{_k}"] = _signal(_k)
    GROUPS.setdefault("hud", []).append(f"signal-{_k}")


@icon("hud")
def sun():
    d = [S(circle(12, 12, 3.5))]
    for k in range(8):
        a = k * 45
        d.append(S(pl(polar(C, 6.5, a), polar(C, 8.75, a))))
    return d


@icon("hud")
def moon():
    return [S(crescent((12, 12), 8, (16, 8.5), 6.5))]


@icon("hud")
def dust():
    return [S(pl((3, 8.5), (14.5, 8.5), (16.5, 6.5))),
            S(pl((3, 12.5), (18, 12.5))),
            S(pl((6, 16.5), (13.5, 16.5), (15.5, 18.5))),
            F(crect(18.5, 5.5, 20.5, 7.5)), F(crect(19.5, 11.5, 21.5, 13.5)),
            F(crect(17, 17.5, 19, 19.5)), F(crect(9, 19, 10.5, 20.5))]


@icon("hud")
def clock():
    return [S(circle(12, 12, 8.5)), S(pl((12, 7), (12, 12), (15.5, 15.5)))]


@icon("hud")
def pin():
    return [S(poly((12, 20.5), (6, 14), (6, 8), (9, 4.5), (15, 4.5), (18, 8), (18, 14))),
            S(circle(12, 10, 2))]


@icon("hud")
def lock():
    return [S(crect(5, 10.5, 19, 20.5, 1.5, "tr bl")),
            S(pl((8, 10.5), (8, 6.5), (10, 4.5), (14, 4.5), (16, 6.5), (16, 10.5))),
            S(pl((12, 14), (12, 17)))]


@icon("hud")
def unlock():
    # body moved right, shackle swung open to the left: its free leg stands clear of the body
    return [S(crect(8, 11, 20.5, 20.5, 1.5, "tr bl")),
            S(pl((11, 11), (11, 5.5), (9, 3.5), (6, 3.5), (4, 5.5), (4, 9))),
            S(pl((14.25, 14), (14.25, 17)))]


@icon("hud")
def radio():
    return [F(crect(10.75, 10.75, 13.25, 13.25)),
            S(arc(12, 12, 4.5, -40, 40)), S(arc(12, 12, 8, -40, 40)),
            S(arc(12, 12, 4.5, 140, 220)), S(arc(12, 12, 8, 140, 220))]


@icon("hud")
def speaker():
    return [S(poly((3.5, 9), (7.5, 9), (12.5, 4.5), (12.5, 19.5), (7.5, 15), (3.5, 15))),
            S(arc(12.5, 12, 3.5, -45, 45)), S(arc(12.5, 12, 7, -45, 45))]


@icon("hud")
def warning():
    return [S(poly(*TRI)),
            S(pl((12, 9.5), (12, 13.5))),
            F(crect(11, 15, 13, 17))]


@icon("hud")
def critical():
    return [S(ngon(C, 9, 8, 22.5)),
            S(pl((12, 7.5), (12, 13))),
            F(crect(11, 15, 13, 17))]


@icon("hud")
def info():
    return [S(circle(12, 12, 8.5)),
            F(crect(11, 7, 13, 9)),
            S(pl((12, 11), (12, 17)))]


# Weapon block (ARCHITECTURE 4.1): fire mode and item condition.
def _round(x, top=4.5, bottom=19.5, half=1.5):
    """A cartridge: pointed bullet, a gap at the case mouth, then the case."""
    mouth = top + (bottom - top) * 0.4
    return F(poly((x - half, mouth), (x - half, top + 2.5), (x, top), (x + half, top + 2.5),
                  (x + half, mouth)) + " "
             + poly((x - half, mouth + 1.25), (x + half, mouth + 1.25), (x + half, bottom),
                    (x - half, bottom)))


@icon("hud")
def fire_single():
    return [_round(12, 3.5, 20.5, 2.25)]


@icon("hud")
def fire_burst():
    return [_round(6, 3.5, 20.5, 2), _round(12, 3.5, 20.5, 2), _round(18, 3.5, 20.5, 2)]


@icon("hud")
def fire_auto():
    # three rounds over a feed line that runs on past them
    return [_round(5.5, 3, 14.5, 2), _round(11, 3, 14.5, 2), _round(16.5, 3, 14.5, 2),
            S(pl((3.5, 18), (18.5, 18))), S(pl((16.5, 15.5), (19, 18), (16.5, 20.5)))]


@icon("hud")
def condition():
    # item condition: a chamfered plate with a crack running into it
    return [S(crect(4.5, 4.5, 19.5, 19.5, 3)),
            S(pl((13, 4.5), (11, 9), (14, 11.5), (11.5, 15.5)))]


@icon("hud")
def keycap():
    # key-hint frame for a single character (the letter is set as text over it);
    # wide keys (Esc, Space) use the chrome's 9-slice frame with the same corner cut
    return [S(crect(4, 4, 20, 20, 2.5, "tl tr br bl"))]


# ---------------------------------------------------------------- controls
def _mouse(fill_side):
    d = [S(poly((7, 6.5), (9.5, 4), (14.5, 4), (17, 6.5), (17, 17.5), (14.5, 20),
                (9.5, 20), (7, 17.5))),
         S(pl((7, 10.5), (17, 10.5)))]
    if fill_side == "left":
        d += [S(pl((12, 4), (12, 10.5))),
              F(poly((7, 6.5), (9.5, 4), (12, 4), (12, 10.5), (7, 10.5)))]
    elif fill_side == "right":
        d += [S(pl((12, 4), (12, 10.5))),
              F(poly((17, 6.5), (14.5, 4), (12, 4), (12, 10.5), (17, 10.5)))]
    else:
        d += [F(crect(11, 5.5, 13, 9.5))]
    return d


ICONS["mouse-left"] = _mouse("left")
ICONS["mouse-right"] = _mouse("right")
ICONS["mouse-wheel"] = _mouse("wheel")
GROUPS.setdefault("controls", []).extend(["mouse-left", "mouse-right", "mouse-wheel"])


@icon("controls")
def close():
    return [S(pl((6, 6), (18, 18))), S(pl((18, 6), (6, 18)))]


@icon("controls")
def search():
    return [S(circle(10.5, 10.5, 6)), S(pl((15, 15), (20.5, 20.5)))]


@icon("controls")
def sort():
    return [S(pl((8, 20.5), (8, 4.5))), S(pl((4.5, 8), (8, 4.5), (11.5, 8))),
            S(pl((16, 3.5), (16, 19.5))), S(pl((12.5, 16), (16, 19.5), (19.5, 16)))]


@icon("controls")
def filter_():
    return [S(poly((4, 4.5), (20, 4.5), (14, 12), (14, 18.5), (10, 20.5), (10, 12)))]


@icon("controls")
def grid_view():
    return [S(crect(4, 4, 10.5, 10.5)), S(crect(13.5, 4, 20, 10.5)),
            S(crect(4, 13.5, 10.5, 20)), S(crect(13.5, 13.5, 20, 20))]


@icon("controls")
def list_view():
    d = []
    for y in (6, 12, 18):
        d += [F(crect(3.5, y - 1.25, 6, y + 1.25)), S(pl((9, y), (20.5, y)))]
    return d


@icon("controls")
def compare():
    # a balance: beam on a post, a pan hanging from each end
    return [S(pl((12, 4), (12, 19.5))), S(pl((8, 19.5), (16, 19.5))),
            S(pl((5.5, 6.5), (18.5, 6.5))),
            S(pl((3.25, 13.5), (5.5, 6.5), (7.75, 13.5))), S(arc(5.5, 13.5, 2.25, 0, 180)),
            S(pl((16.25, 13.5), (18.5, 6.5), (20.75, 13.5))), S(arc(18.5, 13.5, 2.25, 0, 180))]


@icon("controls")
def drop():
    # arrow down onto the ground line
    return [S(pl((12, 3.5), (12, 15))), S(pl((7.5, 10.5), (12, 15), (16.5, 10.5))),
            S(pl((3.5, 19.5), (20.5, 19.5)))]


@icon("controls")
def equip():
    # an arrow passing in through the open corner of a slot frame
    return [S(pl((13.5, 8.5), (20.5, 8.5), (20.5, 20.5), (8.5, 20.5), (8.5, 13.5))),
            S(pl((4, 4), (14, 14))), S(pl((14, 8.5), (14, 14), (8.5, 14)))]


@icon("controls")
def modify():
    head, base = wrench_head((14, 10), 0.75)
    return [S(circle(12, 12, 8.75)), S(head), S(pl(base, (7.5, 16.5)))]


@icon("controls")
def inspect():
    return [S(pl((3, 7.5), (3, 3), (7.5, 3))), S(pl((16.5, 3), (21, 3), (21, 7.5))),
            S(pl((21, 16.5), (21, 21), (16.5, 21))), S(pl((7.5, 21), (3, 21), (3, 16.5))),
            S(poly((12, 6.5), (16.5, 9), (16.5, 14.5), (12, 17), (7.5, 14.5), (7.5, 9))),
            S(pl((7.5, 9), (12, 11.5), (16.5, 9))), S(pl((12, 11.5), (12, 17)))]


@icon("controls")
def rotate():
    a, h = arc_arrow(12, 12, 7.5, -40, 250, 3)
    return [S(a), S(h)]


@icon("controls")
def back():
    return [S(pl((15, 4.5), (7.5, 12), (15, 19.5)))]


@icon("controls")
def forward():
    return [S(pl((9, 4.5), (16.5, 12), (9, 19.5)))]


@icon("controls")
def up():
    return [S(pl((4.5, 15.5), (12, 8), (19.5, 15.5)))]


@icon("controls")
def down():
    return [S(pl((4.5, 8.5), (12, 16), (19.5, 8.5)))]


@icon("controls")
def plus():
    return [S(pl((12, 4.5), (12, 19.5))), S(pl((4.5, 12), (19.5, 12)))]


@icon("controls")
def minus():
    return [S(pl((4.5, 12), (19.5, 12)))]


@icon("controls")
def check():
    return [S(pl((4.5, 12.5), (9.5, 17.5), (19.5, 7.5)))]


@icon("controls")
def credits():
    # coin with an angular C crossed by a bar
    return [S(circle(12, 12, 8.5)),
            S(pl((15, 8.5), (10, 8.5), (8.5, 10), (8.5, 14), (10, 15.5), (15, 15.5))),
            S(pl((12, 6.5), (12, 17.5)))]


# ---------------------------------------------------------------- places and stations
@icon("places")
def trade():
    return [S(pl((4, 8.5), (19.5, 8.5))), S(pl((16, 5), (19.5, 8.5), (16, 12))),
            S(pl((20, 15.5), (4.5, 15.5))), S(pl((8, 12), (4.5, 15.5), (8, 19)))]


@icon("places")
def bench():
    return [S(poly((4.5, 7), (7.5, 6), (20.5, 6), (20.5, 9.5), (17.5, 9.5), (15, 12.5),
                   (15, 16), (18, 19.5), (6, 19.5), (9, 16), (9, 12.5), (7, 10)))]


@icon("places")
def terminal():
    return [S(crect(3.5, 4, 20.5, 15.5, 1.5, "tl br")),
            S(pl((7.5, 7.5), (10, 9.5), (7.5, 11.5))), S(pl((11.5, 11.5), (14.5, 11.5))),
            S(pl((12, 15.5), (12, 19.5))), S(pl((8, 20), (16, 20)))]


@icon("places")
def loot():
    # open chest seen from the front: the lid thrown back past upright (its inside face,
    # narrower with distance), a find glinting in the opening, the hasp hanging open
    return [S(crect(4, 13.5, 20, 20.5, 1.5, "bl br")),
            S(poly((5.5, 9.5), (7, 3.5), (17, 3.5), (18.5, 9.5))),
            F(poly((8.5, 13.5), (9.5, 11.5), (12, 11), (14.5, 11.5), (15.5, 13.5))),
            S(pl((12, 16.5), (12, 18.5)))]


@icon("places")
def home():
    # container home: roof slab with an overhang, one door, one window
    return [S(pl((3, 7.5), (21, 7.5))),
            S(pl((5, 7.5), (5, 20), (19, 20), (19, 7.5))),
            S(pl((12.5, 20), (12.5, 11.5), (16.5, 11.5), (16.5, 20))),
            S(crect(7.5, 11.5, 10, 14.5))]


@icon("places")
def bed():
    return [S(pl((4, 5), (4, 20))),
            S(pl((4, 11.5), (20, 11.5), (20, 15.5), (4, 15.5))),
            S(pl((20, 15.5), (20, 20))),
            S(pl((6.5, 11.5), (6.5, 8.5), (10.5, 8.5), (12, 10), (12, 11.5)))]


@icon("places")
def save():
    return [S(pl((12, 3), (12, 10))), S(pl((9, 7.5), (12, 10.5), (15, 7.5))),
            S(crect(7, 13, 17, 20.5, 1.5, "tl")),
            S(pl((3.5, 15.5), (7, 15.5))), S(pl((3.5, 18.5), (7, 18.5))),
            S(pl((17, 15.5), (20.5, 15.5))), S(pl((17, 18.5), (20.5, 18.5)))]


# ---------------------------------------------------------------- body slots
@icon("body")
def head():
    # helmet in side profile facing right, as in concept 1's slot picture: dome,
    # visor brow, open face, chin guard, flared neck guard at the back
    dome = arc(12, 12, 7.75, 165, 345)
    return [S(dome + " L 20.5 14 L 15.5 14 L 15.5 17 L 18 19.5 L 8 19.5 L 4.5 17.5 Z"),
            S(pl((11, 9.5), (19.5, 9.5)))]


@icon("body")
def eye():
    return [S("M 3.5 12 Q 12 4 20.5 12 Q 12 20 3.5 12 Z"),
            S(circle(12, 12, 3)),
            F(circle(12, 12, 1))]


@icon("body")
def chest():
    return [S(poly((5.5, 6), (9, 4), (10.5, 7), (13.5, 7), (15, 4), (18.5, 6), (18.5, 18.5),
                   (16, 21), (8, 21), (5.5, 18.5))),
            S(pl((8.5, 11), (15.5, 11)))]


@icon("body")
def arms():
    # a pair of bracers, as in concept 1's slot picture: flared elbow lip, strong taper
    d = []
    for m in (lambda x: x, lambda x: 24 - x):
        d.append(S(poly((m(4), 4), (m(10.5), 4), (m(10), 6.5), (m(9.5), 20), (m(6), 20),
                        (m(4.5), 6.5))))
        d.append(S(pl((m(5), 12.5), (m(9.75), 12.5))))
    return d


@icon("body")
def hands():
    return [S(poly((7.5, 20.5), (7.5, 15.5), (4, 11.5), (5.5, 10), (8, 12), (8, 5.5),
                   (9.5, 4), (11, 5), (12.5, 3.5), (14, 5), (15.5, 4.5), (17, 6),
                   (17, 15), (15.5, 17), (15.5, 20.5))),
            S(pl((11, 5), (11, 10.5))), S(pl((14, 5), (14, 10.5))),
            S(pl((7.5, 18), (15.5, 18)))]


@icon("body")
def wrist():
    # the Anchor: a raised screen module with its wide band running off top and bottom
    return [S(crect(5.5, 7, 18.5, 17, 2)),
            S(pl((8, 7), (9, 3.5), (15, 3.5), (16, 7))),
            S(pl((8, 17), (9, 20.5), (15, 20.5), (16, 17))),
            S(pl((8.5, 12), (11, 12), (12.5, 10), (14, 12.5), (15.5, 12)), 1)]


@icon("body")
def waist():
    # utility belt from the front: band, frame buckle, a pouch hanging either side
    return [S(pl((3, 8.5), (9.5, 8.5))), S(pl((14.5, 8.5), (21, 8.5))),
            S(pl((3, 12.5), (9.5, 12.5))), S(pl((14.5, 12.5), (21, 12.5))),
            S(crect(9.5, 7, 14.5, 14)),
            S(crect(4, 12.5, 8.5, 19, 1.5, "bl br")), S(crect(15.5, 12.5, 20, 19, 1.5, "bl br"))]


@icon("body")
def legs():
    return [S(poly((6.5, 3.5), (17.5, 3.5), (19, 20.5), (13.5, 20.5), (12, 9.5),
                   (10.5, 20.5), (5, 20.5))),
            S(pl((6.25, 6.5), (17.75, 6.5)))]


@icon("body")
def feet():
    return [S(poly((7, 3.5), (12.5, 3.5), (12.5, 12), (18.5, 14.5), (20.5, 16.5), (20.5, 20.5),
                   (4, 20.5), (4, 16.5), (7, 14))),
            S(pl((4, 18), (20.5, 18))), S(pl((7, 7), (12.5, 7)))]


@icon("body")
def back_pack():
    # body slot "back"; named back-pack because "back" is the control chevron
    return [S(crect(5, 7, 19, 20.5, 2, "tl tr")),
            S(pl((10, 7), (10, 4), (14, 4), (14, 7))),
            S(crect(8, 13, 16, 17.5)), S(pl((5, 10.5), (19, 10.5)))]


@icon("body")
def holster():
    # the pistol (as in secondary) with its front half sheathed in a holster that
    # hangs from a belt loop: the gun's grip and slide rear stay clear
    return [S(pl((10.5, 5.5), (4, 5.5), (4, 10), (10.5, 10))),
            S(pl((6.5, 10), (5, 19), (9.5, 19), (10.5, 12))),
            S(poly((10.5, 3.5), (20.5, 3.5), (20.5, 12), (17, 16), (10.5, 16))),
            S(pl((13.5, 3.5), (13.5, 7.5), (17.5, 7.5), (17.5, 3.5)))]


@icon("body")
def sling():
    # the outline rifle with its sling hanging below it, stock to muzzle
    # the slot as worn: head and shoulders with the sling's band running across the
    # chest from one shoulder to the opposite hip (a rifle drawn this small turned to mush)
    return [S(crect(9.5, 3.5, 14.5, 8.5, 1.5)),
            S(pl((4, 20.5), (4, 14.5), (7, 11.5), (17, 11.5), (20, 14.5), (20, 20.5))),
            S(pl((9, 11.5), (18, 20.5))), S(pl((6.5, 13.5), (13.5, 20.5)))]


@icon("body")
def pouch():
    return [S(crect(5, 8, 19, 20.5, 1.5, "bl br")),
            S(pl((5, 8), (5, 12), (9.5, 14.5), (14.5, 14.5), (19, 12), (19, 8))),
            S(pl((9, 8), (9, 5), (15, 5), (15, 8))),
            F(crect(11, 16.5, 13, 18.5))]


# ---------------------------------------------------------------- weapon parts
@icon("parts")
def muzzle():
    # barrel end: barrel, a brake with one slanted port, and the flash leaving the bore
    return [S(pl((3, 10.5), (7, 10.5))), S(pl((3, 13.5), (7, 13.5))),
            S(crect(7, 8, 14.5, 16, 1.5, "tr br")),
            S(pl((10, 13.5), (11.5, 10.5))),
            S(pl((17, 12), (21, 12))), S(pl((16.5, 9), (19.5, 6))), S(pl((16.5, 15), (19.5, 18)))]


@icon("parts")
def optic():
    # scope: tube, objective and ocular bells, one turret; no mount
    return [S(pl((7, 10), (17, 10))), S(pl((7, 14), (17, 14))),
            S(pl((17, 10), (18.5, 7.5), (21, 7.5), (21, 16.5), (18.5, 16.5), (17, 14))),
            S(pl((7, 10), (5.5, 8), (3, 8), (3, 16), (5.5, 16), (7, 14))),
            S(pl((10.5, 10), (10.5, 6.5), (13.5, 6.5), (13.5, 10)))]


@icon("parts")
def cell():
    return [S(crect(4, 7, 18, 17, 1.5, "tl bl")), S(crect(18, 10, 20.5, 14)),
            S(pl((8, 10), (8, 14))), S(pl((11, 10), (11, 14))), S(pl((14, 10), (14, 14)))]


@icon("parts")
def grip():
    # vertical foregrip hanging from a section of rail, finger grooves on its front edge
    return [S(crect(3.5, 4, 20.5, 7)),
            S(pl((6.5, 4), (6.5, 7))), S(pl((10, 4), (10, 7))), S(pl((14, 4), (14, 7))),
            S(pl((17.5, 4), (17.5, 7))),
            S(poly((9, 7), (15, 7), (15, 19), (13.5, 20.5), (10.5, 20.5), (9, 19), (9, 17),
                   (10.5, 15.5), (9, 14), (10.5, 12.5), (9, 11)))]


@icon("parts")
def module():
    return [S(crect(6, 6.5, 18, 15.5, 2, "tl")),
            S(pl((9, 15.5), (9, 19.5))), S(pl((12, 15.5), (12, 19.5))),
            S(pl((15, 15.5), (15, 19.5))), S(pl((10, 10.5), (14, 10.5)))]
