#include "Audio/AshfallAudioMix.h"

#include "Game/AshfallSessionSubsystem.h"

FString FAshfallAudioMix::UnityStateName(EAshfallModal Modal)
{
	switch (Modal)
	{
	case EAshfallModal::None: return TEXT("Play");
	case EAshfallModal::Dialogue: return TEXT("Dialogue");
	case EAshfallModal::Shop: return TEXT("Shop");
	case EAshfallModal::Paused: return TEXT("Paused");
	case EAshfallModal::Inventory: return TEXT("Inventory");
	case EAshfallModal::Journal: return TEXT("Journal");
	case EAshfallModal::Map: return TEXT("Map");
	case EAshfallModal::Stash: return TEXT("Stash");
	case EAshfallModal::Rest: return TEXT("Rest");
	case EAshfallModal::Fabricator: return TEXT("Fabricator");
	case EAshfallModal::Assembly: return TEXT("Assembly");
	case EAshfallModal::Loot: return TEXT("Loot");
	case EAshfallModal::MainMenu: return TEXT("MainMenu");
	default: return TEXT("Play");
	}
}

float FAshfallAudioMix::TargetMusicDuck(const FString& State, float DialogueLevel, float TravelLevel)
{
	if (State == TEXT("Grid")) return FMath::Clamp(TravelLevel, 0.f, 1.f);
	static const TCHAR* Ducked[] = { TEXT("Dialogue"), TEXT("Shop"), TEXT("Stash"), TEXT("Rest"), TEXT("Fabricator"),
		TEXT("Map"), TEXT("Journal"), TEXT("Inventory"), TEXT("Paused"), TEXT("Settings") };
	for (const TCHAR* D : Ducked)
	{
		if (State == D) return FMath::Clamp(DialogueLevel, 0.f, 1.f);
	}
	return 1.f;
}

float FAshfallAudioMix::StepDuck(float Current, float Target, float DeltaTime, float AttackSeconds, float ReleaseSeconds)
{
	Target = FMath::Clamp(Target, 0.f, 1.f);
	if (!FMath::IsFinite(Current)) Current = Target;
	if (!FMath::IsFinite(DeltaTime) || DeltaTime <= 0.f) return Current;
	const float Duration = Target < Current ? FMath::Max(.05f, AttackSeconds) : FMath::Max(.05f, ReleaseSeconds);
	const float K = 1.f - FMath::Exp(-3.f * DeltaTime / Duration);
	const float Next = FMath::Lerp(Current, Target, K);
	return FMath::Abs(Next - Target) < .001f ? Target : Next;
}

void FAshfallAudioMix::EqualPowerCrossfade(float T, float& OutGain, float& InGain)
{
	T = FMath::Clamp(T, 0.f, 1.f);
	const float Angle = T * PI * .5f;
	OutGain = FMath::Cos(Angle);
	InGain = FMath::Sin(Angle);
}

int32 FAshfallAudioMix::NextPlayableTrack(const TArray<FString>& Playlist, int32 CurrentIndex)
{
	const int32 N = Playlist.Num();
	if (N == 0) return -1;
	const int32 Start = ((CurrentIndex + 1) % N + N) % N;
	for (int32 I = 0; I < N; ++I)
	{
		const int32 Idx = (Start + I) % N;
		if (!Playlist[Idx].IsEmpty()) return Idx;
	}
	return -1;
}

int32 FAshfallAudioMix::IndexOfTrack(const TArray<FString>& Playlist, const FString& Name)
{
	if (Name.IsEmpty()) return -1;
	for (int32 I = 0; I < Playlist.Num(); ++I)
	{
		if (!Playlist[I].IsEmpty() && Playlist[I].Equals(Name, ESearchCase::CaseSensitive)) return I;
	}
	return -1;
}

TArray<int32> FAshfallAudioMix::ShuffledOrder(const TArray<FString>& Playlist, int32 AvoidFirst, FRandomStream& Random)
{
	TArray<int32> Order;
	for (int32 I = 0; I < Playlist.Num(); ++I)
	{
		if (!Playlist[I].IsEmpty()) Order.Add(I);
	}
	for (int32 I = Order.Num() - 1; I > 0; --I)
	{
		const int32 J = Random.RandRange(0, I);
		Order.Swap(I, J);
	}
	if (Order.Num() > 1 && Order[0] == AvoidFirst)
	{
		const int32 J = 1 + Random.RandRange(0, Order.Num() - 2);
		Order.Swap(0, J);
	}
	return Order;
}

int32 FAshfallAudioMix::AdvanceShuffle(const TArray<FString>& Playlist, TArray<int32>& Order, int32& Position, int32 Current, FRandomStream& Random)
{
	const int32 N = Playlist.Num();
	for (int32 Round = 0; Round < 2; ++Round)
	{
		++Position;
		while (Position < Order.Num())
		{
			const int32 Idx = Order[Position];
			if (Idx >= 0 && Idx < N && !Playlist[Idx].IsEmpty() && Idx != Current) return Idx;
			++Position;
		}
		Order = ShuffledOrder(Playlist, Current, Random);
		Position = -1;
		if (Order.Num() == 0) return -1;
	}
	Position = 0;
	return Order[0];
}

// ---------------------------------------------------------------------------------------------------------- rolloff

namespace
{
	float EvalCurve(const TArray<FVector2f>& Keys, float T)
	{
		if (Keys.Num() == 0) return 1.f;
		if (T <= Keys[0].X) return Keys[0].Y;
		for (int32 I = 1; I < Keys.Num(); ++I)
		{
			if (T <= Keys[I].X)
			{
				const float Span = Keys[I].X - Keys[I - 1].X;
				const float A = Span > 0.f ? (T - Keys[I - 1].X) / Span : 1.f;
				return FMath::Lerp(Keys[I - 1].Y, Keys[I].Y, A);
			}
		}
		return Keys.Last().Y;
	}
}

float FAshfallAttenuationPlan::UnityGain(EAshfallRolloff Mode, float MinD, float MaxD, const TArray<FVector2f>& Curve, float D)
{
	MinD = FMath::Max(0.f, MinD);
	MaxD = FMath::Max(MinD + 0.001f, MaxD);
	switch (Mode)
	{
	case EAshfallRolloff::Linear:
		return D <= MinD ? 1.f : D >= MaxD ? 0.f : 1.f - (D - MinD) / (MaxD - MinD);
	case EAshfallRolloff::Logarithmic:
		return D <= MinD ? 1.f : MinD / FMath::Min(D, MaxD);
	default:
		return FMath::Clamp(EvalCurve(Curve, FMath::Clamp(D / MaxD, 0.f, 1.f)), 0.f, 1.f);
	}
}

FAshfallAttenuationPlan FAshfallAttenuationPlan::FromUnity(EAshfallRolloff Mode, float MinD, float MaxD, float SpatialBlend, const TArray<FVector2f>& UnityCurve)
{
	FAshfallAttenuationPlan P;
	MinD = FMath::Max(0.f, MinD);
	MaxD = FMath::Max(MinD + 0.01f, MaxD);
	P.bSpatial = SpatialBlend >= 0.5f;
	if (Mode == EAshfallRolloff::Custom)
	{
		// Unity's custom curve starts at distance 0; keep the whole range so the curve is reproduced exactly.
		P.InnerRadius = 0.f;
		P.FalloffDistance = MaxD * 100.f;
		P.bLinear = false;
		for (const FVector2f& K : UnityCurve) P.CurveKeys.Add(FVector2f(FMath::Clamp(K.X, 0.f, 1.f), FMath::Clamp(K.Y, 0.f, 1.f)));
		if (P.CurveKeys.Num() == 0) { P.CurveKeys = { FVector2f(0, 1), FVector2f(1, 0) }; }
		return P;
	}
	P.InnerRadius = MinD * 100.f;
	P.FalloffDistance = (MaxD - MinD) * 100.f;
	if (Mode == EAshfallRolloff::Linear)
	{
		P.bLinear = true;
		return P;
	}
	P.bLinear = false;
	constexpr int32 Samples = 12;
	for (int32 I = 0; I <= Samples; ++I)
	{
		const float T = float(I) / Samples;
		// Denser near the source where Min/d changes fastest.
		const float Tn = T * T;
		const float D = MinD + Tn * (MaxD - MinD);
		P.CurveKeys.Add(FVector2f(Tn, MinD / FMath::Max(D, 0.0001f)));
	}
	return P;
}

float FAshfallAttenuationPlan::GainAt(float DistanceM) const
{
	if (!bSpatial) return 1.f;
	const float Dcm = DistanceM * 100.f;
	if (Dcm <= InnerRadius) return bLinear ? 1.f : FMath::Clamp(EvalCurve(CurveKeys, 0.f), 0.f, 1.f);
	if (FalloffDistance <= 0.f) return 0.f;
	const float T = (Dcm - InnerRadius) / FalloffDistance;
	if (T >= 1.f) return 0.f;
	return bLinear ? 1.f - T : FMath::Clamp(EvalCurve(CurveKeys, T), 0.f, 1.f);
}
