"""verify-3 hud: which assertion names a check run lost or gained against an earlier run.

  python3 assert_diff.py OLD.out NEW.out
"""
import re
import sys


def names(path):
    out = []
    for line in open(path, encoding='utf-8', errors='replace'):
        m = re.match(r'^(PASS|FAIL|NOTE)\s+(.*?)(\s+::.*)?$', line.rstrip('\n'))
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def main():
    old, new = names(sys.argv[1]), names(sys.argv[2])
    on, nn = {n for _, n in old}, {n for _, n in new}
    print('old', len(old), 'new', len(new))
    print('-- only in old:')
    for s, n in old:
        if n not in nn:
            print('  ', s, n)
    print('-- only in new:')
    for s, n in new:
        if n not in on:
            print('  ', s, n)


if __name__ == '__main__':
    main()
