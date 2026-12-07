// Shared Niagara asset paths, weather/MPC_Ward parameter bridges, wind/buoyancy role math, and editor setup helpers.
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AshfallNiagaraTools.generated.h"

class UMaterialInterface;
class UNiagaraComponent;
class UNiagaraSystem;
class UWorld;

namespace AshfallNiagara
{
	inline constexpr const TCHAR* Folder = TEXT("/Game/Ashfall/Effects/Niagara");
	inline constexpr const TCHAR* AmbientDustPath = TEXT("/Game/Ashfall/Effects/Niagara/NS_AmbientDust.NS_AmbientDust");
	inline constexpr const TCHAR* CookfireFlamesPath = TEXT("/Game/Ashfall/Effects/Niagara/NS_CookfireFlames.NS_CookfireFlames");
	inline constexpr const TCHAR* CookfireSmokePath = TEXT("/Game/Ashfall/Effects/Niagara/NS_CookfireSmoke.NS_CookfireSmoke");
	inline constexpr const TCHAR* CookfireEmbersPath = TEXT("/Game/Ashfall/Effects/Niagara/NS_CookfireEmbers.NS_CookfireEmbers");
	inline constexpr const TCHAR* CombatMuzzlePath = TEXT("/Game/Ashfall/Effects/Niagara/NS_CombatMuzzle.NS_CombatMuzzle");
	inline constexpr const TCHAR* CombatImpactPath = TEXT("/Game/Ashfall/Effects/Niagara/NS_CombatImpact.NS_CombatImpact");
	inline constexpr const TCHAR* BoltRibbonPath = TEXT("/Game/Ashfall/Effects/Niagara/NS_BoltRibbon.NS_BoltRibbon");

	inline const FName ParamWindVector(TEXT("User.WindVector"));
	inline const FName ParamVisibility(TEXT("User.Visibility"));
	inline const FName ParamIntensity(TEXT("User.Intensity"));
	inline const FName ParamColor(TEXT("User.Color"));
	inline const FName ParamSize(TEXT("User.Size"));
	inline const FName ParamEndPoint(TEXT("User.EndPoint"));

	/** Semantic emitter role governing vertical buoyancy vs. horizontal wind advection. */
	enum class EEmitterRole : uint8
	{
		Flames,
		Embers,
		Smoke,
		AmbientDust,
		BlowingSand,
		CombatImpact,
	};

	/** Maps an ambient/fire emitter name from atmosphere_effects.json to its physical role. */
	ASHFALL_API EEmitterRole ClassifyAmbientEmitter(const FString& EmitterName, bool bIsSand = false);

	/**
	 * Computes the emitter's User.WindVector (cm/s) from live world wind:
	 * - Flames: strong upward buoyancy (Z = +58 cm/s) + tiny capped horizontal wind lean (LiveWind * 0.03, <= 15 cm/s).
	 * - Embers: strong upward buoyancy (Z = +92.5 cm/s) + modest capped wind drift (LiveWind * 0.10, <= 65 cm/s).
	 * - Smoke/steam/haze: upward buoyancy (Z = +65 cm/s) + mild capped wind drift (LiveWind * 0.14, <= 110 cm/s).
	 * - AmbientDust / BlowingSand: full horizontal LiveWindCm.
	 */
	ASHFALL_API FVector ComputeEmitterVelocity(EEmitterRole Role, const FVector& LiveWindCmPerSec);

	/** Loads a Niagara system quietly (returns nullptr if not yet generated). */
	ASHFALL_API UNiagaraSystem* LoadSystem(const TCHAR* AssetPath);

	/** Reads live weather from FAshfallWeatherConditions (falling back to MPC_Ward when inactive) in Unreal cm/s. */
	ASHFALL_API void SampleWeatherAndMpc(
		const UWorld* World,
		FVector& OutWindCmPerSec,
		float& OutVisibility,
		float& OutWindStrength,
		float& OutDustEmission);

	/** Writes User.WindVector, User.Visibility, and User.Intensity onto a Niagara component. */
	ASHFALL_API void ApplyWeatherParams(
		UNiagaraComponent* Component,
		const FVector& WindCmPerSec,
		float Visibility,
		float Intensity);

	/** Convenience overload sampling live world weather/MPC_Ward and applying role-appropriate velocity to the component. */
	ASHFALL_API void ApplyLiveWeather(
		UNiagaraComponent* Component,
		const UWorld* World,
		float Intensity = 1.f,
		EEmitterRole Role = EEmitterRole::AmbientDust);
}

/** Editor-only helper library invoked by unreal/Ashfall/Content/Python/ashfall/niagara_setup.py. */
UCLASS()
class ASHFALL_API UAshfallNiagaraSetupLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
#if WITH_EDITOR
	/** Legacy signature delegating to ConfigureSystemRich with default box/linear settings. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Niagara")
	static bool ConfigureSystemAssets(
		UNiagaraSystem* System,
		UMaterialInterface* Material,
		FVector BoundsMinCm,
		FVector BoundsMaxCm,
		float WarmupSeconds,
		float SpawnRateOrBurst,
		float LifeMin,
		float LifeMax,
		float SizeMin,
		float SizeMax,
		FVector ShapeBoxCm,
		FLinearColor DefaultColor,
		float GravityZ,
		bool bLooping,
		bool bAddWindBinding,
		bool bRibbonRenderer,
		int32 ParticleCap,
		FString& OutSummary);

	/** Configures a NiagaraSystem with full stateless shape, buoyancy, curl noise, drag, color/size curves, and alignment. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Niagara")
	static bool ConfigureSystemRich(
		UNiagaraSystem* System,
		UMaterialInterface* Material,
		FVector BoundsMinCm,
		FVector BoundsMaxCm,
		float WarmupSeconds,
		float SpawnRateOrBurst,
		float LifeMin,
		float LifeMax,
		float SizeMin,
		float SizeMax,
		float SpriteAspect,
		FString ShapeKind,
		FVector ShapeBoxCm,
		float ShapeRadiusCm,
		float ShapeHeightCm,
		FLinearColor DefaultColor,
		bool bBindUserColor,
		float GravityZMin,
		float GravityZMax,
		float DragAmount,
		float CurlNoiseStrength,
		float CurlNoiseFrequency,
		float RotationRateDeg,
		bool bLooping,
		FString VelocityMode,
		FVector VelocityMinOrDir,
		FVector VelocityMaxOrConeParams,
		bool bVelocityAligned,
		bool bRibbonRenderer,
		int32 ParticleCap,
		const TArray<float>& ColorTimes,
		const TArray<FLinearColor>& ColorKeys,
		const TArray<float>& SizeTimes,
		const TArray<float>& SizeKeys,
		FString& OutSummary);
#endif
};
