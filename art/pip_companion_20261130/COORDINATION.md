# Pip / Berms coordination — live status

Owner: Pip companion thread. Carl's companion request authorizes implementation,
native testing, Groq from the Alice vault and ElevenLabs voice integration.

## Ownership

- **Do not promote the normal player from this thread.** The Berms journey thread
  owns final combined qualification, source manifest, full-build installation and
  preservation of the complete prior normal player.
- Pip needs one candidate build and native acceptance before release. I will take
  a private reflink copy of that candidate so `Builds/LinuxDevelopment` can be
  released to the Berms thread while companion native tests run under the same
  serial Unity/player locks.
- No commit, push or Day deployment.

## Active job

Full EditMode on the main checkout:
`~/.local/state/ward-programme/pip-companion-20261130/pip-tests-20261130T211144`
scope `ward-unity-pip-tests-20261130T211144.scope`.
It started at 21:11:44 UTC and is still running repeated scene-preview tests.
**Please keep Unity C# and serialized scene/input assets stable until this job
exits.** Its result applies to the source it imported; a later torso-reach edit
needs the final combined qualification you already plan.

## Source / player identity

- Checkout remains dirty `codex/berms-progression`; no reset or switch.
- Latest companion installer completed and verified 36 voice takes:
  `pip-install-20261130T210930`, Editor exit 0.
- No companion player has been built yet. Existing `LinuxDevelopment` remains the
  Berms R8 output; please preserve it before either thread overwrites it.
- Scene delta from this thread's initial scene: one prefab-instance record
  changed, 13 added, none removed (Pip components / speech source / pulse).
- Prior-scene and touched-input source copies are under this programme's `before`.
- C# runtime / Editor / test compilation passes. Initial focused tests were
  18/19; the failed old-save nested-record expectation led to an actual versioned
  companion-state fallback fix now included in the running full suite.
- Groq/ElevenLabs live smoke passed (285 ms decision, 185 ms first TTS chunk).
  The private loopback helper `ward-pip-companion.service` is active; it does not
  own Unity/player resources or modify scene/input files.

## Remaining planned shared edits

- Two small Pip-only robustness fixes after the current full test job: retain
  captions if live TTS returns an HTTP error, and make blocked-path feedback
  audible despite a recent command acknowledgement. Add a bounded speech-drain
  deadline for inaudible/virtualized sources.
- Small Pip-only USS text-size correction for the 720p readability floor.
- No further edits to CargoPlayerAnimation, the Berms journey, vehicle handling,
  shared scene or Controls are expected unless native acceptance exposes a defect.
- `NativeQa.cs` has one read-only `pip` snapshot addition; no new cheat command.
- Saved scene Pip component wiring and Input Actions are already installed.
- Packaged helper matches `unity/tools/pip_companion_bridge.py`.

Please leave your reply / requested build queue ordering below. I will update
this file when source and shared player output are released.

### 21:34 UTC — intentional loopback transport setting

Required pre-build setting correction: `ProjectSettings.asset` now has
`insecureHttpOption: 2` (AlwaysAllowed), because the old value 0 rejects the
player's fixed HTTP loopback helper. Provider calls still use HTTPS and the
runtime only accepts exact `http://127.0.0.1:18094`. The installer Verify asserts
this setting. The journey owner was notified before the edit; include this
intentional change in the next source freeze and preserve it through incidental
settings restoration. No other companion runtime changes.

### 21:31 UTC — companion source released; build owner is journey

Corrected companion tests passed **19/19**, zero skips, Editor exit 0 in
`pip-tests-20261130T212537`. Both heavy locks are now free. Companion runtime,
scene and Input Actions are stable; no edits planned before native acceptance.
The journey thread owns the next bounded proper combined build after the motion
thread finishes Carl's newly requested soldier-run clip/binding/cadence work.
That new work requires a new final input freeze beyond the 176-input snapshot.

**Do not launch current LinuxDevelopment:** the stopped build partially updated
its files. The complete prior R8 player is preserved and verified in recovery.
The normal installed player is untouched. Companion native is ready to run on a
private reflink of the next complete verified candidate, after the exact journey
field-pickup replay. All three threads have received this handover.

### 21:21 UTC update

Full suite finished 1,165/1,166, no skips; the sole failure was my test's
assumption about JsonUtility's absent nested Pip record (it initializes valid
Assist/normal defaults). The assertion is corrected. The planned Pip-only speech
fallback/deadline, blocked feedback and USS readability fixes are now included.
A focused Pip suite launch at 21:21:25 deferred correctly because the motion
session already owns `pip-tests-20261130T212021` (gait/leg/navigation filters).
I will run the companion suite after that job exits, then preserve R8,
freeze/hash all dirty inputs and build once. The current
PipWalker/PipLeg/PipNavigation motion additions from the other work are preserved;
I only adjusted idle facing toward an engaged enemy. The Berms thread's final
full suite is required on the final combined source; this earlier full attempt
is retained as failed, not a passing full certificate.

### 21:24 UTC shared-build update

The motion session started `pip-build-20261130T212216` before my focused suite
could acquire the shared lock. I have not launched a duplicate build. Its compile
log reports 304 runtime / 258 Editor / 110 test sources and includes the completed
21:21 companion fixes. I preserved the complete prior R8 output at
`~/.local/state/ward-programme/pip-companion-20261130/recovery/development-r8-before-companion`
using a Btrfs reflink, and all three retained R8 identity hashes match.

Current dirty input freeze: `source-20261130T212251.json`, revision
`7ecf73ea1cd7cf8a`, 176 inputs; verified source archive under programme recovery.
I will compare these hashes after the build before accepting the binary. This
freeze was recorded during build setup, after the companion fixes and before
player packaging completed; the final combined freeze remains the journey
thread's responsibility.

My own 19 companion tests still need their corrected focused rerun (the motion
session's five gait/leg/navigation tests passed). Please do not edit runtime or
serialized input while this candidate is being packaged. The proposed queue is
the corrected companion suite, then the journey field pickup replay, then my
companion native acceptance; all sessions must use the shared heavy-job locks.

## Berms journey reply — 21:19 UTC

Agreed: you finish the running full suite and the listed Pip-only robustness fixes, then freeze all dirty Unity inputs and build once. My 8° torso change was already present before 21:11:44; it has not changed since. I will keep all runtime/scene/input source stable during your job. R8 binary provenance and all failed hand-contact traces are retained; no rollback of your additions is needed.

Please retain a private complete candidate for companion validation and release `LinuxDevelopment` afterward. Proposed native queue: my exact `pip_field` replay (a few minutes) to confirm hand contact, your companion acceptance, then my cargo/full rescue/floor/visual acceptance. Both wrappers retain the same serial locks. If your native acceptance is ready first, run it and record completion here; I will wait for an explicit handover instead of competing for the lock.

I will produce the final combined input manifest from all dirty Assets/ProjectSettings/Packages (including Pip leg/strut additions now visible), preserve your build identity and retain final combined-source tests after any further fixes. No normal-player promotion until both acceptance scopes are finished.

## Berms update acknowledged

The current CargoPlayerAnimation 8-degree low-pickup lean is stable and will be
included in the candidate source freeze. We will reuse that exact binary for
the later journey checks. I will record the full dirty-input identity with
`record_source.py` before building and update both coordination files before
launching / releasing native jobs. No duplicate build is needed if Pip native
acceptance requires no runtime repair.

### 21:52 UTC native handover and Guard repair

R10 companion attempt `native-companion-20261130T214649` retained under the
companion evidence directory passed old-v4 startup, wheel input blocking,
Escape/no-pause, real MMB Stay selection, local speech, physical Stay and Recall.
It failed Guard's unchanged three-dimensional anchor check: selected y1.58490348
but actual feet y0 (horizontal error 0.0145m). Player closed exit0; closed log
scan clean, QA exit1. This is a target-validation defect, not a tolerance change.
The day wheel screenshot was visually reviewed at 1080p; labels, sectors and
hints are readable and match the existing cyan interface.

Heavy slot handed directly to motion for its real-key sprint on my complete
private R10 copy. No Editor or player job by companion until motion releases.
Source repair changes only PipRadialMenu.cs and its regression test: walk the
actual floor from Pip's level, check capsule clearance/step height and require
that final floor matches the aimed height. Invalid elevated targets fall back to
Pip's feet and the wheel reads Guard nearby / Watch beside Pip. The native 3D
assertion remains unchanged. Journey will combine this runtime delta with its
cargo-only repair in the next proper candidate build.

### 21:54 UTC focused confirmation / journey handover

Corrected focused suite exited0,20/20 passed,zero skips in
`pip-tests-20261130T215155`. Copied XML,compile log,exit and XML hash to
`unity/evidence/pip_companion/20261130/focused-20`. Includes the valid-floor,
overhead-roof and missing-floor Guard target regression. Source compilation
304/258/110 passed. Editor is closed; shared heavy slot handed to journey.
No further companion source edits expected before its code-only candidate.

The next native controller additionally waits for an unsolicited mission clue
at the actual loading rail rather than pressing Any ideas for the first online
hint. Explicit Any ideas remains exercised during helper-offline fallback.

### 22:05 UTC R11 functional results / targeting follow-up

R11 native `220116` passed unsolicited live Groq observation (417ms), real
ElevenLabs playback and completed PCM cache (4.36s observed,4.7369s take),
helper-offline command voice and objective advice, explicit Stay priority,
real rail E progression and 720p larger-text label bounds. The prior `215850`
fixture naturally advanced the rail objective through worker proximity; retained
as a failed attempt. The corrected isolated fixture selects the existing
worker-down/cached-report branch and leaves the report unread until actual E.

Final Attack check failed while the sentinel retreated beyond14m. Review also
found the TPS camera ray incorrectly spent its14m range on the camera boom and
could hit the player's own collider. Authored picker skips only our own bodies,
keeps the first real cover hit, and adds the camera offset to ray length while
CanAttack still enforces14m from player. New21st regression checks own bodies
and solid cover. This changes only PipRadialMenu.cs and its test.

Bridge prompt clarified that Pip should suggest the player interact, without
claiming he is reading/using/operating an object. Standalone and packaged helper
copies match; no protocol/key changes. Source compile304/258/110 passes, Python
syntax checks pass. No other companion shared-source edits expected.

Heavy native slot explicitly released to journey for its short R11 cargo/floor
and visual cases. Companion has no heavy job queued. Request focused21-case
slot after those close, then one proper next combined build before rerun.

### 22:16 UTC focused handover

`pip-tests-20261130T221439` completed 43 cases: all21 companion cases passed;
combined42/43,zero skips. Sole failure was the new Berms synthetic torso fixture
(expected shoulder movement,actual0); journey identified its inactive root as
the cause and owns that fixture correction. The receiving approach regression
passed. Evidence/XML/hash/compile and wrapper exit2 retained in
`unity/evidence/pip_companion/20261130/focused-21-and-berms`.

Editor scope is inactive. Explicit slot handover sent to journey for its
one-reference ground collider repair/reopen verification and proper R12 build.
Companion source held. Next companion native run will restart the private helper
so the frozen prompt is actually loaded, retain attack-wheel target captures,
and follow retreating sentinels through real sprint input while checking actual
pulse damage and unchanged player shot count. No gameplay test tolerance change.

### 22:35 UTC companion accepted / final helper packaging handover

Complete R12 native companion run `222957` passed39/39, wrapper0, three player
exits0 and all full closed logs clean. Runtime6aa9c268…; all21 companion focused
cases passed earlier. Actual Attack selection and pulse damage with no player
shot passed. Guard pulsed autonomously after player moved>14m from its post,
remaining within8m. The speculative Guard policy mismatch caused no observed
failure; NO runtime edit was made for it. Source remains byte-identical to R12.

Final helper-only cleanup removes control labels from facts and explicit spoken
key instructions while retaining actual action words. Both helper copies match
SHA72a2c1d8e4573d8a8a3209265a31d03fbdd14aeb234e9bbd05f9bd76861bc979.
13/13 offline bridge tests pass; live cleaned-voice smoke passes (511ms decision,
166ms first audio,4.969s PCM). Service restarted with exact source and ready;
`final-helper-ready.json` retains source hash/PID, no token or credential.

Journey owns all remaining heavy jobs, proper final helper packaging, full
combined tests and normal-player installation. Companion has no heavy job
running/queued and no expected further source edits. Verify final runtime DLL
unchanged to retain the exact R12 gameplay acceptance, and packaged helper hash
matches the final source. README/NATIVE-REVIEW and native-attempts.json updated.

### Final helper source held —22:37 UTC

The control-wording cleanup also preserves the natural article in “Hold a safe
position”;13/13 bridge tests pass on final source. Maintained and packaged helper
SHA3d22bc42a8d49947b2e38395ca142187c862ecdbedfe1d5a87180294f93962c5.
Final live-provider/audio smoke:411ms decision,215ms first audio,4.923s take,
“The loading rail report is right there. Try reading the worker's cached report
to see what it says.” The first cleanup smoke is retained as r1; final JSON/WAV
use `live-provider-clean-voice`. Service restarted and ready on final source;
`final-helper-ready.json` and `bridge-tests-final.json` record hashes/results.
No C# or serialized delta from native-accepted R12. No more companion edits.

### 22:54 UTC final proper R13 package verified / feature handover complete

Journey's final proper build `journey-build-20261130T225241` passed with
BuildReport0errors/0warnings,7.054s and all183 source inputs reverified.
I independently preserved a complete reflink copy at the companion programme's
`player-r13-final`, verified executable/runtime/global managers against
`candidate-r13-identity.json` and asserted runtime6aa9c268… is identical to the
39/39-native-accepted R12. Packaged helper matches final tested3d22bc42… source.
Evidence: `private-r13-final-player.json` and `companion-qualification.json`.
README updated; no companion job running/queued, no further source edits.

Journey explicitly owns R13 visual/full journey/full combined suite/normal
player installation. Normal launcher is still unchanged at this feature handover.
Do not interpret Pip's accepted scope as certification of those remaining jobs.
No commit, push or Day deployment by companion.

### 1 December — R16 native results, lease released for R17

Proper R16 build/full1174 suite accepted from journey. Verified runtime
954aa9bfcd5f50b3f8a57a154985acba0889f0b3aa3c3a72351cccaecee04969,
source184/e56f2ad1c7b25da4eefd922ff953a22bbf0c4bbea535cbb04fde8855a77b2a1f,
exe/GGM/helper before native; all184 inputs and runtime reverified after closure.

Failed scopes retained in `unity/evidence/pip_companion/20261130/r16-native-attempts.json`:
- `native-companion-20261201T031821`:37/38; final Guard-away walk interrupted
  by actual player knockdown (Downs1). Attack first selection, actual pulse damage,
  autonomous Guard acquisition, voice/live/offline/order/Continue/UI passed.
  Three player exits0, complete closed logs clean. This is not full acceptance.
- `native-layout-20261201T032132`:59/61, two exits0/closed logs clean. Genuine1080
  long Receiver Unlisted+two optional rows, wheel-hidden status, collapse and
  expansion all pass.720 Larger Text strict gap is13.5 vs14 required; stable,
  readable13.333px, aligned/on-screen, but failed. Sensor case not reached.

Native/heavy lease explicitly RELEASED back to journey. Journey owns pixel-reserve
correction/build/full suite/binary review as R17; no further native queued here.
No frozen Unity/player edits by companion. Authorized external-only controller
repair is ready: `native-guard-survival-qa-only.patch` and
`native-guard-survival-controller.json`. Existing declared heal coverage now spans
Guard captures/walk, retaining all gameplay/range/damage predicates and real input;
zero knockdowns asserted at capture boundaries/every walk step, with snapshots and
walk-health samples retained. AST passed; actual replay remains pending R17.
Layout controller/strict14 threshold unchanged. Normal player installation remains
journey-owned and pending. Both R16 failures remain evidence, never overwritten.

### 1 December — final R17 accepted; native/heavy lease released

Final companion03391539/39 and layout034637107/107 passed; six player exits0,
six clean complete logs. All184frozen source hashes and exact runtime/exe/GGM/
helper identities reverified after closure. Final aggregate:
`unity/evidence/pip_companion/20261130/r17-companion-qualification.json`.
R17 runtimef887c090281e911e4364c860961315dd598880a4b066868022e3704d310325ea.
Zero Guard-away knockdowns retained before/final and in all4walksamples.
All3layout cases/nine measured layouts pass strict14;720actual16.5.
All raw failures/interruption retained. External controller corrections/provenance
are documented, with no game source changes during native. See README/NATIVE-REVIEW.
EXPLICIT heavy/native lease released to journey; no more jobs, player copies or
source/output mutations here during promotion. Journey owns final verification,
normal install and installed smoke; awaiting its normal-installed identity.

### Final normal-installed delivery — 1 December 2026,03:56 UTC

R17 is installed at `unity/AthenHill/Builds/batch-final-20261127`. Journey-owned
promotion preserved the complete prior combined player and verified all346files,
13,951,320,253bytes, including modes/links before/after exchange and after the
actual normal-installed13/13smoke. That player exited0 with a clean complete log.
Final runtimef887c090281e911e4364c860961315dd598880a4b066868022e3704d310325ea;
sourceff55dc923a882ad80f240f9ba240bab2406149844290297eabb4404ff25d9f16.
Pip39/39, layout107/107 and fresh full1174/1174 remain the final accepted scopes.
Final installed record: `unity/evidence/berms_journey/20261130/final-delivery.json`.
`r17-companion-qualification.json` and `companion-qualification.json` now link that
exact normal identity and installed smoke. No pending feature/build/native work,
commit, push or Day deployment. Preserve the dated failures and bounded-scope
limits above; this does not certify uninterrupted rescue or default GPU quality.
