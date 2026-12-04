# Port notes: interface (Ashfall design kit, Lattice HUD, stations, system screens), 2 December 2026

Owner: interface engineer. Area: `unreal/Ashfall/Source/Ashfall/UI/`, `Content/Python/ashfall/ui_assets.py` (importer
step `ui`), `/Game/Ashfall/UI`, `Content/Ashfall/Data/Json/UI/`, `Tools/qa/check_interface.py`, evidence under
`unreal/evidence/port/20261202/interface/`.

## State / next steps (keep current)

**State at 3 Dec 2026 (Wave 4C verified).**
- Integrated via `ue_integrate.sh interface` (exit 0): marked `camera-shake` wired in `UI/AshfallSettings.cpp`, cleared `Combat.Note` in `UI/AshfallSystemWidget.cpp`, and added `FAshfallSettings::IsWired("camera-shake")` check in `UI/AshfallUiTests.cpp`.
- Verified: `wave4bc-tests` (`Ashfall.Assembly+Ashfall.Combat+Ashfall.Ui`) **144/144 PASS** (`rc=0`).

**State at 3 Dec 2026 (Wave 4A verified).**
- **In Source and green:**
  - Wired `music-volume`, `ambience-volume`, `current-track`, `next-track`, and `hit-markers` as live in `UI/AshfallSettings.cpp`, updated `UI/AshfallSystemWidget.cpp:178` Combat Feedback note (`ue_integrate.sh interface` exit 0, both targets green).
  - Wired live weather HUD status (`Model.Weather` from `UAshfallWeatherSubsystem`) and combat HUD feedback (hit/crit/kill markers, targeted droid health bar, `+N XP` toast) in `UI/AshfallHudWidget.{h,cpp}`.
  - Added `/Game/Ashfall/UI` to `DirectoriesToAlwaysCook` in `Config/DefaultGame.ini` (fixes missing Sofia Sans fonts and audio cues in cooked builds).
  - Updated `Tools/qa/check_interface.py` to select options from Settings `OpenPopup` dropdown lists (`popup-interface-text-size-*`, `popup-interface-scale-*`) and search packaged/user `Saved/Config` paths for `GameUserSettings.ini`.
- **Verified:** `wave4a-iface2` (`check_interface.py`): **60/60 PASS** (`rc=0`, **0 `LoadErrors`** in `game.log`).

State at 2 Dec 10:20. **Interface foundation done; next agents build the Anchor apps and stations (section "For the next
interface agents" at the end).**

- **Rule:** C++ reaches Source only through `~/.local/state/ward-programme/unreal-slice/ue_integrate.sh interface`
  (staging at `unreal-slice/interface/staging/` mirrors Source/Ashfall; `--dry-run` first; port/README.md section 7).
  Run it in the background: it waits for the job lock, and killing it while it waits is harmless, killing it while it
  builds is not.
- **In Source and green (integrated 10:05):** design kit (generated tokens, Sofia Sans font faces, 129 vector icons +
  wordmark, draw helpers, procedural falloffs, `UAshfallPaint`, `UAshfallButton` with the RULES 2 looks), settings with
  persistence, interface audio, ocular HUD (falloffs, visor lines, compass, status, mission line, vitals, needs, level,
  hotbar, hints, Left Alt credits, prompt, notice plate, bark caption with chevrons) fed from the session core,
  conversation lower third, merchant counter (tabs, chips, ledger, inspector, reasons, footer), system screens (start
  menu with Continue / New Game through the session save, confirmation, pause + keys, Settings Sound/Video/Controls,
  Credits). The "No session subsystem" error at start-up was a misplaced `else` of mine (it fired whenever the start
  menu was skipped), fixed 10:05.
- **HUD falloffs matched to Unity (integrated 10:12):** `AshfallDraw::FalloffMatched` converts Unity's linear-light
  blend for Slate's gamma blend (a' = 1 - (1 - o a)^(1/2.2)). Measured at 13:00 against the same camera without a HUD
  (`sheets/falloff-1300.png`, `falloff_sheet.py`): darkening at 4/8/12/18 % of the width was 0.19/0.42/0.69/0.92
  (about twice Unity's), now 0.45/0.69/0.85/0.97 against Unity R17's 0.40/0.66/0.85/0.98. The visor outline is Unity's
  (cyan 0.58, 1.3 px) and stays. `falloff-2030.png` is not a valid measurement: its no-HUD baseline is a Unity frame
  with different night lighting. The bright streaks in the top left of the new 13:00 frames are the sky's clouds at
  that moment, not the HUD.
- **Verified:** `Ashfall.Ui.*` 8/8 (no world); full suite 267/267 at 00:50; `check_interface.py` **60/60** on
  `interface3` (uncooked, 06:25; captures archived in `unreal/evidence/port/20261202/interface/run-interface3/`);
  Unity | Unreal sheets in `unreal/evidence/port/20261202/interface/sheets/` (menu, settings-sound, settings-video,
  hud-day, dialogue, trade).
- **Known mismatches** (seen on the sheets): no Settings dropdown popups (choices cycle with arrows/click), no video
  15 s keep/revert, no Settings search/scroll track styling check; counter has no search field, no stat meter
  (WATER +35), footer shows items/kg instead of slots/carry meters; HUD has no compass place/target labels, no
  minimap, hotbar without item pictures or counts, no weapon block, no comms feed/toasts/radio; conversation has no
  voice-progress indicator; bark caption bench look not done; menu summary date reads "saved e b 05:18" (session
  core's format); key hint strings Tab Anchor / J Journal left out until those screens exist.
- **Not in this wave:** Anchor wrist workspace (design note below), loot, stash, rest, fabricator, benches, Lattice Jack,
  photo mode, knock-down card.

## Decisions

- **Vector icons: CPU coverage rasterised at the exact device-pixel size**, cached per (icon, size, stroke, halo) as
  transient white textures with coverage in alpha (tinted by the brush colour). Chosen over Slate line geometry (no
  proper joins, no fills, the kit has 87 fill paths, some even-odd with holes) and over baked distance fields (an asset
  step per icon, rounded corners at 16 px, a material for the SDF). Strokes are per-pixel distance to the polylines
  (square caps on open paths, as Unity's painter), fills a 4 x 4 supersampled winding test; the halo is the same shape
  grown by 1 px. Re-rasterised when the drawn size changes (Interface Scale), so it stays crisp at any size. Arcs (56)
  and the two quadratic curves are flattened at parse time. `UI/AshfallVector.*`.
- **Frames, meters, compass, visor lines:** Slate antialiased lines (`MakeLines`, thickness scaled by the geometry) and
  convex fills (`MakeCustomVerts` triangle fans). `UI/AshfallDraw.*`.
- **Falloffs:** the Unity OcularTextures formulas regenerated at start-up as transient textures (corner x4, sides,
  compass mist, bark, conversation, soft backing nine-slice, menu shade). No assets.
- **Fonts:** the four Sofia Sans faces imported as UFontFace (Inline loading policy, cooks with the asset); C++ builds one
  `FStandaloneCompositeFont` with typefaces Regular / Medium / SemiBold / TabSemiBold. The halo is a 1 px outline at
  0.7 halo (Slate has no blurred text shadow).
- **Alphas:** board (sRGB) values, not Unity's linear-light corrections: Slate blends UI in gamma space like the boards.
- **Type scale:** the kit steps as Unity really draws them (caption 10 ... display 23; checked on R17 frames) for HUD,
  conversation, counter, settings and pause; the start menu's own set (14 ... 34). Larger Text x1.25 (whole px).
- **Interface Scale:** `UUserInterfaceSettings::ApplicationScale` (UMG DPI x scale): 90/100/110/125, at least 100 under
  1500 x 900. Applies to every screen-space widget (Unity excluded only the Anchor, which is not ported).
- **Settings persistence:** GameUserSettings.ini `[Ashfall.Settings.v1]` (`.QA` with --athen-qa).
- **Start menu under QA:** skipped with `--athen-qa` unless `--athen-menu` is given, so the existing checks start in play.

## Hooks wanted from other areas

- Session core (used now): `GetCore().HasSave()`, `Summary()`, `ContinueGame()`, `StartNewGame()`; the HUD reads
  `Survival()`, `Hooks.Health`, `Character()` (level, xp, carried/capacity kg), `Journal()->Tracked()`, `Quickbar()`.
  Still wanted: nano charge for the vitals row, hotbar counts, the session's auto-continue at start-up skipped when the
  start menu is shown (today it continues the save before the menu appears; Continue then keeps it), and the summary
  date format ("saved e b 05:18"). Pack slot capacity for the counter footer is in `Character()->PackSlotCapacity()`
  (not wired yet).
- QA bridge (core): route `ui.*` commands to `UAshfallUiSubsystem::HandleQaCommand` if one is added later; today all UI
  state goes out through `uiSnapshot` (fields `focused`, `hud`, `settings`, `cues`, `fontsLoaded`).
- Integration (check_slice_loop.py): the counter now follows Unity: a click on `merchant-item-<id>` **selects**, the
  trade is `merchant-action` (or Enter / double click); selling needs `merchant-tab-sell` first. The old
  `merchant-sell-<id>` names are gone.

## Anchor wrist workspace in Unreal (design note, not started: it needs the session core)

What Unity does (Scripts/Interface/Anchor, Resources/Interface/Shaders): the nine personal apps are one UI Toolkit panel
of fixed 870 x 563 units rendered to a texture (1292 x 837 at 1080p, supersample 1.5), mapped onto a quad that floats
above the colonist's left forearm (`armScale 0.75`, `strapFit 0.72`), drawn by the first-person overlay camera with six
shaders: AnchorHologram (surface: texture, backing colour/opacity, edge glow, shimmer, unfold, app-switch pulse),
AnchorBackdrop (dark backing a few mm behind), AnchorFlat (frame layer in front), AnchorBeam (the light cone from the
device's light edge to the back of the surface along the beam cut), AnchorFigureHologram and AnchorMapSurvey (body map
and survey map inside apps). Pointer input is ray-cast from the screen onto the quad and turned into panel coordinates.

Unreal plan:
- **Panel:** `UWidgetComponent` in World space on the character, attached to the forearm/wrist socket (`hand_l` with an
  offset, or a new `Anchor` socket on the player skeleton), `DrawSize` 1292 x 837, a C++ `UAshfallAnchorWidget`
  (UUserWidget, same kit) laid out on an 870 x 563 canvas with a `UScaleBox`/render scale 1.485 so units match Unity.
  `bManuallyRedraw = false`, `RedrawTime` 0 (every frame while open, never while closed: widget component hidden).
- **Material:** a translucent unlit master `M_AnchorHologram` (port of AnchorHologram: `SlateUI` texture param fed by
  the widget component, backing colour/opacity, edge glow by UV distance to the cut polygon, shimmer by time, `Unfold`
  and `Switch` scalar params driven from C++); `M_AnchorBackdrop` on a second plane 4 mm behind; the beam as a separate
  translucent mesh (a trapezoid strip from the device edge to the surface's cut edge) with `M_AnchorBeam` (additive,
  depth-test on, no depth write, so the arm hides it). Translucency sort priority: beam < backdrop < surface < frame,
  as Unity's queues 2998-3003. Separate translucency off for these so TSR does not smear the text; or render the panel
  with `bRenderInMainPass` + `bRenderInDepthPass` false and a custom depth stencil if the arm must occlude it.
- **First-person only:** the character already has a first-person view; draw the Anchor only when the view is first
  person (Unity raises the wrist into view and switches camera); in third person the same component would be too small,
  so the app opens in first person as in Unity.
- **Input:** `UWidgetInteractionComponent` on the player camera with `InteractionSource = Mouse` (it ray-casts the cursor
  onto the widget component and sends pointer events), keyboard focus via `SetUserFocus` on the anchor widget; app keys
  (Tab, F1, J, M, L, Ctrl+Left/Right) as Enhanced Input actions in the UI mapping context that the controller already
  switches with `SetModalOpen`. Escape closes (subsystem HandleCancel, as for the other screens).
- **Interface Scale does not apply** (RULES 6); Larger Text does (the same font rebuild path as the other screens).
- **Audio:** AnchorRaise / ProjectOn / ProjectOff / Lower / App and the hum loop are already imported and in
  `EAshfallCue` (the hum needs a looping UAudioComponent, not PlaySound2D).
- **Cost to watch:** a 1292 x 837 widget render target redrawn every frame while open (~4 MB), one translucent quad;
  measure p50 with the Anchor open against closed.

## Interface cues: which event plays what (UI/AshfallInterfaceAudio, Unity CityAudio)

| Event | Cue (file) |
| --- | --- |
| HUD created (Lattice boot) | LatticeSync (lattice_sync) |
| Pause or a counter opens; a system page (menu, settings, credits) first opens | SystemOpen |
| Back to play from pause or a counter; Back from Settings/Credits; Start game | SystemClose |
| Conversation opens, a reply leads on (any other modal change) | Confirmation (legacy terminal-click) |
| Keyboard/pointer focus moves on a System screen | SystemMove (4 takes, no immediate repeat) |
| A command, tab, choice row or reply is activated | SystemSelect |
| A switch changes | SystemToggle |
| A slider step or drag | SystemSlider (4 takes) |
| A trade succeeds / is refused | Trade (legacy trade-click) / Unavailable (legacy access-denied) |
| A HUD notice appears | LatticeNotice |
| BUY / SELL tab switch | Confirmation |

Not played yet (their systems are not ported): LatticeWarning / Critical / LowVital (vitals), Objective / Waypoint /
LevelUp, Scan*, Combat*, all Anchor* cues, LatticeOpen. All 53 SoundWaves are imported, so wiring them is one call each.
Cues are UI sounds (they play while paused) at master x effects; with the QA audio driver dummy they are recorded in
`uiSnapshot.cues` instead of heard.

## For the next interface agents (Anchor apps, station screens)

Everything is C++ in `unreal/Ashfall/Source/Ashfall/UI/`; no Widget Blueprints. Read `unity/DESIGN.md`,
`art/ashfall_interface_20261124/boards/RULES.md` (focus, hints, disabled states, overflow) and your family's
`boards/<family>/SPEC.md` first. Unity sizes: use the kit steps (`AshfallTokens::Type::*`, caption 10 ... display 23),
which is what the R17 game really draws; the SPEC boards' 14-34 px numbers are the start menu's own scale only.

**Working rule (shared tree):** stage under `~/.local/state/ward-programme/unreal-slice/<area>/staging/` (mirror of Source/Ashfall) and integrate only with `ue_integrate.sh <area>` (port/README.md section 7). Never copy into Source by hand. Then `ue_test.sh Ashfall.Ui` and a capture run with `ue_game.sh`.

**The kit (what to use):**

| Need | Use |
| --- | --- |
| Colours, sizes, lines, motion | `AshfallTokens.h` (generated from tokens.json by `Content/Python/ashfall/ui_assets.py tokens`), wrapped in `AshfallStyle.h`: `Cyan()`, `BgPanel()`, `Font(T::Body)`, `FontPx(EFace::CapsSemiBold, 12.f, 1.f /*tracking px*/)`, `Larger(px)`, `Seconds(Motion::NoticeIn)`, `ReducedMotion()` |
| A screen | subclass `UAshfallWidgetBase` (UUserWidget). Build the tree in `NativeOnInitialized` with `WidgetTree->ConstructWidget`, `MakeText`, `MakeLabel`, `MakePaint`, `MakeIcon`, `MakeHints`, `AddToCanvas` |
| Drawn parts | `UAshfallPaint` + `AshfallDraw::` (`CutFrame`, `Brackets`, `Lines`, `FillPoly`, `Rect`, `Icon`, `Wordmark`, `KeyCap`, `Diamond`, `HGradient`, `Texture`, `Falloff(EFalloff::...)`, `Text`, `Measure`) in local reference px |
| Icons | `AshfallDraw::Icon(C, "water-solid", Pos, Size, Tone, bHalo)` or `MakeIcon(name, px, tone)`: all 129 names from icons.json, crisp at any size |
| Controls | `UAshfallButton` via `MakeTextButton(label, font, EAshfallLook::..., OnClick, MinSize, Icon, KeyCap)` or `MakeContentButton(content, look, ...)`. Looks follow RULES 2: `SystemCommand/SystemButton/SystemTab/SystemRow(hint)` (bar beside lettering, pointer moves focus), `StationRow/StationButton/StationChip/Hint` (bar + brackets + raised band). Your own look: assign `Button->Look = [](FCtx& C, FVector2f S, const FAshfallButtonState& St){...}` (St.FocusAlpha, HoverAlpha, bPressed, bEnabled). Extra hooks: `OnKeyActivate` (Enter differs from click), `OnAdjust(-1/+1)` (Left/Right), `OnDrag(fraction)` + `DragRange`, `OnFocused` |
| Disabled | `Button->SetIsEnabled(false)`: drawn at 0.45, takes no focus; draw the `lock` icon in the look and put the reason line (lock 16 + `amber-text`) under it (see `UAshfallTradeWidget::RebuildDetail`) |
| Focus | call `RememberFocus` in OnFocused (MakeTextButton does it), and `KeepFocus(Fallback)` in `NativeTick` while visible: focus is never lost, a click on empty space is swallowed by the base class |
| Key hints | `MakeHints({{"Tab","Select"},{"Enter","Confirm"}}, bOverScene)`; the way out is a control (`MakeTextButton("Close", ..., EAshfallLook::Hint, ..., "Esc")`) placed last (frameless) or at the header's right end (framed) |
| Cues | `Cue(EAshfallCue::SystemSelect)` etc. (`AshfallInterfaceAudio.h`; all 49 + 4 legacy imported, Anchor cues included) |
| Settings | `FAshfallSettings::Get()` (LargerText, ReducedMotion, Mode...); a Larger Text change re-creates the screens (`UAshfallUiSubsystem::RecreateScreens`) |
| QA | `NameForQa(widget, "stable-name")` puts it in `uiSnapshot` (`ui-layout.json` elements: bounds, visible, enabled, focused, text); `ForgetQaNames(prefix)` before rebuilding a list. `uiSnapshot` also has `focused`, `hud`, `settings`, `cues` |

**Modal handling:** the session owns the state (`EAshfallModal`; `OnModalChanged`). `UAshfallUiSubsystem::ApplyModal`
shows the screen for the modal, gives it user focus and calls `AAshfallPlayerController::SetModalOpen` (cursor free,
gameplay input blocked) through `ApplyInputBlock`. To add a screen: a member `TObjectPtr<UMyScreen>` created in
`CreateScreens` (z-order 10-30), one `case` in `ApplyModal`, a `Hud->SetLayout(...)` line in `UpdateHudLayout`
(stations use `EAshfallHudLayout::Station`: lens frame only), Escape handled in the screen's `NativeOnKeyDown`
(close via the session) and in `HandleCancel` for system sub-pages. A QA check opens it with real input (the key or E
on the object), or the session's dev command when one exists (no UI-only QA command is routed yet: ask the core owner to
route `ui.*` to the UI subsystem if you need one).

**Tests and captures:** unit tests in `UI/AshfallUiTests.cpp` (`Ashfall.Ui.*`, no world); real input in
`Tools/qa/check_interface.py` (helpers imported from `check_slice_loop.py`: `tap`, `click_element`, `ui`, `el`,
`capture`); run `ue_game.sh TAG unreal/Ashfall/Tools/qa/check_interface.py`; sheets with
`unreal/evidence/port/20261202/interface/make_sheets.py <run dir>` next to the Unity reference.

**Worked example: a "Bunk rest" station (three stacked choices).**

```cpp
// UI/AshfallRestWidget.h
UCLASS() class ASHFALL_API UAshfallRestWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()
protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& G, float Dt) override { Super::NativeTick(G, Dt); if (IsVisible()) KeepFocus(First); }
	virtual FReply NativeOnKeyDown(const FGeometry& G, const FKeyEvent& K) override
	{ if (K.GetKey() == EKeys::Escape) { GetSession()->Rest(-1.f); return FReply::Handled(); } return Super::NativeOnKeyDown(G, K); }
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> First;
};
// UI/AshfallRestWidget.cpp
void UAshfallRestWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
	using namespace AshfallStyle; namespace T = AshfallTokens::Type;
	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Root;
	UVerticalBox* Col = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	AddToCanvas(Root, Col, FAnchors(0.5f, 1.f), FVector2D(0.5, 1.0), FVector2D(0, -60));
	Col->AddChildToVerticalBox(MakeLabel(TEXT("Rest"), T::Title, White()));
	const struct { const TCHAR* Label; float Hour; } Choices[] = { { TEXT("Sleep until 06:30"), 6.5f }, { TEXT("Sleep until 18:30"), 18.5f } };
	for (const auto& C : Choices)
	{
		const float Hour = C.Hour;
		UAshfallButton* B = MakeTextButton(C.Label, FontPx(EFace::TextMedium, 13.f), EAshfallLook::StationRow,
			[this, Hour]() { Cue(EAshfallCue::SystemSelect); GetSession()->Rest(Hour); }, FVector2D(420, 30));
		Col->AddChildToVerticalBox(B);
		NameForQa(B, FString::Printf(TEXT("rest-%02d"), FMath::FloorToInt(Hour)));
		if (!First) { First = B; }
	}
	Col->AddChildToVerticalBox(MakeHints({ { TEXT("Enter"), TEXT("Confirm") }, { TEXT("Esc"), TEXT("Get up") } }, true));
}
```

Then in the subsystem: create it in `CreateScreens`, `case EAshfallModal::Rest:` show + `SetUserFocus`, HUD layout
`Station`; in the check: walk to the bunk, `tap('e')`, assert `visible('rest-06')`, `focused()=='rest-06'`, `tap('Return')`,
assert the hour; `cap('i20-rest')`.

**Anchor apps:** see "Anchor wrist workspace in Unreal" above; build each app as a `UAshfallWidgetBase` laid out on the
870 x 563 canvas, hosted by one `UAshfallAnchorWidget` in a `UWidgetComponent`; focus look RULES 2.3 (outline white
2.5), no Interface Scale.

**Pitfalls already hit (2 Dec):**
- A `UAshfallPaint` backing inside a `UOverlay` defaults to top-left and draws 10 px high: `FillOverlayPaints()` runs on
  construct; call it again after you rebuild part of a tree (the counter does after `RebuildDetail`).
- Long text: use `SetWrapTextAt(px)`, not `SetAutoWrapText(true)` inside a size box with only a max width (it wraps at
  the text's own shrinking width: one word per line).
- Darkening textures over the scene: Slate blends in gamma space, Unity blended in linear light; use
  `AshfallDraw::FalloffMatched(kind, opacity)` (or the same conversion) to get Unity's look, plain alphas for panels.
- `TArray::Add(Array[i])` of its own element crashes when it reallocates (copy first); the build has `-Werror -Wshadow`
  (no locals named like members: `Character`, `Slot`, `Padding`, `Content`).
- The session continues the save at start-up; the start menu's Continue keeps it, New Game calls `StartNewGame`.
  QA launches skip the menu unless `-athen-menu`; a check must handle a save being present (Continue first).
- Unity type sizes: what R17 draws is the kit scale (10 ... 23); the SPEC boards' larger numbers are drawings.
