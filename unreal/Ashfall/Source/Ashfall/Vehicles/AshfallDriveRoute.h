// A driven delivery route as data (Content/Ashfall/Data/Json/Vehicles/growers_route.json, exported from Unity R17's
// qualification route) and the waypoint follower Unity's native check used to drive it with real keys
// (art/berms_journey_20261130/native_checks.py drive_to). The QA script runs the same rules in Python; the C++ copy is
// the tested specification and drives the dev.vehicle.follow command. Unity space (metres, x/z).
#pragma once

#include "CoreMinimal.h"

struct ASHFALL_API FAshfallDriveRoute
{
	FString Id;
	FVector2D Start = FVector2D::ZeroVector;
	TArray<FVector2D> Waypoints;
	float RecordedMetres = 0.f;
	FVector ReceiverBay = FVector::ZeroVector;
	TArray<FString> GroundRepairs;
	// Controller (C# QA drive_to)
	float ArriveRadius = .45f, MaxSpeed = 2.4f, SlowdownGain = .55f, MinCeiling = .3f;
	float TurnErrorDegrees = 25.f, TurnCeiling = .8f, SteerDeadbandDegrees = 2.f, RechargeBelowMetres = 22.f;

	float LengthMetres() const;
	static bool Load(const FString& Path, FAshfallDriveRoute& Out, FString& OutError);
};

/** One control decision: keys to hold this step (W/Space and A/D), or a stop to recharge, or arrival. */
struct ASHFALL_API FAshfallRouteDecision
{
	bool bArrived = false;
	bool bRecharge = false;
	bool bThrottle = false;
	bool bBrake = false;
	/** -1 left (A), +1 right (D), 0 straight. */
	int32 Steer = 0;
	float Ceiling = 0.f;
	float HeadingError = 0.f;
};

class ASHFALL_API FAshfallRouteFollower
{
public:
	explicit FAshfallRouteFollower(const FAshfallDriveRoute& InRoute) : Route(InRoute) {}
	/** Position/forward in Unity x/z; speed m/s; fuel metres. Advances to the next waypoint on arrival. */
	FAshfallRouteDecision Step(const FVector2D& Position, const FVector2D& Forward, float SpeedMps, float FuelMetres);
	int32 NextIndex() const { return Next; }
	bool Finished() const { return Next >= Route.Waypoints.Num(); }

	/** C# drive_to for one target. */
	static FAshfallRouteDecision Decide(const FAshfallDriveRoute& Route, const FVector2D& Target, const FVector2D& Position, const FVector2D& Forward, float SpeedMps, float FuelMetres);

private:
	const FAshfallDriveRoute& Route;
	int32 Next = 0;
};
