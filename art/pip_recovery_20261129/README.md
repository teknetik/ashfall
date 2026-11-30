# Pip and Second Shift Robot Repair

Beyond Ossa’s checkpoint, a two-note whistle cuts through the Outer Berms. A small maintenance walker is sitting beside a feeder reel. Its first words warn the player about the wire that caught its knee. A fresh contact brush keeps its regulator alive long enough for it to ask for a ride.

**Two Notes in the Dust** begins within earshot of the depot-road bend. The brush clips off the old reel nearby. A player can meet and stabilise Pip before earning use of the Yard Mule.

**Room on the Bed** opens after the field repair. Once *A Load for Freight* is paid, the shop can call the empty Yard Mule to West Gate. The player parks beside Pip, lifts it by the handles, secures it in the bed and drives it through West Gate to Second Shift. Only Pip and its attached handling tray occupy the load socket. The brush and replacement spindle travel in the player's pack. Second Shift's service stand and the matching blue witness marks on a Tool Exchange return lead to the final repair.

Pip stands, takes its own weight, then asks for permission to keep the player's call sign. Accepting installs its companion link. The link needs one free point of Lattice capacity, and Pip can wait at the shop when capacity is occupied. The encounter follows the voluntary companion handshake in the project's *Core Narrative and Gameplay Vision* and the machine links in [Ward lore](../../lore.md).

## Character

Pip is the working name. The player's reference guided the long brow, open neck, narrow casting and tall articulated legs. Ward-specific features include a pocket continuity tester, a replacement shin guard, two inspection marks on the serviceable knee and a pair of survey optics. A single physical model folds on the tray, rides, unfolds on the stand and walks with the player.

The brow and breastplate are torn through to their inner skins. The surviving survey optic sits beside an empty socket. Behind the broken grille the regulator windings, burnt brush holder and wire ends are exposed. A field splint supports the stripped thigh and frayed binding holds the replacement shin guard below the two blue witness marks. The tilted pan mount carries the head low when Pip folds on the tray.

[Build source](build_pip.py) uses the project's [AnyMachine hard-surface kit](../karaveen_yard_mule_20261128/source/anymachine_hs.py) at revision `d5e8889eef0b33e0bbe62ddca6f713f94b154b68`. The [MIT licence](../karaveen_yard_mule_20261128/source/ANYMACHINE-LICENSE) accompanies it. The [finish baker](salvage_finish.py) maps chips to the panel boundaries, scorch to the failed contact, oil to the knee and dust to the feet. Three embedded 2048 px maps carry the colour, roughness/metalness and tangent normals. Named vertex groups in the Blender file identify the individual mechanical pieces.

Run `build_pip.py` in a booked headless Blender slot. Set `PIP_FINISH_PYTHON` to a Python interpreter with NumPy, Pillow and SciPy. The build packs the finish into the editable scene and game resource, then reimports the GLB for the three CPU renders. Run `check_pip.py` with NumPy to check the exported materials, joint hierarchy, foot height and shin-mount ends.

The current export is 1.24 m tall standing. Folded, it measures 0.44 m wide, 0.40 m deep and 0.83 m high. The rig retains the 14 original joint transforms. [Folded rescue pose](Pip-folded.png) · [Standing](Pip-standing.png) · [Broken brow and regulator](Pip-damage-detail.png) · [Editable Blender file](Pip.blend) · [Unity resource](../../unity/AthenHill/Assets/AthenHill/Resources/PipMaintenance.glb) · [Export checks and fingerprints](../../unity/evidence/pip_recovery/20261129/scrap-pass.json).

## Runtime

[Encounter prefab](../../unity/AthenHill/Assets/AthenHill/Art/PipRecovery/West%20Gate%20robot%20recovery.prefab) · [mission interactions](../../unity/AthenHill/Assets/AthenHill/Scripts/Berms/FirstRobotEncounter.cs) · [walker](../../unity/AthenHill/Assets/AthenHill/Scripts/Berms/PipWalker.cs) · [native rescue check](../../unity/tools/check_pip_rescue.py).

The rescue has its own persistent receipts. A successful handoff changes Pip’s durable seat at the animation's release frame. Loading a save while carrying returns the tray to its last durable seat. The freight crates, payment and replay protection keep their original receipts.
