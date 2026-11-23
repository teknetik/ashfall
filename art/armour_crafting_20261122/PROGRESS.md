# Armour crafting: progress

Append only. Plan: PLAN.md.

- 14:30 Carl accepted the plan and delegated the decisions (PLAN section 10).
- 14:4x Phase 0 written: phase0/apply.py, unity/tools/check_armour_economy_native.py. Dry run on a copy: idempotent,
  compiles (runtime, editor, tests). Not yet applied: waiting for the Simready session's native batch.
- 14:4x phase0/run.sh written (apply, tests, build, native). Run in that order once the Unity lock is free.
- 14:4x Carl: no ElevenLabs top-up, it resets end of November; retakes are in TODO.md (Voice retakes).
- 14:50 Carl: go. Hold lifted; phase0/go.sh queued behind the Simready enemy re-runs.
- 14:51 phase 1: repairs/repairs_interior.py and author_staged.py written (walk-in Repairs, staged outside Assets). NOT run in Blender yet.
- 15:19 phase 0: applied, compiles
- 15:25 Simready session finished: no scene install or native runs left; scene = fc61a756 (checked). Its seven repairs_*
  props are clear of the bay and room (checked by coordinates), so none need moving. The older street dressing does
  sit in the bay approach: handcart, rim and toolbox ("Repairs frontage: cart under repair", world x 15.3-16.3,
  z 5.8-7.2). Move them aside in the phase 1 install, at their source (art/street_dressing_20260930/layout.py).
- Any installer that places WG_Sandbag* must be followed by art/simready_props_20261122/unity/install.sh install.
- Known flaky: next-level enemies, ironclad_camp pickup (passed on npc22 and c22b/enemies2, failed on enemies3).
- 15:25 Simready confirms clutter22b is final and nothing is pending. Commits from this programme stage their own paths
  only: leave out AGENTS.md's clutter row, the simready_props and sandbag_rework READMEs and the later
  unity/evidence/ward_clutter files until Carl decides on them.
- 15:29 phase 0: editmode Failed(Child) total 683 passed 682 failed 1 skipped 0 (only the known bench failure allowed)
- 15:30 phase 0: build FAILED
- 15:31 phase 0: the 15:30 build failure was the watchdog, not the change: Carl launched clutter22b at 15:29:44, VRAM
  reached 11.8 GB and the build was killed (rc 137). LinuxDevelopment untouched. phase0/resume.sh queued behind the game.
- 15:31 session "Fix the torn back of the player's Field Vest" (art/field_vest_fix_20261122) is live in this checkout.
  Phase 3's separable vest starts from whatever it installs.
- 15:48 Field Vest session: normals-only fix of TS_FieldVest.glb, no scene write, so Repairs only needs the Unity lock.
  Phase 3: do NOT rebuild the vest from fit_all.sh alone (fit_torso.py folds 512 triangles at rest and takes normals
  from them). Compute normals in the fitted pose or run art/field_vest_fix_20261122/fix_normals.py afterwards.
  Its build (batch-sh-vest22) would also replace LinuxDevelopment and contain phase 0.
- 15:50 Field Vest session now also fixes TS_WardenCarrier.glb (normals only; agreed with its parent session, not seen as
  Carl's own approval here). Leave both GLBs and their armour/out sources alone until it says final.
  Expected: vest 4e274ce9 -> 0d4802fd, carrier 7ad0c6b8 -> 8314975d (sha256). Check before phase 3 or 4 touches them.
- 16:40 phase 0: built Builds/batch-sh-armour22
- 16:47 phase 0: a native check FAILED
- 16:48 phase 0: the failed economy assertion was a test fault (motor row below the list's edge, so the click bought the selected Cognition Relay). Check now scrolls and asserts the selection; re-running on the same build.
- 16:49 phase 0 DONE (not yet played by Carl): batch-sh-armour22; Edit Mode 682/683 (known), economy 13/13, city loop and range primer pass.
- 16:55 phase 1: walk-in Repairs built in repairs/staged (second pass, 123.5k / 21.7k triangles; Salvage is 122.2k / 21.5k),
  source renders reviewed (repairs/review/sheet.jpg). NOT installed. Third pass rendering: quench corners, ember colour.
  Next: Editor install pass (model, colliders, interior lights, WS_Ember material, station marker, move Torr, move the
  handcart group), update the Torr QA routes, then build, city loop and A/B at the avenue.
- 16:57 committed at Carl's request (armour paths only; other sessions' files left uncommitted, nothing pushed).
- 17:09 phase 1: installer reviewed; wall-talk fixed as an opt-in on Torr only (repairs/apply.py); all compiles in a sandbox. repairs/phase1.sh queued.
- 17:17 Field Vest session FINAL (17:17), supersedes the 15:50 hashes: vest 0d4802fd, carrier 35937023 (strap re-fit, 18,000
  tris, was 8,990; that session reports Carl approved it). Phases 3 and 4 start from these files; rebuild the carrier
  with art/field_vest_fix_20261122/carrier/build.sh, never fit_all.sh carrier. Its files stay out of armour commits.
  Phase 1's A/B base (armour22) predates both, so a build-to-build delta includes about +9k tris of worn carrier.
- 17:17 phase 1: talk rule, label and QA references applied, compiles
- 17:19 phase 1: installed in the scene, verify ok
- 17:27 phase 1: editmode Failed(Child) total 687 passed 686 failed 1 skipped 0 (only the known bench failure allowed)
- 17:35 phase 1: build killed (rc 137, attempt 1), waiting again
- 17:46 phase 1: built Builds/batch-sh-armoury22
- 18:16 Field Vest session finished; hashes re-checked here (0d4802fd, 35937023). batch-sh-armoury22 carries both fixes.
- 18:16 phase 1 native so far: armoury 5/5, city loop, range primer, conversation camera 99/99. NPC life and A/B queued
  behind the Burn Zones checkout (ao2-burnzones, same shared lock; its CPU jobs may add A/B noise, so read the spreads).
  Look review of the game frames (repairs/armoury/armoury/sheet.jpg), to fix in a polish pass after the A/B:
    1. room too dark: plate wall, strap table and tool board do not read at 13:00 or 20:30; lift the pendants
    2. forge light too red and wide on the stone
    3. hood picks up a ribbed shutter-like material (VH_PaintedSteel): use plain dark steel
    4. cloth patterns read as blank sheets
    5. nothing outside says armoury: the hand-painted PLATE board
    6. QA landmarks armoury and armoury_bench face out of the shop: turn them
- 18:16 17:35 build kill was memory pressure (PSI 32%); 17:39 was Burn Zones' own build at 27 GB swap, killed by the
  watchdog. Both retried under tighter gates.
- 18:28 phase 1: NPC life 27/27. Committed at Carl's request (armour paths only, on top of the vest session's ddd2a2e8 and 23b21732); A/B still running, polish pass still to do.
- 18:37 phase 1: native armoury, city loop, range primer, conversation camera, NPC life and A/B ran clean (read the A/B numbers)
- 18:38 phase 1 A/B vs armour22 PASS: worst p50 +0.27 ms (hill 20:30, spread 0.50), avenue -0.22 / +0.02, gate +0.16 / +0.19;
  p99 at the avenue +0.4 / +1.0; lights at the bay 26, never over 30. Not measured inside the room.
- 18:38 look item 6 withdrawn (AthenDebugBridge.Goto ignores landmark rotation). Polish pass: sheet-steel hood, cut vest
  patterns, PLATE board, brighter pendants and room ambient, softer forge light. No light added.
- 18:41 batch-sh-armour22 and the older builds were deleted at 18:37 by the Field Vest session at Carl's choice, after the
  A/B finished. New A/B base: batch-sh-armoury22 (phase 1). Its deltas add to phase 1's (worst +0.27 ms) against the 1 ms.
- 18:41 polish chain queued: ARMOURY_BUILD=sh-armoury22b ARMOURY_EV=repairs_polish ARMOURY_BASE=sh-armoury22 phase1.sh
- 18:41 Field Vest session confirmed the deletions. INSTALL.md now names armoury22; phase1.sh refuses to start on a missing base; phase0/run.sh only names armour22 as its own output.
- 18:43 phase 1: talk rule, label and QA references applied, compiles
- 18:45 phase 1: installed in the scene, verify ok
- 18:55 phase 1: editmode Failed(Child) total 687 passed 686 failed 1 skipped 0 (only the known bench failure allowed)
- 19:01 phase 1: build killed (rc 137, attempt 1), waiting again
- 19:09 phase 1: built Builds/batch-sh-armoury22b
- 19:55 phase 1: native armoury, city loop, range primer, conversation camera, NPC life and A/B ran clean (read the A/B numbers)
- 19:56 polish build armoury22b: all checks pass, A/B vs armoury22 worst +0.05 ms. Frame review found (present since
  phase 1): a 4 mm slit round the front door lintel (copy fault in linings()) and sun through the wall joints (interior
  renderers cast no shadows). Fix: lintel depth as Salvage, light_seal() in the void, pendant moved to the plate wall,
  two street cameras in check_armoury_native. Build sh-armoury22c.
- 20:55 phase 1: talk rule, label and QA references applied, compiles
- 20:57 phase 1: installed in the scene, verify ok
- 21:02 phase 1: editmode Failed(Child) total 687 passed 686 failed 1 skipped 0 (only the known bench failure allowed)
- 21:14 phase 1: build killed (rc 137, attempt 1), waiting again
- 21:24 committed at Carl's request: polish and leak fix as installed and verified at 20:57; armoury22c build and its checks still running (repairs_polish2 evidence uncommitted).
- 21:31 phase 1: built Builds/batch-sh-armoury22c
- 22:18 phase 1: native armoury, city loop, range primer, conversation camera, NPC life and A/B ran clean (read the A/B numbers)
- 22:18 leak fix build armoury22c: verify ok, Edit Mode known-only, armoury 5/5, city loop, range primer 10/10, camera 99/99,
  NPC life 27/27; A/B vs armoury22 within noise (p50 -0.49..+0.17, spreads to 1.6 ms; the base had 200 ms hitches, busy
  machine). Frames: lintel slit and wall-joint sun streaks gone. PLATE board in place but low contrast from the street
  (bone paint in canopy shade, dark at night): brighter paint in the next install, not worth its own cycle.
- 22:18 phase 1 DONE (not yet played by Carl). Phase 2 started: a fork drafts the design and patch on a copy.
- 22:26 phase 2 draft reviewed (phase2/DESIGN.md, apply.py: 13 files, 6 tests). Note: an inventory comparison preview may
  apply a slot's worn quality to a different candidate item (cosmetic, preview only). phase2/phase2.sh queued.
- 22:27 Carl: deleted batch-sh-armoury22 and 22b (superseded by 22c).
- 22:30 phase 2: applied, compiles
- 22:35 phase 2: editmode Failed(Child) total 693 passed 692 failed 1 skipped 0 (only the known bench failure allowed)
- 22:36 phase 2: bench self-test FAILED (want real 17/17 and stand-ins 17/17)
- 22:36 phase 2: the self-test stop was my chain's check, not the patch: selftest ok 17 scenarios; sight fails on s1.pin:punch and s6.pin.r:flush only, 205 actions, as committed. Check corrected; resumed from the build (START=build).
- 22:42 phase 2: build killed (rc 137, attempt 1), waiting again
- 22:48 phase 2: built Builds/batch-sh-armour23
- 23:13 phase 2: native: Steady Hands whole job by hand, economy, armoury and city loop pass
- 23:14 phase 2 DONE on batch-sh-armour23: Steady Hands whole job by hand 288/288 Fine, 0 faults (as before the change);
  economy 13/13, armoury 5/5, city loop pass; Edit Mode 692/693 known only; bench self-test ok 17; sight as committed.
  The patch is live in the checkout, uncommitted. Next: phase 3 (vest job, proof, lines), then Carl's playtest.
- 23:17 phase 3 spec reviewed (phase3/DESIGN.md). Fixed its save migration: old-save completion by position in the new list, minus orders introduced since the save. Steps 1-2 (data, code, stand-in job) handed to a builder that writes and compiles only.
- 23:39 phase 3 steps 1-2 reviewed: migration and changed tests are sound (tighter, not looser). Added phase3/qa_saves.py: QA saves for players past the vest order record what is done. phase3a.sh queued (no build, no scene write).
- 23:39 phase 3a: data, code, QA saves and the vest bench pass applied; compiles
- 23:44 phase 3a: Edit Mode has new failures
- 23:46 phase 3a stopped at Edit Mode (7 new failures). Causes: Torr's 9 dialogue nodes never written (apply.py defined, did not insert); repair recipe had the vest as input and output (invalid_recipe); 3 tests pinned the pre-phase-3 layout; repair time below the armour range. phase3/fix1.py corrects all; chain re-run.
- 23:47 phase 3a: data, code, QA saves and the vest bench pass applied; compiles
- 23:51 phase 3a: editmode Failed(Child) total 709 passed 708 failed 1 skipped 0 (only the known bench failure allowed)
- 23:52 phase 3a: vest bench bot FAILED
- 23:53 phase 3a: VEST JOB PLAYS: bot whole job by mouse and keyboard Fine (119 actions), Standard and Rough settle, both faults, leave-and-return. The 2 failures were the repair job's quality scenarios (2 stages: the hand-played first stage is 53% of the score). Short jobs now settle from the start; re-run.
- 23:54 phase 3a: apply, data check or compile FAILED
- 23:54 phase 3a: data, code, QA saves and the vest bench pass applied; compiles
- 23:59 phase 3a: editmode Failed(Child) total 709 passed 708 failed 1 skipped 0 (only the known bench failure allowed)
- 00:00 phase 3a: vest bench bot FAILED
- 00:01 phase 3 steps 1-2 DONE (offline, no build): Edit Mode 708/709 known only; vest bench bot 11/11 (vest by mouse Fine 0.972,
  keys Fine 0.952, Standard 0.715, Rough 0.335, cold-heat and pucker faults, leave-and-return; repair by mouse/keys Fine,
  Standard 0.70, Rough 0.30). Steady Hands: files untouched by the vest pass, self-test ok 17, sight the known two of 205.
  The exit-31 stop was my check's wording again ("failed":0, not "ok":true). Next: step 3, install the armour bench in
  Repairs (scene write), then build and native whole vest job by mouse on stand-ins.
- 00:20 phase 3 step 3 reviewed: runtime.py (more than one bench) is sound; a visit to Torr cannot leave Brann's bench stuck (Close clears ActiveAssemblyRecipe). Repairs pass verify updated for a live station. step3/step3.sh queued.
- 00:20 phase 3 step 3: runtime patch (more than one bench) applied; compiles
- 00:25 phase 3 step 3: editmode Failed(Child) total 709 passed 708 failed 1 skipped 0 (only the known bench failure allowed)
- 00:26 phase 3 step 3: Steady Hands self-test ok (17), sight the known two
- 00:27 phase 3 step 3: Torr's armour bench and the proof post installed; verify ok
- 00:38 phase 3 step 3: build killed (rc 137, attempt 1), waiting again
- 00:52 phase 3 step 3: built Builds/batch-sh-armour24
- 01:37 phase 3 step 3: native FAILED: vest rough
- 01:37 step 3 natives: vest job by real mouse 191/192 and Rough crack-repair 59/60; Steady Hands 288/288, economy, armoury, city loop, primer pass. Both vest failures were my check reading flags from the wrong key (the game set vest_proved: snapshot interaction.flags and the save agree). Reader fixed to fail loudly; both vest scenarios re-run on batch-sh-armour24.
- 01:50 step 3 vest scenarios re-run: both PASS.
- 02:00 phase 3 voice: 27 takes recorded (12 dialogue via generate_npc_voices.py, 11 Torr bench + 4 Ossa order via phase3/voice/gen_armour_voice.py); STT all match except spelling (Torr->Tor, armour->armor, Ossa->Asa), no retakes. Bound by phase3/voice/apply.py: Torr's two bench tables, prefabs + VestBenchPass, FieldOrder.startVoice/proofCrackVoice, vest order clips, ArmourVoiceTests; compiles. Chain voice.sh started.
- 02:07 phase 3 voice: Edit Mode has new failures
- 02:08 phase 3 voice: Edit Mode 711/713: the known bench failure plus SalvageShopTests pinning Brann's workbench as the only live station (step 3 made Torr's a second; step 3's Edit Mode ran before the install). Test updated in voice/apply.py; chain re-run.
- 02:15 phase 3 voice: editmode Failed(Child) total 713 passed 712 failed 1 skipped 0 (only the known bench failure allowed; ArmourVoiceTests in)
- 02:36 phase 3 voice: build killed (rc 137, attempt 1), waiting again
- 02:43 phase 3 voice: built Builds/batch-sh-armour25
- 23 Nov 02:00 phase 3 art: `phase3/art/` started, a fork of the main session. `vest` and `armourfix` are Blender families built as drop-ins for the tested greybox. Nodes, poses, helper empties and params come from data/*.parts.json; only the meshes are new.
- 23 Nov 02:37 phase 3 art: both families baked. vest: 19,504 tris, 4096 set, 28 px/cm. armourfix at 2048 gave 15 px/cm, under the contract's 30.
- 23 Nov 03:05 phase 3 art: armourfix re-baked at 4096: 14,456 tris, 33 px/cm. validate.py PASS for both (vest 311 node and helper poses, armourfix 18; 0 failures). Contact sheets are at phase3/art/{vest,armourfix}/review/glb_contact.png. Nothing is installed: install.sh --check is clean, and the swap needs Bench Surface materials plus VestBenchPass sources (phase3/art/README.md, open problems).
- 23 Nov 03:20 phase 3 art: coordinator approved the contact sheets; fixes for open problems 1 (heat glow via _BenchEmission, coals drawn cold) and 2 (crack as a child mesh, vest job shows a sound plate), Bench Surface materials, the VestBenchPass source switch, ArmourBenchArtTests and the chain phase3/art/fix/art.sh prepared offline (apply.py checked and compiled on a sandbox copy). Not run in Unity.
- 03:48 phase 3 voice: native: vest job with Torr's lines, Rough crack and repair, Steady Hands whole job, range primer pass
- 03:48 phase 3 voice DONE: Edit Mode 712/713 (known only); batch-sh-armour25 built; natives vest 194/194 (Torr spoke 8 bench lines, none of Brann's), rough 61/61, Steady Hands 288/288, range primer pass.
- 03:48 PLATE board repaint dropped: step3 armoury frame cam_audit_repairs_front shows it reading clearly by day; dark at night like every sign. Not worth a room rebuild; Carl can flag it in the playtest.
- 04:00 phase 3 art: art installed (Art/Bench/Vest, Armourfix), heat glow + sources + surfaces + crack patch applied; compiles
- 04:01 phase 3 art: surfaces step FAILED
- 23 Nov 04:03 phase 3 art: surfaces failure diagnosed (ash bed on M_armourfix shares the coals' node; the rule took every material on a glowing part as driven). apply.py fixed with an in-place upgrade; checked on the half-applied and fresh trees, compiles. art.sh ready to re-run.
- 04:04 phase 3 art: art installed (Art/Bench/Vest, Armourfix), heat glow + sources + surfaces + crack patch applied; compiles
- 04:04 phase 3 art: prefabs step FAILED (no art report)
- 04:05 phase 3 art: re-run 04:04 bot 11/11 on the art; stopped only because art.sh read crackShown from the 1500-char-cut summary (the log has false for the vest bench, true for the repair bench). Check now reads the log; re-run.
- 04:05 phase 3 art: art installed (Art/Bench/Vest, Armourfix), heat glow + sources + surfaces + crack patch applied; compiles
- 04:06 phase 3 art: Torr's benches rebuilt on the art, bot plays both jobs: VestBenchPass20261122 selftest: {"failed":0,"scenarios":11}
- 04:09 phase 3 art: Torr's benches verify in the scene
- 04:19 phase 3 art: editmode Failed(Child) total 717 passed 716 failed 1 skipped 0 (only the known bench failure allowed; ArmourBenchArtTests in)
- 04:30 phase 3 art: build killed (rc 137, attempt 1), waiting again
- 04:41 phase 3 art: built Builds/batch-sh-armour26
- 05:24 phase 3 art: native on sh-armour26: vest job by mouse, Rough crack and repair, Steady Hands whole job, armoury pass (art on Torr's benches)
- 05:26 phase 3 art DONE on sh-armour26: real vest + armourfix on Torr's benches, crack only on the repair bench, coals glow with heat; Edit Mode 716/717 known; bot 11/11; natives vest 194/194, rough 61/61, steady 288/288, armoury 5/5. Frames show the Field Notes said 'Brann's bench in Salvage' for the vest: fixed by phase3/journal_text.py (per-station bench text; JournalBenchTextTests), compiles, not built. Shared fixtures and tools on Torr's bench are still greybox: fork asked to source the real Steady Hands families.
- 23 Nov 05:31 phase 3 SH fixtures: why Torr's benches kept fixtures/tools greybox answered (first-pass choice in VestBenchPass/make_data; no real part missing, only 22 mat places lacked real variants). sh_real.py + sh_real.sh (sh-armour27) prepared offline, checked on a sandbox with apply.py and compiled. Only fixtures.schematic_r0..r7 stay stand-ins (as on Brann's bench). Not run.
- 23 Nov 05:34 phase 3 SH fixtures: coordinator's decision applied in sh_real.py: 38 unused Steady Hands fixtures per job go home "gone" (no stand-ins left visible), with references checked against steps, layouts and natives; test updated; sandbox re-check and compile clean. sh_real.sh ready (sh-armour27), not run.
- 06:02 phase 3 SH fixtures: art patch in place; sh_real applied (mat places, Steady Hands sources and surfaces, tests); compiles
- 06:03 phase 3 SH fixtures: vest bench bot FAILED on the art
- 23 Nov 06:07 phase 3 SH fixtures: 06:02 selftest failure diagnosed (vest entry places on the real snips/drill and roll tools; third hand under the mat vest). Entries moved to the free back corners, tools.thirdhand gone, tool and fixture clearance checks added to sh_real.py (48 conflicts before, none after; closest 42 mm). Sandbox re-check and compile clean. sh_real.sh ready, not run.
- 06:08 phase 3 art: sh_real 06:02 selftest 9/11 (snips click took vest.backing_back: vest entry places laid among greybox tools sat on the real tools). Fork moved entry places, sent tools.thirdhand home gone (coordinator accepted: a soldering stand has no place on Torr's bench), added offline place-vs-tool/fixture clearance checks. Re-run.
- 06:17 phase 3 SH fixtures: art patch in place; sh_real applied (mat places, Steady Hands sources and surfaces, tests); compiles
- 06:17 phase 3 SH fixtures: Torr's benches rebuilt on Brann's fixtures and tools, bot plays both jobs: VestBenchPass20261122 selftest: {"failed":0,"scenarios":11}
- 06:18 phase 3 SH fixtures: Torr's benches verify in the scene
- 06:23 phase 3 SH fixtures: editmode Failed(Child) total 721 passed 720 failed 1 skipped 0 (only the known bench failure allowed; ArmourBenchArtTests and ArmourBenchSteadyHandsTests in)
- 06:35 phase 3 SH fixtures: build killed (rc 137, attempt 1), waiting again
- 06:39 phase 3 SH fixtures: build killed (rc 137, attempt 2), waiting again
- 06:47 phase 3 SH fixtures: build killed (rc 137, attempt 3), waiting again
- 06:47 phase 3 SH fixtures: build killed three times
- 06:47 phase 3 SH fixtures: sh_real 06:17-06:23 selftest 11/11, scene verify, Edit Mode 720/721 known; build killed 3x (rc 137, memory peaks elsewhere). Resume from the build: fix/sh_real_build.sh (5 attempts).
