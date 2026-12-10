#include "Companion/AshfallPip.h"

#include "AI/AshfallCrowdAIController.h"
#include "AI/AshfallStateTreeTasks.h"
#include "Combat/AshfallCombatFx.h"
#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallDroid.h"
#include "Combat/AshfallHealthComponent.h"
#include "Companion/AshfallPipBrainClient.h"

#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallShopModel.h"
#include "Weather/AshfallWeatherModel.h"
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallStashModel.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Navigation/CrowdFollowingComponent.h"
#include "Player/AshfallCharacter.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundBase.h"
#include "StateTree.h"
#include "Vehicles/AshfallCargoProgress.h"
#include "Vehicles/AshfallVehicleDirector.h"

using namespace AshfallPipRecovery;

TMulticastDelegate<void(const FString&, const FString&, float)> AAshfallPip::OnCaption;

namespace
{
	constexpr float PipCapsuleRadiusCm = 24.f;
	constexpr float PipCapsuleHalfHeightCm = 46.f;
	const TCHAR* PipStateTreePath = TEXT("/Game/Ashfall/AI/ST_PipCompanion.ST_PipCompanion");
	const TCHAR* OwnerKey = TEXT("pip");
	const TCHAR* BrushItem = TEXT("pip_contact_brush");
	const TCHAR* SpindleItem = TEXT("pip_knee_spindle");

	/** IAshfallPipWorld over real traces (Unity metres in, Unreal queries inside). */
	struct FTraceWorld : public IAshfallPipWorld
	{
		const UWorld* World = nullptr;
		FCollisionQueryParams Params;
		virtual bool Floor(const FVector& P, FVector& OutGround) const override
		{
			const FVector From = FAshfallUnitySpace::PositionToUnreal(P + FVector(0, .65, 0));
			FHitResult Hit;
			if (!World->LineTraceSingleByChannel(Hit, From, From - FVector(0, 0, 155), ECC_Visibility, Params) || Hit.ImpactNormal.Z <= .6f) return false;
			OutGround = FAshfallUnitySpace::PositionToUnity(Hit.ImpactPoint);
			return true;
		}
		virtual bool Occupied(const FVector& Feet) const override
		{
			// Capsule from .41 to 1.36 m sphere centres, radius .22 m.
			const FVector Centre = FAshfallUnitySpace::PositionToUnreal(Feet + FVector(0, (.41 + 1.36) * .5, 0));
			return World->OverlapBlockingTestByChannel(Centre, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeCapsule(22.f, (1.36f - .41f) * 50.f + 22.f), Params);
		}
		virtual bool CapsuleCast(const FVector& A, const FVector& Dir, float Distance) const override
		{
			const FVector From = FAshfallUnitySpace::PositionToUnreal(A + FVector(0, (.41 + 1.36) * .5, 0));
			const FVector To = From + FAshfallUnitySpace::DirectionToUnreal(Dir) * Distance * 100.f;
			FHitResult Hit;
			return World->SweepSingleByChannel(Hit, From, To, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeCapsule(22.f, (1.36f - .41f) * 50.f + 22.f), Params);
		}
	};
}

// ------------------------------------------------------------------ posts

AAshfallPipPost::AAshfallPipPost() { RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); }
FText AAshfallPipPost::GetInteractionPrompt() const { return Pip ? FText::FromString(Pip->PostPrompt(Kind)) : FText::GetEmpty(); }
FVector AAshfallPipPost::GetInteractionLocation() const { return Pip && Kind == EAshfallPipPostKind::Tray ? Pip->PostLocation(Kind) : GetActorLocation(); }
float AAshfallPipPost::GetInteractionRadius() const { return Pip && Pip->PostEnabled(Kind) ? Range : 0.f; }
void AAshfallPipPost::Interact(AAshfallCharacter*) { if (Pip) Pip->UsePost(Kind); }

// ------------------------------------------------------------------ actor

AAshfallPip::AAshfallPip(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	PrimaryActorTick.bCanEverTick = true;
	AIControllerClass = AAshfallCrowdAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;

	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCapsuleComponent* Capsule = GetCapsuleComponent();
	Capsule->InitCapsuleSize(PipCapsuleRadiusCm, PipCapsuleHalfHeightCm);
	Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Capsule->SetCollisionObjectType(ECC_Pawn);
	Capsule->SetCollisionResponseToAllChannels(ECR_Block);
	Capsule->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	Capsule->SetCanEverAffectNavigation(false);
	Capsule->SetMobility(EComponentMobility::Movable);

	if (USkeletalMeshComponent* CharacterMesh = GetMesh())
	{
		CharacterMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		CharacterMesh->SetHiddenInGame(true);
	}

	VisualRoot = CreateDefaultSubobject<USceneComponent>(TEXT("VisualRoot"));
	VisualRoot->SetupAttachment(Capsule);
	VisualRoot->SetRelativeLocation(FVector(0.f, 0.f, -PipCapsuleHalfHeightCm));
	VisualRoot->SetMobility(EComponentMobility::Movable);

	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->bOrientRotationToMovement = false;
		Move->bUseControllerDesiredRotation = false;
		Move->MaxStepHeight = 35.f;
		Move->SetWalkableFloorAngle(46.f);
		Move->MaxWalkSpeed = 690.f;
		Move->MaxAcceleration = 2800.f;
		Move->BrakingDecelerationWalking = 2400.f;
		Move->bUseRVOAvoidance = false;
		Move->SetMovementMode(MOVE_None);
	}
}

FVector AAshfallPip::GetFeetLocation() const
{
	return GetActorLocation() - FVector(0.f, 0.f, PipCapsuleHalfHeightCm);
}

void AAshfallPip::SetFeetLocation(const FVector& FeetUnreal)
{
	SetActorLocation(FeetUnreal + FVector(0.f, 0.f, PipCapsuleHalfHeightCm));
}

void AAshfallPip::SetFeetTransform(const FTransform& FeetTf)
{
	FTransform T = FeetTf;
	T.SetLocation(FeetTf.GetLocation() - FeetTf.GetRotation().RotateVector(FVector(0.f, 0.f, -PipCapsuleHalfHeightCm)));
	SetActorTransform(T);
}

void AAshfallPip::SetDockedMode(bool bDocked)
{
	bDockedCollisionMode = bDocked;
	if (UCapsuleComponent* Capsule = GetCapsuleComponent())
	{
		Capsule->SetCollisionEnabled(bDocked ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
	}
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		if (bDocked)
		{
			Move->StopMovementImmediately();
			if (Move->MovementMode != MOVE_None) { Move->SetMovementMode(MOVE_None); }
		}
		else if (Move->MovementMode != MOVE_Walking)
		{
			Move->SetMovementMode(MOVE_Walking);
		}
	}
	if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
	{
		if (bDocked)
		{
			AI->StopMovement();
			bCrowdMoveActive = false;
			CrowdStuck = 0.f;
			CrowdRetryAt = 0.f;
		}
		if (UCrowdFollowingComponent* Crowd = AI->GetCrowdFollowingComponent())
		{
			Crowd->SetCrowdSimulationState(bDocked ? ECrowdSimulationState::Disabled : ECrowdSimulationState::Enabled);
		}
	}
}

bool AAshfallPip::IsStateTreeActive() const
{
	const AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController());
	return AI && AI->IsStateTreeRunning();
}

FAshfallSessionCore* AAshfallPip::Core() const
{
	UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	return S ? &S->GetCore() : nullptr;
}

AAshfallCharacter* AAshfallPip::Player() const
{
	const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	return PC ? Cast<AAshfallCharacter>(PC->GetPawn()) : nullptr;
}

bool AAshfallPip::Has(const TCHAR* Flag) const { const FAshfallSessionCore* C = Core(); return C && C->HasFlag(Flag); }

void AAshfallPip::Record(const TCHAR* Receipt)
{
	if (FAshfallSessionCore* C = Core()) TryRecord(C->GetFlags(), Receipt, [C](const FString& R) { C->SetFlag(R); });
}

void AAshfallPip::Tell(const FString& Text) { if (FAshfallSessionCore* C = Core()) C->Notify(Text, TEXT("Pip · robot recovery")); }

bool AAshfallPip::Available() const
{
	const FAshfallSessionCore* C = Core();
	return C && C->bStarted && Player() && C->HasFlag(Trusted) && C->Device() && C->Device()->Online(Link);
}

bool AAshfallPip::Working() const
{
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	return Available() && S && !S->IsModalOpen();
}

TArray<FString> AAshfallPip::RadialNames() { return { TEXT("Assist"), TEXT("Stay"), TEXT("Guard"), TEXT("Attack"), TEXT("Recall"), TEXT("Any ideas?"), TEXT("Mount / Dismount Mule"), TEXT("Stealth Bomb") }; }

void AAshfallPip::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BuildModel();
}

void AAshfallPip::BuildModel()
{
	for (UStaticMeshComponent* C : PartComponents) if (C) C->DestroyComponent();
	for (UStaticMeshComponent* C : Struts) if (C) C->DestroyComponent();
	for (TPair<FName, TObjectPtr<USceneComponent>>& J : JointComponents) if (J.Value) J.Value->DestroyComponent();
	PartComponents.Reset(); Struts.Reset(); JointComponents.Reset();
	USceneComponent* ModelRoot = VisualRoot ? VisualRoot.Get() : RootComponent.Get();
	for (const FAshfallPipJoint& J : Joints)
	{
		USceneComponent* S = NewObject<USceneComponent>(this, NAME_None, RF_Transient);
		TObjectPtr<USceneComponent>* Parent = J.Parent.IsNone() ? nullptr : JointComponents.Find(J.Parent);
		S->SetupAttachment(Parent ? Parent->Get() : ModelRoot);
		S->SetRelativeTransform(J.Rest);
		S->RegisterComponent();
		JointComponents.Add(J.Name, S);
	}
	for (const FAshfallVehiclePart& P : Parts)
	{
		if (!P.Mesh) continue;
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		C->SetStaticMesh(P.Mesh);
		for (int32 I = 0; I < P.Materials.Num(); ++I) if (P.Materials[I]) C->SetMaterial(I, P.Materials[I]);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetMobility(EComponentMobility::Movable);
		TObjectPtr<USceneComponent>* J = P.Pivot.IsNone() ? nullptr : JointComponents.Find(P.Pivot);
		C->SetupAttachment(J ? J->Get() : ModelRoot);
		C->SetRelativeTransform(P.Relative);
		C->RegisterComponent();
		PartComponents.Add(C);
	}
	// Leg geometry in Unity space (the gait maths is Unity's).
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const TCHAR* S = Side == 0 ? TEXT("L") : TEXT("R");
		auto Rest = [this](const FString& Name) -> FVector
		{
			const FAshfallPipJoint* J = Joints.FindByPredicate([&](const FAshfallPipJoint& X) { return X.Name == FName(*Name); });
			return J ? FAshfallUnitySpace::PositionToUnity(J->Rest.GetLocation()) : FVector::ZeroVector;
		};
		Legs[Side].Thigh = Rest(FString(TEXT("Knee")) + S);
		Legs[Side].Shin = Rest(FString(TEXT("Ankle")) + S);
		Legs[Side].Pad = Rest(FString(TEXT("Sole")) + S);
		if (StrutMesh)
			for (const TCHAR* Hinge : { TEXT("Hip"), TEXT("Knee") })
			{
				TObjectPtr<USceneComponent>* J = JointComponents.Find(FName(FString(Hinge) + S));
				if (!J) continue;
				UStaticMeshComponent* Rod = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
				Rod->SetStaticMesh(StrutMesh);
				Rod->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Rod->SetupAttachment(J->Get());
				Rod->RegisterComponent();
				Struts.Add(Rod);
			}
	}
	Pose(true, 0, true);
}

void AAshfallPip::BeginPlay()
{
	Super::BeginPlay();
	if (UCapsuleComponent* Capsule = GetCapsuleComponent())
	{
		if (GetRootComponent() != Capsule)
		{
			Capsule->SetWorldTransform(GetActorTransform());
			SetRootComponent(Capsule);
		}
		if (VisualRoot && VisualRoot->GetAttachParent() != Capsule)
		{
			VisualRoot->AttachToComponent(Capsule, FAttachmentTransformRules::KeepRelativeTransform);
			VisualRoot->SetRelativeLocation(FVector(0.f, 0.f, -PipCapsuleHalfHeightCm));
		}
	}
	FString Json;
	if (FFileHelper::LoadFileToString(Json, *FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/pip_companion.json"))))
	{
		TSharedPtr<FJsonObject> O;
		if (FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), O) && O.IsValid())
		{
			auto Num = [&O](const TCHAR* K, float& V) { double D; if (O->TryGetNumberField(K, D)) V = float(D); };
			Num(TEXT("sightRange"), SightRange); Num(TEXT("guardRadius"), GuardRadius); Num(TEXT("attackLeash"), AttackLeash);
			Num(TEXT("commandRange"), CommandRange); Num(TEXT("inspectSeconds"), InspectSeconds); Num(TEXT("pulseRange"), PulseRange);
			Num(TEXT("pulseCooldown"), PulseCooldown); Num(TEXT("pulseDamage"), PulseDamage); Num(TEXT("stunSeconds"), StunSeconds);
			Num(TEXT("observationInterval"), ObservationInterval); Num(TEXT("lingerSeconds"), LingerSeconds);
			Num(TEXT("onlineRetrySeconds"), OnlineRetrySeconds); Num(TEXT("speechVolume"), SpeechVolume);
		}
	}
	if (FFileHelper::LoadFileToString(Json, *FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/Pip/lines.json")))) Lines.LoadJson(Json);
	Speaker = NewObject<UAudioComponent>(this, NAME_None, RF_Transient);
	Speaker->SetupAttachment(VisualRoot ? VisualRoot.Get() : RootComponent.Get());
	Speaker->bAutoActivate = false;
	Speaker->RegisterComponent();
	if (FMath::Abs(GetActorLocation().Z - FieldSeat.GetLocation().Z) < 25.f)
	{
		SetActorLocation(GetActorLocation() + FVector(0.f, 0.f, PipCapsuleHalfHeightCm));
	}
	CompanionValue.Restore(nullptr, FAshfallUnitySpace::PositionToUnity(GetFeetLocation()));
	if (FAshfallSessionCore* C = Core())
	{
		C->RegisterSaveSection(OwnerKey, {
			[this]() -> TSharedPtr<FJsonValue>
			{
				TSharedRef<FJsonObject> Obj = CompanionValue.Capture().ToJson();
				Obj->SetBoolField(TEXT("mountedOnHardpoint"), bMountedOnHardpoint);
				Obj->SetStringField(TEXT("mountedVehicleId"), MountedVehicle.IsValid() ? MountedVehicle->VehicleId : PendingMountedVehicleId);
				return MakeShared<FJsonValueObject>(Obj);
			},
			[this](const TSharedPtr<FJsonValue>& V)
			{
				bMountedOnHardpoint = false;
				MountedVehicle.Reset();
				PendingMountedVehicleId.Reset();
				const TSharedPtr<FJsonObject>* O = nullptr;
				if (V.IsValid() && V->TryGetObject(O) && O)
				{
					const FAshfallPipState S = FAshfallPipState::FromJson(*O);
					CompanionValue.Restore(&S, FAshfallUnitySpace::PositionToUnity(GetFeetLocation()));
					(*O)->TryGetBoolField(TEXT("mountedOnHardpoint"), bMountedOnHardpoint);
					(*O)->TryGetStringField(TEXT("mountedVehicleId"), PendingMountedVehicleId);
					if (bMountedOnHardpoint && !PendingMountedVehicleId.IsEmpty())
					{
						if (AAshfallVehicle* Found = AAshfallVehicle::FindById(GetWorld(), PendingMountedVehicleId))
						{
							if (Found->Model().HasPipBracket() && Found->Model().IsOwned())
							{
								MountedVehicle = Found;
								PendingMountedVehicleId.Reset();
							}
							else bMountedOnHardpoint = false;
						}
					}
				}
				else CompanionValue.Restore(nullptr, FAshfallUnitySpace::PositionToUnity(GetFeetLocation()));
				Enemy.Reset();
			} });
		C->RegisterMissionSource(OwnerKey, [this](TArray<FAshfallMission>& M) { AddMissions(M); });
		C->SnapshotContributors.Add(OwnerKey, [this](const TSharedRef<FJsonObject>& S) { S->SetObjectField(TEXT("pip"), NativeSnapshot()); });
		C->CommandHandlers.Add(OwnerKey, [this](const FString& Name, const TSharedPtr<FJsonObject>& Args, FString& OutError)
		{
			if (!Name.StartsWith(TEXT("dev.pip."))) return false;
			if (Name == TEXT("dev.pip.command"))
			{
				double Sel = -1;
				if (!Args.IsValid() || !Args->TryGetNumberField(TEXT("selection"), Sel)) { OutError = TEXT("bad_args: selection 0-6"); return true; }
				if (!CanCommand()) { OutError = TEXT("refused: not commandable"); return true; }
				CommitCommand(int32(Sel));
				return true;
			}
			if (Name == TEXT("dev.pip.trust"))
			{
				// QA setup: the paid freight receipt and every rescue receipt in order, then the Lattice link online.
				FAshfallSessionCore* Co = Core();
				Co->SetFlag(FAshfallCargoProgress::AcceptedFlag);
				Co->SetFlag(FAshfallCargoProgress::PaidFlag);
				for (const TCHAR* R : { Heard, Met, Brush, Stable, Loaded, Delivered, Spindle, Repaired, Trusted }) Record(R);
				FString Why;
				if (FAshfallLatticeModel* Device = Co->Device())
				{
					Device->Discover(Trusted);
					if (!Device->Installed(Link)) Device->TryInstall(Link, Why);
					if (!Device->TrySetEnabled(Link, true, Why)) OutError = TEXT("link_offline: ") + Why;
				}
				return true;
			}
			OutError = TEXT("unknown_command: ") + Name;
			return true;
		});
	}
	if (Director)
	{
		Director->RescueBedMass = [this]() { return BedMass(); };
		Director->RescueInHands = []() { return false; };
	}
	if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
	{
		AI->ConfigureCrowdAgent(2.0f, 220.f, 1, 0x7FFFFFFF);
		if (UStateTree* PipTree = LoadObject<UStateTree>(nullptr, PipStateTreePath, nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			AI->StartStateTreeAsset(PipTree);
		}
	}
}

void AAshfallPip::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Brain.IsValid()) { Brain->Cancel(); Brain.Reset(); }
	if (FAshfallSessionCore* C = Core())
	{
		C->UnregisterSaveSection(OwnerKey);
		C->UnregisterMissionSource(OwnerKey);
		C->SnapshotContributors.Remove(OwnerKey);
		C->CommandHandlers.Remove(OwnerKey);
	}
	Super::EndPlay(Reason);
}

// ------------------------------------------------------------------ speech

void AAshfallPip::Say(const FString& Group, bool bInterrupt)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (!Working() || (!bInterrupt && (Now < SpeakingUntil || Now - LastLocalAt < 10))) return;
	const FAshfallPipLine* L = Lines.Pick(Group, [](int32 N) { return FMath::RandRange(0, N - 1); });
	if (!L) return;
	LastLocalAt = Now;
	++LocalCount;
	// Audio path rule (contract section 5): Resources/PipVoice/<id> -> /Game/Ashfall/Ported/Audio/_Other/Resources/PipVoice/<id>,
	// falling back to ElevenLabs/PipLore/<id> for authored lore observations.
	const FString Asset = TEXT("/Game/Ashfall/Ported/Audio/_Other/Resources/PipVoice/") + L->Id + TEXT(".") + L->Id;
	USoundBase* Sound = LoadObject<USoundBase>(nullptr, *Asset, nullptr, LOAD_Quiet | LOAD_NoWarn);
	if (!Sound && L->Resource.StartsWith(TEXT("Assets/")))
	{
		const FSoftObjectPath AltPath = FAshfallDataLoader::AudioAssetPath(L->Resource);
		if (!AltPath.IsNull()) Sound = Cast<USoundBase>(AltPath.TryLoad());
	}
	if (!Sound)
	{
		const FString LoreAsset = TEXT("/Game/Ashfall/Ported/Audio/ElevenLabs/PipLore/") + L->Id + TEXT(".") + L->Id;
		Sound = LoadObject<USoundBase>(nullptr, *LoreAsset, nullptr, LOAD_Quiet | LOAD_NoWarn);
	}
	SayText(L->Text, Sound);
}

const TArray<AAshfallPip::FAshfallPipLoreCue>& AAshfallPip::LoreCues()
{
	static const TArray<FAshfallPipLoreCue> Cues = {
		{ TEXT("hill_tree"),       TEXT("lore_hill_tree"),       FVector(0.0, 0.0, 0.0),      10.f, nullptr,                       false },
		{ TEXT("node_07"),         TEXT("lore_node_07"),         FVector(12.3, 0.0, 30.95),   12.f, nullptr,                       false },
		{ TEXT("west_gate"),       TEXT("lore_west_gate"),       FVector(-63.0, 0.0, -2.0),   10.f, nullptr,                       false },
		{ TEXT("brann_salvage"),   TEXT("lore_brann_salvage"),   FVector(-20.65, 0.5, 15.7),  9.f,  nullptr,                       false },
		{ TEXT("torr_repairs"),    TEXT("lore_torr_repairs"),    FVector(24.25, 0.5, 8.4),    9.f,  nullptr,                       false },
		{ TEXT("ration_court"),    TEXT("lore_ration_court"),    FVector(20.4, 0.0, -38.95),  10.f, nullptr,                       false },
		{ TEXT("machine_depot"),   TEXT("lore_machine_depot"),   FVector(-120.0, 0.0, -15.0), 22.f, nullptr,                       false },
		{ TEXT("foreman_cradle"),  TEXT("lore_foreman_cradle"),  FVector(-140.0, 0.0, -25.0), 18.f, TEXT("freight:foreman_reviewed"), false },
		{ TEXT("tube_branch_09"),  TEXT("lore_tube_branch_09"),  FVector(-218.0, -1.0, 44.0), 16.f, nullptr,                       false },
		{ TEXT("relay_outpost"),   TEXT("lore_relay_outpost"),   FVector(-326.0, 0.5, 42.0),  18.f, nullptr,                       false },
		{ TEXT("caravan_ambush"),  TEXT("lore_caravan_ambush"),  FVector(-135.0, 0.0, -28.0), 16.f, nullptr,                       false },
		{ TEXT("cinderline"),      TEXT("lore_cinderline"),      FVector(-190.0, 0.0, -55.0), 22.f, nullptr,                       false },
		{ TEXT("bloomworks"),      TEXT("lore_bloomworks"),      FVector(-240.0, 0.0, 15.0),  22.f, nullptr,                       false },
		{ TEXT("conflict"),        TEXT("lore_conflict"),        FVector::ZeroVector,         0.f,  TEXT("freight:conflict"),        false },
		{ TEXT("listening"),       TEXT("lore_listening"),       FVector::ZeroVector,         0.f,  TEXT("freight:listening"),       false },
		{ TEXT("dust_storm"),      TEXT("lore_dust_storm"),      FVector::ZeroVector,         0.f,  nullptr,                       true  }
	};
	return Cues;
}

bool AAshfallPip::CheckLoreObservation(float Now)
{
	FAshfallSessionCore* C = Core();
	AAshfallCharacter* P = Player();
	if (!C || !P || !Working() || Enemy.IsSet() || CompanionValue.Chatter() <= 0 || AAshfallVehicle::Driven())
	{
		return false;
	}
	if (Now < SpeakingUntil || Now - LastLoreAt < 45.f)
	{
		return false;
	}
	const TArray<FAshfallPipLoreCue>& Cues = LoreCues();
	static const TArray<FVector> CuePositionsUe = [&Cues]()
	{
		TArray<FVector> Out;
		Out.Reserve(Cues.Num());
		for (const FAshfallPipLoreCue& Cue : Cues) Out.Add(FAshfallUnitySpace::PositionToUnreal(Cue.UnityPos));
		return Out;
	}();
	const FVector PlayerFeetUe = P->GetFeetLocation();
	const bool bStorm = FAshfallWeatherConditions::Visibility() < 0.75f;
	for (int32 I = 0; I < Cues.Num(); ++I)
	{
		const FAshfallPipLoreCue& Cue = Cues[I];
		const FString Flag = FString(TEXT("pip:lore:")) + Cue.Id;
		if (C->HasFlag(Flag)) continue;
		if (Cue.RequiredFlag && !C->HasFlag(Cue.RequiredFlag)) continue;
		if (Cue.bRequireStorm && !bStorm) continue;
		if (Cue.RadiusMetres > 0.f)
		{
			if (FVector::Dist2D(PlayerFeetUe, CuePositionsUe[I]) > Cue.RadiusMetres * 100.f) continue;
		}
		if (Lines.Pick(Cue.Group, [](int32 N) { return FMath::RandRange(0, N - 1); }))
		{
			C->SetFlag(Flag);
			LastLoreAt = Now;
			Say(Cue.Group, false);
			return true;
		}
	}
	return false;
}

void AAshfallPip::SayText(const FString& Text, USoundBase* Sound)
{
	LastText = Text;
	const float Seconds = Sound ? Sound->GetDuration() + .3f : FAshfallPipLines::TextSeconds(Text);
	SpeakingUntil = GetWorld()->GetTimeSeconds() + Seconds;
	OnCaption.Broadcast(TEXT("Pip"), Text, Seconds);
	if (Speaker)
	{
		Speaker->Stop();
		if (Sound) { Speaker->SetSound(Sound); Speaker->SetVolumeMultiplier(SpeechVolume); Speaker->Play(); }
	}
}

// ------------------------------------------------------------------ commands

namespace
{
	const TCHAR* OrderName(EAshfallPipOrder O)
	{
		switch (O) { case EAshfallPipOrder::Stay: return TEXT("Stay"); case EAshfallPipOrder::Guard: return TEXT("Guard"); case EAshfallPipOrder::Attack: return TEXT("Attack"); case EAshfallPipOrder::Sabotage: return TEXT("Sabotage"); default: return TEXT("Assist"); }
	}
}

bool AAshfallPip::IsMountedOn(const AAshfallVehicle* Vehicle) const
{
	return bMountedOnHardpoint && Vehicle && MountedVehicle.Get() == Vehicle;
}

bool AAshfallPip::TryMountOnVehicle(AAshfallVehicle* Vehicle, FString& OutMessage)
{
	if (!Available())
	{
		OutMessage = TEXT("Pip is not linked to the Lattice yet.");
		return false;
	}
	if (!Vehicle || !Vehicle->Model().IsOwned())
	{
		OutMessage = TEXT("You must own the Mule before mounting Pip.");
		return false;
	}
	if (!Vehicle->Model().HasPipBracket())
	{
		OutMessage = TEXT("Install a Pip Latch Cradle on the Mule rollbar first.");
		return false;
	}
	MountedVehicle = Vehicle;
	PendingMountedVehicleId.Reset();
	bMountedOnHardpoint = true;
	CompanionValue.Bump();
	Say(TEXT("dock"), true);
	if (FAshfallSessionCore* C = Core()) C->MarkDirty();
	OutMessage = FString::Printf(TEXT("Pip docked to %s's hardpoint."), *Vehicle->DisplayName);
	return true;
}

bool AAshfallPip::TryUnmountFromVehicle(FString& OutMessage)
{
	if (!bMountedOnHardpoint && !MountedVehicle.IsValid())
	{
		OutMessage = TEXT("Pip is not currently mounted on a Mule hardpoint.");
		return false;
	}
	AAshfallVehicle* Prev = MountedVehicle.Get();
	MountedVehicle.Reset();
	PendingMountedVehicleId.Reset();
	bMountedOnHardpoint = false;
	SetDockedMode(false);
	if (Prev)
	{
		SetFeetLocation(Prev->OriginTransform().TransformPosition(Prev->LeftExit));
	}
	else if (const AAshfallCharacter* P = Player())
	{
		SetFeetLocation(P->GetFeetLocation() + P->GetActorRightVector() * 85.f);
	}
	CompanionValue.Bump();
	Say(TEXT("recall"), true);
	if (FAshfallSessionCore* C = Core()) C->MarkDirty();
	OutMessage = TEXT("Pip unmounted from Mule hardpoint.");
	return true;
}

void AAshfallPip::CommitCommand(int32 Selection, const TOptional<FVector>& GuardPoint, const FString& EnemyName)
{
	const FVector Here = FAshfallUnitySpace::PositionToUnity(GetFeetLocation());
	const FString Group = [&]()
	{
		switch (Selection)
		{
		case 0: bStealthSabotage = false; return CompanionValue.Command(CanCommand(), EAshfallPipOrder::Assist, Here);
		case 1: bStealthSabotage = false; return CompanionValue.Command(CanCommand(), EAshfallPipOrder::Stay, Here);
		case 2: bStealthSabotage = false; return CompanionValue.Command(CanCommand(), EAshfallPipOrder::Guard, GuardPoint.Get(Here));
		case 3: bStealthSabotage = false; return CompanionValue.Command(CanCommand(), EAshfallPipOrder::Attack, Here, EnemyName, !EnemyName.IsEmpty());
		case 4: bStealthSabotage = false; return CompanionValue.Recall(CanCommand());
		default: return FString();
		}
	}();
	if (Selection == 5 && CanCommand())
	{
		CompanionValue.Bump();
		const FAshfallSessionCore* C = Core();
		const FAshfallMission* T = C && C->Journal() ? C->Journal()->Tracked() : nullptr;
		const bool bLead = T && T->IsActive() && !T->Objective.IsEmpty() && !T->Id.StartsWith(TEXT("robot:pip:"));
		if (!bLead) Say(TEXT("nothing"), true);
		else
		{
			if (!Brain.IsValid() && FAshfallPipBrainClient::Enabled()) Brain = MakeShared<FAshfallPipBrainClient>();
			TArray<FAshfallPipObservation> Choices;
			FAshfallPipObservation& O = Choices.AddDefaulted_GetRef();
			O.Id = T->Id; O.Action = TEXT("inspect"); O.Mission = T->Id; O.Objective = T->Objective;
			O.Facts = FString::Printf(TEXT("Tracked mission %s. Current objective: %s"), *T->Title, *T->Objective);
			const int32 Asked = CompanionValue.Revision();
			TWeakObjectPtr<AAshfallPip> Self(this);
			const bool bStarted = Brain.IsValid() && Brain->Decide(OrderName(CompanionValue.Order()), true, Choices,
				[Self, Choices, Asked](TOptional<FAshfallPipBrainAnswer> Answer)
				{
					AAshfallPip* P = Self.Get();
					if (!P || P->CompanionValue.Revision() != Asked) return;
					int32 Index = INDEX_NONE;
					if (Answer.IsSet() && AshfallPipPolicy::ValidAnswer(&Answer.GetValue(), Choices, Index)) P->SayText(Answer->Text, nullptr);
					else P->LocalHint();
				});
			if (!bStarted) LocalHint();
		}
	}
	else if (Selection == 6 && CanCommand())
	{
		FString Msg;
		if (bMountedOnHardpoint)
		{
			TryUnmountFromVehicle(Msg);
		}
		else
		{
			AAshfallVehicle* Best = nullptr;
			float BestDist = 1200.f;
			const FVector RefLoc = Player() ? Player()->GetFeetLocation() : GetFeetLocation();
			for (const TCHAR* Id : { TEXT("personal_mule"), TEXT("yard_mule") })
			{
				AAshfallVehicle* Cand = AAshfallVehicle::FindById(GetWorld(), Id);
				if (Cand && Cand->Model().IsOwned() && Cand->Model().HasPipBracket())
				{
					const float D = FVector::Dist(RefLoc, Cand->OriginTransform().GetLocation());
					if (D <= BestDist) { BestDist = D; Best = Cand; }
				}
			}
			if (Best) TryMountOnVehicle(Best, Msg);
			else Msg = TEXT("No owned Mule with a Pip docking bracket within 12 m.");
		}
		if (FAshfallSessionCore* C = Core(); C && !Msg.IsEmpty()) C->Notify(Msg, TEXT("Pip"));
	}
	else if (Selection == 7 && CanCommand())
	{
		FString Msg;
		if (IsChargeArmed())
		{
			DetonateBreachCharge(Msg);
		}
		else if (GuardPoint.IsSet())
		{
			CommitStealthSabotage(GuardPoint.GetValue(), Msg);
		}
		else if (const AAshfallCharacter* P = Player())
		{
			const APlayerController* PC = Cast<APlayerController>(P->GetController());
			const FVector CamLoc = (PC && PC->PlayerCameraManager) ? PC->PlayerCameraManager->GetCameraLocation() : (P->GetActorLocation() + FVector(0.0, 0.0, 65.0));
			const FVector CamDir = (PC && PC->PlayerCameraManager) ? PC->PlayerCameraManager->GetCameraRotation().Vector() : P->GetActorForwardVector();
			const FVector End = CamLoc + CamDir * (FAshfallTacticalRules::SabotageMaxRangeM * 100.f);
			FHitResult Hit;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallPipRadialBomb), false, P);
			const FVector TargetUe = GetWorld()->LineTraceSingleByChannel(Hit, CamLoc, End, ECC_Visibility, Params) ? Hit.ImpactPoint : End;
			CommitStealthSabotage(FAshfallUnitySpace::PositionToUnity(TargetUe), Msg);
		}
	}
	if (!Group.IsEmpty()) Say(Group, true);
	if (FAshfallSessionCore* C = Core()) C->SaveNow(TEXT("Pip command"));
}

bool AAshfallPip::CommitStealthSabotage(const FVector& TargetUnity, FString& OutMessage)
{
	if (!CanCommand())
	{
		OutMessage = TEXT("Pip cannot take field orders right now.");
		return false;
	}
	FAshfallSessionCore* C = Core();
	if (!C || !C->IsReady())
	{
		OutMessage = TEXT("Session not ready.");
		return false;
	}
	if (C->Shop().Quantity(FName(TEXT("pip_breach_charge"))) < 1)
	{
		OutMessage = TEXT("Need a Pip Breach Charge in your pack (craft at Salvage Workbench).");
		return false;
	}
	FString IgnoredReason;
	if (!C->Shop().TryApply({ { FName(TEXT("pip_breach_charge")), -1 } }, 0, IgnoredReason))
	{
		OutMessage = TEXT("Could not equip breach charge.");
		return false;
	}
	if (bMountedOnHardpoint)
	{
		FString Ignored;
		TryUnmountFromVehicle(Ignored);
	}
	bStealthSabotage = true;
	SabotageTargetUnity = TargetUnity;
	Enemy.Reset();
	const FString Group = CompanionValue.Command(true, EAshfallPipOrder::Sabotage, TargetUnity);
	if (!Group.IsEmpty()) Say(Group, true);
	OutMessage = TEXT("Pip slipping in quietly to plant a breach charge...");
	C->Notify(OutMessage, TEXT("Pip"));
	return true;
}

bool AAshfallPip::DetonateBreachCharge(FString& OutMessage)
{
	if (!bChargeArmed)
	{
		OutMessage = TEXT("No armed breach charge.");
		return false;
	}
	bChargeArmed = false;
	ChargeFuseRemaining = 0.f;
	const FAshfallSessionCore* C = Core();
	const float EngSkill = (C && C->Character()) ? C->Character()->Stat(TEXT("engineering")) : 30.f;
	const float BaseDmg = FAshfallTacticalRules::SabotageDamage(EngSkill);
	const FVector BlastUe = FAshfallUnitySpace::PositionToUnreal(ChargePosUnity) + FVector(0.0, 0.0, 60.0);
	AAshfallCombatFx::Sparks(GetWorld(), BlastUe, FVector::UpVector, FLinearColor(4.5f, 1.8f, 0.45f), 28);
	AAshfallCombatFx::Flash(GetWorld(), BlastUe, FLinearColor(4.0f, 1.5f, 0.35f), 120.f, .45f);
	int32 Hits = 0;
	for (AAshfallDroid* Droid : AAshfallDroid::ActiveIn(GetWorld()))
	{
		if (!Droid || !Droid->IsAliveDroid()) continue;
		const float DistM = FVector::Dist2D(
			FVector(ChargePosUnity.X, ChargePosUnity.Z, 0.0),
			FVector(Droid->GetUnityPos().X, Droid->GetUnityPos().Z, 0.0));
		if (DistM <= FAshfallTacticalRules::SabotageBlastRadiusM)
		{
			const float Falloff = 1.f - 0.45f * (DistM / FAshfallTacticalRules::SabotageBlastRadiusM);
			if (UAshfallHealthComponent* H = Droid->GetHealth())
			{
				Droid->MarkCriticalHit();
				H->Damage(BaseDmg * Falloff, Droid->WeakPointCentre());
				Droid->ClearCriticalMark();
			}
			if (Droid->IsAliveDroid())
			{
				Droid->ApplyEmp(FAshfallTacticalRules::SabotageStunSeconds, 0.35f, 4.f);
			}
			++Hits;
		}
	}
	OutMessage = Hits > 0
		? FString::Printf(TEXT("Breach charge detonated — %d %s caught in the blast!"), Hits, Hits == 1 ? TEXT("threat") : TEXT("threats"))
		: TEXT("Breach charge detonated.");
	if (FAshfallSessionCore* MutableCore = Core())
	{
		MutableCore->Notify(OutMessage, TEXT("Pip"));
	}
	return true;
}

void AAshfallPip::LocalHint()
{
	// Offline hint: the tracked mission's actual objective, no inferred mechanics (C# LocalHint).
	const FAshfallSessionCore* C = Core();
	const FAshfallMission* T = C && C->Journal() ? C->Journal()->Tracked() : nullptr;
	if (T && T->IsActive() && !T->Objective.IsEmpty() && !T->Id.StartsWith(TEXT("robot:pip:"))) SayText(TEXT("Our next lead: ") + T->Objective, nullptr);
	else Say(TEXT("nothing"), true);
}

void AAshfallPip::SenseThreats()
{
	AAshfallCharacter* P = Player();
	if (!P || !Threats) return;
	const FVector PlayerAt = FAshfallUnitySpace::PositionToUnity(P->GetFeetLocation());
	if (Enemy)
	{
		const bool bGone = !Enemy->Actor.IsValid() || !Enemy->bAlive;
		const float Leash = CompanionValue.Order() == EAshfallPipOrder::Guard ? GuardRadius : AttackLeash;
		if (bGone || !AshfallPipPolicy::CanPursue(PlayerAt, CompanionValue.Anchor(), Enemy->Position, Leash, CompanionValue.Order()))
		{
			Enemy.Reset();
			CompanionValue.DropEnemy();
			if (bGone && CompanionValue.Chatter() > 0) Say(TEXT("clear"), false);
		}
	}
	if (CompanionValue.Order() == EAshfallPipOrder::Stay || CompanionValue.Order() == EAshfallPipOrder::Attack || Enemy) return;
	const FVector Centre = CompanionValue.Order() == EAshfallPipOrder::Guard ? CompanionValue.Anchor() : PlayerAt;
	const float Radius = CompanionValue.Order() == EAshfallPipOrder::Guard ? GuardRadius : 6.f;
	TOptional<FAshfallPipThreat> Best;
	for (const FAshfallPipThreat& T : Threats())
		if (T.bAlive && !T.bOrganic && T.bEngaged && FVector::Dist(Centre, T.Position) <= Radius && (!Best || FVector::DistSquared(Centre, T.Position) < FVector::DistSquared(Centre, Best->Position)))
			Best = T;
	if (!Best) return;
	Enemy = Best;
	CompanionValue.SetEnemy(Best->Name);
	CompanionValue.Bump();
	const float Now = GetWorld()->GetTimeSeconds();
	if (CompanionValue.Chatter() > 0 && Best->Name != LastThreat && Now >= NextThreatVoice) { Say(TEXT("threat"), true); LastThreat = Best->Name; NextThreatVoice = Now + 18; }
}

// ------------------------------------------------------------------ tick: dock, walk, pose (driven by ST_PipCompanion or fallback)

EAshfallPipAiState AAshfallPip::ResolveStateTreeState() const
{
	const bool bLinked = Available();
	AAshfallVehicle* Driven = AAshfallVehicle::Driven();
	const bool bOnHardpoint = bLinked && bMountedOnHardpoint && MountedVehicle.IsValid();
	const bool bRide = bLinked && Driven && CompanionValue.RidesWithPlayer();
	if (!bLinked || bRide || bOnHardpoint) { return EAshfallPipAiState::Seated; }
	if (CompanionValue.Order() == EAshfallPipOrder::Attack || Enemy.IsSet()) { return EAshfallPipAiState::Attack; }
	switch (CompanionValue.Order())
	{
	case EAshfallPipOrder::Guard: return EAshfallPipAiState::Guard;
	case EAshfallPipOrder::Stay: return EAshfallPipAiState::Stay;
	default: return EAshfallPipAiState::Assist;
	}
}

void AAshfallPip::EvaluateStateTreeSensors(float Dt)
{
	FAshfallSessionCore* C = Core();
	AAshfallCharacter* P = Player();
	if (!C || !C->bStarted || !P) return;
	if (bMountedOnHardpoint && !MountedVehicle.IsValid() && !PendingMountedVehicleId.IsEmpty())
	{
		if (AAshfallVehicle* Found = AAshfallVehicle::FindById(GetWorld(), PendingMountedVehicleId))
		{
			if (Found->Model().HasPipBracket() && Found->Model().IsOwned()) MountedVehicle = Found;
			else bMountedOnHardpoint = false;
			PendingMountedVehicleId.Reset();
		}
	}
	if (bMountedOnHardpoint && MountedVehicle.IsValid() && !MountedVehicle->Model().HasPipBracket())
	{
		FString Ignored;
		TryUnmountFromVehicle(Ignored);
	}
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	if (S && S->IsModalOpen()) return;
	const float Now = GetWorld()->GetTimeSeconds();
	// The two-note call near the reel (C# Update): heard once, then met by E on the tray.
	const bool bPipAvailable = Has(Dispatched) || Has(Heard);
	if (bPipAvailable && !Has(Met) && Now >= NextCall && FVector::Dist(P->GetFeetLocation(), FieldSeat.GetLocation()) <= HearingRange * 100.f)
	{
		NextCall = Now + 18;
		if (Speaker && Call) { Speaker->SetSound(Call); Speaker->Play(); }
		if (!Has(Heard)) { Record(Heard); C->RadioSay(DistressCall, TEXT("Weak machine signal")); }
	}
	const bool bLinked = Available();
	AAshfallVehicle* Driven = AAshfallVehicle::Driven();
	const bool bOnHardpoint = bLinked && bMountedOnHardpoint && MountedVehicle.IsValid();
	const bool bLegacyRide = bLinked && Driven && CompanionValue.RidesWithPlayer() && !bOnHardpoint;
	const bool bRide = bLegacyRide || (bOnHardpoint && Driven != nullptr);
	if (bRide != bWasRiding)
	{
		CompanionValue.Bump();
		Enemy.Reset();
		if (bRide) Say(TEXT("dock"), true);
		bWasRiding = bRide;
	}
	if (bChargeArmed)
	{
		ChargeFuseRemaining -= Dt;
		ChargePulseTimer -= Dt;
		if (ChargePulseTimer <= 0.f)
		{
			ChargePulseTimer = 0.6f;
			const FVector BeaconUe = FAshfallUnitySpace::PositionToUnreal(ChargePosUnity) + FVector(0.0, 0.0, 35.0);
			AAshfallCombatFx::Sparks(GetWorld(), BeaconUe, FVector::UpVector, FLinearColor(3.6f, 1.4f, 0.25f), 5);
		}
		if (ChargeFuseRemaining <= 0.f)
		{
			FString Ignored;
			DetonateBreachCharge(Ignored);
		}
	}
	if (!bLinked || bLegacyRide) return;
	if (!bWasAvailable) { bWasAvailable = true; }
	if (bStealthSabotage)
	{
		const FVector HereU = FAshfallUnitySpace::PositionToUnity(GetFeetLocation());
		if (FVector::Dist2D(FVector(HereU.X, HereU.Z, 0.0), FVector(SabotageTargetUnity.X, SabotageTargetUnity.Z, 0.0)) <= 1.8f)
		{
			bStealthSabotage = false;
			bChargeArmed = true;
			ChargePosUnity = SabotageTargetUnity;
			ChargeFuseRemaining = FAshfallTacticalRules::SabotageFuseSeconds;
			ChargePulseTimer = 0.f;
			CompanionValue.Recall(true);
			AAshfallCombatFx::Sparks(GetWorld(), FAshfallUnitySpace::PositionToUnreal(ChargePosUnity) + FVector(0.0, 0.0, 35.0), FVector::UpVector, FLinearColor(3.5f, 1.5f, 0.3f), 8);
			C->Notify(FString::Printf(TEXT("Breach charge armed (%.1fs) — Pip pulling back! Press B to detonate early."), FAshfallTacticalRules::SabotageFuseSeconds), TEXT("Pip"));
		}
	}
	else
	{
		if (Now >= NextSense)
		{
			NextSense = Now + .2f;
			SenseThreats();
			const FVector HereU = FAshfallUnitySpace::PositionToUnity(GetFeetLocation());
			for (AAshfallDroid* Droid : AAshfallDroid::ActiveIn(GetWorld()))
			{
				if (Droid && Droid->IsAliveDroid() && !Droid->IsTagged()
					&& FVector::Dist2D(FVector(HereU.X, HereU.Z, 0.0), FVector(Droid->GetUnityPos().X, Droid->GetUnityPos().Z, 0.0)) <= 20.f)
				{
					Droid->Tag(true);
				}
			}
		}
		CheckLoreObservation(Now);
		if (Enemy && Pulse && Now >= NextPulse && FVector::Dist(FAshfallUnitySpace::PositionToUnity(GetFeetLocation()), Enemy->Position) <= PulseRange)
		{
			NextPulse = Now + PulseCooldown;
			++Pulses;
			Pulse(*Enemy, PulseDamage, StunSeconds);
		}
	}
}

void AAshfallPip::StepStateTreeState(EAshfallPipAiState State, float Dt)
{
	FAshfallSessionCore* C = Core();
	AAshfallCharacter* P = Player();
	if (!C || !C->bStarted || !P)
	{
		SetDockedMode(true);
		return;
	}
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	if (S && S->IsModalOpen())
	{
		if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController())) { AI->StopMovement(); }
		if (UCharacterMovementComponent* Move = GetCharacterMovement()) { Move->StopMovementImmediately(); }
		bCrowdMoveActive = false;
		return;
	}
	if (State == EAshfallPipAiState::Seated)
	{
		AAshfallVehicle* Driven = AAshfallVehicle::Driven();
		const bool bOnHardpoint = Available() && bMountedOnHardpoint && MountedVehicle.IsValid();
		const bool bRide = Available() && Driven && CompanionValue.RidesWithPlayer();
		SetDockedMode(true);
		// Seated: on hardpoint bracket, the shop stand, the field seat, the Mule bed or riding.
		FTransform Seat = DurableSeat();
		if (bOnHardpoint) Seat = MountedVehicle->GetPipMountWorldTransform();
		else if (bRide && Driven && Driven->Model().HasPipBracket()) Seat = Driven->GetPipMountWorldTransform();
		else if (bRide && Driven && Director && Driven->IsPrimary() && Director->CargoSocketsLocal.IsValidIndex(2)) Seat = Director->CargoSocketsLocal[2] * Driven->OriginTransform();
		else if (OnBed() && Director && Director->Mule && Director->CargoSocketsLocal.IsValidIndex(2)) Seat = Director->CargoSocketsLocal[2] * Director->Mule->OriginTransform();
		SetFeetTransform(Seat);
		GaitSpeed = 0; Phase = 0; Path.Reset();
		Pose(bOnHardpoint ? false : (bRide || !Has(Repaired)), Dt, bOnHardpoint || bRide);
		return;
	}
	if (bDockedCollisionMode)
	{
		SetDockedMode(false);
	}
	Walk(Dt);
	Pose(false, Dt, false);
}

void AAshfallPip::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!IsStateTreeActive())
	{
		EvaluateStateTreeSensors(Dt);
		StepStateTreeState(ResolveStateTreeState(), Dt);
	}
}

void AAshfallPip::Walk(float Dt)
{
	AAshfallCharacter* P = Player();
	const FVector HereUe = GetFeetLocation();
	const FVector PlayerFeetUe = P->GetFeetLocation();
	// Formation slot: .86 m right and .78 m behind the player (Unity heading = the visual's facing).
	const FRotator Yaw(0, P->GetActorRotation().Yaw, 0);
	const FVector SlotUe = PlayerFeetUe + Yaw.RotateVector(FVector(-78, 86, 0));

	FVector GoalWorld = SlotUe;
	TOptional<FVector> TargetUnityCache;
	auto GetHereUnity = [&]() { return FAshfallUnitySpace::PositionToUnity(HereUe); };
	auto GetTargetUnity = [&]() -> const FVector&
	{
		if (!TargetUnityCache.IsSet())
		{
			const FVector EnemyAt = Enemy ? Enemy->Position : FVector::ZeroVector;
			TargetUnityCache = CompanionValue.MovementTarget(FAshfallUnitySpace::PositionToUnity(SlotUe), GetHereUnity(), Enemy ? &EnemyAt : nullptr, nullptr, PulseRange);
		}
		return TargetUnityCache.GetValue();
	};

	const bool bFollowSlot = !(CompanionValue.HasEnemy() && Enemy)
		&& CompanionValue.Order() != EAshfallPipOrder::Stay
		&& CompanionValue.Order() != EAshfallPipOrder::Guard
		&& CompanionValue.Order() != EAshfallPipOrder::Sabotage
		&& !CompanionValue.InspectPoint.IsSet();
	if (!bFollowSlot)
	{
		GoalWorld = FAshfallUnitySpace::PositionToUnreal(GetTargetUnity());
	}

	FVector DeltaUe = GoalWorld - HereUe;
	DeltaUe.Z = 0.0;
	const double DeltaSq2DCm = DeltaUe.SizeSquared();
	float WalkedCm = 0.f;
	FVector LookUe = PlayerFeetUe - HereUe;
	// Far behind and out of view while assisting: catch up to the slot (C# catchUp).
	bool bOutOfView = true;
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		FVector2D Screen;
		bOutOfView = !PC->ProjectWorldLocationToScreen(GetActorLocation() + FVector(0, 0, 14), Screen, false);
		int32 W = 0, H = 0; PC->GetViewportSize(W, H);
		bOutOfView |= Screen.X < -.1f * W || Screen.X > 1.1f * W || Screen.Y < -.1f * H || Screen.Y > 1.1f * H;
	}
	if (DeltaSq2DCm > 2250000.0 && CompanionValue.Order() == EAshfallPipOrder::Assist && bOutOfView)
	{
		FTraceWorld World;
		World.World = GetWorld();
		World.Params = FCollisionQueryParams(SCENE_QUERY_STAT(AshfallPip), false, this);
		World.Params.AddIgnoredActor(P);
		FVector Arrival;
		if (World.Floor(GetTargetUnity(), Arrival) && !World.Occupied(Arrival))
		{
			if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController())) { AI->StopMovement(); }
			bCrowdMoveActive = false;
			SetFeetLocation(FAshfallUnitySpace::PositionToUnreal(Arrival));
			Path.Reset(); GaitSpeed = 0;
			return;
		}
	}
	const float Now = GetWorld()->GetTimeSeconds();
	bool bUsedCrowdMove = false;
	if (DeltaSq2DCm > 225.0)
	{
		if (Now >= CrowdRetryAt)
		{
			if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
			{
				FVector StartProj = FVector::ZeroVector;
				FVector GoalProj = FVector::ZeroVector;
				if (AI->ProjectToNavMesh(GetActorLocation(), StartProj, FVector(120.f, 120.f, 200.f))
					&& AI->ProjectToNavMesh(GoalWorld, GoalProj, FVector(150.f, 150.f, 220.f)))
				{
					const float PaceCm = FMath::Clamp(float(DeltaUe.Size()) * 6.f, 120.f, 690.f);
					if (UCharacterMovementComponent* Move = GetCharacterMovement())
					{
						Move->MaxWalkSpeed = PaceCm;
					}
					const bool bNeedsIssue = !bCrowdMoveActive
						|| AI->GetMoveStatus() == EPathFollowingStatus::Idle
						|| FVector::DistSquared(LastCrowdGoal, GoalProj) > 900.f;
					if (bNeedsIssue)
					{
						const EPathFollowingRequestResult::Type Req = AI->MoveToLocationCrowd(GoalProj, 15.f, false, true, false);
						if (Req == EPathFollowingRequestResult::RequestSuccessful)
						{
							LastCrowdGoal = GoalProj;
							bCrowdMoveActive = true;
							bUsedCrowdMove = true;
						}
						else if (Req == EPathFollowingRequestResult::AlreadyAtGoal && DeltaSq2DCm <= 2500.0)
						{
							bCrowdMoveActive = false;
							bUsedCrowdMove = true;
						}
						else
						{
							bCrowdMoveActive = false;
						}
					}
					else
					{
						bUsedCrowdMove = true;
					}
					if (bUsedCrowdMove)
					{
						const float VelHorizCm = float(GetVelocity().Size2D());
						CrowdStuck = (VelHorizCm < 5.f && bCrowdMoveActive && DeltaSq2DCm > 2500.0) ? CrowdStuck + Dt : 0.f;
						if (CrowdStuck > 0.45f)
						{
							// Fall back to AshfallPipNavigation if DetourCrowd/CharacterMovement stalls on a bench edge or collider lip.
							AI->StopMovement();
							bCrowdMoveActive = false;
							bUsedCrowdMove = false;
							CrowdStuck = 0.f;
							CrowdRetryAt = Now + 2.0f;
						}
						else
						{
							WalkedCm = VelHorizCm * Dt;
							if (VelHorizCm > 15.f)
							{
								LookUe = GetVelocity();
							}
							else
							{
								LookUe = GoalWorld - HereUe;
							}
							Stuck = VelHorizCm < 5.f && bCrowdMoveActive ? Stuck + Dt : 0.f;
						}
					}
				}
			}
		}
		if (!bUsedCrowdMove)
		{
			if (bCrowdMoveActive)
			{
				if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController())) { AI->StopMovement(); }
				bCrowdMoveActive = false;
			}
			FTraceWorld World;
			World.World = GetWorld();
			World.Params = FCollisionQueryParams(SCENE_QUERY_STAT(AshfallPip), false, this);
			World.Params.AddIgnoredActor(P);
			const FVector Here = GetHereUnity();
			const FVector Target = GetTargetUnity();
			if (Path.Num() && (Target - PathTarget).SizeSquared() > 4) Path.Reset();
			if (Path.Num() && (Path[0] - Here).SizeSquared() < .12f) Path.RemoveAt(0);
			const FVector Toward1 = Here + (Target - Here).GetSafeNormal() * FMath::Min(1.f, float((Target - Here).Size()));
			if (!Path.Num() && Now >= NextPath && !AshfallPipNavigation::Segment(World, Here, Toward1))
			{
				AshfallPipNavigation::FindPath(World, Here, Target, Path);
				PathTarget = Target;
				NextPath = Now + 1.5f;
			}
			const FVector Destination = Path.Num() ? Path[0] : Target;
			FVector Toward = Destination - Here; Toward.Y = 0;
			const float Pace = FMath::Min(6.f * 1.15f, float(DeltaUe.Size() * 0.01) * 6.f);
			const FVector Dir = Toward.GetSafeNormal();
			const FVector DirUe = FAshfallUnitySpace::DirectionToUnreal(Dir);
			LookUe = DirUe * 100.f;
			const float Alignment = FMath::Clamp(float(FVector::DotProduct(GetActorForwardVector(), DirUe)), 0.f, 1.f);
			const float Step = FMath::Min(float(Toward.Size()), Dt * Pace * FMath::Max(Alignment, .25f));
			FVector Next = Here + Dir * Step, Ground;
			if (Step > 0 && AshfallPipNavigation::Segment(World, Here, Next) && World.Floor(Next, Ground))
			{
				const FVector GroundUe = FAshfallUnitySpace::PositionToUnreal(Ground);
				SetFeetLocation(GroundUe);
				WalkedCm = float(FVector::Dist2D(GroundUe, HereUe));
			}
			else if (Step > 0 && Path.Num()) { Path.Reset(); NextPath = Now + .25f; }
			Stuck = WalkedCm < .01f ? Stuck + Dt : 0;
		}
		if (Stuck > 4 && Now >= BlockedCallAt)
		{
			Enemy.Reset();
			CompanionValue.DropEnemy();
			CompanionValue.InspectPoint.Reset();
			if (CompanionValue.Chatter() > 0) Say(TEXT("blocked"), true);
			BlockedCallAt = Now + 25;
		}
	}
	else if (bCrowdMoveActive)
	{
		if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController())) { AI->StopMovement(); }
		bCrowdMoveActive = false;
	}
	LookUe.Z = 0;
	if (LookUe.SizeSquared() > 10.f)
	{
		const float TurnRate = FMath::Lerp(195.f, 560.f, FMath::Clamp(WalkedCm / FMath::Max(0.1f, Dt * 400.f), 0.f, 1.f));
		// Unity faces +Z; the Pip actor follows the Unity forward (Unreal local +Y) as the vehicle does.
		const FQuat Want = FQuat::FindBetweenNormals(FVector(0, 1, 0), LookUe.GetSafeNormal());
		SetActorRotation(FMath::QInterpConstantTo(GetActorQuat(), Want, Dt, FMath::DegreesToRadians(TurnRate)));
	}
	if (Dt > 0)
	{
		const float WalkedM = WalkedCm * 0.01f;
		GaitSpeed = FMath::FInterpConstantTo(GaitSpeed, WalkedM / Dt, Dt, 28.f);
		Phase = FMath::Fmod(Phase + WalkedM / FMath::Max(.025f, AshfallPipGait::CycleLength(GaitSpeed)), 1.f);
	}
}

void AAshfallPip::Pose(bool bFolded, float Dt, bool bImmediate)
{
	const float Target = bFolded ? 1.f : 0.f;
	Kneel = bImmediate ? Target : FMath::FInterpConstantTo(Kneel, Target, Dt, .76f);
	const float Tuck = FMath::SmoothStep(0.f, 1.f, Kneel);
	const float Run = FMath::SmoothStep(0.f, 1.f, FMath::Clamp((GaitSpeed - 2.4f) / 3.f, 0.f, 1.f));
	const float Moving = FMath::Clamp(GaitSpeed / 1.4f, 0.f, 1.f);
	const float Stance = FMath::Lerp(.59f, .35f, Run);
	const float Lean = Run * 8 * (1 - Tuck);
	const float Cycle = AshfallPipGait::CycleLength(GaitSpeed);
	// Unity Euler(x, 0, 0) about the joint's local X is Unreal rotation about local -X by the same angle.
	auto SetX = [this](const FString& Name, float Degrees)
	{
		TObjectPtr<USceneComponent>* C = JointComponents.Find(FName(*Name));
		const FAshfallPipJoint* J = Joints.FindByPredicate([&](const FAshfallPipJoint& X) { return X.Name == FName(*Name); });
		if (!C || !*C || !J) return;
		FTransform T = J->Rest;
		T.SetRotation(FQuat(FVector(-1, 0, 0), FMath::DegreesToRadians(Degrees)));
		(*C)->SetRelativeTransform(T);
	};
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const FString S = Side == 0 ? TEXT("L") : TEXT("R");
		const float Beat = FMath::Fmod(Phase + Side * .5f, 1.f);
		const FAshfallPipLegPose L = AshfallPipGait::Pose(Legs[Side], Beat, Stance, Cycle, Moving, Run, Tuck, Lean, StrutTravel);
		SetX(TEXT("Hip") + S, L.Hip);
		SetX(TEXT("Knee") + S, L.Knee);
		SetX(TEXT("Ankle") + S, L.Ankle);
		SetX(TEXT("Shoulder") + S, L.Shoulder);
		SetX(TEXT("Elbow") + S, L.Elbow);
		(Side == 0 ? LeftKnee : RightKnee) = L.Knee;
	}
	SetX(TEXT("Head"), Tuck * 20.f - Lean * .75f);
}

// ------------------------------------------------------------------ rescue (C# FirstRobotEncounter)

bool AAshfallPip::OnBed() const { return Has(Loaded) && !Has(Delivered); }

FTransform AAshfallPip::DurableSeat() const
{
	const bool bLegacy = bHasLegacySeats && (Has(Legacy) || (Has(Heard) && !Has(Dispatched)));
	return Has(Delivered) ? ShopSeat : bLegacy ? LegacyFieldSeat : FieldSeat;
}

bool AAshfallPip::MuleParked() const
{
	const AAshfallVehicle* Mule = Director ? Director->Mule.Get() : nullptr;
	return Mule && !Mule->IsOccupied() && Mule->Parked() && !AAshfallVehicle::Driven();
}

bool AAshfallPip::MuleAt(const FTransform& Bay) const
{
	const AAshfallVehicle* Mule = Director ? Director->Mule.Get() : nullptr;
	return Mule && FVector::Dist2D(Mule->OriginTransform().GetLocation(), Bay.GetLocation()) <= ParkingRange * 100.f;
}

bool AAshfallPip::NeedsFieldRecovery() const
{
	const AAshfallVehicle* Mule = Director ? Director->Mule.Get() : nullptr;
	return OnBed() && Mule && !AshfallVehicleRules::BoundsContain(WestRoadCentre, WestRoadSize, Mule->UnityPosition());
}

bool AAshfallPip::PlayerNear(const FVector& At, float RangeCm) const
{
	const AAshfallCharacter* P = Player();
	return P && FVector::Dist(P->GetFeetLocation(), At) <= RangeCm;
}

bool AAshfallPip::StageMule(bool bField)
{
	AAshfallVehicle* Mule = Director ? Director->Mule.Get() : nullptr;
	if (!Mule || !Has(*FAshfallCargoProgress::PaidFlag) || AAshfallVehicle::Driven() || !Mule->Parked()) return false;
	const FTransform Bay = bField ? FieldBay : ShopBay;
	if (PlayerNear(Bay.GetLocation(), 220.f)) return false;
	const FVector P = FAshfallUnitySpace::PositionToUnity(Bay.GetLocation());
	const FVector F = FAshfallUnitySpace::DirectionToUnity(Bay.GetRotation().GetAxisY());
	Mule->SetUnityPose(P, FMath::RadiansToDegrees(FMath::Atan2(F.X, F.Z)));
	Mule->Model().Changed.Broadcast();
	return true;
}

FVector AAshfallPip::PostLocation(EAshfallPipPostKind Kind) const { return Kind == EAshfallPipPostKind::Tray ? GetFeetLocation() : FVector::ZeroVector; }

bool AAshfallPip::PostEnabled(EAshfallPipPostKind Kind) const
{
	const bool bAvailable = Has(Dispatched) || Has(Heard);
	switch (Kind)
	{
	case EAshfallPipPostKind::Tray: return bAvailable && !Has(Delivered) && (!OnBed() || (MuleAt(ShopBay) && MuleParked()));
	case EAshfallPipPostKind::BrushRack: return Has(Met) && !Has(Stable);
	case EAshfallPipPostKind::SpindleRack: return Has(Delivered) && !Has(Repaired);
	case EAshfallPipPostKind::Shop: return true;
	}
	return false;
}

FString AAshfallPip::PostPrompt(EAshfallPipPostKind Kind) const
{
	switch (Kind)
	{
	case EAshfallPipPostKind::Tray:
		return OnBed() ? TEXT("E · Lift Pip from the Mule") : !Has(Met) ? TEXT("E · Answer the maintenance walker") : !Has(Brush) ? TEXT("E · Inspect the burnt contact")
			: !Has(Stable) ? TEXT("E · Fit the contact brush") : TEXT("E · Lift Pip's recovery tray");
	case EAshfallPipPostKind::BrushRack: return TEXT("E · Take the contact brush");
	case EAshfallPipPostKind::SpindleRack: return TEXT("E · Take the twin-marked spindle");
	case EAshfallPipPostKind::Shop:
		if (NeedsFieldRecovery()) return TEXT("E · Recover the laden Mule to the far feeder reel");
		if (Has(Delivered)) return Has(Trusted) ? TEXT("E · Check Pip's link") : Has(Repaired) ? TEXT("E · Answer Pip’s link request") : Has(Spindle) ? TEXT("E · Fit the knee spindle") : TEXT("E · Read the repair ticket");
		return OnBed() ? TEXT("E · Lower Pip onto the shop stand") : Has(*FAshfallCargoProgress::PaidFlag) && !OnBed() ? TEXT("E · Call the empty Mule to West Gate") : TEXT("E · Read the robot repair board");
	}
	return FString();
}

void AAshfallPip::UsePost(EAshfallPipPostKind Kind)
{
	FAshfallSessionCore* C = Core();
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	if (!C || (S && S->IsModalOpen()) || AAshfallVehicle::Driven()) return;
	FString Why;
	const bool bPaid = Has(*FAshfallCargoProgress::PaidFlag);
	switch (Kind)
	{
	case EAshfallPipPostKind::Tray:
		if (!(Has(Dispatched) || Has(Heard))) return;
		if (!Has(Met))
		{
			Record(Heard);
			Record(Met);
			C->RadioSay(FirstAnswer, TEXT("Pip · maintenance walker"));
			C->Notify(TEXT("Lattice Comms: Press [K] to radio Dr. Lee and tell her you found Pip."), TEXT("DR. LEE"));
			return;
		}
		if (!Has(Brush)) { Tell(TEXT("The loose copper braid runs into a charred brush holder. There's a match on the old feeder reel.")); return; }
		if (!Has(Stable))
		{
			if (!C->Shop().Remove(BrushItem, 1, Why)) { Tell(TEXT("The part is missing. Pick up another at the marked rack.")); return; }
			Record(Stable);
			C->RadioSay(FieldAnswer, TEXT("Pip"));
			return;
		}
		if (!bPaid) { Tell(TEXT("Karaveen dispatch releases the Yard Mule for private loads after its provision run. Pip can wait here.")); return; }
		if (!MuleParked() || !(OnBed() ? MuleAt(ShopBay) : MuleAt(FieldBay))) { Tell(OnBed() ? TEXT("Park at the West Gate robot shop and step out.") : TEXT("Bring the Mule alongside the reel and step out.")); return; }
		if (!OnBed())
		{
			// Deviation: the tray is seated on the bed directly (Unity: an assisted lift and placement with the cargo clips).
			Record(Loaded);
			Tell(TEXT("Tray latched. Return via Growers' western service opening and the northern lane to Second Shift. Keep reserve nano cells for the journey home."));
		}
		else
		{
			Record(Delivered);
			Tell(TEXT("Pip's left knee binds on a bent spindle. The Tool Exchange has a matching return. Look for two blue marks."));
		}
		return;
	case EAshfallPipPostKind::BrushRack:
		if (!Has(Met) || Has(Stable) || C->Shop().Quantity(BrushItem) > 0 || C->Stash().Quantity(BrushItem) > 0) return;
		if (!C->Shop().Grant(BrushItem, 1, 0, Why)) { Tell(Why); return; }
		Record(Brush);
		Tell(TEXT("The copper braid slides out of its spring clip. Take the contact brush back to Pip."));
		return;
	case EAshfallPipPostKind::SpindleRack:
		if (!Has(Delivered) || Has(Repaired) || C->Shop().Quantity(SpindleItem) > 0 || C->Stash().Quantity(SpindleItem) > 0) return;
		if (!C->Shop().Grant(SpindleItem, 1, 0, Why)) { Tell(Why); return; }
		Record(Spindle);
		Tell(TEXT("The short spindle turns cleanly between your fingers. Its two blue witness marks match Pip's repair ticket."));
		return;
	case EAshfallPipPostKind::Shop:
		if (!Has(Stable))
		{
			if (bPaid && StageMule(false)) Tell(TEXT("The empty Mule is in Second Shift's lay-by. Check its charge and carry nano cells for the western trails."));
			else Tell(bPaid ? TEXT("Park the empty Mule and clear Second Shift's lay-by before calling it here.") : TEXT("WEST GATE ROBOT REPAIR · Finish dispatch's provision run to call the Mule for expedition work."));
			return;
		}
		if (!bPaid) { Tell(TEXT("Dispatch can spare the Mule once its first provision delivery is signed for.")); return; }
		if (!Has(Loaded))
		{
			if (MuleParked() && MuleAt(ShopBay)) { Tell(TEXT("Your Mule is already in the lay-by. Reach Pip via the northern lane, Growers' western service opening and the far feeder trail.")); return; }
			Tell(StageMule(false) ? TEXT("Dispatch brought the empty Mule around. Use Growers' western service opening to reach the far feeder reel. Carry reserve nano cells.") : TEXT("Clear the shop lay-by and park the empty Mule before calling dispatch."));
			return;
		}
		if (!Has(Delivered))
		{
			if (NeedsFieldRecovery()) Tell(StageMule(true) ? TEXT("Dispatch returned the secured tray and Mule to the far feeder reel's lay-by. Drive Pip home via Growers' western service opening.") : TEXT("The pickup lay-by is blocked. Clear it before dispatch can recover the Mule."));
			else Tell(TEXT("Park beside the shop and lift Pip from the rear of the bed."));
			return;
		}
		if (!Has(Spindle)) { Tell(TEXT("Pip's left spindle is bent. Pick a twin-marked spindle from the Tool Exchange returns rack.")); return; }
		if (!Has(Repaired))
		{
			if (!C->Shop().Remove(SpindleItem, 1, Why)) { Tell(TEXT("The part is missing. Pick up another at the marked rack.")); return; }
			Record(Repaired);
			C->RadioSay(LinkRequest, TEXT("Pip"));
			return;
		}
		if (!Has(Trusted))
		{
			FAshfallLatticeModel* Device = C->Device();
			if (!Device) return;
			Device->Discover(Trusted);
			if (!Device->Installed(Link) && !Device->TryInstall(Link, Why)) { Tell(Why); return; }
			Record(Trusted);
			const bool bOnline = Device->TrySetEnabled(Link, true, Why);
			C->RadioSay(bOnline ? LinkedAnswer : WaitingAnswer, TEXT("Pip"));
		}
		else Tell(C->Device() && C->Device()->Online(Link) ? TEXT("Pip answers with two clear notes. The companion link is steady.") : TEXT("Pip is on the stand. Enable Pip's link in the Lattice to call it along."));
		return;
	}
}

void AAshfallPip::AddMissions(TArray<FAshfallMission>& Missions) const
{
	if (!Has(Heard)) return;
	auto Step = [](FAshfallMission& M, bool bDone, const FString& Text, const FString& Key, const FString& Label)
	{
		const bool bCurrent = !bDone && M.Objective.IsEmpty();
		M.Step(Text, bDone).bCurrent = bCurrent;
		if (bCurrent) { M.Objective = Text; M.TargetKey = Key; M.TargetLabel = Label; }
	};
	FAshfallMission Field;
	Field.Id = TEXT("robot:pip:field"); Field.Title = TEXT("Two Notes in the Dust"); Field.Giver = TEXT("Weak machine signal");
	Field.Area = TEXT("Outer Berms · western feeder trail");
	Field.Summary = TEXT("A low whistle breaks off beside the far feeder reel, beyond the Warden outpost. Something in the wire is trying to answer you.");
	Field.Reward = TEXT("A way to speak with the stranded machine");
	Step(Field, Has(Met), TEXT("Find the source of the two-note call beside the feeder reel."), TEXT("pip:field_seat"), TEXT("WEAK SIGNAL"));
	Step(Field, Has(Brush), TEXT("Unclip the spare contact brush from the old feeder reel."), TEXT("pip:brush_rack"), TEXT("FEEDER REEL"));
	Step(Field, Has(Stable), TEXT("Return the brush to Pip and listen for an answer."), TEXT("pip:field_seat"), TEXT("PIP"));
	if (Has(Stable)) { Field.Status = EAshfallMissionStatus::Complete; Field.Objective = TEXT("Pip can hold a signal again."); }
	Missions.Add(Field);
	if (!Has(Stable)) return;
	FAshfallMission Haul;
	Haul.Id = TEXT("robot:pip:rescue"); Haul.Title = TEXT("Room on the Bed"); Haul.Giver = TEXT("Pip"); Haul.Area = TEXT("Outer Berms → Ward · West Gate");
	Haul.Summary = TEXT("Pip has asked for a lift home. The left knee needs a spindle and the service stand at Ward's robot repair shop.");
	Haul.Reward = TEXT("Pip's trusted companion link · 1 capacity");
	Step(Haul, Has(*FAshfallCargoProgress::PaidFlag), TEXT("Finish A Load for Freight at Karaveen dispatch to release the Yard Mule."), TEXT("cargo:dispatch"), TEXT("KARAVEEN DISPATCH"));
	Step(Haul, Has(Loaded), MuleAt(FieldBay) ? TEXT("Park, step out and lift Pip by the tray handles.") : TEXT("Reach Pip via Growers' western service opening and the far feeder trail. Carry reserve nano cells."), TEXT("pip:field_seat"), TEXT("PIP"));
	if (NeedsFieldRecovery()) Step(Haul, false, TEXT("Ask the shop to return the recovered Mule to the far feeder reel, then drive Pip home via Growers' western service opening."), TEXT("pip:shop"), TEXT("ROBOT REPAIR"));
	Step(Haul, Has(Delivered), MuleAt(ShopBay) ? TEXT("Park and lift Pip from the back of the Mule.") : TEXT("Drive the loaded Mule home via Growers' western service opening and the northern lane. Park at Second Shift by West Gate; stop and press H to recharge on the way."), TEXT("pip:shop_bay"), TEXT("ROBOT REPAIR"));
	Step(Haul, Has(Spindle), TEXT("Recover the twin-marked spindle from the Tool Exchange returns rack."), TEXT("pip:spindle_rack"), TEXT("TOOL EXCHANGE RETURNS"));
	Step(Haul, Has(Repaired), TEXT("Fit the spindle at the service stand and let Pip take its first step."), TEXT("pip:shop"), TEXT("ROBOT REPAIR"));
	Step(Haul, Has(Trusted), TEXT("Answer Pip's request for a place on your Lattice."), TEXT("pip:shop"), TEXT("PIP"));
	if (Has(Trusted)) { Haul.Status = EAshfallMissionStatus::Complete; Haul.Objective = TEXT("Pip accepted your Lattice as a trusted node."); }
	Missions.Add(Haul);
}

TSharedRef<FJsonObject> AAshfallPip::NativeSnapshot() const
{
	TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
	for (const TCHAR* F : { Heard, Met, Brush, Stable, Loaded, Delivered, Spindle, Repaired, Trusted })
		J->SetBoolField(FString(F).RightChop(10), Has(F));
	J->SetBoolField(TEXT("available"), Available());
	J->SetStringField(TEXT("order"), AshfallPipOrderName(CompanionValue.Order()));
	J->SetArrayField(TEXT("anchor"), AshfallJson::MakeVector3Array(CompanionValue.Anchor()));
	J->SetArrayField(TEXT("position"), AshfallJson::MakeVector3Array(FAshfallUnitySpace::PositionToUnity(GetFeetLocation())));
	J->SetStringField(TEXT("task"), CompanionValue.Task());
	J->SetNumberField(TEXT("chatter"), CompanionValue.Chatter());
	J->SetNumberField(TEXT("pulses"), Pulses);
	J->SetBoolField(TEXT("folded"), Folded());
	J->SetNumberField(TEXT("leftKneeDegrees"), LeftKnee);
	J->SetNumberField(TEXT("rightKneeDegrees"), RightKnee);
	J->SetNumberField(TEXT("gaitSpeed"), GaitSpeed);
	J->SetBoolField(TEXT("riding"), bWasRiding);
	J->SetBoolField(TEXT("mountedOnHardpoint"), bMountedOnHardpoint);
	J->SetStringField(TEXT("mountedVehicleId"), MountedVehicle.IsValid() ? MountedVehicle->VehicleId : PendingMountedVehicleId);
	J->SetStringField(TEXT("speech"), LastText);
	J->SetNumberField(TEXT("localVoice"), LocalCount);
	J->SetBoolField(TEXT("liveHelper"), Brain.IsValid());
	J->SetBoolField(TEXT("liveHelperEnabled"), FAshfallPipBrainClient::Enabled());
	if (const AAshfallCharacter* P = Player()) J->SetNumberField(TEXT("playerDistance"), FVector::Dist(P->GetFeetLocation(), GetFeetLocation()) / 100.f);
	return J;
}
