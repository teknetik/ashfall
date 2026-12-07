// Editor and runtime helpers for Section 3.2 native Lumen interior PostProcessVolumes and VolumetricCloud tuning.
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AshfallSkyLumenLibrary.generated.h"

class APostProcessVolume;
class AVolume;
class USubsurfaceProfile;

UCLASS()
class ASHFALL_API UAshfallSkyLumenLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Configures an interior PostProcessVolume with bounded Lumen/histogram auto-exposure and bloom bounds. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|SkyLumen")
	static void ConfigureInteriorPostProcess(
		APostProcessVolume* Volume,
		float Priority,
		float BlendRadiusCm,
		float MinBrightnessEv100,
		float MaxBrightnessEv100,
		float ExposureBias,
		float BloomIntensity,
		float BloomThreshold,
		float SkylightLeaking = 0.03f);

	/** Returns true when Volume is valid and its brush encompasses Point (or it is unbound). */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|SkyLumen")
	static bool VolumeEncompassesPoint(const AVolume* Volume, FVector Point);

#if WITH_EDITOR
	/** Rebuilds a Volume's box brush to exact full dimensions (2*HalfX, 2*HalfY, 2*HalfZ) with unit actor scale. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|SkyLumen")
	static bool EnsureBoxVolumeBrush(AVolume* Volume, float HalfX, float HalfY, float HalfZ);

	/** Configures a USubsurfaceProfile asset for natural human skin AFIS/Burley scattering and dual-lobe specular. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|SkyLumen")
	static bool ConfigureSkinSubsurfaceProfile(USubsurfaceProfile* Profile);
#endif
};
