"""Try questions against the archive port and print the first hits (finding a real no-match question)."""
import sys
sys.path.insert(0, "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/apps/tools")
import slate_port as s
for q in sys.argv[1:]:
    h = s.search(q, 5)
    print(repr(q), s.tokens(q), [(x["title"], x["score"]) for x in h][:3])
