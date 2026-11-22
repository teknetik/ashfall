# SimReady props for Ward (22 Nov 2026)

Carl: pull and merge `ward/simready-assets-20261122`, cherry-pick the good assets, weather them, place them in game.
Installed together with the sandbag swap (`../sandbag_rework_20261122`). Not yet accepted by Carl.

## What is in
- Branch merged as 4ff3c484. Models (gitignored) came from Carl's Mac through Stella and Taildrop: 216 GLBs, archive
  sha256 in `transfer.sha256.txt`, all 72 metadata cards identical to the merge.
- 21 assets picked (`PICKS.md`), weathered by `weather_props.py` (repaint, fade, grime, chips, rust, sand; new atlas;
  three LODs). Dropped on sight: respirator (medical mask), machine guard (broken panel shading). Printed text removed:
  tote label, extinguisher label and hose text (colour, normal, roughness and metallic maps).
- 45 placements and the sandbag swap: `Editor/WardClutterPass20261122.cs`, scene roots **Ward clutter** and
  **Ward clutter review cameras** (15 `cam_clutter_*`). Committed as fc61a756 by the armour session at Carl's request.

## Run
    unity/install.sh install | verify | rollback        rollback was tested: byte-identical scene
    unity/native_batch.sh BUILD TAG steps...
Do not re-run the older installers that place WG_Sandbag* (West Gate, Berms expanse/variety, next level) without
running this install again afterwards. `install` starts with its own rollback, so it can be repeated.

## Tested on `Builds/batch-sh-clutter22b` (14:13; the tree of fc61a756)
- verify PASS, 0 problems. City loop PASS, range tutorial 10/10, Berms expansion 8/8, gunner separation 8/8,
  rifle quest 41/41, gate barrels 59/59, NPC life 27/27.
- Edit Mode 674/675: the failure (AssemblyBenchTests.APartHeldInPlace...) is the same as before this pass.
- Next-level enemies: 41/42, 42/42, 41/42; baseline 42/42 once. The failing check is the Fans camp pickup: the game
  showed the correct "Pack full, left in the cache" toast but the check reads `lastLoot`, which held the previous drop
  line. Cache 17 m from the nearest change. Judged a check race; the check was not changed.
- A/B against batch-sh-npc22 (3 alternating runs each), p50 delta: hill +0.14 / +0.39 ms, avenue +0.31 / +0.21 ms,
  gate -0.03 / +0.10 ms (13:00 / 20:30). Average fps: avenue 13:00 58.7 -> 56.4, hill 20:30 58.5 -> 57.5 (both were
  already under 60); hill 13:00 60.6 -> 60.0; avenue 20:30 60.6 -> 59.5, which takes it just under the 60 fps target.
- Lookbooks at 13:00 and 20:30: `unity/evidence/ward_clutter/20261122/after2`.

## Open
- Not played by hand: standing inside the split curved cover, bumping each new prop.
- Frame cost was not bisected. Texture memory of the 23 new texture sets was not measured.
- Low barriers on their own (Aquifer 3, watchtower doors) read a little sparse.
- The armour patch of 15:19 is later than everything tested here.
