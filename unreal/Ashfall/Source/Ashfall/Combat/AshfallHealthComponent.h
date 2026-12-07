// Unity Health as an actor component: wraps the engine-free FAshfallHealth (Combat/AshfallCombatRules.h) and feeds it the
// world clock. Shared by the player, droids and range plates. Aim targets register in a world-wide list (Health.Targets),
// which the player's aim assist walks.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Combat/AshfallCombatRules.h"
#include "AshfallHealthComponent.generated.h"

enum class EAshfallCombatNumberKind : uint8
{
	EnemyDamage,
	EnemyCritical,
	PlayerDamage,
	PlayerHeal
};

struct ASHFALL_API FAshfallCombatNumberEvent
{
	TWeakObjectPtr<UWorld> World;
	TWeakObjectPtr<AActor> TargetActor;
	FVector WorldLocation = FVector::ZeroVector;
	FVector LocalOffset = FVector::ZeroVector;
	float Amount = 0.f;
	EAshfallCombatNumberKind Kind = EAshfallCombatNumberKind::EnemyDamage;
};

DECLARE_MULTICAST_DELEGATE_OneParam(FAshfallCombatNumberDelegate, const FAshfallCombatNumberEvent&);

UCLASS(ClassGroup = (Ashfall), meta = (BlueprintSpawnableComponent))
class ASHFALL_API UAshfallHealthComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAshfallHealthComponent();

	/** The rules object (C# Health). Damaged/Died delegates live on it. */
	FAshfallHealth Health;

	/** Hostile or practice targets the aim assist may select. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Health")
	bool bAimTarget = true;

	/** Unity Health.aimOffset: aim assist and bars use this point, metres in the owner's Unity local frame (root scale applied). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Health")
	FVector AimOffsetUnity = FVector(0, 1, 0);

	/** Uniform scale applied to AimOffsetUnity (the droid's root scale). */
	float AimScale = 1.f;

	/** Seconds on the world clock (Unity Time.time). */
	float Now() const;
	/** Unity Health.Damage(amount, point (Unity space), afterMitigation). */
	bool Damage(float Amount, const FVector& PointUnity, float AfterMitigation = 1.f) { return Health.Damage(Amount, PointUnity, Now(), AfterMitigation); }
	bool Alive() const { return Health.Alive(); }
	float Current() const { return Health.Current(); }
	float Max() const { return Health.Max; }

	/** Health.AimPoint in Unity space (metres). */
	FVector AimPointUnity() const;
	/** In Unreal space (cm). */
	FVector AimPointUnreal() const;

	/** Every registered aim target in this world (C# Health.Targets). */
	static TArray<UAshfallHealthComponent*> Targets(const UWorld* World);
	/** Floating combat number events (damage dealt, damage taken, healing received). */
	static FAshfallCombatNumberDelegate& OnCombatNumber();
	static void BroadcastCombatNumber(const FAshfallCombatNumberEvent& Event);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	static TArray<TWeakObjectPtr<UAshfallHealthComponent>>& Registry();
};
