"""Print chosen nodes from data/dialogue.json (read-only helper). Usage: show_nodes.py npc_id[/node] ..."""
import json
import sys
from pathlib import Path

data = json.loads((Path(__file__).resolve().parent.parent / "data" / "dialogue.json").read_text(encoding="utf-8"))
for arg in sys.argv[1:]:
    npc_id, _, node_id = arg.partition("/")
    for r in data["npcs"]:
        if r["id"] != npc_id:
            continue
        print(f"== {r['displayName']} ({r['role']}) {r['file']}  displayName l{r['displayName_line']} role l{r['role_line']}")
        print(f"   entries: {r['entries']}")
        print(f"   shop: {r['shop'].get('title')!r} / {r['shop'].get('subtitle')!r}")
        for n in r["nodes"]:
            if node_id and n["id"] != node_id:
                continue
            print(f"-- {n['id']} l{n['line']} (text l{n['text_line']}) title={n['title']!r} voiced={n['voiced']} len={len(n['text'] or '')}")
            print(f"   {n['text']}")
            for c in n["choices"]:
                print(f"   > l{c.get('label_line')} {c['label']!r} next={c['next']!r} action={c['action']!r} requires={c['requires']!r} setFlag={c['setFlag']!r}")
