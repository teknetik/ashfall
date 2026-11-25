#!/usr/bin/env python3
"""Fill the generated parts of specimen/specimen.html from tokens.json and place its text by baseline.

1. Replaces what sits between <!--PALETTE--> ... <!--/PALETTE--> and <!--TYPESCALE--> ... <!--/TYPESCALE-->.
2. Every element with data-base="<y>" gets top = y - ascent x size (font.metrics.ascent), where size is that of
   its data-step="<step>" or its t-<step> class (t-unit: the unit size). This is the placement rule the Unity side
   uses; the page has no line-height. The fragments are otherwise hand-built and not touched.
Run gen_tokens.py first.

usage: python3 build_specimen.py
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "specimen" / "specimen.html"

SAMPLES = {
    "caption": "ASSAULT RIFLE · MUZZLE · 240",
    "label": "HYDRATION · IMPLANT STATUS · OPTIONAL · DMG",
    "body": "Return to the city · Courier Droid · Scrap Metal · salvage",
    "count": "240 · 12 · 3",
    "data": "24 / 40 SLOTS · 34.2 / 60.0 KG · ~ 18 m · 710",
    "title": "VITALS · BACKPACK · PRIMARY // THE WARD",
    "value": "72 · 98% · 36.6 · 0.03",
    "heading": "KAR-7C · LATTICE INVENTORY",
    "display": "30 · 270 · 314°",
}
COLOUR = {"caption": "c-white", "label": "c-cyan", "body": "c-white", "count": "c-white", "data": "c-cyan",
          "title": "c-white", "value": "c-white", "heading": "c-white", "display": "c-white"}


def light(hexs):
    h = hexs.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.299 * r + 0.587 * g + 0.114 * b > 90


def palette(t):
    out = []
    for name, c in t["palette"].items():
        cr = c.get("contrast", {})
        role = c["role"].split(":")[0].split(";")[0]
        if len(role) > 70:
            role = role[:68].rsplit(" ", 1)[0] + "…"
        inset = ""
        if light(c["hex"]):
            inset = '<div class="chip-sand" style="color: %s;">ABC 42</div>' % c["hex"]
        out.append(
            '<div class="sw"><div class="chip" style="background-color: %s;"></div>%s'
            '<div class="nm">%s</div><div class="hx">%s</div><div class="ro">%s</div>'
            '<div class="cr">sand %.1f · night %.1f · panel %.1f</div></div>'
            % (c["hex"], inset, html.escape(name.upper()), c["hex"], html.escape(role),
               cr.get("sand", 0), cr.get("night", 0), cr.get("panel-on-sand", 0)))
    return "\n    ".join(out)


def typescale(t):
    out = []
    fonts = {r: v["family"] for r, v in t["font"]["roles"].items()}
    met = t["font"]["metrics"]
    for step, s in t["type"]["scale"].items():
        spec = "%d px · %s %d · track %+.2f em · cap %.1f px" % (
            s["size"], fonts[s["role"]].replace("Ashfall ", ""), s["weight"], s["tracking"],
            met["cap-height"] * s["size"])
        out.append('<div class="ts-row"><div class="ts-name">%s</div><div class="ts-spec meta">%s</div>'
                   '<div class="ts-sample t-%s %s">%s</div></div>'
                   % (step.upper(), spec, step, COLOUR.get(step, "c-white"), html.escape(SAMPLES[step])))
    return "\n    ".join(out)


def place(page, t):
    scale = t["type"]["scale"]
    ascent = t["font"]["metrics"]["ascent"]
    unit = round(scale["value"]["size"] * t["type"]["unit-ratio"])

    def size_of(tag):
        m = re.search(r'data-step="([a-z]+)"', tag)
        if m:
            return scale[m.group(1)]["size"]
        m = re.search(r'class="[^"]*\bt-([a-z]+)\b', tag)
        if not m:
            raise ValueError("no type step on " + tag)
        return unit if m.group(1) == "unit" else scale[m.group(1)]["size"]

    def fix(m):
        tag = m.group(0)
        base = float(re.search(r'data-base="([\d.]+)"', tag).group(1))
        top = round(base - ascent * size_of(tag), 2)
        top_s = ("%.2f" % top).rstrip("0").rstrip(".")
        if re.search(r'\btop: [^;"]*;', tag):
            return re.sub(r'\btop: [^;"]*;', "top: %spx;" % top_s, tag, count=1)
        return tag.replace('style="', 'style="top: %spx; ' % top_s, 1)

    return re.sub(r'<div [^>]*data-base="[\d.]+"[^>]*>', fix, page)


def main():
    t = json.loads((ROOT / "tokens.json").read_text())
    page = PAGE.read_text()
    page = re.sub(r"<!--PALETTE-->.*?<!--/PALETTE-->",
                  lambda m: "<!--PALETTE-->\n    " + palette(t) + "\n    <!--/PALETTE-->", page, flags=re.S)
    page = re.sub(r"<!--TYPESCALE-->.*?<!--/TYPESCALE-->",
                  lambda m: "<!--TYPESCALE-->\n    " + typescale(t) + "\n    <!--/TYPESCALE-->", page, flags=re.S)
    page = place(page, t)
    PAGE.write_text(page)
    print("updated", PAGE)


if __name__ == "__main__":
    main()
