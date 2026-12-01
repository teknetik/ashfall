# Outer Berms journey, 30 November–1 December 2026

Carl's playtest request covers Steady Hands' target reset, forgiving Mule cargo
handling, a worthwhile provision drive, missing ground near Growers, vehicle charge
and handling/range/speed upgrades, a three-Warden rescue and recovered rifle,
equipment missions, and Pip as the last substantial recovery before leaving the
Outer Berms. Work starts at local `368317e5e` on Dawn. The existing untracked
24 November playtest notes are unrelated and remain untouched.

The complete R17 player is installed at the normal launcher path,
`unity/AthenHill/Builds/batch-final-20261127`: 346 files, 13,951,320,253 bytes,
verified by every byte, mode and link before/after the atomic exchange and again
after the installed-path check. The exact qualified source is committed as
`1bf0ef8f225c57b6f8ba38331612f31dd15b0611` and integrated on `main`.
Carl authorized GitHub publication on 1 December; [publication verification](PUBLICATION.md)
binds the commit to this installed player. No Day deployment. The previous complete
combined player is preserved outside Builds for recovery.

Carl explicitly approved coordination with the companion and motion chats
after the interrupted turn. This journey chat owns the combined source freeze,
proper build, final qualification and whole-player promotion.
Both programmes keep the shared serial heavy-job locks. Their source and additive
scene/input changes are preserved. Live ownership and handover are recorded in
`COORDINATION.md` and `../pip_companion_20261130/COORDINATION.md`.

## Mission flow

* A Load for Freight takes provisions from Karaveen dispatch to Growers' receiving
  bay, using the northern service lane. Payment is 60 credits. Two starter nano
  cells are a one-time grant; cancel/reaccept cannot farm them.
* Hold a Line, A Longer Way Home and Open the Governor are separate Mule jobs at
  the Karaveen workshop. They require a hand-built and tested alloy plate, charge
  core and winding respectively, a donor component and 10 credits per fitting.
  Existing pulling-torque winding work remains available independently.
* Field Supply's equipment board offers Feet for the Far Trail (boots), Carry the
  Return (frame pack) and Room for Reserve Cells (pack pouches). Existing Ossa
  armour missions remain in the main order chain.
* Three Still Answer starts at Ossa's distress post after the Foreman and these
  three equipment jobs. Four machines pin three survivors at a relay outpost. The
  player clears the machines, checks every survivor, and recovers the fallen
  fourth Warden's rifle, ammunition and 40 credits. Combat deaths, aid and reward
  receipts persist. A full pack leaves the reward claimable. Long Arm accepts the
  recovered rifle without requiring a second rifle to be manufactured.
* Keep Their Rifle Working asks for a precision rifle barrel at the existing
  fabrication bench. Three hand-built stages cast, bore and finish the part from
  three alloy scraps and two copper coils, using existing tooling and copper art.
  The finished part fits the rifle when its requirements are met. The donor
  pistol job's strip-and-fit stage is absent from this rifle work order.
* Beyond the Yard lists expedition prerequisites. When Ossa's main orders, field
  equipment, Warden rescue and all three Mule upgrades are done, Second Shift's
  board offers The Far Signal and ten nano cells. Pip is at the far western feeder
  trail. Its existing brush, transport, spindle and voluntary link flow follows.

Three mission survivors and one fallen patrol member use existing guard assets;
the 50-person ordinary resident roster stays at 50. No new faction history or
answer to Tir's isolation is added.

## Interaction and charge

The range prepares its own plates on arrival and raises spent plates while a test
is pending. The practice reset remains optional. Cargo can be selected from a
broader area; the character walks the final collision-checked steps to a reachable
stance before the existing physical-contact animation. A far bed slot gets a
short, checked walk around the vehicle, keeping the carried load in the hands.
It cannot carry through a wall or over missing floor. Crates retain durable source,
bed and receiving seats.
This is assisted handling, not a new free-body cargo simulation.

Mule charge measures travel, with a small loaded penalty. Parked time does not
drain it. Capacity is 240 metres, or 400 with the range buffer. One nano cell
restores up to 250 metres. H recharges beside the vehicle or in its stopped cab;
the driving prompt shows reserve, capacity and carried cells. Empty charge stops
drive torque. Recovery is free and preserves the remaining charge. The speed
controller raises the cap from 6 to 9 m/s; handling improves steering response and
roll control. The Hauler does not acquire these Mule-only changes.

Vehicle charge and upgrades are additive save fields. Older saves begin fully
charged; a recorded empty battery remains empty on Continue. Existing Pip saves
that have heard its call retain the original nearby field location, reel and bay.
New games require the final briefing before Pip's call or tray can be used.

## Ground and verification

The read-only saved-scene survey found 209 absent floor samples in a one-metre
north-edge grid, including the strip behind the north wall and the western edge
outside the old shoulder-collider rectangle. New local colliders match the current
visible Basin derivatives. A visible, collidable earth join seals the wall toe and
grades toward adjacent terrain; existing district/terrain meshes remain intact.

The expansion's invisible boundary still crossed the Growers exit. A six-metre
local opening retains both boundary ends. A four-metre graded crossing joins the
old western shoulder. Local heightfield stitches close remaining seams. A second
visible soil grade backfills the exposed eastern Growers terrace edge and feathers
to the old ground around its entire perimeter. Neither the city nor the Berms
terrain is regenerated. The selected west route is 662.27 metres; provision
delivery is 152 metres. Pip's recovery envelope includes the city return leg.
The unchanged terrain source is `art/berms_expanse_20261002/work/heightfield.npz`,
SHA-256 `db62bb9da9b8c90eb9e5d14703e91be715c9f36332496344669a453cbfeab745`;
the ground repair records identify it rather than replacing it.

`unity/evidence/berms_journey/20261130` retains the survey, installation and new
qualification. `unity_job.py` uses the shared locks inside a recognized capped
scope, stops for a foreign/user heavy app, compiles before every Unity job and
restores incidental Unity settings. Original scene snapshots are kept outside the
checkout with each job. New briefings are captioned; obsolete recordings with the
old destination/payment are detached, not re-recorded or deleted.

Final R17 shared-source EditMode qualification passes 1,174/1,174 with zero skips
and Editor/wrapper exit zero. The package is a proper build with all 184 input
hashes preserved. Independent feature acceptance is recorded below. The outward
Pip recovery and a separate, initially cleared loaded return have explicitly
bounded scopes; they do not certify one uninterrupted live-patrol expedition.
The isolated return passes 24/24. Fresh R17 companion replay passes 39/39,
HUD layout passes 107/107 and actual normal-installed driving/ground regression
passes 13/13, with clean player exits and complete closed-log scans.
The final source/package/recovery identities are in
[`final-delivery.json`](../../unity/evidence/berms_journey/20261130/final-delivery.json).

## Retained verification history (dated scopes)

* The first full EditMode attempt was 1,137/1,141, with four assertions tied to
  the old rifle wave, report visit and range wording. Updated assertions check the
  replacement rescue and preserve the original encounter counts separately.
* The next full suite passed 1,142/1,142 without skips. The first Linux player
  built successfully. R1 native day/night views passed 15/15, with real NVIDIA
  OpenGL at private 1080p/100%/TAA/source-texture settings and a 3,072 MB streaming
  target. This does not certify shipping-budget performance or full residency.
* R1 physical cargo picked and loaded the first crate, then picked the second;
  loading the far slot from the near side failed safely. Its player exited zero
  and its complete closed log had no runtime exception. That failure prompted the
  vehicle-bypass path and carried-pose correction; it is retained, not reclassified.
* After that repair, full EditMode passed 1,143/1,143 with no skips. The final
  shoulder feathering followed this suite; its reopened 30,400-point floor and
  307/1,346-pose freight/west sweeps passed with no missing tyres or blocked bodies.
  Native confirmation of those final changes remains in progress.
* R2 cargo `native-cargo-20261130T172121` passes 44/44, including twelve actual
  physical handoffs, the full Growers delivery, 60-credit payment and real Continue.
  The preceding attempt stopped at a clutter-blocked QA walking point after two
  successful crate loads; only that walking controller's arrival margin changed.
* R2 workshop `native-workshop-20261130T172947` passes 12/12: all three fittings,
  exact one-time costs, 34.03-degree low-speed steering, actual 6.93 m/s driving
  above the former cap, and Continue. The preceding 13-metre acceleration trial
  ended at 5.51 m/s before the cap could be tested; the final trial uses 24 metres.
* R2 range `native-range-20261130T173319` passes 8/8 with three aimed shots and no
  reset interaction. The retained prior attempts hit a QA walking obstruction and
  then failed the existing judged grouping while firing from the hip.
* R2 rescue `native-rescue-20261130T173401` passes 14/14 through real pistol combat,
  three survivor interactions, the fallen rifle and one-time reward, then Continue.
  Acceptance and outpost combat are explicitly separate initial-placement stages;
  this does not certify a continuous city-to-outpost sortie. All four passing R2
  cases exit zero and pass both the original and broader complete closed-log scans.
* R2 rifle manufacture, fitting, reward and Continue pass functionally, but its
  opening UI renderer assertion fails native acceptance. The diagnosis, failed
  attempts, guarded startup interruption and normal-motion repair check
  are retained in [the UI investigation](ui-assert-investigation/README.md).
  R3 also gives this rifle job its own corrected three-stage caption table.
* R3's final full EditMode suite `journey-tests-20261130T175526` passes
  1,143/1,143 without skips, Editor exit zero. This includes the final shoulder
  feathering and UI usage hints. R3 rifle `native-rifle-20261130T182858` passes
  67/67 with normal motion: actual three-stage manufacture, fitting, one-time
  payment and real Continue, with zero UI assertions and two clean closed logs.
* R3 visual `native-visual-20261130T184356` passes 22/22 with nine native day/night
  captures. The final terrace backfill is visible and feathered into the existing
  ground. The preceding attempt used an unsupported diagnostic camera request;
  its failure is retained. The overview labelled `city-west-overview` uses
  `cam_gate`, which actually faces the East Gate, and does not certify West Gate.
* R3 equipment found that bought pouches already installed on a frame pack did
  not count as owned equipment. R4 adds installed-character-modification ownership
  to this check. Focused EditMode passes 35/35, no skips, Editor exit zero, including
  the new fitted-pouch regression. The native R4 equipment replay
  `native-equipment-20261130T185609` passes 17/17 through all three orders,
  one-time rewards and real Continue, with two clean closed logs. There is no
  fresh full-suite claim after this small ownership fix.
* The R4 Linux development build succeeds with zero errors and 122 warnings.
  Its runtime SHA-256 is `30e24f1f9311d47f38f5845b17a077e225cee54596c05913799ec0d1dcf07399`.
  R2 cargo/workshop/range/rescue and R3 rifle/visual results retain their tested
  revisions. The R3-to-R4 delta is the ownership fix, its regression, and the batch
  packaging helper; scene, other data, UI, cargo, vehicle physics, range, rescue
  and Pip source are unchanged.
* Early long-trip attempts stop at the parked Karaveen truck, hill plinth, shop
  foundation or Growers' water manifold. The final controller uses the clear lane
  beside the hill and the broad eastern avenue into the northern service road.
  Protected geometry and collision/ground-clearance checks are unchanged.
* R4 long-trip `native-pip_full-20261130T190741` clears that city route, then finds
  a genuine completed-delivery obstruction: receiving crates become solid across
  the service lane after payment. R5 moves and rotates the three pallet transforms
  into an east-west row on the shoulder at z=56.6. The receiving interaction and
  vehicle bay retain their broad ranges. The reopened floor and route verifier
  passes again. Across all 41,583 scene documents, exactly those three transforms
  change from R4. The earlier source sweep alone did not certify the paid state;
  native unloading and a paid-state drive must be repeated for R5.
* R5 also corrects the remaining active Pip return/recovery directions to name
  Growers' western service opening and the far feeder reel. Legacy saves retain
  the nearby route text. No fuel, handling, upgrade, range, rescue, equipment or
  rifle logic changes between R4 and R5.
* R5 builds successfully in 189.06 seconds, with zero errors and 441 retained
  warnings. Its runtime SHA-256 is
  `80c90324470b4bcf88c4caf0b69fd6bef81b9f7b911bdb509ed60a74bd0b8e2f`.
  Cargo `native-cargo-20261130T192246` passes 46/46 with twelve verified physical
  handoffs (maximum hand error 0.0591 m), three shoulder placements, the full
  delivery, exact one-time payment, supported saved parking, charge and real
  Continue. Both players exit zero and both complete closed logs pass the broader
  scan. The previous R2 cargo result remains dated evidence of its older layout.
* R5 long-trip `native-pip_full-20261130T192732` passes the paid pallet row, then
  its waypoint driver cuts north of the four-metre graded crossing and grounds
  on the visible bank. A real two-arc steering approach now centres the crossing.
  Isolated native outward `native-crossing-20261130T193607` passes 4/4 and loaded
  return `native-crossing_return-20261130T193857` passes 5/5. Across 712 observed
  samples, four tyres remain supported, minimum underbody clearance is 0.4320 m
  and there are zero body overlaps. Both close cleanly with broad log scans.
  These are explicit separate initial-placement cases; the complete far recovery
  replay remains a separate qualification requirement. Game geometry, driving
  physics, safety queries and acceptance thresholds are unchanged by this QA fix.
* The next full attempt `native-pip_full-20261130T194112` clears that crossing,
  then encounters a live Northgate scrap drone. The retained failure includes
  the real body contact; inactive-source route sweeps do not certify live patrols.
  The QA driver now stops for engaged patrols and uses actual rifle fire and
  carried medkits before resuming. It neither kills through a command nor changes
  the enemies or their colliders. Prepared rifle fixtures use the fitted Fine
  barrel from the earlier earned bench save, with its source hash recorded.
* R5/R6 far-site tests clear the existing outpost threats with real rifle shots,
  then complete Pip's conversation and brush repair. R5 finds a hidden parking
  offset: the bed socket is 6.017 m from Pip despite the visible vehicle being
  5.39 m away. R6 checks the visible vehicle centre, consistently with the shop
  parking area. Its build passes with zero errors and 114 warnings. The same
  original fixture then starts the pickup instead of rejecting parking.
* That R6 pickup still aborts at real contact. The diagnostic
  `native-pip_pickup-20261130T200913` captures its actual pose and records 0.1047 /
  0.1229 m hand errors at full pose weight. R7 keeps the 0.08 m contact limit and
  gives floor-level trays a closer 0.60 m stance; raised cases and bed sockets
  retain the 0.72 m preference. Two regression cases validate actual two-bone arm
  reach for low and raised handles. Full-suite and native replay are pending.
* R7 full EditMode passes 1,146/1,146, no skips, Editor exit zero. Its Linux
  build also passes with zero errors. Native diagnostics then show the automatic
  walker stopping 6–7 cm short of that reach plan. R8 rounds intermediate route
  corners as before but completes the final stance within 1.5 cm; a regression
  prevents an early pickup from six centimetres short. Its build passes with
  zero errors and 116 warnings. The final R8 live contact is 0.07288 / 0.08227 m:
  one hand remains just outside the unchanged 0.08 m limit.
* A pending torso-pose correction adds eight degrees of forward reach for low
  pickups, easing out as the authored clip lifts the load. It has not yet been
  built or natively accepted. The chat was interrupted after the R8 field test.
  On resume, concurrent companion work in `Build Autonomous Pup AI Menu` had
  added controls, scene wiring and other source. Its shared Unity lock deferred
  the new build before launch. Those edits are preserved and recorded in
  `resume-and-concurrent-work.json`; a single build owner must be coordinated.

R10 shared source now includes the torso correction, Pip's companion/input/voice
work and the Pip/player motion work from the coordinated chats. All 182 frozen
inputs match after the proper Linux build: zero errors, 350 warnings, 185.716 s.
The earlier shared full-Data attempt was stopped under sustained memory pressure;
its partial player was not launched. The retry uses the documented session-only
[`-refreshImportMode InProcess`](https://docs.unity.com/en-us/engine/6000.6/manual/unity-editor/command-line-arguments/editor)
argument, a 20/21 GiB cap, 3 GiB swap and an owned-scope pressure cutoff. Two-second
observations recorded at least 3,091,736 KiB available and no OOM event; these are
bounded observations, not per-instant extrema or a claim about shipping graphics.
The final combined full suite and native acceptance remain in progress. Fresh
focused journey/player tests pass 22/22; corrected companion tests pass 19/19.
The earlier combined full attempt remains 1,165/1,166 with its one old-save test
expectation failure retained. No passing final full-suite claim is made yet.

The R2-to-R3 scene comparison preserves all 41,583 documents except the rifle
bench's caption-table reference. R2's exact Editor authoring source is retained
under `source-r2`, verified against its captured SHA-256. The final source archive,
whole-package checks and atomic installation are prepared by `install_player.py`
only after the required qualification record passes.

The full Editor runs emit native UDS cache allocator diagnostics while continuing;
these are retained in `editor-jobs`. They are not clean-Editor-log claims. The
checked Editor PID had no core dump or OOM event. An intermediate chat update
mistook a printed native diagnostic stack for a crash and was corrected promptly.
Final native player log checks are tracked separately.

## Final combined candidate

R13 is a proper Linux development build, not a patched player. Build
`journey-build-20261130T225241` succeeds with zero errors and zero warnings;
all 183 frozen Unity inputs match afterwards. Runtime DLL SHA-256 is
`6aa9c26867ed95d21d39c8ffdbae4e7cf6cfcb0a58847a6edff4bca89c38e112`.
The only R12-to-R13 source change is the packaged Pip speech helper, SHA-256
`3d22bc42a8d49947b2e38395ca142187c862ecdbedfe1d5a87180294f93962c5`.
The earlier companion native acceptance therefore retains its exact runtime scope.
Its final helper separately passes 13 Python checks and a real provider/audio check.

R11 corrected the player's actual lumbar chain for the low pickup. The exact
far-site replay passes 20/20 through combat, brush repair, physical pickup,
bed placement and Continue. Both hands meet the unchanged 8 cm limit.
R12 gives the far receiving slot enough approach distance from every valid part
of the receiving area. Its cargo replay passes 46/46, including all twelve
physical handoffs, the 147 m actual delivery, 60 credits once and Continue.

The first R11 floor replay exposed a missing MeshCollider mesh reference beneath
the visible Growers soil grade. R12 repairs that one saved reference; the original
mesh geometry is unchanged. Ten persistent ground colliders pass save/reopen
verification. The corrected native floor drive passes 13/13 with 665 moving
samples, four supported tyres, minimum underbody clearance 0.438834 m and no
body overlap. The preceding route-controller timeout is retained separately;
wide real steering arcs replace a waypoint inside the Mule's turning circle.

The final R13 visual run passes 22/22 with nine day/night captures and a clean
closed player log. [The visual review](NATIVE-VISUAL-REVIEW.md) records visible
ground joins, completed receiving props, the outpost, Pip and remaining art limits.
The fresh full EditMode suite now passes 1,174/1,174. The raw continuous recovery
attempts remain failures; their narrower accepted outward portion is linked to
a separate isolated return. The latter and normal installation remain pending.

The first R13 full replay ends on an external termination signal after four
minutes; its sender is unproved, and the interrupted attempt is not accepted.
Subsequent long jobs use an independent systemd driver around the existing capped,
serial native scope. The next replay clears the city, paid receiving row, graded
crossing and a live patrol using six real rifle shots, then catches body contact
with Northgate's existing scrap heap. Its clean exit and log do not turn that
route failure into a pass. The QA route now passes south of the heap on the clear
z=50 shoulder; all 321 samples pass the saved oriented collision grid. Final
native driving remains required. No world, collider or acceptance threshold is
changed by this route correction.

The following full replay reaches the far site after five real patrol fights and
two recharge stops. Pip's conversation, brush repair and strict physical pickup
pass. Its manual walking controller then insists on a fixed world-axis loading
offset inside the rotated Mule, even though the actual Secure Pip prompt is
already available. This is retained as a failed replay. The controller now stops
at the real interaction prompt and presses E. The isolated replay at that exact
127.35-degree parking pose passes 22/22: brush, pickup, broad-area loading, real
loaded departure and Continue, with two clean closed logs. No gameplay source,
physical contact, clearance or arrival tolerance changes for this repair.

The coordinated candidate also contains the Pip companion and player/Pip motion
work. Their detailed acceptance and limits are in
`../pip_companion_20261130/README.md` and `../../unity/evidence/pip_stride/README.md`.
The final companion runtime passes 39 native checks; its source passes 21 focused
Editor cases. Motion's real-input sprint evidence is explicitly dated R10, with
the same motion inputs retained in R13. The complete final suite passes 1,174/1,174.

The R3 build history includes a prelaunch RAM deferral and an owned build stopped
under its lower 16/18 GiB cap after severe memory reclamation. Those attempts remain
in the Editor index. The subsequent 19/20 GiB capped build succeeds. The packaging
helper's scene-unload diagnostic found an already empty batch scene (about 339 MB
before and 338 MB after), so it is not evidence of a useful scene-memory saving.
The R4 incremental build also succeeds under that cap. No user process was killed.

Fresh final EditMode `journey-tests-20261130T235319` passes **1,174/1,174**,
zero skips, Editor/wrapper exit zero. All 183 frozen R13 inputs match after
settings restoration. The earlier 42/43 focused attempt retains its inactive-test
fixture failure; the corrected full-torso test passes in this final suite.
The subsequent full native attempt catches a genuine player down/respawn in the
QA controller: positive restored health had hidden it until the return to the
Mule. The controller now requires zero downs and rejects player jumps. Prepared
fixtures explicitly include ordinary chest plates/liner and carrier training,
and use continuous real strafing. The hard rotated-field replay again passes
22/22, zero downs, all physical handoffs, departure and Continue. Actual fitted
parts persist in the saved character. The raw uninterrupted replay subsequently
failed on the loaded return. Its accepted outward slice and separate isolated
return remain clearly distinguished; no game damage, enemy, invulnerability or
global health setting changes were made for those prepared combat cases.

## R14 keyboard correction and final checks

The loaded-return replay subsequently exposed an actual control issue: keyboard
W+A/D kept the primary Mule's throttle and steering at 0.707, while the Hauler
already restored independent digital axes. The loaded Mule could stall while
turning on the 14% grade with four supported tyres, about 0.48 m underbody
clearance and no body overlap. R14 applies the existing digital-axis correction
to the Mule too. Analog and walking input, the Hauler's behavior, forces, wheels,
ground, cargo, fuel and upgrades are unchanged.

Fresh full EditMode `journey-tests-20261201T012439` passes 1,174/1,174 with zero
skips and Editor/wrapper exit zero. Proper Linux build
`journey-build-20261201T013526` succeeds with zero errors and 91 inherited Editor
deprecation warnings. BuildReport time is 19.18039 seconds. All 183 inputs match
the final R14 freeze. The first build was deferred before Editor launch for RAM;
the successful retry used the lower 18/19 GiB cap and the same pressure monitor.

Offline comparison of both proper players finds 13,170 methods in each: only
`YardMuleVehicle.FixedUpdate` changes. All other 13,169 method bodies, signatures,
flags, stack/locals and exception regions are identical. The other 182 source
inputs are byte-identical, including scene, companion, player/Pip motion and the
final speech helper. Earlier native feature results retain their dated scopes;
the new loaded-return and cargo checks qualify the changed vehicle input.

The complete R13 player remains verified outside Builds. Final R14 runtime SHA is
`c0f7e1d33312c8128d638f28fed7554fe4195ace99d537c2311e1ec41503b8bf`;
source manifest SHA is
`ff9d55f75501ef2ffdc72c2caee472db8dfb967e5259a2785b327b0abaaad859`.
The complete separate R14 loaded return now passes 24/24: 744.09 m, 3,566 observed
samples, minimum clearance 0.4212199 m and no body overlap or downs. The outer
trail and both sides of the grade keep four supported tyres. The inherited bump
in the shop lane has a two-tyre minimum, within the unchanged native criterion.
Three actual recharge stops, physical unload/placement, spindle repair, voluntary
link and real Continue pass; both complete closed logs are clean. This is the
explicit initially cleared return fixture, not a live-patrol or uninterrupted
outward-and-return certificate. The separate genuine-parking repair continuation
also passes 19/19.

Fresh R14 cargo passes 46/46: 147.784 m over 657 drive samples, four supported tyres,
minimum clearance 0.460716963 m, zero overlap, all twelve physical handoffs with
maximum hand error 0.0277339 m, 60 credits once, supported parking and real
Continue. Its two complete closed logs are clean.

## Final HUD integration

The repaired-shop capture revealed Pip's status text overlapping the expanded
Receiver Unlisted objective/optional list. The reviewed three-file correction
reparents only that status label into the existing HUD and includes it in
OcularHud's measured mission/threat/Pip/vitals stack. It also reserves the status
rectangle against world labels and refreshes that cache when the late-created
label first appears. The wheel remains at the document root. No vehicle,
companion behavior, save, scene, helper, motion or mission source changes.

The complete qualified R14 player is reflinked outside Builds and all 346
byte/mode/link entries verified (13,951,319,557 bytes). The three pre-patch source
files and R14 input manifest are preserved there. R15 has 184 frozen Unity inputs,
SHA `8cf4fb2bc09d5fde0f82b17fc193d940e3fcaa5846a3c16b74ef57792ceff024`.
This was an intermediate checkpoint; its subsequent full-suite/build outcome
and the accepted final package are recorded below.

## R16 packaging and runtime geometry

R15's full suite passed 1,174/1,174, but its stylesheet data change forced a full
data rebuild and sustained reclamation. The owned pressure guard stopped that
build; the partial output is retained outside Builds. The complete verified R14
player was restored. The final geometry fix sets the status base top before
reparenting and derives its left edge from the mission's actual position and
padding. Font, width, colour and outline remain in the unchanged R14 stylesheet.
All non-code Unity inputs are byte-identical to qualified R14.

An explicit Unity scripts-only attempt was declined because Unity could not
verify the saved script-data layout. That generic message does not establish a
specific type mismatch; no cache or validation was bypassed. The subsequent
proper full-data Linux build `journey-build-20261201T030220` succeeded with zero
errors and 350 inherited full-build warnings in 166.707401 seconds. Its owned
17 GiB RAM / 5 GiB swap envelope keeps the same 22 GiB total as the preceding
19/3 attempt. The host-availability stop remains active. No texture, scene,
quality or gameplay setting was reduced for packaging.

R16 freezes 184 Unity inputs at
`e56f2ad1c7b25da4eefd922ff953a22bbf0c4bbea535cbb04fde8855a77b2a1f`.
Runtime SHA is
`954aa9bfcd5f50b3f8a57a154985acba0889f0b3aa3c3a72351cccaecee04969`;
the executable, global game managers and helper hashes remain unchanged.
The compiled comparison finds exactly three reviewed HUD methods and one private
UI cache field changed from R14; 13,167 other methods are identical. Compiler
generated Ocular identifiers are matched by owning source method because adding
the field renumbers their ordinal suffixes. Literal strings, numeric operands,
signatures, flags, stack/locals and exception regions stay exact. The original
ordinal-only mismatch is retained. Positive and negative controls confirm the
comparator still detects the separate Mule input change. Fresh full-suite and
R16's subsequent fresh full suite passed 1,174/1,174; its final native attempts
exposed the fixture and pixel-rounding issues described below.

## R17 pixel spacing and final replay

R16's fresh full suite passed 1,174/1,174. Its final native companion run was
interrupted during the last Guard-away walk by a fixture knockdown; 37 of 38
recorded checks passed, but the attempt remains failed. The 1080p genuine-save
HUD case passed. At 720p Larger Text, the strict measured gaps were 13.5 panel
units against the required 14; the layout attempt remains failed too. All five
players exited zero and their complete closed logs are clean.

R17 reserves one physical pixel in the visible Pip left stack to cover panel-grid
rounding. Only OcularHud.KeepClear differs from R16; all other 13,169 runtime
methods and every field remain identical. The R14→R17 normalized comparison
retains only the three reviewed HUD methods and one private UI cache field.
All non-code R14 inputs, gameplay, vehicle handling, helper and motion remain
byte-identical. The external companion QA controller now applies its already
declared heal aid during the real-key Guard walk/captures and fails if any
knockdown occurs; gameplay and acceptance thresholds are unchanged.

The proper R17 build `journey-build-20261201T032537` succeeds with zero errors
and 146 warnings. Fresh full suite `journey-tests-20261201T032712` passes
1,174/1,174, zero skips, in 376.6348636 seconds; Editor and wrapper exit zero.
The 184-input source manifest is
`ff55dc923a882ad80f240f9ba240bab2406149844290297eabb4404ff25d9f16`;
runtime is `f887c090281e911e4364c860961315dd598880a4b066868022e3704d310325ea`.
Executable, game-manager data and helper hashes match R16. Fresh native
`native-companion-20261201T033915` passes 39/39, including actual pulse damage
without player shots and Guard defending its own post after the player leaves
14-metre command range. Every Guard walk/capture snapshot retains zero downs.
Its three players exit zero with complete clean logs.

Final HUD `native-layout-20261201T034637` passes 107/107 across genuine-save
1080p and 720p Larger Text plus a declared relay/sensor fixture. Actual expanded
mission/optional lists, real wheel hide/restore, adaptive collapse/re-expansion,
stable positions and strict 14-unit gaps pass. Combat intentionally collapses
mission detail; the relay case checks that natural state with actual threats,
minimap and carried-gear risk visible. All three exits/logs are clean. Root
visually reviewed these captures. The earlier R17 TERM-interrupted attempt and
the incorrect expanded-combat fixture expectation remain retained failures.

## Normal installation and recovery

Atomic whole-directory exchange completed at 03:53:17 UTC on 1 December. All
346 entries, modes and links matched the candidate and previous-player manifests
before and after. The old combined player remains complete at
`~/.local/state/ward-programme/berms-journey-20261130/recovery/combined-player-before`.
The verified 184-input source archive is beside it as
`journey-source-r17-shared-hud-pixel-gap.tar.gz`. The complete R14 and R13
checkpoints and all original failed-attempt evidence remain preserved too.

Actual installed-path `native-smoke-20261201T035317` passes 13/13: 500 real Mule
drive samples, four supported tyres throughout, minimum underbody clearance
0.421951681 m, zero body overlap, north-wall walking, all 50 ordinary residents
and 29 authored walking routines, both vehicles and far-western Pip. The player
exits zero and its complete closed log is clean. All 346 installed entries were
reverified afterwards; the final delivery driver exits zero at 03:56:48 UTC.

Two pre-install evidence-label/schema mismatches were corrected before package
preparation; those failed validation attempts changed no installed player and
their unit logs remain retained. No gameplay or acceptance threshold was changed
to qualify installation. See `install-validation-attempts.json`,
`normal-promotion.json`, `normal-installed-package-after-smoke.json` and
`qualification.json` under the evidence directory.
