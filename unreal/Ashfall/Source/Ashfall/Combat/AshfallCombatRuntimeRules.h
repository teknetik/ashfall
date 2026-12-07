// Engine-free pieces of the combat world actors that the rules header does not already cover: the field primer's step
// text and transitions (Unity BermsTutorial), the knock-down respawn choice (PlayerCombat.OnDied +
// WardenWaystation.NearestFound), the droid steering numbers (FeralDroid FlankTarget, separation push, Strike reach,
// ranged manoeuvre goal) and the recoil kick state (FollowCamera.ApplyShotKick as used by PlayerCombat).
// Unity space (metres, +Y up). Tested in Tests/AshfallCombatRuntimeTests.cpp.
#pragma once

#include "CoreMinimal.h"

/** Unity BermsStep (names as the save's bermsStep). */
enum class EAshfallBermsStep : uint8 { Approach, TakePistol, Draw, Targets, FirstContact, Depot, Complete };

struct ASHFALL_API FAshfallPrimerRules
{
	static const TCHAR* Name(EAshfallBermsStep Step);
	/** Unknown names = Approach. */
	static EAshfallBermsStep Parse(const FString& Name);
	/** C# BermsTutorial.Objective. */
	static FString Objective(EAshfallBermsStep Step, int32 TargetsDown, int32 TargetsTotal, int32 DepotRemaining);
	/** C# GuidanceLabel. */
	static FString GuidanceLabel(EAshfallBermsStep Step);
	/** C# ShowObjective. */
	static bool ShowObjective(EAshfallBermsStep Step, float PlayerX, float ShowWestOf) { return Step != EAshfallBermsStep::Approach || PlayerX < ShowWestOf; }
	/** The pistol is carried from Draw on (C# RestorePistol(step >= Draw)). */
	static bool CarriesPistol(EAshfallBermsStep Step) { return Step >= EAshfallBermsStep::Draw; }
};

/** A respawn candidate: a Warden waystation's position and whether the player has found it. */
struct FAshfallRespawnCandidate
{
	FVector Position = FVector::ZeroVector;
	bool bFound = false;
};

struct ASHFALL_API FAshfallKnockDown
{
	/** C# WardenWaystation.NearestFound: index of the found station nearest From if nearer than the post, else INDEX_NONE. */
	static int32 NearestFound(const FVector& From, const FVector& Post, const TArray<FAshfallRespawnCandidate>& Stations);
	/** C# notice text. */
	static FString Notice(const FString& StationName, bool bLostGear);
};

struct ASHFALL_API FAshfallDroidSteering
{
	static FVector Flat(const FVector& V) { return FVector(V.X, 0, V.Z); }
	/** C# FlankTarget: the player, offset to the droid's flank side while still farther than 4 m. */
	static FVector FlankTarget(const FVector& Droid, const FVector& Player, float Flank, float FlankSide);
	/** C# Steer's separation push from the other droids (positions and their separations). */
	static FVector SeparationPush(const FVector& Self, float SelfSeparation, const TArray<TPair<FVector, float>>& Others, float FlankSide);
	/** C# Strike: the blow lands when the player is within attackRange + 0.6 and less than 75 degrees off the facing. */
	static bool StrikeReaches(const FVector& Droid, const FVector& Forward, const FVector& Player, float AttackRange);
	/** Horizontal step displacement (Unity metres) for a melee walker stepping into a windup swing; stops at MinStandoff. */
	static FVector WalkerWindupStep(const FVector& Droid, const FVector& Player, float ChaseSpeed, float Dt, float MinStandoff = .95f);
	/** C# RangedManoeuvre's goal and speed (OutFacePlayer: keep facing the player). */
	static FVector RangedGoal(const FVector& Droid, const FVector& Player, bool bClear, float StrafeSign, float FlankSide,
		float RetreatRange, float PreferredRange, float ChaseSpeed, float StrafeSpeed, bool bHover, bool bHasStrafe,
		float& OutSpeed, bool& bOutFacePlayer);
	/** Unity Vector3.Lerp(velocity, wanted, 1 - exp(-6 dt)). */
	static FVector SmoothVelocity(const FVector& Velocity, const FVector& Wanted, float Dt) { return FMath::Lerp(Velocity, Wanted, 1.0 - FMath::Exp(-6.0 * Dt)); }
};

/** FollowCamera.ApplyShotKick as PlayerCombat uses it: pitch up by Kick, sideways by Side, then RecoverFraction of it eases back. */
class ASHFALL_API FAshfallRecoilKick
{
public:
	/** Adds a kick (degrees; Side signed). */
	void Add(float Kick, float Side, float RecoverFraction, float RecoverSeconds, float Overshoot = 0.f);
	/** Advances; returns the view change to apply this frame (X = yaw degrees, Y = pitch-up degrees). */
	FVector2D Step(float Dt);
	/** Total kick still to be recovered (QA). */
	FVector2D Pending() const { return PendingRecover; }
	void Clear() { PendingRecover = FVector2D::ZeroVector; Queued = FVector2D::ZeroVector; }
private:
	FVector2D Queued = FVector2D::ZeroVector;           // applied on the next Step
	FVector2D PendingRecover = FVector2D::ZeroVector;   // still to ease back
	float RecoverRate = 1.f / .18f;
};
