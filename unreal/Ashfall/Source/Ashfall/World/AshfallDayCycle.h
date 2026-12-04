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
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float SunLuxPerUnityUnit = 6.f;

	/** Moon illuminance in lux per Unity key intensity unit (night key 0.5 -> 0.3 lux). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float MoonLuxPerUnityUnit = 0.6f;

	/** Sky light intensity at the brightest ambient sky in the profile; others scale by luminance (Unity trilight ambient). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float SkyLightPeakIntensity = 1.f;

	/** Floor so night ambience never goes fully black on the sky light. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float SkyLightMinIntensity = 0.05f;

	/** Multiplier on the frame's fog colour for the height fog inscattering colour. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float FogColorScale = 1.f;

	/** The profile has no fog density; Unity's was static. Kept constant here. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float FogDensity = 0.02f;

	/** Unity postExposure (EV) -> Unreal exposure compensation (EV) multiplier. 0 disables the drive. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Units")
	float ExposureBiasScale = 1.f;

	/** Unity skyExposure -> SkyAtmosphere sky luminance factor multiplier. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Units", meta = (ClampMin = "0"))
	float SkyLuminanceScale = 1.f;

	/** MPC_Ward Wind: direction (Unreal space, normalised) and strength. Default: from the west-south-west. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wind")
	FVector WindDirection = FVector(-0.924, 0.383, 0.0);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Wind", meta = (ClampMin = "0"))
	float WindStrength = 1.f;

	/** The frame applied last (Unity space and units). */
	const FAshfallDayNightFrame& GetCurrentFrame() const { return CurrentFrame; }
	/** Re-evaluates the profile at the current hour and applies it now. */
	void ApplyNow();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void ApplyFrame(const FAshfallDayNightFrame& Frame, float Hour);
	void WriteParameters(const FAshfallDayNightFrame& Frame, float Hour);
	const FAshfallDayNightProfile* ActiveProfile() const;

	FAshfallDayNightProfile OverrideProfile;
	bool bHasOverride = false;
	float PeakAmbientLuminance = 1.f;
	FAshfallDayNightFrame CurrentFrame;
	float AppliedHour = -1.f;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> LoadedCollection;

	bool bCollectionChecked = false;
};
