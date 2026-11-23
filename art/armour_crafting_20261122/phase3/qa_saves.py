#!/usr/bin/env python3
"""QA saves made for players past the vest order say so (armour phase 3).

  python3 art/armour_crafting_20261122/phase3/qa_saves.py [--root REPO_OR_COPY] [--check]

The native checks write saves in the old format: an order id and index, no `completed`. Since phase 3, the game reads
such a save as older than the vest order and plays that order first, which is right for players and wrong for a check
that sets up someone further on. Each of these saves gets `completed`: every order before its id in the current list,
the vest order included. Saves on Steady Hands (index 0) are left alone: nothing comes before them.
Idempotent; stops if a line is not in a form it knows.
"""
import argparse
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ORDERS = ['order_steady_hands', 'order_nothing_off_the_shelf', 'order_kit_helmet', 'order_kit_arms', 'order_kit_hands',
          'order_kit_legs', 'order_long_arm', 'order_plate_carrier', 'order_keep_charge', 'order_bore_true',
          'order_depot_foreman', 'order_mark_two']
FILES = ['unity/tools/showcase_qa.py', 'unity/tools/check_rifle_quest.py', 'unity/tools/check_next_level_enemies.py',
         'unity/tools/check_field_supply_native.py', 'unity/tools/check_gunner_separation.py']
PAT = re.compile(r"'orders': \{'index': ([\w]+), 'id': '(\w+)', ")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=pathlib.Path, default=HERE.parents[2])
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    out, changed = {}, []
    for rel in FILES:
        text = (args.root / rel).read_text()
        found = list(PAT.finditer(text))
        if not found:
            sys.exit('%s: no orders save found' % rel)

        def fix(m):
            oid = m.group(2)
            if oid not in ORDERS:
                sys.exit('%s: unknown order %s' % (rel, oid))
            done = ORDERS[:ORDERS.index(oid)]
            return m.group(0) + "'completed': %r, " % done
        new = text
        if any("'completed':" not in text[m.end():m.end() + 16] for m in found):
            new = PAT.sub(lambda m: m.group(0) if text[m.end():m.end() + 13] == "'completed': " else fix(m), text)
        if new != text:
            out[rel] = new
            changed.append(rel)
    for rel in changed:
        print(('would change ' if args.check else 'changed ') + rel)
    if args.check:
        sys.exit(1 if changed else 0)
    for rel in changed:
        (args.root / rel).write_text(out[rel])
    print('%d file(s) changed' % len(changed))


if __name__ == '__main__':
    main()
