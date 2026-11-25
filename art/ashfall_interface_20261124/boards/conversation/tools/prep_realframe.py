"""The 1:1 daytime conversation backdrop (review finding 5): Linn at 13:00 exactly as the conversation camera frames her,
not scaled. The capture carries the old dialogue panel over x 330-1592, y 808-1080, so that band is filled from the same
frame, chosen to be brighter than what the panel hides (a worse case for legibility):

- x 1050-1592: sunlit paving, tiled from x 1590-1790 of the same rows (beside the old panel, left of the watermark),
  alternately mirrored so the seams match. Linn's lower legs and feet (about y 808-880) are replaced by paving.
- x 520-1050: the colonist's back mirrored downward from y 536-808 (the real frame has his hips and legs there).
- x 330-520: the planter wall mirrored from x 140-330 of the same rows.

Also samples the subtitle zone the review named (x 1100-1500, y 745-805, real pixels above the old panel).
Writes work/bg-linn-1300-1to1.png and adds its record to work/backdrops.json.
Usage: python3 -I prep_realframe.py
"""
import json
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
WORK = HERE / "work"
SRC = Path("/home/teknetik/code/ao2/unity/evidence/npc_rebuild/20261122/camera/run/conversation-linn-1300.png")
DST = WORK / "bg-linn-1300-1to1.png"
Y0 = 808          # first row hidden by the old panel's frame
H = 1080 - Y0     # 272


def run(*args):
    subprocess.run(["magick", *map(str, args)], check=True)


def read(path):
    ppm = subprocess.run(["magick", str(path), "-depth", "8", "ppm:-"], capture_output=True, check=True).stdout
    parts = ppm.split(b"\n", 3)
    w, h = map(int, parts[1].split())
    return np.frombuffer(parts[3], dtype=np.uint8).reshape(h, w, 3).astype(float)


tmp = WORK / "_rf"
tmp.mkdir(exist_ok=True)
paving = tmp / "paving.png"
paving_f = tmp / "paving_f.png"
body = tmp / "body.png"
left = tmp / "left.png"
run(SRC, "-crop", f"200x{H}+1590+{Y0}", "+repage", paving)
run(paving, "-flop", paving_f)
run(SRC, "-crop", f"530x{H}+520+{Y0 - H}", "+repage", "-flip", body)
run(SRC, "-crop", f"190x{H}+140+{Y0}", "+repage", "-flop", left)
# right to left from the seam at x 1592: mirrored, plain, mirrored (so each seam meets its own mirror image)
run(SRC,
    paving_f, "-geometry", f"+1392+{Y0}", "-composite",
    paving, "-geometry", f"+1192+{Y0}", "-composite",
    paving_f, "-geometry", f"+992+{Y0}", "-composite",
    body, "-geometry", f"+520+{Y0}", "-composite",
    left, "-geometry", f"+330+{Y0}", "-composite",
    DST)
for p in (paving, paving_f, body, left):
    p.unlink()
tmp.rmdir()

img = read(SRC)
zone = img[745:805, 1100:1500]
fill = read(DST)[Y0:1080, 1050:1592]
rec = json.loads((WORK / "backdrops.json").read_text(encoding="utf-8"))
rec["bg-linn-1300-1to1"] = {
    "source": str(SRC), "crop": [1920, 1080, 0, 0], "scale": 1.0,
    "what": "Linn at the hill, 13:00, conversation camera at 1:1; the old panel band (x 330-1592, y 808-1080) filled "
            "from the same frame: sunlit paving right of x 1050, the colonist's back mirrored, the planter mirrored",
    "subtitle_zone_x1100_1500_y745_805": {"mean": [round(v) for v in zone.reshape(-1, 3).mean(0)],
                                          "max": [round(v) for v in zone.reshape(-1, 3).max(0)]},
    "paving_fill_x1050_1592": {"mean": [round(v) for v in fill.reshape(-1, 3).mean(0)],
                               "max": [round(v) for v in fill.reshape(-1, 3).max(0)]},
}
(WORK / "backdrops.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
print("wrote", DST)
print(json.dumps({k: v for k, v in rec["bg-linn-1300-1to1"].items() if k.endswith(("y745_805", "1592"))}))
