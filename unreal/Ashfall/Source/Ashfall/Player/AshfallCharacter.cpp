#include "Player/AshfallCharacter.h"

#include "Animation/AnimSequence.h"
#include "Ashfall.h"
#include "Camera/CameraComponent.h"
#include "CineCameraComponent.h"
#include "CollisionQueryParams.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/AshfallInteractable.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "Engine/NavigationObjectBase.h"
#include "GameFramework/SpringArmComponent.h"
#include "Camera/AshfallCinematicSubsystem.h"
#include "Camera/AshfallConversationCamera.h"
#include "Characters/AshfallWardrobeComponent.h"
#include "Characters/AshfallWardrobeData.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallSessionSubsystem.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "NavigationSystem.h"
#include "Npc/AshfallPeopleAnimInstance.h"
#include "Npc/AshfallPersonAnimInstance.h"
#include "Npc/AshfallPeopleSubsystem.h"
#include "UI/AshfallSettings.h"

namespace
{
	constexpr float UnityCapsuleRadius = 35.f;      // CharacterController.radius 0.35 m
	constexpr float UnityCapsuleHalfHeight = 90.f;  // CharacterController.height 1.8 m (centre 0.9 m)
	constexpr float UnityStepOffset = 48.f;         // Raised from 0.30 m so West Gate threshold / minor curbs step smoothly without jumping
	constexpr float UnitySlopeLimit = 48.f;         // Walkable slope angle limit (degrees)
	constexpr float TeleportClearance = 1.5f;       // PlayerMotor.Teleport lifts the feet 0.015 m

	template <typename T>
	T* LoadQuiet(const FString& Path)
	{
		return LoadObject<T>(nullptr, Path, {}, LOAD_NoWarn | LOAD_Quiet);
	}

	FString ConventionPath(FName CharacterId, const FString& AssetName)
	{
		return FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/%s/%s.%s"), *CharacterId.ToString(), *AssetName, *AssetName);
	}
}

AAshfallCharacter::AAshfallCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(UnityCapsuleRadius, UnityCapsuleHalfHeight);

	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bOrientRotationToMovement = true;
	Movement->bUseControllerDesiredRotation = false;
	Movement->RotationRate = FRotator(0.0, RotationRateYaw, 0.0);
	Movement->MaxStepHeight = UnityStepOffset;
	Movement->SetWalkableFloorAngle(UnitySlopeLimit);
	Movement->AirControl = 1.f;
	Movement->FallingLateralFriction = 0.f;
	Movement->JumpZVelocity = FMath::Sqrt(2.f * Gravity * JumpHeight);
	Movement->MaxWalkSpeed = WalkSpeed;
	Movement->MaxAcceleration = ResponseAcceleration;
	Movement->BrakingDecelerationWalking = ResponseAcceleration;
	Movement->BrakingDecelerationFalling = ResponseAcceleration;
	Movement->bEnablePhysicsInteraction = false;
	Movement->PushForceFactor = 0.f;
	Movement->InitialPushForceFactor = 0.f;
	Movement->TouchForceFactor = 0.f;

	USkeletalMeshComponent* MeshComponent = GetMesh();
	MeshComponent->SetRelativeLocation(FVector(0.0, 0.0, -UnityCapsuleHalfHeight + MeshSoleOffset));
	MeshComponent->SetRelativeRotation(FRotator(0.0, MeshYaw, 0.0));
	MeshComponent->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	PlayerAnimBlueprint = TSoftClassPtr<UAnimInstance>(FSoftObjectPath(TEXT("/Game/Ashfall/Rig/ABP_AshfallPlayer.ABP_AshfallPlayer_C")));
	ModularOutfitPreset = TSoftObjectPtr<UAshfallOutfitPresetData>(FSoftObjectPath(TEXT("/Game/Ashfall/Characters/Presets/DA_Outfit_Player.DA_Outfit_Player")));
	ModularPlayerAnimBlueprint = TSoftClassPtr<UAnimInstance>(FSoftObjectPath(TEXT("/Game/Ashfall/Characters/Rig/ABP_AshfallPlayerMannequin.ABP_AshfallPlayerMannequin_C")));

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->SetRelativeLocation(FVector(0.0, 0.0, TargetHeight - UnityCapsuleHalfHeight));
	CameraBoom->TargetArmLength = Boom;
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bDoCollisionTest = Boom > 0.f;
	CameraBoom->ProbeSize = SweepRadius;
	CameraBoom->ProbeChannel = ECC_Camera;
	CameraBoom->bEnableCameraLag = Boom > 0.f;
	CameraBoom->bEnableCameraRotationLag = Boom > 0.f;
	CameraBoom->CameraLagSpeed = CameraLagSpeed;
	CameraBoom->CameraRotationLagSpeed = CameraRotationLagSpeed;
	CameraBoom->CameraLagMaxDistance = CameraLagMaxDistance;
	CameraBoom->bUseCameraLagSubstepping = true;
	CameraBoom->CameraLagMaxTimeStep = 1.f / 60.f;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;
	FollowCamera->SetFieldOfView(FAshfallUnitySpace::VerticalToHorizontalFov(VerticalFieldOfView));

	ConversationCineCamera = CreateDefaultSubobject<UCineCameraComponent>(TEXT("ConversationCineCamera"));
	ConversationCineCamera->SetupAttachment(RootComponent);
	ConversationCineCamera->bUsePawnControlRotation = false;
	ConversationCineCamera->SetAutoActivate(false);
	ConversationCineCamera->SetActive(false);

	ConversationCamera = CreateDefaultSubobject<UAshfallConversationCamera>(TEXT("ConversationCamera"));
	ConversationCamera->SetCineCamera(ConversationCineCamera);
	Wardrobe = CreateDefaultSubobject<UAshfallWardrobeComponent>(TEXT("Wardrobe"));
}

void AAshfallCharacter::BeginPlay()
{
	Super::BeginPlay();

	if (ConversationCamera && ConversationCineCamera)
	{
		ConversationCamera->SetCineCamera(ConversationCineCamera);
	}

	ApplyMovementSettings();
	FollowCamera->SetFieldOfView(FAshfallUnitySpace::VerticalToHorizontalFov(VerticalFieldOfView));

	SpawnFeetLocation = GetFeetLocation();
	SpawnRotation = GetActorRotation();
	// First player start only (a plain `if`: a for loop that always breaks is -Wunreachable-code-loop-increment).
	if (TActorIterator<APlayerStart> It(GetWorld()); It)
	{
		// The importer places the player start at its capsule centre above Unity's playerSpawn (feet).
		const UCapsuleComponent* StartCapsule = It->GetCapsuleComponent();
		SpawnFeetLocation = It->GetActorLocation() - FVector(0.0, 0.0, StartCapsule ? StartCapsule->GetScaledCapsuleHalfHeight() : 0.0);
		SpawnRotation = It->GetActorRotation();
	}

	ViewYaw = DefaultViewYaw;
	ViewPitch = DefaultViewPitch;
	CameraDistance = Boom;
	if (Controller)
	{
		Controller->SetControlRotation(FRotator(FAshfallUnitySpace::PitchToUnreal(ViewPitch), FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0));
	}
	SnapCameraBoomLag();
	SetupAppearance();
	BindSessionEquipmentSync();
}

void AAshfallCharacter::EndPlay(const EEndPlayReason::Type Reason)
{
	UnbindEquipmentSync();
	Super::EndPlay(Reason);
}

void AAshfallCharacter::ApplyMovementSettings()
{
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->RotationRate = FRotator(0.0, RotationRateYaw, 0.0);
	Movement->MaxWalkSpeed = WalkSpeed;
	Movement->JumpZVelocity = FMath::Sqrt(2.f * Gravity * JumpHeight);
	Movement->MaxAcceleration = ResponseAcceleration;
	Movement->BrakingDecelerationWalking = ResponseAcceleration;
	Movement->BrakingDecelerationFalling = ResponseAcceleration;
	const float WorldGravity = GetWorld() ? FMath::Abs(GetWorld()->GetDefaultGravityZ()) : 980.f;
	Movement->GravityScale = WorldGravity > KINDA_SMALL_NUMBER ? Gravity / WorldGravity : 1.f;
	UpdateRotationMode();
}

// ---- Input ----

void AAshfallCharacter::SetMoveInput(const FVector2D& Value)
{
	MoveInput = Value;
}

void AAshfallCharacter::AddLookInput(const FVector2D& MouseDelta)
{
	PendingLook += MouseDelta;
}

void AAshfallCharacter::AddGamepadLookInput(const FVector2D& Stick, float DeltaTime)
{
	const float Mag = FMath::Clamp(static_cast<float>(Stick.Size()), 0.f, 1.f);
	if (Mag <= KINDA_SMALL_NUMBER || DeltaTime <= 0.f || bInputBlocked)
	{
		return;
	}
	const FVector2D Dir = Stick / Mag;
	const float Curved = FMath::Pow(Mag, GamepadLookExponent);
	const float AimScale = bCombatAiming ? GamepadAimLookScale : 1.f;
	const float S = SensitivityScale * AimScale * DeltaTime;
	ViewYaw = static_cast<float>(FRotator::NormalizeAxis(ViewYaw + Dir.X * Curved * GamepadLookRateYaw * S));
	ViewPitch = FMath::Clamp(static_cast<float>(ViewPitch + Dir.Y * Curved * GamepadLookRatePitch * S * (bInvertY ? -1.f : 1.f)), -PitchLimit, PitchLimit);
	if (Controller)
	{
		Controller->SetControlRotation(FRotator(FAshfallUnitySpace::PitchToUnreal(ViewPitch), FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0));
	}
}

void AAshfallCharacter::AddZoomInput(float WheelNotches)
{
	PendingZoom += WheelNotches;
}

void AAshfallCharacter::ToggleFirstPerson()
{
	if (bCameraConfined)
	{
		return;
	}
	if (Boom > 5.f)
	{
		ThirdPersonBoom = Boom;
		SetBoom(0.f);
	}
	else
	{
		SetBoom(ThirdPersonBoom > 5.f ? ThirdPersonBoom : 420.f);
	}
}

void AAshfallCharacter::SetRunHeld(bool bHeld)
{
	bRunHeld = bHeld;
}

void AAshfallCharacter::RequestJump()
{
	if (!bInputBlocked && !bGhostMode)
	{
		Jump();
	}
}

void AAshfallCharacter::SetInputBlocked(bool bBlocked)
{
	bInputBlocked = bBlocked;
	if (bBlocked)
	{
		MoveInput = FVector2D::ZeroVector;
		PendingLook = FVector2D::ZeroVector;
		PendingZoom = 0.f;
		bRunHeld = false;
		StopJumping();
	}
}

void AAshfallCharacter::ApplyPendingLook()
{
	// Mouse look (Unity FollowCamera.LateUpdate): yaw += dx * s; pitch -= dy * s (inverted when asked).
	if (!PendingLook.IsZero())
	{
		const float Scale = LookSensitivity * SensitivityScale;
		ViewYaw = static_cast<float>(FRotator::NormalizeAxis(ViewYaw + PendingLook.X * Scale));
		ViewPitch = FMath::Clamp(static_cast<float>(ViewPitch - PendingLook.Y * Scale * (bInvertY ? -1.f : 1.f)), -PitchLimit, PitchLimit);
		PendingLook = FVector2D::ZeroVector;
	}
	if (Controller)
	{
		Controller->SetControlRotation(FRotator(FAshfallUnitySpace::PitchToUnreal(ViewPitch), FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0));
	}
}

void AAshfallCharacter::UpdateRotationMode()
{
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	if (!Movement)
	{
		return;
	}
	Movement->RotationRate = FRotator(0.0, RotationRateYaw, 0.0);
	const bool bInTalkYaw = ConversationCamera && ConversationCamera->GetTalkYaw().IsSet();
	if (bHasCinematicMoveTarget && !HasReachedCinematicMoveTarget(30.f))
	{
		Movement->bOrientRotationToMovement = true;
		Movement->bUseControllerDesiredRotation = false;
	}
	else if (bInTalkYaw || bHasCinematicFaceTarget)
	{
		// Conversation framing / scripted cinematic facing slerps actor yaw toward target; disable CMC auto-rotation so it does not fight it.
		Movement->bOrientRotationToMovement = false;
		Movement->bUseControllerDesiredRotation = false;
	}
	else if (bCombatArmed)
	{
		Movement->bOrientRotationToMovement = false;
		Movement->bUseControllerDesiredRotation = true;
	}
	else
	{
		Movement->bOrientRotationToMovement = true;
		Movement->bUseControllerDesiredRotation = false;
	}
}

// ---- Tick ----

void AAshfallCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	if (!bGhostMode && Movement->Velocity.Z < -MaxFallSpeed)
	{
		Movement->Velocity.Z = -MaxFallSpeed;
	}

	ApplyPendingLook();

	if (!bMovementInputApplied)
	{
		// No controller tick this frame (unpossessed or a non-Ashfall controller): input a frame late beats none.
		UpdateMovement(DeltaSeconds);
	}
	bMovementInputApplied = false;
	UpdateCamera(DeltaSeconds);
	UpdateInteraction(DeltaSeconds);
	UpdateRotationMode();
	if (ConversationCamera)
	{
		// Unity PlayerMotor.TalkYaw: face the NPC while the conversation camera frames over the shoulder.
		const TOptional<float> TalkYaw = ConversationCamera->GetTalkYaw();
		if (TalkYaw.IsSet())
		{
			const FQuat Target = FRotator(0.0, TalkYaw.GetValue(), 0.0).Quaternion();
			SetActorRotation(FQuat::Slerp(GetActorQuat(), Target, 1.f - FMath::Exp(-TurnSpeed * DeltaSeconds)));
		}
	}
	if (bHasCinematicFaceTarget && (!bHasCinematicMoveTarget || HasReachedCinematicMoveTarget(30.f)))
	{
		FVector To = CinematicFaceTargetUe - GetFeetLocation();
		To.Z = 0.0;
		if (To.SizeSquared() > 25.0)
		{
			const FQuat Target = FRotator(0.0, To.Rotation().Yaw, 0.0).Quaternion();
			SetActorRotation(FQuat::Slerp(GetActorQuat(), Target, 1.f - FMath::Exp(-TurnSpeed * DeltaSeconds)));
		}
	}
	UpdateBodyVisibility();
	if (UAshfallPersonAnimInstance* NativeAnim = PersonAnim.Get())
	{
		NativeAnim->bIsInAir = !IsGrounded();
		NativeAnim->SetMotion(GetGroundSpeed(), IsSprinting(), bCrouching);
	}
	else if (UAshfallPeopleAnimInstance* Anim = PeopleAnim.Get())
	{
		Anim->SetMotion(GetGroundSpeed(), IsSprinting(), bCrouching);
	}
	if (bUseFallbackAnimation)
	{
		UpdateFallbackAnimation();
	}
}

void AAshfallCharacter::ApplyMovementInput(float DeltaSeconds)
{
	ApplyPendingLook();
	UpdateMovement(DeltaSeconds);
	bMovementInputApplied = true;
}

void AAshfallCharacter::UpdateMovement(float DeltaSeconds)
{
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	if (bGhostMode)
	{
		if (Movement)
		{
			if (Movement->MovementMode != MOVE_Flying)
			{
				Movement->SetMovementMode(MOVE_Flying);
			}
			Movement->MaxFlySpeed = (bRunHeld && !bInputBlocked) ? GhostFastSpeed : GhostSpeed;
			Movement->BrakingDecelerationFlying = ResponseAcceleration;
		}
		UpdateRotationMode();
		if (bInputBlocked)
		{
			return;
		}
		const FRotator ControlRot = Controller
			? Controller->GetControlRotation()
			: FRotator(FAshfallUnitySpace::PitchToUnreal(ViewPitch), FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0);
		if (!MoveInput.IsNearlyZero())
		{
			const FVector Forward = FRotationMatrix(ControlRot).GetUnitAxis(EAxis::X);
			const FVector Right = FRotationMatrix(FRotator(0.0, ControlRot.Yaw, 0.0)).GetUnitAxis(EAxis::Y);
			AddMovementInput(Forward, MoveInput.Y);
			AddMovementInput(Right, MoveInput.X);
		}
		if (const APlayerController* PC = Cast<APlayerController>(Controller))
		{
			const float Up = (PC->IsInputKeyDown(EKeys::SpaceBar) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Bottom) ? 1.f : 0.f)
				- (PC->IsInputKeyDown(EKeys::LeftControl) || PC->IsInputKeyDown(EKeys::C) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Right) ? 1.f : 0.f);
			if (!FMath::IsNearlyZero(Up))
			{
				AddMovementInput(FVector::UpVector, Up);
			}
		}
		return;
	}

	const APlayerController* PC = Cast<APlayerController>(Controller);
	bCrouching = !bInputBlocked && PC && PC->IsInputKeyDown(EKeys::LeftControl);
	Movement->MaxWalkSpeed = bCrouching ? WalkSpeed * 0.55f : (bRunHeld && !bInputBlocked ? RunSpeed : WalkSpeed);
	UpdateRotationMode();
	if (bHasCinematicMoveTarget)
	{
		FVector Delta = CinematicMoveTargetUe - GetFeetLocation();
		Delta.Z = 0.0;
		const float Dist = static_cast<float>(Delta.Size());
		if (Dist > 30.f)
		{
			GetCharacterMovement()->MaxWalkSpeed = CinematicWalkSpeedCms;
			AddMovementInput(Delta / Dist, FMath::Clamp(Dist / 90.f, 0.25f, 1.f));
		}
		return;
	}
	if (bInputBlocked || MoveInput.IsNearlyZero())
	{
		return;
	}
	// Unity PlayerMotor: direction = camera forward on the ground plane * move.y + right * move.x, clamped to 1.
	const double ControlYaw = Controller ? Controller->GetControlRotation().Yaw : FAshfallUnitySpace::YawToUnreal(ViewYaw);
	const FRotator YawOnly(0.0, ControlYaw, 0.0);
	const FVector Forward = FRotationMatrix(YawOnly).GetUnitAxis(EAxis::X);
	const FVector Right = FRotationMatrix(YawOnly).GetUnitAxis(EAxis::Y);
	AddMovementInput(Forward, MoveInput.Y);
	AddMovementInput(Right, MoveInput.X);
}

void AAshfallCharacter::SetCombatAim(bool bInAiming, bool bInArmed, bool bInDodging)
{
	bCombatAiming = bInAiming;
	bCombatArmed = bInArmed;
	bCombatDodging = bInDodging;
	UpdateRotationMode();
}

void AAshfallCharacter::UpdateCamera(float DeltaSeconds)
{
	// Unity FollowCamera: entering a confined interior keeps the boom and holds first person; leaving gives it back.
	if (bCameraConfined != bWasCameraConfined)
	{
		bWasCameraConfined = bCameraConfined;
		if (bCameraConfined) { ConfinedBoom = Boom; Boom = 0.f; }
		else { Boom = ConfinedBoom; }
	}
	if (bCameraConfined)
	{
		PendingZoom = 0.f;
	}
	if (PendingZoom != 0.f)
	{
		// Unity: boom = clamp(boom - scroll * zoomStep, 0, maxBoom); under 5 cm snaps to first person.
		Boom = FMath::Clamp(Boom - PendingZoom * ZoomStep, 0.f, MaxBoom);
		if (Boom < 5.f)
		{
			Boom = 0.f;
		}
		PendingZoom = 0.f;
	}

	AimBlend = FMath::FInterpConstantTo(AimBlend, bCombatAiming ? 1.f : 0.f, DeltaSeconds, AimBlendSpeed);
	CrouchCameraBlend = FMath::FInterpConstantTo(CrouchCameraBlend, bCrouching ? 1.f : 0.f, DeltaSeconds, 8.f);
	const float ActiveBoom = Boom > 0.f ? FMath::Lerp(Boom, FMath::Min(Boom, AimBoom), AimBlend) : 0.f;
	const float FocusHeight = FMath::Lerp(FirstPersonHeight, TargetHeight, FMath::Clamp(ActiveBoom / 100.f, 0.f, 1.f)) - 42.f * CrouchCameraBlend;
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	CameraBoom->SetRelativeLocation(FVector(0.0, 0.0, FocusHeight - HalfHeight));

	float Shoulder = 0.f;
	if (ActiveBoom > 0.f && AimBlend > 1e-3f && AimShoulder > 0.f && GetWorld())
	{
		const FRotator View = Controller
			? Controller->GetControlRotation()
			: FRotator(FAshfallUnitySpace::PitchToUnreal(ViewPitch), FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0);
		const FVector Focus = GetActorLocation() + FVector(0.0, 0.0, FocusHeight - HalfHeight);
		const FVector Side = FRotationMatrix(View).GetUnitAxis(EAxis::Y);
		Shoulder = AimShoulder * AimBlend;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallCameraShoulderSweep), false, this);
		FCollisionResponseParams Responses;
		Responses.CollisionResponse.SetAllChannels(ECR_Overlap);
		TArray<FHitResult> SideHits;
		GetWorld()->SweepMultiByChannel(SideHits, Focus, Focus + Side * Shoulder, FQuat::Identity, ECC_Camera,
			FCollisionShape::MakeSphere(SweepRadius), Params, Responses);
		for (const FHitResult& Hit : SideHits)
		{
			if (!Hit.bStartPenetrating)
			{
				Shoulder = FMath::Max(0.f, static_cast<float>(Hit.Distance) - 5.f);
				break;
			}
		}
	}

	const bool bReducedMotion = FAshfallSettings::Get().bReducedMotion;
	const bool bThirdPerson = ActiveBoom > 0.f;
	const bool bThirdPersonLag = bThirdPerson && !bReducedMotion;
	const bool bWasProbeEnabled = CameraBoom->bDoCollisionTest;
	const bool bLagWasEnabled = CameraBoom->bEnableCameraLag;

	CameraBoom->TargetArmLength = ActiveBoom;
	CameraBoom->SocketOffset = FVector(0.0, Shoulder, 0.0);
	CameraBoom->bDoCollisionTest = bThirdPerson && !bGhostMode;
	CameraBoom->ProbeSize = SweepRadius;
	CameraBoom->ProbeChannel = ECC_Camera;
	// First-person viewmodels & wrist rig attach directly to FollowCamera, so spring-arm lag MUST stay off at boom 0.
	CameraBoom->bEnableCameraLag = bThirdPersonLag;
	CameraBoom->bEnableCameraRotationLag = bThirdPersonLag;
	CameraBoom->CameraLagSpeed = CameraLagSpeed;
	CameraBoom->CameraRotationLagSpeed = CameraRotationLagSpeed;
	CameraBoom->CameraLagMaxDistance = CameraLagMaxDistance;
	if (bThirdPersonLag && !bLagWasEnabled)
	{
		SnapCameraBoomLag();
	}

	if (!bThirdPerson)
	{
		CameraDistance = 0.f;
	}
	else if (!bWasProbeEnabled)
	{
		// Entering third person from first person: seed CameraDistance until CameraBoom ticks in TG_PostPhysics.
		CameraDistance = ActiveBoom;
	}
	else
	{
		RefreshCameraDistance();
	}

	const float FovTarget = (bReducedMotion || bCombatAiming) ? 0.f : (bCombatDodging ? DodgeFovKick : (IsSprinting() ? SprintFovKick : 0.f));
	const float FovRate = FovTarget > KineticFov ? 12.f : 7.f;
	KineticFov = bReducedMotion ? 0.f : FMath::FInterpConstantTo(KineticFov, FovTarget, DeltaSeconds, FovRate);
	if (FollowCamera && (!ConversationCamera || ConversationCamera->GetWeight() <= 0.f))
	{
		const float TargetVFov = FMath::Lerp(VerticalFieldOfView + FMath::Max(0.f, KineticFov), AimVerticalFieldOfView, AimBlend);
		FollowCamera->SetFieldOfView(FAshfallUnitySpace::VerticalToHorizontalFov(TargetVFov));
	}

	UpdateBodyVisibility();
}

void AAshfallCharacter::SnapCameraBoomLag()
{
	if (!CameraBoom)
	{
		return;
	}
	const FVector Origin = CameraBoom->GetComponentLocation() + CameraBoom->TargetOffset;
	CameraBoom->PreviousArmOrigin = Origin;
	CameraBoom->PreviousDesiredLoc = Origin;
	CameraBoom->PreviousDesiredRot = Controller
		? Controller->GetControlRotation()
		: FRotator(FAshfallUnitySpace::PitchToUnreal(ViewPitch), FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0);
}

void AAshfallCharacter::RefreshCameraDistance()
{
	if (!CameraBoom || !FollowCamera)
	{
		return;
	}
	if (CameraBoom->TargetArmLength <= 0.f)
	{
		CameraDistance = 0.f;
	}
	else
	{
		const FVector BoomOrigin = CameraBoom->GetComponentLocation() + CameraBoom->TargetOffset;
		CameraDistance = static_cast<float>(FVector::Dist(FollowCamera->GetComponentLocation(), BoomOrigin));
	}
	UpdateBodyVisibility();
}

void AAshfallCharacter::UpdateBodyVisibility()
{
	if (bDevHidePlayer)
	{
		SetBodyHidden(true);
		return;
	}
	const bool bConvHides = ConversationCamera && ConversationCamera->HidesPlayer();
	if (const UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(this); Cine && Cine->IsActive())
	{
		// Cinematics control their own lens distance (e.g. pulling out from first-person to follow the hero).
		SetBodyHidden(Cine->HidesPlayerBody());
		return;
	}
	SetBodyHidden(IsFollowCameraTheView() && (CameraDistance < HideBodyDistance || bConvHides));
}

void AAshfallCharacter::SetCinematicMoveTarget(const FVector& WorldFeetTargetUe, float WalkSpeedCms)
{
	bHasCinematicMoveTarget = true;
	CinematicMoveTargetUe = WorldFeetTargetUe;
	CinematicWalkSpeedCms = FMath::Max(60.f, WalkSpeedCms);
	UpdateRotationMode();
}

void AAshfallCharacter::ClearCinematicMoveTarget()
{
	bHasCinematicMoveTarget = false;
	CinematicMoveTargetUe = FVector::ZeroVector;
	UpdateRotationMode();
}

bool AAshfallCharacter::HasReachedCinematicMoveTarget(float ToleranceCm) const
{
	if (!bHasCinematicMoveTarget)
	{
		return true;
	}
	return FVector::Dist2D(GetFeetLocation(), CinematicMoveTargetUe) <= ToleranceCm;
}

void AAshfallCharacter::SetCinematicFaceTarget(const FVector& WorldLocationUe)
{
	bHasCinematicFaceTarget = true;
	CinematicFaceTargetUe = WorldLocationUe;
	UpdateRotationMode();
}

void AAshfallCharacter::ClearCinematicFaceTarget()
{
	bHasCinematicFaceTarget = false;
	CinematicFaceTargetUe = FVector::ZeroVector;
	UpdateRotationMode();
}

void AAshfallCharacter::BlendViewTo(AActor* NewViewTarget, float BlendTime, EViewTargetBlendFunction BlendFunc, float BlendExp, bool bLockOutgoing)
{
	APlayerController* PC = Cast<APlayerController>(Controller);
	if (!PC || !NewViewTarget)
	{
		return;
	}
	const float EffectiveBlend = FAshfallSettings::Get().bReducedMotion ? 0.f : FMath::Max(0.f, BlendTime);
	PC->SetViewTargetWithBlend(NewViewTarget, EffectiveBlend, BlendFunc, BlendExp, bLockOutgoing);
}

void AAshfallCharacter::BlendToFollowCamera(float BlendTime, EViewTargetBlendFunction BlendFunc, float BlendExp)
{
	SnapCameraBoomLag();
	BlendViewTo(this, BlendTime, BlendFunc, BlendExp, false);
}

bool AAshfallCharacter::IsBlendingViewTarget() const
{
	const APlayerController* PC = Cast<APlayerController>(Controller);
	const APlayerCameraManager* CamMgr = PC ? PC->PlayerCameraManager.Get() : nullptr;
	return CamMgr && CamMgr->PendingViewTarget.Target != nullptr && CamMgr->BlendTimeToGo > 0.f;
}

float AAshfallCharacter::GetViewTargetBlendAlpha() const
{
	const APlayerController* PC = Cast<APlayerController>(Controller);
	const APlayerCameraManager* CamMgr = PC ? PC->PlayerCameraManager.Get() : nullptr;
	if (!CamMgr || !CamMgr->PendingViewTarget.Target || CamMgr->BlendParams.BlendTime <= KINDA_SMALL_NUMBER)
	{
		return 1.f;
	}
	return FMath::Clamp(1.f - (CamMgr->BlendTimeToGo / CamMgr->BlendParams.BlendTime), 0.f, 1.f);
}

void AAshfallCharacter::SetBodyHidden(bool bHide)
{
	const bool bCastShadow = !bDevHidePlayer;
	if (bBodyHidden == bHide && bBodyCastHiddenShadow == bCastShadow)
	{
		if (Wardrobe && Wardrobe->IsBodyHidden() != bHide)
		{
			Wardrobe->SetBodyHidden(bHide, bCastShadow);
		}
		return;
	}
	bBodyHidden = bHide;
	bBodyCastHiddenShadow = bCastShadow;
	// Unity keeps the shadow while the lens is inside the body (ShadowCastingMode.ShadowsOnly),
	// whereas developer Hide Player removes the shadow as well for clean screenshots.
	GetMesh()->SetCastHiddenShadow(bCastShadow);
	GetMesh()->SetHiddenInGame(bHide, true);
	if (Wardrobe)
	{
		Wardrobe->SetBodyHidden(bHide, bCastShadow);
	}
}

bool AAshfallCharacter::IsFollowCameraTheView() const
{
	const APlayerController* PlayerController = Cast<APlayerController>(Controller);
	return !PlayerController || PlayerController->GetViewTarget() == this;
}

bool AAshfallCharacter::IsFirstPerson() const
{
	return Boom <= 1.f && IsFollowCameraTheView();
}

// ---- Interaction ----

void AAshfallCharacter::UpdateInteraction(float DeltaSeconds)
{
	InteractionRescanTimer -= DeltaSeconds;
	if (InteractionRescanTimer <= 0.f && GetWorld())
	{
		InteractionRescanTimer = InteractionRescanInterval;
		InteractionCandidates.Reset();
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (*It != this && It->Implements<UAshfallInteractable>())
			{
				InteractionCandidates.Add(*It);
			}
		}
	}

	const FVector Feet = GetFeetLocation();
	const double ControlYaw = Controller ? Controller->GetControlRotation().Yaw : FAshfallUnitySpace::YawToUnreal(ViewYaw);
	const FVector2D ViewForward = FVector2D(FRotator(0.0, ControlYaw, 0.0).Vector());
	AActor* Best = nullptr;
	int32 BestPriority = TNumericLimits<int32>::Lowest();
	float BestScore = TNumericLimits<float>::Max();
	for (const TWeakObjectPtr<AActor>& Weak : InteractionCandidates)
	{
		AActor* Candidate = Weak.Get();
		const IAshfallInteractable* Interactable = Cast<IAshfallInteractable>(Candidate);
		if (!Interactable || Candidate->IsHidden())
		{
			continue;
		}
		const FVector Delta = Interactable->GetInteractionLocation() - Feet;
		const float Horizontal = static_cast<float>(FVector2D(Delta).Size());
		const float Radius = Interactable->GetInteractionRadius();
		if (Radius <= 0.f || Horizontal > Radius || FMath::Abs(Delta.Z) > InteractionVerticalReach)
		{
			continue;
		}
		const int32 Priority = Interactable->GetInteractionPriority();
		if (Priority < BestPriority)
		{
			continue;
		}
		float Score = Horizontal;
		if (Interactable->RequiresFacingForInteraction())
		{
			const FVector2D Direction = Horizontal > KINDA_SMALL_NUMBER ? FVector2D(Delta) / Horizontal : ViewForward;
			const float Facing = static_cast<float>(FVector2D::DotProduct(ViewForward, Direction));
			// Behind the view only counts when standing almost on top of it.
			if (Facing < 0.f && Horizontal > 60.f)
			{
				continue;
			}
			Score = Horizontal * (1.5f - 0.5f * Facing);
		}
		if (Priority > BestPriority || Score < BestScore)
		{
			BestPriority = Priority;
			BestScore = Score;
			Best = Candidate;
		}
	}

	if (Best != InteractionTarget.Get())
	{
		InteractionTarget = Best;
		OnInteractionTargetChanged.Broadcast(Best);
	}
}

FText AAshfallCharacter::GetInteractionPromptText() const
{
	const IAshfallInteractable* Interactable = Cast<IAshfallInteractable>(InteractionTarget.Get());
	return Interactable ? Interactable->GetInteractionPrompt() : FText::GetEmpty();
}

bool AAshfallCharacter::TryInteract()
{
	if (bInputBlocked)
	{
		return false;
	}
	IAshfallInteractable* Interactable = Cast<IAshfallInteractable>(InteractionTarget.Get());
	if (!Interactable)
	{
		return false;
	}
	Interactable->Interact(this);
	return true;
}

// ---- State ----

float AAshfallCharacter::GetGroundSpeed() const
{
	return static_cast<float>(GetVelocity().Size2D() / 100.0);
}

bool AAshfallCharacter::IsGrounded() const
{
	return GetCharacterMovement() && GetCharacterMovement()->IsMovingOnGround();
}

bool AAshfallCharacter::IsSprinting() const
{
	return bRunHeld && !bCrouching && !bInputBlocked && GetGroundSpeed() > 0.1f;
}

FVector AAshfallCharacter::GetFeetLocation() const
{
	return GetActorLocation() - FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
}

void AAshfallCharacter::TeleportFeetTo(const FVector& FeetLocation)
{
	const FVector Centre = FeetLocation + FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + TeleportClearance);
	SetActorLocation(Centre, false, nullptr, ETeleportType::TeleportPhysics);
	if (UCharacterMovementComponent* Movement = GetCharacterMovement())
	{
		Movement->StopMovementImmediately();
		Movement->SetMovementMode(bGhostMode ? MOVE_Flying : MOVE_Falling);
	}
	SnapCameraBoomLag();
}

void AAshfallCharacter::ReturnToSpawn()
{
	TeleportFeetTo(SpawnFeetLocation);
}

void AAshfallCharacter::SetGodMode(bool bEnable)
{
	bGodMode = bEnable;
	SetCanBeDamaged(!bEnable);
}

void AAshfallCharacter::SetGhostMode(bool bEnable)
{
	bGhostMode = bEnable;
	if (bEnable)
	{
		bCrouching = false;
	}
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	if (bEnable)
	{
		SetActorEnableCollision(false);
		if (Movement)
		{
			Movement->StopMovementImmediately();
			Movement->SetMovementMode(MOVE_Flying);
			Movement->MaxFlySpeed = (bRunHeld && !bInputBlocked) ? GhostFastSpeed : GhostSpeed;
			Movement->BrakingDecelerationFlying = ResponseAcceleration;
		}
		if (CameraBoom)
		{
			CameraBoom->bDoCollisionTest = false;
		}
	}
	else
	{
		SetActorEnableCollision(true);
		if (Movement)
		{
			Movement->StopMovementImmediately();
			Movement->SetMovementMode(MOVE_Falling);
		}
	}
}

void AAshfallCharacter::SetFlySpeedCms(float SpeedCms)
{
	GhostSpeed = FMath::Clamp(SpeedCms, MinGhostSpeed, MaxGhostSpeed);
	GhostFastSpeed = GhostSpeed * (DefaultGhostFastSpeed / DefaultGhostSpeed);
	if (bGhostMode)
	{
		if (UCharacterMovementComponent* Movement = GetCharacterMovement())
		{
			Movement->MaxFlySpeed = (bRunHeld && !bInputBlocked) ? GhostFastSpeed : GhostSpeed;
		}
	}
}

void AAshfallCharacter::SetDevHidePlayer(bool bHide)
{
	bDevHidePlayer = bHide;
	UpdateBodyVisibility();
}

bool AAshfallCharacter::TryUnstuck(FString& OutMessage)
{
	UWorld* World = GetWorld();
	if (!World || !GetCapsuleComponent())
	{
		OutMessage = TEXT("No active world/capsule for unstuck.");
		return false;
	}

	if (bGhostMode)
	{
		SetGhostMode(false);
	}

	const FVector CurFeet = GetFeetLocation();
	const float CapRadius = GetCapsuleComponent()->GetScaledCapsuleRadius();
	const float CapHalf = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FCollisionShape CapsuleShape = FCollisionShape::MakeCapsule(FMath::Max(10.f, CapRadius - 2.f), FMath::Max(20.f, CapHalf - 2.f));

	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(AshfallUnstuck), false, this);
	QueryParams.bFindInitialOverlaps = true;

	auto IsSpotClear = [&](const FVector& FeetLoc) -> bool
	{
		const FVector Centre = FeetLoc + FVector(0.0, 0.0, CapHalf + 4.f);
		return !World->OverlapBlockingTestByChannel(Centre, FQuat::Identity, ECC_Pawn, CapsuleShape, QueryParams);
	};

	const UNavigationSystemV1* NavSys = FNavigationSystem::GetCurrent<UNavigationSystemV1>(World);
	const float Radii[] = { 0.f, 150.f, 300.f, 500.f, 800.f };
	const int32 NumDirs = 8;

	FVector HighestTraceHit = CurFeet;
	bool bAnyTraceHit = false;

	for (float R : Radii)
	{
		const int32 Steps = (R <= 1.f) ? 1 : NumDirs;
		for (int32 i = 0; i < Steps; ++i)
		{
			const float Ang = (Steps == 1) ? 0.f : (2.f * PI * float(i) / float(Steps));
			const float Cx = CurFeet.X + FMath::Cos(Ang) * R;
			const float Cy = CurFeet.Y + FMath::Sin(Ang) * R;

			if (NavSys)
			{
				FNavLocation NavLoc;
				if (NavSys->ProjectPointToNavigation(FVector(Cx, Cy, CurFeet.Z), NavLoc, FVector(120.f, 120.f, 600.f)))
				{
					if (IsSpotClear(NavLoc.Location))
					{
						const float DistM = static_cast<float>(FVector::Dist2D(CurFeet, NavLoc.Location) / 100.0);
						TeleportFeetTo(NavLoc.Location);
						OutMessage = FString::Printf(TEXT("Unstuck: moved %.1f m to nearest clear ground."), DistM);
						return true;
					}
				}
			}

			FHitResult Hit;
			const FVector Start(Cx, Cy, CurFeet.Z + 1200.0);
			const FVector End(Cx, Cy, CurFeet.Z - 600.0);
			if (World->LineTraceSingleByChannel(Hit, Start, End, ECC_WorldStatic, QueryParams))
			{
				if (!bAnyTraceHit || Hit.ImpactPoint.Z > HighestTraceHit.Z)
				{
					HighestTraceHit = Hit.ImpactPoint;
					bAnyTraceHit = true;
				}
				if (IsSpotClear(Hit.ImpactPoint))
				{
					const float DistM = static_cast<float>(FVector::Dist2D(CurFeet, Hit.ImpactPoint) / 100.0);
					TeleportFeetTo(Hit.ImpactPoint);
					OutMessage = FString::Printf(TEXT("Unstuck: moved %.1f m to clear surface."), DistM);
					return true;
				}
			}
		}
	}

	if (bAnyTraceHit)
	{
		const FVector LiftFeet = HighestTraceHit + FVector(0.0, 0.0, 250.0);
		if (IsSpotClear(LiftFeet))
		{
			TeleportFeetTo(LiftFeet);
			OutMessage = TEXT("Unstuck: lifted above obstructing terrain.");
			return true;
		}
	}

	ReturnToSpawn();
	OutMessage = TEXT("Unstuck: returned to spawn point.");
	return true;
}

float AAshfallCharacter::TakeDamage(float DamageAmount, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	if (bGodMode)
	{
		return 0.f;
	}
	return Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
}

void AAshfallCharacter::SetViewAngles(float UnityYaw, float UnityPitch)
{
	ViewYaw = static_cast<float>(FRotator::NormalizeAxis(UnityYaw));
	ViewPitch = FMath::Clamp(UnityPitch, -PitchLimit, PitchLimit);
	const FRotator ControlRot(FAshfallUnitySpace::PitchToUnreal(ViewPitch), FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0);
	if (Controller)
	{
		Controller->SetControlRotation(ControlRot);
	}
	if (CameraBoom)
	{
		CameraBoom->PreviousDesiredRot = ControlRot;
	}
}

void AAshfallCharacter::SetBoom(float NewBoom)
{
	Boom = FMath::Clamp(NewBoom, 0.f, MaxBoom);
}

// ---- Appearance and animation ----

void AAshfallCharacter::BindCharacterModelEquipmentSync(FAshfallCharacterModel* Model)
{
	if (BoundCharacterModel && CharacterModelChangedHandle.IsValid())
	{
		BoundCharacterModel->Changed.Remove(CharacterModelChangedHandle);
	}
	CharacterModelChangedHandle.Reset();
	BoundCharacterModel = Model;
	if (!BoundCharacterModel || !Wardrobe)
	{
		return;
	}
	TWeakObjectPtr<AAshfallCharacter> WeakSelf(this);
	CharacterModelChangedHandle = BoundCharacterModel->Changed.AddLambda([WeakSelf]()
	{
		if (AAshfallCharacter* Self = WeakSelf.Get())
		{
			if (Self->Wardrobe && Self->BoundCharacterModel)
			{
				Self->Wardrobe->SyncFromCharacterModel(*Self->BoundCharacterModel, true);
			}
		}
	});
	Wardrobe->SyncFromCharacterModel(*BoundCharacterModel, true);
}

void AAshfallCharacter::BindSessionEquipmentSync()
{
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	if (!Session || !Wardrobe)
	{
		return;
	}
	if (SessionCoreChangedHandle.IsValid())
	{
		Session->GetCore().Changed.Remove(SessionCoreChangedHandle);
		SessionCoreChangedHandle.Reset();
	}
	TWeakObjectPtr<AAshfallCharacter> WeakSelf(this);
	SessionCoreChangedHandle = Session->GetCore().Changed.AddLambda([WeakSelf]()
	{
		if (AAshfallCharacter* Self = WeakSelf.Get())
		{
			Self->SyncWardrobeFromSession();
		}
	});
	SyncWardrobeFromSession();
}

void AAshfallCharacter::UnbindEquipmentSync()
{
	if (BoundCharacterModel && CharacterModelChangedHandle.IsValid())
	{
		BoundCharacterModel->Changed.Remove(CharacterModelChangedHandle);
	}
	CharacterModelChangedHandle.Reset();
	BoundCharacterModel = nullptr;
	if (SessionCoreChangedHandle.IsValid())
	{
		if (UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this))
		{
			Session->GetCore().Changed.Remove(SessionCoreChangedHandle);
		}
		SessionCoreChangedHandle.Reset();
	}
}

bool AAshfallCharacter::SyncWardrobeFromSession()
{
	if (!Wardrobe)
	{
		return false;
	}
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	FAshfallCharacterModel* Model = Session ? Session->GetCore().Character() : nullptr;
	if (!Model)
	{
		return false;
	}
	if (Model != BoundCharacterModel)
	{
		BindCharacterModelEquipmentSync(Model);
		return true;
	}
	return Wardrobe->SyncFromCharacterModel(*Model, true);
}

bool AAshfallCharacter::TrySetupModularAppearance(UClass*& OutDesiredAnimClass, bool& OutUsingUE5Clips)
{
	OutDesiredAnimClass = nullptr;
	OutUsingUE5Clips = false;
	bModularCharacterActive = false;

	USkeletalMeshComponent* MeshComponent = GetMesh();
	if (!bUseModularCharacter || !Wardrobe || !MeshComponent || !CharacterMesh.IsNull() || MeshComponent->GetSkeletalMeshAsset())
	{
		return false;
	}

	TSharedPtr<FJsonObject> RootDoc;
	const bool bHasDoc = UAshfallWardrobeComponent::LoadModularOutfitsDocument(RootDoc);
	if (bHasDoc && RootDoc.IsValid())
	{
		bool bDefaultEnabled = true;
		if (RootDoc->TryGetBoolField(TEXT("defaultEnabled"), bDefaultEnabled) && !bDefaultEnabled)
		{
			return false;
		}
		const TSharedPtr<FJsonObject>* GlobalEquipMap = nullptr;
		if (RootDoc->TryGetObjectField(TEXT("equipmentItemMap"), GlobalEquipMap) || RootDoc->TryGetObjectField(TEXT("equipmentLinks"), GlobalEquipMap))
		{
			Wardrobe->RegisterEquipmentMapFromJson(**GlobalEquipMap);
		}
	}

	const TSharedPtr<FJsonObject>* PlayerObjPtr = nullptr;
	const bool bHasPlayerObj = bHasDoc && RootDoc.IsValid() && RootDoc->TryGetObjectField(TEXT("player"), PlayerObjPtr) && PlayerObjPtr && PlayerObjPtr->IsValid();

	FString PresetObjPath;
	if (bHasPlayerObj)
	{
		FString RawPreset;
		if ((*PlayerObjPtr)->TryGetStringField(TEXT("preset"), RawPreset) && !RawPreset.IsEmpty())
		{
			PresetObjPath = FAshfallWardrobeMaskHelper::NormalizeAssetPath(RawPreset, false);
		}
	}
	if (PresetObjPath.IsEmpty() && !ModularOutfitPreset.IsNull())
	{
		PresetObjPath = ModularOutfitPreset.ToSoftObjectPath().ToString();
	}

	UAshfallOutfitPresetData* Preset = nullptr;
	if (!PresetObjPath.IsEmpty())
	{
		FString PkgPath;
		if (PresetObjPath.Split(TEXT("."), &PkgPath, nullptr) && FPackageName::DoesPackageExist(PkgPath))
		{
			Preset = LoadQuiet<UAshfallOutfitPresetData>(PresetObjPath);
		}
	}
	if (!Preset && !bHasPlayerObj)
	{
		return false;
	}

	// Verify base body mesh can be loaded before committing modular mode.
	USkeletalMesh* BaseBody = nullptr;
	if (Preset && !Preset->BaseBodyMesh.IsNull())
	{
		const FString BodyPkg = Preset->BaseBodyMesh.ToSoftObjectPath().GetLongPackageName();
		if (!BodyPkg.IsEmpty() && FPackageName::DoesPackageExist(BodyPkg))
		{
			BaseBody = Preset->BaseBodyMesh.LoadSynchronous();
		}
	}
	if (!BaseBody && bHasPlayerObj)
	{
		FString BodyPath;
		if ((*PlayerObjPtr)->TryGetStringField(TEXT("baseBodyMesh"), BodyPath) && !BodyPath.IsEmpty())
		{
			const FString NormBody = FAshfallWardrobeMaskHelper::NormalizeAssetPath(BodyPath, false);
			FString Pkg;
			if (NormBody.Split(TEXT("."), &Pkg, nullptr) && FPackageName::DoesPackageExist(Pkg))
			{
				BaseBody = LoadQuiet<USkeletalMesh>(NormBody);
			}
		}
		if (!BaseBody)
		{
			FString ArchStr;
			EAshfallBodyArchetype Arch = EAshfallBodyArchetype::AdultMale;
			if ((*PlayerObjPtr)->TryGetStringField(TEXT("archetype"), ArchStr) && FAshfallWardrobeMaskHelper::TryParseArchetype(ArchStr, Arch))
			{
				const FString ArchPath = FAshfallWardrobeMaskHelper::GetDefaultBodyMeshPath(Arch);
				FString Pkg;
				if (ArchPath.Split(TEXT("."), &Pkg, nullptr) && FPackageName::DoesPackageExist(Pkg))
				{
					BaseBody = LoadQuiet<USkeletalMesh>(ArchPath);
				}
			}
		}
	}
	if (!BaseBody)
	{
		return false;
	}

	Wardrobe->SetLeaderMesh(MeshComponent);
	const bool bApplied = bHasPlayerObj
		? Wardrobe->ApplyModularConfigEntry(**PlayerObjPtr, true)
		: Wardrobe->ApplyOutfitPreset(Preset, true);
	if (!bApplied || !MeshComponent->GetSkeletalMeshAsset())
	{
		Wardrobe->ClearAllSlots();
		MeshComponent->SetSkeletalMeshAsset(nullptr);
		return false;
	}

	float Scale = 1.f;
	float LiftCm = 0.f;
	float YawDeg = MeshYaw;
	if (bHasDoc && RootDoc.IsValid())
	{
		double Val = 0.0;
		if (RootDoc->TryGetNumberField(TEXT("defaultYawDeg"), Val)) { YawDeg = static_cast<float>(Val); }
	}
	if (bHasPlayerObj)
	{
		double Val = 0.0;
		if ((*PlayerObjPtr)->TryGetNumberField(TEXT("scale"), Val)) { Scale = static_cast<float>(Val); }
		if ((*PlayerObjPtr)->TryGetNumberField(TEXT("liftCm"), Val)) { LiftCm = static_cast<float>(Val); }
		if ((*PlayerObjPtr)->TryGetNumberField(TEXT("yawDeg"), Val)) { YawDeg = static_cast<float>(Val); }
	}
	MeshComponent->SetRelativeLocation(FVector(0.0, 0.0, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() + LiftCm));
	MeshComponent->SetRelativeRotation(FRotator(0.0, YawDeg, 0.0));
	MeshComponent->SetRelativeScale3D(FVector(Scale));

	auto LoadMannequinClip = [&RootDoc, &PlayerObjPtr, bHasDoc, bHasPlayerObj](const TCHAR* Role) -> UAnimSequence*
	{
		auto TryFromDoc = [Role](const TSharedPtr<FJsonObject>& Doc) -> UAnimSequence*
		{
			if (!Doc.IsValid()) { return nullptr; }
			const TSharedPtr<FJsonObject>* AnimsObj = nullptr;
			FString ClipPath;
			if (Doc->TryGetObjectField(TEXT("animations"), AnimsObj) && (*AnimsObj)->TryGetStringField(Role, ClipPath) && !ClipPath.IsEmpty())
			{
				const FString Norm = FAshfallWardrobeMaskHelper::NormalizeAssetPath(ClipPath, false);
				FString Pkg;
				if (Norm.Split(TEXT("."), &Pkg, nullptr) && FPackageName::DoesPackageExist(Pkg))
				{
					if (UAnimSequence* Seq = LoadQuiet<UAnimSequence>(Norm)) { return Seq; }
				}
			}
			return nullptr;
		};
		if (bHasPlayerObj)
		{
			if (UAnimSequence* Seq = TryFromDoc(*PlayerObjPtr)) { return Seq; }
		}
		if (bHasDoc)
		{
			if (UAnimSequence* Seq = TryFromDoc(RootDoc)) { return Seq; }
		}
		const FString Candidates[2] = {
			FString::Printf(TEXT("/Game/Ashfall/Characters/Animations/A_Mannequin_%s"), Role),
			FString::Printf(TEXT("/Game/Ashfall/Characters/Animations/A_mannequin_%s"), Role)
		};
		for (const FString& Pkg : Candidates)
		{
			if (!FPackageName::DoesPackageExist(Pkg)) { continue; }
			const FString Leaf = FPackageName::GetLongPackageAssetName(Pkg);
			if (UAnimSequence* Seq = LoadQuiet<UAnimSequence>(FString::Printf(TEXT("%s.%s"), *Pkg, *Leaf)))
			{
				return Seq;
			}
		}
		return nullptr;
	};

	LoadedIdle = LoadMannequinClip(TEXT("idle"));
	LoadedWalk = LoadMannequinClip(TEXT("walk"));
	LoadedRun = LoadMannequinClip(TEXT("run"));
	if (!LoadedRun) { LoadedRun = LoadedWalk; }

	WalkStrideSpeed = UAshfallPersonAnimInstance::UE5WalkStrideSpeed;
	RunStrideSpeed = UAshfallPersonAnimInstance::UE5RunStrideSpeed;
	if (bHasDoc && RootDoc.IsValid())
	{
		double Stride = 0.0;
		if (RootDoc->TryGetNumberField(TEXT("walkStrideSpeed"), Stride) && Stride > 0.1) { WalkStrideSpeed = static_cast<float>(Stride); }
		if (RootDoc->TryGetNumberField(TEXT("runStrideSpeed"), Stride) && Stride > 0.1) { RunStrideSpeed = static_cast<float>(Stride); }
	}
	if (bHasPlayerObj)
	{
		double Stride = 0.0;
		if ((*PlayerObjPtr)->TryGetNumberField(TEXT("walkStrideSpeed"), Stride) && Stride > 0.1) { WalkStrideSpeed = static_cast<float>(Stride); }
		if ((*PlayerObjPtr)->TryGetNumberField(TEXT("runStrideSpeed"), Stride) && Stride > 0.1) { RunStrideSpeed = static_cast<float>(Stride); }
	}

	auto LoadBpClass = [](const FString& RawPath) -> UClass*
	{
		const FString Norm = FAshfallWardrobeMaskHelper::NormalizeAssetPath(RawPath, true);
		FString Pkg;
		if (Norm.Split(TEXT("."), &Pkg, nullptr) && FPackageName::DoesPackageExist(Pkg))
		{
			return LoadQuiet<UClass>(Norm);
		}
		return nullptr;
	};

	auto TryAbpFromDoc = [&LoadBpClass](const TSharedPtr<FJsonObject>& Doc) -> UClass*
	{
		if (!Doc.IsValid()) { return nullptr; }
		FString AbpPath;
		if (Doc->TryGetStringField(TEXT("playerAnimBlueprint"), AbpPath) && !AbpPath.IsEmpty())
		{
			if (UClass* Cls = LoadBpClass(AbpPath)) { return Cls; }
		}
		if (Doc->TryGetStringField(TEXT("animBlueprint"), AbpPath) && !AbpPath.IsEmpty())
		{
			if (UClass* Cls = LoadBpClass(AbpPath)) { return Cls; }
		}
		return nullptr;
	};

	if (bHasPlayerObj)
	{
		OutDesiredAnimClass = TryAbpFromDoc(*PlayerObjPtr);
	}
	if (!OutDesiredAnimClass && bHasDoc)
	{
		OutDesiredAnimClass = TryAbpFromDoc(RootDoc);
	}
	if (!OutDesiredAnimClass && !ModularPlayerAnimBlueprint.IsNull())
	{
		OutDesiredAnimClass = LoadBpClass(ModularPlayerAnimBlueprint.ToSoftObjectPath().ToString());
	}
	if (!OutDesiredAnimClass)
	{
		OutDesiredAnimClass = LoadBpClass(TEXT("/Game/Ashfall/Characters/Rig/ABP_AshfallMannequin.ABP_AshfallMannequin_C"));
	}

	OutUsingUE5Clips = true;
	bModularCharacterActive = true;
	Wardrobe->SetBodyHidden(bBodyHidden, bBodyCastHiddenShadow);
	return true;
}

void AAshfallCharacter::SetupAppearance()
{
	USkeletalMeshComponent* MeshComponent = GetMesh();
	if (!MeshComponent)
	{
		return;
	}

	UClass* ModularAnimClass = nullptr;
	bool bUsingUE5Clips = false;
	const bool bModularSetup = TrySetupModularAppearance(ModularAnimClass, bUsingUE5Clips);

	if (!bModularSetup && !MeshComponent->GetSkeletalMeshAsset())
	{
		USkeletalMesh* Loaded = CharacterMesh.IsNull() ? nullptr : CharacterMesh.LoadSynchronous();
		if (!Loaded)
		{
			Loaded = LoadQuiet<USkeletalMesh>(ConventionPath(CharacterId, TEXT("SK_") + CharacterId.ToString()));
		}
		if (Loaded)
		{
			MeshComponent->SetSkeletalMesh(Loaded);
			MeshComponent->SetRelativeLocation(FVector(0.0, 0.0, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() + MeshSoleOffset));
			MeshComponent->SetRelativeRotation(FRotator(0.0, MeshYaw, 0.0));
			MeshComponent->SetRelativeScale3D(FVector(MeshUniformScale));
		}
		else
		{
			UE_LOG(LogAshfall, Warning, TEXT("%s: no player mesh (CharacterMesh unset and %s not found)."), *GetName(),
				*ConventionPath(CharacterId, TEXT("SK_") + CharacterId.ToString()));
		}
	}

	auto Resolve = [this](const TSoftObjectPtr<UAnimSequence>& Explicit, const TCHAR* Role) -> UAnimSequence*
	{
		if (!Explicit.IsNull())
		{
			if (UAnimSequence* Sequence = Explicit.LoadSynchronous())
			{
				return Sequence;
			}
		}
		return LoadQuiet<UAnimSequence>(ConventionPath(CharacterId, FString::Printf(TEXT("A_%s_%s"), *CharacterId.ToString(), Role)));
	};
	if (!bModularSetup)
	{
		if (!CharacterId.IsNone() && IdleAnimation.IsNull() && WalkAnimation.IsNull() && RunAnimation.IsNull())
		{
			const FString Id = CharacterId.ToString();
			auto LoadUE5 = [&Id](const TCHAR* Role) -> UAnimSequence*
			{
				const FString Pkg = FString::Printf(TEXT("/Game/Ashfall/Rig/Locomotion/%s/A_%s_ue5_%s"), *Id, *Id, Role);
				if (!FPackageName::DoesPackageExist(Pkg)) { return nullptr; }
				const FString ObjPath = FString::Printf(TEXT("%s.A_%s_ue5_%s"), *Pkg, *Id, Role);
				return LoadQuiet<UAnimSequence>(ObjPath);
			};
			UAnimSequence* UE5Idle = LoadUE5(TEXT("idle"));
			UAnimSequence* UE5Walk = LoadUE5(TEXT("walk"));
			UAnimSequence* UE5Run = LoadUE5(TEXT("run"));
			if (UE5Idle && UE5Walk)
			{
				LoadedIdle = UE5Idle;
				LoadedWalk = UE5Walk;
				LoadedRun = UE5Run ? UE5Run : UE5Walk;
				WalkStrideSpeed = UAshfallPersonAnimInstance::UE5WalkStrideSpeed;
				RunStrideSpeed = UAshfallPersonAnimInstance::UE5RunStrideSpeed;
				bUsingUE5Clips = true;
			}
		}
		if (!bUsingUE5Clips)
		{
			LoadedIdle = Resolve(IdleAnimation, TEXT("idle"));
			LoadedWalk = Resolve(WalkAnimation, TEXT("walk"));
			LoadedRun = Resolve(RunAnimation, TEXT("run"));
		}
	}

	auto ConfigureAnimInstance = [this, bUsingUE5Clips](UAnimInstance* Instance) -> bool
	{
		UAshfallPeopleAnimInstance* Anim = Cast<UAshfallPeopleAnimInstance>(Instance);
		if (!Anim)
		{
			return false;
		}
		Anim->WalkStrideSpeed = WalkStrideSpeed;
		Anim->RunStrideSpeed = RunStrideSpeed;
		Anim->BlendSeconds = .15f;
		Anim->IdleRate = 1.f;   // the colonist's idle jitter is 0 (MeshyPlayer ActorAnimation)
		if (UAshfallPeopleSubsystem* People = UAshfallPeopleSubsystem::Get(this))
		{
			if (const TSharedPtr<FJsonObject> Player = People->PlayerEntry())
			{
				const TSharedPtr<FJsonObject>* ArmJson;
				if (Player->TryGetObjectField(TEXT("armPose"), ArmJson)) { Anim->Arms.ReadJson(**ArmJson); }
			}
		}
		PeopleAnim = Anim;
		if (UAshfallPersonAnimInstance* NativeAnim = Cast<UAshfallPersonAnimInstance>(Anim))
		{
			NativeAnim->bEnableFootIK = true;
			NativeAnim->bUsingUE5LocomotionClips = bUsingUE5Clips;
			if (LoadedIdle)
			{
				NativeAnim->SetClips(LoadedIdle, LoadedWalk, LoadedRun, LoadedIdle);
			}
			PersonAnim = NativeAnim;
		}
		else
		{
			if (LoadedIdle)
			{
				Anim->SetClips(LoadedIdle, LoadedWalk, LoadedRun, LoadedIdle);
			}
			PersonAnim = nullptr;
		}
		return true;
	};

	if (MeshComponent->AnimClass)
	{
		ConfigureAnimInstance(MeshComponent->GetAnimInstance());
		bUseFallbackAnimation = false;
		return;
	}

	bUseFallbackAnimation = LoadedIdle || LoadedWalk || LoadedRun;
	if (bUseFallbackAnimation && LoadedIdle && !bSingleNodeAnimation)
	{
		UClass* DesiredAnimClass = ModularAnimClass;
		if (!DesiredAnimClass && !bModularSetup)
		{
			DesiredAnimClass = PlayerAnimBlueprint.IsNull() ? nullptr : PlayerAnimBlueprint.LoadSynchronous();
		}
		if (!DesiredAnimClass && !bModularSetup)
		{
			DesiredAnimClass = LoadQuiet<UClass>(TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson.ABP_AshfallPerson_C"));
		}
		if (!DesiredAnimClass)
		{
			DesiredAnimClass = UAshfallPeopleAnimInstance::StaticClass();
		}
		// Native ABP_AshfallPlayer (UAshfallPersonAnimInstance + CR_AshfallPersonIK), with graceful fallback.
		MeshComponent->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		MeshComponent->SetAnimInstanceClass(DesiredAnimClass);
		if (ConfigureAnimInstance(MeshComponent->GetAnimInstance()))
		{
			bUseFallbackAnimation = false;
			return;
		}
		if (DesiredAnimClass != UAshfallPeopleAnimInstance::StaticClass())
		{
			MeshComponent->SetAnimInstanceClass(UAshfallPeopleAnimInstance::StaticClass());
			if (ConfigureAnimInstance(MeshComponent->GetAnimInstance()))
			{
				bUseFallbackAnimation = false;
				return;
			}
		}
	}
	if (bUseFallbackAnimation)
	{
		MeshComponent->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		PlayingFallback = nullptr;
		UpdateFallbackAnimation();
	}
}

void AAshfallCharacter::CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult)
{
	RefreshCameraDistance();
	Super::CalcCamera(DeltaTime, OutResult);
	if (UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(this); Cine && Cine->ComposeCamera(DeltaTime, OutResult))
	{
		UpdateBodyVisibility();
		return;
	}
	if (ConversationCamera && IsFollowCameraTheView())
	{
		ConversationCamera->Compose(DeltaTime, GetFeetLocation(), IsFirstPerson(), OutResult);
	}
	UpdateBodyVisibility();
}

void AAshfallCharacter::BecomeViewTarget(APlayerController* PC)
{
	Super::BecomeViewTarget(PC);
	SnapCameraBoomLag();
	RefreshCameraDistance();
}

void AAshfallCharacter::EndViewTarget(APlayerController* PC)
{
	Super::EndViewTarget(PC);
	if (ConversationCamera && ConversationCamera->GetWeight() > 0.f)
	{
		ConversationCamera->ResetFraming();
	}
}

void AAshfallCharacter::UpdateFallbackAnimation()
{
	// Unity ActorAnimation.SetMotion: idle at or below 0.05 m/s, else run or walk at speed / stride.
	const float Speed = GetGroundSpeed();
	const bool bMoving = Speed > 0.05f;
	const bool bRunning = bMoving && IsSprinting();
	UAnimSequence* Wanted = !bMoving ? LoadedIdle.Get() : (bRunning ? LoadedRun.Get() : LoadedWalk.Get());
	if (!Wanted)
	{
		Wanted = LoadedIdle ? LoadedIdle.Get() : (LoadedWalk ? LoadedWalk.Get() : LoadedRun.Get());
	}
	USkeletalMeshComponent* MeshComponent = GetMesh();
	if (Wanted && Wanted != PlayingFallback)
	{
		MeshComponent->PlayAnimation(Wanted, true);
		PlayingFallback = Wanted;
	}
	const float Stride = bRunning ? RunStrideSpeed : WalkStrideSpeed;
	MeshComponent->SetPlayRate(bMoving && Wanted != LoadedIdle ? Speed / FMath::Max(0.01f, Stride) : 1.f);
}
