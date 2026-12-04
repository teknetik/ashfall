#include "Vehicles/AshfallVehicle.h"

#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Engine/OverlapResult.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"
#include "Player/AshfallCharacter.h"
#include "World/AshfallTimeSubsystem.h"
#include "Vehicles/AshfallBodyPose.h"

TWeakObjectPtr<AAshfallVehicle> AAshfallVehicle::DrivenVehicle;

namespace
{
	constexpr float Gravity = 9.81f;
	TArray<TSharedPtr<FJsonValue>> Vec(const FVector& V)
	{
		return { MakeShared<FJsonValueNumber>(V.X), MakeShared<FJsonValueNumber>(V.Y), MakeShared<FJsonValueNumber>(V.Z) };
	}
}

AAshfallVehicle::AAshfallVehicle()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	Chassis = CreateDefaultSubobject<UBoxComponent>(TEXT("Chassis"));
	Chassis->SetCollisionProfileName(TEXT("PhysicsActor"));
	Chassis->SetSimulatePhysics(true);
	Chassis->SetNotifyRigidBodyCollision(true);
	Chassis->SetHiddenInGame(true);
	RootComponent = Chassis;
	CameraArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraArm"));
	CameraArm->SetupAttachment(Chassis);
	CameraArm->SetUsingAbsoluteRotation(true);
	CameraArm->bDoCollisionTest = true;
	CameraArm->ProbeSize = 23.f;
	DriveCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("DriveCamera"));
	DriveCamera->SetupAttachment(CameraArm);
	DriveCamera->SetAutoActivate(false);
	DriveCamera->FieldOfView = FAshfallUnitySpace::VerticalToHorizontalFov(50.f);
	ModelValue = MakeUnique<FAshfallVehicleModel>();
}

FTransform AAshfallVehicle::OriginTransform() const
{
	return FTransform(-ChassisCentre) * GetActorTransform();
}

void AAshfallVehicle::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BuildComponents();
}

void AAshfallVehicle::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	if (PartComponents.Num() == 0) BuildComponents();
}

void AAshfallVehicle::BuildComponents()
{
	Chassis->SetBoxExtent(ChassisHalfSize);
	for (UStaticMeshComponent* C : PartComponents) if (C) C->DestroyComponent();
	for (TPair<FName, TObjectPtr<USceneComponent>>& P : PivotComponents) if (P.Value) P.Value->DestroyComponent();
	for (USpotLightComponent* L : LampComponents) if (L) L->DestroyComponent();
	PartComponents.Reset();
	PivotComponents.Reset();
	LampComponents.Reset();
	const FTransform FromOrigin(-ChassisCentre);
	for (const FAshfallVehiclePivot& P : Pivots)
	{
		USceneComponent* S = NewObject<USceneComponent>(this, NAME_None, RF_Transient);
		S->SetupAttachment(Chassis);
		S->SetRelativeTransform(P.Rest * FromOrigin);
		S->RegisterComponent();
		PivotComponents.Add(P.Name, S);
	}
	for (const FAshfallVehiclePart& Part : Parts)
	{
		if (!Part.Mesh) continue;
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		C->SetStaticMesh(Part.Mesh);
		for (int32 I = 0; I < Part.Materials.Num(); ++I) if (Part.Materials[I]) C->SetMaterial(I, Part.Materials[I]);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(Part.bCastShadows);
		C->SetMobility(EComponentMobility::Movable);
		TObjectPtr<USceneComponent>* Pivot = Part.Pivot.IsNone() ? nullptr : PivotComponents.Find(Part.Pivot);
		C->SetupAttachment(Pivot ? Pivot->Get() : Chassis.Get());
		C->SetRelativeTransform(Pivot ? Part.Relative : Part.Relative * FromOrigin);
		C->RegisterComponent();
		PartComponents.Add(C);
	}
	for (const FAshfallVehicleLamp& Lamp : Lamps)
	{
		USpotLightComponent* L = NewObject<USpotLightComponent>(this, NAME_None, RF_Transient);
		L->SetupAttachment(Chassis);
		L->SetRelativeTransform(Lamp.Local * FromOrigin);
		L->SetIntensity(Lamp.Intensity);
		L->SetAttenuationRadius(Lamp.AttenuationRadius);
		L->SetOuterConeAngle(Lamp.OuterConeAngle);
		L->SetLightColor(Lamp.Color);
		L->SetCastShadows(false);
		L->SetVisibility(false);
		L->RegisterComponent();
		LampComponents.Add(L);
	}
	CameraArm->SetRelativeLocation(CameraFocus - ChassisCentre);
	CameraArm->TargetArmLength = DrivingCameraBoom;
	WheelState.SetNum(Wheels.Num());
}

void AAshfallVehicle::BeginPlay()
{
	Super::BeginPlay();
	FAshfallVehicleModel& M = *ModelValue;
	M.VehicleId = VehicleId; M.DisplayName = DisplayName;
	M.BaseMass = BaseMass; M.MotorTorque = MotorTorque; M.BrakeTorque = BrakeTorque;
	M.MaxForwardSpeed = MaxForwardSpeed; M.MaxReverseSpeed = MaxReverseSpeed; M.MaxSteerAngle = MaxSteerAngle;
	M.SteeringWheelDegrees = SteeringWheelDegrees; M.SteerRate = SteerRate; M.AntiRoll = AntiRoll;
	M.AxleReference = AxleReference; M.HalfTrack = HalfTrack; M.MaxExitSpeed = MaxExitSpeed; M.EntryRange = EntryRange;
	M.SavedEnvelopeCentre = SavedEnvelopeCentre; M.SavedEnvelopeSize = SavedEnvelopeSize;
	M.JourneyEnvelopeCentre = JourneyEnvelopeCentre; M.JourneyEnvelopeSize = JourneyEnvelopeSize;
	M.BaseRangeMetres = BaseRangeMetres; M.UpgradedRangeMetres = UpgradedRangeMetres; M.CellRangeMetres = CellRangeMetres;
	M.UpgradedForwardSpeed = UpgradedForwardSpeed;
	if (UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this)) M.Session = &S->GetCore();
	M.Restore(nullptr);
	InitialPose = OriginTransform();
	Chassis->SetMassOverrideInKg(NAME_None, BaseMass, true);
	Chassis->SetCenterOfMass(CentreOfMass - ChassisCentre);
	Chassis->SetLinearDamping(.12f);
	Chassis->SetAngularDamping(2.5f);
	Chassis->OnComponentHit.AddDynamic(this, &AAshfallVehicle::OnChassisHit);
	if (MotorSound)
	{
		MotorAudio = NewObject<UAudioComponent>(this, NAME_None, RF_Transient);
		MotorAudio->SetupAttachment(Chassis);
		MotorAudio->SetSound(MotorSound);
		MotorAudio->bAutoActivate = false;
		MotorAudio->RegisterComponent();
	}
}

void AAshfallVehicle::EndPlay(const EEndPlayReason::Type Reason)
{
	if (DrivenVehicle.Get() == this) DrivenVehicle.Reset();
	Super::EndPlay(Reason);
}

AAshfallVehicle* AAshfallVehicle::FindById(const UWorld* World, const FString& Id)
{
	if (!World || Id.TrimStartAndEnd().IsEmpty()) return nullptr;
	AAshfallVehicle* Found = nullptr;
	int32 Count = 0;
	for (TActorIterator<AAshfallVehicle> It(World); It; ++It) if (It->VehicleId == Id) { Found = *It; ++Count; }
	return Count == 1 ? Found : nullptr; // C# ById: duplicates resolve to nothing
}

void AAshfallVehicle::SetQaInput(const FVector2D& Move, bool bBrake, float Seconds)
{
	QaMove = Move;
	bQaBrake = bBrake;
	QaUntil = GetWorld() ? GetWorld()->GetTimeSeconds() + Seconds : 0.f;
}

float AAshfallVehicle::SpeedMps() const { return Chassis ? Chassis->GetPhysicsLinearVelocity().Size() / 100.f : 0.f; }

bool AAshfallVehicle::PlayInput() const
{
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	return S && S->GetCore().bStarted && !S->IsModalOpen();
}

FAshfallVehicleWorld AAshfallVehicle::WorldFacts() const
{
	FAshfallVehicleWorld W;
	W.bPlaying = PlayInput();
	W.bOccupied = IsOccupied();
	W.SpeedMps = SpeedMps();
	W.bCargoBlocks = CargoBlocks && CargoBlocks();
	if (const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
		if (const APawn* P = PC->GetPawn()) W.PlayerDistance = FVector::Dist(P->GetActorLocation(), OriginTransform().GetLocation()) / 100.f;
	return W;
}

FVector AAshfallVehicle::UnityPosition() const { return FAshfallUnitySpace::PositionToUnity(OriginTransform().GetLocation()); }

float AAshfallVehicle::UnityYaw() const
{
	// Unity forward (+Z) is Unreal local +Y.
	const FVector Forward = FAshfallUnitySpace::DirectionToUnity(OriginTransform().GetUnitAxis(EAxis::Y));
	return FMath::RadiansToDegrees(FMath::Atan2(Forward.X, Forward.Z));
}

// ------------------------------------------------------------------ interaction

FText AAshfallVehicle::GetInteractionPrompt() const
{
	if (IsOccupied()) return FText::FromString(Model().DrivingPrompt(WorldFacts()));
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	return FText::FromString(Model().EntryPrompt(S && S->GetCore().bStarted));
}

FVector AAshfallVehicle::GetInteractionLocation() const
{
	return IsOccupied() ? OriginTransform().TransformPosition(SeatHip.GetLocation()) : OriginTransform().TransformPosition(EntryPoint);
}

float AAshfallVehicle::GetInteractionRadius() const
{
	if (IsOccupied()) return 600.f;
	if (CargoBlocks && CargoBlocks()) return 0.f; // C# RefreshEntryAvailability: the cab leaves the registry
	return EntryRange * 100.f;
}

void AAshfallVehicle::Interact(AAshfallCharacter* Instigator)
{
	FString Result;
	if (IsOccupied()) { if (Driver.Get() == Instigator) TryExit(Result); return; }
	TryEnter(Instigator, Result);
}

bool AAshfallVehicle::DoorClear(bool bRight) const
{
	if (DoorSweepHalfSize.IsNearlyZero()) return true;
	const FTransform O = OriginTransform();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(AshfallVehicleDoor), false, this);
	if (Driver.IsValid()) Q.AddIgnoredActor(Driver.Get());
	return !GetWorld()->OverlapBlockingTestByChannel(O.TransformPosition(bRight ? RightDoorSweep : LeftDoorSweep), O.GetRotation(), ECC_WorldStatic,
		FCollisionShape::MakeBox(DoorSweepHalfSize), Q);
}

bool AAshfallVehicle::TryEnter(AAshfallCharacter* Character, FString& OutResult)
{
	++EntryAttempts;
	auto Reject = [&](const TCHAR* Why) { LastEntryResult = Why; OutResult = Why; return false; };
	UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	if (IsOccupied()) return Reject(TEXT("already_occupied"));
	if (DrivenVehicle.IsValid()) return Reject(TEXT("another_vehicle_driven"));
	if (!S || !S->GetCore().bStarted) return Reject(TEXT("session_not_started"));
	if (S->IsModalOpen()) return Reject(TEXT("session_not_play"));
	if (!Character) return Reject(TEXT("player_missing"));
	if (!Parked()) return Reject(TEXT("vehicle_moving"));
	if (CargoBlocks && CargoBlocks())
	{
		S->GetCore().Notify(FString::Printf(TEXT("Place the crate before climbing into the %s."), *Model().ShortName()), DisplayName);
		return Reject(TEXT("cargo_in_hands_or_handling"));
	}
	if (FVector::Dist2D(Character->GetFeetLocation(), OriginTransform().TransformPosition(EntryPoint)) > EntryRange * 100.f + 50.f) return Reject(TEXT("outside_cab_entry_range"));
	if (!DoorClear(false))
	{
		S->GetCore().Notify(TEXT("The cab door needs clear space. Wait or move the hauler."), DisplayName);
		return Reject(TEXT("cab_door_obstructed"));
	}
	Driver = Character;
	DrivenVehicle = this;
	bExitRight = false;
	TransitionUntil = GetWorld()->GetTimeSeconds() + .6f;
	PreviousViewYaw = Character->GetViewYaw();
	PreviousViewPitch = Character->GetViewPitch();
	if (UCharacterMovementComponent* Move = Character->GetCharacterMovement())
	{
		Move->StopMovementImmediately();
		Move->DisableMovement();
	}
	Character->SetActorEnableCollision(false);
	// Unity fallback: player root (feet) one metre below the seat hip; Unreal's actor origin is the capsule centre.
	const FTransform O = OriginTransform();
	const FTransform Seat = SeatHip * O;
	const float HalfHeight = Character->GetCapsuleComponent() ? Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.f;
	const FVector Fwd = O.GetUnitAxis(EAxis::Y);
	const float FwdYaw = FMath::RadiansToDegrees(FMath::Atan2(Fwd.Y, Fwd.X));
	Character->SetActorLocationAndRotation(Seat.GetLocation() - Seat.GetRotation().GetUpVector() * (100.f - HalfHeight),
		FRotator(0.f, FwdYaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	Character->AttachToComponent(Chassis, FAttachmentTransformRules::KeepWorldTransform);
	Character->SetViewAngles(UnityYaw(), 15.f);
	DriveCamera->SetActive(true);
	if (APlayerController* PC = Cast<APlayerController>(Character->GetController())) PC->SetViewTargetWithBlend(this, .3f);
	LastEntryResult = TEXT("entered");
	OutResult = LastEntryResult;
	SeatedSince = GetWorld()->GetTimeSeconds();
	return true;
}

bool AAshfallVehicle::Trace(const FVector& From, const FVector& To, FHitResult& OutHit) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(AshfallVehicle), false, this);
	if (Driver.IsValid()) Q.AddIgnoredActor(Driver.Get());
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController()) if (PC->GetPawn()) Q.AddIgnoredActor(PC->GetPawn());
	// WheelColliders hit any static collider; some ported ground ignores the Visibility channel (Growers crossing, 2 Dec).
	// Multi-trace skips non-pawn-blocking triggers and start-penetrating hits so transient seam/curb grazes don't zero clearance.
	TArray<FHitResult> Hits;
	if (!GetWorld()->LineTraceMultiByObjectType(Hits, From, To, FCollisionObjectQueryParams(ECC_WorldStatic), Q)) return false;
	for (const FHitResult& H : Hits)
	{
		if (H.bStartPenetrating) continue;
		if (H.Component.IsValid() && H.Component->GetCollisionResponseToChannel(ECC_Pawn) != ECR_Block) continue;
		OutHit = H;
		return true;
	}
	return false;
}

bool AAshfallVehicle::TryGetSafeExit(FVector& OutFeet) const
{
	const FTransform O = OriginTransform();
	TArray<FVector> Choices = { LeftExit, RightExit };
	if (bAllowRearDismount) Choices.Add(RearExit);
	const float Radius = 35.f, Half = 90.f;
	for (const FVector& Local : Choices)
	{
		if (!FMath::IsNearlyZero(Local.X) && !DoorClear(Local.X < 0)) continue; // Unreal local -X is Unity +X (right)
		const FVector P = O.TransformPosition(Local);
		FHitResult Hit;
		if (!Trace(P + FVector(0, 0, 200), P - FVector(0, 0, 200), Hit) || Hit.ImpactNormal.Z < .85f) continue;
		// A crate roof is not a safe dismount: the exit must meet the road within one small step.
		const float Origin = O.GetLocation().Z;
		if (Hit.ImpactPoint.Z > Origin + 45.f || Hit.ImpactPoint.Z < Origin - 65.f) continue;
		const FVector Feet = Hit.ImpactPoint + FVector(0, 0, 2.5f);
		FCollisionQueryParams Q(SCENE_QUERY_STAT(AshfallVehicleExit), false, this);
		if (Driver.IsValid()) Q.AddIgnoredActor(Driver.Get());
		if (GetWorld()->OverlapBlockingTestByChannel(Feet + FVector(0, 0, Half + 2.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, Half), Q)) continue;
		OutFeet = Feet;
		return true;
	}
	return false;
}

bool AAshfallVehicle::TryExit(FString& OutReason)
{
	UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	const float Now = GetWorld()->GetTimeSeconds();
	if (!IsOccupied() || Now < TransitionUntil)
	{
		UE_LOG(LogTemp, Warning, TEXT("AshfallVehicle::TryExit ignored: occupied=%d transLeft=%.2f"), IsOccupied(), TransitionUntil - Now);
		return false;
	}
	if (!Parked())
	{
		OutReason = FString::Printf(TEXT("Stop the %s and apply the brake before stepping out."), *Model().ShortName());
		if (S) S->GetCore().Notify(OutReason, DisplayName);
		UE_LOG(LogTemp, Warning, TEXT("AshfallVehicle::TryExit rejected (moving): speed=%.3f maxExit=%.3f"), SpeedMps(), MaxExitSpeed);
		return false;
	}
	FVector Feet;
	if (!TryGetSafeExit(Feet))
	{
		OutReason = FString::Printf(TEXT("Both sides are obstructed. Move the %s to clear, supported ground."), *Model().ShortName());
		if (S) S->GetCore().Notify(OutReason, DisplayName);
		UE_LOG(LogTemp, Warning, TEXT("AshfallVehicle::TryExit rejected (obstructed) at pos=%s"), *OriginTransform().GetLocation().ToString());
		return false;
	}
	bExitRight = OriginTransform().InverseTransformPosition(Feet).X < 0;
	TransitionUntil = Now + .6f;
	FinishExit(Feet);
	return true;
}

void AAshfallVehicle::FinishExit(const FVector& Feet)
{
	AAshfallCharacter* C = Driver.Get();
	Driver.Reset();
	if (DrivenVehicle.Get() == this) DrivenVehicle.Reset();
	DriveCamera->SetActive(false);
	if (!C) return;
	AshfallBodyPose::Clear(C);
	C->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	C->SetActorEnableCollision(true);
	if (UCharacterMovementComponent* Move = C->GetCharacterMovement()) Move->SetMovementMode(MOVE_Walking);
	C->TeleportFeetTo(Feet);
	C->SetViewAngles(PreviousViewYaw, PreviousViewPitch);
	if (APlayerController* PC = Cast<APlayerController>(C->GetController())) PC->SetViewTargetWithBlend(C, .3f);
	Model().Changed.Broadcast();
}

// ------------------------------------------------------------------ poses, recovery, save

bool AAshfallVehicle::PoseClear(const FTransform& Origin) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(AshfallVehiclePose), false, this);
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController()) if (PC->GetPawn()) Q.AddIgnoredActor(PC->GetPawn());
	return !GetWorld()->OverlapBlockingTestByChannel(Origin.TransformPosition(ChassisCentre), Origin.GetRotation(), ECC_WorldStatic, FCollisionShape::MakeBox(ChassisHalfSize), Q);
}

bool AAshfallVehicle::SupportedAt(const FTransform& Origin) const
{
	for (const FAshfallVehicleWheel& W : Wheels)
	{
		const FVector P = Origin.TransformPosition(FVector(W.Local.X, W.Local.Y, 0));
		FHitResult Hit;
		if (!Trace(P + FVector(0, 0, 200), P - FVector(0, 0, 200), Hit) || Hit.ImpactNormal.Z < .85f || FMath::Abs(Hit.ImpactPoint.Z - Origin.GetLocation().Z) > 30.f) return false;
	}
	return Wheels.Num() > 0;
}

void AAshfallVehicle::SetUnityPose(const FVector& UnityPos, float UnityYawDegrees)
{
	const FQuat Rot = FAshfallUnitySpace::RotationToUnreal(FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(UnityYawDegrees)));
	const FTransform Origin(Rot, FAshfallUnitySpace::PositionToUnreal(UnityPos));
	const FTransform Actor = FTransform(ChassisCentre) * Origin;
	Chassis->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Chassis->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	SetActorTransform(Actor, false, nullptr, ETeleportType::ResetPhysics);
	bFuelKnown = false;
}

bool AAshfallVehicle::TryRecover(FString& OutMessage)
{
	const FTransform DepotPose = bHasDepot ? Depot : InitialPose;
	if (!IsPrimary() && (!PoseClear(DepotPose) || !SupportedAt(DepotPose)))
	{
		OutMessage = TEXT("The Road Hauler bay is obstructed or unsupported. Clear it before recovery.");
		return false;
	}
	if (IsOccupied())
	{
		FVector Feet = DepotPose.TransformPosition(FVector(180, 0, 0));
		FinishExit(Feet);
	}
	Chassis->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Chassis->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	SetActorTransform(FTransform(ChassisCentre) * DepotPose, false, nullptr, ETeleportType::ResetPhysics);
	bFuelKnown = false;
	OutMessage = IsPrimary() ? TEXT("Mule recovered to dispatch. Loaded freight and completed receipts are retained.") : TEXT("Road Hauler recovered to its bay.");
	Model().Changed.Broadcast();
	return true;
}

void AAshfallVehicle::RestoreState(const FAshfallVehicleState* State)
{
	if (IsOccupied()) FinishExit(OriginTransform().TransformPosition(LeftExit));
	Model().Restore(State);
	FTransform Target = bHasDepot ? Depot : InitialPose;
	if (Model().ValidPoseForThisVehicle(State))
	{
		const FVector P = FAshfallUnitySpace::PositionToUnreal(State->Position);
		FHitResult Hit;
		if (Trace(P + FVector(0, 0, 200), P - FVector(0, 0, 300), Hit) && Hit.ImpactNormal.Z > .85f && Hit.ImpactPoint.Z <= P.Z + 20.f)
		{
			const FQuat Rot = FAshfallUnitySpace::RotationToUnreal(FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(State->Yaw)));
			const FTransform Candidate(Rot, FVector(P.X, P.Y, Hit.ImpactPoint.Z + 10.f));
			const bool bNeedSupport = !IsPrimary() || !AshfallVehicleRules::ValidSavedPose(State);
			if (PoseClear(Candidate) && (!bNeedSupport || SupportedAt(Candidate))) Target = Candidate;
		}
	}
	if (!IsPrimary() && Target.Equals(bHasDepot ? Depot : InitialPose) && !PoseClear(Target))
	{
		if (UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this))
			S->GetCore().Notify(TEXT("The Road Hauler bay is occupied. Its current position is retained until space is clear."), DisplayName);
		return;
	}
	Chassis->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Chassis->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	SetActorTransform(FTransform(ChassisCentre) * Target, false, nullptr, ETeleportType::ResetPhysics);
	bFuelKnown = false;
}

void AAshfallVehicle::OnChassisHit(UPrimitiveComponent*, AActor* Other, UPrimitiveComponent*, FVector, const FHitResult&)
{
	if (Other == this || (Driver.IsValid() && Other == Driver.Get())) return;
	// Relative speed approximated by the chassis speed (Unity relativeVelocity of the contact).
	Model().ApplyImpact(SpeedMps(), GetWorld()->GetTimeSeconds());
}

// ------------------------------------------------------------------ tick

void AAshfallVehicle::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Dt <= 0 || !Chassis || !Chassis->IsSimulatingPhysics()) return;
	const float Mass = BaseMass + FMath::Max(0.f, LoadedMassKg ? LoadedMassKg() : 0.f);
	Chassis->SetMassOverrideInKg(NAME_None, Mass, true);
	const bool bPlay = PlayInput();
	// C# ConsumeJourneyFuel (flat distance since the last step).
	const FVector Here = OriginTransform().GetLocation();
	const float Distance = bFuelKnown ? FVector::Dist2D(Here, LastFuelPosition) / 100.f : 0.f;
	LastFuelPosition = Here;
	bFuelKnown = true;
	Model().ConsumeJourney(Distance, Dt, bPlay, IsOccupied(), Parked(), LoadedMassKg ? LoadedMassKg() : 0.f);
	UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	if (S && Model().TakeLowChargeNotice(IsOccupied(), bPlay))
		S->GetCore().Notify(TEXT("Mule charge low. Stop and press H to use a nano cell. Hold R for recovery to dispatch."), TEXT("Mule charge"));

	FVector2D Move = FVector2D::ZeroVector;
	bool bBrake = true;
	const bool bTransition = GetWorld()->GetTimeSeconds() < TransitionUntil;
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (IsOccupied() && bPlay && !bTransition && DoorWeight < .01f)
	{
		if (QaUntil > GetWorld()->GetTimeSeconds()) { Move = QaMove; bBrake = bQaBrake; }
		else if (PC)
		{
			// Digital keyboard axes, as C# DriveAxes restores them for vehicles.
			Move.X = (PC->IsInputKeyDown(EKeys::D) || PC->IsInputKeyDown(EKeys::Right) ? 1 : 0) - (PC->IsInputKeyDown(EKeys::A) || PC->IsInputKeyDown(EKeys::Left) ? 1 : 0);
			Move.Y = (PC->IsInputKeyDown(EKeys::W) || PC->IsInputKeyDown(EKeys::Up) ? 1 : 0) - (PC->IsInputKeyDown(EKeys::S) || PC->IsInputKeyDown(EKeys::Down) ? 1 : 0);
			bBrake = PC->IsInputKeyDown(EKeys::SpaceBar);
		}
	}
	// H: recharge from inside or beside the Mule (C# ExpeditionUpdate).
	if (IsPrimary() && PC && bPlay && PC->WasInputKeyJustPressed(EKeys::H) && S)
	{
		const FAshfallVehicleWorld W = WorldFacts();
		if (IsOccupied() || W.PlayerDistance <= EntryRange + 1)
		{
			FString Why;
			Model().TryRecharge(W, Why);
			S->GetCore().Notify(Why, TEXT("Mule charge"));
		}
	}
	ApplyPhysics(Dt, Move, bBrake);
	UpdateVisuals(Dt);
	UpdateCamera();
	UpdateDriverPose();
	if (MotorAudio)
	{
		const bool bRunning = IsOccupied() && bPlay;
		if (bRunning && !MotorAudio->IsPlaying()) MotorAudio->Play();
		if (!bRunning && MotorAudio->IsPlaying()) MotorAudio->Stop();
		const float Ratio = FMath::Clamp(SpeedMps() / FMath::Max(1.f, MaxForwardSpeed), 0.f, 1.f);
		MotorAudio->SetVolumeMultiplier(.08f + .13f * Ratio + .08f * FMath::Abs(Move.Y));
		MotorAudio->SetPitchMultiplier(.72f + .75f * Ratio + .12f * FMath::Abs(Move.Y));
	}
	// Headlights while driven at night (C# RoadHaulerLights: lamp strength; here the clock).
	const UAshfallTimeSubsystem* Time = GetWorld()->GetSubsystem<UAshfallTimeSubsystem>();
	const float Hour = Time ? Time->GetHour() : 12.f;
	const bool bNight = Hour < 6.5f || Hour > 18.5f;
	for (int32 I = 0; I < LampComponents.Num(); ++I)
		if (LampComponents[I]) LampComponents[I]->SetVisibility(bNight && (Lamps[I].bHeadlight ? IsOccupied() : (!IsOccupied() && ServiceWeight > .2f)));
	if (OriginTransform().GetLocation().Z < -800.f || OriginTransform().ContainsNaN()) { FString M; TryRecover(M); }
}

void AAshfallVehicle::ApplyPhysics(float Dt, const FVector2D& Move, bool bBraking)
{
	const float SafeDt = FMath::Clamp(Dt, 0.005f, 0.033f);
	const FTransform O = OriginTransform();
	const FVector Up = O.GetUnitAxis(EAxis::Z), Forward = O.GetUnitAxis(EAxis::Y), Right = -O.GetUnitAxis(EAxis::X);
	const FVector Velocity = Chassis->GetPhysicsLinearVelocity();
	const float Signed = FVector::DotProduct(Velocity, Forward) / 100.f;
	LastDrive = Model().Drive(Move, bBraking, Signed, Velocity.Size() / 100.f, SafeDt, Wheels.Num());
	const float Mass = Chassis->GetMass();
	const float WheelMass = Mass / FMath::Max(1, Wheels.Num());
	const FVector ComWorld = O.TransformPosition(CentreOfMass);
	for (int32 I = 0; I < Wheels.Num(); ++I)
	{
		const FAshfallVehicleWheel& W = Wheels[I];
		FWheelState& St = WheelState[I];
		St.SteerDegrees = I < 2 ? (I == 0 ? LastDrive.SteerLeft : LastDrive.SteerRight) : 0.f;
		St.Torque = LastDrive.TorquePerWheel;
		const FVector Top = O.TransformPosition(W.Local);
		FHitResult Hit;
		const bool bWasGrounded = St.bGrounded;
		St.PrevCompression = St.Compression;
		St.bGrounded = Trace(Top, Top - Up * (W.SuspensionDistance + W.Radius), Hit);
		if (!St.bGrounded) { St.Extension = W.SuspensionDistance; St.Compression = 0; St.Load = 0; continue; }
		St.Extension = FMath::Clamp(Hit.Distance - W.Radius, 0.f, W.SuspensionDistance);
		St.Compression = W.SuspensionDistance - St.Extension;
		St.Contact = Hit.ImpactPoint;
		St.Normal = Hit.ImpactNormal;
		// Suspension in SI: sprung weight + spring about the target position + clamped damper to avoid touch-down/hitch spikes.
		const float X = St.Compression / 100.f;
		const float Xdot = bWasGrounded ? FMath::Clamp((St.Compression - St.PrevCompression) / 100.f / SafeDt, -2.5f, 2.5f) : 0.f;
		const float MaxLoad = WheelMass * Gravity * 2.5f;
		const float Load = FMath::Clamp(WheelMass * Gravity + W.Spring * (X - W.TargetPosition * W.SuspensionDistance / 100.f) + W.Damper * Xdot, 0.f, MaxLoad);
		St.Load = Load;
		const FVector Centre = Top - Up * St.Extension;
		Chassis->AddForceAtLocation(Up * Load * 100.f, Centre);
		// Grip at a roll-stable height (Unity forceAppPointDistance equivalent).
		const FQuat SteerQ(Up, FMath::DegreesToRadians(St.SteerDegrees));
		const FVector WF = SteerQ.RotateVector(Forward), WR = SteerQ.RotateVector(Right);
		const FVector PointVelocity = Chassis->GetPhysicsLinearVelocityAtPoint(Hit.ImpactPoint) / 100.f;
		const float VF = FVector::DotProduct(PointVelocity, WF), VS = FVector::DotProduct(PointVelocity, WR);
		const float Radius = W.Radius / 100.f;
		float Long = LastDrive.TorquePerWheel / FMath::Max(.05f, Radius);
		const float BrakeMax = FMath::Abs(VF) * WheelMass / SafeDt;
		Long -= FMath::Sign(VF) * FMath::Min(LastDrive.BrakeTorque / FMath::Max(.05f, Radius), BrakeMax);
		Long = FMath::Clamp(Long, -W.ForwardGrip * Load, W.ForwardGrip * Load);
		const float Side = FMath::Clamp(-VS * WheelMass / SafeDt * .5f, -W.SideGrip * Load, W.SideGrip * Load);
		const FVector TireForceAt(Hit.ImpactPoint.X, Hit.ImpactPoint.Y, FMath::Lerp(Hit.ImpactPoint.Z, ComWorld.Z, 0.75f));
		Chassis->AddForceAtLocation((WF * Long + WR * Side) * 100.f, TireForceAt);
		St.Spin += VF / FMath::Max(.05f, Radius) * SafeDt;
	}
	// Anti-roll per axle pair (C# AntiRoll), clamped for variable frame steps.
	for (int32 A = 0; A + 1 < Wheels.Num(); A += 2)
	{
		const FWheelState &L = WheelState[A], &R = WheelState[A + 1];
		const float LT = L.bGrounded ? L.Extension / FMath::Max(1.f, Wheels[A].SuspensionDistance) : 1.f;
		const float RT = R.bGrounded ? R.Extension / FMath::Max(1.f, Wheels[A + 1].SuspensionDistance) : 1.f;
		const float Force = FMath::Clamp((LT - RT) * Model().AntiRollStiffness(), -WheelMass * Gravity * 1.2f, WheelMass * Gravity * 1.2f);
		if (L.bGrounded) Chassis->AddForceAtLocation(-Up * Force * 100.f, O.TransformPosition(Wheels[A].Local));
		if (R.bGrounded) Chassis->AddForceAtLocation(Up * Force * 100.f, O.TransformPosition(Wheels[A + 1].Local));
	}
	// C# fixed cap: excess flat speed is pushed back without teleporting.
	const FVector Flat = FVector::VectorPlaneProject(Velocity, Up) / 100.f;
	if (Flat.Size() > LastDrive.SpeedCap * 1.15f)
		Chassis->AddForce(-Flat.GetSafeNormal() * (Flat.Size() - LastDrive.SpeedCap) * Mass * 3.f * 100.f);
}

void AAshfallVehicle::UpdateVisuals(float Dt)
{
	const bool bTransition = GetWorld()->GetTimeSeconds() < TransitionUntil;
	DoorWeight = FMath::FInterpConstantTo(DoorWeight, bTransition ? 1.f : 0.f, Dt, 2.2f);
	if (IsOccupied() || !Parked()) bServiceOpen = false;
	ServiceWeight = FMath::FInterpConstantTo(ServiceWeight, bServiceOpen ? 1.f : 0.f, Dt, 2.2f);
	const FTransform FromOrigin(-ChassisCentre);
	for (int32 I = 0; I < Wheels.Num() && I < WheelState.Num(); ++I)
	{
		const FAshfallVehicleWheel& W = Wheels[I];
		const FWheelState& St = WheelState[I];
		// Displacement from the authored rest (target position) along the vehicle up axis.
		const float Rise = (W.SuspensionDistance * (1 - W.TargetPosition)) - St.Extension;
		const FQuat Steer(FVector::UpVector, FMath::DegreesToRadians(St.SteerDegrees));
		auto Place = [&](FName Name, bool bSpin)
		{
			const FAshfallVehiclePivot* P = Pivots.FindByPredicate([Name](const FAshfallVehiclePivot& X) { return X.Name == Name; });
			TObjectPtr<USceneComponent>* C = PivotComponents.Find(Name);
			if (!P || !C || !*C) return;
			FTransform T = P->Rest;
			const FQuat Spin = bSpin ? FQuat(FVector(-1, 0, 0), St.Spin) : FQuat::Identity; // axle = vehicle right (Unreal local -X)
			T.SetRotation(Steer * Spin * T.GetRotation());
			T.AddToTranslation(FVector(0, 0, Rise));
			(*C)->SetRelativeTransform(T * FromOrigin);
		};
		Place(W.UprightPivot, false);
		Place(W.WheelPivot, true);
	}
	// C# AnimateMechanism: wishbones follow the hub, the shock rod and coil foot ride with .24/.31 of the travel.
	auto PivotRest = [this](FName Name) -> const FAshfallVehiclePivot* { return Pivots.FindByPredicate([Name](const FAshfallVehiclePivot& X) { return X.Name == Name; }); };
	auto SetPivot = [this, &FromOrigin](FName Name, const FTransform& T) { if (TObjectPtr<USceneComponent>* C = PivotComponents.Find(Name)) if (*C) (*C)->SetRelativeTransform(T * FromOrigin); };
	for (const FAshfallVehicleSuspension& S : Suspension)
	{
		if (!Wheels.IsValidIndex(S.Wheel) || !WheelState.IsValidIndex(S.Wheel)) continue;
		const FAshfallVehicleWheel& W = Wheels[S.Wheel];
		const float Rise = W.SuspensionDistance * (1 - W.TargetPosition) - WheelState[S.Wheel].Extension;
		const FAshfallVehiclePivot* HubPivot = PivotRest(!W.UprightPivot.IsNone() ? W.UprightPivot : W.WheelPivot);
		const FVector Hub = HubPivot ? HubPivot->Rest.GetLocation() : W.Local;
		auto Aim = [&](FName Name, const FVector& Outer)
		{
			const FAshfallVehiclePivot* P = PivotRest(Name);
			if (!P) return;
			const FVector From = (Outer - P->Rest.GetLocation()).GetSafeNormal(), To = (Outer + FVector(0, 0, Rise) - P->Rest.GetLocation()).GetSafeNormal();
			FTransform T = P->Rest;
			T.SetRotation(FQuat::FindBetweenNormals(From, To) * T.GetRotation());
			SetPivot(Name, T);
		};
		for (FName A : S.LowerArms) Aim(A, Hub - FVector(0, 0, 5));
		for (FName A : S.UpperArms) Aim(A, Hub + FVector(0, 0, 23));
		const FAshfallVehiclePivot* Body = PivotRest(S.ShockBody);
		const FAshfallVehiclePivot* Rod = PivotRest(S.ShockRod);
		if (!Body || !Rod) continue;
		const FVector Top = Body->Rest.GetLocation(), Bottom0 = Rod->Rest.GetLocation(), Lift(0, 0, Rise * .24f / .31f);
		const FQuat Turn = FQuat::FindBetweenVectors(Top - Bottom0, Top - (Bottom0 + Lift));
		FTransform BT = Body->Rest; BT.SetRotation(Turn * BT.GetRotation()); SetPivot(S.ShockBody, BT);
		FTransform RT = Rod->Rest; RT.SetRotation(Turn * RT.GetRotation()); RT.AddToTranslation(Lift); SetPivot(S.ShockRod, RT);
		if (const FAshfallVehiclePivot* Coil = PivotRest(S.Coil)) { FTransform CT = Coil->Rest; CT.SetRotation(Turn * CT.GetRotation()); CT.AddToTranslation(Lift); SetPivot(S.Coil, CT); }
		if (const FAshfallVehiclePivot* Foot = PivotRest(S.Foot)) { FTransform FT = Foot->Rest; FT.AddToTranslation(Lift); SetPivot(S.Foot, FT); }
	}
	if (const FAshfallVehiclePivot* P = Pivots.FindByPredicate([this](const FAshfallVehiclePivot& X) { return X.Name == SteeringPivot; }))
		if (TObjectPtr<USceneComponent>* C = PivotComponents.Find(SteeringPivot))
		{
			FTransform T = P->Rest;
			T.SetRotation(FQuat(SteeringAxis.GetSafeNormal(), FMath::DegreesToRadians(Model().SteerState() * SteeringWheelDegrees)) * T.GetRotation());
			(*C)->SetRelativeTransform(T * FromOrigin);
		}
	for (const FAshfallVehiclePivot& P : Pivots)
	{
		if (FMath::IsNearlyZero(P.OpenDegrees)) continue;
		TObjectPtr<USceneComponent>* C = PivotComponents.Find(P.Name);
		if (!C || !*C) continue;
		float Weight = 0;
		const FString N = P.Name.ToString();
		if (N.Contains(TEXT("leftService"))) Weight = ServiceWeight;
		else if (N.Contains(TEXT("rightService"))) Weight = 0;
		else if (N.Contains(TEXT("leftDoor"))) Weight = bExitRight ? 0 : DoorWeight;
		else if (N.Contains(TEXT("rightDoor"))) Weight = bExitRight ? DoorWeight : 0;
		else if (N.Contains(TEXT("brake"))) Weight = IsOccupied() && (LastDrive.BrakeTorque > 100.f) ? 1 : 0;
		else if (N.Contains(TEXT("throttle"))) Weight = FMath::Abs(LastDrive.Throttle) > .02f ? 1 : 0;
		FTransform T = P.Rest;
		T.SetRotation(T.GetRotation() * FQuat(P.HingeAxis.GetSafeNormal(), FMath::DegreesToRadians(P.OpenDegrees * Weight)));
		(*C)->SetRelativeTransform(T * FromOrigin);
	}
}

void AAshfallVehicle::UpdateDriverPose()
{
	// C# YardMuleDriverPose: enter clip, then the seated drive loop with both hands on the wheel.
	AAshfallCharacter* C = Driver.Get();
	if (!C) return;
	// Pin the driver to the seat every tick so physics/teleports cannot drift them out of cab interaction range.
	if (UCharacterMovementComponent* Move = C->GetCharacterMovement())
	{
		if (Move->MovementMode != MOVE_None)
		{
			Move->StopMovementImmediately();
			Move->DisableMovement();
		}
	}
	C->SetActorEnableCollision(false);
	const FTransform O = OriginTransform();
	const FTransform Seat = SeatHip * O;
	const float HalfHeight = C->GetCapsuleComponent() ? C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.f;
	const FVector Fwd = O.GetUnitAxis(EAxis::Y);
	const float FwdYaw = FMath::RadiansToDegrees(FMath::Atan2(Fwd.Y, Fwd.X));
	const FVector SeatTarget = Seat.GetLocation() - Seat.GetRotation().GetUpVector() * (100.f - HalfHeight);
	if (FVector::DistSquared(C->GetActorLocation(), SeatTarget) > 625.f)
	{
		UE_LOG(LogTemp, Warning, TEXT("AshfallVehicle::UpdateDriverPose re-pinned drifted driver (dist=%.1f cm)"),
			FVector::Dist(C->GetActorLocation(), SeatTarget));
	}
	C->SetActorLocationAndRotation(SeatTarget, FRotator(0.f, FwdYaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	if (C->GetAttachParentActor() != this)
	{
		C->AttachToComponent(Chassis, FAttachmentTransformRules::KeepWorldTransform);
	}
	const float Now = GetWorld()->GetTimeSeconds();
	const float Since = Now - SeatedSince;
	FAshfallBodyPoseRequest R;
	const float EnterLength = AshfallBodyPose::Length(TEXT("enter_vehicle"), .8f);
	if (Since < EnterLength) { R.Role = TEXT("enter_vehicle"); R.Time = Since; }
	else { R.Role = TEXT("sit_drive"); R.Time = FMath::Fmod(Since - EnterLength, AshfallBodyPose::Length(R.Role, 1.6f)); }
	R.Weight = 1.f;
	if (bHasHandTargets)
	{
		const FQuat SteerQ(SteeringAxis.GetSafeNormal(), FMath::DegreesToRadians(Model().SteerState() * SteeringWheelDegrees));
		const FVector Hub = (LeftHandTarget + RightHandTarget) * .5f;
		R.LeftHand = O.TransformPosition(Hub + SteerQ.RotateVector(LeftHandTarget - Hub));
		R.RightHand = O.TransformPosition(Hub + SteerQ.RotateVector(RightHandTarget - Hub));
		R.LeftPole = O.TransformPosition(SeatHip.GetLocation() + FVector(60, 0, 20));
		R.RightPole = O.TransformPosition(SeatHip.GetLocation() + FVector(-60, 0, 20));
		R.HandWeight = Since < EnterLength ? Since / EnterLength : 1.f;
	}
	AshfallBodyPose::Apply(C, R);
}

void AAshfallVehicle::UpdateCamera()
{
	AAshfallCharacter* C = Driver.Get();
	if (!C) return;
	CameraArm->SetWorldRotation(FRotator(FAshfallUnitySpace::PitchToUnreal(C->GetViewPitch()), FAshfallUnitySpace::YawToUnreal(C->GetViewYaw()), 0));
}

bool AAshfallVehicle::ToggleServiceBay(FString& OutReason)
{
	if (IsOccupied() || !Parked()) { OutReason = TEXT("Park the Road Hauler and step out before service."); return false; }
	if (!bServiceOpen)
	{
		const FTransform O = OriginTransform();
		FCollisionQueryParams Q(SCENE_QUERY_STAT(AshfallServiceBay), false, this);
		if (const APlayerController* PC = GetWorld()->GetFirstPlayerController()) if (PC->GetPawn()) Q.AddIgnoredActor(PC->GetPawn());
		if (GetWorld()->OverlapBlockingTestByChannel(O.TransformPosition(ServiceBayCentre), O.GetRotation(), ECC_WorldStatic, FCollisionShape::MakeBox(ServiceBayHalfSize), Q))
		{
			OutReason = TEXT("The power bay needs clear space before opening.");
			return false;
		}
	}
	bServiceOpen = !bServiceOpen;
	OutReason.Reset();
	return true;
}

TSharedRef<FJsonObject> AAshfallVehicle::NativeSnapshot() const
{
	TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
	const FAshfallVehicleModel& M = Model();
	const FTransform O = OriginTransform();
	J->SetStringField(TEXT("id"), VehicleId);
	J->SetStringField(TEXT("displayName"), DisplayName);
	J->SetArrayField(TEXT("position"), Vec(UnityPosition()));
	J->SetArrayField(TEXT("forward"), Vec(FAshfallUnitySpace::DirectionToUnity(O.GetUnitAxis(EAxis::Y))));
	J->SetNumberField(TEXT("yaw"), UnityYaw());
	J->SetNumberField(TEXT("speedMps"), SpeedMps());
	J->SetBoolField(TEXT("occupied"), IsOccupied());
	J->SetBoolField(TEXT("parked"), Parked());
	J->SetNumberField(TEXT("steering"), M.SteerState());
	J->SetNumberField(TEXT("throttle"), M.AppliedThrottle());
	J->SetNumberField(TEXT("condition"), M.Condition());
	J->SetBoolField(TEXT("motorUpgraded"), M.MotorUpgraded());
	J->SetNumberField(TEXT("pullBonusPercent"), M.PullBonusPercent());
	TArray<TSharedPtr<FJsonValue>> WheelRows;
	int32 Grounded = 0;
	for (int32 I = 0; I < WheelState.Num() && I < Wheels.Num(); ++I)
	{
		const FWheelState& St = WheelState[I];
		Grounded += St.bGrounded ? 1 : 0;
		TSharedRef<FJsonObject> W = MakeShared<FJsonObject>();
		W->SetBoolField(TEXT("grounded"), St.bGrounded);
		W->SetNumberField(TEXT("compression"), St.bGrounded ? St.Compression / FMath::Max(1.f, Wheels[I].SuspensionDistance) : 0.0);
		W->SetNumberField(TEXT("steerAngle"), St.SteerDegrees);
		W->SetNumberField(TEXT("driveTorque"), St.Torque);
		W->SetNumberField(TEXT("loadN"), St.Load);
		WheelRows.Add(MakeShared<FJsonValueObject>(W));
	}
	J->SetNumberField(TEXT("groundedWheelCount"), Grounded);
	J->SetArrayField(TEXT("wheels"), WheelRows);
	// Clearance (C# NativeSnapshot): underbody probes down 2 m; chassis box overlaps.
	float Minimum = TNumericLimits<float>::Max();
	TArray<TSharedPtr<FJsonValue>> Floor;
	float FloorMin = TNumericLimits<float>::Max(), FloorMax = -TNumericLimits<float>::Max();
	for (const FVector& Probe : UnderbodyProbes)
	{
		const FVector From = O.TransformPosition(Probe);
		FHitResult Hit;
		if (Trace(From, From - O.GetUnitAxis(EAxis::Z) * 200.f, Hit))
		{
			Minimum = FMath::Min(Minimum, Hit.Distance / 100.f);
			const float Y = Hit.ImpactPoint.Z / 100.f;
			Floor.Add(MakeShared<FJsonValueNumber>(Y));
			FloorMin = FMath::Min(FloorMin, Y); FloorMax = FMath::Max(FloorMax, Y);
		}
	}
	TSharedRef<FJsonObject> Clear = MakeShared<FJsonObject>();
	if (Minimum < TNumericLimits<float>::Max()) Clear->SetNumberField(TEXT("minUnderbodyClearance"), Minimum); else Clear->SetField(TEXT("minUnderbodyClearance"), MakeShared<FJsonValueNull>());
	Clear->SetArrayField(TEXT("floorSampleY"), Floor);
	if (Floor.Num()) Clear->SetNumberField(TEXT("maxFloorDelta"), FloorMax - FloorMin);
	TArray<FOverlapResult> Overlaps;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(AshfallVehicleSnapshot), false, this);
	if (Driver.IsValid()) Q.AddIgnoredActor(Driver.Get());
	GetWorld()->OverlapMultiByChannel(Overlaps, O.TransformPosition(ChassisCentre), O.GetRotation(), ECC_WorldStatic, FCollisionShape::MakeBox(ChassisHalfSize * FVector(.97, .99, 1)), Q);
	TArray<TSharedPtr<FJsonValue>> Paths;
	for (const FOverlapResult& R : Overlaps) if (R.GetActor()) Paths.Add(MakeShared<FJsonValueString>(R.GetActor()->GetName()));
	Clear->SetArrayField(TEXT("bodyOverlapPaths"), Paths);
	J->SetObjectField(TEXT("clearance"), Clear);
	if (IsPrimary())
	{
		TSharedRef<FJsonObject> E = MakeShared<FJsonObject>();
		E->SetNumberField(TEXT("fuelMetres"), M.FuelMetres());
		E->SetNumberField(TEXT("capacityMetres"), M.FuelCapacity());
		E->SetNumberField(TEXT("cellRangeMetres"), M.CellRangeMetres);
		E->SetBoolField(TEXT("handlingUpgraded"), M.HandlingUpgraded());
		E->SetBoolField(TEXT("rangeUpgraded"), M.RangeUpgraded());
		E->SetBoolField(TEXT("speedUpgraded"), M.SpeedUpgraded());
		E->SetNumberField(TEXT("forwardSpeedLimit"), M.ForwardSpeedLimit());
		E->SetBoolField(TEXT("ready"), M.ExpeditionReady());
		J->SetObjectField(TEXT("expedition"), E);
	}
	TSharedRef<FJsonObject> D = MakeShared<FJsonObject>();
	D->SetNumberField(TEXT("entryAttempts"), EntryAttempts);
	D->SetStringField(TEXT("lastEntryResult"), LastEntryResult);
	D->SetNumberField(TEXT("doorWeight"), DoorWeight);
	D->SetNumberField(TEXT("serviceWeight"), ServiceWeight);
	J->SetObjectField(TEXT("entryDiagnostics"), D);
	TSharedRef<FJsonObject> Points = MakeShared<FJsonObject>();
	Points->SetArrayField(TEXT("entryApproach"), Vec(FAshfallUnitySpace::PositionToUnity(O.TransformPosition(EntryPoint))));
	Points->SetArrayField(TEXT("seat"), Vec(FAshfallUnitySpace::PositionToUnity(O.TransformPosition(SeatHip.GetLocation()))));
	J->SetObjectField(TEXT("points"), Points);
	return J;
}
