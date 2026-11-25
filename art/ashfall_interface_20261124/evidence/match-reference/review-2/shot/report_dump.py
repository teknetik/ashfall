"""Print the acceptance block of the shot builder's final check report, one line per tag and test."""
import json
import sys

p = sys.argv[1]
r = json.load(open(p))
acc = r.get('acceptance') or {}
for tag, tests in acc.items():
    print('==', tag)
    for k in sorted(tests, key=lambda s: (len(s), s)):
        t = tests[k]
        v = json.dumps(t.get('value'))
        if len(v) > 400:
            v = v[:400] + '...'
        print('  %s %s %s %s' % (k, 'PASS' if t.get('passed') else 'FAIL', '' if t.get('asserted') else '(measured)', v))
print('top-level keys:', list(r.keys())[:40])
fails = [c for c in (r.get('checks') or []) if not c.get('ok', c.get('passed', True))]
print('failed checks:', len(fails))
for c in fails[:20]:
    print('  ', json.dumps(c)[:300])
