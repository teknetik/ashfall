// Loot window (Unity LootPanel, boards/trade loot-*): a compact Lattice overlay column at the right over a soft
// backing, the cache's heading and counts, smaller tiles per stack (rarest first), the item card of the focused or
// clicked stack, the field pack readout, the selection line, Take all (R), Transfer (T), Take 1, Pack (I), the key
// hints and the way out. Click inspects an item without transferring it; T transfers the selected stack (Ctrl+T
// takes one); an emptied cache closes the window. The takes go through AshfallStations::FAshfallLootWindow (the
// world's cache hooks when combat sets them).
#pragma once

#include "CoreMinimal.h"
#include "UI/Stations/AshfallStationWidget.h"
#include "AshfallLootWidget.generated.h"

class UTextBlock;
class UVerticalBox;
class UWrapBox;

UCLASS()
class ASHFALL_API UAshfallLootWidget : public UAshfallStationWidget
{
	GENERATED_BODY()

public:
	/** The cache to show (the screen keeps no ownership of its contents). */
	void SetSource(const AshfallStations::FAshfallLootWindow& InWindow, TSharedPtr<FAshfallSalvageContents> InOwned = nullptr, TWeakObjectPtr<AActor> InAnchor = nullptr);
	virtual void Opened() override;
	virtual void AppendQaState(const TSharedRef<class FJsonObject>& Out) const override;
	int32 TakeAll();
	int32 Take(FName Id, int32 Count);
	const AshfallStations::FAshfallLootWindow& Window() const { return LootWindow; }

protected:
	virtual void Build(class UCanvasPanel* Root) override;
	virtual void Rebuild() override;
	virtual UAshfallButton* DefaultFocus() const override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	void RebuildCard();
	void Finish(const AshfallStations::FAshfallLootWindow::FResult& R);

	AshfallStations::FAshfallLootWindow LootWindow;
	TSharedPtr<FAshfallSalvageContents> Owned;
	TWeakObjectPtr<AActor> Anchor;
	FName Selected;
	FName Hovered;
	FString Signature;

	UPROPERTY(Transient) TObjectPtr<UTextBlock> HeadingText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> CountsText;
	UPROPERTY(Transient) TObjectPtr<UWrapBox> Tiles;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> Card;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SelectionText;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> TakeAllButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> TakeOneButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> TakeStackButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> InventoryButton;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAshfallButton>> TileButtons;
	FString TakeStackLabel = TEXT("Take stack");
};
