#!/usr/bin/env python3
"""Enlarged crops (300 %) of the smallest lettering on the 1280 x 720 pictures (png/<name>-720.png), at the regions
named here in 720 px coordinates. Writes png/<name>-720-crop-<k>.png."""
import os, subprocess

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CROPS = {
    "counter-mira-buy": [(50, 160, 400, 120), (455, 340, 300, 140), (500, 590, 270, 50)],   # chips/ledger head, facts, footer hints
    "counter-mira-larger-text": [(455, 300, 300, 160), (50, 580, 330, 50)],
    "counter-tamsin-mag-larger-text": [(50, 190, 400, 200), (455, 165, 300, 90)],   # shelf rows at Larger Text, card head
    "loot-heap-day": [(810, 90, 410, 110), (810, 420, 410, 140)],       # title + cells (focus brackets), pack line + hints
    "loot-heap-night": [(810, 90, 410, 110), (810, 380, 410, 130)],
    "locker-main": [(90, 70, 330, 90), (150, 280, 120, 80), (90, 500, 420, 100)],  # pack readout, focused cell, band + hints
    "rest-main": [(735, 200, 380, 250)],
}
for name, boxes in CROPS.items():
    src = os.path.join(HERE, "png", name + "-720.png")
    for k, (x, y, w, h) in enumerate(boxes, 1):
        out = os.path.join(HERE, "png", f"{name}-720-crop-{k}.png")
        subprocess.run(["magick", src, "-crop", f"{w}x{h}+{x}+{y}", "+repage", "-filter", "point", "-resize", "300%", out], check=True)
        print("wrote", out)
