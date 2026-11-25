"""Lettering on the Anchor panel under the 14-unit caption step (RULES 6), and lettering that Larger Text did not
scale: pass a normal and a Larger Text dump of the same page.

  python3 small.py LAYOUT.json [LARGE-LAYOUT.json]
"""
import json
import sys


def texts(p):
    d = json.load(open(p))
    out = {}
    for e in d['elements']:
        if e.get('panel') != 'anchor' or not e.get('visible'):
            continue
        t = (e.get('text') or '').strip()
        fs = e.get('fontSize') or 0
        b = e.get('bounds')
        if not t or fs < 4 or not b or b[2] <= 0 or b[3] <= 0:
            continue
        key = (e.get('name') or '', t[:40])
        out.setdefault(key, fs)
    return out


def main():
    a = texts(sys.argv[1])
    print('under 14 units in', sys.argv[1].rsplit('/', 1)[-1])
    for (n, t), fs in sorted(a.items(), key=lambda kv: kv[1]):
        if fs < 13.95:
            print('   %5.1f %-24s %r' % (fs, n[:24], t))
    if len(sys.argv) > 2:
        b = texts(sys.argv[2])
        print('same size under Larger Text (should be x1.25):')
        for k, fs in sorted(a.items()):
            if k in b and abs(b[k] - fs) < 0.5:
                print('   %5.1f -> %5.1f %-24s %r' % (fs, b[k], k[0][:24], k[1]))


if __name__ == '__main__':
    main()
