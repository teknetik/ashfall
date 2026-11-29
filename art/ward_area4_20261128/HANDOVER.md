# Ward expansion — Area 4 handover, 28 November 2026

Carl has requested **“area 4?”**, continuing the established fresh-chat expansion
workflow. Start Area 4 now: survey current adjoining terrain and street connections,
choose the strongest contiguous site if no newer district plan assigns one, state
that assumption, and continue through playable greybox, architectural/material
finish, purposeful lived-in dressing, review and native verification. Do the work;
no planning-only stop or routine permission loop is needed.

## Current source and installed baseline

Use Dawn, `/home/teknetik/code/ao2`, the existing dirty
`codex/ward-residential-greybox` checkout, HEAD
`29539c3edde2531f903a53822dea12da501db4ff`. Preserve all unrelated and uncommitted
HUD, bench, audio and art work. Do not switch/reset to main, create a fresh worktree,
clean the checkout or replace the scene from an old backup.

Read current `AGENTS.md`, `lore.md`, `unity/EDITING.md`, then:

- `art/ward_area3_20261128/README.md`, `REVIEW.md`, `production-ledger.json`, `survey/`.
- `unity/evidence/area3/20261128/README.md`, `HITCH-REVIEW.md`, `qa-infrastructure.md`.
- `unity/evidence/area3/20261128/build/installed-build.json` for exact package identity.
- Earlier area source/recovery records in `art/ward_next_area_20261127` and
  `art/ward_residential_{greybox,dressing,weathering}_20261127`.

**Use cistern-r4**, the one installed player at
`unity/AthenHill/Builds/batch-final-20261127/AthenHill.x86_64`. It contains Areas
1, 2 and 3. Earlier handovers naming repaircourt-r3 or accumulation-r3 are dated
predecessors. The Area 3 HANDOVER.md was written before Area 3 construction; its
baseline is historical. This Area 4 handover and Area 3's final README/evidence
are the current continuation record.

On checking for Area 4, the saved scene matches cistern-r4's qualified SHA-256:
`631a80927e6559f6552e5c85a8b8f74e5cbed8e84a9ff67524b90540f0e66e89`.
No Unity Editor, Blender or AthenHill player process was running. The Area 3 chat
is complete/inactive; this handoff chat will not edit the scene or run GPU jobs.
The watchdog is active. A private X5 socket exists while ward-qa-xwayland.scope
is inactive: validate the actual listener/lock before reuse; do not blindly remove
it or assume the display is live. No process currently holds the shared Unity/
Blender-1 job locks.

## Area 3 delivered results and honest limits

Area 3 is a 26 × 41 m cistern/wash lane east of Area 2, with staggered homes,
one supported balcony/eight static textiles, 64 reused props, 68 sand pieces,
50 plant clumps and 52 decals including five prints of all four imagegen papers.
Five night lamps include two inward-facing wash-shelter lamps; r3's dark shelter
was rejected and corrected in r4. No new residents, dialogue, runtime logic or
paid asset/API generation. Carl's in-game feedback remains pending.

Source compile **269/232/102**; reopened clearance **842** samples. Area 3 and
installed traversal **101/101 each**, Area 2 **119/119**, original households/
residents **92/92**, original connections **29/29**, city/range **10/10**.
New-area day/night routes **159/159 each**; isolated old-route repeats **88/88**
on each build; separate walkthrough **81/81**. No fresh full Edit Mode suite.
All 345 qualified files retained inodes/sizes/mtimes through installation, and the
runtime DLL remains unchanged. Prior repaircourt-r3 is recoverable outside Builds:
`~/.local/state/ward-programme/area3-20261128/installed-before-cistern-20261128`.

RTX 3060 12GB / i9-10850K / driver 615.78.08, 1920×1080 High, render scale 1.0,
OpenGL Core, uncapped, private **3,072 MB** mip budget, diagnostic scans stopped:

- Area 3 day/night walks **66.7 / 65.8 FPS**, p50 **12.98 / 11.54 ms**;
  p95 **29.06 / 29.24**, p99 **33.70 / 32.55**, max **68.18 / 45.04 ms**.
- Two alternating common-camera pairs add **0.425–1.085 ms p50**.
- Isolated matched city/residential repeats: **51.0 → 49.4 / 55.8 → 54.0 FPS**,
  with no frames over 100 ms in either isolated build run.
- Initial combined camera/capture/walk sequences had candidate hitch clusters up
  to **276.19 / 200.92 ms**, with **22 / 24** frames over 100 ms. These remain
  retained and unexplained. Clean isolated repeats do not erase them or prove
  that capture caused them. Read HITCH-REVIEW.md before choosing new comparisons.
- Earlier accumulation-r3 daylight hill cost **40.1 → 30.3 FPS** against
  household-r3 remains unresolved. Whole-city/default-budget High is not certified.
  Shipping graphics defaults are unchanged. GPU timing is unavailable, not zero.
- Native jobs sampled up to **11,615 MiB driver-wide VRAM**. Instrumented player
  scopes peak at **10,295,013,376 bytes** with zero observed high/max/swap/OOM events;
  the outer harness scope's memory is not player RSS.

Working direction remains steady 30 FPS, aiming higher, with detail, responsiveness
and pacing. Record actual added cost and hitch distributions. Preserve the broader
combined-sequence limitation alongside new-area results. Outer lanes/shared walls
and the far side of the cistern are dimmer; masonry edges can shimmer. Upper homes
are closed, textiles static, fixture props are dressing and world-map art is unchanged.

## Existing coordinates and possible adjacency

Unity X/Z in metres, Y up. All three terrace tops are Y 0:

| Area | Terrace X | Z | Main connections |
| --- | --- | --- | --- |
| 1 — south homes | −30…16 | −86…−45 | Original city at X −22 / 10.5 across Z −45; streets Z −51 / −83 |
| 2 — repair court | 16…60 | −86…−45 | Both Area 1 street ends, at Z −51 / −83 |
| 3 — cistern lane | 60…86 | −86…−45 | Both Area 2 street ends, at Z −51 / −83 |

Area 3: north homes X 64…81 / Z −61…−54 (6.4 m); south homes X 64…73 /
Z −80…−71 (9.6 m); open shelter posts X 77 / 81 and Z −77 / −70, roof 3.1 m;
cistern centre X 68 / Z −67.8. Routes: linking X 62.3, east X 83.5, inner X 75.3,
crossing Z −65. The shelter entrance and hanging garments are deliberately clear.
Scene root **Ward cistern lane (20261128)**; landmarks `cistern_*`, cameras `cam_cl_*`.
Area 2 root **Ward east repair court (20261127)**, landmarks `repaircourt_*`.
Area 1 root **Ward residential greybox (20261127)**, with its separate finish,
household, four Rodin residents and weathering layers. Keep their routes/interiors.

No source plan assigns Area 4. Area 3's earlier survey compared east/south/northeast
of Area 2: its selected east parcel was −1.051…+0.318 m; farther east reached
5.585 m, south 38.087 m, northeast overlapped older perimeter-wall district.
That is dated survey data, not a surveyed or approved Area 4 site. Re-survey the
current adjoining options, including street ends and original-city connections;
do not assume unlimited flat land east or continue identical blocks mechanically.
Avoid accidental intrusion into Berms gameplay and preserve coherent access.

## Art direction and available assets

Compact city of a few thousand; ordinary post-Fall life. Believable masonry,
repairs, aquifer/hydroponic/work infrastructure, textiles, occasional balconies,
irregular sand, joint weeds/wall growth, aged public papers, rubbish and repair stock.
Carl's correction remains **“not everything has to be so close to the walls”**:
create purposeful occupied pockets in open courts/lanes with clear routes/doors.
The unknown reason for Tir's isolation stays unknown; use `lore.md` for canon.

Reuse the finished catalogue in `art/ward_residential_weathering_20261127/README.md`:
sand kit, 68 street props, prepared SimReady picks, CC0 plants and the four original
imagegen papers/prompts. Preserve each poster's alpha and actual aspect ratio;
place on solid masonry between openings. Area 2/3 add reusable own-authored
masonry, domestic and utility geometry with existing PBR materials/LODs.
`author_cistern_lane.py` / `utility_geometry.py` and the Area 2 author are guarded;
the legacy `author_domestic.py` exports on import—extract reusable functions without
executing it. Stable cluster/item IDs avoid duplicate litter when adding stock.

Prefer Rodin through fal for new generation/rigging within actual authority. The
old $15 resident approval (ledger $12.70) is not an unlimited new-area budget.
Both Areas 2 and 3 used existing assets/Blender for $0. Global replacement of older
Meshy models is a separate later round. Preserve current NPC models, rigs,
animations, roots, dialogue, stable IDs and saves. No new spending authority is
inferred here; existing reuse and authoring can proceed autonomously.

## Ownership, recovery and safer QA wrappers

Area 3 helper `WardAreaThree20261128` clips one basin mesh and four Area 2 boundary
mesh references, disables Area 2's old east collider and registers its lamps with
existing light circuit/budget. Original state is in
`unity/evidence/area3/20261128/originals.json`. Roll back Area 3 before older areas.
Never copy an old whole scene over current unrelated work. Area 4 must have its
own root, assets, authoring record, scoped recovery and stable derived GUIDs.

Use the latest programme `~/.local/state/ward-programme/area3-20261128/` as the
wrapper source, not the older Area 2 set. Copy `env.sh`, pass/build/blender/native
wrappers, `ensure-display.sh`, cleanup and **bin/systemd-run**, updating all
programme paths. Inspect before copying. The native wrapper closes descriptors
7/8 when starting the display, so Xwayland cannot inherit and hold job locks.
The private PATH shim gives actual player scopes a `ward-native-player-*` name,
10 GiB high / 12 GiB max / 1 GiB swap and OOMPolicy=kill, bringing the player under
the watchdog. Preserve this; the outer harness scope alone does not cap/measure it.
Read `qa-infrastructure.md` and retain instrumented player-scope telemetry.

One capped Unity/Blender/native job at a time under shared locks. Watchdog stays
active. Compile before each Unity job; use -nographics for non-rendering jobs.
Wait while Carl plays. Restore Unity's incidental settings/resources. Use private
QA display/input/saves only. Supported memory env is `ATHEN_TEXSTREAM_BUDGET=3072`
with `ATHEN_TEXSTREAM_PROBE=1`; stop diagnostic scans before timing. Keep video
separate from frame measurements, and retain failed runs plus clean repeats.
Useful native scripts: `check_cistern_lane.py`, `check_repair_court.py`,
`check_repair_city_profile.py`, residential dressing/connections/moving and city/range.
Use `RESIDENTIAL_SHARED_TABLE=1` for the original household route.

Hindsight recall still failed on this handoff for insufficient credit (−$0.03).
Try the required recall normally in the fresh chat; use source records if it fails.
Never top up or delete memory. No Kanban tool is exposed: any future cards,
lookups, comments or completion must explicitly use **board="Ashfall"**.
Native Linux Unity only. No retired web game, commits, pushes, deployment or
Day/VPS work. Keep all existing uncommitted work intact.
