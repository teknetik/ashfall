#!/usr/bin/env python3
"""For one family: collect the text nodes of every board HTML, drop board furniture and pure numbers, and list each
string that is in neither the family's SPEC.md nor the game's code and data (case-insensitive substring), plus strings
found in code but not in the SPEC. Read-only."""
import os, re, sys, html, glob
from html.parser import HTMLParser

ROOT = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface"
A = ROOT + "/unity/AthenHill/Assets/AthenHill"
BOARDS = ROOT + "/art/ashfall_interface_20261124/boards"
fam = sys.argv[1]
files = sys.argv[2:] or None

SKIP_CLASSES = {"board-note", "strip-label", "red-t", "board-tag", "annot", "proposal", "guide", "tag-board",
                "bt", "board-label", "note-board", "furn", "furniture", "legend-board", "rects"}

class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.stack = []; s.out = []
    def handle_starttag(s, tag, attrs):
        a = dict(attrs); cls = set((a.get("class") or "").split())
        skip = bool(cls & SKIP_CLASSES) or tag in ("script", "style", "pre", "title") or (a.get("id") in ("rects",))
        if tag in ("br", "img", "meta", "link", "input", "path", "rect", "circle", "line", "polyline", "polygon", "use", "stop"):
            return
        s.stack.append(skip)
    def handle_endtag(s, tag):
        if tag in ("br", "img", "meta", "link", "input", "path", "rect", "circle", "line", "polyline", "polygon", "use", "stop"):
            return
        if s.stack: s.stack.pop()
    def handle_data(s, d):
        if any(s.stack): return
        d = " ".join(d.split())
        if d: s.out.append(d)

def corpus():
    parts = []
    for base in (A + "/Scripts", A + "/Data", A + "/UI", A + "/Resources", A + "/Audio", A + "/Prefabs", ROOT + "/unity/AthenHill/Assets/AthenHill/Scenes"):
        for dp, dn, fn in os.walk(base):
            for f in fn:
                if f.endswith((".cs", ".asset", ".uxml", ".uss", ".json", ".txt", ".html", ".md", ".prefab")):
                    p = os.path.join(dp, f)
                    try:
                        if os.path.getsize(p) > 8_000_000: continue
                        parts.append(open(p, encoding="utf-8", errors="replace").read())
                    except Exception: pass
    return "\n".join(parts).lower()

code = corpus()
spec = open(f"{BOARDS}/{fam}/SPEC.md", encoding="utf-8").read().lower()
if not files:
    files = sorted(glob.glob(f"{BOARDS}/{fam}/*.html") + glob.glob(f"{BOARDS}/{fam}/html/*.html"))
seen = {}
for f in files:
    p = P(); p.feed(open(f, encoding="utf-8", errors="replace").read())
    for t in p.out:
        t = html.unescape(t).strip()
        if re.fullmatch(r"[\d\s.,:/×x%+\-–°·()cr kgsmMN]*", t): continue
        if len(t) < 2: continue
        seen.setdefault(t, set()).add(os.path.basename(f))

def norm(t):
    return t.lower().replace("’", "'").replace("’", "'")

missing, notspec = [], []
for t, fs in sorted(seen.items()):
    n = norm(t)
    # try the whole string, then the longest alphabetic run
    in_code = n in code
    in_spec = n in spec
    if not in_code:
        runs = [r for r in re.split(r"[\d·:/×()+\-–%]+", n) if len(r.strip()) >= 4]
        core = max(runs, key=len).strip() if runs else n
        in_code = core in code
    if not in_code and not in_spec:
        missing.append((t, sorted(fs)))
    elif not in_spec:
        notspec.append((t, sorted(fs)))
print(f"{fam}: {len(seen)} distinct strings; {len(missing)} in neither SPEC nor code; {len(notspec)} in code but not SPEC")
print("--- in neither")
for t, fs in missing:
    print(f"  {t!r:70.70}  {', '.join(fs)[:110]}")
print("--- in code, not in SPEC (first 60)")
for t, fs in notspec[:60]:
    print(f"  {t!r:70.70}  {', '.join(fs)[:110]}")
