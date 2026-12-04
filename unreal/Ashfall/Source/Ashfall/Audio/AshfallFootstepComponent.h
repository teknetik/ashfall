// Player footsteps (Unity FootstepAudio on the Player): one sound per foot plant, detected from the LeftFoot/RightFoot
// bone heights above the capsule's feet, chosen by the surface under the player; landings after a jump or fall.
// Added to the player pawn at run time by UAshfallAudioSubsystem.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Math/RandomStream.h"
#include "Audio/AshfallFootstepModel.h"

#include "AshfallFootstepComponent.generated.h"

class ACharacter;

UCLASS(ClassGroup = (Ashfall))
class ASHFALL_API UAshfallFootstepComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAshfallFootstepComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** The surface under the player now (Unity FootstepAudio.Surface()). */
	EAshfallFootSurface SurfaceUnderfoot(FString* OutHitPath = nullptr) const;

	int32 StepCount = 0;
	int32 LandCount = 0;
	EAshfallFootSurface LastSurface = EAshfallFootSurface::Stone;
	FString LastClip;
	FString LastHit;
	float LastLevel = 0.f;
	/** Heights of the last frame (m above the feet; -1 = no bones). */
	float LastLeftHeight = -1.f, LastRightHeight = -1.f;

private:
	void Play(EAshfallFootSurface Surface, int32 Gait, float Scale);

	FAshfallFootContact Contact;
	FRandomStream Random;
	bool bBonesChecked = false;
	bool bHasBones = false;
};
