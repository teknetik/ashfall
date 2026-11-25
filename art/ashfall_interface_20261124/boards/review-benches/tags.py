import re
p = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill/Data/'
cat = open(p + 'CityCatalog.asset', encoding='utf-8').read()
craft = open(p + 'Crafting/WardCrafting.asset', encoding='utf-8').read()
tagins = set(re.findall(r'- kind: tag\n\s+id: (\S+)', craft))
print('tag inputs:', sorted(tagins))
items = re.split(r'\n  - id: ', cat)
rows = []
for it in items[1:]:
    iid = it.split('\n', 1)[0].strip()
    m = re.search(r'\n    name: (.*)', it)
    if not m: continue
    name = m.group(1).strip().strip('"').replace('\\xB7', '·')
    tm = re.search(r'\n    tags:\n((?:    - .*\n)+)', it)
    tags = re.findall(r'    - (\S+)', tm.group(1)) if tm else []
    for t in tags:
        if t in tagins:
            rows.append((len(name), name, t))
for r in sorted(rows, reverse=True)[:12]:
    print(r)
