// Ports of Unity Tests/Editor/DayNightTests.cs (ClockMath and DayNightLightingProfile), plus the Unity-to-Unreal key
// light direction and the WardDustbowl fixture (Fixtures/daynight_ward_dustbowl.json, colours converted to linear).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Core/AshfallUnitySpace.h"
#include "World/AshfallDayCycle.h"
#include "World/AshfallDayNight.h"

#include <limits>

namespace AshfallDayNightTests
{
	static FAshfallDayNightFrame Frame(float Hour, float Intensity)
	{
		FAshfallDayNightFrame F;
		F.Hour = Hour;
		F.KeyIntensity = Intensity;
		F.SkyExposure = 1.f;
		F.ReflectionStrength = 1.f;
		return F;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallClockWraps, "Ashfall.DayNight.ClockWrapsWithoutChangingTheDayLength", AshfallTests::Flags)
bool FAshfallClockWraps::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("24 -> 0"), FAshfallClockMath::Wrap(24.f), 0.f, 0.00001f);
	TestEqual(TEXT("-1 -> 23"), FAshfallClockMath::Wrap(-1.f), 23.f, 0.00001f);
	TestEqual(TEXT("49 -> 1"), FAshfallClockMath::Wrap(49.f), 1.f, 0.00001f);
	TestEqual(TEXT("NaN -> 0"), FAshfallClockMath::Wrap(std::numeric_limits<float>::quiet_NaN()), 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallClockFullCycle, "Ashfall.DayNight.FullConfiguredCycleReturnsToStartingTime", AshfallTests::Flags)
bool FAshfallClockFullCycle::RunTest(const FString& Parameters)
{
	double Hour = 12.0;
	for (int32 Index = 0; Index < 2400 * 60; ++Index)
	{
		Hour = FAshfallClockMath::Advance(Hour, 1.f / 60.f, 40.f, 1.f, false, false);
	}
	TestTrue(TEXT("back at noon"), FAshfallClockMath::HourDistance(float(Hour), 12.f) < 0.0001f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallClockPaused, "Ashfall.DayNight.PausedWorldAndPausedClockDoNotAdvance", AshfallTests::Flags)
bool FAshfallClockPaused::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("paused"), FAshfallClockMath::Advance(17.5, 5.f, 40.f, 60.f, true, false), 17.5);
	TestEqual(TEXT("zero delta"), FAshfallClockMath::Advance(17.5, 0.f, 40.f, 60.f, false, false), 17.5);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallClockReducedMotion, "Ashfall.DayNight.ReducedMotionCapsTimelapseWithoutStoppingAnOrdinaryCycle", AshfallTests::Flags)
bool FAshfallClockReducedMotion::RunTest(const FString& Parameters)
{
	const double Ordinary = FAshfallClockMath::Advance(12.0, 10.f, 40.f, 1.f, false, false);
	TestEqual(TEXT("capped"), FAshfallClockMath::Advance(12.0, 10.f, 40.f, 60.f, false, true), Ordinary, 0.000001);
	TestTrue(TEXT("advances"), Ordinary > 12.0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallClockInvalidInputs, "Ashfall.DayNight.InvalidClockInputsCannotPoisonTheLightingState", AshfallTests::Flags)
bool FAshfallClockInvalidInputs::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("NaN delta"), FAshfallClockMath::Advance(12.0, std::numeric_limits<float>::quiet_NaN(), 40.f, 1.f, false, false), 12.0);
	TestEqual(TEXT("zero cycle"), FAshfallClockMath::Advance(12.0, 10.f, 0.f, 1.f, false, false), 12.0);
	TestEqual(TEXT("infinite speed"), FAshfallClockMath::Advance(12.0, 10.f, 40.f, std::numeric_limits<float>::infinity(), false, false), 12.0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallMidnightContinuous, "Ashfall.DayNight.MidnightIsContinuousAndSamplesTheRequestedHour", AshfallTests::Flags)
bool FAshfallMidnightContinuous::RunTest(const FString& Parameters)
{
	using AshfallDayNightTests::Frame;
	FAshfallDayNightProfile Profile;
	Profile.Frames = { Frame(3.f, 0.1f), Frame(12.f, 2.f), Frame(21.f, 0.1f) };
	const FAshfallDayNightFrame Before = Profile.Evaluate(23.999f);
	const FAshfallDayNightFrame After = Profile.Evaluate(0.001f);
	TestEqual(TEXT("continuous"), Before.KeyIntensity, After.KeyIntensity, 0.00001f);
	TestEqual(TEXT("before hour"), Before.Hour, 23.999f, 0.00001f);
	TestEqual(TEXT("after hour"), After.Hour, 0.001f, 0.00001f);
	TestEqual(TEXT("negative wraps"), Profile.Evaluate(-1.f).KeyIntensity, Profile.Evaluate(23.f).KeyIntensity);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAuthoredKeyPreserved, "Ashfall.DayNight.AuthoredKeyIsPreservedExactlyAndInterpolationDoesNotOvershoot", AshfallTests::Flags)
bool FAshfallAuthoredKeyPreserved::RunTest(const FString& Parameters)
{
	using AshfallDayNightTests::Frame;
	FAshfallDayNightFrame Authored = Frame(12.f, 1.73f);
	Authored.KeyEuler = FVector(42.0, 220.6, 0.0);
	Authored.KeyRotation = FAshfallUnityEuler::EulerToQuat(Authored.KeyEuler);
	Authored.AmbientSky = FLinearColor(0.34f, 0.42f, 0.52f);
	Authored.PostExposure = -0.38f;
	FAshfallDayNightProfile Profile;
	Profile.Frames = { Frame(0.f, 0.07f), Authored, Frame(19.f, 0.04f) };
	const FAshfallDayNightFrame Sample = Profile.Evaluate(12.f);
	TestEqual(TEXT("key intensity"), Sample.KeyIntensity, Authored.KeyIntensity, 0.f);
	TestEqual(TEXT("ambient sky"), Sample.AmbientSky, Authored.AmbientSky);
	TestEqual(TEXT("post exposure"), Sample.PostExposure, Authored.PostExposure, 0.f);
	TestTrue(TEXT("key rotation"), FMath::RadiansToDegrees(Sample.KeyRotation.AngularDistance(Authored.KeyRotation)) < 0.02);
	for (int32 Minute = 0; Minute < 24 * 60; ++Minute)
	{
		const float Intensity = Profile.Evaluate(Minute / 60.f).KeyIntensity;
		if (Intensity < 0.0399f || Intensity > 1.7301f)
		{
			AddError(FString::Printf(TEXT("Overshoot at minute %d: %f"), Minute, Intensity));
			break;
		}
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallKeysRejected, "Ashfall.DayNight.DuplicateOrUnorderedKeysAreRejected", AshfallTests::Flags)
bool FAshfallKeysRejected::RunTest(const FString& Parameters)
{
	using AshfallDayNightTests::Frame;
	FAshfallDayNightProfile Profile;
	FString Reason;
	Profile.Frames = { Frame(0.f, 0.1f), Frame(0.f, 1.f) };
	TestFalse(TEXT("duplicate"), Profile.IsValid(Reason));
	Profile.Frames = { Frame(12.f, 0.1f), Frame(0.f, 1.f) };
	TestFalse(TEXT("unordered"), Profile.IsValid(Reason));
	Profile.Frames = { Frame(0.f, 0.1f), Frame(24.f, 1.f) };
	TestFalse(TEXT("24 is out of range"), Profile.IsValid(Reason));
	Profile.Frames = { Frame(0.f, 0.1f), Frame(12.f, 1.f) };
	TestTrue(TEXT("valid"), Profile.IsValid(Reason));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallHourDistance, "Ashfall.DayNight.HourDistanceWrapsMidnight", AshfallTests::Flags)
bool FAshfallHourDistance::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("23.9 to 0.1"), FAshfallClockMath::HourDistance(23.9f, 0.1f), 0.2f, 0.001f);
	TestEqual(TEXT("6 to 18"), FAshfallClockMath::HourDistance(6.f, 18.f), 12.f, 0.001f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallKeyDirection, "Ashfall.DayNight.KeyLightDirectionFollowsTheContractAxes", AshfallTests::Flags)
bool FAshfallKeyDirection::RunTest(const FString& Parameters)
{
	// Unity Quaternion.Euler(90, 0, 0) looks straight down; Euler(0, 90, 0) looks along Unity +X.
	TestEqual(TEXT("pitch 90 forward"), FAshfallUnityEuler::Forward(FAshfallUnityEuler::EulerToQuat(FVector(90.0, 0.0, 0.0))), FVector(0.0, -1.0, 0.0), 1e-5f);
	TestEqual(TEXT("yaw 90 forward"), FAshfallUnityEuler::Forward(FAshfallUnityEuler::EulerToQuat(FVector(0.0, 90.0, 0.0))), FVector(1.0, 0.0, 0.0), 1e-5f);
	TestEqual(TEXT("roll ignored"), FAshfallUnityEuler::Forward(FAshfallUnityEuler::EulerToQuat(FVector(30.0, 40.0, 75.0))),
		FAshfallUnityEuler::Forward(FAshfallUnityEuler::EulerToQuat(FVector(30.0, 40.0, 0.0))), 1e-5f);
	// Unreal (X, Y, Z) = (-Unity.x, Unity.z, Unity.y): down stays down, Unity +X is Unreal -X, Unity +Z is Unreal +Y.
	TestEqual(TEXT("down"), FAshfallUnitySpace::DirectionToUnreal(FVector(0.0, -1.0, 0.0)), FVector(0.0, 0.0, -1.0));
	TestEqual(TEXT("east"), FAshfallUnitySpace::DirectionToUnreal(FVector(1.0, 0.0, 0.0)), FVector(-1.0, 0.0, 0.0));
	TestEqual(TEXT("north"), FAshfallUnitySpace::DirectionToUnreal(FVector(0.0, 0.0, 1.0)), FVector(0.0, 1.0, 0.0));
	const FRotator Down = FAshfallUnityEuler::KeyLightRotation(FAshfallUnityEuler::EulerToQuat(FVector(90.0, 0.0, 0.0)));
	TestEqual(TEXT("light points down"), Down.Vector(), FVector(0.0, 0.0, -1.0), 1e-4f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallDustbowlFixture, "Ashfall.DayNight.WardDustbowlProfileLoadsAndMatchesItsKeys", AshfallTests::Flags)
bool FAshfallDustbowlFixture::RunTest(const FString& Parameters)
{
	FAshfallDayNightProfile Profile;
	FString Error;
	if (!FAshfallDayNightProfile::LoadJsonFile(AshfallTests::Fixture(TEXT("daynight_ward_dustbowl.json")), Profile, Error))
	{
		AddError(Error);
		return false;
	}
	TestEqual(TEXT("eight frames"), Profile.Frames.Num(), 8);
	TestEqual(TEXT("40 minute day"), Profile.RealMinutesPerCycle, 40.f);
	TestEqual(TEXT("starts at 17:00"), Profile.DefaultHour, 17.f);
	TestTrue(TEXT("starts paused"), Profile.bStartPaused);
	const FAshfallDayNightFrame Noon = Profile.Evaluate(12.f);
	TestEqual(TEXT("noon key"), Noon.KeyIntensity, 2.35f, 1e-5f);
	TestEqual(TEXT("noon lamps off"), Noon.LampStrength, 0.f);
	TestEqual(TEXT("noon sun up"), Noon.SunVisibility, 1.f);
	TestTrue(TEXT("noon sun shines downward"), FAshfallUnityEuler::KeyLightRotation(Noon.KeyRotation).Vector().Z < 0.0);
	const FAshfallDayNightFrame Midnight = Profile.Evaluate(0.f);
	TestEqual(TEXT("midnight lamps on"), Midnight.LampStrength, 1.f);
	TestEqual(TEXT("midnight sun down"), Midnight.SunVisibility, 0.f);
	const float Dusk = Profile.Evaluate(18.25f).LampStrength;
	TestTrue(TEXT("lamps come up between 17:30 and 19:00"), Dusk > 0.f && Dusk < 1.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallDayNightExposureOffsetTest, "Ashfall.DayNight.NightExposureOffset", AshfallTests::Flags)
bool FAshfallDayNightExposureOffsetTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("full daylight adds zero night boost"), AAshfallDayCycle::ComputeNightExposureOffset(1.0f, 0.42f), 0.f, 1e-4f);
	TestEqual(TEXT("deep night adds full night boost"), AAshfallDayCycle::ComputeNightExposureOffset(0.0f, 0.42f), 0.42f, 1e-4f);
	const float DuskBoost = AAshfallDayCycle::ComputeNightExposureOffset(0.5f, 0.42f);
	TestTrue(TEXT("mid dusk smoothly interpolates between 0 and 0.42"), DuskBoost > 0.f && DuskBoost < 0.42f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallDayNightProductionNineAm, "Ashfall.DayNight.ProductionProfileStartsBrightAtNineAm", AshfallTests::Flags)
bool FAshfallDayNightProductionNineAm::RunTest(const FString& Parameters)
{
	FAshfallDayNightProfile Profile;
	FString Error;
	if (!FAshfallDayNightProfile::LoadJsonFile(FAshfallDayNightProfile::DefaultJsonPath(), Profile, Error))
	{
		AddError(Error);
		return false;
	}
	TestEqual(TEXT("starts at 09:00"), Profile.DefaultHour, 9.f);
	TestFalse(TEXT("clock runs on start"), Profile.bStartPaused);
	const FAshfallDayNightFrame NineAm = Profile.Evaluate(9.f);
	TestTrue(TEXT("9 AM sun is fully visible"), NineAm.SunVisibility >= 0.99f);
	TestTrue(TEXT("9 AM streetlamps are off"), NineAm.LampStrength <= 0.01f);
	TestTrue(TEXT("9 AM key light is bright"), NineAm.KeyIntensity >= 2.0f);
	return true;
}

#endif
