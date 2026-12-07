// Shared base for the interface's screens. Every screen builds its tree in code in NativeOnInitialized (no Widget
// Blueprints) from the kit: UTextBlocks in the Ashfall faces, UAshfallPaint for drawn parts, UAshfallButton for
// controls whose look follows RULES.md section 2 for where they are.
#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "UI/AshfallInterfaceAudio.h"
#include "UI/AshfallKitWidgets.h"
#include "UI/AshfallStyle.h"
#include "AshfallWidgetBase.generated.h"

class UTextBlock;
class UAshfallSessionSubsystem;
class UCanvasPanel;
class UCanvasPanelSlot;

/** Where a control lives decides its focus look (RULES.md 2.1 / 2.2). */
enum class EAshfallLook : uint8
{
	SystemCommand,   // start menu and pause commands: bar 3 x 20 left of the lettering, grey -> white
	SystemButton,    // Settings buttons: CutFrame 6/0/6/0, bar inside
	SystemTab,       // Settings tabs: bar, white when active with a 2 px cyan underline
	SystemRow,       // a key hint control on a System screen ([Esc] Back): bar 3 x 14 left of the cap
	StationRow,      // conversation replies, counter rows: bar 2.5 x 20, brackets, raised band
	StationButton,   // counter action: CutFrame outline, brackets on focus
	StationChip,     // tabs, filter chips, the close hint: brackets carry focus
	Hint,            // a key hint that is a control (Esc Close / Back / Resume)
};

UCLASS(Abstract)
class ASHFALL_API UAshfallWidgetBase : public UUserWidget
{
	GENERATED_BODY()

public:
	UAshfallSessionSubsystem* GetSession() const;

	/**
	 * QA layout (uiSnapshot): every widget named with NameForQa, as {name, kind, text, visible, enabled, focused,
	 * bounds [x, y, w, h]} in viewport pixels (Unity NativeQa ui-layout.json elements). Read-only.
	 */
	void AppendQaElements(TArray<TSharedPtr<class FJsonValue>>& OutElements) const;
	/** QA: the QA name of the focused control on this screen, or empty. */
	FString FocusedQaName() const;

	/** CommonInput + live Slate tracker: true when the active input device is a gamepad. */
	static bool IsGamepadActive(const UObject* WorldContext = nullptr);
	/** True when a gamepad (DualSense/Xbox/uhid) is currently connected on Linux. */
	static bool IsGamepadConnected();
	/** Registers the Slate input tracker eagerly so controller input is seen on the first screen. */
	static void EnsureGamepadTracker();
	/** True when a PlayStation (DualSense/DualShock, vendor 054c) gamepad is connected on Linux. */
	static bool IsPlayStationGamepad();
	/** True when a Sony DualSense / DualSense Edge controller is currently connected on Linux. */
	static bool IsDualSenseConnected();
	/** Translates KBM key cap labels into Xbox or PlayStation DualSense glyphs when bGamepad is true. */
	static FString DisplayKeyCap(const FString& KbmCap, bool bGamepad);
	/** Deterministic override for automated UI tests. */
	static TOptional<bool> TestGamepadOverride;
	/** Deterministic override for PlayStation glyph tests. */
	static TOptional<bool> TestPlayStationOverride;
	/** Deterministic override for DualSense controller detection tests. */
	static TOptional<bool> TestDualSenseOverride;

protected:
	void NameForQa(UWidget* Widget, const FString& Name);
	void ForgetQaNames(const FString& Prefix);

	UTextBlock* MakeText(const FString& Text, const FSlateFontInfo& Font, const FLinearColor& Color, bool bWrap = false);
	UTextBlock* MakeLabel(const FString& Text, const AshfallTokens::Type::FStep& Step, const FLinearColor& Color, bool bHalo = true);
	UAshfallPaint* MakePaint(FVector2D Size, FAshfallPaintFn Fn);
	UAshfallPaint* MakeIcon(const FString& Icon, float Size, const FLinearColor& Color, bool bHalo = false);
	/** A text control: the label is drawn by the look so its colour follows the state. */
	UAshfallButton* MakeTextButton(const FString& Label, const FSlateFontInfo& Font, EAshfallLook Look, TFunction<void()> OnClick,
		FVector2D MinSize = FVector2D::ZeroVector, const FString& Icon = FString(), const FString& KeyCap = FString());
	/** A row of key hints ("Tab", "Select"), RULES 1.1: cap, 8, word, 24 to the next cap. */
	UAshfallPaint* MakeHints(const TArray<TPair<FString, FString>>& Hints, bool bOverScene, float GlyphPx = 10.f, float WordPx = 11.f, float CapHeight = 18.f);
	/** Pixel width a hint row will need. */
	static float HintsWidth(const TArray<TPair<FString, FString>>& Hints, float GlyphPx, float WordPx, float CapHeight);
	static void PaintHints(AshfallDraw::FCtx& C, FVector2f Pos, const TArray<TPair<FString, FString>>& Hints, bool bOverScene, float GlyphPx, float WordPx, float CapHeight);
	/** Renders a framed diegetic holographic comms portrait (Dr. Lee live link / cinematics). */
	static void PaintHoloPortrait(AshfallDraw::FCtx& C, FVector2f Size, class UTexture2D* Portrait, const FString& Tag, float PhaseSeconds, float VoiceActivity);

	/** The look painters (shared by every screen). */
	static FAshfallButtonLookFn LookFor(EAshfallLook Look, const FString& Label, const FSlateFontInfo& Font, const FString& Icon, const FString& KeyCap, TFunction<bool()> IsSelected = nullptr);

	UCanvasPanelSlot* AddToCanvas(UCanvasPanel* Canvas, UWidget* Widget, const FAnchors& Anchors, const FVector2D& Alignment, const FVector2D& Position, bool bAutoSize = true, const FVector2D& Size = FVector2D::ZeroVector);

	/** Plays an interface cue in this widget's world. */
	void Cue(EAshfallCue InCue) const;

	/** The focus every screen keeps (RULES 2: focus is never lost while a screen is up). */
	TWeakObjectPtr<UAshfallButton> LastFocused;
	void RememberFocus(UAshfallButton* Button) { LastFocused = Button; }
	/** Gives keyboard focus back to the last focused control (or Fallback) when nothing inside this screen has it. */
	void KeepFocus(UAshfallButton* Fallback);

	/** Drawn backings in an overlay fill the overlay both ways (UOverlaySlot defaults to top-left). Called on construct
	 *  and after a screen rebuilds part of its tree. */
	void FillOverlayPaints();
	virtual void NativeOnInitialized() override { Super::NativeOnInitialized(); EnsureGamepadTracker(); }
	virtual void NativeConstruct() override { Super::NativeConstruct(); EnsureGamepadTracker(); FillOverlayPaints(); }

	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

private:
	TArray<TPair<FString, TWeakObjectPtr<UWidget>>> QaNames;
};
