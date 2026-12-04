#include "Core/AshfallUnitySpace.h"

FVector FAshfallUnitySpace::DirectionToUnreal(const FVector& U)
{
	return FVector(-U.X, U.Z, U.Y);
}

FVector FAshfallUnitySpace::DirectionToUnity(const FVector& R)
{
	// P is symmetric and P * P = I, so the inverse is the same swap.
	return FVector(-R.X, R.Z, R.Y);
}

FVector FAshfallUnitySpace::PositionToUnreal(const FVector& UnityMetres)
{
	return DirectionToUnreal(UnityMetres) * MetresToCm;
}

FVector FAshfallUnitySpace::PositionToUnity(const FVector& UnrealCm)
{
	return DirectionToUnity(UnrealCm) / MetresToCm;
}

FQuat FAshfallUnitySpace::RotationToUnreal(const FQuat& Q)
{
	return FQuat(-Q.X, Q.Z, Q.Y, Q.W);
}

FQuat FAshfallUnitySpace::RotationToUnity(const FQuat& Q)
{
	return FQuat(-Q.X, Q.Z, Q.Y, Q.W);
}

FQuat FAshfallUnitySpace::FacingRotationToUnreal(const FQuat& UnityRotation)
{
	return RotationToUnreal(UnityRotation) * FQuat(FRotator(0.0, 90.0, 0.0));
}

FQuat FAshfallUnitySpace::FacingRotationToUnity(const FQuat& UnrealRotation)
{
	return RotationToUnity(UnrealRotation * FQuat(FRotator(0.0, -90.0, 0.0)));
}

float FAshfallUnitySpace::YawToUnreal(float UnityYaw)
{
	return static_cast<float>(FRotator::NormalizeAxis(UnityYaw + 90.0));
}

float FAshfallUnitySpace::YawToUnity(float UnrealYaw)
{
	return static_cast<float>(FRotator::NormalizeAxis(UnrealYaw - 90.0));
}

float FAshfallUnitySpace::VerticalToHorizontalFov(float VerticalDegrees, float Aspect)
{
	const double HalfV = FMath::DegreesToRadians(VerticalDegrees * 0.5);
	return static_cast<float>(FMath::RadiansToDegrees(2.0 * FMath::Atan(FMath::Tan(HalfV) * Aspect)));
}

float FAshfallUnitySpace::HorizontalToVerticalFov(float HorizontalDegrees, float Aspect)
{
	const double HalfH = FMath::DegreesToRadians(HorizontalDegrees * 0.5);
	return static_cast<float>(FMath::RadiansToDegrees(2.0 * FMath::Atan(FMath::Tan(HalfH) / Aspect)));
}
