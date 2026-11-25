"""verify-3 hud: smallest visible HUD lettering per frame, in window pixels.

  uv run python fonts.py RUN_DIR FRAME [FRAME...]
"""
import json
import os
import sys


def main():
    run = sys.argv[1]
    for f in sys.argv[2:]:
        lay = json.load(open(os.path.join(run, f + '-layout.json')))
        rows = []
        for e in lay['elements']:
            t = e.get('text')
            if not t or not str(t).strip() or not e.get('visible') or e.get('panel') == 'anchor':
                continue
            if (e.get('opacity') if e.get('opacity') is not None else 1) < .3:
                continue
            s = e.get('screen') or e['bounds']
            if s[2] <= 1 or s[3] <= 1:
                continue
            if s[0] + s[2] < 0 or s[1] + s[3] < 0 or s[0] > lay['width'] or s[1] > lay['height']:
                continue
            fs = e.get('screenFontSize') or e.get('fontSize')
            rows.append((fs, e.get('name') or '', (e.get('classes') or [])[:3], str(t)[:40], [round(v) for v in s]))
        rows.sort(key=lambda r: r[0])
        print('==', f, lay['width'], 'x', lay['height'], 'visible texts', len(rows))
        for r in rows[:14]:
            print('  %5.2f px  %-28s %-40s %s %s' % (r[0], r[1][:28], r[3], r[4], r[2]))


if __name__ == '__main__':
    main()
