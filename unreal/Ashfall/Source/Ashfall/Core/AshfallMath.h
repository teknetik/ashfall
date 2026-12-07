#pragma once

#include "CoreMinimal.h"

namespace AshfallMath
{
	inline float Clamp01(float V) { return FMath::Clamp(V, 0.f, 1.f); }

	inline float LerpClamped(float A, float B, float T) { return A + (B - A) * Clamp01(T); }

	inline float SmoothStep01(float T)
	{
		T = Clamp01(T);
		return T * T * (3.f - 2.f * T);
	}

	inline float InverseLerp(float A, float B, float V)
	{
		return A != B ? Clamp01((V - A) / (B - A)) : 0.f;
	}

	inline float Repeat(float T, float Length)
	{
		return Length > 0.f ? FMath::Clamp(T - FMath::FloorToFloat(T / Length) * Length, 0.f, Length) : 0.f;
	}

	/** Zeroes the Unity vertical (+Y) component of a Unity-space vector. */
	inline FVector FlatUnity(const FVector& V) { return FVector(V.X, 0.0, V.Z); }
}
