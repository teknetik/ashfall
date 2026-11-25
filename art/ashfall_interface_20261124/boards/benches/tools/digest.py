#!/usr/bin/env python3
"""Print a digest of bench_data.json: job stages and steps with lines, faults, authored action lines, mods."""
import json, sys
d = json.load(open(sys.argv[1]))
what = sys.argv[2] if len(sys.argv) > 2 else "all"
if what in ("all", "jobs"):
    for k, j in d["jobs"].items():
        if len(sys.argv) > 3 and k != sys.argv[3]:
            continue
        print("==", k, j["file"])
        for st in j["stages"]:
            print(f" STAGE {st['id']} '{st['label']}' L{st['line']}")
            for s in st["steps"]:
                fl = [f"{f['kind']}@L{f['line']}" for a in s["actions"] for f in a["faults"]]
                al = [f"[{a['key']}:{a['verb']}{'/'+a['tool'] if a['tool'] else ''}{' line='+repr(a['line'])+'@L'+str(a['lineAt']) if a['line'] else ''}]" for a in s["actions"]]
                print(f"   {s['id']} '{s['label']}' L{s['line']} opt={s['optional']} rec={s['recovery']} {' '.join(al)} faults={fl}")
if what in ("all", "mods"):
    for mo in d["craft"]["modifiers"]:
        print(mo["line"], mo.get("id"), mo.get("itemId"), mo.get("slot"), mo.get("weaponIds"), mo.get("effects"), mo.get("qualityScale"), mo.get("requiredTools"))
    print(d["craft"]["slotLabels"])
if what == "tutor":
    for t in d["tutor"]["lines"]:
        if len(sys.argv) > 3 and sys.argv[3] not in (t.get("step") or "") + (t.get("kind") or ""):
            continue
        print(t["line"], t["kind"], t.get("step"), t.get("key"), "|", t["text"])
