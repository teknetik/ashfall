"""Diff two saves of AthenHill.unity by YAML document (fileID): what BackLoadoutPass20261122 install/cameras changed.
Usage: python3 scene_diff.py BEFORE.unity AFTER.unity [OUT.json]
Every added document must belong to the pass (Gear * objects under the colonist, the attach points, PlayerGearVisuals,
the review camera root); every changed document must be a parent whose child list or component list grew, or the
scene roots list. Anything else is reported as unexpected."""
import json, re, sys
def docs(path):
    out = {}; cur = None; buf = []
    for line in open(path, encoding='utf-8'):
        m = re.match(r'--- !u!(\d+) &(-?\d+)', line)
        if m:
            if cur: out[cur[1]] = (cur[0], ''.join(buf))
            cur = (m.group(1), m.group(2)); buf = []
        elif cur: buf.append(line)
    if cur: out[cur[1]] = (cur[0], ''.join(buf))
    return out
a, b = docs(sys.argv[1]), docs(sys.argv[2])
added = [k for k in b if k not in a]; removed = [k for k in a if k not in b]
changed = [k for k in a if k in b and a[k] != b[k]]
names = {}
for k, (t, body) in b.items():
    m = re.search(r'm_Name: (.*)', body)
    if t == '1' and m: names[k] = m.group(1).strip()
def owner(k, d):
    t, body = d[k]
    if t == '1': return names.get(k, '?')
    m = re.search(r'm_GameObject: \{fileID: (-?\d+)\}', body)
    return names.get(m.group(1), '?') if m else '?'
ours = lambda n: n.startswith('Gear ') or n.startswith('cam_bl_') or n == 'Back loadout review cameras' or bool(
    re.match(r'(pouch|pouch_2|frame|scabbard|holster|molle_\d) \(', n))
unexpected = []
add_rows = {}
for k in added:
    n = owner(k, b); t = b[k][0]
    add_rows.setdefault(n, []).append(t)
    body = b[k][1]
    if not ours(n) and 'PlayerGearVisuals' not in body and not re.search(r'm_Script: \{fileID: 11500000, guid: ', body): unexpected.append(('added', k, n, t))
ch_rows = []
for k in changed:
    t = a[k][0]; n = owner(k, b)
    la, lb = a[k][1].splitlines(), b[k][1].splitlines()
    import difflib
    d = [l for l in difflib.unified_diff(la, lb, lineterm='', n=0) if l[:1] in '+-' and not l.startswith(('+++', '---'))]
    removed_lines = [l for l in d if l.startswith('-')]
    if t == '1001' and not removed_lines and all(re.match(r'\+\s+(- )?(targetCorrespondingSourceObject|insertIndex|addedObject):', l) for l in d):
        kind = 'prefab instance: added children'
    else: kind = 'children/components grew' if not removed_lines and all(re.match(r'\+\s+- (fileID|component): ', l) or re.match(r'\+\s+- component: \{fileID', l) for l in d) else 'other'
    ch_rows.append({'fileID': k, 'type': t, 'object': n, 'kind': kind, 'diff': d[:12]})
    if kind == 'other' and not (t == '1660057539' and not removed_lines): unexpected.append(('changed', k, n, t))
rep = {'added': len(added), 'removed': len(removed), 'changed': len(changed), 'addedByObject': {n: len(v) for n, v in add_rows.items()},
       'changedDocs': ch_rows, 'removedDocs': [(k, owner(k, a), a[k][0]) for k in removed], 'unexpected': unexpected,
       'result': 'PASS' if not unexpected and not removed else 'FAIL'}
if len(sys.argv) > 3: open(sys.argv[3], 'w').write(json.dumps(rep, indent=1))
print(rep['result'], 'added', len(added), 'changed', len(changed), 'removed', len(removed), 'unexpected', unexpected[:20])
for r in ch_rows: print(' changed', r['type'], r['object'], r['kind'], r['diff'][:4] if r['kind'] != 'children/components grew' else '')
