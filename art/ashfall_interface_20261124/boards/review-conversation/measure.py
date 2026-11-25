import subprocess
F = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/design/fonts/"
med = F + "SofiaSansSemiCondensed-Medium.ttf"
semi = F + "SofiaSansSemiCondensed-SemiBold.ttf"
cache = {}
def w(text, size, font=med, track=0.0):
    k = (text, size, font)
    if k not in cache:
        out = subprocess.run(["magick", "-density", "72", "-font", font, "-pointsize", str(size), "label:" + text.replace("%", "%%"), "-format", "%w", "info:"], capture_output=True, text=True).stdout
        cache[k] = float(out.strip() or 0)
    return cache[k] + track * max(0, len(text) - 1)
cases = [
    ("lease taken notice", "Lease taken for 40 credits. The rust-red container home on the south wall, behind the Nanofab yard, is yours.", [18, 23, 22]),
    ("pack full gift", "Mira has 2 × Field Bandage for you, but your pack is full.", [18, 23]),
    ("ossa test notice", "Ossa wants the test from the firing line at the Warden range, by her post. Those shots don't count.", [18, 23, 22]),
    ("longest label", "What would pump seals do for the caravan?", [20, 25, 24]),
    ("nadje shop label", "What have you got to eat and drink?", [20, 25, 24]),
    ("bark longest", "Linn says you've taken the container on the south wall. Welcome home.", [20, 25, 18]),
    ("lease label", "I'll take the lease (40 credits).", [20, 25]),
]
for name, t, sizes in cases:
    print(name, len(t), [(s, round(w(t, s))) for s in sizes])
for t in ["CARAVAN MARKET", "SALVAGE WORKBENCH", "FIELD SUPPLY", "BASIC GENERAL", "40 CR", "CLOSE"]:
    print(t, [(s, round(w(t, s, med, 0.03 * s))) for s in (14, 18)])
def row(label, tag, s, cap):
    return 28 + w(label, s) + 14 + (16 if s < 22 else 20) + 6 + w(tag, cap, med, 0.03 * cap) + 4 + 16
print("nadje row", round(row("What have you got to eat and drink?", "CARAVAN MARKET", 20, 14)), round(row("What have you got to eat and drink?", "CARAVAN MARKET", 25, 18)), round(row("What have you got to eat and drink?", "CARAVAN MARKET", 24, 18)))
print("brann bench row", round(row("Let me use the bench.", "SALVAGE WORKBENCH", 20, 14)), round(row("Let me use the bench.", "SALVAGE WORKBENCH", 25, 18)))
print("lease row", round(row("I'll take the lease (40 credits).", "40 CR", 20, 14)), round(row("I'll take the lease (40 credits).", "40 CR", 25, 18)))
print("plate ossa", round(w("WARDEN OSSA", 22, semi, 1.5) + 10 + 12 + 25 + w("West Gate watch · Safe range practice", 18) + 14 + 16 + 6 + 56))
print("plate ossa larger", round(w("WARDEN OSSA", 28, semi, 1.9) + 15 + 12 + 25 + w("West Gate watch · Safe range practice", 23) + 14 + 20 + 6 + 56))
