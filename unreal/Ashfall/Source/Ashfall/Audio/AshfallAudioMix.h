// Engine-free mix maths: Unity CityAudioMix (music ducking, equal-power crossfade, the shuffle bag) and the AudioSource
// rolloff translation. A playlist is a list of track names; an empty name is a missing clip (Unity: a null AudioClip).
#pragma once

#include "CoreMinimal.h"
#include "Math/RandomStream.h"

enum class EAshfallModal : uint8;

struct ASHFALL_API FAshfallAudioMix
{
	/** Unity CityState name for a session modal (None = Play). */
	static FString UnityStateName(EAshfallModal Modal);
	/** Dialogue, counters, home and personal windows and pause: DialogueLevel; Lattice travel (Grid): TravelLevel; else 1. */
	static float TargetMusicDuck(const FString& UnityState, float DialogueLevel, float TravelLevel);
	/** Exponential step towards Target; attack when going down, release when going up; snaps within 0.001. */
	static float StepDuck(float Current, float Target, float DeltaTime, float AttackSeconds, float ReleaseSeconds);
	static void EqualPowerCrossfade(float T, float& OutGain, float& InGain);
	/** Next non-empty entry after CurrentIndex (wrapping); -1 when none. */
	static int32 NextPlayableTrack(const TArray<FString>& Playlist, int32 CurrentIndex);
	static int32 IndexOfTrack(const TArray<FString>& Playlist, const FString& Name);
	/** Playable indices shuffled; never starts with AvoidFirst when more than one is playable. */
	static TArray<int32> ShuffledOrder(const TArray<FString>& Playlist, int32 AvoidFirst, FRandomStream& Random);
	/** Shuffle bag: each playable track once per round, never Current twice in a row (unless it is alone); -1 when none. */
	static int32 AdvanceShuffle(const TArray<FString>& Playlist, TArray<int32>& Order, int32& Position, int32 Current, FRandomStream& Random);
};

/** Unity AudioRolloffMode. */
enum class EAshfallRolloff : uint8 { Logarithmic, Linear, Custom };

/** One Unity AudioSource's distance behaviour translated to an Unreal attenuation (centimetres). */
struct ASHFALL_API FAshfallAttenuationPlan
{
	/** Spatialise and attenuate (Unity spatialBlend >= 0.5). False = 2D, no attenuation. */
	bool bSpatial = false;
	/** Inner radius (full volume) in cm. */
	float InnerRadius = 0.f;
	/** Falloff distance beyond the inner radius in cm. */
	float FalloffDistance = 0.f;
	/** True: Unreal linear falloff. False: custom curve (normalised distance 0..1 over the falloff -> gain). */
	bool bLinear = true;
	TArray<FVector2f> CurveKeys;

	/**
	 * Linear: gain 1 inside Min, 0 at Max (Unity linear). Logarithmic: Min/d from Min to Max (Unity keeps Max's gain
	 * beyond Max; Unreal stops at the end of the falloff, so the curve ends at Min/Max and then cuts). Custom: Unity's
	 * curve is over distance/Max from 0; keys are re-based onto [Min, Max].
	 */
	static FAshfallAttenuationPlan FromUnity(EAshfallRolloff Mode, float MinDistanceM, float MaxDistanceM, float SpatialBlend, const TArray<FVector2f>& UnityCurve);
	/** Gain at a distance in metres (for tests and QA): the Unreal plan evaluated. */
	float GainAt(float DistanceM) const;
	/** Unity's own gain at a distance in metres (reference for tests). */
	static float UnityGain(EAshfallRolloff Mode, float MinDistanceM, float MaxDistanceM, const TArray<FVector2f>& UnityCurve, float DistanceM);
};
