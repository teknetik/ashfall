# Lattice wrist processor

The wrist processor is authored for the hero base's left forearm. The mesh has two pieces, an adjustable canvas strap and a low-profile bronze housing. The dark green lens carries static phosphor traces and a separate link LED. The screen and LED use emissive materials and cast no light into the scene.

Run `python3 art/lattice_wrist_20261124/build_processor.py` to regenerate the glTF from its editable metre-scale dimensions and material values. The file loads from `Resources/Lattice/WristProcessor.glb`. Its dorsal axis and wrist placement were measured against `TS_FPArms.glb`. Cloth, glove and bracer fits share the same attachment and adjust the strap and housing separately.

![Wrist processor from two angles](processor-preview.png)

Two CPU-rendered views of the exported glTF show the strap, housing, controls and lit display. The native review checks fit on the character, the arm transition and scene lighting.

The worn processor mounts on the third-person skeleton and both weapon view models. The brief first-person check reuses the view-model skin and its glove and bracer mirrors on the existing weapon overlay camera. The wrist pose yields to weapon handling, and Reduced Motion bypasses it. Third-person posing changes only the left arm and restores the underlying pose each frame.

Review in the native build with no armour, with gloves and with bracers. Open and close the Lattice while walking, while aiming a pistol, during a rifle holster and while unarmed in first person. Check that the device sits above the bracer with a closed strap, the screen enters at lower left, the right arm stays outside the check, and the next aim returns to the authored grip. Repeat with Reduced Motion and photo mode. The attachment, skin clearance and pose still need that in-game review.
