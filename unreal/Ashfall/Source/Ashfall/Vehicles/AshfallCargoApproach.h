// The handling stance and the short walk to it (Unity KaraveenVehicles/CargoHandlingApproach.cs) as a pure function over
// world queries: sixteen bearings x six reaches around the crate or seat, each on supported floor with capsule
// clearance; a stance the vehicle blocks is reached by a walk round the vehicle's four corners (a six-node shortest path).
// Unity space (metres, +Y up).
#pragma once

#include "CoreMinimal.h"

class ASHFALL_API IAshfallStanceWorld
{
public:
	virtual ~IAshfallStanceWorld() = default;
	/** Supported floor under P near From's height (normal.y > .85, within .3 m of From.y, capsule clear). */
	virtual bool Ground(const FVector& P, float FromY, FVector& OutFeet) const = 0;
	/** The player capsule swept from A to B hits something; bVehicle = the first blocker is the vehicle. */
	virtual bool Blocked(const FVector& A, const FVector& B, bool& bVehicle) const = 0;
	/** Floor every .25 m between A and B (normal.y > .8, not the vehicle). */
	virtual bool Supported(const FVector& A, const FVector& B) const = 0;
};

struct ASHFALL_API FAshfallStanceVehicle
{
	/** Vehicle origin, yaw (Unity degrees) and its body query box (centre, half size; Unity local metres). */
	FVector Origin = FVector::ZeroVector;
	float Yaw = 0.f;
	FVector BodyCentre = FVector::ZeroVector;
	FVector BodyHalfSize = FVector(.66f, .62f, 1.59f);
	bool bValid = false;
};

/** Why candidate stances were refused (diagnostics for the QA snapshot). */
struct ASHFALL_API FAshfallStanceStats
{
	int32 Candidates = 0, NoGround = 0, TooFar = 0, Blocked = 0, BypassFailed = 0, Unsupported = 0, Accepted = 0;
	bool bOutOfRange = false;
	FString ToString() const
	{
		return FString::Printf(TEXT("cand=%d noGround=%d far=%d blocked=%d bypassFail=%d unsupported=%d ok=%d%s"), Candidates, NoGround, TooFar, Blocked, BypassFailed, Unsupported, Accepted, bOutOfRange ? TEXT(" outOfRange") : TEXT(""));
	}
};

namespace AshfallCargoApproach
{
	/**
	 * C# TrySelectPath. From: the player's feet; Target: the crate (pickup) or seat (placement); Facing: the player's
	 * forward, used when standing on the target; GripHeight: the crate's grip height (low trays prefer .55 m reach).
	 * Path ends at the stance; Range: the assistance range (m).
	 */
	ASHFALL_API bool TrySelectPath(const IAshfallStanceWorld& World, const FVector& From, const FVector& Facing, const FVector& Target, float GripHeight,
		float Range, const FAshfallStanceVehicle& Vehicle, float PlayerRadius, TArray<FVector>& OutPath, FAshfallStanceStats* Stats = nullptr);
}

/** C# CargoCarryPose.SolveTwoBone on positions: moves the elbow and hand so the hand reaches Target (bone lengths kept,
 *  the bend towards Pole, an unreachable target clamped). Returns the remaining hand error. */
namespace AshfallTwoBone
{
	ASHFALL_API float Solve(const FVector& Shoulder, FVector& InOutElbow, FVector& InOutHand, const FVector& Target, const FVector& Pole, float Weight = 1.f);
}
