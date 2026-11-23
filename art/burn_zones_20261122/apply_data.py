#!/usr/bin/env python3
"""Burn zones data patch: raw salvage, Brann's processing recipes and the loot tables. Idempotent; leaves other rows be.

  python3 art/burn_zones_20261122/apply_data.py [--check]
"""
import importlib.util, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('berms_data', ROOT / 'art/berms_progression_20261122/apply_data.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)   # its YAML emitters and list surgery

D = json.loads((HERE / 'layout.json').read_text())
ITEMS = [dict(id=i['id'], name=i['name'], desc=i['text'], buy=0, sell=i['sell'], tags=i['tags'], stack=i['stack'], exclude=1,
              rarity=i['rarity'], sellOnly=0, icon=i['icon'], kg=i['kg']) for i in D['items']]

def recipe(i):
    short = i['id'][4:]
    verb = dict(servo_cluster='Free the servos', slag_billet='Break down slag', cable_bundle='Draw down cable',
                nanite_crust='Purge bloom crust', refractory_tile='Press ceramic plate', fab_core='Open fab core')[short]
    inputs = [P.I(i['id'], 1)] + [P.I(k, n) for k, n in i['also'].items()]
    electrical = short in ('cable_bundle', 'nanite_crust', 'fab_core')
    return P.recipe('recipe_process_' + short, verb, i['to'], inputs, [P.U('acquireItem', i['id'])], 0, i['seconds'],
                    'Bring this back from a burn zone in the Outer Berms.', outQty=i['count'],
                    skill='electronics' if electrical else 'engineering', xp=4, skillUse=0.5)

TABLES = {
    'loot_cinder_hound': [P.L('med_biogel', 1, 1, 0.3, 3), P.L('padded_liner', 1, 1, 0.3, 4), P.L('nanite_residue', 1, 2, 0.5, 2)],
    'loot_berms_scavenger': [P.L('scrap_alloy', 1, 2, 1), P.L('copper_filament', 1, 2, 0.6, 2), P.L('propellant_tin', 1, 1, 0.4, 3),
                             P.L('med_dressing', 1, 1, 0.35, 3), P.L('strap_webbing', 1, 1, 0.3, 3)],
    'loot_burn_cinderline': [P.L('droid_servo_damaged', 1, 2, 1), P.L('copper_filament', 2, 4, 1), P.L('scrap_alloy', 2, 3, 1),
                             P.L('salvaged_chest_plate', 1, 1, 0.6, 2), P.L('med_dressing', 1, 1, 0.5, 2)],
    'loot_burn_bloomworks': [P.L('micro_capacitor', 2, 3, 1), P.L('nanite_residue', 4, 8, 1), P.L('nanoweave_backing', 1, 1, 0.7, 1),
                             P.L('lattice_shard', 1, 1, 0.3, 3), P.L('med_biogel', 1, 1, 0.5, 2)]}

def emit_table(t):
    return [f"id: {t['id']}", *P.obj_list('', 'entries', t['entries'], P.emit_loot_entry)]

def main():
    P.CHECK = '--check' in sys.argv
    city_path = os.path.join(P.A, 'Data/CityCatalog.asset'); craft_path = os.path.join(P.A, 'Data/Crafting/WardCrafting.asset')
    city, craft = P.read(city_path), P.read(craft_path)
    before = ('\n'.join(city), '\n'.join(craft))
    known = {l[len('  - id: '):] for l in city if l.startswith('  - id: ')} | {i['id'] for i in D['items']}
    used = {e['itemId'] for t in TABLES.values() for e in t} | {i['to'] for i in D['items']} | {k for i in D['items'] for k in i['also']} \
        | {s['piece'] for z in D['zones'] for s in z['salvage'] if not s['piece'].startswith('loot_')}
    if used - known:
        print('unknown item ids:', sorted(used - known)); return 1
    start, end = P.list_span(craft, 'lootTables')
    for lo, hi in reversed(P.entries(craft, start, end)):
        if craft[lo] == '  - id: loot_cinder_skink':   # 22 Nov: the wildlife became hounds (Carl)
            del craft[lo:hi]
    P.upsert(city, 'items', P.group(ITEMS, P.emit_item), 'id')
    P.upsert(craft, 'recipes', P.group([recipe(i) for i in D['items']], P.emit_recipe), 'id')
    P.upsert(craft, 'lootTables', P.group([dict(id=k, entries=v) for k, v in TABLES.items()], emit_table), 'id')
    after = (P.write(city_path, city), P.write(craft_path, craft))
    print(('would change' if P.CHECK else 'changed') if after != before else 'already applied')
    return 0

if __name__ == '__main__':
    sys.exit(main())
