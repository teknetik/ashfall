# Scenario expert skills (Unity, Blender)

Copied 24 Nov 2026 from https://github.com/scenario-labs/skills (MIT), commit
3c4d18cd0be2e5280a5accebfeef9ddc98b9a15b (2026-11-22): `skills/game-engines/unity/*` (14) and
`skills/dcc/blender/*` (15). Plain file copy, no `npx skills` installer run.

Use them as domain reference. They were built and tested on Unity 6.3 on macOS; this project is
Unity 6000.6 on Linux/OpenGL. Where their execution advice (batch mode, editor bridge, AgentKit C#,
builds) conflicts with `AGENTS.md`, the run wrappers or the machine limits (one Unity job at a time,
memory-capped scopes, `-nographics`), the project rules win. Do not copy their AgentKit C# into
`unity/AthenHill/Assets` without a deliberate decision.

Update: re-clone and re-copy the same folders.
