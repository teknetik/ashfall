# Pip's companion intelligence and voice — 30 November 2026

Carl asked for a useful autonomous Pip, a hold-to-command radial, local reusable
ElevenLabs responses and contextual model-generated mission observations. He
authorized implementation and supplied the Groq credential in the Alice vault.
Work continues in the dirty `codex/berms-progression` checkout on Dawn; the
existing Berms journey changes and their evidence are preserved. No commit,
push, remote provisioning or Day deployment is part of this delivery.

## Player behaviour

After Pip is repaired, trusted and its Lattice link is online:

- Hold middle mouse or controller LB for the command wheel. Move the mouse or
  right stick, then release to issue. The centre cancels. Escape / controller B
  cancels without opening Pause or firing a weapon.
- Keyboard B toggles the wheel. Keys 1–6 issue Assist, Stay, Guard, Attack,
  Recall and Any ideas? Arrow keys / D-pad select; Enter / controller A confirms.
- C / controller Y cycles observations between On request, Occasional and
  Frequent. The setting is part of the companion save record.
- Stay and Guard keep an explicit world anchor. They do not ride away with the
  player. Recall resumes Assist. Assist retains the existing vehicle docking.
  Guard accepts a nearby aimed floor only when it is reachable with clearance;
  an elevated or blocked target reads Guard nearby and anchors beside Pip.
- Attack requires a visible living hostile machine at the crosshair. Guard and
  Assist intervene against nearby machines already engaging; they do not pick
  fights with idle machines. The maintenance pulse has a six-second cooldown,
  2.6 m reach, short EMP interruption and modest damage, all editable in
  `Assets/AthenHill/Data/PipCompanion.asset`.

The shipped command reach is 14 m, matching the attack pursuit leash so Pip never
accepts an attack that would be immediately outside its allowed area.

Pip's collision-checked locomotion has a bounded local A* around obstructions,
real floor support and checked capsule segments. An inaccessible task produces
a local response instead of pushing through geometry. Catch-up relocation is
limited to Assist outside the player's view; Stay and Guard keep their anchors.

## Intelligence and speech

Groq's `openai/gpt-oss-20b` chooses among a bounded list of visible active mission
observations. The current known objective and a currently enabled interaction
prompt are the facts supplied. Hidden objectives, future steps and the unknown
reason for Tir's isolation are not sent. The controller revalidates the target,
mission objective, visibility and command revision after the answer and while
generated speech plays. A new order, combat, a closed session or a stale clue
cancels the pending result. Stay and Guard never move to inspect a model clue.

The model's choice can prompt a nearby checked inspection movement in Assist.
It cannot call arbitrary game code, grant items, complete missions, choose an
unoffered target or override an explicit order. On timeout or failure, local
behaviour continues and requested advice quotes the current visible objective.
Automatic observations wait for the player to linger, remember noticed clues
across saves and yield to mission radio and dialogue.

Thirty-six short local takes (three per role) use ElevenLabs Flash v2.5 and the
Liam voice, with no immediate repeat within a role. Local assets, text, voice
identity, durations and hashes are recorded in
`Assets/AthenHill/Resources/PipVoice/lines.json`. A separate spatial speech source
uses the existing SFX mixer with mild high-pass, low-pass and distortion filters.
Captions share the existing bark surface and its caption setting. Pip and ambient
barks arbitrate that surface rather than overlapping.

Live ElevenLabs PCM is streamed through a bounded little-endian ring into Unity's
audio callback. It starts after a short buffer rather than waiting for a complete
audio file. The loopback helper caches completed audio outside the repository.
Muted speech uses captions without issuing a live speech request.

## Credentials and local helper

Provider keys are read from 1Password into helper memory. They are never included
in the player, source, rendezvous file or evidence. The player only receives a
local session token via a mode-0600 rendezvous file. The helper binds to
127.0.0.1:18094, rejects browser origins and unauthenticated requests, bounds
request sizes, accepts only fixed routes and rate-limits inference. Provider
errors are reduced to a generic unavailable response.

The native player's HTTP transport setting is intentionally enabled for this
loopback connection. `PipBrainClient` rejects every endpoint except the exact
127.0.0.1 helper address; actual Groq and ElevenLabs requests use HTTPS outside
the player. The installer verifies the required transport setting. Other shipping
graphics, rendering and gameplay defaults are unaffected by this setting.

The packaged helper is in `StreamingAssets/PipCompanion`. On this Linux host,
Pip's first availability can start it as the capped transient user service
`ward-pip-companion`. This requires the installed 1Password CLI and vault access.
Native QA skips auto-start and explicitly controls its test helper. An unavailable
helper leaves local commands, combat support, voice takes and requested text hints
usable. The helper session limits uncached speech to 20,000 characters and model
decisions to 500; routine command lines never call a provider.

The standalone helper source is `unity/tools/pip_companion_bridge.py`; its
`probe`, `bake`, `smoke` and `serve` commands never print credentials. The first
live provider smoke returned a grounded rail/manifest line in 285 ms and received
the first audio chunk 185 ms after its TTS request. These are one-request
measurements, not a general end-to-end latency guarantee.

## Recovery and verification

Initial changed-file inventory and the pre-session scene/input/runtime files are
retained under `~/.local/state/ward-programme/pip-companion-20261130/before`.
The scene record comparison after installation changes one existing prefab
instance and adds 13 records; no records are removed. It preserves the rescue
roots, world geometry and ongoing Berms authoring.

`unity_job.py` and `native_job.py` retain serial machine locks, scoped memory caps,
user-player priority, full logs and incidental Unity-settings restoration.
Qualification evidence belongs under `unity/evidence/pip_companion/20261130`.
The initial installer attempt and the initial old-save expectation failure are
retained beside their fixes. The proper combined R12 player passed **39/39 native companion checks**, with
three clean player exits and full closed-log scans. It covers real MMB/keyboard
commands and input blocking, physical Stay/Recall/Guard, real Continue,
unsolicited Groq advice (227 ms measured decision), complete streamed ElevenLabs
playback/cache, helper-offline command voice and objective advice, report
progression and fresh advice, 720p Larger Text/day/night UI, actual Attack pulse
damage without player shots, and Guard defending its post after the player walks
beyond 14 m. Exact run: `native-companion-20261130T222957`. Its private player
identity is recorded in `private-r12-player.json`.

All **21 companion EditMode cases pass**. The shared focused run was 42/43;
its sole failure was a synthetic Berms torso fixture, corrected by that owner.
The earlier full 1165/1166 result remains historical failed evidence. The final
full suite and normal-player installation belong to the coordinated Berms
journey delivery, after its remaining cargo/floor/rescue scopes pass.

Final helper-only voice cleanup strips control labels from offered facts and
explicit key instructions from spoken text. All 13 bridge tests pass. Its live
provider smoke produced a natural report suggestion, with 411 ms decision and
215 ms first audio / 4.923 s PCM; these are one-request measurements. Evidence is
`live-provider-clean-voice.json/.wav`. Maintained and packaged helper copies match
SHA256 `3d22bc42a8d49947b2e38395ca142187c862ecdbedfe1d5a87180294f93962c5`.
The helper service was restarted with this source and is ready. The proper final R13 build includes this exact helper. Its runtime DLL,
executable and global game managers are byte-identical to native-accepted R12.
The complete final player was preserved under the companion programme as
`player-r13-final`; identity and helper verification are recorded in
`private-r13-final-player.json`. The coordinated journey delivery owns remaining
mission/full-suite checks and normal-launcher installation. Preserve all failed attempts
listed in `native-attempts.json` and the exact R12 native scope.

Reference documentation:

- [Groq structured outputs](https://console.groq.com/docs/structured-outputs)
- [ElevenLabs streaming API](https://elevenlabs.io/docs/api-reference/text-to-speech/stream)
- [ElevenLabs latency methodology](https://elevenlabs.io/docs/eleven-api/concepts/latency-methodology)

## R17 final native acceptance — 1 December 2026

The proper R17 player passes **39/39 companion checks** in
`native-companion-20261201T033915`, and **107/107 layout checks** in
`native-layout-20261201T034637`. All six player exits are0 and all six complete
closed logs are clean. Runtime SHA256 is
`f887c090281e911e4364c860961315dd598880a4b066868022e3704d310325ea`;
all184 frozen source inputs and executable/global managers/helper identities
were reverified after closure. The coordinated owner reports the fresh full
EditMode suite1174/1174 with zero skips. Exact aggregate:
`unity/evidence/pip_companion/20261130/r17-companion-qualification.json`.

The final regression retains real commands, Guard Continue, unsolicited model
advice (213ms measured decision), complete cached/streamed voice, helper-offline
behavior, mission progression and actual hostile pulse damage without player
shots. Guard defends after the player leaves14m, with zero knockdowns in the
before/final snapshots and all four real-key walk samples. The declared combat
fixture's existing heal aid now covers capture and walking, too; this does not
qualify combat balance or unaided survival.

Layout uses byte-identical private copies of the genuine repaired R14 save at
1080p and720p Larger Text. Both reproduce the full Receiver Unlisted list,
three steps, two optionals and progress, real wheel-open hidden status, closed
status, natural adaptive collapse and expansion. Pip aligns with the mission
inset and remains readable (18screen pixels at1080;13.333at720LargerText).
Measured Pip gaps are15units at1080 and16.5at720, above the unchanged14minimum.
The separate declared pre-start sensor fixture at the authored relay verifies
active threats, burn warning and minimap clearance, strict left-stack spacing,
actual Play snapshots, stable rectangles and zero knockdowns. Combat correctly
collapses mission details by the existing OcularContext rule; the dense expanded
mission list is verified in the two noncombat cases. All nine measured layouts
and fresh per-capture Play snapshots are retained. Reviewed final1080/720long
lists,720wheel and actual relaycombat captures show no new text overlap.

Failures remain preserved: R16's knockdown-interrupted walk and13.5-unit720gap,
R17 layout034147 TERM143 interruption (cause unproved; incomplete cleanup), and
R17 layout034349's incorrect expanded-rows-in-combat test expectation. Only the
last test expectation/controller changed before the successful detached replay;
no game/player changes were made during native acceptance. No default-quality
GPU performance or physical gamepad-device qualification is claimed.

Native/heavy ownership is explicitly released to the journey owner for complete
package verification, normal installation and installed-path smoke. Companion
made no normal-player copy, promotion, commit, push or Day deployment. Normal
installation remains pending the owner's confirmation.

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
