# R17 source integration and publication, 1 December 2026

Carl explicitly authorized merging, committing and pushing the coordinated game
work after local R17 qualification. The integrated source commit is
`1bf0ef8f225c57b6f8ba38331612f31dd15b0611` on `main`, reached by a fast-forward
that preserves the existing source history. All current journey, companion and
locomotion changes and their dated records are included. The earlier no-commit
and no-push instructions are superseded for this delivery.

The 184 Git source blobs were independently read from the commit and matched
byte-for-byte to the unchanged R17 qualification manifest. Its complete Unity
project tree is `0e6313ff503a4985b9f15893cdb06ef121679d24`. The normal
launcher still contains the proper R17 Linux build with runtime
`f887c090281e911e4364c860961315dd598880a4b066868022e3704d310325ea`.
The publication documentation does not change the Unity project tree.

Validation remains the actual R17 proper build, full EditMode 1,174/1,174, native
companion 39/39, HUD layout 107/107 and installed gameplay 13/13, with the bounded
route and performance scopes documented in README. The existing build already
contains the exact committed inputs; committing those inputs needs no rebuild.

The new commit/build mapping is in
[`committed-source-verification.json`](../../unity/evidence/berms_journey/20261130/committed-source-verification.json).
The original pre-commit source manifest and dated build/native records remain
unchanged. The current complete player comparison and remote-push receipt are
retained under
`~/.local/state/ward-programme/berms-journey-20261130/publication-20261201/`.
The publication target is `origin/main` at `git@github.com:teknetik/ashfall.git`;
the receipt records the observed remote head after the successful push.

The dated 24 November playtest notes and screenshot are committed as notes. Their
remaining requested changes were not implemented as part of this publication.
Private recovery worktrees, complete previous players and raw evidence remain
preserved. No Day deployment is included.
