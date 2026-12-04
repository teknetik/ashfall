// Unity Tests/Editor/WeatherTests.cs translated (Ashfall.Weather.<Unity test name>), plus the port's own checks that a
// front leaves the lamps to the clock and that the shipped weather data loads.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallJson.h"
#include "Weather/AshfallWeatherModel.h"

#include <limits>

namespace AshfallWeatherTests
{
	using K = EAshfallWeatherKind;

	FAshfallWeatherScheduleSettings Defaults(int32 Seed = 11)
	{
		FAshfallWeatherScheduleSettings S;
		S.Seed = Seed;
		return S;
	}

	TArray<TPair<float, K>> Run(FAshfallWeatherSchedule& S, float Seconds, bool bFrontAllowed, float Step = 1.f)
	{
		TArray<TPair<float, K>> Log;
		Log.Add({ 0.f, S.Current });
		for (float T = 0; T < Seconds; T += Step)
		{
			if (S.Tick(Step, bFrontAllowed)) Log.Add({ S.Elapsed, S.Current });
		}
		return Log;
	}

	FAshfallWeatherScheduleSettings FrontOnly()
	{
		FAshfallWeatherScheduleSettings S;
		S.StartGraceSeconds = 0; S.FirstFrontEarliestSeconds = 0; S.MinSecondsBetweenFronts = 0;
		for (FAshfallWeatherStateSettings& St : S.States) St.Weight = St.Kind == K::FrontBuildUp ? 1.f : 0.f;
		return S;
	}

	FAshfallDayNightFrame Frame(float Hour, float Key, const FLinearColor& Fog)
	{
		FAshfallDayNightFrame F;
		F.Hour = Hour; F.KeyEuler = FVector(40, 30, 0); F.KeyColor = FLinearColor(1, .9f, .8f); F.KeyIntensity = Key;
		F.FillColor = FLinearColor::Gray; F.FillIntensity = .4f; F.AmbientSky = FLinearColor::Gray; F.AmbientEquator = FLinearColor::Gray;
		F.AmbientGround = FLinearColor::Gray; F.SkyZenith = FLinearColor(.3f, .5f, .9f); F.SkyMiddle = FLinearColor(.5f, .6f, .8f);
		F.SkyHorizon = FLinearColor(.8f, .75f, .7f); F.CloudLight = FLinearColor::White; F.CloudShade = FLinearColor::Gray; F.RidgeColor = FLinearColor::Gray;
		F.FogColor = Fog; F.SunVisibility = .9f; F.LampStrength = .3f; F.PostExposure = .2f; F.SkyExposure = 1; F.ReflectionStrength = 1;
		return F;
	}

	bool SameFrame(const FAshfallDayNightFrame& A, const FAshfallDayNightFrame& B)
	{
		return A.KeyIntensity == B.KeyIntensity && A.KeyColor == B.KeyColor && A.FillIntensity == B.FillIntensity && A.SunVisibility == B.SunVisibility &&
			A.FogColor == B.FogColor && A.SkyHorizon == B.SkyHorizon && A.SkyMiddle == B.SkyMiddle && A.SkyZenith == B.SkyZenith &&
			A.CloudLight == B.CloudLight && A.CloudShade == B.CloudShade && A.RidgeColor == B.RidgeColor && A.AmbientEquator == B.AmbientEquator &&
			A.LampStrength == B.LampStrength && A.Hour == B.Hour && A.PostExposure == B.PostExposure;
	}
}

using namespace AshfallWeatherTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherGrace, "Ashfall.Weather.NewGameStaysCalmThroughTheGracePeriod", AshfallTests::Flags)
bool FAshfallWeatherGrace::RunTest(const FString&)
{
	const FAshfallWeatherScheduleSettings Settings = Defaults();
	for (int32 Seed = 1; Seed <= 20; ++Seed)
	{
		FAshfallWeatherSchedule S(Settings, Seed);
		TestTrue(TEXT("starts calm"), S.Current == K::Calm);
		for (float T = 0; T < Settings.StartGraceSeconds - 1; T += 1)
		{
			S.Tick(1, true);
			if (S.Current != K::Calm) { AddError(FString::Printf(TEXT("seed %d left calm at %.0f s"), Seed, S.Elapsed)); return false; }
		}
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherNoFront, "Ashfall.Weather.NoFrontWhileFrontsAreNotAllowed", AshfallTests::Flags)
bool FAshfallWeatherNoFront::RunTest(const FString&)
{
	FAshfallWeatherSchedule S(Defaults(), 5);
	const auto Log = Run(S, 6 * 3600, false);
	TestFalse(TEXT("no front"), Log.ContainsByPredicate([](const TPair<float, K>& E) { return FAshfallWeatherSchedule::IsFront(E.Value); }));
	TestTrue(TEXT("wind still rises and falls"), Log.ContainsByPredicate([](const TPair<float, K>& E) { return E.Value == K::Gusting; }));
	TestTrue(TEXT("breezy appears"), Log.ContainsByPredicate([](const TPair<float, K>& E) { return E.Value == K::Breezy; }));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherGap, "Ashfall.Weather.FrontsRespectFirstStartAndMinimumGap", AshfallTests::Flags)
bool FAshfallWeatherGap::RunTest(const FString&)
{
	const FAshfallWeatherScheduleSettings Settings = Defaults();
	int32 Fronts = 0;
	for (int32 Seed = 1; Seed <= 10; ++Seed)
	{
		FAshfallWeatherSchedule S(Settings, Seed);
		float LastEnd = -1;
		K Prev = S.Current;
		for (float T = 0; T < 8 * 3600; T += 1)
		{
			S.Tick(1, true);
			if (S.Current == Prev) continue;
			if (S.Current == K::FrontBuildUp)
			{
				++Fronts;
				TestTrue(TEXT("first front not too early"), S.Elapsed >= Settings.FirstFrontEarliestSeconds);
				if (LastEnd >= 0) TestTrue(TEXT("gap between fronts"), S.Elapsed - LastEnd >= Settings.MinSecondsBetweenFronts - 1);
			}
			if (Prev == K::FrontClearing) LastEnd = S.Elapsed;
			// Phases only follow one another; peak and clearing are never chosen directly.
			if (S.Current == K::FrontPeak) TestTrue(TEXT("peak follows build-up"), Prev == K::FrontBuildUp);
			if (S.Current == K::FrontClearing) TestTrue(TEXT("clearing follows peak"), Prev == K::FrontPeak);
			Prev = S.Current;
		}
	}
	TestTrue(TEXT("eight hours of play should see a front"), Fronts > 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherSeed, "Ashfall.Weather.SameSeedSameSequence", AshfallTests::Flags)
bool FAshfallWeatherSeed::RunTest(const FString&)
{
	FAshfallWeatherSchedule A(Defaults(), 42), B(Defaults(), 42);
	const auto La = Run(A, 3 * 3600, true), Lb = Run(B, 3 * 3600, true);
	TestEqual(TEXT("same length"), La.Num(), Lb.Num());
	for (int32 I = 0; I < FMath::Min(La.Num(), Lb.Num()); ++I)
	{
		if (La[I].Key != Lb[I].Key || La[I].Value != Lb[I].Value) { AddError(FString::Printf(TEXT("differs at %d"), I)); break; }
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherMidFront, "Ashfall.Weather.TutorialStartingMidFrontClearsItInsteadOfCuttingIt", AshfallTests::Flags)
bool FAshfallWeatherMidFront::RunTest(const FString&)
{
	FAshfallWeatherSchedule S(FrontOnly(), 3);
	for (int32 I = 0; I < 1000 && S.Current != K::FrontBuildUp; ++I) S.Tick(1, true);
	TestTrue(TEXT("a front started"), S.Current == K::FrontBuildUp);
	TestTrue(TEXT("tick reports the change"), S.Tick(.1f, false));
	TestTrue(TEXT("clears"), S.Current == K::FrontClearing);
	for (int32 I = 0; I < 400; ++I) S.Tick(1, false);
	TestFalse(TEXT("over"), FAshfallWeatherSchedule::IsFront(S.Current));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherHold, "Ashfall.Weather.ForcedStatesHoldAndResetReturnsCalm", AshfallTests::Flags)
bool FAshfallWeatherHold::RunTest(const FString&)
{
	FAshfallWeatherSchedule S(Defaults(), 9);
	S.Force(K::FrontPeak, true);
	for (int32 I = 0; I < 3600; ++I) S.Tick(1, false);
	TestTrue(TEXT("held"), S.Current == K::FrontPeak);
	TestTrue(TEXT("held flag"), S.bHeld);
	S.Reset(9);
	TestTrue(TEXT("calm"), S.Current == K::Calm);
	TestFalse(TEXT("not held"), S.bHeld);
	TestEqual(TEXT("elapsed"), S.Elapsed, 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherForcedFront, "Ashfall.Weather.ForcedFrontRunsItsCourseOnce", AshfallTests::Flags)
bool FAshfallWeatherForcedFront::RunTest(const FString&)
{
	FAshfallWeatherSchedule S(Defaults(), 9);
	S.Force(K::FrontBuildUp, false);
	TestEqual(TEXT("one front"), S.Fronts, 1);
	TArray<K> Seen = { S.Current };
	for (int32 I = 0; I < 600; ++I) if (S.Tick(1, false)) Seen.Add(S.Current);
	TestTrue(TEXT("four phases seen"), Seen.Num() >= 4);
	if (Seen.Num() >= 4)
	{
		TestTrue(TEXT("buildup, peak, clearing, calm"), Seen[0] == K::FrontBuildUp && Seen[1] == K::FrontPeak && Seen[2] == K::FrontClearing && Seen[3] == K::Calm);
	}
	TestEqual(TEXT("still one front"), S.Fronts, 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherEase, "Ashfall.Weather.EasingApproachesWithoutOvershoot", AshfallTests::Flags)
bool FAshfallWeatherEase::RunTest(const FString&)
{
	const FAshfallWeatherMix A = FAshfallWeatherMix::Neutral();
	FAshfallWeatherMix B;
	B.WindStrength = 2; B.WindRate = 1.5f; B.Gust = 1; B.Haze = 3; B.Dust = 2; B.Sand = 1; B.SunDim = .5f; B.Warmth = 1;
	TestEqual(TEXT("dt 0"), FAshfallWeatherMix::Ease(A, B, 0, 10, 10).MaxDifference(A), 0.f);
	TestEqual(TEXT("dt NaN"), FAshfallWeatherMix::Ease(A, B, std::numeric_limits<float>::quiet_NaN(), 10, 10).MaxDifference(A), 0.f);
	FAshfallWeatherMix M = A;
	float Last = MAX_flt;
	for (int32 I = 0; I < 100; ++I)
	{
		M = FAshfallWeatherMix::Ease(M, B, .1f, 10, 10);
		const float D = M.MaxDifference(B);
		TestTrue(TEXT("monotone"), D <= Last);
		TestTrue(TEXT("haze in range"), M.Haze >= 1.f && M.Haze <= 3.f);
		Last = D;
	}
	const float Frac = (M.Haze - 1) / 2;
	TestTrue(FString::Printf(TEXT("10 s at 10 s ease is about 95 %% (%.4f)"), Frac), Frac >= .94f && Frac <= .96f);
	TestTrue(TEXT("long dt arrives"), FAshfallWeatherMix::Ease(A, B, 1e6f, 10, 10).MaxDifference(B) < 1e-4f);
	const FAshfallWeatherMix R = FAshfallWeatherMix::Ease(A, B, 1, 10, 25);
	TestTrue(TEXT("slower light easing lags motion"), R.Haze - 1 < R.WindStrength - 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherNeutral, "Ashfall.Weather.NeutralWeatherLeavesTheClockFrameUntouched", AshfallTests::Flags)
bool FAshfallWeatherNeutral::RunTest(const FString&)
{
	const FAshfallDayNightFrame F = Frame(13, 2.2f, FLinearColor(.64f, .47f, .31f));
	const FAshfallWeatherLook Look;
	TestTrue(TEXT("neutral"), SameFrame(FAshfallWeatherLighting::Apply(F, FAshfallWeatherMix::Neutral(), Look), F));
	const FAshfallWeatherScheduleSettings Defaults;
	TestTrue(TEXT("breezy is the accepted look"), SameFrame(FAshfallWeatherLighting::Apply(F, Defaults.For(K::Breezy).Mix, Look), F));
	TestTrue(TEXT("calm"), SameFrame(FAshfallWeatherLighting::Apply(F, Defaults.For(K::Calm).Mix, Look), F));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherScales, "Ashfall.Weather.FrontScalesTheClockValuesInsteadOfReplacingThem", AshfallTests::Flags)
bool FAshfallWeatherScales::RunTest(const FString&)
{
	const FAshfallWeatherMix Peak = FAshfallWeatherScheduleSettings().For(K::FrontPeak).Mix;
	const FAshfallWeatherLook Look;
	const float Hours[3] = { 13.f, 20.5f, 2.f }, Keys[3] = { 2.4f, .15f, 0.f };
	for (int32 I = 0; I < 3; ++I)
	{
		const FLinearColor Fog = FLinearColor(.6f, .45f, .3f) * (Keys[I] > 1 ? 1.f : .2f);
		const FAshfallDayNightFrame F = Frame(Hours[I], Keys[I], Fog);
		const FAshfallDayNightFrame G = FAshfallWeatherLighting::Apply(F, Peak, Look);
		TestEqual(TEXT("key scaled"), G.KeyIntensity, Keys[I] * (1 - Peak.SunDim), 1e-5f);
		TestEqual(TEXT("hour kept"), G.Hour, F.Hour);
		TestEqual(TEXT("lamp strength kept: the lamps follow the clock, a front never switches them"), G.LampStrength, F.LampStrength);
		TestTrue(TEXT("key direction kept"), G.KeyEuler == F.KeyEuler);
		TestEqual(TEXT("exposure kept"), G.PostExposure, F.PostExposure);
		TestTrue(TEXT("sun dimmer"), G.SunVisibility < F.SunVisibility);
		for (const FLinearColor& C : { G.FogColor, G.SkyHorizon, G.SkyZenith, G.KeyColor, G.AmbientEquator })
		{
			TestTrue(TEXT("non-negative"), C.R >= 0 && C.G >= 0 && C.B >= 0);
		}
		TestTrue(TEXT("warmer fog"), G.FogColor.R / FMath::Max(1e-4f, G.FogColor.B) > F.FogColor.R / F.FogColor.B);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherPrimer, "Ashfall.Weather.FrontsWaitForThePrimer", AshfallTests::Flags)
bool FAshfallWeatherPrimer::RunTest(const FString&)
{
	TestTrue(TEXT("no primer in the scene"), FAshfallWeatherRules::FrontAllowed(false, TEXT("Approach"), true));
	TestFalse(TEXT("primer not started, held"), FAshfallWeatherRules::FrontAllowed(true, TEXT("Approach"), true));
	TestTrue(TEXT("primer not started, not held"), FAshfallWeatherRules::FrontAllowed(true, TEXT("Approach"), false));
	for (const TCHAR* Step : { TEXT("TakePistol"), TEXT("Draw"), TEXT("Targets"), TEXT("FirstContact"), TEXT("Depot") })
	{
		TestFalse(Step, FAshfallWeatherRules::FrontAllowed(true, Step, true));
		TestFalse(Step, FAshfallWeatherRules::FrontAllowed(true, Step, false));
	}
	TestTrue(TEXT("complete"), FAshfallWeatherRules::FrontAllowed(true, TEXT("Complete"), true));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherNames, "Ashfall.Weather.VisibilityWindAndNames", AshfallTests::Flags)
bool FAshfallWeatherNames::RunTest(const FString&)
{
	TestEqual(TEXT("clear"), FAshfallWeatherRules::Visibility(FAshfallWeatherMix::Neutral()), 1.f);
	const FAshfallWeatherMix Peak = FAshfallWeatherScheduleSettings().For(K::FrontPeak).Mix;
	const float Vis = FAshfallWeatherRules::Visibility(Peak);
	TestTrue(TEXT("peak visibility .3-.6"), Vis >= .3f && Vis <= .6f);
	TestEqual(TEXT("neutral amplitude"), FAshfallWeatherRules::WindAmplitude(FAshfallWeatherMix::Neutral(), 1), 1.f);
	TestEqual(TEXT("no gust"), FAshfallWeatherRules::WindAmplitude(Peak, 0), Peak.WindStrength);
	TestEqual(TEXT("full gust"), FAshfallWeatherRules::WindAmplitude(Peak, 1), Peak.WindStrength * (1 + Peak.Gust), 1e-5f);
	for (float T = 0; T < 200; T += .37f)
	{
		const float E = FAshfallWeatherRules::GustEnvelope(T, 3);
		if (E < 0.f || E > 1.f) { AddError(FString::Printf(TEXT("envelope %.3f at %.2f"), E, T)); break; }
	}
	for (K Kind : { K::Calm, K::Breezy, K::Gusting, K::FrontBuildUp, K::FrontPeak, K::FrontClearing })
	{
		K Parsed; bool bFront = true;
		TestTrue(TEXT("parses"), FAshfallWeatherRules::TryParse(FAshfallWeatherRules::Name(Kind), Parsed, bFront));
		TestTrue(TEXT("round trip"), Parsed == Kind);
		TestFalse(TEXT("not a front run"), bFront);
	}
	K F; bool bRun = false;
	TestTrue(TEXT("front"), FAshfallWeatherRules::TryParse(TEXT("front"), F, bRun) && F == K::FrontBuildUp && bRun);
	TestFalse(TEXT("storm"), FAshfallWeatherRules::TryParse(TEXT("storm"), F, bRun));
	TestFalse(TEXT("empty"), FAshfallWeatherRules::TryParse(FString(), F, bRun));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherClearAir, "Ashfall.Weather.WithoutWeatherGameplaySeesClearStillAir", AshfallTests::Flags)
bool FAshfallWeatherClearAir::RunTest(const FString&)
{
	FAshfallWeatherConditions::Clear();
	TestFalse(TEXT("inactive"), FAshfallWeatherConditions::IsActive());
	TestEqual(TEXT("visibility"), FAshfallWeatherConditions::Visibility(), 1.f);
	TestTrue(TEXT("no wind"), FAshfallWeatherConditions::Wind().IsZero());
	TestEqual(TEXT("rate"), FAshfallWeatherConditions::WindRate(), 1.f);
	TestEqual(TEXT("dust"), FAshfallWeatherConditions::DustEmission(), 1.f);
	// Publish then Clear restores clear air (the subsystem clears on world teardown).
	FAshfallWeatherConditions::Publish(K::FrontPeak, .45f, FVector(5, 0, 1), 1.7f, 1.35f, 2.f);
	TestEqual(TEXT("published visibility"), FAshfallWeatherConditions::Visibility(), .45f);
	FAshfallWeatherConditions::Clear();
	TestEqual(TEXT("cleared"), FAshfallWeatherConditions::Visibility(), 1.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWeatherData, "Ashfall.Weather.ShippedScheduleMatchesTheUnityScene", AshfallTests::Flags)
bool FAshfallWeatherData::RunTest(const FString&)
{
	TSharedPtr<FJsonObject> Root;
	FString Error;
	if (!AshfallJson::LoadObjectFile(AshfallTests::PortData(TEXT("atmosphere_weather.json")), Root, Error))
	{
		AddError(TEXT("atmosphere_weather.json: ") + Error);
		return false;
	}
	FAshfallWeatherScheduleSettings S;
	S.ReadJson(AshfallJson::GetObject(Root, TEXT("schedule")));
	TestEqual(TEXT("grace 480 s (8 minutes)"), S.StartGraceSeconds, 480.f);
	TestEqual(TEXT("first front 900 s"), S.FirstFrontEarliestSeconds, 900.f);
	TestEqual(TEXT("gap 1200 s"), S.MinSecondsBetweenFronts, 1200.f);
	TestEqual(TEXT("six states"), S.States.Num(), 6);
	const FAshfallWeatherScheduleSettings D;
	for (int32 I = 0; I < 6; ++I)
	{
		const K Kind = static_cast<K>(I);
		TestTrue(FAshfallWeatherRules::Name(Kind) + TEXT(" mix as the C# defaults"), S.For(Kind).Mix.MaxDifference(D.For(Kind).Mix) < 1e-4f);
	}
	TestTrue(TEXT("holds fronts before the primer"), AshfallJson::GetBool(Root, TEXT("holdFrontsBeforePrimer")));
	TestEqual(TEXT("Ossa announces"), AshfallJson::GetString(Root, TEXT("radioSpeaker")), FString(TEXT("Warden Ossa")));
	TestFalse(TEXT("front line"), AshfallJson::GetString(Root, TEXT("frontLine")).IsEmpty());
	return true;
}

#endif
