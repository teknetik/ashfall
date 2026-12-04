// Day/night keyframes and clock maths. Translation of Unity DayNightLightingProfile.cs (DayNightFrame, ClockMath); the
// DayNightTests Edit Mode tests are ported in Tests/AshfallDayNightTests.cpp. Values stay in Unity space and units;
// AAshfallDayCycle converts when it applies them.
#pragma once

#include "CoreMinimal.h"
#include "AshfallDayNight.generated.h"

/** C# DayNightFrame. Colours linear (contract section 2); KeyEuler in Unity degrees (Quaternion.Euler order). */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallDayNightFrame
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float Hour = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FVector KeyEuler = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor KeyColor = FLinearColor::White;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float KeyIntensity = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor FillColor = FLinearColor::White;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float FillIntensity = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor AmbientSky = FLinearColor::Black;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor AmbientEquator = FLinearColor::Black;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor AmbientGround = FLinearColor::Black;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor SkyZenith = FLinearColor::Black;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor SkyMiddle = FLinearColor::Black;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor SkyHorizon = FLinearColor::Black;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor CloudLight = FLinearColor::Black;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor CloudShade = FLinearColor::Black;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor RidgeColor = FLinearColor::Black;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FLinearColor FogColor = FLinearColor::Black;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float SunVisibility = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float LampStrength = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float PostExposure = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float SkyExposure = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float ReflectionStrength = 1.f;

	/**
	 * The key light's rotation as a quaternion in Unity components (Quaternion.Euler(KeyEuler)). Blend interpolates this
	 * with slerp, as C# does, and stores it here; KeyEuler is left at the nearer frame's value for reference only.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FQuat KeyRotation = FQuat::Identity;

	/** C# DayNightFrame.Blend: smoothstep t, slerp the key rotation, lerp everything else. */
	static FAshfallDayNightFrame Blend(const FAshfallDayNightFrame& A, const FAshfallDayNightFrame& B, float T);
};

/** C# DayNightLightingProfile (the WardDustbowl asset). */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallDayNightProfile
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float RealMinutesPerCycle = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float DefaultHour = 12.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") bool bStartPaused = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FAshfallDayNightFrame> Frames;

	bool IsValid(FString& OutReason) const;
	/** Wraps the hour, finds the bracketing frames (across midnight) and blends them. */
	FAshfallDayNightFrame Evaluate(float Hour) const;

	/** Reads daynight_ward_dustbowl.json (C# field names). Computes each frame's KeyRotation. */
	static bool ParseJson(const FString& JsonText, FAshfallDayNightProfile& OutProfile, FString& OutError);
	static bool LoadJsonFile(const FString& Path, FAshfallDayNightProfile& OutProfile, FString& OutError);
	/** FAshfallDataLoader::JsonDirectory() / daynight_ward_dustbowl.json */
	static FString DefaultJsonPath();
};

/** C# ClockMath. */
struct ASHFALL_API FAshfallClockMath
{
	static bool Finite(double Value) { return FMath::IsFinite(Value); }
	/** Repeat into [0, 24); non-finite becomes 0. */
	static float Wrap(float Hour);
	static float HourDistance(float A, float B);
	static double Advance(double Hour, float DeltaSeconds, float CycleMinutes, float Speed, bool bPaused, bool bReducedMotion);
};

/** The key light's Unity Euler angles and their Unreal direction (axes from Core/AshfallUnitySpace.h, contract section 2). */
struct ASHFALL_API FAshfallUnityEuler
{
	/** Quaternion.Euler(x, y, z) in Unity components: Ry * Rx * Rz. */
	static FQuat EulerToQuat(const FVector& EulerDegrees);
	/** Rotates Unity +Z (forward) by a Unity-space quaternion. */
	static FVector Forward(const FQuat& UnityRotation);
	/** Rotation that points an Unreal light's +X along the Unity key light's forward. */
	static FRotator KeyLightRotation(const FQuat& UnityRotation);
};
