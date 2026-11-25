"""Run contrast.py-style measurements over a list of text elements taken from a capture's layout json.

usage: python contrast_batch.py RUN_DIR FRAME [FRAME...]
Measures every visible text element with font size <= 18 (captions, labels, body, data) in the HUD panel.
"""
import json, sys, os
import numpy as np
from PIL import Image

def rel(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]

def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]

def hexc(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)

def cr(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)

run = sys.argv[1]
for frame in sys.argv[2:]:
    im = np.asarray(Image.open(os.path.join(run, frame + ".png")).convert("RGB")).astype(np.float64)
    H, W = im.shape[:2]
    lay = json.load(open(os.path.join(run, frame + "-layout.json")))
    sx = W / lay["width"]
    sy = H / lay["height"]
    print("==", frame, W, H, "panel", lay["width"], lay["height"])
    rows = []
    for e in lay["elements"]:
        t = e.get("text")
        if not e.get("visible") or not t or e.get("panel") == "anchor":
            continue
        fs = e.get("fontSize", 0)
        if fs > 18.5:
            continue
        x, y, w, h = e["bounds"]
        if w <= 2 or h <= 2:
            continue
        X, Y, Wd, Hh = int(x * sx), int(y * sy), int(w * sx), int(h * sy)
        if X < 0 or Y < 0 or X + Wd > W or Y + Hh > H:
            continue
        box = im[Y:Y + Hh, X:X + Wd].reshape(-1, 3)
        L = luma(box)
        k = max(1, int(len(L) * 0.06))
        core = box[np.argsort(L)[-k:]].mean(0)
        inner = box[np.argsort(L)[: int(len(L) * 0.5)]]
        Lb = luma(inner)
        p95 = inner[np.argsort(Lb)[int(len(Lb) * 0.95)]]
        med = inner[np.argsort(Lb)[len(Lb) // 2]]
        c_med = cr(rel(core), rel(med))
        c_hi = cr(rel(core), rel(p95))
        rows.append((c_hi, fs * sy, t[:40], hexc(core), hexc(med), hexc(p95), c_med, X, Y))
    rows.sort()
    for r in rows[:14]:
        print(f"  {r[0]:5.2f}:1 vs bright bg, {r[6]:5.2f}:1 vs median | px {r[1]:4.1f} | {r[2]!r:44s} core {r[3]} bg {r[4]} / {r[5]} at {r[7]},{r[8]}")
