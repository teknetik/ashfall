// One actor for the sky and the day: sun, moon, SkyAtmosphere, real-time SkyLight, height fog, volumetric clouds and an
// unbound post-process exposure, driven from the WardDustbowl keyframes at the time subsystem's hour (Unity
// CityTimeOfDay.Apply). Also owns the lamp circuit and writes MPC_Ward.
//
// Unity light units do not transfer. Every Unity-to-Unreal factor is a property under "Ashfall|Units" with a first guess;
// the look pass retunes them against the Unity captures (see port/NOTES-unreal-game.md).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/AshfallDayNight.h"
#include "AshfallDayCycle.generated.h"

class UAshfallLightCircuitComponent;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UMaterialInterface;
class UMaterialParameterCollection;
class UPostProcessComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class UVolumetricCloudComponent;

UCLASS()
class ASHFALL_API AAshfallDayCycle : public AActor
{
	GENERATED_BODY()

public:
	AAshfallDayCycle();

	// ---- Components
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall") TObjectPtr<USceneComponent> Root;
	/** Atmosphere light 0: the key light while the sun is up (Unity keyLight scaled by sunVisibility). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall") TObjectPtr<UDirectionalLightComponent> Sun;
	/** Atmosphere light 1: the same key direction and colour at night (Unity's key light is the moon after dark). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall") TObjectPtr<UDirectionalLightComponent> Moon;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall") TObjectPtr<USkyAtmosphereComponent> SkyAtmosphere;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall") TObjectPtr<USkyLightComponent> SkyLight;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall") TObjectPtr<UExponentialHeightFogComponent> HeightFog;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall") TObjectPtr<UVolumetricCloudComponent> Clouds;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall") TObjectPtr<UPostProcessComponent> Exposure;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall") TObjectPtr<UAshfallLightCircuitComponent> LightCircuit;

	// ---- Data
	/** Empty: use the time subsystem's profile (daynight_ward_dustbowl.json). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall")
	FString ProfileJsonOverride;

	/** Written each tick when the asset exists: LampStrength, NightAmount, TimeOfDay01, Wind. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall")
	TSoftObjectPtr<UMaterialParameterCollection> ParameterCollection;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall")
	TSoftObjectPtr<UMaterialInterface> CloudMaterial;

	// ---- Unity-to-Unreal factors (first guesses; tuned in the look pass)
	/** Sun illuminance in lux per Unity key intensity unit. Unity noon key 1.73 -> about 10 lux with fixed exposure. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float SunLuxPerUnityUnit = 6.f;

	/** Moon illuminance in lux per Unity key intensity unit (night key 0.5 -> ~0.68 lux). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float MoonLuxPerUnityUnit = 1.35f;

	/** Sky light intensity at the brightest ambient sky in the profile; others scale by luminance (Unity trilight ambient). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float SkyLightPeakIntensity = 1.f;

	/** Floor so night ambience never goes fully black on the sky light. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float SkyLightMinIntensity = 0.22f;

	/** Multiplier on the frame's fog colour for the height fog inscattering colour. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float FogColorScale = 1.f;

	/** The profile has no fog density; Unity's was static. Kept constant here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float FogDensity = 0.02f;

	/** Unity postExposure (EV) -> Unreal exposure compensation (EV) multiplier. 0 disables the drive. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Units")
	float ExposureBiasScale = 1.f;

	/** Additional EV compensation blended in at night (proportional to 1 - SunVisibility). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Units")
	float NightExposureBoost = 0.42f;

	/** Unity skyExposure -> SkyAtmosphere sky luminance factor multiplier. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float SkyLuminanceScale = 1.f;

	/** Filmic grading & night bounce parameters (live-tunable in Developer menu). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|PostProcess", meta = (ClampMin = "0.5", ClampMax = "2.0"))
	float FilmContrast = 1.04f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|PostProcess", meta = (ClampMin = "0.2", ClampMax = "1.5"))
	float FilmSlope = 0.88f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|PostProcess", meta = (ClampMin = "0.1", ClampMax = "1.0"))
	float FilmToe = 0.46f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|PostProcess", meta = (ClampMin = "0", ClampMax = "1"))
	float VignetteIntensity = 0.22f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|PostProcess", meta = (ClampMin = "0", ClampMax = "2"))
	float BloomIntensity = 0.34f;

	/** Subtle Lumen skylight leak at night so shadowed exterior faces remain readable. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|PostProcess", meta = (ClampMin = "0", ClampMax = "0.5"))
	float NightSkylightLeaking = 0.045f;

	/** Global multiplier on practical / night-only circuit lamps. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Units", meta = (ClampMin = "0", ClampMax = "4"))
	float LampCircuitMultiplier = 1.f;

	/** Baseline Mie scattering scale for clear midday desert air (boosted at sunset, reduced at night). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Sky", meta = (ClampMin = "0"))
	float BaseMieScatteringScale = 0.005f;

	/** Night sky luminance tint blended onto SkyAtmosphere at dusk/night. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Sky")
	FLinearColor NightSkyTint = FLinearColor(0.72f, 0.82f, 1.15f, 1.f);

	/** MPC_Ward Wind: direction (Unreal space, normalised) and strength. Default: from the west-south-west. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wind")
	FVector WindDirection = FVector(-0.924, 0.383, 0.0);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wind", meta = (ClampMin = "0"))
	float WindStrength = 1.f;

	/** Pure sky-atmosphere scattering/luminance tuning across midday, sunset, and night. */
	static void ComputeAtmosphereTuning(
		float SunVisibility,
		float SunPitchDeg,
		float SkyExposure,
		float InSkyLuminanceScale,
		float InBaseMieScale,
		const FLinearColor& InNightSkyTint,
		float& OutMieScale,
		FLinearColor& OutSkyLuminance);

	/** Maps live weather visibility and dust emission onto VolumetricCloud MPC_Ward scalars. */
	static void ComputeWeatherCloudParams(
		float Visibility,
		float DustEmission,
		float& OutCloudCoverage,
		float& OutStormFront);

	/** Maps live weather plus optional developer cloud coverage override and rain strength onto VolumetricCloud MPC_Ward scalars. */
	static void ComputeEffectiveCloudParams(
		float Visibility,
		float DustEmission,
		float CloudCoverageOverride,
		float RainStrength,
		float& OutCloudCoverage,
		float& OutStormFront);

	/** Rayleigh scattering scale across midday, golden hour sunset, and night. */
	static float ComputeRayleighScale(float SunVisibility, float SunPitchDeg);

	/** Smooth night exposure EV boost scaled by (1 - SunVisibility). */
	static float ComputeNightExposureOffset(float SunVisibility, float InNightExposureBoost);

	/** Finds the active day cycle actor in the world (if any). */
	static AAshfallDayCycle* Find(const UWorld* World);

	/** Resets all live lighting/post-process tuning properties to authored class defaults and applies immediately. */
	void ResetTuningToDefaults();

	/** Saves/loads live Developer Menu lighting tuning to Saved/Config/DevLighting.json. */
	bool SaveDevTuningJson(FString& OutPath) const;
	bool LoadDevTuningJson();

	/** The frame applied last (Unity space and units). */
	const FAshfallDayNightFrame& GetCurrentFrame() const { return CurrentFrame; }
	/** Re-evaluates the profile at the current hour and applies it now. */
	void ApplyNow(bool bRecaptureSky = false);
	/** Pushes live weather cloud/storm scalars onto MPC_Ward and updates cloud visibility. */
	void WriteWeatherParameters();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void ApplyFrame(const FAshfallDayNightFrame& Frame, float Hour);
	void WriteParameters(const FAshfallDayNightFrame& Frame, float Hour);
	UMaterialParameterCollectionInstance* ResolveParameterCollectionInstance();
	const FAshfallDayNightProfile* ActiveProfile() const;

	FAshfallDayNightProfile OverrideProfile;
	bool bHasOverride = false;
	float PeakAmbientLuminance = 1.f;
	FAshfallDayNightFrame CurrentFrame;
	float AppliedHour = -1.f;
	float LastCloudCoverage = -1.f;
	float LastStormFront = -1.f;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> LoadedCollection;

	bool bCollectionChecked = false;
};
