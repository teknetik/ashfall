"""verify-3 hud: what each frame says in the feed, notice, radio, read-out, marks and tags.

  uv run python texts.py RUN_DIR FRAME [FRAME...]
"""
import json
import os
import sys

WANT = ['oc-comms-line', 'notice-text', 'radio-text', 'radio-speaker', 'lattice-signal-diagnostic', 'oc-world-mark-label',
        'oc-world-mark-distance', 'oc-tag-name', 'oc-tag-role', 'oc-enemy-name', 'oc-enemy-threat', 'bark-text',
        'interaction-text', 'oc-scan-heading', 'oc-return-name', 'oc-weapon-ammo', 'oc-weapon-name', 'key-hints']


def main():
    run = sys.argv[1]
    for f in sys.argv[2:]:
        lay = json.load(open(os.path.join(run, f + '-layout.json')))
        print('==', f)
        for e in lay['elements']:
            t = e.get('text')
            if not t or not e.get('visible') or e.get('panel') == 'anchor':
                continue
            n, cls = e.get('name') or '', e.get('classes') or []
            hit = [w for w in WANT if w == n or w in cls or (w in n)]
            if not hit:
                continue
            s = e.get('screen') or e['bounds']
            print('  %-26s op %.2f %-60s %s' % (hit[0], e.get('opacity') or 0, str(t).replace('\n', ' | ')[:60],
                                               [round(v) for v in s]))


if __name__ == '__main__':
    main()
