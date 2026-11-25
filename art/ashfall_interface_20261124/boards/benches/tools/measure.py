#!/usr/bin/env python3
"""Measure every real string the bench boards show, at its intended type step, in the browser with the kit's fonts.

Writes work/measure.html, loads it through dumpdom.sh, and writes work/measure.json plus a short report:
- single-line strings: rendered width against the room they have (px at 1920 x 1080), default and Larger Text;
- wrapped strings: how many lines they take in their box.
Usage: python3 -I measure.py
"""
import html, json, os, re, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORK = os.path.join(ROOT, "work")
D = json.load(open(os.path.join(HERE, "data.json")))
B = json.load(open(os.path.join(HERE, "bench_data.json")))
REPO = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface"
A = REPO + "/unity/AthenHill/Assets/AthenHill"

STEPS = {  # step: (family var, weight, default px)
    "caption": ("caps", 500, 14), "label": ("caps", 600, 18), "body": ("text", 400, 18), "count": ("num", 600, 16),
    "data": ("num", 600, 18), "title": ("caps", 600, 20), "value": ("text", 600, 22), "heading": ("caps", 600, 24),
}
tests = []  # (group, step, mode, room, text)


def add(group, step, mode, room, text):
    tests.append({"group": group, "step": step, "mode": mode, "room": room, "text": text})


T = B["tutor"]
tab = {k: {r["key"]: r["value"] for r in T[k]} for k in ("actions", "names", "tools", "shots", "prefix", "refused")}
shots = sorted(tab["shots"].values(), key=len)
longest_view = "  ·  " + tab["prefix"]["view"].replace("{shot}", shots[-1])
# the action line: room 523 px wide (552 box minus bar and padding), two lines at most
for k, v in tab["actions"].items():
    add("action", "body", "wrap", 523, v)
    add("action+view", "body", "wrap", 523, v + longest_view)
for k, v in tab["refused"].items():
    add("note", "body", "wrap", 680, v)
for j in B["jobs"].values():
    for st in j["stages"]:
        for s in st["steps"]:
            for a in s["actions"]:
                if a["line"]:
                    add("action(authored)", "body", "wrap", 523, a["line"])
# the live cue (AssemblySession.UpdateCue), one line, room 520
cues = ["Upside down: press R or the middle button to turn it over", "Nearly: turn it with the wheel (or Q / Shift+Q) to line it up",
        "Lined up: let go and it goes in", "Snug: let go", "Too tight: let go", "Hold the button and circle the mouse",
        "Past the green: let go, then hold again (3 of 3)", "Let go now (3 of 3)", "Keep it in the green", "In the green: let go now (3 of 3)",
        "Draw back… let go in the green (3 of 3)", "Bring it up into the green and hold it there",
        "Keep holding… let go when the bar is in the green (3 of 3)", "Hold the left button to draw back, let go in the green (3 of 3)",
        "Hold the left button; let go when the bar reaches the green (3 of 3)", "Hold the left button and keep the mouse moving",
        "Hold the left button on the glowing start and follow the line", "Off the line: bring the pointer back onto it",
        "On the line: keep a steady pace to the end"]
for c in cues:
    add("cue", "body", "line", 520, c)
add("bit", "caption", "line", 560, "SLOTTED BIT FITTED")
add("bit", "value", "line", 560, "Fit the SLOTTED bit  ·  R, middle button, or click here")
add("pin", "label", "line", 124, "Pin recipe · K")
add("pin", "label", "line", 124, "Unpin recipe · K")
add("target", "label", "line", 600, "HOUSING PIN  ·  click to set the punch")
add("stage", "label", "line", 440, "OPEN THE SERVO  ·  3 / 8")
# captions: every voiced bench line and tutor line, box 736 wide
for f in ("AssemblyAudioTable.asset", "ArmourBenchAudioTable.asset", "ArmourServiceAudioTable.asset"):
    for line in open(A + "/Data/Assembly/" + f, encoding="utf-8"):
        m = re.match(r"\s+text: (.*)$", line)
        if m:
            t = m.group(1).strip().strip("'\"").replace("''", "'")
            add("caption", "body", "wrap", 736, t)
for l in T["lines"]:
    add("caption", "body", "wrap", 736, l["text"])
# legend rows (AssemblyHud.cs:61-67) as two columns
legend = [("Left button · Space", "pick up, put down, use"), ("Hold, and move", "work a tool"), ("Wheel · Q, Shift+Q", "turn what you hold"),
          ("Middle button · R", "flip it, or change the bit"), ("Right click · X", "put the tool back"), ("Hold right · Shift + arrows", "look round"),
          ("A · E", "step sideways along the bench"), ("G", "square up the view and the vise"), ("Drag it · V + mouse", "turn the vise, any time"),
          ("Wheel · Z C", "move in on the work"), ("Arrows · Tab", "move between things"), ("H", "a hint"), ("Esc", "step back, the job keeps")]
for k, w in legend:
    add("legend-what", "body", "line", 200, w)
# recipe window: names, states, inputs, counts, reasons
items = {i["id"]: i for i in D["items"]}
tags = {t["id"]: t["label"] for t in D["tagLabels"]}
for r in D["recipes"]:
    add("recipe-row", "body", "line", 220, r["name"])
    add("recipe-title", "heading", "line", 420, r["name"].upper())
    for x in r.get("inputs") or []:
        nm = items[x["id"]]["name"] if x["kind"] == "item" else tags.get(x["id"], x["id"])
        add("input-name", "body", "line", 300, f"{nm} ×{x['quantity']}")
    if r.get("lockedHint"):
        add("reason", "body", "wrap", 540, "Schematic not yet known. " + r["lockedHint"])
for st in ("On the bench", "By hand", "Working", "Pinned", "Locked", "Fitted", "Ready", "×12"):
    add("recipe-state", "caption", "line", 110, st)
add("counts", "caption", "line", 300, "12 carried · 30 in locker · 18 still needed")
add("pistol", "label", "line", 384, "SCRAP PISTOL · CONDITION 84 / 100")
add("pistol", "label", "line", 384, "SCRAP PISTOL · CONDITION 28 / 62 · MISFIRES · NEEDS A BENCH OVERHAUL")
add("slot", "body", "line", 300, "Stabilised Pistol Grip · Fine")
add("slot", "body", "line", 300, "Lattice-Focused Barrel · Rough")
add("progress", "body", "line", 380, "Fabricating the Nanoweave Expansion Pouch · 1:05 left")
add("reason", "body", "wrap", 540, "The bench is working. Stay here: Cancel or Esc stops it, and nothing is used until it is finished.")
add("reason", "body", "wrap", 540, "The Stabilised Pistol Grip is built by hand at the bench, every time: Build by hand.")
add("reason", "body", "wrap", 540, "Missing parts: 3 × Refined Alloy Plate, 4 × Strap Webbing, 8 × Any tier-one nanites, 2 × Wound Copper Coil, 2 × Any capacitor, 2 × Damaged Servo.")
add("button", "label", "line", 200, "Remove barrel mod")
add("button", "label", "line", 200, "Back to the bench")
add("button", "label", "line", 200, "Overhaul weapon")
for s in D["statLabels"]:
    add("stat", "body", "line", 150, s["label"])
# the Lattice Jack
for d in D["destinations"]:
    add("node-name", "title", "line", 560, d["name"].upper())
    add("node-desc", "body", "line", 560, d["description"])
add("grid", "body", "line", 640, "Link established. Your position in Athen Hill is unchanged.")
add("grid", "body", "line", 640, "Select a destination to establish a link.")

page = ["<!doctype html><html><head><meta charset='utf-8'><link rel='stylesheet' href='../../../design/tokens.css'>",
        "<style>body{margin:0;background:#000;color:#fff} .t{display:block;margin:2px 0}",
        ".caps{font-family:var(--af-font-caps)} .text{font-family:var(--af-font-text)} .num{font-family:var(--af-font-num)}",
        ".line{white-space:nowrap;display:inline-block} .wrap{white-space:normal}</style></head><body>"]
for larger in (False, True):
    page.append(f"<div class='{'af-larger-text' if larger else ''}' data-larger='{int(larger)}'>")
    for i, t in enumerate(tests):
        fam, wt, px = STEPS[t["step"]]
        var = f"var(--af-type-{t['step']}-size)"
        style = f"font-size:{var};font-weight:{wt};"
        if t["mode"] == "wrap":
            style += f"width:{t['room']}px;"
        page.append(f"<div><span class='t {fam} {t['mode']}' data-i='{i}' style='{style}'>{html.escape(t['text'])}</span></div>")
    page.append("</div>")
page.append("""<pre id='out'></pre><script>
document.fonts.ready.then(()=>{const res=[];document.querySelectorAll('[data-larger]').forEach(g=>{const L=+g.dataset.larger;
g.querySelectorAll('.t').forEach(e=>{const r=e.getBoundingClientRect();const fs=parseFloat(getComputedStyle(e).fontSize);
res.push({i:+e.dataset.i,larger:L,w:Math.round(r.width*10)/10,h:Math.round(r.height*10)/10,lines:Math.round(r.height/(fs*1.2)),fs:fs});});});
document.getElementById('out').textContent=JSON.stringify(res);});</script></body></html>""")
os.makedirs(WORK, exist_ok=True)
page_path = os.path.join(WORK, "measure.html")
open(page_path, "w", encoding="utf-8").write("\n".join(page))
dom = subprocess.run([os.path.join(HERE, "dumpdom.sh"), page_path], capture_output=True, text=True).stdout
m = re.search(r"<pre id=\"out\">(.*?)</pre>", dom, re.S)
res = json.loads(html.unescape(m.group(1))) if m else []
out = []
for r in res:
    t = tests[r["i"]]
    out.append(t | r)
json.dump(out, open(os.path.join(WORK, "measure.json"), "w"), indent=1, ensure_ascii=False)
print("measured", len(out))
# report: worst per group
from collections import defaultdict
worst = defaultdict(lambda: [None, None])
for r in out:
    key = r["group"]
    idx = r["larger"]
    score = r["w"] - r["room"] if r["mode"] == "line" else r["lines"]
    cur = worst[key][idx]
    if cur is None or score > cur[0]:
        worst[key][idx] = (score, r)
for g, pair in worst.items():
    for idx, v in enumerate(pair):
        if v:
            s, r = v
            tag = "over by %.0f px" % s if r["mode"] == "line" else f"{s} lines"
            print(f"{g:18} {'L' if idx else ' '} {r['step']:7} room {r['room']:4} -> {tag:16} w={r['w']} | {r['text'][:90]}")
