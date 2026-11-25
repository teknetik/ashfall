#!/usr/bin/env python3
"""Renders board pages one at a time through ../tools/shoot.sh (headless Chromium on the CPU behind the shared lock).
Usage: render.py [name ...]        names without .html; none = every board in work/boards-2.json. Writes png/<name>.png.
       render.py --720 name ...    also png/<name>-720.png (ImageMagick Lanczos to 1280 x 720: the panel scaler's picture)
       render.py --bare name ...   work/bare/<name>.png: the board with every letter transparent (trade.js #bare), for
                                   the contrast check (tools/contrast.py)
       render.py --measure name .. work/dom/<name>.html: the DOM with the text rectangles (trade.js #measure)
       render.py --sheets          sheet-1.png (counters) and sheet-2.png (overlays): labelled, 4 across, 3840 wide at
                                   most, 8 bits a channel."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOOT = os.path.join(HERE, "..", "tools", "shoot.sh")
DUMP = os.path.join(HERE, "tools", "dumpdom.sh")
PNG = os.path.join(HERE, "png")
os.makedirs(PNG, exist_ok=True)
ORDER = json.load(open(os.path.join(HERE, "work", "boards-2.json")))
args = sys.argv[1:]
flags = {a for a in args if a.startswith("--")}
names = [a for a in args if not a.startswith("--")] or ORDER

if "--sheets" in flags:
    groups = [[n for n in ORDER if n.startswith("counter-")], [n for n in ORDER if not n.startswith("counter-")]]
    if os.path.exists(os.path.join(PNG, "q8-mouse-icons.png")):     # third round: question 8's comparison (tools/q8_mouse.py)
        groups[1].append("q8-mouse-icons")
    for k, group in enumerate(groups, 1):
        cmd = ["magick", "montage"]
        for n in group:
            cmd += ["-label", n, os.path.join(PNG, n + ".png")]
        out = os.path.join(HERE, f"sheet-{k}.png")
        cmd += ["-tile", "4x", "-geometry", "940x529+8+8", "-pointsize", "24", "-fill", "#C8DCDF", "-background", "#0E1112",
                "-depth", "8", out]
        subprocess.run(cmd, check=True)
        subprocess.run(["magick", "identify", out], check=True)
    sys.exit(0)

for n in names:
    src = os.path.join(HERE, n + ".html")
    if "--bare" in flags:
        os.makedirs(os.path.join(HERE, "work", "bare"), exist_ok=True)
        subprocess.run(["bash", SHOOT, src + "#bare", os.path.join(HERE, "work", "bare", n + ".png")], check=True)
        continue
    if "--measure" in flags:
        subprocess.run(["bash", DUMP, src, os.path.join(HERE, "work", "dom", n + ".html")], check=True)
        continue
    out = os.path.join(PNG, n + ".png")
    subprocess.run(["bash", SHOOT, src, out], check=True)
    if "--720" in flags:
        s = os.path.join(PNG, n + "-720.png")
        subprocess.run(["magick", out, "-filter", "Lanczos", "-resize", "1280x720", s], check=True)
        print("wrote", s)
