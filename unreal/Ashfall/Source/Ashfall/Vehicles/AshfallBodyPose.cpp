#include "Vehicles/AshfallBodyPose.h"

#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Character.h"
#include "Misc/PackageName.h"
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

	TMap<FName, TWeakObjectPtr<UAnimSequence>>& MannequinCache()
	{
		static TMap<FName, TWeakObjectPtr<UAnimSequence>> Map;
		return Map;
	}

	TMap<FName, TWeakObjectPtr<UAnimSequence>>& MetaHumanCache()
	{
		static TMap<FName, TWeakObjectPtr<UAnimSequence>> Map;
		return Map;
	}

	bool UsesMannequinSkeleton(ACharacter* Character)
	{
		const USkeletalMeshComponent* Mesh = Character ? Character->GetMesh() : nullptr;
		const USkeletalMesh* Sk = Mesh ? Mesh->GetSkeletalMeshAsset() : nullptr;
		const USkeleton* Skel = Sk ? Sk->GetSkeleton() : nullptr;
		return Skel && Skel->GetName().Contains(TEXT("AshfallHumanoid"));
	}

	bool UsesMetaHumanSkeleton(ACharacter* Character)
	{
		const USkeletalMeshComponent* Mesh = Character ? Character->GetMesh() : nullptr;
		const USkeletalMesh* Sk = Mesh ? Mesh->GetSkeletalMeshAsset() : nullptr;
		const USkeleton* Skel = Sk ? Sk->GetSkeleton() : nullptr;
		return Skel && Skel->GetName().Contains(TEXT("metahuman_base_skel"));
	}

	UAnimSequence* MannequinClip(FName Role)
	{
		if (Role.IsNone()) return nullptr;
		if (TWeakObjectPtr<UAnimSequence>* Hit = MannequinCache().Find(Role)) if (Hit->IsValid()) return Hit->Get();
		const FString RoleStr = Role.ToString();
		const FString Candidates[2] = {
			FString::Printf(TEXT("/Game/Ashfall/Characters/Animations/A_Mannequin_%s"), *RoleStr),
			FString::Printf(TEXT("/Game/Ashfall/Characters/Animations/A_mannequin_%s"), *RoleStr)
		};
		UAnimSequence* Seq = nullptr;
		for (const FString& Pkg : Candidates)
		{
			if (!FPackageName::DoesPackageExist(Pkg)) continue;
			const FString Leaf = FPackageName::GetLongPackageAssetName(Pkg);
			Seq = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, *Leaf), nullptr, LOAD_Quiet | LOAD_NoWarn);
			if (Seq) break;
		}
		MannequinCache().Add(Role, Seq);
		return Seq;
	}

	UAnimSequence* MetaHumanClip(FName Role)
	{
		if (Role.IsNone()) return nullptr;
		if (TWeakObjectPtr<UAnimSequence>* Hit = MetaHumanCache().Find(Role)) if (Hit->IsValid()) return Hit->Get();
		const FString RoleStr = Role.ToString();
		const FString Pkg = FString::Printf(TEXT("/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_%s"), *RoleStr);
		UAnimSequence* Seq = nullptr;
		if (FPackageName::DoesPackageExist(Pkg))
		{
			const FString Leaf = FPackageName::GetLongPackageAssetName(Pkg);
			Seq = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, *Leaf), nullptr, LOAD_Quiet | LOAD_NoWarn);
		}
		MetaHumanCache().Add(Role, Seq);
		return Seq;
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

UAnimSequence* AshfallBodyPose::ClipFor(ACharacter* Character, FName Role)
{
	if (Role.IsNone()) return nullptr;
	UAnimSequence* Resolved = UsesMetaHumanSkeleton(Character) ? MetaHumanClip(Role)
		: (UsesMannequinSkeleton(Character) ? MannequinClip(Role) : nullptr);
	return Resolved ? Resolved : Clip(Role);
}

float AshfallBodyPose::Length(FName Role, float Fallback)
{
	const UAnimSequence* Seq = Clip(Role);
	return Seq ? FMath::Max(.6f, float(Seq->GetPlayLength())) : Fallback;
}

float AshfallBodyPose::LengthFor(ACharacter* Character, FName Role, float Fallback)
{
	const UAnimSequence* Seq = ClipFor(Character, Role);
	return Seq ? FMath::Max(.6f, float(Seq->GetPlayLength())) : Fallback;
}

bool AshfallBodyPose::Apply(ACharacter* Character, const FAshfallBodyPoseRequest& R)
{
	UAshfallPeopleAnimInstance* Anim = AnimOf(Character);
	if (!Anim) return false;
	const FTransform Component = Character->GetMesh()->GetComponentTransform();
	FAshfallBodyOverride& B = Anim->BodyOverride;
	B.Clip = ClipFor(Character, R.Role);
	B.Time = R.Time;
	B.Weight = B.Clip ? R.Weight : 0.f;
	B.bUpperBodyOnly = R.bUpperBodyOnly;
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
