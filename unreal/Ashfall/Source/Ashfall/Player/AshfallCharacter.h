#pragma once

#include "CoreMinimal.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/Character.h"
#include "UObject/SoftObjectPtr.h"
#include "AshfallCharacter.generated.h"

class UAnimSequence;
class UCameraComponent;
class UCineCameraComponent;
class USkeletalMesh;
class USpringArmComponent;
class UAshfallConversationCamera;
class UAshfallOutfitPresetData;
class UAshfallPeopleAnimInstance;
class UAshfallPersonAnimInstance;
class UAshfallWardrobeComponent;
class FAshfallCharacterModel;

/** The interaction target changed (null when nothing is in reach). */
DECLARE_MULTICAST_DELEGATE_OneParam(FAshfallInteractionTargetChanged, AActor* /*NewTarget*/);

/**
 * The player colonist, translating Unity PlayerMotor + FollowCamera + the CharacterController on the scene's Player.
 * Defaults are the Unity values (each noted with its source); lengths in cm, speeds in cm/s unless named otherwise.
 *
 * Camera angles are kept in the Unity FollowCamera convention (yaw 0 looks along Unity +Z, positive pitch looks down)
 * so QA and ported tuning read the same numbers; the control rotation is derived from them every frame.
 */
UCLASS()
class ASHFALL_API AAshfallCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AAshfallCharacter(const FObjectInitializer& ObjectInitializer);

	// ---- Movement (Unity PlayerMotor on Player, AthenHill.unity) ----

	/** PlayerMotor.walkSpeed 3.4 m/s */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Movement")
	float WalkSpeed = 340.f;

	/** PlayerMotor.runSpeed 6 m/s (Left Shift) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Movement")
	float RunSpeed = 600.f;

	/** Developer ghost/noclip flight speed (cm/s). */
	static constexpr float DefaultGhostSpeed = 900.f;
	static constexpr float DefaultGhostFastSpeed = 2400.f;
	static constexpr float MinGhostSpeed = 200.f;
	static constexpr float MaxGhostSpeed = 4000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Movement")
	float GhostSpeed = DefaultGhostSpeed;

	/** Developer ghost/noclip sprint flight speed while Shift is held (cm/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Movement")
	float GhostFastSpeed = DefaultGhostFastSpeed;

	/** PlayerMotor.gravity 22 m/s^2; applied as a GravityScale against the world gravity. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Movement")
	float Gravity = 2200.f;

	/** PlayerMotor.jumpHeight 1.2 m; jump speed is sqrt(2 * Gravity * JumpHeight). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Movement")
	float JumpHeight = 120.f;

	/** PlayerMotor.turnSpeed 14: the body turns to the move direction by 1 - exp(-TurnSpeed * dt) per frame. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Movement")
	float TurnSpeed = 14.f;

	/** PlayerMotor terminal fall speed 35 m/s. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Movement")
	float MaxFallSpeed = 3500.f;

	/**
	 * Unity sets velocity directly (no acceleration ramp, full air control); a very large acceleration and braking
	 * reproduce that with the character movement component.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Movement")
	float ResponseAcceleration = 20000.f;

	// ---- Camera (Unity FollowCamera on Main Camera, AthenHill.unity) ----

	/** FollowCamera.boom 4.2 m: wanted distance behind the focus. 0 is first person. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float Boom = 420.f;

	/** FollowCamera.maxBoom 10 m */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float MaxBoom = 1000.f;

	/** FollowCamera.zoomStep 0.7 m per wheel notch */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float ZoomStep = 70.f;

	/** FollowCamera.targetHeight 1.5 m above the feet (third person) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float TargetHeight = 150.f;

	/** FollowCamera.firstPersonHeight 1.65 m above the feet (eye) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float FirstPersonHeight = 165.f;

	/** FollowCamera.sweepRadius 0.23 m */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float SweepRadius = 23.f;

	/** FollowCamera.recoverySpeed 7: how fast the lens moves back out after a wall pushed it in. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float RecoverySpeed = 7.f;

	/** Spring arm position lag speed in third person (0 disables). Disabled automatically in first person and Reduced Motion. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float CameraLagSpeed = 14.f;

	/** Spring arm rotation lag speed in third person (0 disables). Disabled automatically in first person and Reduced Motion. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float CameraRotationLagSpeed = 24.f;

	/** Maximum spring arm position lag distance in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float CameraLagMaxDistance = 35.f;

	/** CharacterMovement yaw turn rate (deg/s) for native OrientRotationToMovement and UseControllerDesiredRotation. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Movement")
	float RotationRateYaw = 540.f;

	/** FollowCamera pitch clamp +-80 degrees */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float PitchLimit = 80.f;

	/** FollowCamera.sensitivity 0.13 degrees per mouse count (times Settings > Controls sensitivity) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float LookSensitivity = 0.13f;

	/** GameSettings.Controls.Sensitivity multiplier (Unity default 1). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float SensitivityScale = 1.f;

	/** GameSettings.Controls.invertY */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	bool bInvertY = false;

	/** Gamepad right-stick yaw rate at full deflection (deg/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float GamepadLookRateYaw = 160.f;

	/** Gamepad right-stick pitch rate at full deflection (deg/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float GamepadLookRatePitch = 115.f;

	/** Gamepad look rate multiplier while aiming down sights. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float GamepadAimLookScale = 0.5f;

	/** Gamepad right-stick response curve exponent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float GamepadLookExponent = 1.6f;

	/** Main Camera vertical field of view 50 degrees; converted to Unreal's horizontal FOV at 16:9. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float VerticalFieldOfView = 50.f;

	/** FollowCamera: the body hides (shadow kept) when the lens is within 0.65 m of the focus. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float HideBodyDistance = 65.f;

	/** FollowCamera default yaw -90 (Unity convention) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float DefaultViewYaw = -90.f;

	/** FollowCamera default pitch 17 (Unity convention, positive looks down) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Camera")
	float DefaultViewPitch = 17.f;

	// ---- Interaction ----

	/** Targets beyond this vertical distance (cm) from the feet-to-head band are ignored. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Interaction")
	float InteractionVerticalReach = 250.f;

	/** Seconds between rescans of the level for IAshfallInteractable actors. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Interaction")
	float InteractionRescanInterval = 0.5f;

	// ---- Appearance and animation ----

	/** Character id under /Game/Ashfall/Ported/Characters/<id>/ (SK_<id>, A_<id>_<role>); used for anything not set below. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	FName CharacterId = TEXT("colonist");

	/** Player skeletal mesh; empty uses the mesh already on the Mesh component, then the CharacterId convention. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	TSoftObjectPtr<USkeletalMesh> CharacterMesh;

	/** Compiled AnimBlueprint class (ABP_AshfallPlayer) backing the player mesh. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	TSoftClassPtr<UAnimInstance> PlayerAnimBlueprint;

	/** Optional modular player outfit preset (DA_Outfit_Player); falls back safely to legacy SK_colonist when absent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe")
	TSoftObjectPtr<UAshfallOutfitPresetData> ModularOutfitPreset;

	/** Compiled AnimBlueprint class (ABP_AshfallPlayerMannequin) backing the modular SKEL_AshfallHumanoid player. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe")
	TSoftClassPtr<UAnimInstance> ModularPlayerAnimBlueprint;

	/** When true, SetupAppearance prefers DA_Outfit_Player + ABP_AshfallPlayerMannequin when imported. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe")
	bool bUseModularCharacter = true;

	/** Fallback clips, played in single-node mode when the Mesh component has no AnimClass. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	TSoftObjectPtr<UAnimSequence> IdleAnimation;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	TSoftObjectPtr<UAnimSequence> WalkAnimation;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	TSoftObjectPtr<UAnimSequence> RunAnimation;

	/** Unity ActorAnimation stride speeds on the colonist, m/s: clip rate = speed / stride. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	float WalkStrideSpeed = 1.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	float RunStrideSpeed = 4.65f;

	/**
	 * Applied to the Mesh component when the mesh is assigned here (not when it was set on the component).
	 * colonist.glb stands 1.878 m; Unity MainCharacterInstall scales it 0.95854 to 1.80 m and lifts the soles 2.37 cm.
	 * The glTF faces +Z, which imports as Unreal +Y, hence the -90 yaw.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	float MeshUniformScale = 0.95854104f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	float MeshSoleOffset = 2.37f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	float MeshYaw = -90.f;

	// ---- Input (called by AAshfallPlayerController) ----

	void SetMoveInput(const FVector2D& Value);
	void AddLookInput(const FVector2D& MouseDelta);
	void AddGamepadLookInput(const FVector2D& Stick, float DeltaTime);
	void AddZoomInput(float WheelNotches);
	void ToggleFirstPerson();
	void SetRunHeld(bool bHeld);
	void RequestJump();
	/** Unity PlayerMotor.Blocked: stops movement, jump and interaction (modal windows). */
	void SetInputBlocked(bool bBlocked);
	/**
	 * Feeds this frame's move input, run speed and turn to the movement component. Called from the controller's
	 * PlayerTick, which runs before the pawn and its CharacterMovementComponent (the component already ticks before
	 * the actor, so a prerequisite on the actor would be a cycle and input would arrive a frame late).
	 */
	void ApplyMovementInput(float DeltaSeconds);
	bool IsInputBlocked() const { return bInputBlocked; }
	FVector2D GetMoveInput() const { return MoveInput; }

	// ---- Interaction ----

	UFUNCTION(BlueprintPure, Category = "Ashfall|Interaction")
	AActor* GetInteractionTarget() const { return InteractionTarget.Get(); }

	/** Prompt of the current target, empty when none. */
	UFUNCTION(BlueprintPure, Category = "Ashfall|Interaction")
	FText GetInteractionPromptText() const;

	/** Interacts with the current target; false when there is none or input is blocked. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Interaction")
	bool TryInteract();

	FAshfallInteractionTargetChanged OnInteractionTargetChanged;

	// ---- State (QA, animation, UI) ----

	/** Horizontal ground speed in m/s (Unity PlayerMotor.Speed). */
	UFUNCTION(BlueprintPure, Category = "Ashfall")
	float GetGroundSpeed() const;

	UFUNCTION(BlueprintPure, Category = "Ashfall")
	bool IsGrounded() const;

	/** Run held while moving (Unity PlayerMotor.Sprinting). */
	UFUNCTION(BlueprintPure, Category = "Ashfall")
	bool IsSprinting() const;

	UFUNCTION(BlueprintPure, Category = "Ashfall")
	bool IsCrouching() const { return bCrouching; }

	/** Bottom of the capsule, cm. */
	UFUNCTION(BlueprintPure, Category = "Ashfall")
	FVector GetFeetLocation() const;

	/** Unity PlayerMotor.Teleport: puts the feet at this point (+1.5 cm) and clears vertical motion. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall")
	void TeleportFeetTo(const FVector& FeetLocation);

	/** Unity PlayerMotor.ReturnToGate: back to the spawn point. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall")
	void ReturnToSpawn();

	UFUNCTION(BlueprintPure, Category = "Ashfall|Dev")
	bool IsGodMode() const { return bGodMode; }

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Dev")
	void SetGodMode(bool bEnable);

	UFUNCTION(BlueprintPure, Category = "Ashfall|Dev")
	bool IsGhostMode() const { return bGhostMode; }

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Dev")
	void SetGhostMode(bool bEnable);

	UFUNCTION(BlueprintPure, Category = "Ashfall|Dev")
	float GetFlySpeedCms() const { return GhostSpeed; }

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Dev")
	void SetFlySpeedCms(float SpeedCms);

	UFUNCTION(BlueprintPure, Category = "Ashfall|Dev")
	bool IsDevHidePlayer() const { return bDevHidePlayer; }

	UFUNCTION(BlueprintCallable, Category = "Ashfall|Dev")
	void SetDevHidePlayer(bool bHide);

	/** Moves the player onto the nearest walkable non-overlapping ground spot around their position (or spawn if trapped). */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Dev")
	bool TryUnstuck(FString& OutMessage);

	virtual float TakeDamage(float DamageAmount, struct FDamageEvent const& DamageEvent, class AController* EventInstigator, AActor* DamageCauser) override;

	UFUNCTION(BlueprintPure, Category = "Ashfall|Camera")
	float GetViewYaw() const { return ViewYaw; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Camera")
	float GetViewPitch() const { return ViewPitch; }

	/** Unity convention yaw/pitch (FollowCamera.yaw/pitch); pitch is clamped to PitchLimit. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Camera")
	void SetViewAngles(float UnityYaw, float UnityPitch);

	/** Wanted boom in cm (Unity FollowCamera.boom, metres there). */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Camera")
	void SetBoom(float NewBoom);

	/** Actual lens distance after the wall sweep, cm (Unity FollowCamera.Distance). */
	UFUNCTION(BlueprintPure, Category = "Ashfall|Camera")
	float GetCameraDistance() const { return CameraDistance; }

	/** Boom is zero and the follow camera is the view (Unity FollowCamera.FirstPerson). */
	UFUNCTION(BlueprintPure, Category = "Ashfall|Camera")
	bool IsFirstPerson() const;

	UFUNCTION(BlueprintPure, Category = "Ashfall|Camera")
	bool IsBodyHidden() const { return bBodyHidden; }

	/** Unity FollowCamera.Confined (interact area: the container home's CameraConfineZone): holds first person and
	 * ignores the wheel; the player's own boom comes back when it is released. */
	void SetCameraConfined(bool bConfined) { bCameraConfined = bConfined; }
	bool IsCameraConfined() const { return bCameraConfined; }

	/** Combat over-the-shoulder aim, armed facing, and dodge FOV pulse (Unity FollowCamera.aimMode). */
	void SetCombatAim(bool bInAiming, bool bInArmed, bool bInDodging = false);
	float GetAimBlend() const { return AimBlend; }

	/** Blends the owning player controller's view target via SetViewTargetWithBlend (instant when Reduced Motion is active). */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Camera")
	void BlendViewTo(AActor* NewViewTarget, float BlendTime = 0.3f, EViewTargetBlendFunction BlendFunc = VTBlend_Cubic, float BlendExp = 2.0f, bool bLockOutgoing = false);

	/** Blends the owning player controller back to this character's follow camera. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Camera")
	void BlendToFollowCamera(float BlendTime = 0.3f, EViewTargetBlendFunction BlendFunc = VTBlend_Cubic, float BlendExp = 2.0f);

	UFUNCTION(BlueprintPure, Category = "Ashfall|Camera")
	bool IsBlendingViewTarget() const;

	UFUNCTION(BlueprintPure, Category = "Ashfall|Camera")
	float GetViewTargetBlendAlpha() const;

	USpringArmComponent* GetCameraBoom() const { return CameraBoom; }
	UAshfallConversationCamera* GetConversationCamera() const { return ConversationCamera; }
	UCineCameraComponent* GetConversationCineCamera() const { return ConversationCineCamera; }
	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	UAshfallWardrobeComponent* GetWardrobe() const { return Wardrobe; }
	UFUNCTION(BlueprintPure, Category = "Ashfall|Wardrobe")
	bool IsUsingModularCharacter() const { return bModularCharacterActive; }
	/** Syncs Wardrobe visual slots against the active session's FAshfallCharacterModel. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Wardrobe")
	bool SyncWardrobeFromSession();
	/** Binds Wardrobe visual equipment syncing directly to a character model (used by BeginPlay and automation tests). */
	void BindCharacterModelEquipmentSync(FAshfallCharacterModel* Model);
	/** Hides or shows the player body and all modular wardrobe slot meshes (keeping shadows when hidden). */
	void SetBodyHidden(bool bHide);
	/** Updates body visibility for close/first-person camera, conversation camera, and cinematics. */
	void UpdateBodyVisibility();
	/** Scripted cinematic locomotion target (world feet in Unreal cm); overrides player move input while active. */
	void SetCinematicMoveTarget(const FVector& WorldFeetTargetUe, float WalkSpeedCms = 220.f);
	void ClearCinematicMoveTarget();
	bool HasReachedCinematicMoveTarget(float ToleranceCm = 35.f) const;
	/** Scripted cinematic facing target (world location in Unreal cm); turns the hero toward this point once stopped. */
	void SetCinematicFaceTarget(const FVector& WorldLocationUe);
	void ClearCinematicFaceTarget();
	/** The people animation instance driving the body (null in single-node fallback). */
	UAshfallPeopleAnimInstance* GetPeopleAnim() const { return PeopleAnim.Get(); }
	/** Plays the clips in single-node mode instead of the people animation runtime (A/B, diagnosis). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Animation")
	bool bSingleNodeAnimation = false;
	virtual void CalcCamera(float DeltaTime, struct FMinimalViewInfo& OutResult) override;
	virtual void BecomeViewTarget(APlayerController* PC) override;
	virtual void EndViewTarget(APlayerController* PC) override;
	UCameraComponent* GetFollowCamera() const { return FollowCamera; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void ApplyMovementSettings();
	void ApplyPendingLook();
	void UpdateRotationMode();
	void UpdateMovement(float DeltaSeconds);
	bool bMovementInputApplied = false;
	void UpdateCamera(float DeltaSeconds);
	void SnapCameraBoomLag();
	void RefreshCameraDistance();
	void UpdateInteraction(float DeltaSeconds);
	void UpdateFallbackAnimation();
	void SetupAppearance();
	bool TrySetupModularAppearance(UClass*& OutDesiredAnimClass, bool& OutUsingUE5Clips);
	void BindSessionEquipmentSync();
	void UnbindEquipmentSync();
	bool IsFollowCameraTheView() const;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Camera", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Camera", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UCameraComponent> FollowCamera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Camera", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UAshfallConversationCamera> ConversationCamera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Camera", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UCineCameraComponent> ConversationCineCamera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Wardrobe", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UAshfallWardrobeComponent> Wardrobe;
	bool bModularCharacterActive = false;
	FAshfallCharacterModel* BoundCharacterModel = nullptr;
	FDelegateHandle CharacterModelChangedHandle;
	FDelegateHandle SessionCoreChangedHandle;
	TWeakObjectPtr<UAshfallPeopleAnimInstance> PeopleAnim;
	TWeakObjectPtr<UAshfallPersonAnimInstance> PersonAnim;
	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> LoadedIdle;
	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> LoadedWalk;
	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> LoadedRun;
	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> PlayingFallback;

	TWeakObjectPtr<AActor> InteractionTarget;
	TArray<TWeakObjectPtr<AActor>> InteractionCandidates;
	float InteractionRescanTimer = 0.f;

	FVector2D MoveInput = FVector2D::ZeroVector;
	FVector2D PendingLook = FVector2D::ZeroVector;
	float PendingZoom = 0.f;
	bool bRunHeld = false;
	bool bCrouching = false;
	bool bInputBlocked = false;
	bool bGodMode = false;
	bool bGhostMode = false;
	bool bDevHidePlayer = false;
	bool bUseFallbackAnimation = false;
	bool bBodyHidden = false;
	bool bBodyCastHiddenShadow = true;

	float ViewYaw = -90.f;
	float ViewPitch = 17.f;
	float ThirdPersonBoom = 420.f;
	bool bCameraConfined = false;
	bool bWasCameraConfined = false;
	float ConfinedBoom = 0.f;
	float CameraDistance = 420.f;
	bool bCombatAiming = false, bCombatArmed = false, bCombatDodging = false;
	float AimBlend = 0.f, KineticFov = 0.f, CrouchCameraBlend = 0.f;
	float AimBoom = 210.f, AimShoulder = 55.f, AimVerticalFieldOfView = 48.f, AimBlendSpeed = 10.f, SprintFovKick = 3.5f, DodgeFovKick = 5.5f;
	bool bHasCinematicMoveTarget = false;
	FVector CinematicMoveTargetUe = FVector::ZeroVector;
	float CinematicWalkSpeedCms = 220.f;
	bool bHasCinematicFaceTarget = false;
	FVector CinematicFaceTargetUe = FVector::ZeroVector;
	FVector SpawnFeetLocation = FVector::ZeroVector;
	FRotator SpawnRotation = FRotator::ZeroRotator;
};
