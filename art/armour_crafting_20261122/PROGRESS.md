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
