// A territorial droid cluster (Unity Scripts/Combat/DroidEncounter.cs): creates its droids when it activates (by the
// primer, a field order, or the player coming within Activate Within once they carry the pistol), calls the pack when one
// droid turns, parks far clusters, re-forms after a clear (respawnSeconds 0 = never) and sends everyone home when the
// player goes down. Placed by the importer's `combat` step (one per world.json encounter); its record is read from
// world.json by UnityPath at BeginPlay.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AshfallDroidEncounter.generated.h"

class AAshfallDroid;
class UAshfallPlayerCombat;

USTRUCT()
struct FAshfallDroidSpawn
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere) FString DroidId;
	/** Unity space (metres) and Unity yaw (degrees). */
	UPROPERTY(EditAnywhere) FVector PositionUnity = FVector::ZeroVector;
	UPROPERTY(EditAnywhere) float YawUnity = 0.f;
};

UCLASS()
class ASHFALL_API AAshfallDroidEncounter : public AActor
{
	GENERATED_BODY()

public:
	AAshfallDroidEncounter();

	/** world.json encounters[].path (the Unity object path); the record supplies every field below at BeginPlay. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") FString UnityPath;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") FString DisplayName = TEXT("Droid cluster");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") TArray<FAshfallDroidSpawn> Spawns;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") float RespawnSeconds = 0.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") float RespawnClearance = 35.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") float AwaySeconds = 0.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") float ActivateWithin = 0.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") bool bRequirePistol = true;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") float PackRadius = 16.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") FVector2D PackDelay = FVector2D(.35f, 1.1f);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Combat") float ParkBeyond = 0.f;

	/** Reads the world.json record for UnityPath (also used by the runtime fallback spawn). */
	bool LoadRecord(const TSharedPtr<class FJsonObject>& Record);

	void Activate();
	/** A new sortie: every droid stands again at its post. */
	void Reform();
	void OnPlayerDowned();
	bool IsSpawned() const { return bSpawned || bActivatePending; }
	bool IsParked() const { return bParked; }
	int32 Total() const { return Spawns.Num(); }
	int32 Remaining() const;
	bool Cleared() const { return bSpawned && Remaining() == 0; }
	const TArray<TWeakObjectPtr<AAshfallDroid>>& Droids() const { return Live; }
	AAshfallDroid* Leader() const { return Live.Num() > 0 ? Live[0].Get() : nullptr; }
	/** Unity-space centre (the encounter transform). */
	FVector PositionUnity() const;
	/** Raised when the last droid falls. */
	TMulticastDelegate<void(AAshfallDroidEncounter*)> WasCleared;
	TMulticastDelegate<void(AAshfallDroidEncounter*)> Created;
	int32 Index = -1;

	static TArray<AAshfallDroidEncounter*> AllIn(const UWorld* World);
	/** First encounter whose UnityPath contains Fragment. */
	static AAshfallDroidEncounter* FindByPath(const UWorld* World, const FString& Fragment);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void CallPack(AAshfallDroid* Caller);
	void OnKilled(AAshfallDroid* Droid);
	void Park(bool bFar);
	UAshfallPlayerCombat* Player() const;

	TArray<TWeakObjectPtr<AAshfallDroid>> Live;
	TSet<TWeakObjectPtr<AAshfallDroid>> ParkedSet;
	bool bSpawned = false, bParked = false, bActivatePending = false;
	float ClearedAt = 0.f, AwayFor = 0.f;
};
