# The Ashfall design kit (for agents building screens)

Every new screen (Lattice HUD, Anchor applications, stations, system) takes its values and its drawing from here.
Do not hard-code colours, sizes or fonts in a screen; do not draw icons or frames another way.

Revised 24 Nov 2026 after the independent review (frames on the border box, halo follows stroke alpha, modifier
order, linear-light alphas, Reduced Motion's reduced forms, tone hand-down, edge gauges, measured shapes,
`AshfallKit`).

## Files

| What | Where (A = `unity/AthenHill/Assets/AthenHill`) |
| --- | --- |
| Token values for USS | `A/Resources/Interface/Tokens.uss` (generated) |
| Token values for C# | `A/Scripts/Interface/Design/AshfallTokens.cs` (generated) |
| Element classes and lettering | `A/Resources/Interface/Kit.uss` (hand-written head and tail; the middle block is generated) |
| Vector data | `A/Resources/Interface/icons.json`, `wordmark.json` (copies of `design/vector/`) |
| Fonts | `A/UI/Fonts/` (never copy them under Resources) |
| Code | `A/Scripts/Interface/Design/`: `AshfallKit`, `VectorPath`, `AshfallVectorLibrary`, `AshfallDraw`, `AshfallMotion`, the elements |
| Tests | `A/Tests/Editor/DesignKitTests.cs` |

To change a value: edit `design/tokens.json`, run `python3 -I design/tools/gen_tokens.py`, commit the outputs
(see `design/README.md`). `--check` reports whether anything is out of date.

## Using it

```csharp
AshfallKit.Attach(root);   // Tokens.uss + Kit.uss, class af-tokens, Larger Text kept in step. Then your own sheet.
```

Call it on **every panel root** that shows kit elements: the HUD document's root, the Anchor's render-texture panel
root, each station and system screen. It adds the two sheets once, adds class `af-tokens` (Tokens.uss declares
everything on `:root, .af-tokens`, so `var()` resolves even where the root does not match `:root`) and keeps class
`af-larger-text` on the root in step with `AshfallKit.LargerText`. In UXML the elements are `AthenHill.<Name>`.

### The two game-wide switches (wired in `CityHud` / `GameSettings`)

```csharp
AshfallKit.LargerText = settings.largeText;            // Settings > Interface text: Larger
AshfallMotion.ReducedMotion = settings.reducedMotion;   // Settings > Reduced Motion
```

Both are now wired on load and on change through `CityHud` and `GameSettings`: `AshfallKit.LargerText` keeps `af-larger-text` in step on every panel root (HUD, Anchor, stations, system) alongside `CityHud`'s `lattice-large-text`, and `AshfallMotion.ReducedMotion` drives kit tweens and pulses.

## Tokens

Names are the same in USS (`--af-…`), CSS (`design/tokens.css`) and C# (`AshfallTokens.…`):

| Group | USS | C# |
| --- | --- | --- |
| Palette | `--af-color-cyan`, `-cyan-bright`, `-cyan-dim`, `-cyan-faint`, `-white`, `-white-dim`, `-grey`, `-mint`, `-amber`, `-amber-text`, `-amber-dim`, `-red`, `-red-dim`, `-backing`, `-backing-raised`, `-halo` | `Palette.Cyan`, `Palette.TryGet("cyan-dim", out c)` |
| Backings (use these) | `--af-bg-panel`, `-panel-deep`, `-cell`, `-raised` | `Backing.Panel` …; tone spec `"bg-panel"` |
| Opacity (board values) | `--af-alpha-panel` (0.84) … `-disabled`, `-track`, `-vignette-*` | `Alpha.Panel` |
| Type | `--af-type-<step>-size`, `-font`, `-letter-spacing`, `-box`, `-baseline`, `-cap-top`; `--af-type-unit-size`, `-unit-offset` | `Type.LabelSize`, `Type.Size("label")`, `Type.LargerSize("body")`, `FontMetrics.Ascent` |
| Faces | `--af-font-caps-500/600`, `-text-400/500/600`, `-num-600`; classes `.af-face-<role>-<weight>` | |
| Lines | `--af-line-hairline` 1, `-regular` 1.5, `-emphasis` 2, `-focus` 2.5, `-plate` 2.3, `-halo-extra` 2, `-halo-alpha` | `Line.Regular`, `Line.Plate`, `Line.HaloAlpha` (game), `Line.HaloAlphaBoard` |
| Cuts | `--af-chamfer-xs` 4, `-s` 6, `-m` 12, `-l` 18, `-xl` 28 | `Chamfer.S` |
| Space | `--af-space-0` … `-10` (0 2 4 6 8 12 16 20 24 32 48) | `Space.S4` |
| Sizes | `--af-size-icon-s/m/l`, `-keycap-*`, `-item-cell-*`, `-hotbar-slot-*`, `-meter-*` (incl. `-meter-segmented-width`, `-meter-line-box`), `-row-*`, `-tag-*`, `-wordmark-width/height` | `Size.MeterLength` |
| Glows | `--af-glow-<name>` and its `-blur`, `-color` (text-cyan, text-white, text-amber, text-mint, text-focus, halo) | `Glow.HaloBlur`, `Glow.HaloColor` |
| Motion | `--af-motion-<name>`, `-reduced`, `-ease` (hover, select, press, panel-unfold, panel-fold, projection-start, projection-end, app-switch, warning-pulse, value-change, notice-in, hud-wake); `--af-ease-out` … | `Motion.PanelUnfold` (a `MotionToken`: `Seconds`, `ReducedSeconds`), `Curves.Out` |

**Linear blending.** The game renders UI in linear colour space (the HUD's PanelSettings do not force gamma), so a
dark colour at the board's alpha looks much weaker over sand in the game than on the HTML boards (the panel at 0.84
over day sand comes out #483A2D instead of #202622). The generator therefore writes the Unity side with the alpha that
gives the board's luminance over reference sand (`tokens.json` `blending`): panel 0.84 → 0.952, cell 0.55 → 0.77,
raised 0.7 → 0.854, line halo 0.6 → 0.835, text halo 0.85 → 0.967. Use `--af-bg-*` / `Backing.*` / `"bg-panel"`
for backings, never `backing` with `--af-alpha-panel`. A panel that sets `forceGammaRendering` on its PanelSettings
blends like the boards and would want the board alphas instead. Not yet checked in a 13:00 capture.

Steps (px at 1080p): caption 14, label 18, body 18, count 16, data 18, title 20, value 22, heading 24, display 34.
**Larger Text** multiplies them by 1.25 (whole px), on roots with class `af-larger-text` (AshfallKit) or
`lattice-large-text` (CityHud's).

## Lettering classes (Kit.uss)

`.af-caption .af-label .af-body .af-count .af-data .af-title .af-value .af-heading .af-display`: size, face and
tracking from the step, a default colour (caption and label white-dim, the rest white), **the dark halo**
(`text-shadow: 0 0 3px rgba(2, 8, 9, 0.967)`), `white-space: nowrap`, no margin or padding (so a text's top is
`baseline - 0.9 x size`: `--af-type-<step>-baseline`).

Modifiers, all written after the lettering so they win over it (a test checks the order): `.af-tone-<palette name>`
(text colour, and `--af-tone` for drawn elements below it and on itself), `.af-glow-cyan/-white/-amber/-mint/-focus`
(coloured glow for panel text), `.af-halo`, then the hand-written helpers at the end of the file: `.af-wrap` (a
paragraph: give it a width), `.af-clip` (ellipsis), `.af-align-right`, `.af-dim`.

```xml
<ui:Label text="HYDRATION" class="af-label" />
<ui:Label text="87" class="af-value af-tone-cyan-bright" />
<ui:Label text="PRIMARY // THE WARD" class="af-title af-tone-amber-text af-glow-amber" />
<ui:Label text="A longer note that wraps." class="af-body af-wrap" style="width: 240px;" />
```

**The halo rule** (ARCHITECTURE 4.2): everything over the scene (Lattice HUD) keeps the dark halo: lettering by
default, drawn elements with `halo="true"` (lines get a dark under-stroke 2 px wider, at `Line.HaloAlpha` times the
line's own alpha, so a faded or invisible line has a faded or no halo). Text on a panel (Anchor, stations) may swap
the halo for a coloured glow (`.af-glow-*`); drawn elements on a panel leave `halo` off.

## Elements

All are `VisualElement`s (KeyCap is a `Label`), work from UXML and code, are sized by style, are not pickable, and
repaint only when a property, the size or the custom style changes. Colours are **tones**: a palette name
(`cyan-dim`), a name with alpha (`cyan-dim/0.6`), a backing (`bg-panel`) or hex (`#8CE6EC`, `#00000000` for none:
no line and no halo). A spec that is none of these is logged once and the default is used. The main tone falls back
to `--af-tone` from USS (set by `.af-tone-*` on the element or an ancestor), then to the element's default.
`PaintInto(painter, rect)` draws the same picture into any `Painter2D` (tests use a detached one).

### AshfallIcon

`icon` (name from icons.json: 129 including `vitals-figure`, see `design/vector/README.md`), `tone` (default cyan), `halo`, `line-weight` (px
of the kit's 1.5-unit lines, default 1.5: lines stay that weight at any icon size). Class `af-icon` 22 px,
`af-icon--s` 16, `af-icon--l` 28. Unknown names log once and draw nothing.

```xml
<AthenHill.AshfallIcon icon="water-solid" class="af-icon--s" halo="true" />
```
```csharp
var icon = new AshfallIcon("heart") { Tone = "cyan-bright", Halo = true };
```

### AshfallWordmarkMark

The ASHFALL wordmark from wordmark.json. `tone` (letters, default white), `accent-tone` (the A triangles, default
cyan-bright), `align` (Left, Centre, Right), `halo`. Keeps its aspect ratio; under 24 px cap height the accents are
left out (`VectorArt.SmallBelow`). Class `af-wordmark` is 325 x 36 (1:1, from the view box). The start menu has its
own copy (`StartupMenuArt.AshfallWordmark`).

```xml
<AthenHill.AshfallWordmarkMark style="width: 294px; height: 33px;" />
```

### CutFrame

A container with a 45-degree cut-corner outline drawn **round its border box**, just inside it; its children lay out
inside its padding (class `af-cut-frame` gives 8 px; give at least half the largest cut plus the line weight where
content meets a cut corner). `cut` (px, default 6) with `corners` ("all", "none", or `tl tr br bl`), or `cuts`
("16 10 10 10" = tl tr br bl; overrides both), `line-weight` (1.5; plates over the scene 2.3, `Line.Plate`), `tone`
(outline, default cyan-dim), `fill` (tone, none by default; `bg-panel`, `bg-cell` …), `marks` + `mark-length` (12) +
`mark-tone` (cyan): bright L-brackets on the corners, `notch` + `notch-depth` (6): the top edge stays up for `notch`
px from the left (a heading tab) and steps down at 45 degrees, `open` (Top, Right, Bottom, Left: leave that side's
line out), `halo`.

Measured (`maps/concept-1-spec.md`): objective plate E04 `cuts="16 10 10 10" line-weight="2.3"`; notice plate E10
`cuts="20 9 10 26" line-weight="2.3" tone="amber-dim"`; item cells `cut="6"`; Anchor panel corner 28; cards
`marks="true"`. **Not reproducible as an attribute:** the notice plate's second short bracket inside its bottom-right
cut (add a `Bracket` or authored chrome). The earlier "6 18 10 12" for the objective plate had no measurement behind
it and is withdrawn.

```xml
<AthenHill.CutFrame cuts="16 10 10 10" line-weight="2.3" fill="bg-panel" tone="cyan-dim" halo="true">
    <ui:Label text="PRIMARY // THE WARD" class="af-title af-tone-amber-text" />
</AthenHill.CutFrame>
```
```csharp
var cell = new CutFrame { Cut = AshfallTokens.Chamfer.S, Fill = "bg-cell", Tone = "cyan-faint" };
```

### SegmentMeter and LineMeter

Shared: `value` 0..1 (code: `meter.Value = x` every update; repaints only on change; eases with value-change while on
a panel), `low` (0.25) and `critical` (0.1) thresholds, `warn-high` (high values are bad: heat, dose; thresholds you
did not set become 0.6 and 0.85), `pulse` (opacity pulse three times when it becomes Low or Critical, then holds;
steady under Reduced Motion), `animate`, `tone` (cyan), `track-tone` (cyan-faint), `low-tone` (amber),
`critical-tone` (red), `halo`. A critical threshold on the wrong side of low is logged once. `Level` (Normal, Low,
Critical) and classes `af-meter--low`, `af-meter--critical`. **Colour is never the only cue**: SegmentMeter draws
empty segments hollow at Low and struck through at Critical (plus an edge tick); LineMeter puts a marker over the end
tick at Low and hatches the empty track at Critical. Still put the word or icon beside it.

SegmentMeter: `segments` (4), `gap` (2). Class `af-segment-meter` (width from `size.meter`: 4 x 28 + 3 x 2 = 118, 7
high; concept 2a). LineMeter: `thickness` (4), `tick` (end tick, cyan-bright), `tick-tone`, `accent` (1 px line
under the right part). Class `af-line-meter` 240 x 12 (concept 1 rows).

```xml
<AthenHill.SegmentMeter value="0.71" pulse="true" halo="true" class="af-segment-meter" />
<AthenHill.LineMeter value="0.87" accent="true" halo="true" class="af-line-meter" />
<AthenHill.SegmentMeter value="0.3" warn-high="true" />
```

### TickRuler

Ticks at whole positions k along a baseline. `orientation` (Horizontal, Vertical), `tick-side` (Start: baseline on the
bottom/right edge, ticks toward the top/left; End: the reverse), `spacing` (px per tick), `position` (the k at the
centre; set it from code to scroll), `major-every` (3), `minor-length` (6), `major-length` (9), `fade` (60 px at both
ends; the baseline fade is one gradient stroke, no seams), `baseline`, `baseline-weight` (2.3, `Line.Plate`),
`line-weight` (1.5), `tone` (every tick, cyan-dim), `major-tone` (default: the tick tone; concepts 1 and 2 draw every
tick in one tone), `baseline-tone`, `halo`.

Compass (concept 1 E08/CL): `spacing="37.5" major-every="3" minor-length="8" major-length="14" halo="true"`,
`Position = heading / 15f`. The concept's ticks are #80A8A9 and the baseline #57858A: between cyan-dim and grey; no
token matches, so the compass owner picks (`tone="grey"` is nearest for the ticks) or asks for a token.

**Cost while turning:** each heading change re-tessellates about 20 ticks and the baseline (twice with the halo).
The number of strokes is the same at every heading (ticks past an end are drawn invisible), so the vertex count does
not change and the UI vertex pages are reused. Not measured. Scrolling a static tape with `translate` cannot work
here: the HUD has no backing, so the end fade cannot be an overlay. Measure frame time while turning when the compass
is built.

```xml
<AthenHill.TickRuler spacing="37.5" major-every="3" minor-length="8" major-length="14" halo="true" style="width: 680px; height: 18px;" />
```

### ArcSegments

Concentric arcs bulging toward `side` (Left, Right, Top, Bottom) across the element's length on that side; `rings`
(2), `ring-gap` (8), `ring-weights` (per ring, outer first, "1 2"; default `line-weight` 1 for all), `bulge` (outer
sagitta px; 0 fits the element), `blocks` with `block-gap` (3 px) and `block-thickness` (0 fills the band between the
first two rings), `value` (share of blocks lit, from the top or left; `from-end` reverses), `ticks` + `tick-length` +
`tick-place` (Inside the innermost ring, Between the outer two rings, Outside), `end-length` + `end-weight` (7) +
`end-tone` (cyan) + `end-glow`: thick bright strokes continuing the outer ring past both ends of the gauge, `tone`
(rings, cyan-dim), `block-tone` (cyan), `empty-tone` (cyan-faint), `tick-tone`, `halo`. Class `af-arc-segments` is a
placeholder 28 x 210: size it for its place.

Concept 1's left edge gauge (spec 2.2: F06 1 px, F07 2 px, F07t ticks between them, F05/F08 7 px lit ends with an
8 px glow): `ring-weights="1 2" ring-gap="20" ticks="16" tick-place="Between" tick-length="6" end-length="80"
end-glow="true"`. Differences: the concept spaces its ticks unevenly (the kit evenly), and its two arcs are not
exactly concentric (gap 19-24 px). Mirror it with `side="Right"`.

```xml
<AthenHill.ArcSegments side="Left" ring-weights="1 2" ring-gap="20" ticks="16" tick-place="Between" end-length="80" end-glow="true" halo="true" style="width: 60px; height: 380px;" />
```

### KeyCap

A `Label` with a drawn, rounded outline: at least 22 px high (28 x 28 at Larger Text, matching `--af-size-icon-l`, `StartupMenu.uss:126`), at least 22 wide, 5 px side
padding, 2 px rounding, 1.5 px line. `text` ("R", "Esc", "Tab": single letters in capitals, named keys
in title case).
- **Menu / reconciled rules (`boards/RULES.md`):** glyph in the **caption step 14** in the caps 600 face (18 at Larger Text), glyph colour **`white`**, outline **`white-dim`** (`StartupMenu.uss:54, 103-104, 126`). The base `.af-keycap` class in `Kit.uss` keeps the 18 / `white-dim` default for legacy callers while `StartupMenu.uss`, `System.uss`, `Station.uss`, and `Anchor.uss` apply the reconciled 14 / `white` glyph styling.
- **Hint word:** count size 16 in **Text Regular (400)**, `white-dim`, 8 px after the cap, 24 px between hints (`StartupMenu.uss:55, 101-102, 108`); `white` over a scene falloff (`boards/RULES.md` §7).
- `tone` (outline; default `--af-tone`, which `.af-keycap` sets to `white-dim`; a `.af-tone-*` ancestor changes it), `halo`, `line-weight`. The `icons.json` `keycap` glyph is chamfered: it is a pictogram for lists, not a key hint.

```xml
<AthenHill.KeyCap text="Esc" /> <ui:Label text="Close" class="af-label" />
```
```csharp
row.Add(new KeyCap("R"));
```

## Reconciled patterns (`boards/RULES.md`, 25 Nov 2026)

1. **System focus marker:** a 3 px `cyan-bright` bar, cap height + 4 high, 24 px left of the lettering, opacity 0 to 1 over 140 ms, with the label going to `white` + `glow-text-white` (`StartupMenu.uss:76, 84-85, 115`; shared by Pause, Settings, Credits in `System.uss`).
2. **Station focus look (`RULES.md` §2.2):** 2.5 px `cyan-bright` left bar + `Bracket` inset -3 + `bg-raised` band (`TradeStationKit.StationButton`, `BenchUiKit`, `Station.uss`).
3. **Scroll track (`RULES.md` §4):** vertical `Scroller` 8 wide transparent hit area, repeat buttons hidden, 3 px `cyan-faint` tracker at `left: 5px`, 3 px `cyan-dim` dragger (min 40 long, `cyan` on hover/drag), 11 px content right padding.
4. **System frames:** chamfered `CutFrame` without corner marks (`marks="false"`), keeping the quiet start-menu / System look (`System.uss`, `SystemUi.cs`).
5. **Text halo alpha:** 0.967 (linear-light equivalent of 0.85 sRGB) over the live 3D scene (`Kit.uss`, `Ocular.uss`); **0.85** on System screens that sit over their own shade (`StartupMenu.uss:60, 75, 108`, `System.uss`).
6. **Menu tracking tokens:** `--af-type-menu-caps-tracking` (2 px, written `8px` em/100) and `--af-type-menu-caps-wide` (4 px, written `28px` em/100) in `StartupMenu.uss:42-43` and `System.uss`.
7. **Font references in Unity 6000.6:** both `-unity-font: url("…ttf"); -unity-font-definition: initial` (`StartupMenu.uss`) and `-unity-font-definition: var(--af-type-*-font)` (`Kit.uss`) are verified working in native Linux builds.

### Bracket

Four corner brackets round its content box. `length` (10 px; 1 or less is a share of the shorter side),
`line-weight` (1, E13), `inset` (negative goes outside), `tone` (white-dim), `halo`. `PlayLock()` closes the brackets
in from 8 px (select token; movement, so it lands at once under Reduced Motion). Class `af-bracket` covers its
parent's padding box (absolute, all edges 0): put it inside the target box.

### LeaderLine

A line with an end dot between two points in its own space. `from-x`, `from-y`, `to-x`, `to-y` (or
`SetPoints(a, b)` from code), `route` (Straight, Elbow: the longer run first, then 45 degrees into the end), `dot`
(2.5 px radius), `start-dot`, `line-weight` (1), `tone` (cyan-dim), `dot-tone` (cyan), `halo`. Class `af-leader`
covers its parent's **padding box**, so its origin is inside the parent's border; points taken from a sibling's
`layout` (border-box space) go through `SetPointsFromParentLayout`, which subtracts the border.

```csharp
var leader = new LeaderLine(); body.Add(leader);
leader.SetPointsFromParentLayout(slot.layout.center, new Vector2(212, 140));   // both from body's layout space
```

## Drawing code and paths

- `VectorPath.Parse(d)` parses absolute M, L, H, V, A, C, Q, Z once (arcs become cubics; FormatException on bad data;
  `TryParse` gives the reason). `path.Stroke(painter, offset, scale, widthPx, colour)` (square caps, mitre limit 4),
  `path.Fill(painter, offset, scale, colour, FillRule.OddEven)`. Parse at construction, never per frame.
- `AshfallVectorLibrary.Icon(name)` returns a `VectorArt` (`Draw(painter, rect, tone, accent, halo, pxPerUnit)`).
  `Strict = true` (tests) throws on malformed data; in the player a bad drawing (bad path, wrong field type) logs once
  and draws nothing.
- `AshfallDraw`: `Polyline`, `Line`, `StrokeArc`, `FillRect`, `StrokeRect`, `FillPolygon`, `Arc` (cubic arcs, radians,
  y down), `FillCircle`, `RoundedRect`, `HaloFor(colour)`. `AshfallColour.TryParse("cyan-dim/0.6", out c)`.
- `AshfallMotion`: a tween has a **fade** callback (opacity, colour) and an optional **move** callback (position,
  scale, length): `Tween(owner, AshfallTokens.Motion.PanelUnfold, fade, done, move)`, `Move(owner, token, move)`,
  `Pulse(owner, Motion.WarningPulse, w => …)`, or a reusable `new AshfallTween(owner, fade, done, move)` with
  `Play(token)`. Runs on the owner's scheduler, unscaled real time. Under **`AshfallMotion.ReducedMotion`** the fade
  plays for the token's reduced duration (panel-unfold 120 ms, notice-in 120, hud-wake 150, press 60) and jumps only
  when that is 0 (hover, select, value-change); the move jumps to its end at once; pulses hold steady (warning-pulse's
  reduced period is 0). Switching it on completes running tweens. `Changed` fires afterwards, for a screen's own
  looping effects. `Ease(curve, t)` evaluates the token curves; `SecondsFor(token)` gives the duration that applies now.
- For a new drawn element, derive from `AshfallDrawn` (pass a class name, implement `Paint(painter, rect)` and
  `DefaultTone`; override `PaintRect` with `BorderBox` if it is a container), mark it `[UxmlElement] partial`, and put
  `[UxmlAttribute]` on its own properties. Add its class to `TONED` in `gen_tokens.py` only if it does not also carry
  `af-drawn`.

## Pitfalls met

- **customStyle does not inherit.** A custom property set by `.af-tone-amber` on a container is visible to `var()`
  below it but not to a child's `customStyle`. Kit.uss therefore also writes `.af-tone-amber .af-drawn` and
  `.af-drawn.af-tone-amber` rules. Nested tone classes on two ancestors: the one written later in Kit.uss wins, not the
  nearer one; set `tone` on the element in that case. `.af-drawn` carries `--af-drawn: 1` so the custom-style event
  still fires when a tone class is removed.
- **Sheet order.** Equal-specificity rules win by coming later: the generated tone and glow modifiers follow the
  lettering, and the helpers (`.af-wrap` …) follow the generated block. A screen sheet loaded after Kit.uss wins over
  both. Do not move the helpers above the generated block.
- **Linear blending** (above): never compose a backing from `--af-color-backing` and `--af-alpha-*`.
- **letter-spacing is not px in this Unity.** The start-menu track measured that UI Toolkit applies `letter-spacing`
  in TextCore em/100 units (2-4 px gave no visible tracking). The lettering classes therefore use
  `--af-type-<step>-letter-spacing` (tracking em x 100, so the caption's 0.03 em is written `3px`), not the CSS
  `--af-type-<step>-tracking`. Not yet seen in a build.
- **Glow and halo softness are limited by the font assets.** The fonts are referenced as raw TTF `url()`s, so UI
  Toolkit builds dynamic SDF assets with its defaults (90 pt sampling, padding 9: about 1.8 px of SDF range at 18 px,
  1.4 px at the 14 px caption). A 3 px halo or 6-8 px glow is clipped to that. Fix (needs the Unity Editor, so not
  done here): create SDF FontAssets for the six faces in `UI/Fonts` with padding about 18 at 90 pt, point the
  `--af-font-*` and `--af-type-*-font` values at them (`resource()` / asset URL) through `tokens.json` and the
  generator, and check the glow in a native capture.
- **`var()` with fonts and shadows.** `-unity-font-definition: var(--af-type-label-font)` with the variable holding
  `url("…ttf")` follows the pattern Unity's own App UI package uses. `text-shadow` is written as a literal in the
  generated block, not through `var()`.
- **Text width.** A lettering element with automatic width inside a flex row can collapse (ARCHITECTURE 5): give HUD
  text a fixed or measured width; the classes already forbid wrapping.
- **Painter2D has no square cap.** `VectorPath` extends each open sub-path by half the stroke width and draws butt
  caps. Mitre limit 4 is set explicitly on every stroke. `strokeGradient` is painter state: set it back to null after
  the stroke (TickRuler draws its gradient baseline last and clears it).
- **Detached trees.** No layout means no size: elements draw nothing until laid out (use `PaintInto` with a rectangle
  in tests). Tweens on a detached element wait for a panel; meters set off a panel show the value at once.
- **UXML attribute names** are the kebab-case of the property (`LineWeight` → `line-weight`). The meters' `value`,
  `low`, `critical`, `warn-high`, `pulse`, `animate` attributes are wrapper properties; use `Value`, `Low`, … in code.
- **`usageHints`** can only be set before an element joins a panel (ARCHITECTURE 5); the kit sets none.
- **One chrome source.** ARCHITECTURE 5 names a shared `chrome.json` for frame paths; none exists. Frames are
  procedural C# (`CutFrame`, `ArcSegments`) and the HTML boards draw their own, so the two can drift. Either add
  chrome.json or amend ARCHITECTURE 5 (the architecture owner's call).

## Not verified

None of this has been drawn in a running game yet (no screen uses it). The Edit Mode tests prove parsing, arc maths,
construction on a detached tree, that each element tessellates through a real `Painter2D`, that frames draw inside
their rectangle and invisible strokes carry no halo, the Kit.uss order, the generated values, Reduced Motion's
reduced forms, and, in a real runtime panel (UIDocument, styles and layout run through reflection), that `var()`
padding and sizes resolve, tones reach drawn elements through customStyle and go away again, `.af-wrap` wins, the
body font resolves from `var()`, and Larger Text scales the steps. Not checked: what the pixels look like (no mesh
generation on a panel ran, no capture), the halo and backings over 13:00 sand with the linear-light alphas, the glow
softness, em/100 letter-spacing as seen, Painter2D mitres and odd-even fill against the HTML sheet, the gradient
baseline's look, frame cost (compass turning in particular).
