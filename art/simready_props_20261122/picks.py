"""The cherry-pick: id -> (runtime LOD0 triangle budget, weathering preset, where it goes). `python3 picks.py` writes PICKS.md."""
PICKS = {
    'concrete_barrier': (600, 'concrete', 'West Gate road chicane, range machine lane (3 m long, too big for the 2 m sandbag slots)'),
    'h_frame_scaffolding': (9000, 'steel', 'Salvage rubble breach, one perimeter-wall collapse repair'),
    'signal_tower': (3000, 'paint', 'Node 07 dock, West Gate portal'),
    'gas_cylinder': (3500, 'paint', 'Repairs forge, Salvage welding corner'),
    'fire_extinguisher': (3500, 'paint', 'Salvage pillar, Repairs, range service apron'),
    'anvil': (3000, 'steel', 'Repairs canopy'),
    'handheld_welding_shield': (2500, 'paint', 'Repairs, range welding cart'),
    'workbench_trolley': (8000, 'paint', 'Range drone service apron, Salvage'),
    'red_metal_toolbox': (3500, 'paint', "Torr's post, range repair bench"),
    'stackable_parts_bin': (2000, 'plastic', 'Salvage and Relay Works shelves'),
    'pegboard': (3000, 'paint', "Behind Brann's bench"),
    'crowbar': (1200, 'steel', 'Salvage skip, Berms scrap heaps'),
    'shovel': (2500, 'steel', 'Hydroponics compost, gate bastion wall foot'),
    'wheelbarrow': (7000, 'paint', 'Hydroponics yard, Salvage breach'),
    'platform_dolly': (5000, 'paint', 'Node 07 bays, market unloading'),
    'attached_lid_tote': (3000, 'plastic', 'Node 07, Berms waystation'),
    'hard_equipment_case': (5000, 'plastic', 'Berms strongbox sites, Tamsin'),
    'storage_locker_double_bench_b01': (8000, 'paint', 'West Gate Warden post'),
    'wooden_shelving_worn': (5000, 'wood', "Basic General back wall, Nadje's stall"),
    'industrial_pipe_valve': (6000, 'steel', 'Air + Water filter bank, ration taps'),
    'metal_lunch_box': (2000, 'paint', 'Container home table, Repairs rest stool'),
}

# id -> [(material name contains, sRGB colour, amount)]. Amount 1 also drops that material's normal map (printed text).
REPAINT = {
    'concrete_barrier': [('', (150, 132, 108), .40)],
    'machine_guard': [('yellow', (150, 112, 48), .7), ('omniglass', (92, 86, 76), .9), ('pp', (70, 64, 56), .6)],
    'signal_tower': [('signal_tower', (112, 100, 84), .5), ('light_', (96, 74, 48), .75)],
    'gas_cylinder': [('grey', (78, 92, 70), .85), ('blue', (92, 60, 44), .8)],
    'fire_extinguisher': [('glass', (70, 66, 58), 1.0), ('rubber', (30, 28, 26), 1.0), ('steel', (112, 42, 32), 1.0)],
    'workbench_trolley': [('abs', (84, 88, 68), .85), ('pvc', (84, 88, 68), .85), ('pu', (60, 42, 34), .8), ('aluminum', (96, 90, 80), .4)],
    'red_metal_toolbox': [('2e3a0906', (104, 44, 32), .8)],
    'stackable_parts_bin': [('', (62, 78, 84), .85)],
    'pegboard': [('', (104, 94, 76), .85)],
    'crowbar': [('', (62, 52, 44), .55)],
    'shovel': [('wood', (112, 86, 60), .55)],
    'wheelbarrow': [('green', (78, 84, 62), .75), ('hdpe', (84, 88, 64), .85)],
    'platform_dolly': [('pp', (86, 88, 72), .85), ('tpu', (54, 42, 36), .85)],
    'attached_lid_tote': [('label', (92, 88, 70), 1.0), ('plastic', (92, 88, 70), .85)],
    'storage_locker_double_bench_b01': [('metal__painted', (82, 88, 70), .7)],
    'metal_lunch_box': [('ac49504a', (96, 98, 78), .7)],
}

if __name__ == '__main__':
    import json, pathlib
    H = pathlib.Path(__file__).resolve().parent
    S = json.loads((H / 'source-sizes.json').read_text())
    total = sum(S[k]['bytes'] for k in PICKS)
    L = ['# SimReady cherry-pick (22 Nov 2026)', '',
         f'{len(PICKS)} of the 72 catalogue assets; {total / 1e6:.1f} MB as source packages. All declare CC-BY-4.0: credit each in',
         '`Art/THIRD_PARTY_LICENSES.txt`. Placements are proposals until checked against colliders, routes and captures.', '',
         '| Asset | Runtime LOD0 | Weathering | Place | Pinned source | MB |', '| --- | ---: | --- | --- | --- | ---: |']
    for k, (t, p, w) in PICKS.items():
        L.append(f"| `{k}` | {t:,} | {p} | {w} | `{S[k]['src']}` | {S[k]['bytes'] / 1e6:.2f} |")
    L += ['', 'Left out:', '',
          '- Already in Ward: drum, jerrycan, pallet, rack, ladder, hand tools on the Steady Hands bench.',
          '- M-XR: the canteen records a mesh-provenance gap, the FETRA trolley is a named commercial product.',
          '- Respirator: on sight it is a white medical mask, wrong for Ward.',
          '- Machine guard: the source panels have broken fan shading.',
          '- Too small to read as clutter at 30k triangles: bearings, hinges, relays, connectors, calipers.', '',
          'Before install: look at every pick for real logos, labels or text and remove them.', '',
          "The branch's `fetch_simready.py` sends `Ashfall-SimReady-Pipeline/1.0` as its User-Agent to Hugging Face:",
          'use a generic client name if it is ever run.']
    (H / 'PICKS.md').write_text('\n'.join(L) + '\n')
    print(len(PICKS), 'picks', round(total / 1e6, 1), 'MB')
