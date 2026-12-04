// The lamp circuit (Unity CityLightCircuit.cs) without its Unity workarounds: no per-viewer distance fade or light
// budget, and no emissive material clones (master materials read LampStrength from MPC_Ward instead).
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AshfallLightCircuit.generated.h"

class ULightComponent;

/** Pure maths, tested in Tests/AshfallLightCircuitTests.cpp. */
struct ASHFALL_API FAshfallLightCircuitMath
{
	/** Unity: Mathf.Lerp(daytimeStrength, 1, LampStrength). */
	static float CircuitStrength(float MinStrength, float LampStrength);
	static float LampIntensity(float FullIntensity, float Strength);
	/** Lit when authored visible, giving light, and either a practical lamp or a night-only lamp above its threshold. */
	static bool IsLampVisible(bool bAuthoredVisible, float Intensity, float Strength, bool bNightOnly, float NightOnlyThreshold);
	/** Practical shadows drop while the circuit is dimmer than the threshold (a 4 % lamp casts no visible shadow). */
	static bool CastsShadows(bool bAuthoredShadows, float Strength, float ShadowThreshold);
};

UCLASS(ClassGroup = (Ashfall), meta = (BlueprintSpawnableComponent))
class ASHFALL_API UAshfallLightCircuitComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAshfallLightCircuitComponent();

	static const FName PracticalTag;
	static const FName NightOnlyTag;

	/** Unity daytimeStrength / scene.json lightCircuit.minStrength. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Circuit", meta = (ClampMin = "0", ClampMax = "1"))
	float MinStrength = 0.04f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Circuit", meta = (ClampMin = "0", ClampMax = "1"))
	float NightOnlyThreshold = 0.2f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Circuit", meta = (ClampMin = "0", ClampMax = "1"))
	float ShadowStrengthThreshold = 0.25f;

	/** Gathers lights on actors tagged circuit.practical / circuit.nightOnly and records their intensity as full strength. */
	void GatherLights();
	/** Drives every gathered light for this lamp strength (0 = day, 1 = night). Cheap when the strength has not changed. */
	void Apply(float LampStrength);
	/** Puts every light back as gathered. */
	void RestoreLights();

	float GetCurrentStrength() const { return CurrentStrength; }
	int32 GetLightCount() const { return Lamps.Num(); }
	int32 GetActiveLightCount() const { return ActiveLights; }
	int32 GetActiveShadowLightCount() const { return ActiveShadowLights; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	struct FLamp
	{
		TWeakObjectPtr<ULightComponent> Light;
		float FullIntensity = 0.f;
		bool bVisible = true;
		bool bCastShadows = false;
		bool bNightOnly = false;
	};

	TArray<FLamp> Lamps;
	float CurrentStrength = -1.f;
	int32 ActiveLights = 0;
	int32 ActiveShadowLights = 0;
	bool bGathered = false;
};
