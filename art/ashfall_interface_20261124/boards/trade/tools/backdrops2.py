#!/usr/bin/env python3
"""Second-round backdrops for the trade boards (24 Nov 2026). Native frames from the main checkout's evidence
(~/code/ao2/unity/evidence) and the conversation family's own crop, read only. Where the old HUD could not be cropped
away, a copy of the frame next to it is laid over it first (CLONE: x, y, w, h, source dy), or it is blurred (BLUR).
Crops keep 16:9 and are scaled to 1920 x 1080. Writes boards/trade/bg/bg-<name>.jpg and appends bg/backdrops-2.json.
The first round's bg-wreck-2030.jpg and bg-bunk-2030.jpg (tools/backdrops.py) are reused unchanged."""
import json, os, subprocess

EV = "/home/teknetik/code/ao2/unity/evidence"
CONV = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/conversation/work"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bg")

SRC = {
    # the conversation camera's framing, cropped as the conversation boards crop it (trader right of centre)
    "conv-mira-1300": (EV + "/npc_rebuild/20261122/camera/run/conversation-mira-1300.png", (1431, 805, 250, 0),
                       "Mira at Basic General, 13:00, conversation camera; the old dialogue panel (y 812 down) cropped off"),
    "conv-tamsin-1300": (EV + "/npc_rebuild/20261122/camera/run/conversation-tamsin-1300.png", (1330, 748, 300, 0),
                         "Tamsin at Field Supply, 13:00, conversation camera; the old dialogue panel (y 752 down) cropped off"),
    "conv-brann-2030": (CONV + "/bg-brann-2030.png", (1920, 1080, 0, 0),
                        "Brann at Salvage, 20:30, conversation camera: the conversation family's own backdrop, unchanged"),
    "nadje-2050": (EV + "/showcase_phase2/20261120/qa/final/residents/run/nadje_body_h2050.png", (1200, 675, 200, 70),
                   "Nadje at her stall, 20:50, the residents check's body camera (no conversation-camera frame of Nadje "
                   "exists); the old colonist box's right end covered with the wall below it"),
    # today's camera: the follow camera at Basic General straight after a trade (the window closed)
    "today-mira": (EV + "/integrate/20261123/native/cityloop/basic_general_sign_after_trade.png", (1066, 600, 427, 232),
                   "Basic General after a trade, follow camera (today's camera in Shop), cropped inside the old HUD"),
    # loot: a real scrap heap and a real strongbox, first person (the native checks walk up to them in first person)
    "heap": (EV + "/berms-outposts/20261123/native/northgate-scales-walk/scrap-heap-prompt.png", (1920, 1080, 0, 0),
             "the Northgate scrap heap, first person, day; old HUD boxes covered with the gravel and heap next to them"),
    "strongbox": (EV + "/berms-outposts/20261123/native/den-from-the-yard/strongbox-prompt.png", (1316, 740, 500, 90),
                  "a stripped cargo strongbox at the scavenger's camp, first person, day, cropped inside the old HUD"),
    "scrappers-2030": (EV + "/berms-outposts/20261123/native/review/cam_bo_scrappers-20.5.png", (1540, 866, 380, 95),
                       "the scrappers' camp in the Outer Berms at 20:30, cropped inside the old HUD (no heap at this spot)"),
    "colonist-berms": (EV + "/burn_zones/20261122/regress-bz4/expanse/relay-fight.png", (1095, 616, 452, 350),
                       "the colonist in the Outer Berms, follow camera, day, cropped inside the old HUD (no cache in frame)"),
    # the home locker at arm's length, first person, 1:1
    "locker": (EV + "/npc_rebuild/20261122/final/home/run/home-inside-fp.png", (1920, 1080, 0, 0),
               "the home locker S2, first person, 1:1; compass blurred, hotbar and corner buttons covered with the frame above them"),
}
CLONE = {
    "nadje-2050": [(196, 18, 172, 216, 216)],
    "heap": [(655, 12, 612, 80, 96), (16, 236, 348, 74, 80), (766, 832, 388, 62, -70), (610, 964, 700, 116, -118),
             (1538, 998, 382, 82, -100)],
    "locker": [(610, 964, 700, 116, -116), (1538, 998, 382, 82, -100)],
}
BLUR = {"locker": [(655, 10, 612, 82)]}

record = {}
for name, (src, (w, h, x, y), what) in SRC.items():
    out = os.path.join(OUT, f"bg-{name}.jpg")
    args = ["magick", src]
    for (px, py, pw, ph, dy) in CLONE.get(name, []):
        # feathered: the copy is grown by F on each side and its edges fade over F, so no seam shows
        F = 14
        x0, y0 = max(0, px - F), max(0, py - F)
        w2, h2 = pw + (px - x0) + F, ph + (py - y0) + F
        args += ["(", "+clone", "-crop", f"{w2}x{h2}+{x0}+{y0 + dy}", "+repage",
                 "(", "-size", f"{w2}x{h2}", "xc:black", "-fill", "white", "-draw",
                 f"rectangle {px - x0 - F // 2},{py - y0 - F // 2} {px - x0 + pw + F // 2},{py - y0 + ph + F // 2}",
                 "-blur", f"0x{F // 2}", ")", "-alpha", "off", "-compose", "CopyOpacity", "-composite", ")",
                 "-compose", "Over", "-geometry", f"+{x0}+{y0}", "-composite"]
    for (px, py, pw, ph) in BLUR.get(name, []):
        F = 24
        x0, y0 = max(0, px - F), max(0, py - F)
        w2, h2 = pw + (px - x0) + F, ph + (py - y0) + F
        args += ["(", "+clone", "-crop", f"{w2}x{h2}+{x0}+{y0}", "+repage", "-blur", "0x26", "-modulate", "88",
                 "(", "-size", f"{w2}x{h2}", "xc:black", "-fill", "white", "-draw",
                 f"rectangle {px - x0 - F // 3},{py - y0 - F // 3} {px - x0 + pw + F // 3},{py - y0 + ph + F // 3}",
                 "-blur", f"0x{F // 2}", ")", "-alpha", "off", "-compose", "CopyOpacity", "-composite", ")",
                 "-compose", "Over", "-geometry", f"+{x0}+{y0}", "-composite"]
    args += ["-crop", f"{w}x{h}+{x}+{y}", "+repage", "-resize", "1920x1080!", "-quality", "90", out]
    subprocess.run(args, check=True)
    record[name] = {"source": src, "crop_whxy": [w, h, x, y], "scale": round(1920 / w, 3), "cloned": CLONE.get(name, []),
                    "blurred": BLUR.get(name, []), "what": what}
    print(name, f"crop {w}x{h}+{x}+{y} x{1920 / w:.3f}")
json.dump(record, open(os.path.join(OUT, "backdrops-2.json"), "w"), indent=1)
