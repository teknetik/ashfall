#!/usr/bin/env python3
"""Third round: inspection montages (work/look3/*.png) of the regions this round changed, at 1:1 or enlarged, so each
changed board is looked at closer than the sheets: the counters' ledger (focused row brackets inside the scrolled
list), head Close hint and foot hints; the overlays' grids (focused cell brackets) and hint rows. Usage: look3.py"""
import json, os, subprocess

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PNG = os.path.join(HERE, "png")
OUT = os.path.join(HERE, "work", "look3")
os.makedirs(OUT, exist_ok=True)
names = json.load(open(os.path.join(HERE, "work", "boards-2.json")))


def montage(files, out, tile):
    cmd = ["magick", "montage"]
    for label, f in files:
        cmd += ["-label", label, f]
    cmd += ["-tile", tile, "-geometry", "+6+6", "-pointsize", "16", "-fill", "#C8DCDF", "-background", "#0E1112", out]
    subprocess.run(cmd, check=True)
    print("wrote", out)


def crop(name, box, tag, scale=1):
    x, y, w, h = box
    out = os.path.join(OUT, f"{name}-{tag}.png")
    cmd = ["magick", os.path.join(PNG, name + ".png"), "-crop", f"{w}x{h}+{x}+{y}", "+repage"]
    if scale != 1:
        cmd += ["-filter", "point", "-resize", f"{int(scale * 100)}%"]
    subprocess.run(cmd + [out], check=True)
    return out


counters = [n for n in names if n.startswith("counter-")]
# ledger columns at 1:1 (x 70-680 covers the rows and their brackets; y 240-960 covers the list on every counter)
led = [(n, crop(n, (70, 240, 610, 720), "ledger")) for n in counters]
for k in range(0, len(led), 5):
    montage(led[k:k + 5], os.path.join(OUT, f"ledger-{k // 5 + 1}.png"), "5x")
# head Close hint and foot hints at 200 %: the head's right end and the foot's right end of the display
heads = [(n, crop(n, (880, 100, 280, 120), "head", 2)) for n in counters]
for k in range(0, len(heads), 10):
    montage(heads[k:k + 10], os.path.join(OUT, f"heads-{k // 10 + 1}.png"), "5x")
feet = [(n, crop(n, (60, 880, 1100, 200), "foot")) for n in counters]
for k in range(0, len(feet), 4):
    montage(feet[k:k + 4], os.path.join(OUT, f"feet-{k // 4 + 1}.png"), "2x")
# overlays: grids and hint rows at 1:1
loot = [n for n in names if n.startswith("loot-")]
montage([(n, crop(n, (1200, 130, 640, 700), "col")) for n in loot], os.path.join(OUT, "loot.png"), "4x")
lock = [n for n in names if n.startswith("locker-")]
montage([(n, crop(n, (120, 100, 1360, 860), "cols")) for n in lock[:3]], os.path.join(OUT, "locker-1.png"), "3x")
montage([(n, crop(n, (120, 100, 1360, 860), "cols")) for n in lock[3:]], os.path.join(OUT, "locker-2.png"), "2x")
rest = [n for n in names if n.startswith("rest-")]
montage([(n, crop(n, (1090, 240, 760, 640), "plate")) for n in rest], os.path.join(OUT, "rest.png"), "2x")
