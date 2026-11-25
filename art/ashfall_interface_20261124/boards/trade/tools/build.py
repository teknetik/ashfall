#!/usr/bin/env python3
"""Writes the trade area's board pages (boards/trade/*.html), second round (24 Nov 2026), from the game's own data:
item names, prices, weights, stacks, descriptions and icons from CityCatalog.asset (work/data.json, made by
work/extract.py), the counters' titles and stock rules from the NPC definitions, recipes from WardCrafting.asset,
modifiers from CharacterCatalog.asset, strings from MerchantPanel.cs, LootPanel.cs, StashPanel.cs, RestPanel.cs,
GameSession.cs, ShopModel.cs, ItemFacts.cs, ItemDetailsView.cs and CityHud.cs. The player's state on each board is a
plausible save made of real items; every derived number is computed here with the game's own formulas. SPEC.md cites
the sources and boards/RULES.md the shared rules (hints, focus, refusals, overflow).
Also writes the overlays' falloff textures (tex/vig-*.png, ImageMagick). Run: python3 -I tools/build.py"""
import html, json, os, subprocess

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # boards/trade
D = json.load(open(os.path.join(HERE, "work", "data.json")))
IT = {i["id"]: i for i in D["items"]}
ICONFILES = json.load(open(os.path.join(HERE, "work", "icons.json")))
VEC = json.load(open(os.path.join(HERE, "..", "..", "design", "vector", "icons.json")))
A = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill"
SPRITE = {"equipment-helmet-icon": "left top", "equipment-vest-icon": "center top", "equipment-gloves-icon": "right top",
          "equipment-legs-icon": "left bottom", "equipment-boots-icon": "center bottom", "equipment-neural-icon": "right bottom"}
RARITY = ["Common", "Uncommon", "Rare"]
esc = html.escape
BOARDS = []


def rel(p):
    return os.path.relpath(p, HERE)


def ic(name, size="s", cls="", style=""):
    spec = VEC[name]; vb = spec.get("viewBox", 24)
    parts = []
    for p in spec["paths"]:
        if p.get("mode") == "fill":
            parts.append(f'<path d="{p["d"]}" fill="currentColor" fill-rule="evenodd"/>')
        else:
            parts.append(f'<path d="{p["d"]}" fill="none" stroke="currentColor" stroke-width="{p.get("width", 1.5)}" '
                         f'stroke-linecap="square" stroke-linejoin="miter"/>')
    st = f' style="{style}"' if style else ""
    return f'<svg class="ic ic-{size} {cls}" viewBox="0 0 {vb} {vb}"{st}>{"".join(parts)}</svg>'


def pic(iid):
    cls = IT[iid]["icon"] or "pack-icon"
    if cls in SPRITE:
        return (f'background-image:url({rel(A + "/UI/EquipmentIcons.png")});background-size:300% 200%;'
                f'background-position:{SPRITE[cls]};')
    f = ICONFILES.get(cls, ICONFILES["pack-icon"])["file"]
    return f"background-image:url({rel(f)});"


def name(iid):
    return IT[iid]["name"]


def cr(n):
    return f"{n:,} cr"


def kg(x, fmt="0.##"):
    return f"{x:.1f}" if fmt == "0.0" else f"{x:.2f}".rstrip("0").rstrip(".")


def cf(cls="", cut=None, cuts=None, tone="cyan-dim", fill="none", lw=1.5, marks=False, mark_tone="cyan", mark_len=12,
       halo=False, style="", inner="", attrs="", notch=None, tag="div"):
    a = f' class="cf {cls}"'
    a += f' data-cuts="{cuts}"' if cuts else f' data-cut="{cut if cut is not None else 6}"'
    a += f' data-tone="{tone}" data-fill="{fill}" data-lw="{lw}"'
    if marks: a += f' data-marks="1" data-mark-tone="{mark_tone}" data-mark-len="{mark_len}"'
    if halo: a += ' data-halo="1"'
    if notch: a += f' data-notch="{notch[0]}" data-notch-depth="{notch[1]}"'
    if style: a += f' style="{style}"'
    return f"<{tag}{a}{attrs}>{inner}</{tag}>"


# ------------------------------------------------------------------------------------------------ RULES.md parts
def brk(size=8, hl=False, out=False):
    c = f"brk b{size}" + (" hl" if hl else "") + (" out3" if out else "")
    return f'<span class="{c}"><i class="tl"></i><i class="tr"></i><i class="bl"></i><i class="br"></i></span>'


def key(k, cls=""):
    return f'<span class="key {cls}">{esc(k)}</span>'


def hint(spec, word, first=False, m=None):
    """spec tokens: a key name, '@mouse-left' (kit icon in place of a cap), '/' alternatives, '+' chords; two keys in a
    row are a pair (4 apart, no sign). RULES.md 1.1."""
    out, prev_key = [], False
    for t in spec:
        if t in ("/", "+", "–"):
            out.append(f'<span class="sep">{t}</span>'); prev_key = False
        elif t.startswith("@"):
            out.append(ic(t[1:], cls="mouse")); prev_key = False
        else:
            out.append(key(t, "pair" if prev_key else "")); prev_key = True
    mm = f' data-m="{m}"' if m else ""
    return f'<div class="hint{" first" if first else ""}">{"".join(out)}<span class="w"{mm}>{esc(word)}</span></div>'


def close_hint(state="", first=False, m=None):
    """#close drawn as a hint (RULES 1.2): a Button holding KeyCap 'Esc' and the word 'Close'."""
    b = brk(6, hl=True) if state == "focus" else ""
    mm = f' data-m="{m}"' if m else ""
    return (f'<div class="hint btnhint {state}{" first" if first else ""}" id="close">{key("Esc")}'
            f'<span class="w"{mm}>Close</span>{b}</div>')


def hints(items, cls=""):
    return f'<div class="hints {cls}">{"".join(items)}</div>'


def reason(text, kind="info", m=None):
    """RULES 3: under a control. kind: info (info, cyan icon, quiet text), lock (unavailable), warn (refused),
    check (a state with its own icon)."""
    icon = {"info": "info", "lock": "lock", "warn": "warning", "check": "check"}[kind]
    cls = "bad" if kind in ("lock", "warn") else "info"
    mm = f' data-m="{m}"' if m else ""
    return f'<div class="reason {cls}">{ic(icon, "s")}<span class="t"{mm}>{esc(text)}</span></div>'


def notice(text, refused=False, m=None):
    mm = f' data-m="{m}"' if m else ""
    return (f'<div class="notice{" refused" if refused else ""}" id="modal-notice">'
            f'{ic("warning" if refused else "info", "s")}<span class="t"{mm}>{esc(text)}</span></div>')


def btn(label, keycap=None, primary=False, enabled=True, focus=False, lead=None, cls="", lead_off=None, ident=""):
    """Buttons (CutFrame cut 6). Unavailable (RULES 3): 0.45, the leading icon becomes `lock` (or `lead_off`), the
    KeyCap goes, no focus. Focus (RULES 2.2): bar, Bracket 8, white lettering."""
    inner = ""
    if not enabled:
        inner += ic(lead_off or "lock", "s", "lead")
    else:
        if keycap: inner += key(keycap)
        if lead: inner += ic(lead, "s", "lead")
    inner += f'<span class="t-label">{esc(label)}</span>'
    if focus and enabled:
        inner += '<i class="fbar"></i>' + brk(8, out=True)
    tone, fill = ("cyan", "cyan-dim/0.55") if primary else ("cyan-dim", "bg-raised")
    c = "btn" + (" primary" if primary else "") + ("" if enabled else " off") + (" focus" if focus and enabled else "") + (" " + cls if cls else "")
    idattr = f' id="{ident}"' if ident else ""
    return cf(cls=c, cut=6, tone=tone, fill=fill, lw=1.5, inner=inner, attrs=idattr)


def lm(fill, state="", width=None):
    f = max(0.0, min(1.0, fill))
    st = f' style="width:{width}px"' if width else ""
    mk = f'<div class="mk" style="left:{f * 100:.1f}%;margin-left:-4px"></div>' if state == "low" else ""
    return (f'<div class="lm {state}"{st}><div class="tr"></div><div class="fi" style="width:{f * 100:.1f}%"></div>'
            f'<div class="tk" style="left:{f * 100:.1f}%;margin-left:-1px"></div>{mk}</div>')


def fmt_w(w, cap):
    capt = f"{cap:.1f}".rstrip("0").rstrip(".")
    return f"{w:.1f} / {capt} kg" + ("  OVER" if w > cap + 1e-9 else "")


def packline(slots, cap, pw, storage, cw, ccap, title=True, m=None):
    f = pw / storage
    st = "crit" if f >= 1 else "low" if f >= 0.9 else ""
    mm = (lambda k: f' data-m="{m}-{k}"') if m else (lambda k: "")
    t = f'<span class="t-label c-wdim ttl"{mm("t")}>FIELD PACK</span>' if title else ""
    return (f'<div class="pack">{t}<span class="t-label v{" over-limit" if slots > cap else ""}"{mm("s")}>{slots} / {cap} SLOTS</span>'
            f'{ic("back-pack", "m")}<span class="t-label v{" over-limit" if pw > storage else ""}"{mm("w")}>{fmt_w(pw, storage).replace("  ", "&nbsp;&nbsp;")}</span>'
            f'{lm(f, st, 90)}{ic("carry", "m")}<span class="t-label v{" over-limit" if cw > ccap else ""}"{mm("c")}>{fmt_w(cw, ccap).replace("  ", "&nbsp;&nbsp;")}</span></div>')


# ------------------------------------------------------------------------------------------------ the item cell
def cell(iid, qty=None, state="", locked=False, w=112, h=84, last=False):
    """state: '' | 'hover' | 'sel' | 'focus' (focus selects: FocusInEvent -> Select) | 'empty'"""
    style = f"width:{w}px;height:{h}px"
    lc = " last" if last else ""
    if state == "empty" or iid is None:
        return cf(cls="cell empty" + lc, cut=6, tone="cyan-faint", fill="halo/0.35", lw=1, style=style)
    tone, fill = {"": ("cyan-faint", "bg-cell"), "hover": ("cyan-dim", "bg-cell"), "sel": ("cyan", "bg-raised"),
                  "focus": ("cyan", "bg-raised")}[state]
    inner = f'<div class="pic" style="{pic(iid)}"></div>'
    if qty is not None and (IT[iid]["maxStack"] != 1 or qty > 1):
        inner += f'<div class="qty t-count">{qty}</div>'
    if locked:
        inner += f'<div class="lockmark">{ic("lock", "s")}</div>'
    if state == "focus":
        inner += brk(12, hl=True, out=True)
    return cf(cls="cell" + lc, cut=6, tone=tone, fill=fill, lw=1.5, style=style, inner=inner)


# ------------------------------------------------------------------------------------------------ card contents
def facts_html(facts=(), sections=()):
    h = ""
    if facts or sections:
        h += '<div class="facts">'
        for l, v, c in facts:
            h += f'<div class="fact"><span class="l">{esc(l)}</span><span class="v {c}">{esc(v)}</span></div>'
        for sec, rows in sections:
            if sec == "REQUIRES":
                h += ('<div class="fhead"><span class="t-caption grow">REQUIRES</span><span class="t-caption" style="width:48px;text-align:right">HAVE</span>'
                      '<span class="t-caption" style="width:48px;text-align:right">NEED</span></div>')
                for l, have, need, bad in rows:
                    h += (f'<div class="fact {"bad" if bad else ""}"><span class="l">{esc(l + (" · unmet" if bad else ""))}</span>'
                          f'<span class="v" style="width:40px">{esc(have)}</span><span class="v" style="width:40px">{esc(need)}</span></div>')
            else:
                h += f'<div class="fhead"><span class="t-caption">{esc(sec)}</span></div>'
                for l, v, bad in rows:
                    h += f'<div class="fact {"bad" if bad else ""}"><span class="l">{esc(l)}</span><span class="v">{esc(v)}</span></div>'
        h += '</div>'
    return h


def card_head(iid, kind_line, tags=(), chip_icon="misc", rarity_cls=None):
    it = IT[iid]
    rc = rarity_cls if rarity_cls is not None else ("uncommon" if it["rarity"] == 1 else "rare" if it["rarity"] == 2 else "")
    tg = "".join(f'<span class="tag {c}">{esc(t)}</span>' for t, c in tags)
    return ('<div class="card-head">' + cf(cls="chip", cut=6, tone="cyan", fill="cyan-dim/0.55", lw=1, inner=ic(chip_icon, "l"))
            + f'<div class="card-names"><div class="t-heading card-name {rc}">{esc(it["name"])}</div>'
            f'<div class="tags"><span class="t-caption">{esc(kind_line)}</span>{tg}</div></div></div>')


def picbox(iid, style=""):
    return cf(cls="picbox", cuts="10 0 10 0", tone="cyan-faint", fill="bg-cell", lw=1, style=style,
              inner=f'<div class="pic" style="{pic(iid)}"></div>')


def bars_html(bars):
    if not bars: return ""
    h = '<div class="bars">'
    for label, value, fill, state in bars:
        h += f'<div class="bar"><span class="t-caption">{esc(label)}</span>{lm(fill, state)}<span class="t-count">{esc(value)}</span></div>'
    return h + '</div>'


def pinrow(recipe, progress, locked=False, focus=False):
    return cf(cls="pinrow", cut=4, tone="cyan-faint", fill="none", lw=1,
              inner=ic("pin", "s") + f'<div class="grow"><div class="t-caption c-cyan">{esc(recipe)}</div>'
                                     f'<div class="t-text wrap">{esc(progress)}</div></div>'
                    + btn("Unlock" if locked else "Lock", focus=focus, ident="merchant-lock-part"))


# ------------------------------------------------------------------------------------------------ page shell
def page(fname, title, body, larger=False, cls=""):
    classes = ("af-larger-text " if larger else "") + cls
    doc = (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>{esc(title)}</title>'
           f'<link rel="stylesheet" href="trade.css"></head>\n<body><div id="frame" class="{classes}">\n'
           f'{body}\n</div><script src="trade.js"></script></body></html>\n')
    open(os.path.join(HERE, fname), "w").write(doc)
    BOARDS.append(fname[:-5])
    print("wrote", fname)


def layer(img, opacity=1.0):
    return f'<div class="layer bg" style="background-image:url({img});opacity:{opacity}"></div>'


def vignette(name, rects, peak=0.78):
    """A soft dark falloff behind overlay lettering: one stretched texture (ARCHITECTURE 4.2), colour halo #020809,
    drawn at half size from rounded rectangles that reach well past the lettering, then blurred."""
    out = os.path.join(HERE, "tex", f"vig-{name}.png")
    args = ["magick", "-size", "960x540", "xc:none", "-fill", f"rgba(2,8,9,{peak})"]
    for x0, y0, x1, y1 in rects:
        args += ["-draw", f"roundrectangle {x0 // 2},{y0 // 2} {x1 // 2},{y1 // 2} 30,30"]
    args += ["-channel", "A", "-blur", "0x22", "+channel", out]
    subprocess.run(args, check=True)
    return f"tex/vig-{name}.png"


# ------------------------------------------------------------------------------------------------ the HUD at stations
def hud_frame():
    """The Lattice HUD for the overlay family (SPEC 1.3 'Station' presentation): only the lens of OcularFrameLines
    (OcularMarks.cs:47-79): top corners, side boxes and the two lower lens curves, with the halo; no compass runs, no
    plates, nothing else of the HUD."""
    dim, mid, lit, faint = ("rgba(63,124,131,0.85)", 0.85), ("rgba(140,230,236,0.55)", 0.55), ("#8CE6EC", 1.0), ("rgba(63,124,131,0.55)", 0.55)
    runs = [(1.5, dim, [64, 0, 46, 26, 32, 52, 20, 82, 10, 116, 4, 146, 0, 172]),
            (1, faint, [78, 0, 58, 30, 43, 60, 30, 94, 20, 130, 13, 168, 8, 210, 4, 250]),
            (2.3, lit, [64, 0, 52, 16, 42, 32]),
            (1, faint, [118, 40, 88, 76, 62, 122, 40, 170, 22, 214, 9, 250, 0, 272]),
            (1.5, dim, [1856, 0, 1874, 26, 1888, 52, 1900, 82, 1910, 116, 1916, 146, 1920, 172]),
            (1, faint, [1842, 0, 1862, 30, 1877, 60, 1890, 94, 1900, 130, 1907, 168, 1912, 210, 1916, 250]),
            (2.3, lit, [1856, 0, 1868, 16, 1878, 32]),
            (1, faint, [1802, 40, 1832, 76, 1858, 122, 1880, 170, 1898, 214, 1911, 250, 1920, 272]),
            (1.5, dim, [0, 255, 75, 282, 60, 321, 37, 313]),
            (1.5, dim, [6, 635, 56, 620, 74, 666, 12, 689, 0, 692]),
            (1.5, dim, [1920, 255, 1845, 282, 1860, 321, 1883, 313]),
            (1.5, dim, [1914, 635, 1864, 620, 1846, 666, 1908, 689, 1920, 692]),
            (1.5, dim, [0, 780, 6, 820, 14, 856, 26, 890, 40, 920, 58, 948]),
            (1.5, dim, [1920, 780, 1914, 820, 1906, 856, 1894, 890, 1880, 920, 1862, 948])]
    s = ""
    for w, (col, a), xy in runs:
        pts = " ".join(f"{xy[i]},{xy[i + 1]}" for i in range(0, len(xy), 2))
        s += f'<polyline points="{pts}" fill="none" stroke="rgba(2,8,9,{0.6 * a:.2f})" stroke-width="{w + 2}"/>'
        s += f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{w}"/>'
    return f'<svg class="draw" width="1920" height="1080" viewBox="0 0 1920 1080">{s}</svg>'


def svg(inner):
    return f'<svg class="draw halo" width="1920" height="1080" viewBox="0 0 1920 1080">{inner}</svg>'


def bracket(x0, y0, x1, y1, L=28, tone="#CFFBFF", lw=1.5):
    p = [((x0, y0 + L), (x0, y0), (x0 + L, y0)), ((x1 - L, y0), (x1, y0), (x1, y0 + L)),
         ((x1, y1 - L), (x1, y1), (x1 - L, y1)), ((x0 + L, y1), (x0, y1), (x0, y1 - L))]
    s = ""
    for a, b, c in p:
        pts = f"{a[0]},{a[1]} {b[0]},{b[1]} {c[0]},{c[1]}"
        s += f'<polyline points="{pts}" fill="none" stroke="rgba(2,8,9,0.6)" stroke-width="{lw + 2}"/>'
        s += f'<polyline points="{pts}" fill="none" stroke="{tone}" stroke-width="{lw}"/>'
    return s


def elbow(a, b):
    """The kit LeaderLine's Elbow route: the longer run first, then 45 degrees into the end (KIT.md LeaderLine)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    sx, sy = (1 if dx >= 0 else -1), (1 if dy >= 0 else -1)
    if abs(dx) >= abs(dy):
        return [a, (b[0] - sx * abs(dy), a[1]), b]
    return [a, (a[0], b[1] - sy * abs(dx)), b]


def leader(pts, tone="#8CE6EC", dot="#CFFBFF"):
    q = " ".join(f"{x},{y}" for x, y in pts)
    s = f'<polyline points="{q}" fill="none" stroke="rgba(2,8,9,0.6)" stroke-width="3"/>'
    s += f'<polyline points="{q}" fill="none" stroke="{tone}" stroke-width="1"/>'
    for x, y in (pts[0], pts[-1]):
        s += f'<circle cx="{x}" cy="{y}" r="3.5" fill="rgba(2,8,9,0.6)"/><circle cx="{x}" cy="{y}" r="2.5" fill="{dot}"/>'
    return s


# ================================================================================================ family 1: counters
SHOP = {k.split(".")[0].replace("npc_", ""): v for k, v in D["traders"].items()}


def buy_rows(trader):
    return [(b["id"], b["price"]) for b in SHOP[trader]["buy"]]


def sell_rows(trader, pack):
    return [(b["id"], b["price"]) for b in SHOP[trader]["sell"] if pack.get(b["id"], 0) > 0]


def category(iid):
    t = IT[iid]["tags"]
    if any(x in t for x in ("augmentation", "armour_mod", "mod", "weapon_mod", "pack_mod")): return "Mods"
    if "implant" in t: return "Implants"
    if any(x in t for x in ("armour", "equipment", "weapon", "backpack")): return "Equipment"
    if "consumable" in t: return "Supplies"
    return "Parts"


CHIPS = ["All", "Supplies", "Parts", "Equipment", "Implants", "Mods"]
TAB_ICON = {"BUY": "inventory", "SELL": "credits", "MAGAZINES": "journal"}


def counter(fname, title, bg, trader, mode, credits, pack, pack_line, rows, selected, card=None, checkout=None,
            focus=None, chip="All", count_text=None, empty_text=None, larger=False, scroll_px=0, search="",
            available_all=None, n_avail=None, notice_line=None, notice_refused=False, tab_focus=None, search_focus=False,
            close_state="", small=None, min_rows=None, max_rows=13, card_scroll=0):
    """mode: buy | sell | mags. rows: (iid, price[, meta]) in catalog order (the available list); focus: row | trade |
    sell | lock | None. small: None | 'stock' | 'inspect' (small-window with Larger Text: one column at a time)."""
    s = SHOP[trader]["shop"]
    lt = larger or small is not None
    pitch = (66 if lt else 54) if mode == "mags" else (50 if lt else 42)
    has_card = card is not None and small != "stock"
    n_vis = min(max(len(rows), min_rows if min_rows is not None else (10 if lt else 8) if has_card else 6), max_rows)
    rows_h = n_vis * pitch - 2
    chips_h = 0 if mode == "mags" else (44 if lt else 36)
    body_h = chips_h + (28 if lt else 24) + 6 + rows_h + (34 if lt else 30)
    tabs = [("BUY", mode == "buy"), ("SELL", mode == "sell")] + ([("MAGAZINES", mode == "mags")] if s["magazines"] else [])
    body = layer(f"bg/{bg}") + layer("tex/shade-counter-2.png", 1.0) + hud_frame()
    # head: the counter's own sign (ShopProfile.title / subtitle), the balance, close drawn as a hint (RULES 1.2)
    head = (f'<div class="ct-head"><div class="grow"><div class="ct-sign">{ic("trade", "xl")}'
            f'<span class="t-heading ct-title glow-white">{esc(s["title"].upper())}</span></div>'
            f'<div class="t-body ct-sub">{esc(s["subtitle"])}</div></div>'
            f'<div class="ct-credits" id="merchant-balance">{ic("credits", "l")}<span class="t-value c-ambt glow-amber">{cr(credits)}</span></div>'
            f'<div class="ct-sep"></div>{close_hint(close_state, first=True)}</div>')
    tabrow = '<div class="ct-tabs">'
    for t, on in tabs:
        f = tab_focus == t
        tabrow += (f'<div class="tab{" on" if on else ""}{" focus" if f else ""}">{ic(TAB_ICON[t], "m")}<span class="t-label">{t}</span>'
                   + ('<i class="ul"></i>' if on else "") + (brk(6, hl=True) if f else "") + '</div>')
    tabrow += '<div class="grow"></div>'
    if search:
        ph = f'<span class="t-text c-white">{esc(search)}</span>' + ('<i class="caret"></i>' if search_focus else "")
    else:
        ph = ('<i class="caret" style="margin:0 2px 0 0"></i>' if search_focus else "") + '<span class="t-text c-grey">Search</span>'
    tabrow += cf(cls="search", cut=4, tone="cyan" if search_focus else "cyan-faint", fill="bg-cell", lw=1.5 if search_focus else 1,
                 inner=ic("search", "s") + ph + (brk(6, hl=True) if search_focus else ""), attrs=' id="merchant-search"')
    tabrow += '</div>'
    # the ledger
    led = f'<div class="ledger" style="height:{body_h}px">'
    if mode != "mags":
        all_rows = available_all if available_all is not None else rows
        cats = {category(r[0]) for r in all_rows}
        led += '<div class="chips">'
        for c in CHIPS:
            st = "on" if c == chip else ("" if c == "All" or c in cats else "off")
            inner = (ic("lock", "s") if st == "off" else "") + f'<span class="t-caption">{c}</span>' + ('<i class="lo"></i>' if st == "on" else "")
            led += cf(cls=f"fchip {st}", cut=4, tone="cyan" if st == "on" else "cyan-faint", fill="bg-raised" if st == "on" else "none",
                      lw=1.5 if st == "on" else 1, inner=inner)
        led += '</div>'
        led += ('<div class="lhead"><span class="t-caption grow">ITEM</span><span class="t-caption" style="width:84px;text-align:right">CARRIED</span>'
                '<span class="t-caption" style="width:100px;text-align:right">UNIT</span></div>')
    else:
        led += ('<div class="lhead"><span class="t-caption grow">ITEM</span>'
                '<span class="t-caption" style="width:100px;text-align:right">UNIT</span></div>')
    # third round: the viewport stands 5 px outside the list (trade.css .sv.pad5) so a focused row's brackets are not cut
    led += f'<div class="sv lrows pad5" data-scroll="{scroll_px}" style="height:{rows_h + 10}px" id="merchant-scroll"><div class="svc">'
    if not rows:
        led += f'<div class="empty-note">{reason(empty_text, "info", m="empty")}</div>'
    for r in rows:
        iid, price = r[0], r[1]
        meta = r[2] if len(r) > 2 else None
        st = "focus" if iid == selected and focus == "row" else "sel" if iid == selected else ""
        tone, fill = {"": ("none", "none"), "sel": ("cyan", "bg-raised"), "focus": ("cyan", "bg-raised")}[st]
        q = pack.get(iid, 0)
        fb = ('<i class="fbar"></i>' + brk(8, out=True)) if st == "focus" else ""
        if mode == "mags":
            owned = meta and meta.endswith("On your slate")
            inner = (f'<div class="pic" style="{pic(iid)}"></div><div class="nm"><span class="t-body meta nm">{esc(name(iid))}</span>'
                     f'<span class="t-text meta" style="color:var(--af-color-{"mint" if owned else "grey"})">{esc(meta)}</span></div>'
                     f'<span class="t-data price {"owned" if owned else ""}">{"Owned" if owned else cr(price)}</span>{fb}')
            led += cf(cls=f"lrow mag {st}", cut=4, tone=tone, fill=fill, lw=1.5, inner=inner)
        else:
            inner = (f'<div class="pic" style="{pic(iid)}"></div><span class="t-body nm">{esc(name(iid))}</span>'
                     f'<span class="t-data qty">{q:,}</span><span class="t-data price">{cr(price)}</span>{fb}')
            led += cf(cls=f"lrow {st}", cut=4, tone=tone, fill=fill, lw=1.5, inner=inner)
    led += '</div></div>'
    total = len(available_all) if available_all is not None else len(rows)
    shown = n_avail if n_avail is not None else len(rows)
    ct = count_text if count_text else (f"{shown} of {total} " + ("carried items" if mode == "sell" else "items available"))
    insp = btn("Details / trade", ident="merchant-inspect", focus=(focus == "inspect")) if small == "stock" else ""
    led += f'<div class="lfoot"><span class="t-caption grow">{esc(ct)}</span>{insp}</div></div>'
    # the card column (hidden when nothing is selected: MerchantPanel.UpdateDetail hides merchant-detail)
    cardcol = ""
    if has_card:
        head_html, pic_iid, scroll_html = card
        co = checkout
        cardcol = f'<div class="ct-card" style="height:{body_h}px" id="merchant-detail">'
        if small == "inspect":
            cardcol += f'<div class="back-row">{btn("Back to stock", lead="back", ident="merchant-back", focus=(focus == "back"))}</div>'
        cardcol += head_html
        if pic_iid:
            cardcol += picbox(pic_iid)
        cardcol += f'<div class="sv" data-scroll="{card_scroll}"><div class="svc">{scroll_html}</div></div>'
        cardcol += '<div class="checkout" id="merchant-checkout">'
        cardcol += (f'<div class="co-row"><span class="t-caption">{esc(co["label"])}</span>'
                    f'<span class="t-value c-ambt">{esc(co["price"])}</span></div>')
        if co.get("after") is not None:
            cardcol += (f'<div class="co-row"><span class="t-text">{esc(co["after_label"])}</span>'
                        f'<span class="t-data {"c-ambt" if co.get("after_bad") else "c-white"}">{esc(co["after"])}</span></div>')
        else:
            cardcol += f'<div class="co-row"><span class="t-text">{esc(co["after_label"])}</span></div>'
        cardcol += '<div class="co-acts">'
        cardcol += btn(co["primary"], primary=True, enabled=co.get("enabled", True), focus=(focus == "trade"),
                       lead_off=co.get("off_icon"), ident="merchant-trade")
        if co.get("secondary"):
            cardcol += btn(co["secondary"], enabled=co.get("secondary_enabled", True), focus=(focus == "sell"), cls="next",
                           ident="merchant-sell-all")
        cardcol += '</div>'
        cardcol += reason(co["reason"], co.get("reason_kind", "info"))
        cardcol += '</div></div>'
    led_html = "" if small == "inspect" else led
    if small == "inspect": cardcol = cardcol.replace(f'style="height:{body_h}px"', f'style="height:{body_h + 40}px"', 1)
    width_cls = "single" if small else ("with-card" if has_card else "narrow")
    nt = f'<div class="ct-notice">{notice(notice_line, notice_refused, m="notice")}</div>' if notice_line else ""
    foot = (f'<div class="ct-foot">{packline(*pack_line)}<div class="grow"></div>'
            + hints([hint(["↑", "↓"], "Item", first=True), hint(["Tab"], "Select"), hint(["Enter"], "Confirm")]) + '</div>')
    panel = cf(cls=width_cls, cuts="28 8 28 8", tone="cyan", fill="bg-panel-deep", lw=1.5, marks=True, mark_tone="cyan-bright",
               mark_len=16, notch=(430 if not small and has_card else 380, 8), attrs=' id="counter"',
               inner=head + '<div class="ct-rule"></div>' + tabrow + f'<div class="ct-body">{led_html}{cardcol}</div>' + nt + foot)
    cls = ("small-window " if small else "")
    page(fname, title, body + f'<div class="ct-wrap">{panel}</div>', larger=lt, cls=cls)


def merchant_facts(iid, trader, pack):
    it = IT[iid]
    s = SHOP[trader]
    can_buy = any(b["id"] == iid for b in s["buy"])
    buyp = next((b["price"] for b in s["buy"] if b["id"] == iid), None)
    can_sell = any(b["id"] == iid for b in s["sell"])
    return [("Unit weight", f'{kg(it["weightKg"])} kg', ""), ("Carried", str(pack.get(iid, 0)), ""),
            ("Stack limit", str(it["maxStack"]) if it["maxStack"] > 0 else "No item limit", ""),
            ("Buy price", cr(buyp) if can_buy else "Not stocked", "ambt" if can_buy else ""),
            ("Sell value", cr(it["sellPrice"]) if can_sell else "Not purchased here", "ambt" if can_sell else "")]


def kind_line(iid, shelf=False):
    it = IT[iid]
    return f'{RARITY[it["rarity"]].upper()}  /  {"DIGITAL MAGAZINE" if shelf else category(iid).upper()}'


def pack_weight(pack):
    return sum(IT[i]["weightKg"] * q for i, q in pack.items())


def ccard(iid, kind, chip_icon, tags=(), bars=(), facts=(), sections=(), compare=None, notes=(), teaches=None,
          picture=True, pinned=None, desc=True):
    """A counter card: (head, picture item, scrolling part) for counter()."""
    sc = ""
    if pinned: sc += pinned
    if compare: sc += f'<div class="cmp">{esc(compare)}</div>'
    sc += bars_html(bars) + facts_html(facts, sections)
    if teaches:
        sc += '<div class="fhead"><span class="t-caption">TEACHES</span></div><div class="facts">'
        for t, subs in teaches:
            sc += f'<div class="teach"><div class="a">{esc(t)}</div>' + "".join(f'<div class="b">{esc(x)}</div>' for x in subs) + '</div>'
        sc += '</div>'
    for text, kind_ in notes:
        sc += reason(text, kind_)
    if desc:
        sc += f'<div class="desc">{esc(IT[iid]["description"])}</div>'
    return (card_head(iid, kind, tags, chip_icon), iid if picture else None, sc)


MIRA_BUY = buy_rows("mira")
EARLY = {"scrap_coil": 1, "field_toolkit": 1}
WATER = ccard("water_flask", kind_line("water_flask"), "consumables", bars=[("WATER", "+35", 0.35, "")],
              facts=merchant_facts("water_flask", "mira", EARLY))
WATER_CO = {"label": "PURCHASE", "price": "4 cr", "after_label": "Balance after trade", "after": "21 cr",
            "primary": "Buy one · 4 cr", "reason": "One item per purchase. Select equipment in your pack to fit it."}
EARLY_LINE = (4, 40, 2.4, 30.0, 5.0, 30.0)

# ---------------------------------------------------------------- C1: Mira BUY, the main state (the native frame's numbers)
counter("counter-mira-buy.html", "Counter: Mira buy", "bg-conv-mira-1300.jpg", "mira", "buy", 25, EARLY, EARLY_LINE,
        MIRA_BUY, "water_flask", WATER, WATER_CO, focus="row", available_all=MIRA_BUY)

# ---------------------------------------------------------------- C2: keyboard focus on a tab (SELL), BUY still the active tab
counter("counter-mira-tab-focus.html", "Counter: focus on a tab", "bg-conv-mira-1300.jpg", "mira", "buy", 25, EARLY, EARLY_LINE,
        MIRA_BUY, "water_flask", WATER, WATER_CO, focus=None, tab_focus="SELL", available_all=MIRA_BUY)

# ---------------------------------------------------------------- C3: focus in the search field, "flask" typed
q = "flask"
found = [r for r in MIRA_BUY if q in IT[r[0]]["name"].lower() or q in (IT[r[0]]["description"] or "").lower()]
print("search", q, [r[0] for r in found])
counter("counter-mira-search.html", "Counter: search", "bg-conv-mira-1300.jpg", "mira", "buy", 25, EARLY, EARLY_LINE,
        found, found[0][0], WATER, WATER_CO, focus=None, search="flask", search_focus=True, available_all=MIRA_BUY,
        n_avail=len(found), min_rows=11)

# ---------------------------------------------------------------- C4: Mira BUY with a full pack (40 / 40 slots), a new kind refused
FULLP = {"water_flask": 1, "medkit": 2}
counter("counter-mira-pack-full.html", "Counter: pack full", "bg-conv-mira-1300.jpg", "mira", "buy", 140, FULLP,
        (40, 40, 20.9, 30.0, 24.6, 30.0), MIRA_BUY, "scrap_coil",
        ccard("scrap_coil", kind_line("scrap_coil"), "materials", facts=merchant_facts("scrap_coil", "mira", FULLP)),
        {"label": "PURCHASE", "price": "2 cr", "after_label": "Balance after trade", "after": "138 cr",
         "primary": "Buy one · 2 cr", "enabled": False, "reason": "Not enough pack slot capacity.", "reason_kind": "lock"},
        focus="row", available_all=MIRA_BUY, scroll_px=0)

# ---------------------------------------------------------------- C5: Mira BUY, Implants, Larger Text: the card scrolls
MID = {"droid_servo_damaged": 2, "scrap_alloy": 14, "nanite_residue": 9, "copper_filament": 6, "micro_capacitor": 3,
       "strap_webbing": 5, "padded_liner": 2, "rivet_stock": 4, "optic_lens_cracked": 1, "alloy_plate": 2,
       "wound_coil": 1, "medkit": 2, "water_flask": 1, "field_toolkit": 1}
MID_LINE = (len(MID), 40, round(pack_weight(MID), 1), 30.0, 27.6, 30.0)
IMPL = [r for r in MIRA_BUY if category(r[0]) == "Implants"]
MYO = ccard("myofibre_implant", kind_line("myofibre_implant"), "implant",
            facts=merchant_facts("myofibre_implant", "mira", MID),
            sections=[("SLOT", [("Goes in", "Arms", False)]),
                      ("STATS", [("Tier", "1 · upgrade 0", False), ("Strength", "+3", False), ("Melee damage", "+5%", False)]),
                      ("CARRIES", [("Carry bonus", "+5 kg", False)]),
                      ("REQUIRES", [("Endurance", "10", "11", True)])],
            notes=[("You do not meet its requirements (in red)", "warn")])
MYO_CO = {"label": "PURCHASE", "price": "48 cr", "after_label": "Balance after trade", "after": "164 cr",
          "primary": "Buy one · 48 cr", "reason": "One item per purchase. Select equipment in your pack to fit it."}
counter("counter-mira-larger-text.html", "Counter: Larger Text", "bg-conv-mira-1300.jpg", "mira", "buy", 212, MID, MID_LINE,
        IMPL, "myofibre_implant", MYO, MYO_CO, focus="row", chip="Implants", available_all=MIRA_BUY, larger=True, card_scroll=9999)

# ---------------------------------------------------------------- C6/C7: small window with Larger Text: stock, then inspect
counter("counter-small-stock.html", "Counter: small window, stock", "bg-conv-mira-1300.jpg", "mira", "buy", 212, MID, MID_LINE,
        IMPL, "myofibre_implant", MYO, MYO_CO, focus="row", chip="Implants", available_all=MIRA_BUY, small="stock", min_rows=8)
counter("counter-small-inspect.html", "Counter: small window, inspect", "bg-conv-mira-1300.jpg", "mira", "buy", 212, MID, MID_LINE,
        IMPL, "myofibre_implant", MYO, MYO_CO, focus="back", chip="Implants", available_all=MIRA_BUY, small="inspect", min_rows=8)

# ---------------------------------------------------------------- C8: today's camera (the follow camera stays as it is)
counter("counter-today-camera.html", "Counter: today's camera", "bg-today-mira.jpg", "mira", "buy", 25, EARLY, EARLY_LINE,
        MIRA_BUY, "water_flask", WATER, WATER_CO, focus="row", available_all=MIRA_BUY)

# ---------------------------------------------------------------- C9: Brann SELL a made item (focus on the trade button)
brann_sell = sell_rows("brann", MID)
counter("counter-brann-sell-made.html", "Counter: sell a made item", "bg-conv-brann-2030.jpg", "brann", "sell", 212, MID, MID_LINE,
        brann_sell, "alloy_plate",
        ccard("alloy_plate", kind_line("alloy_plate"), "materials", tags=[("IN PACK", ""), ("MADE", "amber")],
              bars=[("STACK", "2 / 20", 2 / 20, "")], facts=merchant_facts("alloy_plate", "brann", MID)),
        {"label": "SELL VALUE", "price": "50 cr", "after_label": "Balance after trade", "after": "262 cr",
         "primary": "Sell one · 50 cr", "reason": "Items and credits transfer together."},
        focus="trade", available_all=brann_sell)

# ---------------------------------------------------------------- C10: Brann SELL salvage: Sell one and Sell 14 (focus on Sell 14)
counter("counter-brann-sell-salvage.html", "Counter: sell salvage", "bg-conv-brann-2030.jpg", "brann", "sell", 212, MID, MID_LINE,
        brann_sell, "scrap_alloy",
        ccard("scrap_alloy", kind_line("scrap_alloy"), "materials", tags=[("IN PACK", "")],
              bars=[("STACK", "14 / 30", 14 / 30, "")], facts=merchant_facts("scrap_alloy", "brann", MID)),
        {"label": "SELL VALUE", "price": "1 cr", "after_label": "Balance after trade", "after": "213 cr",
         "primary": "Sell one · 1 cr", "secondary": "Sell 14 · 14 cr", "reason": "Items and credits transfer together."},
        focus="sell", available_all=brann_sell)

# ---------------------------------------------------------------- C11: Brann BUY a part for the pinned recipe; focus on Lock
PIN_P = dict(MID); PIN_P["micro_capacitor"] = 1
brann_buy = buy_rows("brann")
counter("counter-brann-pinned.html", "Counter: pinned part", "bg-conv-brann-2030.jpg", "brann", "buy", 212, PIN_P,
        (len(PIN_P), 40, round(pack_weight(PIN_P), 1), 30.0, 26.9, 30.0), brann_buy, "micro_capacitor",
        ccard("micro_capacitor", kind_line("micro_capacitor"), "materials", tags=[("IN PACK", "")],
              facts=merchant_facts("micro_capacitor", "brann", PIN_P),
              pinned=pinrow("Charge Cell Core", "Any capacitor · 1 carried · 0 in locker · 1 still needed", focus=True)),
        {"label": "PURCHASE", "price": "12 cr", "after_label": "Balance after trade", "after": "200 cr",
         "primary": "Buy one · 12 cr", "reason": "One item per purchase. Select equipment in your pack to fit it."},
        focus="lock", available_all=brann_buy, min_rows=11)

# ---------------------------------------------------------------- C12: Tamsin MAGAZINES (longest name, download available)
MAGS = [("mag_packcraft_12", 18, "Digital magazine · 3 schematics · On your slate"),
        ("mag_karaveen_freight_3", 26, "Digital magazine · 2 schematics · New"),
        ("mag_nanoweave_monthly", 40, "Digital magazine · 3 schematics · New"),
        ("mag_ward_armourer", 22, "Digital magazine · 3 schematics · New")]
MAG_FACTS = lambda status: [("Format", "Field slate download", ""), ("Schematics", "3", ""), ("Status", status, ""),
                            ("Made at", "Brann's workbench, Salvage", "")]
ARMOURER = [("Impact Liner  ·  Armour upgrades", ["Physical resistance  +0.04",
                                                  "Parts: Padded Liner ×2, Strap Webbing ×1, Any tier-one nanites ×2"]),
            ("Thermal Liner  ·  Armour upgrades", ["Thermal resistance  +0.08",
                                                   "Parts: Padded Liner ×2, Copper Filament ×2, Any tier-one nanites ×2"]),
            ("Ablative Chest Plate  ·  Armour upgrades", ["Armour  +8", "Parts: Refined Alloy Plate ×2, Rivet Stock ×2"])]
counter("counter-tamsin-magazines.html", "Counter: magazines", "bg-conv-tamsin-1300.jpg", "tamsin", "mags", 212, MID, MID_LINE,
        MAGS, "mag_ward_armourer",
        ccard("mag_ward_armourer", kind_line("mag_ward_armourer", shelf=True), "journal", facts=MAG_FACTS("Not downloaded"),
              teaches=ARMOURER),
        {"label": "DOWNLOAD", "price": "22 cr", "after_label": "Balance after download", "after": "190 cr",
         "primary": "Download · 22 cr",
         "reason": "Downloads to your field slate; nothing is carried. The schematics appear at Brann's workbench."},
        focus="row", count_text="4 of 4 magazines · 1 on your slate", min_rows=10)

# ---------------------------------------------------------------- C13: a magazine already owned (Packcraft Quarterly)
PACKCRAFT = [("Stitched Canvas Rucksack  ·  Packs and pack upgrades  ·  known",
              ["Storage capacity  +32   Additional pack slots  +20   Carry capacity  +2   1 upgrade socket",
               "Parts: Strap Webbing ×4, Padded Liner ×2, Rivet Stock ×2"]),
             ("Side Pouch Pair  ·  Packs and pack upgrades  ·  known",
              ["Additional pack slots  +4   Storage capacity  +3", "Parts: Strap Webbing ×2, Rivet Stock ×1"]),
             ("Padded Hip Belt  ·  Packs and pack upgrades  ·  known",
              ["Carry capacity  +4", "Parts: Strap Webbing ×2, Padded Liner ×1, Rivet Stock ×1"])]
counter("counter-tamsin-mag-owned.html", "Counter: magazine owned", "bg-conv-tamsin-1300.jpg", "tamsin", "mags", 212, MID, MID_LINE,
        MAGS, "mag_packcraft_12",
        ccard("mag_packcraft_12", kind_line("mag_packcraft_12", shelf=True), "journal", facts=MAG_FACTS("On your slate"),
              teaches=PACKCRAFT),
        {"label": "DOWNLOAD", "price": "18 cr", "after_label": "Already on your field slate", "after": None,
         "primary": "On your slate", "enabled": False, "off_icon": "check",
         "reason": "Every schematic in this issue is already on your slate.", "reason_kind": "check"},
        focus="row", count_text="4 of 4 magazines · 1 on your slate", min_rows=10)

# ---------------------------------------------------------------- C14: a magazine the credits do not cover
counter("counter-tamsin-mag-short.html", "Counter: magazine, credits short", "bg-conv-tamsin-1300.jpg", "tamsin", "mags", 20, MID, MID_LINE,
        MAGS, "mag_nanoweave_monthly",
        ccard("mag_nanoweave_monthly", kind_line("mag_nanoweave_monthly", shelf=True), "journal", facts=MAG_FACTS("Not downloaded"),
              teaches=[("Nanoweave Expansion Pouch  ·  Packs and pack upgrades", ["Additional pack slots  +6   Storage capacity  +6",
                                                                                  "Parts: Strap Webbing ×2, Any tier-one nanites ×6, Copper Filament ×2"]),
                       ("Servo Load Lifter  ·  Packs and pack upgrades", ["Parts: Damaged Servo ×2, Wound Copper Coil ×1, Any capacitor ×1, Refined Alloy Plate ×1"]),
                       ("Warden Assault Ruck  ·  Packs and pack upgrades", ["Parts: Refined Alloy Plate ×3, Strap Webbing ×4, Any tier-one nanites ×8, Wound Copper Coil ×2, Any capacitor ×2, Damaged Servo ×2"])]),
        {"label": "DOWNLOAD", "price": "40 cr", "after_label": "Balance after download", "after": "-20 cr", "after_bad": True,
         "primary": "Download · 40 cr", "enabled": False, "reason": "You need 20 more credits.", "reason_kind": "lock"},
        focus="row", count_text="4 of 4 magazines · 1 on your slate", min_rows=10)

# ---------------------------------------------------------------- C14b (third round): the shelf with Larger Text, the
# longest magazine name selected and focused; the name and the meta lines that cannot fit wrap and their rows grow
counter("counter-tamsin-mag-larger-text.html", "Counter: magazines, Larger Text", "bg-conv-tamsin-1300.jpg", "tamsin", "mags", 212,
        MID, MID_LINE, MAGS, "mag_ward_armourer",
        ccard("mag_ward_armourer", kind_line("mag_ward_armourer", shelf=True), "journal", facts=MAG_FACTS("Not downloaded"),
              teaches=ARMOURER),
        {"label": "DOWNLOAD", "price": "22 cr", "after_label": "Balance after download", "after": "190 cr",
         "primary": "Download · 22 cr",
         "reason": "Downloads to your field slate; nothing is carried. The schematics appear at Brann's workbench."},
        focus="row", count_text="4 of 4 magazines · 1 on your slate", min_rows=10, larger=True)

# ---------------------------------------------------------------- C15: Tamsin BUY, cannot afford (Warden Patrol Pack)
T_PACK = {"medkit": 1, "water_flask": 1, "scrap_alloy": 4, "nano_cell": 2}
tam_buy = buy_rows("tamsin")
idx = [i for i, _ in tam_buy].index("warden_patrol_pack")
counter("counter-tamsin-cannot-afford.html", "Counter: cannot afford", "bg-conv-tamsin-1300.jpg", "tamsin", "buy", 47,
        T_PACK, (len(T_PACK), 40, round(pack_weight(T_PACK), 1), 30.0, round(pack_weight(T_PACK) + 3.7, 1), 30.0), tam_buy,
        "warden_patrol_pack",
        ccard("warden_patrol_pack", kind_line("warden_patrol_pack"), "back-pack", compare="Worn now: Field Backpack",
              facts=merchant_facts("warden_patrol_pack", "tamsin", T_PACK),
              sections=[("SLOT", [("Goes in", "Backpack / device", False)]),
                        ("CARRIES", [("Storage", "46 kg  (+21 vs worn)", False), ("Pack slots", "26 slots  (+10 vs worn)", False),
                                     ("Carry bonus", "+10 kg  (+10 vs worn)", False),
                                     ("Configuration", "Pack pouch, Pack frame, MOLLE ×4", False)])]),
        {"label": "PURCHASE", "price": "120 cr", "after_label": "Balance after trade", "after": "-73 cr", "after_bad": True,
         "primary": "Buy one · 120 cr", "enabled": False, "reason": "Not enough credits for this item.", "reason_kind": "lock"},
        focus="row", available_all=tam_buy, scroll_px=(idx - 6) * 42)

# ---------------------------------------------------------------- C16: after a trade: the chip bought, the long notice
CHIP_P = dict(T_PACK); CHIP_P["cartography_chip_mk1"] = 1
counter("counter-tamsin-trade-done.html", "Counter: after a trade", "bg-conv-tamsin-1300.jpg", "tamsin", "buy", 31,
        CHIP_P, (len(CHIP_P), 40, round(pack_weight(CHIP_P), 1), 30.0, round(pack_weight(CHIP_P) + 3.7, 1), 30.0), tam_buy,
        "cartography_chip_mk1",
        ccard("cartography_chip_mk1", kind_line("cartography_chip_mk1"), "module", tags=[("IN PACK", "")],
              facts=merchant_facts("cartography_chip_mk1", "tamsin", CHIP_P)),
        {"label": "PURCHASE", "price": "16 cr", "after_label": "Balance after trade", "after": "15 cr",
         "primary": "Buy one · 16 cr", "enabled": False, "reason": "This item stack is full.", "reason_kind": "lock"},
        focus="row", available_all=tam_buy, scroll_px=(len(tam_buy) - 13) * 42,
        notice_line="Bought Cartography Mk I Chip for 16 credits. Open Lattice (F1) after leaving the counter to install it.")

# ---------------------------------------------------------------- C17: Tamsin BUY over the carry weight (OVER), a medkit refused
OVERP = {"scrap_alloy": 22, "nanite_residue": 9, "copper_filament": 6, "water_flask": 1}
counter("counter-tamsin-over-weight.html", "Counter: over carry weight", "bg-conv-tamsin-1300.jpg", "tamsin", "buy", 140, OVERP,
        (23, 40, 26.0, 30.0, 33.4, 30.0), tam_buy, "medkit",
        ccard("medkit", kind_line("medkit"), "consumables", facts=merchant_facts("medkit", "tamsin", OVERP)),
        {"label": "PURCHASE", "price": "9 cr", "after_label": "Balance after trade", "after": "131 cr",
         "primary": "Buy one · 9 cr", "enabled": False, "reason": "Not enough carrying capacity.", "reason_kind": "lock"},
        focus="row", available_all=tam_buy)

# ---------------------------------------------------------------- C18: Nadje SELL, nothing she buys is carried (card collapsed)
NONE = {"scrap_alloy": 14, "medkit": 2}
counter("counter-nadje-sell-empty.html", "Counter: nothing to sell", "bg-nadje-2050.jpg", "nadje", "sell", 140, NONE,
        (23, 40, 25.2, 30.0, 28.9, 30.0), [], None, None, None, focus=None, available_all=[],
        empty_text="No matching items to sell. Try another category or clear the search.", count_text="0 of 0 carried items",
        close_state="focus")


# ================================================================================================ family 2: overlays
def item_facts_item(iid):
    it = IT[iid]
    rows = [("Weight", f'{it["weightKg"]:.2f} kg each', False), ("Stack", f'up to {it["maxStack"]}' if it["maxStack"] > 0 else "no limit", False)]
    if it["sellPrice"] > 0: rows.append(("Sells for", cr(it["sellPrice"]), False))
    return [("ITEM", rows)]


def price_line(iid):
    it = IT[iid]
    if it["sellOnly"]:
        return f'Brann at Salvage and Mira at Basic General buy this for {it["sellPrice"]} cr'
    return ""


def loot_card(iid, inside, carried, progress=None, known=None):
    """loot-details under the grid: the same ItemDetailsView, laid out across the column (picture left). known: the
    'Known uses' line (ItemDetailsView.KnownUses, :62, :82), drawn only where the board's own state makes a recipe known
    (a pinned recipe is known: CraftingModel.SetPinnedRecipe)."""
    it = IT[iid]
    pl = price_line(iid)
    right = (card_head(iid, f'{inside} in the cache · {carried} carried · {RARITY[it["rarity"]]}', chip_icon="materials")
             + (f'<div class="price-note">{esc(pl)}</div>' if pl else "") + facts_html(sections=item_facts_item(iid)))
    h = f'<div class="row-top">{picbox(iid)}<div class="grow">{right}</div></div>'
    h += f'<div class="desc">{esc(it["description"])}</div>'
    if known: h += f'<div class="desc">Known uses: {esc(known)} (Salvage workbench)</div>'
    if progress: h += f'<div class="desc" style="white-space:pre-line">{esc(progress)}</div>'
    return cf(cls="ov-card", cuts="14 6 14 6", tone="cyan-dim", fill="bg-panel", lw=1.5, marks=True, inner=h,
              attrs=' id="loot-details"')


LOOT_X, LOOT_W, CELL_W, CELL_H = 1220, 600, 141, 96


def loot_board(fname, title, bg, day, source, stacks, sel, cell_state, pack, card_html, result=None, result_refused=False,
               pinned=None, box=None, lead=None, close_state="", tag=""):
    vig = vignette("loot", [(LOOT_X - 50, 100, LOOT_X + LOOT_W + 30, 1040)])
    body = layer(f"bg/{bg}") + layer(vig, 1.0 if day else 0.85) + hud_frame()
    if box:
        body += svg(bracket(*box) + (leader(lead) if lead else ""))
    n_items = sum(q for _, q in stacks)
    ro = (f'<div class="ov-head">{ic("loot", "l")}<span class="t-title" data-m="title">{esc(source.upper())}</span>'
          f'<span class="t-text" data-m="count">· {len(stacks)} {"stack" if len(stacks) == 1 else "stacks"} · {n_items} items</span></div>'
          f'<div class="ov-rule"><div class="a"></div><div class="b"></div></div>')
    grid_rows = min(2, (len(stacks) + 3) // 4)
    ro += f'<div class="sv pad5" style="height:{grid_rows * (CELL_H + 8) + 5}px" id="loot-cache-scroll"><div class="svc"><div class="grid" id="loot-cache-grid">'
    for k, (iid, q) in enumerate(stacks):
        ro += cell(iid, q, cell_state if iid == sel else "", w=CELL_W, h=CELL_H, last=(k % 4 == 3))
    ro += '</div></div></div>'
    ro += card_html
    ro += f'<div class="ov-line" id="loot-carry">{packline(*pack, m="pack")}</div>'
    if sel:
        here = dict(stacks)[sel]
        ro += f'<div class="ov-line"><span class="t-text" data-m="sel">{esc(name(sel))} · {here} in the cache · {kg(IT[sel]["weightKg"])} kg each</span></div>'
    if pinned:
        ro += pinrow(*pinned).replace('id="merchant-lock-part"', 'id="loot-lock-part"').replace('cf pinrow', 'cf pinrow ov-line')
    if result:
        ro += f'<div class="ov-line">{notice(result, result_refused, m="result").replace("modal-notice", "loot-result")}</div>'
    ro += '<div class="ov-acts" id="loot-actions">'
    ro += btn("Take all", keycap="R", primary=True, enabled=len(stacks) > 0, ident="loot-take-all")
    ro += btn("Take 1", enabled=sel is not None, ident="loot-take-one")
    ro += btn(f'Take stack · {dict(stacks)[sel]}' if sel else "Take stack", enabled=sel is not None, ident="loot-take-stack")
    ro += btn("Inventory", keycap="I", ident="loot-inventory")
    ro += '</div>'
    ro += hints([hint(["@mouse-left"], "Take stack", first=True, m="h1"), hint(["Ctrl", "+", "@mouse-left", "/", "Enter"], "Take one", m="h2"),
                 hint(["@mouse-right", "/", "L"], "Lock", m="h3"), close_hint(close_state, m="h4")], "ov-hints")
    body += f'<div class="ov over" style="left:{LOOT_X}px;top:140px;width:{LOOT_W}px" id="loot-panel">{ro}</div>'
    if tag: body += f'<div class="board-tag">{esc(tag)}</div>'
    page(fname, title, body)


# a scrap heap (SalvageHeapNode.prefab:65 "Scrap heap") as the native check found it at the Northgate walk (berms-outposts/20261123 existing-heap-open.png)
HEAP = [("micro_capacitor", 1), ("copper_filament", 2), ("nanite_residue", 1), ("scrap_alloy", 2)]
loot_board("loot-heap-day.html", "Loot: scrap heap", "bg-heap.jpg", True, "Scrap heap", HEAP, "micro_capacitor", "focus",
           (21, 40, 18.7, 30.0, 22.4, 30.0),
           loot_card("micro_capacitor", 1, 1, "Charge Cell Core\nAny capacitor · 1 carried · 0 in locker · 1 still needed",
                     known="Charge Cell Core"),
           pinned=("Charge Cell Core", "Any capacitor · 1 carried · 0 in locker · 1 still needed"),
           box=(140, 96, 1110, 620), lead=elbow((1110, 96), (1208, 158)))

# after Take stack on Copper Filament (2): the stack empties, Refresh picks inside[0] (rarest first) and focuses it
HEAP2 = [("micro_capacitor", 1), ("nanite_residue", 1), ("scrap_alloy", 2)]
loot_board("loot-heap-night.html", "Loot: after a take, 20:30", "bg-scrappers-2030.jpg", False, "Scrap heap", HEAP2,
           "micro_capacitor", "focus", (22, 40, 18.9, 30.0, 22.6, 30.0),
           loot_card("micro_capacitor", 1, 1, known="Charge Cell Core"),
           result="Took 2 × Copper Filament.", box=(470, 760, 900, 1010), lead=elbow((900, 760), (1208, 158)),
           close_state="hover", tag="20:30 frame of the scrappers' camp: no heap at this spot, the bracket marks where its bounds would be")

# a real cargo strongbox (den-from-the-yard existing-strongbox-open.png) after Take all with a full pack: what was taken
# is gone from the cache, the rest stays (LootPanel.TakeAll; Describe lists the cache's own order)
BOX_LEFT = [("lattice_shard", 1), ("micro_capacitor", 2), ("medkit", 2)]
loot_board("loot-strongbox-pack-full.html", "Loot: Take all with a full pack", "bg-strongbox.jpg", True, "Stripped cargo strongbox", BOX_LEFT,
           "lattice_shard", "focus", (40, 40, 24.2, 30.0, 27.9, 30.0), loot_card("lattice_shard", 1, 0),
           result="Took Scrap Alloy ×2, Nanite Residue ×1. Your pack is full: Quantum Lattice Shard ×1, Micro Capacitor ×2, Medkit ×2 stays in the cache.",
           result_refused=True, box=(387, 533, 1109, 1040), lead=elbow((1109, 533), (1208, 158)))

# third person: the colonist stands between the camera and the cache (stand-in bracket: no cache in this frame)
loot_board("loot-third-person.html", "Loot: third person", "bg-colonist-berms.jpg", True, "Scrap heap", HEAP, "copper_filament", "focus",
           (21, 40, 18.7, 30.0, 22.4, 30.0), loot_card("copper_filament", 2, 6),
           box=(640, 560, 1080, 830), lead=elbow((1080, 560), (1208, 158)),
           tag="follow camera; the bracket marks a stand-in cache in front of the colonist")


# ---------------------------------------------------------------- the home locker (first person, 1:1)
def name_sorted(d):
    return sorted(d.items(), key=lambda kv: name(kv[0]).encode())     # StringComparer.Ordinal on the name


LK = {"cw": 88, "ch": 74, "pack_x": 140, "card_x": 640, "card_w": 312, "lock_x": 968, "top": 120}


def stash_card(iid, count_where, locked=False, salvage=True):
    it = IT[iid]
    pl = price_line(iid)
    h = card_head(iid, f'{count_where} · {RARITY[it["rarity"]]}', chip_icon="materials")
    h += picbox(iid)
    if pl: h += f'<div class="price-note">{esc(pl)}</div>'
    h += facts_html(sections=item_facts_item(iid))
    if locked: h += reason("Locked · kept by Store all and never sold", "check").replace('"ic ic-s"', '"ic ic-s"')
    h += f'<div class="desc">{esc(it["description"])}</div>'
    if salvage: h += f'<div class="desc">Salvage: Store all salvage takes it.</div>'
    return h


def locker_board(fname, title, pack, locker, sel, sel_side, focus, notice_text=None, notice_refused=False, larger=False,
                 carry=(36.4, 30.0), locker_cap=60, card_html=None, pack_scroll=0, lock_scroll=0):
    lt = larger
    cw, ch = LK["cw"], LK["ch"]
    colw = 5 * cw + 4 * 8 + 11
    vig = vignette("locker" + ("-lt" if lt else ""), [(90, 70, 1000, 1060), (920, 70, 1500, 760)])
    body = layer("bg/bg-locker.jpg") + layer(vig, 1.0) + hud_frame()
    pk, lk = name_sorted(pack), name_sorted(locker)
    rows_vis = 6 if not lt else 5

    def column(x, items, cap, side, head_html, sub_html, scroll):
        h = head_html + '<div class="ov-rule"><div class="a"></div><div class="b"></div></div>' + sub_html
        if not items:
            h += f'<div style="margin:-2px 0 10px 0">{reason("The locker is empty." if side == "locker" else "Your pack is empty.", "info", m=side + "-empty")}</div>'
        vh = rows_vis * (ch + 8) + 5
        h += f'<div class="sv pad5" data-scroll="{scroll}" style="height:{vh}px" id="stash-{side}-scroll"><div class="svc"><div class="grid" id="stash-{side}-grid">'
        for k in range(cap):
            last = (k % 5 == 4)
            if k < len(items):
                iid, q = items[k]
                st = ("focus" if focus == "cell" else "sel") if (iid == sel and side == sel_side) else ""
                h += cell(iid, q, st, locked=(iid == "scrap_coil"), w=cw, h=ch, last=last)
            else:
                h += cell(None, state="empty", w=cw, h=ch, last=last)
        h += '</div></div></div>'
        return f'<div class="ov over" style="left:{x}px;top:{LK["top"]}px;width:{colw}px" id="stash-{side}">{h}</div>'

    cwt, ccap = carry
    pw_ = round(pack_weight(pack), 1)
    ph = f'<div class="ov-head">{ic("back-pack", "l")}<span class="t-title" data-m="ph">FIELD PACK</span></div>'
    psub = f'<div class="ov-line" style="margin:-4px 0 10px 0">{packline(len(pack), 40, pw_, 30.0, cwt, ccap, title=False, m="pk")}</div>'
    lh = f'<div class="ov-head">{ic("home", "l")}<span class="t-title" data-m="lh">HOME LOCKER</span></div>'
    lsub = (f'<div class="ov-line pack" style="margin:-4px 0 10px 0"><span class="t-label v" data-m="lstacks">{len(locker)} / {locker_cap} STACKS</span>'
            f'<span class="t-text" data-m="litems">{sum(locker.values())} items</span></div>')
    body += column(LK["pack_x"], pk, 40, "pack", ph, psub, pack_scroll) + column(LK["lock_x"], lk, locker_cap, "locker", lh, lsub, lock_scroll)
    if sel and card_html:
        items = pk if sel_side == "pack" else lk
        k = [i for i, _ in items].index(sel)
        row = k // 5 - ((pack_scroll if sel_side == "pack" else lock_scroll) // (ch + 8))
        cy = LK["top"] + 92 + row * (ch + 8) - 14
        body += cf(cls="float over", cuts="14 6 14 6", tone="cyan-dim", fill="bg-panel", lw=1.5, marks=True,
                   style=f"left:{LK['card_x']}px;top:{max(LK['top'], min(cy, 700 - 420))}px;width:{LK['card_w']}px", inner=card_html,
                   attrs=' id="stash-details"')
    s = IT.get(sel) if sel else None
    band = ''
    if s:
        here = (locker if sel_side == "locker" else pack)[sel]
        sal = " · salvage" if sel not in ("medkit", "water_flask", "field_bandage", "nano_cell", "karaveen_flatbread", "trail_ration", "field_toolkit") else ""
        lockd = " · locked" if sel == "scrap_coil" else ""
        band += (f'<div class="ov-line"><span class="t-text" data-m="sel">{esc(s["name"])} · {here} '
                 f'{"in the locker" if sel_side == "locker" else "in your pack"} · {kg(s["weightKg"])} kg each{sal}{lockd}</span></div>')
    else:
        band += '<div class="ov-line"><span class="t-text" data-m="sel">Select a stack in your pack or the locker.</span></div>'
    if notice_text:
        band += f'<div class="ov-line">{notice(notice_text, notice_refused, m="notice")}</div>'
    from_pack = s is not None and sel_side == "pack"
    from_locker = s is not None and sel_side == "locker"
    here = (locker if sel_side == "locker" else pack).get(sel, 0) if s else 0
    band += '<div class="ov-acts" id="stash-actions">'
    band += btn("Store 1", enabled=from_pack, lead="forward", ident="stash-store-one")
    band += btn(f"Store stack · {here}" if from_pack else "Store stack", enabled=from_pack, lead="forward", ident="stash-store-all")
    band += btn("Take 1", enabled=from_locker, lead="back", ident="stash-take-one", focus=(focus == "take"))
    band += btn(f"Take stack · {here}" if from_locker else "Take stack", enabled=from_locker, lead="back", ident="stash-take-all")
    band += btn("Store all", ident="stash-store-every")
    band += btn("Store all salvage", primary=True, focus=(focus == "salvage"), ident="stash-store-salvage")
    band += '</div>'
    band += hints([hint(["Shift", "+", "@mouse-left"], "Move stack", first=True, m="h1"),
                   hint(["Ctrl", "+", "@mouse-left", "/", "Enter"], "Move one", m="h2"),
                   hint(["@mouse-right", "/", "L"], "Lock", m="h3"), close_hint(m="h4")], "ov-hints")
    top = 768 if not lt else 740
    body += f'<div class="ov over" style="left:140px;top:{top}px;width:1320px" id="stash-band">{band}</div>'
    page(fname, title, body, larger=lt)


PACK_K = {"trail_ration": 2, "copper_filament": 6, "optic_lens_cracked": 1, "droid_servo_damaged": 2, "field_bandage": 3,
          "field_toolkit": 1, "karaveen_flatbread": 1, "medkit": 2, "micro_capacitor": 3, "nanite_residue": 9,
          "nano_cell": 4, "padded_liner": 2, "propellant_tin": 2, "alloy_plate": 2, "rivet_stock": 4,
          "salvaged_chest_plate": 1, "scrap_alloy": 14, "scrap_coil": 1, "strap_webbing": 5, "water_flask": 1,
          "wound_coil": 1}
LOCK_K = {"charge_cell_core": 1, "copper_filament": 12, "med_dressing": 4, "nanite_residue": 20, "rivet_stock": 10,
          "scrap_alloy": 6, "strap_webbing": 3, "hardened_slug_core": 1}
EQUIP = 7.2
pw = pack_weight(PACK_K)
print("locker pack weight", round(pw, 2), "carried", round(pw + EQUIP, 1), "kinds", len(PACK_K))

locker_board("locker-main.html", "Locker: main", PACK_K, LOCK_K, "scrap_alloy", "pack", "cell",
             carry=(round(pw + EQUIP, 1), 30.0), card_html=stash_card("scrap_alloy", "14 carried · 6 in the locker"))

KEEP = {"trail_ration", "field_bandage", "field_toolkit", "karaveen_flatbread", "medkit", "nano_cell", "water_flask", "scrap_coil"}
moved = {k: v for k, v in PACK_K.items() if k not in KEEP}
pack2 = {k: v for k, v in PACK_K.items() if k in KEEP}
lock2 = dict(LOCK_K)
for k, v in moved.items():
    lock2[k] = lock2.get(k, 0) + v
units = sum(moved.values())
msg = f"Stored {units} items of salvage ({len(moved)} kinds) in the locker. 1 locked kind stays in your pack (Scrap Coil)."
print(msg)
pw2 = pack_weight(pack2)
locker_board("locker-stored-salvage.html", "Locker: after Store all salvage", pack2, lock2, "scrap_coil", "pack", "salvage",
             notice_text=msg, carry=(round(pw2 + EQUIP, 1), 30.0),
             card_html=stash_card("scrap_coil", "1 carried", locked=True, salvage=True))

EARLY_P = {"scrap_coil": 1, "field_toolkit": 1, "water_flask": 1, "medkit": 1, "scrap_alloy": 3, "nanite_residue": 2}
pw3 = pack_weight(EARLY_P)
locker_board("locker-empty.html", "Locker: empty (first visit)", EARLY_P, {}, "scrap_alloy", "pack", "cell",
             carry=(round(pw3 + 4.1, 1), 30.0), card_html=stash_card("scrap_alloy", "3 carried"))

# a locker stack selected and Take refused: the pack already holds Scrap Alloy to its stack limit (30)
PACK_T = {"scrap_alloy": 30, "copper_filament": 6, "micro_capacitor": 3, "medkit": 2, "water_flask": 1, "scrap_coil": 1}
pwt = pack_weight(PACK_T)
print("take-refused pack weight", round(pwt, 2))
locker_board("locker-take-refused.html", "Locker: Take refused", PACK_T, LOCK_K, "scrap_alloy", "locker", "cell",
             notice_text="Your pack cannot hold more Scrap Alloy (limit 30).", notice_refused=True,
             carry=(round(pwt + 3.7, 1), 30.0), card_html=stash_card("scrap_alloy", "6 in the locker · 30 carried"))

# a full locker (60 stacks: the 8 stacks of locker-main plus 52 other kinds, one each) with Larger Text
FULL_L = {}
pool = [i for i in IT if i not in PACK_K and i not in LOCK_K and "magazine" not in IT[i]["tags"] and
        ((IT[i]["icon"] or "") in ICONFILES or (IT[i]["icon"] or "") in SPRITE)]
for i in pool[:52]:
    FULL_L[i] = 1
for k, v in LOCK_K.items():
    FULL_L[k] = v
FULL_L = dict(list(FULL_L.items())[:60])
print("full locker stacks", len(FULL_L), "items", sum(FULL_L.values()))
locker_board("locker-full-larger-text.html", "Locker: full, Larger Text", PACK_K, FULL_L, "propellant_tin", "pack", "cell",
             notice_text="The locker is full (60 stacks). Take something out first.", notice_refused=True, larger=True,
             carry=(round(pw + EQUIP, 1), 30.0), card_html=stash_card("propellant_tin", "2 carried"))


# ---------------------------------------------------------------- the bunk
def rest_board(fname, title, larger=False, focus=0):
    body = layer("bg/bg-bunk-2030.jpg") + hud_frame()
    body += svg(bracket(432, 572, 1018, 1052) + leader(elbow((1018, 572), (1100, (300 if not larger else 250) + 30))))
    t1 = "A thin mattress on a welded frame, a blanket that still smells of caravan dust. It is 20:30. Vitality 78 / 102."
    t2 = "Resting restores your vitality and nano charge and saves your progress. From now on, Continue wakes you here."
    h = (f'<div class="ov-head">{ic("bed", "l")}<span class="t-title">BUNK</span>'
         f'<span class="t-text" style="margin-left:12px">Rest and save</span></div>'
         f'<div class="ov-rule"><div class="a"></div><div class="b"></div></div>'
         f'<div class="t-body wrap c-white" id="rest-text">{esc(t1)}</div>'
         f'<div class="t-body wrap c-wdim" style="margin-top:10px">{esc(t2)}</div><div style="height:6px"></div>')
    for k, (label, icn, ident) in enumerate([("Sleep until morning · 06:30", "moon", "rest-morning"), ("Rest until evening · 18:30", "sun", "rest-evening"),
                                             ("Rest a while", "clock", "rest-short")]):
        f = k == focus
        h += cf(cls="choice" + (" focus" if f else ""), cut=6, tone="cyan-dim", fill="bg-raised" if f else "bg-cell", lw=1.5,
                inner=ic(icn, "m") + f'<span class="t-label">{esc(label)}</span>' + ('<i class="fbar"></i>' + brk(8, out=True) if f else ""),
                attrs=f' id="{ident}"')
    h += hints([hint(["Tab"], "Select", first=True), hint(["Enter"], "Confirm"), close_hint()], "ov-hints")
    body += cf(cls="ov plate", cuts="16 6 16 6", tone="cyan-dim", fill="bg-panel", lw=1.5, marks=True,
               style=f"left:1100px;top:{300 if not larger else 250}px;width:{560 if not larger else 640}px", inner=h, attrs=' id="rest-panel"')
    page(fname, title, body, larger=larger)


rest_board("rest-main.html", "Bunk: rest")
rest_board("rest-larger-text.html", "Bunk: rest, Larger Text", larger=True, focus=1)

# the counter's shade: clear over the trader on the right, darker behind the display on the left (one texture)
subprocess.run(["magick", "-size", "960x540", "xc:#020809", "-alpha", "set", "-channel", "A", "-fx",
                "sv=clamp((i*2-1150)/-420); 0.12+0.50*sv*sv*(3-2*sv)", "+channel",
                os.path.join(HERE, "tex", "shade-counter-2.png")], check=True)
json.dump(BOARDS, open(os.path.join(HERE, "work", "boards-2.json"), "w"), indent=1)
