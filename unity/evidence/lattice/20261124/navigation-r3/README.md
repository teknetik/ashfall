# R3 navigation and contextual interface

The native Linux player from `acf34645e` ran the following checks on the private QA display. All report JSON files are from their original runs.

- Navigation passed 34/34. The journey purchases both field chips from Tamsin, tests the NCU limit, observes live tactical contacts and the first legacy signal, and reads the echo after Continue without replaying the initial encounter. The 720p check measured clearance around the moved minimap and between the carried-risk badge and the NCU readout.
- Showcase interface passed 22/22. The route checks settings and persistence, Adaptive and Full HUD, and photo mode.
- Locker and journal passed 39/39. The route leases and enters the home, stores and retrieves salvage, checks legacy and typed hotbar data, uses the correct field treatment, and restores the bunk and locker state on Continue.
- The live bench route passed 57/58. It reached stage 2 by mouse, pinned and unpinned the recipe by key, and preserved the exact stage and next action on leaving and re-entering. The tutor geometry check passed at 720p. At 1080p the keyboard label met the bottom border. The two tutor captures and their geometry snapshots retain this finding for comparison.
