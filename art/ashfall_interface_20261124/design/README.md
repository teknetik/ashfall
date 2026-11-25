# design: typography and design tokens

Track: type and tokens for the Ashfall interface (Lattice, Anchor, System). `vector/` beside this belongs to the
vector-kit track and is not described here.

## What is here

| Path | What |
| --- | --- |
| `tokens.json` | The one source of design values for a 1920 x 1080 frame: fonts by role and their vertical metrics, palette (with role, sampled values and contrast), opacities, type scale, line weights, chamfers, spacing, component sizes (key caps, item cells, tag, meters), glow, motion with Reduced Motion fallbacks and USS curve names. |
| `tokens.css` | Generated from `tokens.json`: `@font-face` rules and `--af-*` custom properties (plus the Larger Text class). Do not edit. |
| `KIT.md` | The design kit in the game (tokens, lettering classes, elements, motion): the guide for agents building screens. |
| Unity outputs | Generated into `unity/AthenHill/Assets/AthenHill` by the same script: `Resources/Interface/Tokens.uss` (the same property names for UI Toolkit, fonts as `url()` to `UI/Fonts/*.ttf`, one class per face, the Larger Text class), `Scripts/Interface/Design/AshfallTokens.cs` (constants and `Color` fields), the generated block of `Resources/Interface/Kit.uss` (element sizes, key cap, lettering, tone and glow classes), and copies of `vector/icons.json` and `vector/wordmark.json` in `Resources/Interface/`. A missing font face is copied into `UI/Fonts/`. Do not edit them. (`generated/Tokens.uss`, the earlier output with `resource()` font paths, was removed on 24 Nov 2026.) |
| `fonts/` | The four static font files and `OFL.txt`. Choice, sources and the two modifications: `FONTS.md`. |
| `specimen/specimen.html` | Palette, type scale and five concept fragments rebuilt at true 1080p size beside the concept crops (`specimen/ref/`): mission block, vitals (concept 1), backpack header and cells, weapon card, vitals and segmented meters (concept 2a), plus key hints, tag and meters. UI-Toolkit-equivalent CSS only; cut corners and icons are inline SVG. |
| `specimen/specimen.png`, `specimen/compare_*.png` | The headless Chromium render, and x2 side-by-side crops (rebuilt left, concept right): `mission`, `vitals`, `pack`, `weapon`, `c2a`, `keys`. |
| `type-match/` | The typeface comparison: `crops/` (32 concept samples), `samples.json`, `results.json`, `ranking.md`, `sheets/shortlist` and `sheets/finalists`, `palette_samples.json`, `candidates/manifest.json` (every candidate URL and hash). |
| `tools/` | Scripts (below). |

## Rebuild

Tokens, after editing `tokens.json` (or `vector/icons.json`, `vector/wordmark.json`):

```
python3 -I art/ashfall_interface_20261124/design/tools/gen_tokens.py           # writes only what changed
python3 -I art/ashfall_interface_20261124/design/tools/gen_tokens.py --check   # exit 1 if an output is stale
```

It refreshes the computed parts of `tokens.json` (the contrast figures and `blending.unity-alpha`: the game blends UI
in linear light, so its backings and halos get stronger alphas than the boards' sRGB ones; see `KIT.md`), writes
`tokens.css` (board alphas) and every Unity output listed above (game alphas), and
prints "up to date" when nothing changed (running it twice changes nothing). Standard library only. Then run
`python3 unity/tools/compile_check.py` and the `DesignKitTests` Edit Mode tests, which check the outputs against
`tokens.json`.

The specimen and comparison sheets:

```
cd design/tools
uv run --with fonttools python -I build_fonts.py          # fonts/ from the kept Google Fonts variable file
bash ref_crops.sh                                         # concept crops at 1080p scale -> specimen/ref/
bash render.sh 3000                                       # gen_tokens.py + build_specimen.py + Chromium screenshot
python3 -I compare.py                                     # side-by-side sheets (finds the fragments itself)
uv run --with pillow --with numpy python -I sample_palette.py   # palette samples -> type-match/palette_samples.json
```

Helpers: `font_metrics.py` (vertical metrics, digit advances, g mapping), `check_glyphs.py <fonts>` (coverage,
tabular digits), `sample_tag.sh` (the concept's PRIMARY tag colours). The comparison itself: `fetch_fonts.py`,
`make_instances.py`, `crop_samples.py`, `type_match.py`, `rank.py`, `make_sheets.py`; the unchosen candidates
were deleted (`cleanup_candidates.py`), so re-run `fetch_fonts.py` and `make_instances.py` first.

## Decisions

- **Type:** Sofia Sans Semi Condensed for capitals, sentences and numbers (one voice). Weights: labels, titles,
  headings and numbers 600; sentences and item names 400; units 500. Capitals are tracked 0 to +0.01 em (the
  concept's spacing needs none); only the 14 px caption gets +0.03 em. Numbers in columns or that tick in place
  use the Num face (tabular, 559-unit digits, no OpenType feature needed); lone readouts such as the vitals use
  proportional figures (Text 600), which set as tightly as the concept's. All files draw the single-storey g. See
  `FONTS.md`.
- **Steps (px at 1080p):** caption 14, label 18, body 18, count 16, data 18, title 20, value 22, heading 24,
  display 34. Key-cap letters use the label step (18 px SemiBold) in a 22 px cap, written as on the key (R, Esc,
  Tab).
- **Placement without line-height** (USS has none): the fonts' box is 1.2 em with the baseline 0.9 em from its
  top (`font.metrics`), the same in TextCore and Chromium. Text is placed by `top = baseline - 0.9 x size`;
  `Tokens.uss` gives `--af-type-<step>-baseline`, `-box` and `-cap-top` per step, and `--af-type-unit-offset`
  (6.3 px) for a unit after a value in a flex row. The specimen marks each text with `data-base` and
  `build_specimen.py` writes the tops.
- **Palette** (role in `tokens.json`): cyan `#8CE6EC`, cyan-bright `#CFFBFF`, cyan-dim `#3F7C83`, cyan-faint
  `#23444A`, white `#EEF2EC`, white-dim `#C8DCDF` (field labels inside panels: DMG, ROF; check boxes), grey
  `#A2B1B3` (secondary HUD text over the scene: IMPLANT STATUS), mint `#6CD9BF`, amber `#F2AA45` (amber graphics:
  bars, diamond), amber-text `#F4CF8E` (amber lettering: PRIMARY, IMPLANT NOTICE), amber-dim `#9A6E3C`, red
  `#F2584C`, red-dim `#8C2E28`, backing `#061416` (panel 0.84, deep 0.92, cell 0.55), backing-raised `#0B262B`,
  halo `#020809`. Sampled from glyph cores and plates in the concepts, then settled by eye.
- **Tag** (`size.tag`): the PRIMARY tag is a teal plate `#0A5E52` at 0.9 with a 1.5 px mint edge and cyan-bright
  caption 600 lettering, 19 px high.
- **Contrast:** on a panel every text colour is 4.6:1 (red) to 13.9:1. Bare on day sand (`#A88462`) nothing
  passes (white 3.0, white-dim 2.4, cyan 2.4, amber-text 2.3, amber 1.7, red 1.0), so Lattice text over the scene
  depends on the dark halo and the corner vignette (ARCHITECTURE 4.2), and red is never the only signal. Night
  ground is fine for everything except the -dim line colours (3.3-3.5).
- **Glow:** one text-shadow per element: white text blur 6 at 0.38, cyan and amber 0.48, mint 0.45, focus blur 8
  at 0.6; the dark halo (blur 3, 0.85) on Lattice text over the scene. Lines do not glow in CSS/USS.
- **Motion:** hover 90 ms, select 140, panel unfold 220, projection start 280, warning pulse 1.4 s x 3, each
  with a Reduced Motion form. Curves are cubic-bezier for the web and the vector code; `Tokens.uss` uses the USS
  names (`ease-out-cubic`, `ease-in-cubic`, `ease-in-out-cubic`, `linear`).

## Revision after review (24 Nov 2026)

All fourteen review points were applied: weights (value/data 600, body 400); white-dim for in-panel field
labels; capital tracking cut to 0-0.01 em; label step 16 -> 18; key caps 22 px with an 18 px letter and mixed-case
Esc/Tab; `g` -> `g.ss02` in every file; amber-text for amber lettering; the tag rebuilt as a teal plate; glow
raised; Num restricted to columns and counters (vitals proportional) and the Tab digits widened to 559 at SemiBold;
placement by font metrics with no line-height and no inline font switch; USS easing names; the count step
(16 px Num 600) tokenised for item cells, the specimen's stray colours replaced by tokens or marked as furniture
and stand-ins, steps listed in size order, the candidate count corrected (50 plus the two current fonts); weapon,
concept 2a and key-hint comparison sheets added. Also: the Num 500 file was dropped (nothing used it), and the
concept 2a segmented meter was re-measured (28 x 7 segments, 2 px gaps).

## Verified and not verified

- Looked at: the rendered specimen at 1x and the x2 side-by-side sheets of all six comparisons. Mission block,
  concept 1 vitals, backpack header, weapon card and key hints match the concept's lettering size, width, weight
  and colour closely; the label/value pairs in the weapon card now read as in the concept; PRIMARY is pale gold.
  At 1x the concept is still softer (it is a blurred, bloomed image); the rebuilt glow is a visible soft halo but
  not bloom.
- Concept 2a: its scale is not known, so its crop is scaled x 1.1 to match the values. At that scale its meter
  labels are about 16-17 px, a little smaller than the label step (HEALTH 47.5 px wide against 52); the rebuilt
  bars were moved 13 px right to clear HYDRATION.
- Concept 1 sets multi-letter key names (Esc) slightly smaller than single letters; the rebuild uses one size.
- The backpack/weapon fragment is built flat; the concept panel is in perspective, so widths there are
  approximate. Item pictures are crude stand-ins (the game uses real item pictures).
- Not verified: how UI Toolkit renders these fonts (SDF atlas, hinting at 14-16 px); whether its text shadow can
  reach a 6-8 px blur (TextCore softness is limited by the atlas padding: build the font assets with generous
  padding, and check); whether `Tokens.uss` custom properties resolve as written (fonts are now `url()` references
  to the TTF files in `UI/Fonts/`, used through `var()` as Unity's App UI package does); whether TextCore places the baseline at exactly 0.9 em in the box;
  readability on the real day scene in motion; the motion values in play.

## Licences

- Fonts: SIL Open Font License 1.1 (`fonts/OFL.txt`, Copyright 2019 The Sofia Sans Project Authors). All four
  files are modified versions under the same licence (`FONTS.md`).
- Concept crops in `specimen/ref/` and `type-match/crops/` are cut from the project's own concept images.
- Scripts here: project code.

## Open issues

- Larger Text and the interface scale setting should scale `type.scale` sizes; the tokens give the 1080p values
  only.
- The ✓ in STABLE / LOCKED needs a vector icon (the font has no check mark).
- If the vitals jitter in play (HR changes every second, proportional figures), switch `value` to the Num face and
  accept the gap in "72".
- If UI Toolkit proves to apply `tnum` and `ss02` reliably, the cmap changes could be dropped in favour of the
  features; the narrower 559 figures would then be lost (the font's own tabular figures are 603 wide).
