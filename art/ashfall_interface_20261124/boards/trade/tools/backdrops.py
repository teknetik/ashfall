#!/usr/bin/env python3
"""Backdrops for the trade boards: native game frames (Carl's main checkout, ~/code/ao2/unity/evidence) cropped so that
none of the old HUD shows, scaled to 1920 x 1080. Each crop keeps the 16:9 shape; where an old HUD box could not be
cropped away it is blurred out first (listed in PATCH). Writes boards/trade/bg/*.jpg. Read-only on the sources.
The source, crop and scale of every backdrop are printed and recorded in bg/backdrops.json for SPEC.md."""
import json, os, subprocess

EV = "/home/teknetik/code/ao2/unity/evidence"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bg")
os.makedirs(OUT, exist_ok=True)

TRADER = (1360, 765, 560, 70)          # w, h, x, y: the trader lands in the left third
SRC = {
    "mira-1300":   (EV + "/npc_rebuild/20261122/final/review/portraits/cam_arms_talk_mira-1300.png", TRADER),
    "mira-2030":   (EV + "/npc_rebuild/20261122/final/review/portraits/cam_arms_talk_mira-2030.png", TRADER),
    "brann-2030":  (EV + "/npc_rebuild/20261122/final/review/portraits/cam_arms_talk_brann-2030.png", TRADER),
    "brann-1300":  (EV + "/npc_rebuild/20261122/final/review/portraits/cam_arms_talk_brann-1300.png", TRADER),
    "tamsin-1300": (EV + "/npc_rebuild/20261122/final/review/portraits/cam_arms_talk_tamsin-1300.png", TRADER),
    "tamsin-2030": (EV + "/npc_rebuild/20261122/final/review/portraits/cam_arms_talk_tamsin-2030.png", TRADER),
    "nadje-1300":  (EV + "/showcase_phase2/20261120/qa/final/residents/run/nadje_body_h1300.png", TRADER),
    "nadje-2050":  (EV + "/showcase_phase2/20261120/qa/final/residents/run/nadje_body_h2050.png", TRADER),
    "wreck-1300":  (EV + "/berms-outposts/20261123/native/review/cam_bo_survey_wreck-13.png", (1440, 810, 452, 150)),
    "wreck-2030":  (EV + "/berms-outposts/20261123/native/review/cam_bo_survey_wreck-20.5.png", (1440, 810, 452, 150)),
    "locker-fp":   (EV + "/npc_rebuild/20261122/final/home/run/home-inside-fp.png", (1547, 870, 187, 90)),
    "locker-1300": (EV + "/npc_rebuild/20261122/final/home/run/cam_home_inside_locker-h13.png", (1351, 760, 569, 300)),
    "bunk-2030":   (EV + "/npc_rebuild/20261122/final/home/run/cam_home_inside_bunk-h20.5.png", (1316, 740, 300, 90)),
    "bunk-1300":   (EV + "/npc_rebuild/20261122/final/home/run/cam_home_inside_bunk-h13.png", (1316, 740, 300, 90)),
}
# Old HUD boxes that a crop could not remove: blurred in the source before cropping (x, y, w, h).
PATCH = {
    "nadje-1300": [(1440, 0, 480, 300)],
    "nadje-2050": [(1440, 0, 480, 300)],
}
# Old HUD world markers covered by a copy of the wall just above them (x, y, w, h, source dy).
CLONE = {
    "bunk-2030": [(1168, 298, 194, 40, -44)],
}
for gone in ("locker-1300", "bunk-1300"):   # old HUD boxes inside the only usable crop: not used
    SRC.pop(gone, None)

record = {}
for name, (src, (w, h, x, y)) in SRC.items():
    if not os.path.exists(src):
        print("missing", src); continue
    out = os.path.join(OUT, f"bg-{name}.jpg")
    args = ["magick", src]
    for (px, py, pw, ph) in PATCH.get(name, []):
        args += ["(", "+clone", "-crop", f"{pw}x{ph}+{px}+{py}", "+repage", "-blur", "0x28", "-modulate", "80",
                 ")", "-geometry", f"+{px}+{py}", "-composite"]
    for (px, py, pw, ph, dy) in CLONE.get(name, []):
        args += ["(", "+clone", "-crop", f"{pw}x{ph}+{px}+{py + dy}", "+repage", ")", "-geometry", f"+{px}+{py}", "-composite"]
    args +=["-crop", f"{w}x{h}+{x}+{y}", "+repage", "-resize", "1920x1080!", "-quality", "90", out]
    subprocess.run(args, check=True)
    record[name] = {"source": src, "crop": [w, h, x, y], "scale": round(1920 / w, 3), "patched": PATCH.get(name, []), "cloned": CLONE.get(name, [])}
    print(name, "<-", src, f"crop {w}x{h}+{x}+{y} x{1920 / w:.3f}")
json.dump(record, open(os.path.join(OUT, "backdrops.json"), "w"), indent=1)
