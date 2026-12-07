#include "Camera/AshfallSequenceDirector.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "CineCameraActor.h"
#include "Core/AshfallCommandLine.h"
#include "Engine/World.h"
#include "Game/AshfallGameLog.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "LevelSequence.h"
#include "LevelSequenceActor.h"
#include "LevelSequencePlayer.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "MovieScene.h"
#include "MovieSceneObjectBindingID.h"
#include "MovieSceneSequencePlaybackSettings.h"
#include "Player/AshfallCharacter.h"
#include "UI/AshfallSettings.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallSequenceDirector)

UAshfallSequenceDirector* UAshfallSequenceDirector::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAshfallSequenceDirector>() : nullptr;
}

bool UAshfallSequenceDirector::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UAshfallSequenceDirector::Deinitialize()
{
	if (ActivePlayer)
	{
		ActivePlayer->OnNativeFinished.Unbind();
		if (ActivePlayer->IsPlaying())
		{
			ActivePlayer->Stop();
		}
	}
	bBeatPlaying = false;
	CleanupPlaybackActors();
	if (BlendOutCamera)
	{
		BlendOutCamera->Destroy();
		BlendOutCamera = nullptr;
	}
	SavedViewTarget.Reset();
	Super::Deinitialize();
}

bool UAshfallSequenceDirector::EvaluateQaBypass(const FString& CommandLine, bool bAutomationTesting, bool bForceBypass)
{
	return bForceBypass
		|| bAutomationTesting
		|| CommandLine.Contains(TEXT("-athen-qa"), ESearchCase::IgnoreCase);
}

bool UAshfallSequenceDirector::ShouldBypassForQA() const
{
	return EvaluateQaBypass(FString(FCommandLine::Get()), GIsAutomationTesting, bForceBypassCinematics)
		|| FAshfallCommandLine::HasSwitch(TEXT("athen-qa"));
}

FSoftObjectPath UAshfallSequenceDirector::SequenceAssetPathForBeat(EAshfallStoryBeat Beat)
{
	switch (Beat)
	{
	case EAshfallStoryBeat::WardenIntro:
		return FSoftObjectPath(TEXT("/Game/Ashfall/Cinematics/LS_WardenIntro.LS_WardenIntro"));
	case EAshfallStoryBeat::SpanCollapse:
		return FSoftObjectPath(TEXT("/Game/Ashfall/Cinematics/LS_SpanCollapse.LS_SpanCollapse"));
	case EAshfallStoryBeat::WardenRescue:
		return FSoftObjectPath(TEXT("/Game/Ashfall/Cinematics/LS_WardenRescue.LS_WardenRescue"));
	default:
		return FSoftObjectPath();
	}
}

FString UAshfallSequenceDirector::SequenceIdForBeat(EAshfallStoryBeat Beat)
{
	switch (Beat)
	{
	case EAshfallStoryBeat::WardenIntro:
		return TEXT("WardenIntro");
	case EAshfallStoryBeat::SpanCollapse:
		return TEXT("SpanCollapse");
	case EAshfallStoryBeat::WardenRescue:
		return TEXT("WardenRescue");
	default:
		return TEXT("Unknown");
	}
}

TArray<EAshfallStoryBeat> UAshfallSequenceDirector::AllStoryBeats()
{
	return {
		EAshfallStoryBeat::WardenIntro,
		EAshfallStoryBeat::SpanCollapse,
		EAshfallStoryBeat::WardenRescue
	};
}

bool UAshfallSequenceDirector::TryParseStoryBeat(const FString& BeatName, EAshfallStoryBeat& OutBeat)
{
	const FString Trimmed = BeatName.TrimStartAndEnd();
	if (Trimmed.Equals(TEXT("WardenIntro"), ESearchCase::IgnoreCase) || Trimmed.Equals(TEXT("LS_WardenIntro"), ESearchCase::IgnoreCase))
	{
		OutBeat = EAshfallStoryBeat::WardenIntro;
		return true;
	}
	if (Trimmed.Equals(TEXT("SpanCollapse"), ESearchCase::IgnoreCase) || Trimmed.Equals(TEXT("LS_SpanCollapse"), ESearchCase::IgnoreCase))
	{
		OutBeat = EAshfallStoryBeat::SpanCollapse;
		return true;
	}
	if (Trimmed.Equals(TEXT("WardenRescue"), ESearchCase::IgnoreCase) || Trimmed.Equals(TEXT("LS_WardenRescue"), ESearchCase::IgnoreCase))
	{
		OutBeat = EAshfallStoryBeat::WardenRescue;
		return true;
	}
	return false;
}

bool UAshfallSequenceDirector::PlayBeatOnce(EAshfallStoryBeat Beat, bool bForce, float BlendOutSeconds)
{
	if (PlayedBeats.Contains(Beat))
	{
		return false;
	}
	return PlayBeat(Beat, bForce, BlendOutSeconds);
}

bool UAshfallSequenceDirector::PlayBeat(EAshfallStoryBeat Beat, bool bForce, float BlendOutSeconds)
{
	if (!bForce && ShouldBypassForQA())
	{
		UE_LOG(LogAshfallGame, Verbose, TEXT("SequenceDirector bypassed story beat %s for QA/testing."), *SequenceIdForBeat(Beat));
		return false;
	}

	if (IsBeatPlaying())
	{
		return false;
	}

	const FSoftObjectPath AssetPath = SequenceAssetPathForBeat(Beat);
	const FString PackageName = AssetPath.GetLongPackageName();
	if (PackageName.IsEmpty() || !FPackageName::DoesPackageExist(PackageName))
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("SequenceDirector could not find story beat package %s; continuing gameplay without blocking."), *PackageName);
		RestorePlayerCameraSmoothly(0.f);
		return false;
	}

	ULevelSequence* SequenceAsset = Cast<ULevelSequence>(AssetPath.TryLoad());
	if (!SequenceAsset)
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("SequenceDirector failed to load LevelSequence %s; continuing gameplay without blocking."), *AssetPath.ToString());
		RestorePlayerCameraSmoothly(0.f);
		return false;
	}

	return PlaySequenceAsset(SequenceAsset, Beat, bForce, BlendOutSeconds);
}

bool UAshfallSequenceDirector::PlaySequenceAsset(ULevelSequence* SequenceAsset, EAshfallStoryBeat Beat, bool bForce, float BlendOutSeconds)
{
	if (!bForce && ShouldBypassForQA())
	{
		return false;
	}

	if (IsBeatPlaying())
	{
		return false;
	}

	UWorld* World = GetWorld();
	if (!World || !SequenceAsset)
	{
		RestorePlayerCameraSmoothly(0.f);
		return false;
	}

	CleanupPlaybackActors();

	if (APlayerController* PC = World->GetFirstPlayerController())
	{
		SavedViewTarget = PC->GetViewTarget();
	}
	else
	{
		SavedViewTarget.Reset();
	}

	FMovieSceneSequencePlaybackSettings Settings;
	Settings.bAutoPlay = false;
	Settings.bPauseAtEnd = false;
	Settings.bDisableMovementInput = true;
	Settings.bDisableLookAtInput = true;
	Settings.bHideHud = false;
	Settings.FinishCompletionStateOverride = EMovieSceneCompletionModeOverride::ForceRestoreState;

	ALevelSequenceActor* OutActor = nullptr;
	ULevelSequencePlayer* Player = ULevelSequencePlayer::CreateLevelSequencePlayer(World, SequenceAsset, Settings, OutActor);
	if (!Player || !OutActor)
	{
		if (OutActor)
		{
			OutActor->Destroy();
		}
		UE_LOG(LogAshfallGame, Warning, TEXT("SequenceDirector failed to create ULevelSequencePlayer for beat %s; falling back to player camera."), *SequenceIdForBeat(Beat));
		RestorePlayerCameraSmoothly(0.f);
		return false;
	}

	ActivePlayer = Player;
	ActiveSequenceActor = OutActor;
	ActiveBeat = Beat;
	ActiveBlendOutSeconds = FMath::Max(0.f, BlendOutSeconds);
	bBeatPlaying = true;

	BindFallbackCameraIfNeeded(SequenceAsset);

	Player->OnNativeFinished.BindUObject(this, &UAshfallSequenceDirector::HandleSequenceFinished);
	OnBeatStarted.Broadcast(Beat);
	Player->Play();

	return true;
}

bool UAshfallSequenceDirector::SkipActiveBeat()
{
	if (!IsBeatPlaying())
	{
		return false;
	}

	FinishActiveBeat(/*bWasSkipped=*/true);
	return true;
}

bool UAshfallSequenceDirector::IsBeatPlaying() const
{
	if (!bBeatPlaying)
	{
		return false;
	}
	if (!ActivePlayer || !IsValid(ActivePlayer))
	{
		return false;
	}
	return ActivePlayer->IsPlaying();
}

void UAshfallSequenceDirector::HandleSequenceFinished()
{
	if (!bBeatPlaying)
	{
		return;
	}
	FinishActiveBeat(/*bWasSkipped=*/false);
}

void UAshfallSequenceDirector::FinishActiveBeat(bool bWasSkipped)
{
	const EAshfallStoryBeat CompletedBeat = ActiveBeat;
	const float BlendSeconds = ActiveBlendOutSeconds;

	UWorld* World = GetWorld();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;

	// Snapshot the active cinematic camera pose before Stop() tears down camera cuts so we can blend smoothly.
	bool bHaveCinePose = false;
	FMinimalViewInfo CinePose;
	if (PC && PC->PlayerCameraManager && BlendSeconds > KINDA_SMALL_NUMBER && !FAshfallSettings::Get().bReducedMotion)
	{
		AActor* ReturnTarget = PC->GetPawn() ? Cast<AActor>(PC->GetPawn()) : SavedViewTarget.Get();
		if (ReturnTarget && PC->GetViewTarget() != ReturnTarget)
		{
			CinePose = PC->PlayerCameraManager->GetCameraCacheView();
			bHaveCinePose = true;
		}
	}

	bBeatPlaying = false;

	if (ActivePlayer)
	{
		ActivePlayer->OnNativeFinished.Unbind();
		if (ActivePlayer->IsPlaying())
		{
			ActivePlayer->Stop();
		}
		ActivePlayer = nullptr;
	}

	CleanupPlaybackActors();

	if (bHaveCinePose && World && PC)
	{
		if (BlendOutCamera)
		{
			BlendOutCamera->Destroy();
			BlendOutCamera = nullptr;
		}
		FActorSpawnParameters SpawnParams;
		SpawnParams.ObjectFlags |= RF_Transient;
		SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		BlendOutCamera = World->SpawnActor<ACameraActor>(CinePose.Location, CinePose.Rotation, SpawnParams);
		if (BlendOutCamera)
		{
			if (UCameraComponent* CamComp = BlendOutCamera->GetCameraComponent(); CamComp && CinePose.FOV > 1.f)
			{
				CamComp->SetFieldOfView(CinePose.FOV);
			}
			BlendOutCamera->SetLifeSpan(BlendSeconds + 0.25f);
			PC->SetViewTargetWithBlend(BlendOutCamera, 0.f);
		}
	}

	RestorePlayerCameraSmoothly(BlendSeconds);

	PlayedBeats.Add(CompletedBeat);
	if (bWasSkipped)
	{
		OnBeatSkipped.Broadcast(CompletedBeat);
	}
	OnBeatFinished.Broadcast(CompletedBeat, bWasSkipped);
}

void UAshfallSequenceDirector::BindFallbackCameraIfNeeded(ULevelSequence* SequenceAsset)
{
	UWorld* World = GetWorld();
	if (!World || !SequenceAsset || !ActiveSequenceActor || !ActivePlayer)
	{
		return;
	}

	UMovieScene* MovieScene = SequenceAsset->GetMovieScene();
	if (!MovieScene)
	{
		return;
	}

	// If a sequence uses an empty/unbound possessable camera track (e.g., authored headlessly without spawnables),
	// bind a transient CineCameraActor so camera cut + 3D transform tracks still drive the viewport cleanly.
	const int32 PossessableCount = MovieScene->GetPossessableCount();
	for (int32 Index = 0; Index < PossessableCount; ++Index)
	{
		const FMovieScenePossessable& Possessable = MovieScene->GetPossessable(Index);
		const FMovieSceneObjectBindingID BindingId(UE::MovieScene::FRelativeObjectBindingID(Possessable.GetGuid()));
		if (ActivePlayer->GetBoundObjects(BindingId).Num() > 0)
		{
			continue;
		}

		const FString Name = Possessable.GetName();
		if (Name.Contains(TEXT("Camera"), ESearchCase::IgnoreCase) || PossessableCount == 1)
		{
			if (!FallbackCineCamera)
			{
				FActorSpawnParameters SpawnParams;
				SpawnParams.ObjectFlags |= RF_Transient;
				SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				FallbackCineCamera = World->SpawnActor<ACineCameraActor>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
			}
			if (FallbackCineCamera)
			{
				ActiveSequenceActor->SetBinding(BindingId, TArray<AActor*>{ FallbackCineCamera }, /*bAllowBindingsFromAsset=*/false);
			}
		}
	}
}

void UAshfallSequenceDirector::RestorePlayerCameraSmoothly(float BlendOutSeconds)
{
	UWorld* World = GetWorld();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (!PC)
	{
		SavedViewTarget.Reset();
		return;
	}

	AActor* ReturnTarget = PC->GetPawn() ? Cast<AActor>(PC->GetPawn()) : SavedViewTarget.Get();
	const float EffectiveBlend = FAshfallSettings::Get().bReducedMotion ? 0.f : FMath::Max(0.f, BlendOutSeconds);

	if (AAshfallCharacter* Character = Cast<AAshfallCharacter>(ReturnTarget))
	{
		Character->BlendToFollowCamera(EffectiveBlend, VTBlend_Cubic, 2.0f);
	}
	else if (ReturnTarget)
	{
		PC->SetViewTargetWithBlend(ReturnTarget, EffectiveBlend, VTBlend_Cubic, 2.0f, false);
	}

	SavedViewTarget.Reset();
}

void UAshfallSequenceDirector::CleanupPlaybackActors()
{
	if (ActiveSequenceActor)
	{
		ActiveSequenceActor->Destroy();
		ActiveSequenceActor = nullptr;
	}
	if (FallbackCineCamera)
	{
		FallbackCineCamera->Destroy();
		FallbackCineCamera = nullptr;
	}
}
