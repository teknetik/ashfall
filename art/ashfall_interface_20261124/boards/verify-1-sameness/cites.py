#!/usr/bin/env python3
"""Pick citations (File.ext:line) from each family's SPEC.md, prefer ones whose SPEC line also quotes a string,
and print the cited code lines so they can be judged. Read-only."""
import os, re, sys, random

ROOT = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface"
A = ROOT + "/unity/AthenHill/Assets/AthenHill"
BOARDS = ROOT + "/art/ashfall_interface_20261124/boards"
SEARCH = [A, ROOT + "/unity/tools", ROOT + "/unity/AthenHill/Assets"]

index = {}
for base in SEARCH:
    for dp, dn, fn in os.walk(base):
        if "/Library" in dp:
            continue
        for f in fn:
            if f.endswith(".meta"):
                continue
            index.setdefault(f, []).append(os.path.join(dp, f))

pat = re.compile(r"`?([A-Za-z_][\w./-]*\.(?:cs|uss|uxml|asset|py|json|prefab|tss))`?\s*:(\d+)(?:\s*[-–]\s*(\d+))?")
quote = re.compile(r"[\"“]([^\"”]{3,80})[\"”]")

fam = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 8
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 7
lines = open(f"{BOARDS}/{fam}/SPEC.md", encoding="utf-8").read().splitlines()
cands = []
for i, l in enumerate(lines):
    for m in pat.finditer(l):
        q = quote.findall(l) + [b for b in re.findall(r"`([^`]{3,80})`", l)
                                  if " " in b and not re.search(r"\.(cs|uss|uxml|asset|py|md|png|json)\b", b)]
        cands.append((i + 1, m.group(1), int(m.group(2)), int(m.group(3) or m.group(2)), q, l))
quoted = [c for c in cands if c[4]]
random.seed(seed)
pick = random.sample(quoted, min(n, len(quoted)))
print(f"{fam}: {len(cands)} citations, {len(quoted)} with a quote; picked {len(pick)}")
for (ln, f, a, b, q, l) in sorted(pick):
    name = os.path.basename(f)
    paths = index.get(name, [])
    if "/" in f:
        paths = [p for p in paths if p.endswith(f.split("A/")[-1])] or paths
    print("=" * 100)
    print(f"SPEC:{ln}  cites {f}:{a}-{b}  quotes {q}")
    print("  SPEC text: " + l.strip()[:400])
    if not paths:
        print("  !! file not found")
        continue
    p = paths[0]
    try:
        code = open(p, encoding="utf-8", errors="replace").read().splitlines()
    except Exception as e:
        print("  !! " + str(e)); continue
    lo, hi = max(1, a - 1), min(len(code), max(b, a) + 1)
    for k in range(lo, hi + 1):
        print(f"  {k:5d}| {code[k-1][:220]}")
    for qq in q:
        hits = [k + 1 for k, c in enumerate(code) if qq[:40] in c]
        print(f"  quote '{qq[:40]}' found at lines {hits[:6]} in {os.path.relpath(p, ROOT)}" + (f" (+{len(paths)-1} other files named so)" if len(paths) > 1 else ""))
