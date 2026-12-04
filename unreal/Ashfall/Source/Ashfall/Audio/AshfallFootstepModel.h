// Engine-free footsteps: Unity FootstepAudio's surface lookup (collider-name rules, the Berms ground map and the Berms
// variety map), clip choice with no immediate repeat and fallbacks, the per-step level, and the foot-contact detector.
// Data: Content/Ashfall/Data/Json/atmosphere_footsteps.json (port/tools/atmosphere/build_atmosphere.py). Unity space.
#pragma once

#include "CoreMinimal.h"
#include "Math/RandomStream.h"

class FJsonObject;

enum class EAshfallFootSurface : uint8 { Stone, Sand, Gravel, Concrete, Metal, Wood, Count };

struct ASHFALL_API FAshfallFootstepSet
{
	EAshfallFootSurface Surface = EAshfallFootSurface::Stone;
	/** Unity asset paths (Assets/AthenHill/Audio/...); converted to SoundWave paths by the runtime. */
	TArray<FString> Walk, Run, Land;
	float Volume = 1.f;
	const TArray<FString>& Gait(int32 G) const { return G == 0 ? Walk : G == 1 ? Run : Land; }
};

/** One primitive collider's oriented box (Unity space) and the surface its scene path gives. */
struct ASHFALL_API FAshfallSurfaceBox
{
	/** Surface name, or "berms" / "variety" for the map colliders. */
	FString Surface;
	/** Rows of the inverse localToWorld (3 x 4). */
	FVector4f Inv[3];
	FVector3f Center = FVector3f::ZeroVector;
	FVector3f Half = FVector3f::ZeroVector;
	FVector3f AxisScale = FVector3f::OneVector;
	/** Distance outside the box (0 inside), metres, using Tolerance as slack. */
	float Outside(const FVector& UnityPoint) const;
};

class ASHFALL_API FAshfallFootstepModel
{
public:
	static FString SurfaceName(EAshfallFootSurface S);
	static bool ParseSurface(const FString& Name, EAshfallFootSurface& Out);

	bool LoadJson(const TSharedPtr<FJsonObject>& Root, FString& OutError);
	bool IsLoaded() const { return bLoaded; }

	// ---- Surface lookup (Unity FootstepAudio.SurfaceAt): walks names from the collider up to the root.
	/** NamesLeafToRoot[0] is the collider's own object name; Point in Unity space. */
	EAshfallFootSurface SurfaceAt(const TArray<FString>& NamesLeafToRoot, const FVector& UnityPoint) const;
	/** "Root/Child/Collider" (sibling suffixes "#n" ignored). */
	EAshfallFootSurface SurfaceAtPath(const FString& ScenePath, const FVector& UnityPoint) const;
	/** The primitive collider boxes: the best box within Tolerance of the point (its own surface), else Default. */
	EAshfallFootSurface SurfaceFromBoxes(const FVector& UnityPoint, float Tolerance = 0.08f) const;
	EAshfallFootSurface BermsSurface(const FVector& UnityPoint) const;
	EAshfallFootSurface VarietySurface(const FVector& UnityPoint) const;

	// ---- Clips
	const FAshfallFootstepSet* Find(EAshfallFootSurface S) const;
	/**
	 * Unity Play(): the clip list for surface and gait (0 walk, 1 run, 2 land) with the fallbacks land -> run,
	 * run <-> walk, then the default surface. OutSurface is the surface whose set was used. Empty = silent.
	 */
	const TArray<FString>* Clips(EAshfallFootSurface Surface, int32 Gait, EAshfallFootSurface& OutSurface, const FAshfallFootstepSet*& OutSet) const;
	/** Random index, never the previous one for this surface and gait when there is more than one. */
	int32 PickIndex(EAshfallFootSurface Surface, int32 Gait, int32 Count, FRandomStream& Random);
	/** Unity level: gait volume x set trim x scale x first person x aiming x random +-VolumeJitterDb. */
	float Level(int32 Gait, const FAshfallFootstepSet* Set, float Scale, bool bFirstPerson, bool bAiming, FRandomStream& Random) const;
	float Pitch(FRandomStream& Random) const;

	// Data (C# field names)
	TArray<FAshfallFootstepSet> Sets;
	struct FRule { FString NameContains; EAshfallFootSurface Surface; };
	TArray<FRule> ColliderRules;
	EAshfallFootSurface DefaultSurface = EAshfallFootSurface::Stone;
	FString BermsGroundName = TEXT("berms ground");
	FVector4f BermsRect = FVector4f(-104, -54, 1.f / 44, 1.f / 102);
	int32 BermsWidth = 0, BermsHeight = 0;
	TArray<uint8> BermsSurfaces;
	TArray<FString> VarietyColliders;
	FVector4f VarietyRect = FVector4f(-572, -256, 1.f / 512, 1.f / 512);
	int32 VarietyWidth = 0, VarietyHeight = 0;
	TArray<uint8> VarietySurfaces;
	TArray<FAshfallSurfaceBox> Boxes;

	float ContactHeight = .07f, LiftHeight = .12f, MinInterval = .18f, MoveThreshold = .25f;
	float WalkStepDistance = .95f, RunStepDistance = 1.45f;
	float Volume = .32f, RunVolume = .4f, LandVolume = .55f;
	float PitchJitter = .05f, VolumeJitterDb = 2.f;
	float FirstPersonScale = .7f, AimingScale = .75f, LandingAirTime = .28f;
	float SourceVolume = 1.f;
	FString LeftFootBone = TEXT("LeftFoot"), RightFootBone = TEXT("RightFoot");

private:
	EAshfallFootSurface ResolveTag(const FString& Tag, const FVector& UnityPoint) const;
	bool bLoaded = false;
	int32 LastIndex[64];
	bool bLastInit = false;
};

/** Unity FootstepAudio.LateUpdate's contact logic: foot heights above the feet, one step per foot plant. */
struct ASHFALL_API FAshfallFootContact
{
	bool bLeftUp = true, bRightUp = true, bWasGrounded = true;
	float LastStep = -10.f, AirTime = 0.f, Distance = 0.f;
	/** Planted foot height learnt from the rig (slowly rising minimum) and the recent swing top. The Unreal rig plants
	 *  its ankle bone ~0.14 m above the capsule feet where Unity's was lower, so the Unity thresholds are applied
	 *  relative to the planted height (port deviation). */
	float FootFloor = -1.f, SwingTop = -1.f, MovingTime = 0.f;
	/** True while the foot swing is too small to read (< 4 cm over a second of movement): distance cadence instead. */
	bool bCadence = false;

	enum class EEvent : uint8 { None, Step, Land };
	/**
	 * One frame. Heights in metres above the player's feet (negative = no foot bones: distance cadence instead).
	 * bPlay = Unity State == Play. Returns at most one event; OutLandScale is the landing level scale.
	 */
	EEvent Update(const FAshfallFootstepModel& M, float Now, float Dt, bool bGrounded, bool bPlay, float Speed, float LeftHeight, float RightHeight, bool& bOutRunning, float& OutLandScale);

private:
	bool Contact(const FAshfallFootstepModel& M, float Now, float Height, bool& bUp);
};
