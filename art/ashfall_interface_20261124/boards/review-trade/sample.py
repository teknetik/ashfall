"""Sample the brightest pixel in small windows (frame lines, rules) of boards and concepts (review only)."""
import subprocess
R = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/"

def brightest(png, x, y, w, h):
    out = subprocess.run(["magick", png, "-crop", "%dx%d+%d+%d" % (w, h, x, y), "+repage", "-depth", "8", "rgb:-"], capture_output=True, check=True).stdout
    px = [tuple(out[i:i + 3]) for i in range(0, len(out), 3)]
    return max(px, key=lambda p: p[0] * 0.2 + p[1] * 0.7 + p[2] * 0.1)

S = [
    ("trade counter frame left edge", "boards/trade/png/counter-mira-buy.png", 770, 400, 14, 40),
    ("trade counter frame top edge", "boards/trade/png/counter-mira-buy.png", 1100, 60, 40, 10),
    ("trade counter rule under head", "boards/trade/png/counter-mira-buy.png", 1100, 152, 40, 12),
    ("trade ledger row divider", "boards/trade/png/counter-mira-buy.png", 1000, 372, 40, 12),
    ("trade loot cell line", "boards/trade/png/loot-scrap-heap-day.png", 1310, 300, 10, 30),
    ("trade locker empty cell line", "boards/trade/png/locker-main.png", 1108, 500, 10, 30),
    ("trade bracket", "boards/trade/png/loot-scrap-heap-day.png", 360, 300, 10, 20),
    ("benches frame left edge", "boards/benches/png/r1-recipe-ready.png", 244, 500, 14, 40),
    ("concept2 device frame (bottom)", "concepts/concept-2-ocular-hud-and-device.png", 700, 900, 40, 30),
    ("concept2 device panel line", "concepts/concept-2-ocular-hud-and-device.png", 600, 530, 30, 60),
    ("concept1 inventory frame", "concepts/concept-1-first-person-anchor.png", 1530, 300, 30, 60),
    ("concept2 HUD scan card frame", "concepts/concept-2-ocular-hud-and-device.png", 1355, 90, 20, 60),
]
for label, f, x, y, w, h in S:
    print("%-34s %s" % (label, brightest(R + f, x, y, w, h)))
