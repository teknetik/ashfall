// Shared MetaSound asset paths, builder utilities, and editor-only AudioVolume box setup.
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AshfallMetaSoundBuilder.generated.h"

class AAudioVolume;
class UMetaSoundSource;
class UReverbEffect;
class USoundClass;
class USoundWave;

enum class EAshfallMetaSoundKind : uint8
{
	Footstep,
	Gunshot,
	VehicleMotor,
	AmbienceLayer,
	BenchSfx,
	Count
};

namespace AshfallMetaSounds
{
	inline constexpr const TCHAR* Folder = TEXT("/Game/Ashfall/Audio/MetaSounds");
	inline constexpr const TCHAR* FootstepPath = TEXT("/Game/Ashfall/Audio/MetaSounds/MSS_Footstep.MSS_Footstep");
	inline constexpr const TCHAR* GunshotPath = TEXT("/Game/Ashfall/Audio/MetaSounds/MSS_Gunshot.MSS_Gunshot");
	inline constexpr const TCHAR* VehicleMotorPath = TEXT("/Game/Ashfall/Audio/MetaSounds/MSS_VehicleMotor.MSS_VehicleMotor");
	inline constexpr const TCHAR* AmbienceLayerPath = TEXT("/Game/Ashfall/Audio/MetaSounds/MSS_AmbienceLayer.MSS_AmbienceLayer");
	inline constexpr const TCHAR* BenchSfxPath = TEXT("/Game/Ashfall/Audio/MetaSounds/MSS_BenchSfx.MSS_BenchSfx");
	inline constexpr const TCHAR* ReverbEffectPath = TEXT("/Game/Ashfall/Audio/MetaSounds/RE_InteriorSubtle.RE_InteriorSubtle");
	inline constexpr const TCHAR* PhysMatsFolder = TEXT("/Game/Ashfall/Materials/PhysMats");

	ASHFALL_API const TCHAR* AssetPath(EAshfallMetaSoundKind Kind);
	ASHFALL_API const TCHAR* AssetName(EAshfallMetaSoundKind Kind);
}

UCLASS()
class ASHFALL_API UAshfallMetaSoundBuilder : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
#if WITH_EDITOR
	/**
	 * Builds or updates a MetaSound Source asset implementing wave-array random variation playback
	 * plus pitch/volume modulation (and optional vehicle load-to-pitch/gain mapping).
	 */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Audio")
	static UMetaSoundSource* BuildVariationMetaSound(
		const FString& AssetName,
		const FString& PackagePath,
		const TArray<USoundWave*>& DefaultWaves,
		bool bOneShot,
		bool bStereo,
		bool bVehicleLoadMode,
		float PitchMinSemitones,
		float PitchMaxSemitones,
		float GainMin,
		float GainMax,
		USoundClass* SoundClass,
		FString& OutSummary);

	/** Rebuilds an AAudioVolume's brush box and applies interior reverb + exterior occlusion settings. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Audio")
	static FString ConfigureAudioVolumeBox(
		AAudioVolume* Volume,
		FVector CenterCm,
		FVector HalfExtentCm,
		UReverbEffect* ReverbEffect,
		float ReverbVolume,
		float FadeTime,
		float ExteriorVolume,
		float ExteriorLPF,
		float Priority);
#endif
};
