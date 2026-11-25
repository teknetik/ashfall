#!/usr/bin/env python3
"""Moves the first round's pictures and the boards the second round replaced into boards/trade/round-1/ (kept for
comparison; nothing is deleted). Run once, after tools/build.py has written work/boards-2.json."""
import glob, json, os, shutil

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = os.path.join(HERE, "round-1")
os.makedirs(os.path.join(OLD, "png"), exist_ok=True)
now = set(json.load(open(os.path.join(HERE, "work", "boards-2.json"))))
for p in glob.glob(os.path.join(HERE, "*.html")):
    n = os.path.basename(p)[:-5]
    if n not in now:
        shutil.move(p, os.path.join(OLD, os.path.basename(p))); print("moved", n + ".html")
for p in glob.glob(os.path.join(HERE, "png", "*.png")):
    shutil.move(p, os.path.join(OLD, "png", os.path.basename(p)))
for s in ("sheet-1.png", "sheet-2.png"):
    if os.path.exists(os.path.join(HERE, s)):
        shutil.move(os.path.join(HERE, s), os.path.join(OLD, s))
print("round-1 kept in", OLD)
