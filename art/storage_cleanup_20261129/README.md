# Ward build consolidation and storage cleanup —29 November2026

The single current native Linux player is **yard-mule-r12** at `unity/AthenHill/Builds/batch-final-20261127`. It already combines all four Courts, oasis, Karaveen/Freight/Works/Growers, the drivable Yard Mule, dock workers and voiced delivery mission. The installed package was rechecked against the delivered manifest: all346 files, modes and symlink targets match, and all184 recorded final source files match. No game source or package byte changed, so no redundant rebuild was needed. A user running this retained player was left alone.

Disk usage fell from99% to75%, with about229.9GiB free at the latest measurement. Actual free-space gain is215.9GiB; logical directory sizes overstate physical savings because storage can share blocks.

## Removed and preserved

- Removed23 superseded generated Linux players from programme state, including old baseline/rejected/installed-before copies. Their file inventories and runtime hashes are retained in `retired-player-inventory.json`; historic raw evidence and original qualification records were not rewritten.
- Removed all four old Gemini swarm worktrees through Git. Each had zero tracked changes and zero ignored files. Their six non-ignored files were byte-identical to existing files in the main checkout. The sole unmerged commit adds only `art/deep_sites_20261126/CONTRACT.md`; that exact document was copied into the main checkout before removal. All branch/commit references remain.
- Kept the main dirty checkout, all unique source/assets/art, saves, source snapshots, native reports/media/failed attempts and Git history. `tracked-changes-before.patch` protects the pre-cleanup tracked edits. No reset, commit, push or Day deployment occurred.
- Kept the current Unity import cache and unrelated projects/download caches. The large space recovery came from this project's redundant players/checkouts.

## Recovery and branch scope

**Old runnable package paths in historical delivery records have been retired by Carl's explicit cleanup request.** Source recovery/snapshots, manifests and verification evidence remain. Rebuild a deliberately selected historical source if needed; do not expect an old `baseline-*` or `installed-before-*` player to remain on disk. Current source/package is preserved.

A wider branch audit found older voice work and an Anchor experiment beyond the completed district/vehicle sessions. The navigation branch has patch-equivalent changes already present. The Anchor layout predates the replacement interface (`unity/DESIGN.md` documents retired surfaces). Those refs are preserved; they were not blindly overlaid on the accepted current interface. Carl was asked whether to include those older branches in a further integration. See `branch-content-audit.json`.

## Audit files

`installed-package-verification.json`, `source-verification.json`, `retired-player-inventory.json`, `retired-players-removed.json`, `worktree-removal-inventory.json`, `cleanup-actions-complete.json`, `result.json`, `git-status-before.z`, `tracked-changes-before.patch` and `worktrees-before.txt` record the exact operation. The cleanup script uses explicit project roots, both shared locks and live-use guards; it permits the retained normal player to keep running. Its initial broad engine guard stopped before any removal when the user launched that player, then was narrowed to leave that exact retained executable alone.
