#!/usr/bin/env python3
"""Third round, question 8 (mouse icons in hint rows): a comparison board for the owner, png/q8-mouse-icons.png.
The locker's hint row (StashPanel.FooterHint, StashPanel.cs:16: "Shift-click · Move stack     Ctrl-click · Move one
Right-click / L · Lock     Esc · Close") drawn three ways on the real locker board, at 1:1 and enlarged:
  A  the kit icons as RULES.md 1.1 has them (design/vector/icons.json mouse-left / mouse-right at 20, 25 Larger Text);
  B  a proposed redraw of those two kit icons (bigger body, the pressed button a larger solid block, no centre line);
     a proposal for the kit owner only: no board uses it;
  C  the game's own words in a KeyCap ("Click", "Right-click"), which RULES 1.1 keeps for the System KEYS reference.
Needs build.py and render.py first (locker-main.html / locker-full-larger-text.html and their pngs).
Run: python3 -I tools/q8_mouse.py"""
import os, re, shutil, subprocess

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOOT = os.path.join(HERE, "..", "tools", "shoot.sh")
OUT = os.path.join(HERE, "work", "q8")
os.makedirs(OUT, exist_ok=True)
LEFT_FILL = "M 7 6.5 L 9.5 4 L 12 4 L 12 10.5 L 7 10.5 Z"
SVG = re.compile(r'<svg class="ic ic-s mouse"[^>]*>(.*?)</svg>', re.S)


def b_icon(side):
    body = "M 5.5 6 L 8.5 3 L 15.5 3 L 18.5 6 L 18.5 18.5 L 15.5 21.5 L 8.5 21.5 L 5.5 18.5 Z"
    fill = ("M 5.5 6 L 8.5 3 L 12 3 L 12 11.5 L 5.5 11.5 Z" if side == "left"
            else "M 18.5 6 L 15.5 3 L 12 3 L 12 11.5 L 18.5 11.5 Z")
    st = 'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="square" stroke-linejoin="miter"'
    return (f'<svg class="ic ic-s mouse" viewBox="0 0 24 24"><path d="{body}" {st}/>'
            f'<path d="M 5.5 11.5 L 18.5 11.5" {st}/><path d="{fill}" fill="currentColor"/></svg>')


def c_icon(side):
    return f'<span class="key">{"Click" if side == "left" else "Right-click"}</span>'


def variant(src_name, v):
    s = open(os.path.join(HERE, src_name + ".html")).read()
    make = b_icon if v == "B" else c_icon
    s = SVG.sub(lambda m: make("left" if LEFT_FILL in m.group(1) else "right"), s)
    s = s.replace("<head>", '<head><base href="../../">', 1)
    page = os.path.join(OUT, f"{src_name}-{v}.html")
    open(page, "w").write(s)
    png = os.path.join(OUT, f"{src_name}-{v}.png")
    subprocess.run(["bash", SHOOT, page, png], check=True)
    return png


def crop(src, box, out, scale=1):
    x, y, w, h = box
    cmd = ["magick", src, "-crop", f"{w}x{h}+{x}+{y}", "+repage"]
    if scale != 1:
        cmd += ["-filter", "point", "-resize", f"{scale * 100}%"]
    subprocess.run(cmd + [out], check=True)


ROW_N = (130, 856, 880, 44)        # locker-main hint row (band top 768; words at y 868, 19 high)
ROW_L = (130, 872, 1040, 52)       # locker-full-larger-text hint row (band top 740; words at y 885, 24 high)
for v in "ABC":
    if v == "A":
        pn, pl = os.path.join(HERE, "png", "locker-main.png"), os.path.join(HERE, "png", "locker-full-larger-text.png")
    else:
        pn, pl = variant("locker-main", v), variant("locker-full-larger-text", v)
    crop(pn, ROW_N, os.path.join(OUT, f"{v}-n1.png"))
    crop(pn, (ROW_N[0], ROW_N[1], 600, ROW_N[3]), os.path.join(OUT, f"{v}-n3.png"), 3)
    crop(pl, ROW_L, os.path.join(OUT, f"{v}-l1.png"))

LABELS = {
    "A": "A · today: the kit icons mouse-left / mouse-right at 20 (25 Larger Text), RULES.md 1.1. Left and right differ by a 4 x 5 px block.",
    "B": "B · proposal for the kit owner (icons.json): body 13 x 18.5 of 24, the pressed button a 6.5 x 8.5 solid block, no centre line.",
    "C": "C · the game's own words in a KeyCap (StashPanel.cs:16 \"Right-click / L · Lock\"); RULES 1.1 keeps this for the KEYS reference only.",
}
body = ""
y = 80
for v in "ABC":
    body += f'<div class="lab" style="top:{y}px">{LABELS[v]}</div>'
    body += f'<img style="left:40px;top:{y + 30}px" src="work/q8/{v}-n1.png">'
    body += f'<img style="left:40px;top:{y + 80}px" src="work/q8/{v}-l1.png">'
    body += f'<img style="left:40px;top:{y + 140}px" src="work/q8/{v}-n3.png">'
    y += 300
doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Question 8: mouse icons</title>
<link rel="stylesheet" href="trade.css">
<style>
#frame {{ background: #0E1112; }}
img {{ position: absolute; image-rendering: pixelated; }}
.lab {{ position: absolute; left: 40px; width: 1840px; font-family: var(--af-font-text); font-size: 18px; color: #C8DCDF; white-space: nowrap; }}
.head {{ position: absolute; left: 40px; top: 28px; font-family: var(--af-font-caps); font-weight: 600; font-size: 24px; letter-spacing: 1px; color: #EEF2EC; }}
.note {{ position: absolute; left: 40px; top: 1040px; font-family: var(--af-font-text); font-size: 16px; color: #A2B1B3; }}
</style></head>
<body><div id="frame">
<div class="head">QUESTION 8 · MOUSE INPUT IN HINT ROWS (THE LOCKER ROW, OVER ITS REAL FRAME)</div>
{body}
<div class="note">Each block: the normal row at 1:1, the Larger Text row at 1:1, then the normal row's first 600 px at 300 %. Annotation board: not a design.</div>
</div></body></html>
"""
open(os.path.join(HERE, "q8-mouse-icons.html"), "w").write(doc)
subprocess.run(["bash", SHOOT, os.path.join(HERE, "q8-mouse-icons.html"), os.path.join(HERE, "png", "q8-mouse-icons.png")], check=True)
