"""HTML stand-ins for the design kit's elements (KIT.md), for the bench boards.

Each function returns an HTML string. Frames, icons, brackets and meters are inline SVG or plain boxes standing in for the
kit's drawn elements (CutFrame, AshfallIcon, Bracket, LineMeter, SegmentMeter, KeyCap); colours are the palette in
design/tokens.json. Paths for icons come from design/vector/icons.json unchanged.
"""
import html, json, os

DESIGN = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/design"
ICONS = json.load(open(os.path.join(DESIGN, "vector/icons.json")))
WORDMARK = json.load(open(os.path.join(DESIGN, "vector/wordmark.json")))
ART = "../../../../unity/AthenHill/Assets/AthenHill/UI/Art/"   # real item pictures, relative to a board

P = {  # palette (design/tokens.json)
    "cyan": "#8CE6EC", "cyan-bright": "#CFFBFF", "cyan-dim": "#3F7C83", "cyan-faint": "#23444A", "white": "#EEF2EC",
    "white-dim": "#C8DCDF", "grey": "#A2B1B3", "mint": "#6CD9BF", "amber": "#F2AA45", "amber-text": "#F4CF8E",
    "amber-dim": "#9A6E3C", "red": "#F2584C", "red-dim": "#8C2E28", "backing": "#061416", "backing-raised": "#0B262B",
    "halo": "#020809",
}
FILL = {"bg-panel": ("#061416", .84), "bg-panel-deep": ("#061416", .92), "bg-cell": ("#061416", .55), "bg-raised": ("#0B262B", .7)}


def esc(s):
    return html.escape(str(s), quote=False)


def tone(spec):
    """'cyan-dim' or 'cyan-dim/0.6' -> (hex, alpha)."""
    if spec is None:
        return None, 0
    if spec in FILL:
        return FILL[spec]
    if "/" in spec:
        n, a = spec.split("/")
        return P.get(n, n), float(a)
    return P.get(spec, spec), 1.0


def cut_path(w, h, cuts, lw, notch=None, notch_depth=6):
    tl, tr, br, bl = cuts
    i = lw / 2.0
    pts = []
    if notch:
        pts += [(i + tl, i), (i + notch, i), (i + notch + notch_depth, i + notch_depth), (w - i - tr, i + notch_depth), (w - i, i + notch_depth + tr)]
    else:
        pts += [(i + tl, i), (w - i - tr, i), (w - i, i + tr)]
    pts += [(w - i, h - i - br), (w - i - br, h - i), (i + bl, h - i), (i, h - i - bl), (i, i + tl)]
    return "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + " Z"


def parse_cuts(cut=6, corners="all", cuts=None):
    if cuts is not None:
        return tuple(cuts)
    if corners == "all":
        return (cut, cut, cut, cut)
    if corners == "none":
        return (0, 0, 0, 0)
    names = corners.split()
    return tuple(cut if n in names else 0 for n in ("tl", "tr", "br", "bl"))


def cutframe_svg(w, h, cuts=(6, 6, 6, 6), lw=1.5, line="cyan-dim", fill=None, marks=False, mark_len=12, mark_tone="cyan",
                 notch=None, notch_depth=6, halo=False, open_side=None):
    """The CutFrame drawing (kit element), as an SVG covering the border box."""
    d = cut_path(w, h, cuts, lw, notch, notch_depth)
    out = [f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="pointer-events:none">']
    if fill:
        c, a = tone(fill)
        out.append(f'<path d="{d}" fill="{c}" fill-opacity="{a}"/>')
    lc, la = tone(line)
    if lc and la > 0:
        if halo:
            out.append(f'<path d="{d}" fill="none" stroke="{P["halo"]}" stroke-opacity="{0.6 * la:.2f}" stroke-width="{lw + 2}"/>')
        out.append(f'<path d="{d}" fill="none" stroke="{lc}" stroke-opacity="{la}" stroke-width="{lw}" stroke-linejoin="miter"/>')
    if marks:
        mc, ma = tone(mark_tone)
        tl, tr, br, bl = cuts
        i = lw / 2
        L = mark_len
        m = []
        m.append(f"M{i} {i + tl + L} L{i} {i + tl} L{i + tl} {i} L{i + tl + L} {i}")
        m.append(f"M{w - i - tr - L} {i} L{w - i - tr} {i} L{w - i} {i + tr} L{w - i} {i + tr + L}")
        m.append(f"M{w - i} {h - i - br - L} L{w - i} {h - i - br} L{w - i - br} {h - i} L{w - i - br - L} {h - i}")
        m.append(f"M{i + bl + L} {h - i} L{i + bl} {h - i} L{i} {h - i - bl} L{i} {h - i - bl - L}")
        out.append(f'<path d="{" ".join(m)}" fill="none" stroke="{mc}" stroke-opacity="{ma}" stroke-width="{max(lw, 2)}"/>')
    out.append("</svg>")
    return "".join(out)


def frame(x, y, w, h, inner="", cls="", style="", **kw):
    """An absolutely placed CutFrame with content laid out inside (flex column by default)."""
    return (f'<div class="abs {cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{style}">'
            f'{cutframe_svg(w, h, **kw)}<div class="inner">{inner}</div></div>')


def box(w, h, inner="", cls="", style="", **kw):
    """A CutFrame in flow (relative), fixed size."""
    return (f'<div class="rel {cls}" style="width:{w}px;height:{h}px;flex:none;{style}">'
            f'{cutframe_svg(w, h, **kw)}<div class="inner">{inner}</div></div>')


def icon(name, size=22, color="cyan", halo=False, line=1.5, style="", cls=""):
    data = ICONS[name]
    vb = data.get("viewBox", 24)
    c, a = tone(color)
    sw = line * vb / size
    parts = []
    for p in data["paths"]:
        if p["mode"] == "stroke":
            if halo:
                parts.append(f'<path d="{p["d"]}" fill="none" stroke="{P["halo"]}" stroke-opacity="0.6" stroke-width="{sw + 2 * vb / size:.3f}" stroke-linecap="square"/>')
            parts.append(f'<path d="{p["d"]}" fill="none" stroke="{c}" stroke-opacity="{a}" stroke-width="{sw:.3f}" stroke-linecap="square" stroke-linejoin="miter"/>')
        else:
            parts.append(f'<path d="{p["d"]}" fill="{c}" fill-opacity="{a}"/>')
    return (f'<svg class="ico {cls}" width="{size}" height="{size}" viewBox="0 0 {vb} {vb}" '
            f'style="position:relative;flex:none;overflow:visible;{style}">{"".join(parts)}</svg>')


def keycap(text, tone_name="white-dim", cls=""):
    """KeyCap (RULES.md 1.1): 22 high (28 at Larger Text), outline 1.5 in the tone (white-dim), glyph white caps 600 at
    the caption step 14 (18 at Larger Text)."""
    c, _ = tone(tone_name)
    return f'<span class="keycap {cls}" style="border-color:{c}">{esc(text)}</span>'


MOUSE = {"ml": "mouse-left", "mr": "mouse-right", "mw": "mouse-wheel"}


def hint_keys(tokens, larger=False, cap_tone="white-dim"):
    """The keys of one hint (RULES.md 1.1). tokens: key names; '/' alternatives, '+' chords, '–' ranges (4 either side,
    in the word's face); 'ml' 'mr' 'mw' the kit's mouse icons at 20 (25 Larger Text) in place of a cap; two caps with no
    sign between them are a pair, 4 apart."""
    out = []
    prev = None
    for t in tokens:
        if t in ("/", "+", "–"):
            out.append(f'<span class="hint-sep">{t}</span>')
        else:
            if prev is not None and prev not in ("/", "+", "–"):
                out.append('<span style="width:4px;flex:none"></span>')
            if t in MOUSE:
                out.append(icon(MOUSE[t], 25 if larger else 20, "white-dim"))
            else:
                out.append(keycap(t, cap_tone))
        prev = t
    return "".join(out)


def hint(tokens, word, larger=False, word_tone="white-dim", cap_tone="white-dim", word_first=None):
    """One hint: its keys, 8, the word (text face 400 at the count size 16, 20 Larger Text). word_first: a word the game
    writes before the key ("Hold" Backspace)."""
    pre = f'<span class="hint-word t-{word_tone}" style="margin-right:8px">{esc(word_first)}</span>' if word_first else ""
    return (f'<span class="row hint">{pre}{hint_keys(tokens, larger, cap_tone)}'
            f'<span class="hint-word t-{word_tone}" style="margin-left:8px">{esc(word)}</span></span>')


def hints_row(items, larger=False, word_tone="white-dim", gap=24):
    """[(tokens, word)] -> hints 24 apart (RULES.md 1.1), in the order the game writes them."""
    parts = []
    for i, it in enumerate(items):
        tokens, word = it[0], it[1]
        first = it[2] if len(it) > 2 else None
        parts.append(f'<span class="row" style="margin-left:{gap if i else 0}px">{hint(tokens, word, larger, word_tone, word_first=first)}</span>')
    return '<div class="row">' + "".join(parts) + "</div>"


def keys_row(pairs, gap=24, tone_name="white-dim", label_cls=None, larger=False):
    """Compatibility: [(keys list, label)] -> hints_row (RULES.md 1.1)."""
    return hints_row(pairs, larger=larger, gap=gap)


def focus_marks(w, h, outline=False, bar_x=4, bar_h=20, bar=True, br_len=8, br_line=1.0, br_tone="cyan"):
    """The station focus look (RULES.md 2.2): a 2.5 x 20 cyan-bright bar centred on the label and Bracket corners
    (length 8, line 1, cyan) on the border box. Where the element draws its own outline (a button, a selected row) the
    brackets stand 3 px outside it (Bracket inset -3) so they stay visible."""
    k = 3 if outline else 0
    out = ""
    if bar:
        out += (f'<div class="abs" style="left:{bar_x}px;top:{(h - bar_h) / 2:.1f}px;width:2.5px;height:{bar_h}px;'
                f'background:{P["cyan-bright"]};z-index:3"></div>')
    out += (f'<div class="abs" style="left:{-k}px;top:{-k}px;width:{w + 2 * k}px;height:{h + 2 * k}px;z-index:3">'
            f'{brackets(w + 2 * k, h + 2 * k, br_len, br_line, br_tone, halo=False)}</div>')
    return out


def arc_segments(x, y, w, h, side="left", value=1.0, blocks=14, ring_gap=12, tone_ring="cyan-dim", on="cyan", off="cyan-faint"):
    """ArcSegments stand-in: two concentric arcs bulging toward `side` across the element's height (outer 1 px, inner
    2 px), with `blocks` segments between them lit from the top by `value` (kit ArcSegments: ring-weights "1 2",
    block-gap 3, value)."""
    rc, _ = tone(tone_ring)
    oc, _ = tone(on)
    fc, _ = tone(off)
    import math
    s = -1 if side == "left" else 1
    x0 = w if side == "left" else 0      # the arcs' chord sits on the panel side
    bulge_o, bulge_i = w - 2, w - 2 - ring_gap

    def pt(t, bulge):   # t 0..1 down the chord
        yy = t * h
        xx = x0 + s * bulge * math.sin(math.pi * t)
        return xx, yy

    def path(bulge, t0=0.0, t1=1.0, n=40):
        pts = [pt(t0 + (t1 - t0) * i / n, bulge) for i in range(n + 1)]
        return "M" + " L".join(f"{a:.1f} {b:.1f}" for a, b in pts)
    out = [f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="overflow:visible">']
    hc = P["halo"]
    # halo="true" (over the scene): a dark under-stroke 2 px wider under every line and block
    out.append(f'<path d="{path(bulge_o, 0.03, 0.97)}" fill="none" stroke="{hc}" stroke-opacity="0.6" stroke-width="3"/>')
    out.append(f'<path d="{path(bulge_i, 0.06, 0.94)}" fill="none" stroke="{hc}" stroke-opacity="0.6" stroke-width="4"/>')
    out.append(f'<path d="{path((bulge_o + bulge_i) / 2, 0.12, 0.88)}" fill="none" stroke="{hc}" stroke-opacity="0.6" stroke-width="8"/>')
    out.append(f'<path d="{path(bulge_o, 0.03, 0.97)}" fill="none" stroke="{rc}" stroke-width="1"/>')
    out.append(f'<path d="{path(bulge_i, 0.06, 0.94)}" fill="none" stroke="{rc}" stroke-width="2"/>')
    lit = round(value * blocks)
    span0, span1 = 0.12, 0.88
    for i in range(blocks):
        a = span0 + (span1 - span0) * i / blocks + 0.006
        b = span0 + (span1 - span0) * (i + 1) / blocks - 0.006
        mid = (bulge_o + bulge_i) / 2
        pts = [pt(a, mid - 3), pt(b, mid - 3), pt(b, mid + 3), pt(a, mid + 3)]
        d = "M" + " L".join(f"{p[0]:.1f} {p[1]:.1f}" for p in pts) + " Z"
        out.append(f'<path d="{d}" fill="{oc if i < lit else fc}"/>')
    out.append("</svg>")
    return f'<div class="abs" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">{"".join(out)}</div>'


def line_meter(w, value, tone_name="cyan", track="cyan-faint", thick=4, tick=True, band=None, band_tone="mint", hatch=False, level=None):
    """LineMeter stand-in; band=(lo, hi) draws an acceptance band (the bench gauge composite)."""
    c, _ = tone(tone_name)
    tc, ta = tone(track)
    h = max(thick + 8, 12)
    y = (h - thick) / 2
    out = [f'<div class="rel" style="width:{w}px;height:{h}px;flex:none">']
    out.append(f'<div class="abs" style="left:0;top:{y}px;width:{w}px;height:{thick}px;background:{tc};opacity:{ta if ta < 1 else .9}"></div>')
    if band:
        lo, hi = band
        bc, _ = tone(band_tone)
        out.append(f'<div class="abs" style="left:{lo * w:.1f}px;top:0;width:{(hi - lo) * w:.1f}px;height:{h}px;'
                   f'background:{bc}55;border-left:2px solid {bc};border-right:2px solid {bc};box-sizing:border-box"></div>')
    out.append(f'<div class="abs" style="left:0;top:{y}px;width:{value * w:.1f}px;height:{thick}px;background:{c}"></div>')
    if hatch:
        out.append(f'<div class="abs hatch" style="left:{value * w:.1f}px;top:{y}px;width:{(1 - value) * w:.1f}px;height:{thick}px"></div>')
    if tick:
        out.append(f'<div class="abs" style="left:{max(0, value * w - 1.5):.1f}px;top:{y - 4}px;width:3px;height:{thick + 8}px;background:{P["cyan-bright"] if tone_name == "cyan" else c}"></div>')
    out.append("</div>")
    return "".join(out)


def pips(n, filled, size=(10, 6), gap=2, on="cyan", off="cyan-faint", hollow_short=True):
    """SegmentMeter stand-in: one segment per unit asked for; units still needed are hollow (not colour alone)."""
    oc, _ = tone(on)
    fc, _ = tone(off)
    w, h = size
    out = ['<span class="row" style="flex:none">']
    for i in range(n):
        if i < filled:
            out.append(f'<span style="display:block;width:{w}px;height:{h}px;margin-right:{gap}px;background:{oc}"></span>')
        else:
            out.append(f'<span style="display:block;width:{w}px;height:{h}px;margin-right:{gap}px;border:1.5px solid {P["amber"]};box-sizing:border-box"></span>')
    out.append("</span>")
    return "".join(out)


def brackets(w, h, length=12, lw=1.5, color="amber", halo=True):
    c, _ = tone(color)
    L = length
    i = lw / 2
    d = (f"M{i} {L} L{i} {i} L{L} {i} M{w - L} {i} L{w - i} {i} L{w - i} {L} "
         f"M{w - i} {h - L} L{w - i} {h - i} L{w - L} {h - i} M{L} {h - i} L{i} {h - i} L{i} {h - L}")
    hal = f'<path d="{d}" fill="none" stroke="{P["halo"]}" stroke-opacity=".6" stroke-width="{lw + 2}"/>' if halo else ""
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">{hal}<path d="{d}" fill="none" stroke="{c}" stroke-width="{lw}"/></svg>'


def art(name, size, style=""):
    """A real item picture: UI/Art/<name>.png, or assets/<name>.png for cells cut from UI/EquipmentIcons.png."""
    src = f"assets/{name}.png" if name.startswith("equipment-") else f"{ART}{name}.png"
    return f'<img src="{src}" width="{size}" height="{size}" style="object-fit:contain;flex:none;{style}">'
