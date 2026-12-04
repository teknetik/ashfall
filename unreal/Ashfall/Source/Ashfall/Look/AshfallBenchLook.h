// Bench lighting while a bench is in use (look pass 2; Unity BenchLook.cs, "Lamps" section, scene values on the root
// "Steady Hands bench light"): the warm work lamp comes up (keyIntensity 0.58, soft shadows), the shop's own lamps go
// to roomDim 0.85 and the fabricator's cyan glow light to glowDim 0.04, fading over fadeSeconds 0.6. Without it the
// bench reads cold blue under the screen glow. Placed and filled by the importer step `interiors`
// (Content/Python/ashfall/look_interiors.py); the lamps are the imported light actors. Not ported: the cure lamp that
// follows the bench's lamp part, the screen emission dim (screenDim 0.12), the as-found wipe materials.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AshfallBenchLook.generated.h"

class ALight;

/** Pure maths, tested in Tests/AshfallBenchLookTests.cpp. */
struct ASHFALL_API FAshfallBenchLookMath
{
	/** Moves Weight towards Target at 1/FadeSeconds per second (FadeSeconds <= 0 jumps). */
	static float Step(float Weight, float Target, float DeltaSeconds, float FadeSeconds);
	/** Base x lerp(1, Dim, Weight). */
	static float Dimmed(float Base, float Dim, float Weight);
	/** Daylight fill attenuation across the day/night cycle (1.0 midday, 0.10 at night). */
	static float DayFillScale(float Hour);
};

UCLASS()
class ASHFALL_API AAshfallBenchLook : public AActor
{
	GENERATED_BODY()

public:
	AAshfallBenchLook();

	/** The bench work lamp (hidden until the bench is in use). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|BenchLook") TObjectPtr<AActor> WorkLamp;
	/** Lights dimmed to GlowDim while in use (the fabricator's screen glow). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|BenchLook") TArray<TObjectPtr<AActor>> GlowLamps;
	/** The shop's own lamps, dimmed to RoomDim while in use. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|BenchLook") TArray<TObjectPtr<AActor>> RoomLamps;
	/** A bench counts as this one when it is open within this distance of the actor (cm). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|BenchLook") float BenchRadius = 400.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|BenchLook") float RoomDim = 0.85f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|BenchLook") float GlowDim = 0.04f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|BenchLook") float FadeSeconds = 0.6f;

	float GetWeight() const { return Weight; }

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	struct FLamp { TWeakObjectPtr<class ULightComponent> Light; float Base = 0.f; bool bVisible = true; };
	TArray<FLamp> Work, Glow, Room, DaylightFills;
	float Weight = 0.f;
	float LastDayFillScale = -1.f;
	bool InUse() const;
	void Apply();
	void UpdateDaylightFills();
	static void Gather(AActor* Actor, TArray<FLamp>& Out);
};
