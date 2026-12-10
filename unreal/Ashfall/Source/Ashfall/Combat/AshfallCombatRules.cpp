// Implementation of AshfallCombatRules.h: the engine-free combat rules, translated line by line from Unity Scripts/Combat
// (see the header for the list). Unity space throughout. Mathf helpers are re-created below with Unity's exact semantics
// (Lerp clamps t; RoundToInt rounds half to even; Vector3.Angle/normalized/ProjectOnPlane thresholds).
#include "Combat/AshfallCombatRules.h"

#include "Core/AshfallMath.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallWeaponLoadout.h"

#include <limits>

namespace AshfallCombatMath
{
	using AshfallMath::Clamp01;
	inline float Lerp(float A, float B, float T) { return AshfallMath::LerpClamped(A, B, T); }
	static float Dot(const FVector& A, const FVector& B) { return (float)FVector::DotProduct(A, B); }
	/** Vector3.normalized: zero below magnitude 1e-5. */
	static FVector Normalized(const FVector& V)
	{
		const double M = V.Size();
		return M > 1e-5 ? V / M : FVector::ZeroVector;
	}
	/** Vector3.Angle in degrees. */
	static float Angle(const FVector& From, const FVector& To)
	{
		const double Denominator = FMath::Sqrt(From.SizeSquared() * To.SizeSquared());
		if (Denominator < 1e-15)
		{
			return 0.f;
		}
		const double D = FMath::Clamp(FVector::DotProduct(From, To) / Denominator, -1.0, 1.0);
		return (float)FMath::RadiansToDegrees(FMath::Acos(D));
	}
}

using namespace AshfallCombatMath;

// ------------------------------------------------------------------------------------------------ WeaponBallistics
float FAshfallWeaponBallistics::EffectiveRange(float Range)
{
	return FMath::IsNaN(Range) ? 0.f : FMath::Max(0.f, Range) * EffectiveFraction;
}

float FAshfallWeaponBallistics::Falloff(float Distance, float Range)
{
	if (Range <= 0 || FMath::IsNaN(Range) || FMath::IsNaN(Distance)) return 0.f;
	const float Effective = Range * EffectiveFraction;
	if (Distance <= Effective) return 1.f;
	if (Distance >= Range) return FalloffFloor;
	return Lerp(1.f, FalloffFloor, (Distance - Effective) / (Range - Effective));
}

float FAshfallWeaponBallistics::Accuracy(float WeaponAccuracy, float CharacterAccuracy, float Skill)
{
	// Same rule, same constant (FAshfallWeaponStatPipeline::SkillAccuracyPerPoint == SkillAccuracyPerPoint).
	static_assert(FAshfallWeaponStatPipeline::SkillAccuracyPerPoint == SkillAccuracyPerPoint, "one skill accuracy constant");
	return FAshfallWeaponStatPipeline::Accuracy(WeaponAccuracy, CharacterAccuracy, Skill);
}

float FAshfallWeaponBallistics::Cone(float Spread, float InAccuracy, bool bAiming, bool bMoving)
{
	if (FMath::IsNaN(Spread) || FMath::IsNaN(InAccuracy)) return 0.f;
	return FMath::Max(0.f, Spread) * (1.f - Clamp01(InAccuracy / 100.f)) * (bAiming ? AimSpreadScale : HipSpreadScale) * (bMoving ? MovingSpreadScale : 1.f);
}

float FAshfallWeaponBallistics::HitChance(float ConeDegrees, float Distance, float TargetRadius)
{
	if (FMath::IsNaN(ConeDegrees) || FMath::IsNaN(Distance) || FMath::IsNaN(TargetRadius)) return 0.f;
	if (ConeDegrees <= 0 || Distance <= 0) return 1.f;
	if (TargetRadius <= 0) return 0.f;
	const float Scatter = Distance * FMath::Tan(FMath::Min(ConeDegrees, 89.9f) * (PI / 180.f));
	return Scatter <= TargetRadius ? 1.f : Clamp01(TargetRadius / Scatter);
}

float FAshfallWeaponBallistics::ArmourReduced(float Damage, float Armour, float Penetration)
{
	if (Damage <= 0 || FMath::IsNaN(Damage)) return 0.f;
	const float A = FMath::IsNaN(Armour) ? 0.f : FMath::Max(0.f, Armour);
	const float P = FMath::IsNaN(Penetration) ? 0.f : FMath::Max(0.f, Penetration);
	return FMath::Max(Damage * MinArmourFraction, Damage - FMath::Max(0.f, A - P));
}

FString FAshfallWeaponBallistics::SkillFor(const FString& WeaponId)
{
	// Identical needle list (pistol, rifle, shotgun, smg, heavyweapons, energyweapons) and lower-casing.
	return FAshfallWeaponStatPipeline::SkillFor(WeaponId);
}

// ------------------------------------------------------------------------------------------------ BermsBallistics
const TCHAR* FAshfallBermsBallistics::ChestArmourSlot = TEXT("armour_chest");
const TCHAR* FAshfallBermsBallistics::AmmoStandardId = TEXT("ammo_rifle_standard");
const TCHAR* FAshfallBermsBallistics::AmmoApId = TEXT("ammo_rifle_ap");
const TCHAR* FAshfallBermsBallistics::AmmoEmpId = TEXT("ammo_rifle_emp");

namespace
{
	const EAshfallRifleAmmo AllAmmoKinds[] = { EAshfallRifleAmmo::Standard, EAshfallRifleAmmo::AP, EAshfallRifleAmmo::EMP };
	constexpr int32 AmmoKindCount = 3;
}

bool FAshfallBermsBallistics::HasChestArmour(const FAshfallCharacterModel* Character)
{
	return Character != nullptr && !Character->Equipped(ChestArmourSlot).IsNone();
}

bool FAshfallBermsBallistics::IsExposedToRanged(const FAshfallCharacterModel* Character)
{
	return !HasChestArmour(Character);
}

float FAshfallBermsBallistics::ComputeRangedPhysicalDamage(const FAshfallCharacterModel* Character, float Incoming)
{
	if (Incoming <= 0 || FMath::IsNaN(Incoming)) return 0.f;
	if (!Character) return Incoming;
	const float Scaled = HasChestArmour(Character) ? Incoming : Incoming * ExposedRangedMultiplier;
	return FAshfallPlayerDamage::ComputePhysicalDamage(Character, Scaled);
}

int32 FAshfallBermsBallistics::ThreatBandForX(float WorldX)
{
	if (FMath::IsNaN(WorldX) || WorldX >= Band1StartX) return 0;
	if (WorldX > Band2StartX) return 1;
	if (WorldX > Band3StartX) return 2;
	return 3;
}

bool FAshfallBermsBallistics::ShouldWarnUnarmouredBand2(float WorldX, const FAshfallCharacterModel* Character, bool bAlreadyWarned)
{
	return !bAlreadyWarned && !FMath::IsNaN(WorldX) && WorldX <= Band2StartX && IsExposedToRanged(Character);
}

bool FAshfallBermsBallistics::UsesBallisticAmmo(const FString& WeaponId)
{
	if (WeaponId.IsEmpty()) return false;
	const FString Id = WeaponId.ToLower();
	if (Id.Contains(TEXT("pistol"), ESearchCase::CaseSensitive) || Id.Contains(TEXT("nano"), ESearchCase::CaseSensitive)) return false;
	return Id.Equals(TEXT("weapon_field_rifle"), ESearchCase::CaseSensitive) || Id.Contains(TEXT("rifle"), ESearchCase::CaseSensitive);
}

FName FAshfallBermsBallistics::ItemIdFor(EAshfallRifleAmmo Kind)
{
	switch (Kind)
	{
	case EAshfallRifleAmmo::AP: return FName(AmmoApId);
	case EAshfallRifleAmmo::EMP: return FName(AmmoEmpId);
	default: return FName(AmmoStandardId);
	}
}

FString FAshfallBermsBallistics::DisplayName(EAshfallRifleAmmo Kind)
{
	switch (Kind)
	{
	case EAshfallRifleAmmo::AP: return TEXT("AP Rounds");
	case EAshfallRifleAmmo::EMP: return TEXT("EMP Rounds");
	default: return TEXT("Standard Slugs");
	}
}

FString FAshfallBermsBallistics::ShortLabel(EAshfallRifleAmmo Kind)
{
	switch (Kind)
	{
	case EAshfallRifleAmmo::AP: return TEXT("AP");
	case EAshfallRifleAmmo::EMP: return TEXT("EMP");
	default: return TEXT("STD");
	}
}

float FAshfallBermsBallistics::DamageScaleFor(EAshfallRifleAmmo Kind)
{
	switch (Kind)
	{
	case EAshfallRifleAmmo::AP: return ApDamageScale;
	case EAshfallRifleAmmo::EMP: return EmpDamageScale;
	default: return StandardDamageScale;
	}
}

float FAshfallBermsBallistics::ArmourPenBonusFor(EAshfallRifleAmmo Kind)
{
	switch (Kind)
	{
	case EAshfallRifleAmmo::AP: return ApArmourPenBonus;
	case EAshfallRifleAmmo::EMP: return EmpArmourPenBonus;
	default: return StandardArmourPenBonus;
	}
}

bool FAshfallBermsBallistics::AppliesEmpStrip(EAshfallRifleAmmo Kind)
{
	return Kind == EAshfallRifleAmmo::EMP;
}

float FAshfallBermsBallistics::ApplyEmpRoundStrip(float BaseArmour, EAshfallRifleAmmo Kind)
{
	return AppliesEmpStrip(Kind) ? FAshfallCombatVerbs::StrippedArmour(BaseArmour, EmpRoundStripFraction)
		: FMath::Max(0.f, FMath::IsNaN(BaseArmour) ? 0.f : BaseArmour);
}

EAshfallRifleAmmo FAshfallBermsBallistics::NextAmmo(EAshfallRifleAmmo Current, TFunction<int32(FName)> QuantityOf)
{
	int32 Index = (int32)Current;
	if (Index < 0 || Index >= AmmoKindCount) Index = 0;
	if (QuantityOf)
	{
		bool bAnyStocked = false;
		for (int32 I = 0; I < AmmoKindCount; ++I)
		{
			if (QuantityOf(ItemIdFor(AllAmmoKinds[I])) > 0) { bAnyStocked = true; break; }
		}
		if (bAnyStocked)
		{
			for (int32 Step = 1; Step <= AmmoKindCount; ++Step)
			{
				const EAshfallRifleAmmo Candidate = AllAmmoKinds[(Index + Step) % AmmoKindCount];
				if (QuantityOf(ItemIdFor(Candidate)) > 0) return Candidate;
			}
		}
	}
	return AllAmmoKinds[(Index + 1) % AmmoKindCount];
}

EAshfallRifleAmmo FAshfallBermsBallistics::ResolveActiveAmmo(EAshfallRifleAmmo Selected, TFunction<int32(FName)> QuantityOf, bool& bOutUsingStock)
{
	if (!QuantityOf)
	{
		bOutUsingStock = false;
		return EAshfallRifleAmmo::Standard;
	}
	if (QuantityOf(ItemIdFor(Selected)) > 0)
	{
		bOutUsingStock = true;
		return Selected;
	}
	for (int32 I = 0; I < AmmoKindCount; ++I)
	{
		if (QuantityOf(ItemIdFor(AllAmmoKinds[I])) > 0)
		{
			bOutUsingStock = true;
			return AllAmmoKinds[I];
		}
	}
	bOutUsingStock = false;
	return EAshfallRifleAmmo::Standard;
}

FString FAshfallBermsBallistics::FormatAmmoHud(EAshfallRifleAmmo Kind, int32 Count)
{
	return Count > 0 ? FString::Printf(TEXT("T Ammo · %s (%d)"), *ShortLabel(Kind), Count)
		: FString::Printf(TEXT("T Ammo · %s (0 · fallback)"), *ShortLabel(Kind));
}

// ------------------------------------------------------------------------------------------------ Player damage
float FAshfallPlayerDamage::ComputePhysicalDamage(const FAshfallCharacterModel* Character, float Incoming)
{
	if (!Character) return Incoming;
	const float Armour = FMath::Max(0.f, Character->Stat(TEXT("armour")));
	const float Absorbed = Armour * FMath::Max(0.f, Character->Data().ArmourAbsorptionPerPoint);
	const float Resistance = Clamp01(Character->Stat(TEXT("physicalResistance")));
	const float Hit = FMath::Max(0.f, Incoming);
	return FMath::Max(Hit * Clamp01(Character->Data().ArmourMinFraction), Hit * (1.f - Resistance) - Absorbed);
}

float FAshfallPlayerDamage::ComputeRangedDamage(const FAshfallCharacterModel* Character, float Incoming)
{
	return FAshfallBermsBallistics::ComputeRangedPhysicalDamage(Character, Incoming);
}

// ------------------------------------------------------------------------------------------------ WeaponFeel
float FAshfallWeaponFeel::Decay(float Heat, float Seconds)
{
	return Heat <= 0 ? 0.f : Heat * FMath::Pow(.5f, FMath::Max(0.f, Seconds) / HalfLife);
}

float FAshfallWeaponFeel::HeatAfterShot(float Heat, float SinceLast, float Growth)
{
	return FMath::Min(MaxHeat, Decay(Heat, SinceLast) + FMath::Max(0.f, Growth));
}

float FAshfallWeaponFeel::ScatterScale(float Heat)
{
	return 1.f + FMath::Clamp(Heat, 0.f, MaxHeat);
}

FVector2D FAshfallWeaponFeel::Sway(float T, float Amplitude)
{
	if (Amplitude <= 0) return FVector2D::ZeroVector;
	constexpr float W = 1.96f;
	const float EightX = FMath::Sin(W * T), EightY = FMath::Sin(2.f * W * T) * .5f;
	float Tremor = Clamp01(Amplitude / TremorFrom);
	Tremor *= Tremor;
	const float ShakeX = (FMath::Sin(T * 23.1f) + .6f * FMath::Sin(T * 37.7f + 1.3f)) * .06f * Tremor;
	const float ShakeY = (FMath::Sin(T * 19.3f + .7f) + .6f * FMath::Sin(T * 41.9f)) * .06f * Tremor;
	return FVector2D((EightX + ShakeX) * Amplitude, (EightY + ShakeY) * Amplitude);
}

float FAshfallWeaponFeel::SideKick(float InSideKick, float Random01, float RandomSign)
{
	return InSideKick <= 0 ? 0.f : InSideKick * Lerp(.6f, 1.f, Clamp01(Random01)) * (RandomSign < .5f ? -1.f : 1.f);
}

// ------------------------------------------------------------------------------------------------ WeakPointMath
bool FAshfallWeakPointMath::RayHitsSphere(const FVector& Origin, const FVector& Direction, const FVector& Centre, float Radius, float MaxDistance, float& OutDistance)
{
	OutDistance = -1.f;
	if (Radius <= 0 || MaxDistance < 0 || Direction.SizeSquared() < 1e-10) return false;
	const FVector Dir = Normalized(Direction);
	const FVector ToCentre = Centre - Origin;
	const float Along = Dot(ToCentre, Dir);
	const float MissSq = (float)ToCentre.SizeSquared() - Along * Along;
	const float RSq = Radius * Radius;
	if (MissSq > RSq) return false;
	const float Half = FMath::Sqrt(RSq - MissSq);
	const float Exit = Along + Half;
	if (Exit < 0) return false;
	OutDistance = FMath::Max(0.f, Along - Half);
	return OutDistance <= MaxDistance;
}

float FAshfallWeakPointMath::AfterArmour(float Mitigated, float Multiplier)
{
	return FMath::Max(0.f, Mitigated) * FMath::Max(1.f, Multiplier);
}

float FAshfallWeakPointMath::ChargeDamage(int32 Shots, float MitigatedPerHit, float Multiplier, float WeakShare)
{
	const float Share = Clamp01(WeakShare);
	return FMath::Max(0, Shots) * FMath::Max(0.f, MitigatedPerHit) * ((1.f - Share) + Share * FMath::Max(1.f, Multiplier));
}

// ------------------------------------------------------------------------------------------------ HitMarkerState
EAshfallHitMarkerKind FAshfallHitMarkerState::KindFor(bool bCritical, bool bKilled)
{
	return bKilled ? EAshfallHitMarkerKind::Kill : bCritical ? EAshfallHitMarkerKind::Critical : EAshfallHitMarkerKind::Hit;
}

float FAshfallHitMarkerState::Seconds(EAshfallHitMarkerKind K) const
{
	return K == EAshfallHitMarkerKind::Kill ? KillSeconds : K == EAshfallHitMarkerKind::Critical ? CriticalSeconds : K == EAshfallHitMarkerKind::Hit ? HitSeconds : 0.f;
}

EAshfallHitMarkerKind FAshfallHitMarkerState::Register(bool bCritical, bool bKilled, float Now)
{
	const EAshfallHitMarkerKind K = KindFor(bCritical, bKilled);
	if (K == EAshfallHitMarkerKind::Kill) KillCount++;
	else if (K == EAshfallHitMarkerKind::Critical) CriticalCount++;
	else HitCount++;
	if (Visible(Now) && Rank(KindValue) > Rank(K))
	{
		UntilValue = FMath::Max(UntilValue, Now + Seconds(K));
		return KindValue;
	}
	KindValue = K;
	StartedValue = Now;
	UntilValue = Now + Seconds(K);
	return KindValue;
}

bool FAshfallHitMarkerState::Visible(float Now) const
{
	return KindValue != EAshfallHitMarkerKind::None && Now < UntilValue;
}

float FAshfallHitMarkerState::Progress(float Now) const
{
	return UntilValue > StartedValue ? Clamp01((Now - StartedValue) / (UntilValue - StartedValue)) : 1.f;
}

float FAshfallHitMarkerState::Opacity(float Now) const
{
	if (!Visible(Now)) return 0.f;
	const float P = Progress(Now), FadeFrom = 1.f - Clamp01(FadeShare);
	return P <= FadeFrom ? 1.f : Clamp01((1.f - P) / FMath::Max(1e-4f, 1.f - FadeFrom));
}

float FAshfallHitMarkerState::Scale(float Now, bool bReducedMotion) const
{
	if (!Visible(Now) || bReducedMotion || KindValue == EAshfallHitMarkerKind::Hit) return 1.f;
	const float T = Clamp01((Now - StartedValue) / .1f);
	return Lerp(PopScale, 1.f, 1.f - (1.f - T) * (1.f - T));
}

void FAshfallHitMarkerState::Clear()
{
	KindValue = EAshfallHitMarkerKind::None;
	UntilValue = -99.f;
}

// ------------------------------------------------------------------------------------------------ ImpulseState
void FAshfallImpulseState::Add(float Amount)
{
	if (Amount > 0 && !FMath::IsNaN(Amount)) TraumaValue = Clamp01(TraumaValue + Amount);
}

void FAshfallImpulseState::Step(float DeltaTime)
{
	if (DeltaTime > 0) TraumaValue = FMath::Max(0.f, TraumaValue - DecayPerSecond * DeltaTime);
}

float FAshfallImpulseState::Falloff(float Distance, float Radius)
{
	if (Radius <= 0) return 0.f;
	const float F = 1.f - Clamp01(Distance / Radius);
	return F * F;
}

float FAshfallImpulseState::ForDamage(float Damage, float MaxHealth, float Floor, float PerVitality)
{
	if (Damage <= 0 || FMath::IsNaN(Damage)) return 0.f;
	return Clamp01(Floor + PerVitality * Damage / FMath::Max(1.f, MaxHealth));
}

float FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind Kind, float Dodge, float Shove, float Emp, float Overcharge)
{
	const float Raw = Kind == EAshfallCombatVerbKind::Dodge ? Dodge : Kind == EAshfallCombatVerbKind::Shove ? Shove : Kind == EAshfallCombatVerbKind::Emp ? Emp : Overcharge;
	return FMath::IsNaN(Raw) || Raw <= 0 ? 0.f : Clamp01(Raw);
}

float FAshfallImpulseState::Amplitude(float Shake, float SettingScale, bool bReducedMotion)
{
	return bReducedMotion ? 0.f : Clamp01(Shake) * Clamp01(SettingScale);
}

// ------------------------------------------------------------------------------------------------ ViewModelMotion
float FAshfallViewModelMotion::StrafeRoll(float LateralSpeed, float MaxSpeed, float MaxDegrees, float AimBlend, bool bReducedMotion)
{
	if (bReducedMotion || MaxSpeed <= 0 || MaxDegrees <= 0 || FMath::IsNaN(LateralSpeed)) return 0.f;
	const float Norm = FMath::Clamp(LateralSpeed / MaxSpeed, -1.f, 1.f);
	const float AimScale = 1.f - Clamp01(AimBlend) * .7f;
	return -Norm * MaxDegrees * AimScale;
}

namespace
{
	float Smooth(float Value)
	{
		if (FMath::IsNaN(Value) || Value <= 0) return 0.f;
		const float T = Clamp01(Value);
		return T * T * (3.f - 2.f * T);
	}
}

void FAshfallViewModelMotion::VerbPose(float DodgeBlend, float ShoveImpulse, float EmpImpulse, float OverchargeSurge, bool bOverchargeActive,
	float Time, float AimBlend, bool bReducedMotion, FVector& OutOffset, FVector& OutEuler)
{
	OutOffset = FVector::ZeroVector;
	OutEuler = FVector::ZeroVector;
	const float Aim = Clamp01(AimBlend);
	if (bReducedMotion)
	{
		if (bOverchargeActive) OutOffset.Y = .004f * (1.f - Aim * .5f);
		return;
	}
	const float D = Smooth(DodgeBlend) * (1.f - Aim * .5f);
	if (D > 0)
	{
		OutOffset += FVector(0, -.028f, -.03f) * D;
		OutEuler += FVector(4.f, 0, -6.5f) * D;
	}
	const float S = Smooth(ShoveImpulse);
	if (S > 0)
	{
		OutOffset += FVector(-.025f, .01f, .11f) * S;
		OutEuler += FVector(-6.f, -10.f, 12.f) * S;
	}
	const float E = Smooth(EmpImpulse);
	if (E > 0)
	{
		OutOffset += FVector(0, -.022f, -.025f) * E;
		OutEuler += FVector(5.5f, 0, -3.5f) * E;
	}
	const float O = Smooth(OverchargeSurge);
	if (O > 0)
	{
		OutOffset += FVector(0, .018f, -.015f) * O;
		OutEuler += FVector(-4.5f, 0, 2.5f) * O;
	}
	if (bOverchargeActive)
	{
		const float HumScale = 1.f - Aim * .65f;
		OutOffset.X += FMath::Sin(Time * 42.f) * .0008f * HumScale;
		OutOffset.Y += (.004f + FMath::Cos(Time * 37.f) * .0006f) * HumScale;
	}
}

// ------------------------------------------------------------------------------------------------ VitalityWarning
float FAshfallVitalityWarning::Intensity(float Fraction, float Threshold)
{
	if (Threshold <= 0 || FMath::IsNaN(Fraction) || Fraction >= Threshold) return 0.f;
	return Clamp01(1.f - FMath::Max(0.f, Fraction) / Threshold);
}

float FAshfallVitalityWarning::Pulse(float InIntensity, float Time, float BeatsPerSecond, bool bReducedMotion)
{
	if (InIntensity <= 0) return 0.f;
	if (bReducedMotion) return InIntensity * .8f;
	const float Beat = .5f + .5f * FMath::Sin(Time * BeatsPerSecond * PI * 2.f);
	return InIntensity * Lerp(.6f, 1.f, Beat);
}

// ------------------------------------------------------------------------------------------------ CombatVerbs
float FAshfallCombatVerbs::NanoCastSeconds(const FString& ProgramId, float CpuSpeed)
{
	float Base = 0.f;
	if (ProgramId == FAshfallLatticeModel::NanoSnare) Base = SnareCastSeconds;
	else if (ProgramId == FAshfallLatticeModel::EmpPulse) Base = EmpCastSeconds;
	else if (ProgramId == FAshfallLatticeModel::NanoOvercharge) Base = OverchargeCastSeconds;
	else if (ProgramId == FAshfallLatticeModel::NanoAegis) Base = ShieldCastSeconds;
	else if (ProgramId == FAshfallLatticeModel::NanoMend) Base = HotCastSeconds;
	else if (ProgramId == FAshfallLatticeModel::NanoRepair) Base = RepairCastSeconds;
	if (Base <= 0.f) return 0.f;
	return FMath::Max(MinNanoCastSeconds, Base / FMath::Max(1.f, CpuSpeed));
}

FVector FAshfallCombatVerbs::DodgeDirection(const FVector2D& MoveInput, const FVector& ViewForward)
{
	// Vector3.ProjectOnPlane(viewForward, up): drop the Y component.
	FVector Fwd(ViewForward.X, 0.0, ViewForward.Z);
	if (Fwd.SizeSquared() < 1e-4) Fwd = FVector(0, 0, 1);
	else Fwd = Normalized(Fwd);
	const FVector Right = FVector::CrossProduct(FVector(0, 1, 0), Fwd);   // Vector3.Cross(up, fwd)
	if (MoveInput.SizeSquared() > 1e-3)
	{
		const FVector Dir = Fwd * MoveInput.Y + Right * MoveInput.X;
		if (Dir.SizeSquared() > 1e-4) return Normalized(Dir);
	}
	return -Fwd;
}

bool FAshfallCombatVerbs::InShoveCone(const FVector& Origin, const FVector& Forward, const FVector& TargetPos, float Range, float HalfAngle)
{
	FVector FlatTo = TargetPos - Origin;
	FlatTo.Y = 0;
	const float Dist = (float)FlatTo.Size();
	if (Dist > Range) return false;
	if (Dist < .25f) return true;
	FVector FlatFwd = Forward;
	FlatFwd.Y = 0;
	if (FlatFwd.SizeSquared() < 1e-4) return true;
	return Angle(Normalized(FlatFwd), FlatTo / Dist) <= HalfAngle;
}

bool FAshfallCombatVerbs::InEmpRadius(const FVector& Origin, const FVector& TargetPos, float Radius)
{
	FVector Flat = TargetPos - Origin;
	Flat.Y = 0;
	return Flat.SizeSquared() <= (double)Radius * Radius;
}

float FAshfallCombatVerbs::StrippedArmour(float BaseArmour, float StripFraction)
{
	return FMath::Max(0.f, BaseArmour * (1.f - Clamp01(StripFraction)));
}

float FAshfallCombatVerbs::OverchargeSeconds(bool bHasEyeImplant)
{
	return OverchargeDuration + (bHasEyeImplant ? OverchargeEyeBonusSeconds : 0.f);
}

float FAshfallCombatVerbs::WeakPointRadiusScale(bool bOverchargeActive, bool bHasEyeImplant)
{
	return bOverchargeActive && bHasEyeImplant ? EyeOverchargeWeakPointScale : 1.f;
}

bool FAshfallDodgeState::TryStart(float Now, const FVector& WorldDirection, float Duration, float InvulnDuration, float Cooldown)
{
	if (Now < ReadyAtValue || Now < ActiveUntilValue) return false;
	const FVector Flat(WorldDirection.X, 0.0, WorldDirection.Z);
	if (Flat.SizeSquared() < 1e-4) return false;
	DirectionValue = Normalized(Flat);
	ActiveUntilValue = Now + FMath::Max(.05f, Duration);
	InvulnerableUntilValue = Now + FMath::Clamp(InvulnDuration, 0.f, Duration);
	ReadyAtValue = Now + FMath::Max(Duration, Cooldown);
	return true;
}

void FAshfallDodgeState::Reset()
{
	ActiveUntilValue = -99.f;
	InvulnerableUntilValue = -99.f;
	ReadyAtValue = -99.f;
	DirectionValue = FVector::ZeroVector;
}

void FAshfallNanoCastState::Start(const FString& InProgramId, float Now, float InDuration)
{
	ProgramId = InProgramId;
	StartTime = Now;
	Duration = FMath::Max(0.f, InDuration);
	EndTime = Now + Duration;
}

void FAshfallNanoCastState::Reset()
{
	ProgramId.Reset();
	StartTime = -99.f;
	Duration = 0.f;
	EndTime = -99.f;
}

float FAshfallNanoCastState::Progress(float Now) const
{
	if (!Active()) return 0.f;
	if (Duration <= 1e-5f) return 1.f;
	return Clamp01((Now - StartTime) / Duration);
}

// ------------------------------------------------------------------------------------------------ Health
void FAshfallHealth::Tick(float Now, float DeltaSeconds)
{
	if (bRegenPaused) return;
	const float Top = Max * Clamp01(RegenCeiling);
	if (Alive() && RegenPerSecond > 0 && CurrentValue < Top && Now - LastDamageTimeValue > RegenDelay)
	{
		CurrentValue = FMath::Min(Top, CurrentValue + RegenPerSecond * Clamp01(RegenScale) * DeltaSeconds);
	}
}

bool FAshfallHealth::Damage(float Amount, const FVector& Point, float Now, float AfterMitigation)
{
	if (!Alive() || Amount <= 0) return false;
	if (AdjustIncomingDamage) Amount = FMath::Max(0.f, AdjustIncomingDamage(Amount));
	if (Amount <= 0) return true;
	Amount = FAshfallWeakPointMath::AfterArmour(Amount, AfterMitigation);
	LastDamageDealtValue = FMath::Min(Amount, CurrentValue);
	CurrentValue = FMath::Max(0.f, CurrentValue - Amount);
	LastDamageTimeValue = Now;
	Damaged.Broadcast(Amount, Point);
	if (CurrentValue <= 0) Died.Broadcast();
	return true;
}

void FAshfallHealth::Drain(float Amount, float Floor)
{
	if (!Alive() || !(Amount > 0)) return;
	const float Bottom = FMath::Max(1.f, Floor);
	if (CurrentValue <= Bottom) return;
	CurrentValue = FMath::Max(Bottom, CurrentValue - Amount);
}

void FAshfallHealth::Heal(float Amount)
{
	if (Alive() && Amount > 0) CurrentValue = FMath::Min(Max, CurrentValue + Amount);
}

void FAshfallHealth::SetMaximum(float Value)
{
	const float Fraction = Max > 0 ? CurrentValue / Max : 1.f;
	Max = FMath::Max(1.f, Value);
	CurrentValue = FMath::Clamp(Max * Fraction, 0.f, Max);
}

void FAshfallHealth::SetCurrent(float Value)
{
	if (!FMath::IsNaN(Value)) CurrentValue = FMath::Clamp(Value, 1.f, Max);
}

void FAshfallHealth::Restore()
{
	CurrentValue = Max;
	LastDamageTimeValue = -99.f;
}

// ------------------------------------------------------------------------------------------------ Droid rules
float FAshfallDroidRules::MitigatedDamage(float Incoming, float Armour, float Penetration, float MinFraction)
{
	return FMath::Max(Incoming * Clamp01(MinFraction), Incoming - FMath::Max(0.f, Armour - FMath::Max(0.f, Penetration)));
}

bool FAshfallDroidRules::StaggerReady(float Now, float LastStagger, float Immunity, float CriticalImmunity, bool bCritical)
{
	return Now >= LastStagger + (bCritical ? FMath::Min(Immunity, CriticalImmunity) : Immunity);
}

bool FAshfallDroidRules::LungeReaches(const FVector& Droid, const FVector& DashDir, const FVector& Player, float Radius, float InAngle)
{
	FVector To = Player - Droid;
	To.Y = 0;
	FVector Dash = DashDir;
	Dash.Y = 0;
	if (To.Size() > Radius) return false;
	if (To.SizeSquared() < .0025 || Dash.SizeSquared() < 1e-6) return true;
	return Angle(Dash, To) <= InAngle;
}

bool FAshfallDroidRules::LungeReady(float Now, float ReadyAt, float PackAt, float Spacing, float Distance, float MinRange, float MaxRange)
{
	return Now >= ReadyAt && Now >= PackAt + Spacing && Distance >= MinRange && Distance <= MaxRange;
}

float FAshfallDroidRules::WeatherSightScale(float Visibility, float Floor)
{
	return FMath::Clamp(FMath::Max(Clamp01(Floor), Visibility), 0.f, 1.f);
}

float FAshfallDroidRules::EffectiveSightRadius(float BaseSightRadius, bool bCrouching, float StealthSkill)
{
	if (BaseSightRadius <= 0.f || FMath::IsNaN(BaseSightRadius)) return 0.f;
	const float Skill = FMath::IsNaN(StealthSkill) ? 0.f : FMath::Max(0.f, StealthSkill);
	const float StealthScale = 1.f - FMath::Clamp(Skill * 0.007f, 0.f, StealthSkillMaxReduction);
	const float CrouchScale = bCrouching ? CrouchSightScale : 1.f;
	return FMath::Max(0.f, BaseSightRadius * StealthScale * CrouchScale);
}

float FAshfallDroidRules::DetectionRate(float Distance, float EffectiveSightRadius, float AngleDegrees, float RearRadius, float FovHalfAngle)
{
	if (FMath::IsNaN(Distance) || FMath::IsNaN(EffectiveSightRadius) || FMath::IsNaN(AngleDegrees)
		|| Distance < 0.f || EffectiveSightRadius <= 0.f || Distance > EffectiveSightRadius)
	{
		return 0.f;
	}
	if (Distance <= 3.5f)
	{
		return 3.5f;
	}
	if (AngleDegrees <= FovHalfAngle)
	{
		return Lerp(1.0f, 2.2f, 1.f - Clamp01(Distance / EffectiveSightRadius));
	}
	if (Distance <= RearRadius)
	{
		return 0.9f;
	}
	return 0.f;
}

bool FAshfallDroidRules::IsSlam(int32 Strike, int32 Every)
{
	return Every > 0 && Strike > 0 && Strike % Every == 0;
}

bool FAshfallDroidRules::Staggers(float PoiseAfterHit, float Threshold)
{
	return PoiseAfterHit >= Threshold;
}

float FAshfallDroidWeakPointRules::MultiplierFor(int32 Level)
{
	return Level >= 3 ? Level3Multiplier : DefaultMultiplier;
}

float FAshfallDroidWeakPointRules::RadiusFor(EAshfallDroidKind Kind)
{
	return Kind == EAshfallDroidKind::Hover ? .16f : Kind == EAshfallDroidKind::Wheeled ? .21f : .19f;
}

FVector FAshfallDroidWeakPointRules::Centre(const FVector& AnchorPosition, const FQuat& AnchorRotation, const FVector& Offset, float RootScale)
{
	const float Scale = FMath::Max(.01f, FMath::Abs(RootScale));
	return AnchorPosition + AnchorRotation.RotateVector(Offset * Scale);
}

float FAshfallDroidWeakPointRules::WorldRadius(float Radius, float RootScale)
{
	return Radius * FMath::Max(.01f, FMath::Abs(RootScale));
}

bool FAshfallDroidWeakPointRules::Test(const FVector& Origin, const FVector& Direction, float ReachDistance, const FVector& InCentre, float Radius,
	float DepthTolerance, float RootScale, float& OutDistance, float RadiusScale)
{
	const float Scale = FMath::Max(.01f, FMath::Abs(RootScale));
	return FAshfallWeakPointMath::RayHitsSphere(Origin, Direction, InCentre, WorldRadius(Radius, RootScale) * FMath::Max(.1f, RadiusScale),
		FMath::Max(0.f, ReachDistance) + DepthTolerance * Scale, OutDistance);
}

// ------------------------------------------------------------------------------------------------ DroidThreat
namespace
{
	/** C# float formatting: Decimals digits, trailing zeros trimmed when bTrim ("0.#"); infinity as C# Mono ("Infinity"). */
	FString Num(float V, int32 Decimals, bool bTrim)
	{
		if (FMath::IsNaN(V)) return TEXT("NaN");
		if (!FMath::IsFinite(V)) return V > 0 ? TEXT("Infinity") : TEXT("-Infinity");
		FString S = FString::Printf(TEXT("%.*f"), Decimals, V);
		if (bTrim && S.Contains(TEXT(".")))
		{
			while (S.EndsWith(TEXT("0"))) S.LeftChopInline(1);
			if (S.EndsWith(TEXT("."))) S.LeftChopInline(1);
		}
		return S;
	}

	const TCHAR* TierName(EAshfallThreatTier Tier)
	{
		switch (Tier)
		{
		case EAshfallThreatTier::Easy: return TEXT("Easy");
		case EAshfallThreatTier::Danger: return TEXT("Danger");
		default: return TEXT("Normal");
		}
	}
}

FString FAshfallThreatEstimate::ToString() const
{
	return FString::Printf(TEXT("%s: engage %s m, %s/hit × %s hit, %s shots, TTK %s s; droid %s dps, TTD %s s; ratio %s × level %s = %s"),
		TierName(Tier), *Num(EngagementRange, 1, true), *Num(DamagePerHit, 1, true), *Num(HitChance, 2, false), *Num(ShotsToKill, 1, true),
		*Num(PlayerTimeToKill, 2, false), *Num(DroidDamagePerSecond, 1, false), *Num(DroidTimeToDown, 1, false), *Num(Ratio, 3, false),
		*Num(LevelFactor, 2, false), *Num(Threat, 3, false));
}

FAshfallDroidProfile FAshfallDroidProfile::FromRecord(const TSharedPtr<FJsonObject>& Record)
{
	FAshfallDroidProfile P;
	if (!Record.IsValid()) return P;
	const TSharedPtr<FJsonObject> D = AshfallJson::GetObject(Record, TEXT("feralDroid"));
	const TSharedPtr<FJsonObject> H = AshfallJson::GetObject(Record, TEXT("health"));
	const TSharedPtr<FJsonObject> T = AshfallJson::GetObject(Record, TEXT("droidThreat"));
	P.Level = T.IsValid() ? AshfallJson::GetInt(T, TEXT("level"), FAshfallDroidThreat::DefaultLevel) : FAshfallDroidThreat::DefaultLevel;
	P.Health = (float)AshfallJson::GetNumber(H, TEXT("max"), 100.0);
	P.Armour = T.IsValid() ? (float)AshfallJson::GetNumber(T, TEXT("armour")) : 0.f;
	P.bRanged = AshfallJson::GetInt(D, TEXT("attackMode")) == (int32)EAshfallDroidAttack::Ranged;
	P.StrikeDamage = (float)AshfallJson::GetNumber(D, TEXT("strikeDamage"));
	P.WindupSeconds = (float)AshfallJson::GetNumber(D, TEXT("windupSeconds"));
	P.RecoverSeconds = (float)AshfallJson::GetNumber(D, TEXT("recoverSeconds"));
	P.SlamEvery = AshfallJson::GetInt(D, TEXT("slamEvery"));
	P.SlamDamage = (float)AshfallJson::GetNumber(D, TEXT("slamDamage"));
	P.SlamWindupSeconds = (float)AshfallJson::GetNumber(D, TEXT("slamWindupSeconds"));
	P.SlamRecoverSeconds = (float)AshfallJson::GetNumber(D, TEXT("slamRecoverSeconds"));
	P.PreferredRange = (float)AshfallJson::GetNumber(D, TEXT("preferredRange"));
	P.BoltDamage = (float)AshfallJson::GetNumber(D, TEXT("boltDamage"));
	P.BurstInterval = (float)AshfallJson::GetNumber(D, TEXT("burstInterval"));
	P.BurstCount = AshfallJson::GetInt(D, TEXT("burstCount"));
	float PauseX = 0.f, PauseY = 0.f;
	const TArray<TSharedPtr<FJsonValue>>* Pause = nullptr;
	if (D.IsValid() && D->TryGetArrayField(TEXT("volleyPause"), Pause) && Pause && Pause->Num() >= 2)
	{
		PauseX = (float)(*Pause)[0]->AsNumber();
		PauseY = (float)(*Pause)[1]->AsNumber();
	}
	else if (D.IsValid())
	{
		const FVector V = AshfallJson::GetVector3(D, TEXT("volleyPause"));
		PauseX = (float)V.X;
		PauseY = (float)V.Y;
	}
	P.VolleyPauseMean = (PauseX + FMath::Max(PauseX, PauseY)) * .5f;
	return P;
}

EAshfallThreatTier FAshfallDroidThreat::TierFor(float Threat)
{
	return Threat < EasyBelow ? EAshfallThreatTier::Easy : Threat >= DangerFrom ? EAshfallThreatTier::Danger : EAshfallThreatTier::Normal;
}

EAshfallEnemyCon FAshfallDroidThreat::ConFor(int32 EnemyLevel, int32 PlayerLevel, float Threat)
{
	const int32 Delta = EnemyLevel - FMath::Max(1, PlayerLevel);
	if (Delta <= -2 || (Delta == -1 && Threat >= 0.f && Threat < EasyBelow))
	{
		return EAshfallEnemyCon::Grey;
	}
	if (Delta <= 0)
	{
		return Threat >= DangerFrom * 2.5f ? EAshfallEnemyCon::Orange : EAshfallEnemyCon::Green;
	}
	if (Delta == 1)
	{
		return Threat >= DangerFrom * 3.0f ? EAshfallEnemyCon::Red : EAshfallEnemyCon::Orange;
	}
	return EAshfallEnemyCon::Red;
}

FAshfallThreatEstimate FAshfallDroidThreat::Estimate(const FAshfallDroidProfile& Droid, const FAshfallPlayerProfile& Player)
{
	const FAshfallWeaponStats& S = Player.Stats;
	FAshfallThreatEstimate E;
	const float Inf = std::numeric_limits<float>::infinity();
	const float Range = FMath::Max(1.f, S.Range);
	E.EngagementRange = FMath::Min(Range, Droid.bRanged ? FMath::Max(1.f, Droid.PreferredRange) : MeleeEngagementRange);
	const float Crit = Clamp01(S.CriticalChance / 100.f) * (FMath::Max(1.f, S.CriticalMultiplier) - 1.f);
	const float PerHit = FMath::Max(0.f, S.Damage) * FAshfallWeaponBallistics::Falloff(E.EngagementRange, Range) * (1.f + Crit);
	E.DamagePerHit = FAshfallWeaponBallistics::ArmourReduced(PerHit, Droid.Armour, S.ArmourPenetration);
	const float Cone = FAshfallWeaponBallistics::Cone(S.Spread, S.Accuracy, true, false);
	E.HitChance = FAshfallWeaponBallistics::HitChance(Cone, E.EngagementRange, DroidHalfWidth);
	const float Hits = E.DamagePerHit > 0 ? FMath::CeilToFloat(FMath::Max(1.f, Droid.Health) / E.DamagePerHit) : Inf;
	E.ShotsToKill = Hits / FMath::Max(.01f, E.HitChance);
	float Ttk = Inf;
	if (FMath::IsFinite(E.ShotsToKill))
	{
		Ttk = (E.ShotsToKill - 1.f) * FMath::Max(.05f, S.FireInterval) + AimOverheadSeconds;
		const float Nano = E.ShotsToKill * FMath::Max(0.f, S.NanoPerShot);
		if (Nano > S.NanoMax) Ttk += (Nano - S.NanoMax) / FMath::Max(1.f, S.NanoRegen) + FMath::Max(0.f, Player.NanoRegenDelay);
	}
	E.PlayerTimeToKill = Ttk;
	auto Mitigate = [&Player](float X) { return Player.Mitigate ? Player.Mitigate(X) : X; };
	float Dps;
	if (Droid.bRanged)
	{
		const int32 Burst = FMath::Max(1, Droid.BurstCount);
		const float Volley = Burst * FMath::Max(0.f, Mitigate(Droid.BoltDamage)) * BoltHitFraction;
		const float Time = FMath::Max(.1f, Droid.WindupSeconds + Burst * Droid.BurstInterval + Droid.VolleyPauseMean);
		Dps = Volley / Time;
	}
	else
	{
		const float Strike = FMath::Max(0.f, Mitigate(Droid.StrikeDamage)), Cycle = FMath::Max(.1f, Droid.WindupSeconds + .2f + Droid.RecoverSeconds);
		if (Droid.SlamEvery > 0)
		{
			const float Slam = FMath::Max(0.f, Mitigate(Droid.SlamDamage)), SlamCycle = FMath::Max(.1f, Droid.SlamWindupSeconds + .2f + Droid.SlamRecoverSeconds);
			const int32 N = Droid.SlamEvery;
			Dps = ((N - 1) * Strike + Slam) / ((N - 1) * Cycle + SlamCycle);
		}
		else
		{
			Dps = Strike / Cycle;
		}
	}
	E.DroidDamagePerSecond = Dps;
	E.DroidTimeToDown = Dps > 0 ? FMath::Max(1.f, Player.Health) / Dps : Inf;
	const bool bTtkInf = !FMath::IsFinite(E.PlayerTimeToKill) && !FMath::IsNaN(E.PlayerTimeToKill);
	const bool bTtdInf = !FMath::IsFinite(E.DroidTimeToDown) && !FMath::IsNaN(E.DroidTimeToDown);
	E.Ratio = bTtkInf ? Inf : bTtdInf ? 0.f : E.PlayerTimeToKill / E.DroidTimeToDown;
	E.LevelFactor = FMath::Pow(LevelStep, (float)FMath::Clamp(Droid.Level - FMath::Max(1, Player.Level), -4, 4));
	E.Threat = E.Ratio * E.LevelFactor;
	E.Tier = TierFor(E.Threat);
	return E;
}

int32 FAshfallDroidThreat::AwardFor(int32 Experience, EAshfallThreatTier Tier)
{
	if (Tier == EAshfallThreatTier::Easy) return 0;
	if (Tier == EAshfallThreatTier::Danger) return (int32)FMath::RoundHalfToEven(FMath::Max(0, Experience) * DangerExperienceScale);
	return FMath::Max(0, Experience);
}

// ------------------------------------------------------------------------------------------------ DroidBolt
bool FAshfallDroidBoltRules::CanOwnerFire(bool bHasOwner, bool bActiveInHierarchy, bool bAlive, EAshfallDroidState State)
{
	return !bHasOwner || (bActiveInHierarchy && bAlive && State != EAshfallDroidState::Dead && State != EAshfallDroidState::Stagger);
}

float FAshfallDroidBoltRules::SplashDamageAt(float Distance, float SplashRadius, float SplashDamage)
{
	if (SplashRadius <= 0 || SplashDamage <= 0 || FMath::IsNaN(Distance) || Distance < 0 || Distance >= SplashRadius) return 0.f;
	return SplashDamage * (1.f - Distance / SplashRadius * .6f);
}

float FAshfallDroidBoltRules::SegmentToSegment(const FVector& P1, const FVector& Q1, const FVector& P2, const FVector& Q2, FVector& OutOnSecond)
{
	const FVector D1 = Q1 - P1, D2 = Q2 - P2, R = P1 - P2;
	const float A = Dot(D1, D1), E = Dot(D2, D2), F = Dot(D2, R);
	float S, T;
	if (A <= 1e-8f && E <= 1e-8f)
	{
		OutOnSecond = P2;
		return (float)R.Size();
	}
	if (A <= 1e-8f)
	{
		S = 0;
		T = Clamp01(F / E);
	}
	else
	{
		const float C = Dot(D1, R);
		if (E <= 1e-8f)
		{
			T = 0;
			S = Clamp01(-C / A);
		}
		else
		{
			const float B = Dot(D1, D2), Den = A * E - B * B;
			S = Den != 0 ? Clamp01((B * F - C * E) / Den) : 0.f;
			T = (B * S + F) / E;
			if (T < 0) { T = 0; S = Clamp01(-C / A); }
			else if (T > 1) { T = 1; S = Clamp01((B - C) / A); }
		}
	}
	OutOnSecond = P2 + D2 * T;
	return (float)FVector::Dist(P1 + D1 * S, OutOnSecond);
}

// ------------------------------------------------------------------------------------------------ Tactical approaches
bool FAshfallTacticalRules::CanHijack(bool bOrganic, int32 Level, bool bAlive)
{
	return bAlive && !bOrganic && Level <= 3;
}

float FAshfallTacticalRules::HijackRange(float NanoSkill)
{
	return HijackRangeBaseM + FMath::Max(0.f, NanoSkill) * HijackRangePerNano;
}

float FAshfallTacticalRules::HijackDuration(float NanoSkill, bool bUnalerted, int32 Level)
{
	const float Base = HijackDurationBaseS + FMath::Max(0.f, NanoSkill) * HijackDurationPerNano;
	const float StealthScale = bUnalerted ? 1.f : 0.72f;
	const float LevelScale = Level >= 3 ? 0.65f : (Level == 2 ? 0.85f : 1.f);
	return FMath::Max(6.f, Base * StealthScale * LevelScale);
}

float FAshfallTacticalRules::SabotageDamage(float EngineeringSkill)
{
	return SabotageBaseDamage * (1.f + FMath::Max(0.f, EngineeringSkill) * SabotageEngDamagePerPoint);
}

float FAshfallTacticalRules::SpotRange(bool bInDrone, bool bHasThreatSensor)
{
	if (bInDrone) return DroneSpotRangeM;
	return bHasThreatSensor ? SensorSpotRangeM : FootSpotRangeM;
}

// ------------------------------------------------------------------------------------------------ DroidEncounter
float FAshfallEncounterRules::PackCallDelay(float Distance, float PackRadius, const FVector2D& PackDelay, float Jitter01, bool bHasLineOfSight)
{
	const float Lo = FMath::Max(0.f, (float)PackDelay.X), Hi = FMath::Max(Lo, (float)PackDelay.Y);
	const float Frac = PackRadius > 0 ? Clamp01(FMath::Max(0.f, Distance) / PackRadius) : 0.f;
	const float J = FMath::IsNaN(Jitter01) ? .5f : Clamp01(Jitter01);
	const float BaseDelay = Lerp(Lo, Hi, Clamp01(Frac * .65f + J * .35f));
	return BaseDelay + (bHasLineOfSight ? 0.f : .25f);
}

float FAshfallEncounterRules::UnparkDistance(float ParkBeyond, float Hysteresis)
{
	return FMath::Max(0.f, ParkBeyond - FMath::Max(0.f, Hysteresis));
}

bool FAshfallEncounterRules::ShouldReform(float RespawnSeconds, float SinceCleared, bool bAway, float AwayFor, float AwaySeconds)
{
	return RespawnSeconds > 0 && SinceCleared >= RespawnSeconds && bAway && AwayFor >= AwaySeconds;
}

// ------------------------------------------------------------------------------------------------ SalvageCache
TArray<int32> FAshfallSalvageCacheRules::EvictionOrder(const TArray<TPair<float, bool>>& Caches, int32 Keep)
{
	const int32 Excess = Caches.Num() - FMath::Max(0, Keep);
	TArray<int32> Result;
	if (Excess <= 0) return Result;
	TArray<int32> Order;
	for (int32 I = 0; I < Caches.Num(); ++I) Order.Add(I);
	// OrderBy(rare ? 1 : 0).ThenBy(spawnedAt).ThenBy(index): a total order, so the sort's stability does not matter.
	Order.Sort([&Caches](int32 L, int32 R)
	{
		const int32 RareL = Caches[L].Value ? 1 : 0, RareR = Caches[R].Value ? 1 : 0;
		if (RareL != RareR) return RareL < RareR;
		if (Caches[L].Key != Caches[R].Key) return Caches[L].Key < Caches[R].Key;
		return L < R;
	});
	for (int32 I = 0; I < Excess; ++I) Result.Add(Order[I]);
	return Result;
}

// ------------------------------------------------------------------------------------------------ CombatAudio
int32 FAshfallCombatAudio::PickIndex(int32 Count, int32 Last, float R1, float R2)
{
	if (Count <= 0) return -1;
	const float U1 = FMath::IsNaN(R1) ? 0.f : Clamp01(R1);
	const float U2 = FMath::IsNaN(R2) ? 0.f : Clamp01(R2);
	int32 I = FMath::Min(Count - 1, (int32)(U1 * Count));
	if (Count > 1 && I == Last) I = (I + 1 + FMath::Min(Count - 2, (int32)(U2 * (Count - 1)))) % Count;
	return I;
}

FVector2D FAshfallCombatAudio::RollMix(float Speed, float FullSpeed, float IdleVolume, const FVector2D& Pitch)
{
	const float T = Clamp01(Speed / FMath::Max(.01f, FullSpeed));
	return FVector2D(Lerp(Clamp01(IdleVolume), 1.f, FMath::Sqrt(T)), Lerp((float)Pitch.X, (float)Pitch.Y, T));
}

float FAshfallCombatAudio::RolloffGain(float X, float Near)
{
	return X <= Near ? 1.f : Clamp01(Near / X * (1.f - FMath::Pow(Clamp01(X), 3.f)));
}

TArray<float> FAshfallCombatAudio::GenerateVerbSamples(EAshfallCombatVerbKind Kind, int32 SampleRate)
{
	SampleRate = FMath::Clamp(SampleRate, 8000, 48000);
	const float Duration = Kind == EAshfallCombatVerbKind::Dodge ? .14f : Kind == EAshfallCombatVerbKind::Shove ? .16f : Kind == EAshfallCombatVerbKind::Emp ? .34f : .28f;
	const int32 Count = FMath::Max(64, (int32)FMath::RoundHalfToEven(Duration * SampleRate));
	TArray<float> Samples;
	Samples.SetNumZeroed(Count);
	float Phase1 = 0, Phase2 = 0;
	uint32 Rng = Kind == EAshfallCombatVerbKind::Dodge ? 0x13579BDFu : Kind == EAshfallCombatVerbKind::Shove ? 0x2468ACE1u : Kind == EAshfallCombatVerbKind::Emp ? 0x9E3779B9u : 0x7F4A7C15u;
	float Lp = 0;
	const float TwoPi = 2.f * PI;
	for (int32 I = 0; I < Count; ++I)
	{
		const float U = I / (float)(Count - 1);
		const float FadeIn = Clamp01(U / .06f);
		const float FadeOut = Clamp01((1.f - U) / .18f);
		const float Env = FadeIn * FadeOut;
		Rng = Rng * 1664525u + 1013904223u;
		const float Noise = ((Rng >> 8) & 0xFFFFu) / 32768.f - 1.f;
		float S = 0;
		if (Kind == EAshfallCombatVerbKind::Dodge)
		{
			Lp = Lerp(Lp, Noise, .22f);
			const float Freq = Lerp(210.f, 85.f, U);
			Phase1 += TwoPi * Freq / SampleRate;
			S = (Lp * .55f + FMath::Sin(Phase1) * .35f * FMath::Exp(-U * 5.f)) * FMath::Exp(-U * 2.8f);
		}
		else if (Kind == EAshfallCombatVerbKind::Shove)
		{
			Lp = Lerp(Lp, Noise, .38f);
			const float Freq = Lerp(170.f, 52.f, FMath::Sqrt(U));
			Phase1 += TwoPi * Freq / SampleRate;
			S = (FMath::Sin(Phase1) * .75f + Lp * .45f * FMath::Exp(-U * 10.f)) * FMath::Exp(-U * 4.5f);
		}
		else if (Kind == EAshfallCombatVerbKind::Emp)
		{
			const float F1 = Lerp(920.f, 110.f, U * U);
			const float F2 = Lerp(1480.f, 180.f, U);
			Phase1 += TwoPi * F1 / SampleRate;
			Phase2 += TwoPi * F2 / SampleRate;
			const float Crackle = FMath::Abs(Noise) > .82f ? Noise * .35f : 0.f;
			S = (FMath::Sin(Phase1) * .5f + FMath::Sin(Phase2) * .28f + Crackle) * FMath::Exp(-U * 3.2f);
		}
		else
		{
			const float F1 = Lerp(320.f, 640.f, U);
			const float F2 = Lerp(480.f, 960.f, U);
			Phase1 += TwoPi * F1 / SampleRate;
			Phase2 += TwoPi * F2 / SampleRate;
			S = (FMath::Sin(Phase1) * .48f + FMath::Sin(Phase2) * .32f) * FMath::Exp(-U * 1.8f);
		}
		Samples[I] = FMath::Clamp(S * Env, -.85f, .85f);
	}
	return Samples;
}

// ------------------------------------------------------------------------------------------------ VoiceLimiter
FAshfallVoiceLimiter& FAshfallVoiceLimiter::Droids()
{
	static FAshfallVoiceLimiter Instance(10, .07f);
	return Instance;
}

int32 FAshfallVoiceLimiter::Playing(float Now)
{
	Expire(Now);
	return PlayingList.Num();
}

void FAshfallVoiceLimiter::Expire(float Now)
{
	for (int32 I = PlayingList.Num() - 1; I >= 0; --I)
	{
		if (PlayingList[I].End <= Now || PlayingList[I].Start > Now) PlayingList.RemoveAt(I);
	}
}

bool FAshfallVoiceLimiter::TryAcquire(float Now, int32 Key, float Length, bool bEssential)
{
	if (FMath::IsNaN(Now)) return false;
	Expire(Now);
	for (const FVoice& P : PlayingList)
	{
		if (P.Key == Key && Now - P.Start < SameClipWindow) return false;
	}
	if (!bEssential && PlayingList.Num() >= MaxVoices) return false;
	PlayingList.Add({ Key, Now, Now + FMath::Max(.02f, Length) });
	return true;
}
