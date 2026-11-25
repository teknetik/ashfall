#!/usr/bin/env python3
"""Third round: prints the space between hints on each board (RULES.md 1.1: 24 from the end of one word to the next
KeyCap or mouse icon), read from work/dom/<name>.html (render.py --measure). Usage: gaps.py [name ...] (none = all)."""
import html, json, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
names = sys.argv[1:] or json.load(open(os.path.join(HERE, "work", "boards-2.json")))
bad = 0
for n in names:
    p = os.path.join(HERE, "work", "dom", n + ".html")
    if not os.path.exists(p):
        print(n, "no dom dump"); continue
    m = re.search(r'<pre id="rects">(.*?)</pre>', open(p).read(), re.S)
    data = json.loads(html.unescape(m.group(1)))
    row = ", ".join(f'{g["word"]}->{g["next"]} {g["gap"]}' for g in data.get("gaps", []))
    off = [g for g in data.get("gaps", []) if abs(g["gap"] - 24) > 0.6]
    bad += len(off)
    print(f'{n}: {row}{"   OFF: " + str(off) if off else ""}{"   CUT: " + str(data["cut"]) if data.get("cut") else ""}')
print("gaps off 24:", bad)
