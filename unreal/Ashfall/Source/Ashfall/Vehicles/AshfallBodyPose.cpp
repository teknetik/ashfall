#include "Vehicles/AshfallBodyPose.h"

#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Character.h"
#include "Npc/AshfallPeopleAnimInstance.h"

namespace
{
	UAshfallPeopleAnimInstance* AnimOf(ACharacter* Character)
	{
		USkeletalMeshComponent* Mesh = Character ? Character->GetMesh() : nullptr;
		return Mesh ? Cast<UAshfallPeopleAnimInstance>(Mesh->GetAnimInstance()) : nullptr;
	}

	TMap<FName, TWeakObjectPtr<UAnimSequence>>& Cache()
	{
		static TMap<FName, TWeakObjectPtr<UAnimSequence>> Map;
		return Map;
	}
}

UAnimSequence* AshfallBodyPose::Clip(FName Role)
{
	if (Role.IsNone()) return nullptr;
	if (TWeakObjectPtr<UAnimSequence>* Hit = Cache().Find(Role)) if (Hit->IsValid()) return Hit->Get();
	const FString Name = TEXT("A_colonist_") + Role.ToString();
	UAnimSequence* Seq = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/colonist/%s.%s"), *Name, *Name), nullptr, LOAD_Quiet | LOAD_NoWarn);
	Cache().Add(Role, Seq);
	return Seq;
}

float AshfallBodyPose::Length(FName Role, float Fallback)
{
	const UAnimSequence* Seq = Clip(Role);
	return Seq ? FMath::Max(.6f, float(Seq->GetPlayLength())) : Fallback;
}

bool AshfallBodyPose::Apply(ACharacter* Character, const FAshfallBodyPoseRequest& R)
{
	UAshfallPeopleAnimInstance* Anim = AnimOf(Character);
	if (!Anim) return false;
	const FTransform Component = Character->GetMesh()->GetComponentTransform();
	FAshfallBodyOverride& B = Anim->BodyOverride;
	B.Clip = Clip(R.Role);
	B.Time = R.Time;
	B.Weight = B.Clip ? R.Weight : 0.f;
	B.HandCS[0] = Component.InverseTransformPosition(R.LeftHand);
	B.HandCS[1] = Component.InverseTransformPosition(R.RightHand);
	B.PoleCS[0] = Component.InverseTransformPosition(R.LeftPole);
	B.PoleCS[1] = Component.InverseTransformPosition(R.RightPole);
	B.HandWeight = R.HandWeight;
	return true;
}

void AshfallBodyPose::Clear(ACharacter* Character)
{
	if (UAshfallPeopleAnimInstance* Anim = AnimOf(Character)) Anim->BodyOverride = FAshfallBodyOverride();
}

bool AshfallBodyPose::HandErrors(ACharacter* Character, float& OutLeft, float& OutRight, int32& OutSample)
{
	UAshfallPeopleAnimInstance* Anim = AnimOf(Character);
	if (!Anim) return false;
	OutLeft = Anim->GetHandError(0);
	OutRight = Anim->GetHandError(1);
	OutSample = Anim->GetHandSample();
	return true;
}
