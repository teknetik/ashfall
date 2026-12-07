// Anchor Journal (Unity Journal/JournalPanel.cs on the Anchor): MISSIONS (active then completed missions on the left,
// the selected one's giver, area, briefing, objectives with the current step, the instruction now and the reward on the
// right; T or the TRACK chip tracks it, the HUD follows) and WARD NOTES (the session log, newest first). Reads
// FAshfallQuestJournal and the session log only; tracking goes through FAshfallQuestJournal::Track.
#pragma once

#include "CoreMinimal.h"
#include "UI/Anchor/AshfallAnchorApp.h"
#include "AshfallAnchorJournalApp.generated.h"

class UAshfallAnchorCells;
class UTextBlock;
struct FAshfallCell;
struct FAshfallCellState;

UCLASS()
class ASHFALL_API UAshfallAnchorJournalApp : public UAshfallAnchorApp
{
	GENERATED_BODY()

public:
	virtual void Refresh() override;
	virtual void TickApp(float Dt) override;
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
	void Track(const FString& MissionId);
	void ShowTab(int32 InTab);
	void UpdateDetail();

	UPROPERTY(Transient) TObjectPtr<UAshfallAnchorCells> Cells;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Briefing;
	UPROPERTY(Transient) TObjectPtr<class UScrollBox> NotesScroll;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> Notes;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> TrackButton;
	UPROPERTY(Transient) TArray<TObjectPtr<class UAshfallButton>> Tabs;
	int32 Tab = 0;
	FString Selected;
	FString Signature;
	int32 LogRevision = -1;
	double NextCheck = 0.0;
	float BriefingHeight = 0.f;
};
