#!/usr/bin/env python3
"""Markdown penetration table from check.json (piece vertices inside the deformed body / deepest mm, per pose).
Usage: python3 table.py [check.json]"""
import json, sys
c = json.load(open(sys.argv[1] if len(sys.argv) > 1 else '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/check.json'))
P = c['poses']; poses = list(P); items = list(next(iter(P.values())))
for key, title in (('body', 'inside the body: vertices / deeper than 3 mm / deepest mm'),
                   ('under_carrier', 'under the plate carrier (vertices within 6 cm of skin with carrier cloth further out)')):
    print(f'\n{title}\n')
    print('| Piece | ' + ' | '.join(poses) + ' |'); print('|---' * (len(poses) + 1) + '|')
    for it in items:
        row = []
        for p in poses:
            r = P[p][it][key]
            row.append(f"{r['inside']}/{r['deeper_3mm']}/{abs(r["worst_mm"]):.0f}" if isinstance(r, dict) else str(r))
        print(f'| {it} | ' + ' | '.join(row) + ' |')
print('\nsocket drift off the skinned surface, max mm over the sockets\n')
print('| Piece | ' + ' | '.join(poses) + ' |'); print('|---' * (len(poses) + 1) + '|')
for it in items:
    print(f'| {it} | ' + ' | '.join(str(max([v for v in P[p][it]['socket_off_surface_mm'].values() if v is not None], default='-')) for p in poses) + ' |')
