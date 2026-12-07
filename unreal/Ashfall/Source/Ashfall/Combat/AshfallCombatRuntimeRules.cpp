#include "Combat/AshfallCombatRuntimeRules.h"

namespace AshfallRuntimeRulesLocal
{
	const TCHAR* const StepNames[] = { TEXT("Approach"), TEXT("TakePistol"), TEXT("Draw"), TEXT("Targets"), TEXT("FirstContact"), TEXT("Depot"), TEXT("Complete") };
}

const TCHAR* FAshfallPrimerRules::Name(EAshfallBermsStep Step)
{
	const int32 I = FMath::Clamp(int32(Step), 0, 6);
	return AshfallRuntimeRulesLocal::StepNames[I];
}

EAshfallBermsStep FAshfallPrimerRules::Parse(const FString& InName)
{
	for (int32 I = 0; I < 7; ++I)
	{
		if (InName.Equals(AshfallRuntimeRulesLocal::StepNames[I], ESearchCase::IgnoreCase)) return EAshfallBermsStep(I);
	}
	return EAshfallBermsStep::Approach;
}

FString FAshfallPrimerRules::Objective(EAshfallBermsStep Step, int32 TargetsDown, int32 TargetsTotal, int32 DepotRemaining)
{
	switch (Step)
	{
	case EAshfallBermsStep::Approach: return TEXT("Go through the market gate to the Warden post.");
	case EAshfallBermsStep::TakePistol: return TEXT("Take the pistol · cyan-lit ARMS LOCKER under the canopy at Ossa’s post.");
	case EAshfallBermsStep::Draw: return TEXT("Press 2 to draw the scrap pistol.");
	case EAshfallBermsStep::Targets: return FString::Printf(TEXT("Fire with left mouse (hold right mouse to aim) · plates %d/%d"), TargetsDown, TargetsTotal);
	case EAshfallBermsStep::FirstContact: return TEXT("Put down the scrap drone on the service road.");
	case EAshfallBermsStep::Depot: return FString::Printf(TEXT("Clear the machine depot · %d droids left"), DepotRemaining);
	default: return TEXT("Outer Berms primer complete. Take the salvage back to Warden Ossa at the West Gate post.");
	}
}

FString FAshfallPrimerRules::GuidanceLabel(EAshfallBermsStep Step)
{
	switch (Step)
	{
	case EAshfallBermsStep::TakePistol: return TEXT("ARMS LOCKER");
	case EAshfallBermsStep::FirstContact: return TEXT("SCRAP DRONE");
	case EAshfallBermsStep::Depot: return TEXT("MACHINE DEPOT");
	default: return TEXT("WARDEN OSSA");
	}
}

int32 FAshfallKnockDown::NearestFound(const FVector& From, const FVector& Post, const TArray<FAshfallRespawnCandidate>& Stations)
{
	int32 Best = INDEX_NONE;
	double BestD = FVector::DistSquared(Post, From);
	for (int32 I = 0; I < Stations.Num(); ++I)
	{
		if (!Stations[I].bFound) continue;
		const double D = FVector::DistSquared(Stations[I].Position, From);
		if (D < BestD) { BestD = D; Best = I; }
	}
	return Best;
}

FString FAshfallKnockDown::Notice(const FString& StationName, bool bLostGear)
{
	FString Text = StationName.IsEmpty()
		? FString(TEXT("You go down in the dust. A Warden patrol drags you back to the post."))
		: FString::Printf(TEXT("You go down in the dust. A Warden patrol drags you back to the %s."), *StationName.ToLower());
	if (bLostGear) Text += TEXT(" Your dropped gear waits where you fell — follow the Dropped gear marker to recover it.");
	return Text;
}

FVector FAshfallDroidSteering::FlankTarget(const FVector& Droid, const FVector& Player, float FlankAmount, float FlankSide)
{
	if (FlankAmount <= 0.f) return Player;
	const FVector To = Flat(Player - Droid);
	const double D = To.Size();
	if (D < 4.0) return Player;
	const FVector Side = FVector::CrossProduct(FVector(0, 1, 0), To / D) * FlankSide;
	return Player + Side * FMath::Min(4.0, D * FlankAmount);
}

FVector FAshfallDroidSteering::SeparationPush(const FVector& Self, float SelfSeparation, const TArray<TPair<FVector, float>>& Others, float FlankSide)
{
	FVector Push = FVector::ZeroVector;
	for (const TPair<FVector, float>& O : Others)
	{
		const float MinSep = FMath::Max(SelfSeparation, O.Value);
		const FVector Away = Flat(Self - O.Key);
		const double D = Away.Size();
		if (D < MinSep && D > .001) Push += Away / D * (MinSep - D);
		else if (D <= .001) Push += FVector(FlankSide, 0, 0) * MinSep;
	}
	return Push;
}

bool FAshfallDroidSteering::StrikeReaches(const FVector& Droid, const FVector& Forward, const FVector& Player, float AttackRange)
{
	const FVector To = Flat(Player - Droid);
	const FVector F = Flat(Forward);
	if (To.Size() > AttackRange + .6f) return false;
	if (To.SizeSquared() < 1e-10 || F.SizeSquared() < 1e-10) return true;   // Unity Vector3.Angle of a zero vector is 0
	const double Cos = FVector::DotProduct(To.GetSafeNormal(), F.GetSafeNormal());
	return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Cos, -1.0, 1.0))) < 75.0;
}

FVector FAshfallDroidSteering::WalkerWindupStep(const FVector& Droid, const FVector& Player, float ChaseSpeed, float Dt, float MinStandoff)
{
	if (Dt <= 0.f || ChaseSpeed <= 0.f) return FVector::ZeroVector;
	const FVector To = Flat(Player - Droid);
	const double Dist = To.Size();
	if (Dist <= 1e-4) return FVector::ZeroVector;
	const double Gap = Dist - double(FMath::Max(0.f, MinStandoff));
	if (Gap <= 1e-4) return FVector::ZeroVector;
	const double StepSpeed = double(FMath::Min(ChaseSpeed * .68f, 3.1f));
	const double Step = FMath::Min(Gap, StepSpeed * double(Dt));
	return (To / Dist) * Step;
}

FVector FAshfallDroidSteering::RangedGoal(const FVector& Droid, const FVector& Player, bool bClear, float StrafeSign, float FlankSide,
	float RetreatRange, float PreferredRange, float ChaseSpeed, float StrafeSpeed, bool bHover, bool bHasStrafe, float& OutSpeed, bool& bOutFacePlayer)
{
	const FVector To = Flat(Player - Droid);
	const double D = To.Size();
	const FVector Dir = D > .01 ? To / D : FVector(0, 0, 1);
	const FVector Cross = FVector::CrossProduct(FVector(0, 1, 0), Dir);
	const FVector Side = Cross * StrafeSign;
	bOutFacePlayer = bHover || bHasStrafe;
	if (!bClear && D > RetreatRange)
	{
		OutSpeed = ChaseSpeed;
		bOutFacePlayer = bHover;
		return Player + Side * FMath::Min(6.0, D * .3);
	}
	if (D < RetreatRange)
	{
		OutSpeed = ChaseSpeed;
		return Droid - Dir * 4.0 + Side * 2.0;
	}
	OutSpeed = StrafeSpeed;
	return Droid + Side * 3.0 + Dir * FMath::Clamp((D - PreferredRange + FlankSide * 1.5) * .35, -3.0, 3.0) + Cross * FlankSide * 2.0;
}

void FAshfallRecoilKick::Add(float Kick, float Side, float RecoverFraction, float RecoverSeconds, float Overshoot)
{
	const FVector2D K(Side, Kick);
	Queued += K;
	PendingRecover += K * FMath::Clamp(RecoverFraction + Overshoot, 0.f, 1.5f);
	RecoverRate = 1.f / FMath::Max(.02f, RecoverSeconds);
}

FVector2D FAshfallRecoilKick::Step(float Dt)
{
	FVector2D Out = Queued;
	Queued = FVector2D::ZeroVector;
	if (!PendingRecover.IsNearlyZero(1e-4))
	{
		const float K = FMath::Clamp(Dt * RecoverRate, 0.f, 1.f);
		const FVector2D Back = PendingRecover * K;
		PendingRecover -= Back;
		Out -= Back;
	}
	else PendingRecover = FVector2D::ZeroVector;
	return Out;
}
