// Base of every Anchor application (the body of the wrist workspace, 1048 x 459 units inside the 1080 x 620 panel).
// An app is a UAshfallWidgetBase built in code; the shell (UAshfallAnchorWidget) creates it once, shows it while its bar
// entry is active, asks it for its footer hints and its QA state, and hands focus to it. Apps read and write only
// through the session core (UAshfallSessionSubsystem::GetCore()). How to add one: port/NOTES-anchor.md.
#pragma once

#include "CoreMinimal.h"
#include "UI/Anchor/AshfallAnchorRules.h"
#include "UI/AshfallWidgetBase.h"
#include "AshfallAnchorApp.generated.h"

class FAshfallSessionCore;
class FJsonObject;
class FJsonValue;
class UTexture2D;
struct FAshfallItemSpec;

using FHint = FAshfallAnchorHint;

UCLASS(Abstract)
class ASHFALL_API UAshfallAnchorApp : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	/** The body's size in panel units. */
	static constexpr float BodyW = 1048.f, BodyH = 459.f;

	/** Set by the shell before the app is constructed. */
	EAshfallAnchorApp App = EAshfallAnchorApp::Inventory;
	/** The shell's notice line (text, refused = amber). */
	TFunction<void(const FString&, bool)> Notice;

	/** The app was shown (bar, key or Ctrl+arrow) or the session changed while it shows: re-read the models. */
	virtual void Refresh() {}
	/** Called when another app replaces this one or the Anchor workspace closes. */
	virtual void OnAppHidden() {}
	/** Called every frame while shown (cheap checks only). */
	virtual void TickApp(float DeltaTime) {}
	/** Footer hints for the focused element, in order (the shell adds Ctrl ← → and the Close hint). */
	virtual void AppendHints(TArray<FAshfallAnchorHint>& Out) const {}
	/** Keyboard focus into the app's content (Down from the bar, opening the app). */
	virtual void FocusContent() {}
	/** QA: drawn cells (pack grid, strip, boxes) as elements, and the app's state object. */
	virtual void AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const {}
	virtual void AppendStateQa(const TSharedRef<FJsonObject>& Out) const {}
	/** A QA command addressed to the app ("ui.anchor.<verb>"); false = not this app's. */
	virtual bool HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError) { return false; }
	/** The pack page the Inventory key reopens (Equipment keeps its sub-page). */
	virtual void SetSubPage(int32 Page) {}

	/** Item picture (/Game/Ashfall/UI/Items/T_<icon class>), cached; null when the item has none. */
	static UTexture2D* ItemPicture(const FString& IconClass);
	static UTexture2D* ItemPicture(const FAshfallItemSpec* Spec);
	/** Equipment slot placeholder silhouette (/Game/Ashfall/UI/SlotIcons/T_Slot_<glyph>), cached; null falls back to vector glyph. */
	static UTexture2D* SlotPicture(const FString& GlyphName);
	/** A slot's short player-facing name (Unity body-map boxes: HEAD, PACK, BELT, SLING ...). */
	static FString SlotLabel(const struct FAshfallCharacterCatalog& Data, const FString& SlotId);

protected:
	FAshfallSessionCore* Core() const;
	static FHint Hint(std::initializer_list<const TCHAR*> Keys, const TCHAR* Label);
	void Say(const FString& Text, bool bRefused = false) const { if (Notice) Notice(Text, bRefused); }

	/** A section frame (concept 1: bg-panel, cut corners, dim outline). */
	static void Section(AshfallDraw::FCtx& C, FVector2f Pos, FVector2f Size, const FString& Title = FString(), bool bFocused = false);
	/** A small meter (track + fill), amber at or past Warn (fraction; < 0 = never). */
	static void Meter(AshfallDraw::FCtx& C, FVector2f Pos, FVector2f Size, float Fraction, float Warn = -1.f);
	/** A slot or item box with its picture or glyph, count and marks. */
	static void ItemBox(AshfallDraw::FCtx& C, const FBox2f& R, const FAshfallItemSpec* Spec, const FString& EmptyGlyph, int32 Count, bool bSelected,
		bool bFocused, bool bHovered, bool bDropOk, bool bDropRefused, bool bLocked = false, const FString& KeyCap = FString());

	/** A small station chip button ("Equip", "Lock", "+"). */
	class UAshfallButton* Chip(const FString& Label, TFunction<void()> OnClick, const FString& QaName, float MinWidth = 0.f);
	class UCanvasPanelSlot* Place(class UCanvasPanel* Canvas, UWidget* Widget, FVector2D Pos, FVector2D Size = FVector2D::ZeroVector);

	virtual void NativeTick(const FGeometry& G, float Dt) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override { return FReply::Unhandled(); }
	virtual FReply NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override { return FReply::Unhandled(); }
};
