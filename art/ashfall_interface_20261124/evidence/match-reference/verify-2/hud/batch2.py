"""Second batch: 720p, Larger Text, edges, needs, night, Device state."""
from PIL import Image

N = "/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/refine-hud-cap3"
R, T = N + "/run/", N + "/run-tactical/"
E = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/"
C2 = E + "review-2/hud/c2a-1080.png"
C1 = E + "review-2/hud/c1-1080.png"
OUT = E + "verify-2/hud/"


def box(p, x, y, w, h, s):
    im = Image.open(p).convert("RGB").crop((x, y, x + w, y + h))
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
    ("l720-mission-nametag", False, [(R + "1300-22-larger-text-720.png", 30, 90, 400, 290, 2.5)]),
    ("l720-top", False, [(R + "1300-22-larger-text-720.png", 380, 0, 900, 90, 2)]),
    ("l720-needs", False, [(R + "1300-22-larger-text-720.png", 880, 500, 400, 220, 2.5)]),
    ("l720-hotbar-level", False, [(R + "1300-22-larger-text-720.png", 0, 620, 900, 100, 2)]),
    ("p720-left", False, [(R + "1300-20-explore-third-720.png", 0, 0, 450, 720, 1.5)]),
    ("p720-right", False, [(R + "1300-20-explore-third-720.png", 830, 0, 450, 720, 1.5)]),
    ("l1080-needs", False, [(R + "1300-19-larger-text.png", 1420, 780, 500, 300, 2)]),
    ("l1080-left", False, [(R + "1300-19-larger-text.png", 0, 0, 560, 600, 1.2)]),
    ("edges-left", True, [(C1, 0, 0, 140, 1080, 1.0), (R + "1300-03-explore-first-full.png", 0, 0, 140, 1080, 1.0),
                           (R + "2030-03-explore-first-full.png", 0, 0, 140, 1080, 1.0)]),
    ("edges-right", True, [(C1, 1780, 0, 140, 1080, 1.0), (R + "1300-03-explore-first-full.png", 1780, 0, 140, 1080, 1.0),
                            (R + "2030-03-explore-first-full.png", 1780, 0, 140, 1080, 1.0)]),
    ("c2-left-edge", False, [(C2, 0, 0, 140, 519, 1.0)]),
    ("hotbar", False, [(C1, 590, 960, 720, 100, 1.5), (R + "1300-03-explore-first-full.png", 590, 960, 720, 100, 1.5)]),
    ("level", False, [(C1, 50, 960, 430, 110, 1.5), (R + "1300-03-explore-first-full.png", 50, 950, 430, 110, 1.5)]),
    ("needs", True, [(C1, 1440, 850, 480, 230, 1.2), (R + "1300-03-explore-first-full.png", 1440, 850, 480, 230, 1.2)]),
    ("survey", True, [(C1, 0, 560, 360, 420, 1.0), (T + "1300-31-salvage-tactical.png", 0, 600, 360, 420, 1.0),
                       (T + "1300-30-droid-threat-analysis.png", 0, 600, 360, 420, 1.0)]),
]

for name, horiz, parts in jobs:
    stack([box(*p) for p in parts], horiz, name + ".png")
    print("wrote", name)
