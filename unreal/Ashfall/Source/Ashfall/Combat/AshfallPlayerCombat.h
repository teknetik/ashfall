// The player's nanite-fed scrap pistol and field rifle, vitality and knock-down (Unity Scripts/Combat/PlayerCombat.cs).
// Added to the AAshfallCharacter at run time by UAshfallCombatSubsystem (Player/ is not edited). Hotbar 1 draws the
// primary weapon, 2 the sidearm (the session core's ToggleDraw hook), right mouse aims, left mouse or F fires (the rifle
// keeps firing while held), T cycles rifle ammunition. Weapons stay holstered inside the walls (x >= cityEdgeX, Unity).
//
// Input is polled from the player controller's raw key state (IsInputKeyDown), because the controller's Enhanced Input
// contexts have no fire/aim actions; nothing fires while a window is open or the cursor is freed. Hooks wanted in
// Player/ are listed in port/NOTES-combat.md ("Hooks needed").
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallCombatRuntimeRules.h"
#include "Game/AshfallCraftingCatalog.h"
#include "AshfallPlayerCombat.generated.h"

class AAshfallCharacter;
class AAshfallDroid;
class UAshfallAnchorWristRig;
class UAshfallHealthComponent;
class UStaticMeshComponent;
class USkeletalMeshComponent;
class USceneComponent;
class USoundBase;
class UPrimitiveComponent;
class FAshfallWeaponLoadout;
class FAshfallSessionCore;

/** C# CombatHit: one landed player shot. */
struct FAshfallCombatHit
{
	FString Target;
	FVector Point = FVector::ZeroVector;   // Unity space
	float Dealt = 0.f;
	bool bCritical = false, bWeakPoint = false, bKilled = false;
	FString Zone;
};

UCLASS(ClassGroup = (Ashfall))
class ASHFALL_API UAshfallPlayerCombat : public UActorComponent
{
	GENERATED_BODY()

public:
	UAshfallPlayerCombat();

	/** The player's combat component in a world (null before the subsystem added it). */
	static UAshfallPlayerCombat* Find(const UWorld* World);

	/** Binds to the character and its health component; reads PlayerCombat tuning from world.json. */
	void Setup(AAshfallCharacter* InCharacter, UAshfallHealthComponent* InHealth);

	// ---- C# PlayerCombat surface (Unity space)
	bool HasPistol() const { return bHasPistol; }
	bool IsArmed() const { return bArmed; }
	bool IsAiming() const { return bAiming; }
	float GetNano() const { return LatticeNano; }
	float GetLatticeNano() const { return LatticeNano; }
	float GetLatticeNanoMax() const { return LatticeNanoMax; }
	float GetWeaponNano() const { return WeaponNano; }
	float GetWeaponNanoMax() const { return Stats().NanoMax; }
	/** Computes Lattice nano regeneration rate (/s): slow baseline so nano cells matter, brief post-cast pause, overclock boost. */
	static float ComputeLatticeNanoRegenRate(float CharNanoRegenStat, float TimeSinceCast, bool bOverclocked, float OverclockBonus);
	const FString& ActiveSlot() const { return ActiveSlotValue; }
	bool RifleActive() const { return ActiveSlotValue == TEXT("primary"); }
	bool IsAlive() const;
	bool InBerms() const;
	FVector FeetUnity() const;
	FVector AimPointUnity() const;
	UAshfallHealthComponent* GetHealthComp() const { return Health; }
	bool DodgeInvulnerable() const { return Dodge.Invulnerable(Now()); }
	bool TryDodge();
	bool TryShove();
	bool TryNanoEmp();
	bool TryNanoSnare();
	bool TryNanoOvercharge();
	bool TryNanoShield();
	bool TryNanoHot();
	bool TryNanoRepair();
	bool TryNanoHijack();
	bool TryToggleReconDrone();
	bool TryPipStealthSabotage();
	bool IsRemoteControllingDroid() const;
	class AAshfallDroid* GetRemoteDroid() const;
	void ReleaseRemoteDroid();
	bool IsPilotingReconDrone() const;
	class AAshfallReconDrone* GetReconDrone() const { return ReconDrone.Get(); }
	void RecallReconDrone();
	bool TryRunLatticeProgram(const FString& ProgramId);
	bool IsCastingNano() const { return NanoCast.IsCasting(Now()); }
	FString CastingProgramId() const { return NanoCast.CurrentProgram(); }
	float NanoCastProgress() const { return NanoCast.Progress(Now()); }
	float NanoCastRemaining() const { return NanoCast.Remaining(Now()); }
	float NanoCastDuration() const { return NanoCast.TotalDuration(); }
	void SelectSelfTarget();
	bool IsSelfTargeted() const { return bSelfTargeted; }
	AAshfallDroid* TargetUnderCrosshair(float MaxDistCm = 4500.f);
	AAshfallDroid* GetPrimaryTarget() const;
	AAshfallDroid* GetSecondaryTarget() const;
	/** Returns SecondaryTarget if valid/alive, else PrimaryTarget if valid/alive. */
	AAshfallDroid* GetNanoTarget() const;
	void SetPrimaryTarget(AAshfallDroid* Droid);
	AAshfallDroid* CycleSecondaryTarget();
	void ClearTargets();
	bool IsOvercharged() const { return Now() < CombatOverchargeUntil; }
	bool IsShieldActive() const { return Now() < ShieldUntil; }
	float ShieldRemaining() const { return FMath::Max(0.f, ShieldUntil - Now()); }
	bool IsHotActive() const { return Now() < HotUntil; }
	float HotRemaining() const { return FMath::Max(0.f, HotUntil - Now()); }
	float OverchargeRemaining() const { return FMath::Max(0.f, CombatOverchargeUntil - Now()); }
	float OverclockRemaining() const { return FMath::Max(0.f, OverclockUntil - Now()); }
	float ProgramCooldownRemaining(const FString& ProgramId) const;
	float ProgramCooldownFraction(const FString& ProgramId) const;
	bool IsProgramActive(const FString& ProgramId) const;
	bool IsDodging() const { return Dodge.Active(Now()); }
	void SetFirstPersonViewModel(class UAshfallFirstPersonViewModel* InFp);
	class UAshfallFirstPersonViewModel* GetFirstPersonViewModel() const;
	static void BuildPistolModAttachments(AActor* Owner, USceneComponent* Holder, TMap<FString, TObjectPtr<UStaticMeshComponent>>& OutMeshes);
	static void SyncPistolModAttachments(const FAshfallWeaponLoadout* Loadout, const TMap<FString, TObjectPtr<UStaticMeshComponent>>& Meshes, bool bHolderVisible);
	/** Resolves the third-person hand bone and local holder transform for Mixamo (RightHand) or MetaHuman (hand_r) skeletons. */
	static bool ResolveThirdPersonWeaponMount(
		const USkeletalMeshComponent* Body,
		FName ConfiguredBone,
		bool bIsRifle,
		const FTransform& LegacyHolderLocal,
		FName& OutAttachBone,
		FTransform& OutHolderRelative);
	/** Scales ballistic cone for runtime feel (tighter ADS and cleaner hipfire than raw catalog cone). */
	static float ComputeRuntimeShotCone(float BaseConeDegrees, bool bAiming);
	/** Center-weighted angular scatter offset in degrees within ConeDegrees. */
	static FVector2D ComputeShotScatter(float ConeDegrees, float AngleRadians, float RadialUnit01);
	float EffectiveArmourPenetration() const;
	FAshfallWeaponStats Stats() const;
	bool Automatic() const;
	bool ActiveWeaponUsesAmmo() const;
	EAshfallRifleAmmo ActiveAmmo() const { return ActiveAmmoKind; }
	/** Carried round count for the active ballistic ammo kind (-1 when active weapon does not use ammo). */
	int32 ActiveAmmoCount() const;
	FAshfallPlayerProfile Profile() const;

	/** Melee and splash hits (physical mitigation). */
	bool TakeHit(float Amount, const FVector& FromUnity);
	/** Direct bolt hits (the unarmoured-torso exposure rule). */
	bool TakeRangedBallisticHit(float Amount, const FVector& FromUnity);
	/** Environmental hits (burn zones: fire, heat, nanite, gas bypass physical armour). */
	bool TakeEnvironmentalHit(float Amount, const FVector& FromUnity);
	/** Hooks: Heal (negative = survival drain), Recharge, RestoreHealth. */
	float Heal(float Amount);
	float Recharge(float NanoAmount, float Seconds, float Bonus);
	void RestoreHealth();

	void GivePistol();
	void RestorePistol(bool bCarried);
	void ResetForNewGame();
	/** Hotbar 1/2 ("primary"/"secondary"; the hotbar model says "sidearm" for 2). */
	void ToggleDraw(const FString& Slot);
	void CycleOrToggleWeapon();
	void Fire();
	EAshfallRifleAmmo CycleAmmo();

	/** QA: counters and the last hit. */
	int32 ShotsFired = 0, Hits = 0, Downs = 0, Kills = 0, ExperienceEarned = 0, CriticalHits = 0, WeakPointHits = 0, ExposedHits = 0;
	int32 Dodges = 0, Shoves = 0, EmpPulses = 0, Snares = 0, Overcharges = 0, ShieldsCast = 0, HotsCast = 0, RepairsCast = 0, NanoCasts = 0;
	float LastHitDamage = 0.f, LastHitDistance = 0.f, LastCone = 0.f, LastShotTime = -99.f, LastKickDegrees = 0.f, LastSideKick = 0.f;
	EAshfallThreatTier LastKillTier = EAshfallThreatTier::Normal;
	FAshfallCombatHit LastHit;
	bool bHasLastHit = false;
	FString LastDownedAt;
	FVector LastShotEnd = FVector::ZeroVector;
	/** Raised on a knock-down (encounters reset). */
	TMulticastDelegate<void()> Downed;
	/** Kill: (droid, experience, tier). */
	TMulticastDelegate<void(AAshfallDroid*, int32, EAshfallThreatTier)> ExperienceAwarded;
	/** Input test hook (QA): when set, these replace the polled mouse/key state for one frame. */
	bool bQaFire = false, bQaAim = false;
	/** Inputs refused while a window was open (QA: no leak). */
	int32 BlockedInputs = 0;

	float CityEdgeX = -58.3f;
	/** Imported scene colliders that stand for a shootable target (the range plates' Unity BoxColliders): shots pass them. */
	static TArray<TWeakObjectPtr<UPrimitiveComponent>>& ShotIgnores();
	FString LastShotActor;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	FAshfallSessionCore* Core() const;
	void Notify(const FString& Text, const FString& Speaker = TEXT("System")) const;
	float Now() const;
	bool SelectWeapon(const FString& Slot);
	FAshfallWeaponLoadout* Loadout() const;
	bool OnBench(const FString& Slot) const;
	void OnDamaged(float Amount, const FVector& From);
	void OnDied();
	void AwardKill(AAshfallDroid* Droid);
	float MitigateDamage(float Incoming) const;
	UAshfallHealthComponent* AimAssist(const FVector& OriginUe, const FVector& ForwardUe, float MaxDistanceCm, float RangeCm, float Degrees) const;
	void UpdateHeldWeapon();
	void EnsureHeldWeapons();
	void SyncPistolMods();
	FVector MuzzleUnreal() const;
	FVector NanoEmitterUnreal() const;
	UAshfallAnchorWristRig* EnsureWristRig() const;
	static FLinearColor NanoAccentColor(const FString& ProgramId);
	bool BeginNanoCast(const FString& ProgramId, AAshfallDroid* Target = nullptr);
	void CompleteNanoCast();
	void CancelNanoCast();
	void ExecuteNanoEmp(AAshfallDroid* Target);
	void ExecuteNanoSnare(AAshfallDroid* Target);
	void ExecuteNanoOvercharge();
	void ExecuteNanoShield();
	void ExecuteNanoHot();
	void ExecuteNanoRepair();
	void PlayShot();
	void ApplyView(float Dt);
	USoundBase* Pick(const TArray<USoundBase*>& Clips, int32& Last) const;
	void LoadSounds();

	TWeakObjectPtr<AAshfallCharacter> Character;
	TWeakObjectPtr<class UAshfallFirstPersonViewModel> FirstPersonView;
	UPROPERTY(Transient) TObjectPtr<UAshfallHealthComponent> Health;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> PistolHolder;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> RifleHolder;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> PistolMuzzle;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> RifleMuzzle;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<UStaticMeshComponent>> PistolModMeshes;

	// tuning (world.json playerCombat fields)
	float FallbackDamage = 34, FallbackRange = 30, FallbackSpread = 4, FallbackInterval = .28f, FallbackNanoMax = 100, FallbackNanoPerShot = 9, FallbackNanoRegen = 30, FallbackRecoil = 38, FallbackAimAssist = 3.5f;
	float NanoRegenDelay = .6f, AimMoveScale = .62f, TracerSeconds = .05f;
	float RecoilDegreesPerPoint = .05f, RecoilRecoverFraction = .5f, RecoilRecoverSeconds = .18f;
	FVector MuzzleOffset = FVector(.3, 1.36, .62);
	FVector PostRespawn = FVector(-68.6, -1.60126, -1.2); float PostYaw = 60.f;
	float MechGain = .55f, BodyGain = .69f, TailGain = .37f, CloseMechScale = 1.2f, CloseTailScale = .7f;

	// state
	bool bHasPistol = false, bArmed = false, bAiming = false, bIncomingRanged = false, bIncomingEnvironmental = false, bBand2Warned = false, bFirePrev = false, bCyclePrev = false;
	TWeakObjectPtr<AAshfallDroid> PrimaryTarget;
	TWeakObjectPtr<AAshfallDroid> SecondaryTarget;
	TWeakObjectPtr<AAshfallDroid> PendingCastTarget;
	TWeakObjectPtr<AAshfallDroid> RemoteControlledDroid;
	TWeakObjectPtr<class AAshfallReconDrone> ReconDrone;
	FAshfallNanoCastState NanoCast;
	bool bDodgePrev = false, bShovePrev = false, bEmpPrev = false, bSnarePrev = false, bOverchargePrev = false, bWeaponKeyPrev = false, bWeaponHoldHolstered = false;
	bool bHijackPrev = false, bDronePrev = false, bSabotagePrev = false;
	bool bSelfTargeted = false, bShieldEffectApplied = false;
	float WeaponKeyHoldSeconds = 0.f;
	float HijackReadyAt = -99.f, DroneReadyAt = -99.f;
	FString ActiveSlotValue = TEXT("secondary");
	static constexpr float LatticeNanoMax = 100.f;
	float WeaponNano = 100.f, LatticeNano = 100.f, OverclockUntil = -1.f, OverclockBonus = 0.f, NextFire = 0.f, EmptyNotice = 0.f, JamNotice = 0.f, LastNanoCastTime = -99.f;
	float ShoveReadyAt = -99.f, EmpReadyAt = -99.f, SnareReadyAt = -99.f, OverchargeReadyAt = -99.f, CombatOverchargeUntil = -99.f;
	float ShieldReadyAt = -99.f, ShieldUntil = -99.f, HotReadyAt = -99.f, HotUntil = -99.f, NextHotTickAt = -99.f, RepairReadyAt = -99.f;
	FAshfallDodgeState Dodge;
	float HeatValue = 0.f, HeatShot = -99.f, BaseWalk = -1.f, BaseRun = -1.f, LastSetShot = -99.f, NextOverheatAudio = -99.f;
	EAshfallRifleAmmo ActiveAmmoKind = EAshfallRifleAmmo::Standard;
	FAshfallRecoilKick Kick;
	FAshfallImpulseState Impulse;
	FVector2D ShakeApplied = FVector2D::ZeroVector;
	float ShakeTime = 0.f;

	// sounds
	USoundBase* ShotClip = nullptr; USoundBase* EmptyClip = nullptr; USoundBase* HurtClip = nullptr; USoundBase* DrawClip = nullptr;
	USoundBase* HitTickClip = nullptr; USoundBase* HitCritClip = nullptr; USoundBase* HitKillClip = nullptr;
	USoundBase* ShieldClangClip = nullptr; USoundBase* OverheatClip = nullptr;
	TArray<USoundBase*> ShotMech, ShotBody, ShotTail, EmptyClips, DrawClips, HolsterClips;
	TArray<USoundBase*> RifleMech, RifleBody, RifleTail, RifleEmpty, RifleDraw, RifleHolster;
	float RifleMechGain = .55f, RifleBodyGain = .7f, RifleTailGain = .4f, RifleBurstTailScale = .6f;
	FVector2D RiflePitch = FVector2D(.97f, 1.03f);
	int32 LastMech = -1, LastBody = -1, LastTail = -1, LastEmpty = -1, LastFoley = -1;
};
