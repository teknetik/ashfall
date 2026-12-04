// Shared base of the station screens (Unity TradeStationKit, Station.uss, boards/trade + boards/benches): the frames
// and soft backings, item tiles, the field pack readout, the notice line, the world bracket, Esc to close through the
// session, focus kept while up. Each station builds its own tree on this kit (no Widget Blueprints).
#pragma once

#include "CoreMinimal.h"
#include "UI/AshfallWidgetBase.h"
#include "UI/Stations/AshfallStationModels.h"
#include "AshfallStationWidget.generated.h"

class UTextBlock;
class UTexture2D;

UCLASS(Abstract)
class ASHFALL_API UAshfallStationWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	/** The screen became visible (its modal opened). */
	virtual void Opened() { bRefreshPending = true; bFocusPending = true; }
	/** Rebuild from the models on the next tick. */
	void Refresh() { bRefreshPending = true; }
	/** A notice line (amber when it reads as a refusal). */
	virtual void ShowNotice(const FString& Text, TOptional<bool> bRefused = TOptional<bool>());
	/** Esc / the close hint: closes through the session (stations override when Esc steps back first). */
	virtual void CloseStation();
	/** QA: the station's state for uiSnapshot.stations.<name>. */
	virtual void AppendQaState(const TSharedRef<class FJsonObject>& Out) const {}

	// ---- shared painting (static: the bench HUD and overlays use them too)
	/** Field pack readout on one line (FIELD PACK  n / m SLOTS  [pack] p / s kg [meter]  [carry] c / k kg OVER). */
	static void PaintPackReadout(AshfallDraw::FCtx& C, FVector2f Pos, float Width, const AshfallStations::FPackReadout& R, bool bTitle, bool bOverScene);
	/** An item tile: picture, count, selected / focused looks, lock mark. */
	static void PaintTile(AshfallDraw::FCtx& C, FVector2f S, UTexture2D* Picture, const FString& FallbackIcon, int32 Count, bool bSelected, float Focus, bool bHovered, bool bLocked, bool bEmpty = false);
	/** Lattice overlay section rule (64 px 2 px cyan bar + 1 px cyan-dim line). */
	static void PaintRule(AshfallDraw::FCtx& C, FVector2f Pos, float Width);
	/** A meter: track cyan-faint, fill cyan (amber when warn), optional tick at the end of the fill. */
	static void PaintMeter(AshfallDraw::FCtx& C, FVector2f Pos, FVector2f Size, float Value, const FLinearColor& Fill, bool bTick = true);
	/** Soft dark feathered backing (RULES 7: no hard edge). */
	static void PaintSoftBacking(AshfallDraw::FCtx& C, FVector2f Pos, FVector2f Size, float Opacity);
	/** Bracket on a screen rectangle with an elbow leader to a point (Unity WorldBracketAnchor). */
	static void PaintWorldBracket(AshfallDraw::FCtx& C, FVector2f Min, FVector2f Max, FVector2f LeaderEnd);
	static FString IconFor(const FAshfallItemSpec* Spec);

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;
	/** Build the tree once (canvas root is ready). */
	virtual void Build(class UCanvasPanel* Root) {}
	/** Re-read the models. */
	virtual void Rebuild() {}
	/** The control focused when the screen opens. */
	virtual UAshfallButton* DefaultFocus() const { return nullptr; }

	/**
	 * A station action button (Unity TradeStationKit.StationButton, RULES 2.2 / 3): cut frame, optional key cap and
	 * leading icon, primary fill; disabled = 0.45 with the lock icon and no key cap. The label is read each paint.
	 */
	UAshfallButton* MakeStationAction(TFunction<FString()> Label, const FString& KeyCap, const FString& LeadIcon, bool bPrimary, TFunction<void()> OnClick, FVector2D MinSize = FVector2D(0.0, 38.0));
	/** A choice row with a leading icon (rest choices, grid nodes are their own). */
	UAshfallButton* MakeChoiceRow(const FString& Label, const FString& LeadIcon, TFunction<void()> OnClick, FVector2D MinSize);
	/** A row of key hints followed by the [Esc] Close control (the way out is the last hint, RULES 1.1). */
	UWidget* MakeHintsWithClose(const TArray<TPair<FString, FString>>& Hints, bool bOverScene, const FString& CloseWord = TEXT("Close"), const FString& CloseQa = TEXT("station-close"));
	/** A notice row (icon + text) bound to NoticeText / bNoticeRefused. */
	UWidget* MakeNoticeRow(float WrapAt, bool bOverScene);
	UPROPERTY(Transient) TObjectPtr<UTextBlock> NoticeText;
	bool bNoticeRefused = false;
	bool bRefreshPending = false;
	bool bFocusPending = false;
	UPROPERTY(Transient) TObjectPtr<class UCanvasPanel> RootCanvas;
};
