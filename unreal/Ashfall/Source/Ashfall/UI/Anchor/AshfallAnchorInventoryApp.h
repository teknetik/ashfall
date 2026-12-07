// Unified Anchor Inventory, Equipment, and Implants screen:
//   - Left pane: Stage with EQUIPMENT (live 3D rotatable blue-hologram MetaHuman with 11 worn-kit slots, no weapons)
//     and IMPLANTS (hue-blue anatomical X-ray bio-scan with neural conduits, Core Lattice bus, and 9 implant slots)
//     tabs, plus the 10-slot Hotbar strip underneath.
//   - Middle pane: Large scrollable Backpack grid/list with slot & weight telemetry, 5 filter chips, search, and sort.
//   - Right pane: Spacious Item Statistics & Slot Inspector showing modifiers, live comparisons, requirements, weapon
//     combat stats & clickable mod slots, armour/implant augmentation sockets, consumable effects, description, and actions.
#pragma once

#include "CoreMinimal.h"
#include "UI/Anchor/AshfallAnchorApp.h"
#include "AshfallAnchorInventoryApp.generated.h"

class AAshfallAnchorPreviewActor;
class UAshfallAnchorCells;
class UHorizontalBox;
class UTextBlock;
class UTexture2D;

enum class EAshfallInventoryStageTab : uint8
{
	Equipment,
	Implants,
};

UCLASS()
class ASHFALL_API UAshfallAnchorInventoryApp : public UAshfallAnchorApp
{
	GENERATED_BODY()

public:
	void SetStageTab(EAshfallInventoryStageTab InTab);

	virtual void Refresh() override;
	virtual void TickApp(float Dt) override;
	virtual void OnAppHidden() override;
	virtual void AppendHints(TArray<FAshfallAnchorHint>& Out) const override;
	virtual void FocusContent() override;
	virtual void AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const override;
	virtual void AppendStateQa(const TSharedRef<FJsonObject>& Out) const override;
	virtual bool HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError) override;

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeDestruct() override;

private:
	void Rebuild();
	AAshfallAnchorPreviewActor* EnsurePreview() const;
	UTexture2D* XrayTexture() const;
	void Paint(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintStage(AshfallDraw::FCtx& C) const;
	void PaintBackpackHeader(AshfallDraw::FCtx& C) const;
	void PaintInspector(AshfallDraw::FCtx& C) const;
	void PaintCell(AshfallDraw::FCtx& C, const struct FAshfallCell& Cell, const struct FAshfallCellState& S, const FBox2f& R) const;
	void Select(const FString& CellId);
	void UpdateCard();
	bool Drop(const FString& From, const FString& To);
	bool CanDrop(const FString& From, const FString& To) const;
	bool Wear(FName ItemId, const FString& PreferSlot = FString(), int32 PreferSocket = -1, const FString& PreferModSlot = FString());
	bool KeyOnCell(const FString& CellId, const FKeyEvent& K);
	UFUNCTION() void HandleSearchChanged(const FText& Text);
	FName ItemOf(const FString& CellId) const;
	int32 StripSlotOf(const FString& CellId) const;
	FString StageSlotOf(const FString& CellId) const;
	int32 SocketIndexOf(const FString& CellId) const;
	FString ModSlotOf(const FString& CellId) const;
	FString EquipSlotFor(FName ItemId) const;
	bool IsImplantSlot(const FString& SlotId) const;
	void RefreshCompatibleSet();
	static void SizeActionChip(class UAshfallButton* Button, const FString& Label);

	UPROPERTY(Transient) TObjectPtr<UAshfallAnchorCells> Cells;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Description;
	UPROPERTY(Transient) TObjectPtr<UHorizontalBox> Actions;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> EquipTabButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> ImplantsTabButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> RotateLeftButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> RotateResetButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> RotateRightButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> EquipButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> UnequipButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> UseButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> LockButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> DropButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> SortButton;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> ViewButton;
	UPROPERTY(Transient) TObjectPtr<class UEditableText> SearchBox;
	UPROPERTY(Transient) TArray<TObjectPtr<class UAshfallButton>> FilterButtons;

	EAshfallInventoryStageTab StageTab = EAshfallInventoryStageTab::Equipment;
	FString Filter = TEXT("all");
	FString SearchQuery;
	bool bListView = false;
	AshfallAnchorRules::ESort Sort = AshfallAnchorRules::ESort::Catalog;
	FString SelectedCell;
	FString ActiveSlot;
	int32 ActiveSocket = -1;
	FString ActiveModSlot;
	TArray<FName> GridItems;
	TSet<FName> CompatibleItems;
	int32 Capacity = 0;
	FString Signature;
	FBox2f Stage, StripArea, GridArea, CardArea, FigureBox;
	TArray<FAshfallBodyBox> WornBoxes;
	mutable TWeakObjectPtr<AAshfallAnchorPreviewActor> PreviewStudio;
	int32 LastDisplayedYawDeg = INDEX_NONE;
	int32 Equips = 0;
	int32 Drops = 0, RefusedDrops = 0;
	double NextCheck = 0.0;
};
