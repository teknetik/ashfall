"""First batch of verify-2 HUD crops: concept 2a (at 1080p scale) beside the final frames, region by region."""
import os
from PIL import Image

N = "/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/refine-hud-cap3"
R, T = N + "/run/", N + "/run-tactical/"
E = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/"
C2 = E + "review-2/hud/c2a-1080.png"
C1 = E + "review-2/hud/c1-1080.png"
OUT = E + "verify-2/hud/"


def load(p):
    return Image.open(p).convert("RGB")


def box(p, x, y, w, h, s):
    im = load(p).crop((x, y, x + w, y + h))
    if s != 1:
        im = im.resize((int(w * s), int(h * s)), Image.NEAREST if s > 1 else Image.LANCZOS)
    return im


def stack(parts, horizontal, out):
    gap = 6
    if horizontal:
        W = sum(p.width for p in parts) + gap * (len(parts) - 1)
        H = max(p.height for p in parts)
    else:
        W = max(p.width for p in parts)
        H = sum(p.height for p in parts) + gap * (len(parts) - 1)
    c = Image.new("RGB", (W, H), (255, 0, 255))
    o = 0
    for p in parts:
        c.paste(p, (o, 0) if horizontal else (0, o))
        o += (p.width if horizontal else p.height) + gap
    c.save(OUT + out)


jobs = [
    ("mark", False, [(C2, 60, 10, 380, 90, 2), (R + "1300-01-explore-third-full.png", 60, 10, 380, 90, 2)]),
    ("mission", True, [(C2, 40, 120, 400, 300, 1.5), (R + "1300-01-explore-third-full.png", 40, 130, 400, 300, 1.5)]),
    ("status", False, [(C2, 1560, 30, 360, 80, 2), (R + "1300-01-explore-third-full.png", 1480, 0, 400, 90, 2)]),
    ("scan", True, [(C2, 1540, 120, 380, 170, 1.5), (R + "1300-05-scan-merchant.png", 1480, 290, 420, 200, 1.5),
                     (T + "1300-30-droid-threat-analysis.png", 1480, 290, 420, 200, 1.5)]),
    ("vitals", False, [(C2, 50, 410, 560, 115, 1.5), (R + "1300-01-explore-third-full.png", 50, 405, 560, 130, 1.5)]),
    ("weapon", False, [(C2, 1420, 420, 500, 99, 1.5), (R + "1300-07-pistol-first.png", 1360, 720, 540, 140, 1.5),
                        (R + "1300-08-rifle-third.png", 1360, 720, 540, 140, 1.5)]),
    ("compass", False, [(C2, 640, 20, 640, 100, 1.5), (R + "1300-01-explore-third-full.png", 620, 0, 680, 100, 1.5)]),
    ("threats", True, [(C2, 50, 300, 300, 100, 2), (T + "1300-30-droid-threat-analysis.png", 50, 325, 360, 90, 2)]),
    ("reticle", True, [(C2, 880, 250, 160, 120, 3), (R + "1300-07-pistol-first.png", 880, 480, 160, 120, 3)]),
    ("bars-1300-30", False, [(T + "1300-30-droid-threat-analysis.png", 480, 70, 760, 210, 2)]),
    ("worldmark-1300-30", False, [(T + "1300-30-droid-threat-analysis.png", 1320, 850, 200, 100, 3)]),
    ("comms-1300-30", False, [(T + "1300-30-droid-threat-analysis.png", 1420, 90, 460, 120, 2)]),
    ("readout-1300-17", False, [(R + "1300-17-burn-zone.png", 600, 60, 720, 140, 2)]),
    ("bar-1300-16", False, [(R + "1300-16-droid-no-sensor.png", 940, 180, 360, 120, 3)]),
]

for name, horiz, parts in jobs:
    stack([box(*p) for p in parts], horiz, name + ".png")
    print("wrote", name)
