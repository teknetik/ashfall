// The bench HUD (Unity AssemblyHud + BenchUiKit, boards/benches a1-a9), drawn over the benches agent's bench
// (UAshfallBenchSubsystem::OpenBench, Modal Assembly): the stage line, the action line (what to do next), the steps of
// the stage with their state and faults, the verb card (MOUSE / KEYS for the next action, the tool it wants), Brann's
// tutor caption, the job's faults and grade, the live cue and gauge, the way out, the recipe pin and the pack-it-in
// hint. Display only: the bench actor owns the input (keys reach it, never this widget).
#pragma once

#include "CoreMinimal.h"
#include "Assembly/AshfallAssemblyBench.h"
#include "UI/AshfallWidgetBase.h"
#include "UI/Stations/AshfallStationModels.h"
#include "AshfallBenchHudWidget.generated.h"

class AAshfallAssemblyBench;

UCLASS()
class ASHFALL_API UAshfallBenchHudWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	/** A stand-in model (tests, QA without a bench): shown instead of a live bench when set. */
	TOptional<AshfallStations::FBenchHud> StandIn;
	const AshfallStations::FBenchHud& Model() const { return Hud; }
	void ShowCaption(const FString& Speaker, const FString& Text);
	void AppendQaState(const TSharedRef<class FJsonObject>& Out) const;

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	void Paint(AshfallDraw::FCtx& C, FVector2f S) const;
	AAshfallAssemblyBench* LiveBench() const;
	void Bind(AAshfallAssemblyBench* Bench);

	AshfallStations::FBenchHud Hud;
	FAshfallBenchHudOverlay Overlay;
	float GeoScale = 1.f;
	FString CueLine;
	float Gauge = -1.f;
	FString CaptionSpeaker, CaptionText;
	double CaptionUntil = 0.0;
	TWeakObjectPtr<AAshfallAssemblyBench> Bound;
	FDelegateHandle LineHandle;
};
