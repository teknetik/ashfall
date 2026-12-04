// The fixed combat places of the Outer Berms: Warden waystations (Unity WardenWaystation.cs: discovery flag
// "waystation:<id>", knock-down respawn), the Warden range plates (RangeTarget.cs: hinged plates that tip back when shot
// down), the range reset control (RangeResetStation.cs) and the primer's ARMS LOCKER (BermsTutorial.locker, a
// WorldInteractable). Placed by the importer's `combat` step; records come from world.json by UnityPath.
// Actor convention: actor +X looks along the Unity object's +Z (as characters and droids); imported meshes get -90 yaw.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Core/AshfallInteractable.h"
#include "AshfallCombatPlaces.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class USceneComponent;
class USoundBase;
class UAshfallHealthComponent;
class AAshfallCharacter;

UCLASS()
class ASHFALL_API AAshfallWardenWaystation : public AActor
{
	GENERATED_BODY()

public:
	AAshfallWardenWaystation();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") FString UnityPath;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") FString StationId = TEXT("berms_mid");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") FString DisplayName = TEXT("Warden waystation");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") float DiscoverRadius = 10.f;
	/** Where the player is set down (Unity feet position) and facing (Unity yaw). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") FVector RespawnUnity = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") float RespawnYaw = 0.f;

	bool LoadRecord(const TSharedPtr<class FJsonObject>& Record);
	FString Flag() const { return TEXT("waystation:") + StationId; }
	bool Found() const;
	FVector PositionUnity() const;
	static TArray<AAshfallWardenWaystation*> AllIn(const UWorld* World);
	/** C# Update: the player walking in finds it (also called by the combat subsystem every frame). */
	void Discover();
	int32 Checks = 0;
	float LastDistance = -1.f;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
};

UCLASS()
class ASHFALL_API AAshfallRangeTarget : public AActor
{
	GENERATED_BODY()

public:
	AAshfallRangeTarget();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") FString UnityPath;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") float FallAngle = 78.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") float FallSeconds = .35f;

	bool LoadRecord(const TSharedPtr<class FJsonObject>& Record);
	bool IsDown() const;
	void Raise();
	UAshfallHealthComponent* GetHealth() const { return HealthComp; }
	TMulticastDelegate<void(AAshfallRangeTarget*)> KnockedDown;
	static TArray<AAshfallRangeTarget*> AllIn(const UWorld* World);
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void OnHit(float Amount, const FVector& Point);
	void OnFall();
	/** The imported scene already draws this plate (its "Plate pivot" children as ISM instances): they are tipped instead
	 * of drawing a second plate. Falls back to the combat prop meshes when none are found. */
	void FindSceneInstances();
	void PoseSceneInstances(float Angle);
	struct FSceneInstance { TWeakObjectPtr<class UInstancedStaticMeshComponent> Component; int32 Index = INDEX_NONE; FTransform Original; };
	TArray<FSceneInstance> SceneInstances;
	bool bSceneSearched = false;

	UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> Pivot;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Plate;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Stand;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> PlateBox;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UAshfallHealthComponent> HealthComp;
	USoundBase* Clang = nullptr;
	float Fall = 1.f;
};

/** Base for the two interaction points (locker, reset control). */
UCLASS(Abstract)
class ASHFALL_API AAshfallCombatUsable : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()

public:
	AAshfallCombatUsable();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") FString UnityPath;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") FString Prompt;
	/** Unity WorldInteractable.range (metres). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") float Range = 1.8f;
	/** Disabled points are hidden from the interaction scan (C# WorldInteractable.enabled). */
	void SetUsable(bool bUsable) { SetActorHiddenInGame(!bUsable); }

	virtual FText GetInteractionPrompt() const override { return FText::FromString(Prompt); }
	virtual FVector GetInteractionLocation() const override { return GetActorLocation(); }
	virtual float GetInteractionRadius() const override { return Range * 100.f; }
	virtual void Interact(AAshfallCharacter* Instigator) override {}
};

UCLASS()
class ASHFALL_API AAshfallRangeResetStation : public AAshfallCombatUsable
{
	GENERATED_BODY()
public:
	AAshfallRangeResetStation();
	virtual void Interact(AAshfallCharacter* Instigator) override;
};

UCLASS()
class ASHFALL_API AAshfallArmsLocker : public AAshfallCombatUsable
{
	GENERATED_BODY()
public:
	AAshfallArmsLocker();
	virtual void Interact(AAshfallCharacter* Instigator) override;
};
