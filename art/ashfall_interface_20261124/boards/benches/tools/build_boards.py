#!/usr/bin/env python3
"""Write every benches board (HTML) from the real data. Usage: python3 -I build_boards.py

Three screens: the recipe window (CityState.Fabricator), the hand-assembly bench overlay (CityState.Assembly) and the
Lattice Jack sector overlay (CityState.Grid). Every string on a board is quoted from the game (SPEC.md gives file:line);
the assumed save state is written in SPEC.md, "Save state shown". Round 2 (24 Nov 2026 night): the shared rules of
boards/RULES.md (key hints 1, focus 2.2, refusals 3, overflow 4, the bark caption 5, lettering 7) and REVIEW-1.json.
Round 3 (CHANGES-3.md): the bench caption plate measured from the rendered line (caption, tools/check.js barkPlates) and
the pack-it-in hint drawn cap first (abandon_control).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARDS = []


def page(name, title, body, larger=False, backdrop=None, shade=False):
    cls = "af-larger-text" if larger else ""
    bg = f'<img class="bg" src="backdrops/{backdrop}.png">' if backdrop else ""
    sh = '<div class="shade"></div>' if shade else ""
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=1920">'
           f'<title>{esc(title)}</title><link rel="stylesheet" href="benches.css"></head>'
           f'<body class="{cls}"><div class="stage">{bg}{sh}{body}</div><script src="tools/check.js"></script></body></html>')
    open(os.path.join(ROOT, name + ".html"), "w", encoding="utf-8").write(doc)
    BOARDS.append((name, title))


def span(cls, text, style=""):
    return f'<span class="{cls}" style="{style}">{esc(text)}</span>'


def rich(text):
    """BenchTutorScript.PromptText rich text: <b>…</b> becomes the 600 weight."""
    return esc(text).replace("&lt;b&gt;", '<span class="b">').replace("&lt;/b&gt;", "</span>")


def gap(w):
    return f'<span style="width:{w}px;flex:none"></span>'


def vtrack():
    """The ScrollView's vertical Scroller (RULES.md 4): 8 wide and transparent, tracker 3 wide cyan-faint at its right
    edge, dragger 3 wide cyan-dim, at least 40 long (check.js sizes it and shows it only while the content is taller)."""
    return (f'<div class="vtrack abs" style="right:0;top:8px;bottom:8px;width:8px">'
            f'<div class="abs" style="left:5px;top:0;bottom:0;width:3px;background:{P["cyan-faint"]}"></div>'
            f'<div class="vdrag abs" style="left:5px;top:0;width:3px;height:40px;background:{P["cyan-dim"]}"></div></div>')


def reason_line(icon_name, kind, text, width, larger=False, top=10):
    """RULES.md 3: AshfallIcon 16 (20 Larger Text), 6, the game's sentence in the text face 500 at the count size.
    kind 'refused' / 'unavailable': icon and text amber-text; 'info': icon cyan, text white; 'ok': icon mint, text white."""
    s = 20 if larger else 16
    tone_icon = {"refused": "amber-text", "unavailable": "amber-text", "info": "cyan", "ok": "mint"}[kind]
    tone_text = "t-amber-text" if kind in ("refused", "unavailable") else "t-white"
    return (f'<div class="row" style="margin-top:{top}px;align-items:flex-start;flex:none">{icon(icon_name, s, tone_icon, style="margin-top:2px")}'
            f'<span class="af-reason {tone_text}" style="margin-left:6px;width:{width - s - 6}px">{esc(text)}</span></div>')


# =====================================================================================================================
# 1. THE RECIPE WINDOW (CityState.Fabricator): the station's own display
# =====================================================================================================================
GROUPS = ["Refined components", "Mark I pistol mods", "Mark II pistol mods", "Weapons", "Weapon mods", "Armour",
          "Packs and pack upgrades", "Armour upgrades"]                     # WardCrafting.asset:2915-2929
LIST = [  # (group index, recipe name) in data order (FabricatorPanel.Build walks RecipeGroup, then data order)
    (0, "Wound Copper Coil"), (0, "Charge Cell Core"), (0, "Refined Alloy Plate"), (0, "Free the servos"),
    (0, "Break down slag"), (0, "Draw down cable"), (0, "Purge bloom crust"), (0, "Press ceramic plate"), (0, "Open fab core"),
    (1, "Stabilised Pistol Grip"), (1, "Salvaged Capacitor Cell"), (1, "Bored Alloy Barrel"),
    (2, "Gyro-Braced Grip"), (2, "Lattice-Focused Barrel"), (2, "Overclocked Charge Cell"),
    (3, "Field Rifle"), (4, "Precision Rifle Barrel"),
    (5, "Field Helmet"), (5, "Field Arm Guards"), (5, "Field Gloves"), (5, "Field Leg Armour"), (5, "Field Vest"),
    (5, "Field Vest plate repair"), (5, "Warden Plate Carrier"), (5, "Field Boots"),
    (6, "Stitched Canvas Rucksack"), (6, "Side Pouch Pair"), (6, "Padded Hip Belt"), (6, "Karaveen Frame Pack"),
    (6, "Warden Patrol Pack"), (6, "Nanoweave Expansion Pouch"), (6, "Servo Load Lifter"), (6, "Warden Assault Ruck"),
    (6, "Field Bandage"), (6, "Medkit"), (6, "Trauma Kit"), (6, "Standard Ballistic Slugs"), (6, "Armour-Piercing Rounds"),
    (6, "Disruptor Shock Rounds"), (7, "Impact Liner"), (7, "Thermal Liner"), (7, "Ablative Chest Plate"),
]
# row tags (FabricatorPanel.cs:252), each with its icon so the state is never colour alone; "×N" (N carried) gets the pack
STATE_ICON = {"Pinned": "pin", "Working": "clock", "On the bench": "bench", "Locked": "lock", "Fitted": "check",
              "By hand": "bench", "Ready": "craft"}
STATE_TONE = {"Pinned": "cyan", "Working": "cyan-bright", "On the bench": "amber-text", "Locked": "grey", "Fitted": "mint",
              "By hand": "cyan", "Ready": "cyan"}

# save state S (SPEC.md): Steady Hands done, the grip fitted at Fine; Mark II schematics from the foreman's control core
STATES_S = {"Wound Copper Coil": "By hand", "Charge Cell Core": "", "Refined Alloy Plate": "×3", "Free the servos": "Locked",
            "Break down slag": "Locked", "Draw down cable": "Locked", "Purge bloom crust": "Locked",
            "Press ceramic plate": "Locked", "Open fab core": "Locked", "Stabilised Pistol Grip": "Fitted",
            "Salvaged Capacitor Cell": "", "Bored Alloy Barrel": "Locked", "Gyro-Braced Grip": "Ready",
            "Lattice-Focused Barrel": "", "Overclocked Charge Cell": "", "Field Rifle": "", "Precision Rifle Barrel": "",
            "Field Helmet": "×1", "Field Arm Guards": "", "Field Gloves": "Locked", "Field Leg Armour": "Locked",
            "Field Vest": "Locked", "Field Vest plate repair": "Locked", "Warden Plate Carrier": "Locked", "Field Boots": "Locked"}
for _g, _n in LIST:
    STATES_S.setdefault(_n, "Locked")
STATES_S["Field Bandage"] = ""
STATES_S["Medkit"] = "Ready"

STAT_ROWS = [  # label, NOW, WITH MOD, CHANGE, better(+1)/worse(-1)/0 (pistol + Stabilised Grip Fine, preview Gyro-Braced Grip)
    ("Damage", "34", "34", "", 0), ("Fire interval", "0.28 s", "0.28 s", "", 0), ("Range", "30 m", "30 m", "", 0),
    ("Recoil", "28", "23", "−5", 1), ("Nano capacity", "100", "100", "", 0), ("Nano per shot", "9", "9", "", 0),
    ("Nano refill", "30/s", "30/s", "", 0), ("Aim assist", "3.5°", "4.5°", "+1°", 1), ("Accuracy", "0", "0", "", 0),
    ("Spread", "4.0°", "4.0°", "", 0), ("Aim sway", "0.25°", "0.22°", "−0.03°", 1), ("Side kick", "0.08°", "0.06°", "−0.02°", 1),
    ("Recovery", "0.14 s", "0.14 s", "", 0), ("Rapid-fire scatter", "7%", "6%", "−1%", 1),
]
# the same pistol, preview the Lattice-Focused Barrel (WardCrafting.asset:298-314: spread −20 %, damage +45 %, range +12,
# fire interval +8 %); fire interval rises, which is worse (CraftingText.Improves)
STAT_ROWS_BARREL = [
    ("Damage", "34", "49.3", "+15.3", 1), ("Fire interval", "0.28 s", "0.30 s", "+0.02 s", -1), ("Range", "30 m", "42 m", "+12 m", 1),
    ("Recoil", "28", "28", "", 0), ("Nano capacity", "100", "100", "", 0), ("Nano per shot", "9", "9", "", 0),
    ("Nano refill", "30/s", "30/s", "", 0), ("Aim assist", "3.5°", "3.5°", "", 0), ("Accuracy", "0", "0", "", 0),
    ("Spread", "4.0°", "3.2°", "−0.8°", 1), ("Aim sway", "0.25°", "0.25°", "", 0), ("Side kick", "0.08°", "0.08°", "", 0),
    ("Recovery", "0.14 s", "0.14 s", "", 0), ("Rapid-fire scatter", "7%", "7%", "", 0),
]
# the same pistol with the Lattice-Focused Barrel and the Overclocked Charge Cell fitted too (WeaponLoadout.Compute)
STAT_ROWS_R6 = [("Damage", "49.3", "", "", 0), ("Fire interval", "0.30 s", "", "", 0), ("Range", "42 m", "", "", 0),
                ("Recoil", "28", "", "", 0), ("Nano capacity", "160", "", "", 0), ("Nano per shot", "7", "", "", 0),
                ("Nano refill", "39/s", "", "", 0), ("Aim assist", "3.5°", "", "", 0), ("Accuracy", "0", "", "", 0),
                ("Spread", "3.2°", "", "", 0), ("Aim sway", "0.25°", "", "", 0), ("Side kick", "0.08°", "", "", 0),
                ("Recovery", "0.14 s", "", "", 0), ("Rapid-fire scatter", "7%", "", "", 0)]


def win_geo(larger):
    return dict(x=96, y=60, w=1728, h=960) if larger else dict(x=248, y=100, w=1424, h=880)


def station_frame(x, y, w, h, notch=None):
    """The station display's frame (REVIEW-1 recipe window 'whole window'): a brighter edge, CutFrame line 2 `cyan` with
    `cyan-bright` corner marks over `bg-panel-deep`, and an inner edge light, a second CutFrame 4 px inside (line 1
    `cyan-dim/0.7`) whose `bg-raised` fill makes the backing teal. Two kit CutFrames, no glow filter."""
    out = frame(x, y, w, h, "", cuts=(28, 12, 28, 12), lw=2, line="cyan", fill="bg-panel-deep", marks=True, mark_len=18,
                mark_tone="cyan-bright", notch=notch, notch_depth=8)
    out += frame(x + 4, y + 4, w - 8, h - 8, "", cuts=(25, 9, 25, 9), lw=1, line="cyan-dim/0.7", fill="bg-raised",
                 notch=(notch - 2) if notch else None, notch_depth=8)
    return out


def close_hint(focused=False, larger=False):
    """`close` drawn as a hint at the right end of the header (RULES.md 1.2); focused (RULES.md 2.2, the hint form):
    Bracket line 1.5 cyan-bright, length 6, padding 0 8, fill bg-raised, KeyCap outline and word white."""
    h = 40 if larger else 32
    word_tone = "white" if focused else "white-dim"
    inner = hint(["Esc"], "Close", larger, word_tone, cap_tone="white" if focused else "white-dim")
    w = (126 if larger else 100)
    body = f'<div class="row" style="height:{h}px;padding:0 8px;justify-content:center">{inner}</div>'
    if focused:
        return (f'<div class="rel" style="width:{w}px;height:{h}px;background:{"rgba(11,38,43,0.7)"}">{body}'
                f'<div class="abs" style="left:0;top:0">{brackets(w, h, 6, 1.5, "cyan-bright", halo=False)}</div></div>')
    return f'<div class="rel" style="width:{w}px;height:{h}px">{body}</div>'


def recipe_row(name, state, selected=False, focused=False, larger=False, w=372):
    """fab-recipe: name and its tag. Selected (RULES.md 2.2): CutFrame outline cyan 1.5 and bg-raised, lettering white, no
    bar. Keyboard focus (always on the selected row: the list is one roving tab stop) adds the bar 2.5 x 20 and the
    Bracket corners 3 px outside the outline."""
    h = 40 if larger else 34
    rw = w - 8 - 14          # 8 from the frame, 14 kept clear on the right for the scroll track (RULES.md 4: 11 at least)
    locked = state == "Locked"
    st = ""
    if state:
        if state.startswith("×"):
            ic, tn = "back-pack", "white-dim"
        else:
            ic, tn = STATE_ICON.get(state), STATE_TONE.get(state, "white-dim")
        isz = 20 if larger else 16
        st = (f'<span class="row" style="margin-left:auto;margin-right:12px">{icon(ic, isz, tn)}{gap(5)}'
              + span(f"af-caption t-{tn}", state) + "</span>")
    name_cls = "af-body " + ("t-white" if (selected or focused) else ("t-grey" if locked else "t-white"))
    inner = f'<div class="row" style="height:{h}px;padding-left:16px">{span(name_cls, name, "max-width:" + str(rw - 130) + "px")}{st}</div>'
    if selected or focused:
        marks = focus_marks(rw, h, outline=selected, bar_x=4, bar_h=20) if focused else ""
        return box(rw, h, inner + marks, cuts=(4, 4, 4, 4), lw=1.5 if selected else 0.01, line="cyan" if selected else None,
                   fill="bg-raised", style="margin-left:8px")
    return f'<div style="height:{h}px;flex:none;width:{rw + 8}px">{inner}</div>'


def recipe_list(states, selected, focus_row, start, larger=False, w=372, h=702):
    rows = []
    prev_group = None
    hh = 30 if not larger else 36
    items = []
    for g, n in LIST:
        if g != prev_group:
            items.append(("h", g, None))
            prev_group = g
        items.append(("r", g, n))
    used = 0
    rh = 40 if larger else 34
    for kind, g, n in items[start:]:
        if kind == "h":
            if used + hh > h - 8:
                break
            # group heading: a section heading, caption 14 caps `cyan` (RULES.md 7), the hairline after it cyan-faint
            rows.append(f'<div class="row" style="height:{hh}px;padding-left:16px;flex:none;width:{w - 14}px">'
                        f'{span("af-caption t-cyan", GROUPS[g].upper(), "letter-spacing:0.8px")}'
                        f'<div style="flex-grow:1;height:1px;background:{P["cyan-faint"]};margin:0 6px 0 10px"></div></div>')
            used += hh
        else:
            if used + rh > h - 8:
                break
            rows.append(recipe_row(n, states.get(n, ""), selected=(n == selected), focused=(n == focus_row), larger=larger, w=w))
            used += rh
    # the list's ScrollView track (RULES.md 4), the dragger where the window starts in the 42 schematics
    total = len(items)
    track_h = h - 16
    drag_h = max(40, track_h * min(1, 20 / total))
    drag_y = 8 + (track_h - drag_h) * (start / max(1, total - 20))
    track = (f'<div class="abs" style="right:3px;top:8px;width:3px;height:{track_h}px;background:{P["cyan-faint"]}"></div>'
             f'<div class="abs" style="right:3px;top:{drag_y:.0f}px;width:3px;height:{drag_h:.0f}px;background:{P["cyan-dim"]}"></div>')
    body = f'<div class="col" style="padding-top:6px">{"".join(rows)}</div>{track}'
    return box(w, h, body, cuts=(6, 6, 6, 6), lw=1, line="cyan-faint", fill="bg-cell")


def lock_button(label, locked, focused=False, larger=False, margin="0 8px 6px 0"):
    """fab-lock-<i>-<itemId> (RecipePinView.UpdateLock: "Lock" / "Unlock" + the item's name for a tag input), sized to
    its text. Locked: `lock` amber-text, outline amber-dim 1.5 (a state with its own icon); open: `unlock`, cyan-dim 1."""
    h = 34 if larger else 30
    isz = 18 if larger else 14
    cw = (10.6 if larger else 8.4)   # af-label advance per character, generous (Chromium measure: ~10.1 at 23, ~8.0 at 18)
    w = int(len(label) * cw + isz + 6 + 30)
    txt = "t-white" if focused else ("t-amber-text" if locked else "t-white-dim")
    inner = (f'<div class="row" style="height:100%;padding-left:14px">{icon("lock" if locked else "unlock", isz, "amber-text" if locked else "white-dim")}'
             f'{gap(6)}{span("af-label " + txt, label)}</div>')
    marks = focus_marks(w, h, outline=True, bar_x=5, bar_h=16) if focused else ""
    return box(w, h, inner + marks, cuts=(4, 4, 4, 4), lw=1.5 if locked else 1, line="amber-dim" if locked else "cyan-dim",
               fill="bg-raised" if focused else "bg-cell", style=f"margin:{margin}")


def input_row(art_name, name, qty, counts, have, need, locker=0, locks=None, larger=False, w=572, focus_lock=None, named=False):
    """fab-input: picture, 'Name ×N', the counts line (home icon 16 when the locker feeds it), one segment per unit only
    while the quantity is 4 or less (SegmentMeter 12 x 7; the counts line says the rest), status icon, and the pinned
    recipe's lock buttons: at the row's end for an item input (plain Lock / Unlock), on their own row under the counts,
    sized to their text and wrapping, for a tag input (Lock + the item's name)."""
    short = need > 0
    h = 58 if larger else 50
    cell = box(56 if not larger else 64, h - 6, f'<div class="row" style="width:100%;height:100%;justify-content:center">{art(art_name, 40 if not larger else 46)}</div>',
               cuts=(4, 4, 4, 4), lw=1, line="cyan-faint", fill="bg-cell")
    cnt_cls = "af-caption " + ("t-amber-text" if short else "t-white-dim")
    hs = 20 if larger else 16
    home = (icon("home", hs, "cyan") + gap(5)) if locker else ""
    text = (f'<div class="col" style="margin-left:12px;min-width:0">{span("af-body t-white", f"{name} ×{qty}")}'
            f'<div class="row" style="margin-top:2px">{home}{span(cnt_cls, counts)}</div></div>')
    ss = 23 if larger else 18
    status = icon("warning", ss, "amber") if short else icon("check", ss, "mint")
    meter = ""
    if qty <= 4:
        sw, sh = (15, 9) if larger else (12, 7)
        meter = pips(qty, min(have, qty), size=(sw, sh), gap=3, on="cyan") + gap(10)
    end_locks, under = "", ""
    if locks:
        if named:
            btns = "".join(lock_button(lab, lk, focused=(focus_lock == i), larger=larger) for i, (lab, lk) in enumerate(locks))
            under = f'<div class="row" style="flex-wrap:wrap;padding:6px 0 0 {68 if not larger else 76}px;width:{w}px">{btns}</div>'
        else:
            btns = "".join(lock_button(lab, lk, focused=(focus_lock == i), larger=larger, margin="0") for i, (lab, lk) in enumerate(locks))
            end_locks = f'<span class="row" style="margin-left:12px">{btns}</span>'
    top = (f'<div class="row" style="min-height:{h}px">{cell}{text}'
           f'<span class="row" style="margin-left:auto">{meter}{status}{end_locks}</span></div>')
    return f'<div class="col" style="flex:none;border-bottom:1px solid {P["cyan-faint"]};padding-bottom:{4 if under else 0}px">{top}{under}</div>'


def button(label, w, kind="normal", focused=False, disabled=False, icon_name=None, larger=False, mr=10):
    """An action. Focused (RULES.md 2.2): the bar 2.5 x 20, Bracket corners 3 px outside the button's own outline, the band
    (bg-raised; the primary keeps its own fill), lettering white. Unavailable (RULES.md 3): the whole control at 0.45 and its
    leading icon replaced by `lock` (a 16 `lock` before a label with no icon)."""
    h = 44 if larger else 40
    line, fill, txt, lw = "cyan-dim", "bg-cell", "t-white", 1.5
    ic_tone = "white-dim"
    if kind == "primary":
        line, fill, txt, ic_tone = "cyan", "cyan-faint/0.9", "t-cyan-bright", "cyan-bright"
    if kind == "danger":
        line, txt = "amber-dim", "t-amber-text"
    isz = (20 if icon_name == "craft" else 18) if icon_name else 16
    if larger:
        isz = int(isz * 1.25)
    if disabled:
        icon_name, ic_tone = "lock", "white-dim"
    if focused:
        txt = "t-white"
        if kind != "primary":
            fill = "bg-raised"
    ic = (icon(icon_name, isz, ic_tone) + gap(8)) if icon_name else ""
    inner = f'<div class="row" style="height:100%;justify-content:center">{ic}{span("af-label " + txt, label)}</div>'
    marks = focus_marks(w, h, outline=True, bar_x=6, bar_h=20) if focused else ""
    return box(w, h, inner + marks, cuts=(6, 0, 6, 0), lw=lw, line=line, fill=fill, cls="dis" if disabled else "",
               style=f"margin-right:{mr}px")


def stat_table(rows, preview=True, larger=False):
    """fab-stats: unruled rows with aligned columns (the header keeps its rule). CHANGE: the signed value (direction) and
    a 16 mark for the judgement, `check` mint better, `warning` amber worse (CraftingText.Improves), never an arrow."""
    rh = 26 if larger else 23
    cols = (142, 62, 74, 92) if not larger else (172, 76, 88, 120)   # 370 / 456: the column less the scroll track's 14
    ms = 20 if larger else 16
    head = (f'<div class="row" style="height:24px;border-bottom:1px solid {P["cyan-dim"]};margin-bottom:3px">'
            + "".join(f'<span class="af-caption t-grey {"right" if i else ""}" style="width:{c}px">{h}</span>'
                      for i, (c, h) in enumerate(zip(cols, ("STAT", "NOW", "WITH MOD", "CHANGE")))) + "</div>")
    out = [head]
    for label, now, wm, ch, better in rows:
        mark = ""
        tn = "t-white"
        if ch and better and preview:
            tn = "t-mint" if better > 0 else "t-amber-text"
            mark = gap(4) + icon("check" if better > 0 else "warning", ms, "mint" if better > 0 else "amber")
        wm_txt = wm if preview else "—"
        out.append(f'<div class="row" style="height:{rh}px">'
                   f'<span class="af-body t-white-dim" style="width:{cols[0]}px">{esc(label)}</span>'
                   f'<span class="af-data t-white right" style="width:{cols[1]}px">{esc(now)}</span>'
                   f'<span class="af-data t-cyan right" style="width:{cols[2]}px">{esc(wm_txt)}</span>'
                   f'<span class="row" style="width:{cols[3]}px;justify-content:flex-end"><span class="af-data {tn}">{esc(ch if preview else "")}</span>{mark}</span></div>')
    return f'<div class="col" style="width:{sum(cols)}px;flex:none">{"".join(out)}</div>'


def slot_card(slot_icon, label, mod, picture=None, selected=False, larger=False, w=384):
    """fab-slot-<slot>: the fitted mod's own item picture (CityCatalog icon class); the slot icon only for 'Empty'.
    Selected (the slot of the schematic shown): CutFrame outline cyan 1.5, bg-raised (RULES.md 2.2)."""
    h = 56 if larger else 50
    empty = mod == "Empty"
    ps = 44 if larger else 38
    pic = (f'<div class="row" style="width:{ps}px;justify-content:center">{icon(slot_icon, 22 if not larger else 27, "cyan-dim")}</div>'
           if empty or not picture else art(picture, ps))
    inner = (f'<div class="row" style="height:100%;padding:0 12px">{pic}'
             f'<div class="col" style="margin-left:12px">{span("af-caption t-white-dim", label)}'
             f'{span("af-body " + ("t-grey" if empty else "t-white"), mod)}</div></div>')
    return box(w, h, inner, cuts=(6, 0, 6, 0), lw=1.5 if selected else 1, line="cyan" if selected else "cyan-faint",
               fill="bg-raised" if selected else "bg-cell", style="margin-bottom:6px")


def recipe_window(name, title, st, larger=False):
    g = win_geo(larger)
    x, y, w, h = g["x"], g["y"], g["w"], g["h"]
    pad = 24
    hdr = 76 if larger else 68
    foot = 52 if larger else 48
    col1 = 440 if larger else 372
    col3 = 470 if larger else 384
    col2 = w - 2 * pad - col1 - col3 - 2 * pad
    body_top = y + hdr + 16
    body_h = h - hdr - foot - 28 - 40   # 40: the notice row over the footer
    c1x = x + pad
    c2x = c1x + col1 + pad
    c3x = c2x + col2 + pad
    out = [station_frame(x, y, w, h, notch=520 if not larger else 640)]
    out.append(f'<div class="abs" style="left:{x + 18}px;top:{y + hdr}px;width:{w - 36}px;height:1px;background:{P["cyan-dim"]}"></div>')
    # header: bench icon, station title (CraftingStationMarker.title) and subtitle; `close` as a hint at the right end
    out.append(f'<div class="abs row" style="left:{x + 34}px;top:{y + 14}px">{icon(st.get("station_icon", "bench"), 28, "cyan")}'
               f'<div class="col" style="margin-left:14px">{span("af-heading t-white g-white", st["station_title"].upper())}'
               f'{span("af-caption t-grey", st["station_subtitle"], "margin-top:2px")}</div></div>')
    out.append(f'<div class="abs" style="right:{1920 - (x + w) + 24}px;top:{y + 18}px">{close_hint(st.get("close_focus", False), larger)}</div>')

    # column 1: SCHEMATICS list
    c1 = [span("af-label t-white-dim", "SCHEMATICS", "margin-bottom:8px")]
    c1.append(recipe_list(st["states"], st["selected"], st.get("focus_row"), st.get("list_start", 0), larger, col1, body_h - 30))
    out.append(f'<div class="abs col" style="left:{c1x}px;top:{body_top}px;width:{col1}px;height:{body_h}px">{"".join(c1)}</div>')

    # column 2: the selected schematic (fab-detail, a ScrollView)
    inner_w = col2 - 14
    c2 = []
    c2.append(span("af-caption t-grey", st["group"].upper(), "letter-spacing:0.8px"))     # kicker: a quiet caption, grey
    pin = ""
    if st.get("pin"):
        p_label, p_focus = st["pin"]
        pinned = p_label == "Unpin recipe"
        pw, ph = (200, 40) if larger else (168, 34)
        pin = box(pw, ph,
                  f'<div class="row" style="height:100%;justify-content:center">{icon("pin", 20 if larger else 16, "cyan-bright" if pinned else "white-dim")}'
                  f'{gap(6)}{span("af-label " + ("t-white" if p_focus else ("t-cyan-bright" if pinned else "t-white-dim")), p_label)}</div>'
                  + (focus_marks(pw, ph, outline=True, bar_x=5, bar_h=20) if p_focus else ""),
                  cuts=(4, 4, 4, 4), lw=1.5 if pinned else 1, line="cyan" if pinned else "cyan-dim",
                  fill="cyan-faint/0.8" if pinned else ("bg-raised" if p_focus else "bg-cell"), style="margin-left:auto")
    locked_tag = ""
    if st.get("locked"):
        locked_tag = (f'<span class="row" style="margin-left:14px">{icon("lock", 18, "grey")}{gap(6)}'
                      f'{span("af-label t-grey", "Locked")}</span>')
    c2.append(f'<div class="row" style="margin-top:2px;min-height:{42 if larger else 36}px;width:{inner_w}px;flex:none">'
              f'{span("af-heading t-white g-white", st["title"].upper())}{locked_tag}{pin}</div>')
    desc_lines = [f'<div class="t-white-dim" style="margin-bottom:6px">{esc(st["desc"])}</div>']
    if st.get("summary"):
        desc_lines.append(f'<div class="t-cyan" style="margin-bottom:6px">{esc(st["summary"])}</div>')
    for c in st["conditions"]:
        desc_lines.append(f'<div class="t-grey">{esc(c)}</div>')
    pic = box(132 if not larger else 150, 112 if not larger else 128,
              f'<div class="row" style="width:100%;height:100%;justify-content:center">{art(st["art"], 96 if not larger else 110, "opacity:.45" if st.get("locked") else "")}</div>'
              + (f'<div class="abs" style="right:8px;bottom:6px">{icon("lock", 22, "grey", halo=True)}</div>' if st.get("locked") else ""),
              cuts=(6, 6, 6, 6), lw=1, line="cyan-faint", fill="bg-cell")
    c2.append(f'<div class="row" style="align-items:flex-start;margin-top:12px;flex:none">{pic}'
              f'<div class="af-body wrap col" style="margin-left:16px;width:{inner_w - (148 if not larger else 166)}px">{"".join(desc_lines)}</div></div>')
    if st.get("magazine"):
        mag_art, mag_name, holds = st["magazine"]
        c2.append(f'<div class="row" style="margin-top:12px;padding:6px 10px;background:rgba(6,20,22,0.55);border-left:2px solid {P["cyan-dim"]};width:{inner_w}px;flex:none">'
                  f'{art(mag_art, 44)}<div class="col" style="margin-left:12px">{span("af-caption t-grey", mag_name.upper())}'
                  f'{span("af-body t-white-dim", " · ".join(holds), "margin-top:2px")}</div></div>')
    c2.append(span("af-label t-white-dim", "PARTS", "margin-top:14px;margin-bottom:4px"))
    for r in st["inputs"]:
        r = list(r)
        locks = r[7] if len(r) > 7 else None
        named = r[8] if len(r) > 8 else False
        c2.append(input_row(*r[:7], locks=locks, larger=larger, w=inner_w, focus_lock=st.get("focus_lock", {}).get(r[1]), named=named))
    if not st["inputs"] and st.get("all_on_bench"):
        c2.append(f'<div class="row" style="margin-top:6px;flex:none">{icon("bench", 20 if larger else 16, "cyan")}{gap(8)}'
                  f'{span("af-body t-white-dim", "All parts are on the bench.")}</div>')
    # actions; while a timed craft runs they stay, disabled (FabricatorPanel.cs:330,335), and the progress block follows
    btns = []
    for b in st["actions"]:
        lab, bw, kind, foc, dis, ic = b
        if lab.startswith("Remove") or lab.startswith("Overhaul"):
            continue   # the weapon's own actions sit in its column (same tab order: after Fit, before the slots)
        btns.append(button(lab, bw if not larger else int(bw * 1.22), kind, foc, dis, ic, larger))
    c2.append(f'<div class="row" style="margin-top:14px;flex:none">{"".join(btns)}</div>')
    if st.get("progress") is not None:
        p, ptxt = st["progress"]
        c2.append(f'<div class="col" style="margin-top:12px;padding:10px 12px;background:rgba(6,20,22,0.55);border-left:3px solid {P["cyan-bright"]};width:{inner_w}px;flex:none">'
                  f'<div class="row">{icon("clock", 18, "cyan-bright")}{gap(8)}{span("af-body t-white g-white", ptxt)}</div>'
                  f'<div class="row" style="margin-top:8px">{line_meter(inner_w - 170, p, "cyan")}{gap(16)}'
                  f'{button("Cancel", 120, "danger", focused=True, larger=larger)}</div></div>')
    rs_icon, rs_kind, rs_text = st["reason"]
    c2.append(reason_line(rs_icon, rs_kind, rs_text, inner_w, larger))
    out.append(f'<div class="abs col scrollv" style="left:{c2x}px;top:{body_top}px;width:{col2}px;height:{body_h}px;padding-right:14px">'
               f'{"".join(c2)}{vtrack()}</div>')

    # column 3: the weapon this schematic belongs to (fab-pistol, a ScrollView): slot cards and the stats table
    c3 = []
    wname, cond, cond_v = st["weapon"]
    # fabricator-stat keeps the whole upper-case string (FabricatorPanel.cs:263; WeaponConditionTests.cs:226) and is not
    # drawn; fab-weapon-name, fab-condition (+ fab-condition-meter) and fab-condition-tags carry it split at " · "
    c3.append(span("af-label t-white", wname))
    parts = cond.split(" · ")
    cond_tone = "t-amber-text" if cond_v < 0.5 else "t-white-dim"
    c3.append(f'<div class="row" style="margin-top:4px;flex:none">{span("af-caption " + cond_tone, parts[0])}{gap(10)}'
              f'{line_meter(120, cond_v, "amber" if cond_v < 0.5 else "mint", tick=False)}</div>')
    if len(parts) > 1:
        tags = "".join(f'<span class="row" style="margin-right:12px">{icon("warning", 16 if not larger else 20, "amber")}{gap(4)}'
                       f'{span("af-caption t-amber-text", p)}</span>' for p in parts[1:])
        c3.append(f'<div class="row" style="margin-top:4px;flex:none">{tags}</div>')
    c3.append('<div style="height:10px;flex:none"></div>')
    wbtns = []
    avail = col3 - 14 - 10
    for b in st["actions"]:
        lab, bw, kind, foc, dis, ic = b
        if lab.startswith("Remove") or lab.startswith("Overhaul"):
            # Remove takes the longer share ("Remove barrel mod" with its lock is the widest real label)
            share = 0.53 if lab.startswith("Remove") else 0.47
            wbtns.append(button(lab, int(avail * share), kind, foc, dis, ic, larger, mr=0))
    if wbtns:
        c3.append(f'<div class="row" style="justify-content:space-between;margin-bottom:12px;width:{col3 - 14}px;flex:none">{"".join(wbtns)}</div>')
    for s in st["slots"]:
        c3.append(slot_card(*s, larger=larger, w=col3 - 14))
    c3.append(span("af-label t-white-dim", "STATS", "margin-top:12px;margin-bottom:4px"))
    c3.append(stat_table(st.get("stats", STAT_ROWS), preview=st.get("preview", False), larger=larger))
    out.append(f'<div class="abs col scrollv" style="left:{c3x}px;top:{body_top}px;width:{col3}px;height:{body_h}px;padding-right:12px">'
               f'{"".join(c3)}{vtrack()}</div>')

    # footer: the notice (modal-notice, RULES.md 3 information: `info` cyan + white), WARD / TIR, the key line as hints
    fy = y + h - foot - 4
    out.append(f'<div class="abs" style="left:{x + 18}px;top:{fy}px;width:{w - 36}px;height:1px;background:{P["cyan-faint"]}"></div>')
    if st.get("notice"):
        out.append(f'<div class="abs" style="left:{x + 34}px;top:{fy - 36}px">'
                   f'{reason_line("info", "info", st["notice"], w - 68, larger, top=0)}</div>')
    out.append(f'<div class="abs row" style="left:{x + 34}px;top:{fy + 15}px">{span("af-caption t-grey", "WARD  /  TIR")}</div>')
    out.append(f'<div class="abs" style="right:{1920 - (x + w) + 34}px;top:{fy + 12}px">'
               + hints_row([(["↑", "↓"], "Schematic"), (["→"], "Actions"), (["Tab"], "Next"), (["Enter"], "Confirm")], larger) + "</div>")
    page(name, title, "".join(out), larger=larger, backdrop=st.get("backdrop", "play_bench"), shade=True)


BRANN = dict(station_title="Salvage workbench", station_subtitle="Brann's Salvage · Fabricate parts and fit pistol mods")
TORR = dict(station_title="Armour bench", station_subtitle="Torr's armoury at Repairs")
PISTOL = ("SCRAP PISTOL", "CONDITION 84 / 100", 0.84)
SLOTS_GRIP_SEL = [("grip", "GRIP", "Stabilised Pistol Grip · Fine", "grip-mk1", True), ("muzzle", "BARREL", "Empty", None, False),
                  ("cell", "NANO CELL", "Empty", None, False)]
SLOTS_NONE = [("grip", "GRIP", "Stabilised Pistol Grip · Fine", "grip-mk1", False), ("muzzle", "BARREL", "Empty", None, False),
              ("cell", "NANO CELL", "Empty", None, False)]
SLOTS_BARREL_SEL = [("grip", "GRIP", "Stabilised Pistol Grip · Fine", "grip-mk1", False), ("muzzle", "BARREL", "Empty", None, True),
                    ("cell", "NANO CELL", "Empty", None, False)]

GYRO = dict(
    BRANN, states=STATES_S, selected="Gyro-Braced Grip", list_start=0, group="Mark II pistol mods", title="Gyro-Braced Grip",
    pin=("Pin recipe", False), art="grip-mk2",
    desc="A grip braced by a live actuator loop. It fights recoil and nudges your aim onto moving machines.",
    summary="Grip mod · replaces Stabilised Pistol Grip: Recoil 28 → 23 · Aim assist 3.5° → 4.5° · Aim sway 0.25° → 0.22° · Side kick 0.08° → 0.06° · Rapid-fire scatter 7% → 6%",
    conditions=["Bench time: 11 s", "Exercises Robotics · +14 XP"],
    inputs=[("actuator", "Intact Actuator", 1, "1 carried · 0 in locker · 0 still needed", 1, 0, 0),
            ("alloy-plate", "Refined Alloy Plate", 2, "1 carried · 1 in locker · 0 still needed", 2, 0, 1)],
    actions=[("Fabricate", 150, "primary", True, False, "craft"), ("Fit to grip", 150, "normal", False, True, None),
             ("Remove grip mod", 170, "normal", False, False, None), ("Overhaul weapon", 160, "normal", False, False, None)],
    reason=("info", "info", "Fabricate it, then fit it here."),
    weapon=PISTOL, slots=SLOTS_GRIP_SEL, preview=True)
recipe_window("r1-recipe-ready", "Recipe window · ready, Fabricate focused", GYRO)

ARMGUARDS = dict(
    BRANN, states=dict(STATES_S, **{"Gyro-Braced Grip": "×1", "Field Arm Guards": ""}), selected="Field Arm Guards",
    focus_row="Field Arm Guards", list_start=14, group="Armour", title="Field Arm Guards", pin=("Pin recipe", False), art="equipment-gloves",
    desc="Curved bracers cut from pipe and panel steel, buckled over the forearm and clear of the elbow for tool and weapon work.",
    conditions=["Bench time: 20 s", "Exercises Engineering · +12 XP"],
    inputs=[("alloy-plate", "Refined Alloy Plate", 2, "2 carried · 0 in locker · 0 still needed", 2, 0, 0),
            ("webbing", "Strap Webbing", 2, "1 carried · 0 in locker · 1 still needed", 1, 1, 0),
            ("rivets", "Rivet Stock", 2, "0 carried · 0 in locker · 2 still needed", 0, 2, 0)],
    actions=[("Fabricate", 150, "primary", False, True, "craft"), ("Fit to weapon", 170, "normal", False, True, None),
             ("Remove", 110, "normal", False, True, None), ("Overhaul weapon", 160, "normal", False, False, None)],
    reason=("warning", "refused", "Missing parts: 1 × Strap Webbing, 2 × Rivet Stock."),
    weapon=PISTOL, slots=SLOTS_NONE, preview=False)
recipe_window("r2-recipe-short", "Recipe window · parts missing, Fabricate unavailable, list row focused", ARMGUARDS)

WORKING = dict(GYRO, states=dict(STATES_S, **{"Gyro-Braced Grip": "Working"}), progress=(0.55, "Fabricating the Gyro-Braced Grip · 5 s left"),
               reason=("clock", "info", "The bench is working. Stay here: Cancel or Esc stops it, and nothing is used until it is finished."),
               notice="Fabricating the Gyro-Braced Grip: 11 s at the bench. Cancel or Esc stops it; nothing is used until it is done.",
               pin=("Pin recipe", False),
               actions=[("Fabricate", 150, "primary", False, True, "craft"), ("Fit to grip", 150, "normal", False, True, None),
                        ("Remove grip mod", 170, "normal", False, True, None), ("Overhaul weapon", 160, "normal", False, True, None)])
recipe_window("r3-recipe-working", "Recipe window · timed craft running, actions held, Cancel focused", WORKING)

POUCH = dict(
    BRANN, states=dict(STATES_S, **{"Gyro-Braced Grip": "×1"}), selected="Side Pouch Pair", focus_row="Side Pouch Pair", list_start=27, group="Packs and pack upgrades",
    title="Side Pouch Pair", pin=None, art="side-pouches", locked=True,
    desc="Two stitched webbing pouches that clip into a pack's pouch socket. More room for small parts.",
    conditions=["Bench time: 6 s", "Exercises Engineering · +3 XP"],
    magazine=("magazine-packcraft", "Packcraft Quarterly · Issue 12", ["Stitched Canvas Rucksack", "Side Pouch Pair", "Padded Hip Belt"]),
    inputs=[("webbing", "Strap Webbing", 2, "1 carried · 0 in locker · 1 still needed", 1, 1, 0),
            ("rivets", "Rivet Stock", 1, "0 carried · 0 in locker · 1 still needed", 0, 1, 0)],
    actions=[("Fabricate", 150, "primary", False, True, "craft"), ("Fit to weapon", 170, "normal", False, True, None),
             ("Remove", 110, "normal", False, True, None), ("Overhaul weapon", 160, "normal", False, False, None)],
    reason=("lock", "unavailable", "Schematic not yet known. Field Supply's magazine shelf: Packcraft Quarterly · Issue 12."),
    weapon=PISTOL, slots=SLOTS_NONE, preview=False)
recipe_window("r4-recipe-sealed", "Recipe window · sealed schematic and the magazine that holds it", POUCH)

VEST_STATES = dict(STATES_S, **{"Field Vest": "Pinned", "Field Vest plate repair": "", "Gyro-Braced Grip": "×1", "Medkit": ""})
VEST = dict(
    TORR, station_icon="armour", backdrop="play_armoury", states=VEST_STATES, selected="Field Vest", list_start=21, group="Armour", title="Field Vest",
    pin=("Unpin recipe", False), art="equipment-vest",
    desc="A canvas plate carrier with a riveted steel plate cut from a machine panel, front and back, and a scrap shoulder pad.",
    conditions=["Bench time: 16 s", "Exercises Engineering · +12 XP"],
    inputs=[("alloy-plate", "Salvaged Ballistic Plate", 3, "3 carried · 0 in locker · 0 still needed", 3, 0, 0, [("Unlock", True)]),
            ("webbing", "Reinforced Canvas Harness", 2, "2 carried · 0 in locker · 0 still needed", 2, 0, 0, [("Lock", False)]),
            ("alloy-plate", "Refined Alloy Plate", 2, "1 carried · 1 in locker · 0 still needed", 2, 0, 1, [("Lock", False)]),
            ("webbing", "Strap Webbing", 4, "4 carried · 0 in locker · 0 still needed", 4, 0, 0, [("Lock", False)]),
            ("rivets", "Rivet Stock", 4, "3 carried · 1 in locker · 0 still needed", 4, 0, 1, [("Lock", False)])],
    actions=[("Build by hand", 190, "primary", True, False, "bench"), ("Fit to weapon", 170, "normal", False, True, None),
             ("Remove", 110, "normal", False, True, None), ("Overhaul weapon", 160, "normal", False, True, None)],
    reason=("bench", "info", "The Field Vest is built by hand at the bench, every time: Build by hand."),
    weapon=PISTOL, slots=SLOTS_NONE, preview=False)
recipe_window("r5-recipe-pinned-byhand", "Recipe window · Torr's armour bench, pinned, Build by hand", VEST)

RUCK_STATES = dict(STATES_S, **{n: "" for n in ("Stitched Canvas Rucksack", "Side Pouch Pair", "Padded Hip Belt", "Nanoweave Expansion Pouch",
                                                 "Servo Load Lifter", "Warden Assault Ruck")})
RUCK_STATES.update({"Stitched Canvas Rucksack": "×1", "Nanoweave Expansion Pouch": "Ready", "Side Pouch Pair": "×12"})
RUCK = dict(
    BRANN, states=RUCK_STATES, selected="Warden Assault Ruck", list_start=27, group="Packs and pack upgrades", title="Warden Assault Ruck",
    pin=("Pin instead", True), art="assault-ruck",
    desc="The Wardens' long-range ruck: full MOLLE webbing for six pouches, a rifle scabbard mount, a load frame and a quick-release harness. Built at Brann's bench from the Warden pattern.",
    conditions=["Fabrication: 12 / 20", "Nanotechnology: 4 / 10", "Bench time: 25 s", "Exercises Nanotechnology · +12 XP"],
    inputs=[("alloy-plate", "Refined Alloy Plate", 3, "1 carried · 2 in locker · 0 still needed", 3, 0, 2),
            ("webbing", "Strap Webbing", 4, "12 carried · 30 in locker · 0 still needed", 4, 0, 30),
            ("nanites", "Any tier-one nanites", 8, "3 carried · 0 in locker · 5 still needed", 3, 5, 0),
            ("wound-coil", "Wound Copper Coil", 2, "0 carried · 0 in locker · 2 still needed", 0, 2, 0),
            ("capacitor", "Any capacitor", 2, "1 carried · 0 in locker · 1 still needed", 1, 1, 0),
            ("servo", "Damaged Servo", 2, "2 carried · 0 in locker · 0 still needed", 2, 0, 0)],
    actions=[("Fabricate", 150, "primary", False, True, "craft"), ("Fit to weapon", 170, "normal", False, True, None),
             ("Remove", 110, "normal", False, True, None), ("Overhaul weapon", 160, "normal", False, False, None)],
    reason=("warning", "refused", "Your skill is too low. Requires Fabrication 20."),
    weapon=("SCRAP PISTOL", "CONDITION 28 / 62 · MISFIRES · NEEDS A BENCH OVERHAUL", 28 / 62), slots=[
        ("grip", "GRIP", "Stabilised Pistol Grip · Fine", "grip-mk1", False), ("muzzle", "BARREL", "Lattice-Focused Barrel", "barrel-mk2", False),
        ("cell", "NANO CELL", "Overclocked Charge Cell", "cell-mk2", False)], preview=False, stats=STAT_ROWS_R6)
recipe_window("r6-recipe-longest", "Recipe window · longest real strings, skill refusal, Pin focused", RUCK)
recipe_window("r7-recipe-larger-text", "Recipe window · Larger Text", GYRO, larger=True)

# r8 / r9: a pinned recipe with a tag input: its lock buttons carry the item names (FabricatorPanel.cs:310-316); the
# longest real case, two named buttons for "Any optic lens" (component:optic: Cracked Optic Lens locked, Optic Visor Lens)
BARREL = dict(
    BRANN, states=dict(STATES_S, **{"Lattice-Focused Barrel": "Pinned"}), selected="Lattice-Focused Barrel", list_start=0,
    group="Mark II pistol mods", title="Lattice-Focused Barrel", pin=("Unpin recipe", False), art="barrel-mk2",
    focus_lock={"Any optic lens": 0},
    desc="A lattice shard seats behind a salvaged optic, focusing each nano pulse. Heavy hits, slightly slower cycling.",
    summary="Barrel mod: Damage 34 → 49.3 · Fire interval 0.28 s → 0.30 s · Range 30 m → 42 m · Spread 4.0° → 3.2°",
    conditions=["Bench time: 12 s", "Exercises Nanotechnology · +14 XP"],
    inputs=[("shard", "Quantum Lattice Shard", 1, "1 carried · 0 in locker · 0 still needed", 1, 0, 0, [("Lock", False)]),
            ("alloy-plate", "Refined Alloy Plate", 2, "1 carried · 1 in locker · 0 still needed", 2, 0, 1, [("Lock", False)]),
            ("wound-coil", "Wound Copper Coil", 2, "0 carried · 0 in locker · 2 still needed", 0, 2, 0, [("Lock", False)]),
            ("optic", "Any optic lens", 1, "2 carried · 0 in locker · 0 still needed", 1, 0, 0,
             [("Unlock Cracked Optic Lens", True), ("Lock Optic Visor Lens", False)], True)],
    actions=[("Fabricate", 150, "primary", False, True, "craft"), ("Fit to barrel", 170, "normal", False, True, None),
             ("Remove barrel mod", 180, "normal", False, True, None), ("Overhaul weapon", 160, "normal", False, False, None)],
    reason=("warning", "refused", "Missing parts: 2 × Wound Copper Coil."),
    weapon=PISTOL, slots=SLOTS_BARREL_SEL, preview=True, stats=STAT_ROWS_BARREL)
recipe_window("r8-recipe-pinned-tags", "Recipe window · pinned, named lock buttons for a tag input, a lock button focused", BARREL)
recipe_window("r9-recipe-pinned-tags-larger", "Recipe window · named lock buttons at Larger Text", BARREL, larger=True)

# r10: the job left on the bench (FabricatorPanel.cs:252 "On the bench", :320, :328, :355)
ONBENCH = dict(
    BRANN, states=dict(STATES_S, **{"Wound Copper Coil": "On the bench"}), selected="Wound Copper Coil", list_start=0,
    group="Refined components", title="Wound Copper Coil", pin=("Pin recipe", False), art="wound-coil",
    desc="Salvaged conductor rewound on a field jig; the heart of any charge circuit.",
    conditions=["Bench time: 4 s", "Exercises Electronics · +3 XP"],
    inputs=[], all_on_bench=True,
    actions=[("Back to the bench", 210, "primary", True, False, "bench"), ("Fit to weapon", 170, "normal", False, True, None),
             ("Remove", 110, "normal", False, True, None), ("Overhaul weapon", 160, "normal", False, False, None)],
    reason=("bench", "info", "This job is on the bench. Build by hand carries on where you left off."),
    weapon=PISTOL, slots=SLOTS_NONE, preview=False)
recipe_window("r10-recipe-on-bench", "Recipe window · the job left on the bench, Back to the bench focused", ONBENCH)
recipe_window("r11-recipe-longest-larger", "Recipe window · longest real strings at Larger Text", RUCK, larger=True)


# =====================================================================================================================
# 2. THE HAND-ASSEMBLY BENCH OVERLAY (CityState.Assembly): only the top band (y <= 160) and the bottom band (y >= 1000)
# =====================================================================================================================
def field_notes(title, instr, count, larger=False):
    """The Lattice mission block at the bench (the Ocular HUD's element, OcularHud.RefreshMission): drawn only so the
    reserved rectangle reads. Title, instruction and the step count from one native frame per job (SPEC.md 2.3)."""
    w, h = (456, 132) if not larger else (544, 144)
    inner = (f'<div class="col" style="padding:12px 18px 0 22px">'
             f'<div class="row">{icon("objective", 18, "amber", halo=True)}{gap(8)}{span("af-title t-amber-text g-amber", title)}</div>'
             f'<span class="af-body wrap t-white" style="width:{w - 44}px;margin-top:4px">{esc(instr)}</span>'
             f'<div class="row" style="margin-top:2px;width:{w - 44}px">{span("af-caption t-grey", count, "margin-left:auto")}</div></div>')
    return frame(1904 - w, 16, w, h, inner, cuts=(16, 10, 10, 10), lw=2.3, line="cyan-dim", fill="bg-panel", halo=True)


def est_lines(text, width, larger=False):
    """Lines a body-step paragraph takes (average advance measured by tools/measure.py: 8.3 px at 18 px, 10.4 at 23 px)."""
    import math
    return max(1, math.ceil(len(text) * (10.4 if larger else 8.3) / width))


def action_line(text, tail=None, kind="normal", larger=False, note=None, count=None):
    """assembly-guide > assembly-action, and under it the tail: the view it will bring (eye) or what is left of a counted
    action (SegmentMeter, hollow = still to do). kind: 'normal' (cyan-bright bar, mouse-left cyan); 'recovery' (the step
    is a fault's recovery, step.recovery: amber bar, `modify` amber); 'refused' (the action cannot go ahead, the wrong
    bit, AssemblySession.BitWanted() != null: amber bar, `warning` amber)."""
    w = 552
    bar = P["cyan-bright"] if kind == "normal" else P["amber"]
    isz = 23 if larger else 18
    ic = {"normal": icon("mouse-left", isz, "cyan"), "recovery": icon("modify", isz, "amber"), "refused": icon("warning", isz, "amber")}[kind]
    body = (f'<div class="row" style="align-items:flex-start;padding:{6 if larger else 8}px 14px 0 16px">{ic}'
            f'<span class="af-body wrap t-white g-white" style="margin-left:10px;width:{w - 60}px">{rich(text)}</span></div>')
    if tail and count:
        done, total = count
        sw, sh = (20, 9) if larger else (16, 7)
        segs = "".join(f'<span style="display:block;width:{sw}px;height:{sh}px;margin-right:3px;'
                       + (f'background:{P["cyan"]}' if i < done else f'border:1.5px solid {P["cyan"]};box-sizing:border-box') + '"></span>'
                       for i in range(total))
        body += f'<div class="row" style="padding:5px 14px 0 {44 if not larger else 49}px">{segs}{gap(6)}{span("af-caption t-cyan", tail)}</div>'
    elif tail:
        body += (f'<div class="row" style="padding:3px 14px 0 {44 if not larger else 49}px">{icon("eye", 18 if larger else 14, "cyan-dim")}{gap(6)}'
                 f'{span("af-caption t-cyan", tail)}</div>')
    lines = est_lines(text, w - 60, larger)
    box_ = (23 if larger else 18) * 1.2
    cap = (18 if larger else 14) * 1.2
    hgt = int((6 if larger else 8) * 2 + lines * box_ + ((cap + 5) if tail else 0) + 2)
    inner = f'<div class="abs" style="left:0;top:8px;width:3px;height:{hgt - 16}px;background:{bar}"></div>{body}'
    out = frame(28, 66, w, hgt, inner, cuts=(10, 4, 10, 4), lw=1, line="cyan-dim" if kind == "normal" else "amber-dim", fill="bg-panel", cls="fit")
    if note:
        out += (f'<div class="abs row" style="left:28px;top:{66 + hgt + 6}px;padding:4px 12px;background:rgba(6,20,22,0.84);'
                f'border-left:2px solid {P["cyan-dim"]}">{icon("info", 16, "cyan")}{gap(8)}{span("af-body t-white-dim", note)}</div>')
    return out


def caption(speaker, text, larger=False):
    """#bark-caption under .assembly-open (RULES.md 5, the bench look): the strip (580, 68, 760, …); the plate CutFrame
    cut 8, line 1, amber-dim/0.7, bg-panel, **min(w + 64, 760) wide where w is the line as rendered**, centred on x 960,
    padding top 8 (6 Larger Text); speaker caption 14 caps 500, tracking 1.5 px, amber-text with af-glow-amber; the line
    in the text face 500 at the body size, white with af-glow-white, wrapping at 720, margin-top 3. bark-falloff and both
    chevrons are display: none here.
    Round 3: the plate is no longer sized from the character count. It is drawn empty here and tools/check.js
    (barkPlates) measures the rendered line once the fonts are in, as BarkCaptionView.Show will with MeasureTextSize,
    then sizes and draws it; a board rendered without the script shows no plate at all, so a missed measure is seen."""
    pad = 6 if larger else 8
    h = int(pad * 2 + (18 if larger else 14) * 1.2 + 3 + (23 if larger else 18) * 1.2 + 2)
    sp = (f'<span class="af-caption t-amber-text g-amber" style="letter-spacing:1.5px">{esc(speaker.upper())}</span>')
    inner = (f'<div class="inner" style="align-items:center;padding-top:{pad}px">{sp}'
             f'<span class="bark-line" style="max-width:720px;margin-top:3px">{esc(text)}</span></div>')
    return (f'<div class="abs bark-bench" data-pad="{pad}" style="left:580px;top:68px;width:760px;height:{h}px">'
            f'<div class="bark-plate abs" style="display:none;top:0"></div>{inner}</div>')


WAY_OUT = [(["A", "E"], "Side-step"), (["V"], "Turn vise"), (["G"], "Reset view"), (["H"], "Hint"), (["Esc"], "Step back")]


def pin_control(x, y, w, h, larger=False):
    """assembly-pin: KeyCap K + "Pin recipe". The Button keeps its text "Pin recipe · K" (check_steady_hands_bench.py:728-733
    reads it), drawn transparent; two children draw the hint."""
    return frame(x, y, w, h, f'<div class="row" style="height:100%;justify-content:center">{hint(["K"], "Pin recipe", larger)}</div>',
                 cuts=(6, 0, 6, 0), lw=1.5, line="cyan-dim", fill="bg-panel")


def abandon_control(x, y, w, h, held=0.0, larger=False, stacked=False):
    """assembly-abandon: the game's label "Hold Backspace · Pack it in" (AssemblyHud.cs:79) drawn cap first (RULES.md
    1.1, as system draws "Hold Alt for the cursor" as [Alt] Hold for the cursor): [Backspace] Hold · Pack it in, the
    game's words in its order with its own separator; the Label keeps its text. Larger Text stacks it: [Backspace] Hold
    over Pack it in. Held: outline red 2, assembly-abandon-fill red 0.35 UNDER the lettering, the KeyCap outline and words
    white (contrast stays 4.5:1 or better), and a LineMeter 3 under the label."""
    on = held > 0
    wt = "white" if on else "white-dim"
    fill_ = (f'<div class="abs" style="left:2px;top:2px;width:{held * (w - 4):.0f}px;height:{h - 4}px;background:rgba(242,88,76,0.35)"></div>'
             if on else "")
    if stacked:
        lab = (f'<div class="col" style="height:100%;justify-content:center;align-items:center;position:relative">'
               f'{hint(["Backspace"], "Hold", larger, wt, cap_tone="white" if on else "white-dim")}'
               f'<span class="hint-word t-{wt}" style="margin-top:4px">Pack it in</span></div>')
        meter = ""
    else:
        lab = (f'<div class="row" style="height:{h - 14}px;justify-content:center;position:relative">'
               f'{hint(["Backspace"], "Hold · Pack it in", larger, wt, cap_tone="white" if on else "white-dim")}</div>')
        meter = f'<div style="padding:0 12px;position:relative">{line_meter(w - 24, held, "red", track="red-dim/0.5", thick=3, tick=on)}</div>'
    return frame(x, y, w, h, fill_ + lab + meter, cuts=(6, 0, 6, 0), lw=2 if on else 1, line="red" if on else "red-dim", fill="bg-panel")


def bottom_band(pin=True, abandon=0.0):
    out = [frame(28, 1012, 760, 40, f'<div class="row" style="height:100%;padding-left:14px">{hints_row(WAY_OUT)}</div>',
                 cuts=(6, 0, 6, 0), lw=1, line="cyan-faint", fill="bg-panel")]
    if pin:
        out.append(pin_control(798, 1012, 148, 40))
    out.append(abandon_control(1588, 1010, 308, 44, held=abandon))
    return "".join(out)


def cue(text, tone_name, gauge=None, band=None, larger=False):
    """assembly-cue-box (1000, 1004, 580, 62): the live cue (icon + tone, never colour alone) and the gauge. While the
    gauge is shown and its value is under the band (the normal approach on every strike) the look is plain, class
    assembly-cue--below set by AssemblyHud.SetGauge; CueTone stays 'warn' for QA."""
    below = gauge is not None and band and gauge < band[0] and tone_name == "warn"
    t = "" if below else tone_name
    ic = {"good": ("check", "mint"), "warn": ("warning", "amber"), "wrong": ("critical", "red"), "": ("mouse-left", "cyan")}[t]
    txt = {"good": "t-mint", "warn": "t-amber-text", "wrong": "t-red", "": "t-white"}[t]
    edge = {"good": "mint", "warn": "amber", "wrong": "red", "": "cyan-dim"}[t]
    line = (f'<div class="row" style="padding:5px 12px 0 14px">{icon(ic[0], 18, ic[1])}{gap(10)}'
            f'{span("af-body b " + txt, text)}</div>')
    g = ""
    if gauge is not None:
        over = band and gauge > band[1]
        inb = band and band[0] <= gauge <= band[1]
        g = (f'<div style="padding:4px 0 0 42px">{line_meter(320, gauge, "red" if over else ("mint" if inb else "white"), track="cyan-faint", thick=6, band=band, hatch=over, tick=True)}</div>')
    hgt = 30 if gauge is None else 58
    return frame(1000, 1004 + (62 - hgt), 580, hgt, line + g, cuts=(6, 0, 6, 0), lw=1.5, line=edge, fill="bg-panel")


def tutor_prompt(x, y, mouse, keys, w=460):
    """bench-tutor-prompt: guidance, so cyan (amber stays for faults, refusals and the ring). The KEYS row has no
    pictogram (icons.json `keycap` is a list pictogram, not a key, KIT.md); the word carries it."""
    rows = (f'<div class="row" style="align-items:flex-start;padding:10px 14px 0 12px">{icon("mouse-left", 20, "cyan")}'
            f'<span class="af-caption t-cyan" style="width:56px;margin-left:6px;margin-top:3px">MOUSE</span>'
            f'<span class="af-body wrap t-white" style="width:{w - 110}px">{rich(mouse)}</span></div>'
            f'<div class="row" style="align-items:flex-start;padding:8px 14px 0 12px"><span style="width:20px;flex:none"></span>'
            f'<span class="af-caption t-cyan" style="width:56px;margin-left:6px;margin-top:3px">KEYS</span>'
            f'<span class="af-body wrap t-white-dim" style="width:{w - 110}px">{rich(keys)}</span></div>')
    return frame(x, y, w, 124, rows, cuts=(10, 4, 10, 4), lw=1.5, line="cyan-dim", fill="bg-panel-deep", marks=True, mark_len=10, mark_tone="cyan")


# AssemblyHud.cs:63-66, each key text drawn with its words kept: mouse icon + the game's word for the button, '/' between
# alternatives, '+' in chords, arrows as four caps (RULES.md 1.1)
LEGEND = [
    ([("m", "ml"), ("w", "Left button"), "/", "Space"], "pick up, put down, use"),
    ([("m", "ml"), ("w", "Hold, and move")], "work a tool"),
    ([("m", "mw"), ("w", "Wheel"), "/", "Q", "/", "Shift", "+", "Q"], "turn what you hold"),
    ([("m", "mw"), ("w", "Middle button"), "/", "R"], "flip it, or change the bit"),
    ([("m", "mr"), ("w", "Right click"), "/", "X"], "put the tool back"),
    ([("m", "mr"), ("w", "Hold right"), "/", "Shift", "+", "←", "→", "↑", "↓"], "look round"),
    (["A", "E"], "step sideways along the bench"),
    (["G"], "square up the view and the vise"),
    ([("w", "Drag it"), "/", "V", "+", ("w", "mouse")], "turn the vise, any time"),
    ([("m", "mw"), ("w", "Wheel"), "/", "Z", "C"], "move in on the work"),
    (["←", "→", "↑", "↓", "/", "Tab"], "move between things"),
    (["H"], "a hint"),
    (["Esc"], "step back, the job keeps"),
]


def legend_keys(seq, larger=False):
    out = []
    prev = None
    for t in seq:
        if isinstance(t, tuple):
            kind, v = t
            if kind == "m":
                if prev is not None and prev not in ("/", "+"):
                    out.append(gap(4))
                out.append(icon(MOUSE[v], 25 if larger else 20, "white-dim"))
                prev = "m"
            else:
                out.append(f'<span class="hint-word" style="margin-left:{6 if prev == "m" else 0}px">{esc(v)}</span>')
                prev = "w"
        elif t in ("/", "+"):
            out.append(f'<span class="hint-sep">{t}</span>')
            prev = t
        else:
            if prev is not None and prev not in ("/", "+"):
                out.append(gap(4))
            out.append(keycap(t))
            prev = "k"
    return "".join(out)


def legend(larger=False):
    kw = 284 if not larger else 360
    w = 600 if not larger else 740
    rh = 28 if not larger else 34
    rows = [f'<div class="row" style="padding:12px 18px 6px 18px">{icon("bench", 18, "cyan")}{gap(8)}{span("af-label t-cyan", "AT THE BENCH")}</div>']
    for seq, what in LEGEND:
        rows.append(f'<div class="row" style="height:{rh}px;padding:0 18px">'
                    f'<span class="row" style="width:{kw}px;flex:none">{legend_keys(seq, larger)}</span>{span("af-body t-white", what)}</div>')
    h = 52 + 13 * rh + 10
    return frame(28, 1080 - 96 - h, w, h, "".join(rows), cuts=(12, 4, 12, 4), lw=1.5, line="cyan-dim", fill="bg-panel-deep", marks=True)


def target_ring(cx, cy, label, size=64):
    s = size
    ring = f'<div class="abs" style="left:{cx - s / 2}px;top:{cy - s / 2}px;width:{s}px;height:{s}px">{brackets(s, s, 16, 2, "amber")}'
    ring += (f'<div class="abs" style="left:{s / 2 - 3}px;top:{s / 2 - 3}px;width:6px;height:6px;border:1.5px solid {P["amber"]};transform:rotate(45deg)"></div></div>')
    lab = (f'<div class="abs row" style="left:{cx + s / 2 + 4}px;top:{cy + s / 2 - 4}px;padding:4px 10px;background:rgba(6,20,22,0.92);'
           f'border-left:3px solid {P["amber"]}">{span("af-label t-amber-text", label)}</div>')
    return ring + lab


def bit_button(state, do, wrong=True):
    edge = "amber" if wrong else "mint"
    inner = (f'<div class="col" style="align-items:center;padding-top:8px">{span("af-caption " + ("t-amber-text" if wrong else "t-mint"), state, "letter-spacing:1.4px")}'
             + (f'<div class="row" style="margin-top:4px">{icon("mouse-wheel", 20, "white")}{gap(8)}{span("af-value t-white g-white", do)}</div>' if do else "")
             + "</div>")
    w = 600
    h = 70 if do else 34
    return frame(960 - w // 2, 1080 - 78 - h, w, h, inner, cuts=(8, 8, 8, 8), lw=2.5, line=edge, fill="bg-panel-deep")


# Field Notes, one source per job (REVIEW-1): the 22 Nov visibility build's frame for Steady Hands
# (unity/evidence/bench_visibility/20261122/tutor/run/23-s1_screw_b_tap.png), the 23 Nov armour art run for the vest jobs
GRIP_NOTES = ("STEADY HANDS", "Build and fit the Stabilised Pistol Grip at Brann's bench in Salvage, on the north avenue.", "3 / 5 · J journal")

# A1: first sitting, first-use legend, Brann's tutor prompt beside the pistol
b = [action_line("Drag the pistol onto the black work mat and let go", tail="the view moves to the work mat", note="Back to the whole bench"),
     caption("Brann", "Pistol first. Lay it on the black mat, flat."),
     field_notes(*GRIP_NOTES),
     legend(),
     tutor_prompt(1010, 508, "<b>Drag</b> it with the left button to where it goes  ·  <b>wheel</b> turns it",
                  "<b>Space</b> takes  ·  <b>arrows</b> or <b>Tab</b> to its place  ·  <b>Space</b> sets  ·  <b>Q</b>, <b>Shift+Q</b> turn"),
     bottom_band()]
page("a1-bench-first-use", "Bench overlay · first use: legend, tutor prompt, instruction", "".join(b), backdrop="bench_wide")

# A2: a step in progress (strike window, one of two taps done, the gauge still under the green: the plain look)
b = [action_line("With the screwdriver on the lower screw, hold left to lift and let go to tap it: two taps", tail="1 left", count=(1, 2)),
     caption("Brann", "Hold to lift, let go to strike. Higher hits harder."),
     field_notes(*GRIP_NOTES),
     cue("Draw back… let go in the green (2 of 2)", "warn", gauge=0.22, band=(0.3, 0.75)),
     bottom_band()]
page("a2-bench-step", "Bench overlay · a step in progress: instruction, live cue and gauge", "".join(b), backdrop="bench_vise")


def a9_board():
    """a2 at Larger Text with the second rectangle table (SPEC.md 2.4): the bottom band raised so the lowest edge is 8 px
    above the screen's (cue (560, 1000, 1020, 34); way out (28, 1038, 920, 34); pin (960, 1038, 192, 34); pack it in
    (1588, 1000, 308, 72)); icons and segments scaled by 1.25."""
    parts = [
        action_line("With the screwdriver on the lower screw, hold left to lift and let go to tap it: two taps", tail="1 left", count=(1, 2), larger=True),
        caption("Brann", "Hold to lift, let go to strike. Higher hits harder.", larger=True),
        field_notes(*GRIP_NOTES, larger=True),
        frame(560, 1000, 1020, 34, f'<div class="row" style="height:100%;padding:0 12px 0 14px">{icon("mouse-left", 23, "cyan")}{gap(10)}'
              f'{span("af-body b t-white", "Draw back… let go in the green (2 of 2)")}<span style="margin-left:auto">{line_meter(300, 0.22, "white", thick=7, band=(0.3, 0.75))}</span></div>',
              cuts=(6, 0, 6, 0), lw=1.5, line="cyan-dim", fill="bg-panel"),
        frame(28, 1038, 920, 34, f'<div class="row" style="height:100%;padding-left:12px">{hints_row(WAY_OUT, larger=True)}</div>',
              cuts=(6, 0, 6, 0), lw=1, line="cyan-faint", fill="bg-panel"),
        pin_control(960, 1038, 192, 34, larger=True),
        abandon_control(1588, 1000, 308, 72, larger=True, stacked=True),
    ]
    page("a9-bench-larger-text", "Bench overlay · Larger Text", "".join(parts), larger=True, backdrop="bench_vise")


# A3: a fault on the seized screw: Brann's fault line, the instruction turns to the recovery (amber bar, `modify`)
b = [action_line("Put the screwdriver back first: right click", kind="recovery"),
     caption("Brann", "Lower one's seized. Oil it, tap it, then turn. Don't force it."),
     field_notes(*GRIP_NOTES),
     bottom_band()]
page("a3-bench-fault", "Bench overlay · a fault: Brann's line and the recovery instruction", "".join(b), backdrop="bench_vise")

# A4: a part too small to find: the ring and its label (housing pin, punch in hand)
b = [action_line("Click the punch in the tool roll, then click the ringed pin at the back of the bare grip frame", tail="the view moves to the housing pin, close"),
     field_notes(*GRIP_NOTES),
     target_ring(712, 606, "HOUSING PIN  ·  click to set the punch"),
     bottom_band()]
page("a4-bench-target", "Bench overlay · the ring round a small target", "".join(b), backdrop="bench_pin")

# A5: the wrong bit in the driver: the line refuses (its own state, not a recovery) and the bit button does it
b = [action_line("Wrong bit for this screw: press R or click the middle mouse button to fit the slotted bit", kind="refused"),
     field_notes(*GRIP_NOTES),
     bit_button("CROSS BIT FITTED", "Fit the SLOTTED bit  ·  R, middle button, or click here"),
     bottom_band()]
page("a5-bench-bit", "Bench overlay · refused: wrong bit, with the way to fix it", "".join(b), backdrop="bench_work")

# A6: Torr's vest job, a strike past the green: the cue goes red, Torr's fault line
VEST_NOTES = ("NOTHING OFF THE SHELF", "Build and fit the Field Vest at Brann's bench in Salvage, on the north avenue.", "2 / 4 · J journal")
b = [action_line("Strike each rivet across the plate from the last one, not round the edge"),
     caption("Torr", "I saw that. So will the bullet. Again."),
     field_notes(*VEST_NOTES),
     cue("Past the green: let go, then hold again", "wrong", gauge=0.86, band=(0.3, 0.7)),
     bottom_band()]
page("a6-vest-fault", "Bench overlay · Torr's vest job, a fault in the cue", "".join(b), backdrop="vest_rivet")

# A7: Torr's repair bench, the pack-it-in control held (60 %)
b = [field_notes("NOTHING OFF THE SHELF", "A plate cracked on the post. Take the Field Vest back to the bench and replace it: one Refined Alloy Plate.", "3 / 4 · J journal"),
     bottom_band(abandon=0.6)]
page("a7-repair-abandon", "Bench overlay · Torr's repair bench, pack it in held", "".join(b), backdrop="vest_repair")


# A8: the job waiting for a part: the bench closes and says why (the Lattice notice, signed Workbench)
def notice(text):
    w = 560
    inner = (f'<div class="row" style="padding:10px 16px 0 18px">{icon("warning", 18, "amber", halo=True)}{gap(8)}'
             f'{span("af-label t-amber-text g-amber", "WORKBENCH")}</div>'
             f'<span class="af-body wrap t-white" style="width:{w - 40}px;margin:4px 0 0 18px">{esc(text)}</span>')
    h = int(10 + 21.6 + 4 + est_lines(text, w - 40) * 21.6 + 18)
    return frame(1920 - 40 - w, 600, w, h, inner, cuts=(20, 9, 10, 26), lw=2.3, line="amber-dim", fill="bg-panel", halo=True)


b = [notice("Waiting for: Any servo 0/1, Scrap Alloy 1/2, Any tier-one nanites 2/2. The job stays on the bench: bring them and carry on. "
            "Worker droids at the machine depot drop servos, past the West Gate. Scrap heaps and droids in the Berms give scrap alloy, and Mira buys and sells it.")]
page("a8-bench-waiting", "Bench · the job waiting for a part (notice after the bench closes)", "".join(b), backdrop="play_bench")
a9_board()


# =====================================================================================================================
# 3. THE LATTICE JACK (CityState.Grid): the Jack console's sector display
# =====================================================================================================================
DEST = [("Crosswind Reach", "Wind towers and scattered settlements beyond the western ridge."),
        ("Drywater Works", "Reclamation yards surrounding the old water-processing halls."),
        ("Beacon Dunes", "Signal beacons marking the outer desert routes.")]


def jack(name, title, progress, focus=None, linked=None, backdrop="jack_day", larger=False, notice_text=None, close_focus=False):
    """The panel fits its content: the tunnel takes the rows' own height, so the panel does not change size when the
    rows replace it. ArcSegments either side (kit element) light with GridProgress, the Jack's ring read as a gauge."""
    w = 980 if not larger else 1180
    rh = 94 if not larger else 112
    rows_h = 3 * rh + 2 * 10
    hdr = 76 if not larger else 84
    status_h = 60 if not larger else 70
    sel_h = 30 if not larger else 36
    foot = 58 if not larger else 66
    h = hdr + 20 + status_h + 16 + rows_h + 20 + sel_h + 16 + foot
    x, y = (1920 - w) // 2, (1080 - h) // 2
    out = [arc_segments(x - 58, y + 70, 46, h - 140, "left", progress), arc_segments(x + w + 12, y + 70, 46, h - 140, "right", progress)]
    out.append(station_frame(x, y, w, h))
    out.append(f'<div class="abs row" style="left:{x + 34}px;top:{y + 16}px">{icon("terminal", 28, "cyan")}'
               f'<div class="col" style="margin-left:14px">{span("af-heading t-white g-white", "SECTOR LATTICE")}'
               f'{span("af-caption t-grey", "Lattice Jack · Athen Hill uplink", "margin-top:2px")}</div></div>')
    out.append(f'<div class="abs" style="right:{1920 - x - w + 24}px;top:{y + 20}px">{close_hint(close_focus, larger)}</div>')
    out.append(f'<div class="abs" style="left:{x + 18}px;top:{y + hdr}px;width:{w - 36}px;height:1px;background:{P["cyan-dim"]}"></div>')
    status = "Opening the connection…" if progress < 1 else "Select a destination to establish a link."
    sy = y + hdr + 20
    out.append(f'<div class="abs col" style="left:{x + 40}px;top:{sy}px;width:{w - 80}px">'
               f'<div class="row">{icon("link", 20 if not larger else 25, "cyan")}{gap(10)}{span("af-body t-white", status)}</div>'
               f'<div style="margin-top:8px">{line_meter(w - 80, progress, "cyan", thick=4)}</div></div>')
    cy = sy + status_h + 16
    if progress < 1:
        # the tunnel: four rings growing out of the aperture (CityHud.LateUpdate), in the rows' own area
        cx, ccy = x + w / 2, cy + rows_h / 2
        rings = []
        for i in range(4):
            ph = (progress * 2 + i * .25) % 1
            s = 40 + ph * 420
            op = 1 - ph
            rings.append(f'<div class="abs" style="left:{cx - s / 2:.0f}px;top:{ccy - s * .36:.0f}px;width:{s:.0f}px;height:{s * .72:.0f}px;'
                         f'border:{1.5 + (1 - ph) * 1.5:.1f}px solid rgba(140,230,236,{op:.2f});border-radius:50%"></div>')
        out.append(f'<div class="abs" style="left:{x + 40}px;top:{cy}px;width:{w - 80}px;height:{rows_h}px;overflow:hidden">'
                   f'<div class="abs" style="left:-{x + 40}px;top:-{cy}px;width:1920px;height:1080px">{"".join(rings)}</div></div>')
    else:
        rows = []
        rw = w - 80
        for i, (n, d) in enumerate(DEST):
            foc = focus == i
            lk = linked == i
            line = "mint" if lk else "cyan-dim"
            lw = 2 if lk else 1
            state = ""
            if lk:
                # linked keeps its own mark (RULES.md 2.2): mint 2, `link` and `check`; the words are on the selection line
                state = (f'<span class="row" style="margin-left:auto;margin-right:22px">{icon("link", 22, "mint")}{gap(8)}'
                         f'{icon("check", 22, "mint")}</span>')
            isz = 24 if not larger else 30
            # focus: the bar takes the waypoint mark's place (RULES.md 2.2), brackets 3 px outside the row's outline
            mark = (f'<span style="width:{isz}px;flex:none"></span>' if foc else
                    icon("waypoint", isz, "mint" if lk else "cyan"))
            inner = (f'<div class="row" style="height:100%;padding-left:20px">{mark}'
                     f'<div class="col" style="margin-left:16px">{span("af-title t-white", n.upper())}'
                     f'<span class="af-body wrap t-white-dim" style="width:{rw - 200}px;margin-top:4px">{esc(d)}</span></div>{state}</div>')
            marks = focus_marks(rw, rh - 10, outline=True, bar_x=20 + isz / 2 - 1, bar_h=20) if foc else ""
            rows.append(box(rw, rh - 10, inner + marks, cuts=(8, 0, 8, 0), lw=lw, line=line, fill="bg-raised" if (foc or lk) else "bg-cell",
                            style="margin-bottom:10px"))
        out.append(f'<div class="abs col" style="left:{x + 40}px;top:{cy}px">{"".join(rows)}</div>')
    sel = "This city slice ends at the uplink." if linked is None else "Link established. Your position in Athen Hill is unchanged."
    sely = cy + rows_h + 20
    out.append(f'<div class="abs" style="left:{x + 40}px;top:{sely}px">'
               + (reason_line("info", "info", sel, w - 80, larger, top=0) if linked is None else reason_line("check", "ok", sel, w - 80, larger, top=0)) + "</div>")
    fy = y + h - foot
    out.append(f'<div class="abs" style="left:{x + 18}px;top:{fy}px;width:{w - 36}px;height:1px;background:{P["cyan-faint"]}"></div>')
    if notice_text:
        left = reason_line("info", "info", notice_text, 520, larger, top=0)
        out.append(f'<div class="abs" style="left:{x + 34}px;top:{fy + 17}px">{left}</div>')
    else:
        out.append(f'<div class="abs row" style="left:{x + 34}px;top:{fy + 19}px">{span("af-caption t-grey", "WARD  /  TIR")}</div>')
    out.append(f'<div class="abs" style="right:{1920 - x - w + 34}px;top:{fy + 16}px">' + hints_row([(["Tab"], "Select"), (["Enter"], "Confirm")], larger) + "</div>")
    page(name, title, "".join(out), larger=larger, backdrop=backdrop, shade=True)


jack("j1-jack-opening", "Lattice Jack · opening the connection (1.25 s), focus on Close", 0.55, close_focus=True)
jack("j2-jack-choose", "Lattice Jack · choose a destination, keyboard focus on the second", 1.0, focus=1)
jack("j3-jack-linked", "Lattice Jack · link established (dusk), focus stays on the linked row", 1.0, focus=0, linked=0, backdrop="jack_dusk",
     notice_text="Link established to Crosswind Reach.")
jack("j4-jack-larger-text", "Lattice Jack · Larger Text", 1.0, focus=1, larger=True)

open(os.path.join(ROOT, "tools", "boards.txt"), "w").write("\n".join(f"{n}\t{t}" for n, t in BOARDS) + "\n")
print("\n".join(n for n, _ in BOARDS))
