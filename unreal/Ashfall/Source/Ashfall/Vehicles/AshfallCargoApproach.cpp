#include "Vehicles/AshfallCargoApproach.h"

#include "Core/AshfallMath.h"

namespace
{
	inline FVector Flat(const FVector& V) { return AshfallMath::FlatUnity(V); }

	/** Unity Quaternion.Euler(0, deg, 0) * v. */
	FVector Yaw(const FVector& V, float Degrees)
	{
		const float R = FMath::DegreesToRadians(Degrees), C = FMath::Cos(R), S = FMath::Sin(R);
		return FVector(V.X * C + V.Z * S, V.Y, -V.X * S + V.Z * C);
	}

	bool Clear(const IAshfallStanceWorld& W, const FVector& A, const FVector& B)
	{
		bool bVehicle = false;
		return !W.Blocked(A, B, bVehicle) && W.Supported(A, B);
	}

	/** C# VehicleBypass: the start, four ground corners round the body, the goal; Dijkstra on clear straight legs. */
	bool Bypass(const IAshfallStanceWorld& W, const FVector& From, const FAshfallStanceVehicle& V, float Radius, const FVector& Goal, float Maximum, TArray<FVector>& OutRoute)
	{
		FVector Nodes[6];
		bool Valid[6] = { true, false, false, false, false, true };
		Nodes[0] = From;
		Nodes[5] = Goal;
		const float X = V.BodyHalfSize.X + Radius + .35f, Z = V.BodyHalfSize.Z + Radius + .35f;
		int32 At = 1;
		for (float Side : { -1.f, 1.f })
			for (float End : { -1.f, 1.f })
			{
				const FVector P = V.Origin + Yaw(FVector(V.BodyCentre.X + Side * X, 0, V.BodyCentre.Z + End * Z), V.Yaw);
				Valid[At] = W.Ground(P, From.Y, Nodes[At]);
				++At;
			}
		float Edge[6][6];
		for (int32 A = 0; A < 6; ++A) for (int32 B = 0; B < 6; ++B) Edge[A][B] = A == B ? 0.f : TNumericLimits<float>::Max();
		for (int32 A = 0; A < 6; ++A)
			for (int32 B = A + 1; B < 6; ++B)
				if (Valid[A] && Valid[B] && Clear(W, Nodes[A], Nodes[B])) Edge[A][B] = Edge[B][A] = FVector::Distance(Nodes[A], Nodes[B]);
		float Cost[6];
		int32 Previous[6];
		bool Used[6] = {};
		for (int32 N = 0; N < 6; ++N) { Cost[N] = TNumericLimits<float>::Max(); Previous[N] = -1; }
		Cost[0] = 0;
		for (int32 Step = 0; Step < 6; ++Step)
		{
			int32 Current = -1;
			for (int32 N = 0; N < 6; ++N) if (!Used[N] && (Current < 0 || Cost[N] < Cost[Current])) Current = N;
			if (Current < 0 || Cost[Current] > Maximum) break;
			if (Current == 5)
			{
				OutRoute.Reset();
				for (int32 N = 5; N > 0; N = Previous[N]) OutRoute.Insert(Nodes[N], 0);
				return true;
			}
			Used[Current] = true;
			for (int32 N = 0; N < 6; ++N)
				if (Edge[Current][N] < TNumericLimits<float>::Max() && Cost[Current] + Edge[Current][N] < Cost[N]) { Cost[N] = Cost[Current] + Edge[Current][N]; Previous[N] = Current; }
		}
		return false;
	}
}

bool AshfallCargoApproach::TrySelectPath(const IAshfallStanceWorld& World, const FVector& From, const FVector& Facing, const FVector& Target, float GripHeight,
	float Range, const FAshfallStanceVehicle& Vehicle, float PlayerRadius, TArray<FVector>& OutPath, FAshfallStanceStats* Stats)
{
	FAshfallStanceStats Local;
	FAshfallStanceStats& St = Stats ? *Stats : Local;
	OutPath.Reset();
	if (Flat(Target - From).Size() > Range) { St.bOutOfRange = true; return false; }
	FVector Outward = Flat(From - Target).GetSafeNormal();
	if (Outward.SizeSquared() < .01f) Outward = -Flat(Facing).GetSafeNormal();
	float Best = TNumericLimits<float>::Max();
	for (int32 I = 0; I < 16; ++I)
		for (float Reach : { .72f, .65f, .85f, 1.f, .60f, .55f })
		{
			const FVector Candidate = Target + Yaw(Outward, I * 22.5f) * Reach;
			FVector P;
			++St.Candidates;
				if (!World.Ground(Candidate, From.Y, P)) { ++St.NoGround; continue; }
			// Floor-level trays need a closer crouch than raised provision cases.
			const float Preferred = Target.Y + GripHeight - P.Y < .34f ? .55f : .72f;
			const float Direct = FVector::Distance(From, P), Penalty = FMath::Abs(Reach - Preferred) * 3;
			if (Direct > Range) { ++St.TooFar; continue; }
				if (Direct + Penalty >= Best) continue;
			TArray<FVector> Trial = { P };
			bool bVehicle = false;
			if (World.Blocked(From, P, bVehicle))
			{
				if (!bVehicle || !Vehicle.bValid) { ++St.Blocked; continue; }
				if (!Bypass(World, From, Vehicle, PlayerRadius, P, FMath::Min(8.f, Range + 3), Trial)) { ++St.BypassFailed; continue; }
			}
			else if (!World.Supported(From, P)) { ++St.Unsupported; continue; }
			float Length = 0;
			FVector Prev = From;
			for (const FVector& Q : Trial) { Length += FVector::Distance(Prev, Q); Prev = Q; }
			const float Score = Length + Penalty;
			if (Score >= Best) continue;
			Best = Score;
			OutPath = Trial;
				++St.Accepted;
		}
	return OutPath.Num() > 0;
}

float AshfallTwoBone::Solve(const FVector& A, FVector& B, FVector& C, const FVector& Target, const FVector& Pole, float Weight)
{
	Weight = FMath::Clamp(Weight, 0.f, 1.f);
	if (Weight <= .0001f) return FVector::Distance(C, Target);
	const float AB = FVector::Distance(A, B), BC = FVector::Distance(B, C);
	if (AB < .0001f || BC < .0001f) return FVector::Distance(C, Target);
	const FVector T = FMath::Lerp(C, Target, Weight);
	const FVector Delta = T - A;
	const float Raw = Delta.Size();
	const FVector Dir = Raw > .00001f ? Delta / Raw : (C - A).GetSafeNormal();
	const float D = FMath::Clamp(Raw, FMath::Abs(AB - BC) + .0001f, AB + BC - .0001f);
	auto Project = [&Dir](const FVector& V) { return V - FVector::DotProduct(V, Dir) * Dir; };
	FVector Bend = Project(Pole - A);
	if (Bend.SizeSquared() < 1e-6f) Bend = Project(B - A);
	if (Bend.SizeSquared() < 1e-6f) Bend = FVector::CrossProduct(Dir, FMath::Abs(Dir.Y) < .9f ? FVector(0, 1, 0) : FVector(1, 0, 0));
	Bend.Normalize();
	const float Along = (AB * AB - BC * BC + D * D) / (2 * D), Height = FMath::Sqrt(FMath::Max(0.f, AB * AB - Along * Along));
	B = A + Dir * Along + Bend * Height;
	C = B + ((A + Dir * D) - B).GetSafeNormal() * BC;
	return FVector::Distance(C, Target);
}
