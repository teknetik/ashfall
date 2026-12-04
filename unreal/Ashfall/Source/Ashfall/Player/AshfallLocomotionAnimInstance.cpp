#include "Player/AshfallLocomotionAnimInstance.h"

#include "Player/AshfallCharacter.h"

void UAshfallLocomotionAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	const AAshfallCharacter* Character = Cast<AAshfallCharacter>(TryGetPawnOwner());
	if (!Character)
	{
		return;
	}
	Speed = Character->GetGroundSpeed();
	bIsInAir = !Character->IsGrounded();
	bIsRunning = Character->IsSprinting();
	bIsMoving = Speed > IdleSpeedThreshold;
	PlayRate = bIsMoving ? Speed / FMath::Max(0.01f, bIsRunning ? RunStrideSpeed : WalkStrideSpeed) : 1.f;
}
