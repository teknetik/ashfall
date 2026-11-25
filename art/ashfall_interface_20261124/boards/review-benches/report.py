import json, re, glob, os, html as H
d = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/review-benches/dom'
allrows = {}
for f in sorted(glob.glob(d + '/*.html')):
    b = os.path.basename(f)[:-5]
    m = re.search(r'<pre id="probe"[^>]*>(.*?)</pre>', open(f, encoding='utf-8').read(), re.S)
    if not m:
        print(b, 'NO PROBE'); continue
    rows = json.loads(H.unescape(m.group(1)))
    allrows[b] = rows
    small = sorted(rows, key=lambda r: r['fs'])
    mn = small[0]['fs'] if small else None
    under = [r for r in rows if r['fs'] < 12]
    print('==', b, 'texts', len(rows), 'min fs', mn, 'under12', len(under))
    for r in under[:8]:
        print('   <12', r['fs'], repr(r['t'][:50]), r['x'], r['y'])
    for r in rows:
        if r['clipped']:
            print('   CLIPPED', r['fs'], repr(r['t'][:60]), r['x'], r['y'], r['w'])
        if r['ws'] == 'nowrap' and r['lines'] > 1:
            print('   WRAPPED nowrap', repr(r['t'][:60]))
    sizes = {}
    for r in rows:
        sizes[r['fs']] = sizes.get(r['fs'], 0) + 1
    print('   sizes', sorted(sizes.items()))
    lowop = [r for r in rows if r['op'] < 0.95]
    for r in lowop[:6]:
        print('   op', r['op'], r['fs'], repr(r['t'][:50]))
json.dump(allrows, open(d + '/../probe.json', 'w'), indent=0)
