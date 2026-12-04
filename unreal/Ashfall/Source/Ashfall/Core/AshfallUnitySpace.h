#pragma once

#include "CoreMinimal.h"

/**
 * Unity space <-> Unreal space (port/README.md section 2).
 * Unity: metres, left-handed, +Y up, +Z forward. Unreal: centimetres, +Z up, +X forward.
 * Basis P: Unreal (X, Y, Z) = (-Unity.x, Unity.z, Unity.y); det P = +1 and P is its own inverse.
 *
 * Facing: a Unity object looks along local +Z; after conversion that is Unreal local +Y. Unreal actors that face
 * (characters, cameras, lights) look along local +X, so their rotation carries a fixed +90 degree local yaw.
 * Yaw/pitch helpers use the Unity FollowCamera convention: yaw 0 looks along Unity +Z, positive yaw turns towards
 * Unity +X; positive pitch looks down.
 */
struct ASHFALL_API FAshfallUnitySpace
{
	static constexpr double MetresToCm = 100.0;

	/** Unity point (m) to Unreal point (cm). */
	static FVector PositionToUnreal(const FVector& UnityMetres);
	/** Unreal point (cm) to Unity point (m). */
	static FVector PositionToUnity(const FVector& UnrealCm);

	/** Directions and other unitless vectors (no scale). */
	static FVector DirectionToUnreal(const FVector& UnityDirection);
	static FVector DirectionToUnity(const FVector& UnrealDirection);

	/** Object rotation (quaternion [x, y, z, w]): (x, y, z, w) -> (-x, z, y, w). Self-inverse. */
	static FQuat RotationToUnreal(const FQuat& UnityRotation);
	static FQuat RotationToUnity(const FQuat& UnrealRotation);

	/** Rotation of something that faces (camera, light, character): object conversion plus the +90 local yaw. */
	static FQuat FacingRotationToUnreal(const FQuat& UnityRotation);
	static FQuat FacingRotationToUnity(const FQuat& UnrealRotation);

	/** Facing yaw in degrees: Unity yaw 0 (+Z) is Unreal yaw 90 (+Y). */
	static float YawToUnreal(float UnityYaw);
	static float YawToUnity(float UnrealYaw);

	/** Unity positive pitch looks down; Unreal positive pitch looks up. */
	static float PitchToUnreal(float UnityPitch) { return -UnityPitch; }
	static float PitchToUnity(float UnrealPitch) { return -UnrealPitch; }

	/** Unity cameras store vertical FOV, Unreal horizontal. Aspect is width / height. */
	static float VerticalToHorizontalFov(float VerticalDegrees, float Aspect = 16.f / 9.f);
	static float HorizontalToVerticalFov(float HorizontalDegrees, float Aspect = 16.f / 9.f);
};
