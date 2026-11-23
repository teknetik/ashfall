#!/usr/bin/env python3
"""Opening-hour pacing, phase 1 (23 Nov 2026): serialized data. Plan: docs/plans/opening-hour-pacing.md.

Carl: the pistol upgrade straight after the primer is about 20 minutes of crafting. Keep the crafting system, re-pace the
content into short action / explore / lore / build beats. Nothing in the crafting code is removed; this patch re-orders
and shortens the early orders and adds one errand.

  CityCatalog       new items: Scavenger's Broken Pistol (the depot nest's find), Field Supply Crate (Tamsin's errand);
                    the servo needs no identifying any more (Brann names the part himself).
  WardCrafting      Stabilised Grip: broken pistol + servo + 2 scrap alloy + 2 nanites (was servo, 2 alloy, 5 nanites,
                    learned by showing the servo to Ossa; the bench tray still lays out the two alloy sheets); Salvaged Capacitor Cell: 2 capacitors + 2 scrap alloy (was coil, then
                    core, then cell); Bored Alloy Barrel: 1 refined plate + 2 scrap alloy (was 2 plates and a coil).
  WardFieldOrders   Steady Hands starts with the broken pistol and visits Brann first (reportFirst); new Med Run errand
                    (Tamsin's crate to Ossa, 2 medkits); order: Steady Hands, Med Run, Keep the Charge, Helm, Bore It
                    True, Nothing Off the Shelf, Foreman, then the rest of the kit, Long Arm, Plate Carrier, Mark II.
  npc_brann         the strip-down and servo lines (their October voice takes no longer match, so those nodes are
                    caption-only until re-voiced; old GUIDs in VOICES_CLEARED below).
  npc_tamsin        the errand's pickup and waiting lines.
  npc_ossa          the hand-over line.

Idempotent text patches; every asset is re-parsed with pyyaml at the end (Unity's YAML reader is stricter: no blank lines
between list items, quote any scalar containing ': ').
"""
import pathlib, re, sys

R = pathlib.Path(__file__).resolve().parents[2]
A = R / "unity/AthenHill/Assets/AthenHill"
changed = []
VOICES_CLEARED = {  # npc_brann node -> October voice GUID (restore when re-voiced, or if this pass is rolled back)
    "report_ready": "08709acfaa564f1ebf48af73121be5c0",
    "steady_gather": "e02ee4b42ff14225b38364398bafbb83",
    "bench_how": "ff73ffdd2acf4ffdb7ba97448d29d32f",
}


def q(text):
    return "'" + text.replace("'", "''") + "'"


def load(path):
    return (A / path).read_text()


def save(path, before, after):
    if after != before:
        (A / path).write_text(after)
        changed.append(path)


def replace_once(s, old, new, where):
    if new in s:
        return s
    if old not in s:
        sys.exit(f"{where}: neither the old nor the new text was found:\n  {old[:140]}")
    return s.replace(old, new, 1)


def block(s, start_pattern, where):
    """(start, end) of the list item starting with start_pattern: up to the next item at the same indent or a key at a
    shallower indent."""
    m = re.search(start_pattern, s, re.M)
    if not m:
        sys.exit(f"{where}: {start_pattern} not found")
    indent = len(m.group(0)) - len(m.group(0).lstrip())
    rest = s[m.end():]
    end = re.search(rf"^ {{0,{indent}}}(- |\w)", rest, re.M)
    return m.start(), m.end() + (end.start() if end else len(rest))


def set_field(item, key, value, indent="    "):
    """Replace a scalar field in one list item (adding it at the end when absent)."""
    pat = re.compile(rf"^{indent}{key}:.*(\n{indent}  .*)*$", re.M)
    line = f"{indent}{key}: {value}" if value != "" else f"{indent}{key}: "
    if pat.search(item):
        return pat.sub(lambda _: line, item, count=1)
    return item.rstrip("\n") + "\n" + line + "\n"


def set_block(item, key, lines, indent="    "):
    """Replace a list field (key: followed by '- ' lines at the same indent) with the given YAML lines."""
    pat = re.compile(rf"^{indent}{key}:.*\n((?:{indent}[- ] .*\n|{indent}  .*\n)*)", re.M)
    body = f"{indent}{key}:" + ("\n" + "\n".join(lines) if lines else " []") + "\n"
    if pat.search(item):
        return pat.sub(lambda _: body, item, count=1)
    return item.rstrip("\n") + "\n" + body


def patch_item(s, pattern, fn, where):
    a, b = block(s, pattern, where)
    return s[:a] + fn(s[a:b]) + s[b:]


# ---------------------------------------------------------------- CityCatalog
P = "Data/CityCatalog.asset"
s0 = s = load(P)
NEW_ITEMS = """  - id: scavenger_pistol_broken
    name: Scavenger's Broken Pistol
    description: A dead scavenger's scrap pistol, dragged off by the depot nest. The frame is cracked past saving, but the grip housing and its fittings are good. Brann at Salvage can strip it.
    buyPrice: 0
    sellPrice: 0
    startingQuantity: 0
    tags:
    - quest
    maxStack: 1
    excludeFromTrade: 1
    rarity: 1
    sellOnly: 0
    icon: pistol-icon
    partsPrice: 0
    weightKg: 0.9
  - id: field_supply_crate
    name: Field Supply Crate
    description: Tamsin's sealed crate of medkits for the Warden post at the West Gate.
    buyPrice: 0
    sellPrice: 0
    startingQuantity: 0
    tags:
    - quest
    maxStack: 1
    excludeFromTrade: 1
    rarity: 0
    sellOnly: 0
    icon: medkit-icon
    partsPrice: 0
    weightKg: 3
"""
if "id: scavenger_pistol_broken" not in s:
    a, b = block(s, r"^  - id: droid_servo_damaged$", P)
    s = s[:b] + NEW_ITEMS + s[b:]


def servo(item):
    item = re.sub(r"^    identifyBy: .*\n?", "", item, flags=re.M)
    return set_field(item, "description", "A salvaged worker-droid servo, still fit for a field repair. Brann at Salvage builds pistol grips round them.")


s = patch_item(s, r"^  - id: droid_servo_damaged$", servo, P)
save(P, s0, s)

# ---------------------------------------------------------------- WardCrafting
P = "Data/Crafting/WardCrafting.asset"
s0 = s = load(P)


def inputs(*rows):
    """rows: (kind, id, quantity) or (kind, id, quantity, bench stage) -- see the phase 2 note at grip()."""
    out = []
    for kind, iid, n, *stage in rows:
        out += [f"    - kind: {kind}", f"      id: {iid}", f"      quantity: {n}"]
        if stage:
            out.append(f"      stage: {stage[0]}")
    return out


def unlocks(*rows):
    out = []
    for kind, iid in rows:
        out += [f"    - type: {kind}", f"      id: {iid}"]
    return out


# Phase 2 (23 Nov 2026), the Steady Hands bench job in two visits: the servo, the alloy and the nanites are needed from bench
# stage s2 ("Open the servo"; CraftIngredient.stage). The job opens with the broken pistol alone; the player lays out and
# strips the pistol, and the bench waits at s2 until the rest is in the pack or the locker. Timer crafting still needs all.
def grip(item):
    item = set_block(item, "inputs", inputs(("item", "scavenger_pistol_broken", 1), ("tag", "component:servo", 1, "s2"), ("item", "scrap_alloy", 2, "s2"), ("tag", "nanite:tier1", 2, "s2")))
    item = set_block(item, "unlocks", unlocks(("orderStart", "order_steady_hands")))
    return set_field(item, "lockedHint", "Brann works this out when you bring him the broken pistol.")


def cell(item):
    return set_block(item, "inputs", inputs(("tag", "component:capacitor", 2), ("item", "scrap_alloy", 2)))


def barrel(item):
    return set_block(item, "inputs", inputs(("item", "alloy_plate", 1), ("item", "scrap_alloy", 2)))


s = patch_item(s, r"^  - id: recipe_grip_stabilised_pistol$", grip, P)
s = patch_item(s, r"^  - id: recipe_cell_salvaged_capacitor$", cell, P)
s = patch_item(s, r"^  - id: recipe_barrel_bored_alloy$", barrel, P)
save(P, s0, s)

# ---------------------------------------------------------------- WardFieldOrders
P = "Data/Crafting/WardFieldOrders.asset"
s0 = s = load(P)


def steady(item):
    item = set_field(item, "brief", q("Brann strips the scavenger's broken pistol for its grip housing. Bring him a worker-droid servo from the machine depot and build the {item} at his bench."))
    item = set_field(item, "reportBrief", q("Take the scavenger's broken pistol to Brann at Salvage, on the north avenue inside the walls."))
    item = set_field(item, "identifyBrief", "")
    item = set_field(item, "identifyGuidance", "")
    item = set_field(item, "startLine", "")  # the primer's last line sends the player to Brann (OpeningPacingPass20261123 --steps primer)
    item = set_field(item, "reportFirst", "1")
    item = set_block(item, "startItems", ["    - itemId: scavenger_pistol_broken", "      quantity: 1"])
    return set_field(item, "startItemsNotice", q("From the depot wreckage: Scavenger's Broken Pistol."))


def keep_charge(item):
    item = set_field(item, "brief", q("Scrap drones carry micro capacitors. Bring two, with two measures of scrap alloy, then fabricate and fit the {item}."))
    return set_field(item, "startLine", q("That pistol runs dry after a dozen shots. I've sent a cell schematic to Brann's bench. Scrap drones carry micro capacitors; bring two and fit a bigger cell."))


def bore_true(item):
    item = set_field(item, "brief", q("Press scrap alloy into a refined plate at the bench, then fabricate and fit the {item}."))
    return set_field(item, "startLine", q("You know how to press plate now. A bored barrel throws a cleaner bolt: one refined plate and some scrap alloy at Brann's bench."))


s = patch_item(s, r"^  - id: order_steady_hands$", steady, P)
# Keep the Charge text: phase 3 below (the camp gives the capacitors)
s = patch_item(s, r"^  - id: order_bore_true$", bore_true, P)

MED_RUN = f"""  - id: order_med_run
    title: Med Run
    goal: 5
    targetItemId: field_supply_crate
    targetGroup: 0
    requireTestFire: 0
    activateEncounter:
    guidance:
    reportTo: npc_ossa
    reportBrief:
    reportGuidance: ossa
    brief: {q("Carry Tamsin's medkit crate out to Warden Ossa at the West Gate post.")}
    startLine: {q("Steady hands won't stop a clamp. My post is short of medkits; Tamsin at Field Supply has a crate for us. Bring it out and two of them are yours.")}
    completeLine: {q("That'll keep the post patched for a week. Keep those two kits close; a medkit on your hotbar is worth more than a full pack.")}
    urgentStart: 0
    engageLine:
    speaker: Warden Ossa
    pickupFrom: npc_tamsin
    pickupBrief: {q("Collect the medkit crate from Tamsin at Field Supply, in the hall district.")}
    pickupGuidance: npc:npc_tamsin
    deliverQuantity: 1
    rewardCredits: 15
    rewardItems:
    - itemId: medkit
      quantity: 2
    rewardRecipes: []
"""
# (phase 2 moved Med Run to the side errands below; MED_RUN above is kept as the record of its first form)

# Re-order: act 1 interleaves build, lore and action; the deeper kit and weapons follow.
ORDER = ["order_steady_hands"] + (["order_scavenger_camp"] if "id: order_scavenger_camp" in s else []) + ["order_keep_charge", "order_kit_helmet", "order_bore_true",
         "order_nothing_off_the_shelf", "order_depot_foreman", "order_kit_arms", "order_kit_hands", "order_kit_legs",
         "order_long_arm", "order_plate_carrier", "order_mark_two"]
m = re.search(r"^  orders:\n", s, re.M)
items_start = m.end()
items_end = re.search(r"^  \w", s[items_start:], re.M).start() + items_start
chunks = re.split(r"(?m)^(?=  - id: )", s[items_start:items_end])
chunks = [c for c in chunks if c.strip()]
by_id = {re.match(r"  - id: (\S+)", c).group(1): c for c in chunks}
if set(by_id) != set(ORDER):
    sys.exit(f"{P}: orders differ from the expected set: {sorted(set(by_id) ^ set(ORDER))}")
s = s[:items_start] + "".join(by_id[i] if by_id[i].endswith("\n") else by_id[i] + "\n" for i in ORDER) + s[items_end:]
save(P, s0, s)

# ---------------------------------------------------------------- npc_brann
P = "Data/npc_brann.asset"
s0 = s = load(P)


def node_text(node, text):
    def fn(item):
        if f"    text: {q(text)}\n" in item:
            return item  # already this text: keep whatever voice is bound to it now (the re-voice pass)
        item = set_field(item, "text", q(text))
        return re.sub(r"^    voice: \{fileID: 8300000, guid: \w+, type: 3\}$", "    voice: {fileID: 0}", item, count=1, flags=re.M)
    return fn


s = patch_item(s, r"^  - id: report_ready$", node_text("report_ready",
    "Ossa radioed ahead. Let's see it... a scavenger's pistol. Frame's cracked through, no saving that. But the grip "
    "housing's sound, and the fittings. Build them round a worker servo and your own pistol stops kicking like a mule. "
    "I'm out of servos. The worker droids at the old machine depot carry them."), P)
s = patch_item(s, r"^  - id: steady_gather$", node_text("steady_gather",
    "Still no servo? The worker droids at the depot carry them, south along the service road. One servo, two "
    "measures of scrap alloy and a pinch of nanites, and the bench is yours."), P)
s = patch_item(s, r"^  - id: bench_how$", node_text("bench_how",
    "Pick the Stabilised Pistol Grip from the schematics: the broken pistol's housing, one servo, two measures of "
    "scrap alloy and a pinch of tier-one nanites. Build it by hand and fit it to your pistol at the same bench. Short of nanites? I sell them, "
    "and servos too if you've the credits."), P)
save(P, s0, s)

# ---------------------------------------------------------------- npc_tamsin
P = "Data/npc_tamsin.asset"
s0 = s = load(P)
TAMSIN_NODES = f"""  - id: medrun_pickup
    title: Med Run
    text: {q("Ossa's runner? Good. Crate's packed: dressings, sealant, two spare kits she'll pretend she didn't ask for. Mind the weight on the stairs. And come back when you've a pack that needs filling.")}
    voice: {{fileID: 0}}
    choices:
    - id: shop
      label: Show me the stock first.
      next:
      action: shop
      requires:
      setFlag: tamsin_met
    - id: close
      label: I'll get it to her.
      next:
      action: close
      requires:
      setFlag: tamsin_met
  - id: medrun_wait
    title: Med Run
    text: {q("That crate won't walk itself out to the gate. Ossa's waiting.")}
    voice: {{fileID: 0}}
    choices:
    - id: shop
      label: Show me the stock.
      next:
      action: shop
      requires:
      setFlag: tamsin_met
    - id: close
      label: On my way.
      next:
      action: close
      requires:
      setFlag:
"""
if "id: medrun_pickup" not in s:
    s = replace_once(s, "  entries:\n", "  entries:\n  - node: medrun_pickup\n    requires: 'errand:order_med_run:Pickup'\n"
                     "  - node: medrun_wait\n    requires: 'errand:order_med_run:Deliver, carry:field_supply_crate'\n", P)
    s = replace_once(s, "  nodes:\n", "  nodes:\n" + TAMSIN_NODES, P)
save(P, s0, s)

# ---------------------------------------------------------------- npc_ossa
P = "Data/npc_ossa.asset"
s0 = s = load(P)
OSSA_NODE = f"""  - id: medrun_deliver
    title: Med Run
    text: {q("Tamsin's crate. You didn't drop it once, I can tell. Two of those kits are yours; the rest stays at the post for whoever comes back bleeding.")}
    voice: {{fileID: 0}}
    choices:
    - id: close
      label: Glad to help.
      next:
      action: close
      requires:
      setFlag:
"""
if "id: medrun_deliver" not in s:
    s = replace_once(s, "  entries:\n", "  entries:\n  - node: medrun_deliver\n    requires: 'errand:order_med_run:Deliver, carry:field_supply_crate'\n", P)
    s = replace_once(s, "  nodes:\n", "  nodes:\n" + OSSA_NODE, P)
save(P, s0, s)

# ================================================================ phase 2: side errands and talkable residents
# Med Run leaves the main chain and becomes the first side errand (opens after Steady Hands, runs alongside it). Three
# resident errands follow; the residents become talkable (OpeningPacingPass20261123 install adds their NpcAgents).

ERRAND_ITEMS = """  - id: ration_water_can
    name: Ration Water Cans
    description: Two sealed cans of aquifer water from the Wardens' ration taps, for the tally clerk at the Node 07 dock.
    buyPrice: 0
    sellPrice: 0
    startingQuantity: 0
    tags:
    - quest
    maxStack: 2
    excludeFromTrade: 1
    rarity: 0
    sellOnly: 0
    icon: flask-icon
    partsPrice: 0
    weightKg: 2.5
  - id: dock_manifest
    name: Node 07 Manifest Slate
    description: Pell's tally of what came up the Quantum Tube at Node 07 this week, for Mira at Basic General.
    buyPrice: 0
    sellPrice: 0
    startingQuantity: 0
    tags:
    - quest
    maxStack: 1
    excludeFromTrade: 1
    rarity: 0
    sellOnly: 0
    icon: magazine-freight-icon
    partsPrice: 0
    weightKg: 0.3
  - id: karaveen_letter
    name: Karaveen Letter
    description: A folded letter sealed with caravan wax, carried in from the deep desert for Linn on the hill.
    buyPrice: 0
    sellPrice: 0
    startingQuantity: 0
    tags:
    - quest
    maxStack: 1
    excludeFromTrade: 1
    rarity: 1
    sellOnly: 0
    icon: magazine-armourer-icon
    partsPrice: 0
    weightKg: 0.05
"""
P = "Data/CityCatalog.asset"
s0 = s = load(P)
if "id: ration_water_can" not in s:
    a, b = block(s, r"^  - id: field_supply_crate$", P)
    s = s[:b] + ERRAND_ITEMS + s[b:]
save(P, s0, s)


def errand(eid, title, item, giver, to, after, brief, pickup, start, done, credits, items, speaker, qty=1, pickup_guidance=None, report_guidance=""):
    out = [f"  - id: {eid}", f"    title: {title}", "    goal: 5", f"    targetItemId: {item}", "    targetGroup: 0",
           "    requireTestFire: 0", "    activateEncounter: ", "    guidance: ", f"    reportTo: {to}", "    reportBrief: ",
           f"    reportGuidance: {report_guidance}", f"    brief: {q(brief)}", f"    startLine: {q(start) if start else ''}",
           f"    completeLine: {q(done)}", "    urgentStart: 0", "    engageLine: ", f"    speaker: {speaker}",
           f"    pickupFrom: {giver}", f"    pickupBrief: {q(pickup)}", f"    pickupGuidance: {pickup_guidance or 'npc:' + giver}",
           f"    deliverQuantity: {qty}", f"    availableAfter: {after}", f"    rewardCredits: {credits}"]
    out += ["    rewardItems:"] + [f"    - itemId: {i}\n      quantity: {n}" for i, n in items] if items else ["    rewardItems: []"]
    out += ["    rewardRecipes: []"]
    return "\n".join(out) + "\n"


ERRANDS = "".join([
    errand("order_med_run", "Med Run", "field_supply_crate", "npc_tamsin", "npc_ossa", "order_steady_hands",
           "Carry Tamsin's medkit crate out to Warden Ossa at the West Gate post.",
           "Collect the medkit crate from Tamsin at Field Supply, in the hall district.",
           "Steady hands won't stop a clamp. My post is short of medkits; Tamsin at Field Supply has a crate for us. Bring it out when you're passing and two of them are yours.",
           "That'll keep the post patched for a week. Keep those two kits close; a medkit on your hotbar is worth more than a full pack.",
           15, [("medkit", 2)], "Warden Ossa", report_guidance="ossa"),
    errand("errand_water_run", "Water for the Dock", "ration_water_can", "npc_oren", "npc_pell", "order_keep_charge",
           "Carry Oren's two ration cans to Pell, the tally clerk at the Node 07 goods dock.",
           "Oren carries water from the ration taps behind Vanguard Hall. Ask him what he needs.",
           "", "Two full cans and not a drop spilled. Oren said you'd manage. Here, the dock owes you for it.",
           10, [("water_flask", 1)], "Pell", qty=2),
    errand("errand_dock_manifest", "Node 07 Manifest", "dock_manifest", "npc_pell", "npc_mira", "order_kit_helmet",
           "Take Pell's manifest slate to Mira at Basic General, on the market avenue.",
           "Pell keeps the tally at the Node 07 goods dock, east of the Lattice ring. He has a slate that needs carrying.",
           "", "Pell's tally. Good, now I know what to stock before the haulers do. Here's for your trouble.",
           15, [], "Mira", report_guidance="npc:npc_mira"),
    errand("errand_karaveen_letter", "Word from the Karaveen", "karaveen_letter", "npc_nadje", "npc_linn", "order_nothing_off_the_shelf",
           "Take Nadje's sealed letter up the hill to Linn.",
           "Nadje trades for the Karaveen at the caravan market by the West Gate. She has a letter that needs a quick pair of feet.",
           "", "A Karaveen seal. I haven't seen one of these in years. Thank you; leave an old woman to read in peace.",
           20, [], "Linn", report_guidance="npc:npc_linn"),
])

P = "Data/Crafting/WardFieldOrders.asset"
s0 = s = load(P)
# Med Run out of the main chain (and out of `introduced`)
if re.search(r"^  orders:\n(?:.*\n)*?  - id: order_med_run$", s, re.M) and "  errands:\n  - id: order_med_run" not in s:
    a, b = block(s, r"^  - id: order_med_run$", P)
    s = s[:a] + s[b:]
s = s.replace("  introduced:\n  - order_med_run\n", "  introduced:\n")
if "  errands:\n" not in s:
    m = re.search(r"^  orders:\n", s, re.M)
    end = re.search(r"^  \w", s[m.end():], re.M).start() + m.end()
    s = s[:end] + "  errands:\n" + ERRANDS + s[end:]
save(P, s0, s)


def npc_asset(nid, name, role, entries, nodes):
    head = f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!114 &11400000
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: 5a584a25f7a2f6c23a420ed9d0c79f73, type: 3}}
  m_Name: {nid}
  m_EditorClassIdentifier: AthenHill.Runtime::AthenHill.NpcDefinition
  id: {nid}
  displayName: {name}
  role: {role}
  entries:
"""
    ent = "".join(f"  - node: {n}\n    requires: {q(r)}\n" for n, r in entries)
    body = "  nodes:\n"
    for nid_, title, text, choices in nodes:
        body += f"  - id: {nid_}\n    title: {q(title)}\n    text: {q(text)}\n    voice: {{fileID: 0}}\n    choices:\n"
        for cid, label, nxt, action in choices:
            body += f"    - id: {cid}\n      label: {q(label)}\n      next: {nxt}\n      action: {action}\n      requires: \n      setFlag: \n"
    shop = """  shop:
    title: 
    subtitle: 
    supplies: 0
    parts: 0
    salvage: 0
    stockTags: []
    excludeTags: []
    magazines: 0
"""
    return head + ent + body + shop


BYE = ("close", "Take care.", "", "close")
RESIDENTS = {
    "npc_nadje": npc_asset("npc_nadje", "Nadje", "Karaveen trader", [
        ("letter_give", "errand:errand_karaveen_letter:Pickup"), ("letter_wait", "errand:errand_karaveen_letter:Deliver")], [
        ("greeting", "Caravan market", "Pots from the south kilns, dried fruit from the date wells, cloth that's crossed more desert than you have. Ward buys water and fabricator work; we bring everything else. The Tubes never reached the places we come from.", [("trade", "Where do the caravans come from?", "routes", ""), BYE]),
        ("routes", "Caravan market", "Outposts too small for the Tube network. Wells, mines, a kiln town or two. A caravan is a moving market, and a moving market is a lifeline. My grandmother walked the same roads.", [BYE]),
        ("letter_give", "Word from the Karaveen", "You've got honest boots. There's a letter for Linn, up on the hill. Sealed by an old friend of hers who still walks the southern loop. I'd take it myself, but the stall doesn't watch itself.", [("ok", "I'll take it to her.", "", "close")]),
        ("letter_wait", "Word from the Karaveen", "Linn's on the hill, by the big tree. Don't let the seal crack; Karaveen take their wax seriously.", [BYE]),
    ]),
    "npc_pell": npc_asset("npc_pell", "Pell", "Node 07 tally clerk", [
        ("water_take", "errand:errand_water_run:Deliver, carry:ration_water_can"), ("manifest_give", "errand:errand_dock_manifest:Pickup"),
        ("manifest_wait", "errand:errand_dock_manifest:Deliver")], [
        ("greeting", "Node 07 dock", "Goods only, before you ask. Canisters up from the Tube, tallied, weighed, carted. Nobody rides a goods node and lives to complain about it. What came up today is on the slate.", [("tube", "What comes up the Tube?", "tube", ""), BYE]),
        ("tube", "Node 07 dock", "Fabricator feedstock, sealed seed, the odd crate of parts nobody ordered. Ward sends water and finished work down. The network still runs; where it all goes past the next node, nobody's told me.", [BYE]),
        ("water_take", "Water for the Dock", "Oren's cans? You're a saint. The dock pump's been dry since the dust came through.", [("ok", "Here you are.", "", "close")]),
        ("manifest_give", "Node 07 Manifest", "You again. Good. Mira wants this week's tally before the haulers get to her. Take the slate to Basic General?", [("ok", "I'll take it.", "", "close")]),
        ("manifest_wait", "Node 07 Manifest", "Basic General, on the market avenue. Mira's the one with the flasks.", [BYE]),
    ]),
    "npc_oren": npc_asset("npc_oren", "Oren", "water carrier", [
        ("water_give", "errand:errand_water_run:Pickup"), ("water_wait", "errand:errand_water_run:Deliver")], [
        ("greeting", "Ration taps", "Forty years carrying water. The Wardens fill the cans, I carry them. The aquifer's the only reason any of us are here, so mind you don't waste it.", [BYE]),
        ("water_give", "Water for the Dock", "My back's not what it was. Pell at the Node 07 dock needs two cans and I've three more rounds before dark. Would you take them?", [("ok", "I'll carry them.", "", "close")]),
        ("water_wait", "Water for the Dock", "The dock's east of the big ring, past the Lattice. Pell's at the tally desk.", [BYE]),
    ]),
}
for nid, text in RESIDENTS.items():
    path = A / f"Data/{nid}.asset"
    if not path.exists():
        path.write_text(text)
        changed.append(f"Data/{nid}.asset")
    meta = path.with_suffix(".asset.meta")
    if not meta.exists():
        import hashlib
        guid = hashlib.md5(("opening_pacing_20261123/" + nid).encode()).hexdigest()
        meta.write_text(f"fileFormatVersion: 2\nguid: {guid}\nNativeFormatImporter:\n  externalObjects: {{}}\n  mainObjectFileID: 11400000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n")

# Receivers in the city: Mira (the manifest) and Linn (the letter)
P = "Data/npc_mira.asset"
s0 = s = load(P)
if "id: manifest_take" not in s:
    s = replace_once(s, "  entries:\n", "  entries:\n  - node: manifest_take\n    requires: 'errand:errand_dock_manifest:Deliver, carry:dock_manifest'\n", P)
    s = replace_once(s, "  nodes:\n", "  nodes:\n" + f"""  - id: manifest_take
    title: Node 07 Manifest
    text: {q("Pell's slate? Let me see what the Tube coughed up this week. Seed stock, filter cloth... good, I can price the flasks before the haulers do.")}
    voice: {{fileID: 0}}
    choices:
    - id: shop
      label: Show me what you have.
      next: 
      action: shop
      requires: 
      setFlag: 
    - id: close
      label: Glad to help.
      next: 
      action: close
      requires: 
      setFlag: 
""", P)
save(P, s0, s)

P = "Data/npc_linn.asset"
s0 = s = load(P)
if "id: letter_take" not in s:
    s = replace_once(s, "  entries:\n", "  entries:\n  - node: letter_take\n    requires: 'errand:errand_karaveen_letter:Deliver, carry:karaveen_letter'\n", P)
    s = replace_once(s, "  nodes:\n", "  nodes:\n" + f"""  - id: letter_take
    title: Word from the Karaveen
    text: {q("Nadje sent you? That seal... Ysolde's. We walked the southern loop together when I still had knees for it. The caravans remember everyone who ever shared their water. Go on now; some letters are read alone.")}
    voice: {{fileID: 0}}
    choices:
    - id: close
      label: I'll leave you to it.
      next: 
      action: close
      requires: 
      setFlag: linn_met
""", P)
save(P, s0, s)

# ================================================================ phase 3: the scavenger's camp (Explore)
# A new main order after Steady Hands: find the dead scavenger's camp in the Berms (a map site, no fight) and search it.
# The search gives the scavenger's notebook (the order's goal) and two micro capacitors (what Keep the Charge needs next).
# The camp itself is placed by OpeningPacingPass20261123 --steps camp (guidance key scavenger_camp).
P = "Data/CityCatalog.asset"
s0 = s = load(P)
if "id: scavenger_notes" not in s:
    a, b = block(s, r"^  - id: karaveen_letter$", P)
    s = s[:b] + """  - id: scavenger_notes
    name: Scavenger's Notebook
    description: A sand-scoured notebook from the dead scavenger's camp. Salvage tallies, a sketch of the depot, and a last page about the drones that came at night.
    buyPrice: 0
    sellPrice: 0
    startingQuantity: 0
    tags:
    - quest
    maxStack: 1
    excludeFromTrade: 1
    rarity: 1
    sellOnly: 0
    icon: magazine-packcraft-icon
    partsPrice: 0
    weightKg: 0.2
""" + s[b:]
save(P, s0, s)

P = "Data/Crafting/WardCrafting.asset"
s0 = s = load(P)
if "id: loot_scavenger_camp" not in s:
    a, b = block(s, r"^  - id: loot_caravan_strongbox$", P)
    rows = [("scavenger_notes", 1, 1, 1, 1), ("micro_capacitor", 2, 2, 1, 1), ("scrap_alloy", 1, 2, 1, 0), ("nanite_residue", 1, 2, 1, 0)]
    table = "  - id: loot_scavenger_camp\n    entries:\n" + "".join(
        f"    - itemId: {i}\n      minQuantity: {lo}\n      maxQuantity: {hi}\n      chance: {c}\n      pityAfter: 0\n      guaranteeUntilCollected: {g}\n"
        for i, lo, hi, c, g in rows)
    # copy any further fields the strongbox table has after its entries (kept identical in shape)
    tail = re.search(r"^    entries:\n(?:    [- ] .*\n|      .*\n)*((?:    \w.*\n)*)", s[a:b], re.M)
    table += tail.group(1) if tail else ""
    s = s[:b] + table + s[b:]
save(P, s0, s)

P = "Data/Crafting/WardFieldOrders.asset"
s0 = s = load(P)
CAMP = f"""  - id: order_scavenger_camp
    title: The Scavenger's Camp
    goal: 1
    targetItemId: scavenger_notes
    targetGroup: 0
    requireTestFire: 0
    activateEncounter: 
    guidance: scavenger_camp
    reportTo: 
    reportBrief: 
    reportGuidance: 
    brief: {q("Find the dead scavenger's camp in the Outer Berms, north-west of the gate, and search it.")}
    startLine: {q("That pistol had an owner. Wardens logged a scavenger heading out past the range three weeks back; never logged back in. Their camp should still be out there, north-west along the trail. Go and see what they left. Mind, it's on your map once you're close.")}
    completeLine: {q("A notebook. Read it later; the last page'll keep. Those capacitors in their kit are worth more to you than to them now.")}
    urgentStart: 0
    engageLine: 
    speaker: Warden Ossa
    rewardCredits: 10
    rewardItems: []
    rewardRecipes: []
"""
if "id: order_scavenger_camp" not in s:
    a, b = block(s, r"^  - id: order_steady_hands$", P)
    s = s[:b] + CAMP + s[b:]


def keep_charge2(item):
    item = set_field(item, "brief", q("Two micro capacitors (the scavenger's kit had a pair; scrap drones carry more) and two measures of scrap alloy: fabricate and fit the {item}."))
    return set_field(item, "startLine", q("That pistol runs dry after a dozen shots. I've sent a cell schematic to Brann's bench. Those two capacitors from the camp are exactly what it wants."))


s = patch_item(s, r"^  - id: order_keep_charge$", keep_charge2, P)
save(P, s0, s)

# ================================================================ phase 4: pack set-down key (G)
import json, uuid
P = "Data/Controls.inputactions"
path = A / P
text0 = path.read_text()
ctl = json.loads(text0)
gameplay = next(m for m in ctl["maps"] if m["name"] == "Gameplay")
if not any(a["name"] == "PackDrop" for a in gameplay["actions"]):
    gameplay["actions"].append({"name": "PackDrop", "type": "Button", "id": str(uuid.uuid5(uuid.NAMESPACE_URL, "athen/opening_pacing/PackDrop")),
                                "expectedControlType": "Button", "processors": "", "interactions": "", "initialStateCheck": False})
    gameplay["bindings"].append({"name": "", "id": str(uuid.uuid5(uuid.NAMESPACE_URL, "athen/opening_pacing/PackDrop/g")), "path": "<Keyboard>/g",
                                 "interactions": "", "processors": "", "groups": "", "action": "PackDrop", "isComposite": False, "isPartOfComposite": False})
    path.write_text(json.dumps(ctl, indent=4) + "\n")
    changed.append(P)

# ================================================================ phase 2b: Brann at the first bench visit (caption-only)
# After the report the order sends the player to the bench with the broken pistol alone (the job opens, the pistol is
# stripped, then it waits for the servo). Brann's line for that moment; ElevenLabs is on hold (Carl, 23 Nov 2026).
P = "Data/npc_brann.asset"
s0 = s = load(P)
if "id: steady_strip" not in s:
    s = replace_once(s, "  - node: steady_bench_open\n", "  - node: steady_strip\n    requires: 'order:order_steady_hands, stage:Fabricate, !bench, !carry:droid_servo_damaged'\n  - node: steady_bench_open\n", P)
    s = replace_once(s, "  nodes:\n", "  nodes:\n" + f"""  - id: steady_strip
    title: Steady Hands
    text: {q("Bench is at the back. Lay the job out and strip that pistol down to the frame; the grip housing comes off clean. Then we'll need the servo.")}
    voice: {{fileID: 0}}
    choices:
    - id: fabricator_630
      label: Use the bench.
      next: 
      action: fabricator
      requires: pistol
      setFlag: 
    - id: close_93
      label: Later, Brann.
      next: 
      action: close
      requires: 
      setFlag: 
""", P)
save(P, s0, s)

# ---------------------------------------------------------------- validate
try:
    import yaml

    class L(yaml.SafeLoader):
        pass
    L.add_multi_constructor("tag:unity3d.com", lambda l, s_, n: l.construct_mapping(n, deep=True))
    for P in ["Data/CityCatalog.asset", "Data/Crafting/WardCrafting.asset", "Data/Crafting/WardFieldOrders.asset",
              "Data/npc_brann.asset", "Data/npc_tamsin.asset", "Data/npc_ossa.asset", "Data/npc_mira.asset", "Data/npc_linn.asset",
              "Data/npc_nadje.asset", "Data/npc_pell.asset", "Data/npc_oren.asset"]:
        text = re.sub(r"^--- !u!\d+ &\d+.*$", "---", load(P), flags=re.M)
        text = re.sub(r"^%TAG.*$", "", text, flags=re.M)
        docs = list(yaml.load_all(text, Loader=L))
        if not docs or not docs[-1]:
            sys.exit(f"{P}: parses empty")
except ImportError:
    print("pyyaml not installed: structure not re-checked")
print("changed:", ", ".join(changed) if changed else "nothing (already applied)")
