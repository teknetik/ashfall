"""List visible HUD elements (not Anchor) whose box meets a screen rectangle (window pixels).

Usage: layout_peek.py LAYOUT.json x0 y0 x1 y1
Bounds in the json are HUD panel units (1920 x 1080 reference); the window size is width x height.
"""
import json
import sys

d = json.load(open(sys.argv[1]))
W, H = d["width"], d["height"]
root = next(e for e in d["elements"] if e["name"] == "CityPanel")
pw, ph = root["bounds"][2], root["bounds"][3]
sx, sy = W / pw, H / ph
print("window", W, H, "panel", pw, ph, "scale", round(sx, 4), round(sy, 4))
x0, y0, x1, y1 = map(float, sys.argv[2:6])
for e in d["elements"]:
    if e.get("panel") == "anchor" or not e.get("visible"):
        continue
    b = e.get("bounds")
    if not b:
        continue
    x, y, w, h = b[0] * sx, b[1] * sy, b[2] * sx, b[3] * sy
    if w * h > 0.5 * W * H:
        continue
    if x < x1 and x + w > x0 and y < y1 and y + h > y0:
        print(f"{e.get('name')!s:34} {e.get('type')!s:18} x {x:7.1f}-{x + w:7.1f}  y {y:6.1f}-{y + h:6.1f}  bg {e.get('hasBackground')}  {(e.get('text') or '')[:20]}")
