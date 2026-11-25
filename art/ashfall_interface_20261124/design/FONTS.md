# Interface fonts

One family for the whole interface: **Sofia Sans Semi Condensed** (Lettersoup / Botio Nikoltchev, SIL Open Font
License 1.1, no Reserved Font Name). It replaces Liberation Sans Narrow and Liberation Mono.

| Role (tokens) | Use | File | Weight |
| --- | --- | --- | --- |
| Caps (`Ashfall Caps`) | capitalised labels, headings, tabs, key caps | `fonts/SofiaSansSemiCondensed-Medium.ttf`, `-SemiBold.ttf` | 500, 600 |
| Text (`Ashfall Text`) | sentences, item, place and mission names (400); units (500); lone readouts such as vitals (600) | `fonts/SofiaSansSemiCondensed-Regular.ttf`, `-Medium.ttf`, `-SemiBold.ttf` | 400, 500, 600 |
| Num (`Ashfall Num`) | numbers in columns or that tick in place: stat columns, ammunition, timers, distances, counts, bearings | `fonts/SofiaSansSemiCondensedTab-SemiBold.ttf` | 600 |

Four files, about 160 KB each, plus `fonts/OFL.txt`. (A Num 500 file existed until 24 Nov 2026; after the review
raised numbers to 600 nothing used it, so it was dropped.)

## Source

All four files are static instances cut by `tools/build_fonts.py` (fontTools `instancer`) from one file:

- `SofiaSansSemiCondensed[wght].ttf`:
  https://raw.githubusercontent.com/google/fonts/3f24ccf123f3c50f72b96d3e15704fe629d2df5d/ofl/sofiasanssemicondensed/SofiaSansSemiCondensed%5Bwght%5D.ttf
  (sha256 `7942e1c0b370cb5fe8dbf3584a3f38a913ad84a27e13e74ccd0e547e43d57a1f`, checked by the build script)
- `OFL.txt`:
  https://raw.githubusercontent.com/google/fonts/3f24ccf123f3c50f72b96d3e15704fe629d2df5d/ofl/sofiasanssemicondensed/OFL.txt

Google Fonts ships this family only as a variable font, so there were no static files to download. The kept
download is `type-match/candidates/sofiasanssemicondensed/`; every candidate URL and hash is in
`type-match/candidates/manifest.json`.

Instances: wght 400 (Regular), 500 (Medium), 600 (SemiBold); names rewritten so each file is a normal static
font (family "Sofia Sans Semi Condensed", style per weight; STAT removed).

## Modifications (permitted by OFL 1.1; the family declares no Reserved Font Name)

1. **Single-storey g, all files.** The default `g` has a flat bar across its top that reads like a strike-through
   at HUD sizes ("4.6 kg", "salvage", "Gate"). The font's own stylistic-set form `g.ss02` is a plain single-storey g,
   as in the concept. Unity cannot be relied on to apply `ss02`, so the character map sends U+0067 to `g.ss02`.
   The accented g's (ğ ġ ģ) were already built on `g.ss02` in the source, so they match without change.
2. **Tabular digits by default, Tab file only** (renamed "Sofia Sans Semi Condensed Tab" so it is not mistaken for
   the original): the character map sends 0-9 to the font's own tabular figures (the glyphs its `tnum` feature
   uses), narrowed from 603 units to 559, the width of the widest proportional digit at SemiBold (zero, 559), with
   the outlines re-centred. No digit is squeezed below its own width, and no OpenType feature is needed in Unity.
   At Medium the widest proportional digit is 556; that weight is no longer built.

Equal widths have a cost: narrow digits get air round them. "72" in a tabular setting shows a visible gap
(7 is 510 units wide proportionally, 2 is 517, both sit in 559), and "11" more so; the concept sets its figures
proportionally and tightly. So the Num role is kept for numbers that sit in columns or change in place (where
equal widths stop jitter and keep columns straight), and lone readouts such as the vitals use the Text face's
proportional figures at 600. The stock 603 tabular figures looked loose even in columns, which is why they were
narrowed.

## Why this family

Method (files in `type-match/`): 32 text samples cropped from the concepts (`crops/`, list in `samples.json`)
were set in 50 candidate faces, plus the two current fonts for reference (52 rows in `ranking.md`), at the
crop's ink height and natural spacing; `tools/type_match.py` scored each by normalised correlation with the
concept lettering (`results.json`), `tools/rank.py` ranked them, and `tools/make_sheets.py` drew
crop-and-candidates sheets (`sheets/shortlist/` all task families, `sheets/finalists/` the last six). The sheets
were then read by eye.

- Sofia Sans Semi Condensed was first overall (0.840) and the most even across roles: capitals 0.857, numbers
  0.854 (best of all 50), sentences 0.79. At natural spacing its width matches the concept almost exactly
  (median tracking needed: +0.006 em on capitals, -0.004 em on numbers), so capitals are set with 0 to +0.01 em;
  only the 14 px caption is opened to +0.03 em for legibility. It has the concept's DIN-like build:
  straight-sided rounds, flat terminals, a semi-condensed width and a large x-height.
- Titillium Web was the closest single match for some sentences ("Courier Droid" 0.95, "Return to the city" 0.91)
  and its digits are tabular by default, but it failed on others ("Ocular calibration drift (2.4%)" 0.44,
  "98%" 0.41: its percent sign and parentheses are unlike the concept's) and its capitals ran wide on several
  labels. A second family for sentences would have bought about 0.03 of score on sentences at the cost of a
  mixed voice; one family reads as one designed system.
- Barlow / Barlow Semi Condensed matched mission lines well but needed +0.03 to +0.08 em tracking everywhere and
  its numbers scored 0.73-0.75. Rajdhani matched capitals but has a small x-height, no tabular figures and is
  missing ¤ ª ¬ ² ³ µ ¹ º ¼ ½ ¾. Oxanium, Chakra Petch, Exo 2, Electrolize, Jura read as "sci-fi display" and
  scored lower; every monospace (Share Tech Mono, JetBrains Mono, IBM Plex Mono and seven more) scored 0.41-0.57
  because the concept's figures are proportional sans figures, not monospace.

## Coverage (checked with `tools/check_glyphs.py`, fontTools)

- Latin-1: complete in all files.
- Present: degree °, middle dot ·, multiplication ×, en dash –, em dash —, minus −, plus-minus ±, micro µ,
  superscript ², subscript ₂ (for O₂), bullet •, ellipsis …, typographic quotes, ≈ ≤ ≥ ‰ €, arrows → ← ↑ ↓,
  no-break space, figure space.
- Missing: check mark ✓, thin space, no-break hyphen. The concept's ✓ (STABLE, LOCKED) is drawn as a vector icon;
  use a normal or no-break space instead of a thin space.

## Settings

Sizes, weights and tracking per step are in `tokens.json` (`type.scale`); vertical metrics (ascent 0.9, descent
0.3, cap height 0.655 em, no line gap) in `font.metrics`. Weights: labels, titles, headings 600; numbers 600;
sentences and item names 400.
