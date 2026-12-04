// Pip's engine-free rules, translated from Unity Berms/PipCompanionPolicy.cs, PipRecoveryProgress.cs,
// PipCompanion.cs (orders, state machine, save record), PipNavigation.cs (bounded local A* as a pure function over a
// world-query interface), PipLeg.cs (sagittal two-link leg maths), PipSpeech.cs (local line selection, PCM ring).
// Unity space (metres, +Y up) throughout.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "HAL/CriticalSection.h"
#include "Misc/ScopeLock.h"

enum class EAshfallPipOrder : uint8 { Assist, Stay, Guard, Attack };

ASHFALL_API const TCHAR* AshfallPipOrderName(EAshfallPipOrder Order);

/** C# PipCompanionState (WardSaveData.pip). */
struct ASHFALL_API FAshfallPipState
{
	int32 Version = 1;
	FString Order = TEXT("Assist");
	FVector Anchor = FVector::ZeroVector;
	TArray<FString> Noticed;
	int32 Chatter = 1;

	TSharedRef<FJsonObject> ToJson() const;
	static FAshfallPipState FromJson(const TSharedPtr<FJsonObject>& Object);
};

struct ASHFALL_API FAshfallPipObservation
{
	FString Id, Action, Facts, Mission, Objective;
};

struct ASHFALL_API FAshfallPipBrainAnswer
{
	FString ChoiceId, Text, Model;
	int32 DecisionMs = 0;
};

/** C# PipCompanionPolicy. */
namespace AshfallPipPolicy
{
	/** Six 60-degree sectors clockwise from up; -1 inside the dead zone. Direction is (x right, y up). */
	ASHFALL_API int32 Sector(const FVector2D& Direction, float Deadzone = .25f);
	/** Exact enum names only (C# Enum.TryParse + IsDefined: numbers and unknown names refused). */
	ASHFALL_API bool ValidOrder(const FString& Order, EAshfallPipOrder& OutOrder);
	ASHFALL_API bool ValidAnswer(const FAshfallPipBrainAnswer* Answer, const TArray<FAshfallPipObservation>& Choices, int32& OutIndex);
	ASHFALL_API bool CanPursue(const FVector& Player, const FVector& Anchor, const FVector& Target, float Leash, EAshfallPipOrder Order);
	ASHFALL_API bool CanHint(bool bActive, bool bVisible, bool bNoticed, bool bAsked);
	ASHFALL_API bool CanApply(int32 RequestRevision, int32 CurrentRevision, bool bWorking, bool bAvailable, bool bFresh);
}

/** C# PipRecoveryProgress: monotonic receipts. */
namespace AshfallPipRecovery
{
	inline const TCHAR* Heard = TEXT("robot:pip:heard");
	inline const TCHAR* Met = TEXT("robot:pip:met");
	inline const TCHAR* Brush = TEXT("robot:pip:brush");
	inline const TCHAR* Stable = TEXT("robot:pip:stable");
	inline const TCHAR* Loaded = TEXT("robot:pip:loaded");
	inline const TCHAR* Delivered = TEXT("robot:pip:delivered");
	inline const TCHAR* Spindle = TEXT("robot:pip:spindle");
	inline const TCHAR* Repaired = TEXT("robot:pip:repaired");
	inline const TCHAR* Trusted = TEXT("robot:pip:trusted");
	inline const TCHAR* Link = TEXT("pip_link");
	/** BermsJourney receipts. */
	inline const TCHAR* Dispatched = TEXT("journey:pip:dispatched");
	inline const TCHAR* Legacy = TEXT("journey:pip:legacy");

	/** Records Receipt when its predecessor is present (Loaded also needs the freight payment). */
	ASHFALL_API bool TryRecord(const TSet<FString>& Flags, const FString& Receipt, TFunctionRef<void(const FString&)> Record);
}

/** Physical queries the navigation needs (the actor answers with traces; tests with boxes). */
class ASHFALL_API IAshfallPipWorld
{
public:
	virtual ~IAshfallPipWorld() = default;
	/** Floor below P: ray from P + .65 up, 1.55 down; walkable when normal.y > .6. */
	virtual bool Floor(const FVector& P, FVector& OutGround) const = 0;
	/** Capsule (.41 .. 1.36 m, radius .22) at Feet overlaps something. */
	virtual bool Occupied(const FVector& Feet) const = 0;
	/** The same capsule swept horizontally from A along Dir for Distance hits something. */
	virtual bool CapsuleCast(const FVector& A, const FVector& Dir, float Distance) const = 0;
};

namespace AshfallPipNavigation
{
	inline constexpr float Cell = .65f;
	inline constexpr int32 Width = 29;
	/** C# Segment: unobstructed and floored every .25 m with steps of at most .29 m. */
	ASHFALL_API bool Segment(const IAshfallPipWorld& World, const FVector& A, const FVector& B);
	/** C# FindPath: bounded A* (29 x 29 cells of .65 m, 320 expansions). Empty + false = no useful path. */
	ASHFALL_API bool FindPath(const IAshfallPipWorld& World, const FVector& From, const FVector& Target, TArray<FVector>& OutPath);
	/** C# PipRadialMenu.TryGuardPoint: a guard point reachable along Pip's own floor at the aimed height. */
	ASHFALL_API bool TryGuardPoint(const IAshfallPipWorld& World, const FVector& From, const FVector& Aimed, float Range, FVector& OutPoint);
}

/** C# PipCompanion's order state machine minus the scene (sensing, pulses and speech are the actor's). */
class ASHFALL_API FAshfallPipCompanionModel
{
public:
	EAshfallPipOrder Order() const { return OrderValue; }
	const FVector& Anchor() const { return AnchorValue; }
	int32 Chatter() const { return ChatterValue; }
	int32 Revision() const { return RevisionValue; }
	bool RidesWithPlayer() const { return OrderValue == EAshfallPipOrder::Assist; }
	bool HasEnemy() const { return !EnemyName.IsEmpty(); }
	const FString& Enemy() const { return EnemyName; }
	TOptional<FVector> InspectPoint;
	FString Task() const;
	const TSet<FString>& Noticed() const { return NoticedSet; }

	/** C# Command; returns the speech group to say ("" = refused). bCanCommand: Working and not driving. */
	FString Command(bool bCanCommand, EAshfallPipOrder NewOrder, const FVector& Point, const FString& InEnemy = FString(), bool bCanAttack = false);
	FString Recall(bool bCanCommand);
	void SetChatter(int32 Value) { ChatterValue = FMath::Clamp(Value, 0, 2); }
	void SetEnemy(const FString& Name) { EnemyName = Name; if (!Name.IsEmpty()) InspectPoint.Reset(); }
	/** The enemy is gone or out of leash: an Attack order falls back to Assist (returns true when the order changed). */
	bool DropEnemy();
	void Notice(const FString& Id) { if (NoticedSet.Num() < 128) NoticedSet.Add(Id); }
	void Bump() { ++RevisionValue; }

	FAshfallPipState Capture() const;
	/** Null or an unknown version = defaults at Here; Attack is never revived. */
	void Restore(const FAshfallPipState* State, const FVector& Here);

	/** C# MovementTarget: enemy standoff, anchor for Stay/Guard, the inspect point, else the follow slot. */
	FVector MovementTarget(const FVector& Follow, const FVector& Self, const FVector* EnemyAt, const FVector* EnemyForward, float PulseRange) const;

private:
	EAshfallPipOrder OrderValue = EAshfallPipOrder::Assist;
	FVector AnchorValue = FVector::ZeroVector;
	int32 ChatterValue = 1;
	int32 RevisionValue = 0;
	FString EnemyName;
	TSet<FString> NoticedSet;
};

/** C# PipLeg.Pose maths (joint local rotations about X, in degrees; lengths in metres). */
struct ASHFALL_API FAshfallPipLegPose
{
	float Hip = 0, Knee = 0, Ankle = 0, Shoulder = 0, Elbow = 0;
	float Extension = 0;
	/** Swing lift reported back to the walker (sole clearance). */
	float Lift = 0;
};

struct ASHFALL_API FAshfallPipLegGeometry
{
	/** Knee and ankle local positions at rest (C# knee.localPosition, ankle.localPosition: y down, z forward). */
	FVector Thigh = FVector::ZeroVector, Shin = FVector::ZeroVector;
	/** Sole local position under the ankle. */
	FVector Pad = FVector::ZeroVector;
};

namespace AshfallPipGait
{
	/** C# PipWalker.CycleLength. */
	ASHFALL_API float CycleLength(float GaitSpeed);
	/** C# PipLeg.Pose (the strut extension is applied by the caller to the hinge positions). */
	ASHFALL_API FAshfallPipLegPose Pose(const FAshfallPipLegGeometry& G, float Phase, float Stance, float Cycle, float Moving, float Run, float Tuck, float Lean, float Travel);
	inline constexpr float FoldedKnee = 124.f;
}

/** C# PipSpeech's local library and its no-immediate-repeat pick. */
struct ASHFALL_API FAshfallPipLine
{
	FString Id, Group, Text, Resource;
};

class ASHFALL_API FAshfallPipLines
{
public:
	bool LoadJson(const FString& Json);
	const TArray<FAshfallPipLine>& Lines() const { return All; }
	/** Picks a line of Group, never the previous pick of that group twice in a row. Random(n) returns 0..n-1. */
	const FAshfallPipLine* Pick(const FString& Group, TFunctionRef<int32(int32)> Random);
	/** C# PipSpeech local timing when a line has no clip: clamp(1.5 + .3 x words, 2.5, 10) seconds. */
	static float TextSeconds(const FString& Text);

private:
	TArray<FAshfallPipLine> All;
	TMap<FString, int32> Previous;
};

/** C# PipSpeech.PcmStream: bounded little-endian 16-bit ring that tolerates odd chunk boundaries. */
class ASHFALL_API FAshfallPcmStream
{
public:
	static constexpr int32 Rate = 24000;
	FAshfallPcmStream() { Samples.SetNumZeroed(Rate * 16); }
	bool Push(const uint8* Data, int32 Length);
	void Read(float* Output, int32 Count);
	int32 Buffered() const { FScopeLock L(&Sync); return CountValue; }
	int32 Received() const { return ReceivedValue; }

private:
	mutable FCriticalSection Sync;
	TArray<float> Samples;
	int32 ReadAt = 0, WriteAt = 0, CountValue = 0, Odd = -1, ReceivedValue = 0;
};
