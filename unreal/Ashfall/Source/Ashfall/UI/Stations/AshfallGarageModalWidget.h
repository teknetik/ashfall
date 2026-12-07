// Diegetic Bay 1 Modular Mule Assembly & Diagnostics overlay (follows the Station Page pattern of UAshfallGridWidget):
// left column lists all 11 modular slots; right column shows live vehicle roadworthiness & performance stats, physical
// bay toggles (hood, cassette slide, Pip mount), and carried compatible components to fit or remove in real time.
#pragma once

#include "CoreMinimal.h"
#include "UI/Stations/AshfallStationWidget.h"
#include "Vehicles/AshfallVehicleRules.h"
#include "AshfallGarageModalWidget.generated.h"

class AAshfallVehicle;
class UScrollBox;
class UTextBlock;
class UVerticalBox;

UCLASS()
class ASHFALL_API UAshfallGarageModalWidget : public UAshfallStationWidget
{
	GENERATED_BODY()

public:
	void SetTargetVehicle(AAshfallVehicle* InVehicle, EAshfallMuleSlot InitialSlot = EAshfallMuleSlot::WheelFL);
	virtual void Opened() override;
	virtual void CloseStation() override;
	virtual void AppendQaState(const TSharedRef<class FJsonObject>& Out) const override;

	void SelectSlot(EAshfallMuleSlot Slot);
	bool FitItem(FName ItemId);
	bool RemoveCurrent();
	bool ToggleHood();
	bool ToggleCassette();
	bool TogglePipMount();

	TFunction<void()> OnClose;

protected:
	virtual void Build(class UCanvasPanel* Root) override;
	virtual void Rebuild() override;
	virtual UAshfallButton* DefaultFocus() const override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

private:
	void RebuildSlotList();
	void RebuildDetail();

	TWeakObjectPtr<AAshfallVehicle> TargetVehicle;
	EAshfallMuleSlot SelectedSlot = EAshfallMuleSlot::WheelFL;
	FString LastRebuildSignature;

	UPROPERTY(Transient) TObjectPtr<UTextBlock> TitleText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SubtitleText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> StatusText;
	UPROPERTY(Transient) TObjectPtr<UScrollBox> SlotList;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> DetailBox;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> StatsBox;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> HoodButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> CassetteButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> PipButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> RemoveButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> CloseButton;
	UPROPERTY(Transient) TArray<TObjectPtr<UAshfallButton>> SlotButtons;
};
