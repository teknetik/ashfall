// The lamp circuit (Unity CityLightCircuit.cs) without its Unity workarounds: no per-viewer distance fade or light
// budget, and no emissive material clones (master materials read LampStrength from MPC_Ward instead).
// Extended with native UE5 draw-distance culling helpers and daytime practical range scaling.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AshfallLightCircuit.generated.h"

class ULightComponent;

/** Pure maths, tested in Tests/AshfallLightCircuitTests.cpp and Tests/AshfallPerfCullTests.cpp. */
struct ASHFALL_API FAshfallLightCircuitMath
{
	/** Unity: Mathf.Lerp(daytimeStrength, 1, LampStrength). */
	static float CircuitStrength(float MinStrength, float LampStrength);
	static float LampIntensity(float FullIntensity, float Strength);
	/** Lit when authored visible, giving light, and either a practical lamp or a night-only lamp above its threshold. */
	static bool IsLampVisible(bool bAuthoredVisible, float Intensity, float Strength, bool bNightOnly, float NightOnlyThreshold);
	/** Practical shadows drop while the circuit is dimmer than the threshold (a 4 % lamp casts no visible shadow). */
	static bool CastsShadows(bool bAuthoredShadows, float Strength, float ShadowThreshold);

	/** Resolves a light's effective max draw distance (keeps positive authored values, otherwise applies default). */
	static float EffectiveMaxDrawDistance(float AuthoredMaxDrawDistanceCm, float DefaultMaxDrawDistanceCm);
	/** Scales practical/circuit draw distance smoothly down at daytime minimum strength, preserving full distance by dusk/night. */
	static float EffectiveDrawDistanceForStrength(
		float BaseMaxDrawDistanceCm,
		float Strength,
		float MinStrength,
		float DaytimeMinDrawDistanceCm = 1800.f,
		float DaytimeScale = 0.40f);
	/** Smooth fade factor [0, 1] matching UE's MaxDrawDistance / MaxDistanceFadeRange falloff. */
	static float DistanceFadeFactor(float DistanceCm, float MaxDrawDistanceCm, float FadeRangeCm);
	/** Returns true when visible and inside MaxDrawDistance (or when MaxDrawDistance <= 0). */
	static bool ShouldRenderLightAtDistance(bool bVisible, float DistanceCm, float MaxDrawDistanceCm);
	/** Clamps oversized local-light attenuation radii without allowing negative values. */
	static float ClampAttenuationRadius(float RadiusCm, float MaxAllowedRadiusCm);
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

	/** Fallback MaxDrawDistance (cm) applied when a gathered circuit light has MaxDrawDistance == 0. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Circuit|Perf", meta = (ClampMin = "0"))
	float DefaultMaxDrawDistanceCm = 8500.f;

	/** Fallback MaxDistanceFadeRange (cm) applied alongside DefaultMaxDrawDistanceCm when unset. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Circuit|Perf", meta = (ClampMin = "0"))
	float DefaultFadeRangeCm = 1500.f;

	/** Minimum MaxDrawDistance (cm) retained for practical lamps at daytime minimum strength. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Circuit|Perf", meta = (ClampMin = "0"))
	float DaytimeMinDrawDistanceCm = 1800.f;

	/** Fraction of BaseMaxDrawDistance kept at daytime minimum strength before smoothly restoring to 1.0 by dusk. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Circuit|Perf", meta = (ClampMin = "0", ClampMax = "1"))
	float DaytimeDrawDistanceScale = 0.40f;

	/** Tightens circuit MaxDrawDistance during bright daytime hours (Strength near MinStrength). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Circuit|Perf")
	bool bScaleDrawDistanceByStrength = true;

	/** Multiplier applied on top of circuit-scaled intensity (used by Developer Menu). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Circuit", meta = (ClampMin = "0", ClampMax = "4"))
	float IntensityMultiplier = 1.f;

	/** Gathers lights on actors tagged circuit.practical / circuit.nightOnly and records their intensity as full strength. */
	void GatherLights();
	/** Drives every gathered light for this lamp strength (0 = day, 1 = night). Cheap when the strength has not changed. */
	void Apply(float LampStrength, bool bForce = false);
	/** Puts every light back as gathered. */
	void RestoreLights();

	int32 GetLightCount() const { return Lamps.Num(); }
	int32 GetActiveLightCount() const { return ActiveLights; }
	int32 GetActiveShadowLightCount() const { return ActiveShadowLights; }
	int32 GetDrawDistanceCulledLightCount() const;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	struct FLamp
	{
		TWeakObjectPtr<ULightComponent> Light;
		float FullIntensity = 0.f;
		float AuthoredMaxDrawDistance = 0.f;
		float AuthoredFadeRange = 0.f;
		float BaseMaxDrawDistance = 0.f;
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
