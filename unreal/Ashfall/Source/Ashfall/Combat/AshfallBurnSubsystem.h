// Live Burn-Zone & Expedition runtime (Wave 5B): loads burnZones[] from Content/Ashfall/Data/Json/Interact/berms_world.json,
// spawns AAshfallBurnSalvage interactables, ticks Heat/Fire/Jet/Gas/Nanite hazards against FAshfallBurnMath, maintains
// Health.RegenCeiling & field treatments, and exposes the "burn" QA snapshot block + dev.burn.* commands.
#pragma once

#include "CoreMinimal.h"
#include "Combat/AshfallBurnRules.h"
#include "Core/AshfallInteractable.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "AshfallBurnSubsystem.generated.h"

class FJsonObject;
class UAshfallPlayerCombat;
class UAshfallSessionSubsystem;
class FAshfallSessionCore;
class USceneComponent;
class UShapeComponent;
class UStaticMeshComponent;
class UNavModifierComponent;

struct ASHFALL_API FAshfallBurnHazardDef
{
	FString Id, Title, ReadText, Path;
	EAshfallBurnHazardKind Kind = EAshfallBurnHazardKind::Heat;
	FVector Position = FVector::ZeroVector; // Unity space
	float Radius = 2.f, Inner = 1.f, Height = 2.f, Intensity = 1.f;
	bool bOccluded = false, bActive = true;
	FVector2D Size = FVector2D(2.0, 2.0);
	float Off = 0.f, Warn = 0.f, On = 0.f, Phase = 0.f;
	float WeakKg = 16.f, Dwell = 2.5f, FloorY = 0.f;
	TArray<FAshfallDoseRing> Rings;
};

struct ASHFALL_API FAshfallBurnSalvageDef
{
	FString Id, Title, Verb = TEXT("Pry"), PieceItem, LootTable, ReadText, Path, Prompt;
	int32 Count = 1;
	float Seconds = 2.f, Noise = 15.f, CancelDistance = 3.f, Range = 2.4f, Yaw = 0.f;
	bool bRequiresClear = false, bActive = true;
	FVector Position = FVector::ZeroVector; // Unity space
};

struct ASHFALL_API FAshfallBurnZoneDef
{
	FString Id, Title, Warning, Path;
	int32 Tier = 1;
	FVector Position = FVector::ZeroVector; // Unity space
	float Radius = 23.f, TickBeyond = 30.f, DetailBeyond = 75.f;
	bool bActive = true;
	TArray<FString> Encounters;
	TArray<FAshfallBurnHazardDef> Hazards;
	TArray<FAshfallBurnSalvageDef> Salvage;
};

struct ASHFALL_API FAshfallBurnWorldData
{
	bool bLoaded = false;
	FString Error;
	TArray<FAshfallBurnZoneDef> Zones;

	int32 TotalHazards() const;
	int32 TotalSalvage() const;
	static FString DefaultPath();
	bool LoadFile(const FString& Path);
	bool LoadString(const FString& Json);
	static const FAshfallBurnWorldData& Get();
};

/** Interactive salvage node inside a burn zone (inspect first with E, then pry/release piece or loot table). */
UCLASS()
class ASHFALL_API AAshfallBurnSalvage : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()
public:
	AAshfallBurnSalvage();

	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") FString SalvageId;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") FString ZoneId;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") FString Title = TEXT("Salvage");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") FString Verb = TEXT("Pry");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") FString PieceItem;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") FString LootTable;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") int32 Count = 1;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") float Seconds = 2.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") float NoiseAmount = 15.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") FString ReadText;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") bool bRequiresClear = false;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") float RangeMetres = 2.4f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Burn") FString Prompt = TEXT("E · Inspect");

	bool IsTaken() const;
	void RefreshPrompt();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual FText GetInteractionPrompt() const override { return FText::FromString(Prompt); }
	virtual FVector GetInteractionLocation() const override { return GetActorLocation(); }
	virtual float GetInteractionRadius() const override;
	virtual void Interact(class AAshfallCharacter* Instigator) override;

private:
	bool bInspected = false;
};

/** Physical Span / Overhead collapse hazard with intact standing mesh, fallen rubble mesh, and collider toggle. */
UCLASS()
class ASHFALL_API AAshfallBurnUnstableHazard : public AActor
{
	GENERATED_BODY()
public:
	AAshfallBurnUnstableHazard();

	UPROPERTY(VisibleAnywhere, Category = "Ashfall|Burn") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Ashfall|Burn") TObjectPtr<UStaticMeshComponent> StandingMesh;
	UPROPERTY(VisibleAnywhere, Category = "Ashfall|Burn") TObjectPtr<UStaticMeshComponent> FallenMesh;
	UPROPERTY(VisibleAnywhere, Category = "Ashfall|Burn") TObjectPtr<UNavModifierComponent> NavModifier;

	FString HazardId, ZoneId, Title;
	EAshfallBurnHazardKind Kind = EAshfallBurnHazardKind::Span;
	FVector UnityPosition = FVector::ZeroVector;
	FVector2D Size = FVector2D(4.0, 2.0);
	float WeakKg = 16.f, Dwell = 2.5f, FloorY = 0.f;
	EAshfallBurnCondition Condition = EAshfallBurnCondition::Weak;
	float Timer = 0.f;
	float WarnLeft = 0.f;
	bool bWarned = false;
	bool bCollapsed = false;
	int32 DisabledColliders = 0;

	void Configure(const FString& InZoneId, const FAshfallBurnHazardDef& Def, EAshfallBurnCondition InitialCondition);
	void SetCondition(EAshfallBurnCondition InCondition);
	void Collapse();
	void ResetState(EAshfallBurnCondition InitialCondition);
	bool IsStandingVisible() const;
	bool IsFallenVisible() const;

private:
	TArray<TWeakObjectPtr<UShapeComponent>> DisabledShapes;
	TArray<TWeakObjectPtr<AActor>> SceneVisualActors;
	TArray<TWeakObjectPtr<AActor>> SceneColliderActors;
};

UCLASS()
class ASHFALL_API UAshfallBurnSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	const FAshfallBurnWorldData& Data() const { return FAshfallBurnWorldData::Get(); }
	bool IsZoneQuiet(const FString& ZoneId) const;
	void AddZoneNoise(const FString& ZoneId, float Amount);
	void NoteSalvageTaken() { ++SalvageTaken; }
	float GetHeat() const { return Heat; }
	float GetDose() const { return Dose; }
	int32 GetBand() const { return CurrentBand; }
	bool IsBurning() const { return BurnLeft > 0.f; }

	void AppendSnapshot(const TSharedRef<FJsonObject>& Snapshot) const;
	void HandleQa(const FString& Name, const TSharedPtr<FJsonObject>& Args, bool& bHandled, FString& OutError);

private:
	struct FZoneState
	{
		float Noise = 0.f;
		bool bQuiet = false;
		bool bForcedQuiet = false;
	};

	void EnsureSpawned();
	void BindQa();
	void UnbindQa();
	void UpdateZoneQuietStates();
	float Resistance(const FAshfallSessionCore* C, const FString& StatId) const;
	float CarriedCrustDose(const FAshfallSessionCore* C) const;
	void OnDepart(FAshfallSessionCore* C, float FeetX, float CityEdgeX);
	void OnArrive(FAshfallSessionCore* C, float FeetX, float CityEdgeX);
	UAshfallSessionSubsystem* Session() const;

	FAshfallBurnRules Rules;
	FAshfallExpeditionTreatments Treatments;
	TArray<FZoneState> ZoneStates;
	TArray<TWeakObjectPtr<AAshfallBurnUnstableHazard>> UnstableActors;
	int32 SortieSeed = 1;
	bool bSpawned = false, bQaBound = false, bOutside = false;
	int32 ActiveZoneIndex = INDEX_NONE;
	int32 CurrentBand = 0;
	int32 SalvageTaken = 0;
	float Clock = 0.f, Heat = 0.f, Dose = 0.f, BurnLeft = 0.f, ChokedAt = -99.f;
	float HurtClock = 0.f, HurtPending = 0.f;
	FVector HurtFrom = FVector::ZeroVector;
	FDelegateHandle SnapshotHandle, CommandHandle;
};
