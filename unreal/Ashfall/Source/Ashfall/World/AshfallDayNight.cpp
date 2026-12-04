#include "World/AshfallDayNight.h"

#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallJson.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallDayNight)

namespace AshfallDayNight
{
	// Unity Mathf.Lerp / Color.Lerp, returning the end values exactly at t = 0 and t = 1 so authored keys survive.
	static float Lerp(float A, float B, float T)
	{
		return T <= 0.f ? A : T >= 1.f ? B : A + (B - A) * T;
	}

	static FLinearColor Lerp(const FLinearColor& A, const FLinearColor& B, float T)
	{
		return T <= 0.f ? A : T >= 1.f ? B : A + (B - A) * T;
	}

	static bool FiniteColor(const FLinearColor& C)
	{
		return FMath::IsFinite(C.R) && FMath::IsFinite(C.G) && FMath::IsFinite(C.B) && C.R >= 0.f && C.G >= 0.f && C.B >= 0.f;
	}
}

FAshfallDayNightFrame FAshfallDayNightFrame::Blend(const FAshfallDayNightFrame& A, const FAshfallDayNightFrame& B, float T)
{
	using AshfallDayNight::Lerp;
	T = FMath::Clamp(T, 0.f, 1.f);
	T = T * T * (3.f - 2.f * T); // Mathf.SmoothStep(0, 1, t)

	FAshfallDayNightFrame R;
	R.Hour = Lerp(A.Hour, B.Hour, T);
	R.KeyRotation = T <= 0.f ? A.KeyRotation : T >= 1.f ? B.KeyRotation : FQuat::Slerp(A.KeyRotation, B.KeyRotation, T);
	R.KeyEuler = T < 0.5f ? A.KeyEuler : B.KeyEuler;
	R.KeyColor = Lerp(A.KeyColor, B.KeyColor, T);
	R.KeyIntensity = Lerp(A.KeyIntensity, B.KeyIntensity, T);
	R.FillColor = Lerp(A.FillColor, B.FillColor, T);
	R.FillIntensity = Lerp(A.FillIntensity, B.FillIntensity, T);
	R.AmbientSky = Lerp(A.AmbientSky, B.AmbientSky, T);
	R.AmbientEquator = Lerp(A.AmbientEquator, B.AmbientEquator, T);
	R.AmbientGround = Lerp(A.AmbientGround, B.AmbientGround, T);
	R.SkyZenith = Lerp(A.SkyZenith, B.SkyZenith, T);
	R.SkyMiddle = Lerp(A.SkyMiddle, B.SkyMiddle, T);
	R.SkyHorizon = Lerp(A.SkyHorizon, B.SkyHorizon, T);
	R.CloudLight = Lerp(A.CloudLight, B.CloudLight, T);
	R.CloudShade = Lerp(A.CloudShade, B.CloudShade, T);
	R.RidgeColor = Lerp(A.RidgeColor, B.RidgeColor, T);
	R.FogColor = Lerp(A.FogColor, B.FogColor, T);
	R.SunVisibility = Lerp(A.SunVisibility, B.SunVisibility, T);
	R.LampStrength = Lerp(A.LampStrength, B.LampStrength, T);
	R.PostExposure = Lerp(A.PostExposure, B.PostExposure, T);
	R.SkyExposure = Lerp(A.SkyExposure, B.SkyExposure, T);
	R.ReflectionStrength = Lerp(A.ReflectionStrength, B.ReflectionStrength, T);
	return R;
}

bool FAshfallDayNightProfile::IsValid(FString& OutReason) const
{
	if (Frames.Num() < 2)
	{
		OutReason = TEXT("At least two lighting frames are required.");
		return false;
	}
	for (int32 Index = 0; Index < Frames.Num(); ++Index)
	{
		const float H = Frames[Index].Hour;
		if (!FMath::IsFinite(H) || H < 0.f || H >= 24.f || (Index > 0 && H <= Frames[Index - 1].Hour))
		{
			OutReason = TEXT("Frame hours must be finite, distinct, increasing and in [0, 24).");
			return false;
		}
	}
	if (!FMath::IsFinite(RealMinutesPerCycle) || RealMinutesPerCycle < 1.f || !FMath::IsFinite(DefaultHour))
	{
		OutReason = TEXT("Clock configuration is invalid.");
		return false;
	}
	for (const FAshfallDayNightFrame& F : Frames)
	{
		const float Values[] = { float(F.KeyEuler.X), float(F.KeyEuler.Y), float(F.KeyEuler.Z), F.KeyIntensity, F.FillIntensity,
			F.PostExposure, F.SkyExposure, F.ReflectionStrength, F.SunVisibility, F.LampStrength };
		for (const float Value : Values)
		{
			if (!FMath::IsFinite(Value))
			{
				OutReason = TEXT("Lighting values must be finite.");
				return false;
			}
		}
		if (F.KeyIntensity < 0.f || F.FillIntensity < 0.f || F.SkyExposure < 0.f || F.ReflectionStrength < 0.f
			|| F.SunVisibility < 0.f || F.SunVisibility > 1.f || F.LampStrength < 0.f || F.LampStrength > 1.f)
		{
			OutReason = TEXT("Lighting intensity and blend values are outside their ranges.");
			return false;
		}
		const FLinearColor Colors[] = { F.KeyColor, F.FillColor, F.AmbientSky, F.AmbientEquator, F.AmbientGround, F.SkyZenith,
			F.SkyMiddle, F.SkyHorizon, F.CloudLight, F.CloudShade, F.RidgeColor, F.FogColor };
		for (const FLinearColor& Color : Colors)
		{
			if (!AshfallDayNight::FiniteColor(Color))
			{
				OutReason = TEXT("Lighting colors must be finite and nonnegative.");
				return false;
			}
		}
	}
	OutReason.Reset();
	return true;
}

FAshfallDayNightFrame FAshfallDayNightProfile::Evaluate(float Hour) const
{
	if (Frames.Num() == 0)
	{
		return FAshfallDayNightFrame();
	}
	Hour = FAshfallClockMath::Wrap(Hour);
	for (int32 Index = 0; Index < Frames.Num(); ++Index)
	{
		const int32 Next = (Index + 1) % Frames.Num();
		const float A = Frames[Index].Hour;
		float B = Frames[Next].Hour;
		float Sample = Hour;
		if (Next == 0)
		{
			B += 24.f;
			if (Sample < A)
			{
				Sample += 24.f;
			}
		}
		if (Sample >= A && Sample <= B)
		{
			FAshfallDayNightFrame Result = FAshfallDayNightFrame::Blend(Frames[Index], Frames[Next], B > A ? (Sample - A) / (B - A) : 0.f);
			Result.Hour = Hour;
			return Result;
		}
	}
	return Frames[0];
}

bool FAshfallDayNightProfile::ParseJson(const FString& JsonText, FAshfallDayNightProfile& OutProfile, FString& OutError)
{
	TSharedPtr<FJsonObject> Root;
	if (!AshfallJson::ParseObject(JsonText, Root, OutError))
	{
		return false;
	}
	OutProfile = FAshfallDayNightProfile();
	OutProfile.RealMinutesPerCycle = float(AshfallJson::GetNumber(Root, TEXT("realMinutesPerCycle"), 40.0));
	OutProfile.DefaultHour = float(AshfallJson::GetNumber(Root, TEXT("defaultHour"), 12.0));
	OutProfile.bStartPaused = AshfallJson::GetBool(Root, TEXT("startPaused"), true);
	for (const TSharedPtr<FJsonObject>& J : AshfallJson::GetObjectArray(Root, TEXT("frames")))
	{
		FAshfallDayNightFrame& F = OutProfile.Frames.AddDefaulted_GetRef();
		F.Hour = float(AshfallJson::GetNumber(J, TEXT("hour")));
		F.KeyEuler = AshfallJson::GetVector3(J, TEXT("keyEuler"));
		F.KeyRotation = FAshfallUnityEuler::EulerToQuat(F.KeyEuler);
		F.KeyColor = AshfallJson::GetColor(J, TEXT("keyColor"), FLinearColor::White);
		F.KeyIntensity = float(AshfallJson::GetNumber(J, TEXT("keyIntensity")));
		F.FillColor = AshfallJson::GetColor(J, TEXT("fillColor"), FLinearColor::White);
		F.FillIntensity = float(AshfallJson::GetNumber(J, TEXT("fillIntensity")));
		F.AmbientSky = AshfallJson::GetColor(J, TEXT("ambientSky"));
		F.AmbientEquator = AshfallJson::GetColor(J, TEXT("ambientEquator"));
		F.AmbientGround = AshfallJson::GetColor(J, TEXT("ambientGround"));
		F.SkyZenith = AshfallJson::GetColor(J, TEXT("skyZenith"));
		F.SkyMiddle = AshfallJson::GetColor(J, TEXT("skyMiddle"));
		F.SkyHorizon = AshfallJson::GetColor(J, TEXT("skyHorizon"));
		F.CloudLight = AshfallJson::GetColor(J, TEXT("cloudLight"));
		F.CloudShade = AshfallJson::GetColor(J, TEXT("cloudShade"));
		F.RidgeColor = AshfallJson::GetColor(J, TEXT("ridgeColor"));
		F.FogColor = AshfallJson::GetColor(J, TEXT("fogColor"));
		F.SunVisibility = float(AshfallJson::GetNumber(J, TEXT("sunVisibility")));
		F.LampStrength = float(AshfallJson::GetNumber(J, TEXT("lampStrength")));
		F.PostExposure = float(AshfallJson::GetNumber(J, TEXT("postExposure")));
		F.SkyExposure = float(AshfallJson::GetNumber(J, TEXT("skyExposure"), 1.0));
		F.ReflectionStrength = float(AshfallJson::GetNumber(J, TEXT("reflectionStrength"), 1.0));
	}
	return OutProfile.IsValid(OutError);
}

bool FAshfallDayNightProfile::LoadJsonFile(const FString& Path, FAshfallDayNightProfile& OutProfile, FString& OutError)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		OutError = FString::Printf(TEXT("Cannot read %s"), *Path);
		return false;
	}
	return ParseJson(Text, OutProfile, OutError);
}

FString FAshfallDayNightProfile::DefaultJsonPath()
{
	return FPaths::Combine(FAshfallDataLoader::JsonDirectory(), TEXT("daynight_ward_dustbowl.json"));
}

float FAshfallClockMath::Wrap(float Hour)
{
	if (!FMath::IsFinite(Hour))
	{
		return 0.f;
	}
	const float Wrapped = FMath::Clamp(Hour - FMath::FloorToFloat(Hour / 24.f) * 24.f, 0.f, 24.f); // Mathf.Repeat
	return Wrapped >= 24.f ? 0.f : Wrapped;
}

float FAshfallClockMath::HourDistance(float A, float B)
{
	// Mathf.DeltaAngle(Wrap(a) * 15, Wrap(b) * 15)
	float Delta = Wrap(B) * 15.f - Wrap(A) * 15.f;
	Delta = Delta - FMath::FloorToFloat(Delta / 360.f) * 360.f;
	if (Delta > 180.f)
	{
		Delta -= 360.f;
	}
	return FMath::Abs(Delta) / 15.f;
}

double FAshfallClockMath::Advance(double Hour, float DeltaSeconds, float CycleMinutes, float Speed, bool bPaused, bool bReducedMotion)
{
	if (bPaused || !FMath::IsFinite(DeltaSeconds) || DeltaSeconds <= 0.f || !FMath::IsFinite(CycleMinutes) || CycleMinutes < 1.f || !FMath::IsFinite(Speed))
	{
		return Hour;
	}
	Speed = FMath::Clamp(Speed, 0.f, bReducedMotion ? 1.f : 120.f);
	return FMath::Fmod(Hour + double(DeltaSeconds) * Speed * 24.0 / (double(CycleMinutes) * 60.0), 24.0);
}

FQuat FAshfallUnityEuler::EulerToQuat(const FVector& EulerDegrees)
{
	const FQuat X(FVector(1.0, 0.0, 0.0), FMath::DegreesToRadians(EulerDegrees.X));
	const FQuat Y(FVector(0.0, 1.0, 0.0), FMath::DegreesToRadians(EulerDegrees.Y));
	const FQuat Z(FVector(0.0, 0.0, 1.0), FMath::DegreesToRadians(EulerDegrees.Z));
	return Y * X * Z;
}

FVector FAshfallUnityEuler::Forward(const FQuat& UnityRotation)
{
	return UnityRotation.RotateVector(FVector(0.0, 0.0, 1.0));
}

FRotator FAshfallUnityEuler::KeyLightRotation(const FQuat& UnityRotation)
{
	return FAshfallUnitySpace::DirectionToUnreal(Forward(UnityRotation)).GetSafeNormal().Rotation();
}
