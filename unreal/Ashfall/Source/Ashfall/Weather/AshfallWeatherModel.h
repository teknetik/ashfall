// Engine-free weather model: Unity Scripts/Weather/WeatherModel.cs (WeatherKind, WeatherMix, WeatherStateSettings,
// WeatherScheduleSettings, WeatherSchedule, WeatherLook, WeatherLighting, WeatherRules, WeatherConditions).
// Names follow the C# ones. Unity's System.Random and Mathf.PerlinNoise are replaced by FRandomStream and a local
// 2D gradient noise in [0, 1]; the tests check the same properties as Unity's WeatherTests, not identical sequences.
#pragma once

#include "CoreMinimal.h"
#include "Math/RandomStream.h"
#include "World/AshfallDayNight.h"

class FJsonObject;

enum class EAshfallWeatherKind : uint8 { Calm, Breezy, Gusting, FrontBuildUp, FrontPeak, FrontClearing };

/** Multipliers and blends on top of the clock's own values; Neutral leaves the authored look untouched. */
struct ASHFALL_API FAshfallWeatherMix
{
	float WindStrength = 1.f;
	float WindRate = 1.f;
	float Gust = 0.f;
	float Haze = 1.f;
	float Dust = 1.f;
	float Sand = 0.f;
	float SunDim = 0.f;
	float Warmth = 0.f;

	static FAshfallWeatherMix Neutral() { return FAshfallWeatherMix(); }
	static FAshfallWeatherMix Lerp(const FAshfallWeatherMix& A, const FAshfallWeatherMix& B, float T);
	/** About 95 % of the way in EaseSeconds, never overshooting; light and haze channels use LightSeconds. */
	static FAshfallWeatherMix Ease(const FAshfallWeatherMix& Current, const FAshfallWeatherMix& Target, float Dt, float MotionSeconds, float LightSeconds);
	static float EaseFactor(float Dt, float EaseSeconds);
	float LightDifference(const FAshfallWeatherMix& O) const;
	float MaxDifference(const FAshfallWeatherMix& O) const;
	bool operator==(const FAshfallWeatherMix& O) const { return MaxDifference(O) == 0.f; }
};

struct ASHFALL_API FAshfallWeatherStateSettings
{
	EAshfallWeatherKind Kind = EAshfallWeatherKind::Calm;
	float MinSeconds = 120.f;
	float MaxSeconds = 300.f;
	float Weight = 1.f;
	float EaseSeconds = 25.f;
	FAshfallWeatherMix Mix;
};

struct ASHFALL_API FAshfallWeatherScheduleSettings
{
	/** 0 = a new schedule every session. */
	int32 Seed = 0;
	float StartGraceSeconds = 480.f;
	float FirstFrontEarliestSeconds = 900.f;
	float MinSecondsBetweenFronts = 1200.f;
	TArray<FAshfallWeatherStateSettings> States = CreateDefaultStates();

	static TArray<FAshfallWeatherStateSettings> CreateDefaultStates();
	/** The state's settings, or the default one for that kind; never null. */
	const FAshfallWeatherStateSettings& For(EAshfallWeatherKind Kind) const;
	/** Reads atmosphere_weather.json "schedule" (C# field names). Missing fields keep the defaults. */
	void ReadJson(const TSharedPtr<FJsonObject>& Schedule);
};

/** Seeded schedule on game seconds (pause and conversation cameras freeze it). */
class ASHFALL_API FAshfallWeatherSchedule
{
public:
	FAshfallWeatherSchedule(const FAshfallWeatherScheduleSettings& InSettings, int32 InSeed);

	static bool IsFront(EAshfallWeatherKind K) { return K == EAshfallWeatherKind::FrontBuildUp || K == EAshfallWeatherKind::FrontPeak || K == EAshfallWeatherKind::FrontClearing; }
	bool InGrace() const { return Elapsed < Settings.StartGraceSeconds; }
	void Reset(int32 InSeed);
	bool FrontEligible(bool bFrontAllowed) const;
	/** Advances by Dt game seconds; true when the state changed. */
	bool Tick(float Dt, bool bFrontAllowed);
	/** Hold keeps it until Resume/Reset; otherwise it runs its normal course. */
	void Force(EAshfallWeatherKind Kind, bool bHold);
	void Resume() { bHeld = false; bForcedRun = false; }

	EAshfallWeatherKind Current = EAshfallWeatherKind::Calm;
	float Remaining = 0.f;
	float Elapsed = 0.f;
	float SinceFront = 0.f;
	int32 Fronts = 0;
	bool bHeld = false;
	bool bForcedRun = false;
	int32 Seed = 0;

private:
	EAshfallWeatherKind Choose(bool bFrontAllowed);
	bool Candidate(EAshfallWeatherKind K, bool bFront) const;
	float Weight(EAshfallWeatherKind K) const;
	void Enter(EAshfallWeatherKind Kind);

	FAshfallWeatherScheduleSettings Settings;
	FRandomStream Rng;
};

struct ASHFALL_API FAshfallWeatherLook
{
	FLinearColor FogTint = FLinearColor(1.06f, 0.93f, 0.76f, 1.f);
	FLinearColor SunTint = FLinearColor(1.f, 0.84f, 0.64f, 1.f);
	float SkyVeil = 0.7f;
	float FillLift = 0.2f;
	float SunDiscDim = 0.6f;
	float AmbientVeil = 0.25f;
	void ReadJson(const TSharedPtr<FJsonObject>& Look);
};

struct ASHFALL_API FAshfallWeatherLighting
{
	/** Scales and blends the clock's evaluated frame; hour, lamp strength, key direction and exposure stay the clock's. */
	static FAshfallDayNightFrame Apply(const FAshfallDayNightFrame& Frame, const FAshfallWeatherMix& Mix, const FAshfallWeatherLook& Look);
};

struct ASHFALL_API FAshfallWeatherRules
{
	/** No front while a primer step is active; with bHoldBeforePrimer the not-yet-started primer counts too. */
	static bool FrontAllowed(bool bHasTutorial, const FString& BermsStep, bool bHoldBeforePrimer);
	static float Visibility(const FAshfallWeatherMix& M);
	/** Slow gust swells in [0, 1]. */
	static float GustEnvelope(float T, float Seed);
	static float WindAmplitude(const FAshfallWeatherMix& M, float GustEnvelope);
	static bool TryParse(const FString& Name, EAshfallWeatherKind& OutKind, bool& bOutFront);
	static FString Name(EAshfallWeatherKind Kind);
	/** Unity Mathf.PerlinNoise stand-in: smooth 2D gradient noise in [0, 1]. */
	static float Noise01(float X, float Y);
};

/**
 * Read-only weather for gameplay (Unity WeatherConditions): droid sight (Visibility), wind for weapons and dust.
 * Without a weather subsystem the values are clear air and no wind.
 */
struct ASHFALL_API FAshfallWeatherConditions
{
	/** 1 = clear air; about 0.45 at a dust front's peak. */
	static float Visibility() { return State.Visibility; }
	/** Unity space (XZ, m/s, gusts included). */
	static FVector Wind() { return State.Wind; }
	static float WindStrength() { return State.WindStrength; }
	static float WindRate() { return State.WindRate; }
	static float DustEmission() { return State.DustEmission; }
	static float RainStrength() { return State.RainStrength; }
	static float CloudCoverageOverride() { return State.CloudCoverageOverride; }
	static bool HasCloudCoverageOverride() { return State.CloudCoverageOverride >= 0.f; }
	static EAshfallWeatherKind Kind() { return State.Kind; }
	static bool IsActive() { return State.bActive; }

	static void Publish(
		EAshfallWeatherKind Kind,
		float Visibility,
		const FVector& Wind,
		float Strength,
		float Rate,
		float Dust,
		float Rain = 0.f,
		float CloudCoverageOverride = -1.f);
	static void Clear();

private:
	struct FState
	{
		bool bActive = false;
		EAshfallWeatherKind Kind = EAshfallWeatherKind::Breezy;
		float Visibility = 1.f;
		FVector Wind = FVector::ZeroVector;
		float WindStrength = 1.f;
		float WindRate = 1.f;
		float DustEmission = 1.f;
		float RainStrength = 0.f;
		float CloudCoverageOverride = -1.f;
	};
	static FState State;
};
