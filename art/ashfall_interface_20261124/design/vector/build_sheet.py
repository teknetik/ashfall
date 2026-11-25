"""Preview sheet for the vector kit: reads icons.json and wordmark.json, writes sheet.html.

Shows the wordmark (full and small-size), a rebuild of concept 1's Anchor tab bar,
the Lattice vitals in the two concept forms (concept 2a's segmented rows on the left,
concept 1's label-over-bar rows at the bottom right), concept 2b's category list with
the solid pictograms, concept 1's keycap hints, the line/solid pairs, and every icon at
24, 32 and 48 px in the interface cyan on a dark teal ground.
Run: python3 build_sheet.py   (build.sh screenshots it)
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CYAN = "#6FE3F0"
INK = "#E9ECEA"
AMBER = "#F2A93B"
ICONS = json.loads((HERE / "icons.json").read_text())
WM = json.loads((HERE / "wordmark.json").read_text())


def svg_icon(name, px, color=CYAN):
    paths = []
    for p in ICONS[name]["paths"]:
        if p["mode"] == "fill":
            rule = ' fill-rule="evenodd"' if p.get("rule") == "evenodd" else ""
            paths.append(f'<path d="{p["d"]}" fill="{color}"{rule}/>')
        else:
            paths.append(f'<path d="{p["d"]}" fill="none" stroke="{color}" '
                         f'stroke-width="{p["width"]}" stroke-linecap="square" '
                         f'stroke-linejoin="miter" stroke-miterlimit="4"/>')
    return (f'<svg width="{px}" height="{px}" viewBox="0 0 24 24" aria-label="{name}">'
            + "".join(paths) + "</svg>")


def svg_wordmark(height, ink=INK, accent="#A9DCE0", small=False):
    w, h = WM["viewBox"]["width"], WM["viewBox"]["height"]
    drop = set(WM.get("variants", {}).get("small", {}).get("omitRoles", [])) if small else set()
    paths = "".join(
        f'<path d="{p["d"]}" fill="{accent if p.get("role") == "accent" else ink}"/>'
        for p in WM["paths"] if p.get("role") not in drop)
    return (f'<svg height="{height}" viewBox="0 0 {w} {h}" '
            f'style="width:{height * w / h:.1f}px">{paths}</svg>')


def keycap(label, wide=False):
    """Key hint: the keycap icon for one character; a wider frame with the same cut for words."""
    if not wide:
        frame = svg_icon("keycap", 30, INK)
        return f'<span class=key>{frame}<b>{label}</b></span>'
    w = 46
    c = 2.5 * 30 / 24
    s = 1.5 * 30 / 24
    x0, y0, x1, y1 = 5 * 30 / 24 - s / 2 + s / 2, 4 * 30 / 24, w - 4 * 30 / 24, 20 * 30 / 24
    pts = [(x0, y0 + c), (x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1),
           (x0 + c, y1), (x0, y1 - c)]
    d = "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in pts) + " Z"
    frame = (f'<svg width="{w}" height="30" viewBox="0 0 {w} 30"><path d="{d}" fill="none" '
             f'stroke="{INK}" stroke-width="{s}" stroke-linejoin="miter"/></svg>')
    return f'<span class="key wide">{frame}<b>{label}</b></span>'


CSS = """
@font-face { font-family: Sofia; src: url(../fonts/SofiaSansSemiCondensed-Medium.ttf); font-weight: 500; }
@font-face { font-family: Sofia; src: url(../fonts/SofiaSansSemiCondensed-SemiBold.ttf); font-weight: 600; }
:root { --cyan: #6FE3F0; --ink: #E9ECEA; --ground: #071A1D; --panel: #0B2428; --line: #1F4A50; --amber: #F2A93B; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--ground); color: var(--ink); font-family: Sofia, sans-serif; font-weight: 500; padding: 28px 32px; width: 1600px; }
h2 { font-weight: 600; letter-spacing: .14em; text-transform: uppercase; font-size: 13px; color: var(--cyan); margin: 26px 0 10px; border-bottom: 1px solid var(--line); padding-bottom: 6px; }
.wm { display: flex; flex-wrap: wrap; gap: 20px 40px; align-items: flex-end; }
.wm .sub { color: var(--cyan); letter-spacing: .3em; font-size: 14px; margin-top: 10px; }
.wm small { display: block; color: #7fa9ad; font-size: 11px; letter-spacing: .08em; margin-top: 6px; }
.tabs { display: flex; align-items: stretch; background: linear-gradient(#0d2d32, #08201f); border: 1px solid var(--line); padding: 6px 10px; width: 1000px; }
.tab { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 10px 4px 8px; font-weight: 600; letter-spacing: .04em; font-size: 15px; color: #dfeff0; position: relative; }
.tab + .tab::before { content: ""; position: absolute; left: 0; top: 18%; bottom: 18%; width: 1px; background: #1d4a50; }
.tab.on + .tab::before { display: none; }
/* concept 1: the active tab is cut on both left corners and the top right */
.tab.on { background: var(--cyan); padding: 1.5px; }
.tab.on, .tab.on > div { clip-path: polygon(12px 0, calc(100% - 12px) 0, 100% 12px, 100% 100%, 12px 100%, 0 calc(100% - 12px), 0 12px); }
.tab.on > div { background: linear-gradient(#11444b, #0b2f34); width: 100%; height: 100%; display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 8.5px 4px 6.5px; box-shadow: inset 0 0 18px rgba(111,227,240,.35); }
.hud { display: flex; gap: 56px; align-items: flex-start; }
/* concept 2a: icon, label, four-segment bar, value */
.vl { width: 470px; }
.vl .hd { color: var(--cyan); font-weight: 600; letter-spacing: .1em; font-size: 15px; margin-bottom: 8px; }
.vr2 { display: grid; grid-template-columns: 30px 118px 1fr 52px; align-items: center; gap: 10px; padding: 5px 0; font-size: 17px; letter-spacing: .05em; font-weight: 600; }
.vr2 .val { text-align: right; font-variant-numeric: tabular-nums; }
.seg4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3px; height: 10px; }
.seg4 i { position: relative; background: rgba(111,227,240,.16); border: 1px solid rgba(111,227,240,.28); }
.seg4 i b { position: absolute; left: 0; top: 0; bottom: 0; background: var(--cyan); }
.amber .seg4 i { background: rgba(242,169,59,.14); border-color: rgba(242,169,59,.3); }
.amber .seg4 i b { background: var(--amber); }
.amber { color: var(--amber); }
/* concept 1: icon spanning two lines, label above a continuous thin bar, value at the right */
.vrt { width: 360px; }
.vr1 { display: grid; grid-template-columns: 36px 1fr auto; grid-template-rows: auto 8px; column-gap: 12px; align-items: end; padding: 7px 0; font-size: 17px; letter-spacing: .05em; font-weight: 600; }
.vr1 svg { grid-row: 1 / 3; align-self: center; }
.vr1 .val { text-align: right; font-variant-numeric: tabular-nums; }
.vr1 .bar { grid-column: 2 / 4; height: 5px; background: rgba(111,227,240,.14); position: relative; margin-top: 3px; }
.vr1 .bar b { position: absolute; left: 0; top: 0; bottom: 0; background: var(--cyan); box-shadow: 0 0 6px rgba(111,227,240,.6); }
.cats { width: 300px; }
.cat { display: flex; align-items: center; gap: 18px; padding: 9px 14px; margin-bottom: 6px; border: 1px solid #1b4a50; font-weight: 600; letter-spacing: .05em; font-size: 16px; clip-path: polygon(0 0, 100% 0, 100% calc(100% - 8px), calc(100% - 8px) 100%, 0 100%); }
.cat.on { border-color: var(--amber); background: rgba(242,169,59,.12); }
.hints { display: flex; flex-wrap: wrap; gap: 26px; font-size: 17px; letter-spacing: .03em; align-items: center; padding: 10px 16px; border: 1px solid var(--line); width: 760px; }
.hint { display: flex; align-items: center; gap: 8px; }
.key { position: relative; display: inline-flex; width: 30px; height: 30px; }
.key.wide { width: 46px; }
.key b { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-size: 15px; font-weight: 600; padding-bottom: 1px; }
.pairs { display: flex; flex-wrap: wrap; gap: 10px; }
.pair { background: var(--panel); border: 1px solid #12353a; padding: 8px 10px; display: flex; flex-direction: column; align-items: center; gap: 6px; }
.pair .sizes { display: flex; gap: 10px; align-items: center; }
.pair .nm { font-size: 12px; color: #9fc4c8; }
.grid { display: grid; grid-template-columns: repeat(8, 1fr); gap: 8px; }
.cell { background: var(--panel); border: 1px solid #12353a; padding: 10px 8px 8px; display: flex; flex-direction: column; align-items: center; gap: 6px; }
.cell .sizes { display: flex; gap: 12px; align-items: flex-end; }
.cell .nm { font-size: 12px; letter-spacing: .05em; color: #9fc4c8; }
.big { display: flex; flex-wrap: wrap; gap: 14px; background: #04100f; padding: 14px; border: 1px solid var(--line); }
"""


def seg4(pct):
    out = []
    for k in range(4):
        f = max(0.0, min(1.0, pct / 25 - k)) * 100
        out.append(f'<i><b style="width:{f:.0f}%"></b></i>')
    return '<div class=seg4>' + "".join(out) + "</div>"


def build():
    h = [f"<!doctype html><html><head><meta charset=utf-8><title>Ashfall vector kit</title>"
         f"<style>{CSS}</style></head><body>"]
    h.append('<h2>Wordmark</h2><div class="wm"><div>' + svg_wordmark(96)
             + '<div class="sub">TIR // MID-RIM COLONY</div></div>'
             + "<div>" + svg_wordmark(36) + "<small>36 px, full</small></div>"
             + "<div>" + svg_wordmark(18) + "<small>18 px, full</small></div>"
             + "<div>" + svg_wordmark(18, small=True) + "<small>18 px, small variant (no accents)</small></div>"
             + "</div>")

    h.append("<h2>Anchor tab bar (concept 1 rebuild)</h2><div class=tabs>")
    for i, (name, label) in enumerate([("inventory", "INVENTORY"), ("equipment", "EQUIPMENT"),
                                       ("implants", "IMPLANTS"), ("stats", "STATS"),
                                       ("craft", "CRAFT"), ("map", "MAP"),
                                       ("journal", "JOURNAL")]):
        if i == 0:
            h.append(f'<div class="tab on"><div>{svg_icon("inventory-solid", 32, "#EFFBFC")}'
                     f"<span>{label}</span></div></div>")
        else:
            h.append(f'<div class=tab>{svg_icon(name, 32, CYAN)}<span>{label}</span></div>')
    h.append("</div>")

    h.append('<h2>Lattice vitals: left (concept 2a form) and bottom right (concept 1 form)</h2><div class=hud>')
    h.append('<div class=vl><div class=hd>VITALS</div>')
    for ic, lab, pct, val, amber in [("heart", "VITALITY", 86, "86", False),
                                     ("energy-solid", "NANO", 61, "61", False),
                                     ("heat-solid", "HEAT", 42, "42", True),
                                     ("exposure-solid", "DOSE", 8, "0.03", False)]:
        cls = "vr2 amber" if amber else "vr2"
        h.append(f'<div class="{cls}">{svg_icon(ic, 26, AMBER if amber else CYAN)}<span>{lab}</span>'
                 f'{seg4(pct)}<span class=val>{val}</span></div>')
    h.append('</div><div class=vrt>')
    for ic, lab, pct, val in [("energy-solid", "ENERGY", 92, "92%"),
                              ("water-solid", "HYDRATION", 87, "87%"),
                              ("food-solid", "NUTRITION", 83, "83%"),
                              ("carry-solid", "CARRY", 57, "34.2 / 60.0 kg")]:
        h.append(f'<div class=vr1>{svg_icon(ic, 32, INK)}<span>{lab}</span><span class=val>{val}</span>'
                 f'<div class=bar><b style="width:{pct}%"></b></div></div>')
    h.append("</div><div class=cats>")
    for i, (ic, lab) in enumerate([("primary-solid", "PRIMARY"), ("secondary-solid", "SECONDARY"),
                                   ("armour-solid", "ARMOUR"), ("implant-solid", "IMPLANTS"),
                                   ("consumables-solid", "CONSUMABLES"),
                                   ("materials-solid", "MATERIALS"),
                                   ("mission-solid", "MISSION"), ("misc-solid", "MISC")]):
        h.append(f'<div class="cat{" on" if i == 0 else ""}">{svg_icon(ic, 26, INK)}{lab}</div>')
    h.append("</div></div>")

    h.append("<h2>Key hints (concept 1: mouse, then keycaps)</h2><div class=hints>")
    h.append(f'<span class=hint>{svg_icon("mouse-left", 30, INK)}Equip</span>')
    for k, lab in [("R", "Compare"), ("F", "Mod"), ("X", "Drop")]:
        h.append(f'<span class=hint>{keycap(k)}{lab}</span>')
    h.append(f'<span class=hint>{keycap("Esc", True)}Close</span></div>')

    pairs = [n[:-6] for n in ICONS if n.endswith("-solid")]
    h.append("<h2>Line and solid pairs (24, 32 px)</h2><div class=pairs>")
    for base in pairs:
        line = base if base != "heart" else "heart-outline"
        solid = base + "-solid" if base != "heart" else "heart"
        h.append(f'<div class=pair><div class=sizes>{svg_icon(line, 24)}{svg_icon(solid, 24)}'
                 f'{svg_icon(line, 32)}{svg_icon(solid, 32)}</div><div class=nm>{base}</div></div>')
    h.append('<div class=pair><div class=sizes>' + svg_icon("heart-outline", 24) + svg_icon("heart", 24)
             + svg_icon("heart-outline", 32) + svg_icon("heart", 32) + '</div><div class=nm>heart</div></div>')
    h.append("</div>")

    groups = {}
    for name, ic in ICONS.items():
        groups.setdefault(ic["group"], []).append(name)
    for g, names in groups.items():
        h.append(f"<h2>{g} ({len(names)})</h2><div class=grid>")
        for name in names:
            h.append(f'<div class=cell><div class=sizes>{svg_icon(name, 24)}{svg_icon(name, 32)}'
                     f'{svg_icon(name, 48)}</div><div class=nm>{name}</div></div>')
        h.append("</div>")

    h.append(f"<h2>All {len(ICONS)} at 24 px, one family</h2><div class=big>")
    h.extend(svg_icon(n, 24) for n in ICONS)
    h.append("</div></body></html>")
    (HERE / "sheet.html").write_text("\n".join(h))
    print(f"wrote sheet.html ({len(ICONS)} icons)")


if __name__ == "__main__":
    build()
