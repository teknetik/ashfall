# Installed-path startup attempts — 27 Nov 2026

The promoted files are the same inodes that passed candidate qualification.
`build/installed-build.json` records their packaged SHA-256 hashes before the
same-filesystem rename. No scene, model, texture or gameplay change was made
between qualification and the following installed-path attempts.

1. `installed-household-r3`, 3,072 MB private streaming budget: watchdog stopped
   the native job with exit 137 at 21:32:20. The kernel logged repeated NVKMS
   video-memory allocation failures at 21:32:19–20. Driver-wide VRAM sampling
   peaked at 11,843 MiB; the watchdog's final reading was 11,679 MiB. This is a
   resource failure, not a passing smoke check.
2. `installed-household-r3-headroom`, 2,560 MB: player received SIGSEGV before
   its first QA snapshot. Unity's native dump identifies the graphics worker in
   `ApiGLES::ClearBufferSubData -> BufferManagerGLES::AcquireBuffer ->
   BufferGLES::EnsureBuffer -> BufferGLES::Initialize ->
   GfxDeviceGLES::InitializeBufferInternal`. The main thread was waiting for
   graphics ownership. Mono's reporting handler then asserted and double-faulted.
   Available RAM was about 16 GiB, with no corresponding host OOM kill. No
   systemd core dump was recorded, so analysis is limited to the native log.
   The earlier GPU-memory failure is relevant context; it is not proof of this
   second crash's cause. No managed gameplay exception was recorded.
3. The private :5 display was recreated with the existing project helper. Its
   scope did not remain alive after the initial helper launcher returned; the
   next attempt (`installed-household-r3-display-reset`) received X11
   `Connection refused` and did not reach QA gameplay. That is a display setup
   failure, not a model validation result.
4. The private helper was launched under a bounded service to keep its display
   process independent of the command launcher, then the smoke check was rerun.
   `installed-household-r3-final` still SIGSEGVs at the same OpenGL buffer call,
   with the private X server remaining active.
5. `startup-control-baseline`: the unchanged, previously passing art-v5 baseline
   was launched under the same 2,560 MB/private-display conditions. It now also
   SIGSEGVs at `ApiGLES::ClearBufferSubData` before its first QA snapshot. The
   failure therefore is not specific to the new household build. Recent package
   logs show no update today. The promoted executable, UnityPlayer.so and runtime
   DLL still match their recorded hashes.

6. Carl rebooted Dawn (boot time 2026-11-27 21:48:04 UTC). The original installed
   player was launched again as `installed-household-r3-after-reboot`, at the
   original 3,072 MB private streaming budget. It passed **29/29** at 21:52:55 UTC:
   room entry in both camera modes, jumping, modal blocking and camera clearance.
   Normal-HUD courtyard/overview captures were reviewed. No managed exception,
   native crash or GPU-allocation failure was reported in that successful run.

The reboot cleared the observed startup failure without changing the game
files or shipping graphics defaults. The exact cause remains unproven; a
transient host graphics/driver state following the allocation failure is an
inference supported by the common failure in both builds and the successful
post-reboot run. Do not describe this as a diagnosed or fixed Unity/driver bug.
The earlier lower-budget failed attempts are retained; the successful smoke
returned to the same 3,072 MB override as the qualification runs.

All runs use private config, HOME and disposable QA saves. User saves and
system configuration files were not edited. The memory watchdog remains active.
The original 3,072 MB qualification/performance records remain separate from
these installed checks; a lower-budget smoke must not be presented as their
performance result.
