#!/usr/bin/env python3
import subprocess, os
B = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards"
V = B + "/verify-1-sameness"
boards = {
    "apps-journal2": "apps/html/journal-2-pinned-focus.html",
    "apps-map1": "apps/html/map-1-berms-tracked.html",
    "conv-c12": "conversation/html/c12-close-focus-dusk.html",
    "conv-c09": "conversation/html/c09-larger-day.html",
    "trade-mira": "trade/counter-mira-buy.html",
    "trade-locker": "trade/locker-main.html",
    "trade-larger": "trade/counter-mira-larger-text.html",
    "bench-r1": "benches/r1-recipe-ready.html",
    "bench-a2": "benches/a2-bench-step.html",
    "bench-a9": "benches/a9-bench-larger-text.html",
    "sys-01": "system/html/01-pause.html",
    "sys-13": "system/html/13-settings-controls-keys.html",
    "sys-04": "system/html/04-pause-larger.html",
}
for k, v in boards.items():
    subprocess.run(["python3", V + "/measure.py", B + "/" + v, V + "/m-" + k + ".html"], check=True)
