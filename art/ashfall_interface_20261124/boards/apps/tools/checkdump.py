"""Reads the check pages' problem lists (boards.js, window.AF_CHECK) without looking at pixels: headless Chromium
--dump-dom behind the same lock shoot.sh uses (one browser render at a time). Writes png/check/report.txt.
Usage: python3 -I checkdump.py [name ...]"""
import html, re, subprocess, sys

A = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/apps"
STATE = "/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124"
want = set(sys.argv[1:])
out = []
for line in open(A + "/html/boards.txt"):
    n, w, h = line.split()
    if want and n not in want:
        continue
    cmd = ["flock", STATE + "/render.lock", "chromium", "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
           "--user-data-dir=" + STATE + "/chromium-boards", "--window-size=%s,%s" % (w, h), "--virtual-time-budget=4000", "--dump-dom",
           "file://%s/html/check/%s.html" % (A, n)]
    dom = subprocess.run(cmd, capture_output=True, text=True).stdout
    m = re.search(r'<div class="af-report">(.*?)</div>', dom, re.S)
    rep = html.unescape(m.group(1)) if m else "(no report)"
    out.append("== %s\n%s\n" % (n, rep.strip()))
open(A + "/png/check/report.txt", "w").write("\n".join(out))
print("\n".join(out))
