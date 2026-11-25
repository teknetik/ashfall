"""Print the ocular part of the capture manifest for chosen frames: state, group opacities, plates, enemy bars."""
import json
import sys

M = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/final/hud/captures/manifest.json"
m = json.load(open(M))
keys = sys.argv[1:] or list(m)
for k in keys:
    e = m.get(k)
    if not e:
        print(k, "missing")
        continue
    hud = e.get("hud") or {}
    oc = hud.get("ocular") or {}
    print("==", k, "state", oc.get("state"), "mode", hud.get("interfaceMode"))
    print("   groups", json.dumps(oc.get("groups"), sort_keys=True))
    for f in ("plates", "enemyBars", "weaponArtDrawn", "focus", "returns"):
        if f in oc:
            print("  ", f, json.dumps(oc.get(f))[:400])
    print("   other keys", sorted(k2 for k2 in oc if k2 not in ("groups",)))
