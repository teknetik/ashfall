// Home locker (Unity StashPanel, boards/trade locker-*): two grids over a soft backing, FIELD PACK on the left with its
// slot / weight readout and HOME LOCKER on the right (n / 60 STACKS, items), the item card between them, the selection
// line, Store 1, Store stack, Take 1, Take stack, Store all, Store all salvage, the key hints and the way out. A click
// selects; Shift-click or a double click moves the stack across, Ctrl-click or Enter moves one; L locks. Every move goes
// through the session (UAshfallSessionSubsystem::MoveStash: pack limits, the locker's 60-stack rule).
#pragma once

#include "CoreMinimal.h"
#include "UI/Stations/AshfallStationWidget.h"
#include "AshfallLockerWidget.generated.h"

class UTextBlock;
class UVerticalBox;
class UWrapBox;

UCLASS()
class ASHFALL_API UAshfallLockerWidget : public UAshfallStationWidget
{
	GENERATED_BODY()

public:
	virtual void Opened() override;
	virtual void AppendQaState(const TSharedRef<class FJsonObject>& Out) const override;
	/** Moves the selection across: one or the whole stack. */
	void Move(bool bAll, bool bStore);
	int32 StoreAll(bool bSalvageOnly);

protected:
	virtual void Build(class UCanvasPanel* Root) override;
	virtual void Rebuild() override;
	virtual UAshfallButton* DefaultFocus() const override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

private:
	void FillGrid(UWrapBox* Grid, const TArray<TPair<FName, int32>>& Stacks, bool bLocker, int32 MinCells);
	void RebuildCard();
	void Select(FName Id, bool bLocker);

	FName Selected;
	bool bSelectedInLocker = false;
	FString Signature;
	double LastClick = 0.0;
	FString LastClickKey;
	FString StoreStackLabel = TEXT("Store stack");
	FString TakeStackLabel = TEXT("Take stack");

	UPROPERTY(Transient) TObjectPtr<UWrapBox> PackGrid;
	UPROPERTY(Transient) TObjectPtr<UWrapBox> LockerGrid;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> Card;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> LockerCounts;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SelectionText;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> StoreOne;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> StoreStack;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> TakeOne;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> TakeStack;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> StoreAllButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> StoreSalvageButton;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<UAshfallButton>> Cells;
};
