"""The Map application body (CityState.Map, WorldMapPanel), round 3 on the 870 x 563 panel (round 3: labels keep off
every line on the sheet, eight positions, knockout plates for the must-show labels; source and scale on plates; SPEC 1.4). Data: WorldMapData.cs (city
and Berms places, trails), scene compass points / waystations / terminals (tools/compass_points.py), survey rectangles
(WorldMapSurvey). Body 836 x 407 units (389 with Larger Text): the sheet 490 wide, the side column 330 (one ScrollView)."""
import math
from common import C, BG, cf, esc, icon, icon_paths, kc, t, scroll, hint

VIEW_W = 490
SIDE_W = 330

CITY = [("city:hill", "Hill Tree", "Landmark", 0, 0), ("city:lattice_jack", "Lattice Jack", "Landmark", 0, 34.4),
        ("city:vanguard_hall", "Vanguard Hall", "Landmark", -10.1, -30.2), ("city:basic_general", "Basic General", "Shop", 8, 16),
        ("city:salvage", "Salvage", "Shop", -21.8, 18.1), ("city:tool_exchange", "Tool Exchange", "Shop", -19.8, 9),
        ("city:air_water", "Air + Water", "Shop", -19.8, -9), ("city:relay_works", "Relay Works", "Shop", -19.8, -18),
        ("city:thread_hide", "Thread + Hide", "Shop", 19.8, 18), ("city:repairs", "Repairs", "Shop", 19.8, 9),
        ("city:field_supply", "Field Supply", "Shop", 21.9, -9.1), ("city:finery", "Finery", "Shop", 19.8, -18),
        ("city:water_point", "Water ration point", "Service", 1.5, -34.1), ("city:goods_dock", "Node 07 goods dock", "Service", 1.4, 35),
        ("city:nanofab", "Nanofab 2", "Service", 35, -32.7), ("city:processing", "Processing 11", "Service", 36.4, 32),
        ("city:aquifer", "Aquifer 3", "Service", -33.3, -35.3), ("city:hydroponics", "Hydroponics", "Service", -32, 32.9),
        ("city:barred_gates", "East Gate", "Gate", 51, 6)]
HOME = ("city:home", "Home", "Home", 28.6, -41.7)
BERMS = [("berms:west_gate", "West Gate", "Gate", -58, 1), ("berms:warden_post", "Warden post", "BermsPlace", -69, -3),
         ("berms:range", "Warden training range", "BermsPlace", -80, 16)]
SITES = {"The Bloomworks": (-337, -90), "Fans camp": (-492, -108), "Wash scrapyard": (-292, -106), "Scrapper camp": (-208, -40),
         "North dunes wreck": (-468, 132), "Mesa roost": (-366, 86), "South ridge roost": (-352, -176), "Aquifer derrick": (-302, 140),
         "Reaper den": (-242, 142), "Relay knoll": (-330, 8), "Caravan ambush": (-205, 74), "Northgate scrap": (-132, 64),
         "Southern cache": (-252, -152), "West fans outpost": (-486, -24), "Fallen Tube pylon": (-424, -96), "Post relay": (-432, 22),
         "Scavenger's camp": (-160, 35), "The Cinderline": (-141, -2), "Machine depot": (-80.8, -39.3)}
WAYSTATION = ("waystation:berms_mid", "Warden waystation", "Waystation", -266, 52)
RELAY = ("lattice:berms_mid", "Waystation Lattice Relay", "Waystation", -263.6, 49.8)
TRAILS = [[(-104, 12), (-126, 30), (-170, 44), (-222, 50), (-262, 48)], [(-262, 48), (-300, 30), (-322, 20)],
          [(-262, 58), (-280, 100), (-298, 128)], [(-322, 4), (-351, -1), (-380, -6), (-410, -12), (-440, -18), (-478, -22)],
          [(-112, -62), (-160, -70), (-210, -82), (-262, -98), (-284, -104)]]
LAYERS = [("berms", "survey-berms-1360-anchor.png", -600, -260, 680, 500), ("city", "survey-city-1024-anchor.png", -64, -48, 128, 96)]
PRIORITY = {"Home": 6, "Gate": 5, "Landmark": 5, "Site": 4, "Waystation": 4, "BermsPlace": 3, "Shop": 2, "Service": 1}


def slug(name):
    out, gap = "", False
    for ch in name.lower():
        if ch.isalnum():
            if gap and out: out += "_"
            out += ch; gap = False
        else:
            gap = True
    return out


def site(name, cleared=False):
    x, z = SITES[name]
    sid = "site:machine_depot" if name == "Machine depot" else "site:" + slug(name)
    return (sid, name, "Site", x, z, cleared)


def scale_bar(scale):
    wanted = 70 / scale
    p = 10 ** math.floor(math.log10(wanted))
    for m in (1, 2, 5, 10):
        if m * p >= wanted - 1e-4:
            return m * p
    return 10 * p


class View:
    def __init__(self, cx, cz, scale, w, h):
        self.cx, self.cz, self.s, self.w, self.h = cx, cz, scale, w, h

    def p(self, x, z):
        return (self.w / 2 + (x - self.cx) * self.s, self.h / 2 - (z - self.cz) * self.s)

    def inside(self, pt, m=0):
        return -m <= pt[0] <= self.w + m and -m <= pt[1] <= self.h + m


def diamond(x, y, r, stroke, fill="none", lw=1.5, op=1):
    return '<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f L%.1f %.1f Z" fill="%s" stroke="%s" stroke-width="%s" opacity="%s"/>' % (
        x, y - r, x + r, y, x, y + r, x - r, y, fill, stroke, lw, op)


def overlaps(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


# Round 3 (CHANGES-3 item 1): labels keep off every line drawn on the sheet, not only off marks. A line is a trail
# segment (its 3.5 dark under-stroke included), the tracked area's 35 m circle and the two rings; a label box (padded
# by LINE_PAD) that a line passes through is not used.
LINE_PAD = 2.0
POS = ["right", "left", "NE", "SE", "NW", "SW", "below", "above"]
REPORT = []          # where each label went on each sheet (build_boards.py writes it to png/check/map-labels.txt)


def seg_hits_rect(p, q, r):
    """Liang-Barsky: does the segment p-q pass through the rectangle r = (x0, y0, x1, y1)?"""
    x0, y0 = p
    dx, dy = q[0] - x0, q[1] - y0
    t0, t1 = 0.0, 1.0
    for pk, qk in ((-dx, x0 - r[0]), (dx, r[2] - x0), (-dy, y0 - r[1]), (dy, r[3] - y0)):
        if pk == 0:
            if qk < 0:
                return False
        else:
            tt = qk / pk
            if pk < 0:
                if tt > t1:
                    return False
                t0 = max(t0, tt)
            else:
                if tt < t0:
                    return False
                t1 = min(t1, tt)
    return t0 <= t1


def circle_crosses_rect(cx, cy, rad, r):
    """Does the circle's edge (not its inside) pass through the rectangle r?"""
    nx, ny = min(max(cx, r[0]), r[2]), min(max(cy, r[1]), r[3])
    dmin = math.hypot(nx - cx, ny - cy)
    dmax = max(math.hypot(x - cx, y - cy) for x in (r[0], r[2]) for y in (r[1], r[3]))
    return dmin <= rad <= dmax


def crossed(box, segs, circles, pad=LINE_PAD):
    r = (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)
    return any(seg_hits_rect(p, q, r) for p, q in segs) or any(circle_crosses_rect(cx, cy, rad, r) for cx, cy, rad in circles)


def map_sheet(st, vh, larger=False):
    v = View(st["cx"], st["cz"], st["scale"], VIEW_W, vh)
    REPORT.append("sheet %s at (%g, %g), %g units/m%s" % (st.get("name", "?"), st["cx"], st["cz"], st["scale"], ", Larger Text" if larger else ""))
    city_scale = v.s >= 3.2
    # the sheet's fixed plates (round 3: the source line and the scale stand on plates so no trail runs through their
    # lettering when the sheet moves under them; the north disc is filled): every label keeps off them, and an edge
    # arrow slides along the edge past them
    cfs, dfs = (18, 23) if larger else (14, 18)
    src_h = 30 if larger else 24
    src_w = 19 * cfs * .52 + 16
    sc_h = 34 if larger else 28
    m = scale_bar(v.s)
    mt = ("%g km" % (m / 1000)) if m >= 1000 else "%d m" % m
    bw = m * v.s
    sc_w = 10 + bw + 4 + 8 + len(mt) * dfs * .56 + 10
    pw, ph = (372, 40) if larger else (300, 32)
    pb = 8 + sc_h + 6
    plates = [(v.w - 8 - pw, v.h - pb - ph, v.w - 8, v.h - pb),          # map-sheet-hints
              (8, 8, 8 + src_w, 8 + src_h),                              # map-source
              (8, v.h - 8 - sc_h, 8 + sc_w, v.h - 8),                    # map-scale
              (v.w - 12 - 30, 12, v.w - 12, 42)]                         # map-north

    def edge(px, py):
        """An off-sheet mark's edge arrow: clamped 14 inside the edge (WorldMapRenderer today), then (round 3, proposed)
        slid along that edge until it is clear of the fixed plates, so no plate covers it."""
        ex, ey = max(14, min(v.w - 14, px)), max(14, min(v.h - 14, py))
        for _ in range(4):
            hit = next((q for q in plates if q[0] - 12 < ex < q[2] + 12 and q[1] - 12 < ey < q[3] + 12), None)
            if not hit:
                break
            if ey in (14, v.h - 14):      # on the top or bottom edge: slide sideways to the nearer free side
                ex = hit[2] + 12 if (hit[2] + 12 - ex) < (ex - hit[0] + 12) or hit[0] - 12 < 14 else hit[0] - 12
            else:                         # on a side edge: slide up or down
                ey = hit[3] + 12 if (hit[3] + 12 - ey) < (ey - hit[1] + 12) or hit[1] - 12 < 14 else hit[1] - 12
        return ex, ey
    places = list(CITY) + ([HOME] if st.get("home") else []) + list(BERMS)
    places = [(a, b, c, d, e, False) for a, b, c, d, e in places]
    places += [site(n, n in st.get("cleared", ())) for n in st.get("sites", ())]
    if st.get("waystation"):
        places += [WAYSTATION + (False,)]
    if st.get("relay"):
        places += [RELAY + (False,)]
    imgs = ""
    for lid, f, x0, z0, w, h in LAYERS:
        l, tp = v.p(x0, z0 + h)
        imgs += '<img id="map-survey-%s" src="../assets/%s" style="position:absolute;left:%.1fpx;top:%.1fpx;width:%.1fpx;height:%.1fpx">' % (lid, f, l, tp, w * v.s, h * v.s)
    ink = ""
    segs, circles = [], []        # every line on the sheet in panel units, for the labels to keep off (round 3)
    for tr in TRAILS:
        pp_ = [v.p(x, z) for x, z in tr]
        segs += list(zip(pp_, pp_[1:]))
        pts = " ".join("%.1f,%.1f" % v.p(x, z) for x, z in tr)
        ink += '<polyline points="%s" fill="none" stroke="rgba(2,8,9,.55)" stroke-width="3.5"/><polyline points="%s" fill="none" stroke="%s" stroke-width="1.5" stroke-dasharray="6 5"/>' % (pts, pts, C["cyan"])
    marks, discs, labels = "", [], []
    fs = 18 if larger else 14
    rx, rz = st.get("respawn", (-68.6, -1.2))
    tr_m = st.get("tracked_marker")
    for pid, name, kind, x, z, cleared in places:
        cityplace = kind in ("Shop", "Service", "Landmark", "Home")
        if cityplace and not city_scale and kind != "Home":
            continue
        px, py = v.p(x, z)
        if not v.inside((px, py), -2):
            continue
        halo = '<circle cx="%.1f" cy="%.1f" r="9" fill="rgba(2,8,9,.55)"/>' % (px, py)
        if kind == "Site":
            if cleared:
                marks += halo + diamond(px, py, 7, C["grey"], "rgba(6,20,22,.8)", 1.5, .85) + '<path d="M%.1f %.1f l2.2 2.2 l4 -4.4" fill="none" stroke="%s" stroke-width="1.5"/>' % (px - 3.3, py, C["grey"])
            else:
                marks += halo + diamond(px, py, 7, C["cyan-bright"], "rgba(6,20,22,.8)", 1.5) + '<circle cx="%.1f" cy="%.1f" r="1.8" fill="%s"/>' % (px, py, C["cyan-bright"])
        elif kind == "Waystation":
            marks += halo + diamond(px, py, 7.5, C["mint"], "rgba(6,20,22,.85)", 1.5) + '<rect x="%.1f" y="%.1f" width="5" height="5" fill="%s"/>' % (px - 2.5, py - 2.5, C["mint"])
        elif kind == "Gate":
            marks += halo + diamond(px, py, 6.5, C["white"], C["white"], 1.2)
        elif kind == "BermsPlace":
            marks += halo + diamond(px, py, 5.5, C["cyan"], "rgba(6,20,22,.85)", 1.5)
        elif kind == "Home":
            marks += '<circle cx="%.1f" cy="%.1f" r="12" fill="rgba(6,20,22,.92)" stroke="%s" stroke-width="1"/>' % (px, py, C["cyan-dim"])
            marks += '<g transform="translate(%.1f %.1f) scale(.75)">%s</g>' % (px - 9, py - 9, icon_paths("bed", "white"))
        else:
            marks += diamond(px, py, 4.5, C["cyan"], "rgba(6,20,22,.85)", 1.2)
        hr = 13 if kind == "Home" else 9      # the Home disc is r 12
        discs.append((px - hr, py - hr, px + hr, py + hr))
        # label offset: Home 14 (WorldMapPanel.cs:225, :243); proposed: ring radius + 4 where the place carries the
        # tracked ring (13) or the respawn ring (14), so the label never starts inside the ring
        at_mark = tr_m and abs(tr_m["x"] - x) < 2 and abs(tr_m["z"] - z) < 2
        on_tracked = at_mark and not tr_m.get("area")
        on_area = at_mark and tr_m.get("area")
        on_respawn = abs(rx - x) < 6 and abs(rz - z) < 6
        # offset from the mark: 10 (Home 14); ring radius + 4 at the tracked ring (17) and the respawn ring (18); round 3:
        # at a machine target the area's radius + 4, so the label stands outside the 35 m circle
        off = (35 * v.s + 4) if on_area else (18 if on_respawn else (17 if on_tracked else (14 if kind == "Home" else 10)))
        if pid == st.get("selected"):
            off = max(off, 22)      # round 3: clear of the chosen place's 36-unit Bracket (half 18, + 4)
        size_w = len(name) * fs * .58 + 4
        lh = fs * 1.2
        # proposed: right of the mark, then left; round 3 adds the four diagonals (the label's near corner at off x 0.71
        # from the mark on both axes, so it stays outside the same radius), then centred below, then above
        dg = off * .71
        cands = [(px + off, py - lh / 2), (px - off - size_w, py - lh / 2),
                 (px + dg, py - dg - lh), (px + dg, py + dg), (px - dg - size_w, py - dg - lh), (px - dg - size_w, py + dg),
                 (px - size_w / 2, py + off), (px - size_w / 2, py - off - lh)]
        # priority: the chosen place 99, the YOU ARE place 98, (round 3) the tracked place 97, then by kind
        pr = 99 if pid == st.get("selected") else (98 if pid == st.get("nearest") else (97 if at_mark else PRIORITY[kind]))
        labels.append({"id": pid, "name": name, "kind": kind, "cands": cands, "w": size_w, "h": lh,
                       "pr": pr, "cleared": cleared, "mx": px, "my": py, "own": (px - hr, py - hr, px + hr, py + hr)})
    px, py = v.p(rx, rz)
    if v.inside((px, py), 14):
        marks += '<circle cx="%.1f" cy="%.1f" r="14" fill="none" stroke="rgba(2,8,9,.6)" stroke-width="4"/><circle cx="%.1f" cy="%.1f" r="14" fill="none" stroke="%s" stroke-width="2"/>' % (px, py, px, py, C["mint"])
        discs.append((px - 15, py - 15, px + 15, py + 15))
        circles.append((px, py, 14))
    if st.get("downed"):
        px, py = v.p(*st["downed"])
        marks += '<path d="M%.1f %.1f l10 10 M%.1f %.1f l-10 10" stroke="rgba(2,8,9,.6)" stroke-width="5"/>' % (px - 5, py - 5, px + 5, py - 5)
        marks += '<path d="M%.1f %.1f l10 10 M%.1f %.1f l-10 10" stroke="%s" stroke-width="2.2"/>' % (px - 5, py - 5, px + 5, py - 5, C["red"])
        discs.append((px - 7, py - 7, px + 7, py + 7))
    if tr_m:
        px, py = v.p(tr_m["x"], tr_m["z"])
        if tr_m.get("area"):
            r = 35 * v.s
            marks += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="rgba(242,170,69,.10)" stroke="%s" stroke-width="1.8" stroke-dasharray="7 5"/>' % (px, py, r, C["amber"])
            marks += diamond(px, py, 5, C["amber"], C["amber"], 1)
            discs.append((px - 6, py - 6, px + 6, py + 6))
            circles.append((px, py, r))
        elif v.inside((px, py), -4):
            marks += '<circle cx="%.1f" cy="%.1f" r="13" fill="none" stroke="rgba(2,8,9,.6)" stroke-width="4"/><circle cx="%.1f" cy="%.1f" r="13" fill="none" stroke="%s" stroke-width="1.8"/>' % (px, py, px, py, C["amber"])
            marks += diamond(px, py, 7, "rgba(2,8,9,.7)", C["amber"], 1.5)
            discs.append((px - 14, py - 14, px + 14, py + 14))
            circles.append((px, py, 13))
        else:
            ex, ey = edge(px, py)
            ang = math.degrees(math.atan2(py - ey, px - ex))
            marks += '<g transform="translate(%.1f %.1f) rotate(%.1f)"><path d="M10 0 L-6 -8 L-2 0 L-6 8 Z" fill="%s" stroke="rgba(2,8,9,.7)" stroke-width="1.5"/></g>' % (ex, ey, ang, C["amber"])
            discs.append((ex - 11, ey - 11, ex + 11, ey + 11))
    pp = v.p(*st["player"])
    if v.inside(pp, -6):
        marks += '<g transform="translate(%.1f %.1f) rotate(%.1f)"><path d="M0 -11 L7.5 8 L0 4 L-7.5 8 Z" fill="%s" stroke="rgba(2,8,9,.8)" stroke-width="2" stroke-linejoin="round"/></g>' % (pp[0], pp[1], st["heading"], C["white"])
        discs.append((pp[0] - 10, pp[1] - 10, pp[0] + 10, pp[1] + 10))
    else:
        ex, ey = edge(*pp)
        ang = math.degrees(math.atan2(pp[1] - ey, pp[0] - ex))
        marks += '<g transform="translate(%.1f %.1f) rotate(%.1f)"><path d="M10 0 L-6 -8 L-2 0 L-6 8 Z" fill="%s" stroke="rgba(2,8,9,.7)" stroke-width="1.5"/></g>' % (ex, ey, ang, C["white"])
        discs.append((ex - 11, ey - 11, ex + 11, ey + 11))
    # the chosen place's mark is bracketed (Bracket length 8, line 1.5, cyan-bright: shape, not only the label colour)
    sel = next((b for b in labels if b["id"] == st.get("selected")), None)
    brk = ""
    if sel:
        brk = ('<div data-brk data-len="8" data-lw="1.5" data-tone="%s" style="position:absolute;left:%.1fpx;top:%.1fpx;width:36px;height:36px"></div>'
               % (C["cyan-bright"], sel["mx"] - 18, sel["my"] - 18))
    # declutter as WorldMapMath.Declutter (priority, then id): the chosen place first, then the YOU ARE place
    labels.sort(key=lambda b: (-b["pr"], b["id"]))
    place_pts = [(b["mx"], b["my"]) for b in labels]      # every shown place mark, labelled or not
    kept, lab = [(a - 2, b_ - 2, c + 2, d + 2) for a, b_, c, d in plates], ""
    for b in labels:
        # proposed (WorldMapMath.Declutter): a label keeps off every kept label and plate, every other mark and ring, and
        # (round 3) every line: no trail, ring or area circle may pass through it. It takes the first free position of
        # the eight (right, left, the diagonals, below, above). The chosen place, the YOU ARE place and the tracked place
        # (97-99), when no position is free, take the first one free of kept labels and marks on a knockout plate
        # (bg-panel-deep 0.92, padding 0 3), which stops every line at its edge. Any label that fits nowhere is hidden.
        # A position is also refused when another place's mark is as near the label as its own mark (+ 6), so no label
        # reads as naming its neighbour (the player arrow and the cross are not places and do not count). For 97-99,
        # in order: a position clear of neighbours (on its knockout plate if a line crosses it), one free of lines,
        # the first free one on its plate.
        # the place's own mark and any ring centred on it (the tracked ring, the respawn ring) are not obstacles to its
        # own label; the ring's circle still is a line (crossed below)
        others = [d for d in discs if math.hypot((d[0] + d[2]) / 2 - b["mx"], (d[1] + d[3]) / 2 - b["my"]) > 8]
        boxes = []
        for x, y in b["cands"]:
            c = (x, y, x + b["w"], y + b["h"])
            if c[0] < 4 or c[2] > v.w - 4 or c[1] < 2 or c[3] > v.h - 2:
                continue
            boxes.append(c)
        # round 3: a position is also refused when another mark is about as near the label as its own mark (within 6
        # more units), so a label never reads as naming its neighbour
        def near(pt, c):
            return math.hypot(max(c[0] - pt[0], 0, pt[0] - c[2]), max(c[1] - pt[1], 0, pt[1] - c[3]))
        def clear_of_neighbours(c):
            own = near((b["mx"], b["my"]), c)
            return all(near(q, c) >= own + 6 for q in place_pts if math.hypot(q[0] - b["mx"], q[1] - b["my"]) > 8)
        free_m = [c for c in boxes if not any(overlaps(c, k) for k in kept) and not any(overlaps(c, d) for d in others)]
        if any(q[0] - 2 <= b["mx"] <= q[2] + 2 and q[1] - 2 <= b["my"] <= q[3] + 2 for q in plates):
            free_m = []         # round 3: its mark is under a fixed plate, so the label would name nothing
        r = next((c for c in free_m if clear_of_neighbours(c) and not crossed(c, segs, circles)), None)
        b["knock"] = False
        if r is None and b["pr"] >= 97 and free_m:
            # the must-show labels: a position clear of neighbours on a knockout plate (if a line crosses it), else one
            # free of lines beside a neighbour, else the first free one on a knockout plate
            r = next((c for c in free_m if clear_of_neighbours(c)), None)
            if r is None:
                r = next((c for c in free_m if not crossed(c, segs, circles)), free_m[0])
            b["knock"] = crossed(r, segs, circles)
        if r is None:
            REPORT.append("  hidden  %-28s pr %d" % (b["id"], b["pr"]))
            continue
        b["x"], b["y"] = r[0], r[1]
        kept.append(r)
        REPORT.append("  %-7s %-28s pr %d%s" % (POS[[(x, y) for x, y in b["cands"]].index((r[0], r[1]))], b["id"], b["pr"], "  KNOCKOUT" if b["knock"] else ""))
        tone = "grey" if b["cleared"] else ("white" if b["kind"] in ("Site", "Gate", "Waystation", "Home") else "white-dim")
        if b["id"] == st.get("selected"):
            tone = "cyan-bright"
        # round 3: the label is anchored on the side that faces its mark, so its lettering (whose real width the
        # estimate only approximates) ends where the rule put it: left edge for right / NE / SE, right edge
        # (translate -100 %) for left / NW / SW, centre (translate -50 %) for below / above
        pos = POS[[(x, y) for x, y in b["cands"]].index((r[0], r[1]))]
        if pos in ("left", "NW", "SW"):
            ax, tx, km = r[2], "translate(-100%,0)", 3
        elif pos in ("below", "above"):
            ax, tx, km = (r[0] + r[2]) / 2, "translate(-50%,0)", 0
        else:
            ax, tx, km = r[0], "", -3
        knock = (";background:%s;padding:0 3px;margin-left:%dpx" % (BG["deep"], km)) if b["knock"] else ""
        lab += t(esc(b["name"].upper()), "caption", tone, raw=True, eid="map-label-" + b["id"], cls="knock" if b["knock"] else "",
                 style="position:absolute;left:%.1fpx;top:%.1fpx%s%s" % (ax, b["y"], (";transform:" + tx) if tx else "", knock))
    # region labels: proposed lowest priority, after every place label; hidden when they meet a kept label or a mark
    regions = ""
    rfs = 30 if larger else 24
    def region(text, wx, wz):
        x, y = v.p(wx, wz)
        w = len(text) * rfs * .6 + 8 * len(text) / 4
        r = (x - w / 2, y - rfs * .6, x + w / 2, y + rfs * .6)
        if (not v.inside((x, y), -20) or any(overlaps(r, k) for k in kept) or any(overlaps(r, d) for d in discs)
                or crossed(r, segs, circles)):
            return ""
        kept.append(r)
        return t(text, "heading", "cyan", style="position:absolute;left:%.1fpx;top:%.1fpx;transform:translate(-50%%,-50%%);letter-spacing:2px" % (x, y))
    if not city_scale:
        regions += region("WARD", 0, 0)
    if v.s < 4:
        regions += region("OUTER BERMS", -330, 10)
    # scale (map-scale: the bar and its words, WorldMapPanel.cs:54-56) on a plate (round 3): CutFrame cuts "0 8 0 0",
    # bg-panel-deep 0.92, 1 cyan-faint, left 8, bottom 8, 28 high (34 Larger Text); the bar a drawn bracket 1.5 white over a 3.5
    # dark under-stroke (WorldMapRenderer's painter), the words data step white
    sb = ('<svg width="%.1f" height="10" style="flex-shrink:0;margin-top:4px"><path d="M2 1 v6 h%.1f v-6" fill="none" stroke="rgba(2,8,9,.6)" stroke-width="3.5"/>'
          '<path d="M2 1 v6 h%.1f v-6" fill="none" stroke="%s" stroke-width="1.5"/></svg>') % (bw + 4, bw, bw, C["white"])
    scale_t = cf('<div class="row" style="height:100%">' + sb + t(mt, "data", "white", cls="map-scale-text", style="margin-left:8px") + "</div>",
                 cuts="0 8 0 0", lw=1, tone="cyan-faint", fill="deep", eid="map-scale",
                 style="position:absolute;left:8px;bottom:8px;height:%dpx;padding:0 10px" % sc_h)
    # north (map-north): a filled disc (bg-panel-deep 0.92, was 0.7) so a trail under it cannot show through the N
    north = ('<div id="map-north" style="position:absolute;right:12px;top:12px;width:30px;height:30px;border:1.5px solid %s;border-radius:50%%;'
             'display:flex;align-items:center;justify-content:center;background:%s">%s</div>' % (C["cyan"], BG["deep"], t("N", "label", "white")))
    # source (map-source) on a plate (round 3): CutFrame cuts "0 0 6 0", bg-panel-deep 0.92, 1 cyan-faint, left 8, top 8, 24 high
    # (30 Larger Text), padding 0 8; caption white-dim
    source = cf(t("SURVEY · 2026-11-19", "caption", "white-dim"), cuts="0 0 6 0", lw=1, tone="cyan-faint", fill="deep", eid="map-source",
                style="position:absolute;left:8px;top:8px;height:%dpx;padding:0 8px;display:flex;align-items:center" % src_h)
    zoom = sheet_hints(larger, pb)
    focus = st.get("focus") == "viewport"
    vp = ('<div id="map-viewport" data-brk data-len="16" data-lw="%s" data-tone="%s" style="position:relative;width:%dpx;height:%dpx;flex-shrink:0;'
          'overflow:hidden;background:%s;border:1px solid %s">' % ("2.5" if focus else "1.5", C["white"] if focus else C["cyan"], VIEW_W, vh, BG["deep"], C["cyan-dim"])
          + '<div id="map-canvas" style="position:absolute;inset:0">' + imgs
          + '<svg id="map-ink" width="%d" height="%d" style="position:absolute;left:0;top:0">%s</svg>' % (VIEW_W, vh, ink)
          + '<svg id="map-marks" width="%d" height="%d" style="position:absolute;left:0;top:0">%s</svg>' % (VIEW_W, vh, marks)
          + "</div>" + '<div id="map-labels" style="position:absolute;inset:0">' + regions + lab + brk + "</div>"
          + scale_t + north + source + zoom + "</div>")
    return vp


def sheet_hints(larger=False, bottom=None):
    """Proposed: the sheet teaches its own verbs on a small plate at its bottom right, above the scale plate's row
    (map-sheet-hints, pickingMode Ignore): WorldMapPanel.cs:108's Pan and Zoom, drawn by RULES 1.1. The footer cannot
    hold them at Larger Text, nor Zoom at normal size; with the keys on screen, RULES 1.3 counts the footer's Pan and
    Zoom as class D."""
    if bottom is None:
        bottom = 48 if larger else 42
    inner = (hint([["←", "→"]], "Pan", "D", mouse="mouse-left").replace('class="hint"', 'class="hint" style="margin-left:0"')
             + hint([["+", "−"]], "Zoom", "D", mouse="mouse-wheel"))
    return cf('<div class="row" style="height:100%">' + inner + "</div>", cuts="8 0 0 0", lw=1, tone="cyan-faint", fill="deep",
              eid="map-sheet-hints", style="position:absolute;right:8px;bottom:%dpx;height:%dpx;padding:0 10px" % (bottom, 40 if larger else 32))


def side(st, vh, larger=False):
    def head(text, ic=None):
        return '<div class="sec-h">' + (icon(ic, 16, "cyan") if ic else "") + t(text, "caption", "cyan") + "</div>"

    def btn(label, key, eid, focus=False):
        inner = t(label, "body", "white") + kc(key)
        return cf(inner, cuts="0 8 0 8", lw=2.5 if focus else 1.5, tone="white" if focus else "cyan-dim",
                  fill="cyan-faint" if focus else "cell", cls="btn", eid=eid, style="flex:1 1 0;min-width:0")
    s = head("YOU ARE", "pin")
    s += t(st["where"], "body", "white", "wrap", eid="map-where", style="margin-bottom:6px")
    if larger:
        s += '<div class="col" style="gap:6px;margin-bottom:12px">' + btn("Centre on me", "C", "map-centre") + btn("Whole sheet", "F", "map-whole") + "</div>"
    else:
        s += '<div class="row" style="gap:8px;margin-bottom:12px">' + btn("Centre on me", "C", "map-centre") + btn("Whole sheet", "F", "map-whole") + "</div>"
    s += head("TRACKED", "objective")
    none = st.get("tracked_title") == "NO MISSION TRACKED"
    s += '<div class="row" style="margin-bottom:2px">' + icon("waypoint", 16, "grey" if none else "amber") \
         + t(st["tracked_title"], "label", "grey" if none else "amber-text", eid="map-tracked-title", style="margin-left:6px") + "</div>"
    s += t(st["tracked_text"], "body", "white-dim" if none else "white", "wrap", eid="map-tracked", style="margin-bottom:6px")
    if not none:
        s += '<div class="row" style="margin-bottom:12px">' + btn("Show on the sheet", "T", "map-centre-tracked", focus=st.get("focus") == "tracked") + "</div>"
    else:
        s += '<div style="height:6px"></div>'
    s += head("IF YOU GO DOWN", "warning")
    s += t(st["respawn_text"], "body", "white-dim", "wrap", eid="map-respawn", style="margin-bottom:12px")
    s += head("PLACES", "map")
    rows = ""
    for g, items in st["places_list"]:
        rows += t(g, "caption", "grey", cls="map-group", style="margin:6px 0 3px")
        for pid, name, kind in items:
            foc = st.get("focus") == pid
            sel = st.get("selected") == pid
            glyph = {"Site": icon("objective", 16, "cyan"), "Waystation": icon("link", 16, "mint"), "Gate": icon("waypoint", 16, "white"),
                     "Home": icon("bed", 16, "white"), "BermsPlace": icon("waypoint", 16, "cyan"), "Landmark": icon("pin", 16, "cyan"),
                     "Shop": icon("trade", 16, "cyan"), "Service": icon("module", 16, "cyan")}[kind]
            rows += cf('<div class="row" style="gap:8px;height:100%">' + glyph + t(name, "body", "white" if (foc or sel) else "white-dim") + "</div>",
                       cuts="0 6 0 6", lw=2.5 if foc else (1.5 if sel else 1), tone="white" if foc else ("cyan" if sel else "none"),
                       fill="cyan-faint" if (foc or sel) else "none", eid="map-place-" + pid, cls="kf" if foc else "",
                       style="height:%dpx;padding:0 8px;margin-bottom:2px" % (32 if larger else 28))
    s += '<div id="map-places-scroll" class="col">' + rows + "</div>"
    return scroll('<div class="col">' + s + "</div>", eid="map-side", at=st.get("side_at", 0),
                  style="width:%dpx;margin-left:16px;height:%dpx;flex-shrink:0" % (SIDE_W, vh))


def body(st, larger=False):
    vh = 389 if larger else 407
    return '<div id="map-panel" class="row" style="align-items:flex-start;height:%dpx">' % vh + map_sheet(st, vh, larger) + side(st, vh, larger) + "</div>"


def hints():
    # WorldMapPanel.cs:108 "Drag / arrows · Pan     Wheel / + − · Zoom     C · You     T · Tracked     M / Esc · Close",
    # drawn by RULES 1.1 and given RULES 1.3 classes: Pan and Zoom D (their keys are on the sheet's own hint plate); C and T D
    # (their keys are on the buttons); the way out (M / Esc) is the shell's own close hint.
    return [hint([["←", "→"]], "Pan", "D", mouse="mouse-left"), hint([["+", "−"]], "Zoom", "D", mouse="mouse-wheel"),
            hint(["C"], "You", "D"), hint(["T"], "Tracked", "D")]
