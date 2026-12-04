// A ranged droid's bolt (Unity Scripts/Combat/DroidBolt.cs): a visible, dodgeable projectile that flies straight, hurts
// the player when it passes within Hit Radius of their body (a capsule segment from 0.35 to 1.55 m above the feet), bursts
// on the first static surface (splash for the lancer's heavy bolt), plays a fly-by near the player's head and stops in
// the air while a window is open. Pooled per bolt prefab id; Unity space inside, the actor transform follows.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AshfallDroidBolt.generated.h"

class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class USoundBase;
class AAshfallDroid;
class UAshfallPlayerCombat;

UCLASS(Transient, NotPlaceable)
class ASHFALL_API AAshfallDroidBolt : public AActor
{
	GENERATED_BODY()

public:
	AAshfallDroidBolt();

	/** C# DroidBolt.Fire: a pooled bolt of prefab BoltId from From along Direction (Unity space). Null when refused. */
	static AAshfallDroidBolt* Fire(UWorld* World, const FString& BoltId, AAshfallDroid* Owner, const FVector& FromUnity, const FVector& DirectionUnity, float Speed, float Damage);
	/** QA: fly-by and impact sounds, bolts in flight, player hits (all bolts). */
	static int32 Flybys, Impacts, PlayerHits, Launched;
	static int32 InFlight(const UWorld* World);

	bool IsFlying() const { return bFlying; }
	FVector PositionUnity() const { return Pos; }
	virtual void Tick(float DeltaSeconds) override;

private:
	void Setup(const FString& InBoltId);
	void Launch(AAshfallDroid* InOwner, const FVector& From, const FVector& Direction, float Speed, float InDamage);
	void HitPlayer(const FVector& At);
	void Burst(const FVector& At, const FVector& Normal, bool bDirectHit);
	void Recycle();
	void ApplyTransform();

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Core;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Streak;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> CoreMid;

	FString BoltId;
	TWeakObjectPtr<AAshfallDroid> OwnerDroid;
	TWeakObjectPtr<UAshfallPlayerCombat> Target;
	float HitRadius = .32f, MaxDistance = 80.f, SplashRadius = 0.f, SplashDamage = 0.f, FlybyDistance = 2.4f, FlybyVolume = .7f, ImpactVolume = 1.f;
	FVector CoreScale = FVector(.09, .09, .55);
	FLinearColor Colour = FLinearColor(6.2f, 1.55f, .13f);
	TArray<USoundBase*> ImpactClips, FlybyClips;
	int32 LastFlyby = -1, LastImpact = -1;
	FVector Pos = FVector::ZeroVector, Velocity = FVector::ZeroVector, Origin = FVector::ZeroVector;
	float Damage = 0.f, Travelled = 0.f, RecycleAt = -1.f;
	bool bFlying = false, bFlybyDone = false, bBusy = false;
};
