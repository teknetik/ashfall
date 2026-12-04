# Port notes: people (characters and life), 1 December 2026

Owner: characters-and-life engineer. Scope: every person in the Unity scene in Unreal, their animation, routes,
dialogue and barks, the arm-pose correction and the conversation camera.

## State / next steps (keep current; updated 4 Dec 2026)

- **4 Dec 2026 (Wave 7 dust-front weather pacing hook & `port8` 37/37 PASS).**
  - Wired `AshfallPerson.cpp` (`UpdateWalker`) to read `FAshfallWeatherConditions::Visibility() < .75f || WindStrength() > .55f` (with `bReactToTime`) and apply `SpeedScale *= 1.18f; StopScale *= .65f`, matching Unity's dust-front resident hurrying behavior. Integrated green via `ue_integrate.sh people`.
  - Packaged **`port8`** `port8-people` (`check_people.py`) passed **37/37 PASS** (`rc=0`, 0 cooked log errors).
- **2 Dec 23:15 results (`people-fix1`).** Uncooked `check_people` (`unreal/evidence/slice/20261201/game-run/people-fix1`)
  passed **37/37** with zero log errors. Fixed the nearest-interactable priority & facing regression (where `port3-people`
  and `port2-people` failed 27/37 because `FieldHelmetBench` beat `npc_torr` and the facing cone blocked Linn): added
  `GetInteractionPriority()` (`300` driven vehicle > `200` talking colonist > `100` Lattice Jack > `0` world) and
  `RequiresFacingForInteraction()` (`false` for driven vehicle, colonists, and Lattice Jack) to `Core/AshfallInteractable.h`,
  `Vehicles/AshfallVehicle.h`, `Game/AshfallNpc.h`, `Interact/AshfallInteractActors.h`, and `Player/AshfallCharacter.cpp`.
  Mira, Torr, and Linn conversations all pass. Note: `port3` was packaged before this fix and needs a fresh package when ready.
- **2 Dec 05:55 results.** Uncooked `check_people` (`people7`, editor build 05:19) **36/37**; packaged
  (world agent's `port1-people2`, 05:38) **36/37**. The only fail in both is a log line outside the people code
  (`LogAshfallGame: Error: No session subsystem; dialogue and trade screens are inert.`). All 54 placed and visible,
  rigs bound, ground OK (Rell lifted 23.65 cm, Ossa 10.98 cm), the mender found, Mira's voiced line plays.
- **Cost of the 54 people** (`cost1`, uncooked, 1920x1080, 3 alternating on/off pairs of 6 s, p50 median delta):
  cam_hill 13:00 +0.69 ms (18.9 vs 18.2), cam_avenue 13:00 +0.45 ms (18.3 vs 17.9), cam_hill 20:30 +0.58 ms
  (22.2 vs 21.6), cam_avenue 20:30 +0.44 ms (22.0 vs 21.5). VRAM peak 7.3 GB system (2.8 GB before launch).
  Evidence `unreal/evidence/port/20261202/people/cost/`. Mechanic and resident 016 were already on Rodin here.
- **Replacement frames (`repl4`, 06:23, 23/27; sheets in `unreal/evidence/port/20261202/people/replacements/`,
  `look-<who>-h13|h20.jpg` stack face/body/stride, original left, Rodin right).** Fixes on the way: `peopleVariant`
  takes `person` (the mailbox owns `id`); switching back crashed because the original mesh was garbage-collected while
  a variant showed (now held by a UPROPERTY, integrated green 06:07). **Defaults unchanged:** Nadje, Pell, Oren stay
  original, the mechanic (and resident 016) Rodin. Rodin faces read better at conversation distance (Nadje, Pell
  clearly), but the motion is worse: the preset set has no talk gesture or work clip, so Rodin Nadje stands still where
  the original gestures while talking and Rodin Pell stands upright at the cart where the original bends to it. Oren's
  face/body frames are black at both hours (his stop is in an unlit spot), so he cannot be judged. The 4 fails are those.
- **Open, later round:** talk and work clips for the Rodin set (then re-judge); Oren's shots from a lit angle; the
  original Nadje is missing from the 13:00 face frame in two runs while she rendered at 20:30 (check bounds/culling);
  body shots blocked by her stall canvas at 13:00; Rodin cost in view not measured on its own.
- **Rodin 2.5 replacements (2 Dec):** `build_rodin.py` composes `rodin_{nadje,pell,oren,yard_mechanic}.glb` from
  `art/rodin_upgrades_20261201/ready` (rigged.glb plus the three preset clips, whose files carry the same skin, joint
  names, rest TRS and inverse binds, so channels are copied by node name; compose is strict: every channel targets a
  joint). Clip roles: `human_000090` idle (8.3 s, every joint within 2 deg), `human_000089` walk (1.03 s in-place loop,
  legs 38-74 deg), `human_000093` talk/work-stop fallback (8.3 s, upper arms move 10 deg; there is no talk gesture or
  work motion in the preset set). Stride speeds measured from the walk: mechanic 1.595, Nadje 1.740, Pell 1.668,
  Oren 1.658 m/s. **Scale:** the manifest's recommended_scale assumes a 2.0 m raw height but the meshes measure about
  1.89 m in idle, so the manifest scale gives 1.68/1.64/1.76/1.57 m instead of its own 1.78/1.74/1.86/1.66 m targets;
  `rodin.json` records both and the port uses target / measured (0.943, 0.926, 0.981, 0.878). Feet lift 84-94 cm
  (mesh origin at the hips). Arm-pose profile: Unity's default `meshy` profile (Unity gave the Rodin courtyard rigs no
  ArmPoseCorrector, so the arms pass's defaultProfile is what the same family would get).
- **Switchable per person:** people.json carries `variants.rodin` and `variant`; `port/tools/characters/replacements.json`
  sets the defaults (Nadje, Pell, Oren **off** until the old-vs-new frames are judged; mechanic on). The actor's new
  `Variant` property (set by the people step) and the QA command `peopleVariant {person, variant}` switch at run time;
  `peopleFreeze {frozen}` holds everyone for side-by-side frames (`Tools/qa/check_replacements.py`, queued).
- **Far LODs:** the characters step now gives the Rodin meshes 4 engine-reduced LODs (RegenerateLOD, no GPU, pass
  `lods2`): vertices per LOD e.g. Nadje 114,613 / 34,984 / 17,772 / 9,035 (the others alike). Their cost in view is
  not measured yet (GPU hold).
  Nanite skinning: `r.Nanite.AllowSkinnedMeshes` and `r.SkinnedMesh.RenderNanite` default to 1 in 5.9 preview 2,
  but not tried or measured: left off.
- **Packaged-build fixes (port1 scored 33/37):** port1 was packaged at 21:36, before three fixes. (a) The arm rig bound
  only on characters with arms or a gaze active: now bound on every evaluate. (b) Barks and dialogue shared one
  audio component, so a greeting bark cancelled at the conversation start stopped Mira's dialogue line: barks now have
  their own `BarkVoice`. (c) `PersonId` was an FName, and in the cooked name table "courtyardmender" came back as
  "CourtyardMender" (an asset name), so the mender's people.json entry was not found: `PersonId` is now an FString.
  Nothing was missing from the package: characters and clips are under the always-cooked
  /Game/Ashfall/Ported/Characters, voices under /Game/Ashfall/Ported/Audio, people.json and the networks are staged
  (Content/Ashfall/Data/Json/People, checked in builds/port1).
- **Rell and Ossa:** their Unity transforms are below Unity's own ground collider (23.7 / 10.9 cm). Standing people
  (mode Static) are now lifted at BeginPlay onto ground found within 35 cm above their root (`groundSnapCm` in
  peopleState). Walkers and residents keep their authored route heights.
- **check_slice_loop.py:** the spawn-prompt line now requires any prompt there to belong to a visible colonist within
  2.6 m (Vex), instead of no prompt.
- **2 Dec 05:10:** `people` step re-run (pass `people3`, 54 placed). The uncooked check_people run `people6` crashed at
  start in the HUD (AshfallVector::Rasterize, interface area), so no result yet. `~/.local/state/ward-programme/
  unreal-slice/people_queue.sh` waits for that fix and a green build, then runs check_people (`people7`), the
  replacement frames (`repl1`: face 1.6 m, full body 4.2 m, mid-stride side, 13:00 and 20:30, sheets
  `sheet-<id>-<shot>.jpg`) and the cost A/B (`cost1`: cam_hill and cam_avenue, 13:00 and 20:30, 3 alternating pairs).
- **Vex at the spawn (slice step 6):** Unity R17 shows "E · Talk to Vex" there too: `GameSession.Nearest` takes any
  colonist within `interactionRange` 2.4 m (3D, no view test) and Vex stands 1.98 m from `playerSpawn`. Unreal's range
  and Vex's position match, so the check now expects that prompt.
- **Run after every world `place`:** `ue_pass.sh people TAG`.
- **Earlier:** 1 Dec runs `people5` 36/37 uncooked (Rell's ground, since handled). UI binds `OnCaption` (interface agent).

## Check results (people5, uncooked game, display :5, 1920x1080, 13:00 paused clock)

- Placement: 52/52 placed, all visible inside the city, every visible person plays a clip, 48 rendered rigs bound.
- Life: walkers 6/7 moved >0.5 m in 6 s (the courtyard grower was at a 20 s work stop); 30/30 residents travelled;
  gait rate = speed / stride within 0.011 (no slow motion, no sliding); residents at their Unity routine speeds.
- Conversations Mira, Torr, Linn: prompt, dialogue with choices, voiced line, conversation camera weight 1 framing
  over the shoulder, no W leak while modal, Escape returns to the follow camera.
- Bark: walking up to Mira gives a voiced Greeting ("Afternoon. Counter's open...") and the caption event fires
  (no UI listener yet: `captionListeners` 0).
- Cost at cam_avenue (A/B/A, 8 s each): p50 17.91 / 17.41 / 18.18 ms with / without / with the people
  (about +0.5-0.8 ms, GPU p50 17.47 / 17.03 / 17.73 ms). Game VRAM peak about 4.9-5.4 GB (system 8.0-8.2 GB).
- Evidence: `unreal/evidence/port/20261201/people/` (check output, report, people-state, frames).

## What the frames show (looked at)

- Mira, Linn, Torr conversation frames: over-the-shoulder framing as in Unity; the player sits nearer the centre than
  Unity's 0.27 thirds line; Torr's armoury is very dark (lighting).
- Vex at 2.4 m, first person: arms down by the sides, hands relaxed, eye contact; reads well.
- Daro mid-stride from behind/side: natural walk, pack frame, no visible sliding.
- Player idle (from behind) and walking side-on: arms close to the body, natural swing.
- Pell captured at a work stop bent far forward over his tally desk (his clerk clip); reads oddly without the desk in
  view. Walkers move, so portraits of walkers are hit or miss.
- Not yet judged: skin shading close-up (glTF default material), finger curl on the WardPeople rigs, clipping of
  aprons and packs in the arm correction, feet on stairs (walkers do not pitch).
Rebuild everything from the Unity project:

```
python3 port/tools/characters/build_people.py       # people.json, people-models.json, networks/
python3 port/tools/characters/build_characters.py   # all GLBs (or: build_characters.py <id> ...)
python3 port/tools/characters/validate.py           # colonist -> validation.json
python3 port/tools/characters/validate_people.py    # everyone else -> validation-people.json
python3 port/tools/characters/write_manifest.py     # characters.json
```

## How it is built (Unreal side)

| Unity | Unreal |
| --- | --- |
| ActorAnimation (legacy clips, CrossFade 0.15 s, gait rate = speed / stride, idle phase/jitter from placement) | `Npc/AshfallPeopleAnimInstance.*`: native UAnimInstance + custom proxy (`Evaluate` samples and blends up to 4 layers), no Blueprint assets |
| ArmPoseMath, ArmPoseCorrector, ArmPoseFingerPass | `Npc/AshfallArmPose.*` (math, bind data, FK chain in component space), applied in the proxy after the blend |
| ActorLookAt | gaze yaw/pitch/weight smoothed on the game thread (`AAshfallPerson::UpdateLookAt`), head/neck aim in the proxy |
| AmbientWalker (routes, work stops, eased speed, night pacing) | `AAshfallPerson` Walker mode (simulated in Unity space, converted every frame) |
| ResidentRoutine + ResidentNavigation + the two network JSONs | `AAshfallPerson` Routine mode + `FAshfallResidentNetwork` (`Npc/AshfallPeopleSubsystem.*`) |
| NpcAgent | `Game/AshfallNpc.*` now derives from `AAshfallPerson`; the body (Mesh) turns to the speaker, not the root |
| BarkRules, BarkMemory, BarkDirector, NpcBarker | `Npc/AshfallBarkDirector.*` (tickable world subsystem) |
| ConversationCamera + ConversationFraming | `Camera/AshfallConversationCamera.*`, called from `AAshfallCharacter::CalcCamera` |

Data flow: `build_people.py` -> `people.json`; the importer step `people` (`Content/Python/ashfall/place_people.py`,
registered in `run_pass.py`) copies it and the networks to `Content/Ashfall/Data/Json/People/` and spawns the actors
(tags `ashfall.imported`, `ashfall.people`, `person.<id>`, and `npc.<id>` for talking colonists; it first removes the
`place` step's NPC actors). Run it after every `place`: `ue_pass.sh people TAG`. At BeginPlay each person reads its
behaviour from people.json by PersonId.

QA: snapshot gains `people[]` (id, kind, position, yaw, speed, clip, rate, visible, atWork, activity), `barks{}` and
`conversationCamera{}`; `player.animation/animationRate/animationLayers/armRig` come from the people runtime.
Commands `peopleState` (writes people-state.json with ground gap, rig, rendered, travelled) and `barkReset`.

## For the UI area

- Bark captions: bind `UAshfallBarkDirector::OnCaption(Speaker, Text, Side)` (empty Text = hide; Side -1/0/+1 =
  speaker off screen left / on screen / right, Unity BarkCaptionView). Nothing draws them yet.

## Left out (Unity behaviour not ported)

- Vehicle avoidance and detours (ResidentNavigation vehicle footprints, RequestDestination for freight): no vehicles in
  Unreal yet. Residents brake for the player, walls and each other, and drop a blocked route after 3 s.
- Give-way side-step (BeginGiveWay/MoveAside): the higher identity waits instead.
- Weapon and OrderDone barks (no weapons, no field orders). Dust-front pacing (no weather). Reduced Motion cuts.
- NightActorLighting (Lumen lights actors; not needed as a hack).
- Karaveen dock workers are static idles (their Unity freight crew script is not ported).
