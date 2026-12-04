// Ambient effects (Unity AmbientLife, CityAtmosphere's drifting dust, WindborneDust, the weather's blowing sand and
// FireFlicker): sprite clouds at their Unity positions, tinted by the light clock, steam in puffs, the barrel fire's light
// flickering at night; everything stopped by Reduced Motion. Dust follows the weather. No new lights: the fire lights
// are Unity's own, placed by the importer and found here by their Unity path tag.
// Data: atmosphere_effects.json; assets from the importer step `atmosphere`. Notes: port/NOTES-atmosphere.md.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Effects/AshfallSpriteEmitter.h"

#include "AshfallEffectsSubsystem.generated.h"

class AActor;
class FJsonObject;
class ULightComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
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
	/** The stars-and-cirrus dome (Unity WardSkyV2 layers the Unreal sky atmosphere lacks). */
	void SetSkyEnabled(bool bInEnabled) { bSkyEnabled = bInEnabled; }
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
		int32 Group = -1;
		int32 Slots = 0;
		float BaseRate = 0.f;
		float MaxScale = 1.f;
		float SimTime = 0.f;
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

	void Load();
	void Spawn(FLive& L);
	void FindLights();
	ULightComponent* FindLight(const FString& UnityPath, float& OutPlaced) const;
	float LampStrength() const;
	FVector ViewerLocation() const;

	UPROPERTY(Transient) TObjectPtr<AActor> Holder;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMesh>> Meshes;   // 64, 128, 256, 512 quads
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> LitMaster;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> AddMaster;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<UTexture>> Textures;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> SkyDome;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SkyMaterial;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> CookieMaterial;
	TArray<FString> CookieLightPaths;
	TArray<TWeakObjectPtr<ULightComponent>> CookieLights;
	bool bCookiesEnabled = true;

	TArray<FLive> Lives;
	TArray<FGroup> Groups;
	TArray<FFlicker> Flickers;
	TMap<FString, float> UnityLightIntensity;   // Unity path -> authored intensity (scene light data)
	bool bEnabled = true;
	bool bSkyEnabled = true;
	float SkyTime = 0.f;
	bool bHidden = false;
	bool bAssetsMissing = false;
	bool bLightsFound = false;
	float Clock = 0.f;
	FString LoadError;
};
