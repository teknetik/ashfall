import json, sys
d = json.load(open('/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/review-benches/probe.json'))
board = sys.argv[1]
for q in sys.argv[2:]:
    for r in d[board]:
        if q.lower() in r['t'].lower():
            print(f"{q!r}: {r['t'][:60]!r} fs{r['fs']} {r['c']} op{r['op']} box {r['x']} {r['y']} {r['w']} {r['h']} ls={r['ls']}")
