import glob, re, os
A = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill"
out = []
for f in sorted(glob.glob(A + "/Data/npc_*.asset")):
    s = open(f, encoding="utf-8").read()
    role = re.search(r"^  role: (.*)$", s, re.M).group(1).strip().strip('"')
    name = re.search(r"^  displayName: (.*)$", s, re.M).group(1).strip().strip('"')
    for m in re.finditer(r"^    title: (.*)$", s, re.M):
        t = m.group(1).strip().strip('"').strip("'")
        sub = role if (not t or t.lower() == role.lower()) else role + " · " + t
        out.append((len(name.upper()) + len(sub), name.upper(), sub, os.path.basename(f)))
out.sort(reverse=True)
for r in out[:8]: print(r)
# label + tag lengths: action labels
for f in sorted(glob.glob(A + "/Data/npc_*.asset")):
    s = open(f, encoding="utf-8").read().split("\n")
    for i, l in enumerate(s):
        m = re.match(r"^\s+action: (.+)$", l)
        if m and m.group(1).strip().strip('"') not in ("", "close"):
            # find label above
            for j in range(i, i - 5, -1):
                mm = re.match(r"^\s+label: (.*)$", s[j])
                if mm:
                    print(os.path.basename(f), i + 1, m.group(1).strip(), "|", mm.group(1).strip()); break
