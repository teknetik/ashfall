// Anchor Inventory (Unity PackPanel Items page, anchor/APPS.md sections 3 and 11): the worn-kit figure with ten boxes and
// their leaders, the hotbar strip under it (two rows of five), the backpack (header with slots, kinds and pack weight,
// filter chips and order, a five-column grid to the pack's real capacity) and the item card (kind, tag, actions,
// picture, facts, description). Drag a pack item onto the strip (assign 3-0; a weapon onto 1 or 2 equips it), a strip
// cell onto another (move or swap) or off the strip (clear), or onto a worn box (wear it). Digits with an item focused
// assign it; with a strip cell focused move it. L locks. Double-click wears.
#pragma once

#include "CoreMinimal.h"
#include "UI/Anchor/AshfallAnchorApp.h"
#include "AshfallAnchorInventoryApp.generated.h"

class UAshfallAnchorCells;
class UTextBlock;
class UHorizontalBox;

UCLASS()
class ASHFALL_API UAshfallAnchorInventoryApp : public UAshfallAnchorApp
{
	GENERATED_BODY()

public:
	virtual void Refresh() override;
	virtual void TickApp(float Dt) override;
	virtual void AppendHints(TArray<FAshfallAnchorHint>& Out) const override;
	virtual void FocusContent() override;
	virtual void AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const override;
	virtual void AppendStateQa(const TSharedRef<FJsonObject>& Out) const override;
	virtual bool HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError) override;

protected:
	virtual void NativeOnInitialized() override;

private:
	void Rebuild();
	void Paint(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintCell(AshfallDraw::FCtx& C, const struct FAshfallCell& Cell, const struct FAshfallCellState& S, const FBox2f& R) const;
	void Select(const FString& CellId);
	void UpdateCard();
	bool Drop(const FString& From, const FString& To);
	bool CanDrop(const FString& From, const FString& To) const;
	bool Wear(FName ItemId, const FString& PreferSlot = FString());
	bool KeyOnCell(const FString& CellId, const FKeyEvent& K);
	FName ItemOf(const FString& CellId) const;
	int32 StripSlotOf(const FString& CellId) const;
	FString WornSlotOf(const FString& CellId) const;
	FString EquipSlotFor(FName ItemId) const;

	UPROPERTY(Transient) TObjectPtr<UAshfallAnchorCells> Cells;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Description;
	UPROPERTY(Transient) TObjectPtr<UHorizontalBox> Actions;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> EquipButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> UnequipButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> UseButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> LockButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> DropButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> SortButton;
	UPROPERTY(Transient) TArray<TObjectPtr<class UAshfallButton>> FilterButtons;

	FString Filter = TEXT("all");
	AshfallAnchorRules::ESort Sort = AshfallAnchorRules::ESort::Catalog;
	FString SelectedCell;
	TArray<FName> GridItems;
	int32 Capacity = 0;
	FString Signature;
	FBox2f Stage, StripArea, GridArea, CardArea, FigureBox;
	TArray<FAshfallBodyBox> WornBoxes;
	int32 Drops = 0, RefusedDrops = 0;
	double NextCheck = 0.0;
};
