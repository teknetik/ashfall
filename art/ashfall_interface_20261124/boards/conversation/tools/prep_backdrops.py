"""Make the 1920 x 1080 backdrops for the conversation boards from real game captures (ImageMagick, one at a time).

Every conversation-camera capture on disk carries the old dialogue panel in its lower quarter, so the day, dusk and
first-person backdrops are the clean part above that panel, cropped to 16:9 and scaled up (the crop and the factor are
recorded in backdrops.json). The scaling is a narrower lens than the game's 40 degree conversation shot: the speaker
sits lower and larger than in the real frame, and the floor below the knees is not shown. Bark backdrops: a quiet
daytime frame whose old compass and hotbar are cropped off, and a HUD-less night frame of the hill.

Usage: python3 -I prep_backdrops.py
"""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "work"
OUT.mkdir(exist_ok=True)
MAIN = Path("/home/teknetik/code/ao2/unity/evidence/npc_rebuild/20261122/camera/run")
WT = Path("/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface")

# name: (source, crop w, crop h, x, y, why)
JOBS = {
    "bg-linn-1300": (MAIN / "conversation-linn-1300.png", 1431, 805, 250, 0,
                     "Linn at the hill, 13:00, conversation camera (old panel top at y 812)"),
    "bg-ossa-1300": (MAIN / "conversation-ossa-1300.png", 1431, 805, 150, 0,
                     "Warden Ossa at the West Gate post, 13:00, conversation camera (old panel top at y 812)"),
    "bg-brann-2030": (MAIN / "conversation-brann-2030.png", 1387, 780, 200, 0,
                      "Brann at the Salvage counter, 20:30, conversation camera (old panel top at y 788)"),
    "bg-mira-eyeline": (WT / "unity/evidence/lattice/20261124/ui-r2/dialogue_npc_mira.png", 1630, 917, 145, 0,
                        "Mira behind the Basic General counter, eye-line conversation shot, 24 Nov (old panel top at y 922)"),
    "bg-hill-day": (WT / "unity/evidence/lattice/20261124/baseline-quiet-1080.png", 1591, 895, 329, 70,
                    "the hill tree by day, third person, 24 Nov (old compass above y 70 and hotbar below y 965 cropped off)"),
    "bg-hill-night": (WT / "art/ashfall_interface_20261124/menu/ref/ref-game-hill-dusk.png", 1067, 600, 12, 0,
                      "the hill at night, no HUD (1090 x 600 source, scaled 1.8x)"),
}

record = {}
for name, (src, w, h, x, y, why) in JOBS.items():
    dst = OUT / f"{name}.png"
    subprocess.run(["magick", str(src), "-crop", f"{w}x{h}+{x}+{y}", "+repage", "-filter", "Lanczos",
                    "-resize", "1920x1080!", str(dst)], check=True)
    record[name] = {"source": str(src), "crop": [w, h, x, y], "scale": round(1920 / w, 4), "what": why}
    print("wrote", dst)
(OUT / "backdrops.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
