# QA infrastructure and retained attempts

The first native capture attempt could not connect to private display :5. Its
report is retained as a failure, not qualification. No X5 listener or live lock
PID remained. Only the verified dead, user-owned X5 socket/lock were removed;
the private output was restarted with the existing QA display helper.

A later queue stalled because Xwayland inherited both job-lock file descriptors.
`lslocks` identified private Xwayland PID 714858 holding `unity.lock` and
`blender-1.lock`. The Area 3 `native.sh` now closes descriptors 7/8 when invoking
`qa_display.sh up`. The queued preliminary connections case was stopped before
its player launched. No gameplay-code change or watchdog bypass was needed.

The r3 capture checker passed as an image-production check, but art review rejected
the unlit wash shelter. The r4 scene turns its front lamp inward and adds an inward
lamp on the opposite shelter post. r3 screenshots, its package identity and raw
jobs remain preserved separately. Final qualification must use r4 reports and
actual day/night review, not the preliminary capture result.

All player runs use private display/input, private save fixtures and the supported
3,072 MB texture-streaming override. Diagnostic scans stop before profiling.
Shipping settings, the OpenGL API and the watchdog remain unchanged.

The r4 run confirmed the descriptor fix: `lslocks` showed the QA wrapper owning
both shared locks, while private Xwayland PID 746375 owned only its NVIDIA cache
locks. The display no longer owns the Unity/Blender job locks.

The legacy `qa.launch` creates a separate player scope (12 GB max / 10 GB high)
from the outer harness scope, with no swap limit. This explains the outer sampler's
small harness-only memory peaks. Current player scope `run-p794980-i745232.scope`
showed 9,230,770,176 bytes peak, zero swap peak and zero high/max/OOM events.
Its swap guard was set to 1 GB. Live OOMPolicy updates are unsupported; future programme launches
use a private PATH shim to add that swap guard, OOMPolicy=kill and a `ward-native-player-*` name,
so the existing watchdog also sees the actual player. The shared legacy helper
and game code remain untouched. Outer job memory samples are not player RSS.
