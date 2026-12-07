// Ambient effects (Unity AmbientLife, CityAtmosphere's drifting dust, WindborneDust, the weather's blowing sand and
// FireFlicker): Niagara GPU emitters (with static-mesh sprite cloud fallback) at their Unity positions, tinted by
// the light clock, steam in puffs, the barrel fire's light flickering at night; everything stopped by Reduced Motion.
// Dust follows the weather; fires/embers/smoke rise buoyantly with capped wind lean.
// Data: atmosphere_effects.json; assets from the importer steps `atmosphere` and `niagara`. Notes: port/NOTES-atmosphere.md.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Effects/AshfallNiagaraTools.h"
#include "Effects/AshfallSpriteEmitter.h"

#include "AshfallEffectsSubsystem.generated.h"

class AActor;
class FJsonObject;
class ULightComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UNiagaraComponent;
class UNiagaraSystem;
class UStaticMesh;
class UStaticMeshComponent;
class UTexture;

UCLASS()
class ASHFALL_API UAshfallEffectsSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAshfallEffectsSubsystem* Get(const UObject* WorldContext);
	/** Asset folder of the sprite meshes, masters and textures (importer step `atmosphere`). */
	static const TCHAR* AssetFolder;

	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	/** Shows or hides every effect (QA cost measurement: dev.effects.enable). Reduced Motion hides them regardless. */
	void SetEnabled(bool bInEnabled);
	bool IsEnabled() const { return bEnabled; }
	/** Controls the native VolumetricCloud sky layer on AAshfallDayCycle. */
	void SetSkyEnabled(bool bInEnabled);
	bool IsSkyEnabled() const { return bSkyEnabled; }
	bool IsNativeSkyActive() const;
	/** Refreshes GPU falling rain layers from current weather conditions (callable immediately even while paused). */
	void RefreshRainVisuals(float DeltaTime);
	/** Unity's night-facade wall-lamp cookie as a light function on the 48 cookie spot lights. */
	void SetCookiesEnabled(bool bInEnabled);

	void AppendQaSnapshot(const TSharedRef<FJsonObject>& Root) const;
	/** dev.effects.enable {on}, dev.effects.state (effects-state.json). */
	bool HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, const FString& Folder, FString& OutError);

private:
	enum class EKind : uint8 { AmbientLife, CityDust, Windborne, BlowingSand };

	struct FLive
	{
		FAshfallSpriteEmitter Emitter;
		EKind Kind = EKind::AmbientLife;
		AshfallNiagara::EEmitterRole Role = AshfallNiagara::EEmitterRole::AmbientDust;
		int32 Group = -1;
		int32 Slots = 0;
		float BaseRate = 0.f;
		float MaxScale = 1.f;
		float SimTime = 0.f;
		TWeakObjectPtr<UNiagaraComponent> Niagara;
		TWeakObjectPtr<UStaticMeshComponent> Component;
		TWeakObjectPtr<UMaterialInstanceDynamic> Material;
	};

	struct FGroup
	{
		FString Name;
		FLinearColor DayTint = FLinearColor::White, NightTint = FLinearColor::White;
		float PuffSeconds = 0.f, MinGap = 3.f, MaxGap = 7.f;
		FString FireLightPath;
		float FireIntensity = 1.6f, Flicker = .35f, FlickerSpeed = 7.f, FireDayStrength = 0.f, FireUnityIntensity = 1.f;
		float Seed = 0.f;
		bool bFollowWeather = false;
		bool bFollowsViewer = false;
		TWeakObjectPtr<ULightComponent> FireLight;
		float FireLightPlaced = 0.f;
	};

	struct FFlicker
	{
		FString Path;
		float BaseIntensity = 1.6f, Flicker = .35f, Speed = 7.f, Seed = 0.f;
		TWeakObjectPtr<ULightComponent> Light;
		float Placed = 0.f, UnityIntensity = 1.f;
	};

	struct FRainLayer
	{
		TWeakObjectPtr<UStaticMeshComponent> Component;
		TWeakObjectPtr<UMaterialInstanceDynamic> Material;
		float SimTime = 0.f;
		float WrapSize = 1800.f;
		float SpawnHeightOffset = 900.f;
		float SizeMin = 1.5f;
		float SizeMax = 2.6f;
		float FallMin = -1850.f;
		float FallMax = -1450.f;
		float WindSlant = 0.45f;
		float OpacityScale = 1.f;
	};

	void Load();
	void Spawn(FLive& L);
	void SpawnRainLayers();
	UNiagaraSystem* SystemFor(const FLive& L) const;
	void FindLights();
	ULightComponent* FindLight(const FString& UnityPath, float& OutPlaced) const;
	float LampStrength() const;
	FVector ViewerLocation() const;

	UPROPERTY(Transient) TObjectPtr<AActor> Holder;
	UPROPERTY(Transient) TObjectPtr<UNiagaraSystem> DustSystem;
	UPROPERTY(Transient) TObjectPtr<UNiagaraSystem> FlamesSystem;
	UPROPERTY(Transient) TObjectPtr<UNiagaraSystem> SmokeSystem;
	UPROPERTY(Transient) TObjectPtr<UNiagaraSystem> EmbersSystem;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMesh>> Meshes;   // 64, 128, 256, 512 quads (fallback)
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> LitMaster;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> AddMaster;
	UPROPERTY(Transient) TObjectPtr<UStaticMesh> RainMesh;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> RainLitMaster;
	UPROPERTY(Transient) TObjectPtr<UTexture> RainTexture;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<UTexture>> Textures;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> CookieMaterial;
	TArray<FString> CookieLightPaths;
	TArray<TWeakObjectPtr<ULightComponent>> CookieLights;
	bool bCookiesEnabled = true;

	TArray<FLive> Lives;
	TArray<FGroup> Groups;
	TArray<FFlicker> Flickers;
	TArray<FRainLayer> RainLayers;
	TMap<FString, float> UnityLightIntensity;   // Unity path -> authored intensity (scene light data)
	bool bEnabled = true;
	bool bSkyEnabled = true;
	bool bHidden = false;
	bool bAssetsMissing = false;
	bool bUsingNiagara = false;
	bool bLightsFound = false;
	float Clock = 0.f;
	FString LoadError;
};
