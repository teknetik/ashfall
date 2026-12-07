// The seat and carry-pose interface the vehicles area drives on the player (Unity YardMuleDriverPose, CargoCarryPose,
// CargoPlayerAnimation's clip sampling). World-space requests are converted to the mesh's component space and written
// into UAshfallPeopleAnimInstance::BodyOverride (the additive hook in Npc/AshfallPeopleAnimInstance), which samples the
// clip over the locomotion and solves both hands after it. Call once per frame while active; Clear when done.
#pragma once

#include "CoreMinimal.h"

class ACharacter;
class UAnimSequence;

struct ASHFALL_API FAshfallBodyPoseRequest
{
	/** Clip role on the colonist ("pickup_low", "carry_box", "sit_drive", ...); empty = no clip. */
	FName Role;
	float Time = 0.f;
	float Weight = 0.f;
	/** Hand targets and elbow poles, world space (cm). */
	FVector LeftHand = FVector::ZeroVector, RightHand = FVector::ZeroVector;
	FVector LeftPole = FVector::ZeroVector, RightPole = FVector::ZeroVector;
	float HandWeight = 0.f;
	/** When true, blend the clip over the upper body only so lower-body locomotion keeps walking. */
	bool bUpperBodyOnly = false;
};

namespace AshfallBodyPose
{
	/** The colonist clip of a role (/Game/Ashfall/Ported/Characters/colonist/A_colonist_<role>), cached; null when not imported. */
	ASHFALL_API UAnimSequence* Clip(FName Role);
	/** Resolves the clip matching Character's skeleton (MetaHuman / Mannequin / Colonist). */
	ASHFALL_API UAnimSequence* ClipFor(ACharacter* Character, FName Role);
	/** Length of a role's clip (seconds), or Fallback when it is not imported. */
	ASHFALL_API float Length(FName Role, float Fallback);
	/** Length of a role's clip on Character's skeleton (seconds), or Fallback when not imported. */
	ASHFALL_API float LengthFor(ACharacter* Character, FName Role, float Fallback);
	/** True when the character's animation instance took the request. */
	ASHFALL_API bool Apply(ACharacter* Character, const FAshfallBodyPoseRequest& Request);
	ASHFALL_API void Clear(ACharacter* Character);
	/** Last solved hand errors (cm; -1 = none) and the solve counter (contact gate: C# SampleVersion). */
	ASHFALL_API bool HandErrors(ACharacter* Character, float& OutLeft, float& OutRight, int32& OutSample);
}
