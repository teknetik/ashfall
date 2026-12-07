// World actors for the Outer Berms interactables (Wave 5B):
// FieldDataSlate (6), SurveyCairn (3), LockedSalvageCache (3), FreightPoint (10), CheckpointNotice + BurnZone posts (3),
// and WardenRescue (distressPost + 3 wardens + fallenRifle).
#pragma once

#include "CoreMinimal.h"
#include "Interact/AshfallInteractActors.h"
#include "AshfallBermsActors.generated.h"

class AAshfallDroidEncounter;
class USphereComponent;
class UAshfallHealthComponent;

UCLASS()
class ASHFALL_API AAshfallFieldDataSlate : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallFieldDataSlate();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString SlateId = TEXT("slate_northgate_watch");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString UnreadPrompt = TEXT("E · Read field data slate");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString ReadPrompt = TEXT("E · Re-read field data slate");

	bool IsCollected() const;
	void RefreshPrompt();
	virtual void BeginPlay() override;
	virtual void Interact(class AAshfallCharacter* Instigator) override;
};

UCLASS()
class ASHFALL_API AAshfallSurveyCairn : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallSurveyCairn();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString CairnId = TEXT("cairn_inner_ridge");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString DisplayName = TEXT("Warden survey cairn");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") float SurveyRadius = 140.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString ReadyPrompt = TEXT("E · Survey the Berms from this ridge");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString SurveyedPrompt = TEXT("E · Re-check survey cairn");

	bool IsSurveyed() const;
	void RefreshPrompt();
	virtual void BeginPlay() override;
	virtual void Interact(class AAshfallCharacter* Instigator) override;
};

UCLASS()
class ASHFALL_API AAshfallLockedSalvageCache : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallLockedSalvageCache();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString CacheId = TEXT("cache_inner_padlock");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString DisplayName = TEXT("Locked supply crate");
	/** 0 = Padlock, 1 = JunctionBox, 2 = CipherCrate */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") int32 LockType = 0;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString LootTableId = TEXT("loot_strongbox");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString RequiredItemId = TEXT("micro_capacitor");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") int32 RequiredItemCount = 1;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString RequiredCipherCode = TEXT("417");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") float PadlockHealthValue = 20.f;

	UPROPERTY(VisibleAnywhere) TObjectPtr<USphereComponent> PadlockHitVolume;
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UStaticMeshComponent> PadlockMesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UAshfallHealthComponent> PadlockHealth;

	bool IsUnlocked() const;
	bool IsLooted() const;
	void ConfigureLock();
	void RefreshPrompt();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void Interact(class AAshfallCharacter* Instigator) override;

private:
	void OnPadlockBroken();
	bool bBoundPadlock = false;
	bool bSyncedInit = false;
};

UCLASS()
class ASHFALL_API AAshfallFreightPoint : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallFreightPoint();
	/** 0 Page, 1 Sketch, 2 Worker, 3 Conflict, 4 Seals, 5 Water, 6 Caravan, 7 Maintain, 8 Listen, 9 Lane */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") int32 Action = 0;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString TargetLabel;

	bool IsAvailableNow() const;
	void RefreshState();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void Interact(class AAshfallCharacter* Instigator) override;
};

UCLASS()
class ASHFALL_API AAshfallWorldNotice : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallWorldNotice();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString Speaker = TEXT("West Gate checkpoint");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString Message;
	virtual void Interact(class AAshfallCharacter* Instigator) override;
};

UENUM()
enum class EWardenRescueRole : uint8
{
	DistressPost = 0,
	Warden = 1,
	FallenRifle = 2
};

UCLASS()
class ASHFALL_API AAshfallWardenRescuePoint : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallWardenRescuePoint();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") EWardenRescueRole RescueRole = EWardenRescueRole::DistressPost;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") int32 WardenIndex = 0;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString WardenName = TEXT("Warden Hale");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString AttackersPath;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") FString Wave2AttackersPath;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") TArray<FString> RequiredOrders;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") int32 RewardCredits = 40;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Berms") int32 RewardRounds = 24;

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void Interact(class AAshfallCharacter* Instigator) override;

private:
	AAshfallDroidEncounter* FindEncounter(const FString& Path) const;
	bool RescueAvailable() const;
	bool AllSafe() const;
	bool OwnsFieldRifleAnywhere() const;
	bool Wave1Cleared() const;
	void RefreshState();
};
