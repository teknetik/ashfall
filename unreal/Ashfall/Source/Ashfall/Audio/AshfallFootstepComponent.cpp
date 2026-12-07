#include "Audio/AshfallFootstepComponent.h"

#include "Audio/AshfallAudioSubsystem.h"
#include "Audio/AshfallMetaSoundBuilder.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/AshfallColliderSet.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/World.h"
#include "Game/AshfallSessionSubsystem.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Player/AshfallCharacter.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundWave.h"

UAshfallFootstepComponent::UAshfallFootstepComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	// After the character has moved and its pose is evaluated for this frame.
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
	Random.Initialize(int32(FPlatformTime::Cycles() & 0x7fffffff));
}

bool UAshfallFootstepComponent::SurfaceFromPhysicalSurface(EPhysicalSurface PhysicalSurface, EAshfallFootSurface& OutSurface)
{
	switch (PhysicalSurface)
	{
	case SurfaceType1: // Stone
		OutSurface = EAshfallFootSurface::Stone;
		return true;
	case SurfaceType2: // Sand
		OutSurface = EAshfallFootSurface::Sand;
		return true;
	case SurfaceType3: // Metal
		OutSurface = EAshfallFootSurface::Metal;
		return true;
	case SurfaceType4: // Wood
		OutSurface = EAshfallFootSurface::Wood;
		return true;
	case SurfaceType5: // Dirt -> Gravel footsteps
		OutSurface = EAshfallFootSurface::Gravel;
		return true;
	default:
		return false;
	}
}

EAshfallFootSurface UAshfallFootstepComponent::SurfaceUnderfoot(FString* OutHitPath) const
{
	const UAshfallAudioSubsystem* Audio = UAshfallAudioSubsystem::Get(this);
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	if (!Audio || !Character || !GetWorld()) return EAshfallFootSurface::Stone;
	const FAshfallFootstepModel& M = Audio->GetFootsteps();
	const float Half = Character->GetCapsuleComponent() ? Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.f;
	const FVector Feet = Character->GetActorLocation() - FVector(0, 0, Half);
	// Unity: a ray from 0.4 m above the feet, 1.2 m down, triggers ignored.
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallFootstep), false, Character);
	Params.bReturnPhysicalMaterial = true;
	if (!GetWorld()->LineTraceSingleByChannel(Hit, Feet + FVector(0, 0, 40), Feet - FVector(0, 0, 80), ECC_Visibility, Params))
	{
		return M.DefaultSurface;
	}

	if (const UPhysicalMaterial* PhysMat = Hit.PhysMaterial.Get())
	{
		EAshfallFootSurface PhysSurface = M.DefaultSurface;
		if (SurfaceFromPhysicalSurface(PhysMat->SurfaceType, PhysSurface))
		{
			if (OutHitPath) *OutHitPath = FString::Printf(TEXT("PhysMat:%s"), *PhysMat->GetName());
			return PhysSurface;
		}
	}

	const FVector UnityPoint = FAshfallUnitySpace::PositionToUnity(Hit.ImpactPoint);
	const AActor* HitActor = Hit.GetActor();
	if (!HitActor) return M.DefaultSurface;
	if (HitActor->IsA<AAshfallColliderSet>())
	{
		// Primitive colliders were merged into one actor: their names come back from the exported box table.
		if (OutHitPath) *OutHitPath = TEXT("(primitive collider)");
		return M.SurfaceFromBoxes(UnityPoint);
	}
	// Placed actors carry their Unity name and their scene path as tags (place_scene actor_tags).
	FString Best;
	for (const FName& Tag : HitActor->Tags)
	{
		const FString S = Tag.ToString();
		if (S.Contains(TEXT("/")) && S.Len() > Best.Len()) Best = S;
	}
	if (Best.IsEmpty())
	{
		for (const FName& Tag : HitActor->Tags)
		{
			const FString S = Tag.ToString();
			if (!S.Contains(TEXT(".")) && !S.IsEmpty()) { Best = S; break; }
		}
	}
	if (OutHitPath) *OutHitPath = Best;
	return Best.IsEmpty() ? M.DefaultSurface : M.SurfaceAtPath(Best, UnityPoint);
}

void UAshfallFootstepComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	UAshfallAudioSubsystem* Audio = UAshfallAudioSubsystem::Get(this);
	AAshfallCharacter* Character = Cast<AAshfallCharacter>(GetOwner());
	if (!Audio || !Character || !Audio->GetFootsteps().IsLoaded()) return;
	const FAshfallFootstepModel& M = Audio->GetFootsteps();

	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	const bool bPlay = !Session || !Session->IsModalOpen();

	USkeletalMeshComponent* Mesh = Character->GetMesh();
	if (!bBonesChecked && Mesh && Mesh->GetSkeletalMeshAsset())
	{
		bBonesChecked = true;
		bHasBones = Mesh->GetBoneIndex(FName(*M.LeftFootBone)) != INDEX_NONE && Mesh->GetBoneIndex(FName(*M.RightFootBone)) != INDEX_NONE;
	}
	float Left = -1.f, Right = -1.f;
	if (bHasBones && Mesh)
	{
		const float Half = Character->GetCapsuleComponent() ? Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.f;
		const float Floor = Character->GetActorLocation().Z - Half;
		Left = (Mesh->GetSocketLocation(FName(*M.LeftFootBone)).Z - Floor) / 100.f;
		Right = (Mesh->GetSocketLocation(FName(*M.RightFootBone)).Z - Floor) / 100.f;
		// A foot below the floor is still planted (sloped ground); never report "no bones" for it.
		Left = FMath::Max(0.f, Left);
		Right = FMath::Max(0.f, Right);
	}
	LastLeftHeight = Left;
	LastRightHeight = Right;
	bool bRunning = false;
	float LandScale = 1.f;
	const float Now = GetWorld()->GetTimeSeconds();
	const FAshfallFootContact::EEvent Event = Contact.Update(M, Now, DeltaTime, Character->IsGrounded(), bPlay, Character->GetGroundSpeed(), Left, Right, bRunning, LandScale);
	if (Event == FAshfallFootContact::EEvent::Land)
	{
		Play(SurfaceUnderfoot(&LastHit), 2, LandScale);
		++LandCount;
	}
	else if (Event == FAshfallFootContact::EEvent::Step)
	{
		++StepCount;
		Play(SurfaceUnderfoot(&LastHit), bRunning ? 1 : 0, 1.f);
	}
}

void UAshfallFootstepComponent::Play(EAshfallFootSurface Surface, int32 Gait, float Scale)
{
	UAshfallAudioSubsystem* Audio = UAshfallAudioSubsystem::Get(this);
	AAshfallCharacter* Character = Cast<AAshfallCharacter>(GetOwner());
	if (!Audio || !Character) return;
	FAshfallFootstepModel& M = Audio->GetFootstepsMutable();
	EAshfallFootSurface Used = Surface;
	const FAshfallFootstepSet* Set = nullptr;
	const TArray<FString>* Clips = M.Clips(Surface, Gait, Used, Set);
	if (!Clips) return;
	const int32 Index = M.PickIndex(Used, Gait, Clips->Num(), Random);
	if (Index < 0) return;
	const FString& Clip = (*Clips)[Index];
	const float Level = M.Level(Gait, Set, Scale, Character->IsFirstPerson(), Character->GetAimBlend() > 0.2f, Random);
	const float Pitch = M.Pitch(Random);
	LastSurface = Surface;
	LastClip = FPaths::GetBaseFilename(Clip);
	LastLevel = Level;
	if (USoundBase* Sound = Audio->LoadSound(Clip))
	{
		TArray<USoundWave*> Waves;
		if (USoundWave* Wave = Cast<USoundWave>(Sound))
		{
			Waves.Add(Wave);
		}
		// Plays MSS_Footstep when loaded (with Wave + Pitch/Volume params), or falls back to SoundWave directly.
		Audio->PlayMetaSound2D(EAshfallMetaSoundKind::Footstep, Sound, EAshfallAudioGroup::Effects, M.SourceVolume * Level, Pitch, Waves);
	}
}
