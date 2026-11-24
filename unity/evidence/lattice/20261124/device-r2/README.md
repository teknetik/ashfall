# Lattice wrist and boot · native r2

Linux development build `2920e9f59e223de1a8dea3fa6725da002827dd5a` at 1920 × 1080. The screenshots are full native frames.

| Capture | What the frame shows |
| --- | --- |
| [Optical boot](optical-boot.jpg) | Fresh character, core hardware online and Cartography absent. |
| [Bare wrist in first person](first-person-bare.jpg) | Bronze housing, side controls and green display at lower left. |
| [Third-person reveal](third-person-reveal.jpg) | The character checks the fitted processor before the menu becomes opaque. |
| [Wrist with bracers](first-person-guards.jpg) | The green display remains readable above the fitted bracer. |
| [Pistol handoff](pistol-handoff.jpg) | F1 after drawing the pistol lowers the weapon for the wrist check. |
| [Rifle handoff](rifle-handoff.jpg) | The rifle uses the same wrist reveal and restores its view model on close. |

The menu overlaps part of the processor in the first-person views. The processor face remains readable. The unarmed first-person idle leaves the overlay camera disabled. The native draw-call counter returned zero throughout the profiled scene, so it cannot quantify the cost of the wrist. The original PNGs and raw traces are in `~/.local/state/ward-programme/lattice-20261124/native/lattice-device-r2` on Dawn.

The pistol and rifle originals are in the sibling `lattice-device-r2-complete-retry/legacy` trace. The run also verified Tamsin’s chip transactions, buffer fitting and recalculation, program suspension and resumption, Nano Repair’s effect and cooldown, and the wrist mount during backpack set-down. The Field Scan and final Continue sequence required a recheck after correcting the scan test’s landmark.
