#include "Vehicles/AshfallVehicleDirector.h"

#include "Combat/AshfallDroid.h"
#include "Companion/AshfallPip.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Npc/AshfallPerson.h"
#include "Player/AshfallCharacter.h"
#include "Sound/SoundBase.h"
#include "Components/CapsuleComponent.h"
#include "UI/Stations/AshfallStations.h"
#include "Vehicles/AshfallBodyPose.h"
#include "Vehicles/AshfallCargoApproach.h"
#include "Vehicles/AshfallGarageActors.h"

namespace
{
	const TCHAR* OwnerKey = TEXT("vehicles");
}

// ------------------------------------------------------------------ post

AAshfallVehiclePost::AAshfallVehiclePost()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

FText AAshfallVehiclePost::GetInteractionPrompt() const { return Director ? FText::FromString(Director->PostPrompt(*this)) : FText::GetEmpty(); }
FVector AAshfallVehiclePost::GetInteractionLocation() const { return Director ? Director->PostInteractionLocation(*this) : GetActorLocation(); }
float AAshfallVehiclePost::GetInteractionRadius() const { return Director ? Director->PostInteractionRadius(*this) : 0.f; }
int32 AAshfallVehiclePost::GetInteractionPriority() const { return Director ? Director->PostInteractionPriority(*this) : 0; }
bool AAshfallVehiclePost::RequiresFacingForInteraction() const { return Director ? Director->PostRequiresFacing(*this) : true; }
void AAshfallVehiclePost::Interact(AAshfallCharacter*) { if (Director) Director->UsePost(*this); }

// ------------------------------------------------------------------ crate

AAshfallCargoCrate::AAshfallCargoCrate()
{
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetCollisionProfileName(TEXT("BlockAll"));
	Box->SetHiddenInGame(true);
	RootComponent = Box;
}

void AAshfallCargoCrate::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(CollisionHalfSize);
	Box->SetRelativeLocation(FVector::ZeroVector);
	for (UStaticMeshComponent* C : PartComponents) if (C) C->DestroyComponent();
	PartComponents.Reset();
	for (const FAshfallVehiclePart& P : Parts)
	{
		if (!P.Mesh) continue;
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		C->SetStaticMesh(P.Mesh);
		for (int32 I = 0; I < P.Materials.Num(); ++I) if (P.Materials[I]) C->SetMaterial(I, P.Materials[I]);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetMobility(EComponentMobility::Movable);
		C->SetupAttachment(Box);
		C->SetRelativeTransform(P.Relative);
		C->RegisterComponent();
		PartComponents.Add(C);
	}
}

void AAshfallCargoCrate::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	if (PartComponents.Num() == 0) OnConstruction(GetActorTransform());
}

void AAshfallCargoCrate::SetCollision(bool bOn) { Box->SetCollisionEnabled(bOn ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision); }

FText AAshfallCargoCrate::GetInteractionPrompt() const
{
	return Director && Director->Mission() ? FText::FromString(Director->Mission()->CratePrompt(Index)) : FText::GetEmpty();
}

float AAshfallCargoCrate::GetInteractionRadius() const
{
	return Director && Director->Mission() && Director->Mission()->CrateInteractive(Index) ? Range : 0.f;
}

void AAshfallCargoCrate::Interact(AAshfallCharacter*) { if (Director && Director->Mission()) Director->Mission()->UseCrate(Index); }

// ------------------------------------------------------------------ director

AAshfallVehicleDirector::AAshfallVehicleDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

FAshfallSessionCore* AAshfallVehicleDirector::Core() const
{
	UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	return S ? &S->GetCore() : nullptr;
}

AAshfallCharacter* AAshfallVehicleDirector::Player() const
{
	const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	return PC ? Cast<AAshfallCharacter>(PC->GetPawn()) : nullptr;
}

bool AAshfallVehicleDirector::CanUse() const
{
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	return S && S->GetCore().bStarted && !S->IsModalOpen() && Player() != nullptr;
}

bool AAshfallVehicleDirector::PlayerNear(const FVector& Point, float Range) const
{
	const AAshfallCharacter* P = Player();
	return P && FVector::Dist(P->GetFeetLocation(), Point) <= Range * 100.f;
}

AAshfallVehiclePost* AAshfallVehicleDirector::PostOf(EAshfallPostKind Kind, int32 Index) const
{
	for (AAshfallVehiclePost* P : Posts) if (P && P->Kind == Kind && (Kind != EAshfallPostKind::Upgrade || P->Index == Index)) return P;
	return nullptr;
}

FTransform AAshfallVehicleDirector::CarryTransform() const
{
	const AAshfallCharacter* P = Player();
	if (!P) return FTransform::Identity;
	const FRotator Yaw(0, P->GetActorRotation().Yaw, 0);
	return FTransform(Yaw, P->GetFeetLocation() + Yaw.RotateVector(CarryOffset));
}

void AAshfallVehicleDirector::BeginPlay()
{
	Super::BeginPlay();
	FAshfallSessionCore* C = Core();
	if (!C) return;
	MissionValue = MakeUnique<FAshfallCargoMission>(*C);
	FAshfallCargoMission& M = *MissionValue;
	M.RewardCredits = RewardCredits;
	M.DestinationName = DestinationName;
	M.CarryMassKg = CarryMassKg;
	for (int32 I = 0; I < VoiceKeys.Num(); ++I)
	{
		FAshfallMissionVoice::FLine L;
		L.Key = VoiceKeys[I];
		L.Text = VoiceTexts.IsValidIndex(I) ? VoiceTexts[I] : FString();
		L.bHasClip = VoiceSounds.IsValidIndex(I) && VoiceSounds[I] != nullptr;
		M.Voice.Lines.Add(L);
	}
	M.World.CanUse = [this]() { return CanUse(); };
	M.World.VehicleParked = [this]() { return !Mule || (!Mule->IsOccupied() && Mule->SpeedMps() <= MaxHandlingSpeed); };
	M.World.VehicleAtReceiver = [this]() { return Mule && FVector::Dist2D(Mule->OriginTransform().GetLocation(), ReceiverBay) <= ReceiverBayRadius * 100.f; };
	M.World.PlayerNear = [this](const FString& Point)
	{
		if (Point.StartsWith(TEXT("crate:")))
		{
			const int32 I = FCString::Atoi(*Point.RightChop(6));
			return Crates.IsValidIndex(I) && Crates[I] && PlayerNear(Crates[I]->GetActorLocation(), CargoHandlingRange);
		}
		const EAshfallPostKind Kind = Point == TEXT("dispatch") ? EAshfallPostKind::Dispatch : Point == TEXT("loading") ? EAshfallPostKind::Loading
			: Point == TEXT("receiver") ? EAshfallPostKind::Receiver : EAshfallPostKind::Cancel;
		const AAshfallVehiclePost* Post = PostOf(Kind);
		if (Kind == EAshfallPostKind::Loading && !Post && Mule) return PlayerNear(Mule->OriginTransform().GetLocation(), CargoHandlingRange);
		if (Kind == EAshfallPostKind::Receiver)
		{
			if (Post && PlayerNear(Post->GetActorLocation(), FMath::Max(Post->Range / 100.f, 4.0f))) return true;
			return ReceiverSlots.Num() > 0 && PlayerNear(ReceiverSlotsCentroid(false), 5.8f);
		}
		return Post && PlayerNear(Post->GetActorLocation(), CargoHandlingRange);
	};
	M.World.PlayerGrounded = [this]() { const AAshfallCharacter* P = Player(); return P && P->IsGrounded(); };
	M.World.BeginPickup = [this](int32 I, bool bFromVehicle) { return BeginMotion(I, true, bFromVehicle, nullptr); };
	M.World.BeginPlacement = [this](int32 I, bool bBed, TFunction<void()> Commit) { return BeginMotion(I, false, bBed, MoveTemp(Commit)); };
	M.World.Handling = [this]() { return MotionValue.Busy() || ApproachPath.Num() > 0; };
	M.World.CancelMotion = [this]()
	{
		ApproachPath.Reset();
		if (MotionValue.Busy()) MotionValue.Cancel(MotorState, CanUse());
		MotionCrate = -1;
		if (AAshfallCharacter* P = Player())
			if (UCharacterMovementComponent* CM = P->GetCharacterMovement())
				if (!AAshfallVehicle::Driven() && CM->MovementMode == MOVE_None) CM->SetMovementMode(MOVE_Walking);
		SeatCrates();
	};
	M.World.RescueInHands = [this]() { return RescueInHands && RescueInHands(); };
	M.World.RescueBedMass = [this]() { return RescueBedMass ? RescueBedMass() : 0.f; };
	M.World.SeatsChanged = [this]() { SeatCrates(); };
	MotionValue.OnFailed = [this]()
	{
		UE_LOG(LogTemp, Warning, TEXT("AshfallVehicleDirector: cargo contact failed role=%s L=%.3f R=%.3f max=%.3f"),
			*MotionRole.ToString(), MotionValue.LastContactLeftError, MotionValue.LastContactRightError, MotionValue.MaxContactError);
		if (MissionValue) MissionValue->ContactFailed();
	};

	if (Mule)
	{
		WorkshopValue = MakeUnique<FAshfallMuleWorkshop>(*C, Mule->Model());
		for (const FString& Row : UpgradeRows)
		{
			TArray<FString> F;
			Row.ParseIntoArray(F, TEXT("|"), false);
			if (F.Num() < 9) continue;
			FAshfallMuleUpgradeOrder O;
			O.Id = F[0]; O.Title = F[1]; O.Recipe = F[2]; O.Part = FName(*F[3]); O.Donor = FName(*F[4]); O.Brief = F[5]; O.Reward = F[6];
			O.Kind = EAshfallMuleUpgrade(FMath::Clamp(FCString::Atoi(*F[7]), 0, 2));
			O.FittingCredits = FCString::Atoi(*F[8]);
			WorkshopValue->Upgrades.Add(O);
		}
		WorkshopValue->RescueComplete = [C]()
		{
			// C# WardenRescue.Complete: the rifle claimed, and a started second wave cleared.
			const FString Id = TEXT("journey:warden_rescue");
			return C->HasFlag(Id + TEXT(":rifle")) && (!C->HasFlag(Id + TEXT(":wave2_started")) || C->HasFlag(Id + TEXT(":wave2")));
		};
		Mule->LoadedMassKg = [this]() { return MissionValue ? MissionValue->LoadedMassKg(MotionValue.Attached()) : 0.f; };
		Mule->CargoBlocks = [this]() { return MissionValue && MissionValue->CarryingCrate(); };
		MuleChanged = Mule->Model().Changed.AddLambda([C]() { C->MarkDirty(); });
		C->CanDispatchPip = [this]() { return WorkshopValue && WorkshopValue->CanDispatchPip(); };
	}
	if (Hauler)
	{
		Hauler->CargoBlocks = [this]() { return MissionValue && MissionValue->CarryingCrate(); };
		HaulerChanged = Hauler->Model().Changed.AddLambda([C]() { C->MarkDirty(); });
	}
	if (!PersonalMule) PersonalMule = AAshfallVehicle::FindById(GetWorld(), TEXT("personal_mule"));
	if (PersonalMule)
	{
		PersonalMule->CargoBlocks = [this]() { return MissionValue && MissionValue->CarryingCrate(); };
		PersonalMuleChanged = PersonalMule->Model().Changed.AddLambda([C]() { C->MarkDirty(); });
		GarageBay1Center = PersonalMule->OriginTransform().GetLocation();
	}
	SpawnModularPartPointsFor(PersonalMule, true);
	SpawnModularPartPointsFor(Mule, false);
	AAshfallVehicle::GlobalVehiclePulse = [this](AAshfallVehicle* SourceVehicle, const FVector& OriginUe, const FVector& ForwardUe, float RangeCm, float Damage, float StunSeconds)
	{
		const UWorld* W = GetWorld();
		if (!W || !SourceVehicle) return;
		const FVector Fwd2D = ForwardUe.GetSafeNormal2D();
		for (AAshfallDroid* Droid : AAshfallDroid::ActiveIn(W))
		{
			if (!Droid || !Droid->IsAliveDroid() || Droid->IsParked()) continue;
			const FVector ToDroid = Droid->GetActorLocation() - OriginUe;
			const float DistCm = ToDroid.Size();
			if (DistCm > RangeCm) continue;
			const FVector Dir2D = ToDroid.GetSafeNormal2D();
			if (!Fwd2D.IsNearlyZero() && !Dir2D.IsNearlyZero() && FVector::DotProduct(Fwd2D, Dir2D) < 0.45f) continue;
			const FVector AwayUnity = FAshfallUnitySpace::DirectionToUnity(Dir2D.IsNearlyZero() ? Fwd2D : Dir2D);
			Droid->ApplyEmp(StunSeconds, 0.25f, StunSeconds);
			Droid->ApplyShove(AwayUnity, 1.8f, 0.45f, Damage);
		}
	};
	// Save sections (C# WardSaveData.yardMule and .vehicles): hand-held cargo restores to its durable seat first.
	C->RegisterSaveSection(TEXT("yardMule"), {
		[this]() -> TSharedPtr<FJsonValue> { return Mule ? MakeShared<FJsonValueObject>(Mule->Model().Capture(Mule->UnityPosition(), Mule->UnityYaw()).ToJson()) : TSharedPtr<FJsonValue>(); },
		[this](const TSharedPtr<FJsonValue>& V)
		{
			if (MissionValue) MissionValue->RecoverRun();
			if (RescueRecover) RescueRecover();
			if (!Mule) return;
			const TSharedPtr<FJsonObject>* O = nullptr;
			if (V.IsValid() && V->TryGetObject(O) && O) { const FAshfallVehicleState S = FAshfallVehicleState::FromJson(*O); Mule->RestoreState(&S); }
			else Mule->RestoreState(nullptr);
		} });
	C->RegisterSaveSection(TEXT("personalMule"), {
		[this]() -> TSharedPtr<FJsonValue> { return PersonalMule ? MakeShared<FJsonValueObject>(PersonalMule->Model().Capture(PersonalMule->UnityPosition(), PersonalMule->UnityYaw()).ToJson()) : TSharedPtr<FJsonValue>(); },
		[this](const TSharedPtr<FJsonValue>& V)
		{
			if (!PersonalMule) return;
			const TSharedPtr<FJsonObject>* O = nullptr;
			if (V.IsValid() && V->TryGetObject(O) && O) { const FAshfallVehicleState S = FAshfallVehicleState::FromJson(*O); PersonalMule->RestoreState(&S); }
			else PersonalMule->RestoreState(nullptr);
		} });
	C->RegisterSaveSection(TEXT("vehicles"), {
		[this]() -> TSharedPtr<FJsonValue>
		{
			if (!Hauler) return TSharedPtr<FJsonValue>();
			FAshfallVehicleRecord R;
			R.Id = Hauler->VehicleId;
			R.State = Hauler->Model().Capture(Hauler->UnityPosition(), Hauler->UnityYaw());
			return MakeShared<FJsonValueArray>(AshfallVehicleRules::RecordsToJson({ R }));
		},
		[this](const TSharedPtr<FJsonValue>& V)
		{
			if (!Hauler) return;
			const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
			const TArray<FAshfallVehicleRecord> Records = V.IsValid() && V->TryGetArray(A) && A ? AshfallVehicleRules::RecordsFromJson(*A) : TArray<FAshfallVehicleRecord>();
			Hauler->RestoreState(AshfallVehicleRules::UniqueState(Records, Hauler->VehicleId));
		} });
	C->RegisterMissionSource(OwnerKey, [this, C](TArray<FAshfallMission>& Missions)
	{
		const bool bCamp = C->Orders() && C->Orders()->Progress().Completed(TEXT("order_scavenger_camp"));
		if (MissionValue) if (TOptional<FAshfallMission> M2 = MissionValue->BuildJournalMission(bCamp)) Missions.Add(MoveTemp(*M2));
		if (WorkshopValue)
		{
			if (TOptional<FAshfallMission> W = WorkshopValue->BuildWindingMission()) Missions.Add(MoveTemp(*W));
			WorkshopValue->AddMissions(Missions, C->HasFlag(TEXT("journey:western_trail_seen")));
			WorkshopValue->AddGarageMissions(Missions, PersonalMule ? &PersonalMule->Model() : nullptr);
		}
	});
	C->SnapshotContributors.Add(OwnerKey, [this](const TSharedRef<FJsonObject>& Session) { Session->SetObjectField(TEXT("vehicles"), NativeSnapshot()); });
	C->CommandHandlers.Add(OwnerKey, [this](const FString& Name, const TSharedPtr<FJsonObject>& Args, FString& OutError) { return HandleCommand(Name, Args, OutError); });
	VoiceAudio = NewObject<UAudioComponent>(this, NAME_None, RF_Transient);
	VoiceAudio->SetupAttachment(RootComponent);
	VoiceAudio->bAutoActivate = false;
	VoiceAudio->bIsUISound = true;
	VoiceAudio->RegisterComponent();
	if (Mule)
	{
		if (AAshfallVehiclePost* LP = PostOf(EAshfallPostKind::Loading))
		{
			if (LP->GetRootComponent()) LP->GetRootComponent()->SetMobility(EComponentMobility::Movable);
			LoadingLocal = LP->GetActorTransform().GetRelativeTransform(Mule->OriginTransform());
			bHasLoadingLocal = true;
		}
	}
	SeatCrates();
}

void AAshfallVehicleDirector::EndPlay(const EEndPlayReason::Type Reason)
{
	if (FAshfallSessionCore* C = Core())
	{
		C->UnregisterSaveSection(TEXT("yardMule"));
		C->UnregisterSaveSection(TEXT("personalMule"));
		C->UnregisterSaveSection(TEXT("vehicles"));
		C->UnregisterMissionSource(OwnerKey);
		C->SnapshotContributors.Remove(OwnerKey);
		C->CommandHandlers.Remove(OwnerKey);
		C->CanDispatchPip = nullptr;
	}
	if (Mule) Mule->Model().Changed.Remove(MuleChanged);
	if (Hauler) Hauler->Model().Changed.Remove(HaulerChanged);
	if (PersonalMule) PersonalMule->Model().Changed.Remove(PersonalMuleChanged);
	AAshfallVehicle::GlobalVehiclePulse = nullptr;
	for (AAshfallMulePartPoint* Pt : SpawnedPartPoints) if (Pt) Pt->Destroy();
	SpawnedPartPoints.Reset();
	Super::EndPlay(Reason);
}

void AAshfallVehicleDirector::SpawnModularPartPointsFor(AAshfallVehicle* Vehicle, bool bFullSet)
{
	UWorld* W = GetWorld();
	if (!W || !Vehicle) return;
	struct FPointDef
	{
		EAshfallMulePartPointKind Kind;
		FVector LocalOffset;
		float RangeCm;
	};
	static const FPointDef FullDefs[] = {
		{ EAshfallMulePartPointKind::HoodEngine, FVector(0.f, 145.f, 90.f), 175.f },
		{ EAshfallMulePartPointKind::NanoCellTray, FVector(0.f, -145.f, 75.f), 175.f },
		{ EAshfallMulePartPointKind::WheelFL, FVector(72.f, 102.f, 35.f), 165.f },
		{ EAshfallMulePartPointKind::WheelFR, FVector(-72.f, 102.f, 35.f), 165.f },
		{ EAshfallMulePartPointKind::WheelRL, FVector(72.f, -102.f, 35.f), 165.f },
		{ EAshfallMulePartPointKind::WheelRR, FVector(-72.f, -102.f, 35.f), 165.f },
		{ EAshfallMulePartPointKind::BedFrame, FVector(0.f, -70.f, 95.f), 185.f },
		{ EAshfallMulePartPointKind::PipHardpoint, FVector(0.f, -44.f, 118.f), 175.f },
	};
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	for (const FPointDef& Def : FullDefs)
	{
		if (!bFullSet && Def.Kind != EAshfallMulePartPointKind::PipHardpoint) continue;
		const FVector WorldPos = Vehicle->OriginTransform().TransformPosition(Def.LocalOffset);
		if (AAshfallMulePartPoint* Pt = W->SpawnActor<AAshfallMulePartPoint>(WorldPos, FRotator::ZeroRotator, Params))
		{
			Pt->Vehicle = Vehicle;
			Pt->Kind = Def.Kind;
			Pt->LocalOffset = Def.LocalOffset;
			Pt->RangeCm = Def.RangeCm;
			SpawnedPartPoints.Add(Pt);
		}
	}
}

void AAshfallVehicleDirector::UpdateGarageProgression(float Dt)
{
	FAshfallSessionCore* C = Core();
	if (!C || !PersonalMule) return;
	const FAshfallVehicleModel& Mod = PersonalMule->Model();
	if (!Mod.IsOwned() || !Mod.IsRoadworthy())
	{
		bHasPersonalDrivePos = false;
		return;
	}
	const FVector Pos = PersonalMule->OriginTransform().GetLocation();
	if (PersonalMule->IsOccupied())
	{
		if (bHasPersonalDrivePos)
		{
			const float StepMeters = FVector::Dist2D(Pos, PersonalMuleLastDrivePos) / 100.f;
			if (StepMeters > 0.f && StepMeters < 15.f) PersonalMuleDrivenMeters += StepMeters;
		}
		PersonalMuleLastDrivePos = Pos;
		bHasPersonalDrivePos = true;
	}
	else
	{
		bHasPersonalDrivePos = false;
	}
	if (!C->HasFlag(TEXT("garage:test_drive_done")) && PersonalMuleDrivenMeters >= 25.f)
	{
		C->SetFlag(TEXT("garage:test_drive_done"));
		C->Notify(TEXT("Mule roadworthy shakedown drive logged. Ready for outfitting and the Growers run."), TEXT("Ward Engineering"));
		if (C->Hooks.Cue) C->Hooks.Cue(TEXT("trade"));
	}
	if (C->HasFlag(TEXT("garage:test_drive_done")) && !C->HasFlag(TEXT("garage:shakedown_reached_growers"))
		&& !ReceiverBay.IsNearlyZero() && FVector::Dist2D(Pos, ReceiverBay) <= 1200.f)
	{
		C->SetFlag(TEXT("garage:shakedown_reached_growers"));
		C->Notify(TEXT("Growers drop logged. Return to Bay 1 to complete shakedown."), TEXT("Ward Engineering"));
	}
	if (C->HasFlag(TEXT("garage:shakedown_reached_growers")) && !C->HasFlag(TEXT("garage:operational"))
		&& PersonalMule->Parked() && FVector::Dist2D(Pos, GarageBay1Center) <= 600.f)
	{
		C->SetFlag(TEXT("garage:operational"));
		FString Msg;
		C->Shop().TryApply({}, 85, Msg);
		C->Shop().Grant(TEXT("nano_cell"), 3, 0, Msg);
		C->MarkDirty();
		C->Notify(TEXT("East Gate Shakedown complete! Earned 85 credits and 3 nano cells."), TEXT("Kess"));
		if (C->Hooks.Cue) C->Hooks.Cue(TEXT("trade"));
	}
}

namespace
{
	/** IAshfallStanceWorld over real traces (Unity metres in). The Mule is "the vehicle"; crates and the player are ignored. */
	struct FStanceTraces : public IAshfallStanceWorld
	{
		const UWorld* World = nullptr;
		const AActor* Vehicle = nullptr;
		FCollisionQueryParams Params;
		float Radius = 30.f, Half = 90.f;
		mutable FString LastBlocker;
		virtual bool Ground(const FVector& P, float FromY, FVector& Out) const override
		{
			const FVector From = FAshfallUnitySpace::PositionToUnreal(FVector(P.X, FromY + .6f, P.Z));
			FCollisionQueryParams Q = Params;
			if (Vehicle) Q.AddIgnoredActor(Vehicle);
			FHitResult Hit;
			if (!World->LineTraceSingleByObjectType(Hit, From, From - FVector(0, 0, 120), FCollisionObjectQueryParams(ECC_WorldStatic), Q) || Hit.ImpactNormal.Z <= .85f) return false;
			const FVector FeetUnreal = Hit.ImpactPoint + FVector(0.f, 0.f, 1.5f);
			if (FMath::Abs(FeetUnreal.Z - FromY * 100.f) > 30.f) return false;
			const FVector Centre = FeetUnreal + FVector(0.f, 0.f, Half + 33.f * .5f);
			if (World->OverlapBlockingTestByChannel(Centre, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, Half - 16.5f), Params)) return false;
			Out = FAshfallUnitySpace::PositionToUnity(FeetUnreal);
			return true;
		}
		virtual bool Blocked(const FVector& A, const FVector& B, bool& bVehicle) const override
		{
			const FVector From = FAshfallUnitySpace::PositionToUnreal(A) + FVector(0, 0, Half + 16.5f), To = FAshfallUnitySpace::PositionToUnreal(B) + FVector(0, 0, Half + 16.5f);
			if (FVector::Dist(From, To) <= 5.f) return false;
			FHitResult Hit;
			if (!World->SweepSingleByChannel(Hit, From, To, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, Half - 16.5f), Params)) return false;
			bVehicle = Hit.GetActor() == Vehicle;
			if (!bVehicle && Hit.GetActor()) LastBlocker = Hit.GetActor()->GetName();
			return true;
		}
		virtual bool Supported(const FVector& A, const FVector& B) const override
		{
			const FVector FromUnreal = FAshfallUnitySpace::PositionToUnreal(A) + FVector(0.f, 0.f, 50.f);
			const FVector ToUnreal = FAshfallUnitySpace::PositionToUnreal(B) + FVector(0.f, 0.f, 50.f);
			const float DistCm = FVector::Distance(FromUnreal, ToUnreal);
			FCollisionQueryParams Q = Params;
			if (Vehicle) Q.AddIgnoredActor(Vehicle);
			for (float T = 25.f; T < DistCm; T += 25.f)
			{
				const FVector P = FMath::Lerp(FromUnreal, ToUnreal, T / DistCm);
				FHitResult Hit;
				if (!World->LineTraceSingleByObjectType(Hit, P, P - FVector(0, 0, 90), FCollisionObjectQueryParams(ECC_WorldStatic), Q) || Hit.ImpactNormal.Z <= .8f) return false;
			}
			return true;
		}
	};
}

void AAshfallVehicleDirector::GripsOf(const AAshfallCargoCrate* Crate, FVector& OutLeft, FVector& OutRight) const
{
	// Orient left/right grips around the crate toward the player's approach vector so pickups and bed loads work from any side.
	const FVector Centre = Crate->GetActorLocation();
	FVector Forward(0.f, 1.f, 0.f);
	if (const AAshfallCharacter* P = Player())
	{
		Forward = (Centre - P->GetFeetLocation()).GetSafeNormal2D();
		if (Forward.IsNearlyZero()) Forward = P->GetActorForwardVector().GetSafeNormal2D();
	}
	if (Forward.IsNearlyZero()) Forward = FVector(0.f, 1.f, 0.f);
	const FVector Right = FVector::CrossProduct(FVector::UpVector, Forward).GetSafeNormal();
	const FVector Base = Centre + Forward * (GripForwardOffset * 100.f) + FVector(0.f, 0.f, GripHeight * 100.f);
	OutLeft = Base - Right * (GripHalfWidth * 100.f);
	OutRight = Base + Right * (GripHalfWidth * 100.f);
}

bool AAshfallVehicleDirector::BeginMotion(int32 Index, bool bPick, bool bBed, TFunction<void()> Commit)
{
	AAshfallCharacter* P = Player();
	if (!P || MotionValue.Busy() || MotionCrate >= 0 || !Crates.IsValidIndex(Index) || !Crates[Index]) return false;
	if (!P->IsGrounded()) return false;
	const FTransform Target = bPick ? Crates[Index]->GetActorTransform()
		: (bBed && Mule ? CargoSocketsLocal[Index] * Mule->OriginTransform() : ReceiverSlots[Index]);
	// C# SelectStance: a supported stance, and a walk round the Mule when its body is in the way.
	FStanceTraces World;
	World.World = GetWorld();
	World.Vehicle = Mule;
	World.Params = FCollisionQueryParams(SCENE_QUERY_STAT(AshfallCargoStance), false, P);
	World.Params.AddIgnoredActor(Crates[Index]);
	for (AAshfallCargoCrate* C : Crates) if (C) World.Params.AddIgnoredActor(C);
	for (TActorIterator<AAshfallPerson> It(GetWorld()); It; ++It) World.Params.AddIgnoredActor(*It);
	FAshfallStanceVehicle V;
	if (Mule)
	{
		V.bValid = true;
		V.Origin = Mule->UnityPosition();
		V.Yaw = Mule->UnityYaw();
		V.BodyCentre = FAshfallUnitySpace::PositionToUnity(Mule->ChassisCentre);
		V.BodyHalfSize = FVector(Mule->ChassisHalfSize.X, Mule->ChassisHalfSize.Z, Mule->ChassisHalfSize.Y) / 100.f;
	}
	TArray<FVector> Path;
	const FVector From = FAshfallUnitySpace::PositionToUnity(P->GetFeetLocation());
	const FVector Facing = FAshfallUnitySpace::DirectionToUnity(P->GetActorForwardVector());
	FAshfallStanceStats Stats;
	const bool bPath = AshfallCargoApproach::TrySelectPath(World, From, Facing, FAshfallUnitySpace::PositionToUnity(Target.GetLocation()), GripHeight,
		bPick ? AssistanceRange : FMath::Max(AssistanceRange, ReceiverBayRadius + 2.f), V, .35f, Path, &Stats);
	LastStance = FString::Printf(TEXT("%s %s crate %d: %s"), bPick ? TEXT("pick") : TEXT("place"), bBed ? TEXT("bed") : TEXT("floor"), Index, *Stats.ToString());
	if (!bPath)
	{
		UE_LOG(LogTemp, Warning, TEXT("AshfallVehicleDirector::BeginMotion no path: %s lastBlocker=%s"), *LastStance, *World.LastBlocker);
		return false;
	}
	ApproachPath.Reset();
	for (const FVector& Q : Path) ApproachPath.Add(FAshfallUnitySpace::PositionToUnreal(Q));
	ApproachIndex = 0;
	ApproachSeconds = 0.f;
	MotionCrate = Index;
	bMotionToBed = bBed;
	bMotionPick = bPick;
	MotionCommit = MoveTemp(Commit);
	MotionTo = Target;
	MotionRole = bPick ? FName(bBed ? TEXT("unload_bed") : TEXT("pickup_low")) : FName(bBed ? TEXT("load_bed") : TEXT("place_low"));
	MotionDuration = AshfallBodyPose::LengthFor(P, MotionRole, bPick ? PickupSeconds : PlaceSeconds);
	Crates[Index]->SetCollision(false);
	const bool bWalk = ApproachPath.Num() > 1 || FVector::Dist2D(ApproachPath.Last(), P->GetFeetLocation()) > 8.f;
	if (!bWalk) StartMotionNow();
	return true;
}

void AAshfallVehicleDirector::StartMotionNow()
{
	AAshfallCharacter* P = Player();
	if (!P || !Crates.IsValidIndex(MotionCrate)) return;
	ApproachPath.Reset();
	MotionFrom = Crates[MotionCrate]->GetActorTransform();
	MotorState.bBlocked = false;
	MotorState.bGrounded = P->IsGrounded();
	const FVector Face = (bMotionPick ? MotionFrom.GetLocation() : MotionTo.GetLocation()) - P->GetFeetLocation();
	const bool bPick = bMotionPick;
	MotionValue.OnContact = [this, bPick]()
	{
		if (!bPick && MotionCommit) { TFunction<void()> Commit = MoveTemp(MotionCommit); Commit(); }
	};
	MotionValue.OnComplete = [this]()
	{
		if (AAshfallCharacter* Pl = Player()) if (Pl->GetCharacterMovement()) Pl->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		MotionCrate = -1;
		SeatCrates();
	};
	const bool bAuthored = AshfallBodyPose::ClipFor(P, MotionRole) != nullptr;
	MotionValue.MaxContactError = bMotionToBed ? .38f : .08f;
	MotionValue.Begin(bPick, MotionDuration, bAuthored, FMath::RadiansToDegrees(FMath::Atan2(Face.Y, Face.X)), MotorState);
	P->SetActorRotation(FRotator(0, FMath::RadiansToDegrees(FMath::Atan2(Face.Y, Face.X)), 0));
	// Freeze locomotion while the hands work (C# PlayerMotor.Blocked).
	if (P->GetCharacterMovement()) P->GetCharacterMovement()->DisableMovement();
}

void AAshfallVehicleDirector::UpdateApproach(float Dt)
{
	AAshfallCharacter* P = Player();
	if (!P || ApproachPath.Num() == 0) return;
	ApproachSeconds += Dt;
	if (ApproachSeconds >= ApproachTimeout)
	{
		ApproachPath.Reset();
		MotionCrate = -1;
		SeatCrates();
		if (MissionValue) MissionValue->ContactFailed();
		return;
	}
	const FVector Feet = P->GetFeetLocation();
	const bool bLast = ApproachIndex == ApproachPath.Num() - 1;
	const FVector Next = ApproachPath[ApproachIndex];
	// The final stance is the reach plan (C# arrival .015 m; the character controller settles within 5 cm here).
	const float Left = FVector::Dist2D(Feet, Next);
	if (!bLast && Left <= 30.f) { ++ApproachIndex; return; }
	if (bLast && Left <= 25.f && P->IsGrounded())
	{
		// C# moves the controller onto the stance (arrival .015 m): settle the last few centimetres exactly.
		P->SetActorLocation(FVector(Next.X, Next.Y, P->GetActorLocation().Z), true);
		if (UCharacterMovementComponent* CM = P->GetCharacterMovement()) CM->StopMovementImmediately();
		StartMotionNow();
		return;
	}
	P->AddMovementInput((Next - Feet).GetSafeNormal2D(), FMath::Clamp(Left / 60.f, .35f, 1.f));
}

void AAshfallVehicleDirector::UpdateBodyPose()
{
	AAshfallCharacter* P = Player();
	if (!P || !MissionValue) return;
	// While walking up to pick up a crate, keep normal empty-handed locomotion instead of snapping to carry_box.
	if (ApproachPath.Num() > 0 && bMotionPick)
	{
		if (!AAshfallVehicle::Driven()) AshfallBodyPose::Clear(P);
		return;
	}
	auto Smooth = [](float A, float B, float X) { return FMath::SmoothStep(A, B, X); };
	FAshfallBodyPoseRequest R;
	const FRotator Yaw(0, P->GetActorRotation().Yaw, 0);
	const FVector Feet = P->GetFeetLocation();
	const int32 Held = MotionValue.Busy() ? MotionCrate : MissionValue->CarriedIndex();
	if (MotionValue.Busy() && Crates.IsValidIndex(MotionCrate))
	{
		const float T = MotionValue.Normalized();
		const float PoleZ = bMotionToBed ? 88.f : 65.f;
		R.LeftPole = Feet + Yaw.RotateVector(FVector(-28.f, -42.f, PoleZ));
		R.RightPole = Feet + Yaw.RotateVector(FVector(-28.f, 42.f, PoleZ));
		R.Role = MotionRole;
		R.Time = T * MotionDuration;
		R.Weight = 1.f;
		R.bUpperBodyOnly = false;
		GripsOf(Crates[MotionCrate], R.LeftHand, R.RightHand);
		R.HandWeight = MotionValue.ContactWaiting() ? 1.f : bMotionPick ? (T >= MotionValue.PickupContact ? 1.f : Smooth(.12f, MotionValue.PickupContact, T)) : 1.f - Smooth(MotionValue.PlacementRelease, 1.f, T);
	}
	else if (Held >= 0 && Crates.IsValidIndex(Held) && Crates[Held])
	{
		HoldClock += GetWorld()->GetDeltaSeconds();
		R.LeftPole = Feet + Yaw.RotateVector(FVector(-30.f, -38.f, 92.f));
		R.RightPole = Feet + Yaw.RotateVector(FVector(-30.f, 38.f, 92.f));
		R.Role = TEXT("carry_box");
		R.Time = FMath::Fmod(HoldClock, AshfallBodyPose::LengthFor(P, R.Role, 1.6f));
		R.Weight = 1.f;
		R.bUpperBodyOnly = true; // layered over spine_01+ so the legs walk naturally with Motion Matching
		GripsOf(Crates[Held], R.LeftHand, R.RightHand);
		R.HandWeight = 1.f;
	}
	else
	{
		if (!AAshfallVehicle::Driven()) AshfallBodyPose::Clear(P);
		return;
	}
	AshfallBodyPose::Apply(P, R);
}

void AAshfallVehicleDirector::SeatCrates()
{
	if (!MissionValue) return;
	for (int32 I = 0; I < Crates.Num(); ++I)
	{
		AAshfallCargoCrate* Crate = Crates[I];
		if (!Crate || I == MotionCrate) continue;
		FTransform Seat = SourceSlots.IsValidIndex(I) ? SourceSlots[I] : Crate->GetActorTransform();
		const EAshfallCrateSeat Where = MissionValue->Seat(I);
		if (Where == EAshfallCrateSeat::Cargo && Mule && CargoSocketsLocal.IsValidIndex(I)) Seat = CargoSocketsLocal[I] * Mule->OriginTransform();
		else if (Where == EAshfallCrateSeat::Receiver && ReceiverSlots.IsValidIndex(I)) Seat = ReceiverSlots[I];
		else if (Where == EAshfallCrateSeat::Hands) Seat = CarryTransform();
		Crate->SetActorTransform(Seat);
		// Mission crates are collidable scenery at rest; never on the moving vehicle or in hands.
		Crate->SetCollision(Where == EAshfallCrateSeat::Source || Where == EAshfallCrateSeat::Receiver);
	}
}

void AAshfallVehicleDirector::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!MissionValue) return;
	const bool bPlay = CanUse();
	MissionValue->Tick(bPlay);
	if (WorkshopValue) WorkshopValue->Tick();
	// (C# also recovered a crate whose carry socket drifted 4 m from the player; the carry point here is computed from
	// the player every frame, so it cannot drift, and a QA teleport must not drop the load.)
	if (ApproachPath.Num() > 0) UpdateApproach(Dt);
	if (MotionValue.Busy())
	{
		FAshfallContactSample Sample;
		float L = -1, Rr = -1;
		int32 Version = 0;
		if (AshfallBodyPose::ClipFor(Player(), MotionRole) && AshfallBodyPose::HandErrors(Player(), L, Rr, Version))
		{
			Sample.bReady = true;
			Sample.Weight = 1.f;
			Sample.LeftError = L < 0 ? -1.f : L / 100.f;
			Sample.RightError = Rr < 0 ? -1.f : Rr / 100.f;
			Sample.Version = Version;
		}
		MotionValue.Advance(Dt, bPlay, Sample, MotorState);
		MotionValue.LateUpdate(MotorState);
		if (Crates.IsValidIndex(MotionCrate) && Crates[MotionCrate])
		{
			const float T = MotionValue.Normalized();
			const bool bPick = MotionValue.Picking();
			const float Blend = bPick ? FMath::SmoothStep(MotionValue.PickupContact, .84f, T) : FMath::SmoothStep(.14f, MotionValue.PlacementRelease, T);
			FTransform To = bPick ? CarryTransform() : MotionTo;
			FTransform X;
			X.Blend(MotionFrom, To, Blend);
			Crates[MotionCrate]->SetActorTransform(X);
		}
	}
	else if (MissionValue->CarriedIndex() >= 0 && Crates.IsValidIndex(MissionValue->CarriedIndex()) && (MotionCrate < 0 || (ApproachPath.Num() > 0 && !bMotionPick)))
		Crates[MissionValue->CarriedIndex()]->SetActorTransform(CarryTransform());
	UpdateBodyPose();
	UpdateReceiverDropIndicators(Dt);
	// Loaded crates and the loading post ride the Mule.
	if (Mule)
	{
		if (bHasLoadingLocal)
		{
			if (AAshfallVehiclePost* LP = PostOf(EAshfallPostKind::Loading))
				LP->SetActorTransform(LoadingLocal * Mule->OriginTransform());
		}
		for (int32 I = 0; I < Crates.Num(); ++I)
			if (I != MotionCrate && Crates[I] && MissionValue->Seat(I) == EAshfallCrateSeat::Cargo && CargoSocketsLocal.IsValidIndex(I))
				Crates[I]->SetActorTransform(CargoSocketsLocal[I] * Mule->OriginTransform());
	}
	for (AAshfallMulePartPoint* Pt : SpawnedPartPoints)
	{
		if (Pt && Pt->Vehicle.IsValid())
		{
			Pt->SetActorLocation(Pt->GetInteractionLocation());
		}
	}
	UpdateGarageProgression(Dt);
	// Dispatch voice: audio only under its own caption.
	const FAshfallMissionVoice::FAudio A = MissionValue->Voice.Update(VoiceAudio && VoiceAudio->IsPlaying());
	if (VoiceAudio)
	{
		if (A.bStop) VoiceAudio->Stop();
		if (A.bPause) VoiceAudio->SetPaused(true);
		if (A.bResume) VoiceAudio->SetPaused(false);
		if (!A.PlayKey.IsEmpty())
		{
			const int32 I = VoiceKeys.IndexOfByKey(A.PlayKey);
			if (VoiceSounds.IsValidIndex(I) && VoiceSounds[I]) { VoiceAudio->SetSound(VoiceSounds[I]); VoiceAudio->SetPaused(false); VoiceAudio->Play(); }
		}
	}
}

FString AAshfallVehicleDirector::PostPrompt(const AAshfallVehiclePost& Post) const
{
	const FAshfallCargoMission* M = MissionValue.Get();
	switch (Post.Kind)
	{
	case EAshfallPostKind::Dispatch: return M ? M->DispatchPrompt() : FString();
	case EAshfallPostKind::Loading: return RescueInHands && RescueInHands() ? TEXT("E · Secure Pip in the truck bed") : TEXT("E · Seat crate on the Mule");
	case EAshfallPostKind::Receiver: return M ? M->ReceiverPrompt() : FString();
	case EAshfallPostKind::Cancel: return TEXT("E · Stand down freight run");
	case EAshfallPostKind::MuleRepair: return WorkshopValue ? WorkshopValue->RepairPrompt() : FString();
	case EAshfallPostKind::MuleMotor: return WorkshopValue ? WorkshopValue->MotorPrompt() : FString();
	case EAshfallPostKind::MuleRecovery: return TEXT("E · Recover parked Mule to dispatch");
	case EAshfallPostKind::HaulerRepair: return Hauler && Hauler->Model().Condition() >= 99.9f ? TEXT("E · Check Road Hauler · no repairs needed") : TEXT("E · Repair Road Hauler · 3 scrap coils");
	case EAshfallPostKind::HaulerMotor: return Hauler && Hauler->Model().MotorUpgraded() ? TEXT("E · Check installed hauler torque motor") : TEXT("E · Upgrade hauler torque motor · 5 scrap + 20 credits");
	case EAshfallPostKind::HaulerRecovery: return TEXT("E · Recover Road Hauler to its bay");
	case EAshfallPostKind::Upgrade: return WorkshopValue ? WorkshopValue->UpgradePrompt(Post.Index) : FString();
	case EAshfallPostKind::DepartureBoard: return WorkshopValue ? WorkshopValue->DeparturePrompt() : FString();
	case EAshfallPostKind::HaulerServiceBay: return Hauler && Hauler->ServiceBayOpen() ? TEXT("E · Close Road Hauler power bay") : TEXT("E · Inspect Road Hauler power bay");
	}
	return FString();
}

bool AAshfallVehicleDirector::PostEnabled(const AAshfallVehiclePost& Post) const
{
	const FAshfallCargoMission* M = MissionValue.Get();
	if (!M) return false;
	switch (Post.Kind)
	{
	case EAshfallPostKind::Loading: return M->LoadingEnabled();
	case EAshfallPostKind::Receiver: return M->ReceiverEnabled();
	case EAshfallPostKind::Cancel: return M->CancelEnabled();
	default: return true;
	}
}

FVector AAshfallVehicleDirector::ReceiverSlotsCentroid(bool bUnfilledOnly) const
{
	if (ReceiverSlots.Num() == 0) return PostOf(EAshfallPostKind::Receiver) ? PostOf(EAshfallPostKind::Receiver)->GetActorLocation() : ReceiverBay;
	FVector Sum = FVector::ZeroVector;
	int32 Count = 0;
	for (int32 I = 0; I < ReceiverSlots.Num(); ++I)
	{
		if (bUnfilledOnly && MissionValue && MissionValue->Progress().Delivered(I)) continue;
		Sum += ReceiverSlots[I].GetLocation();
		++Count;
	}
	if (Count > 0) return Sum / float(Count);
	for (const FTransform& T : ReceiverSlots) Sum += T.GetLocation();
	return Sum / float(ReceiverSlots.Num());
}

FVector AAshfallVehicleDirector::PostInteractionLocation(const AAshfallVehiclePost& Post) const
{
	if (Post.Kind == EAshfallPostKind::Receiver && MissionValue && MissionValue->CarryingFromVehicle() && ReceiverSlots.Num() > 0)
	{
		return ReceiverSlotsCentroid(true);
	}
	return Post.GetActorLocation();
}

float AAshfallVehicleDirector::PostInteractionRadius(const AAshfallVehiclePost& Post) const
{
	if (!PostEnabled(Post)) return 0.f;
	if (Post.Kind == EAshfallPostKind::Receiver && MissionValue && MissionValue->CarryingFromVehicle())
	{
		return FMath::Max(Post.Range, 550.f);
	}
	if (Post.Kind == EAshfallPostKind::Loading && MissionValue && MissionValue->LoadingEnabled())
	{
		return FMath::Max(Post.Range, 360.f);
	}
	return Post.Range;
}

int32 AAshfallVehicleDirector::PostInteractionPriority(const AAshfallVehiclePost& Post) const
{
	if (Post.Kind == EAshfallPostKind::Receiver && MissionValue && MissionValue->CarryingFromVehicle()) return 200;
	if (Post.Kind == EAshfallPostKind::Loading && MissionValue && MissionValue->LoadingEnabled()) return 200;
	return 0;
}

bool AAshfallVehicleDirector::PostRequiresFacing(const AAshfallVehiclePost& Post) const
{
	if (Post.Kind == EAshfallPostKind::Receiver && MissionValue && MissionValue->CarryingFromVehicle()) return false;
	if (Post.Kind == EAshfallPostKind::Loading && MissionValue && MissionValue->LoadingEnabled()) return false;
	return true;
}

void AAshfallVehicleDirector::UpdateReceiverDropIndicators(float Dt)
{
	if (!MissionValue || ReceiverSlots.Num() == 0 || !GetWorld()) return;
	if (!bDropIndicatorsBuilt)
	{
		bDropIndicatorsBuilt = true;
		UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"), nullptr, LOAD_Quiet | LOAD_NoWarn);
		UMaterialInterface* BaseMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Ashfall/Materials/M_WardStandard_Translucent.M_WardStandard_Translucent"), nullptr, LOAD_Quiet | LOAD_NoWarn);
		if (Cube && BaseMat)
		{
			for (int32 I = 0; I < ReceiverSlots.Num(); ++I)
			{
				const FTransform& Slot = ReceiverSlots[I];
				const FRotator YawRot(0.f, Slot.Rotator().Yaw, 0.f);

				UMaterialInstanceDynamic* PadMid = UMaterialInstanceDynamic::Create(BaseMat, this);
				PadMid->SetVectorParameterValue(TEXT("BaseColor"), FLinearColor(1.0f, 0.68f, 0.16f, 0.45f));
				PadMid->SetVectorParameterValue(TEXT("EmissiveColor"), FLinearColor(1.0f, 0.62f, 0.12f, 1.0f));
				PadMid->SetScalarParameterValue(TEXT("EmissiveScale"), 2.2f);
				UStaticMeshComponent* Pad = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
				Pad->SetStaticMesh(Cube);
				Pad->SetMaterial(0, PadMid);
				Pad->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Pad->SetCastShadow(false);
				Pad->SetCanEverAffectNavigation(false);
				Pad->SetWorldLocationAndRotation(Slot.GetLocation() + FVector(0.f, 0.f, 1.5f), YawRot);
				Pad->SetWorldScale3D(FVector(0.62f, 0.62f, 0.03f));
				Pad->SetVisibility(false);
				Pad->RegisterComponent();
				ReceiverDropPads.Add(Pad);
				ReceiverDropPadMids.Add(PadMid);

				UMaterialInstanceDynamic* GhostMid = UMaterialInstanceDynamic::Create(BaseMat, this);
				GhostMid->SetVectorParameterValue(TEXT("BaseColor"), FLinearColor(1.0f, 0.72f, 0.22f, 0.16f));
				GhostMid->SetVectorParameterValue(TEXT("EmissiveColor"), FLinearColor(1.0f, 0.62f, 0.12f, 1.0f));
				GhostMid->SetScalarParameterValue(TEXT("EmissiveScale"), 1.6f);
				UStaticMeshComponent* Ghost = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
				Ghost->SetStaticMesh(Cube);
				Ghost->SetMaterial(0, GhostMid);
				Ghost->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Ghost->SetCastShadow(false);
				Ghost->SetCanEverAffectNavigation(false);
				Ghost->SetWorldLocationAndRotation(Slot.GetLocation() + FVector(0.f, 0.f, 24.f), YawRot);
				Ghost->SetWorldScale3D(FVector(0.54f, 0.54f, 0.46f));
				Ghost->SetVisibility(false);
				Ghost->RegisterComponent();
				ReceiverDropGhosts.Add(Ghost);
				ReceiverDropGhostMids.Add(GhostMid);
			}
			ReceiverDropLight = NewObject<UPointLightComponent>(this, NAME_None, RF_Transient);
			ReceiverDropLight->SetLightColor(FLinearColor(1.0f, 0.68f, 0.22f));
			ReceiverDropLight->SetAttenuationRadius(340.f);
			ReceiverDropLight->SetIntensity(2400.f);
			ReceiverDropLight->SetCastShadows(false);
			ReceiverDropLight->SetWorldLocation(ReceiverSlotsCentroid(false) + FVector(0.f, 0.f, 165.f));
			ReceiverDropLight->SetVisibility(false);
			ReceiverDropLight->RegisterComponent();
		}
	}

	const FAshfallCargoProgress& P = MissionValue->Progress();
	const bool bShowZone = P.Active() && !P.ReadyToPay()
		&& (P.AllLoaded() || P.DeliveredCount() > 0 || MissionValue->CarryingFromVehicle());
	const bool bCarryingForDrop = MissionValue->CarryingFromVehicle();
	DropPulseClock += FMath::Max(0.f, Dt);
	const float Wave = 0.5f + 0.5f * FMath::Sin(DropPulseClock * 3.6f);
	const float PadAlpha = bCarryingForDrop ? FMath::Lerp(0.42f, 0.65f, Wave) : 0.34f;
	const float GhostAlpha = bCarryingForDrop ? FMath::Lerp(0.14f, 0.28f, Wave) : 0.12f;
	const float PadEmissive = bCarryingForDrop ? FMath::Lerp(2.2f, 3.8f, Wave) : 1.6f;
	const float GhostEmissive = bCarryingForDrop ? FMath::Lerp(1.6f, 3.0f, Wave) : 1.1f;

	for (int32 I = 0; I < ReceiverDropPads.Num(); ++I)
	{
		const bool bVisible = bShowZone && !P.Delivered(I);
		if (ReceiverDropPads[I]) ReceiverDropPads[I]->SetVisibility(bVisible);
		if (ReceiverDropGhosts.IsValidIndex(I) && ReceiverDropGhosts[I]) ReceiverDropGhosts[I]->SetVisibility(bVisible);
		if (bVisible && ReceiverDropPadMids.IsValidIndex(I) && ReceiverDropPadMids[I])
		{
			ReceiverDropPadMids[I]->SetVectorParameterValue(TEXT("BaseColor"), FLinearColor(1.0f, 0.68f, 0.16f, PadAlpha));
			ReceiverDropPadMids[I]->SetScalarParameterValue(TEXT("EmissiveScale"), PadEmissive);
		}
		if (bVisible && ReceiverDropGhostMids.IsValidIndex(I) && ReceiverDropGhostMids[I])
		{
			ReceiverDropGhostMids[I]->SetVectorParameterValue(TEXT("BaseColor"), FLinearColor(1.0f, 0.72f, 0.22f, GhostAlpha));
			ReceiverDropGhostMids[I]->SetScalarParameterValue(TEXT("EmissiveScale"), GhostEmissive);
		}
	}
	if (ReceiverDropLight)
	{
		ReceiverDropLight->SetVisibility(bShowZone);
		if (bShowZone)
		{
			ReceiverDropLight->SetIntensity(bCarryingForDrop ? FMath::Lerp(2200.f, 3400.f, Wave) : 1600.f);
		}
	}
}

void AAshfallVehicleDirector::UsePost(const AAshfallVehiclePost& Post)
{
	FAshfallSessionCore* C = Core();
	FAshfallCargoMission* M = MissionValue.Get();
	if (!C || !M || !CanUse()) return;
	auto Service = [&](AAshfallVehicle* V, const TCHAR* Speaker, TFunctionRef<void(const FAshfallVehicleWorld&)> Do)
	{
		if (!V || !PlayerNear(Post.GetActorLocation(), Post.Range / 100.f + .1f)) return;
		const FAshfallVehicleWorld W = V->WorldFacts();
		if (W.bOccupied || !V->Parked()) { C->Notify(FString::Printf(TEXT("Park the %s and step out before using the service points."), *V->Model().ShortName()), Speaker); return; }
		if (M->CarryingCrate()) { C->Notify(TEXT("Place the crate before using the service points."), Speaker); return; }
		Do(W);
	};
	switch (Post.Kind)
	{
	case EAshfallPostKind::Dispatch: M->UseDispatch(); break;
	case EAshfallPostKind::Loading: if (RescueInHands && RescueInHands()) { if (RescueLoadTray) RescueLoadTray(); } else M->LoadCarried(); break;
	case EAshfallPostKind::Receiver: M->UseReceiver(); break;
	case EAshfallPostKind::Cancel: M->CancelRun(); break;
	case EAshfallPostKind::MuleRepair: Service(Mule, TEXT("Mule service"), [&](const FAshfallVehicleWorld& W) { WorkshopValue->UseRepairPost(W); }); break;
	case EAshfallPostKind::MuleMotor: Service(Mule, TEXT("Mule service"), [&](const FAshfallVehicleWorld& W) { WorkshopValue->UseMotorPost(W); }); break;
	case EAshfallPostKind::MuleRecovery:
		Service(Mule, TEXT("Mule service"), [&](const FAshfallVehicleWorld&)
		{
			M->RecoverRun();
			FString Why;
			Mule->TryRecover(Why);
			C->Notify(Why, TEXT("Mule service"));
			M->AnnounceServiceRecovery();
		});
		break;
	case EAshfallPostKind::HaulerRepair: Service(Hauler, TEXT("Road Hauler"), [&](const FAshfallVehicleWorld& W) { FString Why; Hauler->Model().TryRepair(W, Why); C->Notify(Why, TEXT("Road Hauler")); }); break;
	case EAshfallPostKind::HaulerMotor: Service(Hauler, TEXT("Road Hauler"), [&](const FAshfallVehicleWorld& W) { FString Why; Hauler->Model().TryUpgradeMotor(W, Why); C->Notify(Why, TEXT("Road Hauler")); }); break;
	case EAshfallPostKind::HaulerRecovery: Service(Hauler, TEXT("Road Hauler"), [&](const FAshfallVehicleWorld&) { FString Why; Hauler->TryRecover(Why); C->Notify(Why, TEXT("Road Hauler")); }); break;
	case EAshfallPostKind::Upgrade:
		if (Mule && WorkshopValue && PlayerNear(Post.GetActorLocation(), Post.Range / 100.f) && !AAshfallVehicle::Driven())
			WorkshopValue->UseUpgrade(Post.Index, Mule->WorldFacts(), FVector::Dist(Mule->OriginTransform().GetLocation(), Post.GetActorLocation()) / 100.f);
		break;
	case EAshfallPostKind::HaulerServiceBay:
		if (Hauler && !M->CarryingCrate() && PlayerNear(Post.GetActorLocation(), Post.Range / 100.f + .1f))
		{
			FString Why;
			if (!Hauler->ToggleServiceBay(Why) && !Why.IsEmpty()) C->Notify(Why, TEXT("Road Hauler"));
		}
		break;
	case EAshfallPostKind::DepartureBoard:
		if (WorkshopValue && PlayerNear(Post.GetActorLocation(), Post.Range / 100.f) && !AAshfallVehicle::Driven()) WorkshopValue->DispatchPip();
		break;
	}
}

TSharedRef<FJsonObject> AAshfallVehicleDirector::NativeSnapshot() const
{
	TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
	TArray<TSharedPtr<FJsonValue>> All;
	if (Mule) { J->SetObjectField(TEXT("vehicle"), Mule->NativeSnapshot()); All.Add(MakeShared<FJsonValueObject>(Mule->NativeSnapshot())); }
	if (Hauler) All.Add(MakeShared<FJsonValueObject>(Hauler->NativeSnapshot()));
	if (PersonalMule)
	{
		const TSharedRef<FJsonObject> PS = PersonalMule->NativeSnapshot();
		J->SetObjectField(TEXT("personalMule"), PS);
		All.Add(MakeShared<FJsonValueObject>(PS));
	}
	J->SetArrayField(TEXT("vehicles"), All);
	J->SetStringField(TEXT("drivenId"), AAshfallVehicle::Driven() ? AAshfallVehicle::Driven()->VehicleId : FString());
	if (const FAshfallSessionCore* C = Core())
	{
		TSharedRef<FJsonObject> G = MakeShared<FJsonObject>();
		const FAshfallVehicleModel* PM = PersonalMule ? &PersonalMule->Model() : nullptr;
		G->SetBoolField(TEXT("owned"), PM ? PM->IsOwned() : false);
		G->SetBoolField(TEXT("roadworthy"), PM ? PM->IsRoadworthy() : false);
		G->SetNumberField(TEXT("drivenMeters"), PersonalMuleDrivenMeters);
		G->SetBoolField(TEXT("testDriveDone"), C->HasFlag(TEXT("garage:test_drive_done")));
		G->SetBoolField(TEXT("shakedownReachedGrowers"), C->HasFlag(TEXT("garage:shakedown_reached_growers")));
		G->SetBoolField(TEXT("operational"), C->HasFlag(TEXT("garage:operational")));
		G->SetNumberField(TEXT("upgradeCount"), PM ? PM->Modular().UpgradeCount() : 0);
		G->SetArrayField(TEXT("bay1Center"), AshfallJson::MakeVector3Array(FAshfallUnitySpace::PositionToUnity(GarageBay1Center)));
		J->SetObjectField(TEXT("garage"), G);
	}
	if (const FAshfallCargoMission* M = MissionValue.Get())
	{
		TSharedRef<FJsonObject> Mi = MakeShared<FJsonObject>();
		Mi->SetBoolField(TEXT("accepted"), M->Progress().Accepted());
		Mi->SetBoolField(TEXT("paid"), M->Progress().Paid());
		Mi->SetNumberField(TEXT("loadedCount"), M->LoadedCount());
		Mi->SetNumberField(TEXT("deliveredCount"), M->DeliveredCount());
		Mi->SetNumberField(TEXT("carriedIndex"), M->CarriedIndex());
		Mi->SetStringField(TEXT("objective"), M->Objective());
		Mi->SetStringField(TEXT("stage"), M->Stage());
		Mi->SetBoolField(TEXT("handlingCargo"), M->HandlingCargo());
		Mi->SetNumberField(TEXT("loadedMassKg"), M->LoadedMassKg(MotionValue.Attached()));
		Mi->SetBoolField(TEXT("vehicleAtReceiver"), M->World.VehicleAtReceiver && M->World.VehicleAtReceiver());
		Mi->SetBoolField(TEXT("vehicleParked"), M->World.VehicleParked && M->World.VehicleParked());
		TArray<TSharedPtr<FJsonValue>> CrateRows;
		for (int32 I = 0; I < Crates.Num(); ++I)
		{
			if (!Crates[I]) continue;
			TSharedRef<FJsonObject> Cr = MakeShared<FJsonObject>();
			Cr->SetNumberField(TEXT("index"), I);
			Cr->SetArrayField(TEXT("position"), AshfallJson::MakeVector3Array(FAshfallUnitySpace::PositionToUnity(Crates[I]->GetActorLocation())));
			Cr->SetBoolField(TEXT("onVehicle"), M->Seat(I) == EAshfallCrateSeat::Cargo);
			Cr->SetBoolField(TEXT("delivered"), M->Seat(I) == EAshfallCrateSeat::Receiver);
			Cr->SetBoolField(TEXT("interactive"), M->CrateInteractive(I));
			CrateRows.Add(MakeShared<FJsonValueObject>(Cr));
		}
		Mi->SetArrayField(TEXT("crates"), CrateRows);
		auto Point = [&](EAshfallPostKind Kind, const TCHAR* Name)
		{
			if (const AAshfallVehiclePost* P = PostOf(Kind))
			{
				TSharedRef<FJsonObject> Pj = MakeShared<FJsonObject>();
				Pj->SetArrayField(TEXT("position"), AshfallJson::MakeVector3Array(FAshfallUnitySpace::PositionToUnity(P->GetActorLocation())));
				Pj->SetStringField(TEXT("prompt"), PostPrompt(*P));
				Pj->SetBoolField(TEXT("interactive"), PostEnabled(*P));
				Mi->SetObjectField(Name, Pj);
			}
		};
		Point(EAshfallPostKind::Dispatch, TEXT("dispatch"));
		Point(EAshfallPostKind::Loading, TEXT("loadingPoint"));
		Point(EAshfallPostKind::Receiver, TEXT("receiver"));
		Point(EAshfallPostKind::Cancel, TEXT("cancelPost"));
		TSharedRef<FJsonObject> Voice = MakeShared<FJsonObject>();
		Voice->SetNumberField(TEXT("queuedCount"), M->Voice.Queued());
		Voice->SetNumberField(TEXT("playedCount"), M->Voice.Played());
		Voice->SetBoolField(TEXT("captionAllowsPlayback"), M->Voice.CaptionAllowsPlayback());
		Mi->SetObjectField(TEXT("voice"), Voice);
		Mi->SetStringField(TEXT("lastStance"), LastStance);
		J->SetObjectField(TEXT("mission"), Mi);
	}
	if (WorkshopValue)
	{
		TSharedRef<FJsonObject> Jo = MakeShared<FJsonObject>();
		Jo->SetBoolField(TEXT("freightPaid"), WorkshopValue->FreightPaid());
		Jo->SetBoolField(TEXT("canDispatch"), WorkshopValue->CanDispatchPip());
		Jo->SetBoolField(TEXT("pipAvailable"), WorkshopValue->PipAvailable());
		J->SetObjectField(TEXT("journey"), Jo);
	}
	return J;
}

bool AAshfallVehicleDirector::HandleCommand(const FString& Name, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	if (!Name.StartsWith(TEXT("dev.vehicle.")) && !Name.StartsWith(TEXT("dev.garage."))) return false;
	if (Name == TEXT("dev.garage.open_bay"))
	{
		FString Id = TEXT("personal_mule");
		FString SlotStr = TEXT("wheel_fl");
		if (Args.IsValid()) { Args->TryGetStringField(TEXT("vehicle"), Id); Args->TryGetStringField(TEXT("slot"), SlotStr); }
		AAshfallVehicle* Target = AAshfallVehicle::FindById(GetWorld(), Id);
		if (!Target) Target = PersonalMule.Get();
		if (!Target) { OutError = TEXT("unknown_vehicle: ") + Id; return true; }
		const TOptional<EAshfallMuleSlot> OptSlot = FAshfallMuleModularState::SlotFromId(SlotStr);
		if (UAshfallStations* Stations = UAshfallStations::Get(this))
		{
			Stations->OpenGarageBay(Target, OptSlot.Get(EAshfallMuleSlot::WheelFL));
			return true;
		}
		OutError = TEXT("stations_unavailable");
		return true;
	}
	// "id" is the mailbox command id, so the vehicle is named by "vehicle".
	FString Id = TEXT("yard_mule");
	if (Args.IsValid()) Args->TryGetStringField(TEXT("vehicle"), Id);
	AAshfallVehicle* V = AAshfallVehicle::FindById(GetWorld(), Id);
	if (!V) { OutError = TEXT("unknown_vehicle: ") + Id; return true; }
	if (Name == TEXT("dev.vehicle.enter"))
	{
		FString Result;
		if (!V->TryEnter(Player(), Result)) OutError = TEXT("refused: ") + Result;
		return true;
	}
	if (Name == TEXT("dev.vehicle.exit")) { FString Why; if (!V->TryExit(Why)) OutError = TEXT("refused: ") + Why; return true; }
	if (Name == TEXT("dev.vehicle.drive"))
	{
		double Throttle = 0, Steer = 0, Seconds = 1;
		bool bBrake = false;
		if (Args.IsValid()) { Args->TryGetNumberField(TEXT("throttle"), Throttle); Args->TryGetNumberField(TEXT("steer"), Steer); Args->TryGetNumberField(TEXT("seconds"), Seconds); Args->TryGetBoolField(TEXT("brake"), bBrake); }
		V->SetQaInput(FVector2D(FMath::Clamp(Steer, -1.0, 1.0), FMath::Clamp(Throttle, -1.0, 1.0)), bBrake, FMath::Clamp(float(Seconds), 0.f, 30.f));
		return true;
	}
	if (Name == TEXT("dev.vehicle.recover")) { FString Why; if (!V->TryRecover(Why)) OutError = TEXT("refused: ") + Why; return true; }
	if (Name == TEXT("dev.vehicle.pose"))
	{
		const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
		double Yaw = 0;
		if (!Args.IsValid() || !Args->TryGetArrayField(TEXT("position"), P) || !P || P->Num() != 3) { OutError = TEXT("bad_args: position [x,y,z] (Unity metres)"); return true; }
		Args->TryGetNumberField(TEXT("yaw"), Yaw);
		V->SetUnityPose(FVector((*P)[0]->AsNumber(), (*P)[1]->AsNumber(), (*P)[2]->AsNumber()), float(Yaw));
		return true;
	}
	if (Name == TEXT("dev.vehicle.buy_starter"))
	{
		AAshfallVehicle* Target = PersonalMule ? PersonalMule.Get() : V;
		Target->Model().SetOwned(true);
		if (FAshfallSessionCore* C = Core())
		{
			C->SetFlag(TEXT("garage:mule_owned"));
			if (C->Journal()) C->Journal()->Track(TEXT("garage:roadworthy"));
		}
		return true;
	}
	if (Name == TEXT("dev.vehicle.install_part"))
	{
		FString SlotStr, ItemStr, VariantStr;
		if (!Args.IsValid() || !Args->TryGetStringField(TEXT("slot"), SlotStr)) { OutError = TEXT("bad_args: slot"); return true; }
		const TOptional<EAshfallMuleSlot> OptSlot = FAshfallMuleModularState::SlotFromId(SlotStr);
		if (!OptSlot.IsSet()) { OutError = TEXT("unknown_slot: ") + SlotStr; return true; }
		Args->TryGetStringField(TEXT("item"), ItemStr);
		Args->TryGetStringField(TEXT("variant"), VariantStr);
		FString Msg;
		const bool bOk = !ItemStr.IsEmpty()
			? V->Model().TryInstallItem(*OptSlot, FName(*ItemStr), Msg)
			: V->Model().TryInstallPart(*OptSlot, FName(*VariantStr), Msg);
		if (!bOk) OutError = TEXT("refused: ") + Msg;
		return true;
	}
	if (Name == TEXT("dev.vehicle.remove_part"))
	{
		FString SlotStr;
		if (!Args.IsValid() || !Args->TryGetStringField(TEXT("slot"), SlotStr)) { OutError = TEXT("bad_args: slot"); return true; }
		const TOptional<EAshfallMuleSlot> OptSlot = FAshfallMuleModularState::SlotFromId(SlotStr);
		if (!OptSlot.IsSet()) { OutError = TEXT("unknown_slot: ") + SlotStr; return true; }
		FString Msg;
		if (!V->Model().TryRemovePart(*OptSlot, Msg)) OutError = TEXT("refused: ") + Msg;
		return true;
	}
	if (Name == TEXT("dev.vehicle.toggle_hood")) { V->Model().ToggleHood(); return true; }
	if (Name == TEXT("dev.vehicle.toggle_cassette")) { V->Model().ToggleCassette(); return true; }
	if (Name == TEXT("dev.vehicle.park_bay"))
	{
		if (PersonalMule) { FString Msg; PersonalMule->TryRecover(Msg); }
		else { FString Msg; V->TryRecover(Msg); }
		return true;
	}
	if (Name == TEXT("dev.vehicle.mount_pip") || Name == TEXT("dev.vehicle.unmount_pip"))
	{
		AAshfallPip* Pip = nullptr;
		if (TActorIterator<AAshfallPip> It(GetWorld()); It) { Pip = *It; }
		if (!Pip) { OutError = TEXT("pip_not_found"); return true; }
		FString Msg;
		const bool bOk = (Name == TEXT("dev.vehicle.mount_pip")) ? Pip->TryMountOnVehicle(V, Msg) : Pip->TryUnmountFromVehicle(Msg);
		if (!bOk) OutError = TEXT("refused: ") + Msg;
		return true;
	}
	OutError = TEXT("unknown_command: ") + Name;
	return true;
}
