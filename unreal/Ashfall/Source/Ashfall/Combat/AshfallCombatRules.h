// Engine-free combat rules: translation of the pure parts of Unity Scripts/Combat (WeaponBallistics, BermsBallistics,
// WeaponFeel, CombatFeel.cs [WeakPointMath, HitMarkerState, ImpulseState, ViewModelMotion, VitalityWarning], CombatVerbs,
// DroidThreat, Health, the static rules of FeralDroid, DroidWeakPoint, DroidBolt, DroidEncounter, SalvageCache, CombatAudio
// and VoiceLimiter, PlayerCombat.ComputePhysicalDamage) and the death-outside-Ward rules of BurnZones.
//
// SPACE: every FVector here is in UNITY space (metres, +Y up, +Z forward, left-handed), exactly as the C# and its Edit Mode
// tests. The world actors convert at their boundary (Core/AshfallUnitySpace.h). Times are seconds on a caller-supplied
// clock (C# Time.time), so the rules are deterministic in tests.
//
// API contract: this header was written first by the combat lead so the world actors (AshfallPlayerCombat, AshfallDroid,
// ...) can code against it; the rules engineer implements it in AshfallCombatRules.cpp and may ADD members, but must not
// rename or remove the ones below without updating port/NOTES-combat.md.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallCraftingCatalog.h"   // FAshfallWeaponStats

class FAshfallCharacterModel;

// ------------------------------------------------------------------------------------------------ WeaponBallistics
struct ASHFALL_API FAshfallWeaponBallistics
{
	static constexpr float EffectiveFraction = .6f;
	static constexpr float FalloffFloor = .35f;
	static constexpr float AimSpreadScale = .5f, HipSpreadScale = 1.f, MovingSpreadScale = 1.18f;
	static constexpr float MovingSpeed = .6f;
	static constexpr float SkillAccuracyPerPoint = .25f;
	static constexpr float MinArmourFraction = .2f;

	static float EffectiveRange(float Range);
	static float Falloff(float Distance, float Range);
	static float Accuracy(float WeaponAccuracy, float CharacterAccuracy, float Skill);
	static float Cone(float Spread, float Accuracy, bool bAiming, bool bMoving);
	static float HitChance(float ConeDegrees, float Distance, float TargetRadius);
	static float ArmourReduced(float Damage, float Armour, float Penetration);
	/** Empty string = C# null. */
	static FString SkillFor(const FString& WeaponId);
};

// ------------------------------------------------------------------------------------------------ BermsBallistics
enum class EAshfallRifleAmmo : uint8 { Standard = 0, AP = 1, EMP = 2 };

struct ASHFALL_API FAshfallBermsBallistics
{
	static const TCHAR* ChestArmourSlot;      // "armour_chest"
	static constexpr float ExposedRangedMultiplier = 1.35f;
	static constexpr float ExposedHitKickDegrees = 4.2f, ExposedHitSideKickDegrees = 2.4f, ExposedHitRecoverSeconds = .24f;
	static constexpr float ArmouredHitKickDegrees = 1.4f, ArmouredHitSideKickDegrees = .7f, ArmouredHitRecoverSeconds = .14f;
	static constexpr float Band1StartX = -58.3f, Band2StartX = -160.f, Band3StartX = -320.f;
	static constexpr float GunnerBoltDamage = 17.f, LancerBoltDamage = 30.f, PostSentinelBoltDamage = 24.f;
	static const TCHAR* AmmoStandardId;       // "ammo_rifle_standard"
	static const TCHAR* AmmoApId;             // "ammo_rifle_ap"
	static const TCHAR* AmmoEmpId;            // "ammo_rifle_emp"
	static constexpr float StandardDamageScale = 1.f, StandardArmourPenBonus = 0.f;
	static constexpr float ApDamageScale = 1.05f, ApArmourPenBonus = 10.f;
	static constexpr float EmpDamageScale = .9f, EmpArmourPenBonus = 2.f;
	static constexpr float EmpRoundStunSeconds = .75f, EmpRoundStripFraction = .35f, EmpRoundStripSeconds = 5.f;

	static bool HasChestArmour(const FAshfallCharacterModel* Character);
	static bool IsExposedToRanged(const FAshfallCharacterModel* Character);
	static float ComputeRangedPhysicalDamage(const FAshfallCharacterModel* Character, float Incoming);
	static int32 ThreatBandForX(float WorldX);
	static bool ShouldWarnUnarmouredBand2(float WorldX, const FAshfallCharacterModel* Character, bool bAlreadyWarned);
	static bool UsesBallisticAmmo(const FString& WeaponId);
	static FName ItemIdFor(EAshfallRifleAmmo Kind);
	static FString DisplayName(EAshfallRifleAmmo Kind);
	static FString ShortLabel(EAshfallRifleAmmo Kind);
	static float DamageScaleFor(EAshfallRifleAmmo Kind);
	static float ArmourPenBonusFor(EAshfallRifleAmmo Kind);
	static bool AppliesEmpStrip(EAshfallRifleAmmo Kind);
	static float ApplyEmpRoundStrip(float BaseArmour, EAshfallRifleAmmo Kind);
	/** QuantityOf unset = C# null. */
	static EAshfallRifleAmmo NextAmmo(EAshfallRifleAmmo Current, TFunction<int32(FName)> QuantityOf = nullptr);
	static EAshfallRifleAmmo ResolveActiveAmmo(EAshfallRifleAmmo Selected, TFunction<int32(FName)> QuantityOf, bool& bOutUsingStock);
	/** C# CombatHud.FormatAmmoHud (the HUD's ammo line). */
	static FString FormatAmmoHud(EAshfallRifleAmmo Kind, int32 Count);
};

// ------------------------------------------------------------------------------------------------ Player damage
struct ASHFALL_API FAshfallPlayerDamage
{
	/** C# PlayerCombat.ComputePhysicalDamage (null character = incoming unchanged). */
	static float ComputePhysicalDamage(const FAshfallCharacterModel* Character, float Incoming);
	/** C# PlayerCombat.ComputeRangedDamage. */
	static float ComputeRangedDamage(const FAshfallCharacterModel* Character, float Incoming);
};

// ------------------------------------------------------------------------------------------------ WeaponFeel
struct ASHFALL_API FAshfallWeaponFeel
{
	static constexpr float HalfLife = .22f, MaxHeat = .55f, TremorFrom = 1.f;
	static float Decay(float Heat, float Seconds);
	static float HeatAfterShot(float Heat, float SinceLast, float Growth);
	static float ScatterScale(float Heat);
	/** X = yaw, Y = pitch, degrees. */
	static FVector2D Sway(float T, float Amplitude);
	static float SideKick(float SideKick, float Random01, float RandomSign);
};

// ------------------------------------------------------------------------------------------------ CombatFeel.cs
struct ASHFALL_API FAshfallWeakPointMath
{
	static bool RayHitsSphere(const FVector& Origin, const FVector& Direction, const FVector& Centre, float Radius, float MaxDistance, float& OutDistance);
	static float AfterArmour(float Mitigated, float Multiplier);
	static float ChargeDamage(int32 Shots, float MitigatedPerHit, float Multiplier, float WeakShare);
};

enum class EAshfallHitMarkerKind : uint8 { None, Hit, Critical, Kill };

class ASHFALL_API FAshfallHitMarkerState
{
public:
	float HitSeconds = .14f, CriticalSeconds = .22f, KillSeconds = .38f;
	float PopScale = 1.35f;
	float FadeShare = .35f;
	EAshfallHitMarkerKind Kind() const { return KindValue; }
	float Started() const { return StartedValue; }
	float Until() const { return UntilValue; }
	int32 Hits() const { return HitCount; }
	int32 Criticals() const { return CriticalCount; }
	int32 Kills() const { return KillCount; }
	static int32 Rank(EAshfallHitMarkerKind K) { return (int32)K; }
	static EAshfallHitMarkerKind KindFor(bool bCritical, bool bKilled);
	float Seconds(EAshfallHitMarkerKind K) const;
	EAshfallHitMarkerKind Register(bool bCritical, bool bKilled, float Now);
	bool Visible(float Now) const;
	float Progress(float Now) const;
	float Opacity(float Now) const;
	float Scale(float Now, bool bReducedMotion) const;
	void Clear();
private:
	EAshfallHitMarkerKind KindValue = EAshfallHitMarkerKind::None;
	float StartedValue = -99.f, UntilValue = -99.f;
	int32 HitCount = 0, CriticalCount = 0, KillCount = 0;
};

enum class EAshfallCombatVerbKind : uint8 { Dodge, Shove, Emp, Overcharge };

class ASHFALL_API FAshfallImpulseState
{
public:
	float DecayPerSecond = 1.8f;
	float Trauma() const { return TraumaValue; }
	float Shake() const { return TraumaValue * TraumaValue; }
	void Add(float Amount);
	void Step(float DeltaTime);
	void Clear() { TraumaValue = 0.f; }
	static float Falloff(float Distance, float Radius);
	static float ForDamage(float Damage, float MaxHealth, float Floor, float PerVitality);
	static float ForVerb(EAshfallCombatVerbKind Kind, float Dodge, float Shove, float Emp, float Overcharge);
	static float Amplitude(float Shake, float SettingScale, bool bReducedMotion);
private:
	float TraumaValue = 0.f;
};

struct ASHFALL_API FAshfallViewModelMotion
{
	static float StrafeRoll(float LateralSpeed, float MaxSpeed, float MaxDegrees, float AimBlend, bool bReducedMotion);
	/** OutOffset metres, OutEuler degrees (Unity Euler x/y/z). */
	static void VerbPose(float DodgeBlend, float ShoveImpulse, float EmpImpulse, float OverchargeSurge, bool bOverchargeActive,
		float Time, float AimBlend, bool bReducedMotion, FVector& OutOffset, FVector& OutEuler);
};

struct ASHFALL_API FAshfallVitalityWarning
{
	static float Intensity(float Fraction, float Threshold);
	static float Pulse(float Intensity, float Time, float BeatsPerSecond, bool bReducedMotion);
};

// ------------------------------------------------------------------------------------------------ CombatVerbs
struct ASHFALL_API FAshfallCombatVerbs
{
	static constexpr float DodgeDuration = .22f, DodgeInvulnerableDuration = .18f, DodgeSpeed = 13.5f, DodgeCooldown = 1.4f, DodgeNanoCost = 12.f;
	static constexpr float ShoveRange = 2.8f, ShoveHalfAngle = 65.f, ShoveKnockback = 2.2f, ShoveStaggerSeconds = .85f, ShoveDamage = 12.f, ShoveCooldown = 1.2f;
	static constexpr float EmpNanoCost = 30.f, EmpCooldown = 9.f, EmpRadius = 7.5f, EmpCastRange = 32.f, EmpStunSeconds = 1.8f, EmpArmourStripFraction = .5f, EmpArmourStripSeconds = 8.f;
	static constexpr float SnareNanoCost = 18.f, SnareCooldown = 6.f, SnareRange = 32.f, SnareDuration = 6.f, SnareSpeedScale = 0.35f;
	static constexpr float OverchargeNanoCost = 25.f, OverchargeCooldown = 12.f, OverchargeDuration = 6.f, OverchargeEyeBonusSeconds = 2.f;
	static constexpr float OverchargeArmourPenBonus = 6.f, OverchargeFireIntervalScale = .8f, OverchargeDamageScale = 1.2f, EyeOverchargeWeakPointScale = 1.2f;
	static constexpr float NanoCastRegenDelay = 4.f;
	static constexpr float ShieldNanoCost = 30.f, ShieldCooldown = 8.f, ShieldDuration = 30.f, ShieldArmourBonus = 25.f, ShieldPhysicalResistBonus = .15f;
	static constexpr float HotNanoCost = 28.f, HotCooldown = 10.f, HotDuration = 12.f, HotTickInterval = 2.f, HotHealPerTick = 9.f;
	static constexpr float RepairNanoCost = 35.f, RepairCooldown = 12.f, RepairHealAmount = 35.f;
	static constexpr float SnareCastSeconds = 0.35f, EmpCastSeconds = 0.50f, OverchargeCastSeconds = 0.30f;
	static constexpr float ShieldCastSeconds = 0.45f, HotCastSeconds = 0.40f, RepairCastSeconds = 0.60f, MinNanoCastSeconds = 0.15f;

	/** Returns the warmup cast duration in seconds for a Lattice nano program, scaled by CpuSpeed. */
	static float NanoCastSeconds(const FString& ProgramId, float CpuSpeed = 1.f);

	/** Unity space: MoveInput x = right, y = forward. */
	static FVector DodgeDirection(const FVector2D& MoveInput, const FVector& ViewForward);
	static bool InShoveCone(const FVector& Origin, const FVector& Forward, const FVector& TargetPos, float Range = ShoveRange, float HalfAngle = ShoveHalfAngle);
	static bool InEmpRadius(const FVector& Origin, const FVector& TargetPos, float Radius = EmpRadius);
	static float StrippedArmour(float BaseArmour, float StripFraction);
	static float OverchargeSeconds(bool bHasEyeImplant);
	static float WeakPointRadiusScale(bool bOverchargeActive, bool bHasEyeImplant);
};

class ASHFALL_API FAshfallDodgeState
{
public:
	float ReadyAt() const { return ReadyAtValue; }
	const FVector& Direction() const { return DirectionValue; }
	bool Active(float Now) const { return Now < ActiveUntilValue; }
	bool Invulnerable(float Now) const { return Now < InvulnerableUntilValue; }
	float CooldownRemaining(float Now) const { return FMath::Max(0.f, ReadyAtValue - Now); }
	bool TryStart(float Now, const FVector& WorldDirection, float Duration = FAshfallCombatVerbs::DodgeDuration,
		float InvulnDuration = FAshfallCombatVerbs::DodgeInvulnerableDuration, float Cooldown = FAshfallCombatVerbs::DodgeCooldown);
	void Reset();
private:
	float ActiveUntilValue = -99.f, InvulnerableUntilValue = -99.f, ReadyAtValue = -99.f;
	FVector DirectionValue = FVector::ZeroVector;
};

/** Pure warmup cast state machine for Lattice nano programs. */
struct ASHFALL_API FAshfallNanoCastState
{
	FString ProgramId;
	float StartTime = -99.f;
	float Duration = 0.f;
	float EndTime = -99.f;

	void Start(const FString& InProgramId, float Now, float InDuration);
	void Reset();
	bool Active() const { return !ProgramId.IsEmpty(); }
	bool IsCasting(float Now) const { return Active() && Now < EndTime; }
	bool IsReadyToComplete(float Now) const { return Active() && Now >= EndTime; }
	float Progress(float Now) const;
	float Remaining(float Now) const { return Active() ? FMath::Max(0.f, EndTime - Now) : 0.f; }
	float TotalDuration() const { return Duration; }
	const FString& CurrentProgram() const { return ProgramId; }
};

// ------------------------------------------------------------------------------------------------ Health
/** C# Health (the component's logic). Point is Unity space. The caller supplies the clock. */
class ASHFALL_API FAshfallHealth
{
public:
	explicit FAshfallHealth(float InMax = 100.f) : Max(FMath::Max(1.f, InMax)), CurrentValue(FMath::Max(1.f, InMax)) {}
	float Max = 100.f;
	float RegenPerSecond = 0.f, RegenDelay = 5.f;
	float RegenCeiling = 1.f;
	bool bRegenPaused = false;
	float RegenScale = 1.f;
	float Current() const { return CurrentValue; }
	bool Alive() const { return CurrentValue > 0.f; }
	float Fraction() const { return CurrentValue / Max; }
	float LastDamageTime() const { return LastDamageTimeValue; }
	float LastDamageDealt() const { return LastDamageDealtValue; }
	/** Damaged(amount after armour and multiplier, point). */
	TMulticastDelegate<void(float, const FVector&)> Damaged;
	TMulticastDelegate<void()> Died;
	TFunction<float(float)> AdjustIncomingDamage;
	void SetDead() { CurrentValue = 0.f; }
	/** C# Update: passive regeneration. */
	void Tick(float Now, float DeltaSeconds);
	bool Damage(float Amount, const FVector& Point, float Now, float AfterMitigation = 1.f);
	void Drain(float Amount, float Floor);
	void Heal(float Amount);
	void SetMaximum(float Value);
	void SetCurrent(float Value);
	void Restore();
private:
	float CurrentValue = 100.f;
	float LastDamageTimeValue = -99.f;
	float LastDamageDealtValue = 0.f;
};

// ------------------------------------------------------------------------------------------------ Droids
enum class EAshfallDroidKind : uint8 { Walker = 0, Hover = 1, Wheeled = 2 };
enum class EAshfallDroidAttack : uint8 { Melee = 0, Ranged = 1 };
enum class EAshfallDroidState : uint8 { Idle, Alert, Chase, Windup, Recover, Stagger, Returning, Dead, Firing, LungeTell, Lunge };
enum class EAshfallThreatTier : uint8 { Easy, Normal, Danger };
enum class EAshfallEnemyCon : uint8 { Grey, Green, Orange, Red };

struct ASHFALL_API FAshfallDroidRules
{
	static constexpr float SightFovHalfAngle = 65.f;
	static constexpr float RearProximityRadius = 5.5f;
	static constexpr float CrouchSightScale = .65f;
	static constexpr float StealthSkillMaxReduction = .35f;

	static float MitigatedDamage(float Incoming, float Armour, float Penetration, float MinFraction);
	static bool StaggerReady(float Now, float LastStagger, float Immunity, float CriticalImmunity, bool bCritical);
	static bool LungeReaches(const FVector& Droid, const FVector& DashDir, const FVector& Player, float Radius, float Angle);
	static bool LungeReady(float Now, float ReadyAt, float PackAt, float Spacing, float Distance, float MinRange, float MaxRange);
	static float WeatherSightScale(float Visibility, float Floor);
	static float EffectiveSightRadius(float BaseSightRadius, bool bCrouching, float StealthSkill);
	static float DetectionRate(float Distance, float EffectiveSightRadius, float AngleDegrees, float RearRadius = RearProximityRadius, float FovHalfAngle = SightFovHalfAngle);
	static bool IsSlam(int32 Strike, int32 Every);
	static bool Staggers(float PoiseAfterHit, float Threshold);
};

struct ASHFALL_API FAshfallDroidWeakPointRules
{
	static constexpr float DefaultMultiplier = 1.5f, Level3Multiplier = 1.25f, ExpectedWeakShare = .25f;
	static float MultiplierFor(int32 Level);
	static float RadiusFor(EAshfallDroidKind Kind);
	// ---- added by the rules engineer: DroidWeakPoint's zone maths without a Transform (Unity space throughout).
	/** C# DroidWeakPoint.Centre: AnchorPosition + AnchorRotation * (Offset * RootScale). RootScale = |lossyScale.x| of the
	 * droid root (never a bone scale), floored at 0.01. AnchorRotation is a Unity quaternion (x,y,z,w components). */
	static FVector Centre(const FVector& AnchorPosition, const FQuat& AnchorRotation, const FVector& Offset, float RootScale);
	/** C# DroidWeakPoint.WorldRadius. */
	static float WorldRadius(float Radius, float RootScale);
	/** C# DroidWeakPoint.Test: the shot ray enters the zone before ReachDistance plus the depth tolerance. */
	static bool Test(const FVector& Origin, const FVector& Direction, float ReachDistance, const FVector& InCentre, float Radius,
		float DepthTolerance, float RootScale, float& OutDistance, float RadiusScale = 1.f);
};

struct ASHFALL_API FAshfallThreatEstimate
{
	EAshfallThreatTier Tier = EAshfallThreatTier::Normal;
	float EngagementRange = 0, DamagePerHit = 0, HitChance = 0, ShotsToKill = 0, PlayerTimeToKill = 0;
	float DroidDamagePerSecond = 0, DroidTimeToDown = 0, Ratio = 0, LevelFactor = 0, Threat = 0;
	FString ToString() const;
};

struct ASHFALL_API FAshfallDroidProfile
{
	int32 Level = 1; float Health = 0, Armour = 0;
	bool bRanged = false;
	float StrikeDamage = 0, WindupSeconds = 0, RecoverSeconds = 0;
	int32 SlamEvery = 0; float SlamDamage = 0, SlamWindupSeconds = 0, SlamRecoverSeconds = 0;
	float PreferredRange = 0, BoltDamage = 0, BurstInterval = 0, VolleyPauseMean = 0; int32 BurstCount = 0;
	/** Added: C# DroidProfile.From(FeralDroid, DroidThreat) from one record of Combat/droids.json ({feralDroid, health,
	 * droidThreat}); a missing droidThreat gives level 1 and no armour, as C#. */
	static FAshfallDroidProfile FromRecord(const TSharedPtr<class FJsonObject>& Record);
};

struct ASHFALL_API FAshfallPlayerProfile
{
	FAshfallWeaponStats Stats; float Health = 100, NanoRegenDelay = .6f; int32 Level = 1;
	/** Unset = incoming unchanged. */
	TFunction<float(float)> Mitigate;
};

struct ASHFALL_API FAshfallDroidThreat
{
	static constexpr int32 DefaultLevel = 1, DefaultExperience = 10;
	static constexpr float EasyBelow = .04f, DangerFrom = .25f, LevelStep = 1.5f, DangerExperienceScale = 1.75f;
	static constexpr float MeleeEngagementRange = 10.f, AimOverheadSeconds = .5f, BoltHitFraction = .7f, DroidHalfWidth = .35f;
	static EAshfallThreatTier TierFor(float Threat);
	static EAshfallEnemyCon ConFor(int32 EnemyLevel, int32 PlayerLevel, float Threat = -1.f);
	static FAshfallThreatEstimate Estimate(const FAshfallDroidProfile& Droid, const FAshfallPlayerProfile& Player);
	static int32 AwardFor(int32 Experience, EAshfallThreatTier Tier);
};

struct ASHFALL_API FAshfallDroidBoltRules
{
	static bool CanOwnerFire(bool bHasOwner, bool bActiveInHierarchy, bool bAlive, EAshfallDroidState State);
	static float SplashDamageAt(float Distance, float SplashRadius, float SplashDamage);
	static float SegmentToSegment(const FVector& P1, const FVector& Q1, const FVector& P2, const FVector& Q2, FVector& OutOnSecond);
};

struct ASHFALL_API FAshfallEncounterRules
{
	/** PackDelay: X = lo, Y = hi. */
	static float PackCallDelay(float Distance, float PackRadius, const FVector2D& PackDelay, float Jitter01, bool bHasLineOfSight);
	static float UnparkDistance(float ParkBeyond, float Hysteresis = 15.f);
	static bool ShouldReform(float RespawnSeconds, float SinceCleared, bool bAway, float AwayFor, float AwaySeconds);
};

struct ASHFALL_API FAshfallSalvageCacheRules
{
	/** C# SalvageCache.EvictionOrder: indices to retire so at most Keep remain (non-rare first, oldest first). */
	static TArray<int32> EvictionOrder(const TArray<TPair<float, bool>>& Caches, int32 Keep);
};

struct ASHFALL_API FAshfallTacticalRules
{
	static constexpr float SpotLockSeconds = 0.45f, FootSpotRangeM = 75.f, SensorSpotRangeM = 110.f, DroneSpotRangeM = 140.f;
	static constexpr float FootSpotCos = 0.985f, DroneSpotCos = 0.90f;
	static constexpr float HijackRangeBaseM = 28.f, HijackRangePerNano = 0.30f, HijackDurationBaseS = 22.f, HijackDurationPerNano = 0.35f;
	static constexpr float HijackCost = 28.f, HijackCooldown = 25.f, HijackOverloadRadiusM = 6.5f, HijackOverloadDamage = 175.f;
	static constexpr float SabotageMaxRangeM = 45.f, SabotageFuseSeconds = 3.5f, SabotageBlastRadiusM = 7.5f, SabotageBaseDamage = 185.f, SabotageEngDamagePerPoint = 0.015f, SabotageStunSeconds = 2.5f;
	static constexpr float DroneMaxRangeM = 160.f, DroneMaxAltitudeM = 45.f, DroneSpeedMps = 14.f, DroneBoostScale = 1.65f;
	static constexpr float LureRadiusM = 18.f, LureDurationSeconds = 10.f;

	static bool CanHijack(bool bOrganic, int32 Level, bool bAlive);
	static float HijackRange(float NanoSkill);
	static float HijackDuration(float NanoSkill, bool bUnalerted, int32 Level);
	static float SabotageDamage(float EngineeringSkill);
	static float SpotRange(bool bInDrone, bool bHasThreatSensor);
};

// ------------------------------------------------------------------------------------------------ CombatAudio
struct ASHFALL_API FAshfallCombatAudio
{
	/** C# CombatAudio.PickIndex: a random index in [0,Count) never equal to Last when Count > 1 (R1, R2 uniform 0..1; NaN tolerated). */
	static int32 PickIndex(int32 Count, int32 Last, float R1, float R2);
	/** X = volume, Y = pitch. */
	static FVector2D RollMix(float Speed, float FullSpeed, float IdleVolume, const FVector2D& Pitch);
	static float RolloffGain(float X, float Near);
	static TArray<float> GenerateVerbSamples(EAshfallCombatVerbKind Kind, int32 SampleRate = 22050);
};

/** C# VoiceLimiter: a shared voice budget (droids: 10 voices, 0.07 s same-clip window). */
class ASHFALL_API FAshfallVoiceLimiter
{
public:
	FAshfallVoiceLimiter(int32 InMaxVoices, float InSameClipWindow) : MaxVoices(InMaxVoices), SameClipWindow(InSameClipWindow) {}
	int32 MaxVoices; float SameClipWindow;
	static FAshfallVoiceLimiter& Droids();
	int32 Playing(float Now);
	bool TryAcquire(float Now, int32 Key, float Length, bool bEssential);
	void Clear() { PlayingList.Reset(); }
private:
	void Expire(float Now);
	struct FVoice { int32 Key; float Start; float End; };
	TArray<FVoice> PlayingList;
};
