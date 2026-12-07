// The Anchor workspace's and the ocular HUD's pure rules (no world, no widgets), translated from Unity so they can be
// tested on their own (Tests/AshfallAnchorTests.cpp, names Ashfall.Ui.Anchor.* and Ashfall.Ui.Hud.*):
//   * AnchorApps (LatticeShell.cs): the seven-entry application bar, its keys, element names, Ctrl+arrow walk, footer
//     hint parsing and the class-based drop order of RULES.md 1.3;
//   * AnchorInventoryLayout / InventoryView (InventoryView.cs): grid cells to capacity, worn-kit boxes, leader routes,
//     whole rows, pictures fitted to boxes, item kinds from tags, stable sorts, the pack filters;
//   * AnatomyLayout (AnatomyLayout.cs, simplified): body-map boxes beside their dots without overlap;
//   * OcularCompass, CommsRules, OcularMissionText, OcularHud.SplitPrompt (Interface/Lattice).
#pragma once

#include "CoreMinimal.h"

struct FAshfallItemSpec;

/** The bar's seven entries, in order (Inventory unifies Inventory/Equipment/Implants). */
enum class EAshfallAnchorApp : uint8 { Inventory, Stats, Craft, Map, Journal, Diagnostics, Assistant, Count };

/** Hint drop classes (boards/RULES.md 1.3): Close never drops; Nav drops first. */
enum class EAshfallHintClass : uint8 { Close = 0, Action = 1, ScreenKey = 2, Confirm = 3, Nav = 4 };

/** One footer hint: key caps (one key per cap; "/" and "+" separators are their own tokens) and the word. */
struct FAshfallAnchorHint
{
	TArray<FString> Keys;
	/** Joins[i] is drawn between Keys[i] and Keys[i + 1]: "" (adjacent caps), "/", "+" or "–". */
	TArray<FString> Joins;
	FString Label;
	EAshfallHintClass Class = EAshfallHintClass::Action;
};

/** A checklist row of the mission block (OcularMissionText.MissionLine). */
struct FAshfallMissionLine
{
	FString Text;
	bool bDone = false;
	bool bCounted = false;
};

/** One body-map box placed by FAshfallAnchorRules::ArrangeBodyMap. */
struct FAshfallBodyBox
{
	FString Slot;
	bool bRight = false;
	FVector2f Dot = FVector2f::ZeroVector;   // the part on the figure
	FBox2f Box = FBox2f(ForceInit);          // the slot box
	FVector2f LeaderStart = FVector2f::ZeroVector;
};

namespace AshfallAnchorRules
{
	// ---------------------------------------------------------------- the bar (Unity AnchorApps)
	ASHFALL_API const TArray<EAshfallAnchorApp>& Bar();
	/** Element id after "lattice-app-": inventory ... lattice (Diagnostics), slate (Assistant). */
	ASHFALL_API FString Id(EAshfallAnchorApp App);
	ASHFALL_API FString ElementName(EAshfallAnchorApp App);
	ASHFALL_API bool TryParse(const FString& ElementOrId, EAshfallAnchorApp& OutApp);
	ASHFALL_API FString Label(EAshfallAnchorApp App);
	ASHFALL_API FString Icon(EAshfallAnchorApp App);
	/** Tab, M, J, N, L; empty for the pack pages without a key of their own. */
	ASHFALL_API FString Key(EAshfallAnchorApp App);
	/** The entries of the Inventory state (the three pack pages: Inventory, Stats, Craft). */
	ASHFALL_API bool IsPackPage(EAshfallAnchorApp App);
	/** The key that closes the app's state: every pack page closes with Tab. */
	ASHFALL_API FString CloseKey(EAshfallAnchorApp App);
	ASHFALL_API EAshfallAnchorApp Step(EAshfallAnchorApp From, int32 InStep);
	/** The next entry that Usable accepts (skipping greyed entries); From itself when none is. Usable may be unset. */
	ASHFALL_API EAshfallAnchorApp Step(EAshfallAnchorApp From, int32 InStep, TFunctionRef<bool(EAshfallAnchorApp)> Usable);

	/** "↑↓ · Mission     T · Track     J / Esc · Close" -> hints (three or more spaces or a newline between them). */
	ASHFALL_API TArray<FAshfallAnchorHint> ParseHints(const FString& Footer);
	ASHFALL_API bool IsCloseHint(const FAshfallAnchorHint& Hint);
	ASHFALL_API EAshfallHintClass ClassifyHint(const FString& Label);

	// ---------------------------------------------------------------- inventory layout (AnchorInventoryLayout)
	constexpr int32 GridColumns = 5;
	constexpr float BoxSize = 62.f, FigureGap = 8.f, MinBoxSize = 34.f, MinBoxGap = 8.f, MaxBoxPitch = 1.9f;
	ASHFALL_API int32 CellCount(int32 Entries, int32 Capacity, bool bFiltered);
	ASHFALL_API float BoxFor(FVector2f Stage, int32 Column);
	/** Left column (Left boxes, top to bottom) then the right column, spread evenly, centred, at most MaxBoxPitch apart. */
	ASHFALL_API TArray<FBox2f> FigureBoxes(FVector2f Stage, float Box, int32 Left, int32 Right);
	ASHFALL_API FBox2f FigureArea(FVector2f Stage, float Box, float Gap);
	ASHFALL_API bool BarNeedsIcons(float WidestLabel, float BarWidth, int32 Entries, float Chrome);
	/** How many of the widths (in order, gaps between) fit: trailing hints drop whole. */
	ASHFALL_API int32 FitCount(const TArray<float>& Widths, float Available, float Gap);
	/** Class-based drop (RULES 1.3): highest class first, rightmost within a class, Close (0) never. */
	ASHFALL_API int32 FitByClass(const TArray<float>& Widths, const TArray<int32>& Priorities, float Available, float Gap, TArray<bool>& OutKept);
	ASHFALL_API FBox2f FitRect(const FBox2f& Area, float Aspect);
	ASHFALL_API FVector2f LeaderStart(const FBox2f& Box, bool bRightColumn);
	/** Concept 1's leader: along the first axis, then 45 degrees (a stub first when further across than along). */
	ASHFALL_API TArray<FVector2f> Route(FVector2f A, FVector2f B, bool bVertical, float Stub);
	ASHFALL_API FVector2f ClampInto(FVector2f P, const FBox2f& R, float Inset);
	ASHFALL_API float WholeRows(float Available, float RowHeight, float Padding);
	/** Scroll offset clamped so the list never pans past its ends (RULES 4: pan clamping). */
	ASHFALL_API float ClampScroll(float Offset, float Content, float Viewport);
	/** A 3 px scroll track's thumb (RULES 4): top and height inside a track of TrackHeight; zero height when all fits. */
	ASHFALL_API FVector2f ScrollThumb(float Offset, float Content, float Viewport, float TrackHeight, float MinThumb = 18.f);

	// ---------------------------------------------------------------- items (InventoryView)
	enum class ESort : uint8 { Catalog, Name, Weight, Count, Num };
	ASHFALL_API FString KindOf(const FAshfallItemSpec& Item);
	ASHFALL_API FString KindIcon(const FAshfallItemSpec& Item);
	ASHFALL_API ESort NextSort(ESort Sort);
	ASHFALL_API FString SortLabel(ESort Sort);
	/** Stable: ties keep the given (catalog) order. Quantity is read for ESort::Count. */
	ASHFALL_API TArray<const FAshfallItemSpec*> Sorted(const TArray<const FAshfallItemSpec*>& Items, ESort Sort, TFunctionRef<int32(FName)> Quantity);
	/** The pack filters, in chip order: all, supplies, salvage, refined, mods. */
	ASHFALL_API const TArray<FString>& FilterIds();
	ASHFALL_API FString FilterLabel(const FString& FilterId);
	ASHFALL_API bool FilterContains(const FString& FilterId, const FAshfallItemSpec& Item);
	/** Worn-kit boxes (PackPanel.WornLayout): left head, chest, sling, legs, primary; right storage, arms, hands, belt, feet, secondary. */
	ASHFALL_API const TArray<FString>& WornLeft();
	ASHFALL_API const TArray<FString>& WornRight();

	// ---------------------------------------------------------------- body map (AnatomyLayout, on the vitals figure)
	/** A slot's part on the figure in fractions of the figure box (0..1 both ways); false for a slot the map has no part for. */
	ASHFALL_API bool BodyAnchor(const FString& SlotId, bool bImplants, FVector2f& OutUv, bool& bOutRight);
	/**
	 * Places one box per slot beside its dot: right-hand parts in the right column, the rest in the left, each box as
	 * near its dot's height as the column allows with at least Gap between boxes, shortened down to MinHeight when the
	 * column is crowded. Figure is the figure's box inside Map (dots are FigureBox + uv * size).
	 */
	ASHFALL_API TArray<FAshfallBodyBox> ArrangeBodyMap(const TArray<FString>& Slots, bool bImplants, FVector2f Map, const FBox2f& Figure,
		float BoxWidth, float BoxHeight, float MinHeight, float Gap);

	// ---------------------------------------------------------------- HUD (OcularCompass, CommsRules, OcularMissionText, SplitPrompt)
	constexpr float PixelsPerDegree = 2.5f, CompassEdgeInset = 18.f;
	/** 0..360 clockwise from +Z (Unity space: x east, z north). */
	ASHFALL_API float Bearing(float Dx, float Dz);
	ASHFALL_API float Delta(float Heading, float InBearing);
	ASHFALL_API float HalfSpan(float Width);
	ASHFALL_API float TapeX(float InDelta, float Width);
	ASHFALL_API float MarkerX(float InDelta, float Width, bool& bOutOffTape);
	ASHFALL_API FString HeadingText(float Heading);
	ASHFALL_API FString Cardinal(float InBearing);
	/** "8 m", "42 m", "1.2 km", "< 1 m"; empty for none. */
	ASHFALL_API FString Distance(float Metres);
	ASHFALL_API int32 DistanceKey(float Metres);

	ASHFALL_API bool Repeats(const FString& Line, const FString& Shown);
	ASHFALL_API FString Counted(const FString& Text, int32 Count);
	ASHFALL_API bool Developer(const FString& Line);

	constexpr int32 MissionMaxLines = 4;
	ASHFALL_API FString StripTags(const FString& Text);
	ASHFALL_API bool LineDone(const FString& Line, bool& bOutCounted);
	/** The first line; the other non-empty lines into OutLines (at most MissionMaxLines rows with the "+ n more" row). */
	ASHFALL_API FString SplitMission(const FString& Objective, TArray<FAshfallMissionLine>& OutLines, int32& OutMore);

	ASHFALL_API bool IsKeyToken(const FString& S);
	ASHFALL_API void SplitPrompt(const FString& Prompt, FString& OutKey, FString& OutWords);
}
