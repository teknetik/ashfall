#include "Game/AshfallNpc.h"

#include "Components/AudioComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Game/AshfallGameLog.h"
#include "Game/AshfallGameTypes.h"
#include "Game/AshfallSessionSubsystem.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallNpc)

AAshfallNpc::AAshfallNpc()
{
}

FString AAshfallNpc::GetNpcDisplayName() const
{
	if (const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this))
	{
		if (const FAshfallNpcDefinition* Definition = Session->FindNpcDefinition(NpcId))
		{
			return Definition->DisplayName;
		}
	}
	return NpcId.ToString();
}

FText AAshfallNpc::GetInteractionPrompt() const
{
	return FText::Format(NSLOCTEXT("Ashfall", "TalkTo", "Talk to {0}"), FText::FromString(GetNpcDisplayName()));
}

FVector AAshfallNpc::GetInteractionLocation() const
{
	return GetActorLocation() + FVector(0.f, 0.f, HeadHeight);
}

float AAshfallNpc::GetInteractionRadius() const
{
	// A hidden colonist (no character yet, or outside the ported ground) gives no prompt.
	return IsHidden() && !bInteractableWithoutMesh ? 0.f : InteractionRadius;
}

void AAshfallNpc::Interact(AAshfallCharacter* InteractInstigator)
{
	if (UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this))
	{
		Session->StartConversation(this);
	}
}

void AAshfallNpc::BeginPlay()
{
	if (PersonId.IsEmpty()) { PersonId = NpcId.ToString(); }
	if (DisplayNameFromBarks.IsEmpty()) { DisplayNameFromBarks = NpcId.ToString(); }
	Super::BeginPlay();
	if (!Mesh->GetSkeletalMeshAsset())
	{
		UE_LOG(LogAshfallGame, Log, TEXT("%s (%s) has no character mesh yet; hidden and not interactable."), *GetName(), *NpcId.ToString());
		if (bInteractableWithoutMesh) { SetActorHiddenInGame(false); }
	}
}

void AAshfallNpc::Speak(const FAshfallDialogueNode& Node)
{
	StopSpeaking();
	NotifyDialogueLine(Node.Id, Node.Text, Node.Mood);
	if (Node.VoiceAsset.IsNull())
	{
		return;
	}
	USoundBase* Sound = Cast<USoundBase>(Node.VoiceAsset.TryLoad());
	if (!Sound)
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("Voice %s for node %s was not found."), *Node.VoiceAsset.ToString(), *Node.Id);
		return;
	}
	// Dialogue voice: Unity NpcAgent source, 1.55 m, linear 1.5-14 m.
	Voice->SetRelativeLocation(FVector(0.f, 0.f, HeadHeight));
	Voice->AttenuationOverrides.FalloffDistance = 1250.f;
	Voice->SetSound(Sound);
	Voice->SetVolumeMultiplier(FMath::Clamp(VoiceGain, 0.f, 1.f));
	Voice->Play();
}

void AAshfallNpc::StopSpeaking()
{
	StopVoice();
}

bool AAshfallNpc::IsSpeaking() const
{
	return IsVoicePlaying();
}

void AAshfallNpc::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bFaceSpeaker)
	{
		return;
	}
	// Unity NpcAgent: turn the visual about world up toward the player (or cinematic look target) while talking, back after.
	float Target = 0.f;
	if (bTalking || HasLookAtTargetOverride())
	{
		if (HasLookAtTargetOverride())
		{
			FVector ToTarget = GetLookAtTargetOverride() - GetActorLocation();
			ToTarget.Z = 0.f;
			if (ToTarget.SizeSquared() > 25.f)
			{
				Target = FMath::FindDeltaAngleDegrees(float(GetActorRotation().Yaw) + VisualForwardYaw, float(ToTarget.Rotation().Yaw));
			}
		}
		else if (const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
		{
			FVector ToPlayer = Player->GetActorLocation() - GetActorLocation();
			ToPlayer.Z = 0.f;
			if (ToPlayer.SizeSquared() > 25.f)
			{
				Target = FMath::FindDeltaAngleDegrees(float(GetActorRotation().Yaw) + VisualForwardYaw, float(ToPlayer.Rotation().Yaw));
			}
		}
	}
	if (FMath::Abs(FMath::FindDeltaAngleDegrees(FacingNow, Target)) < .05f)
	{
		return;
	}
	const float Alpha = 1.f - FMath::Exp(-FaceTurnRate * DeltaSeconds);
	FacingNow += FMath::FindDeltaAngleDegrees(FacingNow, Target) * Alpha;
	SetFacingOffsetYaw(FacingNow);
}
