"""List the root objects of the Unity scene (read-only YAML parse) with a rough count of what each holds.

  python3 unity_scene_roots.py [SCENE] > roots.json
Plain GameObjects: Transform with m_Father {fileID: 0}. Prefab-instance roots: PrefabInstance with
m_TransformParent {fileID: 0}; name from its m_Name modification. Component counts are for plain objects only
(prefab-internal components are not in the scene file), so they undercount prefab-heavy roots.
"""
import json, re, sys
from collections import defaultdict
SCENE = sys.argv[1] if len(sys.argv) > 1 else '/home/teknetik/code/ao2/unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'
text = open(SCENE, encoding='utf-8', errors='replace').read()
docs = re.split(r'^--- !u!(\d+) &(-?\d+)( stripped)?\n', text, flags=re.M)
objs = {}
for i in range(1, len(docs), 4):
    objs[docs[i + 1]] = (int(docs[i]), bool(docs[i + 2]), docs[i + 3])
go_name, go_of_tr, tr_parent, tr_children, comp_go = {}, {}, {}, defaultdict(list), {}
prefab_roots = []
for fid, (cls, stripped, body) in objs.items():
    if cls == 1 and not stripped:
        m = re.search(r'm_Name: (.*)', body); go_name[fid] = m.group(1).strip() if m else '?'
    elif cls in (4, 224) and not stripped:
        g = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', body); f = re.search(r'm_Father: \{fileID: (-?\d+)\}', body)
        if g: go_of_tr[fid] = g.group(1)
        tr_parent[fid] = f.group(1) if f else '0'
        if f: tr_children[f.group(1)].append(fid)
    elif cls == 1001:
        p = re.search(r'm_TransformParent: \{fileID: (-?\d+)\}', body)
        n = re.search(r"propertyPath: m_Name\n\s+value: (.*)", body)
        if p and p.group(1) == '0':
            prefab_roots.append(n.group(1).strip() if n else '?')
    else:
        g = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', body)
        if g: comp_go.setdefault(g.group(1), []).append(cls)
KIND = {23: 'meshRenderers', 137: 'skinned', 108: 'lights', 198: 'particles', 1001: 'prefabs'}
def walk(tr, acc):
    for c in comp_go.get(go_of_tr.get(tr, ''), []):
        if c in KIND: acc[KIND[c]] += 1
    acc['objects'] += 1
    for ch in tr_children.get(tr, []): walk(ch, acc)
roots = []
for tr, par in tr_parent.items():
    if par == '0' and tr in go_of_tr:
        acc = defaultdict(int); walk(tr, acc)
        roots.append(dict(name=go_name.get(go_of_tr[tr], '?'), kind='object', **acc))
for n in prefab_roots:
    roots.append(dict(name=n, kind='prefabInstance'))
names = defaultdict(int)
for n in go_name.values(): names[n] += 1
json.dump(dict(scene=SCENE, roots=sorted(roots, key=lambda r: r['name']), nameCounts=names), sys.stdout, indent=1)
