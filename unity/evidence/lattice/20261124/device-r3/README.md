# Lattice device · native r3

Linux development build `19050fe0a38f85ca32e0821908f5c9ca17f1370f` at 1920 × 1080. The real-input [device journey](report.json) passed all 51 checks across first boot, progression and Reduced Motion.

Opening and closing the terminal after drawing each weapon restored its first-person view. The [pistol](pistol-resumed.jpg) and [rifle](rifle-resumed.jpg) frames show the resumed weapon poses. The rifle partly hides the processor housing at hip height. [r2 wrist captures](../device-r2/README.md) show the processor face in first and third person.

Unarmed first-person idle did not enable the overlay camera. The first-person sample had a 13.30 ms median and a 17.33 ms p95 across 173 frames. The third-person sample had a 15.17 ms median and a 21.04 ms p95 across 152 frames. These samples use different camera modes. The OpenGL draw counter returned zero and cannot isolate the renderer cost of the wrist.

The raw PNG files, sample traces and QA save stay in `~/.local/state/ward-programme/lattice-20261124/native/lattice-device-r3` on Dawn.
