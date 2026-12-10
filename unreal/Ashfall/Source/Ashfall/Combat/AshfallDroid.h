// A feral droid of the Outer Berms: translation of Unity Scripts/Combat/FeralDroid.cs (states, sight with the weather
// scale, wander, chase with flank, separation, melee windup/strike/slam, lunge, ranged manoeuvre/laser tell/bursts,
// stagger and poise, EMP, shove, repair, leash/return, far-idle throttle, death and corpse, optic glow, voices through
// the shared droid voice limiter), DroidThreat, DroidWeakPoint and LootSource. Spawned by AAshfallDroidEncounter.
//
// Behaviour runs in UNITY space (metres, +Y up) on its own position/yaw/velocity, exactly as the C# moves
// transform.position; the actor transform is written from it every frame. Ground, cover and sight use traces against
// the imported static collision (object type WorldStatic: the collider set and collider.mesh actors).
#pragma once

#include "CoreMinimal.h"
#include "Combat/AshfallCombatRules.h"
#include "GameFramework/Character.h"
#include "AshfallDroid.generated.h"

class UAnimSequence;
class UMaterialInstanceDynamic;
class USoundBase;
class UStaticMeshComponent;
class UAshfallDroidAnimInstance;
class UAshfallHealthComponent;
class UAshfallPlayerCombat;
class AAshfallDroidEncounter;
class FJsonObject;

UCLASS(NotPlaceable)
class ASHFALL_API AAshfallDroid : public ACharacter
{
	GENERATED_BODY()

public:
	AAshfallDroid(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());

	/** Reads droids.json / droid-visuals.json / audio.json for this prefab id and builds the mesh, capsule and clips. */
	bool Configure(const FString& DroidId);
	/** C# Bind: home (Unity space) and facing. */
	void Bind(UAshfallPlayerCombat* InPlayer, AAshfallDroidEncounter* InEncounter, const FVector& HomeUnity, float HomeYaw);

	// ---- C# FeralDroid surface
	EAshfallDroidState GetState() const { return State; }
	bool Engaged() const { return Hostile(); }
	bool IsAliveDroid() const;
	UAshfallHealthComponent* GetHealth() const { return HealthComp; }
	const FString& GetDroidId() const { return DroidId; }
	const FString& GetDisplayName() const { return DisplayName; }
	EAshfallDroidKind GetKind() const { return Kind; }
	bool IsRanged() const { return AttackMode == EAshfallDroidAttack::Ranged && !BoltId.IsEmpty(); }
	FVector PositionUnity() const { return Pos; }
	float YawUnity() const { return Yaw; }
	bool IsFarIdle() const { return bFarIdle; }
	float EffectiveArmourStrip(float Now) const { return Now < EmpUntil && EmpStripFraction > 0.f ? EmpStripFraction : 0.f; }
	/** DroidThreat (level, experience, armour) and the profile for the tier rule. */
	int32 ThreatLevel = 1, ThreatExperience = FAshfallDroidThreat::DefaultExperience;
	float ThreatArmour = 0.f;
	TSharedPtr<FJsonObject> Record;
	FString LootTableId;

	void MarkCriticalHit() { bCriticalPending = true; }
	void ClearCriticalMark() { bCriticalPending = false; }
	/** DroidWeakPoint: the optic zone (Unity space) and its multiplier. */
	bool WeakPointTest(const FVector& Origin, const FVector& Direction, float ReachDistance, float& OutDistance, float RadiusScale = 1.f) const;
	float WeakPointMultiplier() const { return WeakMultiplier; }
	FString WeakPointLabel() const { return WeakLabel; }
	FVector WeakPointCentre() const;
	void NoteWeakPointHit() { ++WeakPointHits; }
	int32 WeakPointHits = 0;

	/** C# ResetToHome(revive). */
	void ResetToHome(bool bRevive);
	/** C# JoinFight: the pack calls this droid in. */
	void JoinFight(float Delay);
	/** C# ApplyShove / ApplyEmp (Unity-space direction) + Nano Snare. */
	void ApplyShove(const FVector& AwayDir, float Knockback, float StaggerFor, float Damage);
	void ApplyEmp(float StunFor, float StripFraction, float StripSeconds);
	void ApplySnare(float DurationSeconds, float SpeedScale = 0.35f);
	bool IsSnared() const;
	float SnareRemaining() const;
	float SnareDuration() const { return SnareDurationTotal; }
	float SnareFraction() const;
	bool IsStunned() const;
	float StunRemaining() const;
	float StunFraction() const;
	float EffectiveSpeedScale() const;
	float GetOverheadBarHeightCm() const;
	float GetAwareness() const { return Awareness; }
	bool IsHostileState() const { return Hostile() && !bHacked; }
	bool IsTagged() const { return bTagged; }
	bool IsOrganic() const { return bOrganic; }
	bool IsHacked() const { return bHacked; }
	bool IsRemoteControlled() const { return bRemoteControlled; }
	float HackRemainingSeconds() const { return bHacked ? HackRemaining : 0.f; }
	float HackFraction() const { return (bHacked && HackDurationTotal > 0.f) ? FMath::Clamp(HackRemaining / HackDurationTotal, 0.f, 1.f) : 0.f; }
	float GetRemoteCameraPitch() const { return RemoteCamPitch; }
	const FVector& GetUnityPos() const { return Pos; }
	float GetUnityYaw() const { return Yaw; }
	float GetDisplayArmour() const { return Armour; }

	void Tag(bool bSilent = false);
	bool StepSpotProgress(float DeltaSeconds, float LockSeconds);
	void ApplyAcousticLure(const FVector& UnityPoint, float DurationSeconds = 10.f);
	bool BeginHack(float DurationSeconds, bool bTakeRemoteControl);
	void ReleaseRemoteControl();
	void EndHack();
	void DriveRemoteControl(float Dt, const FVector2D& MoveAxis, const FVector2D& LookDelta, bool bFirePressed, bool bOverloadPressed);
	void TriggerOverloadDetonate();
	class UCameraComponent* GetOverrideCamera() const { return OverrideCamera; }
	/** Parked by its encounter (hidden, no collision, no thinking; state kept). */
	void SetParked(bool bParked);
	bool IsParked() const { return bParkedState; }

	/** Killed(droid) and Alerted(droid) (its encounter listens). */
	TMulticastDelegate<void(AAshfallDroid*)> Killed;
	TMulticastDelegate<void(AAshfallDroid*)> Alerted;

	/** QA counters. */
	int32 BoltsFired = 0, Strikes = 0, LungesStarted = 0, LungeHits = 0, CriticalStaggers = 0, VoicesPlayed = 0, VoicesDropped = 0;
	FString LastVoiceClip;
	bool bLootPaid = false;

	/** Every live droid actor in a world (C# FeralDroid.Active). */
	static TArray<AAshfallDroid*> ActiveIn(const UWorld* World);
	static FString StateName(EAshfallDroidState S);

	// ---- StateTree & ACharacter hooks
	void EvaluateStateTreeBlackboard(float Dt);
	void StepStateTreeState(EAshfallDroidState ExpectedState, float Dt);
	bool IsStateTreeRunning() const;
	FVector GetFeetLocation() const;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	// ---- behaviour (C# Update and helpers)
	void Present(float Dt);
	void SetState(EAshfallDroidState S);
	bool Hostile() const;
	bool PlayerAvailable() const;
	float PlayerDistance() const;
	FVector PlayerPos() const;
	FVector PlayerAim() const;
	float Now() const;
	float SightRadius() const;
	void RepairStep(float Dt);
	void StepDetection(float Dt, float RadiusScale = 1.f);
	void Alert();
	void Wander(float Dt);
	void Steer(const FVector& Target, float Speed, float Dt, const FVector* FaceAt = nullptr);
	void Face(const FVector& Point, float Dt);
	bool Blocked(const FVector& Dir) const;
	bool CanSee() const;
	bool LineOfFire() const;
	bool GroundHeight(const FVector& At, float& OutY) const;
	void SnapToGround(float Dt);
	FVector MuzzlePoint() const;
	FVector PredictedAim(const FVector& From) const;
	void RangedManoeuvre(float Dt, bool bMayFire);
	void RangedWindup(float Dt);
	void RangedFiring(float Dt);
	void FireBolt();
	void StartLungeTell();
	void LungeTellStep(float Dt);
	void CommitLunge();
	void StartDash();
	void LungeStep(float Dt);
	void HoverLunge(float Dt);
	void WalkerWindupStep(float Dt);
	void Strike();
	void Slam();
	float AttackRate() const;
	void OnDamaged(float Amount, const FVector& Point);
	void OnDied();
	float Mitigate(float Incoming) const;
	void TryPayLoot();

	// ---- presentation
	enum class EClip : uint8 { Idle, Walk, Run, Attack, Hit, Death, Aim, StrafeLeft, StrafeRight, Count };
	void Play(EClip Clip, float Speed);
	bool HasClip(EClip Clip) const;
	void ApplyTransform();
	void Glow(float Dt, bool bReduced);
	void PoseVisual(float Dt, bool bReduced);
	void Footsteps(float Dt);
	void UpdateLaser(const FVector& From, const FVector& To, float Width);
	void HideLaser();
	void EnsureSnareGrid();
	void UpdateSnareGrid(float Dt, bool bReduced);
	void Say(USoundBase* Clip, float Volume, bool bEssential);
	USoundBase* Choose(const TArray<USoundBase*>& Variants, USoundBase* Shared, int32& Last);

	void StopNavMove();
	void StartStateTreeIfReady();
	void TickAlliedDroid(float Dt);
	void UpdateOverrideCameraTransform();
	UPROPERTY(VisibleAnywhere) TObjectPtr<UAshfallHealthComponent> HealthComp;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Laser;
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UAshfallPhysicalHitComponent> PhysicalHitComp;
	UPROPERTY(Transient) TObjectPtr<class UCameraComponent> OverrideCamera;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> GlowMids;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> LaserMid;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> RotorBlurDiscs;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> RotorBlurMid;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SnareOverlayMid;
	bool bSnareOverlayApplied = false;
	UPROPERTY(Transient) TArray<TObjectPtr<UAnimSequence>> Clips;
	UPROPERTY(Transient) TArray<TObjectPtr<USoundBase>> SoundRefs;
	float CapsuleHalfHeightCm = 90.f;
	float BlackboardDt = 0.f;
	bool bFarIdleThrottled = false;
	bool bNavMoveActive = false;
	float CrowdStuckTimer = 0.f;
	float CrowdRetryAt = 0.f;
	FVector LastNavTarget = FVector::ZeroVector;

	TWeakObjectPtr<UAshfallPlayerCombat> Player;
	TWeakObjectPtr<AAshfallDroidEncounter> Encounter;

	// ---- tuning (C# field names)
	FString DroidId, DisplayName = TEXT("Feral worker droid"), BoltId;
	EAshfallDroidKind Kind = EAshfallDroidKind::Walker;
	EAshfallDroidAttack AttackMode = EAshfallDroidAttack::Melee;
	float WanderSpeed = 1.1f, ChaseSpeed = 3.3f, TurnSpeed = 7.f;
	float AggroRadius = 15.f, LeashRadius = 30.f, AttackRange = 1.8f, WanderRadius = 3.5f;
	float AlertSeconds = .7f, WindupSeconds = .6f, RecoverSeconds = .9f, StaggerSeconds = .25f, StaggerImmunity = 1.3f;
	float StrikeDamage = 14.f, RepairPerSecond = 12.f, HoverHeight = 1.6f, CorpseSeconds = 14.f;
	bool bOrganic = false;
	float StaggerThreshold = 0.f; int32 SlamEvery = 0;
	float SlamWindupSeconds = 1.6f, SlamRecoverSeconds = 1.8f, SlamDamage = 45.f, SlamRadius = 3.6f;
	float IdleThrottleDistance = 40.f, FarTickSeconds = .5f;
	float Flank = .35f, Separation = 1.6f, Armour = 0.f, ArmourMinFraction = .25f;
	float CriticalStaggerImmunity = .8f, CriticalPoiseScale = 1.5f;
	bool bLunge = false;
	float LungeMinRange = 4, LungeMaxRange = 7, LungeTellSeconds = .5f, LungeCommitFraction = .6f, LungeLead = .8f;
	float LungeDashSpeed = 18, LungeDashMax = 8, LungeOvershoot = 1.2f, LungeDamage = 70, LungeHitRadius = 1.5f, LungeHitAngle = 70;
	float LungeRecoverSeconds = .45f, LungeCooldown = 4, LungePackSpacing = 1.5f, LungeCrouch = .16f, LungeLean = 12;
	float WeatherSightFloor = .5f, WheelRadius = .21f, LeanPerTurnRate = .05f, PitchPerAccel = 1.5f, MaxLean = 12;
	float FireRange = 28, PreferredRange = 17, RetreatRange = 7; int32 BurstCount = 3;
	float BurstInterval = .2f, BoltSpeed = 34, BoltDamage = 8, AimSpread = 1.6f, LeadFactor = .45f, StrafeSpeed = 2.1f;
	FVector2D VolleyPause = FVector2D(1.4f, 2.6f);
	float FireVolume = .9f; bool bFireClipPerShot = false;
	float WalkStrideSpeed = 1.2f, RunStrideSpeed = 3.2f, AttackImpact = .45f;
	FLinearColor GlowCalm = FLinearColor(1.1f, .45f, .1f), GlowHostile = FLinearColor(3.4f, 1.f, .2f), GlowWindup = FLinearColor(9.f, 5.5f, 2.6f);
	float HitFlash = 5.f, WindupVolume = .9f, FootstepVolume = .5f, RotorSpeed = 1500, RotorWindupSpeed = 2700;
	FLinearColor LaserColour = FLinearColor(1.f, .05f, .007f);
	float RootScale = 1.f, HeightM = 1.8f;
	FVector MeshOffsetUnity = FVector::ZeroVector; float MeshScale = 1.f;
	TArray<FName> RotorBones; FName WheelBone, MuzzleBone, WeakAnchorBone;
	FVector WeakOffset = FVector::ZeroVector; float WeakRadius = .19f, WeakMultiplier = 1.5f, WeakDepth = .42f; FString WeakLabel = TEXT("optic");

	// sounds
	USoundBase* AlertClip = nullptr; USoundBase* StrikeClip = nullptr; USoundBase* HitClip = nullptr; USoundBase* DeathClip = nullptr;
	USoundBase* WindupClip = nullptr; USoundBase* FireClip = nullptr; USoundBase* SlamClip = nullptr;
	TArray<USoundBase*> FootstepClips, AlertVariants, WindupVariants, StrikeVariants, SlamVariants, FireVariants, HitVariants, DeathVariants, StepVariants;
	int32 LastAlertV = -1, LastWindupV = -1, LastStrikeV = -1, LastSlamV = -1, LastFireV = -1, LastHitV = -1, LastDeathV = -1, LastStepV = -1;

	// ---- runtime state (C# fields)
	EAshfallDroidState State = EAshfallDroidState::Idle;
	FVector Pos = FVector::ZeroVector, Home = FVector::ZeroVector, Velocity = FVector::ZeroVector, WanderTarget = FVector::ZeroVector;
	float Yaw = 0.f, HomeYaw = 0.f;
	float Timer = 0.f, WanderWait = 0.f, Bob = 0.f, Poise = 0.f, Awareness = 0.f, WindupNow = .6f, StaggerNow = .25f, EmpUntil = -99.f, EmpStripFraction = 0.f;
	float SnareStartedAt = -99.f, SnareUntil = -99.f, SnareDurationTotal = 6.f, SnareSpeedScale = 1.f, StunDurationTotal = 1.8f;
	float FarClock = 0.f, JoinAt = -1.f, FlankSide = 1.f, StrafeSign = 1.f, StrafeClock = 0.f, PauseFor = 0.f, NextShot = 0.f;
	float LastStaggerAt = -99.f, Flash = 0.f, RotorSpin = 0.f, GroundY = 0.f, DeadAt = 0.f, LungeReadyAt = -99.f, LungeTravel = 0.f, LungeTravelled = 0.f, LungePose = 0.f;
	int32 ShotsThisBurst = 0;
	bool bStruck = false, bSlamming = false, bGrounded = false, bCriticalPending = false, bFarIdle = false, bWreckSettled = false;
	bool bLungeCommitted = false, bLungeHit = false, bLungeRecovering = false, bLootPending = false, bParkedState = false, bSunk = false;
	FVector LungeDir = FVector::ZeroVector, LungeAim = FVector::ZeroVector, LastPlayerPos = FVector::ZeroVector, PlayerVelocity = FVector::ZeroVector;
	FVector DeathFall = FVector::ZeroVector;
	FLinearColor GlowNow = FLinearColor::Black, GlowShown = FLinearColor(-1, -1, -1);
	float WheelAngle = 0.f, WheelHeading = 0.f, WheelSpeed = 0.f, WheelRoll = 0.f, WheelPitch = 0.f, StepClock = 0.f, DeathTip = 0.f;
	FVector VisualOffset = FVector::ZeroVector; FVector VisualEuler = FVector::ZeroVector;
	TArray<float> RotorAngles;
	FTransform MeshBase;
	bool bTagged = false;
	float SpotProgress = 0.f;
	bool bHasLure = false;
	FVector LureUnity = FVector::ZeroVector;
	float LureTimer = 0.f;
	bool bHacked = false;
	bool bRemoteControlled = false;
	float HackRemaining = 0.f;
	float HackDurationTotal = 0.f;
	float RemoteAttackCooldown = 0.f;
	float RemoteCamPitch = 14.f;
	static float PackLungeAt;
};
