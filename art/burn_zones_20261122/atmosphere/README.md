# Burn zones: atmosphere (VFX, shaders, sound)

22 November 2026. Implements the Atmosphere contract in `../AGENT-RULES.md`. Nothing here has been built by Unity or
seen or heard in the native player.

## Run order

From this folder, with `H=~/.local/state/ward-programme/heavy.sh`:

    $H uv run --with numpy --with scipy --with pillow python make_textures.py    # 12 textures, about 2.5 min
    $H uv run --with numpy --with scipy python make_audio.py                     # 26 WAVs, seconds
    python3 effects.py                                                           # Art/BurnZones/Atmosphere/effects.json
    python3 work/spec_check.py                                                   # builder spec classes against that file
    python3 work/shader_check.py                                                 # shaders against the URP includes
    python3 ../../../unity/tools/compile_check.py

Then in Unity (orchestrator), `-executeMethod AthenHill.Editor.BurnFxBuilder20261122.BuildBatch -nographics`, or call
`BurnFxBuilder20261122.Build()` and `Verify()`. Build saves no scene and keeps GUIDs. Tune in `effects.py`, write the
JSON again, then build again. Do not hand-edit the prefabs or materials: Build resets them.

Reviews, all in `review/`:

    $H uv run --with numpy --with scipy --with pillow python preview.py               # composites, day and 20:30
    $H uv run --with numpy --with pillow python work/contact.py                       # flipbooks.png
    $H uv run --with numpy --with scipy --with matplotlib python work/audio_report.py # spectrograms.png, audio-levels.txt
    $H uv run --with numpy --with scipy --with matplotlib python work/hound_report.py # hound spectrograms and features
    $H uv run --with numpy --with scipy --with pillow python work/overdraw.py         # overdraw.txt

## What the installer and runtime can rely on

- Prefabs: `Prefabs/BurnZones/FX/<Name>.prefab`, the first particle system on the root. Children named `(detail)` are
  the first to drop. Loops play on awake, one-shots do not. Everything simulates in world space.
- Native sizes: Fire about 1.2 m radius, FuelJet 2.6 m along +Y, Gas 3.6 m radius, GasBlast 5 m, NaniteMotes an 8 m
  square, AshField about 20 m round the player. DustFall falls from its origin.
- AshField and NaniteMotes use Shape scaling: a transform scale spreads the same flakes, it does not enlarge them.
  Hierarchy scaling on those two would make giant flakes. AshField needs a Play after a teleport to refill round the
  player (it prewarms).
- Wind is world +X with about 0.38 of +Z (ENE), as in the weather pass.
- HeatHaze is a box renderer round an ellipsoid (radius 1, half height 0.5; non-uniform scale is fine, static batching
  is disabled in the shader). It draws nothing without the opaque texture, with `_HazeStrength` 0, or where a surface
  stands in front of the hot air. It works from inside.
- `BurnGrade.asset` overrides saturation (-13), contrast (27) and the midtone wheel only. Exposure stays with the
  clock and the highlights with the city grade. Drive it by volume weight.

## Shaders (`Shaders/BurnZones`)

| Shader | Use | How it reads on sand |
|---|---|---|
| BurnFlame | fire, jets, pilot, flare, fireball | HDR ramp, premultiplied, occludes 85-93 %, soot fringe |
| BurnSmoke | smoke, gas, dust, ash, grit | normal and self-occlusion sheets lit by sun or moon and the trilight ambient |
| BurnGlow | embers, sparks, nanites | HDR core that occludes |
| HeatHaze | refraction | offsets `_CameraOpaqueTexture`, masked by scene depth |

All fogged, no keywords to lose on save. The particle shaders have soft depth, camera and far fades and expect the
five vertex streams the builder sets (Position, Color, UV, UV2, AnimBlend).

## Budgets

- Particles: see the `effects.py` printout. AshField 840 max (small quads), motes 340, every other effect 158 or
  fewer. No lights, shadows, colliders, collision modules or scripts.
- Overdraw (`review/overdraw.txt`, simulated quad area, a worst case before alpha): at 12 m Gas 0.73 screens, Fire
  0.22, GasBlast 0.79 briefly, FlareTip 2.13 only if level with the tip (it is 22 m up). At 3 m Gas 5.0 and Fire 2.6:
  these are the two to profile. HeatHaze is one pass over the covered pixels (four depth, two noise, one colour
  fetch), plus URP's half-size colour copy while the opaque texture is requested.
- Textures: 12 maps, about 22 MB in BC7 with mips, not streamed. Audio: five Vorbis loops, 21 ADPCM one-shots.

## Sound

Procedural only: filtered noise, impulse showers, stick-slip through modal banks, formant synthesis. Loops are
circular at -24 LUFS; one-shots peak at -6 dBFS. The wildlife became cinder hounds during the pass: the hound voices
are source-filter (per-cycle glottal pulses with jitter, shimmer, period doubling, chaos, breath, moving formants).
Their feature targets in `work/hound_report.py` come from general knowledge of dog acoustics, not from recordings;
they were checked by spectrogram and numbers, never by ear.

## Provenance

Everything is generated by the scripts in this folder with fixed seeds. No downloads, source samples, paid services
or Meshy credits. The composites use read-only native frames from the 20 November showcase evidence in the main
checkout.

## Open

- Unity compile and look of all shaders on OpenGL Core: the check here is glslang over the URP includes as D3D11.
- The preview is a stand-in: no bloom, TAA, Shuriken noise, real occluders or pocket ground. Small fast particles
  (ash, embers, motes) are the likeliest to suffer under TAA.
- Assumed from Unity conventions, to confirm in the player: stretched billboards lie along velocity, positive
  rotation is clockwise, normalised start frames, [HDR] colours taken as linear.
- Weakest reads in the composites: motes and heat shimmer by day, dust threads and smoke at night, and ash at
  distance. The flare is about 25 px of flame at 150 m, with the plume doing the work by day.
- Nobody has listened to the audio. Vorbis loop seams are unchecked after import.
