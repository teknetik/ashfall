#!/usr/bin/env python3
"""Round 3 checks: enlarged crops of the bench caption plate and the pack-it-in control on every changed board, stacked
one sheet per board into work/r3/. Usage: python3 -I r3_crops.py"""
import json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PNG = os.path.join(ROOT, "png")
OUT = os.path.join(ROOT, "work", "r3")
os.makedirs(OUT, exist_ok=True)
plates = json.load(open(os.path.join(HERE, "platecheck.json")))

CROPS = {  # (x, y, w, h) at 1920 x 1080, enlarged 300 %
    "a1-bench-first-use": [(700, 60, 520, 80), (1582, 1004, 320, 56)],
    "a2-bench-step": [(700, 60, 520, 80), (1582, 1004, 320, 56)],
    "a3-bench-fault": [(660, 60, 600, 80), (1582, 1004, 320, 56)],
    "a4-bench-target": [(1582, 1004, 320, 56)],
    "a5-bench-bit": [(1582, 1004, 320, 56)],
    "a6-vest-fault": [(740, 60, 440, 80), (1582, 1004, 320, 56)],
    "a7-repair-abandon": [(1582, 1004, 320, 56)],
    "a9-bench-larger-text": [(660, 60, 600, 92), (1582, 994, 320, 84)],
}
for n, boxes in CROPS.items():
    parts = []
    for i, (x, y, w, h) in enumerate(boxes):
        p = os.path.join(OUT, f"{n}-crop{i + 1}.png")
        subprocess.run(["magick", os.path.join(PNG, n + ".png"), "-crop", f"{w}x{h}+{x}+{y}", "+repage",
                        "-filter", "point", "-resize", "300%", p], check=True)
        parts.append(p)
    print(n, [f"plate {g['plate_w']} x {g['plate_h']} for line {g['line_w']}" for g in plates.get(n, [])])
