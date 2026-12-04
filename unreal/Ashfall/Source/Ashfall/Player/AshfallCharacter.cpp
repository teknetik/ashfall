#include "Player/AshfallCharacter.h"

#include "Animation/AnimSequence.h"
#include "Ashfall.h"
#include "Camera/CameraComponent.h"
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
#include "Camera/AshfallConversationCamera.h"
#include "Dom/JsonObject.h"
#include "Npc/AshfallPeopleAnimInstance.h"
#include "Npc/AshfallPeopleSubsystem.h"
#include "UI/AshfallSettings.h"

namespace
{
	constexpr float UnityCapsuleRadius = 35.f;      // CharacterController.radius 0.35 m
	constexpr float UnityCapsuleHalfHeight = 90.f;  // CharacterController.height 1.8 m (centre 0.9 m)
	constexpr float UnityStepOffset = 30.f;         // CharacterController.stepOffset 0.3 m
	constexpr float UnitySlopeLimit = 45.f;         // CharacterController.slopeLimit 45 degrees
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
	Movement->bOrientRotationToMovement = false;
	Movement->bUseControllerDesiredRotation = false;
	Movement->MaxStepHeight = UnityStepOffset;
	Movement->SetWalkableFloorAngle(UnitySlopeLimit);
	Movement->AirControl = 1.f;
	Movement->FallingLateralFriction = 0.f;
	Movement->JumpZVelocity = FMath::Sqrt(2.f * Gravity * JumpHeight);
	Movement->MaxWalkSpeed = WalkSpeed;
	Movement->MaxAcceleration = ResponseAcceleration;
	Movement->BrakingDecelerationWalking = ResponseAcceleration;
	Movement->BrakingDecelerationFalling = ResponseAcceleration;

	USkeletalMeshComponent* MeshComponent = GetMesh();
	MeshComponent->SetRelativeLocation(FVector(0.0, 0.0, -UnityCapsuleHalfHeight + MeshSoleOffset));
	MeshComponent->SetRelativeRotation(FRotator(0.0, MeshYaw, 0.0));

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->SetRelativeLocation(FVector(0.0, 0.0, TargetHeight - UnityCapsuleHalfHeight));
	CameraBoom->TargetArmLength = Boom;
	CameraBoom->bUsePawnControlRotation = true;
	// The wall sweep is done here (UpdateCamera) to keep Unity's snap-in / ease-out behaviour.
	CameraBoom->bDoCollisionTest = false;
	CameraBoom->bEnableCameraLag = false;
	CameraBoom->bEnableCameraRotationLag = false;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;
	FollowCamera->SetFieldOfView(FAshfallUnitySpace::VerticalToHorizontalFov(VerticalFieldOfView));

	ConversationCamera = CreateDefaultSubobject<UAshfallConversationCamera>(TEXT("ConversationCamera"));
}

void AAshfallCharacter::BeginPlay()
{
	Super::BeginPlay();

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
	SetupAppearance();
}

void AAshfallCharacter::ApplyMovementSettings()
{
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = WalkSpeed;
	Movement->JumpZVelocity = FMath::Sqrt(2.f * Gravity * JumpHeight);
	Movement->MaxAcceleration = ResponseAcceleration;
	Movement->BrakingDecelerationWalking = ResponseAcceleration;
	Movement->BrakingDecelerationFalling = ResponseAcceleration;
	const float WorldGravity = GetWorld() ? FMath::Abs(GetWorld()->GetDefaultGravityZ()) : 980.f;
	Movement->GravityScale = WorldGravity > KINDA_SMALL_NUMBER ? Gravity / WorldGravity : 1.f;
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

void AAshfallCharacter::AddZoomInput(float WheelNotches)
{
	PendingZoom += WheelNotches;
}

void AAshfallCharacter::SetRunHeld(bool bHeld)
{
	bRunHeld = bHeld;
}

void AAshfallCharacter::RequestJump()
{
	if (!bInputBlocked)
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

// ---- Tick ----

void AAshfallCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	if (Movement->Velocity.Z < -MaxFallSpeed)
	{
		Movement->Velocity.Z = -MaxFallSpeed;
	}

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

	if (!bMovementInputApplied)
	{
		// No controller tick this frame (unpossessed or a non-Ashfall controller): input a frame late beats none.
		UpdateMovement(DeltaSeconds);
	}
	bMovementInputApplied = false;
	UpdateCamera(DeltaSeconds);
	UpdateInteraction(DeltaSeconds);
	if (ConversationCamera)
	{
		// Unity PlayerMotor.TalkYaw: face the NPC while the conversation camera frames over the shoulder.
		const TOptional<float> TalkYaw = ConversationCamera->GetTalkYaw();
		if (TalkYaw.IsSet())
		{
			const FQuat Target = FRotator(0.0, TalkYaw.GetValue(), 0.0).Quaternion();
			SetActorRotation(FQuat::Slerp(GetActorQuat(), Target, 1.f - FMath::Exp(-TurnSpeed * DeltaSeconds)));
		}
		if (ConversationCamera->HidesPlayer()) { SetBodyHidden(true); }
	}
	if (bCombatArmed && (!ConversationCamera || !ConversationCamera->GetTalkYaw().IsSet()))
	{
		const FQuat Target = FRotator(0.0, FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0).Quaternion();
		SetActorRotation(FQuat::Slerp(GetActorQuat(), Target, 1.f - FMath::Exp(-TurnSpeed * DeltaSeconds)));
	}
	if (UAshfallPeopleAnimInstance* Anim = PeopleAnim.Get())
	{
		Anim->SetMotion(GetGroundSpeed(), IsSprinting(), false);
	}
	if (bUseFallbackAnimation)
	{
		UpdateFallbackAnimation();
	}
}

void AAshfallCharacter::ApplyMovementInput(float DeltaSeconds)
{
	UpdateMovement(DeltaSeconds);
	bMovementInputApplied = true;
}

void AAshfallCharacter::UpdateMovement(float DeltaSeconds)
{
	GetCharacterMovement()->MaxWalkSpeed = bRunHeld && !bInputBlocked ? RunSpeed : WalkSpeed;
	if (bInputBlocked || MoveInput.IsNearlyZero())
	{
		return;
	}
	// Unity PlayerMotor: direction = camera forward on the ground plane * move.y + right * move.x, clamped to 1.
	const FRotator YawOnly(0.0, FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0);
	const FVector Forward = FRotationMatrix(YawOnly).GetUnitAxis(EAxis::X);
	const FVector Right = FRotationMatrix(YawOnly).GetUnitAxis(EAxis::Y);
	const FVector Direction = (Forward * MoveInput.Y + Right * MoveInput.X).GetClampedToMaxSize(1.0);
	AddMovementInput(Forward, MoveInput.Y);
	AddMovementInput(Right, MoveInput.X);

	if (Direction.SizeSquared2D() > 1e-6)
	{
		const FQuat Target = FRotator(0.0, Direction.Rotation().Yaw, 0.0).Quaternion();
		const float Alpha = 1.f - FMath::Exp(-TurnSpeed * DeltaSeconds);
		SetActorRotation(FQuat::Slerp(GetActorQuat(), Target, Alpha));
	}
}

void AAshfallCharacter::SetCombatAim(bool bInAiming, bool bInArmed, bool bInDodging)
{
	bCombatAiming = bInAiming;
	bCombatArmed = bInArmed;
	bCombatDodging = bInDodging;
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
	const float ActiveBoom = Boom > 0.f ? FMath::Lerp(Boom, FMath::Min(Boom, AimBoom), AimBlend) : 0.f;
	const float FocusHeight = FMath::Lerp(FirstPersonHeight, TargetHeight, FMath::Clamp(ActiveBoom / 100.f, 0.f, 1.f));
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	CameraBoom->SetRelativeLocation(FVector(0.0, 0.0, FocusHeight - HalfHeight));

	const FRotator View(FAshfallUnitySpace::PitchToUnreal(ViewPitch), FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0);
	float Shoulder = 0.f;
	float Wanted = ActiveBoom;
	if (ActiveBoom > 0.f && GetWorld())
	{
		FVector Focus = GetActorLocation() + FVector(0.0, 0.0, FocusHeight - HalfHeight);
		const FVector Behind = -View.Vector();
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallCameraSweep), false, this);
		// Every hit is reported as a touch so that shapes the sphere starts inside can be skipped (Unity SphereCast ignores them).
		FCollisionResponseParams Responses;
		Responses.CollisionResponse.SetAllChannels(ECR_Overlap);
		if (AimBlend > 1e-3f && AimShoulder > 0.f)
		{
			const FVector Side = FRotationMatrix(View).GetUnitAxis(EAxis::Y);
			Shoulder = AimShoulder * AimBlend;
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
			Focus += Side * Shoulder;
		}
		TArray<FHitResult> Hits;
		GetWorld()->SweepMultiByChannel(Hits, Focus, Focus + Behind * ActiveBoom, FQuat::Identity, ECC_Camera,
			FCollisionShape::MakeSphere(SweepRadius), Params, Responses);
		for (const FHitResult& Hit : Hits)
		{
			if (!Hit.bStartPenetrating)
			{
				Wanted = FMath::Min(ActiveBoom, FMath::Max(12.f, static_cast<float>(Hit.Distance) - 4.f));
				break;
			}
		}
	}
	CameraBoom->SocketOffset = FVector(0.0, Shoulder, 0.0);
	CameraDistance = Wanted < CameraDistance
		? Wanted
		: FMath::Lerp(CameraDistance, Wanted, 1.f - FMath::Exp(-RecoverySpeed * DeltaSeconds));
	CameraBoom->TargetArmLength = CameraDistance;

	const bool bReducedMotion = FAshfallSettings::Get().bReducedMotion;
	const float FovTarget = (bReducedMotion || bCombatAiming) ? 0.f : (bCombatDodging ? DodgeFovKick : (IsSprinting() ? SprintFovKick : 0.f));
	const float FovRate = FovTarget > KineticFov ? 12.f : 7.f;
	KineticFov = bReducedMotion ? 0.f : FMath::FInterpConstantTo(KineticFov, FovTarget, DeltaSeconds, FovRate);
	if (FollowCamera && (!ConversationCamera || ConversationCamera->GetWeight() <= 0.f))
	{
		const float TargetVFov = FMath::Lerp(VerticalFieldOfView + FMath::Max(0.f, KineticFov), AimVerticalFieldOfView, AimBlend);
		FollowCamera->SetFieldOfView(FAshfallUnitySpace::VerticalToHorizontalFov(TargetVFov));
	}

	SetBodyHidden(IsFollowCameraTheView() && CameraDistance < HideBodyDistance);
}

void AAshfallCharacter::SetBodyHidden(bool bHide)
{
	if (bBodyHidden == bHide)
	{
		return;
	}
	bBodyHidden = bHide;
	// Unity keeps the shadow while the lens is inside the body (ShadowCastingMode.ShadowsOnly).
	GetMesh()->SetCastHiddenShadow(true);
	GetMesh()->SetHiddenInGame(bHide, true);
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
	const FVector2D ViewForward = FVector2D(FRotator(0.0, FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0).Vector());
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
	return static_cast<float>(GetVelocity().Size2D() / FAshfallUnitySpace::MetresToCm);
}

bool AAshfallCharacter::IsGrounded() const
{
	return GetCharacterMovement() && GetCharacterMovement()->IsMovingOnGround();
}

bool AAshfallCharacter::IsSprinting() const
{
	return bRunHeld && !bInputBlocked && GetGroundSpeed() > 0.1f;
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
		Movement->SetMovementMode(MOVE_Falling);
	}
}

void AAshfallCharacter::ReturnToSpawn()
{
	TeleportFeetTo(SpawnFeetLocation);
}

void AAshfallCharacter::SetViewAngles(float UnityYaw, float UnityPitch)
{
	ViewYaw = static_cast<float>(FRotator::NormalizeAxis(UnityYaw));
	ViewPitch = FMath::Clamp(UnityPitch, -PitchLimit, PitchLimit);
	if (Controller)
	{
		Controller->SetControlRotation(FRotator(FAshfallUnitySpace::PitchToUnreal(ViewPitch), FAshfallUnitySpace::YawToUnreal(ViewYaw), 0.0));
	}
}

void AAshfallCharacter::SetBoom(float NewBoom)
{
	Boom = FMath::Clamp(NewBoom, 0.f, MaxBoom);
}

// ---- Appearance and animation ----

void AAshfallCharacter::SetupAppearance()
{
	USkeletalMeshComponent* MeshComponent = GetMesh();
	if (!MeshComponent)
	{
		return;
	}

	if (!MeshComponent->GetSkeletalMeshAsset())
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

	if (MeshComponent->AnimClass)
	{
		bUseFallbackAnimation = false;
		return;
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
	LoadedIdle = Resolve(IdleAnimation, TEXT("idle"));
	LoadedWalk = Resolve(WalkAnimation, TEXT("walk"));
	LoadedRun = Resolve(RunAnimation, TEXT("run"));
	bUseFallbackAnimation = LoadedIdle || LoadedWalk || LoadedRun;
	if (bUseFallbackAnimation && LoadedIdle && !bSingleNodeAnimation)
	{
		// People animation runtime (Unity ActorAnimation + ArmPoseCorrector): cross-fades, gait rate, arm pose.
		MeshComponent->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		MeshComponent->SetAnimInstanceClass(UAshfallPeopleAnimInstance::StaticClass());
		if (UAshfallPeopleAnimInstance* Anim = Cast<UAshfallPeopleAnimInstance>(MeshComponent->GetAnimInstance()))
		{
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
			Anim->SetClips(LoadedIdle, LoadedWalk, LoadedRun, LoadedIdle);
			PeopleAnim = Anim;
			bUseFallbackAnimation = false;
			return;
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
	Super::CalcCamera(DeltaTime, OutResult);
	if (ConversationCamera && IsFollowCameraTheView())
	{
		ConversationCamera->Compose(DeltaTime, GetFeetLocation(), IsFirstPerson(), OutResult);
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
