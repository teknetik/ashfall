// A Unity ParticleSystem (atmosphere_effects.json, port/tools/atmosphere) translated to the parameters of the GPU sprite
// cloud: a static mesh of N quads whose material (M_AshfallSprite*, built by the importer step `atmosphere`) places
// each quad analytically from a simulation time, so no Niagara asset and no per-frame CPU particle work is needed.
// Each quad is a spawn slot; slot i spawns at i / Rate and every Period = max(N / Rate, LifeMax) seconds after.
// Engine-free (tested); positions here are Unreal world centimetres.
#pragma once

#include "CoreMinimal.h"

class FJsonObject;

enum class EAshfallSpriteBlend : uint8 { AlphaLit, Additive };
enum class EAshfallSpriteShape : uint8 { Cone = 0, Box = 1, Circle = 2, Point = 3 };

struct ASHFALL_API FAshfallSpriteEmitter
{
	FString Name;
	FString Path;
	/** Unreal world cm. */
	FVector Position = FVector::ZeroVector;
	/** Shape axes in Unreal world space (unit): Axis = Unity shape +Z (emission direction), U/V span the base. */
	FVector Axis = FVector::UpVector, U = FVector::ForwardVector, V = FVector::RightVector;
	EAshfallSpriteShape Shape = EAshfallSpriteShape::Cone;
	float ShapeRadius = 0.f;       // cm
	float ShapeAngle = 0.f;        // degrees
	FVector ShapeBox = FVector::ZeroVector; // full size along U, V, Axis in cm
	float LifeMin = 1.f, LifeMax = 1.f;
	float SpeedMin = 0.f, SpeedMax = 0.f; // cm/s along the shape direction
	float SizeMin = 10.f, SizeMax = 10.f; // cm
	float SizeStart = 1.f, SizeEnd = 1.f; // size over lifetime (first and last key)
	float RotationRange = 0.f;     // radians, random start rotation
	FVector VelMin = FVector::ZeroVector, VelMax = FVector::ZeroVector; // velocity over lifetime, cm/s, world
	float Noise = 0.f;             // cm amplitude of the wobble
	float NoiseFrequency = .5f;
	float Rate = 1.f;              // particles / s (Unity rateOverTime)
	int32 MaxParticles = 64;
	bool bPrewarm = false;
	bool bFollowsViewer = false;   // windborne dust: world-anchored field wrapped around the viewer
	FLinearColor StartColor = FLinearColor::White;
	FLinearColor ColorStart = FLinearColor::White, ColorEnd = FLinearColor::White; // gradient colour keys (first, last)
	FVector4f AlphaT = FVector4f(0, .2f, .8f, 1), AlphaA = FVector4f(0, 1, 1, 0);  // up to four alpha keys
	FLinearColor MaterialColor = FLinearColor::White;
	EAshfallSpriteBlend Blend = EAshfallSpriteBlend::AlphaLit;
	bool bStretched = false;
	float LengthScale = 0.f, VelocityScale = 0.f;
	FString Texture;               // Unity asset path of the sprite texture
	FString Group;                 // owning AmbientLife / atmosphere group name

	/** Slots needed for the steady state at MaxEmissionScale (capped by Unity's maxParticles x that scale). */
	int32 SlotCount(float MaxEmissionScale = 1.f) const;
	/** Seconds between two spawns of the same slot. */
	static float Period(int32 Slots, float Rate, float LifeMax);
	/** Steady-state number of live particles. */
	float ExpectedAlive(float EmissionScale = 1.f) const;
	/** Rough world radius the particles can reach (cm), for the component bounds. */
	float ReachRadius() const;

	/** From one entry of atmosphere_effects.json "systems" (Unity space and units). */
	static bool FromJson(const TSharedPtr<FJsonObject>& System, FAshfallSpriteEmitter& Out, FString& OutError);
};
