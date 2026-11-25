"""Round 2 assets (ImageMagick through subprocess; nothing else runs).
1. bg-day-rect.png / bg-night-rect.png: the scene behind the workspace, rectified from SHOT-v2 section 3.4's corners to
   the 870 x 563 panel (the flat boards' backdrop; the backing lets 16 % of it through by day, 32 % at night).
2. ctx-1300.png / ctx-2030.png: the two game frames of the SHOT-v2 pose (first-pass-1300, build shot2; and the match
   pass's 20:30 capture, whose workspace sits at the same place) prepared for the in-context boards: the frame's own
   workspace (the Inventory) lies 2-12 px off SHOT-v2's corners, so inside SHOT-v2's outline and in a band up to 24
   units outside its top, right and chamfered corners the frame is blurred (0x9): no lettering of the old content shows
   through the 16-32 % the backing passes, and the old edge becomes a soft haze where the shader's glow is anyway.
   The bottom edge and the beam cut are left exact (the frame's own lie 2 px inside them)."""
import subprocess, sys
sys.path.insert(0, "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/apps/tools")
from common import B, W, H, CUT_X, CUT_Y, QUAD, homography

D = B + "/boards/apps/assets"


def run(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr); raise SystemExit(1)


def to_screen(h, x, y):
    h00, h01, h02, h10, h11, h12, h20, h21, h22 = h
    w = h20 * x + h21 * y + h22
    return ((h00 * x + h01 * y + h02) / w, (h10 * x + h11 * y + h12) / w)


hm = homography([(0, 0), (W, 0), (W, H), (0, H)], QUAD)

# 1. rectified backdrops
q = " ".join("%.1f,%.1f %d,%d" % (sx, sy, dx, dy) for (sx, sy), (dx, dy) in zip(QUAD, [(0, 0), (W, 0), (W, H), (0, H)]))
for src, out in (("frame-day-1300.png", "bg-day-rect.png"), ("frame-night.png", "bg-night-rect.png")):
    run(["magick", D + "/" + src, "-virtual-pixel", "edge", "-define", "distort:viewport=%dx%d+0+0" % (W, H), "-distort", "Perspective", q, "+repage", D + "/" + out])

# 2. in-context frames
E = 24
mask_units = [(-3, H - CUT_Y), (-3, 40), (40, -E), (W - 40, -E), (W + E, 40), (W + E, H - 40), (W - 40, H + 2), (CUT_X, H + 2)]
pts = " ".join("%.1f,%.1f" % to_screen(hm, x, y) for x, y in mask_units)
run(["magick", "-size", "1920x1080", "xc:black", "-fill", "white", "-draw", "polygon " + pts, "-blur", "0x1.5", D + "/ctx-mask.png"])
FR = {"ctx-1300.png": B + "/evidence/match-reference/shot/frames/first-pass-1300.png",
      "ctx-2030.png": B + "/evidence/match-reference/inventory/captures/2030-inv-weapon.png"}
for out, src in FR.items():
    # the blurred copy over the frame, only where the mask is white (alpha from the mask, then a plain over)
    run(["magick", src, "(", src, "-blur", "0x9", D + "/ctx-mask.png", "-alpha", "off", "-compose", "CopyOpacity", "-composite", ")",
         "-compose", "Over", "-composite", D + "/" + out])
print("assets written")
