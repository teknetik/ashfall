# Area 5 — Karaveen arrival and trade, 28 November 2026

Read `../../AGENTS.md`, `../../lore.md`, `../../unity/EDITING.md` and
`../ward_city_expansion_20261128/COORDINATION.md` first. The coordination file
preserves Carl's direct human authorization, the saved original district diagram,
participant identities, ownership rules, latest scrap/broken-wall art direction,
the all-zones objective and remaining zone checklist.

## Start Area 5, outside the living quarters

**This is Karaveen, not a fifth housing court.** The approved functional diagram
places arrival/trade east of the existing Market core through the **East Gate**,
with Freight to the north and Works to the south. The established Courts connect
to Works; Growers north of the core connects to Freight. Survey these real
interfaces before fixing positions. Preserve and integrate all four existing
areas. Keep internal dividing walls minimal; remaining internal walls should
look dilapidated, broken and patched, not pristine compound boundaries.

Begin now with read-only saved-scene/terrain/asset planning while the active
oasis/wall session finishes its owned scene/build work. Obtain its explicit
release or agreed handoff before shared-scene changes, Editor/GPU jobs or build
promotion. Its status file is
`../ward_city_expansion_20261128/wall-session-status.md`; original thread is
`01a2215f-95d8-7a93-9790-927b72e15fc7`. Carl has authorized task-related
coordination and replies across these sessions; refer to the original human
message in origin chat `01a21dee-b071-7803-a7fc-3825bfacb674` if required.

Take a fresh protected-state/dirty-status/scene/package snapshot after handoff.
Do not restore seedcourt-r2's old scene over oasis work. The baseline requested
by Carl is the four-area seedcourt-r2 delivery; the live checkout also includes
his subsequent wall-removal, food/garden and oasis improvements. Preserve both.

## Current source and baseline

Use `/home/teknetik/code/ao2` on Dawn, existing dirty
`codex/ward-residential-greybox`, HEAD
`29539c3edde2531f903a53822dea12da501db4ff`. No new checkout, branch switch,
reset, clean, old whole-scene restore, commit, push or Day deployment.

Installed four-area delivery: `unity/AthenHill/Builds/batch-final-20261127`,
**seedcourt-r2**. Verify its current identity after the active owner completes:

- `art/ward_area4_20261128/README.md`, `REVIEW.md`, `production-ledger.json`, survey.
- `unity/evidence/area4/20261128/README.md`, `HITCH-REVIEW.md`, `qa-infrastructure.md`
  if present, and `build/installed-build.json`.
- `art/ward_oasis_20261128/README.md`, current owner status and final evidence.
- Earlier Area 3, Area 2 and original residential source/evidence linked in AGENTS.
- Reuse catalogue, four original-alpha imagegen posters and exact prompts:
  `art/ward_residential_weathering_20261127/README.md`.

All four housing terraces have top Y 0 and Z −86…−45:

| Area | X extent | Owned root |
| --- | --- | --- |
| 1 south homes | −30…16 | Ward residential greybox (20261127), with separate finish/household/resident/weathering layers |
| 2 repair court | 16…60 | Ward east repair court (20261127) |
| 3 cistern lane | 60…86 | Ward cistern lane (20261128) |
| 4 seed/potting court | 86…110 | Ward seed court (20261128) |

Common linking streets are Z −51/−83. The original two links back to the core
are X −22 and X 10.5 at Z −45. All existing rooms/loops must stay usable.
The current oasis root is **Ward oasis food and gardens (20261128)**: source
owns food stalls, much more planting, two birches, facade repairs, a repaired
phase-1 entrance boundary and removal of both skins of the phase-1/2 divider.
Read its current final state rather than re-running its installer.

East Gate is the **+X spawn arches**, city faces near X 46.821, outer faces near
X 49.183, two arches around Z 0/12 (`art/gate_names_20261119/README.md`).
The old QA id `west_gate` still refers to these spawn arches; preserve stable
IDs. The real player-facing West Gate is by the market, −X, toward Outer Berms.
Karaveen should connect through the actual East Gate, not merely attach to the
far eastern end of the residential strip. Author a deliberate walkable gate/
street interface if the current gate closure prevents access; preserve spawn,
guards, original city loop and boundary integrity, recording all changes.

## Karaveen design brief and delivery

Survey the current +X core/gate surroundings and terrain outside housing. The
diagram is not a measured rectangle or proof of flat ground. Identify parcel
levels, retained walls, collisions, arrival route, gates, skyline and future
north/south connectors. Choose a compact first playable arrival/trade district
that can grow toward Freight/Works without repeating enclosed housing courts.

Use Karaveen lore: resilient wandering traders linking outposts, caravan goods,
salvaged carts, packing/unloading, shade and exchange. Aim for a clear arrival
yard, sheltered trade fronts, repair/packing/stock pockets, resting space and
readable through streets. Cargo, worn textiles, patched awnings, salvage,
public papers and living oasis planting should explain use. Place purposeful
groups in open space as well as along fronts. Mixed repairs, broken wall
remnants and wear should show neglect and skirmishes without inventing new
faction history or a civil-war origin for the Fall.

Build a connected greybox, review scale at pedestrian height, finish architecture/
materials and dress the district, then verify and deliver an installed local
player retaining everything that precedes it. Keep ordinary editable source,
prefabs, saved scene, owned root/layers, GUIDs and scoped rollback. Preserve raw
sources/licences and before/after proof. Decorative trade/freight/farm fixtures
must not be described as new working vendors, vehicles, production or quests.
No broad Meshy replacement, new game systems or population simulation now.

## Qualification and operations

Area 4 compile 269/233/102; reopened clearance 871. Native new/installed
traversal 98/98, Area 3 101/101, Area 2 119/119, original households/residents
92/92, original connections 29/29, city/range 10/10. No new full Edit Mode result.
Its day route was 66.83 FPS. Initial night 60.50 FPS includes 22 >100 ms frames
to 228.396 ms, cause unproven; clean repeats do not erase them. The unchanged
baseline also has gate hitch clusters to 257.595/234.784 ms. Retain Area 3's older
276.19/200.92 ms clusters, the daylight hill regression and default-budget High
limits. All detail is in the linked records. Current wall/oasis qualification
is actively addressing full-texture operation; inherit its final findings.

Working performance direction: steady 30 FPS on RTX 3060, aiming higher, visual
detail and responsive, consistent pacing. Keep actual p50/p95/p99/max, >100 ms
counts, settings, hardware and real-player memory-pressure data. Old 3,072 MB QA
budgets describe those older runs, not unrestricted shipping High approval or
permission to hide a new texture downgrade. No shipping graphics/API changes
without current authority. Use proportionate combined-batch native verification,
including day/night movement, gates, old areas, affected core verbs and installed
path identity. Do not erase failures with clean repeats.

Current ops: `~/.local/state/ward-programme/area4-20261128/` and the active
`oasis-20261128/`. Ask the owning session for the latest corrected wrappers and
guards, not only old copies. One Unity/Blender/native job at a time under shared
locks and capped scopes; watchdog stays active. Native QA private display/home/
saves/input only. A healthy Unity MCP server is not proof of Editor access:
check health/resources/intended AthenHill instance and a read-only query first.
The MCP endpoint was active at handoff; do not launch duplicates or another
Editor while the current owner is running native jobs. Blender availability is
a live check, not a permanent failure. No system resets or unguarded jobs.

Use existing kits and authored Blender geometry first. New 3D generation/rigging
prefers Rodin through fal under actual standing spending authority; the former
$15 first-resident allowance is not a new unlimited district budget. Reuse the
four imagegen paper designs. Wider Meshy replacement is a later task. Hindsight
recall still fails for −$0.03 balance; do not auto-top-up. Every Kanban operation
explicitly uses **board="Ashfall"**; no Kanban tool was exposed at handoff.

## Continue after Area 5 — do not stop at one zone

You are also the all-zones lead requested by Carl while he is away. Coordinate
with the read-only remaining-zone planner in thread
`01a22160-1543-7090-a341-2a5d48babda0`; its output is
`../ward_city_expansion_20261128/remaining-zones-plan.md`.
Complete Karaveen first, then Freight, Works and Growers in the surveyed order
that best serves the diagram's links, keeping the core and four housing areas.
Use independent preparation in parallel, but a single shared-scene/build owner.
Update the coordination ledger and verify successor sessions actually start if
a fresh context is needed. Carry Carl's original human authorization/diagram,
current source/package identity, ownership release, tests/limits and next steps
into each handover. The bounded final objective is connected, playable, dressed
districts with honest combined verification; continue until that is achieved
or a genuine external/user-only blocker prevents further safe progress.
