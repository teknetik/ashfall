# Scan card stills

Pictures of what the ocular HUD's scan card is looking at (concept 2's portrait in SCAN RESULT), loaded by
`OcularStills` (`Scripts/Interface/Lattice/OcularArt.cs`). One PNG per colonist, named after the colonist's definition
id (`npc_mira.png`), and one per droid kind, named after its display name (`droid_feral_gunner_droid.png`). A target
without a file keeps the card's icon.

## How they were made (25 November 2026, a3-hud)

Captured from the running development player, not drawn or generated:

1. `capture_hud_native.py` with `HUD_PHASE=stills` launches the interface fixture at 13:00.
2. For each colonist the QA bridge command `{"action":"hudStill","kind":"npc","npc":<id>}` holds the main camera
   (FixedView) in front of the colonist's head bone, 0.62 m of view height at a 22 degree field of view, 15 or 195
   degrees round the colonist's facing, with the HUD hidden. The camera waits 1.4 s on the subject so its textures
   stream in, then the command is sent again with a capture name, which frames and captures in the same frame.
3. For the droids the same is done at the Outer Berms droid sites with the Tactical Sensor fixture
   (`"kind":"droid","droid":<display name>`, framed from feet to bar anchor), 20 or 160 degrees round.
4. The script crops a centred square of 0.78 of the frame's height and scales it to 256 x 256 (Lanczos).
5. The frames facing the subject were chosen by eye and copied here under their keys. Nothing was retouched.

The game has no post-processing (ARCHITECTURE section 9), so the stills carry the scene's own lighting at 13:00.
Run folders: `~/.local/state/ward-programme/ashfall-interface-20261124/native/hud-stills1/stills/` (droids) and
`hud-stills2/stills/` (colonists).

Made: eleven colonists (Brann, Daro, Linn, Mira, Nadje, Ossa, Pell, Rell, Tamsin, Torr, Vex) and three droid kinds
(Feral worker droid, Feral gunner droid, Berms scavenger). Not made, so their cards keep the icon: Oren (from the front
the camera stood inside the wall behind him; from behind it showed the back of his head), the Scrap Reaper and the Post
Sentinel (they had left the sensor's list before the capture command reached them), the hounds and the Depot Foreman
(not met at the sites visited).
