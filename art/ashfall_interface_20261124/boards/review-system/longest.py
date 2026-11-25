import re, sys, glob
cat = open('/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill/Data/CityCatalog.asset', encoding='utf-8').read()
names = re.findall(r'^    name: (.+)$', cat, re.M)
names = sorted(set(names), key=len, reverse=True)
print('catalog item names, longest 8:')
for n in names[:8]:
    print(len(n), n)
fo = open('/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill/Data/Crafting/WardFieldOrders.asset', encoding='utf-8').read()
titles = re.findall(r'^\s+title: (.+)$', fo, re.M)
print('field order titles:', len(titles))
for t in sorted(titles, key=len, reverse=True)[:5]:
    print(len(t), t)
# music tracks
for f in sorted(glob.glob('/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill/Audio/Music/*')):
    if not f.endswith('.meta'):
        print('track', f.rsplit('/', 1)[1])
