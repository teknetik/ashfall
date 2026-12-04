// Two system overlays that are not stations:
//   UAshfallKnockdownWidget - the knock-down card (Unity BurnHud #oc-death.kd-card, boards/system SPEC 7): LOST IN THE
//     BERMS in red over a red-dim plate at the right of the HUD, what was lost (n × name, "and N more"), what is kept,
//     how to recover, a meter running down the 14 seconds it stays. Display only.
//   UAshfallPhotoWidget - the photo mode overlay (Unity PhotoMode panel, System.uss #photo-mode): PHOTO MODE / GAME
//     PAUSED, one row per control (field of view, roll, depth of field, focus, aperture, exposure, time of day,
//     colonist, interface, capture, exit) on AshfallStations::FAshfallPhotoControls, the status line and the hints.
//     The fly camera is not ported: the overlay applies what the port has (time of day, interface) and hands the rest
//     to a camera hook (port/NOTES-stations.md).
#pragma once

#include "CoreMinimal.h"
#include "UI/AshfallWidgetBase.h"
#include "UI/Stations/AshfallStationModels.h"
#include "AshfallOverlayWidgets.generated.h"

UCLASS()
class ASHFALL_API UAshfallKnockdownWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	/** Shows the card for KnockdownSeconds. */
	void Show(const AshfallStations::FKnockdown& Down);
	bool IsShowing() const;
	void AppendQaState(const TSharedRef<class FJsonObject>& Out) const;

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	void Paint(AshfallDraw::FCtx& C, FVector2f S) const;
	AshfallStations::FKnockdownCard Card;
	double ShownAt = -1000.0;
	float Alpha = 0.f;
};

UCLASS()
class ASHFALL_API UAshfallPhotoWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	AshfallStations::FAshfallPhotoControls Controls;
	FString Status;
	/** Closes photo mode (set by the stations manager). */
	TFunction<void()> OnExit;
	/** The camera side (fly camera, lens, depth of field, exposure, the colonist's visibility, capture) when it exists. */
	static TFunction<void(const UObject*, const AshfallStations::FAshfallPhotoControls&)> ApplyCamera;
	static TFunction<bool(const UObject*, FString& /*OutPath*/)> Capture;
	void Opened();
	void Activate(AshfallStations::EPhotoRow Row);
	void Adjust(int32 Direction, bool bCoarse);
	bool IsPanelHidden() const { return bPanelHidden; }
	void AppendQaState(const TSharedRef<class FJsonObject>& Out) const;

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

private:
	void Paint(AshfallDraw::FCtx& C, FVector2f S) const;
	void Applied();
	bool bPanelHidden = false;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> FocusSink;
};
