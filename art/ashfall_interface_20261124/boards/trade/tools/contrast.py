#!/usr/bin/env python3
"""Contrast of the overlay lettering that stands over the scene (RULES.md 7, last row): for every element tagged
data-m on a board, the brightest pixel under its box in the bare render (work/bare/<name>.png: the board with all
lettering transparent, so the scene, falloff, cards and buttons remain) against the lettering's own colour, as WCAG
relative luminance. The halo is not counted (conservative). Board (sRGB) compositing, not the game's linear blending.
Needs: render.py --bare NAME and render.py --measure NAME first. Usage: contrast.py NAME ...  Writes work/contrast-2.json."""
import html, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(rgb):
    r, g, b = (lin(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def brightest(png, x, y, w, h):
    out = subprocess.run(["magick", png, "-crop", f"{max(1, int(w))}x{max(1, int(h))}+{int(x)}+{int(y)}", "+repage",
                          "-colorspace", "LinearGray", "-format", "%[fx:maxima]", "info:"],
                         capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


results = {}
path = os.path.join(HERE, "work", "contrast-2.json")
if os.path.exists(path):
    results = json.load(open(path))
for name in sys.argv[1:]:
    dom = open(os.path.join(HERE, "work", "dom", name + ".html")).read()
    m = re.search(r'<pre id="rects">(.*?)</pre>', dom, re.S)
    data = json.loads(html.unescape(m.group(1)))
    png = os.path.join(HERE, "work", "bare", name + ".png")
    rows = []
    for r in data["rects"]:
        rgb = [int(v) for v in re.findall(r"\d+", r["color"])[:3]]
        lt = lum(rgb)
        lb = brightest(png, r["x"], r["y"], r["w"], r["h"])
        ratio = (max(lt, lb) + 0.05) / (min(lt, lb) + 0.05)
        rows.append({"id": r["id"], "box": [round(r["x"]), round(r["y"]), round(r["w"]), round(r["h"])], "size": r["size"],
                     "colour": r["color"], "brightest_L": round(lb, 4), "ratio": round(ratio, 2), "pass_4_5": ratio >= 4.5})
    worst = min(rows, key=lambda q: q["ratio"]) if rows else None
    results[name] = {"rows": rows, "worst": worst, "cut_single_lines": data.get("cut", [])}
    print(name, "worst", worst["id"] if worst else "-", worst["ratio"] if worst else "-", "cut:", data.get("cut", []))
json.dump(results, open(path, "w"), indent=1)
