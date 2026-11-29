# Residential finish

The first block retains the tested 30 × 26 m housing envelope, 14 × 18 m courtyard, four-metre streets and two wall passages. The northeast room is open; the other dwellings remain closed massing and upper floors are inaccessible.

`author_residential.py` authors the elevations, window recesses, sills, lintels, teal shutters/doors, roof copings, service pipes and replacement wall portals in Blender on `art/ward_masonry_kit/ward_masonry.py`. Stone courses and block variation use deterministic seed 271127. UV0 carries metre-scaled tiling, UV1/2 carry the shared kit's wear/rust channels; vertex colours carry block tint and sampled sky occlusion. The game reuses the existing VH_, WS_ and PV_ material assets and their existing Poly Haven texture provenance. No new paid generation or texture set is involved.

`residential-finish.blend` is the editable geometry source. `residential-lookdev.blend` adds linked PBR preview nodes and four CPU Cycles review cameras. The look-development ground and scale figure are excluded from the GLBs. `Models/Residential_LOD*.glb` inside the Unity art directory contains geometry only. Imported originals remain intact; separate mesh assets add Unity UV distribution metrics for mip streaming, and `ResidentialFinish.prefab` maps them to the saved Ward materials.

Four existing Ward wall-lamp prefabs serve the courtyard and side streets on the existing night-only lighting circuit. Existing city lamps and global materials are unchanged. Greybox collision proxies remain authoritative; finish renderers replace their visible surfaces.

Native runs use 1920 × 1080, render scale 100%, High settings. A private 3,072 MB mip-residency budget is required on today's busy desktop after the watchdog caught a GPU allocation failure in the default-budget greybox traversal. The existing diagnostic probe applies this override; the residential driver then deactivates the probe before frame profiling to avoid its periodic resource scans. No shipping preset or player preference is changed. This environment qualifies comparisons at the recorded residency budget, not the unrestricted default texture budget.
