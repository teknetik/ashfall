#!/usr/bin/env python3
"""List image files (png/jpg) larger than a size under the given roots, grouped by folder, optionally filtered by a
regular expression on the path. Read-only. Usage: find_frames.py MINKB REGEX ROOT [ROOT...]"""
import os, re, sys
from collections import Counter

minkb = int(sys.argv[1]); rx = re.compile(sys.argv[2], re.I); roots = sys.argv[3:]
hits = []
for root in roots:
    for d, _, files in os.walk(root):
        if "/Library/" in d or "/node_modules" in d:
            continue
        for f in files:
            if not f.lower().endswith((".png", ".jpg", ".jpeg")):
                continue
            p = os.path.join(d, f)
            try:
                s = os.path.getsize(p)
            except OSError:
                continue
            if s >= minkb * 1024 and rx.search(p):
                hits.append(p)
c = Counter(os.path.dirname(p) for p in hits)
for d, n in sorted(c.items(), key=lambda x: -x[1])[:80]:
    print(n, d)
if len(sys.argv) > 1 and os.environ.get("LIST"):
    for p in hits[:200]:
        print(p)
