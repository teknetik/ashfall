import glob, re, os, sys
A = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill"
def val(s):
    s = s.strip()
    if s.startswith('"') and s.endswith('"'):
        return s[1:-1].replace('\\"', '"')
    if s.startswith("'") and s.endswith("'"):
        return s[1:-1].replace("''", "'")
    return s
texts, labels, titles, roles, names = [], [], [], [], []
for f in sorted(glob.glob(A + "/Data/npc_*.asset")):
    lines = open(f, encoding="utf-8").read().split("\n")
    i = 0
    while i < len(lines):
        l = lines[i]
        m = re.match(r"^(\s*)(-\s+)?(\w+): (.*)$", l)
        if m:
            k, v = m.group(3), m.group(4)
            # handle folded continuation lines
            j = i + 1
            while j < len(lines) and re.match(r"^\s+[^-\s#][^:]*$", lines[j]) and not re.match(r"^\s*\w+:", lines[j]):
                v += " " + lines[j].strip(); j += 1
            v = val(v)
            rec = (len(v), os.path.basename(f), i + 1, v)
            if k == "text": texts.append(rec)
            elif k == "label": labels.append(rec)
            elif k == "title" and l.startswith("    title"): titles.append(rec)
            elif k == "role": roles.append(rec)
            elif k == "displayName": names.append(rec)
        i += 1
for nm, arr in [("text", texts), ("label", labels), ("title", titles), ("role", roles), ("name", names)]:
    arr.sort(reverse=True)
    print("==", nm, len(arr))
    for r in arr[:5]:
        print(r[0], r[1], r[2], r[3][:120])
# barks
bk = []
for f in sorted(glob.glob(A + "/Data/Barks/*.asset")):
    for n, l in enumerate(open(f, encoding="utf-8").read().split("\n"), 1):
        m = re.match(r"^\s*(-\s+)?(text|line|caption): (.*)$", l)
        if m:
            v = val(m.group(3)); bk.append((len(v), os.path.basename(f), n, v))
bk.sort(reverse=True)
print("== barks", len(bk))
for r in bk[:6]: print(r)
