"""Read every NpcDefinition and bark asset and print the facts the conversation boards need.

Read-only. Output: dialogue.json beside this script's folder (data only), and a summary on stdout:
- every node: npc, id, title, text length, choices (label, action, requires), with the asset line of the text
- the longest node text, the longest choice label, the node with the most choices (raw and after a plausible filter)
- bark lines: speaker, text, line number; the longest
"""
import json
import re
import sys
from pathlib import Path

import yaml

A = Path("/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill")
OUT = Path(__file__).resolve().parent.parent / "data"
OUT.mkdir(exist_ok=True)


def load(path):
    raw = path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    body = "\n".join(l for l in lines if not l.startswith("%") and not l.startswith("--- !u!"))
    doc = yaml.safe_load(body)
    return doc["MonoBehaviour"], lines


def line_of(lines, needle, start=0):
    """1-based line of the first line at or after start containing needle (a key: value line)."""
    for i in range(start, len(lines)):
        if needle in lines[i]:
            return i + 1
    return None


def node_lines(lines):
    """Map node id -> 1-based line of its '- id:' entry under nodes:, and text line."""
    out = {}
    in_nodes = False
    for i, l in enumerate(lines):
        if l.startswith("  nodes:"):
            in_nodes = True
            continue
        if in_nodes and re.match(r"^  [a-zA-Z]", l):
            in_nodes = False
        if in_nodes:
            m = re.match(r"^  - id: ['\"]?([^'\"]+)['\"]?\s*$", l)
            if m:
                nid = m.group(1)
                text_line = None
                for j in range(i + 1, min(i + 40, len(lines))):
                    if lines[j].startswith("    text:"):
                        text_line = j + 1
                        break
                out[nid] = {"line": i + 1, "text_line": text_line}
    return out


def choice_lines(lines, node_line):
    """Lines of each '    - id:' choice entry and its label after the node line."""
    res = []
    for j in range(node_line, len(lines)):
        l = lines[j]
        if j > node_line and l.startswith("  - id:"):
            break
        if l.startswith("    - id:"):
            lab = None
            for k in range(j + 1, min(j + 8, len(lines))):
                if lines[k].startswith("      label:"):
                    lab = k + 1
                    break
            res.append({"line": j + 1, "label_line": lab})
    return res


npcs = []
for path in sorted((A / "Data").glob("npc_*.asset")):
    mb, lines = load(path)
    nl = node_lines(lines)
    rec = {
        "file": str(path.relative_to(A)),
        "id": mb.get("id"),
        "displayName": mb.get("displayName"),
        "displayName_line": line_of(lines, "  displayName:"),
        "role": mb.get("role"),
        "role_line": line_of(lines, "  role:"),
        "entries": mb.get("entries") or [],
        "shop": (mb.get("shop") or {}),
        "nodes": [],
    }
    for n in mb.get("nodes") or []:
        loc = nl.get(n.get("id"), {})
        cl = choice_lines(lines, loc.get("line", 1)) if loc else []
        choices = []
        for idx, c in enumerate(n.get("choices") or []):
            c2 = {k: c.get(k) for k in ("id", "label", "next", "action", "requires", "setFlag")}
            if idx < len(cl):
                c2["line"] = cl[idx]["line"]
                c2["label_line"] = cl[idx]["label_line"]
            choices.append(c2)
        rec["nodes"].append({
            "id": n.get("id"),
            "title": n.get("title"),
            "text": n.get("text"),
            "voiced": bool(n.get("voice") and n["voice"].get("fileID")),
            "line": loc.get("line"),
            "text_line": loc.get("text_line"),
            "choices": choices,
        })
    npcs.append(rec)

barks = []
for path in sorted((A / "Data" / "Barks").glob("*.asset")):
    mb, lines = load(path)
    for key in ("speakerName", "displayName"):
        pass
    for ln in mb.get("lines") or []:
        t = ln.get("text") or ""
        barks.append({
            "file": str(path.relative_to(A)),
            "asset": path.stem,
            "id": ln.get("id"),
            "trigger": ln.get("trigger"),
            "text": t,
            "voiced": bool(ln.get("voice") and ln["voice"].get("fileID")),
            "line": line_of(lines, "id: " + str(ln.get("id"))) if ln.get("id") else None,
        })

(OUT / "dialogue.json").write_text(json.dumps({"npcs": npcs, "barks": barks}, indent=1, ensure_ascii=False), encoding="utf-8")

# ---- summary
print("NPCs:")
for r in npcs:
    print(f"  {r['id']:18} {r['displayName']!s:10} role={r['role']!r} (l{r['role_line']}) nodes={len(r['nodes'])} shop.title={r['shop'].get('title')!r}")

allnodes = [(r, n) for r in npcs for n in r["nodes"]]
print("\nLongest node texts:")
for r, n in sorted(allnodes, key=lambda x: -len(x[1]["text"] or ""))[:8]:
    print(f"  {len(n['text'] or ''):4} {r['displayName']}/{n['id']} l{n['text_line']} title={n['title']!r}")

print("\nMost choices (raw):")
for r, n in sorted(allnodes, key=lambda x: -len(x[1]["choices"]))[:12]:
    print(f"  {len(n['choices'])} {r['displayName']}/{n['id']} l{n['line']}: " + " | ".join(f"{c['label']} [{c['action'] or '-'}; req={c['requires'] or '-'}]" for c in n["choices"]))

print("\nLongest choice labels:")
allc = [(r, n, c) for r, n in allnodes for c in n["choices"]]
for r, n, c in sorted(allc, key=lambda x: -len(x[2]["label"] or ""))[:10]:
    print(f"  {len(c['label'] or ''):3} {r['displayName']}/{n['id']}/{c['id']} l{c.get('label_line')}: {c['label']}")

print("\nLongest titles and roles:")
for r, n in sorted(allnodes, key=lambda x: -len(x[1]["title"] or ""))[:6]:
    print(f"  {len(n['title'] or ''):3} {r['displayName']}/{n['id']}: {n['title']}")
for r in sorted(npcs, key=lambda x: -len(x["role"] or ""))[:6]:
    print(f"  role {len(r['role'] or ''):3} {r['displayName']}: {r['role']}")

print("\nActions in use:")
acts = {}
for r, n, c in allc:
    acts.setdefault(c["action"] or "", []).append(f"{r['displayName']}/{n['id']}/{c['id']}")
for k, v in acts.items():
    print(f"  {k!r}: {len(v)}  e.g. {v[:4]}")

print("\nBarks:", len(barks))
for b in sorted(barks, key=lambda x: -len(x["text"]))[:6]:
    print(f"  {len(b['text']):3} {b['asset']}/{b['id']} l{b['line']} voiced={b['voiced']}: {b['text']}")
