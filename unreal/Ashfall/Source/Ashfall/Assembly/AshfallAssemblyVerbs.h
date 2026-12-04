// The bench verbs as screen-space rules (DESIGN.md section 6): what a hand does with the mouse or the keys, turned into
// progress, a precision and faults. Translation of the input rules of Unity AssemblyVerbs.cs reduced to the screen: the
// bench actor projects the work point (and a path's points) to the screen each frame and feeds one FAshfallVerbFrame; the
// verb answers with a status. Seat (carrying a part to a place) lives in the actor, which scores it with SeatPrecision.
// Plain C++: tests drive the verbs with made-up frames, as Unity's AssemblyBot did.
#pragma once

#include "CoreMinimal.h"
#include "Assembly/AshfallAssemblyRecipe.h"

/** One frame of input at the bench, in screen pixels (y down). */
struct ASHFALL_API FAshfallVerbFrame
{
	FVector2D Pointer = FVector2D::ZeroVector;
	bool bPrimaryDown = false, bPrimaryHeld = false, bPrimaryUp = false;
	/** Keyboard forms: turn in/out (+1/-1 while held), hold (Space), alternate (A/D reversals). */
	int32 KeyTurn = 0;
	bool bKeyHold = false;
	int32 KeyNudge = 0;
	/** Where the work is on screen this frame, and how many pixels a metre spans there. */
	FVector2D Work = FVector2D::ZeroVector;
	float PixelsPerMetre = 2000.f;
	/** Path verbs: the line's points on screen, in order. */
	TArray<FVector2D> PathPoints;
};

struct ASHFALL_API FAshfallVerbStatus
{
	bool bDone = false;
	/** The verb let go without finishing (the work in hand keeps what it had got to). */
	bool bEnded = false;
	FString Fault;
	float Precision = 1.f;
	/** 0..1 how far along (gauges, the cue line). */
	float Progress = 0.f;
	/** Value of a hold (Window) and its band, for the gauge. */
	float Value = 0.f;
};

/** Numbers from AssemblySettings the verbs use. */
struct ASHFALL_API FAshfallVerbSettings
{
	float KeyTurnsPerSecond = 1.15f, CircleMinRadiusMm = 7.f, CamOutSpeed = 4.5f, StopSettleSeconds = .3f;
	float PointTolMm = 6.f, PathTolMm = 9.f, PathKeyPace = .05f, WipeRadiusMm = 14.f, WipeDone = .9f, WipeFull = .97f;
	float FlickSpeed = .45f, FlickWindow = 1.5f, FlickHoldSeconds = .7f, SustainVoidSeconds = 2.f;
	int32 FlickReversals = 4;
	bool LoadFile(const FString& Path, FString& OutError);
};

class ASHFALL_API FAshfallAssemblyVerb
{
public:
	virtual ~FAshfallAssemblyVerb() = default;
	static TUniquePtr<FAshfallAssemblyVerb> Create(const FAshfallAssemblyActionDef& Action, const FAshfallVerbSettings& Settings);
	virtual FAshfallVerbStatus Tick(float Dt, const FAshfallVerbFrame& F) = 0;
	const FAshfallAssemblyActionDef& Action() const { return *ActionDef; }
	/** The action's fault of a kind given by `when`, or empty. */
	FString FaultWhen(const TCHAR* When) const;

	/** How well a carried part was put down: 1 at the seat, falling to .5 at the tolerance. */
	static float SeatPrecision(float ErrorMm, float TolMm, float ErrorDeg = 0.f, float TolDeg = 20.f);

protected:
	const FAshfallAssemblyActionDef* ActionDef = nullptr;
	FAshfallVerbSettings S;
};

/** Turn: circle the pointer round the work (clockwise on screen drives in), or hold ] / [; `gain` is resistance. */
class ASHFALL_API FAshfallTurnVerb : public FAshfallAssemblyVerb
{
public:
	float Turned = 0.f;
	float NeedTurns() const;
	FAshfallVerbStatus Tick(float Dt, const FAshfallVerbFrame& F) override;
private:
	bool bHaveAngle = false;
	float LastAngle = 0.f, Settle = 0.f;
	friend class FAshfallAssemblyVerb;
};

/** Window: hold to raise a value at `rate` per second and let go inside [lo, hi] (hold, strike); sustain keeps it there. */
class ASHFALL_API FAshfallWindowVerb : public FAshfallAssemblyVerb
{
public:
	float ValueNow = 0.f;
	int32 DoneCount = 0;
	bool bMustRelease = false;
	FAshfallVerbStatus Tick(float Dt, const FAshfallVerbFrame& F) override;
private:
	float Sustained = 0.f, Void = 0.f;
	TArray<float> Precisions;
	friend class FAshfallAssemblyVerb;
};

/** Wipe: drag over the zone; coverage is distance swept inside the zone against what the zone needs. */
class ASHFALL_API FAshfallWipeVerb : public FAshfallAssemblyVerb
{
public:
	float Coverage = 0.f;
	FAshfallVerbStatus Tick(float Dt, const FAshfallVerbFrame& F) override;
private:
	bool bHaveLast = false;
	FVector2D Last;
	friend class FAshfallAssemblyVerb;
};

/** Path: hold on the start and follow the line to the end; time off the line lowers the precision. */
class ASHFALL_API FAshfallPathVerb : public FAshfallAssemblyVerb
{
public:
	float Along = 0.f;
	bool bTracing = false, bOnLine = false;
	FAshfallVerbStatus Tick(float Dt, const FAshfallVerbFrame& F) override;
private:
	float OnTime = 0.f, OffTime = 0.f;
	friend class FAshfallAssemblyVerb;
};

/** Point: press on the mark (count times); aim mode is the same press with the part held up. */
class ASHFALL_API FAshfallPointVerb : public FAshfallAssemblyVerb
{
public:
	int32 Hits = 0;
	FAshfallVerbStatus Tick(float Dt, const FAshfallVerbFrame& F) override;
private:
	TArray<float> Precisions;
	friend class FAshfallAssemblyVerb;
};

/** Flick: shake the held part side to side (pointer reversals at speed), or hold Space for the keyboard form. */
class ASHFALL_API FAshfallFlickVerb : public FAshfallAssemblyVerb
{
public:
	int32 Reversals = 0;
	FAshfallVerbStatus Tick(float Dt, const FAshfallVerbFrame& F) override;
private:
	float Held = 0.f, Window = 0.f, LastDx = 0.f;
	bool bHaveLast = false;
	FVector2D Last;
	friend class FAshfallAssemblyVerb;
};
