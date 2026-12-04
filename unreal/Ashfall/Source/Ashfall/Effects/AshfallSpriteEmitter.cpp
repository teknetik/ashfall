#include "Effects/AshfallSpriteEmitter.h"

#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallJson.h"

namespace
{
	void Range(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, float& OutMin, float& OutMax, float Scale = 1.f)
	{
		const TSharedPtr<FJsonObject> C = AshfallJson::GetObject(O, Field);
		if (!C.IsValid()) return;
		const float Mx = AshfallJson::GetNumber(C, TEXT("max"), OutMax / Scale) * Scale;
		const float Mn = AshfallJson::GetNumber(C, TEXT("min"), Mx / Scale) * Scale;
		OutMin = FMath::Min(Mn, Mx);
		OutMax = FMath::Max(Mn, Mx);
	}

	FLinearColor Color4(const TArray<TSharedPtr<FJsonValue>>& A, const FLinearColor& Default)
	{
		if (A.Num() < 3) return Default;
		return FLinearColor(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber(), A.Num() > 3 ? A[3]->AsNumber() : 1.0);
	}

	/** Unity Euler (degrees, ZXY order) of the shape module -> rotation quaternion (Unity space). */
	FQuat UnityEuler(const FVector& E)
	{
		const FQuat Qx(FVector(1, 0, 0), FMath::DegreesToRadians(E.X));
		const FQuat Qy(FVector(0, 1, 0), FMath::DegreesToRadians(E.Y));
		const FQuat Qz(FVector(0, 0, 1), FMath::DegreesToRadians(E.Z));
		return Qy * Qx * Qz;
	}
}

int32 FAshfallSpriteEmitter::SlotCount(float MaxEmissionScale) const
{
	const float Scale = FMath::Max(1.f, MaxEmissionScale);
	const int32 Steady = FMath::CeilToInt(FMath::Max(0.f, Rate) * Scale * FMath::Max(LifeMax, .01f)) + 1;
	const int32 Cap = FMath::Max(1, FMath::CeilToInt(MaxParticles * Scale));
	return FMath::Clamp(FMath::Min(Steady, Cap), 1, 512);
}

float FAshfallSpriteEmitter::Period(int32 Slots, float InRate, float InLifeMax)
{
	return FMath::Max(float(Slots) / FMath::Max(InRate, 1e-3f), FMath::Max(InLifeMax, .01f));
}

float FAshfallSpriteEmitter::ExpectedAlive(float EmissionScale) const
{
	const int32 Slots = SlotCount(EmissionScale);
	const float Rate1 = Rate * FMath::Max(0.f, EmissionScale);
	const float P = Period(Slots, FMath::Max(Rate1, 1e-3f), LifeMax);
	return FMath::Min(float(Slots), Slots * (LifeMin + LifeMax) * .5f / P);
}

float FAshfallSpriteEmitter::ReachRadius() const
{
	const float Travel = LifeMax * (SpeedMax + float(FMath::Max(VelMin.GetAbsMax(), VelMax.GetAbsMax()))) + Noise;
	const float Extent = FMath::Max(ShapeRadius, float(ShapeBox.GetAbsMax()) * .5f);
	return Extent + Travel + SizeMax * FMath::Max(SizeStart, SizeEnd) + 100.f;
}

bool FAshfallSpriteEmitter::FromJson(const TSharedPtr<FJsonObject>& S, FAshfallSpriteEmitter& Out, FString& OutError)
{
	using namespace AshfallJson;
	if (!S.IsValid()) { OutError = TEXT("no system"); return false; }
	Out.Name = GetString(S, TEXT("name"));
	Out.Path = GetString(S, TEXT("path"));
	const FVector UnityPos = GetVector3(S, TEXT("position"));
	Out.Position = FAshfallUnitySpace::PositionToUnreal(UnityPos);
	const FVector Fwd = GetVector3(S, TEXT("forward"), FVector(0, 0, 1));
	const FVector Up = GetVector3(S, TEXT("up"), FVector(0, 1, 0));
	// Transform rotation (Unity) from its forward/up, then the shape module's own rotation on top.
	const FMatrix Basis = FRotationMatrix::MakeFromXY(Fwd.GetSafeNormal(), Up.GetSafeNormal());
	// MakeFromXY: X = forward (Unity +Z), Y = up (Unity +Y), Z = X x Y (Unity +-X). Rebuild Unity's (X, Y, Z) axes.
	const FVector UZ = Basis.GetScaledAxis(EAxis::X), UY = Basis.GetScaledAxis(EAxis::Y);
	const FVector UX = FVector::CrossProduct(UY, UZ);
	const TSharedPtr<FJsonObject> Shape = GetObject(S, TEXT("shape"));
	const FQuat ShapeRot = UnityEuler(GetVector3(Shape, TEXT("rotation")));
	auto ToWorld = [&](const FVector& Local) { const FVector L = ShapeRot.RotateVector(Local); return (UX * L.X + UY * L.Y + UZ * L.Z).GetSafeNormal(); };
	Out.Axis = FAshfallUnitySpace::DirectionToUnreal(ToWorld(FVector(0, 0, 1))).GetSafeNormal();
	Out.U = FAshfallUnitySpace::DirectionToUnreal(ToWorld(FVector(1, 0, 0))).GetSafeNormal();
	Out.V = FAshfallUnitySpace::DirectionToUnreal(ToWorld(FVector(0, 1, 0))).GetSafeNormal();
	const FVector ShapeOffset = GetVector3(Shape, TEXT("position"));
	Out.Position += FAshfallUnitySpace::DirectionToUnreal(UX * ShapeOffset.X + UY * ShapeOffset.Y + UZ * ShapeOffset.Z) * 100.0;
	const int32 Type = GetInt(Shape, TEXT("type"), 4);
	const bool bEnabled = GetBool(Shape, TEXT("enabled"), true);
	// UnityEngine.ParticleSystemShapeType: 4 Cone, 5 Box, 10 Circle (others approximated as a point).
	Out.Shape = !bEnabled ? EAshfallSpriteShape::Point : Type == 4 || Type == 8 ? EAshfallSpriteShape::Cone : Type == 5 ? EAshfallSpriteShape::Box : Type == 10 ? EAshfallSpriteShape::Circle : EAshfallSpriteShape::Point;
	Out.ShapeRadius = GetNumber(Shape, TEXT("radius"), 0) * 100.f;
	Out.ShapeAngle = GetNumber(Shape, TEXT("angle"), 0);
	const FVector Box = GetVector3(Shape, TEXT("scale"), FVector::OneVector);
	Out.ShapeBox = FVector(Box.X, Box.Y, Box.Z) * 100.0;

	Range(S, TEXT("startLifetime"), Out.LifeMin, Out.LifeMax);
	Range(S, TEXT("startSpeed"), Out.SpeedMin, Out.SpeedMax, 100.f);
	Range(S, TEXT("startSize"), Out.SizeMin, Out.SizeMax, 100.f);
	float RotMin = 0.f, RotMax = 0.f;
	Range(S, TEXT("startRotation"), RotMin, RotMax);
	Out.RotationRange = RotMax - RotMin;
	if (const TSharedPtr<FJsonObject> SL = GetObject(S, TEXT("sizeOverLifetime")))
	{
		const TArray<TSharedPtr<FJsonValue>>* Keys = nullptr;
		if (SL->TryGetArrayField(TEXT("curve"), Keys) && Keys->Num() > 0)
		{
			Out.SizeStart = (*Keys)[0]->AsArray()[1]->AsNumber();
			Out.SizeEnd = Keys->Last()->AsArray()[1]->AsNumber();
		}
	}
	if (const TSharedPtr<FJsonObject> Vel = GetObject(S, TEXT("velocity")))
	{
		FVector Mn = FVector::ZeroVector, Mx = FVector::ZeroVector;
		float A = 0, B = 0;
		A = B = 0; Range(Vel, TEXT("x"), A, B); Mn.X = A; Mx.X = B;
		A = B = 0; Range(Vel, TEXT("y"), A, B); Mn.Y = A; Mx.Y = B;
		A = B = 0; Range(Vel, TEXT("z"), A, B); Mn.Z = A; Mx.Z = B;
		// Unity space m/s -> Unreal cm/s. (-x, z, y): min/max swap on the negated axis.
		const FVector UMn = FAshfallUnitySpace::DirectionToUnreal(Mn) * 100.0, UMx = FAshfallUnitySpace::DirectionToUnreal(Mx) * 100.0;
		Out.VelMin = FVector(FMath::Min(UMn.X, UMx.X), FMath::Min(UMn.Y, UMx.Y), FMath::Min(UMn.Z, UMx.Z));
		Out.VelMax = FVector(FMath::Max(UMn.X, UMx.X), FMath::Max(UMn.Y, UMx.Y), FMath::Max(UMn.Z, UMx.Z));
	}
	if (const TSharedPtr<FJsonObject> N = GetObject(S, TEXT("noise")))
	{
		float A = 0, B = 0;
		Range(N, TEXT("strength"), A, B);
		Out.Noise = B * 100.f;
		Out.NoiseFrequency = GetNumber(N, TEXT("frequency"), .5);
	}
	if (const TSharedPtr<FJsonObject> E = GetObject(S, TEXT("emission")))
	{
		float A = 0, B = 0;
		Range(E, TEXT("rateOverTime"), A, B);
		Out.Rate = GetBool(E, TEXT("enabled"), true) ? B : 0.f;
	}
	Out.MaxParticles = GetInt(S, TEXT("maxParticles"), 64);
	Out.bPrewarm = GetBool(S, TEXT("prewarm"));
	if (const TSharedPtr<FJsonObject> SC = GetObject(S, TEXT("startColor")))
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (SC->TryGetArrayField(TEXT("max"), A)) Out.StartColor = Color4(*A, FLinearColor::White);
	}
	if (const TSharedPtr<FJsonObject> G = GetObject(S, TEXT("colorOverLifetime")))
	{
		const TArray<TSharedPtr<FJsonValue>>* C = nullptr;
		if (G->TryGetArrayField(TEXT("colorKeys"), C) && C->Num() > 0)
		{
			auto Key = [](const TSharedPtr<FJsonValue>& V) { const TArray<TSharedPtr<FJsonValue>>& K = V->AsArray(); return FLinearColor(K[1]->AsNumber(), K[2]->AsNumber(), K[3]->AsNumber(), 1.f); };
			Out.ColorStart = Key((*C)[0]);
			Out.ColorEnd = Key(C->Last());
		}
		const TArray<TSharedPtr<FJsonValue>>* AK = nullptr;
		if (G->TryGetArrayField(TEXT("alphaKeys"), AK) && AK->Num() > 0)
		{
			float T[4], Al[4];
			const int32 N = FMath::Min(4, AK->Num());
			for (int32 I = 0; I < 4; ++I)
			{
				const TArray<TSharedPtr<FJsonValue>>& K = (*AK)[FMath::Min(I, N - 1)]->AsArray();
				T[I] = I < N ? K[0]->AsNumber() : 1.f + I;   // padding keys beyond 1 repeat the last value
				Al[I] = K[1]->AsNumber();
			}
			Out.AlphaT = FVector4f(T[0], T[1], T[2], T[3]);
			Out.AlphaA = FVector4f(Al[0], Al[1], Al[2], Al[3]);
		}
	}
	else
	{
		Out.AlphaT = FVector4f(0, .001f, .999f, 1);
		Out.AlphaA = FVector4f(1, 1, 1, 1);
	}
	if (const TSharedPtr<FJsonObject> R = GetObject(S, TEXT("renderer")))
	{
		Out.bStretched = GetString(R, TEXT("renderMode")) == TEXT("stretched");
		Out.LengthScale = GetNumber(R, TEXT("lengthScale"), 2);
		Out.VelocityScale = GetNumber(R, TEXT("velocityScale"), 0);
		if (const TSharedPtr<FJsonObject> M = GetObject(R, TEXT("material")))
		{
			Out.Texture = GetString(M, TEXT("texture"));
			const TArray<TSharedPtr<FJsonValue>>* C = nullptr;
			if (M->TryGetArrayField(TEXT("baseColor"), C)) Out.MaterialColor = Color4(*C, FLinearColor::White);
			const FString Shader = GetString(M, TEXT("shader"));
			Out.Blend = GetString(M, TEXT("blend")) == TEXT("additive") ? EAshfallSpriteBlend::Additive : EAshfallSpriteBlend::AlphaLit;
		}
	}
	return true;
}
