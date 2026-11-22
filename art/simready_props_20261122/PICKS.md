# SimReady cherry-pick (22 Nov 2026)

21 of the 72 catalogue assets; 365.8 MB as source packages. All declare CC-BY-4.0: credit each in
`Art/THIRD_PARTY_LICENSES.txt`. Placements are proposals until checked against colliders, routes and captures.

| Asset | Runtime LOD0 | Weathering | Place | Pinned source | MB |
| --- | ---: | --- | --- | --- | ---: |
| `concrete_barrier` | 600 | concrete | West Gate road chicane, range machine lane (3 m long, too big for the 2 m sandbag slots) | `NdotLight/SimReady_Assets@7f0d3a26/concrete_barrier` | 12.55 |
| `h_frame_scaffolding` | 9,000 | steel | Salvage rubble breach, one perimeter-wall collapse repair | `NdotLight/SimReady_Assets@63fb6fcc/h_frame_scaffolding` | 29.48 |
| `signal_tower` | 3,000 | paint | Node 07 dock, West Gate portal | `NdotLight/SimReady_Assets@4ad7c03e/signal_tower` | 15.42 |
| `gas_cylinder` | 3,500 | paint | Repairs forge, Salvage welding corner | `NdotLight/SimReady_Assets@8e4d7bbb/gas_cylinder` | 17.65 |
| `fire_extinguisher` | 3,500 | paint | Salvage pillar, Repairs, range service apron | `NdotLight/SimReady_Assets@821750e8/fire_extinguisher` | 13.60 |
| `anvil` | 3,000 | steel | Repairs canopy | `NdotLight/SimReady_Assets@2262c379/anvil` | 10.28 |
| `handheld_welding_shield` | 2,500 | paint | Repairs, range welding cart | `NdotLight/SimReady_Assets@82d0aa2f/handheld_welding_shield` | 17.41 |
| `workbench_trolley` | 8,000 | paint | Range drone service apron, Salvage | `NdotLight/SimReady_Assets@bdc6b6e6/workbench_trolley` | 24.61 |
| `red_metal_toolbox` | 3,500 | paint | Torr's post, range repair bench | `projectsim/simready-assets@e66d6c37/red_metal_toolbox` | 2.48 |
| `stackable_parts_bin` | 2,000 | plastic | Salvage and Relay Works shelves | `projectsim/simready-assets@e970e852/stackable_parts_bin` | 3.27 |
| `pegboard` | 3,000 | paint | Behind Brann's bench | `NdotLight/SimReady_Assets@c680339f/pegboard` | 5.41 |
| `crowbar` | 1,200 | steel | Salvage skip, Berms scrap heaps | `NdotLight/SimReady_Assets@f6060e02/crowbar` | 7.38 |
| `shovel` | 2,500 | steel | Hydroponics compost, gate bastion wall foot | `NdotLight/SimReady_Assets@e1ed7dae/shovel` | 17.70 |
| `wheelbarrow` | 7,000 | paint | Hydroponics yard, Salvage breach | `NdotLight/SimReady_Assets@306bfe7a/wheelbarrow` | 34.18 |
| `platform_dolly` | 5,000 | paint | Node 07 bays, market unloading | `NdotLight/SimReady_Assets@f5010078/platform_dolly` | 20.10 |
| `attached_lid_tote` | 3,000 | plastic | Node 07, Berms waystation | `ForgeCAD/simready-assets@2bf134c5/attached_lid_tote` | 12.98 |
| `hard_equipment_case` | 5,000 | plastic | Berms strongbox sites, Tamsin | `projectsim/simready-assets@75c98680/hard_equipment_case` | 28.91 |
| `storage_locker_double_bench_b01` | 8,000 | paint | West Gate Warden post | `nvidia/simready-assets@653d91e1/storage_locker_double_bench_b01` | 18.62 |
| `wooden_shelving_worn` | 5,000 | wood | Basic General back wall, Nadje's stall | `projectsim/simready-assets@c48a2a4c/wooden_shelving_worn` | 27.31 |
| `industrial_pipe_valve` | 6,000 | steel | Air + Water filter bank, ration taps | `projectsim/simready-assets@02b701df/industrial_pipe_valve` | 44.88 |
| `metal_lunch_box` | 2,000 | paint | Container home table, Repairs rest stool | `projectsim/simready-assets@4cf06c71/metal_lunch_box` | 1.59 |

Left out:

- Already in Ward: drum, jerrycan, pallet, rack, ladder, hand tools on the Steady Hands bench.
- M-XR: the canteen records a mesh-provenance gap, the FETRA trolley is a named commercial product.
- Respirator: on sight it is a white medical mask, wrong for Ward.
- Machine guard: the source panels have broken fan shading.
- Too small to read as clutter at 30k triangles: bearings, hinges, relays, connectors, calipers.

Before install: look at every pick for real logos, labels or text and remove them.

The branch's `fetch_simready.py` sends `Ashfall-SimReady-Pipeline/1.0` as its User-Agent to Hugging Face:
use a generic client name if it is ever run.
