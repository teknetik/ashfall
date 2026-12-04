#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "AshfallLocomotionAnimInstance.generated.h"

/**
 * Native locomotion state for a later Animation Blueprint (parent class of that ABP).
 * Values follow Unity ActorAnimation.SetMotion: idle at or below 0.05 m/s, playback rate = speed / stride speed.
 */
UCLASS()
class ASHFALL_API UAshfallLocomotionAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** Horizontal ground speed, m/s (Unity units, so thresholds port unchanged). */
	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Locomotion")
	float Speed = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Locomotion")
	bool bIsInAir = false;

	/** Sprint held while moving (Unity PlayerMotor.Sprinting). */
	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Locomotion")
	bool bIsRunning = false;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Locomotion")
	bool bIsMoving = false;

	/** Suggested walk/run play rate (speed / stride speed), 1 when idle. */
	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|Locomotion")
	float PlayRate = 1.f;

	/** Unity colonist prefab ActorAnimation stride speeds, m/s (port/export/characters/characters.json). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ashfall|Locomotion")
	float WalkStrideSpeed = 1.6f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ashfall|Locomotion")
	float RunStrideSpeed = 4.65f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ashfall|Locomotion")
	float IdleSpeedThreshold = 0.05f;

	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
};
