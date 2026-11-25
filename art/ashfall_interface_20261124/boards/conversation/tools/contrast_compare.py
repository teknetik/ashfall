"""Compare two contrast_check.py results (round 2 kept in work/contrast-round2.json, round 3 in check/contrast.json):
lines whose numbers moved, lines new in round 3, and the weakest line by kind. Read-only; prints only.
Usage: python3 -I contrast_compare.py"""
import json
from pathlib import Path

AREA = Path(__file__).resolve().parent.parent
old = json.loads((AREA / "work" / "contrast-round2.json").read_text(encoding="utf-8"))
new = json.loads((AREA / "check" / "contrast.json").read_text(encoding="utf-8"))
key = lambda r: (r["board"], r["text"], tuple(r["rect"]))
o = {key(r): r for r in old}
n = {key(r): r for r in new}
print("lines: round 2", len(old), "round 3", len(new))
moved = 0
for k, r in n.items():
    if k in o:
        a, b = o[k], r
        if abs(a["ratio_brightest"] - b["ratio_brightest"]) > 0.005 or abs(a["game_ratio_brightest"] - b["game_ratio_brightest"]) > 0.005:
            moved += 1
            print("moved", k[0], k[1][:40], a["ratio_brightest"], "->", b["ratio_brightest"], "| game", a["game_ratio_brightest"], "->", b["game_ratio_brightest"])
print("lines with a changed number:", moved)
# same text on the same board but at a new rectangle (moved by a layout change)
for k, r in n.items():
    if k not in o:
        print("new or moved rect", k[0], repr(k[1][:44]), r["rect"], "board", r["ratio_brightest"], "game", r["game_ratio_brightest"], "p95", r["ratio_p95"])
for k in o:
    if k not in n:
        print("gone", k[0], repr(k[1][:44]), list(k[2]))


def kind(r):
    t, s = r["text"], r["size"]
    if t in ("Tab", "Enter", "Esc"):
        return "KeyCap glyph"
    if t in ("Select", "Confirm", "Close"):
        return "hint word"
    if t.isupper() and s in ("14px", "18px") and not r["board"].startswith("b"):
        return "tag caption" if t not in ("//",) else "separator"
    if r["board"].startswith("b"):
        return "bark"
    return "other"


best = {}
for r in new:
    k = kind(r)
    if k not in best or r["ratio_brightest"] < best[k]["ratio_brightest"]:
        best[k] = r
for k, r in sorted(best.items()):
    g = min(x["game_ratio_brightest"] for x in new if kind(x) == k)
    print(f"weakest {k:13}: board {r['ratio_brightest']:5.2f} ({r['board']} {r['text'][:30]!r}); game estimate min {g:5.2f}")
print("overall min: board brightest", min(x["ratio_brightest"] for x in new), "p95", min(x["ratio_p95"] for x in new),
      "game brightest", min(x["game_ratio_brightest"] for x in new), "game p95", min(x["game_ratio_p95"] for x in new))
