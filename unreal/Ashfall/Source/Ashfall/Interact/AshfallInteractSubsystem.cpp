#include "Interact/AshfallInteractSubsystem.h"

#include "Blueprint/WidgetLayoutLibrary.h"
#include "Camera/AshfallCinematicSubsystem.h"
#include "Characters/AshfallWardrobeComponent.h"
#include "Combat/AshfallCombatPlaces.h"
#include "Combat/AshfallDroid.h"
#include "Combat/AshfallDroidEncounter.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallCarryMounts.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallFieldOrderProgress.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallJobBoard.h"
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Interact/AshfallBermsActors.h"
#include "Interact/AshfallBermsWorldData.h"
#include "Interact/AshfallInteractActors.h"
#include "Interact/AshfallInteractHooks.h"
#include "Interact/AshfallInteractRules.h"
#include "UI/Anchor/AshfallAnchorDeviceApps.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Photo/AshfallPhotoCamera.h"
#include "Player/AshfallCharacter.h"
#include "Player/AshfallPlayerController.h"
#include "UI/AshfallInterfaceAudio.h"
#include "UI/Stations/AshfallGridWidget.h"
#include "UI/Stations/AshfallOverlayWidgets.h"
#include "UI/Stations/AshfallStations.h"
#include "UObject/UObjectIterator.h"

DEFINE_LOG_CATEGORY_STATIC(LogAshfallInteract, Log, All);

TFunction<bool(const UObject*, FName)> FAshfallInteractHooks::OpenFabricatorForNpc;

float FAshfallInteractHooks::PackSteadyScale(const UObject* WorldContext)
{
	const UAshfallInteractSubsystem* I = UAshfallInteractSubsystem::Get(WorldContext);
	return I && I->IsPackDown() ? I->Data().PackSteadyScale : 1.f;
}

float FAshfallInteractHooks::PackSpeedScale(const UObject* WorldContext)
{
	const UAshfallInteractSubsystem* I = UAshfallInteractSubsystem::Get(WorldContext);
	return I && I->IsPackDown() ? I->Data().PackSpeedBonus : 1.f;
}

bool FAshfallInteractHooks::PackDown(const UObject* WorldContext)
{
	const UAshfallInteractSubsystem* I = UAshfallInteractSubsystem::Get(WorldContext);
	return I && I->IsPackDown();
}

bool FAshfallInteractHooks::PackLocationUnity(const UObject* WorldContext, FVector& OutUnity)
{
	const UAshfallInteractSubsystem* I = UAshfallInteractSubsystem::Get(WorldContext);
	if (!I || !I->IsPackDown()) return false;
	OutUnity = FAshfallUnitySpace::PositionToUnity(I->PackGroundLocation());
	return true;
}

namespace
{
	/** Field Supply's rucksack (Unity PackDrop.groundPrefab FS_pack_rucksack; the pack stand's LOD0 mesh and material). */
	const TCHAR* PackMesh = TEXT("/Game/Ashfall/Ported/Meshes/SM_b6f3e917ce2daabcbba486d81f59eca7_n8702613611514126381.SM_b6f3e917ce2daabcbba486d81f59eca7_n8702613611514126381");
	const TCHAR* PackMaterial = TEXT("/Game/Ashfall/Ported/Materials/MI_141aada29032b04968fdb671343627f1_2100000.MI_141aada29032b04968fdb671343627f1_2100000");

	TSharedRef<FJsonObject> ObjectIn(const TSharedRef<FJsonObject>& Parent, const FString& Name)
	{
		const TSharedPtr<FJsonObject>* Existing = nullptr;
		if (Parent->TryGetObjectField(Name, Existing) && Existing && Existing->IsValid()) return Existing->ToSharedRef();
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		Parent->SetObjectField(Name, O);
		return O;
	}

	TArray<TSharedPtr<FJsonValue>> Vec3(const FVector& V)
	{
		return { MakeShared<FJsonValueNumber>(V.X), MakeShared<FJsonValueNumber>(V.Y), MakeShared<FJsonValueNumber>(V.Z) };
	}

	template <class T> T* First(UWorld* World)
	{
		for (TActorIterator<T> It(World); It; ++It) return *It;
		return nullptr;
	}
}

UAshfallInteractSubsystem* UAshfallInteractSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAshfallInteractSubsystem>() : nullptr;
}

bool UAshfallInteractSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UAshfallInteractSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
}

void UAshfallInteractSubsystem::Deinitialize()
{
	UnbindHooks();
	ClearPack();
	if (WornPackMesh.IsValid())
	{
		WornPackMesh->DestroyComponent();
		WornPackMesh.Reset();
	}
	bBunkHookBound = false;
	Super::Deinitialize();
}

TStatId UAshfallInteractSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAshfallInteractSubsystem, STATGROUP_Tickables);
}

UAshfallSessionSubsystem* UAshfallInteractSubsystem::Session() const
{
	return UAshfallSessionSubsystem::Get(GetWorld());
}

AAshfallCharacter* UAshfallInteractSubsystem::Player() const
{
	return Cast<AAshfallCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
}

void UAshfallInteractSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	const FAshfallInteractData& D = Data();
	if (!D.bLoaded)
	{
		UE_LOG(LogAshfallInteract, Warning, TEXT("interact.json not loaded (%s): the Lattice Jack, home and pack set-down are inert."), *D.Error);
	}
	SpawnMissingActors();
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	P.ObjectFlags |= RF_Transient;
	if (AAshfallPhotoCamera* Cam = InWorld.SpawnActor<AAshfallPhotoCamera>(AAshfallPhotoCamera::StaticClass(), FTransform::Identity, P))
	{
		Cam->MoveSpeed = D.PhotoMoveSpeed;
		Cam->FastMultiplier = D.PhotoFast;
		Cam->SlowMultiplier = D.PhotoSlow;
		Cam->MaxDistance = D.PhotoMaxDistance;
		Cam->CollisionRadius = D.PhotoCollisionRadius;
		Cam->ZoomStep = D.PhotoZoomStep;
		Cam->DefaultAperture = D.PhotoDefaultAperture;
		Cam->Supersample = FMath::Clamp(D.PhotoSupersample, 1, 4);
		Cam->FolderName = D.PhotoFolderName;
		PhotoCamera = Cam;
	}
	BindHooks();
	SyncJobPickups();
	bBegun = true;
}

void UAshfallInteractSubsystem::SpawnMissingActors()
{
	UWorld* World = GetWorld();
	const FAshfallInteractData& D = Data();
	if (!World || !D.bLoaded) return;
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	P.ObjectFlags |= RF_Transient;
	auto Spawn = [&](UClass* Class, const FAshfallInteractPose& Pose) -> AActor*
	{
		AActor* A = World->SpawnActor<AActor>(Class, FTransform(Pose.FacingRotator(), Pose.Location()), P);
		if (A) ++SpawnedFallback;
		return A;
	};
	if (!First<AAshfallLatticeJack>(World) && D.LatticePoint.bValid)
	{
		if (AAshfallLatticeJack* J = Cast<AAshfallLatticeJack>(Spawn(AAshfallLatticeJack::StaticClass(), D.LatticePoint)))
		{
			J->UnityPath = D.LatticePoint.Path;
			J->RangeMetres = D.LatticeRange;
		}
	}
	for (const FAshfallInteractTerminal& T : D.Terminals)
	{
		if (AAshfallLatticeTerminal::FindById(World, T.TerminalId)) continue;
		if (AAshfallLatticeTerminal* A = Cast<AAshfallLatticeTerminal>(Spawn(AAshfallLatticeTerminal::StaticClass(), T.Pose)))
		{
			A->UnityPath = T.Pose.Path;
			A->TerminalId = T.TerminalId;
			A->DisplayName = T.DisplayName;
			A->RequiredKeyId = T.RequiredKeyId;
			A->bConsumeKeyOnUnlock = T.bConsumeKeyOnUnlock;
			A->WakeUnity = T.Wake.bValid ? T.Wake.Position : T.Pose.Position;
			A->WakeYaw = T.Wake.bValid ? T.Wake.Yaw : T.Pose.Yaw;
		}
	}
	if (!First<AAshfallHomeLocker>(World) && D.Locker.Pose.bValid)
	{
		if (AAshfallHomeLocker* A = Cast<AAshfallHomeLocker>(Spawn(AAshfallHomeLocker::StaticClass(), D.Locker.Pose)))
		{
			A->UnityPath = D.Locker.Pose.Path; A->Prompt = D.Locker.Prompt; A->RangeMetres = D.Locker.Range;
		}
	}
	if (!First<AAshfallHomeBunk>(World) && D.Bunk.Pose.bValid)
	{
		if (AAshfallHomeBunk* A = Cast<AAshfallHomeBunk>(Spawn(AAshfallHomeBunk::StaticClass(), D.Bunk.Pose)))
		{
			A->UnityPath = D.Bunk.Pose.Path; A->Prompt = D.Bunk.Prompt; A->RangeMetres = D.Bunk.Range;
		}
	}
	if (!First<AAshfallHomeDoor>(World) && D.Door.bValid)
	{
		if (AAshfallHomeDoor* A = Cast<AAshfallHomeDoor>(Spawn(AAshfallHomeDoor::StaticClass(), D.DoorLocked.Pose.bValid ? D.DoorLocked.Pose : D.Door)))
		{
			A->UnityPath = D.Door.Path; A->Prompt = D.DoorLocked.Prompt; A->RangeMetres = D.DoorLocked.Range;
		}
	}
	if (!First<AAshfallCameraConfineZone>(World) && D.Zone.bValid)
	{
		if (AAshfallCameraConfineZone* A = Cast<AAshfallCameraConfineZone>(Spawn(AAshfallCameraConfineZone::StaticClass(), D.Zone)))
		{
			A->OriginUnity = D.Zone.Position; A->RotationUnity = D.Zone.Rotation;
			A->CenterUnity = D.ZoneCenter; A->SizeUnity = D.ZoneSize; A->ChestHeight = D.ChestHeight;
		}
	}
	if (!First<AAshfallJobTerminal>(World))
	{
		struct FJobTerminalPlacement { const TCHAR* Id; const TCHAR* Label; FVector UnityPos; };
		static const FJobTerminalPlacement Placements[] = {
			{ TEXT("job_terminal_01"), TEXT("Job Terminal 01"), FVector(10.0, 0.25, -13.55) },
			{ TEXT("job_terminal_02"), TEXT("Job Terminal 02"), FVector(8.0, 0.25, -13.55) },
			{ TEXT("job_terminal_03"), TEXT("Job Terminal 03"), FVector(6.0, 0.25, -13.55) },
		};
		for (const FJobTerminalPlacement& JT : Placements)
		{
			if (AAshfallJobTerminal* Term = World->SpawnActor<AAshfallJobTerminal>(
				AAshfallJobTerminal::StaticClass(),
				FTransform(FRotator(0.f, FAshfallUnitySpace::YawToUnreal(0.f), 0.f), FAshfallUnitySpace::PositionToUnreal(JT.UnityPos)),
				P))
			{
				Term->TerminalId = JT.Id;
				Term->TerminalLabel = JT.Label;
				Term->UnityPath = FString::Printf(TEXT("Courtyard/Job Terminals/%s"), JT.Label);
				++SpawnedFallback;
			}
		}
	}
	if (SpawnedFallback > 0)
	{
		UE_LOG(LogAshfallInteract, Log, TEXT("Spawned %d interaction actor(s) from interact.json (the level had none placed)."), SpawnedFallback);
	}

	const FAshfallBermsWorldData& B = FAshfallBermsWorldData::Get();
	if (B.bLoaded)
	{
		auto SpawnBerms = [&](UClass* Class, const FAshfallInteractPose& Pose) -> AActor*
		{
			AActor* A = World->SpawnActor<AActor>(Class, FTransform(Pose.FacingRotator(), Pose.Location()), P);
			if (A) ++SpawnedBerms;
			return A;
		};
		if (!First<AAshfallFieldDataSlate>(World))
		{
			for (const FAshfallBermsSlateDef& S : B.Slates)
			{
				if (!S.bActive) continue;
				if (AAshfallFieldDataSlate* A = Cast<AAshfallFieldDataSlate>(SpawnBerms(AAshfallFieldDataSlate::StaticClass(), S.Pose)))
				{
					A->UnityPath = S.Path; A->SlateId = S.SlateId;
					A->UnreadPrompt = S.UnreadPrompt; A->ReadPrompt = S.ReadPrompt;
					A->Prompt = S.Prompt; A->RangeMetres = S.Range;
					A->RefreshPrompt();
				}
			}
		}
		if (!First<AAshfallSurveyCairn>(World))
		{
			for (const FAshfallBermsCairnDef& C : B.Cairns)
			{
				if (!C.bActive) continue;
				if (AAshfallSurveyCairn* A = Cast<AAshfallSurveyCairn>(SpawnBerms(AAshfallSurveyCairn::StaticClass(), C.Pose)))
				{
					A->UnityPath = C.Path; A->CairnId = C.CairnId; A->DisplayName = C.DisplayName;
					A->SurveyRadius = C.SurveyRadius; A->ReadyPrompt = C.ReadyPrompt; A->SurveyedPrompt = C.SurveyedPrompt;
					A->Prompt = C.Prompt; A->RangeMetres = C.Range;
					A->RefreshPrompt();
				}
			}
		}
		if (!First<AAshfallLockedSalvageCache>(World))
		{
			for (const FAshfallBermsLockedCacheDef& C : B.LockedCaches)
			{
				if (!C.bActive) continue;
				if (AAshfallLockedSalvageCache* A = Cast<AAshfallLockedSalvageCache>(SpawnBerms(AAshfallLockedSalvageCache::StaticClass(), C.Pose)))
				{
					A->UnityPath = C.Path; A->CacheId = C.CacheId; A->DisplayName = C.DisplayName;
					A->LockType = C.LockType; A->LootTableId = C.LootTableId;
					A->RequiredItemId = C.RequiredItemId; A->RequiredItemCount = C.RequiredItemCount;
					A->RequiredCipherCode = C.RequiredCipherCode; A->PadlockHealthValue = C.PadlockHealth;
					A->RangeMetres = C.Range;
					A->ConfigureLock();
				}
			}
		}
		if (!First<AAshfallFreightPoint>(World))
		{
			for (const FAshfallBermsFreightPointDef& F : B.FreightPoints)
			{
				if (!F.bActive) continue;
				if (AAshfallFreightPoint* A = Cast<AAshfallFreightPoint>(SpawnBerms(AAshfallFreightPoint::StaticClass(), F.Pose)))
				{
					A->UnityPath = F.Path; A->Action = F.Action; A->TargetLabel = F.TargetLabel;
					A->Prompt = F.Prompt; A->RangeMetres = F.Range;
					A->RefreshState();
				}
			}
		}
		if (!First<AAshfallWorldNotice>(World))
		{
			for (const FAshfallBermsNoticeDef& N : B.Notices)
			{
				if (!N.bActive) continue;
				if (AAshfallWorldNotice* A = Cast<AAshfallWorldNotice>(SpawnBerms(AAshfallWorldNotice::StaticClass(), N.Pose)))
				{
					A->UnityPath = N.Path; A->Speaker = N.Speaker; A->Message = N.Message;
					A->Prompt = N.Prompt; A->RangeMetres = N.Range;
				}
			}
		}
		if (!First<AAshfallWardenRescuePoint>(World) && B.WardenRescue.bPresent && B.WardenRescue.bActive)
		{
			if (B.WardenRescue.DistressPost.Pose.bValid)
			{
				if (AAshfallWardenRescuePoint* A = Cast<AAshfallWardenRescuePoint>(SpawnBerms(AAshfallWardenRescuePoint::StaticClass(), B.WardenRescue.DistressPost.Pose)))
				{
					A->RescueRole = EWardenRescueRole::DistressPost;
					A->UnityPath = B.WardenRescue.DistressPost.Pose.Path;
					A->Prompt = B.WardenRescue.DistressPost.Prompt;
					A->RangeMetres = B.WardenRescue.DistressPost.Range;
					A->AttackersPath = B.WardenRescue.AttackersPath;
					A->Wave2AttackersPath = B.WardenRescue.Wave2AttackersPath;
					A->RequiredOrders = B.WardenRescue.RequiredOrders;
					A->RewardCredits = B.WardenRescue.RewardCredits;
					A->RewardRounds = B.WardenRescue.RewardRounds;
				}
			}
			for (const FAshfallBermsWardenDef& W : B.WardenRescue.Wardens)
			{
				if (AAshfallWardenRescuePoint* A = Cast<AAshfallWardenRescuePoint>(SpawnBerms(AAshfallWardenRescuePoint::StaticClass(), W.Pose)))
				{
					A->RescueRole = EWardenRescueRole::Warden;
					A->WardenIndex = W.Index;
					A->WardenName = W.Name;
					A->UnityPath = W.Path;
					A->Prompt = W.Prompt;
					A->RangeMetres = W.Range;
					A->AttackersPath = B.WardenRescue.AttackersPath;
					A->Wave2AttackersPath = B.WardenRescue.Wave2AttackersPath;
					A->RequiredOrders = B.WardenRescue.RequiredOrders;
				}
			}
			if (B.WardenRescue.FallenRifle.Pose.bValid)
			{
				if (AAshfallWardenRescuePoint* A = Cast<AAshfallWardenRescuePoint>(SpawnBerms(AAshfallWardenRescuePoint::StaticClass(), B.WardenRescue.FallenRifle.Pose)))
				{
					A->RescueRole = EWardenRescueRole::FallenRifle;
					A->UnityPath = B.WardenRescue.FallenRifle.Pose.Path;
					A->Prompt = B.WardenRescue.FallenRifle.Prompt;
					A->RangeMetres = B.WardenRescue.FallenRifle.Range;
					A->AttackersPath = B.WardenRescue.AttackersPath;
					A->Wave2AttackersPath = B.WardenRescue.Wave2AttackersPath;
					A->RewardCredits = B.WardenRescue.RewardCredits;
					A->RewardRounds = B.WardenRescue.RewardRounds;
				}
			}
		}
		if (SpawnedBerms > 0)
		{
			UE_LOG(LogAshfallInteract, Log, TEXT("Spawned %d Berms world interaction actor(s) from berms_world.json."), SpawnedBerms);
		}
	}
}

void UAshfallInteractSubsystem::BindHooks()
{
	TWeakObjectPtr<UAshfallInteractSubsystem> Weak(this);
	UAshfallGridWidget::FastTravel = [Weak](const UObject*, const FString& TerminalId, FString& OutWhy)
	{
		return Weak.IsValid() && Weak->FastTravelToTerminal(TerminalId, OutWhy);
	};
	UAshfallGridWidget::CombatBlock = [Weak](const UObject*)
	{
		return Weak.IsValid() && Weak->AnyDroidEngaged() ? FString(AshfallLatticeTerminal::CombatBlockedMessage) : FString();
	};
	UAshfallPhotoWidget::ApplyCamera = [](const UObject*, const AshfallStations::FAshfallPhotoControls&) {};   // the camera reads the panel each frame
	UAshfallPhotoWidget::Capture = [Weak](const UObject*, FString& OutPath)
	{
		AAshfallPhotoCamera* Cam = Weak.IsValid() ? Weak->GetPhotoCamera() : nullptr;
		return Cam && Cam->StartCapture(OutPath);
	};
	FAshfallInteractHooks::OpenFabricatorForNpc = [Weak](const UObject*, FName NpcId)
	{
		if (!Weak.IsValid()) return false;
		// Unity NpcAgent.workbench: Brann keeps the Salvage workbench, Torr the armour bench.
		const FString Want = NpcId == FName(TEXT("npc_brann")) ? TEXT("Salvage shop interior/Workbench station")
			: NpcId == FName(TEXT("npc_torr")) ? TEXT("Repairs armoury interior/Armour bench station") : TEXT("");
		if (Want.IsEmpty()) return false;
		for (const FAshfallInteractStation& S : Weak->Data().Stations)
		{
			if (!S.Path.Equals(Want)) continue;
			UAshfallSessionSubsystem* Session = Weak->Session();
			UAshfallStations* Stations = UAshfallStations::Get(Weak.Get());
			if (!Session || !Stations) return false;
			Session->CloseModal();
			return Stations->OpenFabricator(S.StationId, S.Title, S.Subtitle);
		}
		return false;
	};
	if (UAshfallSessionSubsystem* S = Session())
	{
		QaHandle = S->QaCommandExtensions.AddLambda([Weak](const FString& Name, const TSharedPtr<FJsonObject>& Args, bool& bHandled, FString& OutError)
		{
			if (!bHandled && Weak.IsValid() && Name.StartsWith(TEXT("dev.interact."))) bHandled = Weak->HandleCommand(Name, Args, OutError);
		});
		SnapshotHandle = S->QaSnapshotExtensions.AddLambda([Weak](const TSharedRef<FJsonObject>& Snapshot)
		{
			if (Weak.IsValid()) Weak->AppendSnapshot(Snapshot);
		});
		SavedHandle = S->GetCore().Saved.AddLambda([Weak](const FString& Reason)
		{
			// Unity GameSession.Rest: after the bunk the colonist gets up at the wake point.
			if (Weak.IsValid() && Reason == TEXT("rest") && Weak->Data().WakePoint.bValid)
			{
				Weak->WakeAt(Weak->Data().WakePoint.Position, Weak->Data().WakePoint.Yaw);
				Weak->LastWake = TEXT("bunk (rest)");
			}
		});
		CoreChangedHandle = S->GetCore().Changed.AddLambda([Weak]()
		{
			if (Weak.IsValid()) Weak->SyncJobPickups();
		});
		BindJobBoardCallbacks();
	}
}

void UAshfallInteractSubsystem::BindJobBoardCallbacks()
{
	UAshfallSessionSubsystem* S = Session();
	if (!S || !S->GetCore().IsReady()) return;
	FAshfallJobBoardModel* Jobs = S->GetCore().Jobs();
	if (!Jobs || Jobs == BoundJobBoard) return;
	BoundJobBoard = Jobs;
	TWeakObjectPtr<UAshfallInteractSubsystem> Weak(this);
	JobsChangedHandle = Jobs->Changed.AddLambda([Weak]()
	{
		if (Weak.IsValid()) Weak->SyncJobPickups();
	});
	JobAcceptedHandle = Jobs->JobAccepted.AddLambda([Weak](const FAshfallJobDefinition& Def)
	{
		if (!Weak.IsValid()) return;
		UAshfallSessionSubsystem* Sub = Weak->Session();
		if (Sub && Sub->GetCore().Journal())
		{
			Sub->GetCore().RebuildJournal();
			Sub->GetCore().Journal()->Track(TEXT("job:") + Def.Id);
		}
		if (!Def.EncounterHintFragment.IsEmpty())
		{
			if (AAshfallDroidEncounter* Enc = AAshfallDroidEncounter::FindByPath(Weak->GetWorld(), Def.EncounterHintFragment))
			{
				if (Enc->Cleared())
				{
					const AAshfallCharacter* Pl = Weak->Player();
					const float DistCm = Pl ? FVector::Dist(Pl->GetFeetLocation(), Enc->GetActorLocation()) : 100000.f;
					if (DistCm >= 5000.f)
					{
						Enc->ReformNow();
					}
				}
			}
		}
		Weak->SyncJobPickups();
	});
}

void UAshfallInteractSubsystem::UnbindHooks()
{
	UAshfallGridWidget::FastTravel = nullptr;
	UAshfallGridWidget::CombatBlock = nullptr;
	UAshfallPhotoWidget::ApplyCamera = nullptr;
	UAshfallPhotoWidget::Capture = nullptr;
	FAshfallInteractHooks::OpenFabricatorForNpc = nullptr;
	if (UAshfallSessionSubsystem* S = Session())
	{
		S->QaCommandExtensions.Remove(QaHandle);
		S->QaSnapshotExtensions.Remove(SnapshotHandle);
		S->GetCore().Saved.Remove(SavedHandle);
		S->GetCore().Changed.Remove(CoreChangedHandle);
		if (FAshfallJobBoardModel* Jobs = S->GetCore().Jobs(); Jobs && Jobs == BoundJobBoard)
		{
			Jobs->Changed.Remove(JobsChangedHandle);
			Jobs->JobAccepted.Remove(JobAcceptedHandle);
		}
		if (WrappedCharacter && InnerCapacity)
		{
			S->GetCore().Shop().CapacityFailure = InnerCapacity;
		}
	}
	WrappedCharacter = nullptr;
	InnerCapacity = nullptr;
	BoundJobBoard = nullptr;
	FAshfallCarryMounts::SlotSetDown = nullptr;
}

void UAshfallInteractSubsystem::Notify(const FString& Text, const FString& Speaker) const
{
	if (UAshfallSessionSubsystem* S = Session()) S->GetCore().Notify(Text, Speaker);
}

void UAshfallInteractSubsystem::Cue(const TCHAR* Name) const
{
	const FString N(Name);
	AshfallInterfaceAudio::Play(GetWorld(), N == TEXT("unavailable") ? EAshfallCue::Unavailable : N == TEXT("link") ? EAshfallCue::LatticeWaypoint : EAshfallCue::Confirmation);
}

// ---------------------------------------------------------------------------------------------------- travel and wake
void UAshfallInteractSubsystem::WakeAt(const FVector& UnityFeet, float UnityYaw, float UnityPitch)
{
	AAshfallCharacter* P = Player();
	if (!P) return;
	P->TeleportFeetTo(FAshfallUnitySpace::PositionToUnreal(UnityFeet));
	P->SetActorRotation(FRotator(0.f, FAshfallUnitySpace::YawToUnreal(UnityYaw), 0.f));
	P->SetViewAngles(UnityYaw, UnityPitch);
	++Wakes;
}

bool UAshfallInteractSubsystem::AnyDroidEngaged() const
{
	for (const AAshfallDroid* D : AAshfallDroid::ActiveIn(GetWorld()))
	{
		if (D && D->IsAliveDroid() && D->Engaged()) return true;
	}
	return false;
}

void UAshfallInteractSubsystem::SetLastTerminal(const FString& TerminalId)
{
	if (UAshfallSessionSubsystem* S = Session())
	{
		if (S->GetCore().LastTerminalId.Equals(TerminalId, ESearchCase::CaseSensitive)) return;
		S->GetCore().LastTerminalId = TerminalId;
		S->GetCore().MarkDirty();
	}
}

bool UAshfallInteractSubsystem::UnlockTerminal(const FString& TerminalId)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S || TerminalId.IsEmpty() || S->GetCore().UnlockedTerminals.Contains(TerminalId)) return false;
	S->GetCore().UnlockedTerminals.Add(TerminalId);
	S->GetCore().MarkDirty();
	S->GetCore().Changed.Broadcast();
	return true;
}

bool UAshfallInteractSubsystem::FastTravelToTerminal(const FString& TerminalId, FString& OutWhy)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S) { OutWhy = TEXT("No session."); return false; }
	FAshfallSessionCore& Core = S->GetCore();
	if (!AshfallLatticeTerminal::CanUseTerminal(AnyDroidEngaged(), OutWhy))
	{
		Notify(OutWhy, TEXT("Lattice Jack"));
		return false;
	}
	if (!Core.UnlockedTerminals.Contains(TerminalId))
	{
		OutWhy = TEXT("That Outer Berms relay is offline.");
		Notify(OutWhy, TEXT("Lattice Jack"));
		return false;
	}
	AAshfallLatticeTerminal* Term = AAshfallLatticeTerminal::FindById(GetWorld(), TerminalId);
	FVector Dest = FVector::ZeroVector;
	float Yaw = 0.f;
	bool bHave = false;
	if (Term) { Dest = Term->WakeUnity; Yaw = Term->WakeYaw; bHave = true; }
	else
	{
		for (AAshfallWardenWaystation* W : AAshfallWardenWaystation::AllIn(GetWorld()))
		{
			if (W && W->StationId == TerminalId) { Dest = W->RespawnUnity; Yaw = W->RespawnYaw; bHave = true; break; }
		}
	}
	if (!bHave)
	{
		OutWhy = TEXT("Relay coordinates unavailable.");
		Notify(OutWhy, TEXT("Lattice Jack"));
		return false;
	}
	WakeAt(Dest, Yaw);
	LastWake = TEXT("terminal ") + TerminalId;
	Core.SelectedDestination = AshfallLatticeTerminal::DestinationId(TerminalId);
	Core.bLinked = true;
	SetLastTerminal(TerminalId);
	Core.MarkDirty();
	Notify(TEXT("Lattice link complete — arrived at ") + AshfallLatticeTerminal::GridLabelForTerminal(TerminalId, Term ? Term->DisplayName : FString()) + TEXT("."), TEXT("Lattice Jack"));
	Cue(TEXT("link"));
	return true;
}

bool UAshfallInteractSubsystem::FastTravelToWard(AAshfallLatticeTerminal* From)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S) return false;
	FString Blocked;
	const FString Speaker = TEXT("Lattice Terminal");
	if (!AshfallLatticeTerminal::CanUseTerminal(AnyDroidEngaged(), Blocked))
	{
		Notify(Blocked, Speaker);
		Cue(TEXT("unavailable"));
		return false;
	}
	if (!Data().LatticePoint.bValid)
	{
		Notify(TEXT("Ward's Lattice Jack coordinates are unavailable."), Speaker);
		Cue(TEXT("unavailable"));
		return false;
	}
	WakeAt(Data().LatticePoint.Position, Data().LatticePoint.Yaw);
	LastWake = TEXT("ward lattice jack");
	FAshfallSessionCore& Core = S->GetCore();
	Core.SelectedDestination = AshfallLatticeTerminal::WardJackDestinationId;
	Core.bLinked = true;
	if (From && !From->TerminalId.IsEmpty()) SetLastTerminal(From->TerminalId);
	Core.MarkDirty();
	Notify(TEXT("Lattice link complete — arrived at Ward's Lattice Jack."), TEXT("Lattice Jack"));
	Cue(TEXT("link"));
	return true;
}

void UAshfallInteractSubsystem::ApplyContinueWake()
{
	if (bWakeChecked) return;
	UAshfallSessionSubsystem* S = Session();
	AAshfallCharacter* P = Player();
	if (!S || !P || !S->GetCore().bStarted || !P->HasActorBegunPlay()) return;
	bWakeChecked = true;
	FAshfallSessionCore& Core = S->GetCore();
	if (Core.HasSavedPlayerPose())
	{
		WakeAt(Core.SavedPlayerFeetUnity(), Core.SavedPlayerYawUnity(), Core.SavedPlayerPitchUnity());
		Core.MarkSavedPlayerPoseApplied();
		LastWake = TEXT("continue: exit");
		return;
	}
	Core.MarkSavedPlayerPoseApplied();
	// WardSaveGame.Continue: the last unlocked terminal first, else the bunk once leased and rested. A new game has neither.
	const FString TerminalId = AshfallLatticeTerminal::ResolveWakeTerminalId(Core.LastTerminalId, Core.UnlockedTerminals);
	if (AAshfallLatticeTerminal* T = TerminalId.IsEmpty() ? nullptr : AAshfallLatticeTerminal::FindById(GetWorld(), TerminalId))
	{
		WakeAt(T->WakeUnity, T->WakeYaw);
		LastWake = TEXT("continue: terminal ") + TerminalId;
		Notify(FString::Printf(TEXT("You wake at %s. Progress restored."), *T->DisplayName), TEXT("Ward"));
		return;
	}
	if (Core.HasFlag(FAshfallSessionCore::LeasedFlag) && Core.HasFlag(FAshfallSessionCore::RestedFlag) && Data().WakePoint.bValid)
	{
		WakeAt(Data().WakePoint.Position, Data().WakePoint.Yaw);
		LastWake = TEXT("continue: bunk");
	}
}

// ---------------------------------------------------------------------------------------------------- pack set-down
bool UAshfallInteractSubsystem::PackWorn() const
{
	const UAshfallSessionSubsystem* S = Session();
	const FAshfallCharacterModel* C = S ? S->GetCore().Character() : nullptr;
	return C && C->Equipped(TEXT("storage")) != NAME_None;
}

bool UAshfallInteractSubsystem::PlayerOutside() const
{
	const UAshfallPlayerCombat* C = UAshfallPlayerCombat::Find(GetWorld());
	return C && C->InBerms();
}

bool UAshfallInteractSubsystem::PlayerAlive() const
{
	const UAshfallPlayerCombat* C = UAshfallPlayerCombat::Find(GetWorld());
	return !C || C->IsAlive();
}

bool UAshfallInteractSubsystem::InPlay() const
{
	const UAshfallSessionSubsystem* S = Session();
	if (!S || S->IsModalOpen() || !S->GetCore().bStarted) return false;
	if (const UAshfallStations* St = UAshfallStations::Get(GetWorld()); St && St->IsPageOpen()) return false;
	const AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(UGameplayStatics::GetPlayerController(GetWorld(), 0));
	return PC && !PC->IsModalOpen();
}

float UAshfallInteractSubsystem::PackDistance() const
{
	const AAshfallCharacter* P = Player();
	if (!bPackDown || !P) return 0.f;
	return float(FVector2D(P->GetFeetLocation() - PackGround).Size()) / 100.f;
}

bool UAshfallInteractSubsystem::PackInReach() const
{
	return !bPackDown || PackDistance() <= Data().PackReach;
}

void UAshfallInteractSubsystem::WrapCapacity()
{
	UAshfallSessionSubsystem* S = Session();
	if (!S) return;
	FAshfallSessionCore& Core = S->GetCore();
	const void* Now = Core.Character();
	if (!Now || Now == WrappedCharacter) return;
	WrappedCharacter = Now;
	InnerCapacity = Core.Shop().CapacityFailure;
	TWeakObjectPtr<UAshfallInteractSubsystem> Weak(this);
	TFunction<FString(const TMap<FName, int32>&)> Inner = InnerCapacity;
	Core.Shop().CapacityFailure = [Weak, Inner](const TMap<FName, int32>& Projected) -> FString
	{
		// While the pack is down and out of reach nothing more goes into it (Unity PackDrop's wrapped capacity rule).
		if (Weak.IsValid() && Weak->bPackDown && !Weak->PackInReach())
		{
			TMap<FName, int32> NowCarried;
			if (UAshfallSessionSubsystem* S = Weak->Session())
			{
				for (const TPair<FName, int32>& C : S->GetCore().Shop().Carried()) NowCarried.Add(C.Key, C.Value);
			}
			if (AshfallPackDropRules::Adds(NowCarried, Projected))
			{
				return FString::Printf(TEXT("Your pack is on the ground %.0f m back. Pick it up (G) to carry more."), Weak->PackDistance());
			}
		}
		return Inner ? Inner(Projected) : FString();
	};
	// pouches on the pack (MOLLE, the frame) carry nothing while it is on the ground; belt kit still does
	FAshfallCarryMounts::SlotSetDown = [Weak](const FString& Slot) { return Weak.IsValid() && Weak->bPackDown && Slot == TEXT("storage"); };
}

void UAshfallInteractSubsystem::PressPackKey()
{
	if (bPackDown)
	{
		if (PackInReach()) PickUpPack(FString());
		else Notify(FString::Printf(TEXT("Your pack is %.0f m away. Go back to it to pick it up."), PackDistance()), TEXT("Pack"));
		return;
	}
	const FString Why = AshfallPackDropRules::Refusal(true, PackWorn(), PlayerOutside(), PlayerAlive());
	if (!Why.IsEmpty())
	{
		if (Why != TEXT("busy")) Notify(Why, TEXT("Pack"));
		return;
	}
	SetPackDown();
}

bool UAshfallInteractSubsystem::SetPackDown()
{
	AAshfallCharacter* P = Player();
	UAshfallSessionSubsystem* S = Session();
	if (bPackDown || !P || !S) return false;
	const FVector Behind = P->GetActorForwardVector() * -60.0;
	FVector At = P->GetFeetLocation() + Behind;
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(AshfallPackDrop), false, P);
	if (GetWorld()->LineTraceSingleByChannel(Hit, At + FVector(0, 0, 200), At - FVector(0, 0, 400), ECC_Visibility, Q)) At = Hit.ImpactPoint;
	FActorSpawnParameters Sp;
	Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Sp.ObjectFlags |= RF_Transient;
	AAshfallDroppedPack* Pack = GetWorld()->SpawnActor<AAshfallDroppedPack>(AAshfallDroppedPack::StaticClass(), FTransform(FRotator(0.f, P->GetActorRotation().Yaw + 160.f, 0.f), At), Sp);
	if (Pack)
	{
		Pack->RangeMetres = Data().PackReach;
		if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, PackMesh))
		{
			Pack->Mesh->SetStaticMesh(M);
			if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, PackMaterial)) Pack->Mesh->SetMaterial(0, Mat);
		}
		else
		{
			UE_LOG(LogAshfallInteract, Warning, TEXT("Pack set-down: the rucksack mesh is not imported (%s); the pack is an invisible site."), PackMesh);
		}
	}
	DroppedPack = Pack;
	PackGround = At;
	bPackDown = true;
	SyncWornPack();
	SavedWalk = P->WalkSpeed;
	SavedRun = P->RunSpeed;
	P->WalkSpeed = SavedWalk * Data().PackSpeedBonus;
	P->RunSpeed = SavedRun * Data().PackSpeedBonus;
	FAshfallSessionCore& Core = S->GetCore();
	if (Core.Character()) Core.Character()->NotifyInventoryReplaced();   // DirtyCarry
	if (!Core.HasFlag(AshfallPackDropRules::HelpFlag))
	{
		Core.SetFlag(AshfallPackDropRules::HelpFlag);
		Notify(TEXT("Pack set down: you move lighter and shoot steadier, but nothing more goes into it until you're back beside it. G or E picks it up."), TEXT("Pack"));
	}
	else Notify(TEXT("Pack set down."), TEXT("Pack"));
	return true;
}

void UAshfallInteractSubsystem::PickUpPack(const FString& NoticeText)
{
	if (!bPackDown) return;
	ClearPack();
	Notify(NoticeText.IsEmpty() ? FString(TEXT("Pack back on.")) : NoticeText, TEXT("Pack"));
}

void UAshfallInteractSubsystem::ClearPack()
{
	if (!bPackDown) return;
	bPackDown = false;
	if (DroppedPack.IsValid()) DroppedPack->Destroy();
	DroppedPack.Reset();
	if (AAshfallCharacter* P = Player())
	{
		if (SavedWalk > 0.f) P->WalkSpeed = SavedWalk;
		if (SavedRun > 0.f) P->RunSpeed = SavedRun;
	}
	if (UAshfallSessionSubsystem* S = Session())
	{
		if (S->GetCore().Character()) S->GetCore().Character()->NotifyInventoryReplaced();
	}
	SyncWornPack();
}

void UAshfallInteractSubsystem::SyncWornPack()
{
	AAshfallCharacter* P = Player();
	USkeletalMeshComponent* Body = P ? P->GetMesh() : nullptr;
	if (!P || !Body || !Body->GetSkeletalMeshAsset()) return;
	const bool bHasModularBackGear = P->IsUsingModularCharacter()
		&& P->GetWardrobe()
		&& P->GetWardrobe()->GetEquippedItem(EAshfallClothingSlot::BackGear) != nullptr;
	if (!WornPackMesh.IsValid() && PackWorn() && !bHasModularBackGear)
	{
		if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, PackMesh, nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(P, NAME_None, RF_Transient);
			Comp->SetStaticMesh(M);
			if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, PackMaterial, nullptr, LOAD_NoWarn | LOAD_Quiet))
			{
				Comp->SetMaterial(0, Mat);
			}
			Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Comp->SetGenerateOverlapEvents(false);
			Comp->SetCastShadow(true);
			Comp->SetCastHiddenShadow(true);
			const FName Bone = Body->GetBoneIndex(TEXT("Spine")) != INDEX_NONE ? FName(TEXT("Spine"))
				: (Body->GetBoneIndex(TEXT("Spine01")) != INDEX_NONE ? FName(TEXT("Spine01"))
				: (Body->GetBoneIndex(TEXT("spine_04")) != INDEX_NONE ? FName(TEXT("spine_04"))
				: (Body->GetBoneIndex(TEXT("spine_03")) != INDEX_NONE ? FName(TEXT("spine_03"))
				: (Body->GetBoneIndex(TEXT("spine_02")) != INDEX_NONE ? FName(TEXT("spine_02")) : NAME_None))));
			const FVector Anchor = Bone.IsNone() ? P->GetFeetLocation() + FVector(0.0, 0.0, 118.0) : Body->GetSocketLocation(Bone);
			const FTransform WorldXform(P->GetActorRotation() + FRotator(0.f, 180.f, 0.f), Anchor - P->GetActorForwardVector() * 19.0 + FVector(0.0, 0.0, -5.0));
			Comp->SetWorldTransform(WorldXform);
			Comp->AttachToComponent(Body, FAttachmentTransformRules::KeepWorldTransform, Bone);
			Comp->RegisterComponent();
			WornPackMesh = Comp;
		}
	}
	if (WornPackMesh.IsValid())
	{
		const UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(GetWorld());
		const bool bCineThirdPerson = Cine && Cine->IsActive() && !Cine->HidesPlayerBody();
		const bool bShow = !bHasModularBackGear && PackWorn() && !bPackDown && !P->IsBodyHidden()
			&& (!P->IsFirstPerson() || bCineThirdPerson || (PhotoCamera.IsValid() && PhotoCamera->IsActive()));
		if (WornPackMesh->IsVisible() != bShow) WornPackMesh->SetVisibility(bShow);
	}
	if (bHasModularBackGear)
	{
		if (USkeletalMeshComponent* BackComp = P->GetWardrobe()->GetSlotComponent(EAshfallClothingSlot::BackGear))
		{
			const bool bHideModularPack = bPackDown || P->IsBodyHidden();
			if ((BackComp->bHiddenInGame != 0) != bHideModularPack)
			{
				BackComp->SetHiddenInGame(bHideModularPack);
				BackComp->SetVisibility(!bHideModularPack, false);
			}
		}
	}
}

void UAshfallInteractSubsystem::EnsureBunkHook()
{
	if (bBunkHookBound) return;
	UAshfallStations* St = UAshfallStations::Get(GetWorld());
	if (!St) return;
	bBunkHookBound = true;
	TWeakObjectPtr<UAshfallInteractSubsystem> Weak(this);
	St->SetBunkOnScreen([Weak](FVector2D& OutMin, FVector2D& OutMax) -> bool
	{
		const UAshfallInteractSubsystem* Self = Weak.Get();
		UWorld* World = Self ? Self->GetWorld() : nullptr;
		const AAshfallHomeBunk* Bunk = World ? First<AAshfallHomeBunk>(World) : nullptr;
		const APlayerController* PC = World ? UGameplayStatics::GetPlayerController(World, 0) : nullptr;
		if (!Bunk || !PC || !Bunk->IsUsable()) return false;
		const float Scale = FMath::Max(0.01f, UWidgetLayoutLibrary::GetViewportScale(World));
		const FVector Origin = Bunk->GetActorLocation();
		const FVector Ext(50.0, 90.0, 42.0);
		FVector2D Min(TNumericLimits<float>::Max(), TNumericLimits<float>::Max());
		FVector2D Max(TNumericLimits<float>::Lowest(), TNumericLimits<float>::Lowest());
		int32 Hits = 0;
		for (int32 Ix : { -1, 1 })
		{
			for (int32 Iy : { -1, 1 })
			{
				for (int32 Iz : { -1, 1 })
				{
					FVector2D Screen;
					if (PC->ProjectWorldLocationToScreen(Origin + FVector(Ix * Ext.X, Iy * Ext.Y, Iz * Ext.Z), Screen, true))
					{
						const FVector2D Local = Screen / Scale;
						Min.X = FMath::Min(Min.X, Local.X);
						Min.Y = FMath::Min(Min.Y, Local.Y);
						Max.X = FMath::Max(Max.X, Local.X);
						Max.Y = FMath::Max(Max.Y, Local.Y);
						++Hits;
					}
				}
			}
		}
		if (Hits == 0) return false;
		OutMin = Min;
		OutMax = Max;
		return true;
	});
}

// ---------------------------------------------------------------------------------------------------- photo
bool UAshfallInteractSubsystem::OpenPhoto()
{
	if (!InPlay()) return false;
	UAshfallStations* St = UAshfallStations::Get(GetWorld());
	return St && St->OpenPhoto();
}

// ---------------------------------------------------------------------------------------------------- tick
void UAshfallInteractSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bBegun) return;
	AAshfallCharacter* P = Player();
	if (!P) return;
	ApplyContinueWake();
	WrapCapacity();
	EnsureBunkHook();

	// Pack: back inside the walls without it, the Wardens bring it in; no pack worn any more clears it.
	if (bPackDown && !PlayerOutside()) PickUpPack(TEXT("A Warden carried your pack in from the Berms. It's back on your shoulders."));
	else if (bPackDown && !PackWorn()) ClearPack();
	SyncWornPack();

	// Photo camera follows the photo page.
	UAshfallStations* St = UAshfallStations::Get(GetWorld());
	AAshfallPhotoCamera* Cam = PhotoCamera.Get();
	if (St && Cam)
	{
		if (St->IsPhotoOpen() && !Cam->IsActive())
		{
			UAshfallPhotoWidget* Panel = nullptr;
			for (TObjectIterator<UAshfallPhotoWidget> It; It; ++It)
			{
				if (It->GetWorld() == GetWorld() && It->IsVisible()) { Panel = *It; break; }
			}
			Cam->Begin(Panel);
		}
		else if (!St->IsPhotoOpen() && Cam->IsActive())
		{
			Cam->End();
			PhotoClosedFrame = GFrameCounter;
		}
	}

	APlayerController* PC = UGameplayStatics::GetPlayerController(GetWorld(), 0);
	if (PC && InPlay())
	{
		if (PC->WasInputKeyJustPressed(EKeys::G) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Right)) PressPackKey();
		if (PC->WasInputKeyJustPressed(EKeys::P) && GFrameCounter - PhotoClosedFrame > 2) OpenPhoto();
	}
}

// ---------------------------------------------------------------------------------------------------- QA
void UAshfallInteractSubsystem::AppendSnapshot(const TSharedRef<FJsonObject>& Snapshot) const
{
	const TSharedRef<FJsonObject> Out = ObjectIn(Snapshot, TEXT("interact"));
	UWorld* World = GetWorld();
	const UAshfallSessionSubsystem* S = Session();
	const AAshfallCharacter* P = Player();
	Out->SetBoolField(TEXT("dataLoaded"), Data().bLoaded);
	Out->SetNumberField(TEXT("spawnedFallback"), SpawnedFallback);
	Out->SetNumberField(TEXT("wakes"), Wakes);
	Out->SetStringField(TEXT("lastWake"), LastWake);

	const TSharedRef<FJsonObject> Lattice = MakeShared<FJsonObject>();
	const AAshfallLatticeJack* Jack = World ? First<AAshfallLatticeJack>(World) : nullptr;
	Lattice->SetBoolField(TEXT("jack"), Jack != nullptr);
	if (Jack) Lattice->SetArrayField(TEXT("jackPosition"), Vec3(FAshfallUnitySpace::PositionToUnity(Jack->GetActorLocation())));
	if (S)
	{
		const FAshfallSessionCore& C = S->GetCore();
		Lattice->SetBoolField(TEXT("linked"), C.bLinked);
		Lattice->SetStringField(TEXT("selectedDestination"), C.SelectedDestination);
		Lattice->SetStringField(TEXT("lastTerminalId"), C.LastTerminalId);
		TArray<TSharedPtr<FJsonValue>> Unlocked;
		for (const FString& T : C.UnlockedTerminals) Unlocked.Add(MakeShared<FJsonValueString>(T));
		Lattice->SetArrayField(TEXT("unlockedTerminals"), Unlocked);
	}
	const UAshfallStations* St = World ? UAshfallStations::Get(World) : nullptr;
	Lattice->SetBoolField(TEXT("gridOpen"), St && St->IsGridOpen());
	TArray<TSharedPtr<FJsonValue>> Terms;
	if (World)
	{
		for (TActorIterator<AAshfallLatticeTerminal> It(World); It; ++It)
		{
			const TSharedRef<FJsonObject> T = MakeShared<FJsonObject>();
			T->SetStringField(TEXT("id"), It->TerminalId);
			T->SetBoolField(TEXT("unlocked"), It->Unlocked());
			T->SetStringField(TEXT("prompt"), It->Prompt);
			T->SetArrayField(TEXT("position"), Vec3(FAshfallUnitySpace::PositionToUnity(It->GetActorLocation())));
			T->SetArrayField(TEXT("wake"), Vec3(It->WakeUnity));
			Terms.Add(MakeShared<FJsonValueObject>(T));
		}
	}
	Lattice->SetArrayField(TEXT("terminals"), Terms);
	Out->SetObjectField(TEXT("lattice"), Lattice);

	const TSharedRef<FJsonObject> Home = MakeShared<FJsonObject>();
	if (S)
	{
		const FAshfallSessionCore& C = S->GetCore();
		Home->SetBoolField(TEXT("leased"), C.HasFlag(FAshfallSessionCore::LeasedFlag));
		Home->SetBoolField(TEXT("stored"), C.HasFlag(FAshfallSessionCore::StoredFlag));
		Home->SetBoolField(TEXT("rested"), C.HasFlag(FAshfallSessionCore::RestedFlag));
	}
	if (const AAshfallHomeDoor* Door = World ? First<AAshfallHomeDoor>(World) : nullptr)
	{
		Home->SetBoolField(TEXT("doorLocked"), Door->Model.bLocked);
		Home->SetNumberField(TEXT("doorOpen"), Door->Model.OpenFraction);
		Home->SetNumberField(TEXT("leafYaw"), Door->LeafYaw());
		Home->SetBoolField(TEXT("leafTakenOver"), Door->HasLeaf());
		Home->SetBoolField(TEXT("leafCollider"), Door->HasLeafCollider());
		Home->SetBoolField(TEXT("leafColliderOn"), Door->LeafColliderOn());
	}
	if (const AAshfallCameraConfineZone* Zone = World ? First<AAshfallCameraConfineZone>(World) : nullptr) Home->SetBoolField(TEXT("insideZone"), Zone->IsInside());
	if (P)
	{
		Home->SetBoolField(TEXT("confined"), P->IsCameraConfined());
		Home->SetBoolField(TEXT("firstPerson"), P->IsFirstPerson());
	}
	if (const AAshfallHomeLocker* L = World ? First<AAshfallHomeLocker>(World) : nullptr) Home->SetBoolField(TEXT("lockerUsable"), L->IsUsable());
	if (const AAshfallHomeBunk* B = World ? First<AAshfallHomeBunk>(World) : nullptr) Home->SetBoolField(TEXT("bunkUsable"), B->IsUsable());
	Out->SetObjectField(TEXT("home"), Home);

	const TSharedRef<FJsonObject> Pack = MakeShared<FJsonObject>();
	Pack->SetBoolField(TEXT("down"), bPackDown);
	Pack->SetBoolField(TEXT("worn"), PackWorn());
	Pack->SetBoolField(TEXT("outside"), PlayerOutside());
	Pack->SetNumberField(TEXT("distance"), PackDistance());
	Pack->SetBoolField(TEXT("inReach"), PackInReach());
	if (bPackDown) Pack->SetArrayField(TEXT("ground"), Vec3(FAshfallUnitySpace::PositionToUnity(PackGround)));
	Pack->SetBoolField(TEXT("meshShown"), DroppedPack.IsValid() && DroppedPack->Mesh && DroppedPack->Mesh->GetStaticMesh() != nullptr);
	if (P) Pack->SetNumberField(TEXT("walkSpeed"), P->WalkSpeed / 100.f);
	Out->SetObjectField(TEXT("pack"), Pack);

	const TSharedRef<FJsonObject> Photo = MakeShared<FJsonObject>();
	Photo->SetBoolField(TEXT("open"), St && St->IsPhotoOpen());
	if (const AAshfallPhotoCamera* Cam = PhotoCamera.Get())
	{
		Photo->SetBoolField(TEXT("active"), Cam->IsActive());
		Photo->SetArrayField(TEXT("position"), Vec3(Cam->PositionUnity()));
		Photo->SetArrayField(TEXT("start"), Vec3(Cam->StartUnity()));
		Photo->SetNumberField(TEXT("yaw"), Cam->YawUnity());
		Photo->SetNumberField(TEXT("pitch"), Cam->PitchUnity());
		Photo->SetNumberField(TEXT("fovHorizontal"), Cam->AppliedFovHorizontal);
		Photo->SetBoolField(TEXT("depthOfField"), Cam->bDepthOfFieldApplied);
		Photo->SetBoolField(TEXT("capturing"), Cam->IsCapturing());
		Photo->SetNumberField(TEXT("captures"), Cam->Captures);
		Photo->SetStringField(TEXT("lastPath"), Cam->LastPath);
		Photo->SetStringField(TEXT("lastSupersampledPath"), Cam->LastSupersampledPath);
		Photo->SetStringField(TEXT("lastError"), Cam->LastError);
	}
	Out->SetObjectField(TEXT("photo"), Photo);

	const TSharedRef<FJsonObject> Berms = MakeShared<FJsonObject>();
	int32 Slates = 0, Cairns = 0, Caches = 0, FreightPts = 0, NoticesCount = 0, RescuePts = 0;
	int32 SlatesRead = 0, CairnsUsed = 0, CachesUnlocked = 0, CachesLooted = 0;
	if (World)
	{
		for (TActorIterator<AAshfallFieldDataSlate> It(World); It; ++It) { ++Slates; if (It->IsCollected()) ++SlatesRead; }
		for (TActorIterator<AAshfallSurveyCairn> It(World); It; ++It) { ++Cairns; if (It->IsSurveyed()) ++CairnsUsed; }
		for (TActorIterator<AAshfallLockedSalvageCache> It(World); It; ++It) { ++Caches; if (It->IsUnlocked()) ++CachesUnlocked; if (It->IsLooted()) ++CachesLooted; }
		for (TActorIterator<AAshfallFreightPoint> It(World); It; ++It) ++FreightPts;
		for (TActorIterator<AAshfallWorldNotice> It(World); It; ++It) ++NoticesCount;
		for (TActorIterator<AAshfallWardenRescuePoint> It(World); It; ++It) ++RescuePts;
	}
	Berms->SetBoolField(TEXT("dataLoaded"), FAshfallBermsWorldData::Get().bLoaded);
	Berms->SetNumberField(TEXT("spawnedBerms"), SpawnedBerms);
	Berms->SetNumberField(TEXT("slates"), Slates);
	Berms->SetNumberField(TEXT("cairns"), Cairns);
	Berms->SetNumberField(TEXT("lockedCaches"), Caches);
	Berms->SetNumberField(TEXT("freightPoints"), FreightPts);
	Berms->SetNumberField(TEXT("notices"), NoticesCount);
	Berms->SetNumberField(TEXT("wardenRescuePoints"), RescuePts);
	Berms->SetNumberField(TEXT("slatesRead"), SlatesRead);
	Berms->SetNumberField(TEXT("cairnsUsed"), CairnsUsed);
	Berms->SetNumberField(TEXT("cachesUnlocked"), CachesUnlocked);
	Berms->SetNumberField(TEXT("cachesLooted"), CachesLooted);
	Berms->SetNumberField(TEXT("mapDiscovered"), FAshfallWorldMap::Get().Found.Num());
	Out->SetObjectField(TEXT("bermsWorld"), Berms);

	int32 JobTerms = 0, JobPickups = 0;
	if (World)
	{
		for (TActorIterator<AAshfallJobTerminal> It(World); It; ++It) ++JobTerms;
		for (TActorIterator<AAshfallJobObjectivePickup> It(World); It; ++It) ++JobPickups;
	}
	Out->SetNumberField(TEXT("jobTerminals"), JobTerms);
	Out->SetNumberField(TEXT("jobPickups"), JobPickups);
}

void UAshfallInteractSubsystem::SyncJobPickups()
{
	UWorld* World = GetWorld();
	UAshfallSessionSubsystem* S = Session();
	if (!World || !S || !S->GetCore().IsReady() || !S->GetCore().Jobs()) return;
	BindJobBoardCallbacks();
	const FAshfallSessionCore& Core = S->GetCore();
	const FAshfallJobBoardModel* Jobs = Core.Jobs();

	TMap<FString, AAshfallJobObjectivePickup*> Existing;
	for (TActorIterator<AAshfallJobObjectivePickup> It(World); It; ++It)
	{
		if (IsValid(*It)) Existing.Add(It->JobId, *It);
	}

	TSet<FString> Wanted;
	for (const FAshfallActiveJobState& State : Jobs->ActiveJobs())
	{
		const FAshfallJobDefinition* Def = Jobs->Catalog().FindJob(State.Id);
		if (!Def || Def->Kind != EAshfallJobKind::AreaRetrieve || Def->RequiredItemId.IsNone()) continue;
		const int32 Have = Core.Shop().Quantity(Def->RequiredItemId);
		if (State.bPickupCollected || Have >= Def->RequiredItemCount) continue;
		Wanted.Add(Def->Id);
		if (Existing.Contains(Def->Id)) continue;

		FVector GroundUnity = Def->PickupUnityPos;
		FHitResult Hit;
		const FVector Top = FAshfallUnitySpace::PositionToUnreal(Def->PickupUnityPos + FVector(0.0, 4.0, 0.0));
		const FVector Bot = FAshfallUnitySpace::PositionToUnreal(Def->PickupUnityPos - FVector(0.0, 6.0, 0.0));
		if (World->LineTraceSingleByObjectType(Hit, Top, Bot, FCollisionObjectQueryParams(ECC_WorldStatic)))
		{
			GroundUnity = FAshfallUnitySpace::PositionToUnity(Hit.ImpactPoint);
		}
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		if (AAshfallJobObjectivePickup* Pickup = World->SpawnActor<AAshfallJobObjectivePickup>(
			AAshfallJobObjectivePickup::StaticClass(),
			FTransform(FRotator::ZeroRotator, FAshfallUnitySpace::PositionToUnreal(GroundUnity)),
			Params))
		{
			const FAshfallItemSpec* Spec = Core.Shop().Spec(Def->RequiredItemId);
			Pickup->JobId = Def->Id;
			Pickup->ItemId = Def->RequiredItemId;
			Pickup->ItemDisplayName = Spec && !Spec->Name.IsEmpty() ? Spec->Name : Def->RequiredItemId.ToString();
		}
	}

	for (TPair<FString, AAshfallJobObjectivePickup*>& Pair : Existing)
	{
		if (!Wanted.Contains(Pair.Key) && IsValid(Pair.Value))
		{
			Pair.Value->Destroy();
		}
	}
}

bool UAshfallInteractSubsystem::HandleCommand(const FString& Name, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	OutError.Reset();
	// Set-up helpers only; the checks use real input for everything the player does.
	if (Name == TEXT("dev.interact.unlockTerminal"))
	{
		FString Id = AshfallLatticeTerminal::DefaultWaystationId;
		if (Args.IsValid()) Args->TryGetStringField(TEXT("terminalId"), Id);
		UnlockTerminal(Id);
		return true;
	}
	if (Name == TEXT("dev.interact.primer"))
	{
		// Linn's housing roll needs the primer done ("primer, !flag:home_leased").
		if (UAshfallSessionSubsystem* S = Session()) S->GetCore().SetBermsStep(TEXT("Complete"));
		return true;
	}
	if (Name == TEXT("dev.interact.setFlag"))
	{
		FString Flag;
		if (Args.IsValid()) Args->TryGetStringField(TEXT("flag"), Flag);
		if (Flag.IsEmpty()) { OutError = TEXT("bad_args: missing flag"); return true; }
		if (UAshfallSessionSubsystem* S = Session()) S->SetFlag(Flag);
		return true;
	}
	if (Name == TEXT("dev.interact.completeOrder"))
	{
		FString OrderId = TEXT("order_scavenger_camp");
		if (Args.IsValid()) Args->TryGetStringField(TEXT("orderId"), OrderId);
		if (UAshfallSessionSubsystem* S = Session(); S && S->GetCore().Orders() && !OrderId.IsEmpty())
		{
			FAshfallFieldOrderProgress& Prog = S->GetCore().Orders()->Progress();
			FAshfallFieldOrderState State = Prog.Capture();
			if (!State.Completed.IsSet()) State.Completed.Emplace();
			State.Completed->AddUnique(OrderId);
			State.Index = FMath::Max(State.Index, 0);
			Prog.Restore(&State);
			S->GetCore().SetBermsStep(TEXT("Complete"));
			S->GetCore().Orders()->Evaluate();
		}
		return true;
	}
	if (Name == TEXT("dev.interact.wake"))
	{
		FString To;
		if (Args.IsValid()) Args->TryGetStringField(TEXT("to"), To);
		if (To == TEXT("bunk") && Data().WakePoint.bValid) { WakeAt(Data().WakePoint.Position, Data().WakePoint.Yaw); return true; }
		if (To == TEXT("jack") && Data().LatticePoint.bValid) { WakeAt(Data().LatticePoint.Position, Data().LatticePoint.Yaw); return true; }
		OutError = TEXT("bad_args: to must be bunk or jack");
		return true;
	}
	if (Name == TEXT("dev.interact.photoMove"))
	{
		AAshfallPhotoCamera* Cam = PhotoCamera.Get();
		if (!Cam || !Cam->IsActive()) { OutError = TEXT("unavailable: photo mode is not open"); return true; }
		double X = 0, Y = 0, V = 0, Sec = 1;
		if (Args.IsValid()) { Args->TryGetNumberField(TEXT("x"), X); Args->TryGetNumberField(TEXT("y"), Y); Args->TryGetNumberField(TEXT("vertical"), V); Args->TryGetNumberField(TEXT("seconds"), Sec); }
		Cam->QaMove(FVector2D(X, Y), float(V), float(Sec));
		return true;
	}
	OutError = TEXT("unknown_command: ") + Name;
	return true;
}
