// The Anchor's character stats page (Unity CharacterLoadoutPanel Stats tab, anchor/APPS.md section 10):
//   Stats - level, experience, unspent points, attributes, skills by category and derived values with the selected
//           row's breakdown; points are spent with + (Enter or the RAISE chip).
// Equipment and Implants live inside the unified UAshfallAnchorInventoryApp workspace.
#pragma once

#include "CoreMinimal.h"
#include "UI/Anchor/AshfallAnchorApp.h"
#include "AshfallAnchorCharacterApps.generated.h"

class UAshfallAnchorCells;
struct FAshfallCell;
struct FAshfallCellState;

UCLASS()
class ASHFALL_API UAshfallAnchorStatsApp : public UAshfallAnchorApp
{
	GENERATED_BODY()

public:
	virtual void Refresh() override;
	virtual void FocusContent() override;
	virtual void AppendHints(TArray<FAshfallAnchorHint>& Out) const override;
	virtual void AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const override;
	virtual void AppendStateQa(const TSharedRef<FJsonObject>& Out) const override;
	virtual bool HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError) override;

protected:
	virtual void NativeOnInitialized() override;

private:
	void Paint(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintRow(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& R) const;
	bool Raise(const FString& CellId);

	UPROPERTY(Transient) TObjectPtr<UAshfallAnchorCells> Cells;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> RaiseButton;
	FString SelectedCell;
	int32 Raised = 0;
};
