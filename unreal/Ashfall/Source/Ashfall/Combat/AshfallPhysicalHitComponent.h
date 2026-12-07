// Lightweight UPhysicalAnimationComponent wrapper for hit-reaction upper-body impulses on droids and characters.
// Ticks down physical blend weight smoothly back to keyframed animation and safely no-ops when Mesh,
// PhysicsAsset, or physics world is absent.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AshfallPhysicalHitComponent.generated.h"

class UPhysicalAnimationComponent;
class USkeletalMeshComponent;

USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallHitImpulseResult
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Combat")
	FVector Impulse = FVector::ZeroVector;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Combat")
	float ClampedStrength = 0.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Combat")
	float BlendWeight = 0.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Combat")
	bool bValid = false;
};

UCLASS(ClassGroup = (Ashfall), meta = (BlueprintSpawnableComponent))
class ASHFALL_API UAshfallPhysicalHitComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAshfallPhysicalHitComponent();

	static constexpr float DefaultMaxImpulse = 1600.f;
	static constexpr float DefaultBlendDuration = 0.45f;

	/** Pure math helper: validates and clamps an impulse direction + strength without requiring a world or physics scene. */
	static FAshfallHitImpulseResult ComputeClampedHitImpulse(
		const FVector& ImpulseDir,
		float Strength,
		float MaxImpulseMagnitude = DefaultMaxImpulse,
		float MinStrength = 0.f);

	/** Pure math helper: computes eased physical animation blend weight in [0, PeakWeight] for ElapsedSeconds in [0, BlendDurationSeconds]. */
	static float ComputeBlendWeight(float ElapsedSeconds, float BlendDurationSeconds, float PeakWeight = 1.f);

	/** Resolves the best available bone name on Mesh across MetaHuman/Mannequin/Meshy/Rodin/Droid skeletons. */
	static FName ResolveHitBoneName(const USkeletalMeshComponent* Mesh, FName PreferredBone = TEXT("spine_02"));

	/**
	 * Applies a physical animation hit impulse below BoneName and ticks blend weight down over BlendDuration seconds.
	 * Safely no-ops (returns false) when Mesh is null, lacks a skeletal/physics asset, or runs in a headless/null physics world.
	 */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Combat")
	bool TriggerHitImpulse(
		USkeletalMeshComponent* Mesh,
		const FVector& ImpulseDir,
		float Strength,
		FName BoneName = TEXT("spine_02"),
		float BlendDuration = 0.45f);

	/** Immediately stops any active physical hit reaction and restores pre-hit mesh collision/simulation state. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Combat")
	void ResetHitReaction();

	bool IsHitReactionActive() const { return bHitActive; }
	float GetCurrentBlendWeight() const { return CurrentBlendWeight; }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UPhysicalAnimationComponent* EnsurePhysicalAnimComponent();
	void RestoreMeshState();

	UPROPERTY(Transient)
	TObjectPtr<UPhysicalAnimationComponent> PhysicalAnim;

	TWeakObjectPtr<USkeletalMeshComponent> TargetMesh;
	FName ActiveBoneName = NAME_None;
	float ElapsedSeconds = 0.f;
	float ActiveBlendDuration = DefaultBlendDuration;
	float PeakBlendWeight = 0.f;
	float CurrentBlendWeight = 0.f;
	bool bHitActive = false;
	bool bSavedHadNoCollision = false;
};
