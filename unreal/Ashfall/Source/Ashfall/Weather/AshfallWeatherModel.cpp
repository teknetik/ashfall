#include "Weather/AshfallWeatherModel.h"

#include "Game/AshfallJson.h"

FAshfallWeatherConditions::FState FAshfallWeatherConditions::State;

namespace
{
	bool Finite(float V) { return FMath::IsFinite(V); }

	FLinearColor Mul(const FLinearColor& C, const FLinearColor& Tint)
	{
		return FLinearColor(C.R * Tint.R, C.G * Tint.G, C.B * Tint.B, C.A);
	}

	FLinearColor LerpColor(const FLinearColor& A, const FLinearColor& B, float T)
	{
		T = FMath::Clamp(T, 0.f, 1.f);
		return A + (B - A) * T;
	}

	float SmoothStep01(float From, float To, float T)
	{
		// Mathf.SmoothStep(from, to, t)
		T = FMath::Clamp(T, 0.f, 1.f);
		T = -2.f * T * T * T + 3.f * T * T;
		return To * T + From * (1.f - T);
	}

	float InverseLerp(float A, float B, float V)
	{
		return A != B ? FMath::Clamp((V - A) / (B - A), 0.f, 1.f) : 0.f;
	}

	EAshfallWeatherKind KindFromName(const FString& S)
	{
		static const TCHAR* Names[] = { TEXT("Calm"), TEXT("Breezy"), TEXT("Gusting"), TEXT("FrontBuildUp"), TEXT("FrontPeak"), TEXT("FrontClearing") };
		for (int32 I = 0; I < 6; ++I)
		{
			if (S.Equals(Names[I], ESearchCase::IgnoreCase)) return static_cast<EAshfallWeatherKind>(I);
		}
		return EAshfallWeatherKind::Calm;
	}
}

// ---------------------------------------------------------------------------------------------------------- mix

FAshfallWeatherMix FAshfallWeatherMix::Lerp(const FAshfallWeatherMix& A, const FAshfallWeatherMix& B, float T)
{
	T = FMath::Clamp(T, 0.f, 1.f);
	FAshfallWeatherMix M;
	M.WindStrength = FMath::Lerp(A.WindStrength, B.WindStrength, T);
	M.WindRate = FMath::Lerp(A.WindRate, B.WindRate, T);
	M.Gust = FMath::Lerp(A.Gust, B.Gust, T);
	M.Haze = FMath::Lerp(A.Haze, B.Haze, T);
	M.Dust = FMath::Lerp(A.Dust, B.Dust, T);
	M.Sand = FMath::Lerp(A.Sand, B.Sand, T);
	M.SunDim = FMath::Lerp(A.SunDim, B.SunDim, T);
	M.Warmth = FMath::Lerp(A.Warmth, B.Warmth, T);
	return M;
}

float FAshfallWeatherMix::EaseFactor(float Dt, float EaseSeconds)
{
	if (!Finite(EaseSeconds) || EaseSeconds <= 0.0001f) return 1.f;
	return 1.f - FMath::Exp(-3.f * Dt / EaseSeconds);
}

FAshfallWeatherMix FAshfallWeatherMix::Ease(const FAshfallWeatherMix& Current, const FAshfallWeatherMix& Target, float Dt, float MotionSeconds, float LightSeconds)
{
	if (!Finite(Dt) || Dt <= 0.f) return Current;
	const float Km = EaseFactor(Dt, MotionSeconds), Kl = EaseFactor(Dt, LightSeconds);
	FAshfallWeatherMix M;
	M.WindStrength = FMath::Lerp(Current.WindStrength, Target.WindStrength, Km);
	M.WindRate = FMath::Lerp(Current.WindRate, Target.WindRate, Km);
	M.Gust = FMath::Lerp(Current.Gust, Target.Gust, Km);
	M.Dust = FMath::Lerp(Current.Dust, Target.Dust, Km);
	M.Sand = FMath::Lerp(Current.Sand, Target.Sand, Km);
	M.Haze = FMath::Lerp(Current.Haze, Target.Haze, Kl);
	M.SunDim = FMath::Lerp(Current.SunDim, Target.SunDim, Kl);
	M.Warmth = FMath::Lerp(Current.Warmth, Target.Warmth, Kl);
	return M;
}

float FAshfallWeatherMix::LightDifference(const FAshfallWeatherMix& O) const
{
	return FMath::Max3(FMath::Abs(Haze - O.Haze), FMath::Abs(SunDim - O.SunDim), FMath::Abs(Warmth - O.Warmth));
}

float FAshfallWeatherMix::MaxDifference(const FAshfallWeatherMix& O) const
{
	return FMath::Max(LightDifference(O), FMath::Max3(FMath::Abs(WindStrength - O.WindStrength), FMath::Abs(WindRate - O.WindRate),
		FMath::Max3(FMath::Abs(Gust - O.Gust), FMath::Abs(Dust - O.Dust), FMath::Abs(Sand - O.Sand))));
}

// ---------------------------------------------------------------------------------------------------------- settings

TArray<FAshfallWeatherStateSettings> FAshfallWeatherScheduleSettings::CreateDefaultStates()
{
	auto S = [](EAshfallWeatherKind K, float Min, float Max, float W, float Ease, float Strength, float Rate, float Gust, float Haze, float Dust, float Sand, float SunDim, float Warmth)
	{
		FAshfallWeatherStateSettings St;
		St.Kind = K; St.MinSeconds = Min; St.MaxSeconds = Max; St.Weight = W; St.EaseSeconds = Ease;
		St.Mix.WindStrength = Strength; St.Mix.WindRate = Rate; St.Mix.Gust = Gust; St.Mix.Haze = Haze;
		St.Mix.Dust = Dust; St.Mix.Sand = Sand; St.Mix.SunDim = SunDim; St.Mix.Warmth = Warmth;
		return St;
	};
	// Same table as WeatherScheduleSettings.CreateDefaultStates (Breezy is the accepted look).
	return {
		S(EAshfallWeatherKind::Calm,          150, 360, 1.f,   25, .85f, .9f,  .05f, 1.f,   .75f, 0.f,  0.f,  0.f),
		S(EAshfallWeatherKind::Breezy,        150, 360, 1.4f,  25, 1.f,  1.f,  .2f,  1.f,   1.f,  0.f,  0.f,  0.f),
		S(EAshfallWeatherKind::Gusting,        90, 210, .9f,   20, 1.3f, 1.15f, .55f, 1.08f, 1.4f, 0.f,  0.f,  .05f),
		S(EAshfallWeatherKind::FrontBuildUp,   70, 100, .45f,  60, 1.45f, 1.25f, .5f, 1.5f,  1.7f, .35f, .2f,  .35f),
		S(EAshfallWeatherKind::FrontPeak,     100, 180, 0.f,   30, 1.7f, 1.35f, .4f,  2.2f,  2.f,  1.f,  .4f,  .8f),
		S(EAshfallWeatherKind::FrontClearing,  70, 110, 0.f,   60, 1.15f, 1.1f, .3f,  1.3f,  1.3f, .2f,  .1f,  .25f),
	};
}

const FAshfallWeatherStateSettings& FAshfallWeatherScheduleSettings::For(EAshfallWeatherKind Kind) const
{
	for (const FAshfallWeatherStateSettings& S : States)
	{
		if (S.Kind == Kind) return S;
	}
	static const TArray<FAshfallWeatherStateSettings> Defaults = CreateDefaultStates();
	return Defaults[static_cast<int32>(Kind)];
}

void FAshfallWeatherScheduleSettings::ReadJson(const TSharedPtr<FJsonObject>& Schedule)
{
	if (!Schedule.IsValid()) return;
	Seed = AshfallJson::GetInt(Schedule, TEXT("seed"), Seed);
	StartGraceSeconds = AshfallJson::GetNumber(Schedule, TEXT("startGraceSeconds"), StartGraceSeconds);
	FirstFrontEarliestSeconds = AshfallJson::GetNumber(Schedule, TEXT("firstFrontEarliestSeconds"), FirstFrontEarliestSeconds);
	MinSecondsBetweenFronts = AshfallJson::GetNumber(Schedule, TEXT("minSecondsBetweenFronts"), MinSecondsBetweenFronts);
	const TArray<TSharedPtr<FJsonObject>> Js = AshfallJson::GetObjectArray(Schedule, TEXT("states"));
	if (Js.Num() == 0) return;
	States.Reset();
	for (const TSharedPtr<FJsonObject>& J : Js)
	{
		FAshfallWeatherStateSettings S;
		S.Kind = KindFromName(AshfallJson::GetString(J, TEXT("kind")));
		S.MinSeconds = AshfallJson::GetNumber(J, TEXT("minSeconds"), S.MinSeconds);
		S.MaxSeconds = AshfallJson::GetNumber(J, TEXT("maxSeconds"), S.MaxSeconds);
		S.Weight = AshfallJson::GetNumber(J, TEXT("weight"), S.Weight);
		S.EaseSeconds = AshfallJson::GetNumber(J, TEXT("easeSeconds"), S.EaseSeconds);
		if (TSharedPtr<FJsonObject> M = AshfallJson::GetObject(J, TEXT("mix")))
		{
			S.Mix.WindStrength = AshfallJson::GetNumber(M, TEXT("windStrength"), 1);
			S.Mix.WindRate = AshfallJson::GetNumber(M, TEXT("windRate"), 1);
			S.Mix.Gust = AshfallJson::GetNumber(M, TEXT("gust"), 0);
			S.Mix.Haze = AshfallJson::GetNumber(M, TEXT("haze"), 1);
			S.Mix.Dust = AshfallJson::GetNumber(M, TEXT("dust"), 1);
			S.Mix.Sand = AshfallJson::GetNumber(M, TEXT("sand"), 0);
			S.Mix.SunDim = AshfallJson::GetNumber(M, TEXT("sunDim"), 0);
			S.Mix.Warmth = AshfallJson::GetNumber(M, TEXT("warmth"), 0);
		}
		States.Add(S);
	}
}

void FAshfallWeatherLook::ReadJson(const TSharedPtr<FJsonObject>& Look)
{
	if (!Look.IsValid()) return;
	FogTint = AshfallJson::GetColor(Look, TEXT("fogTint"), FogTint);
	SunTint = AshfallJson::GetColor(Look, TEXT("sunTint"), SunTint);
	SkyVeil = AshfallJson::GetNumber(Look, TEXT("skyVeil"), SkyVeil);
	FillLift = AshfallJson::GetNumber(Look, TEXT("fillLift"), FillLift);
	SunDiscDim = AshfallJson::GetNumber(Look, TEXT("sunDiscDim"), SunDiscDim);
	AmbientVeil = AshfallJson::GetNumber(Look, TEXT("ambientVeil"), AmbientVeil);
}

// ---------------------------------------------------------------------------------------------------------- schedule

FAshfallWeatherSchedule::FAshfallWeatherSchedule(const FAshfallWeatherScheduleSettings& InSettings, int32 InSeed)
	: Settings(InSettings)
{
	Reset(InSeed);
}

void FAshfallWeatherSchedule::Reset(int32 InSeed)
{
	Seed = InSeed;
	Rng.Initialize(InSeed);
	Elapsed = 0.f; SinceFront = 0.f; Fronts = 0; bHeld = false; bForcedRun = false;
	Enter(EAshfallWeatherKind::Calm);
}

bool FAshfallWeatherSchedule::FrontEligible(bool bFrontAllowed) const
{
	return bFrontAllowed && !InGrace() && Elapsed >= Settings.FirstFrontEarliestSeconds &&
		(Fronts == 0 || SinceFront >= Settings.MinSecondsBetweenFronts);
}

bool FAshfallWeatherSchedule::Tick(float Dt, bool bFrontAllowed)
{
	if (!Finite(Dt) || Dt <= 0.f) return false;
	Elapsed += Dt;
	if (!IsFront(Current)) SinceFront += Dt;
	if (bHeld) return false;
	// A tutorial step began (or the grace window applies) mid-front: let it clear instead of cutting it off.
	if (!bFrontAllowed && !bForcedRun && (Current == EAshfallWeatherKind::FrontBuildUp || Current == EAshfallWeatherKind::FrontPeak))
	{
		Enter(EAshfallWeatherKind::FrontClearing);
		return true;
	}
	Remaining -= Dt;
	if (Remaining > 0.f) return false;
	const EAshfallWeatherKind Before = Current;
	switch (Current)
	{
	case EAshfallWeatherKind::FrontBuildUp: Enter(EAshfallWeatherKind::FrontPeak); break;
	case EAshfallWeatherKind::FrontPeak: Enter(EAshfallWeatherKind::FrontClearing); break;
	case EAshfallWeatherKind::FrontClearing: SinceFront = 0.f; bForcedRun = false; Enter(Choose(bFrontAllowed)); break;
	default: bForcedRun = false; Enter(Choose(bFrontAllowed)); break;
	}
	return Current != Before;
}

void FAshfallWeatherSchedule::Force(EAshfallWeatherKind Kind, bool bHold)
{
	bHeld = bHold;
	bForcedRun = !bHold;
	Enter(Kind);
}

EAshfallWeatherKind FAshfallWeatherSchedule::Choose(bool bFrontAllowed)
{
	static const EAshfallWeatherKind Choosable[] = { EAshfallWeatherKind::Calm, EAshfallWeatherKind::Breezy, EAshfallWeatherKind::Gusting, EAshfallWeatherKind::FrontBuildUp };
	if (InGrace()) return EAshfallWeatherKind::Calm;
	const bool bFront = FrontEligible(bFrontAllowed);
	float Total = 0.f;
	for (EAshfallWeatherKind K : Choosable) if (Candidate(K, bFront)) Total += Weight(K);
	if (Total <= 0.f) return Current == EAshfallWeatherKind::Calm ? EAshfallWeatherKind::Breezy : EAshfallWeatherKind::Calm;
	double Pick = double(Rng.GetFraction()) * Total;
	for (EAshfallWeatherKind K : Choosable)
	{
		if (!Candidate(K, bFront)) continue;
		Pick -= Weight(K);
		if (Pick <= 0.0) return K;
	}
	for (EAshfallWeatherKind K : Choosable) if (Candidate(K, bFront)) return K;
	return EAshfallWeatherKind::Calm;
}

bool FAshfallWeatherSchedule::Candidate(EAshfallWeatherKind K, bool bFront) const
{
	return K != Current && Weight(K) > 0.f && (K != EAshfallWeatherKind::FrontBuildUp || bFront);
}

float FAshfallWeatherSchedule::Weight(EAshfallWeatherKind K) const
{
	return FMath::Max(0.f, Settings.For(K).Weight);
}

void FAshfallWeatherSchedule::Enter(EAshfallWeatherKind Kind)
{
	if (Kind == EAshfallWeatherKind::FrontBuildUp && !IsFront(Current) && !bHeld) ++Fronts;
	Current = Kind;
	const FAshfallWeatherStateSettings& S = Settings.For(Kind);
	const float Min = FMath::Max(1.f, S.MinSeconds), Max = FMath::Max(Min, S.MaxSeconds);
	Remaining = FMath::Lerp(Min, Max, Rng.GetFraction());
}

// ---------------------------------------------------------------------------------------------------------- lighting

FAshfallDayNightFrame FAshfallWeatherLighting::Apply(const FAshfallDayNightFrame& In, const FAshfallWeatherMix& M, const FAshfallWeatherLook& Look)
{
	const float W = FMath::Clamp(M.Warmth, 0.f, 1.f), D = FMath::Clamp(M.SunDim, 0.f, 1.f);
	if (W <= 0.f && D <= 0.f) return In;
	FAshfallDayNightFrame F = In;
	F.KeyIntensity *= 1.f - D;
	F.KeyColor = Mul(F.KeyColor, LerpColor(FLinearColor::White, Look.SunTint, W));
	F.FillIntensity *= 1.f + Look.FillLift * D;
	F.SunVisibility = FMath::Clamp(F.SunVisibility * (1.f - Look.SunDiscDim * D), 0.f, 1.f);
	const FLinearColor Fog = Mul(F.FogColor, LerpColor(FLinearColor::White, Look.FogTint, W));
	F.FogColor = Fog;
	const float Veil = Look.SkyVeil * W;
	F.SkyHorizon = LerpColor(F.SkyHorizon, Fog, Veil);
	F.SkyMiddle = LerpColor(F.SkyMiddle, Fog, Veil * .7f);
	F.SkyZenith = LerpColor(F.SkyZenith, Fog, Veil * .4f);
	F.CloudLight = LerpColor(F.CloudLight, Fog, Veil * .5f);
	F.CloudShade = LerpColor(F.CloudShade, Fog, Veil * .5f);
	F.RidgeColor = LerpColor(F.RidgeColor, Fog, Veil);
	F.AmbientEquator = LerpColor(F.AmbientEquator, Fog, Look.AmbientVeil * W);
	return F;
}

// ---------------------------------------------------------------------------------------------------------- rules

bool FAshfallWeatherRules::FrontAllowed(bool bHasTutorial, const FString& BermsStep, bool bHoldBeforePrimer)
{
	return !bHasTutorial || BermsStep == TEXT("Complete") || (!bHoldBeforePrimer && BermsStep == TEXT("Approach"));
}

float FAshfallWeatherRules::Visibility(const FAshfallWeatherMix& M)
{
	return FMath::Clamp(1.f / FMath::Max(1.f, M.Haze), 0.f, 1.f);
}

float FAshfallWeatherRules::Noise01(float X, float Y)
{
	// Gradient noise on a hashed lattice, remapped to [0, 1] like Mathf.PerlinNoise.
	auto Hash = [](int32 Ix, int32 Iy)
	{
		uint32 H = uint32(Ix) * 374761393u + uint32(Iy) * 668265263u;
		H = (H ^ (H >> 13)) * 1274126177u;
		return H ^ (H >> 16);
	};
	auto Grad = [&Hash](int32 Ix, int32 Iy, float Dx, float Dy)
	{
		const float A = float(Hash(Ix, Iy) & 0xffff) / 65535.f * 2.f * PI;
		return FMath::Cos(A) * Dx + FMath::Sin(A) * Dy;
	};
	auto Fade = [](float T) { return T * T * T * (T * (T * 6.f - 15.f) + 10.f); };
	const int32 X0 = FMath::FloorToInt(X), Y0 = FMath::FloorToInt(Y);
	const float Fx = X - X0, Fy = Y - Y0;
	const float N00 = Grad(X0, Y0, Fx, Fy), N10 = Grad(X0 + 1, Y0, Fx - 1.f, Fy);
	const float N01 = Grad(X0, Y0 + 1, Fx, Fy - 1.f), N11 = Grad(X0 + 1, Y0 + 1, Fx - 1.f, Fy - 1.f);
	const float U = Fade(Fx), V = Fade(Fy);
	const float N = FMath::Lerp(FMath::Lerp(N00, N10, U), FMath::Lerp(N01, N11, U), V);
	return FMath::Clamp(N * 0.7071f + 0.5f, 0.f, 1.f);
}

float FAshfallWeatherRules::GustEnvelope(float T, float Seed)
{
	const float Raw = Noise01(T, Seed) * .7f + Noise01(T * 3.1f + 17.f, Seed + 7.f) * .3f;
	return SmoothStep01(0.f, 1.f, InverseLerp(.42f, .82f, Raw));
}

float FAshfallWeatherRules::WindAmplitude(const FAshfallWeatherMix& M, float Envelope)
{
	return FMath::Max(0.f, M.WindStrength) * (1.f + FMath::Clamp(M.Gust, 0.f, 1.f) * FMath::Clamp(Envelope, 0.f, 1.f));
}

bool FAshfallWeatherRules::TryParse(const FString& Name, EAshfallWeatherKind& OutKind, bool& bOutFront)
{
	bOutFront = false;
	OutKind = EAshfallWeatherKind::Calm;
	// Case-sensitive like the C# switch.
	if (Name.Equals(TEXT("calm"), ESearchCase::CaseSensitive)) { OutKind = EAshfallWeatherKind::Calm; return true; }
	if (Name.Equals(TEXT("breezy"), ESearchCase::CaseSensitive)) { OutKind = EAshfallWeatherKind::Breezy; return true; }
	if (Name.Equals(TEXT("gusting"), ESearchCase::CaseSensitive)) { OutKind = EAshfallWeatherKind::Gusting; return true; }
	if (Name.Equals(TEXT("buildup"), ESearchCase::CaseSensitive)) { OutKind = EAshfallWeatherKind::FrontBuildUp; return true; }
	if (Name.Equals(TEXT("peak"), ESearchCase::CaseSensitive)) { OutKind = EAshfallWeatherKind::FrontPeak; return true; }
	if (Name.Equals(TEXT("clearing"), ESearchCase::CaseSensitive)) { OutKind = EAshfallWeatherKind::FrontClearing; return true; }
	if (Name.Equals(TEXT("front"), ESearchCase::CaseSensitive)) { OutKind = EAshfallWeatherKind::FrontBuildUp; bOutFront = true; return true; }
	return false;
}

FString FAshfallWeatherRules::Name(EAshfallWeatherKind Kind)
{
	switch (Kind)
	{
	case EAshfallWeatherKind::Calm: return TEXT("calm");
	case EAshfallWeatherKind::Breezy: return TEXT("breezy");
	case EAshfallWeatherKind::Gusting: return TEXT("gusting");
	case EAshfallWeatherKind::FrontBuildUp: return TEXT("buildup");
	case EAshfallWeatherKind::FrontPeak: return TEXT("peak");
	default: return TEXT("clearing");
	}
}

// ---------------------------------------------------------------------------------------------------------- conditions

void FAshfallWeatherConditions::Publish(EAshfallWeatherKind Kind, float InVisibility, const FVector& InWind, float Strength, float Rate, float Dust)
{
	State.bActive = true;
	State.Kind = Kind;
	State.Visibility = FMath::Clamp(InVisibility, 0.f, 1.f);
	State.Wind = InWind;
	State.WindStrength = FMath::Max(0.f, Strength);
	State.WindRate = FMath::Max(0.f, Rate);
	State.DustEmission = FMath::Max(0.f, Dust);
}

void FAshfallWeatherConditions::Clear()
{
	State = FState();
}
