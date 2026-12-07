// Diegetic Ward Courtyard Job Terminal screen (replaces legacy inert mission booths):
// left column lists posted scavenger contracts sorted by turn-in readiness, active status, and hardness level;
// right column shows hardness badge, resident brief, live kill/item progress, credit & rare-part rewards,
// and Accept / Turn In / Track / Abandon actions.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallJobBoard.h"
#include "UI/Stations/AshfallStationWidget.h"
#include "AshfallJobTerminalWidget.generated.h"

class UScrollBox;
class UTextBlock;
class UVerticalBox;

UCLASS()
class ASHFALL_API UAshfallJobTerminalWidget : public UAshfallStationWidget
{
	GENERATED_BODY()

public:
	void SetTerminalContext(const FString& InTerminalId, const FString& InTerminalLabel);
	virtual void Opened() override;
	virtual void CloseStation() override;
	virtual void AppendQaState(const TSharedRef<class FJsonObject>& Out) const override;

	void SelectFilter(int32 FilterIndex);
	void SelectJob(const FString& JobId);
	bool AcceptSelected();
	bool TurnInSelected();
	bool TrackSelected();
	bool AbandonSelected();

	TFunction<void()> OnClose;

protected:
	virtual void Build(class UCanvasPanel* Root) override;
	virtual void Rebuild() override;
	virtual UAshfallButton* DefaultFocus() const override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

private:
	TArray<const FAshfallJobDefinition*> FilteredJobs() const;
	void RebuildList(const TArray<const FAshfallJobDefinition*>& VisibleJobs);
	void RebuildDetail(const FAshfallJobDefinition* Def);
	static FLinearColor ColorForHardness(EAshfallJobHardness Hardness);

	FString TerminalId = TEXT("job_terminal_01");
	FString TerminalLabel = TEXT("Job Terminal 01");
	int32 SelectedFilter = 0;
	FString SelectedJobId;
	FString LastRebuildSignature;

	UPROPERTY(Transient) TObjectPtr<UTextBlock> TitleText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SubtitleText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> StatusText;
	UPROPERTY(Transient) TObjectPtr<UScrollBox> JobList;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> DetailBox;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> CloseButton;
	UPROPERTY(Transient) TArray<TObjectPtr<UAshfallButton>> FilterButtons;
	UPROPERTY(Transient) TArray<TObjectPtr<UAshfallButton>> RowButtons;
	UPROPERTY(Transient) TArray<FString> VisibleJobIds;
};
