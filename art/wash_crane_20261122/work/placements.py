"""Read-only: how the crane, cables and heaps really sit: prefab internals plus the scene's instance transforms."""
import re, json
A = 'unity/AthenHill/Assets/AthenHill/'
for p in ('PHD_Crane', 'DP_Cables', 'MX_ScrapHeapA', 'MX_ScrapHeapB'):
    t = open(f'{A}Prefabs/OuterBermsDepot/{p}.prefab').read()
    print('##', p)
    for k in re.findall(r'propertyPath: (m_Local(?:Position|Rotation|Scale)\.\w)\n\s+value: (\S+)', t): print('  inner', *k) if k[1] not in ('0', '-0', '1') else None
    for k in re.findall(r'  m_Local(Position|Rotation|Scale): (\{.*\})', t): print('  root', *k)
    g = re.search(r'guid: (\w+)', open(f'{A}Prefabs/OuterBermsDepot/{p}.prefab.meta').read()).group(1)
    for b in open(A + 'Scenes/AthenHill.unity', errors='replace').read().split('\n--- !u!'):
        if b.startswith('1001') and f'm_SourcePrefab: {{fileID: 100100000, guid: {g}' in b:
            d = dict(re.findall(r'propertyPath: (m_Local(?:Position|Rotation)\.\w|m_LocalScale\.\w)\n\s+value: (\S+)', b))
            print('  instance', re.findall(r'm_AddedComponents:(.*)', b), d)
s = next(x for x in json.load(open('art/berms_expanse_20261002/sites.json'))['sites'] if x['id'] == 'wash_scrapyard')
print('site', s['centre'], s['yaw'])
for p in s['props']:
    if re.search('Crane|Cables|ScrapHeap', p['prefab']): print('  ', p)
