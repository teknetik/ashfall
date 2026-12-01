# Pip and player run review

The two MP4 studies show the production meshes at their respective playback rates. The studies use a fixed camera and a simple CPU material preview. The player study samples the authored bone rotations and skin weights before the game's grip, armour and look layers. The Pip study reconstructs the rigid hinge poses with the imported mesh and extension geometry.

[Pip rig comparison](pip-rig-study.mp4) · [Player clip comparison](player-run-study.mp4)

## Movement measurements

Pip’s original follower capped travel at 3.8 m/s and advanced a cycle every 0.598 m. The revised follower tracks the player's configured running speed with 15% in reserve after turns. At 6 m/s its cycle is 2.61 m, with each foot planted for 35% of its cycle. Each thigh and shin has 0.16 m of actuator travel. The resting chassis rises by about 0.30 m over the former standing pose. The shafts retract on the rescue tray.

The five focused EditMode cases passed. The actual imported soles reached 0.174 m clearance at the 3.4 m/s walk and 0.300 m at the 6 m/s sprint. Maximum horizontal displacement between successive flat-ground stance samples at 120 Hz was 0.32 mm walking and 0.12 mm running. The sprint passed with reduced motion on and off. The folded knees measured 124 degrees and the navigation test routed around cover. [Test results](editmode.xml)

The player run retains the source rig's foot contacts. On the source skeleton the highest recovering ankle moves from 0.838 m to 0.593 m. The largest left upper-arm backswing moves from 91.3 to 41.5 degrees. At 6 m/s the authored cadence moves from 4.60 to 4.08 steps per second. The source clip and generated clip use the same contact phase, duration and bone paths. [Player motion inputs](../../../art/player_run/inputs.sha256)

The combined focused selection passed 22/22, including the player's new prefab binding, stance retention, lower heel and cadence check, plus the saved-scene collarbone and loop closure check. [Results](player-and-journey-editmode.xml)

## Ward sprint

The shared R10 Linux development build succeeded with zero errors. The native case loaded an isolated repaired, linked companion and ran the unencumbered player east from the west road using the D and Shift keys. The camera followed from the side. Of the physical player updates, 159 recorded the grounded run clip above 5.6 m/s. Across 99 sprint observations the player advanced 18.60 m and Pip advanced 18.23 m. The maximum centre separation was 2.18 m. Both knee flexions alternated during travel. The player exited with code 0 and the complete log scan was clean. Visual review shows both full silhouettes in the latter part of the capture. The near wall shortens the camera boom at the start.

[In-game sprint](native-r10/pip-run.mp4) · [Measured results](native-r10/result.json) · [Player movement trace](native-r10/motion.json) · [Build identity](../../../art/berms_journey_20261130/candidate-r10-identity.json)

The sprint recording and measurements above are from **R10**. The R11 source comparison confirms the same Pip gait, player run clip, prefab and movement settings. The later edits cover cargo handling, Guard target selection and their tests. [R10 to R11 source comparison](../berms_journey/20261130/r10-r11-source-delta.json)
