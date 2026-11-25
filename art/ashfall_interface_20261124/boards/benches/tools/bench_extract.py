#!/usr/bin/env python3
"""Read-only: bench jobs (stages, steps, faults), tutor tables and weapon mods with file:line, into bench_data.json.

Usage: python3 -I bench_extract.py OUT.json
Line numbers are 1-based. Paths in the output are relative to the repository root.
"""
import json, sys, yaml

REPO = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface"
A = "unity/AthenHill/Assets/AthenHill"
JOBS = {
    "grip": A + "/Data/Assembly/assembly_grip_stabilised_pistol.asset",
    "vest": A + "/Data/Assembly/assembly_field_vest.asset",
    "vest_service": A + "/Data/Assembly/assembly_field_vest_service.asset",
    "coil": A + "/Data/Assembly/assembly_wound_coil.asset",
}
TUTOR = A + "/Audio/ElevenLabs/Bench/Tutor/BenchTutorLines.asset"
CRAFT = A + "/Data/Crafting/WardCrafting.asset"


def load(rel):
    lines = open(REPO + "/" + rel, encoding="utf-8").read().split("\n")
    body = ["" if (l.startswith("%") or l.startswith("--- !u!")) else l for l in lines]
    return yaml.compose("\n".join(body))


def m(node):
    return {k.value: v for k, v in node.value} if node is not None and node.id == "mapping" else {}


def sc(node):
    if node is None:
        return None
    if node.id == "scalar":
        return node.value
    if node.id == "sequence":
        return [sc(x) for x in node.value]
    return {k.value: sc(v) for k, v in node.value}


def ln(node):
    return node.start_mark.line + 1


def job(rel):
    data = m(m(m(load(rel))["MonoBehaviour"])["data"])
    out = {"file": rel, "id": sc(data["id"]), "craftRecipeId": sc(data.get("craftRecipeId")), "stages": []}
    for st in data["stages"].value:
        sm = m(st)
        stage = {"id": sc(sm["id"]), "label": sc(sm["label"]), "line": ln(sm["label"]), "steps": []}
        for step in sm["steps"].value:
            pm = m(step)
            s = {"id": sc(pm["id"]), "label": sc(pm["label"]), "line": ln(pm["label"]),
                 "optional": sc(pm.get("optional")), "recovery": sc(pm.get("recovery")), "actions": []}
            for a in pm["actions"].value:
                am = m(a)
                act = {"key": sc(am.get("key")), "verb": sc(am.get("verb")), "tool": sc(am.get("tool")),
                       "line": sc(am.get("line")), "lineAt": ln(am["line"]) if "line" in am else None,
                       "count": sc(am.get("count")), "mode": sc(am.get("mode")), "faults": []}
                if "faults" in am and am["faults"].id == "sequence":
                    for f in am["faults"].value:
                        fm = m(f)
                        act["faults"].append({"kind": sc(fm.get("kind")), "line": ln(fm["kind"]) if "kind" in fm else None,
                                              **{k: sc(v) for k, v in fm.items() if k != "kind"}})
                s["actions"].append(act)
            stage["steps"].append(s)
        out["stages"].append(stage)
    return out


def table(node):
    rows = []
    if node is None or node.id != "sequence":
        return rows
    for e in node.value:
        em = m(e)
        rows.append({"key": sc(em.get("key")), "value": sc(em.get("value")), "line": ln(e)})
    return rows


def tutor():
    root = m(m(load(TUTOR))["MonoBehaviour"])
    lines = []
    for e in root["lines"].value:
        em = m(e)
        lines.append({k: sc(v) for k, v in em.items() if k != "clip"} | {"line": ln(em["text"])})
    return {"file": TUTOR, "lines": lines, **{k: table(root.get(k)) for k in ("actions", "names", "tools", "shots", "prefix", "refused")}}


def craft():
    root = m(m(load(CRAFT))["MonoBehaviour"])
    mods = []
    for e in root["modifiers"].value:
        em = m(e)
        d = {k: sc(v) for k, v in em.items()}
        d["line"] = ln(e)
        mods.append(d)
    weapons = []
    for e in root["weapons"].value:
        em = m(e)
        d = {k: sc(v) for k, v in em.items()}
        d["line"] = ln(e)
        weapons.append(d)
    stats = []
    for e in root["statLabels"].value:
        em = m(e)
        stats.append({k: sc(v) for k, v in em.items()} | {"line": ln(e)})
    slots = [({k: sc(v) for k, v in m(e).items()} | {"line": ln(e)}) for e in root["slotLabels"].value] if "slotLabels" in root else []
    cond = {k: sc(v) for k, v in m(root.get("condition")).items()} if "condition" in root else None
    return {"file": CRAFT, "modifiers": mods, "weapons": weapons, "statLabels": stats, "slotLabels": slots, "condition": cond}


def main(out):
    data = {"jobs": {k: job(v) for k, v in JOBS.items()}, "tutor": tutor(), "craft": craft()}
    json.dump(data, open(out, "w"), indent=1)
    for k, j in data["jobs"].items():
        n = sum(len(s["steps"]) for s in j["stages"])
        print(k, j["id"], "stages", len(j["stages"]), "steps", n)
    print("tutor actions", len(data["tutor"]["actions"]), "lines", len(data["tutor"]["lines"]))
    print("mods", len(data["craft"]["modifiers"]))


if __name__ == "__main__":
    main(sys.argv[1])
