"""Shared helpers for the apps boards, round 2 (24 Nov 2026): icons from icons.json, the Anchor shell on the fixed
870 x 563 panel (boards/RULES.md section 6, SHOT-v2 section 4), key hints by RULES section 1, scroll views by RULES
section 4, page wrappers and the projection onto a game frame at SHOT-v2 section 3.4's corners.
Everything here is board-only (HTML stand-ins); the kit element each stands for is named in SPEC.md section 0.2."""
import html, json, os

B = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124"
OUT = B + "/boards/apps"
ICONS = json.load(open(B + "/design/vector/icons.json"))

# ------------------------------------------------------------------ the panel (RULES 6; SHOT-v2 4; AnchorTuning.cs)
W, H = 870, 563                      # AnchorTuning.panelWidth 870, surfaceSize aspect 1.544 (AnchorTuning.cs:23, :35)
CUT_X, CUT_Y = 244, 34               # beamCut (0.28, 0.06) (AnchorTuning.cs:39): 244 units along the bottom, 34 up the left
CORNER = 45                          # cornerCut 0.0166 m on a 0.3229 m surface = 44.7 units (AnchorTuning.cs:37)
BODY = {False: (17, 114, 853, 521), True: (17, 128, 853, 517)}   # x0, y0, x1, y1 (RULES 6, Anchor.uss:20-22, :3250-3254)
OUTLINE = [(CORNER, 0), (W - CORNER, 0), (W, CORNER), (W, H - CORNER), (W - CORNER, H), (CUT_X, H), (0, H - CUT_Y), (0, CORNER)]

C = {"cyan": "#8CE6EC", "cyan-bright": "#CFFBFF", "cyan-dim": "#3F7C83", "cyan-faint": "#23444A", "white": "#EEF2EC",
     "white-dim": "#C8DCDF", "grey": "#A2B1B3", "mint": "#6CD9BF", "amber": "#F2AA45", "amber-text": "#F4CF8E",
     "amber-dim": "#9A6E3C", "red": "#F2584C", "red-dim": "#8C2E28", "backing": "#061416", "halo": "#020809"}
BG = {"panel": "rgba(6,20,22,0.84)", "deep": "rgba(6,20,22,0.92)", "cell": "rgba(6,20,22,0.55)", "raised": "rgba(11,38,43,0.7)"}
esc = html.escape


def icon(name, px=22, tone=None, halo=False, extra="", lw=1.5):
    d = ICONS[name]
    tone = C.get(tone, tone) if tone else C["cyan"]
    parts = []
    for p in d["paths"]:
        if p["mode"] == "stroke":
            parts.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="square" stroke-linejoin="miter" stroke-miterlimit="4" vector-effect="non-scaling-stroke"/>'
                         % (p["d"], tone, p.get("width", lw)))
        else:
            parts.append('<path d="%s" fill="%s" fill-rule="%s"/>' % (p["d"], tone, "evenodd" if p.get("rule") == "evenodd" else "nonzero"))
    halo_s = ""
    if halo:
        halo_s = "".join('<path d="%s" fill="none" stroke="rgba(2,8,9,.6)" stroke-width="%s" stroke-linecap="square" vector-effect="non-scaling-stroke"/>' % (p["d"], p.get("width", lw) + 2)
                         for p in d["paths"] if p["mode"] == "stroke")
    return '<svg class="ic" %s width="%g" height="%g" viewBox="0 0 24 24">%s%s</svg>' % (extra, px, px, halo_s, "".join(parts))


def icon_paths(name, tone):
    tone = C.get(tone, tone)
    out = ""
    for p in ICONS[name]["paths"]:
        if p["mode"] == "stroke":
            out += '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="square"/>' % (p["d"], tone, p.get("width", 1.5))
        else:
            out += '<path d="%s" fill="%s" fill-rule="%s"/>' % (p["d"], tone, "evenodd" if p.get("rule") == "evenodd" else "nonzero")
    return out


MARK_A = "M 0 36 L 23.76 0 L 33.76 0 L 57.52 36 L 46.52 36 L 28.76 9.09 L 11 36 Z"
MARK_ACC = "M 28.76 22.2 L 34.3 30.6 L 23.22 30.6 Z"


def anchor_mark():
    return ('<svg class="mark" viewBox="0 0 57.52 36" preserveAspectRatio="xMidYMid meet"><path d="%s" fill="%s"/><path d="%s" fill="%s"/></svg>'
            % (MARK_A, C["cyan-bright"], MARK_ACC, C["amber"]))


def t(text, step="body", tone=None, cls="", style="", eid=None, raw=False):
    c = "t t-" + step + (" tone-" + tone if tone else "") + (" " + cls if cls else "")
    return '<div class="%s"%s%s>%s</div>' % (c, ' id="%s"' % eid if eid else "", ' style="%s"' % style if style else "", text if raw else esc(text))


def kc(text, cls=""):
    """KeyCap (RULES 1.1): 22 high, glyph caption 14 caps 600 white, outline white-dim."""
    return '<span class="kc%s">%s</span>' % (" " + cls if cls else "", esc(text))


def cf(inner, cuts="6 6 6 6", lw=1.5, tone="cyan-dim", fill="none", cls="", style="", eid=None, marks=False, open_=None, tag="div", attrs=""):
    tone_c = C.get(tone, tone) if tone else "none"
    fill_c = BG.get(fill, C.get(fill, fill))
    return '<%s data-cf data-cuts="%s" data-lw="%s" data-tone="%s" data-fill="%s"%s%s class="%s" style="%s"%s%s>%s</%s>' % (
        tag, cuts, lw, tone_c, fill_c, " data-marks" if marks else "", ' data-open="%s"' % open_ if open_ else "",
        cls, style, ' id="%s"' % eid if eid else "", (" " + attrs) if attrs else "", inner, tag)


def scroll(inner, eid=None, cls="", style="", at=0, content_style=""):
    """A vertical ScrollView (RULES 4): viewport + content; boards.js draws the track (3 wide cyan-faint, dragger 3 wide
    cyan-dim, at least 40 long) only when the content is taller than the viewport. at: 0 (top), 'end', 'focus' (the
    element with class kf kept in view, UiNavigation.KeepFocusVisible) or a number of units scrolled."""
    return ('<div class="sv%s"%s data-at="%s" style="%s"><div class="sv-c" style="%s">%s</div></div>'
            % (" " + cls if cls else "", ' id="%s"' % eid if eid else "", at, style, content_style, inner))


# ------------------------------------------------------------------ key hints (RULES 1)
def hint(keys, label, cls="B", mouse=None, sep="/", eid=None):
    """One hint. keys: list of caps; alternatives are written with sep '/' (chords '+'); a pair of directions is a
    sub-list (adjacent caps 4 apart, no sign). mouse: 'mouse-left' / 'mouse-wheel' drawn before the caps as an
    alternative. cls: the RULES 1.3 drop class (A way out, B named verbs, C other keys, D keys shown on screen, E
    navigation)."""
    parts = []
    if mouse:
        parts.append('<span class="mi">%s</span>' % icon(mouse, 20, "white-dim"))
    for k in keys:
        if isinstance(k, (list, tuple)):
            parts.append('<span class="pair">' + "".join(kc(x) for x in k) + "</span>")
        else:
            parts.append(kc(k))
    s = ('<span class="sep">%s</span>' % esc(sep)).join(parts)
    return '<div class="hint" data-cls="%s"%s>%s<span class="w">%s</span></div>' % (cls, ' id="%s"' % eid if eid else "", s, esc(label))


BAR = [("inventory", "INVENTORY", "lattice-app-inventory"), ("equipment", "EQUIPMENT", "lattice-app-equipment"),
       ("implants", "IMPLANTS", "lattice-app-implants"), ("stats", "STATS", "lattice-app-stats"),
       ("craft", "CRAFT", "lattice-app-craft"), ("map", "MAP", "lattice-app-map"), ("journal", "JOURNAL", "lattice-app-journal"),
       ("diagnostics", "DIAGNOSTICS", "lattice-app-lattice"), ("assistant", "ASSISTANT", "lattice-app-slate")]
APPKEY = {"map": "M", "journal": "J", "assistant": "L"}


def notice_html(notice):
    """The notice line (RULES 3 and 7): icon + tone pair, no ellipsis. notice = (kind, text); kind 'info' or 'refused'."""
    if not notice:
        return ""
    kind, text = notice
    ic = icon("info", 16, "cyan") if kind == "info" else icon("warning", 16, "amber")
    tone = "white" if kind == "info" else "amber-text"
    return '<div class="notice" id="modal-notice">' + ic + t(text, "caption", tone, style="margin-left:6px") + "</div>"


def shell(app, body, hints, telemetry="LINK DEGRADED · OUTER BERMS · 17:00", ncu="NCU 2 / 6", credits="200",
          carry="12.6 / 30 kg", over=False, notice=None, focus_bar=None, larger=False):
    name = dict((a, l) for a, l, _ in BAR)[app]
    hdr = ('<div class="hdr" id="lattice-status">'
           + cf(anchor_mark() + '<span class="chip-key" id="anchor-app-key">%s</span>' % esc(APPKEY[app])
                + t("//", "title", "cyan", cls="rule") + t("ANCHOR", "value", "cyan", cls="brand", eid="anchor-brand")
                + t(name, "value", "white", "glow-white", eid="anchor-app-name"),
                cuts="0 30 0 0", lw=1, tone="cyan-faint", fill="panel", cls="plate")
           + '<div class="status" id="anchor-status">' + t(telemetry.replace(" · ", " · "), "caption", "white-dim", eid="anchor-telemetry")
           + t(ncu, "caption", "cyan", eid="anchor-capacity") + "</div></div>")
    close = '<div class="closebox" id="close">' + icon("close", 16, "cyan-bright") + "</div>"
    entries = ""
    for i, (ic, label, eid) in enumerate(BAR):
        on = ic == app
        foc = focus_bar == ic
        last = i == len(BAR) - 1
        show_label = on or not larger      # Larger Text: FitBar's icon mode (inactive entries icon only)
        inner = icon(ic, 28, "cyan-bright" if on else "cyan") + (
            t(label, "caption", "white" if (on or foc) else "white-dim", "bl glow-white" if on else "bl") if show_label else "")
        div = "" if (on or last or (i + 1 < len(BAR) and BAR[i + 1][0] == app)) else " divr"
        entries += cf(inner, cuts="8 8 8 8", lw=2.5 if foc else 1.5, tone="white" if foc else ("cyan" if on else "none"),
                      fill="cyan-faint" if on else "none", cls="entry" + div + (" on" if on else ""), eid=eid)
    bar = cf(entries, cuts="10 10 0 0", lw=1, tone="cyan-faint", fill="panel", cls="bar", eid="lattice-dock")
    hint_s = "".join(hint(*h) if isinstance(h, tuple) else h for h in hints)
    close_hint = hint([APPKEY[app], "Esc"], "Close", "A", eid="anchor-close-hint")
    carry_s = carry + (" OVER" if over else "")
    ftr = cf('<div class="stat" id="anchor-credit-group">' + icon("credits", 18, "amber") + t(credits, "data", "amber-text", eid="anchor-credits") + "</div>"
             + '<div class="stat%s" id="anchor-carry-group">' % (" over" if over else "") + icon("carry", 18, "amber" if over else "cyan")
             + t(carry_s, "data", "amber-text" if over else "white", eid="anchor-carry") + "</div>"
             + '<div class="hints" id="anchor-hints">' + hint_s + "</div>" + close_hint,
             cuts="0 0 33 0", lw=1, tone="cyan-faint", fill="panel", cls="ftr", eid="anchor-footer", open_="bottom")
    x0, y0, x1, y1 = BODY[larger]
    body_s = '<div class="body" id="modal-scroll-host" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx">%s</div>' % (x0, y0, x1 - x0, y1 - y0, body)
    return hdr + close + bar + notice_html(notice) + body_s + ftr


def outline_points(inset=0.0):
    return " ".join("%g,%g" % p for p in OUTLINE)


def holo_svg(night=False):
    # Stand-in for the Ashfall/Anchor Hologram shader: backing #0B2126 at backingDay 0.84 / backingNight 0.68
    # (AnchorTuning.cs:143-145), the 2 px edge with the 45-unit corner cuts at TL, TR and BR (cornerCut) and the beam's
    # cut at the bottom-left (beamCut 0.28 x 0.06).
    a = 0.68 if night else 0.84
    ps = outline_points()
    return ('<svg class="ws-holo" viewBox="0 0 %d %d" width="%d" height="%d">'
            '<polygon points="%s" fill="rgba(11,33,38,%s)"/>'
            '<polygon points="%s" fill="none" stroke="#27C6CB" stroke-opacity=".35" stroke-width="6"/>'
            '<polygon points="%s" fill="none" stroke="#C9FFFF" stroke-width="2"/></svg>') % (W, H, W, H, ps, a, ps, ps)


def workspace(app, body, hints, night=False, larger=False, bg=True, **kw):
    cls = "ws" + (" af-larger-text" if larger else "")
    bgi = ('<div class="ws-bg" style="background-image:url(\'../assets/bg-%s-rect.png\')"></div>' % ("night" if night else "day")) if bg else ""
    clip = "polygon(%s)" % ", ".join("%gpx %gpx" % p for p in OUTLINE)
    return ('<div class="%s">%s%s<div class="ws-clip" style="clip-path:%s">%s</div></div>'
            % (cls, bgi, holo_svg(night), clip, shell(app, body, hints, larger=larger, **kw)))


def page(title, inner, w, h, extra_css="", check=False):
    # check pages live in html/check/ and resolve every relative URL from html/ (base); boards.js then outlines in red
    # any single-line text that is cut, any text cut by a box that does not scroll, lettering under 14 units, and
    # anything the player reads under the beam's cut (RULES 4, 6).
    pre = '<base href="../"><script>window.AF_CHECK=1</script>' if check else ""
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">%s<title>%s</title>'
            '<link rel="stylesheet" href="../apps.css"><style>%s</style></head>'
            '<body><div class="board" style="width:%dpx;height:%dpx">%s</div><script src="../boards.js"></script></body></html>'
            % (pre, esc(title), extra_css, w, h, inner))


# ------------------------------------------------------------------ projection onto a game frame (in-context boards)
# SHOT-v2 section 3.4, virtual corners at 1920 x 1080: TL (910.7, 145.9), TR (1752.4, 116.7), BR (1753.1, 674.5),
# BL (896.6, 644.9).
QUAD = [(910.7, 145.9), (1752.4, 116.7), (1753.1, 674.5), (896.6, 644.9)]


def homography(src, dst):
    A, b = [], []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    n = 8
    M = [A[i] + [b[i]] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [M[r][k] - f * M[c][k] for k in range(n + 1)]
    return [M[i][n] / M[i][i] for i in range(n)] + [1.0]


def matrix3d():
    h = homography([(0, 0), (W, 0), (W, H), (0, H)], QUAD)
    h00, h01, h02, h10, h11, h12, h20, h21, h22 = h
    return "matrix3d(%s)" % ",".join("%.9g" % v for v in [h00, h10, 0, h20, h01, h11, 0, h21, 0, 0, 1, 0, h02, h12, 0, h22])


def context_page(title, ws_html, frame):
    inner = ('<div class="ctx" style="background-image:url(\'../assets/%s\')"></div>' % frame
             + '<div style="position:absolute;left:0;top:0;transform:%s;transform-origin:0 0">%s</div>' % (matrix3d(), ws_html))
    return page(title, inner, 1920, 1080)


BOARDS = []      # (name, width, height) of every board written in this run


def write(name, title, inner, w=W, h=H, extra_css=""):
    os.makedirs(OUT + "/html/check", exist_ok=True)
    with open(OUT + "/html/" + name + ".html", "w", encoding="utf-8") as f:
        f.write(page(title, inner, w, h, extra_css))
    with open(OUT + "/html/check/" + name + ".html", "w", encoding="utf-8") as f:
        f.write(page(title, inner, w, h, extra_css, check=True))
    BOARDS.append((name, w, h))
    return name
