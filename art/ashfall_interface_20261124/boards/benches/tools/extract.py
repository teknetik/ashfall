#!/usr/bin/env python3
"""Read-only: pull the recipes, items, labels and stations the bench boards quote, with their file:line, into data.json.

Usage: python3 -I extract.py OUT.json
Reads the Unity YAML assets as text (no Unity). Line numbers are 1-based, as an editor shows them.
"""
import json, sys, yaml

ROOT = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill"
CRAFT = ROOT + "/Data/Crafting/WardCrafting.asset"
CITY = ROOT + "/Data/CityCatalog.asset"


def load(path):
    text = open(path, encoding="utf-8").read()
    lines = text.split("\n")
    # drop the %YAML / %TAG / --- !u! header lines but keep line numbering by blanking them
    body = []
    for l in lines:
        if l.startswith("%") or l.startswith("--- !u!"):
            body.append("")
        else:
            body.append(l)
    node = yaml.compose("\n".join(body))
    return node


def mapping(node):
    return {k.value: v for k, v in node.value} if node.id == "mapping" else {}


def scalar(node):
    if node is None:
        return None
    if node.id == "scalar":
        return node.value
    if node.id == "sequence":
        return [scalar(x) if x.id == "scalar" else plain(x) for x in node.value]
    return plain(node)


def plain(node):
    if node.id == "mapping":
        return {k.value: scalar(v) for k, v in node.value}
    if node.id == "sequence":
        return [scalar(x) for x in node.value]
    return node.value


def line(node):
    return node.start_mark.line + 1


def main(out):
    root = mapping(mapping(load(CRAFT))["MonoBehaviour"])
    recipes = []
    for r in root["recipes"].value:
        m = mapping(r)
        rec = {k: scalar(v) for k, v in m.items()}
        rec["_line"] = line(r)
        rec["_lines"] = {k: line(v) for k, v in m.items()}
        rec["_input_lines"] = [line(x) for x in m["inputs"].value] if "inputs" in m else []
        recipes.append(rec)
    stations = [dict(plain(s), _line=line(s)) for s in root["stations"].value]
    def labels(key):
        if key not in root:
            return []
        node = root[key]
        out = []
        for e in node.value:
            d = plain(e)
            d["_line"] = line(e)
            out.append(d)
        return out
    city = mapping(mapping(load(CITY))["MonoBehaviour"])
    items = []
    for it in city["items"].value:
        m = mapping(it)
        d = {k: scalar(v) for k, v in m.items()}
        d["_line"] = line(it)
        d["_lines"] = {k: line(v) for k, v in m.items()}
        items.append(d)
    dests = [dict(plain(d), _line=line(d)) for d in city["destinations"].value]
    data = {
        "recipes": recipes, "stations": stations, "items": items, "destinations": dests,
        "groupLabels": labels("groupLabels"), "tagLabels": labels("tagLabels"), "slotLabels": labels("slotLabels"),
        "statLabels": labels("statLabels"),
        "transitionSeconds": [city["transitionSeconds"].value, line(city["transitionSeconds"])],
    }
    json.dump(data, open(out, "w"), indent=1)
    print("recipes", len(recipes), "items", len(items))


if __name__ == "__main__":
    main(sys.argv[1])
