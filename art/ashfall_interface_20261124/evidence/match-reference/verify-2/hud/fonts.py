"""Smallest visible HUD lettering in a capture: python fonts.py RUN_DIR FRAME [FRAME...]
Prints panel size, image size and the visible text elements with the smallest font sizes converted to image pixels."""
import json
import os
import sys
from PIL import Image

run = sys.argv[1]
for frame in sys.argv[2:]:
    lay = json.load(open(os.path.join(run, frame + "-layout.json")))
    W, H = Image.open(os.path.join(run, frame + ".png")).size
    sy = H / lay["height"]
    rows = []
    for e in lay["elements"]:
        if not e.get("visible") or not e.get("text") or e.get("panel") == "anchor":
            continue
        fs = e.get("fontSize") or 0
        b = e.get("bounds") or [0, 0, 0, 0]
        if fs <= 0 or b[2] <= 1:
            continue
        rows.append((fs * sy, fs, e.get("name"), e["text"][:30], [round(v) for v in b]))
    rows.sort()
    print("==", frame, "image", W, H, "panel", lay["width"], lay["height"])
    for r in rows[:8]:
        print("   %.1f px (font %s) %s %r %s" % r)
