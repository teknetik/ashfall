"""Compare the check names of two native check reports: what was dropped, what was added, and the pass counts.

  python3 stepdiff.py OLD/report.json NEW/report.json
"""
import json
import sys


def load(p):
    d = json.load(open(p))
    return d.get('name'), d.get('exeMtime'), [(c['check'], c['passed']) for c in d.get('checks', [])], d.get('couldNot')


def main():
    on, om, old, oc = load(sys.argv[1])
    nn, nm, new, nc = load(sys.argv[2])
    print('OLD %s exe %s: %d/%d, could not %s' % (on, om, sum(p for _, p in old), len(old), oc))
    print('NEW %s exe %s: %d/%d, could not %s' % (nn, nm, sum(p for _, p in new), len(new), nc))
    os_, ns = [c for c, _ in old], [c for c, _ in new]
    print('-- only in OLD:')
    for c in os_:
        if c not in ns:
            print('   ', c)
    print('-- only in NEW:')
    for c in ns:
        if c not in os_:
            print('   ', c)
    print('-- failing in NEW:')
    for c, p in new:
        if not p:
            print('   ', c)


if __name__ == '__main__':
    main()
