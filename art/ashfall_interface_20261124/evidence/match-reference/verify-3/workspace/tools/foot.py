"""Equipment/Implants/Stats foot: do the foot's buttons and label stay inside #character-loadout? (panel units)

  python3 foot.py LAYOUT.json [...]
"""
import json
import sys
from pathlib import Path


def find(d, name):
    for e in d['elements']:
        if e.get('panel') == 'anchor' and e.get('visible') and e.get('name') == name:
            b = e.get('bounds')
            if b and b[2] > 0 and b[3] > 0:
                return e
    return None


def main():
    for p in sys.argv[1:]:
        d = json.loads(Path(p).read_text())
        sec = find(d, 'character-loadout')
        if not sec:
            print('%-28s no character-loadout' % Path(p).name[:-12])
            continue
        sx0, sy0, sw, sh = sec['bounds']
        sx1, sy1 = sx0 + sw, sy0 + sh
        out = []
        for n in ('character-equip', 'character-remove', 'character-selection', 'character-foot-label'):
            e = find(d, n)
            if not e:
                continue
            x0, y0, w, h = e['bounds']
            over = (x0 + w) - sx1
            out.append('%s x %.1f-%.1f (%s%.1f past)' % (n, x0, x0 + w, '+' if over > 0 else '', over))
        prev = find(d, 'preview-col')
        pv = (' preview-col x %.1f' % prev['bounds'][0]) if prev else ''
        print('%-28s section x %.1f-%.1f%s | %s' % (Path(p).name[:-12], sx0, sx1, pv, '; '.join(out)))


if __name__ == '__main__':
    main()
