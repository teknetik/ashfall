> Current programme status: this isolated proposal was integrated into saved districts-r3b. The draft history below remains intact; current source/native/performance/installed state is in [the programme ledger](../ward_city_expansion_20261128/ZONE-LEDGER.md) and [evidence](../../unity/evidence/districts/20261128/README.md).

# Works repair yards — isolated source draft, 28 November 2026

Assigned by Area 5/all-zones lead `01a221da-f0a2-75c3-b0bf-cdd36ff46e61`, under Carl's verified cross-session district-completion authorization. The lead now owns serial scene/build/GPU work following oasis release. This planner owns only this source folder and the remaining-zone planning references. **No Works geometry has been executed, imported, installed, visually reviewed or native-tested.**

Read the [remaining-zone plan](../ward_city_expansion_20261128/remaining-zones-plan.md), [coordination](../ward_city_expansion_20261128/COORDINATION.md) and lead's current handoff before doing anything in Unity. The inherited baseline was oasis-r5 with all four Courts; source scene hash at survey was `abf3a2ff24ca3a7db678227252e6d78b67f21bcd7a46846b4450129605d19cf7`. Recheck current source because the lead is now integrating. No scene ownership is implied by this draft.

## Functional and spatial brief

A compact **18 × 22 m** first repair/fabrication yard at **X 126…144, Z −62…−40**, east of the existing Courts and south/southeast of Karaveen. This is the sampled lower pocket beyond the ridge, not a fifth housing strip. Buildings are short repaired work structures, with a single walk-in repair room and a substantially open shade bay. The existing core Nanofab 2 remains Ward's one working nanofab; no new fabrication/trade system, recipe, vendor, actor or vehicle behavior is included.

Proposed yard floor is **Y 1.2**. North service landing is **Y 1.8**, joined by a 5 m ramp. Basin samples in the candidate pocket span approximately Y −0.48…1.91, so a supported floor/graded shoulder plus limited high-point trim is required. Merely adding a render slab cannot establish a safe site. Preserve the natural rise to the west and the existing Area 4 tall eastern/southern retaining runs. Do not flatten the whole ridge or restore an older Basin mesh.

| Assembly | Proposed bounds and use |
| --- | --- |
| `WalkInRepairShop` | X 127…135.5 / Z −61…−55, floor 1.2, roof Y 5.1…5.4. North-facing real opening X 129.25…133.25, clear Y 1.2…4.8. Two-sided worn masonry base, salvage cladding, supported patched corrugated roof, rear workbench with shelf and visible legs, interrupted skylight, downpipe. |
| `OpenRepairShade` | X 138…143 / Z −56…−45, floor 1.2, roof Y 4.7…5.0. West, north and south are open; low east bumper rails. Six salvaged posts, three supported roof beams, purlins, roof patches and a supported repair table. |
| `BrokenWorkshopRemnants` | Three short broken runs near X 126.35 / Z −60.5…−56.6, heights 0.7…1.65 above floor, with gaps. These are remnants of an older workspace, not an enclosing district wall. |
| Open work island | Stock rack, returned cases, blue drum, tied tarp stock and hand truck near X 127.5…129.5 / Z −46.7…−51.2. Purposeful off-wall stock, separate from main passage. |
| Rest / small oasis pocket | Bench, drinking reserve and planted trough in the southeast, around X 140.4…142.5 / Z −60.7…−58.2. Local weeds and windblown material collect at work islands and broken footing; the workshop is not uniformly green. |

## Proposed access grades

[layout-draft.json](layout-draft.json) is the exact machine-readable plan. Every route point is `[X,Y,Z]`, not an X/Z-only line silently assumed to be flat. These are proposed walking grades, not measured installed road profiles.

- **Karaveen south → Works:** `(80,0,−28)` → `(80,.4,−34)` → `(86,1.0,−38)` → `(92,2.0,−41)` → `(98,2.65,−41)` → `(106,1.65,−41)` → `(114,1.35,−42)` → `(122,1.35,−42)` → `(126,1.8,−42)` → `(132,1.8,−42)`, proposed clear width **3.6 m**. The raised middle skirts the sampled crest around X 94…100; it stays north of the existing Courts boundary. Full-width support, joining surfaces and old boundary clearance require actual survey.
- **Courts northeast → Works:** `(108,0,−51)` → `(110,0,−51)` → `(113,.6,−51)` → `(116,1.15,−46)` → `(122,1.35,−46)` → `(126,1.8,−42)`, proposed clear width **3.2 m**. The route now crosses normally through the wall before turning north, keeping its full road ribbon inside the proposed Z −53.1…−48.9 opening. The earlier immediate oblique turn did not fit that breach. A small visible-terrain cut is required outside the threshold; see the source review. Keep its north lane floor Y 0 and test the complete threshold. This opening is in the shorter northeast end, not the higher retaining runs farther south.
- **Landing → yard:** `(132,1.8,−42)` → `(134.5,1.2,−46.3)`, clear width **3.2 m**. The main internal route turns to X 136.7 and passes between workshop and open shade. A separate T approach reaches the actual north doorway at X 131.3; it must remain walk-in.

Maximum proposed segment grade is **20%** (about 11.3°), on the straight Courts rise outside the wall. A complete grade is not proof of capsule movement: validate blend at each break, support width, apron edges, adjacent wall clearance and both travel directions. Add safe repaired retaining/guard edges where the road is raised; required structural retention is different from a new district-dividing enclosure.

## Source files and checks actually performed

- [layout_works.py](layout_works.py) is a CPU-only builder. It writes `layout-draft.json` and [source-layout-audit.json](source-layout-audit.json) only in this folder. All **33** prop IDs resolve to existing StreetDressing catalogue records. A conservative 2D radius-versus-reserved-approach audit reports **zero overlaps** after moving the rest approach endpoint. It checks neither architecture nor live collision.
- [audit_access.py](audit_access.py) compares the three external access/landing ribbons independently with the already saved 2 m Basin grid. Following the corrected wall crossing, [access-terrain-audit.json](access-terrain-audit.json) records **49 / 16 / 5** known Basin samples respectively. Karaveen and landing ribbons have no sampled exceedances; the Courts ribbon now has **three required terrain cuts**, maximum **0.2763 m** at X 112 / Z −52. This supersedes the earlier zero-exceedance result for the rejected oblique crossing. The grid does not contain every triangle, existing raised floor, obstacle or edge, so the exact cutting/support envelope still requires continuous final survey.
- [author_works.py](author_works.py) is original, **unexecuted** Blender authoring source using the existing `ward_masonry` API and existing cleanup helper. Its Python syntax was parsed successfully. It has not been imported into Blender or run for export. No `.blend`, GLB, model audit or captures exist yet.
- The layout includes an explicit `collision_contract` with separate wall jambs/header, floor, bench, posts and remnant proxies. It deliberately omits yard/ramp support and affected existing boundary/terrain changes. **Never install a single aggregate solid collision box over the walk-in shop or open repair bay.** Reused prefab colliders require their own measured fit.
- [SOURCE-REVIEW.md](SOURCE-REVIEW.md) and [source-review-data.json](source-review-data.json) record the subsequent review against the lead's live Unity survey. The wall still blocks the Courts route; all **99** sampled points east of X 110 lack physics hits. Survey coverage stops at Z −52, so it does not clear the rear yard or workshop. Source helper/signature checks found no unresolved globals or binding errors, but this is not Blender execution.

The staged architecture script's intended output is `staged-models/{WalkInRepairShop,OpenRepairShade,BrokenWorkshopRemnants}_LOD{0,1}.glb`, a collection/dependency library `works-source.blend`, and `authored-source-audit.json`, all inside this isolated folder. It does not write into `Assets`, mutate Unity or overwrite the currently open Blender file. It refuses to reuse existing `WorksDraft_` collections instead of deleting another iteration. Export/model/UV/material checks run only when the owner actually executes it.

Existing shared material names include `VH_Ashlar`, `VH_AshlarRough`, `VH_Mortar`, `VH_PodiumSlab`, `VH_Steel`, `VH_PaintedSteel`, `WS_Deck`, `WS_CladTeal` and `WS_ContainerRust`. The geometry shares Ward's existing materials/provenance, not new texture downloads or paid generation. New meshes still need correct Unity material remapping, material order, visual inspection and stable derived GUIDs on installation. Model coordinates are Unity world metres, intended for identity installation; do not translate them a second time.

## Integration work still required from the lead

1. Confirm current actual source and reserved Karaveen interface; resurvey new and existing colliders/floors continuously across both links. Reconcile ownership of all existing terrain derivative meshes before changing a sample or trim.
2. Resolve bounded road grades, north landing support, exposed edges, the Area 4 east-end opening and low yard foundation. The route code is a proposal and does not generate construction or colliders. Use scoped derivatives and a recovery record; no old whole-scene restore or blanket wall disabling.
3. Run the source only in the lead's serial capped Blender slot after fit is accepted; visually inspect geometry, joins, normals, roof support, open room, materials, UV detail and LOD silhouette. No quality/triangle cost is claimed before that execution.
4. Fit/revise props by actual rendered/physics bounds and table support; keep the 2 m yard spine, open west bay and door approach. Audit all floor sand/plant/decal heights against the final chosen Y values. New road skirts must not hide feet or create decorative collision steps.
5. Add proportionate wear/papers/utility detail and night readability through the existing material/light system. No new lights are authored here; determine actual need from native day/night views rather than cloning many pools. No extra residents or active mechanics are implied.
6. Perform the current programme's source compile, saved/reopened clearance, real-input bidirectional links/room walk and matched native performance/old-loop checks under existing locks/guards. Retain oasis/Area 4 hitches, texture/default-High/hill limits, and all failed attempts. This source draft adds no fresh gameplay or performance certification.

Only the lead may integrate/run shared jobs. Dawn only; no commits, push, deploy, Day work, paid spend or global configuration changes. All Kanban operations explicitly use `board="Ashfall"`; no Kanban tool is exposed in this chat.
