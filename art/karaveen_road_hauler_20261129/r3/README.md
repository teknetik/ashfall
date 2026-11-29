# Karaveen Road Hauler 02 · R3

[Concept and matched before/after](road-hauler-comparison.jpg) · [Editable Blender source](road-hauler-r3.blend) · [Animated GLB](export/road-hauler-r3.glb)

The middle concept row shows a dark recess under the split ivory brow, worn indigo doors and loaded fabric compressed by webbing. R3 adds a folded brow, fixed quarterlights, a raised roof insert and a two-piece nose deflector. The power module carries paired discharge elbows and ferrules. The wheel metal and tyre surfaces pick up road dust. The exposed cargo rolls bunch between their ties and flatten beneath the longitudinal straps.

The comparison uses the existing R2 three-quarter camera and lighting for both neutral source renders, at 1400 × 900. The original middle row is cropped from the supplied sheet. The studio views show a squarer cab and a more regular freight stack than the drawing. The source opens in solid viewport shading. Use Material Preview or Rendered shading for the painted finish.

## Checks on Dawn

- Reopened the packed R3 in a fresh Blender 5.2.2 process. Compared all 1,679 inherited objects against R2, including vertex positions and topology on 1,554 meshes, parent relationships, world transforms and 17 socket IDs. Added 145 meshes. All 90 used source images were packed. [Preservation report](review/preservation.json)
- Exercised all 23 controls, including the doors, steering, suspension, service panels, cab tilt, power withdrawal, tailgate and tank lift. Passed 42 wheel sweeps, 18 damper checks, 72 rigid-link checks and 88 sampled service sweeps. [Mechanism report](review/mechanical-check.json) · [Open service pose](review/source/cab_service-f151.png)
- Reimported the portable GLB and compared 1,092 node poses across seven frames. The export has 198,128 triangles, 113 animated nodes and 48 embedded images. Translation, rotation and bounds matched within the reported precision. [Round-trip report](review/export-check.json) · [Embedded resources](review/portability.json) · [Reimport render](review/reimport/front_three_quarter-f1.png)
- Inspected the lashings and rear tank in the freight close-up. A first cloth wrap protruded through the webbing at the crown. The final mesh flattens beneath the strap. [Freight close-up](review/source/cargo_detail-f1.png)

This is an isolated Blender art revision. Unity integration, driver fit, native lighting and driving qualification remain with the integration owner. [File hashes](review/SHA256SUMS)
