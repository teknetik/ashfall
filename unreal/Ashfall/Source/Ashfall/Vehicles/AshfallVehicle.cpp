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
#include "Game/AshfallJson.h"
#include "Game/AshfallSessionSubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "GroomComponent.h"
#include "InputCoreTypes.h"
#include "NavAreas/NavArea_Null.h"
#include "NavModifierComponent.h"
#include "Npc/AshfallPerson.h"
#include "PhysicsEngine/PhysicsSettings.h"
#include "Player/AshfallCharacter.h"
#include "World/AshfallTimeSubsystem.h"
#include "Vehicles/AshfallBodyPose.h"

TWeakObjectPtr<AAshfallVehicle> AAshfallVehicle::DrivenVehicle;
TFunction<void(AAshfallVehicle*, const FVector&, const FVector&, float, float, float)> AAshfallVehicle::GlobalVehiclePulse;

namespace
{
	constexpr float Gravity = 9.81f;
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
	Chassis->SetCanEverAffectNavigation(false);
	RootComponent = Chassis;
	NavModifier = CreateDefaultSubobject<UNavModifierComponent>(TEXT("NavModifier"));
	NavModifier->AreaClass = UNavArea_Null::StaticClass();
	NavModifier->bIncludeAgentHeight = true;
	NavModifier->FailsafeExtent = ChassisHalfSize + FVector(15.f, 15.f, 10.f);
	CameraArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraArm"));
	CameraArm->SetupAttachment(Chassis);
	CameraArm->SetUsingAbsoluteRotation(true);
	CameraArm->bDoCollisionTest = true;
	CameraArm->ProbeSize = 23.f;
	CameraArm->bEnableCameraLag = false;
	CameraArm->bEnableCameraRotationLag = false;
	CameraArm->PrimaryComponentTick.TickGroup = TG_PostPhysics;
	DriveCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("DriveCamera"));
	DriveCamera->SetupAttachment(CameraArm);
	DriveCamera->SetAutoActivate(false);
	DriveCamera->FieldOfView = FAshfallUnitySpace::VerticalToHorizontalFov(50.f);
	PostPhysicsTick.bCanEverTick = true;
	PostPhysicsTick.bStartWithTickEnabled = true;
	PostPhysicsTick.TickGroup = TG_PostPhysics;
	ModelValue = MakeUnique<FAshfallVehicleModel>();
}

void AAshfallVehicle::FPostPhysicsTick::ExecuteTick(float DeltaTime, ELevelTick TickType, ENamedThreads::Type CurrentThread, const FGraphEventRef& MyCompletionGraphEvent)
{
	if (Target && IsValid(Target) && Target->IsActorTickEnabled())
	{
		Target->PostPhysicsTickUpdate(DeltaTime);
	}
}

void AAshfallVehicle::RegisterActorTickFunctions(bool bRegister)
{
	Super::RegisterActorTickFunctions(bRegister);
	if (bRegister)
	{
		if (PostPhysicsTick.bCanEverTick && !PostPhysicsTick.IsTickFunctionRegistered())
		{
			PostPhysicsTick.Target = this;
			PostPhysicsTick.TickGroup = TG_PostPhysics;
			PostPhysicsTick.RegisterTickFunction(GetLevel());
			if (CameraArm)
			{
				CameraArm->PrimaryComponentTick.AddPrerequisite(this, PostPhysicsTick);
			}
		}
	}
	else if (PostPhysicsTick.IsTickFunctionRegistered())
	{
		PostPhysicsTick.UnRegisterTickFunction();
	}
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
	if (NavModifier)
	{
		NavModifier->FailsafeExtent = ChassisHalfSize + FVector(15.f, 15.f, 10.f);
		NavModifier->RefreshNavigationModifiers();
	}
	for (UStaticMeshComponent* C : PartComponents) if (C) C->DestroyComponent();
	for (TPair<FName, TObjectPtr<USceneComponent>>& P : PivotComponents) if (P.Value) P.Value->DestroyComponent();
	for (USpotLightComponent* L : LampComponents) if (L) L->DestroyComponent();
	PartComponents.Reset();
	PartBindings.Reset();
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
	auto AddPartComp = [&](const FAshfallVehiclePart& Part)
	{
		if (!Part.Mesh) return;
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
		PartBindings.Add({ C, Part.ModuleSlot, Part.VariantId });
	};
	for (const FAshfallVehiclePart& Part : Parts) AddPartComp(Part);
	for (const FAshfallVehiclePart& Part : ModularCatalogParts) AddPartComp(Part);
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
	RefreshModularVisuals();
}

void AAshfallVehicle::BeginPlay()
{
	Super::BeginPlay();
	if (IsMuleVariant())
	{
		if (MaxForwardSpeed <= 6.05f) MaxForwardSpeed = 7.5f;
		if (MaxReverseSpeed <= 3.05f) MaxReverseSpeed = 3.75f;
		if (MotorTorque <= 630.f) MotorTorque = 1093.75f;
		if (UpgradedForwardSpeed <= 9.05f) UpgradedForwardSpeed = 11.25f;
	}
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
	HoodWeight = M.Modular().bHoodOpen ? 1.f : 0.f;
	CassetteWeight = M.Modular().bCassetteExtracted ? 1.f : 0.f;
	RefreshModularVisuals();
	ModelChangedHandle = M.Changed.AddUObject(this, &AAshfallVehicle::RefreshModularVisuals);
	InitialPose = OriginTransform();
	if (CameraArm)
	{
		CameraArm->bEnableCameraLag = false;
		CameraArm->bEnableCameraRotationLag = false;
		CameraArm->PrimaryComponentTick.TickGroup = TG_PostPhysics;
	}
	AppliedMassKg = -1.f;
	EffectiveStabDt = 1.f / 45.f;
	SyncChassisMass(true);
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
	if (Driver.IsValid())
	{
		ConfigureDriverTickSync(Driver.Get(), false);
	}
	if (ModelValue && ModelChangedHandle.IsValid())
	{
		ModelValue->Changed.Remove(ModelChangedHandle);
		ModelChangedHandle.Reset();
	}
	if (DrivenVehicle.Get() == this) DrivenVehicle.Reset();
	Super::EndPlay(Reason);
}

void AAshfallVehicle::RefreshModularVisuals()
{
	const FAshfallMuleModularState& Mod = Model().Modular();
	const bool bNeedJacks = Mod.WheelCountInstalled() < 4 && !IsOccupied();
	for (const FPartBinding& B : PartBindings)
	{
		if (!B.Component) continue;
		bool bShow = true;
		if (!B.ModuleSlot.IsNone())
		{
			if (B.ModuleSlot == TEXT("jack_stands"))
			{
				bShow = bNeedJacks;
			}
			else if (TOptional<EAshfallMuleSlot> Slot = FAshfallMuleModularState::SlotFromId(B.ModuleSlot.ToString()))
			{
				const FName Installed = Mod.GetSlot(*Slot);
				bShow = (Installed == B.VariantId);
			}
		}
		B.Component->SetVisibility(bShow, false);
	}
}

FTransform AAshfallVehicle::GetPipMountWorldTransform() const
{
	return PipMountLocal * OriginTransform();
}

bool AAshfallVehicle::TryFirePintlePulse(FString& OutMessage)
{
	if (!Model().HasWeaponMount())
	{
		OutMessage = TEXT("No weapon hardpoint is fitted to this Mule.");
		return false;
	}
	const float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	if (Now < NextPulseAt)
	{
		OutMessage = FString::Printf(TEXT("Pulse emitter recharging (%.1f s)."), NextPulseAt - Now);
		return false;
	}
	NextPulseAt = Now + 6.0f;
	const FTransform O = OriginTransform();
	const FVector EmitterOrigin = O.TransformPosition(FVector(-55.f, 65.f, 231.f));
	const FVector Forward = O.GetUnitAxis(EAxis::Y);
	if (GlobalVehiclePulse)
	{
		GlobalVehiclePulse(this, EmitterOrigin, Forward, 1800.f, 22.f, 1.4f);
	}
	if (UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this))
	{
		S->GetCore().Notify(TEXT("Mule pulse emitter discharged."), DisplayName);
	}
	OutMessage = TEXT("Pulse emitted.");
	return true;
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

float AAshfallVehicle::SpeedMps() const
{
	if (bParkedSleeping || !Chassis || !Chassis->IsSimulatingPhysics()) return 0.f;
	return Chassis->GetPhysicsLinearVelocity().Size() / 100.f;
}

void AAshfallVehicle::SyncChassisMass(bool bForce)
{
	if (!Chassis || !Chassis->IsSimulatingPhysics()) return;
	const float Mass = BaseMass + FMath::Max(0.f, LoadedMassKg ? LoadedMassKg() : 0.f);
	if (bForce || FMath::Abs(Mass - AppliedMassKg) > 0.1f)
	{
		Chassis->SetMassOverrideInKg(NAME_None, Mass, true);
		Chassis->SetCenterOfMass(CentreOfMass - ChassisCentre);
		AppliedMassKg = Mass;
	}
}

void AAshfallVehicle::SnapCameraArmLag()
{
	if (!CameraArm) return;
	const FVector Origin = CameraArm->GetComponentLocation() + CameraArm->TargetOffset;
	CameraArm->PreviousArmOrigin = Origin;
	CameraArm->PreviousDesiredLoc = Origin;
	CameraArm->PreviousDesiredRot = CameraArm->GetComponentRotation();
}

void AAshfallVehicle::WakeVehiclePhysics()
{
	bParkedSleeping = false;
	ParkedSettledSeconds = 0.f;
	if (!Chassis) return;
	if (!Chassis->IsSimulatingPhysics())
	{
		Chassis->SetSimulatePhysics(true);
		AppliedMassKg = -1.f;
		SyncChassisMass(true);
		Chassis->SetLinearDamping(.12f);
		Chassis->SetAngularDamping(2.5f);
	}
	Chassis->WakeAllRigidBodies();
}

void AAshfallVehicle::LockParkedPhysics()
{
	bParkedSleeping = true;
	ParkedSettledSeconds = 0.f;
	if (!Chassis) return;
	if (Chassis->IsSimulatingPhysics())
	{
		Chassis->SetPhysicsLinearVelocity(FVector::ZeroVector);
		Chassis->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
		Chassis->PutAllRigidBodiesToSleep();
		Chassis->SetSimulatePhysics(false);
	}
}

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
	W.bAutoBrakeActive = bAutoBrakeActive;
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
	if (!Model().IsOwned())
	{
		S->GetCore().Notify(TEXT("Speak with Kess in the East Gate garage to purchase this starter Mule (2,725 credits)."), DisplayName);
		return Reject(TEXT("not_owned"));
	}
	if (!Model().IsRoadworthy())
	{
		S->GetCore().Notify(FString::Printf(TEXT("Not roadworthy yet. Missing: %s."), *Model().Modular().MissingRoadworthySummary()), DisplayName);
		return Reject(TEXT("not_roadworthy"));
	}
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
	WakeVehiclePhysics();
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
	const float HalfHeight = Character->GetCapsuleComponent() ? Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.f;
	const FVector SeatRelLoc = SeatHip.GetLocation() - SeatHip.GetRotation().GetUpVector() * (100.f - HalfHeight) - ChassisCentre;
	const FRotator SeatRelRot(0.f, 90.f, 0.f);
	Character->AttachToComponent(Chassis, FAttachmentTransformRules::KeepRelativeTransform);
	Character->SetActorRelativeTransform(FTransform(SeatRelRot, SeatRelLoc), false, nullptr, ETeleportType::TeleportPhysics);
	ConfigureDriverTickSync(Character, true);
	Character->SetViewAngles(UnityYaw(), 15.f);
	DriveCamera->SetActive(true);
	UpdateCamera();
	SnapCameraArmLag();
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
	ConfigureDriverTickSync(C, false);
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
	WakeVehiclePhysics();
	Chassis->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Chassis->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	SetActorTransform(Actor, false, nullptr, ETeleportType::ResetPhysics);
	Chassis->WakeAllRigidBodies();
	SnapCameraArmLag();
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
	WakeVehiclePhysics();
	Chassis->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Chassis->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	SetActorTransform(FTransform(ChassisCentre) * DepotPose, false, nullptr, ETeleportType::ResetPhysics);
	Chassis->WakeAllRigidBodies();
	SnapCameraArmLag();
	bFuelKnown = false;
	OutMessage = IsPersonalMule() ? TEXT("Personal Mule recovered to Bay 1.") : (IsPrimary() ? TEXT("Mule recovered to dispatch. Loaded freight and completed receipts are retained.") : TEXT("Road Hauler recovered to its bay."));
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
	WakeVehiclePhysics();
	Chassis->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Chassis->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	SetActorTransform(FTransform(ChassisCentre) * Target, false, nullptr, ETeleportType::ResetPhysics);
	Chassis->WakeAllRigidBodies();
	SnapCameraArmLag();
	bFuelKnown = false;
}

bool AAshfallVehicle::IsPoseSeverelyTiltedOrBuried(const FVector& UpVector, double OriginZCm, double ReferenceZCm)
{
	const bool bTilted = !UpVector.IsNearlyZero() && UpVector.GetSafeNormal().Z < FMath::Cos(FMath::DegreesToRadians(30.0));
	return bTilted || OriginZCm < ReferenceZCm - 85.0;
}

void AAshfallVehicle::ComputePedestrianSafetyDistances(float SpeedMps, float& OutAebRangeCm, float& OutWarnRangeCm)
{
	const float Speed = FMath::Max(0.f, SpeedMps);
	OutAebRangeCm = FMath::Clamp(150.f + Speed * 52.f, 150.f, 520.f);
	OutWarnRangeCm = FMath::Clamp(480.f + Speed * 80.f, 480.f, 1000.f);
}

AAshfallVehicle::FModalSuspensionGains AAshfallVehicle::ComputeModalSuspensionGains(
	float Spring, float Damper, float SuspensionDistM, float AntiRollStiffness,
	float WheelMass, float PitchWheelMass, float RollWheelMass, float StabDt)
{
	FModalSuspensionGains Out;
	const float SafeDt = FMath::Max(StabDt, 1.f / 120.f);
	const float Dt2 = SafeDt * SafeDt;
	const float SafeWm = FMath::Max(1.f, WheelMass);
	const float SafePitchM = FMath::Max(1.f, PitchWheelMass);
	const float SafeRollM = FMath::Max(1.f, RollWheelMass);
	const float SafeSuspM = FMath::Max(0.05f, SuspensionDistM);

	// Symplectic Euler stability bounds (a = K*dt^2/m <= 0.35, b = C*dt/m <= 0.50..0.55,
	// and critically damped ceiling 1.8*sqrt(K*m) -> a + 2*b <= 1.45 << 4.0).
	const float MaxSpringStab = 0.35f;
	const float MaxHeavePitchK = FMath::Min(SafeWm, SafePitchM) * MaxSpringStab / Dt2;
	Out.HeavePitchSpring = FMath::Clamp(Spring, 0.f, MaxHeavePitchK);

	const float DesiredRollK = Out.HeavePitchSpring + 2.f * FMath::Max(0.f, AntiRollStiffness) / SafeSuspM;
	const float MaxRollK = SafeRollM * MaxSpringStab / Dt2;
	Out.RollSpring = FMath::Clamp(DesiredRollK, 0.f, MaxRollK);

	Out.HeaveDamper = FMath::Min(Damper, FMath::Min(SafeWm * 0.55f / SafeDt, 1.8f * FMath::Sqrt(Out.HeavePitchSpring * SafeWm)));
	Out.PitchDamper = FMath::Min(Damper, FMath::Min(SafePitchM * 0.55f / SafeDt, 1.8f * FMath::Sqrt(Out.HeavePitchSpring * SafePitchM)));
	Out.RollDamper  = FMath::Min(Damper, FMath::Min(SafeRollM * 0.50f / SafeDt, 1.8f * FMath::Sqrt(Out.RollSpring * SafeRollM)));
	return Out;
}

void AAshfallVehicle::OnChassisHit(UPrimitiveComponent*, AActor* Other, UPrimitiveComponent*, FVector, const FHitResult&)
{
	if (Other == this || (Driver.IsValid() && Other == Driver.Get())) return;
	if (Other && Other->IsA<APawn>())
	{
		if (IsOccupied())
		{
			if (AAshfallPerson* Person = Cast<AAshfallPerson>(Other))
			{
				const FTransform O = OriginTransform();
				Person->EvadeVehicle(O.GetLocation(), O.GetUnitAxis(EAxis::Y), ChassisHalfSize.X);
			}
		}
		// Pedestrian / player bumps must never wake, push, shake, or damage the vehicle.
		return;
	}
	if (bParkedSleeping) WakeVehiclePhysics();
	ParkedSettledSeconds = 0.f;
	// Relative speed approximated by the chassis speed (Unity relativeVelocity of the contact).
	Model().ApplyImpact(SpeedMps(), GetWorld()->GetTimeSeconds());
}

// ------------------------------------------------------------------ tick

void AAshfallVehicle::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Dt <= 0 || !Chassis || (!bParkedSleeping && !Chassis->IsSimulatingPhysics())) return;
	if (!bParkedSleeping && Chassis->IsSimulatingPhysics())
	{
		SyncChassisMass(false);
	}
	const bool bPlay = PlayInput();
	const float Now = GetWorld()->GetTimeSeconds();
	// C# ConsumeJourneyFuel (flat distance since the last step).
	const FVector Here = OriginTransform().GetLocation();
	const FVector Up = OriginTransform().GetUnitAxis(EAxis::Z);
	if (!IsOccupied() && QaUntil <= Now)
	{
		if (!bParkedSleeping)
		{
			FHitResult GroundHit;
			FCollisionQueryParams GroundQuery(SCENE_QUERY_STAT(VehicleSurface), false, this);
			const bool bHitSurface = GetWorld()->LineTraceSingleByChannel(GroundHit, Here + FVector(0.f, 0.f, 160.f), Here - FVector(0.f, 0.f, 500.f), ECC_Visibility, GroundQuery);
			const bool bCleanHit = bHitSurface && !GroundHit.bStartPenetrating;
			const double RefZ = bCleanHit ? GroundHit.ImpactPoint.Z : InitialPose.GetLocation().Z;
			if (IsPoseSeverelyTiltedOrBuried(Up, Here.Z, RefZ))
			{
				const float Yaw = OriginTransform().Rotator().Yaw;
				const FVector UprightOrigin(Here.X, Here.Y, RefZ + 12.f);
				const FTransform Target(FRotator(0.f, Yaw, 0.f), UprightOrigin);
				WakeVehiclePhysics();
				Chassis->SetPhysicsLinearVelocity(FVector::ZeroVector);
				Chassis->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
				SetActorTransform(FTransform(ChassisCentre) * Target, false, nullptr, ETeleportType::ResetPhysics);
				Chassis->WakeAllRigidBodies();
				SnapCameraArmLag();
				return;
			}
			int32 GroundedCount = 0;
			for (const FWheelState& St : WheelState) if (St.bGrounded) ++GroundedCount;
			const bool bSettled = GroundedCount >= FMath::Max(1, Wheels.Num() - 1)
				&& Chassis->GetPhysicsLinearVelocity().SizeSquared() < 25.f
				&& Chassis->GetPhysicsAngularVelocityInDegrees().SizeSquared() < 9.f;
			ParkedSettledSeconds = bSettled ? (ParkedSettledSeconds + Dt) : 0.f;
			if (ParkedSettledSeconds >= 0.6f)
			{
				LockParkedPhysics();
			}
		}
	}
	else
	{
		if (bParkedSleeping) WakeVehiclePhysics();
		ParkedSettledSeconds = 0.f;
	}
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
			// Digital keyboard axes + DualSense steering/triggers, as C# DriveAxes restores them for vehicles.
			Move.X = (PC->IsInputKeyDown(EKeys::D) || PC->IsInputKeyDown(EKeys::Right) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::A) || PC->IsInputKeyDown(EKeys::Left) ? 1.f : 0.f);
			const float StickX = PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX);
			if (FMath::Abs(StickX) > 0.12f) Move.X = FMath::Clamp(Move.X + StickX, -1.f, 1.f);

			Move.Y = (PC->IsInputKeyDown(EKeys::W) || PC->IsInputKeyDown(EKeys::Up) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::S) || PC->IsInputKeyDown(EKeys::Down) ? 1.f : 0.f);
			const float Gas = PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis);
			const float Rev = PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis);
			if (Gas > 0.05f || Rev > 0.05f)
			{
				Move.Y = FMath::Clamp(Move.Y + (Gas - Rev), -1.f, 1.f);
			}
			else
			{
				const float StickY = PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY);
				if (FMath::Abs(StickY) > 0.15f) Move.Y = FMath::Clamp(Move.Y + StickY, -1.f, 1.f);
			}
			bBrake = PC->IsInputKeyDown(EKeys::SpaceBar) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Bottom) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Right);
		}
	}
	// H / Triangle: recharge from inside or beside the Mule (C# ExpeditionUpdate).
	if (IsMuleVariant() && PC && bPlay && (PC->WasInputKeyJustPressed(EKeys::H) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Top)) && S)
	{
		const FAshfallVehicleWorld W = WorldFacts();
		if (IsOccupied() || W.PlayerDistance <= EntryRange + 1)
		{
			FString Why;
			Model().TryRecharge(W, Why);
			S->GetCore().Notify(Why, TEXT("Mule charge"));
		}
	}
	if (IsOccupied() && bPlay && Model().HasWeaponMount() && PC && PC->WasInputKeyJustPressed(EKeys::F))
	{
		FString Why;
		if (!TryFirePintlePulse(Why) && S) S->GetCore().Notify(Why, DisplayName);
	}
	if (IsOccupied() && bPlay && !bParkedSleeping && Chassis)
	{
		const FTransform O = OriginTransform();
		const FVector Forward = O.GetUnitAxis(EAxis::Y);
		const float SignedSpeed = float(FVector::DotProduct(Chassis->GetPhysicsLinearVelocity(), Forward) / 100.0);
		const int32 TravelSign = (Move.Y > 0.05f || SignedSpeed > 0.25f) ? 1 : ((Move.Y < -0.05f || SignedSpeed < -0.25f) ? -1 : 0);
		bool bPedestrianInStopZone = false;
		if (TravelSign != 0)
		{
			float AebRangeCm = 0.f, WarnRangeCm = 0.f;
			ComputePedestrianSafetyDistances(FMath::Abs(SignedSpeed), AebRangeCm, WarnRangeCm);
			for (TActorIterator<AAshfallPerson> It(GetWorld()); It; ++It)
			{
				AAshfallPerson* Person = *It;
				if (!Person || Person->IsHidden() || !Person->GetActorEnableCollision()) continue;
				const FVector Local = O.InverseTransformPosition(Person->GetActorLocation());
				if (FMath::Abs(Local.Z - ChassisCentre.Z) >= ChassisHalfSize.Z + 120.f) continue;
				const float Ahead = TravelSign * float(Local.Y) - ChassisHalfSize.Y;
				const float Lat = FMath::Abs(float(Local.X));
				if (Ahead >= -60.f && Ahead <= WarnRangeCm && Lat <= ChassisHalfSize.X + 120.f)
				{
					Person->EvadeVehicle(O.GetLocation(), Forward * float(TravelSign), ChassisHalfSize.X);
				}
				if (Ahead >= -25.f && Ahead <= AebRangeCm && Lat <= ChassisHalfSize.X + 42.f)
				{
					bPedestrianInStopZone = true;
				}
			}
		}
		if (bPedestrianInStopZone)
		{
			bAutoBrakeActive = true;
			AutoBrakeHoldUntil = Now + 0.30f;
			if (TravelSign > 0 && Move.Y > 0.f) Move.Y = 0.f;
			if (TravelSign < 0 && Move.Y < 0.f) Move.Y = 0.f;
			if (FMath::Abs(SignedSpeed) > 0.05f || (TravelSign > 0 && Move.Y >= 0.f) || (TravelSign < 0 && Move.Y <= 0.f))
			{
				bBrake = true;
			}
			if (S && Now - LastAutoBrakeNotice >= 3.5f)
			{
				LastAutoBrakeNotice = Now;
				S->GetCore().Notify(TEXT("Proximity brake engaged — pedestrian ahead."), DisplayName);
			}
		}
		else if (Now >= AutoBrakeHoldUntil)
		{
			bAutoBrakeActive = false;
		}
	}
	else
	{
		bAutoBrakeActive = false;
	}
	if (!bParkedSleeping) ApplyPhysics(Dt, Move, bBrake);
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

void AAshfallVehicle::PostPhysicsTickUpdate(float Dt)
{
	if (Dt <= 0.f || !Chassis) return;
	UpdateVisuals(Dt);
	UpdateCamera();
	UpdateDriverPose();
}

void AAshfallVehicle::ApplyPhysics(float Dt, const FVector2D& Move, bool bBraking)
{
	const UPhysicsSettings* PhysSettings = UPhysicsSettings::Get();
	const float MaxPhysDt = PhysSettings ? FMath::Clamp(PhysSettings->MaxPhysicsDeltaTime, 1.f / 60.f, 0.05f) : (1.f / 30.f);
	const float PhysDt = FMath::Clamp(Dt, 1.f / 120.f, MaxPhysDt);
	EffectiveStabDt = (PhysDt > EffectiveStabDt) ? PhysDt : FMath::FInterpTo(EffectiveStabDt, PhysDt, PhysDt, 2.f);
	const float StabDt = FMath::Max(EffectiveStabDt, 1.f / 60.f);
	const float VelDt = FMath::Max(StabDt, 0.02f);
	const float WorldGravity = GetWorld() ? FMath::Abs(GetWorld()->GetGravityZ()) / 100.f : Gravity;
	const FTransform O = OriginTransform();
	const FVector AxisX = O.GetUnitAxis(EAxis::X), AxisY = O.GetUnitAxis(EAxis::Y);
	const FVector Up = O.GetUnitAxis(EAxis::Z), Forward = AxisY, Right = -AxisX;
	const FVector Velocity = Chassis->GetPhysicsLinearVelocity();
	const float Signed = FVector::DotProduct(Velocity, Forward) / 100.f;
	LastDrive = Model().Drive(Move, bBraking, Signed, Velocity.Size() / 100.f, PhysDt, Wheels.Num());
	const float Mass = FMath::Max(1.f, Chassis->GetMass());
	const float WheelMass = Mass / FMath::Max(1, Wheels.Num());
	const FVector BoxM = ChassisHalfSize * 0.02f;
	FVector InertiaM(
		Mass * (BoxM.Y * BoxM.Y + BoxM.Z * BoxM.Z) / 12.f,
		Mass * (BoxM.X * BoxM.X + BoxM.Z * BoxM.Z) / 12.f,
		Mass * (BoxM.X * BoxM.X + BoxM.Y * BoxM.Y) / 12.f);
	if (const FBodyInstance* BI = Chassis->GetBodyInstance())
	{
		const FVector BodyI = BI->GetBodyInertiaTensor() / 10000.f;
		if (BodyI.X > 1.f && BodyI.Y > 1.f && BodyI.Z > 1.f)
		{
			InertiaM = BodyI;
		}
	}
	float SumRx2 = 0.f;
	float SumRy2 = 0.f;
	for (const FAshfallVehicleWheel& W : Wheels)
	{
		const FVector RelM = (W.Local - CentreOfMass) / 100.f;
		SumRx2 += RelM.X * RelM.X;
		SumRy2 += RelM.Y * RelM.Y;
	}
	const float RollWheelMass = SumRx2 > 0.01f ? (InertiaM.Y / SumRx2) : WheelMass;
	const float PitchWheelMass = SumRy2 > 0.01f ? (InertiaM.X / SumRy2) : WheelMass;
	FVector ComWorld = Chassis->GetCenterOfMass();
	if (ComWorld.IsNearlyZero())
	{
		ComWorld = O.TransformPosition(CentreOfMass);
	}

	TArray<bool, TInlineAllocator<8>> WasGrounded;
	WasGrounded.SetNumZeroed(Wheels.Num());
	int32 GroundedCount = 0;
	const float Lift = 35.f;
	for (int32 I = 0; I < Wheels.Num(); ++I)
	{
		const FAshfallVehicleWheel& W = Wheels[I];
		FWheelState& St = WheelState[I];
		St.SteerDegrees = I < 2 ? (I == 0 ? LastDrive.SteerLeft : LastDrive.SteerRight) : 0.f;
		St.Torque = LastDrive.TorquePerWheel;
		const bool bWheelPresent = (I >= 4) || Model().Modular().HasWheel(I);
		if (!bWheelPresent)
		{
			WasGrounded[I] = false;
			St.bGrounded = false;
			St.Extension = W.SuspensionDistance;
			St.Compression = 0.f;
			St.Load = 0.f;
			continue;
		}
		const FVector Top = O.TransformPosition(W.Local);
		FHitResult Hit;
		WasGrounded[I] = St.bGrounded;
		St.PrevCompression = St.Compression;
		St.bGrounded = Trace(Top + Up * Lift, Top - Up * (W.SuspensionDistance + W.Radius), Hit);
		if (!St.bGrounded)
		{
			St.Extension = W.SuspensionDistance;
			St.Compression = 0.f;
			St.Load = 0.f;
			continue;
		}
		++GroundedCount;
		St.Extension = FMath::Clamp(Hit.Distance - Lift - W.Radius, 0.f, W.SuspensionDistance);
		St.Compression = W.SuspensionDistance - St.Extension;
		St.Contact = Hit.ImpactPoint;
		St.Normal = Hit.ImpactNormal;
	}

	const FVector LinVel = Chassis->GetPhysicsLinearVelocity();
	const FVector AngVelDeg = Chassis->GetPhysicsAngularVelocityInDegrees();
	const bool bWantHold = (bBraking || !IsOccupied() || FMath::Abs(Move.Y) < 0.02f)
		&& FMath::Abs(LastDrive.Throttle) < 0.02f
		&& GroundedCount >= FMath::Max(1, Wheels.Num() - 1);
	const bool bDeadStillHold = bWantHold && LinVel.Size() < 6.f && AngVelDeg.Size() < 3.f;
	if (bDeadStillHold)
	{
		Chassis->SetPhysicsLinearVelocity(FVector::ZeroVector);
		Chassis->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	}

	const FVector AngVelRad = bDeadStillHold ? FVector::ZeroVector : Chassis->GetPhysicsAngularVelocityInRadians();
	const FVector OmegaPitchVec = AxisX * FVector::DotProduct(AngVelRad, AxisX);
	const FVector OmegaRollVec = AxisY * FVector::DotProduct(AngVelRad, AxisY);
	float VHeave = bDeadStillHold ? 0.f : (FVector::DotProduct(LinVel, Up) / 100.f);
	if (FMath::Abs(VHeave) < 0.006f) VHeave = 0.f;
	VHeave = FMath::Clamp(VHeave, -2.5f, 2.5f);

	const float AntiRollStiff = Model().AntiRollStiffness();
	TArray<FModalSuspensionGains, TInlineAllocator<8>> Gains;
	TArray<float, TInlineAllocator<8>> ErrX;
	TArray<float, TInlineAllocator<8>> SpringForce;
	Gains.SetNum(Wheels.Num());
	ErrX.SetNumZeroed(Wheels.Num());
	SpringForce.SetNumZeroed(Wheels.Num());
	for (int32 I = 0; I < Wheels.Num(); ++I)
	{
		const FAshfallVehicleWheel& W = Wheels[I];
		Gains[I] = ComputeModalSuspensionGains(W.Spring, W.Damper, W.SuspensionDistance / 100.f, AntiRollStiff, WheelMass, PitchWheelMass, RollWheelMass, StabDt);
		ErrX[I] = (WheelState[I].Compression - W.TargetPosition * W.SuspensionDistance) / 100.f;
	}
	for (int32 A = 0; A < Wheels.Num(); A += 2)
	{
		if (A + 1 < Wheels.Num() && WheelState[A].bGrounded && WheelState[A + 1].bGrounded)
		{
			const float EMean = 0.5f * (ErrX[A] + ErrX[A + 1]);
			const float EDiff = 0.5f * (ErrX[A] - ErrX[A + 1]);
			SpringForce[A] = Gains[A].HeavePitchSpring * EMean + Gains[A].RollSpring * EDiff;
			SpringForce[A + 1] = Gains[A + 1].HeavePitchSpring * EMean - Gains[A + 1].RollSpring * EDiff;
		}
		else
		{
			for (int32 J = A; J < FMath::Min(A + 2, Wheels.Num()); ++J)
			{
				SpringForce[J] = FMath::Min(Gains[J].HeavePitchSpring, Gains[J].RollSpring) * ErrX[J];
			}
		}
	}

	for (int32 I = 0; I < Wheels.Num(); ++I)
	{
		const FAshfallVehicleWheel& W = Wheels[I];
		FWheelState& St = WheelState[I];
		if (!St.bGrounded) continue;
		const FVector Top = O.TransformPosition(W.Local);
		const float MaxLoad = WheelMass * WorldGravity * 2.5f;
		float Load = 0.f;
		if (bDeadStillHold)
		{
			Load = FMath::Clamp(WheelMass * WorldGravity + SpringForce[I], 0.f, MaxLoad);
		}
		else
		{
			const FVector DiffM = (Top - ComWorld) / 100.f;
			float VPitch = FVector::DotProduct(FVector::CrossProduct(OmegaPitchVec, DiffM), Up);
			float VRoll = FVector::DotProduct(FVector::CrossProduct(OmegaRollVec, DiffM), Up);
			if (FMath::Abs(VPitch) < 0.006f) VPitch = 0.f;
			if (FMath::Abs(VRoll) < 0.006f) VRoll = 0.f;
			VPitch = FMath::Clamp(VPitch, -2.5f, 2.5f);
			VRoll = FMath::Clamp(VRoll, -2.5f, 2.5f);
			const float DampForce = WasGrounded[I]
				? (-Gains[I].HeaveDamper * VHeave - Gains[I].PitchDamper * VPitch - Gains[I].RollDamper * VRoll)
				: 0.f;
			Load = FMath::Clamp(WheelMass * WorldGravity + SpringForce[I] + DampForce, 0.f, MaxLoad);

			const FQuat SteerQ(Up, FMath::DegreesToRadians(St.SteerDegrees));
			const FVector WF = SteerQ.RotateVector(Forward), WR = SteerQ.RotateVector(Right);
			const FVector TireForceAt(St.Contact.X, St.Contact.Y, FMath::Lerp(St.Contact.Z, ComWorld.Z, 0.75f));
			const FVector PointVelocity = Chassis->GetPhysicsLinearVelocityAtPoint(TireForceAt) / 100.f;
			const float VF = FVector::DotProduct(PointVelocity, WF), VS = FVector::DotProduct(PointVelocity, WR);
			const float Radius = W.Radius / 100.f;
			float Long = LastDrive.TorquePerWheel / FMath::Max(.05f, Radius);
			const float BrakeMax = FMath::Abs(VF) * WheelMass / VelDt * (bAutoBrakeActive ? 0.85f : 0.65f);
			const float SmoothSignF = FMath::Clamp(VF / 0.18f, -1.f, 1.f);
			Long -= SmoothSignF * FMath::Min(LastDrive.BrakeTorque / FMath::Max(.05f, Radius), BrakeMax);
			const float GripScale = Model().GripMultiplier();
			Long = FMath::Clamp(Long, -W.ForwardGrip * GripScale * Load, W.ForwardGrip * GripScale * Load);
			const float Side = FMath::Clamp(-VS * WheelMass / VelDt * 0.28f, -W.SideGrip * GripScale * Load, W.SideGrip * GripScale * Load);
			Chassis->AddForceAtLocation((WF * Long + WR * Side) * 100.f, TireForceAt);
			St.Spin += VF / FMath::Max(.05f, Radius) * PhysDt;
		}
		St.Load = Load;
		const FVector Centre = Top - Up * St.Extension;
		Chassis->AddForceAtLocation(Up * Load * 100.f, Centre);
	}

	// Gentle excess-speed drag cap above target speed.
	if (!bDeadStillHold)
	{
		const FVector Flat = FVector::VectorPlaneProject(LinVel, Up) / 100.f;
		const float FlatSpeed = Flat.Size();
		if (FlatSpeed > LastDrive.SpeedCap * 1.05f)
		{
			const float Excess = FMath::Min(FlatSpeed - LastDrive.SpeedCap * 1.05f, 3.f);
			Chassis->AddForce(-Flat.GetSafeNormal() * Excess * Mass * 2.f * 100.f);
		}
	}

	// Smooth hold-brake settling when slowing to rest without zeroing after queued forces.
	if (bWantHold && !bDeadStillHold && LinVel.Size() < 25.f && AngVelDeg.Size() < 12.f)
	{
		const float Damp = FMath::Exp(-10.f * PhysDt);
		Chassis->SetPhysicsLinearVelocity(LinVel * Damp);
		Chassis->SetPhysicsAngularVelocityInDegrees(AngVelDeg * Damp);
	}
}

void AAshfallVehicle::UpdateVisuals(float Dt)
{
	const bool bTransition = GetWorld()->GetTimeSeconds() < TransitionUntil;
	DoorWeight = FMath::FInterpConstantTo(DoorWeight, bTransition ? 1.f : 0.f, Dt, 2.2f);
	if (IsOccupied() || !Parked()) bServiceOpen = false;
	ServiceWeight = FMath::FInterpConstantTo(ServiceWeight, bServiceOpen ? 1.f : 0.f, Dt, 2.2f);
	HoodWeight = FMath::FInterpConstantTo(HoodWeight, Model().Modular().bHoodOpen ? 1.f : 0.f, Dt, 2.6f);
	CassetteWeight = FMath::FInterpConstantTo(CassetteWeight, Model().Modular().bCassetteExtracted ? 1.f : 0.f, Dt, 2.2f);
	const FTransform FromOrigin(-ChassisCentre);
	if (const FAshfallVehiclePivot* HoodP = Pivots.FindByPredicate([](const FAshfallVehiclePivot& X) { return X.Name == TEXT("hinge_hood"); }))
	{
		if (TObjectPtr<USceneComponent>* C = PivotComponents.Find(TEXT("hinge_hood")))
		{
			if (*C)
			{
				FTransform T = HoodP->Rest;
				T.SetRotation(T.GetRotation() * FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(74.f * HoodWeight)));
				(*C)->SetRelativeTransform(T * FromOrigin);
			}
		}
	}
	if (const FAshfallVehiclePivot* CassP = Pivots.FindByPredicate([](const FAshfallVehiclePivot& X) { return X.Name == TEXT("slide_cassette"); }))
	{
		if (TObjectPtr<USceneComponent>* C = PivotComponents.Find(TEXT("slide_cassette")))
		{
			if (*C)
			{
				FTransform T = CassP->Rest;
				T.AddToTranslation(FVector(0.f, -115.f * CassetteWeight, 0.f));
				(*C)->SetRelativeTransform(T * FromOrigin);
			}
		}
	}
	for (int32 I = 0; I < Wheels.Num() && I < WheelState.Num(); ++I)
	{
		const FAshfallVehicleWheel& W = Wheels[I];
		FWheelState& St = WheelState[I];
		if (!St.bVisualExtensionInit)
		{
			St.VisualExtension = St.Extension;
			St.bVisualExtensionInit = true;
		}
		else
		{
			St.VisualExtension = FMath::FInterpTo(St.VisualExtension, St.Extension, Dt, 24.f);
		}
		// Displacement from the authored rest (target position) along the vehicle up axis.
		const float Rise = (W.SuspensionDistance * (1 - W.TargetPosition)) - St.VisualExtension;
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
		const float Rise = W.SuspensionDistance * (1 - W.TargetPosition) - WheelState[S.Wheel].VisualExtension;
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

void AAshfallVehicle::ConfigureDriverTickSync(AAshfallCharacter* Character, bool bSeated)
{
	if (!Character) return;
	const ETickingGroup Group = bSeated ? TG_PostPhysics : TG_PrePhysics;
	USkeletalMeshComponent* Leader = Character->GetMesh();
	if (Leader)
	{
		Leader->SetTickGroup(Group);
		if (bSeated)
		{
			Leader->PrimaryComponentTick.AddPrerequisite(this, PostPhysicsTick);
		}
		else
		{
			Leader->PrimaryComponentTick.RemovePrerequisite(this, PostPhysicsTick);
		}
	}
	TInlineComponentArray<UActorComponent*> Components(Character);
	for (UActorComponent* Comp : Components)
	{
		if (USkeletalMeshComponent* Skel = Cast<USkeletalMeshComponent>(Comp))
		{
			if (Skel != Leader)
			{
				Skel->SetTickGroup(Group);
				if (Leader) Skel->AddTickPrerequisiteComponent(Leader);
			}
		}
		else if (UGroomComponent* Groom = Cast<UGroomComponent>(Comp))
		{
			Groom->SetTickGroup(Group);
			Groom->SimulationSettings.bOverrideSettings = true;
			Groom->SetEnableSimulation(false);
			if (USceneComponent* Parent = Groom->GetAttachParent())
			{
				Groom->AddTickPrerequisiteComponent(Parent);
			}
		}
	}
}

void AAshfallVehicle::UpdateDriverPose()
{
	// C# YardMuleDriverPose: enter clip, then the seated drive loop with both hands on the wheel.
	AAshfallCharacter* C = Driver.Get();
	if (!C) return;
	// Pin the driver to the seat via chassis attachment so physics/teleports cannot drift them without per-frame TeleportPhysics resets.
	if (UCharacterMovementComponent* Move = C->GetCharacterMovement())
	{
		if (Move->MovementMode != MOVE_None)
		{
			Move->StopMovementImmediately();
			Move->DisableMovement();
		}
	}
	C->SetActorEnableCollision(false);
	const float HalfHeight = C->GetCapsuleComponent() ? C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.f;
	const FVector SeatRelLoc = SeatHip.GetLocation() - SeatHip.GetRotation().GetUpVector() * (100.f - HalfHeight) - ChassisCentre;
	const FRotator SeatRelRot(0.f, 90.f, 0.f);
	const USceneComponent* RootComp = C->GetRootComponent();
	const FTransform Rel = RootComp ? RootComp->GetRelativeTransform() : FTransform::Identity;
	const float LocErrSq = FVector::DistSquared(Rel.GetLocation(), SeatRelLoc);
	const float RotErrDeg = FMath::RadiansToDegrees(Rel.GetRotation().AngularDistance(SeatRelRot.Quaternion()));
	if (C->GetAttachParentActor() != this || (RootComp && RootComp->GetAttachParent() != Chassis) || LocErrSq > 1.f || RotErrDeg > 0.5f)
	{
		if (LocErrSq > 625.f)
		{
			UE_LOG(LogTemp, Warning, TEXT("AshfallVehicle::UpdateDriverPose re-pinned drifted driver (dist=%.1f cm)"),
				FMath::Sqrt(LocErrSq));
		}
		if (C->GetAttachParentActor() != this || (RootComp && RootComp->GetAttachParent() != Chassis))
		{
			C->AttachToComponent(Chassis, FAttachmentTransformRules::KeepRelativeTransform);
		}
		C->SetActorRelativeTransform(FTransform(SeatRelRot, SeatRelLoc), false, nullptr, ETeleportType::None);
	}
	const FTransform O = OriginTransform();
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
	if (const AController* Ctrl = C->GetController())
	{
		CameraArm->SetWorldRotation(Ctrl->GetControlRotation());
	}
	else
	{
		CameraArm->SetWorldRotation(FRotator(FAshfallUnitySpace::PitchToUnreal(C->GetViewPitch()), FAshfallUnitySpace::YawToUnreal(C->GetViewYaw()), 0));
	}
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
	J->SetArrayField(TEXT("position"), AshfallJson::MakeVector3Array(UnityPosition()));
	J->SetArrayField(TEXT("forward"), AshfallJson::MakeVector3Array(FAshfallUnitySpace::DirectionToUnity(O.GetUnitAxis(EAxis::Y))));
	J->SetNumberField(TEXT("yaw"), UnityYaw());
	J->SetNumberField(TEXT("speedMps"), SpeedMps());
	J->SetBoolField(TEXT("occupied"), IsOccupied());
	J->SetBoolField(TEXT("parked"), Parked());
	J->SetBoolField(TEXT("autoBrakeActive"), bAutoBrakeActive);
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
	if (IsMuleVariant())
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

		TSharedRef<FJsonObject> ModObj = M.Modular().ToJson();
		ModObj->SetBoolField(TEXT("roadworthy"), M.IsRoadworthy());
		ModObj->SetStringField(TEXT("missing"), M.Modular().MissingRoadworthySummary());
		ModObj->SetNumberField(TEXT("wheelCountInstalled"), M.Modular().WheelCountInstalled());
		ModObj->SetNumberField(TEXT("upgradeCount"), M.Modular().UpgradeCount());
		J->SetObjectField(TEXT("modular"), ModObj);
	}
	TSharedRef<FJsonObject> D = MakeShared<FJsonObject>();
	D->SetNumberField(TEXT("entryAttempts"), EntryAttempts);
	D->SetStringField(TEXT("lastEntryResult"), LastEntryResult);
	D->SetNumberField(TEXT("doorWeight"), DoorWeight);
	D->SetNumberField(TEXT("serviceWeight"), ServiceWeight);
	J->SetObjectField(TEXT("entryDiagnostics"), D);
	TSharedRef<FJsonObject> Points = MakeShared<FJsonObject>();
	Points->SetArrayField(TEXT("entryApproach"), AshfallJson::MakeVector3Array(FAshfallUnitySpace::PositionToUnity(O.TransformPosition(EntryPoint))));
	Points->SetArrayField(TEXT("seat"), AshfallJson::MakeVector3Array(FAshfallUnitySpace::PositionToUnity(O.TransformPosition(SeatHip.GetLocation()))));
	J->SetObjectField(TEXT("points"), Points);
	return J;
}
