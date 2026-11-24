# Lattice verification on Dawn

The [managed test record](managed-logic.txt) contains the tested revision and each executed case. All 38 checks passed using the game and test assemblies compiled from the integration tree. These cover software installation and suspension, typed hotbar bindings, navigation, the wrist animation curve, archive redaction the Archivist, dialogue layout, Adaptive HUD and settings defaults.

The [baseline interface run](baseline-interface.json) passed 22 checks on the existing Linux development player in `batch-final-20261124`. The [quiet field capture](baseline-quiet-1080.png) shows its Adaptive HUD at 1920 × 1080. The compass and hotbar bounding rectangles occupied 4.35% of that frame. This measurement describes the previous UI.

The first staged binary was built before 46 Git LFS models had been materialized in the integration worktree. The [local checkout record](worktree-assets.txt) verifies all 46 models were restored before retrying. The source [wrist model preview](../../../../art/lattice_wrist_20261124/processor-preview.png) shows the original prop.

## Native acceptance

On 24 November, the Dawn watchdog stopped packaging at 10:44 when host swap reached 29,457 MB. It also stopped the headless Edit Mode attempt at 10:58 under host memory pressure. Unity exited with code 137 before writing test results. The warmed build and player checks are queued behind the running game. Candidate screenshots, end-to-end results and comparative timings are pending.
