// Fabricator (Unity FabricatorPanel, boards/benches r1-r11): a station frame with the bench sign, the schematics list
// grouped by kind (sealed ones locked, ready ones marked, hands-on ones By hand), the selected schematic's actions
// (Fabricate, Build by hand, Pin), the timed craft's progress with Cancel, its reason when it cannot start, the parts
// it takes (from the pack first, then the home locker), the craft time and output. Crafts run through the session's
// craft timer (FAshfallCraftTimer: nothing is used until it completes; leaving, Cancel or Esc stop it), which this
// screen drives while the Fabricator modal is up (the session does not drive it yet: port/NOTES-stations.md).
#pragma once

#include "CoreMinimal.h"
#include "UI/Stations/AshfallStationWidget.h"
#include "AshfallFabricatorWidget.generated.h"

class UScrollBox;
class UTextBlock;
class UVerticalBox;

UENUM()
enum class EAshfallFabFilter : uint8
{
	All,
	Components,
	WeaponsMods,
	Implants,
	ArmourGear
};

UCLASS()
class ASHFALL_API UAshfallFabricatorWidget : public UAshfallStationWidget
{
	GENERATED_BODY()

public:
	FString StationId = TEXT("station_field_fabricator");
	FString StationTitle = TEXT("Salvage workbench");
	FString StationSubtitle = TEXT("Brann's Salvage · Fabricate parts and fit pistol mods");
	virtual void Opened() override;
	virtual void CloseStation() override;
	virtual void AppendQaState(const TSharedRef<class FJsonObject>& Out) const override;
	void SelectRecipe(const FString& RecipeId);
	void SetFilter(EAshfallFabFilter Next);
	bool Fabricate();
	bool CancelCraft();
	bool TogglePin();
	bool FitMod();
	/** The modal closed: a running craft stops (leaving the bench). */
	void LeftBench();

protected:
	virtual void Build(class UCanvasPanel* Root) override;
	virtual void Rebuild() override;
	virtual UAshfallButton* DefaultFocus() const override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

private:
	void RebuildList();
	void RebuildDetail();
	static bool MatchesFilter(EAshfallFabFilter Filter, uint8 GroupVal);
	FString Status(const struct FAshfallCraftRecipe& Recipe, FString& OutIcon, FLinearColor& OutTone) const;

	FString Selected;
	FString ListSignature;
	EAshfallFabFilter ActiveFilter = EAshfallFabFilter::All;
	bool bWasWorking = false;
	FDelegateHandle FinishedHandle;
	UPROPERTY(Transient) TObjectPtr<class UHorizontalBox> FilterBar;
	UPROPERTY(Transient) TMap<EAshfallFabFilter, TObjectPtr<UAshfallButton>> FilterButtons;
	UPROPERTY(Transient) TObjectPtr<UScrollBox> List;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> Detail;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> Facts;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> TitleText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SubtitleText;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> FabricateButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> ByHandButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> PinButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> FitButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> CancelButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> CloseButton;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<UAshfallButton>> Rows;
};
